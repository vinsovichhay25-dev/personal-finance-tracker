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