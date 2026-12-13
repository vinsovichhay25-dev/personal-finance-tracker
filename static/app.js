const byId = id => document.getElementById(id);
const dialog = byId("txDlg");
const form = byId("txForm");
const typeInput = byId("fType");
const amountInput = byId("fAmt");
const categoryInput = byId("fCat");
const viewAll = byId("viewAll");

// Demo data stays in memory until the Flask routes are connected.
const categories = [
  { id: 1, name: "Food", kind: "expense", color: "#F59E0B" },
  { id: 2, name: "Housing", kind: "expense", color: "#3B82F6" },
  { id: 3, name: "Utilities", kind: "expense", color: "#14B8A6" },
  { id: 4, name: "Transport", kind: "expense", color: "#8B5CF6" },
  { id: 5, name: "Entertainment", kind: "expense", color: "#EC4899" },
  { id: 6, name: "Shopping", kind: "expense", color: "#6366F1" },
  { id: 7, name: "Income", kind: "income", color: "#10B981" }
];

const transactions = [
  { transaction_date: "2026-11-16", category_id: 1, cents: 4550, description: "Grocery shopping at Aeon" },
  { transaction_date: "2026-11-15", category_id: 7, cents: 80000, description: "Freelance Web Dev" },
  { transaction_date: "2026-11-14", category_id: 4, cents: 350, description: "TukTuk / PassApp ride" },
  { transaction_date: "2026-11-12", category_id: 3, cents: 3500, description: "Monthly Internet Bill" },
  { transaction_date: "2026-11-10", category_id: 1, cents: 25450, description: "Groceries" },
  { transaction_date: "2026-11-09", category_id: 3, cents: 6500, description: "Electricity" },
  { transaction_date: "2026-11-08", category_id: 4, cents: 11650, description: "Travel" },
  { transaction_date: "2026-11-07", category_id: 5, cents: 8000, description: "Concert tickets" },
  { transaction_date: "2026-11-06", category_id: 6, cents: 35000, description: "Shopping" },
  { transaction_date: "2026-11-03", category_id: 2, cents: 90000, description: "Rent" },
  { transaction_date: "2026-11-01", category_id: 7, cents: 370000, description: "Salary" }
];

const earlierMonths = [
  ["2026-06", 4200, 1900], ["2026-07", 4100, 2100], ["2026-08", 4300, 1750],
  ["2026-09", 4000, 2000], ["2026-10", 4250, 1950]
];
for (const [month, income, expense] of earlierMonths) {
  transactions.push(
    { transaction_date: month + "-01", category_id: 7, cents: income * 100, description: "Salary" },
    { transaction_date: month + "-02", category_id: 2, cents: expense * 100, description: "Housing" }
  );
}

let selectedMonth = "2026-11";
let editing = null;
let expanded = false;
const demoKhrPerDollar = 4000;
const usd = new Intl.NumberFormat("en-US", { style: "currency", currency: "USD" });

function categoryFor(entry) {
  return categories.find(category => category.id === entry.category_id);
}

function monthAt(offset) {
  const date = new Date(selectedMonth + "-01T00:00:00Z");
  date.setUTCMonth(date.getUTCMonth() + offset);
  return date.toISOString().slice(0, 7);
}

function monthlySummary(month) {
  const entries = transactions.filter(entry => entry.transaction_date.startsWith(month + "-"));
  const totals = { income: 0, expense: 0 };
  for (const entry of entries) {
    totals[categoryFor(entry).kind] += entry.cents;
  }
  return { ...totals, entries };
}

function highlightSection() {
  const section = location.hash || "#dashboard";
  for (const link of document.querySelectorAll("#nav a[href]")) {
    link.classList.toggle("on", link.hash === section);
  }
}

window.addEventListener("hashchange", highlightSection);
highlightSection();

byId("themeBtn").addEventListener("click", event => {
  const dark = document.documentElement.dataset.theme !== "dark";
  document.documentElement.dataset.theme = dark ? "dark" : "light";
  event.currentTarget.setAttribute("aria-pressed", String(dark));
});

function fillCategories() {
  const matches = categories.filter(category => category.kind === typeInput.value);
  categoryInput.replaceChildren(...matches.map(c => new Option(c.name, c.id)));
}

function openForm(entry = null) {
  editing = entry;
  form.reset();
  amountInput.setCustomValidity("");
  byId("dialogTitle").textContent = entry ? "Edit Transaction" : "New Transaction";
  typeInput.value = entry ? categoryFor(entry).kind : "expense";
  fillCategories();
  if (entry) {
    categoryInput.value = entry.category_id;
    amountInput.value = (entry.cents / 100).toFixed(2);
    byId("fDate").value = entry.transaction_date;
    byId("fDesc").value = entry.description;
  }
  dialog.showModal();
}

byId("addBtn").addEventListener("click", () => openForm());
byId("cancelBtn").addEventListener("click", () => dialog.close());
typeInput.addEventListener("change", fillCategories);
amountInput.addEventListener("input", () => amountInput.setCustomValidity(""));

form.addEventListener("submit", event => {
  event.preventDefault();
  const cents = Math.round(amountInput.valueAsNumber * 100);
  if (!Number.isSafeInteger(cents) || cents <= 0 || cents / 100 !== amountInput.valueAsNumber) {
    amountInput.setCustomValidity("Enter a positive amount in whole cents.");
  }
  if (!form.reportValidity()) return;

  const entry = {
    category_id: Number(categoryInput.value),
    transaction_date: byId("fDate").value,
    description: byId("fDesc").value.trim(),
    cents
  };
  if (categoryFor(entry)?.kind !== typeInput.value || !entry.description) return;

  if (editing) {
    Object.assign(editing, entry);
  } else {
    transactions.unshift(entry);
  }
  dialog.close();
  selectedMonth = entry.transaction_date.slice(0, 7);
  expanded = true;
  renderDashboard();
});

function renderTransactions(entries) {
  const body = byId("txTableBody");
  body.replaceChildren();
  viewAll.hidden = entries.length <= 4;
  viewAll.textContent = expanded ? "Show Less" : "View All";
  viewAll.setAttribute("aria-expanded", String(expanded));
  if (!entries.length) {
    const cell = body.insertRow().insertCell();
    cell.colSpan = 5;
    cell.textContent = "No transactions this month.";
    return;
  }

  entries.sort((a, b) => b.transaction_date.localeCompare(a.transaction_date));
  for (const entry of entries.slice(0, expanded ? entries.length : 4)) {
    const category = categoryFor(entry);
    const income = category.kind === "income";
    const row = byId("transactionRow").content.querySelector("tr").cloneNode(true);
    row.cells[0].textContent = new Date(entry.transaction_date).toLocaleDateString(
      "en-US", { month: "short", day: "numeric", year: "numeric", timeZone: "UTC" }
    );
    row.querySelector(".tag b").style.background = category.color;
    row.querySelector(".tag").append(category.name);
    row.cells[2].textContent = entry.description;
    row.cells[3].textContent = (income ? "+" : "-") + usd.format(entry.cents / 100);
    row.cells[3].classList.add(income ? "pos" : "neg");
    row.querySelector(".edit").onclick = () => openForm(entry);
    row.querySelector(".delete").onclick = () => {
      if (!confirm("Remove this transaction from the demo?")) return;
      transactions.splice(transactions.indexOf(entry), 1);
      renderDashboard();
    };
    body.append(row);
  }
}

function showAmount(id, cents) {
  byId(id).textContent = usd.format(cents / 100);
  const riel = cents * (demoKhrPerDollar / 100);
  byId(id + "Khr").textContent = "៛" + riel.toLocaleString("en-US");
}

function showChange(id, current, previous) {
  const badge = byId(id);
  badge.hidden = previous === 0;
  if (previous === 0) return;
  const percent = (current - previous) / previous * 100;
  badge.textContent = (percent > 0 ? "+" : "") + percent.toFixed(1) + "%";
  badge.title = "Compared with the previous month";
}

function renderDashboard() {
  const { income, expense, entries } = monthlySummary(selectedMonth);
  const previous = monthlySummary(monthAt(-1));
  byId("monthLabel").textContent = new Date(selectedMonth + "-01").toLocaleDateString(
    "en-US", { month: "long", year: "numeric", timeZone: "UTC" }
  );
  byId("prevMonth").disabled = selectedMonth === "0001-01";
  byId("nextMonth").disabled = selectedMonth === "9999-12";
  showAmount("totalIncome", income);
  showAmount("totalExpenses", expense);
  showAmount("netBalance", income - expense);
  showChange("incomeChange", income, previous.income);
  showChange("expenseChange", expense, previous.expense);
  const rate = income ? (income - expense) / income * 100 : 0;
  byId("savingsRate").textContent = rate.toFixed(1) + "%";
  byId("savingsRing").setAttribute("stroke-dasharray", Math.max(rate, 0) + " 100");

  const months = Array.from({ length: 6 }, (_, index) => {
    const month = monthAt(index - 5);
    const totals = monthlySummary(month);
    const label = new Date(month + "-01").toLocaleDateString("en-US", { month: "short", timeZone: "UTC" });
    return { label, income: totals.income / 100, expense: totals.expense / 100 };
  });
  const spending = categories.filter(c => c.kind === "expense").map(category => {
    const cents = entries.filter(entry => entry.category_id === category.id)
      .reduce((sum, entry) => sum + entry.cents, 0);
    return { ...category, amount: cents / 100 };
  });
  renderCashFlow(months);
  renderCategoryDonut(spending.filter(c => c.amount > 0));
  renderTransactions(entries);
}

function changeMonth(offset) {
  selectedMonth = monthAt(offset);
  expanded = false;
  renderDashboard();
}

byId("prevMonth").onclick = () => changeMonth(-1);
byId("nextMonth").onclick = () => changeMonth(1);
viewAll.onclick = () => {
  expanded = !expanded;
  renderTransactions(monthlySummary(selectedMonth).entries);
};

function renderCashFlow(months) {
  const container = byId("cashFlowChart");
  const rawMax = Math.max(0, ...months.flatMap(m => [m.income, m.expense]));
  if (!rawMax) {
    container.textContent = "No cash flow in this period.";
    return;
  }
  // Round up to a power-of-ten interval and keep all four ticks on whole cents.
  const interval = Math.max(1, 10 ** Math.floor(Math.log10(rawMax)));
  const maxVal = Math.ceil(rawMax / interval) * interval;

  const chartLeft = 65;
  const chartBottom = 196;
  const chartHeight = 176;
  const groupWidth = (590 - chartLeft) / months.length;
  const barWidth = 28;

  let svg = `<svg viewBox="0 0 600 230" width="100%">`;

  // Draw the five grid lines and their labels.
  for (let step = 0; step <= 4; step++) {
    const val = (maxVal / 4) * step;
    const y = chartBottom - (step / 4) * chartHeight;
    const label = "$" + val.toLocaleString("en-US", { maximumFractionDigits: 2 });

    svg += `
      <line x1="${chartLeft}" x2="590" y1="${y}" y2="${y}" stroke="var(--line)" />
      <text x="${chartLeft - 8}" y="${y + 4}" text-anchor="end" font-size="11" fill="var(--mut)">${label}</text>
    `;
  }

  // Draw income and expense bars with data for the tooltip.
  months.forEach((m, i) => {
    const center = chartLeft + groupWidth * i + groupWidth / 2;
    const incHeight = (m.income / maxVal) * chartHeight;
    const expHeight = (m.expense / maxVal) * chartHeight;

    svg += `
      <rect class="bar-rect" x="${center - barWidth - 2}" y="${chartBottom - incHeight}" width="${barWidth}" height="${incHeight}" rx="8" fill="var(--bar)"
        data-tip="${m.label} Income: ${usd.format(m.income)}" />
      <rect class="bar-rect" x="${center + 2}" y="${chartBottom - expHeight}" width="${barWidth}" height="${expHeight}" rx="8" fill="#6366F1"
        data-tip="${m.label} Expenses: ${usd.format(m.expense)}" />
      <text x="${center}" y="220" text-anchor="middle" font-size="12" fill="var(--mut)">${m.label}</text>
    `;
  });

  svg += `</svg><div class="chart-tip" id="barTip"></div>`;

  container.innerHTML = svg;

  // Keep the tooltip inside the visible part of a scrollable chart.
  const tip = document.getElementById("barTip");
  container.querySelectorAll(".bar-rect").forEach(bar => {
    bar.addEventListener("mousemove", e => {
      const rect = container.getBoundingClientRect();
      tip.textContent = bar.dataset.tip;
      const halfWidth = tip.offsetWidth / 2;
      const x = Math.max(halfWidth, Math.min(e.clientX - rect.left, rect.width - halfWidth));
      tip.style.left = `${container.scrollLeft + x}px`;
      tip.style.top = `${Math.max(tip.offsetHeight * 1.2, e.clientY - rect.top)}px`;
      tip.classList.add("show");
    });

    bar.addEventListener("mouseleave", () => {
      tip.classList.remove("show");
    });
  });
}

function renderCategoryDonut(categories) {
  const container = byId("categoryChart");
  const total = categories.reduce((sum, c) => sum + c.amount, 0);
  if (!total) {
    container.textContent = "No expenses this month.";
    return;
  }
  const circumference = 2 * Math.PI * 64; // Radius = 64
  let offset = 0;

  // Build each colored ring slice.
  const arcs = categories.map(c => {
    const sliceLen = (c.amount / total) * circumference;
    const circle = `<circle cx="90" cy="90" r="64" stroke="${c.color}"
      stroke-dasharray="${sliceLen.toFixed(1)} ${(circumference - sliceLen).toFixed(1)}"
      stroke-dashoffset="${(-offset).toFixed(1)}" />`;
    offset += sliceLen;
    return circle;
  }).join("");

  container.innerHTML = `
    <svg width="180" height="180" viewBox="0 0 180 180">
      <g transform="rotate(-90 90 90)" fill="none" stroke-width="22">
        <circle cx="90" cy="90" r="64" stroke="var(--trk)" />
        ${arcs}
      </g>
      <text x="90" y="86" text-anchor="middle" font-size="12" fill="var(--mut)">Spent</text>
      <text x="90" y="106" text-anchor="middle" font-size="20" font-weight="700" fill="var(--tx)">${usd.format(total)}</text>
    </svg>
    <div class="leg"></div>
  `;

  const legend = container.querySelector(".leg");
  for (const category of categories) {
    const item = document.createElement("div");
    const dot = document.createElement("b");
    dot.style.background = category.color;
    const share = document.createElement("span");
    share.textContent = (category.amount / total * 100).toFixed(1) + "%";
    item.append(dot, category.name, share);
    legend.append(item);
  }
}

renderDashboard();
