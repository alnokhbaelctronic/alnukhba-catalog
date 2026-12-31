import { test, beforeEach } from 'node:test';
import assert from 'node:assert/strict';
import { generateKeyPairSync } from 'node:crypto';
import worker, { announceNewOrders, resetCache } from '../worker.js';

const { privateKey } = generateKeyPairSync('rsa', { modulusLength: 2048, privateKeyEncoding: { type: 'pkcs8', format: 'pem' }, publicKeyEncoding: { type: 'spki', format: 'pem' } });
const env = { FIREBASE_KEY: JSON.stringify({ project_id: 'p', client_email: 'a@p', private_key: privateKey }) };
const root = 'projects/p/databases/(default)/documents';
const s = (v) => ({ stringValue: v });
const order = (id, extra = {}) => ({ document: { name: `${root}/orders/${id}`, fields: { reference: s(id.slice(0, 8)), status: s('new'), ...extra } } });
const phone = (t, uid, email) => ({ name: `${root}/devices/${t}`, fields: { token: s(t), uid: s(uid), email: s(email) } });

function fake({ orders = [], devices = [], team = [], fcm = 200 }) {
  const log = { sent: [], marked: [], deleted: [], urls: [] };
  const json = (b, status = 200) => new Response(JSON.stringify(b), { status });
  const fetcher = async (url, init = {}) => {
    log.urls.push(url);
    if (url.includes('oauth2')) return json({ access_token: 'T' });
    if (url.endsWith(':runQuery')) return json(orders.length ? orders : [{ readTime: 'x' }]);
    if (url.includes('/devices?')) return json(devices.length ? { documents: devices } : {});
    if (url.endsWith(':batchGet')) return json(JSON.parse(init.body).documents.map((n) => (team.includes(n.slice(root.length + 1)) ? { found: { name: n } } : { missing: n })));
    if (init.method === 'PATCH') { log.marked.push(url); return json({}); }
    if (init.method === 'DELETE') { log.deleted.push(url); return json({}); }
    if (url.includes('fcm')) { log.sent.push(JSON.parse(init.body).message); return json({}, fcm); }
    throw new Error(url);
  };
  return { log, fetcher };
}
beforeEach(resetCache);
const ID = 'NK-ABCDE-abcdefghjk';

test('admin and sales phones get the order; a removed employee does not', async () => {
  const f = fake({ orders: [order(ID)], devices: [phone('t1', 'boss', 'b@x'), phone('t2', 'u2', 'sales@x'), phone('t3', 'u3', 'gone@x')], team: ['admins/boss', 'staff/sales@x'] });
  assert.deepEqual(await announceNewOrders(env, f), { orders: 1, sent: 2 });
  assert.deepEqual(f.log.sent.map((m) => m.token), ['t1', 't2']);
  assert.equal(f.log.sent[0].data.order, ID);
  assert.equal(f.log.sent[0].android.notification.channel_id, 'store_orders_v2');
  assert.equal(f.log.marked.length, 1);
});

test('announced and finished orders are not announced again', async () => {
  const f = fake({ orders: [order(ID, { announcedAt: { timestampValue: 'x' } }), order(ID, { status: s('done') })], devices: [phone('t1', 'boss', 'b@x')], team: ['admins/boss'] });
  assert.deepEqual(await announceNewOrders(env, f), { orders: 0, sent: 0 });
  assert.equal(f.log.sent.length, 0);
});

test('with nothing new it makes only one read', async () => {
  const f = fake({});
  await announceNewOrders(env, f);
  assert.equal(f.log.urls.length, 2);
});

test('an order waits, unmarked, until a team phone is registered', async () => {
  const f = fake({ orders: [order(ID)] });
  assert.deepEqual(await announceNewOrders(env, f), { orders: 1, sent: 0 });
  assert.equal(f.log.marked.length, 0);
});

test('a phone that removed the app is forgotten', async () => {
  const f = fake({ orders: [order(ID)], devices: [phone('t1', 'boss', 'b@x')], team: ['admins/boss'], fcm: 404 });
  await announceNewOrders(env, f);
  assert.equal(f.log.deleted.length, 1);
});

test('stays inside the free limit of 50 calls per run', async () => {
  const f = fake({ orders: Array.from({ length: 9 }, () => order(ID)), devices: Array.from({ length: 6 }, (_, i) => phone(`t${i}`, 'boss', 'b@x')), team: ['admins/boss'] });
  await announceNewOrders(env, f);
  assert.ok(f.log.urls.length <= 50, `${f.log.urls.length}`);
});

test('a wrong key is reported without printing it, and the web address answers 404', async () => {
  await assert.rejects(announceNewOrders({ FIREBASE_KEY: 'SECRET-TEXT' }), (e) => !e.message.includes('SECRET-TEXT'));
  assert.equal((await worker.fetch()).status, 404);
});
