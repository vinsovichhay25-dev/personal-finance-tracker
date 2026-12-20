// YEAN SELARONAN

(() => {
  const $ = (s, e = document) => e.querySelector(s),
    K = "ift-v1";
  const CATS = {
    Food: "#F59E0B",
    Housing: "#3B82F6",
    Utilities: "#14B8A6",
    Transport: "#8B5CF6",
    Entertainment: "#EC4899",
    Shopping: "#6366F1",
  };
  const IC = {
    edit: '<path d="M12 20h9M16.5 3.5a2.1 2.1 0 013 3L7 19l-4 1 1-4z"/>',
    del: '<path d="M3 6h18M8 6V4h8v2M6 6l1 14h10l1-14"/>',
    up: '<path d="M7 17L17 7M8 7h9v9"/>',
    down: '<path d="M7 7l10 10M17 8v9H8"/>',
    wal: '<path d="M3 7h16a2 2 0 012 2v9a2 2 0 01-2 2H5a2 2 0 01-2-2zM3 7l12-3v3M17 14h2"/>',
  };
  const ic = (n, s = 18) =>
    `<svg width="${s}" height="${s}" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">${IC[n]}</svg>`;
  const seed = () => {
    let id = 1,
      tx = [];
    const a = (date, cat, desc, amt) => tx.push({ id: id++, date, cat, desc, amt });
    [
      ["2026-06", 4200, 420, 130, 190, 160, 400],
      ["2026-07", 4100, 450, 140, 260, 170, 480],
      ["2026-08", 4300, 380, 120, 150, 150, 350],
      ["2026-09", 4000, 430, 130, 220, 160, 460],
      ["2026-10", 4250, 410, 125, 200, 155, 460],
    ].forEach(([m, i, f, u, e, t, s]) => {
      a(m + "-01", "Income", "Monthly salary", i);
      a(m + "-05", "Housing", "Monthly apartment rent", -600);
      a(m + "-09", "Food", "Groceries and meals", -f);
      a(m + "-12", "Utilities", "Internet, power and water", -u);
      a(m + "-16", "Entertainment", "Movies and games", -e);
      a(m + "-19", "Transport", "Fuel and rides", -t);
      a(m + "-23", "Shopping", "Shopping", -s);
    });
    a("2026-11-01", "Income", "Monthly salary", 3580);
    a("2026-11-05", "Income", "Tutoring session", 120);
    a("2026-11-15", "Income", "Freelance Web Dev", 800);
    a("2026-11-10", "Housing", "Monthly Apartment Rent", -600);
    a("2026-11-12", "Housing", "Furniture for apartment", -300);
    a("2026-11-03", "Food", "Weekly market", -62);
    a("2026-11-09", "Food", "Lunch at Brown Coffee", -6.8);
    a("2026-11-16", "Food", "Grocery shopping at Aeon", -45.5);
    a("2026-11-18", "Food", "Bakery", -38.2);
    a("2026-11-22", "Food", "Noodle dinner", -28);
    a("2026-11-24", "Food", "Sunday family dinner", -119.5);
    a("2026-11-12", "Utilities", "Monthly Internet Bill", -35);
    a("2026-11-19", "Utilities", "Electricity", -53);
    a("2026-11-20", "Utilities", "Water", -12);
    a("2026-11-07", "Entertainment", "Cinema tickets", -12);
    a("2026-11-21", "Entertainment", "Game subscription", -68);
    a("2026-11-08", "Transport", "Fuel", -40);
    a("2026-11-14", "Transport", "TukTuk / PassApp ride", -3.5);
    a("2026-11-25", "Transport", "Motorbike service", -76.5);
    a("2026-11-17", "Shopping", "New headphones", -350);
    return {
      tx,
      next: id,
      rate: 4000,
      name: "User",
      budgets: {
        Food: 400,
        Housing: 1000,
        Utilities: 120,
        Transport: 300,
        Entertainment: 150,
        Shopping: 400,
      },
    };
  };
  let S;
  try {
    S = JSON.parse(localStorage.getItem(K));
  } catch (e) {}
  const norm = () => {
    S.read = S.read || {};
    S.notif = Object.assign(
      { budget: true, income: true, summary: true, large: true, largeAmt: 300 },
      S.notif,
    );
    S.email = S.email || "";
    S.color = S.color || "#C2185B";
  };
  if (!S || !Array.isArray(S.tx)) S = seed();
  norm();
  const save = () => {
    try {
      localStorage.setItem(K, JSON.stringify(S));
    } catch (e) {}
  };
  let ym =
      S.tx
        .map((t) => t.date.slice(0, 7))
        .sort()
        .pop() || "2026-11",
    ui = { q: "", type: "all", cat: "all", all: false, page: 1, range: 6 },
    edId = null,
    dType = "exp",
    undo = null,
    tt;
  const esc = (s) =>
    String(s).replace(
      /[&<>"]/g,
      (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" })[c],
    );
  const money = (n, sg) =>
    (n < 0 ? "-" : sg && n > 0 ? "+" : "") +
    "$" +
    Math.abs(n).toLocaleString("en-US", { minimumFractionDigits: 2, maximumFractionDigits: 2 });
  const khr = (n) => "៛" + Math.round(Math.abs(n) * S.rate).toLocaleString("en-US");
  const shift = (m, k) => {
    const d = new Date(+m.slice(0, 4), +m.slice(5) - 1 + k, 1);
    return d.getFullYear() + "-" + String(d.getMonth() + 1).padStart(2, "0");
  };
  const ml = (m, s) =>
    new Date(+m.slice(0, 4), +m.slice(5) - 1, 1).toLocaleString(
      "en-US",
      s ? { month: "short" } : { month: "long", year: "numeric" },
    );
  const dl = (d) =>
    new Date(d + "T00:00:00").toLocaleDateString("en-US", {
      month: "short",
      day: "numeric",
      year: "numeric",
    });
  const inM = (m) => S.tx.filter((t) => t.date.startsWith(m));
  const tot = (m) => {
    let i = 0,
      e = 0;
    inM(m).forEach((t) => (t.amt > 0 ? (i += t.amt) : (e -= t.amt)));
    return { i, e };
  };
  const spent = (m, c) =>
    inM(m)
      .filter((t) => t.cat === c && t.amt < 0)
      .reduce((a, t) => a - t.amt, 0);
  const chg = (a, b) => (b ? ((a - b) / b) * 100 : null),
    fc = (v) => (v == null ? "" : (v > 0 ? "+" : "") + v.toFixed(1) + "%");
  const byDate = (a, b) => b.date.localeCompare(a.date) || b.id - a.id;
  const head = (t, s, x) =>
    `<div class="ph"><div><h1>${t}</h1><div class="sub" style="margin-top:4px">${s}</div></div><div class="acts">${x || ""}</div></div>`;
  const mnav = () =>
    `<div class="seg"><button data-a="m" data-d="-1" aria-label="Previous month">‹</button><span class="ml">${ml(ym)}</span><button data-a="m" data-d="1" aria-label="Next month">›</button></div>`;
  const bars = (ms) => {
    const d = ms.map(tot),
      mx = Math.max(1, ...d.flatMap((x) => [x.i, x.e])),
      g = 570 / ms.length,
      w = Math.min(30, g / 2 - 6);
    let s =
      '<svg viewBox="0 0 600 230" width="100%" role="img" aria-label="Income versus expenses by month">';
    [200, 150, 100, 50].forEach(
      (y) => (s += `<line x1="20" x2="590" y1="${y}" y2="${y}" stroke="var(--line)"/>`),
    );
    d.forEach((x, i) => {
      const c = 25 + g * i + g / 2,
        hi = (x.i / mx) * 180,
        he = (x.e / mx) * 180;
      s += `<rect x="${c - w - 2}" y="${200 - hi}" width="${w}" height="${hi}" rx="8" fill="var(--bar)"/><rect x="${c + 2}" y="${200 - he}" width="${w}" height="${he}" rx="8" fill="#6366F1"/><text x="${c}" y="222" text-anchor="middle" font-size="12" fill="var(--mut)">${ml(ms[i], 1)}</text>`;
    });
    return s + "</svg>";
  };
  const legend = `<div style="display:flex;gap:18px;font-size:13px"><span class="leg" style="display:block"><b style="background:var(--bar)"></b> Income</span><span class="leg" style="display:block"><b style="background:#6366F1"></b> Expenses</span></div>`;
  const donut = (m) => {
    const cs = Object.keys(CATS)
        .map((c) => [c, spent(m, c)])
        .filter((x) => x[1] > 0),
      T = cs.reduce((a, x) => a + x[1], 0),
      C = 2 * Math.PI * 64;
    let o = 0;
    const arcs = cs
      .map(([c, v]) => {
        const l = (v / T) * C,
          r = `<circle cx="90" cy="90" r="64" stroke="${CATS[c]}" stroke-dasharray="${l.toFixed(1)} ${(C - l).toFixed(1)}" stroke-dashoffset="${(-o).toFixed(1)}"/>`;
        o += l;
        return r;
      })
      .join("");
    return `<svg width="180" height="180" viewBox="0 0 180 180" role="img" aria-label="${T ? "Spending by category: " + cs.map(([c, v]) => c + " " + Math.round((v / T) * 100) + "%").join(", ") : "No spending this month"}"><g transform="rotate(-90 90 90)" fill="none" stroke-width="22"><circle cx="90" cy="90" r="64" stroke="var(--trk)"/>${arcs}</g><text x="90" y="86" text-anchor="middle" font-size="12" fill="var(--mut)">Spent</text><text x="90" y="106" text-anchor="middle" font-size="20" font-weight="700" fill="var(--tx)">${money(T).replace(".00", "")}</text></svg><div class="leg">${cs.map(([c, v]) => `<div><b style="background:${CATS[c]}"></b> ${c}<span>${Math.round((v / T) * 100)}%</span></div>`).join("") || '<div class="m">No expenses yet.</div>'}</div>`;
  };
  const row = (t) =>
    `<tr><td>${dl(t.date)}</td><td><span class="tag"><b style="background:${CATS[t.cat] || "#10B981"}"></b>${t.cat}</span></td><td>${esc(t.desc)}</td><td class="r ${t.amt < 0 ? "neg" : "pos"}" style="font-weight:600">${money(t.amt, 1)}</td><td class="r" style="white-space:nowrap"><button class="ab" data-a="edit" data-id="${t.id}" aria-label="Edit ${esc(t.desc)}">${ic("edit")}</button><button class="ab" data-a="del" data-id="${t.id}" aria-label="Delete ${esc(t.desc)}">${ic("del")}</button></td></tr>`;
  const table = (a) =>
    a.length
      ? `<div class="tw"><table><thead><tr><th>Date</th><th>Category</th><th>Description</th><th class="r">Amount</th><th class="r">Actions</th></tr></thead><tbody>${a.map(row).join("")}</tbody></table></div>`
      : '<p class="empty">No transactions to show.</p>';
  const stat = (l, i, c, v, s, b, bc) =>
    `<div class="glass pad"><div class="lbl"><span class="chip" style="color:${c}">${ic(i)}</span>${l}${b ? `<span class="badge ${bc}">${b}</span>` : ""}</div><div class="big">${v}</div><div class="sub">${s}</div></div>`;
  const V = {};
  V.dashboard = () => {
    const t = tot(ym),
      p = tot(shift(ym, -1)),
      net = t.i - t.e,
      sr = t.i ? (net / t.i) * 100 : 0,
      ci = chg(t.i, p.i),
      ce = chg(t.e, p.e),
      ms = [5, 4, 3, 2, 1, 0].map((k) => shift(ym, -k)),
      rec = inM(ym).sort(byDate).slice(0, 5);
    return (
      head(`Welcome back, ${esc(S.name)}`, "Here is how your money looks this month.", mnav()) +
      `<section class="stats">
${stat("Total Income", "up", "var(--pos)", money(t.i), khr(t.i), fc(ci), ci < 0 ? "neg" : "pos")}
${stat("Total Expenses", "down", "var(--neg)", money(t.e), khr(t.e), fc(ce), ce > 0 ? "neg" : "pos")}
<div class="glass pad hero"><div class="lbl"><span class="chip">${ic("wal")}</span>Net Balance</div><div class="big">${money(net)}</div><div class="sub">${khr(net)}</div></div>
<div class="glass pad"><div class="lbl">Savings Rate</div><div style="display:flex;align-items:center;justify-content:space-between;gap:12px"><div class="big">${sr.toFixed(1)}%</div><svg width="64" height="64" viewBox="0 0 64 64" role="img" aria-label="${sr.toFixed(1)} percent saved"><circle cx="32" cy="32" r="26" fill="none" stroke="var(--trk)" stroke-width="8"/><circle cx="32" cy="32" r="26" fill="none" stroke="var(--bar)" stroke-width="8" stroke-linecap="round" stroke-dasharray="${(Math.max(0, Math.min(100, sr)) * 1.634).toFixed(1)} 163.4" transform="rotate(-90 32 32)"/></svg></div><div class="sub">of income saved</div></div></section>
<section class="two"><div class="glass pad"><div class="hd"><h2 class="h">Cash Flow</h2>${legend}</div>${bars(ms)}</div>
<div class="glass pad"><div class="hd"><h2 class="h">Category Spending</h2></div><div style="display:flex;align-items:center;justify-content:space-around;gap:20px;flex-wrap:wrap">${donut(ym)}</div></div></section>
<section class="glass pad"><div class="hd" style="margin-bottom:8px"><h2 class="h">Recent Transactions</h2><a class="lnk" href="#transactions">View All</a></div>${table(rec)}</section>`
    );
  };
  const fl = () =>
    S.tx
      .filter(
        (t) =>
          (ui.all || t.date.startsWith(ym)) &&
          (ui.type === "all" || (ui.type === "inc") === t.amt > 0) &&
          (ui.cat === "all" || t.cat === ui.cat) &&
          (!ui.q || (t.desc + " " + t.cat).toLowerCase().includes(ui.q.toLowerCase())),
      )
      .sort(byDate);
  const list = () => {
    const a = fl(),
      pg = Math.max(1, Math.ceil(a.length / 10));
    ui.page = Math.min(ui.page, pg);
    const i = a.reduce((x, t) => (t.amt > 0 ? x + t.amt : x), 0),
      e = a.reduce((x, t) => (t.amt < 0 ? x - t.amt : x), 0);
    return `<section class="three" style="margin-bottom:20px"><div class="glass pad"><div class="lbl">Income in view</div><div class="big pos">${money(i, 1)}</div></div><div class="glass pad"><div class="lbl">Expenses in view</div><div class="big neg">${money(-e)}</div></div><div class="glass pad"><div class="lbl">Net</div><div class="big">${money(i - e, 1)}</div></div></section>
<div class="glass pad">${table(a.slice((ui.page - 1) * 10, ui.page * 10))}<div class="tools" style="margin:14px 0 0;justify-content:space-between"><span class="sub">${a.length} transaction${a.length === 1 ? "" : "s"} · page ${ui.page} of ${pg}</span><div class="acts"><button class="btn2" data-a="pg" data-d="-1" ${ui.page <= 1 ? "disabled" : ""}>Previous</button><button class="btn2" data-a="pg" data-d="1" ${ui.page >= pg ? "disabled" : ""}>Next</button></div></div></div>`;
  };
  V.transactions = () =>
    head("Transactions", "Every income and expense, in one place.", ui.all ? "" : mnav()) +
    `<div class="glass pad"><div class="tools" style="margin:0"><label class="fld" style="flex:1;min-width:200px"><span style="position:absolute;left:-9999px">Search transactions</span><input id="q" type="search" placeholder="Search transactions" value="${esc(ui.q)}"></label>
${[
  ["all", "All"],
  ["inc", "Income"],
  ["exp", "Expenses"],
]
  .map(
    ([v, l]) =>
      `<button class="fc ${ui.type === v ? "on" : ""}" data-a="ftype" data-v="${v}" aria-pressed="${ui.type === v}">${l}</button>`,
  )
  .join("")}
<label class="fld"><span style="position:absolute;left:-9999px">Category</span><select id="fcat" style="min-height:44px;border-radius:999px"><option value="all">All categories</option>${["Income", ...Object.keys(CATS)].map((c) => `<option ${ui.cat === c ? "selected" : ""}>${c}</option>`).join("")}</select></label>
<button class="fc ${ui.all ? "on" : ""}" data-a="scope" aria-pressed="${ui.all}">All time</button></div></div><div id="txList">${list()}</div>`;
  V.budgets = () => {
    const B = S.budgets,
      ks = Object.keys(B),
      L = ks.reduce((a, c) => a + B[c], 0),
      Sp = ks.reduce((a, c) => a + spent(ym, c), 0),
      pc = L ? Math.min(100, (Sp / L) * 100) : 0;
    const card = (c) => {
      const sp = spent(ym, c),
        lim = B[c],
        p = lim ? (sp / lim) * 100 : 0,
        over = sp > lim,
        col = over ? "#E11D48" : CATS[c];
      return `<div class="glass pad"><div style="display:flex;justify-content:space-between;align-items:flex-start"><svg width="84" height="84" viewBox="0 0 64 64" role="img" aria-label="${Math.round(p)} percent used"><circle cx="32" cy="32" r="26" fill="none" stroke="var(--trk)" stroke-width="7"/><circle cx="32" cy="32" r="26" fill="none" stroke="${col}" stroke-width="7" stroke-linecap="round" stroke-dasharray="${(Math.min(100, p) * 1.634).toFixed(1)} 163.4" transform="rotate(-90 32 32)"/><text x="32" y="37" text-anchor="middle" font-size="14" font-weight="700" fill="var(--tx)">${Math.round(p)}%</text></svg><button class="ab" data-a="budget" data-c="${c}" aria-label="Edit ${c} budget">${ic("edit")}</button></div><div style="font-weight:600;font-size:16px;margin-top:14px">${c}</div><div class="sub" style="margin-top:2px">${money(sp).replace(".00", "")} of ${money(lim).replace(".00", "")}</div><div class="${over || p >= 85 ? "neg" : ""}" style="margin-top:10px;font-size:13px;font-weight:600">${over ? "Over by " + money(sp - lim).replace(".00", "") : p >= 85 ? "Near the limit" : money(lim - sp).replace(".00", "") + " left"}</div></div>`;
    };
    return (
      head(
        "Budgets",
        ml(ym) + " spending limits.",
        mnav() + '<button class="cta" data-a="budget">Set Budget</button>',
      ) +
      `<section class="glass pad hero"><div style="display:flex;justify-content:space-between;align-items:flex-end;flex-wrap:wrap;gap:12px"><div><div class="lbl">Total spent this month</div><div class="big" style="font-size:38px">${money(Sp).replace(".00", "")} <span style="font-size:18px;font-weight:500;color:#FFE4EC">of ${money(L).replace(".00", "")}</span></div></div><div style="font-size:18px;font-weight:600">${L - Sp >= 0 ? money(L - Sp).replace(".00", "") + " left" : "Over by " + money(Sp - L).replace(".00", "")}</div></div><div class="trk" style="margin-top:16px;background:rgba(255,255,255,.25)"><i style="width:${pc}%;background:#fff"></i></div></section>${ks.length ? `<section class="three">${ks.map(card).join("")}</section>` : '<p class="empty glass">No budgets yet. Press Set Budget to add one.</p>'}`
    );
  };
  V.reports = () => {
    const ms = Array.from({ length: ui.range }, (_, k) => shift(ym, k - ui.range + 1)),
      t = tot(ym),
      p = tot(shift(ym, -1)),
      sr = t.i ? ((t.i - t.e) / t.i) * 100 : 0,
      psr = p.i ? ((p.i - p.e) / p.i) * 100 : null,
      ce = chg(t.e, p.e);
    const cs = Object.keys(CATS)
        .map((c) => [c, ms.reduce((a, m) => a + spent(m, c), 0)])
        .filter((x) => x[1] > 0)
        .sort((a, b) => b[1] - a[1]),
      T = cs.reduce((a, x) => a + x[1], 0),
      top = Object.keys(CATS)
        .map((c) => [c, spent(ym, c)])
        .sort((a, b) => b[1] - a[1])[0];
    return (
      head(
        "Reports",
        "See where your money goes over time.",
        mnav() +
          `<div class="seg" role="group" aria-label="Range">${[3, 6].map((n) => `<button data-a="range" data-n="${n}" class="${ui.range === n ? "on" : ""}" aria-pressed="${ui.range === n}">${n} months</button>`).join("")}</div>`,
      ) +
      `<section class="two"><div class="glass pad"><div class="hd"><h2 class="h">Income vs Expenses</h2>${legend}</div>${bars(ms)}</div>
<div class="glass pad"><div class="hd"><h2 class="h">Top Categories</h2></div><div style="display:flex;flex-direction:column;gap:18px">${cs.map(([c, v]) => `<div><div class="bar2">${c}<span>${money(v).replace(".00", "")} · ${Math.round((v / T) * 100)}%</span></div><div class="trk"><i style="width:${(v / T) * 100}%;background:${CATS[c]}"></i></div></div>`).join("") || '<p class="empty">No expenses in this range.</p>'}</div></div></section>
<section class="three">${stat("Savings rate", "up", "var(--pos)", sr.toFixed(1) + "%", psr == null ? "No data for last month." : "Last month: " + psr.toFixed(1) + "%")}${stat("Spending", "down", "var(--neg)", ce == null ? "n/a" : fc(ce), money(t.e) + " this month vs " + money(p.e) + " last month.")}${stat("Top category", "wal", "var(--acct)", top && top[1] > 0 ? top[0] : "n/a", top && top[1] > 0 && t.e ? Math.round((top[1] / t.e) * 100) + "% of spending this month." : "No expenses this month.")}</section>`
    );
  };
  V.backup = () =>
    head("Backup", "Your data stays in this browser. Copy it to keep a backup.") +
    `<section class="two" style="grid-template-columns:1fr">
<div class="glass pad form"><h2 class="h">Data</h2><label class="fld" for="bk">Backup text<textarea id="bk" spellcheck="false" placeholder="Press Show Backup, or paste a backup here and press Import."></textarea></label><p class="err" id="bkMsg" role="status"></p><div class="row2" style="justify-content:flex-start"><button class="btn2" data-a="bshow">Show Backup</button><button class="btn2" data-a="bcsv">Show CSV</button><button class="btn2" data-a="bcopy">Copy</button><button class="cta" data-a="bimp">Import</button><button class="btn2" data-a="breset">Reset Sample Data</button></div></div></section>`;
  const notes = () => {
    const n = S.notif,
      out = [],
      t = tot(ym),
      L = ml(ym),
      f = (x) => money(x).replace(".00", "");
    if (n.budget)
      Object.keys(S.budgets).forEach((c) => {
        const sp = spent(ym, c),
          lim = S.budgets[c],
          p = (sp / lim) * 100;
        if (p >= 100)
          out.push({
            k: "b-" + ym + c + "o",
            t: c + " budget exceeded",
            d: "You spent " + f(sp) + " of your " + f(lim) + " limit in " + L + ".",
            c: "var(--neg)",
          });
        else if (p >= 85)
          out.push({
            k: "b-" + ym + c + "n",
            t: c + " budget almost used",
            d: Math.round(p) + "% used. " + f(lim - sp) + " left for " + L + ".",
            c: "#F59E0B",
          });
      });
    if (n.large)
      inM(ym)
        .filter((x) => x.amt <= -n.largeAmt)
        .sort(byDate)
        .forEach((x) =>
          out.push({
            k: "l" + x.id,
            t: "Large expense",
            d: money(-x.amt) + " on " + x.desc + " (" + x.cat + ", " + dl(x.date) + ").",
            c: "var(--neg)",
          }),
        );
    if (n.income)
      inM(ym)
        .filter((x) => x.amt > 0)
        .sort(byDate)
        .slice(0, 2)
        .forEach((x) =>
          out.push({
            k: "i" + x.id,
            t: "Income received",
            d: money(x.amt) + " from " + x.desc + " on " + dl(x.date) + ".",
            c: "var(--pos)",
          }),
        );
    if (n.summary && t.i)
      out.push({
        k: "s-" + ym,
        t: L + " summary",
        d: "You saved " + (((t.i - t.e) / t.i) * 100).toFixed(1) + "% of your income so far.",
        c: "#6366F1",
      });
    return out;
  };
  const unread = () => notes().filter((x) => !S.read[x.k]).length;
  V.notifications = () => {
    const a = notes().filter((x) => !ui.unread || !S.read[x.k]);
    return (
      head(
        "Notifications",
        unread() + " unread · " + ml(ym),
        `<div class="seg" role="group" aria-label="Filter">${[
          [0, "All"],
          [1, "Unread"],
        ]
          .map(
            ([v, l]) =>
              `<button data-a="nf" data-v="${v}" class="${!!ui.unread === !!v ? "on" : ""}" aria-pressed="${!!ui.unread === !!v}">${l}</button>`,
          )
          .join("")}</div><button class="btn2" data-a="readall">Mark all as read</button>`,
      ) +
      `<section class="glass pad">${a.map((x) => `<div class="nl ${S.read[x.k] ? "" : "un"}"><i style="background:${x.c}"></i><div style="flex:1;min-width:0"><div style="font-weight:600">${esc(x.t)}</div><div class="sub">${esc(x.d)}</div></div><button class="btn2" data-a="read" data-k="${x.k}">${S.read[x.k] ? "Mark unread" : "Mark read"}</button></div>`).join("") || '<p class="empty">You are all caught up.</p>'}</section><p class="sub" style="padding:0 8px">Choose which alerts you get in Settings.</p>`
    );
  };
  const sw = (id, l, d, on) =>
    `<label class="sw" for="${id}"><span><b>${l}</b><span class="sub">${d}</span></span><input id="${id}" type="checkbox" ${on ? "checked" : ""}></label>`;
  V.preferences = () => {
    const th = document.documentElement.dataset.theme || "system",
      n = S.notif;
    return (
      head("Settings", "Make the tracker work the way you like.") +
      `<section class="two" style="grid-template-columns:1fr 1fr;align-items:start"><form class="glass pad form" id="setForm"><h2 class="h">Appearance and currency</h2><div class="fld">Theme<div class="seg" role="group" aria-label="Theme" style="align-self:flex-start">${["system", "light", "dark"].map((v) => `<button type="button" data-a="th" data-v="${v}" class="${th === v ? "on" : ""}" aria-pressed="${th === v}">${v[0].toUpperCase() + v.slice(1)}</button>`).join("")}</div></div><label class="fld" for="sRate">Riel per US dollar<input id="sRate" type="number" min="1" step="1" value="${S.rate}"></label><div class="row2"><button class="cta" type="submit">Save</button></div></form>
<form class="glass pad form" id="ntForm"><h2 class="h">Notifications</h2>${sw("nB", "Budget alerts", "When a budget is almost used or exceeded.", n.budget)}${sw("nI", "Income received", "When money comes in.", n.income)}${sw("nL", "Large expenses", "When one expense reaches your limit.", n.large)}<label class="fld" for="nA">Large expense limit (USD)<input id="nA" type="number" min="1" step="1" value="${n.largeAmt}"></label>${sw("nS", "Monthly summary", "A recap of your savings rate.", n.summary)}<div class="row2"><button class="cta" type="submit">Save Notifications</button></div></form></section>`
    );
  };
  const AC = ["#C2185B", "#6366F1", "#0D9488", "#D97706", "#7C3AED"];
  V.account = () => {
    const m = new Set(S.tx.map((x) => x.date.slice(0, 7))).size;
    return (
      head("Account", "Your profile and data.") +
      `<section class="two" style="grid-template-columns:1fr 1.2fr;align-items:start"><div class="glass pad" style="text-align:center"><div class="av" style="width:96px;height:96px;font-size:36px;margin:0 auto 14px;background:${S.color}">${esc((S.name[0] || "U").toUpperCase())}</div><div style="font-size:20px;font-weight:700">${esc(S.name)}</div><div class="sub">${esc(S.email || "No email added")}</div><div class="sub" style="margin-top:14px">${S.tx.length} transactions across ${m} months</div></div>
<form class="glass pad form" id="accForm"><h2 class="h">Profile</h2><label class="fld" for="aName">Display name<input id="aName" value="${esc(S.name)}" maxlength="24"></label><label class="fld" for="aMail">Email<input id="aMail" type="email" value="${esc(S.email)}" placeholder="you@example.com"></label><div class="fld">Avatar color<div class="acts">${AC.map((c) => `<button type="button" class="sq${S.color === c ? " on" : ""}" data-a="color" data-v="${c}" style="background:${c}" aria-label="Avatar color ${c}" aria-pressed="${S.color === c}"></button>`).join("")}</div></div><p class="err" id="accErr" role="alert"></p><div class="row2"><button class="cta" type="submit">Save Profile</button></div></form></section>
<section class="glass pad form"><h2 class="h">Danger zone</h2><p class="sub" style="margin:0">Erase every transaction, budget and setting stored in this browser. This cannot be undone.</p><div class="row2" style="justify-content:flex-start"><button class="btn2" data-a="wipe" style="color:var(--neg)">Erase All My Data</button></div></section>`
    );
  };
  const render = () => {
    const v = location.hash.slice(1),
      k = V[v] ? v : "dashboard";
    document.querySelectorAll("#nav a").forEach((a) => {
      const on = a.getAttribute("href") === "#" + k;
      a.classList.toggle("on", on);
      on ? a.setAttribute("aria-current", "page") : a.removeAttribute("aria-current");
    });
    $("#view").innerHTML = V[k]();
    const av = $("#av"),
      u = unread(),
      c = $("#cnt");
    av.textContent = (S.name[0] || "U").toUpperCase();
    av.style.background = S.color;
    c.textContent = u > 9 ? "9+" : u;
    c.style.display = u ? "grid" : "none";
    $("#bell").setAttribute("aria-label", "Notifications, " + u + " unread");
  };
  const toast = (m, u) => {
    const t = $("#toast");
    t.innerHTML = esc(m) + (u ? '<button data-a="undo">Undo</button>' : "");
    t.style.display = "flex";
    clearTimeout(tt);
    tt = setTimeout(() => (t.style.display = "none"), 5000);
  };
  const setCats = () => {
    $("#fCat").innerHTML = (dType === "inc" ? ["Income"] : Object.keys(CATS))
      .map((c) => `<option>${c}</option>`)
      .join("");
  };
  const setType = (v) => {
    dType = v;
    document.querySelectorAll("[data-a=dtype]").forEach((b) => {
      const on = b.dataset.v === v;
      b.classList.toggle("on", on);
      b.setAttribute("aria-pressed", on);
    });
    setCats();
  };
  const openTx = (id) => {
    edId = id || null;
    const t = S.tx.find((x) => x.id === id);
    $("#txT").textContent = t ? "Edit Transaction" : "New Transaction";
    $("#txErr").textContent = "";
    setType(t && t.amt > 0 ? "inc" : "exp");
    if (t) {
      $("#fCat").value = t.cat;
      $("#fAmt").value = Math.abs(t.amt);
      $("#fDate").value = t.date;
      $("#fDesc").value = t.desc;
    } else {
      $("#fAmt").value = "";
      $("#fDate").value = new Date().toISOString().slice(0, 10);
      $("#fDesc").value = "";
    }
    $("#txDlg").showModal();
  };
  const openBud = (c) => {
    $("#bCat").innerHTML = Object.keys(CATS)
      .map((x) => `<option>${x}</option>`)
      .join("");
    if (c) $("#bCat").value = c;
    $("#bLim").value = c ? S.budgets[c] : "";
    $("#bdErr").textContent = "";
    $("#budDlg").showModal();
  };
  const theme = () => {
    let t;
    try {
      t = localStorage.getItem("ift-theme");
    } catch (e) {}
    if (t) document.documentElement.dataset.theme = t;
  };
  const A = {
    add: () => openTx(),
    edit: (b) => openTx(+b.dataset.id),
    close: (b) => b.closest("dialog").close(),
    del: (b) => {
      const i = S.tx.findIndex((t) => t.id === +b.dataset.id);
      if (i < 0) return;
      undo = S.tx.splice(i, 1)[0];
      save();
      render();
      toast("Transaction deleted.", 1);
    },
    undo: () => {
      if (undo) {
        S.tx.push(undo);
        undo = null;
        save();
        render();
        $("#toast").style.display = "none";
      }
    },
    m: (b) => {
      ym = shift(ym, +b.dataset.d);
      ui.page = 1;
      render();
    },
    ftype: (b) => {
      ui.type = b.dataset.v;
      ui.page = 1;
      render();
    },
    scope: () => {
      ui.all = !ui.all;
      ui.page = 1;
      render();
    },
    pg: (b) => {
      ui.page += +b.dataset.d;
      $("#txList").innerHTML = list();
    },
    range: (b) => {
      ui.range = +b.dataset.n;
      render();
    },
    dtype: (b) => setType(b.dataset.v),
    budget: (b) => openBud(b.dataset.c),
    bremove: () => {
      delete S.budgets[$("#bCat").value];
      save();
      $("#budDlg").close();
      render();
    },
    theme: () => {
      const d = document.documentElement,
        dark = d.dataset.theme
          ? d.dataset.theme === "dark"
          : matchMedia("(prefers-color-scheme: dark)").matches,
        n = dark ? "light" : "dark";
      d.dataset.theme = n;
      try {
        localStorage.setItem("ift-theme", n);
      } catch (e) {}
    },
    bshow: () => {
      $("#bk").value = JSON.stringify(S, null, 1);
      $("#bkMsg").textContent = "Backup ready. Press Copy and keep it somewhere safe.";
    },
    bcsv: () => {
      $("#bk").value =
        "date,category,description,amount\n" +
        S.tx
          .slice()
          .sort(byDate)
          .map((t) => [t.date, t.cat, '"' + t.desc.replace(/"/g, '""') + '"', t.amt].join(","))
          .join("\n");
      $("#bkMsg").textContent = "CSV ready. Press Copy to paste it into a spreadsheet.";
    },
    bcopy: () => {
      const e = $("#bk");
      e.select();
      (navigator.clipboard ? navigator.clipboard.writeText(e.value) : Promise.reject()).then(
        () => ($("#bkMsg").textContent = "Copied."),
        () => {
          try {
            document.execCommand("copy");
            $("#bkMsg").textContent = "Copied.";
          } catch (x) {
            $("#bkMsg").textContent = "Select the text and copy it manually.";
          }
        },
      );
    },
    bimp: () => {
      try {
        const d = JSON.parse($("#bk").value);
        if (!d || !Array.isArray(d.tx) || !d.budgets) throw 0;
        S = d;
        norm();
        S.rate = +S.rate || 4000;
        S.name = S.name || "User";
        S.next = Math.max(0, ...S.tx.map((t) => t.id)) + 1;
        save();
        $("#bkMsg").textContent = "Backup imported.";
        ym =
          S.tx
            .map((t) => t.date.slice(0, 7))
            .sort()
            .pop() || ym;
      } catch (e) {
        $("#bkMsg").textContent = "That text is not a valid backup.";
      }
    },
    breset: () => {
      S = seed();
      norm();
      save();
      ym = "2026-11";
      render();
      toast("Sample data restored.");
    },
    nf: (b) => {
      ui.unread = b.dataset.v === "1";
      render();
    },
    readall: () => {
      notes().forEach((x) => (S.read[x.k] = true));
      save();
      render();
    },
    read: (b) => {
      S.read[b.dataset.k] = !S.read[b.dataset.k];
      save();
      render();
    },
    th: (b) => {
      const v = b.dataset.v,
        d = document.documentElement;
      try {
        v === "system"
          ? localStorage.removeItem("ift-theme")
          : localStorage.setItem("ift-theme", v);
      } catch (e) {}
      v === "system" ? d.removeAttribute("data-theme") : (d.dataset.theme = v);
      render();
    },
    color: (b) => {
      S.color = b.dataset.v;
      save();
      render();
    },
    wipe: (b) => {
      if (!b.dataset.sure) {
        b.dataset.sure = 1;
        b.textContent = "Tap again to erase everything";
        return;
      }
      S = { tx: [], next: 1, rate: 4000, name: "User", budgets: {} };
      norm();
      save();
      ym = new Date().toISOString().slice(0, 7);
      location.hash = "#dashboard";
      render();
      toast("All data erased.");
    },
  };
  document.addEventListener("click", (e) => {
    const b = e.target.closest("[data-a]");
    if (b && A[b.dataset.a]) A[b.dataset.a](b);
  });
  document.addEventListener("input", (e) => {
    if (e.target.id === "q") {
      ui.q = e.target.value;
      ui.page = 1;
      $("#txList").innerHTML = list();
    }
  });
  document.addEventListener("change", (e) => {
    if (e.target.id === "fcat") {
      ui.cat = e.target.value;
      ui.page = 1;
      $("#txList").innerHTML = list();
    }
  });
  document.addEventListener("submit", (e) => {
    e.preventDefault();
    const f = e.target.id;
    if (f === "txForm") {
      const a = parseFloat($("#fAmt").value),
        d = $("#fDate").value,
        s = $("#fDesc").value.trim();
      if (!(a > 0) || !d || !s) {
        $("#txErr").textContent = "Enter an amount above zero, a date and a description.";
        return;
      }
      const o = {
        date: d,
        cat: $("#fCat").value,
        desc: s,
        amt: Math.round((dType === "inc" ? a : -a) * 100) / 100,
      };
      if (edId)
        Object.assign(
          S.tx.find((t) => t.id === edId),
          o,
        );
      else S.tx.push({ id: S.next++, ...o });
      save();
      $("#txDlg").close();
      ym = d.slice(0, 7);
      render();
      toast("Transaction saved.");
    }
    if (f === "budForm") {
      const v = parseFloat($("#bLim").value);
      if (!(v > 0)) {
        $("#bdErr").textContent = "Enter a limit above zero.";
        return;
      }
      S.budgets[$("#bCat").value] = v;
      save();
      $("#budDlg").close();
      render();
    }
    if (f === "setForm") {
      S.rate = Math.max(1, +$("#sRate").value || 4000);
      save();
      toast("Settings saved.");
    }
    if (f === "ntForm") {
      Object.assign(S.notif, {
        budget: $("#nB").checked,
        income: $("#nI").checked,
        large: $("#nL").checked,
        summary: $("#nS").checked,
        largeAmt: Math.max(1, +$("#nA").value || 300),
      });
      save();
      render();
      toast("Notification settings saved.");
    }
    if (f === "accForm") {
      const m = $("#aMail").value.trim();
      if (m && !/^\S+@\S+\.\S+$/.test(m)) {
        $("#accErr").textContent = "Enter a valid email address.";
        return;
      }
      S.name = $("#aName").value.trim() || "User";
      S.email = m;
      save();
      render();
      toast("Profile saved.");
    }
  });
  addEventListener("hashchange", () => {
    ui.page = 1;
    render();
    scrollTo(0, 0);
  });
  theme();
  render();
})();
