// Logique pure de l'agenda : sans DOM, testée par node --test (tests/js/).

export const TZ = "Europe/Paris";

export const FAMILLES = [
  { id: "jazz",   nom: "Jazz",            styles: ["jazz", "manouche"] },
  { id: "groove", nom: "Groove et funk",  styles: ["groove", "funk", "soul", "hip-hop", "électro"] },
  { id: "latin",  nom: "Latin et Brésil", styles: ["latin", "brésil"] },
  { id: "trad",   nom: "Trad et occitan", styles: ["trad", "occitan", "irlandais", "bluegrass"] },
  { id: "rock",   nom: "Rock et blues",   styles: ["rock", "blues"] },
  { id: "tous",   nom: "Tous styles",     styles: ["tous", "pluridisciplinaire"] },
];

const TROIS_HEURES = 3 * 3600e3;

export const famille = (style) => (FAMILLES.find((f) => f.styles.includes(style)) || FAMILLES[5]).id;

export const normaliser = (s) =>
  (s || "").toLowerCase().replace(/[\u2019\u02bc]/g, "'").replace(/œ/g, "oe").replace(/æ/g, "ae")
    .normalize("NFD").replace(/[̀-ͯ]/g, "");

const fmtJour = new Intl.DateTimeFormat("fr-FR", { timeZone: TZ, year: "numeric", month: "2-digit", day: "2-digit" });

export function cleJour(d) {
  const p = Object.fromEntries(fmtJour.formatToParts(new Date(d)).map((x) => [x.type, x.value]));
  return `${p.year}-${p.month}-${p.day}`;
}

// Jour « de soirée » : jusqu'à 3 h du matin, on est encore dans la soirée de la veille.
export const jourDeSoiree = (maintenant = new Date()) => cleJour(new Date(maintenant.getTime() - TROIS_HEURES));

export function filtrer(evs, { styles, confirmees, recherche }, maintenant = new Date()) {
  const limite = maintenant.getTime() - TROIS_HEURES;
  const mots = normaliser(recherche).split(/\s+/).filter(Boolean);
  return evs.filter((e) => {
    if (new Date(e.debut).getTime() < limite) return false;
    if (confirmees && !e.confirme) return false;
    if (styles.size && !e.styles.some((s) => styles.has(famille(s)))) return false;
    if (!mots.length) return true;
    const texte = normaliser([e.titre, e.lieu, ...e.styles].join(" "));
    return mots.every((m) => texte.includes(m));
  });
}

const parDebut = (a, b) => new Date(a.debut) - new Date(b.debut);

export function parJour(evs) {
  const m = new Map();
  for (const e of [...evs].sort(parDebut)) {
    const k = cleJour(e.debut);
    if (!m.has(k)) m.set(k, []);
    m.get(k).push(e);
  }
  return m;
}

export function jours(debut, n) {
  // Midi à Paris évite tout décalage au changement d'heure.
  const [a, mo, j] = cleJour(debut).split("-").map(Number);
  return Array.from({ length: n }, (_, i) => {
    const date = new Date(Date.UTC(a, mo - 1, j + i, 11));
    return { cle: cleJour(date), date };
  });
}

export function points(evsDuJour) {
  const familles = [...new Set(evsDuJour.map((e) => famille(e.styles[0])))];
  return { familles: familles.slice(0, 3), plus: evsDuJour.length > 3 };
}

export function prochainJourAvec(cle, parJourMap) {
  return [...parJourMap.keys()].sort().find((k) => k > cle) ?? null;
}

export function ensuite(evs, cle, n = 10) {
  return [...evs].sort(parDebut).filter((e) => cleJour(e.debut) > cle).slice(0, n);
}
