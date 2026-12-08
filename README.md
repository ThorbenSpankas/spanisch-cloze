# Spanisch Cloze · FSRS

Minimalistischer Spanisch-Lückentext-Trainer (A2–C1) mit Anki-FSRS Spaced Repetition, Omarchy Light/Dark Themes, iPhone-16-PWA über GitHub Pages und privatem Cloud-Sync.

## Architektur (Öffentlich vs. Privat)
- **Dieses öffentliche GitHub-Repo (`main`):** Enthält ausschließlich die Web-App (`docs/`) sowie Thorbens eigene kuratierte und Unterrichts-Karten ([`docs/cards.json`](docs/cards.json), [`custom_cards.json`](custom_cards.json)).
- **Privates Secret GitHub Gist:** Speichert sowohl das private Kurs-Deck (`spanisch_private_deck.json`) als auch den automatischen Laptop ↔ iPhone FSRS-Lernfortschritt (`spanisch_fsrs_sync.json`). Beide liegen **nicht** im öffentlichen Repo.

## iPhone 16 Web-App
- Live-URL: `https://thorbenspankas.github.io/spanisch-cloze/`
- In Safari öffnen → **Teilen → Zum Home-Bildschirm** (Offline-Cache inkl. privatem Deck).
- Einmalig über **⚙** mit deiner `Gist-ID` + GitHub Token (nur `gist`-Recht) verbinden — danach syncen Karten und FSRS-Reviews automatisch.

## Neue Vokabeln & Unterrichts-Notizen ergänzen (für Dot / ChatGPT / Agents)
Siehe auch [`AGENTS.md`](AGENTS.md). Neue Karten aus Unterrichtsfotos gehören ausschließlich in [`custom_cards.json`](custom_cards.json):

```json
{
  "id": "unterricht_2026_12_07_01",
  "category": "Unterricht",
  "cefr": "B2",
  "target": "aprovechar",
  "hint": "nutzen / ausnutzen",
  "sentence": "Vamos a ____ el buen tiempo para dar un paseo.",
  "translation": "Wir nutzen das schöne Wetter für einen Spaziergang."
}
```

### So läuft der automatische Sync danach
1. Du pusht die ergänzte `custom_cards.json` auf `main`.
2. Die GitHub Action [`.github/workflows/build-cards.yml`](.github/workflows/build-cards.yml) übernimmt neue Einträge automatisch nach `docs/cards.json` für das iPhone.
3. Der Laptop zieht `custom_cards.json` beim nächsten Sync automatisch direkt in seine lokale SQLite-Datenbank (`sync_gist.py`), und dein FSRS-Stand bleibt über das private Gist auf beiden Geräten synchron.

## Adaptives Lernen (Stand: PWA `docs/`)
- **Tageslimit:** 30 neue Karten pro Tag (Wiederholungen unbegrenzt). Danach "Tagesziel erreicht"; per Button `Trotzdem +10 neue` freischaltbar.
- **Bereichs-Gesundheit** (`docs/adapt.js`): pro Skill-Knoten Trefferquote der letzten 20 *Wiederholungen* (Erstkontakt zählt nicht). `< 75 %` (ab 6 Wdh.) = schwach, `≥ 92 %` (ab 10 Wdh.) = stark. Anzeige unter ⚙.
- **Automatische Anpassung:** schwach → Intervalle ×0,7, keine neuen Karten aus dem Bereich, Booster-Wiederholung von Karten mit Abrufwahrscheinlichkeit < 85 %. Stark → Intervalle ×1,15, neue Inhalte bevorzugt von dort.
- Tests: `node tests/adapt.test.mjs`

### Unabhängige Lernpfade (`docs/nodes.js` = `nodes.py`)
- **Keine Voraussetzungen zwischen Knoten.** Jeder Knoten wird einzeln bewertet; nur die Zahl gleichzeitig *offener* Knoten pro Spur ist begrenzt (Grammatik 4, Wortschatz 3, Chunks 2, Themen 2, Notizen 1, Unterricht 1, je Archiv-Quelle 1).
- **Inhaltliche Gruppen** (`tools/make_groups.py` → `docs/groups.json`/`groups.js`): Wortschatz in 8 Gruppen (Verben, Körper, Menschen, Adjektive, Partikeln/Zahlen, Natur/Orte, Alltag/Dinge, Abstrakta), Chunks in 5 Gruppen (Diskursmarker, Zeit, feste Verben, Präpositionen, Dialog). Große Gruppen werden in Bänder ≤ 20 Karten geteilt.
- **Notizen** in Bändern à 3 Unterrichtsstunden, **Archiv** (Michel Thomas Vokabeln/Sätze/Texte, Read2Speak, Mix) je Quelle eigene Spur mit Bändern à 40 Karten. Themen: Alltag, Madrid, Business, Quant, Tech.
- Hinweis: Bandgrenzen hängen von der Kartenliste ab; kommen neue Karten in eine Gruppe, können einzelne Karten den Band wechseln (FSRS-Stand bleibt).
- **Laptop-App (`app.py`) und PWA (`docs/`) nutzen dieselbe Logik** (Tageslimit 30, Bereichs-Gesundheit, Booster, Intervall-Multiplikator); `tests/test_parity.py` prüft, dass beide jeder Karte denselben Knoten geben.
- Tests: `node tests/nodes.test.mjs && node tests/adapt.test.mjs && .venv/bin/python tests/test_parity.py && .venv/bin/python tests/test_api_smoke.py`

### Übersetzungsaufgaben (`docs/translate.js` = `translate.py`)
- Bereits bekannte Satzkarten (≥ 2 Wiederholungen als Lückentext) werden mit 30 % Wahrscheinlichkeit als **„Übersetze ins Spanische“** gefragt: deutscher Satz → ganzer spanischer Satz. Wortkarten („Spanisch für …“), abgeschnittene oder `;`-Glossar-Karten sind ausgenommen (≈ 40 % der Karten kommen in Frage).
- Bewertung tolerant: Groß-/Kleinschreibung & Satzzeichen egal; nur Akzentfehler oder ≥ 92 % Ähnlichkeit (Tippfehler) = Hard; sonst falsch. Eine **falsche Antwort wird erst beim Weiter gebucht** – mit **„War auch richtig ✓“** zählt die eigene Variante als richtig (Good).
- Hinweis-Taste zeigt das Schlüsselwort (zählt als Hinweis → Hard). Bereichs-Gesundheit und FSRS laufen unverändert über dieselbe Karte.
- Tests: `node tests/translate.test.mjs && .venv/bin/python tests/test_parity_translate.py`
