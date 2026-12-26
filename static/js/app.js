const $ = (s) => document.querySelector(s);
const $$ = (s) => document.querySelectorAll(s);
const history = [];
let faqs = [], busy = false;

function go(id) {
  $$(".screen").forEach((s) => s.classList.toggle("active", s.id === id));
  $$("nav button").forEach((b) => b.classList.toggle("on", b.dataset.go === id));
}
$$("[data-go]").forEach((b) => (b.onclick = () => go(b.dataset.go)));

function bubble(text, who) {
  const p = document.createElement("p");
  p.className = who;
  p.textContent = text;
  $("#messages").append(p);
  p.scrollIntoView({block: "end"});
  return p;
}

async function ask(message) {
  if (!message || busy) return;
  busy = true;
  bubble(message, "user");
  const reply = bubble("Typing…", "bot typing");
  try {
    const res = await fetch("/api/chat", {
      method: "POST",
      headers: {"Content-Type": "application/json"},
      body: JSON.stringify({message, history: history.slice(-6)})
    });
    const data = await res.json();
    reply.textContent = data.answer || data.error;
    if (data.answer) {
      const tag = document.createElement("small");
      tag.textContent = data.source;
      reply.append(tag);
      history.push({role: "user", text: message}, {role: "bot", text: data.answer});
    }
  } catch {
    reply.textContent = "Could not reach the server. Check that the app is running.";
  }
  reply.classList.remove("typing");
  reply.scrollIntoView({block: "end"});
  busy = false;
}

$("#form").onsubmit = (e) => {
  e.preventDefault();
  if (busy) return;
  const message = $("#input").value.trim();
  $("#input").value = "";
  ask(message);
};

function showCards(tab) {
  $$("[data-tab]").forEach((b) => b.classList.toggle("on", b.dataset.tab === tab));
  $("#cards").replaceChildren(...faqs.filter((f) => f.category === tab).map((f) => {
    const card = document.createElement("button");
    card.textContent = f.question;
    card.onclick = () => { go("chat"); ask(f.question); };
    return card;
  }));
}
$$("[data-tab]").forEach((b) => (b.onclick = () => showCards(b.dataset.tab)));
fetch("/api/faqs").then((r) => r.json()).then((data) => { faqs = data; showCards("tasks"); });
