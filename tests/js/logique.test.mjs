import { test } from "node:test";
import assert from "node:assert/strict";
import {
  famille, normaliser, cleJour, filtrer, parJour, jours, points, prochainJourAvec, ensuite,
} from "../../site/logique.mjs";

const ev = (debut, extra = {}) => ({
  id: debut + (extra.lieu || ""), titre: "Jam", debut, lieu: "Le Taquin",
  styles: ["tous"], confirme: true, ...extra,
});
const AUCUN = { styles: new Set(), confirmees: false, recherche: "" };
const MAINTENANT = new Date("2026-12-04T17:00:00+01:00");

test("normaliser retire accents, majuscules et ligatures", () => {
  assert.equal(normaliser("Ô Bohem Scène"), "o bohem scene");
  assert.equal(normaliser("Bœuf"), "boeuf");
});

test("famille range un style dans sa famille, tous par défaut", () => {
  assert.equal(famille("manouche"), "jazz");
  assert.equal(famille("funk"), "groove");
  assert.equal(famille("inconnu"), "tous");
});

test("cleJour suit l'heure de Paris, une jam à 23 h 30 reste sur son jour", () => {
  assert.equal(cleJour("2026-12-04T23:30:00+01:00"), "2026-12-04");
  assert.equal(cleJour("2026-12-05T00:30:00+01:00"), "2026-12-05");
  assert.equal(cleJour("2026-12-04T23:30:00Z"), "2026-12-05");
});

test("filtrer : la recherche ignore accents et majuscules, tous les mots requis", () => {
  const evs = [ev("2026-12-06T20:00:00+01:00", { lieu: "Ô Bohem", titre: "Scène ouverte" }),
               ev("2026-12-06T20:00:00+01:00", { lieu: "Pirouette" })];
  assert.deepEqual(filtrer(evs, { ...AUCUN, recherche: "o bohem" }, MAINTENANT).map((e) => e.lieu), ["Ô Bohem"]);
  assert.deepEqual(filtrer(evs, { ...AUCUN, recherche: "SCENE bohem" }, MAINTENANT).map((e) => e.lieu), ["Ô Bohem"]);
  assert.equal(filtrer(evs, { ...AUCUN, recherche: "tous" }, MAINTENANT).length, 2);
});

test("filtrer : confirmées seulement retire les dates à confirmer", () => {
  const evs = [ev("2026-12-06T20:00:00+01:00", { confirme: false }), ev("2026-12-09T21:00:00+01:00")];
  assert.equal(filtrer(evs, { ...AUCUN, confirmees: true }, MAINTENANT).length, 1);
});

test("filtrer : une famille garde tous ses styles", () => {
  const evs = [ev("2026-12-06T20:00:00+01:00", { styles: ["manouche"] }), ev("2026-12-09T21:00:00+01:00", { styles: ["funk"] })];
  assert.deepEqual(filtrer(evs, { ...AUCUN, styles: new Set(["jazz"]) }, MAINTENANT).map((e) => e.styles[0]), ["manouche"]);
});

test("filtrer : masque une soirée commencée depuis plus de 3 h, garde celle de moins de 3 h", () => {
  const evs = [ev("2026-12-04T13:00:00+01:00"), ev("2026-12-04T15:00:00+01:00")];
  assert.deepEqual(filtrer(evs, AUCUN, MAINTENANT).map((e) => e.debut), ["2026-12-04T15:00:00+01:00"]);
});

test("filtrer : des filtres impossibles donnent une liste vide", () => {
  const evs = [ev("2026-12-06T20:00:00+01:00")];
  assert.deepEqual(filtrer(evs, { ...AUCUN, recherche: "zzz" }, MAINTENANT), []);
});

test("parJour regroupe par jour de Paris et trie par heure", () => {
  const m = parJour([ev("2026-12-06T21:00:00+01:00"), ev("2026-12-06T20:00:00+01:00"), ev("2026-12-09T21:00:00+01:00")]);
  assert.deepEqual([...m.keys()], ["2026-12-06", "2026-12-09"]);
  assert.deepEqual(m.get("2026-12-06").map((e) => e.debut.slice(11, 16)), ["20:00", "21:00"]);
});

test("jours donne n jours consécutifs, passage d'année compris", () => {
  const j = jours(new Date("2026-12-30T12:00:00+01:00"), 4);
  assert.deepEqual(j.map((x) => x.cle), ["2026-12-30", "2026-12-31", "2027-01-01", "2027-01-02"]);
});

test("points : au plus 3 familles distinctes, et un signe plus au-delà", () => {
  const styles = ["jazz", "funk", "latin", "occitan", "blues"];
  const p = points(styles.map((s, i) => ev(`2026-12-06T2${i}:00:00+01:00`, { styles: [s] })));
  assert.equal(p.familles.length, 3);
  assert.equal(p.plus, true);
  assert.deepEqual(points([ev("2026-12-06T20:00:00+01:00"), ev("2026-12-06T21:00:00+01:00")]),
                   { familles: ["tous"], plus: false });
});

test("prochainJourAvec saute les jours vides, null en fin de liste", () => {
  const m = parJour([ev("2026-12-04T18:30:00+01:00"), ev("2026-12-06T20:00:00+01:00")]);
  assert.equal(prochainJourAvec("2026-12-05", m), "2026-12-06");
  assert.equal(prochainJourAvec("2026-12-04", m), "2026-12-06");
  assert.equal(prochainJourAvec("2026-12-06", m), null);
});

test("ensuite donne les n premières soirées strictement après le jour", () => {
  const evs = [ev("2026-12-04T18:30:00+01:00"), ev("2026-12-06T20:00:00+01:00"),
               ev("2026-12-09T20:30:00+01:00"), ev("2026-12-09T21:00:00+01:00")];
  const r = ensuite(evs, "2026-12-04", 2);
  assert.deepEqual(r.map((e) => e.debut.slice(0, 10)), ["2026-12-06", "2026-12-09"]);
});

test("jourDeSoiree : avant 3 h du matin, la soirée de la veille est encore la soirée en cours", async () => {
  const { jourDeSoiree } = await import("../../site/logique.mjs");
  assert.equal(jourDeSoiree(new Date("2027-01-01T01:30:00+01:00")), "2026-12-31");
  assert.equal(jourDeSoiree(new Date("2027-01-01T03:00:00+01:00")), "2027-01-01");
  assert.equal(jourDeSoiree(new Date("2026-12-04T18:00:00+01:00")), "2026-12-04");
});

test("normaliser rend l'apostrophe typographique identique à l'apostrophe droite", () => {
  assert.equal(normaliser("qu’il"), normaliser("qu'il"));
});

test("le bluegrass est rangé avec le trad", () => {
  assert.equal(famille("bluegrass"), "trad");
});
