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