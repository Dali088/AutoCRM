const view = document.getElementById("view");
const dialog = document.getElementById("dialog");
const toastBox = document.getElementById("toast");

const SHOWROOMS = { TUNIS: "Tunis", SOUSSE: "Sousse", SFAX: "Sfax", BIZERTE: "Bizerte", GABES: "Gabès" };
const STATUS = { NEW: "Nouveau", TEST_DRIVE: "Essai", NEGOTIATION: "Négociation", WON: "Gagné", LOST: "Perdu" };
const SOURCES = { WEB: "Site web", PHONE: "Téléphone", SHOWROOM: "Concession", TEST_DRIVE: "Demande d'essai" };
const TYPES = { TEST_DRIVE: "Essai", MAINTENANCE: "Entretien" };
const APPOINTMENT = { BOOKED: "Réservé", DONE: "Effectué", CANCELLED: "Annulé" };
const TEMPERATURE = { HOT: "Chaud", WARM: "Tiède", COLD: "Froid" };
const INTERACTION = { CALL: "Appel", EMAIL: "E-mail", VISIT: "Visite", NOTE: "Note", LEAD: "Vente", APPOINTMENT: "Rendez-vous", PURCHASE: "Achat" };

// ---------- outils ----------
const esc = (v) => String(v ?? "").replace(/[&<>"']/g, (c) => `&#${c.charCodeAt(0)};`);
const money = (v) => (v == null ? "–" : `${Number(v).toLocaleString("fr-FR", { maximumFractionDigits: 0 })} DT`);
const date = (v) => new Date(v).toLocaleString("fr-FR", { dateStyle: "short", timeStyle: "short" });
const options = (map) => Object.entries(map).map(([k, v]) => `<option value="${esc(k)}">${esc(v)}</option>`).join("");
const table = (head, rows, empty) => rows.length
  ? `<table><thead><tr>${head.map((h) => `<th${h.startsWith("#") ? ' class="num"' : ""}>${h.replace("#", "")}</th>`).join("")}</tr></thead><tbody>${rows.join("")}</tbody></table>`
  : `<p class="muted">${empty}</p>`;

async function api(path, method = "GET", body) {
  const response = await fetch(`/api${path}`, {
    method, headers: body ? { "Content-Type": "application/json" } : {}, body: body && JSON.stringify(body),
  });
  const text = await response.text();
  let data = null;
  try { data = text ? JSON.parse(text) : null; } catch { /* réponse non JSON, ex. erreur du proxy */ }
  if (!response.ok) throw new Error(data?.detail ?? `Service indisponible (${response.status})`);
  return data;
}

let toastTimer;
function toast(message) {
  toastBox.textContent = message;
  toastBox.classList.add("show");
  clearTimeout(toastTimer);
  toastTimer = setTimeout(() => toastBox.classList.remove("show"), 4000);
}

function openForm(title, fields, submit) {
  dialog.innerHTML = `<form><h2>${esc(title)}</h2>${fields}<div class="end">
    <button type="button" data-close>Annuler</button><button class="primary">Enregistrer</button></div></form>`;
  dialog.querySelector("form").onsubmit = async (e) => {
    e.preventDefault();
    const button = e.submitter;
    button.disabled = true;
    try {
      await submit(Object.fromEntries(new FormData(e.target)));
      dialog.close();
      await render();
    } catch (error) { toast(error.message); } finally { button.disabled = false; }
  };
  dialog.showModal();
}
dialog.addEventListener("click", (e) => { if (e.target.closest("[data-close]")) dialog.close(); });

async function customerOptions() {
  const { items } = await api("/customers?limit=200");
  if (!items.length) throw new Error("Créez d'abord un client");
  return items.map((c) => `<option value="${c.id}">${esc(c.firstName)} ${esc(c.lastName)} – ${esc(c.email)}</option>`).join("");
}
const modelOptions = async () => options(Object.fromEntries((await api("/models")).map((m) => [m.code, `${m.name} – ${money(m.price)}`])));

// ---------- pages ----------
const pages = {
  async dashboard() {
    const [kpi, showrooms, leads] = await Promise.all([
      api("/analytics/kpis"), api("/analytics/showrooms"), api("/analytics/leads?limit=10")]);
    const tile = (label, value) => `<div class="card"><small>${label}</small><b>${value}</b></div>`;
    return `<div class="bar"><h1>Tableau de bord</h1></div>
      <div class="tiles">
        ${tile("Clients", kpi.customers)}${tile("Leads ouverts", kpi.openLeads)}${tile("Essais demandés", kpi.testDrives)}
        ${tile("Ventes", kpi.sales)}${tile("Chiffre d'affaires", money(kpi.revenue))}
        ${tile("Taux de réussite", kpi.winRate == null ? "–" : `${Math.round(kpi.winRate * 100)} %`)}
      </div>
      <section class="card"><h2>Leads à appeler en premier <small>(score ${esc(leads.scoringModel)})</small></h2>
        ${table(["Client", "Modèle", "Concession", "Étape", "Priorité", "#Score"], leads.items.map((l) => `<tr>
          <td><button class="link" data-customer="${l.customerId}">${esc(l.customerName)}</button></td><td>${esc(l.model)}</td>
          <td>${SHOWROOMS[l.showroom]}</td><td>${STATUS[l.status]}</td>
          <td><span class="tag ${l.temperature}">${TEMPERATURE[l.temperature]}</span></td><td class="num">${l.score}</td></tr>`),
          "Aucun lead ouvert.")}</section>
      <section class="card"><h2>Résultats par concession</h2>
        ${table(["Concession", "#Leads ouverts", "#Ventes", "#Chiffre d'affaires"], showrooms.map((s) => `<tr>
          <td>${SHOWROOMS[s.showroom]}</td><td class="num">${s.openLeads}</td><td class="num">${s.sales}</td>
          <td class="num">${money(s.revenue)}</td></tr>`), "Pas encore de données.")}</section>`;
  },

  async customers() {
    const { items, total } = await api(`/customers?q=${encodeURIComponent(search)}`);
    return `<div class="bar"><h1>Clients</h1>
        <input id="search" type="search" placeholder="Nom, e-mail, téléphone" aria-label="Rechercher" value="${esc(search)}">
        <button class="primary" data-new="customer">Nouveau client</button></div>
      <section class="card">${table(["Nom", "E-mail", "Téléphone", "Ville"], items.map((c) => `<tr>
        <td><button class="link" data-customer="${c.id}">${esc(c.firstName)} ${esc(c.lastName)}</button></td>
        <td>${esc(c.email)}</td><td>${esc(c.phone)}</td><td>${esc(c.city)}</td></tr>`), "Aucun client trouvé.")}
        ${total > items.length ? `<p class="muted">${items.length} clients affichés sur ${total}. Précisez la recherche.</p>` : ""}</section>`;
  },

  async sales() {
    const columns = await Promise.all(Object.keys(STATUS).map(async (s) => [s, await api(`/leads?status=${s}&limit=30`)]));
    const actions = {
      NEW: [["TEST_DRIVE", "Essai"], ["QUOTE", "Devis"], ["LOST", "Perdu"]],
      TEST_DRIVE: [["QUOTE", "Devis"], ["LOST", "Perdu"]],
      NEGOTIATION: [["QUOTE", "Nouveau devis"], ["WON", "Gagné"], ["LOST", "Perdu"]], WON: [], LOST: [],
    };
    return `<div class="bar"><h1>Ventes</h1><button class="primary" data-new="lead">Nouveau lead</button></div>
      <div class="board">${columns.map(([status, leads]) => `<section><h2>${STATUS[status]} <small>${leads.length === 30 ? "30+" : leads.length}</small></h2>
        ${leads.map((l) => `<article class="lead"><button class="link" data-customer="${l.customerId}">${esc(l.customerName)}</button>
          <div>${esc(l.model)}</div><small>${SHOWROOMS[l.showroom]} · ${money(l.amount ?? l.modelPrice)}</small>
          <div class="actions">${actions[status].map(([a, t]) => `<button data-lead="${l.id}" data-action="${a}">${t}</button>`).join("")}</div>
        </article>`).join("")}</section>`).join("")}</div>`;
  },

  async appointments() {
    const items = await api(`/appointments?limit=200${fromDay && `&from=${fromDay}`}`);
    return `<div class="bar"><h1>Rendez-vous</h1>
        <label>À partir du <input id="from-day" type="date" value="${esc(fromDay)}"></label>
        <button class="primary" data-new="appointment">Nouveau rendez-vous</button></div>
      <section class="card">${table(["Date", "Client", "Type", "Modèle", "Concession", "Statut", ""], items.map((a) => `<tr>
        <td>${date(a.startAt)}</td><td><button class="link" data-customer="${a.customerId}">${esc(a.customerName)}</button></td>
        <td>${TYPES[a.type]}</td><td>${esc(a.model)}</td><td>${SHOWROOMS[a.showroom]}</td>
        <td><span class="tag">${APPOINTMENT[a.status]}</span></td>
        <td>${a.status === "BOOKED" ? `<button data-appointment="${a.id}" data-status="DONE">Effectué</button>
          <button data-appointment="${a.id}" data-status="CANCELLED">Annuler</button>` : ""}</td></tr>`), "Aucun rendez-vous à partir de cette date.")}
        ${items.length === 200 ? `<p class="muted">200 rendez-vous affichés au maximum. Choisissez une date pour voir la suite.</p>` : ""}</section>`;
  },

  async notifications() {
    const items = await api("/notifications");
    return `<div class="bar"><h1>Notifications</h1><small>Envois simulés</small></div>
      <section class="card">${table(["Date", "Destinataire", "Message", "Statut"], items.map((n) => `<tr>
        <td>${date(n.createdAt)}</td><td>${esc(n.recipient)}</td><td><strong>${esc(n.subject)}</strong><br><small>${esc(n.body)}</small></td>
        <td><span class="tag ${n.status}">${n.status === "SENT" ? "Envoyé" : "Échec"}</span></td></tr>`), "Aucune notification.")}</section>`;
  },
};

// ---------- actions ----------
const forms = {
  async customer() {
    openForm("Nouveau client", `
      <label>Prénom<input name="firstName" required maxlength="80"></label><label>Nom<input name="lastName" required maxlength="80"></label>
      <label>E-mail<input name="email" type="email" required></label>
      <label>Téléphone<input name="phone" required pattern="\\+?[0-9 ]{8,20}" placeholder="20 123 456"></label>
      <label>Ville<input name="city" required maxlength="80"></label>`, (f) => api("/customers", "POST", f));
  },
  async lead() {
    const { TEST_DRIVE, ...sources } = SOURCES;
    openForm("Nouveau lead", `<label>Client<select name="customerId">${await customerOptions()}</select></label>
      <label>Modèle<select name="modelCode">${await modelOptions()}</select></label>
      <label>Concession<select name="showroom">${options(SHOWROOMS)}</select></label>
      <label>Origine<select name="source">${options(sources)}</select></label>
      <label>Budget en DT (facultatif)<input name="budget" type="number" min="1"></label>`,
      (f) => api("/leads", "POST", { ...f, budget: f.budget ? Number(f.budget) : null }));
  },
  async appointment() {
    const hours = Object.fromEntries(Array.from({ length: 10 }, (_, i) => [String(i + 8).padStart(2, "0"), `${i + 8} h`]));
    openForm("Nouveau rendez-vous", `<label>Client<select name="customerId">${await customerOptions()}</select></label>
      <label>Type<select name="type">${options(TYPES)}</select></label>
      <label>Modèle<select name="modelCode">${await modelOptions()}</select></label>
      <label>Concession<select name="showroom">${options(SHOWROOMS)}</select></label>
      <label>Jour (fermé le dimanche)<input name="day" type="date" required></label>
      <label>Heure<select name="hour">${options(hours)}</select></label>`,
      async ({ day, hour, ...f }) => {
        await api("/appointments", "POST", { ...f, startAt: `${day}T${hour}:00:00` });
        fromDay = day; // la liste s'ouvre sur le jour réservé, le nouveau rendez-vous est donc visible
        toast("Rendez-vous enregistré");
      });
  },
};

async function showCustomer(id) {
  const [c, vehicles, history] = await Promise.all([
    api(`/customers/${id}`), api(`/customers/${id}/vehicles`), api(`/customers/${id}/interactions`)]);
  openForm(`${c.firstName} ${c.lastName}`, `<div>${esc(c.email)}<br>${esc(c.phone)} · ${esc(c.city)}</div>
    <div><strong>Véhicules</strong><br>${vehicles.map((v) => `${esc(v.model)}, acheté le ${new Date(v.purchasedOn).toLocaleDateString("fr-FR")}`).join("<br>") || '<span class="muted">Aucun</span>'}</div>
    <div><strong>Historique</strong>${table(["Date", "Type", "Résumé"], history.map((h) => `<tr><td>${date(h.occurredAt)}</td>
      <td>${INTERACTION[h.type]}</td><td>${esc(h.summary)}</td></tr>`), "Aucune interaction.")}</div>
    <label>Ajouter<select name="type">${options({ CALL: "Appel", VISIT: "Visite", EMAIL: "E-mail", NOTE: "Note" })}</select></label>
    <label>Résumé<input name="summary" required maxlength="500"></label>`,
    (f) => api(`/customers/${id}/interactions`, "POST", f));
}

async function leadAction(id, action) {
  if (action === "QUOTE") {
    openForm("Devis", `<label>Remise en % (20 au maximum)<input name="discount" type="number" min="0" max="20" step="0.5" value="0" required></label>`,
      (f) => api(`/leads/${id}/quotes`, "POST", { discount: Number(f.discount) }));
  } else {
    await api(`/leads/${id}/status`, "PATCH", { status: action });
    await render();
  }
}

let search = "";
let fromDay = ""; // vide : à partir d'aujourd'hui
view.addEventListener("change", (e) => {
  if (e.target.id !== "from-day") return;
  fromDay = e.target.value;
  render();
});
let searchTimer;
view.addEventListener("input", (e) => {
  if (e.target.id !== "search") return;
  search = e.target.value;
  clearTimeout(searchTimer);
  searchTimer = setTimeout(async () => {
    await render();
    const input = document.getElementById("search");
    input?.focus();
    input?.setSelectionRange(search.length, search.length);
  }, 300);
});

view.addEventListener("click", async (e) => {
  const button = e.target.closest("button");
  if (!button) return;
  const d = button.dataset;
  button.disabled = true;
  try {
    if (d.new) await forms[d.new]();
    else if (d.customer) await showCustomer(d.customer);
    else if (d.lead) await leadAction(d.lead, d.action);
    else if (d.appointment) { await api(`/appointments/${d.appointment}/status`, "PATCH", { status: d.status }); await render(); }
  } catch (error) { toast(error.message); } finally { button.disabled = false; }
});

let renderId = 0;
async function render() {
  const current = ++renderId;
  const name = location.hash.slice(1) in pages ? location.hash.slice(1) : "dashboard";
  document.querySelectorAll("nav a").forEach((a) => a.classList.toggle("active", a.hash === `#${name}`));
  let html;
  try { html = await pages[name](); } catch (error) { html = `<div class="card">${esc(error.message)} <button id="retry">Réessayer</button></div>`; }
  if (current !== renderId) return; // l'utilisateur a déjà changé de page
  view.innerHTML = html;
  document.getElementById("retry")?.addEventListener("click", render);
}
addEventListener("hashchange", render);
render();
// Les pages alimentées par des évènements se rafraîchissent seules.
setInterval(() => {
  if (!dialog.open && !document.hidden && ["", "#dashboard", "#notifications"].includes(location.hash)) render();
}, 5000);
