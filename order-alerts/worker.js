// "nukhba-orders": tells the store's team about a new order, also when their app is closed.
//
// Runs by itself every minute (Cloudflare cron). It has no public address: any web request gets 404.
// It reads new orders from the app's own Firebase store, sends a notification to the phones of people who STILL
// have the permission, and marks the order as announced. It never touches the website or the ERP.
//
// One secret, added by the store owner in Cloudflare: FIREBASE_KEY = the whole text of the Firebase key file.

const API = 'https://firestore.googleapis.com/v1';
const TOKEN_URL = 'https://oauth2.googleapis.com/token';
const SCOPES = 'https://www.googleapis.com/auth/datastore https://www.googleapis.com/auth/firebase.messaging';
const LOOK_BACK_MINUTES = 30; // an order missed during a short outage is still announced
const MAX_ORDERS_PER_RUN = 5; // keeps a run inside Cloudflare's free limits
const MAX_DEVICES = 20;
const MAX_CALLS = 45; // Cloudflare's free plan allows 50 per run

let cached = null; // { token, until, email }

const b64url = (bytes) => btoa(String.fromCharCode(...new Uint8Array(bytes))).replace(/\+/g, '-').replace(/\//g, '_').replace(/=+$/, '');
const text = (s) => new TextEncoder().encode(s);

async function accessToken(key, fetcher, now) {
  if (cached && cached.email === key.client_email && cached.until > now) return cached.token;
  const iat = Math.floor(now / 1000);
  const head = b64url(text(JSON.stringify({ alg: 'RS256', typ: 'JWT' })));
  const claims = b64url(text(JSON.stringify({ iss: key.client_email, scope: SCOPES, aud: TOKEN_URL, iat, exp: iat + 3600 })));
  const der = Uint8Array.from(atob(key.private_key.replace(/-----[^-]+-----|\s/g, '')), (c) => c.charCodeAt(0));
  const signer = await crypto.subtle.importKey('pkcs8', der, { name: 'RSASSA-PKCS1-v1_5', hash: 'SHA-256' }, false, ['sign']);
  const sig = b64url(await crypto.subtle.sign('RSASSA-PKCS1-v1_5', signer, text(`${head}.${claims}`)));
  const res = await fetcher(TOKEN_URL, {
    method: 'POST',
    headers: { 'content-type': 'application/x-www-form-urlencoded' },
    body: `grant_type=${encodeURIComponent('urn:ietf:params:oauth:grant-type:jwt-bearer')}&assertion=${head}.${claims}.${sig}`,
  });
  if (!res.ok) throw new Error(`Google refused the key (${res.status})`);
  const body = await res.json();
  cached = { token: body.access_token, until: now + 50 * 60 * 1000, email: key.client_email };
  return cached.token;
}

export function resetCache() { cached = null; }

/** One run. Returns what was done, for the log and the tests. */
export async function announceNewOrders(env, { fetcher = fetch, now = Date.now() } = {}) {
  if (!env.FIREBASE_KEY) throw new Error('FIREBASE_KEY is not set');
  let key;
  try {
    key = JSON.parse(env.FIREBASE_KEY);
  } catch {
    throw new Error('FIREBASE_KEY is not the text of a key file'); // never print the value
  }
  const root = `projects/${key.project_id}/databases/(default)/documents`;
  const token = await accessToken(key, fetcher, now);
  const headers = { authorization: `Bearer ${token}`, 'content-type': 'application/json' };
  const call = (url, init = {}) => fetcher(url, { ...init, headers });

  const res = await call(`${API}/${root}:runQuery`, {
    method: 'POST',
    body: JSON.stringify({
      structuredQuery: {
        from: [{ collectionId: 'orders' }],
        where: { fieldFilter: { field: { fieldPath: 'createdAt' }, op: 'GREATER_THAN', value: { timestampValue: new Date(now - LOOK_BACK_MINUTES * 60000).toISOString() } } },
        orderBy: [{ field: { fieldPath: 'createdAt' }, direction: 'ASCENDING' }],
        limit: 100,
      },
    }),
  });
  if (!res.ok) throw new Error(`Orders not readable (${res.status})`);
  const fresh = (await res.json())
    .map((r) => r.document)
    .filter((d) => d && !d.fields?.announcedAt && d.fields?.status?.stringValue === 'new')
    .slice(0, MAX_ORDERS_PER_RUN);
  if (!fresh.length) return { orders: 0, sent: 0 };

  const phones = await teamPhones(call, root);
  if (!phones.length) return { orders: fresh.length, sent: 0 }; // tried again until a phone is registered

  let sent = 0;
  let calls = 4; // key, orders, phones, team
  for (const order of fresh) {
    calls += 1 + phones.length * 2; // worst case: every phone must also be forgotten
    if (calls > MAX_CALLS) break; // the rest is announced in the next minute
    // Marked first: a failure later may lose one alert, but can never repeat it every minute.
    const mark = await call(`${API}/${order.name}?updateMask.fieldPaths=announcedAt&currentDocument.exists=true`, {
      method: 'PATCH',
      body: JSON.stringify({ fields: { announcedAt: { timestampValue: new Date(now).toISOString() } } }),
    });
    if (!mark.ok) continue;
    const id = order.name.split('/').pop();
    for (const phone of phones) {
      const r = await call(`https://fcm.googleapis.com/v1/projects/${key.project_id}/messages:send`, {
        method: 'POST',
        body: JSON.stringify({
          message: {
            token: phone.token,
            notification: { title: 'طلب جديد', body: `${order.fields.reference?.stringValue ?? id} - اضغط لفتح الطلب` },
            data: { order: id },
            android: { priority: 'HIGH', notification: { channel_id: 'store_orders_v2', sound: 'nukhba_order' } },
          },
        }),
      });
      if (r.ok) sent++;
      else if (r.status === 404) await call(`${API}/${phone.name}`, { method: 'DELETE' }); // app removed from that phone
    }
  }
  return { orders: fresh.length, sent };
}

/** Phones whose owner still has the permission right now. */
async function teamPhones(call, root) {
  const res = await call(`${API}/${root}/devices?pageSize=${MAX_DEVICES}`);
  if (!res.ok) throw new Error(`Phones not readable (${res.status})`);
  const devices = (await res.json()).documents ?? [];
  if (!devices.length) return [];
  const names = new Set();
  for (const d of devices) {
    names.add(`${root}/admins/${d.fields.uid.stringValue}`);
    names.add(`${root}/staff/${d.fields.email.stringValue}`);
  }
  const check = await call(`${API}/${root}:batchGet`, {
    method: 'POST',
    body: JSON.stringify({ documents: [...names], mask: { fieldPaths: ['role'] } }),
  });
  if (!check.ok) throw new Error(`Team not readable (${check.status})`);
  const allowed = new Set((await check.json()).filter((r) => r.found).map((r) => r.found.name));
  return devices
    .filter((d) => allowed.has(`${root}/admins/${d.fields.uid.stringValue}`) || allowed.has(`${root}/staff/${d.fields.email.stringValue}`))
    .map((d) => ({ name: d.name, token: d.fields.token.stringValue }));
}

export default {
  async scheduled(event, env, ctx) {
    const done = await announceNewOrders(env);
    if (done.orders) console.log(`orders: ${done.orders}, notifications: ${done.sent}`);
  },
  async fetch() {
    return new Response('Not found', { status: 404 });
  },
};
