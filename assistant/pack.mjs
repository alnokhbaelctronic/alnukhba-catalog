// يُشغَّل بعد تحديث الكتالوج: node pack.mjs v1/catalog.json v1/assistant.json
import fs from "fs";
const N = new Function(fs.readFileSync(new URL("./core.js", import.meta.url), "utf8") + ";return Nukhba")();
const [src, out] = process.argv.slice(2), d = JSON.parse(fs.readFileSync(src, "utf8"));
const r = N.pack(d.products, d.built_at);
if (r.items.length < d.products.length * 0.8) throw new Error("index too small, not written");
fs.writeFileSync(out, JSON.stringify(r)); console.log("items", r.items.length);
