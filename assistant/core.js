// محرّك مساعد «النخبة للإلكترونات»: بحث في الكتالوج، تقدير الشحن، ورسالة الطلب. قراءة فقط.
const Nukhba = (() => {
  const CONFIG = {
    store: "النخبة للإلكترونات",
    site: "https://www.alnukhbastore.com/ar/shop/",
    whatsapp: "218920570666",
    hideAtOrBelow: 1,          // أسعار مؤقتة: لا تُعرض (نفس قاعدة التطبيق)
    hideAbove: 60000,
    // يبقى الترويج للتطبيق صامتاً حتى يوضع هنا رابط حقيقي بعد النشر
    app: { name: "NE STORE", android: "", ios: "" },
  };

  const SHIPPING = [
    [20, 30, "امساعد,البردي,درنة,القبة,سوسة,شحات,البيضاء"],
    [25, 35, "المرج,بنغازي,إجدابيا"],
    [30, 40, "قمينس,البريقة"],
    [35, 45, "جالو,أوجلة"],
    [35, 50, "سرت"],
    [40, 50, "مصراتة,زليتن,الخمس,مسلاتة,ترهونة,بني وليد,طرابلس,جنزور,الزاوية"],
    [40, 55, "هون,ودان,سوكنة,صرمان,صبراتة"],
    [45, 55, "العجيلات,زوارة,غريان"],
    [45, 60, "يفرن,الرجبان,الزنتان"],
    [45, 65, "الكفرة"],
    [50, 65, "نالوت,براك الشاطئ,سبها"],
    [55, 70, "أوباري,مرزق"],
    [60, 75, "غدامس,غات"],
  ];

  // كلمات الزبون ← الكلمة الموحّدة. الجمل أولاً ثم الكلمات المفردة.
  const PHRASES = [
    ["ps5", "playstation 5"], ["ps4", "playstation 4"], ["جي بي ال", "jbl"], ["بلاي ستيشن", "playstation"], ["بلي ستيشن", "playstation"],
    ["باور بانك", "powerbank"], ["power bank", "powerbank"], ["بور بانك", "powerbank"], ["شاحن متنقل", "powerbank"], ["بنك طاقه", "powerbank"],
    ["اتش بي", "hp"], ["تي بي لينك", "tplink"], ["tp link", "tplink"], ["d link", "dlink"], ["دي لينك", "dlink"],
    ["جرين لايون", "greenlion"], ["جرين ليون", "greenlion"], ["قرين ليون", "greenlion"], ["قرين لاين", "greenlion"], ["جرين لاين", "greenlion"], ["green lion", "greenlion"],
    ["تي سي ال", "tcl"], ["ام اس اي", "msi"], ["دارك فلاش", "darkflash"], ["attack shark", "attackshark"],
    ["اكس بوكس", "xbox"], ["ال جي", "lg"], ["كرت شاشه", "gpu"], ["كارت شاشه", "gpu"], ["graphics card", "gpu"], ["بطاقه شاشه", "gpu"], ["بطاقه رسوميات", "gpu"],
    ["type c", "typec"], ["تايب سي", "typec"], ["usb c", "typec"], ["يو اس بي", "usb"], ["واي فاي", "wifi"], ["wi fi", "wifi"],
    ["فلاش ميموري", "flash"], ["فلاش ميموري", "flash"], ["واقيه عدسه", "protector"], ["حاميه عدسه", "protector"], ["يد تحكم", "controller"], ["وحده تحكم", "controller"], ["يد العاب", "controller"], ["يد بلايستيشن", "controller playstation"],
    ["pro max", "promax"], ["برو ماكس", "promax"], ["لوحه مفاتيح", "keyboard"], ["لوحه المفاتيح", "keyboard"], ["كي بورد", "keyboard"],
    ["airpods", "airpods"], ["اير بودز", "airpods"], ["ايربودز", "airpods"], ["سماعه راس", "headphone"], ["سماعات راس", "headphone"],
    ["مكبر صوت", "speaker"], ["ساعه ذكيه", "watch"], ["ساعات ذكيه", "watch"], ["smart watch", "watch"], ["smart watches", "watch"], ["مضخم صوت", "speaker"], ["قرص ssd", "ssd"], ["نينتندو سويتش", "nintendo switch"],
    ["عندكم", " "], ["لو سمحت", " "], ["السلام عليكم", " "], ["من فضلك", " "], ["صباح الخير", " "], ["مساء الخير", " "],
  ];
  const WORDS = {
    iphone: "ايفون ايفن اي فون ايفونات", ipad: "ايبادات ايباد", macbook: "ماكبوك", apple: "ابل", samsung: "سامسونج سامسونغ سمسونق سامسنج", galaxy: "جالاكسي قالاكسي جلاكسي",
    playstation: "بلايستيشن بلايستشن سوني5", controller: "دراع ذراع يده جيمباد dualsense gamepad joystick كنترول", nintendo: "نينتندو ننتندو", switch: "سويتش سويتشر",
    headphone: "سماعه سماعات هيدفون headphones headset earbuds earphones earphone headphones headsets هيدسيت", speaker: "سبيكر speakers مكبر سبيكرات",
    charger: "شاحن شواحن راس رأس chargers فيشه", cable: "كابل كيبل سلك وصله cables كوابل كيابل", powerbank: "باوربانكات باوربانك باوربنك",
    adapter: "محول محولات hub adaptor", case: "كفر جراب كفرات غلاف cover cases جرابات كفرة", protector: "واقي لاصقه حمايه لاصق اسكرينه protection", holder: "حامل ستاند stand mount holders",
    laptop: "لابتوب لاب لابتوبات notebook laptops لابتوبي", pc: "كمبيوتر كومبيوتر", monitor: "شاشه شاشات monitors", tv: "تلفزيون تلفاز تلفزيونات تليفزيون",
    mouse: "ماوس فاره ماوسات", keyboard: "كيبورد كيبوردات", ram: "رام رامات ذاكره", ssd: "هارد", gpu: "graphics geforce radeon", cpu: "معالج processor معالجات",
    watch: "ساعه ساعات smartwatch", bag: "حقيبه شنطه شنط شنطات حقائب حقايب backpack", printer: "طابعه طابعات", ink: "حبر toner احبار", camera: "كاميرا كاميرات", router: "راوتر راوترات راوترز مودمات مودم",
    flash: "فلاش فلاشه فلاشات", tablet: "تابلت تابلتات pad لوحي", phone: "هاتف تلفونات موبايلات نقال موبايل جوال تلفون هواتف نقالات", game: "لعبه", gaming: "العاب جيمنج قيمنق للالعاب", chair: "كرسي كراسي", wheel: "مقود دركسون",
    black: "اسود سوداء سودا", white: "ابيض بيضاء بيضا", blue: "ازرق زرقاء", grey: "رمادي gray رماديه", red: "احمر حمراء", green: "اخضر خضراء", purple: "بنفسجي", gold: "ذهبي", silver: "فضي", pink: "وردي", orange: "برتقالي",
    wireless: "لاسلكي لاسلكيه بلوتوث bluetooth", wired: "سلكي سلكيه", ultra: "الترا", pro: "برو", max: "ماكس", plus: "بلس", mini: "ميني", air: "اير",
    ugreen: "يوجرين يوغرين يوقرين", porodo: "بورودو برودو", powerology: "باورولوجي", bwoo: "وايوو", anker: "انكر", promate: "بروميت", fantech: "فانتك فانتيك", logitech: "لوجيتك لوجيتيك لوجتك", lenovo: "لينوفو لنوفو",
    asus: "اسوس ايسوس", honor: "هونر", huawei: "هواوي", xiaomi: "شاومي شياومي", redmi: "ريدمي", intel: "انتل", canon: "كانون", epson: "ابسون", sony: "سوني", dell: "ديل", acer: "ايسر", poco: "بوكو", sandisk: "سانديسك", kingston: "كينغستون كينجستون", hyperx: "هايبراكس", meta: "ميتا",
    legion: "ليجن", core: "كور", generator: "مولد", massager: "مساج", light: "اضاءه", fan: "مروحه", cooler: "مبرد", magsafe: "ماجسيف ماقسيف", glass: "زجاجي زجاج tempered", used: "مستعمل",
  };
  const STOP = new Set("وقداش وكم وبكم وشن ب بـ كاميرته كاميرتها حلوه تزيد لا جامعه الجامعه للجامعه كليه الكليه للكليه مدرسه المدرسه للمدرسه استخدام للاستخدام استعمال للاستعمال شخصي للاستعمال يومي بميزانيه بميزانيتي بكم كم قداش سعر السعر اسعار الاسعار ثمن متوفر متوفره متوفرات موجود موجوده فيه فما هل في من مع على الى او و عن يا نبي ابي ابغي اريد اريده نريد ابحث بغيت عندك عندكم لديكم توا الان انا انت هذا هذه ذا هادي هادا شن شنو ما ماهو هو هي ممكن رجاء شكرا لي لنا اي أي كل حق متاع تبع عادي احسن افضل ارخص اغلي اغلى رخيص نوع انواع حاجه حاجه شي شيء منتج منتجات the a an of for with to is do you have price how much and in دينار دل تحت اقل حدود ميزانيه بميزانيه لحد حتي سلام اهلا مرحبا اخي اخوي صورة صور رابط لون الي سعره سعرها نسال اسال كويس كويسه مليح مليحه باهي باهيه حلو حلوه جيد جيده ممتاز للدراسه دراسه للجامعه للعمل والله حاب حابه شوف نشوف يوجد فيها عليه عليها معاه".split(" "));
  // ملحقات: لا تظهر قبل الجهاز نفسه إلا إذا طلبها الزبون
  const ACCESSORY = new Set(["case", "protector", "glass", "cable", "charger", "adapter", "holder", "bag", "ink", "powerbank", "cooler", "controller", "game", "flash", "keyboard", "mouse"]);
  // «سماعات آيفون» ليست آيفون: لا تتقدم على الجهاز إلا إن طلب الزبون سماعة أو ساعة
  const WORN = new Set(["headphone", "airpods", "speaker", "watch"]), DEVICE = ["iphone", "ipad", "macbook", "galaxy", "playstation", "xbox", "nintendo"];
  const PARTS = new Set(["ram", "ssd", "gpu", "cpu", "monitor", "keyboard", "mouse"]);
  // كلمة قريبة تُقبل إن لم توجد الأصلية (المتجر يسمّي مكبرات JBL «سماعة»)
  const ALT = { speaker: ["headphone"], phone: ["iphone", "galaxy"], tablet: ["ipad"], massager: ["تدليك"], "تدليك": ["massager"], "مصباح": ["light", "كشاف"], "ميكروفون": ["mic"], "ترايبود": ["ثلاثي"], "مذربورد": ["ام"], "موسع": ["extender"], "تتبع": ["tracker", "tag"], "مقبس": ["لستريب"], "بروجكتر": ["بروجكتور", "projector"], "حلاقه": ["trimmer"], "ترمس": ["حراريه"], "مكتبي": ["aio", "ideacentre"] };
  // لهجة الزبون ← الاسم المكتوب في الموقع (تُطبّق على السؤال فقط)
  const SPOKEN = [
    ["(شاحن|شواحن|راس شاحن|راس|فيشه|charger) (ال)?(ايفون|ايفن|ابل|iphone|apple)( \\d+)?( برو)?( ماكس)?(?! (لاسلكي|سياره|للسياره))", "محول طاقه ابل"], ["(شاحن|شواحن|راس شاحن|راس|فيشه|charger) (ال)?(سامسونج|سامسونق|سامسونغ|سمسونق|سمسونج|سامسنج|samsung|جالاكسي|galaxy)( (s|a|z) ?\\d+| \\d+)?( الترا| ultra| بلس)?(?! (لاسلكي|سياره|للسياره))", "محول سامسونج"],
    ["(كابل|كيبل|سلك|وصله)( شحن)? (ال)?(ايفون|ايفن|ابل|iphone|apple) 1[5-9]( برو)?( ماكس)?", "كابل تايب سي"], ["(كابل|كيبل|سلك|وصله)( شحن)? (ال)?(ايفون|ايفن|ابل|iphone|apple)( \\d+)?( برو)?( ماكس)?", "كابل lightning"],
    ["(ماكينه|مكينه|اله|صانعه|مكنه|جهاز) (ال)?(قهوه|كوفي)|كوفي ميكر|coffee (maker|machine)", "صانع قهوه"],
    ["درون|درونز|drone|(طايره|طياره) (تصوير|درون|مسيره|بدون طيار)", "dji mini pro"],
    ["(باور|بور|power) ?(ستيشن|ستايشن|ستشن|station|stations)|محط(ه|ات) (طاقه|كهرباء|شحن متنقله)( متنقله| محموله)?|مولد (كهرباء )?(متنقل|محمول|صامت|بطاريه)", "powerstation"], ["(انكر |anker )?(سولكس|سوليكس|سولیكس)", "solix"],
    ["بخور", "مبخره"], ["فواحه|فواحات|ملطف جو|معطر هواء", "معطر جو"], ["دفايه|دفايات|صوبه|صوبا|هيتر", "مدفاه"],
    ["كيتل|(غلايه|ابريق|براد) (ميه|ماء|مويه|شاي|كهربايي|كهرباييه|كهرباء)", "غلايه"], ["مطاره( ميه| ماء)?|حافظه (ميه|ماء)|زمزميه|ترموس|قاروره (ميه|ماء)", "ترمس"],
    ["(مسدس|جهاز|ماكينه|مكينه|فرد) (مساج|تدليك|مسج)", "تدليك"], ["لمبه|لمبات|اباجوره|ابجوره|لمبه مكتب", "مصباح"],
    ["مايك|مايكات|مايكروفون|مايكرفون|لاقط صوت|(تسجيل|مسجل) صوت|microphone", "ميكروفون"], ["(ستاند|حامل) (تصوير|كاميرا)|تراي بود|tripod", "ترايبود"], ["(رينق|رنق|رينج|ring) (لايت|light)", "حلقه اضاءه"],
    ["يو بي اس|يوبي اس", "ups"], ["(باور|بور) (سبلاي|سبلي)|power supply|psu", "مزود طاقه"],
    ["(بورده|مازربورد|ماذربورد|مذر بورد|ماذر بورد|مذر|motherboard|لوحه (ال)?ام)( كمبيوتر| بي سي| pc)?", "مذربورد"],
    ["تبريد مايي|(واتر|water) (كولر|cooler)|كولر مايي", "مبرد معالج مايي"], ["كولر( معالج| بروسيسور| سي بي يو)?", "مبرد معالج"], ["هيدست|هيد ست|هيد سيت|هيدسيت", "سماعه العاب"],
    ["(سماعه|سماعات|سبيكر|مكبر) (كبيره|كبير|حفلات|دي جي|افراح)", "jbl partybox"], ["(مقوي|معزز|موسع|ريبيتر|repeater)( (ال)?(واي فاي|wifi|شبكه|انترنت|نت|اشاره|راوتر|نطاق))?", "موسع"],
    ["(اكسس|اكسز|اكسيس|access) (بوينت|point)", "نقطه وصول"], ["(سويتش|سوتش) (شبكه|نت|انترنت|منافذ)", "switch منافذ"],
    ["(كارت|كرت|بطاقه|رقاقه) (ميموري|ذاكره|مموري|sd)|(ميموري|memory) (كارد|card)", "بطاقه ذاكره sandisk"], ["برنتر|برينتر", "طابعه"], ["سكانر|سكنر|scanner", "ماسح"],
    ["(عداده|عداد|حاسبه|(ماكينه|مكينه|جهاز) عد) (ال)?(فلوس|نقود|عملات|عمله)", "ماكينه عد نقود"], ["نظارات? (vr|في ار|(ال)?واقع (ال)?افتراضي|افتراضيه|ميتا)|نظاره (vr|في ار|(ال)?واقع (ال)?افتراضي|افتراضيه|ميتا)|vr", "meta quest"],
    ["(لعبه )?(فيفا|fifa)( \\d+)?", "لعبه fc"], ["كول (اوف|اف) ديوتي", "call duty"], ["ماين ?كرافت", "minecraft"], ["جي تي اي|قراند|جراند", "gta"], ["اساسن\\S*", "assassin"],
    ["(ل ?ل?(ال)?(جيم|رياضه|جري|نادي)|رياضيه)( ما تطيحش)?", "لاسلكيه"], ["(كمبيوتر|كومبيوتر|حاسوب|جهاز) (مكتبي|ثابت)|تجميعه( كمبيوتر)?", "جهاز مكتبي"], ["شاشه (ال)?(كمبيوتر|كومبيوتر|قيمنق|جيمنج|بي سي|pc)", "شاشه"], ["شاشه (ال)?(تلفزيون|تلفاز|سمارت)", "تلفزيون"], ["(تي في|اندرويد|سمارت|tv) (بوكس|box)|رسيفر|ريسيفر", "بث tv"], ["وصله (ال)?(تلفزيون|شاشه)", "كابل hdmi"],
    ["مخده|مخدات", "وساده"], ["اير ?(تاق|تاج|تاغ)|airtag|air tag", "تتبع"], ["(توصيله|مشترك|سده|وصله|توزيعه) (ال)?كهرباء|مشترك", "مقبس كهرباء"],
    ["عارض ضويي|بروجكتور|بروجيكتر|بروجيكتور|داتا شو|projector", "بروجكتر"], ["(جو|قو|غو) برو|جوبرو", "gopro"], ["كيس (ال)?(لابتوب|لاب)", "جراب لابتوب"],
    ["(انتي|مضاد|برنامج) (فايروس|فيروسات|فيروس|حمايه)|كاسبر\\S*", "kaspersky"], ["(ويب|web) (كام|cam)|كاميرا كمبيوتر", "كاميرا ويب"], ["خفاق|(كوب|مق|مج)( حراري)? (خلط|تخليط|يخلط|بالخلط|بتقنيه تخليط|تحريك|ليبريسو|lepresso)", "كوب تحريك"], ["مق|مقات|مج|مجات", "كوب"], ["(سمارت|smart) (ووتش|واتش|ووتس)", "watch"], ["لزقه( شاشه)?|لزقات", "واقي شاشه"], ["موس", "ماوس"],
  ].map(([a, b]) => [new RegExp(`(^| )(?:ال|لل|بال)?(?:${a})(?= |$)`, "g"), " " + b]);
  const spoken = (f) => { let t = " " + f.replace(/[^a-z0-9\u0621-\u064a.]+/g, " ").trim(); for (const [a, b] of SPOKEN) t = t.replace(a, b); return t; };
  // كلمات تدل على نوع المنتج: معها لا تُسقط كلمة وصفية مجهولة («للرياضة»، «للبيت») النتائج كلها
  const KIND = new Set("iphone ipad macbook playstation xbox nintendo controller headphone airpods speaker charger cable powerbank adapter case protector holder laptop pc monitor tv mouse keyboard ram ssd gpu cpu watch bag printer ink camera router flash tablet phone chair wheel generator massager fan cooler".split(" "));
  const COLORS = new Set(["black", "white", "blue", "grey", "red", "green", "purple", "gold", "silver", "pink", "orange"]);

  const syn = new Map();
  for (const k in WORDS) { syn.set(k, k); for (const w of WORDS[k].split(" ")) syn.set(w, k); }

  const fold = (s) => String(s || "").toLowerCase()
    .replace(/[٠-٩]/g, (d) => "٠١٢٣٤٥٦٧٨٩".indexOf(d))
    .replace(/[\u064B-\u0652\u0640]/g, "")
    .replace(/[أإآٱ]/g, "ا").replace(/ى/g, "ي").replace(/ة/g, "ه").replace(/ؤ/g, "و").replace(/ئ/g, "ي");

  const PH = PHRASES.map(([a, b]) => [" " + a + " ", " " + b + " "]);
  function stem(w) {
    if (syn.has(w)) return syn.get(w);
    for (const pre of ["وال", "بال", "لل", "ال", "ل", "ب", "و"]) {
      if (w.length - pre.length >= 3 && w.startsWith(pre)) {
        const r = w.slice(pre.length);
        if (syn.has(r)) return syn.get(r);
        if (pre === "ال" || pre === "لل") return r;
      }
    }
    return w;
  }
  function tokens(text) {
    let s = " " + fold(text).replace(/(\d)\s*(?:gb|جيجا\s?بايت|جيجابايت|جيجا|جيقا|قيقا|جيج)(?![a-z\u0621-\u064a])/g, "$1gb ")
      .replace(/(\d)\s*(?:tb|تيرا\s?بايت|تيرابايت|تيرا)(?![a-z\u0621-\u064a])/g, "$1tb ")
      .replace(/(\d)\s*(?:w|واط)(?![a-z\u0621-\u064a])/g, "$1w ")
      .replace(/(\d)\s*(?:بوصه|انش|inch|"|”)/g, "$1in ")
      .replace(/(\d)\s*(?:hz|هرتز)/g, "$1hz ")
      .replace(/(\d)\s*(?:mah|مللي امبير|ملي امبير)/g, "$1mah ")
      .replace(/([a-z]{4,}|[\u0621-\u064a]{2,})(\d)/g, "$1 $2").replace(/(\d)([\u0621-\u064a]{2,})/g, "$1 $2")
      .replace(/[^a-z0-9\u0621-\u064a.]+/g, " ").replace(/\.(?!\d)|(?<!\d)\./g, " ").replace(/\s+/g, "  ") + " ";
    for (const [a, b] of PH) { const k = a.replace(/ (?=\S)/g, (m, i) => (i ? "  " : " ")); if (s.includes(k)) s = s.split(k).join(b.replace(/(\S) (\S)/g, "$1  $2")); }
    return s.trim().split(/\s+/).filter(Boolean);
  }

  function build(products) {
    const items = [], df = new Map();
    for (const p of products) {
      if (!(p.price > CONFIG.hideAtOrBelow) || p.price > CONFIG.hideAbove) continue;
      const list = tokens(p.name).map(stem), set = new Set(list);
      for (const t of tokens(p.brand || "")) set.add(stem(t));
      for (const t of [...set]) { if (t === "promax") { set.add("pro"); set.add("max"); } const m = /^(\d+)(gb|tb|w|in|mah)$/.exec(t); if (m) set.add(m[1]); }
      items.push(entry(p, list, set));
      for (const t of set) df.set(t, (df.get(t) || 0) + 1);
    }
    return { items, df, vocab: [...df.keys()], N: items.length };
  }

  // فهرس جاهز يُنشر مع الكتالوج كل ساعة، فلا يُعاد حسابه عند كل سؤال
  function pack(products, built_at) {
    const ix = build(products);
    return { v: 2, built_at, df: Object.fromEntries(ix.df), items: ix.items.map((i) => [i.p.id, i.p.name, i.p.price, i.p.old_price || 0, i.p.stock === "available" ? 1 : 0, i.p.image_url || "", [...i.set].join(" "), i.acc.join(" "), (i.laptop ? 1 : 0) + (i.dev ? 2 : 0) + (i.link ? 4 : 0), i.n]) };
  }
  function unpack(d) {
    const df = new Map(Object.entries(d.df)), items = d.items.map((a) => {
      const set = new Words(a[6]);
      return { p: { id: a[0], name: a[1], price: a[2], old_price: a[3] || null, stock: a[4] ? "available" : "out", image_url: a[5] }, set, acc: a[7] ? a[7].split(" ") : [], laptop: !!(a[8] & 1), dev: !!(a[8] & 2), link: !!(a[8] & 4), n: a[9] };
    });
    return { items, df, vocab: [...df.keys()], N: items.length, products: items.map((i) => i.p), built_at: d.built_at };
  }

  class Words { constructor(s) { this.s = " " + s + " "; } has(t) { return this.s.includes(" " + t + " "); } }

  function entry(p, list, set) { // نوع المنتج يؤخذ من أول الاسم، قبل «مع / with / for»
    const cut = list.findIndex((t, i) => i > 0 && /^(with|for|مع|built|intel|amd|processor)$/.test(t));
    const head = list.slice(0, cut > 0 ? Math.min(cut, 9) : 9);
    // جهاز لابتوب فعلي لا ملحق له: يعرف من السعر والمواصفات
    const laptop = p.price >= 1000 && (set.has("laptop") || set.has("macbook") || set.has("aio") || (set.has("cpu") && set.has("ram")));
    if (laptop && !set.has("aio")) set.add("laptop");
    return { p, set, acc: laptop && !head.slice(0, 4).some((t) => ACCESSORY.has(t)) ? [] : head.filter((t) => ACCESSORY.has(t)), laptop, dev: /^جهاز /.test(p.name), link: head.slice(0, 4).some((t) => WORN.has(t)) && DEVICE.some((t) => set.has(t)), n: list.length };
  }

  function near(a, b) { // خطأ إملائي واحد
    if (Math.abs(a.length - b.length) > 1) return false;
    let i = 0; while (i < a.length && a[i] === b[i]) i++;
    let x = a.length - 1, y = b.length - 1; while (x >= i && y >= i && a[x] === b[y]) { x--; y--; }
    return x - i < 1 && y - i < 1;
  }

  function parse(q) {
    const f = fold(q).replace(/(\d)[,،٬](?=\d{3})/g, "$1").replace(/(^| |ب)(\d{1,2}) ?(?:الاف|الف|الاف دينار|الف دينار)(?= |$)/g, (_, a, n) => `${a}${n * 1000} دينار`); let max = null;
    const m = /(?:تحت|اقل من|ارخص من|ب?حدود|ميزانيه|ميزانيتي|لحد|حوالي|تقريبا|معاي|معايا|under|below)\s*(?:ال|ب)?\s*(\d{2,6})(?:\s*(?:دينار|د\.?ل|جنيه))?(?=[ ؟?!.,،]|$)/.exec(f) || /(?:^| )(?:ب ?)?(\d{2,6})\s*(?:دينار|د\.?ل|جنيه)(?=[ ؟?!.,،]|$)/.exec(f) || /(?:^| )ب ?(\d{3,6})(?=[ ؟?!.,،]|$)/.exec(f);
    let text = f;
    if (m) { max = +m[1]; text = f.replace(m[0], " "); }
    text = spoken(text);
    const out = [];
    for (const t of tokens(text)) { if (STOP.has(t)) continue; const s = stem(t); if (!STOP.has(s) && !out.includes(s)) out.push(s); }
    const drop = out.includes("ink") ? "printer" : null; // «حبر طابعة» = الحبر لا الطابعة
    return { terms: out.filter((t) => t !== drop), max };
  }

  function search(ix, q, limit = 3) {
    const { terms, max } = parse(q), r = match(ix, terms, max, limit);
    if (r.hits.length || !terms.length) return r;
    // «شاحن آيفون» ولا شاحن باسمه: نعرض الشواحن، ونقول إنها الأقرب
    const kind = terms.filter((t) => KIND.has(t) && !DEVICE.includes(t) && ix.df.has(t));
    return kind.length && kind.length < terms.length ? { ...match(ix, kind, max, limit), terms, exact: false } : r;
  }
  function match(ix, terms, max, limit) {
    if (!terms.length) return { terms, max, hits: [] };
    const exp = terms.map((t) => {
      if (ix.df.has(t)) return [t];
      if (/\d/.test(t) || t.length < 4) return [];
      return ix.vocab.filter((v) => v.length > 3 && !/\d/.test(v) && (v.startsWith(t) || near(t, v))).slice(0, 6);
    });
    const weight = terms.map((t, i) => {
      const n = Math.min(...(exp[i].length ? exp[i].map((v) => ix.df.get(v)) : [1]));
      return Math.log(1 + ix.N / n) * (COLORS.has(t) ? 0.35 : /\d/.test(t) ? 0.9 : 1);
    });
    const known = weight.filter((_, i) => exp[i].length), kind = terms.some((t, i) => exp[i].length && KIND.has(t));
    if (kind) { // نوع المنتج أهم من وصفه: «لوحة مفاتيح عربي»
      const main = Math.max(...weight.filter((_, i) => exp[i].length && KIND.has(terms[i])));
      terms.forEach((t, i) => { if (KIND.has(t) || /\d/.test(t)) return; weight[i] = exp[i].length ? Math.min(weight[i], main * 0.7) : Math.min(...known) * 0.3; });
    }
    const alt = terms.map((t) => ALT[t] || []);
    const total = weight.reduce((a, b) => a + b, 0), wantsAcc = terms.some((t) => ACCESSORY.has(t)), wantsPart = !terms.includes("laptop") && terms.some((t) => PARTS.has(t));
    const res = [], words = terms.some((t) => !/^\d/.test(t));
    for (const it of ix.items) {
      if (max && it.p.price > max) continue;
      let s = 0, miss = 0, word = !words;
      terms.forEach((t, i) => {
        if (exp[i].some((v) => it.set.has(v))) { s += weight[i]; if (!/^\d/.test(t)) word = true; }
        else if (alt[i].some((v) => it.set.has(v))) { s += weight[i] * 0.8; word = true; }
        else if (!COLORS.has(t)) miss += /\d/.test(t) ? 2 : 1;
      });
      const cover = s / total;
      if (cover < 0.55 || !word) continue; // تطابق رقم وحده لا يكفي
      let score = cover - miss * 0.12;
      const off = (it.link && !terms.some((t) => WORN.has(t))) || (!wantsAcc && it.acc.length > 0) || (wantsPart && it.laptop) || (!wantsAcc && !wantsPart && terms.includes("laptop") && !it.laptop);
      if (off) score -= 0.3;
      if (wantsAcc && it.acc.some((t) => terms.includes(t))) score += 0.25;
      if (!wantsAcc && it.dev) score += 0.1;
      if (it.p.stock === "available") score += 0.12;
      score -= Math.min(it.n, 40) * 0.0015;
      res.push({ p: it.p, score, cover, miss, off });
    }
    res.sort((a, b) => b.score - a.score || a.p.price - b.p.price);
    const best = res[0];
    const hits = best ? res.filter((r) => r.miss <= best.miss && (best.off || !r.off) && r.score > best.score - 0.45).slice(0, limit) : [];
    return { terms, max, total: res.filter((r) => best && r.miss <= best.miss && (best.off || !r.off)).length, exact: !!best && best.miss === 0, off: !!best && best.off, kind, acc: wantsAcc || terms.some((t) => WORN.has(t)), hits: hits.map((h) => view(h.p)) };
  }

  const money = (n) => { const [a, b] = String(Math.round(n * 100) / 100).split("."); return a.replace(/\B(?=(\d{3})+$)/g, ",") + (b ? "." + b : "") + " د.ل"; };
  const view = (p) => ({
    id: p.id, name: p.name, price: p.price, price_text: money(p.price), old_price: p.old_price || null,
    available: p.stock === "available", stock_text: p.stock === "available" ? "متوفر" : "نفدت الكمية",
    url: CONFIG.site + p.id, image: p.image_url || "",
  });

  function appPromo(seen) { // مرة واحدة لكل زبون، ولا شيء قبل نشر التطبيق
    const { android, ios, name } = CONFIG.app;
    if (seen || !(android || ios)) return "";
    const links = [android && "أندرويد: " + android, ios && "آيفون: " + ios].filter(Boolean).join("\n");
    return `تصفّح كل منتجاتنا وأسعارها بنفسك من تطبيق ${name}، وأرسل طلبك منه مباشرة:\n${links}`;
  }

  function answer(ix, q, opt = {}) {
    const r = search(ix, q, 3);
    let text;
    if (!r.terms.length) text = "ما المنتج الذي تبحث عنه؟ اكتب اسمه أو نوعه، مثل: آيفون 17، أو سماعة JBL.";
    else if (!r.hits.length) text = "لم أجد هذا المنتج في متجرنا الآن. اكتب الاسم بطريقة أخرى، أو راسل موظفنا على واتساب ليبحث لك.";
    else {
      const lines = r.hits.map((h, i) => `${i + 1}. ${h.name}\nالسعر: ${h.price_text}، ${h.stock_text}\n${h.url}`);
      text = (r.exact ? "وجدت لك:" : "لم أجد المطلوب بالضبط، وهذا أقرب ما لدينا:") + "\n\n" + lines.join("\n\n") + "\n\nأي منتج تريد أن تطلب؟ اكتب رقمه.";
    }
    return { found: r.hits.length, exact: r.exact || false, reply_text: text, hits: r.hits, app_promo: r.terms.length ? appPromo(opt.promoSeen) : "" };
  }

  function shipping(city) {
    const c = fold(city).replace(/^\s*(مدينه|في|الي)\s+/, "").trim(); if (!c) return null;
    const bare = (s) => fold(s).replace(/(^|\s)ال/g, "$1").trim();
    if (bare(c).includes("طبرق")) return { city: "طبرق", local: true, text: "داخل طبرق: يؤكد الموظف سعر التوصيل، أو استلم من محلنا في شارع فينسيا." };
    for (const [a, b, names] of SHIPPING) for (const n of names.split(",")) {
      const x = bare(n); if (bare(c) === x || bare(c).startsWith(x + " ") || (x.length > 3 && near(bare(c), x)))
        return { city: n, from: a, to: b, text: `التوصيل إلى ${n} سعره التقديري من ${a} إلى ${b} دينار، حسب مكتب الشحن.` };
    }
    return { city: String(city).trim(), text: "يؤكد لك الموظف سعر التوصيل إلى مدينتك." };
  }

  function phone(s) {
    const d = fold(s).replace(/\D/g, "").replace(/^00/, "").replace(/^218/, "").replace(/^0/, "");
    return /^9[1-5]\d{7}$/.test(d) ? "0" + d : "";
  }

  function order(products, o) {
    const p = products.find((x) => String(x.id) === String(o.product_id));
    if (!p || !(p.price > CONFIG.hideAtOrBelow) || p.price > CONFIG.hideAbove) return { ok: false, error: "product_not_found" };
    const clean = (s, n = 120) => String(s || "").replace(/[\u0000-\u001f\u200e\u200f\u202a-\u202e]+/g, " ").trim().slice(0, n);
    const v = view(p), qty = Math.min(99, Math.max(1, parseInt(o.qty, 10) || 1)), ph = phone(o.phone), name = clean(o.name, 60), city = clean(o.city, 40), address = clean(o.address, 160);
    const missing = [["name", name], ["phone", ph], ["city", city], ["address", address]].filter((x) => !x[1]).map((x) => x[0]);
    if (missing.length) return { ok: false, error: "missing", missing };
    const sh = shipping(city);
    const more = (Array.isArray(o.more) ? o.more : []).map(([id, q]) => { const x = products.find((y) => String(y.id) === String(id)); return x && x.price > CONFIG.hideAtOrBelow && x.price <= CONFIG.hideAbove ? { v: view(x), q: Math.min(99, Math.max(1, parseInt(q, 10) || 1)) } : null; }).filter(Boolean).slice(0, 14);
    if (more.length) { // عدة منتجات في طلب واحد
      const L = [{ v, q: qty }, ...more], total = L.reduce((a, x) => a + x.v.price * x.q, 0);
      const message = [`طلب جديد من ${CONFIG.store}${o.kit ? " (تجميعة كمبيوتر)" : ""}`, "", ...L.flatMap((x, i) => (o.kit ? [`${i + 1}. ${x.v.name.slice(0, 70)}${x.q > 1 ? ` × ${x.q}` : ""} (رقم ${x.v.id})`] : [`${i + 1}. ${x.v.name.slice(0, 70)}${x.q > 1 ? ` × ${x.q}` : ""}: ${money(x.v.price * x.q)}`, x.v.url])), "", o.kit ? "أريد سعر التجميعة." : `المجموع: ${money(total)}`, "",
        `الاسم: ${name}`, `الهاتف: ${ph}`, `المدينة: ${sh.city}`, `العنوان: ${address}`, sh.from ? `التوصيل التقديري: من ${sh.from} إلى ${sh.to} دينار حسب مكتب الشحن` : "التوصيل: يؤكده الموظف", o.kit ? "يرجى مراجعة توافق القطع قبل التجهيز." : null, `المصدر: ${clean(o.source, 30) || "غير محدد"}`].filter((x) => x !== null).join("\n");
      return { ok: true, message, wa_link: `https://wa.me/${CONFIG.whatsapp}?text=${encodeURIComponent(message)}`, product: v, list: L, total };
    }
    const message = [
      `طلب جديد من ${CONFIG.store}`, v.url, "",
      `المنتج: ${v.name}`, `السعر: ${v.price_text}`, `الكمية: ${qty}`, qty > 1 ? `المجموع: ${money(p.price * qty)}` : null, `التوفر في الموقع: ${v.stock_text}`, "",
      `الاسم: ${name}`, `الهاتف: ${ph}`, `المدينة: ${sh.city}`, `العنوان: ${address}`,
      sh.from ? `التوصيل التقديري: من ${sh.from} إلى ${sh.to} دينار حسب مكتب الشحن` : "التوصيل: يؤكده الموظف", "",
      v.image ? `الصورة: ${v.image}` : null, `المصدر: ${clean(o.source, 30) || "غير محدد"}`,
    ].filter((x) => x !== null).join("\n");
    return { ok: true, message, wa_link: `https://wa.me/${CONFIG.whatsapp}?text=${encodeURIComponent(message)}`, product: v };
  }

  return { CONFIG, build, pack, unpack, search, answer, shipping, order, phone, appPromo, parse, fold, money, view };
})();
