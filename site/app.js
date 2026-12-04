// Interface E « la semaine en un coup d'œil » : DOM seulement, la logique est dans logique.mjs.
import {
  TZ, FAMILLES, famille, cleJour, jourDeSoiree, filtrer, parJour, jours, points, prochainJourAvec, ensuite,
} from "./logique.mjs";

const JOURS = 60;
const PAS_ENSUITE = 10;
const NOMS_STYLES = { "brésil": "Brésil", tous: "tous styles" };

function famillesMemorisees() {
  try {
    const v = JSON.parse(localStorage.getItem("familles") || "[]");
    return new Set(Array.isArray(v) ? v : []);
  } catch {
    return new Set();   // une valeur abîmée ne doit pas casser l'app
  }
}

const etat = {
  evenements: [],
  familles: famillesMemorisees(),
  confirmees: localStorage.getItem("confirmees") === "1",
  recherche: "",
  aujourdhui: jourDeSoiree(),   // avant 3 h du matin, la soirée de la veille est encore en cours
  selection: jourDeSoiree(),
  ensuiteN: PAS_ENSUITE,
};

const $ = (s) => document.querySelector(s);
const mouvementReduit = () => matchMedia("(prefers-reduced-motion: reduce)").matches;

/* ---------- Dates ---------- */
const fmt = (o) => new Intl.DateTimeFormat("fr-FR", { timeZone: TZ, ...o });
const fmtHeure = fmt({ hour: "2-digit", minute: "2-digit" });
const fmtLong = fmt({ weekday: "long", day: "numeric", month: "long" });
const fmtSemaine = fmt({ weekday: "short" });
const fmtNum = fmt({ day: "numeric" });
const fmtCourt = fmt({ weekday: "short", day: "numeric", month: "short" });

const dateDe = (cle) => new Date(`${cle}T12:00:00Z`);
const majuscule = (t) => t.charAt(0).toUpperCase() + t.slice(1);
const heure = (iso) => fmtHeure.format(new Date(iso)).replace(":", "h").replace(/h00$/, "h");

function titreJour(cle) {
  const auj = etat.aujourdhui;
  const demain = jours(dateDe(auj), 2)[1].cle;
  const long = fmtLong.format(dateDe(cle));
  if (cle === auj) return `Ce soir, ${long}`;
  if (cle === demain) return `Demain, ${long}`;
  return majuscule(long);
}

/* ---------- Liens ---------- */
function lienCarte(e) {
  const q = encodeURIComponent([e.lieu, e.adresse].filter(Boolean).join(", "));
  return /iPhone|iPad|Macintosh/.test(navigator.userAgent)
    ? `https://maps.apple.com/?q=${q}`
    : `https://www.google.com/maps/search/?api=1&query=${q}`;
}

function lienWebcal() {
  const url = new URL("jam-sessions.ics", location.href);
  return url.protocol === "file:" ? url.href : `webcal://${url.host}${url.pathname}`;
}

/* ---------- Petites briques ---------- */
function point(fam) {
  const s = document.createElement("span");
  s.className = "pt";
  s.dataset.famille = fam;
  s.setAttribute("aria-hidden", "true");
  return s;
}

function etiquette(style) {
  const s = document.createElement("span");
  s.className = "etiquette";
  s.append(point(famille(style)), NOMS_STYLES[style] || style);
  return s;
}

const visibles = () => filtrer(etat.evenements, {
  styles: etat.familles, confirmees: etat.confirmees, recherche: etat.recherche,
}, new Date());

const filtresActifs = () => etat.familles.size > 0 || etat.confirmees || etat.recherche.trim() !== "";

/* ---------- Bande de jours ---------- */
function construireSemaine() {
  const zone = $("#semaine");
  zone.replaceChildren(...jours(dateDe(etat.aujourdhui), JOURS).map(({ cle, date }) => {
    const b = document.createElement("button");
    b.type = "button";
    b.className = "jour";
    b.dataset.cle = cle;
    const sem = document.createElement("span");
    sem.textContent = fmtSemaine.format(date).replace(".", "");
    const num = document.createElement("span");
    num.className = "jour__num";
    num.textContent = fmtNum.format(date);
    const pts = document.createElement("span");
    pts.className = "jour__pts";
    b.append(sem, num, pts);
    b.addEventListener("click", () => choisirJour(cle));
    return b;
  }));
}

function plusSigne() {
  const s = document.createElement("span");
  s.className = "jour__plus";
  s.setAttribute("aria-hidden", "true");
  s.textContent = "+";
  return s;
}

function dessinerSemaine(m) {
  for (const b of document.querySelectorAll(".jour")) {
    const evs = m.get(b.dataset.cle) || [];
    const { familles, plus } = points(evs);
    b.querySelector(".jour__pts").replaceChildren(...familles.map(point), ...(plus ? [plusSigne()] : []));
    b.classList.toggle("jour--vide", evs.length === 0);
    b.setAttribute("aria-pressed", b.dataset.cle === etat.selection);
    const n = evs.length;
    b.setAttribute("aria-label",
      `${fmtLong.format(dateDe(b.dataset.cle))}, ${n ? `${n} jam${n > 1 ? "s" : ""}` : "aucune jam"}`);
  }
}

function montrerJourDansBande() {
  const b = document.querySelector(`.jour[data-cle="${etat.selection}"]`);
  const zone = $("#semaine");
  if (!b) return;
  const g = b.offsetLeft - zone.offsetLeft;
  if (g < zone.scrollLeft || g + b.offsetWidth > zone.scrollLeft + zone.clientWidth) {
    zone.scrollTo({ left: g, behavior: mouvementReduit() ? "auto" : "smooth" });
  }
}

function defiler(sens) {
  const zone = $("#semaine");
  const nb = Number(getComputedStyle(zone).getPropertyValue("--visibles")) || 7;
  zone.scrollBy({ left: sens * zone.clientWidth * (7 / nb), behavior: mouvementReduit() ? "auto" : "smooth" });
}

function majFleches() {
  const z = $("#semaine");
  $("#prec").disabled = z.scrollLeft <= 1;
  $("#suiv").disabled = z.scrollLeft + z.clientWidth >= z.scrollWidth - 1;
}

/* ---------- Jour choisi ---------- */
function carte(e) {
  const n = $("#tpl-carte").content.firstElementChild.cloneNode(true);
  n.dataset.id = e.id;
  n.classList.toggle("carte--aconfirmer", !e.confirme);
  const t = n.querySelector(".carte__heure time");
  t.dateTime = e.debut;
  t.textContent = heure(e.debut);
  n.querySelector(".carte__titre").textContent = e.titre;
  const lieu = n.querySelector(".carte__lieu a");
  lieu.href = lienCarte(e);
  lieu.textContent = e.lieu;
  lieu.setAttribute("aria-label", `${e.lieu}, ouvrir dans les plans`);
  n.querySelector(".carte__adresse").textContent = e.adresse || "";
  n.querySelector(".carte__styles").append(...e.styles.map(etiquette));
  n.querySelector(".carte__prix").textContent = e.prix || "";
  n.querySelector(".carte__plans").href = lienCarte(e);
  const src = n.querySelector(".carte__source");
  if (e.url) src.href = e.url; else src.remove();
  return n;
}

function blocVide(texte, bouton, action) {
  const d = document.createElement("div");
  d.className = "vide";
  const p = document.createElement("p");
  p.className = "vide__texte";
  p.textContent = texte;
  d.append(p);
  if (bouton) {
    const b = document.createElement("button");
    b.type = "button";
    b.className = "bouton";
    b.textContent = bouton;
    b.addEventListener("click", () => { action(); $("#jour-titre").focus({ preventScroll: true }); });
    d.append(b);
  }
  return d;
}

function dessinerJour(m, evs) {
  $("#jour-titre").textContent = titreJour(etat.selection);
  const zone = $("#jour-soirees");
  const duJour = m.get(etat.selection) || [];
  if (duJour.length) { zone.replaceChildren(...duJour.map(carte)); return; }

  if (!evs.length && filtresActifs()) {
    zone.replaceChildren(blocVide("Aucune jam ne correspond à ces filtres.", "Effacer les filtres", effacerFiltres));
    return;
  }
  const estAuj = etat.selection === etat.aujourdhui;
  const suivant = prochainJourAvec(etat.selection, m);
  zone.replaceChildren(blocVide(
    estAuj ? "Pas de jam ce soir." : "Pas de jam ce jour-là.",
    suivant && `Prochaine jam : ${fmtLong.format(dateDe(suivant))}`,
    () => choisirJour(suivant),
  ));
}

/* ---------- Ensuite ---------- */
function rang(e) {
  const li = $("#tpl-rang").content.firstElementChild.cloneNode(true);
  const b = li.querySelector(".rang");
  b.classList.toggle("rang--aconfirmer", !e.confirme);
  b.querySelector(".rang__date").textContent =
    `${majuscule(fmtCourt.format(new Date(e.debut)))} · ${heure(e.debut)}`;
  b.querySelector(".rang__titre").textContent = e.titre;
  b.querySelector(".rang__lieu").textContent = e.lieu;
  b.querySelector(".rang__style").append(point(famille(e.styles[0])), NOMS_STYLES[e.styles[0]] || e.styles[0]);
  b.addEventListener("click", () => choisirJour(cleJour(e.debut), true));
  return li;
}

function dessinerEnsuite(evs) {
  const tous = ensuite(evs, etat.selection, Infinity);
  const liste = tous.slice(0, etat.ensuiteN);
  $("#ensuite").replaceChildren(...liste.map(rang));
  $("#ensuite-titre").parentElement.hidden = tous.length === 0;
  $("#voir-plus").hidden = tous.length <= liste.length;
}

/* ---------- Lieux ---------- */
function dessinerLieux() {
  const parLieu = new Map();
  for (const e of etat.evenements) {
    if (!parLieu.has(e.lieu)) parLieu.set(e.lieu, []);
    parLieu.get(e.lieu).push(e);
  }
  const items = [...parLieu.entries()].sort((a, b) => a[0].localeCompare(b[0], "fr"));
  $("#lieux").replaceChildren(...items.map(([lieu, evsLieu]) => {
    const li = document.createElement("li");
    const b = document.createElement("button");
    b.type = "button";
    b.textContent = lieu;
    b.addEventListener("click", () => {
      // Prochaine date du lieu : parmi les visibles, sinon parmi toutes les dates à venir
      // (on n'efface alors les filtres que s'il existe vraiment une date à montrer).
      let prochain = visibles().find((e) => e.lieu === lieu);
      if (!prochain) {
        const aVenir = filtrer(etat.evenements, { styles: new Set(), confirmees: false, recherche: "" }, new Date())
          .find((e) => e.lieu === lieu);
        if (!aVenir) return;
        effacerFiltres();
        prochain = aVenir;
      }
      choisirJour(cleJour(prochain.debut), true);
    });
    const nb = document.createElement("span");
    nb.className = "lieux__nb";
    nb.textContent = evsLieu.length > 1 ? `${evsLieu.length} dates` : "1 date";
    li.append(b, nb);
    return li;
  }));
}

/* ---------- Rendu et actions ---------- */
function rendre() {
  const evs = visibles();
  const m = parJour(evs);
  dessinerSemaine(m);
  dessinerJour(m, evs);
  dessinerEnsuite(evs);
}

function choisirJour(cle, versCarte = false) {
  etat.selection = cle;
  etat.ensuiteN = PAS_ENSUITE;
  rendre();
  montrerJourDansBande();
  if (versCarte) {
    // Le bouton cliqué vient d'être reconstruit : on pose le focus sur le titre du jour.
    $("#jour-titre").focus({ preventScroll: true });
    $("#jour-titre").scrollIntoView({ block: "start", behavior: mouvementReduit() ? "auto" : "smooth" });
  }
}

// Au passage de 3 h du matin (page ouverte ou appli revenue au premier plan), la bande repart du nouveau jour.
function verifierJour() {
  const j = jourDeSoiree();
  if (j === etat.aujourdhui) return;
  const suivaitAujourdhui = etat.selection === etat.aujourdhui || etat.selection < j;
  etat.aujourdhui = j;
  if (suivaitAujourdhui) etat.selection = j;
  construireSemaine();
  rendre();
  majFleches();
}

function sauverFiltres() {
  localStorage.setItem("familles", JSON.stringify([...etat.familles]));
  localStorage.setItem("confirmees", etat.confirmees ? "1" : "0");
}

function effacerFiltres() {
  etat.familles.clear();
  etat.confirmees = false;
  etat.recherche = "";
  $("#recherche").value = "";
  $("#confirmees").checked = false;
  document.querySelectorAll(".puce").forEach((p) => p.setAttribute("aria-pressed", "false"));
  sauverFiltres();
  rendre();
}

function construireFiltres() {
  $("#filtres-styles").replaceChildren(...FAMILLES.map((f) => {
    const b = document.createElement("button");
    b.type = "button";
    b.className = "puce";
    b.append(point(f.id), f.nom);
    b.setAttribute("aria-pressed", etat.familles.has(f.id));
    b.addEventListener("click", () => {
      etat.familles.has(f.id) ? etat.familles.delete(f.id) : etat.familles.add(f.id);
      b.setAttribute("aria-pressed", etat.familles.has(f.id));
      sauverFiltres();
      rendre();
    });
    return b;
  }));
  const conf = $("#confirmees");
  conf.checked = etat.confirmees;
  conf.addEventListener("change", () => { etat.confirmees = conf.checked; sauverFiltres(); rendre(); });

  const champ = $("#recherche");
  champ.addEventListener("input", () => { etat.recherche = champ.value; etat.ensuiteN = PAS_ENSUITE; rendre(); });
  const loupe = $("#ouvrir-recherche");
  loupe.addEventListener("click", () => {
    const ouverte = $("#zone-recherche").classList.toggle("ouverte");
    loupe.setAttribute("aria-expanded", ouverte);
    if (ouverte) { champ.focus(); return; }
    // Recherche refermée : elle ne doit plus filtrer en cachette.
    if (champ.value) { champ.value = ""; etat.recherche = ""; rendre(); }
  });

  $("#prec").addEventListener("click", () => defiler(-1));
  $("#suiv").addEventListener("click", () => defiler(1));
  $("#voir-plus").addEventListener("click", () => { etat.ensuiteN += PAS_ENSUITE; rendre(); });
}

function dessinerStatut(statut, horsLigne) {
  const p = $("#maj");
  if (!statut) { p.textContent = "Date de mise à jour indisponible."; return; }
  const quand = fmt({ weekday: "long", day: "numeric", month: "long", hour: "2-digit", minute: "2-digit" })
    .format(new Date(statut.mis_a_jour)).replace(":", " h ");
  p.textContent = horsLigne
    ? `Hors ligne. Voici la dernière liste connue, mise à jour le ${quand}.`
    : `Mis à jour le ${quand}.`;
  p.classList.toggle("hors-ligne", horsLigne);
}

async function charger(fichier) {
  const r = await fetch(fichier, { cache: "no-cache" });
  if (!r.ok) throw new Error(`${fichier} : ${r.status}`);
  return r.json();
}

async function demarrer() {
  document.querySelectorAll(".abonner").forEach((a) => { a.href = lienWebcal(); });
  construireFiltres();
  construireSemaine();
  $("#semaine").addEventListener("scroll", majFleches, { passive: true });
  document.addEventListener("visibilitychange", () => { if (!document.hidden) verifierJour(); });
  setInterval(verifierJour, 60e3);
  const [evs, statut] = await Promise.allSettled([charger("events.json"), charger("status.json")]);
  if (evs.status === "rejected") {
    $("#jour-titre").textContent = "L'agenda n'a pas pu être chargé.";
    $("#jour-soirees").replaceChildren(blocVide("Vérifiez votre connexion puis rechargez la page."));
  } else {
    etat.evenements = evs.value;
    rendre();
    dessinerLieux();
  }
  majFleches();
  dessinerStatut(statut.status === "fulfilled" ? statut.value : null, !navigator.onLine);
}

demarrer();

if ("serviceWorker" in navigator && location.protocol !== "file:") {
  navigator.serviceWorker.register("sw.js");
}
