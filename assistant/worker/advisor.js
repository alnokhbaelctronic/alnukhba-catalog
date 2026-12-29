// البائع الناصح: تجميعات كمبيوتر متوافقة حسب الميزانية، وملحقات تناسب الجهاز نفسه.
// كل قاعدة هنا حساب لا تخمين: الذكاء الاصطناعي يفهم الطلب فقط، وهذا الملف يختار القطع.
const Advisor = (() => {
  const N = Nukhba, F = N.fold;
  const names = new WeakMap(), kinds = new WeakMap(), nm = (p) => { let v = names.get(p); if (v === undefined) names.set(p, (v = F(p.name))); return v; }; // الاسم الموحّد يُحسب مرة واحدة
  const avail = (ix) => ix.items.filter((i) => i.p.stock === "available" && i.p.price > 1);

  // ---------------- الميزانية بكلام الزبون: «7500» و«7 الاف» و«عشرة الاف ونص» ----------------
  const NUM = { "الف": 1, "تلات": 3, "ثلاث": 3, "تلاته": 3, "ثلاثه": 3, "اربع": 4, "اربعه": 4, "خمس": 5, "خمسه": 5, "ست": 6, "سته": 6, "سبع": 7, "سبعه": 7, "تمن": 8, "ثمن": 8, "ثمانيه": 8, "تمانيه": 8, "ثمان": 8, "تسع": 9, "تسعه": 9, "عشر": 10, "عشره": 10, "احداش": 11, "حداش": 11, "اثناش": 12, "طناش": 12, "خمسطاش": 15, "خمسطاشر": 15, "عشرين": 20, "ثلاثين": 30, "تلاتين": 30 };
  const CARD = /^(1050|1060|1650|1660|2060|2070|2080|3050|3060|3070|3080|3090|4050|4060|4070|4080|4090|5050|5060|5070|5080|5090|6600|7600|9060|9070|1080|1440|2160|2024|2025|2026|2027)$/, CHIP = /^(7700|7800|5600|5700|5800|7500|9600|9700|9800)$/;
  function budgetIn(text) {
    const f = " " + F(text).replace(/(\d)[,،٬](?=\d{3})/g, "$1").replace(/([\u0621-\u064a])(\d)/g, "$1 $2").replace(/[^a-z0-9\u0621-\u064a. ]+/g, " ").replace(/\s+/g, " ") + " ";
    const half = / (الاف|الف|الفين) (و ?نص|و ?خمسميه)/.test(f) ? 500 : 0; let m;
    if ((m = / (?![1248] ?k )(\d{1,3}(?:\.\d)?) ?(الف|الاف|k) /.exec(f))) return Math.round(+m[1] * 1000) + half;
    if (/ الفين /.test(f)) return 2000 + half;
    if ((m = new RegExp(` (${Object.keys(NUM).filter((k) => k !== "الف").join("|")}) (الاف|الف) `).exec(f))) return NUM[m[1]] * 1000 + half;
    for (const x of f.matchAll(/ (\S+ )?(\d{3,6}) (\S+)?/g)) {
      const n = +x[2], before = (x[1] || "").trim(), after = x[3] || "", money = /^(دينار|دل|د\.ل|جنيه|د$)/.test(after) || /^(ب?ميزاني\S*|ب?حدود|تحت|لحد|حوالي|تقريبا|معايا|معاي|عندي|بسعر|خليها|ارفعها|نزلها|الي)$/.test(before);
      if (/^(rtx|gtx|rx|كرت|كارت|i\d|ryzen|رايزن|معالج|جيل)$/.test(before) || /^(ti|تي|super|سوبر|xt|جيجا|gb|w|واط|هرتز|hz)$/.test(after)) continue;
      if (n < 300 || (CARD.test(x[2]) && !money) || (CHIP.test(x[2]) && !money && !/^(ب|بـ|بي|في|تجميعه|كمبيوتر|جهاز)$/.test(before))) continue;
      return n;
    }
    return 0;
  }

  // ---------------- قطع الكمبيوتر ----------------
  // أداء الكرت النسبي، والمزود الذي توصي به الشركة، وما يناسبه
  const GPU = {
    gtx1650: [32, 450, "الألعاب الخفيفة بدقة 1080p"], rtx3050: [52, 550, "الألعاب بدقة 1080p وإعدادات متوسطة"], rtx3060: [78, 550, "الألعاب بدقة 1080p"],
    rtx5050: [88, 550, "الألعاب بدقة 1080p"], rtx4060: [100, 550, "الألعاب بدقة 1080p وإعدادات عالية"], rtx5060: [122, 550, "الألعاب بدقة 1080p وإعدادات عالية"], rtx4060ti: [120, 550, "الألعاب بدقة 1080p وإعدادات عالية"],
    rtx5060ti: [145, 600, "الألعاب بدقة 1440p"], rx7600: [98, 550, "الألعاب بدقة 1080p"], rx9060xt: [140, 600, "الألعاب بدقة 1440p"], rtx4070: [165, 650, "الألعاب بدقة 1440p"], rtx4070super: [190, 650, "الألعاب بدقة 1440p وإعدادات عالية"],
    rtx4070ti: [200, 700, "الألعاب بدقة 1440p وإعدادات عالية"], rtx4070tisuper: [220, 700, "الألعاب بدقة 1440p وحتى 4K"], rtx5070: [205, 650, "الألعاب بدقة 1440p وإعدادات عالية"], rtx5070ti: [245, 750, "الألعاب بدقة 1440p وحتى 4K"],
    rx7800xt: [185, 700, "الألعاب بدقة 1440p"], rx9070: [215, 650, "الألعاب بدقة 1440p"], rx9070xt: [240, 750, "الألعاب بدقة 1440p وحتى 4K"], rtx4080super: [265, 750, "الألعاب بدقة 4K"], rtx5080: [290, 850, "الألعاب بدقة 4K"], rtx5090: [400, 1000, "الألعاب بدقة 4K"],
  };
  // [أداء الألعاب، أداء العمل متعدد الأنوية]
  const CPU = { "12100": [62, 45], "13100": [64, 47], "14100": [66, 48], "12400": [78, 65], "13400": [84, 82], "14400": [86, 85], "14500": [92, 100], "13600": [115, 125], "14600": [118, 128], "12700": [105, 120], "13700": [125, 155], "14700": [132, 175], "13900": [136, 185], "14900": [140, 195], "5500": [66, 60], "5600": [82, 65], "5700": [90, 85], "5800": [95, 90], "7500": [104, 74], "7600": [108, 76], "7700": [118, 100], "7800": [160, 95], "7900": [122, 150], "7950": [130, 190], "8400": [75, 65], "8600": [85, 76], "9600": [118, 85], "9700": [126, 108], "9800": [180, 120], "9900": [130, 165], "9950": [138, 210] };
  const SOCKET = [[/\b[hbz](610|660|670|760|770|790|690)/, "LGA1700"], [/\b[hbz](810|860|890)/, "LGA1851"], [/\b[hbz](410|460|470|490|510|560|570|590)/, "LGA1200"], [/\b[abx](620|650|670|840|850|870)/, "AM5"], [/\b[abx](320|350|370|450|470|520|550|570)/, "AM4"]];

  // أقصى طول للكرت وارتفاع للمبرد (مم) كما في صفحات الكيسات. المجهول يُحسب صغيراً
  const CASE = [["sv01", 430, 181], ["view 270", 420, 180], ["dk415", 410, 165], ["h510", 381, 165], ["dy470", 410, 175], ["valor air", 335, 166], ["3509", 345, 155]];
  function part(i) { // نوع القطعة ومواصفاتها من اسمها. ما لا نفهمه لا يدخل تجميعة
    const f = nm(i.p).replace(/×/g, "x"), p = i.p; let m;
    if (i.laptop || /لابتوب|laptop|حاسوب|الكل في واحد|notebook|sodimm|خارجي|هاتف|لوحه مفاتيح/.test(f)) return null;
    if (/^(معالج|intel core|amd ryzen|ryzen)/.test(f)) {
      if ((m = /i([3579])[- ]?(1[0-9])(\d{3})([a-z]*)/.exec(f))) { const gen = +m[2], k = /k/.test(m[4]); return { t: "cpu", p, key: m[2] + m[3], tier: +m[1], brand: "intel", gen, socket: gen >= 12 ? "LGA1700" : "LGA1200", ig: !/f/.test(m[4]), heat: k && m[1] >= 7 ? 3 : k ? 2 : m[1] >= 7 ? 2 : 1, title: `Intel Core i${m[1]}-${m[2]}${m[3]}${m[4].toUpperCase()}` }; }
      if ((m = /ryzen ([3579]) (\d)(\d{3}) ?(x3d|xt|x|gt|g|f)?/.exec(f))) { const s = +m[2]; return { t: "cpu", p, key: m[2] + m[3], tier: +m[1], brand: "amd", gen: s, socket: s >= 7 ? "AM5" : "AM4", ig: s >= 7 ? m[4] !== "f" : m[4] === "g", heat: +m[1] >= 7 ? 2 : 1, title: `AMD Ryzen ${m[1]} ${m[2]}${m[3]}${(m[4] || "").toUpperCase()}` }; }
      return null;
    }
    if (/^(لوحه ام|مذربورد|motherboard)/.test(f)) {
      const s = SOCKET.find(([rx]) => rx.test(f)), d = /ddr5|\bd5\b/.test(f) ? 5 : /ddr4|\bd4\b/.test(f) ? 4 : 0; if (!s || !d) return null;
      const low = /\bh\d{3}/.test(f), top = /z\d{3}|x\d{3}|aorus|tuf|strix|tomahawk|mortar|steel|b760m-a|gaming plus/.test(f);
      return { t: "mobo", p, socket: s[1], ddr: d, atx: !/micro|مايكرو|m-atx|\b[habxz]\d{3}m|itx/.test(f), grade: low ? 1 : top ? 3 : 2 };
    }
    if (/^(رام|ram|كروشال|ذاكره|كينغستون|crucial)/.test(f) && (m = /ddr ?([45])/.exec(f)) && !/قرص|ssd/.test(f)) {
      const d = +m[1], k = /(\d{1,2}) ?x ?(\d{1,2})/.exec(f), g = /(\d{1,3}) ?(gb|جيجا)/.exec(f); if (!g && !k) return null;
      const gb = k ? +k[1] * +k[2] : +g[1]; return { t: "ram", p, ddr: d, gb, sticks: k ? Math.min(+k[1], +k[2]) : 1 };
    }
    if (/^(كرت شاشه|كارت شاشه|بطاقه رسوم|vga)/.test(f) && (m = /(rtx|gtx|rx) ?(\d{4}) ?(ti)?(?= |$|سعه)? ?(super|xt)?/.exec(f))) {
      const key = m[1] + m[2] + (m[3] || "") + (m[4] || ""), g = GPU[key]; if (!g) return null;
      const small = key === "rtx3050" && /6 ?(gb|جيجا)/.test(f); return { t: "gpu", p, key, score: small ? 42 : g[0], psu: g[1], res: g[2], title: `${m[1].toUpperCase()} ${m[2]}${m[3] ? " Ti" : ""}${m[4] ? (m[4] === "xt" ? " XT" : " Super") : ""}` };
    }
    if (/مزود طاقه|power supply/.test(f) && !/غطاء|هب|محول|usb|باوربانك/.test(f) && (m = /(\d{3,4}) ?(w\b|واط|وات)/.exec(f) || /قدره (\d{3,4})/.exec(f))) return { t: "psu", p, watt: +m[1] };
    if (/^(كيس|كيسه|هيكل) كمبيوتر/.test(f)) return { t: "case", p, atx: !/m-atx|micro-atx|مايكرو atx/.test(f), rad: /3509|sv01|3021|m711|dk415|valor air|view 270|dy470|a721/.test(f) ? 360 : 240, len: (CASE.find(([k]) => f.includes(k)) || [0, 300, 155])[1], h: (CASE.find(([k]) => f.includes(k)) || [0, 300, 155])[2], white: /ابيض|white/.test(f) };
    if (/(مبرد|cooler|liquid)/.test(f) && !/قرص|ssd|notebook/.test(f)) {
      if (/مايي|liquid|liquied|aio/.test(f)) { const r = /\b(360|280|240|120)/.exec(f.replace(/xiaolong pro 360/, "360")); return r ? { t: "cool", p, rad: +r[1], grade: +r[1] >= 360 ? 3 : 2 } : null; }
      return { t: "cool", p, rad: 0, grade: /6pdw|l4p120|ak620|assassin/.test(f) ? 2 : 1 };
    }
    if (/^(قرص|كينغستون|ليكسار|ssd|m\.2)/.test(f) && /ssd|nvme/.test(f) && !/extreme|expansion|passport|usb/.test(f) && (m = /(\d{1,4}) ?(tb|تيرا|gb|جيجا)/.exec(f))) return { t: "ssd", p, gb: +m[1] * (/tb|تيرا/.test(m[2]) ? 1000 : 1), nvme: /nvme|m\.2/.test(f) };
    return null;
  }
  const parts = (ix) => { if (ix.parts) return ix.parts; const g = { cpu: [], mobo: [], ram: [], gpu: [], psu: [], case: [], cool: [], ssd: [] }; for (const i of avail(ix)) { const x = part(i); if (x) g[x.t].push(x); } for (const k in g) g[k].sort((a, b) => a.p.price - b.p.price); return (ix.parts = g); };

  const LABEL = { cpu: "المعالج", mobo: "اللوحة الأم", ram: "الرام", gpu: "كرت الشاشة", ssd: "التخزين", psu: "مزود الطاقة", cool: "المبرد", case: "الكيس" };
  const SHOW = ["cpu", "gpu", "mobo", "ram", "ssd", "cool", "psu", "case"];
  const cpuScore = (c) => CPU[c.key] || (c.brand === "intel" ? [50 + c.tier * 9, 25 + c.tier * 14] : [70 + c.tier * 7, 40 + c.tier * 10]);

  function all(ix, o = {}) { // كل التجميعات المتوافقة، بأرخص قطعة تحقق الشرط في كل خانة
    const g = parts(ix), out = [], have = new Set(o.have || []), one = (x) => (x ? [x] : []);
    const rams = (ddr) => [16, 32].flatMap((gb) => { const c = []; for (const r of g.ram) if (r.ddr === ddr) { if (r.gb === gb) c.push({ r, q: 1 }); if (r.gb * 2 === gb && r.sticks === 1) c.push({ r, q: 2 }); } c.sort((a, b) => a.r.p.price * a.q - b.r.p.price * b.q); return one(c[0]).map((x) => ({ ...x, gb })); });
    const ssds = [480, 960].flatMap((n) => one(g.ssd.find((s) => s.gb >= n && s.nvme) || g.ssd.find((s) => s.gb >= n))).filter((s, i, a) => a.indexOf(s) === i);
    for (const c of g.cpu) {
      if (o.ig && !c.ig) continue; // بلا كرت شاشة: معالج برسومات مدمجة فقط
      if (o.cpu && !(o.cpu.brand ? c.brand === o.cpu.brand : c.tier === o.cpu.tier)) continue;
      const [cg, cw] = cpuScore(c);
      for (const ddr of [4, 5]) {
        const mb = g.mobo.find((m) => m.socket === c.socket && m.ddr === ddr && m.grade >= c.heat && !(m.grade === 1 && c.gen > 12)); if (!mb) continue; // H610 للجيل 12 فقط
        for (const cool of one(g.cool.find((x) => x.grade >= c.heat))) for (const r of rams(ddr)) for (const v of have.has("gpu") ? [null] : g.gpu) {
          if (v && o.gpu && v.key !== o.gpu) continue;
          if (v && o.res && !v.res.includes(o.res)) continue; // دقة اللعب التي طلبها
          if (v && v.score > cg * 1.35 * 1.95) continue; // كرت قوي مع معالج ضعيف يضيع مال الزبون
          const need = (v ? v.psu : 450) + (c.heat === 3 ? 100 : 0), ps = g.psu.find((x) => x.watt >= need); if (!ps && !have.has("psu")) continue;
          const fits = g.case.filter((x) => (x.atx || !mb.atx) && x.rad >= cool.rad && x.len >= (v && v.score >= 200 ? 345 : 0) && (cool.rad || cool.grade < 2 || x.h >= 160)), cs = (o.white && fits.find((x) => x.white)) || fits[0]; if (!cs && !have.has("case")) continue;
          for (const s of ssds) {
            const list = { cpu: [c, 1], mobo: [mb, 1], ram: [r.r, r.q], gpu: v && [v, 1], ssd: [s, 1], psu: ps && [ps, 1], cool: [cool, 1], case: cs && [cs, 1] };
            for (const h of have) list[h] = null;
            const total = SHOW.reduce((a, k) => a + (list[k] ? list[k][0].p.price * list[k][1] : 0), 0), gs = v ? v.score : 100;
            const perf = o.use === "work" ? (1 / (0.35 / gs + 0.65 / (cw * 1.1))) * (r.gb >= 32 ? 1.15 : 1) * (s.gb >= 960 ? 1.05 : 1) : (1 / (0.72 / gs + 0.28 / (cg * 1.35))) * (r.gb >= 32 ? 1.04 : 1) * (s.gb >= 960 ? 1.03 : 1);
            out.push({ list, total, perf, cpu: c, gpu: v, gb: r.gb });
          }
        }
      }
    }
    return out;
  }
  const best = (L) => { if (!L.length) return null; const top = Math.max(...L.map((x) => x.perf)); return L.filter((x) => x.perf >= top * 0.97).sort((a, b) => a.total - b.total)[0]; };

  function build(ix, o = {}) {
    const L = all(ix, o); if (!L.length) { // الكرت المطلوب غير متوفر: أقرب كرت في الأداء من المتوفر
      const w = o.gpu && GPU[o.gpu], near = w && parts(ix).gpu.filter((g) => g.key !== o.gpu && (o.use === "work" || g.score >= 40)).sort((a, b) => (b.key.startsWith(o.gpu) - a.key.startsWith(o.gpu)) || Math.abs(a.score - w[0]) - Math.abs(b.score - w[0]) || a.p.price - b.p.price)[0];
      return { none: true, wanted: !!(o.gpu || o.cpu), near };
    }
    const min = L.reduce((a, b) => (b.total < a.total ? b : a)), max = best(L);
    if (!o.budget) return { ask: true, min, max };
    const fit = L.filter((x) => x.total <= o.budget); if (!fit.length) return { short: min.total - o.budget, min };
    let k = best(fit);
    if (k.list.ssd?.[0].gb < 960) k = fit.find((x) => x.cpu === k.cpu && x.gpu === k.gpu && x.gb === k.gb && x.list.mobo?.[0] === k.list.mobo?.[0] && x.list.ssd[0].gb >= 960) || k; // جهاز قوي يستحق تخزيناً أكبر إن سمحت الميزانية
    // خطوة أعلى تستحق: أداء أعلى بوضوح مقابل زيادة معقولة. وخطوة أقل: توفير واضح
    const up = L.filter((x) => x.total > o.budget && x.total <= Math.max(o.budget * 1.35, o.budget + 1500) && x.perf >= k.perf * 1.08).sort((a, b) => b.perf / b.total - a.perf / a.total)[0] || null;
    const down = best(L.filter((x) => x.total <= k.total * 0.9)) || null;
    return { kit: k, up, down, min, top: k.total >= max.total * 0.999 || k.perf >= max.perf * 0.99 };
  }
  const items = (k) => SHOW.filter((t) => k.list[t]).map((t) => ({ t, label: LABEL[t], p: k.list[t][0].p, q: k.list[t][1], title: titleOf(t, k.list[t][0], k.list[t][1]) }));
  const titleOf = (t, x, q) => x.title || (t === "ram" ? `${x.gb * q} جيجا DDR${x.ddr}${q * x.sticks > 1 ? ` (${q * x.sticks}×${(x.gb * q) / (q * x.sticks)})` : ""}` : t === "ssd" ? `${x.gb >= 1000 ? x.gb / 1000 + " تيرا" : x.gb + " جيجا"} SSD${x.nvme ? " NVMe" : ""}` : t === "psu" ? `${x.watt} واط` : t === "cool" ? (x.rad ? `مائي ${x.rad} مم` : "هوائي") : short(x.p));
  const short = (p) => p.name.replace(/^(معالج|لوحة أم|مذربورد|كرت شاشة|بطاقة رسومات|VGA|مزود طاقة|كيسة? كمبيوتر|هيكل كمبيوتر|مبرد معالج|مبرد|قرص تخزين|قرص SSD من|ذاكرة|رام|RAM)\s+/i, "").split(/ - |،|\(|  /)[0].trim().replace(/^(.{40,52})(?= ).*$/, "$1").replace(/( (و|من|مع|في|بـ|ب|إلى|بباب|يفتح|جانبي\S*|بواجهة|بقياس|سعة|مايكرو|و?\d))+$/, "");

  // «عندي كرت» و«بدون كيسة» و«بكرت 4060» و«مونتاج»
  const PW = [["gpu", /كرت|كارت|gpu|vga/], ["case", /كيس|صندوق|هيكل/], ["ram", /رام|ram/], ["ssd", /هارد|ssd|تخزين|قرص/], ["psu", /باور|مزود|psu/], ["cpu", /معالج|بروسيسور|cpu/], ["mobo", /لوحه ام|مذر|بورده/], ["cool", /مبرد|كولر/]];
  const resIn = (f) => (/(^| )(4k|2160p?|uhd|فور كي)( |$)/.test(f) ? "4K" : /(^| )(2k|1440p?|qhd|تو كي)( |$)/.test(f) ? "1440p" : "");
  function wishes(text, prev = {}) {
    const f = " " + F(text).replace(/[؟?!.,،]+/g, " ").replace(/\s+/g, " ") + " ", o = { ...prev }, b = budgetIn(text); let m;
    delete o.ids; if (b) o.budget = b;
    if (/مونتاج|تصميم|رندر|برمجه|اوتوكاد|autocad|فوتوشوب|بريمير|بلندر|عمل|شغل|هندسه|مكتبي/.test(f) && !/العاب|قيمنق|جيمنج|gaming/.test(f)) o.use = "work"; else if (/العاب|قيمنق|جيمنج|قيمينق|gaming|نلعب|ببجي|فورتنايت|gta/.test(f)) o.use = "gaming";
    for (const x of f.matchAll(/ (?:عندي|معاي|معايا|بدون|بلا|من غير|موجود عندي|ما نبيش|ما نحتاجش) (.{2,45})/g)) for (const [k, rx] of PW) if (rx.test(x[1]) && !/ميزاني/.test(x[1].slice(0, 12))) { o.have = [...new Set([...(o.have || []), k])]; if (k === "gpu" && !/عندي|معاي|موجود/.test(x[0])) o.ig = 1; }
    if ((m = /(?:(rtx|gtx|rx|كرت|كارت|شاشه|ب) ?)?(\d{4}) ?(ti|تي اي|تي)? ?(super|سوبر|xt)?(?= )/.exec(f)) || /\d{4}/.test(f)) for (const x of f.matchAll(/(\d{4}) ?(ti|تي اي|تي)? ?(super|سوبر|xt)?(?= )/g)) { if (+x[1] === b) continue; const s = x[1] + (x[2] ? "ti" : "") + (x[3] ? (x[3] === "xt" ? "xt" : "super") : ""), k = ["rtx", "rx", "gtx"].map((a) => a + s).find((a) => GPU[a]); if (k) o.gpu = k; }
    if ((m = / (?:core )?i([3579])( |-)/.exec(f))) o.cpu = { tier: +m[1] }; else if (/ryzen|رايزن| amd | اي ام دي /.test(f)) o.cpu = { brand: "amd" }; else if (/ intel | انتل /.test(f)) o.cpu = { brand: "intel" };
    if (/ابيض|بيضاء|وايت|white/.test(f)) o.white = 1;
    if (resIn(f)) o.res = resIn(f);
    return o;
  }

  // ---------------- ملحقات تناسب الجهاز نفسه ----------------
  function models(name) { // «آيفون 16 برو / برو ماكس» ← i16pro و i16promax
    const f = F(name).replace(/pro max/g, "promax").replace(/برو ماكس/g, "promax").replace(/برو/g, "pro").replace(/بلس/g, "plus").replace(/الترا/g, "ultra").replace(/(^| )اير(?= |$)/g, "$1air"), out = new Set(); let m;
    const rx = /(?:ايفون|iphone) ?(\d{2}(?: ?\/ ?\d{2})*) ?((?:promax|pro|plus|air|e(?= |$))(?: ?\/ ?(?:promax|pro|plus))*)?/g;
    while ((m = rx.exec(f))) for (const n of m[1].split("/")) for (const v of (m[2] || "").split("/")) out.add("i" + n.trim() + v.trim());
    for (const x of f.matchAll(/(?:^| )(?:ل|لل)?(s2\d) ?(ultra|plus|fe)?(?= |$)/g)) out.add(x[1] + (x[2] || ""));
    const sx = /(?:سامسونج|samsung|galaxy|جالاكسي) ?(?:galaxy|جالاكسي)? ?((?:s|a|m)\d{2,3}(?: ?\/ ?s?\d{2})*|z ?(?:fold|flip) ?\d) ?(ultra|plus|fe)?/g;
    while ((m = sx.exec(f))) { const h = m[1][0]; for (const n of m[1].replace(/ /g, "").split("/")) { let k = /^[a-z]/.test(n) ? n : h + n; k = k.replace(/^a(\d{2})6$/, "a$1"); out.add(k + (m[2] || "")); } }
    return out;
  }
  // «i17promax» ← «آيفون 17 برو ماكس»
  const modelName = (k) => { const m = /^i(\d{2})(.*)$/.exec(k); if (m) return `آيفون ${m[1]}${{ promax: " برو ماكس", pro: " برو", plus: " بلس", air: " إير", e: "e" }[m[2]] || ""}`; const s = /^([asm]\d+|z(?:fold|flip)\d)(.*)$/.exec(k); return s ? `سامسونج ${s[1].toUpperCase().replace("ZFOLD", "Z Fold").replace("ZFLIP", "Z Flip")}${{ ultra: " Ultra", plus: " Plus", fe: " FE" }[s[2]] || ""}` : k; };
  const has = (a, b) => { for (const x of a) if (b.has(x)) return true; return false; };
  const inch = (s) => { const m = /(\d{2}(?:\.\d)?) ?(?:بوصه|"|”|inch|'')/.exec(F(s).replace(/″/g, '"')); return m ? +m[1] : 0; };
  function kindOf(p) { let v = kinds.get(p); if (v === undefined) kinds.set(p, (v = kind0(p))); return v; }
  function kind0(p) {
    const f = nm(p);
    if (/كفر|جراب|واقي|حمايه|زجاج|حامل|شاحن|كابل|محول|سماع|airpods|homepod|ساعه|watch|لعبه|يد تحكم|حقيبه|شنطه|حبر|خرطوشه|قلم|لوحه مفاتيح|case|glass|buds|hybrid|halo|coehl|protect|حلقه/.test(f.slice(0, 60))) return "";
    if (/ايباد|ipad|tab |تابلت|\bpad\b|باد (برو|se|\d)/.test(f) && !/باد سليم|ideapad/.test(f)) return "tablet";
    if (/ايفون|iphone/.test(f)) return p.price >= 1500 ? "iphone" : "";
    if (/(laptop|لابتوب|notebook|loq|vivobook|ideapad|ايديا باد|macbook|ماك بوك|thinkpad|omen|victus|nitro|aspire|yoga|xps|tuf gaming f|tuf gaming a|expertbook)/.test(f) && p.price >= 1500 && !/شاشه (lg|hp)|aio|الكل في/.test(f)) return "laptop";
    if (/(هاتف|سامسونج|samsung|galaxy|redmi|ريدمي|honor|هونر|poco|بوكو|xiaomi|شاومي|motorola)/.test(f) && /(\d ?gb|جيجا|\/\d+|\+\d+)/.test(f) && p.price >= 300 && !/tv|laptop|لابتوب/.test(f)) return "phone";
    if (p.price >= 900 && /^(هاتف|سامسونج|samsung|galaxy|هونر|honor|ريدمي|redmi|شاومي|xiaomi|poco)/.test(f) && models(p.name).size) return "phone";
    if (/portal/.test(f)) return "";
    if (/(playstation|بلايستيشن).*4( |$)/.test(f) && p.price >= 1500) return "ps4";
    if (/(playstation|بلايستيشن|بلاي ستيشن).*(جهاز|digital|سليم|slim|pro)|جهاز (playstation|بلايستيشن)/.test(f) && p.price >= 1500) return "ps5";
    if (/جهاز xbox/.test(f)) return "xbox";
    if (/تلفزيون|^tcl|^mi tv/.test(f) && p.price >= 500) return "tv";
    return "";
  }
  function fit(ix, p, need = "") { // قائمة [اسم الملحق، المنتج]، المتوفر فقط وبسعر معقول للجهاز
    const A = avail(ix), k = kindOf(p), mk = models(p.name), out = [], f = nm(p);
    const mid = (L) => { L.sort((a, b) => a.p.price - b.p.price); return L[Math.floor((L.length - 1) * (p.price >= 5000 ? 0.45 : 0.2))]; };
    const put = (key, label, rx, ok = () => true, pickLow = false) => { if (need && need !== key) return; const L = A.filter((i) => { const n = nm(i.p); return rx.test(n) && i.p.id !== p.id && ok(n, i); }), x = pickLow ? L.sort((a, b) => a.p.price - b.p.price)[0] : mid(L); if (x && !out.some((o) => o[1].id === x.p.id)) out.push([label, x.p]); };
    const same = (n, i) => has(mk, models(i.p.name));
    if (k === "iphone" || k === "phone") {
      const n = +(/i(\d{2})/.exec([...mk].join(" ")) || [])[1] || 0, sam = /samsung|سامسونج|galaxy/.test(f);
      if (k === "iphone") put("charger", "شاحن أصلي", /محول طاقه (ابل|apple).*20/, () => true, true); else if (sam) put("charger", "شاحن أصلي", /محول سامسونج/, () => true, true); else put("charger", "شاحن سريع", /^شاحن .*(3\d|4\d|65|67) ?(w|واط)/, (x) => !/سياره|lightning|لاسلكي/.test(x), true);
      if (need === "charger") { put("charger", "شاحن مع كابله، أوفر", k === "iphone" && n && n < 15 ? /شاحن.*اوروبي.*c (الي|to) l/ : k === "iphone" ? /شاحن.*اوروبي.*c (الي|to) c/ : /شاحن.*(45|35) ?(w|واط).*(كابل|cable)|45w.*(cable|كابل)/, (x) => !/سياره/.test(x), true); need = "cable"; put("cable", "كابل شحن", k === "iphone" && n && n < 15 ? /كابل.*(usb-c|type-c) ?(الي|to) ?lightning/ : /(كابل|cable).*(type-c|usb-c) ?(الي|to) ?(type-c|usb-c)/, (x) => !/audio|3\.5|hdmi|شبكه|displayport/.test(x), true); return out; }
      if (mk.size) { put("case", "كفر", /كفر|جراب|case|skin|hybrid|coehl/, (x, i) => same(x, i) && !/عدسه|شاشه/.test(x)); put("protector", "حماية شاشة", /(واقي شاشه|زجاج|glass)/, (x, i) => same(x, i) && !/عدسه/.test(x)); }
      if (need === "cable" || !sam) put("cable", "كابل شحن", k === "iphone" && n && n < 15 ? /كابل.*(usb-c|type-c) ?(الي|to) ?lightning/ : sam ? /كابل سامسونج.*type-c.*type-c/ : /(كابل|cable).*(type-c|usb-c) ?(الي|to) ?(type-c|usb-c)/, (x) => !/audio|3\.5|hdmi|شبكه|displayport/.test(x), true);
      put("powerbank", "باور بانك", /باور ?بانك|powerbank/, (x) => /10000|5000|20000|10k/.test(x) && (k !== "iphone" || n < 12 || /mag|لاسلكي|مغناطيس/.test(x) || need === "powerbank"));
      put("headphone", "سماعة", k === "iphone" ? /airpods/ : /سماع.*(لاسلكي|بلوتوث)|earbuds|wireless earphones/, (x) => !/كفر|جراب|gaming|العاب/.test(x));
    } else if (k === "tablet") {
      if (/ايباد|ipad/.test(f)) { put("charger", "شاحن أصلي", /محول طاقه (ابل|apple).*20/, () => true, true); put("pen", "قلم", /^قلم .*(ايباد|ipad|لمس|رقمي|stylus|pencil)|قلم (porodo|green)/, (x) => !/ترجمه/.test(x)); }
      else put("charger", "شاحن", /محول سامسونج|^شاحن .*(3\d|4\d|65) ?(w|واط)/, (x) => !/سياره|lightning/.test(x), true);
      put("headphone", "سماعة", /سماع.*لاسلكي|earbuds/, (x) => !/العاب|gaming/.test(x));
    } else if (k === "laptop") {
      const s = inch(p.name) || 15.6;
      put("bag", "حقيبة", /حقيبه|شنطه|جراب لابتوب/, (x, i) => { const b = inch(i.p.name); return b >= s - 0.1 && b <= s + 2; });
      put("mouse", "ماوس لاسلكي", /(ماوس|فاره|mouse).*(لاسلكي|wireless)/, (x) => !/باد|pad|لوحه|طقم/.test(x));
      if (/rtx|gaming|قيمنق|العاب|legion|loq|tuf|omen|victus|nitro|predator/.test(f)) put("cooler", "قاعدة تبريد", /notebook cooler|حامل لابتوب.*تبريد|حامل تبريد/, (x) => !/xbox|ps5|بلايستيشن/.test(x)); else put("holder", "حامل", /^حامل لابتوب/);
      put("adapter", "هب USB-C", /(^هب|hub|محطه توصيل).*(usb|type)/, () => true, true);
    } else if (k === "ps4") { put("controller", "يد إضافية", /(يد تحكم|dualshock).*ps4|dualshock/); put("headphone", "سماعة ألعاب", /سماع.*العاب|gaming headset/); }
    else if (k === "ps5") {
      put("controller", "يد إضافية", /(يد تحكم|dualsense|controller).*(ps5|dualsense|بلايستيشن 5)|dualsense/, (x) => !/شاحن|قاعده|زناد|باقه|كفر|حامل/.test(x));
      put("game", "لعبة", /^لعبه .*(بلايستيشن 5|ps5)/); put("headphone", "سماعة ألعاب", /سماع.*العاب|gaming headset/, (x) => !/laptop/.test(x)); put("charger", "قاعدة شحن لليد", /(شحن|شاحن|charg).*(dualsense|ps5)/, (x) => !/xbox|كابل/.test(x), true);
    } else if (k === "xbox") { put("controller", "يد تحكم", /(يد|controller).*xbox/); put("headphone", "سماعة ألعاب", /سماع.*العاب|gaming headset/); }
    else if (k === "tv") put("cable", "كابل HDMI", /كابل.*hdmi/, (x) => !/محول|type-c|usb-c|micro|mini/.test(x), true);
    return out.slice(0, 4);
  }
  // «نبي سماعة» و«هاتف بألف»: المنتجات التي هي من النوع نفسه فعلاً، لا ملحقاته
  const isMonitor = (n, p) => /شاشه|monitor/.test(n) && /\d ?(hz|هرتز)|monitor|شاشه (العاب|hp|lenovo|dell|lg|samsung|سامسونج)/.test(n) && !/luma|car play|لابتوب|laptop|aio|^جهاز|^هاتف|محمول|تلفزيون|tv/.test(n) && p.price >= 500;
  const SPK = /flip|charge \d|jbl go|go \d|boombox|partybox|مكبر|speaker|clip|grip|xtreme|سبيكر|homepod|المحموله|party/, ACC = /حامل|كفر|جراب|غطاء|محول|حافظه|adapter|splitter|موزع|واقي|حمايه|ميكروفون|تنظيف|استبدال/;
  const TYPE = {
    phone: (n, p) => ["phone", "iphone"].includes(kindOf(p)), laptop: (n, p) => kindOf(p) === "laptop", tablet: (n, p) => kindOf(p) === "tablet", monitor: isMonitor,
    tv: (n, p) => /(^تلفزيون|^tcl|tv \d{2}|\d{2}.*tv)/.test(n) && !/ktv|speaker|ستيك|stick|box|حامل|ريموت|portable|محمول|mah/.test(n) && p.price >= 500,
    headphone: (n, p) => /سماع|earbud|earphone|headphone|headset|airpods|buds/.test(n) && !SPK.test(n) && !ACC.test(n) && p.price >= 25, speaker: (n) => SPK.test(n) && /سماع|مكبر|speaker|سبيكر|jbl|homepod/.test(n) && !/^لوح|^جهاز|earbud|freeclip|حامل|كفر|حقيبه|car|سياره|ميكروفون/.test(n),
    charger: (n) => /^شاحن|^محول (سامسونج|طاقه (ابل|ugreen|powerology))|charger/.test(n) && !/سياره|car |لاسلكي|wireless|كاميرا|ساعه|لابتوب|بطاريات|مغناطيس/.test(n), powerbank: (n) => /باور ?بانك|power ?bank/.test(n) && !/كفر|حامل/.test(n),
    watch: (n, p) => /^(ساعه|apple watch|samsung.*watch|smart ?watch|kies|.{0,20}smart ?watch)/.test(n) && !/شاحن|سوار ل|حائط|منبه/.test(n) && p.price >= 80, keyboard: (n) => /لوحه مفاتيح|keyboard/.test(n) && !/^ريموت|ايباد|ipad|كفر|غطاء|levelo|laptop|aio|intel core|ideacentre/.test(n), mouse: (n) => /^(ماوس|فاره)|gaming mouse|wireless mouse|optical mouse/.test(n) && !/باد|pad|لوحه|طقم|combo/.test(n),
    printer: (n, p) => /^(طابعه|printer|.*laserjet|.*smart tank)/.test(n) && !/باركود|barcode|حراري|ايصال|xprinter|اكسبرنتر|حبر ل|خرطوشه/.test(n) && p.price >= 400, router: (n) => /راوتر|router|mifi/.test(n) && !/حامل/.test(n), camera: (n) => /^كاميرا|camera/.test(n) && !/حامل|حقيبه|عدسه|حمايه|واقي|protect/.test(n), bag: (n) => /^(حقيبه|شنطه|حقيبه ظهر)|backpack/.test(n) && !/سياره|بلايستيشن|playstation|ps5|مستحضرات/.test(n),
  };
  for (const t of ["gpu", "cpu", "ram", "ssd"]) TYPE[t] = (n, p) => part({ p })?.t === t;
  TYPE.powerstation = (n) => /محطه طاقه|power station|portable (power )?generator|solar portable|generator \d+w/.test(n);
  TYPE.sport = (n, p) => TYPE.headphone(n, p) && /earbud|buds|true wireless|half-in-ear|لاسلكيه تماما|(anc|enc).*لاسلكي/.test(n) && !/hyperx|gaming|العاب|over-ear|تنظيف|(^| )wired|(^| )سلكيه/.test(n) && p.price >= 90; // للجري والنادي
  const type = (ix, k) => { const c = ix.types || (ix.types = {}); return c[k] || (c[k] = type0(ix, k)); };
  const type0 = (ix, k) => (TYPE[k] ? avail(ix).filter((i) => TYPE[k](nm(i.p), i.p)).map((i) => i.p).sort((a, b) => a.price - b.price) : []);
  // شاشة وكيبورد وماوس مع التجميعة
  function desk(ix, total = 8000) {
    const A = avail(ix), pick = (rx, no, lo, hi) => { const L = A.filter((i) => { const n = nm(i.p); return rx.test(n) && !no.test(n) && i.p.price >= lo && i.p.price <= hi; }).sort((a, b) => a.p.price - b.p.price); return L[Math.floor((L.length - 1) * (total >= 11000 ? 0.5 : 0.25))]?.p; };
    const S = type(ix, "monitor"), screen = [...S].reverse().find((p) => p.price <= total * 0.19) || S[0];
    return [["شاشة", screen], ["لوحة مفاتيح", pick(/لوحه مفاتيح|keyboard/, /ماوس|فاره|طقم|ايباد|كفر|غطاء/, 80, 600)], ["ماوس", pick(/ماوس|فاره|gaming mouse/, /باد|سجاده|لوحه|طقم|pad/, 40, 350)], ["سماعة ألعاب", pick(/سماع.*العاب|gaming headset/, /حامل/, 70, 500)]].filter((x) => x[1]);
  }

  const nameOf = (p) => { const x = part({ p }), n = short(p); return `${x && LABEL[x.t] ? LABEL[x.t] + ": " : ""}${n}${x?.t === "ssd" ? `، ${x.gb >= 1000 ? x.gb / 1000 + " تيرا" : x.gb + " جيجا"}` : ""}`; };
  const labelOf = (p) => { const x = part({ p }); return x && LABEL[x.t] ? `${LABEL[x.t]}: ${x.title || short(p)}` : short(p); };

  return { type, TYPE, resIn, modelName, labelOf, nameOf, budgetIn, build, items, short, wishes, fit, desk, models, kindOf, part, parts, all, GPU, LABEL };
})();
