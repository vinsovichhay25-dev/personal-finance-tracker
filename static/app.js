// """ Yean Selaronan """


// Find the transaction form and its controls.
const byId = id => document.getElementById(id);
// A static preview leaves Flask template expressions unrendered.
const profileName = byId("profileName");
const renderedName = profileName.dataset.defaultName;
const defaultUsername = renderedName.startsWith("{{") ? profileName.textContent : renderedName;
const dialog = byId("txDlg");
const form = byId("txForm");
const typeButtons = document.querySelectorAll("[data-kind]");
let entryKind = "expense";
const categoryInput = byId("fCat");
const amountInput = byId("fAmt");
// Set the currency format, chart colors, and page labels.
const usd = new Intl.NumberFormat("en-US", { style: "currency", currency: "USD" });
const expenseColors = [
  "#e0547c", "#8271d6", "#269f98", "#e89c49", "#6096eb", "#ba75c5",
  "#9ca846", "#be5033", "#3585a1", "#cfaa24", "#965d83", "#539b50"
];
const pages = {
  dashboard: ["Dashboard", "Your monthly overview."],
  transactions: ["Transactions", "Search, edit or remove records for this month."],
  budgets: ["Budgets", "Track your spending against monthly limits."],
  reports: ["Reports", "Six months of cash flow and this month's spending."],
  backup: ["Backup", "Keep a copy of your records on this device."],
  settings: ["Settings", "Manage categories and personalize the dashboard."]
};

// Restore the selected month or use the local date.
const today = new Date();
const localDate = new Date(today - today.getTimezoneOffset() * 60000).toISOString().slice(0, 10);
let selectedMonth = sessionStorage.getItem("period") || localDate.slice(0, 7);
// Track clicks separately from the month whose records are currently visible.
let requestedMonth = selectedMonth;
let page = "dashboard";
let data = null;
let editingId = null;
let requestNumber = 0;

// Keep the live region mounted so screen readers can announce each update.
let toastTimer;
function clearFeedback() {
  clearTimeout(toastTimer);
  byId("toast").textContent = "";
}

function feedback(message) {
  clearFeedback();
  byId("toast").textContent = message;
  toastTimer = setTimeout(clearFeedback, 3200);
}

// Display notices in the open form or on the page.
function notice(message = "", error = false) {
  if (message) clearFeedback();
  const box = byId(dialog.open ? "formError" : "notice");
  box.textContent = message;
  box.hidden = !message;
  box.classList.toggle("neg", error);
}

// Keep the browser's validation rules and explain how to correct each field.
const fieldMessages = {
  fAmt: "Enter an amount of at least $0.01 using up to two decimal places.",
  fDate: "Choose a valid transaction date.",
  fDesc: "Enter a transaction description.",
  newCategoryName: "Enter a name for your new category.",
  categoryName: "Enter a category name.",
  displayName: "Enter a display name.",
  exchangeRate: "Enter a whole number from 1 to 1,000,000 KHR per US dollar.",
  budgetCategory: "Choose an expense category.",
  budgetLimit: "Enter a limit of at least $0.01 using up to two decimal places.",
  restoreFile: "Choose a JSON backup file."
};

function clearFieldError(field) {
  byId(field.id + "Error")?.remove();
  field.removeAttribute("aria-invalid");
  field.removeAttribute("aria-describedby");
}

function showFieldError(field, message) {
  clearFieldError(field);
  const error = document.createElement("span");
  error.id = field.id + "Error";
  error.className = "field-error";
  error.textContent = message;
  field.closest(".fld").append(error);
  field.setAttribute("aria-invalid", "true");
  field.setAttribute("aria-describedby", error.id);
}

for (const [id, message] of Object.entries(fieldMessages)) {
  const field = byId(id);
  field.addEventListener("invalid", event => {
    event.preventDefault();
    showFieldError(field, message);
    if (field === field.form.querySelector(":invalid")) field.focus();
  });
  field.addEventListener("input", () => clearFieldError(field));
}

document.addEventListener("reset", event => {
  event.target.querySelectorAll('[aria-invalid="true"]').forEach(clearFieldError);
});

// Send API requests and handle JSON, downloads, and errors.
async function api(path, method = "GET", body) {
  const options = { method, headers: {} };
  if (body !== undefined) {
    options.headers["Content-Type"] = "application/json";
    options.body = path === "/api/restore" ? body : JSON.stringify(body);
  }
  if (path === "/api/restore") {
    options.headers["X-Confirm-Restore"] = "replace";
  }
  let response;
  try {
    response = await fetch(path, options);
  } catch {
    throw new Error("Cannot connect to the tracker. Check that Flask is running and reload the page.");
  }
  if (response.status === 204) return null;
  if (!response.headers.get("content-type")?.includes("application/json")) {
    throw new Error("The tracker returned an unexpected response. Reload the page and try again.");
  }
  if (response.ok && path === "/api/backup") return response.blob();
  const result = await response.json();
  if (!response.ok) {
    const error = new Error(result.error || "Request failed. Reload the page and try again.");
    error.status = response.status;
    throw error;
  }
  return result;
}

// Prevent repeat clicks while a request is running.
async function runAction(button, action) {
  if (button.disabled) return;
  button.disabled = true;
  notice();
  try {
    await action();
  } catch (error) {
    notice(error.message, true);
  } finally {
    button.disabled = false;
  }
}

// Only the explicit action button can change records. Escape and Cancel just close the dialog.
function confirmAction(button, { title, detail, message, label }, action) {
  const modal = byId("confirmDlg");
  if (modal.open || button.disabled) return;
  byId("confirmTitle").textContent = title;
  byId("confirmDetail").textContent = detail;
  byId("confirmMessage").textContent = message;
  const proceed = byId("confirmProceed");
  proceed.textContent = label;
  proceed.onclick = () => {
    if (!modal.open) return;
    modal.close();
    runAction(button, action);
  };
  modal.onclose = () => {
    if (!modal.open) proceed.onclick = null;
  };
  modal.showModal();
}

// Format the month for display.
function monthName(period, short = false) {
  return new Date(period + "-01T00:00:00Z").toLocaleDateString("en-US", {
    month: short ? "short" : "long", year: short ? undefined : "numeric", timeZone: "UTC"
  });
}

// Use all categories in ID order so spending and alphabetical sorting never shift colors.
function assignCategoryColors(categories) {
  let expenseIndex = 0;
  for (const category of [...categories].sort((a, b) => a.id - b.id)) {
    if (category.kind === "income") {
      category.color = "#10B981";
      continue;
    }
    // Beyond the palette, space new hues around the color wheel by the golden angle.
    const hue = (expenseIndex * 137.508) % 360;
    category.color = expenseColors[expenseIndex] ?? `hsl(${hue} 65% 46%)`;
    expenseIndex++;
  }
}

// Load the selected month and ignore outdated responses.
async function loadMonth(period = requestedMonth) {
  const number = ++requestNumber;
  requestedMonth = period;
  updateMonthButtons();
  try {
    const result = await api("/api/summary?period=" + encodeURIComponent(period));
    if (number !== requestNumber) return;
    data = result;
    assignCategoryColors(data.categories);
    selectedMonth = period;
    sessionStorage.setItem("period", period);
    byId("connection").textContent = "SQLite connected";
    byId("connection").classList.add("online");
    renderPage();
    return true;
  } catch (error) {
    if (number !== requestNumber) return;
    requestedMonth = selectedMonth;
    updateMonthButtons();
    byId("connection").classList.remove("online");
    byId("connection").textContent = "Connection unavailable";
    notice(error.message, true);
    if (location.port === "5500" || location.protocol === "file:") {
      const link = document.createElement("a");
      link.className = "lnk";
      link.href = "http://127.0.0.1:5000/";
      link.textContent = "Open the Flask dashboard";
      byId("notice").replaceChildren("Live Server cannot access SQLite. ", link);
    }
  }
}

function updateMonthButtons() {
  byId("prevMonth").disabled = requestedMonth === "0001-01";
  byId("nextMonth").disabled = requestedMonth === "9999-12";
}

// Count every click, even while an earlier month's response is still pending.
function changeMonth(offset) {
  const date = new Date(requestedMonth + "-01T00:00:00Z");
  date.setUTCMonth(date.getUTCMonth() + offset);
  notice();
  loadMonth(date.toISOString().slice(0, 7));
}

// Show the page selected by the URL hash.
function renderPage() {
  const requested = location.hash.slice(1);
  page = Object.hasOwn(pages, requested) ? requested : "dashboard";
  const name = localStorage.getItem("displayName") || defaultUsername;
  byId("heading").textContent = pages[page][0];
  document.title = pages[page][0] + " · Personal Finance Tracker";
  profileName.textContent = name;
  byId("avatar").textContent = name[0].toUpperCase();
  byId("subtitle").textContent = page === "dashboard" && name !== defaultUsername
    ? "Welcome back, " + name + "." : pages[page][1];
  for (const link of document.querySelectorAll("#nav a")) {
    const active = link.hash === "#" + page;
    link.classList.toggle("on", active);
    if (active) link.setAttribute("aria-current", "page");
    else link.removeAttribute("aria-current");
  }
  for (const section of document.querySelectorAll("[data-pages]")) {
    section.hidden = !section.dataset.pages.split(" ").includes(page);
  }
  byId("periodPicker").hidden = ["backup", "settings"].includes(page);
  byId("monthLabel").textContent = monthName(selectedMonth);
  if (!data) {
    for (const section of document.querySelectorAll("[data-pages]")) section.hidden = true;
    return;
  }

  byId("setup").hidden = data.categories.length > 0 || page === "backup";
  byId("addBtn").disabled = false;
  // Refresh budget alerts and the visible page content.
  const alerts = data.budgets.filter(b => b.over_budget).length;
  byId("alerts").hidden = alerts === 0;
  byId("alerts").textContent = alerts;
  byId("bell").title = alerts + " over-budget categories";
  byId("bell").setAttribute("aria-label", "Budget alerts, " + byId("bell").title);
  if (page === "dashboard" || page === "reports") renderSummary();
  if (page === "dashboard" || page === "transactions") {
    updateCategoryFilter();
    renderTransactions();
  }
  if (page === "budgets") renderBudgets();
  if (page === "settings") renderSettings();
}

// Handle navigation links and month controls.
window.addEventListener("hashchange", () => {
  for (const modal of document.querySelectorAll("dialog[open]")) modal.close();
  if (data) notice();
  renderPage();
  window.scrollTo(0, 0);
});
// Selecting the current page again does not fire hashchange.
byId("nav").addEventListener("click", event => {
  const link = event.target.closest("a");
  if (link?.hash !== location.hash || event.ctrlKey || event.metaKey || event.shiftKey || event.altKey) return;
  event.preventDefault();
  window.scrollTo(0, 0);
});
document.querySelector(".skip").onclick = event => {
  event.preventDefault();
  byId("view").focus();
};
byId("prevMonth").onclick = () => changeMonth(-1);
byId("nextMonth").onclick = () => changeMonth(1);
// Add starter categories and refresh the data.
byId("starter").onclick = event => runAction(event.currentTarget, async () => {
  await api("/api/categories/starter", "POST", {});
  if (await loadMonth()) feedback("Starter categories added.");
});

// Build the month picker for the displayed year.
let pickerYear;
function drawMonthPicker() {
  byId("pickerYear").textContent = pickerYear;
  byId("prevYear").disabled = pickerYear <= 1;
  byId("nextYear").disabled = pickerYear >= 9999;
  const grid = byId("monthGrid");
  grid.replaceChildren();
  for (let i = 1; i <= 12; i++) {
    const key = String(pickerYear).padStart(4, "0") + "-" + String(i).padStart(2, "0");
    const button = document.createElement("button");
    button.textContent = monthName(key, true);
    button.setAttribute("aria-pressed", String(key === requestedMonth));
    button.onclick = () => selectMonth(key);
    grid.append(button);
  }
}

// Close the picker and load the chosen month.
function selectMonth(key) {
  byId("monthDlg").close();
  notice();
  loadMonth(key);
}

// Connect the year, close, and current-month buttons.
byId("chooseMonth").onclick = () => {
  pickerYear = Number(requestedMonth.slice(0, 4));
  drawMonthPicker();
  byId("monthDlg").showModal();
};
byId("prevYear").onclick = () => { pickerYear--; drawMonthPicker(); };
byId("nextYear").onclick = () => { pickerYear++; drawMonthPicker(); };
byId("closeMonth").onclick = () => byId("monthDlg").close();
byId("currentMonth").onclick = () => selectMonth(localDate.slice(0, 7));

// Show matching categories and keep a valid selection.
function fillSelect(select, kind) {
  const selected = select.value;
  const options = data.categories.filter(c => c.kind === kind);
  select.replaceChildren(...options.map(c => new Option(c.name, c.id)));
  if (options.some(c => String(c.id) === selected)) select.value = selected;
  if (!options.length) select.add(new Option("Add a category in Settings", ""));
  return options.length > 0;
}

// Show the name field when adding a category.
function showCategoryField() {
  const creating = categoryInput.value === "new";
  byId("newCategoryField").hidden = !creating;
  byId("newCategoryName").required = creating;
  byId("newCategoryName").disabled = !creating;
  if (!creating) clearFieldError(byId("newCategoryName"));
}

// Match the form options to income or expense.
function chooseType(kind) {
  entryKind = kind;
  for (const button of typeButtons) {
    button.setAttribute("aria-pressed", String(button.dataset.kind === kind));
  }
  const options = data.categories.filter(category => category.kind === kind);
  categoryInput.replaceChildren(...options.map(c => new Option(c.name, c.id)));
  categoryInput.add(new Option("+ New category", "new"));
  showCategoryField();
}

// React to changes in type and category.
for (const button of typeButtons) {
  button.onclick = () => {
    if (entryKind !== button.dataset.kind) chooseType(button.dataset.kind);
  };
}
categoryInput.onchange = () => {
  showCategoryField();
  if (categoryInput.value === "new") byId("newCategoryName").focus();
};

// Prepare the form for a new or existing transaction.
function openForm(entry = null, preferredKind = null) {
  if (form.inert) return;
  editingId = entry?.id;
  form.reset();
  byId("formError").hidden = true;
  byId("dialogTitle").textContent = entry ? "Edit transaction" : "Add transaction";
  byId("saveEntry").textContent = entry ? "Save changes" : "Save transaction";
  chooseType(entry?.type || preferredKind || "expense");
  const defaultDate = localDate.startsWith(selectedMonth) ? localDate : selectedMonth + "-01";
  byId("fDate").value = entry?.transaction_date || defaultDate;
  if (entry) {
    categoryInput.value = entry.category_id;
    amountInput.value = entry.amount.toFixed(2);
    byId("fDesc").value = entry.description;
  }
  dialog.showModal();
  amountInput.focus();
}

// Open or close the transaction dialog.
byId("addBtn").onclick = () => openForm();
byId("cancelBtn").onclick = () => dialog.close();
byId("closeEntry").onclick = () => dialog.close();
dialog.oncancel = event => {
  if (form.inert) event.preventDefault();
};
// Lock the form while saving an entry.
form.onsubmit = async event => {
  event.preventDefault();
  if (form.inert) return;
  const save = byId("saveEntry");
  const label = save.textContent;
  form.inert = true;
  save.textContent = "Saving…";
  try {
    await runAction(save, saveTransaction);
  } finally {
    form.inert = false;
    save.textContent = label;
    form.querySelector('[aria-invalid="true"]')?.focus();
  }
};

async function createCategory(field, kind) {
  const name = field.value.trim();
  try {
    const created = await api("/api/categories", "POST", { name, kind });
    return { id: created.id, name, kind };
  } catch (error) {
    if (error.status !== 409) throw error;
    showFieldError(field, "This name is already in use. Choose a different category name.");
    field.focus();
    return null;
  }
}

// Collect the transaction details for the API.
async function saveTransaction() {
  const entry = {
    transaction_date: byId("fDate").value,
    description: byId("fDesc").value.trim(),
    type: entryKind,
    amount: amountInput.value
  };
  // Create a new category first if the user requested one.
  if (categoryInput.value === "new") {
    const created = await createCategory(byId("newCategoryName"), entryKind);
    if (!created) return;
    data.categories.push(created);
    chooseType(entryKind);
    categoryInput.value = created.id;
  }
  entry.category_id = Number(categoryInput.value);
  // Save the entry and refresh its month.
  const path = editingId ? "/api/transactions/" + editingId : "/api/transactions";
  await api(path, editingId ? "PUT" : "POST", entry);
  const period = entry.transaction_date.slice(0, 7);
  if (!editingId || period !== selectedMonth) clearFilters();
  const refreshed = await loadMonth(period);
  dialog.close();
  if (refreshed) feedback(editingId ? "Transaction updated." : "Transaction saved.");
  else notice("Transaction saved. Reload the page to see your changes.", true);
}

// Reset transaction search and filters.
function clearFilters() {
  byId("search").value = "";
  byId("filterType").value = "";
  byId("filterCategory").value = "";
  byId("sort").value = "newest";
}

// Match category filters to the selected type.
function updateCategoryFilter() {
  const select = byId("filterCategory");
  const selected = select.value;
  const kind = byId("filterType").value;
  const categories = data.categories.filter(c => !kind || c.kind === kind);
  select.replaceChildren(new Option("All categories", ""),
    ...categories.map(c => new Option(c.name, c.id)));
  if (categories.some(c => String(c.id) === selected)) select.value = selected;
}

// Show recent entries on the dashboard or a filtered list.
function renderTransactions() {
  const body = byId("txTableBody");
  const recent = page === "dashboard";
  byId("filters").hidden = recent;
  byId("viewAll").hidden = !recent || !data.transactions.length;
  body.replaceChildren();

  const search = byId("search").value.toLowerCase().trim();
  const type = byId("filterType").value;
  const categoryId = Number(byId("filterCategory").value);
  const order = byId("sort").value;
  byId("resetFilters").hidden = !search && !type && !categoryId && order === "newest";
  const entries = recent ? data.transactions.slice(0, 4) : data.transactions.filter(entry => {
    const category = data.categories.find(c => c.id === entry.category_id);
    return (!type || entry.type === type) &&
      (!categoryId || entry.category_id === categoryId) &&
      (entry.description + " " + category.name).toLowerCase().includes(search);
  });
  // Sort the full transaction list.
  if (!recent) {
    if (order === "oldest") entries.reverse();
    if (order === "largest") entries.sort((a, b) => b.amount - a.amount);
    if (order === "smallest") entries.sort((a, b) => a.amount - b.amount);
  }
  byId("tableTitle").textContent = recent ? "Recent transactions" :
    entries.length + (entries.length === 1 ? " transaction" : " transactions");
  byId("entryTable").hidden = !entries.length;
  byId("tableEmpty").hidden = !!entries.length;
  // Offer a next step when there are no matching entries.
  if (!entries.length) {
    const filtered = data.transactions.length > 0;
    byId("emptyTitle").textContent = filtered ? "No matches" : "No transactions yet";
    byId("emptyCopy").textContent = filtered ? "Try a different search or filter." :
      "Add income or an expense for " + monthName(selectedMonth) + ".";
    byId("emptyAction").textContent = filtered ? "Clear filters" : "+ Add transaction";
    byId("emptyAction").onclick = () => {
      if (filtered) {
        clearFilters();
        updateCategoryFilter();
        renderTransactions();
      } else openForm();
    };
    return;
  }
  // Build a table row with edit and delete actions.
  for (const entry of entries) {
    const category = data.categories.find(c => c.id === entry.category_id);
    const income = entry.type === "income";
    const row = byId("transactionRow").content.querySelector("tr").cloneNode(true);
    row.querySelector(".date").textContent = new Date(entry.transaction_date).toLocaleDateString(
      "en-US", { month: "short", day: "numeric", year: "numeric", timeZone: "UTC" }
    );
    row.querySelector(".tag b").style.background = category.color;
    row.querySelector(".tag").append(category.name);
    const entryIcon = row.querySelector(".entry-icon");
    entryIcon.classList.add(entry.type);
    entryIcon.append(document.querySelector(income ? ".chip.income svg" : ".chip.expense svg").cloneNode(true));
    row.querySelector(".description span:last-child").textContent = entry.description || category.name;
    row.cells[3].textContent = (income ? "+" : "-") + usd.format(entry.amount);
    row.cells[3].classList.add(income ? "pos" : "neg");
    row.querySelector(".edit").onclick = () => openForm(entry);
    row.querySelector(".delete").onclick = event => {
      confirmAction(event.currentTarget, {
        title: "Delete transaction?",
        detail: `${entry.description || category.name} · ${usd.format(entry.amount)} · ${entry.transaction_date}`,
        message: "This permanently deletes the transaction and updates your monthly totals.",
        label: "Delete transaction"
      }, async () => {
        await api("/api/transactions/" + entry.id, "DELETE");
        if (await loadMonth()) feedback("Transaction deleted.");
      });
    };
    body.append(row);
  }
}
// Refresh the table when search, filters, or sorting change.
byId("search").oninput = renderTransactions;
byId("filterType").onchange = () => {
  updateCategoryFilter();
  renderTransactions();
};
byId("filterCategory").onchange = renderTransactions;
byId("sort").onchange = renderTransactions;
byId("resetFilters").onclick = () => {
  clearFilters();
  updateCategoryFilter();
  renderTransactions();
};

// Display the amount in dollars and riel.
function showAmount(id, amount) {
  byId(id).textContent = usd.format(amount);
  byId(id).classList.toggle("long", byId(id).textContent.length > 11);
  const rate = Number(localStorage.getItem("exchangeRate") || 4000);
  byId(id + "Khr").textContent = "៛" + Math.round(amount * rate).toLocaleString("en-US");
}

// Compare this month with the previous month.
function showChange(id, current, previous) {
  const badge = byId(id);
  badge.hidden = !Number(previous);
  if (badge.hidden) return;
  const percent = (current - previous) / previous * 100;
  badge.textContent = (percent > 0 ? "+" : "") + percent.toFixed(1) + "%";
  const favorable = id === "incomeChange" ? percent >= 0 : percent <= 0;
  badge.classList.toggle("pos", favorable);
  badge.classList.toggle("neg", !favorable);
  badge.title = "Compared with the previous month";
}

// Update the dashboard totals and savings rate.
function renderSummary() {
  const month = data.history.at(-1);
  const previous = data.history.at(-2);
  showAmount("totalIncome", month.income);
  showAmount("totalExpenses", month.expenses);
  showAmount("netBalance", month.net_balance);
  showChange("incomeChange", month.income, previous?.income);
  showChange("expenseChange", month.expenses, previous?.expenses);
  const rate = month.savings_rate * 100;
  byId("savingsRate").textContent = rate.toFixed(1) + "%";
  byId("savingsRate").classList.toggle("long", byId("savingsRate").textContent.length > 7);
  byId("savingsRing").style.display = rate > 0 ? "" : "none";
  byId("savingsRing").setAttribute("stroke-dasharray", Math.max(rate, 0) + " 100");

  renderCashFlow(data.history.map(m => ({
    label: monthName(m.period, true), income: Number(m.income), expense: Number(m.expenses)
  })));
  renderCategoryDonut(data.categories.map(c => ({
    ...c, amount: Number(data.spending[c.id] || 0)
  })).filter(c => c.amount > 0).sort((a, b) => b.amount - a.amount));

  // List monthly results from newest to oldest.
  const body = byId("reportBody");
  const headers = body.closest("table").tHead.rows[0].cells;
  body.replaceChildren();
  for (const m of [...data.history].reverse()) {
    const row = body.insertRow();
    row.insertCell().textContent = monthName(m.period);
    const values = [
      usd.format(m.income), usd.format(m.expenses), usd.format(m.net_balance),
      (m.savings_rate * 100).toFixed(1) + "%"
    ];
    for (const value of values) {
      const cell = row.insertCell();
      cell.className = "r";
      const label = document.createElement("span");
      label.className = "report-label";
      label.setAttribute("aria-hidden", "true");
      label.textContent = headers[cell.cellIndex].textContent;
      cell.append(label, value);
    }
  }
}

// Scale the cash flow chart to the largest monthly amount.
function renderCashFlow(months) {
  const container = byId("cashFlowChart");
  const rawMax = Math.max(0, ...months.flatMap(m => [m.income, m.expense]));
  const interval = Math.max(1, 10 ** Math.floor(Math.log10(rawMax || 1)));
  const maxVal = rawMax ? Math.ceil(rawMax / interval) * interval : 1;

  const chartLeft = 90;
  const chartBottom = 196;
  const chartHeight = 176;
  const groupWidth = (590 - chartLeft) / months.length;
  const barWidth = 21;

  let svg = `<svg viewBox="0 0 600 230" width="100%">`;

  // Draw the five grid lines and their labels.
  for (let step = 0; step <= 4; step++) {
    const val = (maxVal / 4) * step;
    const y = chartBottom - (step / 4) * chartHeight;
    const label = rawMax || !step ? "$" + val.toLocaleString("en-US", {
      notation: "compact", maximumFractionDigits: val >= 1000 ? 1 : 2
    }) : "";

    svg += `
      <line x1="${chartLeft}" x2="590" y1="${y}" y2="${y}" stroke="var(--line)" stroke-dasharray="4 4" />
      <text x="${chartLeft - 8}" y="${y + 4}" text-anchor="end" font-size="13" fill="var(--mut)">${label}</text>
    `;
  }

  // Draw income and expense bars with data for the tooltip.
  months.forEach((m, i) => {
    const center = chartLeft + groupWidth * i + groupWidth / 2;
    const incHeight = (m.income / maxVal) * chartHeight;
    const expHeight = (m.expense / maxVal) * chartHeight;

    svg += `
      <rect class="bar-rect" x="${center - barWidth - 2}" y="${chartBottom - incHeight}" width="${barWidth}" height="${incHeight}" rx="5" fill="var(--bar)"
        data-tip="${m.label} Income: ${usd.format(m.income)}" />
      <rect class="bar-rect" x="${center + 2}" y="${chartBottom - expHeight}" width="${barWidth}" height="${expHeight}" rx="5" fill="var(--out)"
        data-tip="${m.label} Expenses: ${usd.format(m.expense)}" />
      <text x="${center}" y="220" text-anchor="middle" font-size="13" fill="var(--mut)">${m.label}</text>
    `;
  });

  svg += `</svg><div class="chart-tip" id="barTip"></div>`;

  container.innerHTML = svg;

  if (!rawMax) {
    const empty = document.createElement("span");
    empty.className = "empty-label";
    empty.textContent = "No cash flow in this period";
    container.append(empty);
    return;
  }

  // Keep the tooltip inside the visible part of a scrollable chart.
  const tip = document.getElementById("barTip");
  container.querySelectorAll(".bar-rect").forEach(bar => {
    if (Number(bar.getAttribute("height")) === 0) return;
    bar.setAttribute("tabindex", "0");
    bar.setAttribute("aria-label", bar.dataset.tip);
    function showTip(e) {
      const rect = container.getBoundingClientRect();
      tip.textContent = bar.dataset.tip;
      const halfWidth = tip.offsetWidth / 2;
      const barRect = bar.getBoundingClientRect();
      const anchorX = e.clientX ?? barRect.left + barRect.width / 2;
      const anchorY = e.clientY ?? barRect.top;
      const x = Math.max(halfWidth, Math.min(anchorX - rect.left, rect.width - halfWidth));
      tip.style.left = `${container.scrollLeft + x}px`;
      tip.style.top = `${Math.max(tip.offsetHeight * 1.2, anchorY - rect.top)}px`;
      tip.classList.add("show");
    }
    bar.addEventListener("pointermove", showTip);
    bar.addEventListener("focus", showTip);
    bar.addEventListener("pointerleave", () => tip.classList.remove("show"));
    bar.addEventListener("blur", () => tip.classList.remove("show"));
  });
}

// Show each category as a share of spending.
function renderCategoryDonut(categories) {
  const container = byId("categoryChart");
  const total = categories.reduce((sum, c) => sum + c.amount, 0);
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
        <circle cx="90" cy="90" r="64" stroke="var(--track)" stroke-dasharray="${total ? 'none' : '61 6'}" />
        ${arcs}
      </g>
      <text x="90" y="86" text-anchor="middle" font-size="13" fill="var(--mut)">Spent</text>
      <text x="90" y="106" text-anchor="middle" font-size="${Math.min(21, 195 / usd.format(total).length)}" font-weight="700" fill="var(--tx)">${usd.format(total)}</text>
    </svg>
    <div class="leg"></div>
  `;

  // Build the chart legend or show an empty state.
  const legend = container.querySelector(".leg");
  if (!total) {
    legend.className = "donut-copy";
    const heading = document.createElement("h3");
    heading.textContent = "No expenses yet";
    const copy = document.createElement("p");
    copy.textContent = "See how your spending adds up by category.";
    const add = document.createElement("button");
    add.className = "lnk";
    add.textContent = "+ Add expense";
    add.onclick = () => openForm(null, "expense");
    legend.append(heading, copy, add);
  }
  for (const category of categories) {
    const item = document.createElement("div");
    const dot = document.createElement("b");
    dot.style.background = category.color;
    const share = document.createElement("span");
    share.textContent = (category.amount / total * 100).toFixed(1) + "%";
    item.title = usd.format(category.amount);
    item.append(dot, category.name, share);
    legend.append(item);
  }
}


// Load the saved limit for the selected category.
function fillBudgetLimit() {
  clearFieldError(byId("budgetLimit"));
  const id = Number(byId("budgetCategory").value);
  const budget = data.budgets.find(b => b.category_id === id);
  byId("budgetLimit").value = budget ? budget.limit_amount.toFixed(2) : "";
}

// Show monthly budget progress and remaining amounts.
function renderBudgets() {
  const list = byId("budgetList");
  list.replaceChildren();
  const available = fillSelect(byId("budgetCategory"), "expense");
  byId("budgetForm").querySelector("button").disabled = !available;
  fillBudgetLimit();
  if (!data.budgets.length) list.textContent = "Choose an expense category and set your first monthly limit to see spending here.";
  for (const budget of data.budgets) {
    const item = document.createElement("div");
    item.classList.toggle("over", budget.over_budget);
    const title = document.createElement("strong");
    title.textContent = budget.category_name;
    const spent = document.createElement("p");
    spent.textContent = usd.format(budget.spent) + " of " + usd.format(budget.limit_amount);
    const bar = document.createElement("progress");
    bar.max = budget.limit_amount;
    bar.value = Number(budget.spent);
    bar.setAttribute("aria-label", budget.category_name);
    const details = document.createElement("div");
    details.className = "inline";
    const remaining = document.createElement("span");
    remaining.className = budget.over_budget ? "neg" : "pos";
    remaining.textContent = usd.format(Math.abs(budget.remaining)) +
      (budget.over_budget ? " over budget" : " left");
    const edit = document.createElement("button");
    edit.className = "lnk";
    edit.textContent = "Edit";
    edit.onclick = () => {
      byId("budgetCategory").value = budget.category_id;
      fillBudgetLimit();
      byId("budgetLimit").focus();
    };
    const remove = document.createElement("button");
    remove.className = "lnk";
    remove.textContent = "Remove";
    remove.onclick = () => {
      confirmAction(remove, {
        title: "Remove budget limit?",
        detail: `${budget.category_name} · ${usd.format(budget.limit_amount)} · ${monthName(budget.period)}`,
        message: "Only this month's limit will be removed. Your transactions will stay unchanged.",
        label: "Remove limit"
      }, async () => {
        await api("/api/budgets/" + budget.id, "DELETE");
        if (await loadMonth()) feedback("Budget removed.");
      });
    };
    details.append(remaining, edit, remove);
    item.append(title, spent, bar, details);
    list.append(item);
  }
}

// Save the selected category's monthly limit.
byId("budgetCategory").onchange = fillBudgetLimit;
byId("budgetForm").onsubmit = event => {
  event.preventDefault();
  runAction(event.submitter, async () => {
    await api("/api/budgets", "POST", {
      period: selectedMonth,
      category_id: Number(byId("budgetCategory").value),
      limit_amount: byId("budgetLimit").value
    });
    if (await loadMonth()) feedback("Budget saved.");
  });
};

// Apply the selected theme.
function setTheme(theme) {
  document.documentElement.dataset.theme = theme;
  byId("themeBtn").setAttribute("aria-pressed", String(theme === "dark"));
  byId("theme").value = theme;
  localStorage.setItem("theme", theme);
}

byId("themeBtn").onclick = () => {
  setTheme(document.documentElement.dataset.theme === "dark" ? "light" : "dark");
};

// Load saved preferences and categories.
function renderSettings() {
  clearFieldError(byId("displayName"));
  clearFieldError(byId("exchangeRate"));
  byId("displayName").value = localStorage.getItem("displayName") || defaultUsername;
  byId("exchangeRate").value = localStorage.getItem("exchangeRate") || 4000;
  const list = byId("categoryList");
  list.replaceChildren();
  for (const category of data.categories) {
    const tag = document.createElement("span");
    tag.className = "tag";
    tag.textContent = category.name + " · " + category.kind;
    list.append(tag);
  }
}

// Save display preferences in this browser.
byId("settingsForm").onsubmit = event => {
  event.preventDefault();
  const name = byId("displayName").value.trim();
  localStorage.setItem("displayName", name);
  localStorage.setItem("exchangeRate", byId("exchangeRate").value);
  setTheme(byId("theme").value);
  renderPage();
  feedback("Preferences saved.");
};

// Add a category and reload the month.
byId("categoryForm").onsubmit = event => {
  event.preventDefault();
  runAction(event.submitter, async () => {
    const created = await createCategory(byId("categoryName"), byId("categoryKind").value);
    if (!created) return;
    byId("categoryName").value = "";
    if (await loadMonth()) feedback("Category added.");
  });
};

// Download the backup as a JSON file.
byId("download").onclick = event => runAction(event.currentTarget, async () => {
  const file = await api("/api/backup");
  const link = document.createElement("a");
  link.href = URL.createObjectURL(file);
  link.download = "finance-" + localDate + ".json";
  link.click();
  setTimeout(() => URL.revokeObjectURL(link.href), 1000);
});

// Ask for confirmation before restoring a backup.
byId("restoreForm").onsubmit = event => {
  event.preventDefault();
  const field = byId("restoreFile");
  const file = field.files[0];
  const maxBytes = Number(field.dataset.maxBytes);
  if (file?.size > maxBytes) {
    showFieldError(field, `Choose a backup no larger than ${maxBytes / 1048576} MiB.`);
    field.focus();
    return;
  }
  if (!file) return;
  confirmAction(event.submitter, {
    title: "Replace all records?",
    detail: file.name,
    message: "This backup will replace all categories, transactions and budgets for every month. Download a copy of your current records first.",
    label: "Replace all records"
  }, async () => {
    const counts = await api("/api/restore", "POST", await file.text());
    byId("restoreForm").reset();
    notice("Restored " + counts.transactions + " transactions, " + counts.budgets +
      " budgets and " + counts.categories + " categories.");
    await loadMonth();
  });
};

// Apply preferences and load the initial page.
setTheme(localStorage.getItem("theme") || "light");
renderPage();
loadMonth();
