const $ = (id) => document.getElementById(id);
let mode = "login";

// Already logged in? Go straight to the app.
fetch("/auth/me").then((r) => { if (r.ok) location.replace("/"); });

function setMode(m) {
  mode = m;
  const login = m === "login";
  $("tabLogin").classList.toggle("active", login);
  $("tabSignup").classList.toggle("active", !login);
  $("title").textContent = login ? "Welcome back 👋" : "Join EcoScanAI 🌱";
  $("subtitle").textContent = login ? "Log in to continue your eco journey." : "Create a free account to track your impact.";
  $("submit").textContent = login ? "Log in" : "Create account";
  $("password").autocomplete = login ? "current-password" : "new-password";
  $("hint").hidden = login;
  $("error").hidden = true;
}
$("tabLogin").addEventListener("click", () => setMode("login"));
$("tabSignup").addEventListener("click", () => setMode("signup"));

$("showPw").addEventListener("click", () => {
  const show = $("password").type === "password";
  $("password").type = show ? "text" : "password";
  $("showPw").textContent = show ? "Hide" : "Show";
});

$("form").addEventListener("submit", async (e) => {
  e.preventDefault();
  $("error").hidden = true;
  const username = $("username").value.trim();
  const password = $("password").value;
  if (!username || !password) {
    $("error").textContent = "Please enter a username and password.";
    $("error").hidden = false;
    return;
  }
  $("submit").disabled = true;
  const label = $("submit").textContent;
  $("submit").textContent = "Please wait…";
  try {
    const res = await fetch(mode === "login" ? "/auth/login" : "/auth/register", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ username, password }),
    });
    const data = await res.json().catch(() => ({}));
    if (!res.ok) throw new Error(data.detail || "Something went wrong. Please try again.");
    location.href = "/";
  } catch (err) {
    $("error").textContent = err.message;
    $("error").hidden = false;
    $("submit").disabled = false;
    $("submit").textContent = label;
  }
});

// Rotating eco facts
const facts = [
  "Sorting waste at home makes recycling far more effective.",
  "Reusing something is usually better than recycling it.",
  "Food scraps can become compost instead of landfill.",
  "E-waste contains valuable materials, so never put it in the normal bin.",
  "The best waste is the waste you never create.",
  "Rinsing containers keeps a whole batch of recycling clean.",
];
let f = 0;
setInterval(() => {
  const el = $("fact");
  el.style.opacity = 0;
  setTimeout(() => { f = (f + 1) % facts.length; el.textContent = facts[f]; el.style.opacity = 1; }, 400);
}, 4500);
