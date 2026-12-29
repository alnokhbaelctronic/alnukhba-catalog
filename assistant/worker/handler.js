// ---- خدمة المساعد (Cloudflare Worker) ----
// POST /mc?channel=facebook|instagram  ← ManyChat Dynamic Block (نصوص وبطاقات منتجات وأزرار)
// POST /text?channel=tiktok            ← ManyChat External Request (نص فقط)
// GET  /w/<رمز>                         ← رابط قصير يفتح واتساب الموظف وفيه ما يبحث عنه الزبون
// GET  /q/<رمز>                         ← رابط قصير يفتح واتساب بقطع التجميعة (بلا أسعار) ليعطي الموظف سعرها
// GET  /t/<رمز>                         ← رابط قصير يفتح واتساب برسالة الطلب (لتيك توك)
// لا تكتب شيئاً في Odoo أو الموقع. لا تحفظ محادثات ولا بيانات زبائن: حالة المحادثة تعود إلى ManyChat مع كل رد.
const DATA = "https://alnokhbaelctronic.github.io/alnukhba-catalog/v1/";
const PAGE = "445327882007619", FIELD = "nukhba_state", TTL = 10 * 60e3;
const MODELS = ["@cf/google/gemma-4-26b-a4b-it", "@cf/zai-org/glm-4.7-flash"];
const HEDGE = 2000, LIMIT = 6800; // ManyChat ينتظر 10 ثوانٍ على الأكثر
const SOURCE = { facebook: "فيسبوك", instagram: "إنستغرام", tiktok: "تيك توك" };
let cache = null; const seen = new Map();

async function load() {
  if (cache && Date.now() - cache.at < TTL) return cache.ix;
  try {
    const r = await fetch(DATA + "assistant.json", { cf: { cacheTtl: 600 } });
    if (!r.ok) throw new Error("catalogue " + r.status);
    cache = { at: Date.now(), ix: Nukhba.unpack(await r.json()) };
  } catch (e) { if (!cache) throw e; cache.at = Date.now() - TTL + 60e3; } // آخر نسخة سليمة أفضل من لا شيء
  return cache.ix;
}

// حالة المحادثة نص قصير بلا علامات تنصيص: الحرف العربي بايت واحد
const enc = (o) => { const s = JSON.stringify(o); let b = ""; for (let i = 0; i < s.length; i++) { const c = s.charCodeAt(i); b += c < 127 ? s[i] : c >= 0x600 && c < 0x680 ? String.fromCharCode(c - 0x600 + 128) : "\x7f" + String.fromCharCode(c >> 8, c & 255); } return btoa(b).replace(/\+/g, "-").replace(/\//g, "_").replace(/=+$/, ""); };
const dec = (t) => { try { const b = atob(String(t).replace(/-/g, "+").replace(/_/g, "/")); let s = ""; for (let i = 0; i < b.length; i++) { const c = b.charCodeAt(i); if (c === 127) { s += String.fromCharCode((b.charCodeAt(i + 1) << 8) | b.charCodeAt(i + 2)); i += 2; } else s += String.fromCharCode(c > 127 ? c - 128 + 0x600 : c); } const o = JSON.parse(s); return o && typeof o === "object" ? o : null; } catch { return null; } };

// وصف المنتج من كتالوجنا، ليشرح المساعد الفرق بين الخيارات. نأخذ منه الجمل التي فيها مواصفات
const notes = new Map();
const gist = (j) => { const L = String(j.description || "").replace(/\s+/g, " ").split(/(?<=[.!؟]) |، (?=\D{12})|[•|]/).map((x) => x.trim()).filter(Boolean), s = L.filter((x) => /\d/.test(x)); return (s.length ? s : L).join("، ").slice(0, 170); };
const detail = async (ids) => {
  const out = {}; if (notes.size > 1500) notes.clear();
  await Promise.race([Promise.all(ids.slice(0, 8).map(async (id) => { try { if (!notes.has(id)) { const r = await fetch(`${DATA}products/${id}.json`, { cf: { cacheTtl: 3600 } }); notes.set(id, r.ok ? gist(await r.json()) : ""); } out[id] = notes.get(id); } catch {} })), new Promise((r) => setTimeout(r, 600))]);
  return out;
};

const wait = (ms) => new Promise((_, no) => setTimeout(() => no(new Error("timeout")), ms));
// النموذج الأول، وإن تأخر أو تعطل يعمل الثاني معه، ونأخذ أول جواب سليم
const ai = (env, used, models = MODELS) => env?.AI && (async ({ system, messages, budget }) => {
  if (budget < 1200) throw new Error("no time");
  const ask = async (model) => {
      const r = await env.AI.run(model, { messages: [{ role: "system", content: system }, ...messages], max_completion_tokens: 350, max_tokens: 350, temperature: 0.3, response_format: { type: "json_object" }, chat_template_kwargs: { enable_thinking: false } });
      const c = r?.response ?? r?.choices?.[0]?.message?.content; if (!c) throw new Error("empty " + model); used.push(model.split("/")[2].slice(0, 5)); return c;
  };
  let go; const late = new Promise((r) => { go = r; setTimeout(r, Math.min(HEDGE, budget / 2)); });
  const first = ask(models[0]); first.catch(() => go());
  let won = false; first.then(() => { won = true; }, () => {});
  return Promise.race([Promise.any([first, late.then(() => { if (won) throw new Error("done"); return ask(models[1]); })]), wait(budget)]);
});

const split = (t, n) => { const out = []; while (t.length > n) { let k = t.lastIndexOf("\n", n); if (k < n / 3) k = t.lastIndexOf(" ", n); if (k < n / 3) k = n; out.push(t.slice(0, k).trim()); t = t.slice(k).trim(); } if (t) out.push(t); return out; };
const cut = (s, n) => (s.length > n ? s.slice(0, n - 1).trim() + "…" : s);

function block(channel, r, origin = "", before = null) { // صيغة ManyChat
  const ig = channel === "instagram", messages = [], src = SOURCE[channel];
  for (let m of r.out) {
    if (m.t === "order" && m.wa.length > 1500) { const o = before?.o || {}; m = { ...m, wa: `${origin}/t/${enc([o.pid, o.qty || 1, o.name, o.phone, o.city, o.address, o.more || [], o.kit ? 1 : 0, channel])}` }; } // طلب بعدة منتجات: رابط قصير يفتح واتساب
    if (m.quote) m = { ...m, wa: `${origin}/q/${enc([...m.quote, channel])}` };
    if (m.kit) { // قطع التجميعة: صورة واسم فقط، بلا سعر ولا رابط يظهر فيه السعر
      messages.push({ type: "cards", image_aspect_ratio: "square", elements: m.hits.slice(0, 10).map((h, i) => ({ title: cut(`${m.labels[i]}${/^\d+$/.test(m.labels[i]) ? "." : ":"} ${h.name}`, 80), subtitle: h.stock_text, ...(h.image ? { image_url: h.image.replace("/img/", "/jpg/").replace(/\.webp$/, ".jpg") } : {}) })) });
      continue;
    }
    if (m.t === "cards") {
      messages.push({ type: "cards", image_aspect_ratio: "square", elements: m.hits.slice(0, 10).map((h, i) => ({
        title: cut(m.labels ? `${m.labels[i]}: ${h.name}` : `${m.hits.length > 1 ? i + 1 + ". " : ""}${h.name}`, 80), subtitle: `${h.price_text}، ${h.stock_text}`,
        ...(h.image ? { image_url: h.image.replace("/img/", "/jpg/").replace(/\.webp$/, ".jpg") } : {}), action_url: h.url,
        buttons: [{ type: "url", caption: "عرض في الموقع", url: h.url }, h.available ? { type: "url", caption: "اطلب عبر واتساب", url: Brain.talk(src, h) } : { type: "url", caption: "اسأل عن توفره", url: Brain.seek(src, "stock", h) }],
      })) });
      continue;
    }
    const parts = split(m.text, m.wa ? 600 : ig ? 950 : 1900);
    parts.forEach((text, i) => messages.push({ type: "text", text, ...(m.wa && i === parts.length - 1 ? { buttons: [{ type: "url", caption: m.cta || "تواصل معنا WhatsApp", url: m.wa }, ...(m.more || []).map((b) => ({ type: "url", caption: b.caption, url: b.url }))] } : {}) }));
  }
  return { version: "v2", content: { ...(ig ? { type: "instagram" } : {}), messages: messages.slice(0, 10), actions: [{ action: "set_field_value", field_name: FIELD, value: enc(r.state) }], quick_replies: [] } };
}

function plain(origin, r, before) { // تيك توك: لا أزرار روابط، فنكتب الرابط في سطر وحده
  const L = [];
  for (const m of r.out) {
    if (m.kit === 1) continue; // قائمة القطع مكتوبة في الرسالة نفسها
    if (m.kit) { L.push(m.hits.map((h, i) => `${m.labels[i]}${/^\d+$/.test(m.labels[i]) ? "." : ":"} ${cut(h.name, 70)}`).join("\n")); continue; }
    if (m.t === "cards") L.push(m.hits.map((h, i) => `${m.labels ? m.labels[i] + ": " : m.hits.length > 1 ? i + 1 + ". " : ""}${m.labels ? cut(h.name, 60) : h.name}\n${h.price_text}، ${h.stock_text}\n${h.url}`).join("\n\n"));
    else if (m.t === "order") { const o = before?.o || {}; L.push(m.text.replace("اضغط الزر", "اضغط الرابط") + "\n" + `${origin}/t/${enc([o.pid, o.qty || 1, o.name, o.phone, o.city, o.address, ...(o.more ? [o.more, o.kit ? 1 : 0] : [])])}`); }
    else L.push(m.text.replace(/اضغط الزر/g, "اضغط الرابط") + (m.wa ? `\n${m.quote ? `${origin}/q/${enc([...m.quote, "tiktok"])}` : m.ask ? `الموظف على واتساب:\n${origin}/w/${enc(m.ask)}` : `https://wa.me/${Nukhba.CONFIG.whatsapp}`}` : "") + (m.more || []).map((b) => `\nموقعنا:\n${b.url}`).join(""));
  }
  return { ok: true, reply: L.join("\n\n").slice(0, 1950), [FIELD]: enc(r.state) };
}

const json = (o, status = 200, by = "") => new Response(JSON.stringify(o), { status, headers: { "content-type": "application/json; charset=utf-8", "cache-control": "no-store", ...(by ? { "x-by": by } : {}) } });
const busy = (id) => { const now = Date.now(), a = (seen.get(id) || []).filter((t) => now - t < 60e3); a.push(now); seen.set(id, a); if (seen.size > 2000) seen.clear(); return a.length > 15; };

export default {
  async fetch(req, env) {
    const url = new URL(req.url), path = url.pathname, channel = SOURCE[url.searchParams.get("channel")] ? url.searchParams.get("channel") : path === "/text" ? "tiktok" : "facebook";
    try {
      if (path.startsWith("/w/")) {
        const [kind, what] = dec(path.slice(3)) || [], v = kind === "stock" ? (await load()).products.find((p) => String(p.id) === String(what)) : null;
        const text = String(what || "").replace(/[\u0000-\u001f]+/g, " ").slice(0, 160);
        return Response.redirect(v ? Brain.seek(SOURCE.tiktok, "stock", Nukhba.view(v)) : text && kind !== "stock" ? Brain.seek(SOURCE.tiktok, kind, text) : "https://wa.me/" + Nukhba.CONFIG.whatsapp, 302);
      }
      if (path.startsWith("/q/")) { const a = dec(path.slice(3)); return Response.redirect(Array.isArray(a) ? Brain.quote(await load(), a, SOURCE[a[7]] || "") : "https://wa.me/" + Nukhba.CONFIG.whatsapp, 302); }
      if (path.startsWith("/t/")) {
        const [pid, qty, name, phone, city, address, more, kit, from] = dec(path.slice(3)) || [], ix = await load();
        const r = Nukhba.order(ix.products, { product_id: pid, qty, name, phone, city, address, more, kit, source: SOURCE[from] || SOURCE.tiktok });
        return Response.redirect(r.ok ? r.wa_link : "https://wa.me/" + Nukhba.CONFIG.whatsapp, 302);
      }
      if (path !== "/mc" && path !== "/text") return json({ ok: true, service: "nukhba-assistant", v: "__V__" });
      if (req.method !== "POST") return json({ ok: false, error: "method" }, 405);
      const raw = await req.text(); if (raw.length > 60000) return json({ ok: false, error: "too_large" }, 413);
      const b = JSON.parse(raw), id = String(b.id || ""), ours = String(b.page_id || "").replace(/\D/g, "") === PAGE;
      const ix = await load(), before = dec(b.custom_fields?.[FIELD] ?? b[FIELD]);
      // الذكاء الاصطناعي لزبائن صفحتنا فقط، حتى لا يستهلك أحد الحصة المجانية
      const used = [];
      const r = await Brain.turn(ix, before, b.last_input_text ?? b.text ?? "", { source: SOURCE[channel], llm: ours && !busy(id) ? ai(env, used, url.searchParams.get("m") === "2" ? [...MODELS].reverse() : MODELS) : null, limit: LIMIT, detail, onError: (e) => console.log("ai", String(e?.message || e).slice(0, 120)) });
      return json(path === "/text" ? plain(url.origin, r, before) : block(channel, r, url.origin, before), 200, [r.by, ...used].join(" "));
    } catch (e) {
      console.log("error", String(e?.message || e).slice(0, 120));
      const text = "أهلاً بك في النخبة للإلكترونات. تعذّر عليّ البحث الآن، والموظف يخدمك على واتساب.", link = "https://wa.me/" + Nukhba.CONFIG.whatsapp;
      if (path === "/text") return json({ ok: false, reply: text + "\n" + link, [FIELD]: "" });
      return json({ version: "v2", content: { ...(channel === "instagram" ? { type: "instagram" } : {}), messages: [{ type: "text", text, buttons: [{ type: "url", caption: "تواصل معنا WhatsApp", url: link }] }], actions: [], quick_replies: [] } });
    }
  },
};
