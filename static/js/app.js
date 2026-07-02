/* ═══════════════════════════════════════════════════════════════
   NutriBot – Frontend Application Logic
   IBM Watsonx.ai  ·  Nutrition Agent  ·  app.js
   ═══════════════════════════════════════════════════════════════ */

"use strict";

/* ── Configure marked.js ─────────────────────────────────────── */
if (typeof marked !== "undefined") {
  marked.setOptions({ breaks: true, gfm: true });
}

function renderMarkdown(text) {
  if (typeof marked !== "undefined") {
    return marked.parse(text);
  }
  // Fallback: simple newline → <br>
  return text.replace(/\n/g, "<br/>");
}

/* ══════════════════════════════════════════════════════════════
   SECTION NAVIGATION
   ══════════════════════════════════════════════════════════════ */
const navItems   = document.querySelectorAll(".nav-item");
const sections   = document.querySelectorAll(".content-section");
const pageTitle  = document.getElementById("pageTitle");
const sectionTitles = {
  chat:      "AI Nutrition Chat",
  dashboard: "Nutrition Dashboard",
  "meal-plan": "Meal Planner",
  bmi:       "BMI & Calorie Calculator",
  family:    "Family Nutrition Planner",
  profile:   "My Profile",
};

function showSection(id) {
  sections.forEach(s => s.classList.remove("active"));
  navItems.forEach(n => n.classList.remove("active"));

  const target = document.getElementById("section-" + id);
  if (target) target.classList.add("active");

  const nav = document.querySelector(`.nav-item[data-section="${id}"]`);
  if (nav) nav.classList.add("active");

  pageTitle.textContent = sectionTitles[id] || id;
  closeSidebar();
}

navItems.forEach(item => {
  item.addEventListener("click", e => {
    e.preventDefault();
    showSection(item.dataset.section);
  });
});

/* ══════════════════════════════════════════════════════════════
   SIDEBAR (MOBILE)
   ══════════════════════════════════════════════════════════════ */
const sidebar       = document.getElementById("sidebar");
const sidebarOpen   = document.getElementById("sidebarOpen");
const sidebarClose  = document.getElementById("sidebarClose");

// Create overlay element
const overlay = document.createElement("div");
overlay.className = "sidebar-overlay";
document.body.appendChild(overlay);

function openSidebar()  { sidebar.classList.add("open"); overlay.classList.add("show"); }
function closeSidebar() { sidebar.classList.remove("open"); overlay.classList.remove("show"); }

sidebarOpen?.addEventListener("click", openSidebar);
sidebarClose?.addEventListener("click", closeSidebar);
overlay.addEventListener("click", closeSidebar);

/* ══════════════════════════════════════════════════════════════
   DARK MODE TOGGLE
   ══════════════════════════════════════════════════════════════ */
const themeToggle = document.getElementById("themeToggle");
const themeIcon   = document.getElementById("themeIcon");
const themeLabel  = document.getElementById("themeLabel");
const html        = document.documentElement;

function applyTheme(theme) {
  html.setAttribute("data-theme", theme);
  localStorage.setItem("nutribot-theme", theme);
  if (theme === "dark") {
    themeIcon.className  = "bi bi-sun-fill";
    themeLabel.textContent = "Light Mode";
  } else {
    themeIcon.className  = "bi bi-moon-fill";
    themeLabel.textContent = "Dark Mode";
  }
}

// Load saved theme
const savedTheme = localStorage.getItem("nutribot-theme") || "light";
applyTheme(savedTheme);

themeToggle?.addEventListener("click", () => {
  const current = html.getAttribute("data-theme");
  applyTheme(current === "dark" ? "light" : "dark");
});

/* ══════════════════════════════════════════════════════════════
   CHAT FUNCTIONALITY
   ══════════════════════════════════════════════════════════════ */
const chatMessages     = document.getElementById("chatMessages");
const chatInput        = document.getElementById("chatInput");
const sendBtn          = document.getElementById("sendBtn");
const typingIndicator  = document.getElementById("typingIndicator");
const clearChatLink    = document.getElementById("clearChat");

let isSending = false;

function appendMessage(role, content, time) {
  const row = document.createElement("div");
  row.className = `msg-row ${role === "user" ? "user-row" : "bot-row"}`;

  const avatar = document.createElement("div");
  avatar.className = `msg-avatar ${role === "user" ? "user-avatar" : "bot-avatar"}`;
  avatar.textContent = role === "user" ? "👤" : "🥗";

  const bubble = document.createElement("div");
  bubble.className = `msg-bubble ${role === "user" ? "user-bubble" : "bot-bubble"}`;

  if (role === "bot") {
    bubble.innerHTML = renderMarkdown(content);
  } else {
    bubble.textContent = content;
  }

  const timeEl = document.createElement("div");
  timeEl.className = "msg-time";
  timeEl.textContent = time || getCurrentTime();

  const inner = document.createElement("div");
  inner.appendChild(bubble);
  inner.appendChild(timeEl);

  row.appendChild(avatar);
  row.appendChild(inner);
  chatMessages.appendChild(row);
  scrollToBottom();
}

function scrollToBottom() {
  chatMessages.scrollTop = chatMessages.scrollHeight;
}

function getCurrentTime() {
  return new Date().toLocaleTimeString("en-US", { hour: "2-digit", minute: "2-digit" });
}

function showTyping() {
  typingIndicator.classList.remove("d-none");
  scrollToBottom();
}

function hideTyping() {
  typingIndicator.classList.add("d-none");
}

async function sendMessage(text) {
  text = (text || chatInput.value).trim();
  if (!text || isSending) return;

  isSending = true;
  sendBtn.disabled = true;
  chatInput.value = "";
  autoResizeTextarea();

  appendMessage("user", text);
  showTyping();

  try {
    const res = await fetch("/api/chat", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ message: text }),
    });

    const data = await res.json();
    hideTyping();

    if (data.error) {
      appendMessage("bot", `⚠️ ${data.error}`);
    } else {
      appendMessage("bot", data.response, data.timestamp);
    }
  } catch (err) {
    hideTyping();
    appendMessage("bot", "⚠️ Network error. Please check your connection and try again.");
  } finally {
    isSending = false;
    sendBtn.disabled = false;
    chatInput.focus();
  }
}

// Send on button click
sendBtn?.addEventListener("click", () => sendMessage());

// Send on Enter (not Shift+Enter)
chatInput?.addEventListener("keydown", e => {
  if (e.key === "Enter" && !e.shiftKey) {
    e.preventDefault();
    sendMessage();
  }
});

// Auto-resize textarea
function autoResizeTextarea() {
  if (!chatInput) return;
  chatInput.style.height = "auto";
  chatInput.style.height = Math.min(chatInput.scrollHeight, 120) + "px";
}

chatInput?.addEventListener("input", autoResizeTextarea);

// Quick chips
document.querySelectorAll(".chip").forEach(chip => {
  chip.addEventListener("click", () => {
    const msg = chip.dataset.msg;
    if (msg) sendMessage(msg);
  });
});

// Clear chat
clearChatLink?.addEventListener("click", async e => {
  e.preventDefault();
  if (!confirm("Clear all chat history?")) return;
  await fetch("/api/reset", { method: "POST" });
  // Remove all messages except the first welcome row
  const rows = chatMessages.querySelectorAll(".msg-row");
  rows.forEach((r, i) => { if (i > 0) r.remove(); });
});

/* ══════════════════════════════════════════════════════════════
   PROFILE SAVE
   ══════════════════════════════════════════════════════════════ */
const saveProfileBtn     = document.getElementById("saveProfileBtn");
const profileSavedAlert  = document.getElementById("profileSavedAlert");

saveProfileBtn?.addEventListener("click", async () => {
  const profile = {
    name:              document.getElementById("pName")?.value,
    age:               document.getElementById("pAge")?.value,
    gender:            document.getElementById("pGender")?.value,
    height:            document.getElementById("pHeight")?.value,
    weight:            document.getElementById("pWeight")?.value,
    goal:              document.getElementById("pGoal")?.value,
    diet_type:         document.getElementById("pDiet")?.value,
    activity:          document.getElementById("pActivity")?.value,
    allergies:         document.getElementById("pAllergies")?.value,
    health_conditions: document.getElementById("pHealth")?.value,
  };

  const res  = await fetch("/api/profile", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(profile),
  });
  const data = await res.json();

  if (data.status === "ok") {
    profileSavedAlert?.classList.remove("d-none");
    setTimeout(() => profileSavedAlert?.classList.add("d-none"), 4000);
    updateDashboardFromProfile(profile);
  }
});

/* ══════════════════════════════════════════════════════════════
   DASHBOARD
   ══════════════════════════════════════════════════════════════ */
function updateDashboardFromProfile(p) {
  if (p.goal) document.getElementById("dashGoal").textContent = p.goal;

  if (p.weight && p.height) {
    const bmi = (parseFloat(p.weight) / Math.pow(parseFloat(p.height) / 100, 2)).toFixed(1);
    document.getElementById("dashBmi").textContent = bmi;
  }

  if (p.weight && p.height && p.age && p.gender) {
    const w = parseFloat(p.weight), h = parseFloat(p.height), a = parseInt(p.age);
    let bmr = p.gender === "female"
      ? 447.593 + 9.247 * w + 3.098 * h - 4.330 * a
      : 88.362 + 13.397 * w + 4.799 * h - 5.677 * a;
    const tdee = Math.round(bmr * 1.55);
    document.getElementById("dashCalories").textContent = tdee + " kcal";
    document.getElementById("dashProtein").textContent  = Math.round(w * 1.6) + "g";
  }
}

/* ── Quick Plan Generator ────────────────────────────────────── */
const generatePlanBtn  = document.getElementById("generatePlanBtn");
const quickPlanOutput  = document.getElementById("quickPlanOutput");

generatePlanBtn?.addEventListener("click", async () => {
  const goal     = document.getElementById("qpGoal")?.value;
  const diet     = document.getElementById("qpDiet")?.value;
  const calories = document.getElementById("qpCalories")?.value;

  generatePlanBtn.disabled = true;
  generatePlanBtn.innerHTML = '<span class="spinner-border spinner-border-sm me-2"></span>Generating…';

  quickPlanOutput?.classList.remove("d-none");
  quickPlanOutput.innerHTML = '<p class="text-muted">Crafting your meal plan with IBM Granite…</p>';

  try {
    const res  = await fetch("/api/quick-plan", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ goal, diet, calories }),
    });
    const data = await res.json();
    quickPlanOutput.innerHTML = renderMarkdown(data.plan || "No plan generated.");
  } catch {
    quickPlanOutput.innerHTML = "<p class='text-danger'>Failed to generate plan. Please try again.</p>";
  } finally {
    generatePlanBtn.disabled = false;
    generatePlanBtn.innerHTML = '<i class="bi bi-lightning-fill me-1"></i>Generate Plan';
  }
});

/* ══════════════════════════════════════════════════════════════
   MEAL PLANNER
   ══════════════════════════════════════════════════════════════ */
const generateMealPlanBtn = document.getElementById("generateMealPlanBtn");
const mpLoading           = document.getElementById("mpLoading");
const mpResult            = document.getElementById("mpResult");
const mpContent           = document.getElementById("mpContent");

generateMealPlanBtn?.addEventListener("click", async () => {
  const diet     = document.getElementById("mpDiet")?.value;
  const goal     = document.getElementById("mpGoal")?.value;
  const duration = document.getElementById("mpDuration")?.value;

  const prompt = `Create a detailed ${duration} ${diet} meal plan for ${goal}. Include meal timings, portion sizes in Indian measures, calorie counts, and a shopping list. Format with clear headings and emoji.`;

  generateMealPlanBtn.disabled = true;
  mpLoading?.classList.remove("d-none");
  mpResult?.classList.add("d-none");

  try {
    const res  = await fetch("/api/chat", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ message: prompt }),
    });
    const data = await res.json();

    mpContent.innerHTML = renderMarkdown(data.response || "Could not generate plan.");
    mpResult?.classList.remove("d-none");
  } catch {
    mpContent.innerHTML = "<p class='text-danger'>Failed to generate meal plan.</p>";
    mpResult?.classList.remove("d-none");
  } finally {
    generateMealPlanBtn.disabled = false;
    mpLoading?.classList.add("d-none");
  }
});

/* ══════════════════════════════════════════════════════════════
   BMI CALCULATOR
   ══════════════════════════════════════════════════════════════ */
const calcBmiBtn = document.getElementById("calcBmiBtn");

calcBmiBtn?.addEventListener("click", async () => {
  const weight = parseFloat(document.getElementById("bmiWeight")?.value);
  const height = parseFloat(document.getElementById("bmiHeight")?.value);

  if (!weight || !height || weight < 20 || height < 100) {
    alert("Please enter valid weight (kg) and height (cm).");
    return;
  }

  try {
    const res  = await fetch("/api/bmi", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ weight, height }),
    });
    const data = await res.json();

    document.getElementById("bmiScore").textContent    = data.bmi;
    document.getElementById("bmiScore").style.color    = data.color;
    document.getElementById("bmiCategory").textContent = data.category;
    document.getElementById("bmiCategory").style.color = data.color;
    document.getElementById("bmiAdvice").textContent   = `💡 ${data.advice}`;
    document.getElementById("bmiResult")?.classList.remove("d-none");
  } catch {
    alert("Failed to calculate BMI. Please try again.");
  }
});

/* ══════════════════════════════════════════════════════════════
   CALORIE CALCULATOR
   ══════════════════════════════════════════════════════════════ */
const calcCalBtn = document.getElementById("calcCalBtn");

calcCalBtn?.addEventListener("click", async () => {
  const age      = parseInt(document.getElementById("calAge")?.value);
  const gender   = document.getElementById("calGender")?.value;
  const weight   = parseFloat(document.getElementById("calWeight")?.value);
  const height   = parseFloat(document.getElementById("calHeight")?.value);
  const activity = document.getElementById("calActivity")?.value;

  if (!age || !weight || !height) {
    alert("Please fill in all fields.");
    return;
  }

  try {
    const res  = await fetch("/api/calories", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ age, gender, weight, height, activity }),
    });
    const d = await res.json();

    const calCards = document.getElementById("calorieCards");
    calCards.innerHTML = `
      <div class="cal-card">
        <div class="cal-num text-success">${d.bmr}</div>
        <div class="cal-lbl">BMR (Base)</div>
      </div>
      <div class="cal-card">
        <div class="cal-num" style="color:var(--accent)">${d.tdee}</div>
        <div class="cal-lbl">Maintain Weight</div>
      </div>
      <div class="cal-card">
        <div class="cal-num text-danger">${d.weight_loss}</div>
        <div class="cal-lbl">Weight Loss (−500)</div>
      </div>
      <div class="cal-card">
        <div class="cal-num text-primary">${d.weight_gain}</div>
        <div class="cal-lbl">Weight Gain (+500)</div>
      </div>
    `;

    const macroSummary = document.getElementById("macroSummary");
    macroSummary.innerHTML = `
      <div class="macro-pill">
        <div class="mp-val" style="color:#f59e0b">${d.carbs_g}g</div>
        <div class="mp-lbl">Carbs</div>
      </div>
      <div class="macro-pill">
        <div class="mp-val" style="color:#3b82f6">${d.protein_g}g</div>
        <div class="mp-lbl">Protein</div>
      </div>
      <div class="macro-pill">
        <div class="mp-val" style="color:#ec4899">${d.fat_g}g</div>
        <div class="mp-lbl">Fats</div>
      </div>
    `;

    document.getElementById("calResult")?.classList.remove("d-none");
  } catch {
    alert("Failed to calculate calories. Please try again.");
  }
});

/* ══════════════════════════════════════════════════════════════
   FAMILY PLANNER
   ══════════════════════════════════════════════════════════════ */
const familyMembers        = document.getElementById("familyMembers");
const addMemberBtn         = document.getElementById("addMemberBtn");
const generateFamilyBtn    = document.getElementById("generateFamilyPlanBtn");
const familyResult         = document.getElementById("familyResult");
const familyPlanContent    = document.getElementById("familyPlanContent");
const memberTemplate       = document.getElementById("familyMemberTemplate");

let memberCount = 0;

function addMember() {
  memberCount++;
  const clone = memberTemplate.content.cloneNode(true);
  clone.querySelector(".member-index").textContent = memberCount;
  clone.querySelector(".remove-member-btn").addEventListener("click", function () {
    this.closest(".family-member-card").remove();
    renumberMembers();
  });
  familyMembers.appendChild(clone);
}

function renumberMembers() {
  document.querySelectorAll(".member-index").forEach((el, i) => {
    el.textContent = i + 1;
  });
  memberCount = document.querySelectorAll(".family-member-card").length;
}

// Add 2 default members on load
addMember();
addMember();

addMemberBtn?.addEventListener("click", addMember);

generateFamilyBtn?.addEventListener("click", async () => {
  const cards = document.querySelectorAll(".family-member-card");
  if (cards.length === 0) {
    alert("Please add at least one family member.");
    return;
  }

  const members = Array.from(cards).map(card => ({
    name:   card.querySelector(".member-name")?.value || "Member",
    age:    card.querySelector(".member-age")?.value  || "?",
    gender: card.querySelector(".member-gender")?.value,
    goal:   card.querySelector(".member-goal")?.value,
    health: card.querySelector(".member-health")?.value || "None",
  }));

  generateFamilyBtn.disabled = true;
  generateFamilyBtn.innerHTML = '<span class="spinner-border spinner-border-sm me-2"></span>Generating…';

  familyResult?.classList.remove("d-none");
  familyPlanContent.innerHTML = '<p class="text-muted">Generating family plan with IBM Granite…</p>';

  try {
    const res  = await fetch("/api/family", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ members }),
    });
    const data = await res.json();
    familyPlanContent.innerHTML = renderMarkdown(data.plan || "Could not generate family plan.");
  } catch {
    familyPlanContent.innerHTML = "<p class='text-danger'>Failed to generate plan.</p>";
  } finally {
    generateFamilyBtn.disabled = false;
    generateFamilyBtn.innerHTML = '<i class="bi bi-people-fill me-2"></i>Generate Family Plan';
  }
});

/* ══════════════════════════════════════════════════════════════
   INIT
   ══════════════════════════════════════════════════════════════ */
document.addEventListener("DOMContentLoaded", () => {
  showSection("chat");
  chatInput?.focus();
});
