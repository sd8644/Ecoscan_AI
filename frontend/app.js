const $ = (id) => document.getElementById(id);
let blob = null;
let stream = null;
let previewUrl = null;

// Escape text before putting it in HTML (model output is untrusted)
function esc(s) {
  return String(s ?? "").replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
}

// fetch wrapper: if the session has expired, send the user to the login page
async function api(path, opts = {}) {
  const res = await fetch(path, { credentials: "same-origin", ...opts });
  if (res.status === 401) {
    location.replace("/login.html");
    throw new Error("Please log in.");
  }
  return res;
}

function toast(msg) {
  const t = document.createElement("div");
  t.className = "toast";
  t.textContent = msg;
  document.body.appendChild(t);
  setTimeout(() => t.remove(), 2800);
}

function confetti() {
  const colors = ["#2e7d32", "#00897b", "#ef6c00", "#1565c0", "#fbc02d", "#7b1fa2"];
  for (let i = 0; i < 46; i++) {
    const p = document.createElement("div");
    p.className = "confetti";
    p.style.left = Math.random() * 100 + "vw";
    p.style.background = colors[i % colors.length];
    p.style.animationDelay = Math.random() * 0.6 + "s";
    p.style.animationDuration = 1.8 + Math.random() * 1.4 + "s";
    document.body.appendChild(p);
    setTimeout(() => p.remove(), 3800);
  }
}

function countTo(el, to, decimals = 0) {
  const from = parseFloat(el.textContent) || 0;
  const start = performance.now(), dur = 700;
  function tick(now) {
    const k = Math.min(1, (now - start) / dur);
    el.textContent = (from + (to - from) * k).toFixed(decimals);
    if (k < 1) requestAnimationFrame(tick);
  }
  requestAnimationFrame(tick);
}

// Shrink big phone photos before upload (faster, cheaper)
async function shrink(file, maxDim = 1024) {
  try {
    const bmp = await createImageBitmap(file);
    const scale = Math.min(1, maxDim / Math.max(bmp.width, bmp.height));
    const c = document.createElement("canvas");
    c.width = Math.round(bmp.width * scale);
    c.height = Math.round(bmp.height * scale);
    c.getContext("2d").drawImage(bmp, 0, 0, c.width, c.height);
    return await new Promise((res) => c.toBlob((b) => res(b || file), "image/jpeg", 0.85));
  } catch {
    return file;
  }
}

async function setImage(file) {
  blob = await shrink(file);
  if (previewUrl) URL.revokeObjectURL(previewUrl);
  previewUrl = URL.createObjectURL(blob);
  $("preview").src = previewUrl;
  $("previewWrap").hidden = false;
  $("go").disabled = false;
}

// ---- Upload + drag and drop ----
$("file").addEventListener("change", (e) => e.target.files[0] && setImage(e.target.files[0]));
["dragenter", "dragover"].forEach((ev) =>
  $("drop").addEventListener(ev, (e) => { e.preventDefault(); $("drop").classList.add("over"); }));
["dragleave", "drop"].forEach((ev) =>
  $("drop").addEventListener(ev, (e) => { e.preventDefault(); $("drop").classList.remove("over"); }));
$("drop").addEventListener("drop", (e) => {
  const f = e.dataTransfer.files[0];
  if (f && f.type.startsWith("image/")) setImage(f);
});

// ---- Live camera ----
$("camBtn").addEventListener("click", async () => {
  try {
    stream = await navigator.mediaDevices.getUserMedia({ video: { facingMode: "environment" } });
    $("video").srcObject = stream;
    $("video").hidden = false;
    $("snapBtn").hidden = false;
  } catch (err) {
    toast(`Camera not available: ${err.message}`);
  }
});
$("snapBtn").addEventListener("click", () => {
  const v = $("video"), c = $("canvas");
  c.width = v.videoWidth; c.height = v.videoHeight;
  c.getContext("2d").drawImage(v, 0, 0);
  c.toBlob((b) => setImage(b), "image/jpeg", 0.9);
  stream.getTracks().forEach((t) => t.stop());
  $("video").hidden = true; $("snapBtn").hidden = true;
});

// ---- Classify ----
function showError(msg) {
  $("result").hidden = false;
  $("result").innerHTML = `<p class="error">${esc(msg)}</p>`;
}

$("go").addEventListener("click", async () => {
  $("go").disabled = true;
  $("previewWrap").classList.add("scanning");
  $("result").hidden = false;
  $("result").innerHTML = `<p class="note">🔍 Analysing your photo…</p>`;
  const form = new FormData();
  form.append("file", blob, "waste.jpg");
  try {
    const res = await api(`/classify?lang=${encodeURIComponent($("lang").value)}`, { method: "POST", body: form });
    const data = await res.json();
    if (!res.ok) throw new Error(data.detail || "Request failed");
    renderResult(data);
    $("result").scrollIntoView({ behavior: "smooth", block: "nearest" });
    if (data.new_badges.length) confetti();
    loadStats();
  } catch (err) {
    showError(err.message);
  }
  $("previewWrap").classList.remove("scanning");
  $("go").disabled = false;
});

const CAT_ICON = { recycle: "♻️", reuse: "🔧", reduce: "🌿" };

function renderResult(d) {
  let html = d.mock ? `<div class="banner">Demo mode: add a GEMINI_API_KEY to your .env file for real results.</div>` : "";
  if (d.summary) html += `<p class="summary">${esc(d.summary)}</p>`;
  if (!d.items.length) {
    $("result").innerHTML = html || "<p>No waste item found in this photo.</p>";
    return;
  }
  html += d.items.map((i, n) => `
    <div class="item ${esc(i.category)}" style="animation-delay:${n * 0.1}s">
      <h3>${CAT_ICON[i.category] || ""} ${esc(i.item)}<span class="tag ${esc(i.category)}">${esc(i.category)}</span></h3>
      <p class="meta">Material: ${esc(i.material)} · Bin: ${esc(i.bin)} · ~${esc(i.co2_kg)} kg CO₂e</p>
      <p>${esc(i.instructions)}</p>
      ${i.reuse_ideas.length ? `<b>Reuse ideas</b><ul>${i.reuse_ideas.map((r) => `<li>${esc(r)}</li>`).join("")}</ul>` : ""}
    </div>`).join("");
  html += `<div class="reward">⭐ +${esc(d.points_earned)} points · 🌍 about ${esc(d.co2_total_kg)} kg CO₂e saved</div>`;
  if (d.new_badges.length) {
    html += `<div class="reward">🎉 New badge unlocked: ${d.new_badges.map((b) => `${esc(b.icon)} ${esc(b.name)}`).join(", ")}</div>`;
  }
  if (d.tip) html += `<p class="tip">💡 ${esc(d.tip)}</p>`;
  $("result").innerHTML = html;
}

// ---- Dashboard ----
const CAT_COLORS = { recycle: "var(--recycle)", reuse: "var(--reuse)", reduce: "var(--reduce)" };

async function loadStats() {
  const s = await (await api("/stats")).json();
  const lv = s.level;
  $("levelIcon").textContent = lv.icon;
  $("levelName").textContent = lv.name;
  countTo($("levelPoints"), s.points);
  $("levelBar").style.width = `${lv.progress}%`;
  $("levelNext").textContent = lv.next_name ? `${lv.next_at - s.points} pts to ${lv.next_name}` : "Top level reached! 🎉";

  countTo($("tItems"), s.total_items);
  countTo($("tPoints"), s.points);
  countTo($("tCo2"), s.co2_saved_kg, 2);

  const max = Math.max(1, ...Object.values(s.by_category));
  $("catBars").innerHTML = Object.entries(s.by_category).map(([cat, n]) => `
    <div class="catrow"><span>${CAT_ICON[cat]} ${esc(cat)}</span>
      <div class="track"><div style="width:${(n / max) * 100}%;background:${CAT_COLORS[cat]}"></div></div>
      <b>${n}</b></div>`).join("");

  $("badgeGrid").innerHTML = s.badges.map((b) => `
    <div class="badge ${b.earned ? "" : "locked"}">
      <div class="icon">${esc(b.icon)}</div><b>${esc(b.name)}</b>
      <small>${esc(b.description)}</small>
      <small>${b.earned ? "Earned ✅" : `${esc(Math.min(b.value, b.threshold))} / ${esc(b.threshold)}`}</small>
    </div>`).join("");

  $("historyList").innerHTML = s.history.length
    ? s.history.map((h) => `<li>${CAT_ICON[h.category] || ""} <b>${esc(h.item)}</b>
        <span class="tag ${esc(h.category)}">${esc(h.category)}</span> <small>${esc(h.bin)}</small></li>`).join("")
    : `<li class="empty">No scans yet. Classify your first item! 🌱</li>`;
}

// ---- Tabs ----
document.querySelectorAll(".tab").forEach((btn) =>
  btn.addEventListener("click", () => {
    document.querySelectorAll(".tab").forEach((b) => b.classList.toggle("active", b === btn));
    document.querySelectorAll(".panel").forEach((p) => (p.hidden = p.id !== `tab-${btn.dataset.tab}`));
  }));

// ---- Reset + logout ----
$("resetBtn").addEventListener("click", async () => {
  if (confirm("Delete all your scans, points and badges?")) {
    await api("/history", { method: "DELETE" });
    toast("Your data was reset");
    loadStats();
  }
});
$("logoutBtn").addEventListener("click", async () => {
  await fetch("/auth/logout", { method: "POST" });
  location.replace("/login.html");
});

// ---- Start: make sure we're logged in ----
(async function init() {
  const res = await fetch("/auth/me");
  if (!res.ok) { location.replace("/login.html"); return; }
  const { username } = await res.json();
  $("userName").textContent = username;
  const h = new Date().getHours();
  $("greeting").textContent = `${h < 12 ? "Good morning" : h < 18 ? "Good afternoon" : "Good evening"}, ${username} 👋`;
  document.body.classList.remove("loading");
  loadStats();
})();
