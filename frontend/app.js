(() => {
  "use strict";

  const API_BASE = (window.CHATBOT_API || "").replace(/\/$/, "");
  const STATIC_MODE = !API_BASE;
  const ENDPOINT = API_BASE ? API_BASE + "/chat" : null;

  const chat = document.getElementById("chat");
  const form = document.getElementById("inputForm");
  const input = document.getElementById("input");
  const sendBtn = document.getElementById("sendBtn");
  const quick = document.getElementById("quickReplies");
  const resetBtn = document.getElementById("resetBtn");
  const botNameEl = document.getElementById("botName");

  let matcher = null;
  let typingEl = null;

  function now() {
    const d = new Date();
    return d.toLocaleTimeString([], { hour: "2-digit", minute: "2-digit" });
  }

  function addMsg(text, who) {
    const wrap = document.createElement("div");
    wrap.className = "msg " + who;
    const bubble = document.createElement("div");
    bubble.className = "bubble";
    bubble.textContent = text;
    const meta = document.createElement("div");
    meta.className = "meta";
    meta.textContent = now();
    wrap.appendChild(bubble);
    wrap.appendChild(meta);
    chat.appendChild(wrap);
    chat.scrollTop = chat.scrollHeight;
    return wrap;
  }

  function showTyping() {
    const wrap = document.createElement("div");
    wrap.className = "msg bot";
    const bubble = document.createElement("div");
    bubble.className = "bubble typing";
    bubble.innerHTML = "<span></span><span></span><span></span>";
    wrap.appendChild(bubble);
    chat.appendChild(wrap);
    chat.scrollTop = chat.scrollHeight;
    typingEl = wrap;
  }

  function hideTyping() {
    if (typingEl) { typingEl.remove(); typingEl = null; }
  }

  function setQuick(items, extra) {
    quick.innerHTML = "";
    (items || []).forEach((q) => {
      const b = document.createElement("button");
      b.className = "chip";
      b.textContent = q;
      b.addEventListener("click", () => send(q));
      quick.appendChild(b);
    });
    if (extra) quick.appendChild(extra);
  }

  function googleFormChip() {
    if (!window.GOOGLE_FORM_URL) return null;
    const b = document.createElement("button");
    b.className = "chip";
    b.textContent = "📝 Submit your question";
    b.addEventListener("click", () => window.open(window.GOOGLE_FORM_URL, "_blank"));
    return b;
  }

  async function send(text) {
    text = (text || "").trim();
    if (!text) return;
    addMsg(text, "user");
    input.value = "";
    sendBtn.disabled = true;
    showTyping();
    try {
      let data;
      if (STATIC_MODE) {
        await ensureMatcher();
        // tiny delay for UX
        await new Promise(r => setTimeout(r, 250));
        data = matcher.ask(text);
      } else {
        const res = await fetch(ENDPOINT, {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ message: text }),
        });
        if (!res.ok) throw new Error("HTTP " + res.status);
        data = await res.json();
      }
      hideTyping();
      addMsg(data.reply || "…", "bot");
      const extra = (data.type === "fallback") ? googleFormChip() : null;
      setQuick(data.suggestions || [], extra);
    } catch (e) {
      hideTyping();
      addMsg("Sorry, I couldn't reach the server. Please try again. (" + e.message + ")", "bot");
    } finally {
      sendBtn.disabled = false;
      input.focus();
    }
  }

  form.addEventListener("submit", (e) => {
    e.preventDefault();
    send(input.value);
  });

  resetBtn.addEventListener("click", () => {
    chat.innerHTML = "";
    setQuick([]);
    boot();
  });

  async function ensureMatcher() {
    if (matcher) return;
    const res = await fetch("faq_data.json");
    if (!res.ok) throw new Error("faq_data.json not found");
    const data = await res.json();
    matcher = new window.FaqMatcher.Matcher(data);
    if (data.bot_name) botNameEl.textContent = data.bot_name;
  }

  async function fetchHealth() {
    if (STATIC_MODE) {
      try { await ensureMatcher(); } catch (e) { /* ignore */ }
      return;
    }
    try {
      const r = await fetch(API_BASE + "/health");
      if (r.ok) {
        const d = await r.json();
        if (d.bot) botNameEl.textContent = d.bot;
      }
    } catch (e) { /* offline ok */ }
  }

  async function boot() {
    await fetchHealth();
    let welcome = window.CHATBOT_WELCOME;
    if (!welcome) {
      try {
        if (STATIC_MODE) {
          await ensureMatcher();
          welcome = matcher.data.greeting || "";
        } else {
          // leave default
        }
      } catch (e) { /* ignore */ }
    }
    addMsg(welcome || "Hi! 👋 I'm your FAQ assistant. Ask me anything, or tap a topic below.", "bot");

    let topics = null;
    if (STATIC_MODE) {
      try {
        await ensureMatcher();
        const t = matcher.topics();
        topics = Object.values(t).flat().slice(0, 8);
      } catch (e) { /* ignore */ }
    } else {
      try {
        const r = await fetch(API_BASE + "/topics");
        if (r.ok) {
          const d = await r.json();
          topics = Object.values(d.topics || {}).flat().slice(0, 8);
        }
      } catch (e) { /* ignore */ }
    }
    if (topics && topics.length) setQuick(topics);
    else setQuick(["What is this group about?", "How do I register?", "What benefits do registered members get?"]);
  }

  boot();
})();