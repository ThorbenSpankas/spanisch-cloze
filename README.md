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

### Unabhängige Lernpfade (`docs/nodes.js`)
- 35 Knoten statt 21, jeder wird einzeln bewertet. **Grammatik (12), Wortschatz-Bänder, Chunks und Themenbereiche haben keine Voraussetzungen** mehr (Subjuntivo ohne Perfekt-Pflicht usw.).
- Wortschatz: Top-1000 pro Niveau (A1/A2/B1) in 13–15er-Bänder nach Frequenz-/ID-Reihenfolge geteilt. Themen: Alltag, Madrid & Smalltalk, Business, Quant, Tech.
- Gleichzeitig offen (neue Karten fließen nur dorthin): Grammatik 5, Wortschatz 3, Chunks 2, Themen 2, Notizen/Archiv 1. Reihenfolge bleibt: bereits begonnene Knoten zuerst, dann nach Position.
- Notizen-Kette und das große Archiv (MT/Read2Speak) bleiben sequenziell.
- Tests: `node tests/nodes.test.mjs`
