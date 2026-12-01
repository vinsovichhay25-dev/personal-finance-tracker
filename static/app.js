// 1. Grab HTML elements by their ID
const themeBtn = document.getElementById("themeBtn");
const addBtn = document.getElementById("addBtn");
const txDlg = document.getElementById("txDlg");
const cancelBtn = document.getElementById("cancelBtn");
const txForm = document.getElementById("txForm");
const txTableBody = document.getElementById("txTableBody");

const CAT_COLORS = {
    Food: "#f59e0b",
    Housing: "#3B82F6",
    Utilities: "#14B8A6",
    Transport: "#8B5CF6",
    Income: "#10B981"
};

// 2. Dark Mode Toggle
themeBtn.addEventListener("click", () => {
    const html = document.documentElement;
    const isDark = html.dataset.theme === "dark";
    html.dataset.theme = isDark ? "light" : "dark"
});

// 3. Open & Close the "+ Add Transaction" Dialog
addBtn.addEventListener("click", () => {
    txDlg.showModal();
});

cancelBtn.addEventListener("click", () => {
    txDlg.close();
});

// 4. Handle Form Submission (Add new row to the table)
txForm.addEventListener("submit", (e) =>{
    e.preventDefault(); // stops the from refreshing 

    // Read values from the form inputs
    const type = document.getElementById("fType").ariaValueMax;
    const amt = parseFloat(document.getElementById("fAmt").value);
    const cat = document.getElementById("fCat").value;
    const date = document.getElementById("fDate").value;
    const desc = document.getElementById("fDesc").value;

    const isIncome = type === "inc";
    const sign = isIncome ? "+" : "-";
    const colorClass = isIncome ? "pos" : "neg";
    const dotColor = CAT_COLORS[cat] || "#6366f1"

    // Create a new table row
    const row = document.createElement("tr");
    row.innerHTML = `
        <td>${date}</td>
        <td><span class="tag"><b style="background: ${dotColor};"></b>${cat}</span></td>
        <td>${desc}</td>
        <td class="r ${colorClass}" style="font-weight: 600;">${sign}$${amt.toFixed(2)}</td>
        <td class="r actions-cell">
            <button type="button" class="ab" aria-label="Edit">
                    <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M12 20h9M16.5 3.5a2.1 2.1 0 013 3L7 19l-4 1 1-4z"/></svg>
            </button>
            <button type="button" class="ab" aria-label="Delete">
                <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M3 6h18M8 6V4h8v2M6 6l1 14h10l1-14"/></svg>
            </button>
        </td>
    `;

    // Insert the new row at the TOP of the table
    txTableBody.prepend(row);

    // Reset the form and close the dialog
    txForm.reset();
    txDlg.close();
});

// 5. Render Cash Flow Bar Chart (SVG with Y-Axis & Hover Tooltip)
function renderCashFlow() {
  const months = [
    { label: "Jun", income: 4200, expense: 1900 },
    { label: "Jul", income: 4100, expense: 2100 },
    { label: "Aug", income: 4300, expense: 1750 },
    { label: "Sep", income: 4000, expense: 2000 },
    { label: "Oct", income: 4250, expense: 1950 },
    { label: "Nov", income: 4500, expense: 1850 }
  ];

  // Round max value up to the nearest $1,000 for clean Y-axis ticks (e.g., $5,000)
  const rawMax = Math.max(...months.flatMap(m => [m.income, m.expense]));
  const maxVal = Math.ceil(rawMax / 1000) * 1000;

  const chartLeft = 54;
  const chartBottom = 196;
  const chartHeight = 176;
  const groupWidth = (590 - chartLeft) / months.length;
  const barWidth = 28;

  let svg = `<svg viewBox="0 0 600 230" width="100%">`;

  // 1. Draw Y-Axis numbers & horizontal gridlines (5 steps: 0% to 100%)
  for (let step = 0; step <= 4; step++) {
    const val = (maxVal / 4) * step;
    const y = chartBottom - (step / 4) * chartHeight;
    const label = val === 0 ? "$0" : `$${(val / 1000).toFixed(val % 1000 === 0 ? 0 : 1)}k`;

    svg += `
      <line x1="${chartLeft}" x2="590" y1="${y}" y2="${y}" stroke="var(--line)" />
      <text x="${chartLeft - 8}" y="${y + 4}" text-anchor="end" font-size="11" fill="var(--mut)">${label}</text>
    `;
  }

  // 2. Draw Income & Expense bars with data attributes for the tooltip
  months.forEach((m, i) => {
    const center = chartLeft + groupWidth * i + groupWidth / 2;
    const incHeight = (m.income / maxVal) * chartHeight;
    const expHeight = (m.expense / maxVal) * chartHeight;

    svg += `
      <rect class="bar-rect" x="${center - barWidth - 2}" y="${chartBottom - incHeight}" width="${barWidth}" height="${incHeight}" rx="8" fill="var(--bar)"
        data-tip="${m.label} Income: $${m.income.toLocaleString()}" />
      <rect class="bar-rect" x="${center + 2}" y="${chartBottom - expHeight}" width="${barWidth}" height="${expHeight}" rx="8" fill="#6366F1"
        data-tip="${m.label} Expenses: $${m.expense.toLocaleString()}" />
      <text x="${center}" y="220" text-anchor="middle" font-size="12" fill="var(--mut)">${m.label}</text>
    `;
  });

  svg += `</svg><div class="chart-tip" id="barTip"></div>`;

  const container = document.getElementById("cashFlowChart");
  container.innerHTML = svg;

  // 3. Show and move the tooltip when hovering over any bar
  const tip = document.getElementById("barTip");
  container.querySelectorAll(".bar-rect").forEach(bar => {
    bar.addEventListener("mousemove", e => {
      const rect = container.getBoundingClientRect();
      tip.textContent = bar.dataset.tip;
      tip.style.left = `${e.clientX - rect.left}px`;
      tip.style.top = `${e.clientY - rect.top}px`;
      tip.classList.add("show");
    });

    bar.addEventListener("mouseleave", () => {
      tip.classList.remove("show");
    });
  });
}

// 6. Render Category Spending Donut Chart (SVG)
function renderCategoryDonut() {
  const categories = [
    { name: "Food", amount: 300, color: "#F59E0B" },
    { name: "Housing", amount: 900, color: "#3B82F6" },
    { name: "Utilities", amount: 100, color: "#14B8A6" },
    { name: "Transport", amount: 120, color: "#8B5CF6" },
    { name: "Entertainment", amount: 80, color: "#EC4899" },
    { name: "Shopping", amount: 350, color: "#6366F1" }
  ];

  const total = categories.reduce((sum, c) => sum + c.amount, 0);
  const circumference = 2 * Math.PI * 64; // Radius = 64
  let offset = 0;

  // Build each colored ring slice
  const arcs = categories.map(c => {
    const sliceLen = (c.amount / total) * circumference;
    const circle = `<circle cx="90" cy="90" r="64" stroke="${c.color}"
      stroke-dasharray="${sliceLen.toFixed(1)} ${(circumference - sliceLen).toFixed(1)}"
      stroke-dashoffset="${(-offset).toFixed(1)}" />`;
    offset += sliceLen;
    return circle;
  }).join("");

  // Build the right-side legend with percentages
  const legendItems = categories.map(c => {
    const pct = Math.round((c.amount / total) * 100);
    return `<div><b style="background: ${c.color};"></b>${c.name}<span>${pct}%</span></div>`;
  }).join("");

  document.getElementById("categoryChart").innerHTML = `
    <svg width="180" height="180" viewBox="0 0 180 180">
      <g transform="rotate(-90 90 90)" fill="none" stroke-width="22">
        <circle cx="90" cy="90" r="64" stroke="var(--trk)" />
        ${arcs}
      </g>
      <text x="90" y="86" text-anchor="middle" font-size="12" fill="var(--mut)">Spent</text>
      <text x="90" y="106" text-anchor="middle" font-size="20" font-weight="700" fill="var(--tx)">$${total.toLocaleString()}</text>
    </svg>
    <div class="leg">${legendItems}</div>
  `;
}

// Run both charts when the page loads
renderCashFlow();
renderCategoryDonut();