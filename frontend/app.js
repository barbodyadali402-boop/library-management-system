const API_BASE = window.API_BASE_URL || "http://localhost:8000";

let state = {
  token: localStorage.getItem("lms_token") || null,
  user: null,
};

function toast(msg) {
  const t = document.getElementById("toast");
  t.textContent = msg;
  t.classList.add("show");
  setTimeout(() => t.classList.remove("show"), 2500);
}

async function api(path, options = {}) {
  const headers = options.headers || {};
  if (state.token) headers["Authorization"] = `Bearer ${state.token}`;
  if (options.body && !(options.body instanceof URLSearchParams)) {
    headers["Content-Type"] = "application/json";
  }
  const res = await fetch(`${API_BASE}${path}`, { ...options, headers });
  if (!res.ok) {
    const err = await res.json().catch(() => ({ detail: res.statusText }));
    throw new Error(err.detail || "Request failed");
  }
  if (res.status === 204) return null;
  return res.json();
}

// ---------- Tabs ----------
document.querySelectorAll(".tab-btn").forEach((btn) => {
  btn.addEventListener("click", () => {
    document.querySelectorAll(".tab-btn").forEach((b) => b.classList.remove("active"));
    document.querySelectorAll(".tab-content").forEach((c) => c.classList.remove("active"));
    btn.classList.add("active");
    document.getElementById(`tab-${btn.dataset.tab}`).classList.add("active");
    if (btn.dataset.tab === "my") loadMyActivity();
  });
});

// ---------- Auth ----------
async function refreshUserBox() {
  const box = document.getElementById("userBox");
  if (!state.token) {
    box.innerHTML = "";
    document.querySelectorAll(".staff-only").forEach((e) => (e.style.display = "none"));
    document.getElementById("addBookBox").style.display = "none";
    return;
  }
  try {
    state.user = await api("/auth/me");
    box.innerHTML = `Hi, <strong>${state.user.username}</strong> (${state.user.role}) <button id="logoutBtn">Logout</button>`;
    document.getElementById("logoutBtn").addEventListener("click", logout);
    const isStaff = state.user.role === "admin" || state.user.role === "librarian";
    document.querySelectorAll(".staff-only").forEach((e) => (e.style.display = isStaff ? "inline-block" : "none"));
    document.getElementById("addBookBox").style.display = isStaff ? "flex" : "none";
  } catch (e) {
    logout();
  }
}

function logout() {
  state.token = null;
  state.user = null;
  localStorage.removeItem("lms_token");
  refreshUserBox();
  toast("Logged out");
}

document.getElementById("loginBtn").addEventListener("click", async () => {
  const username = document.getElementById("login_username").value.trim();
  const password = document.getElementById("login_password").value;
  try {
    const body = new URLSearchParams();
    body.append("username", username);
    body.append("password", password);
    const data = await api("/auth/login", { method: "POST", body });
    state.token = data.access_token;
    localStorage.setItem("lms_token", state.token);
    await refreshUserBox();
    toast("Logged in successfully");
    loadBooks();
  } catch (e) {
    toast(e.message);
  }
});

document.getElementById("registerBtn").addEventListener("click", async () => {
  const payload = {
    username: document.getElementById("reg_username").value.trim(),
    email: document.getElementById("reg_email").value.trim(),
    full_name: document.getElementById("reg_fullname").value.trim(),
    password: document.getElementById("reg_password").value,
  };
  try {
    await api("/auth/register", { method: "POST", body: JSON.stringify(payload) });
    toast("Registered! You can now log in.");
  } catch (e) {
    toast(e.message);
  }
});

// ---------- Books ----------
async function loadBooks() {
  const q = document.getElementById("searchInput").value.trim();
  const availableOnly = document.getElementById("availableOnly").checked;
  const params = new URLSearchParams();
  if (q) params.append("q", q);
  if (availableOnly) params.append("available_only", "true");
  try {
    const books = await api(`/books?${params.toString()}`);
    renderBooks(books);
  } catch (e) {
    toast(e.message);
  }
}

function renderBooks(books) {
  const container = document.getElementById("booksList");
  if (!books.length) {
    container.innerHTML = `<p style="font-family:sans-serif;color:#888">No books found.</p>`;
    return;
  }
  container.innerHTML = books
    .map(
      (b) => `
    <div class="card">
      <h3>${b.title}</h3>
      <p>Author: ${b.author || "Unknown"}</p>
      <p>Publisher: ${b.publisher || "—"} (${b.year_of_publication || "n/a"})</p>
      <p>ISBN: ${b.isbn}</p>
      <span class="badge ${b.available_copies > 0 ? "" : "out"}">
        ${b.available_copies}/${b.total_copies} available
      </span>
      <div class="actions">
        <button onclick="borrowBook('${b.isbn}')">Borrow</button>
        <button onclick="reserveBook('${b.isbn}')">Reserve</button>
      </div>
    </div>`
    )
    .join("");
}

document.getElementById("searchBtn").addEventListener("click", loadBooks);
document.getElementById("addBookBtn").addEventListener("click", async () => {
  const payload = {
    isbn: document.getElementById("b_isbn").value.trim(),
    title: document.getElementById("b_title").value.trim(),
    author: document.getElementById("b_author").value.trim(),
    publisher: document.getElementById("b_publisher").value.trim(),
    year_of_publication: document.getElementById("b_year").value.trim(),
    total_copies: parseInt(document.getElementById("b_copies").value) || 1,
  };
  try {
    await api("/books", { method: "POST", body: JSON.stringify(payload) });
    toast("Book added");
    loadBooks();
  } catch (e) {
    toast(e.message);
  }
});

async function borrowBook(isbn) {
  if (!state.token) return toast("Please login first");
  try {
    await api("/borrow", { method: "POST", body: JSON.stringify({ isbn }) });
    toast("Book borrowed successfully");
    loadBooks();
  } catch (e) {
    toast(e.message);
  }
}

async function reserveBook(isbn) {
  if (!state.token) return toast("Please login first");
  try {
    await api("/reservations", { method: "POST", body: JSON.stringify({ isbn }) });
    toast("Reservation created");
  } catch (e) {
    toast(e.message);
  }
}

// ---------- My Activity ----------
async function loadMyActivity() {
  if (!state.token) {
    document.getElementById("myHistory").innerHTML = `<p style="font-family:sans-serif">Please login first.</p>`;
    document.getElementById("myReservations").innerHTML = "";
    return;
  }
  try {
    const history = await api("/transactions/history");
    document.getElementById("myHistory").innerHTML = history
      .map(
        (t) => `
      <div class="card">
        <h3>ISBN ${t.isbn}</h3>
        <p>Status: ${t.status}</p>
        <p>Borrowed: ${new Date(t.borrow_date).toLocaleDateString()}</p>
        <p>Due: ${new Date(t.due_date).toLocaleDateString()}</p>
        ${
          t.status === "borrowed"
            ? `<button onclick="returnBook(${t.transaction_id})">Return</button>`
            : ""
        }
      </div>`
      )
      .join("") || `<p style="font-family:sans-serif">No borrow history yet.</p>`;

    const reservations = await api("/reservations/my");
    document.getElementById("myReservations").innerHTML = reservations
      .map(
        (r) => `
      <div class="card">
        <h3>ISBN ${r.isbn}</h3>
        <p>Status: ${r.status}</p>
        <p>Reserved: ${new Date(r.reservation_date).toLocaleDateString()}</p>
        ${
          r.status === "pending"
            ? `<button onclick="cancelReservation(${r.reservation_id})">Cancel</button>`
            : ""
        }
      </div>`
      )
      .join("") || `<p style="font-family:sans-serif">No reservations yet.</p>`;
  } catch (e) {
    toast(e.message);
  }
}

async function returnBook(transactionId) {
  try {
    await api("/return", { method: "POST", body: JSON.stringify({ transaction_id: transactionId }) });
    toast("Book returned");
    loadMyActivity();
    loadBooks();
  } catch (e) {
    toast(e.message);
  }
}

async function cancelReservation(id) {
  try {
    await api(`/reservations/${id}/cancel`, { method: "PUT" });
    toast("Reservation cancelled");
    loadMyActivity();
  } catch (e) {
    toast(e.message);
  }
}

// ---------- Reports ----------
document.querySelectorAll("[data-report]").forEach((btn) => {
  btn.addEventListener("click", async () => {
    try {
      const data = await api(`/reports/${btn.dataset.report}`);
      renderReport(data);
    } catch (e) {
      toast(e.message);
    }
  });
});

function renderReport(rows) {
  const out = document.getElementById("reportOutput");
  if (!rows.length) {
    out.innerHTML = `<p style="font-family:sans-serif">No data.</p>`;
    return;
  }
  const cols = Object.keys(rows[0]);
  out.innerHTML = `
    <table>
      <thead><tr>${cols.map((c) => `<th>${c}</th>`).join("")}</tr></thead>
      <tbody>
        ${rows
          .map((r) => `<tr>${cols.map((c) => `<td>${r[c]}</td>`).join("")}</tr>`)
          .join("")}
      </tbody>
    </table>`;
}

// ---------- Init ----------
refreshUserBox();
loadBooks();
