# Agent Instructions (`spanisch-cloze`)

Dieses Repository ist **öffentlich** (für GitHub Pages unter `docs/`). Wenn du (Dot, ChatGPT, Claude oder ein anderer Agent) aus Unterrichts-Fotos oder Notizen neue Spanisch-Karten hinzufügst, halte dich strikt an diese Regeln:

## 1. Was du ändern darfst (und was nicht)
- **Nur bearbeiten:** `custom_cards.json` im Repo-Root. Danach auf `main` committen und pushen.
- **NICHT manuell bearbeiten:** `docs/cards.json` — wird automatisch durch `.github/workflows/build-cards.yml` aus `custom_cards.json` aktualisiert.
- **NIEMALS ins Repo committen:**
  - Private Kurs-Decks (Michel Thomas, Read2Speak, Paul Noble usw.) — gehören ausschließlich in das private GitHub Gist.
  - GitHub Personal Access Tokens, Gist-IDs oder lokale SQLite-Dateien (`spanisch_fsrs.db`).

## 2. Pflichtformat für `custom_cards.json`
`custom_cards.json` ist ein JSON-Array von Objekten:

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

**Harte Regeln für jede neue Karte:**
1. **`id`**: Eindeutig und stabil (`unterricht_YYYY_MM_DD_NN`). Bestehende Einträge niemals löschen oder umbenennen (sonst geht die FSRS-Zuordnung verloren).
2. **`sentence`**: Muss **exakt einmal** `____` (genau 4 Unterstriche) für die gesuchte Lücke enthalten. Natürlicher, alltagstauglicher spanischer Satz.
3. **`target`**: Exakt das eine gesuchte Wort in richtiger Konjugation/Schreibweise inkl. spanischer Akzente (kurz, kein ganzer Satz, keine führenden/nachgestellten Satzzeichen).
4. **`hint`**: Kurzer deutscher Hinweis oder Infinitiv-Stichwort (ohne die Lösung wörtlich auf Spanisch zu verraten).
5. **`translation`**: Natürliche deutsche Übersetzung des ganzen Satzes.
6. **`category` / `cefr`**: Standardmäßig `"Unterricht"` und passendes Niveau (`"A2"`, `"B1"`, `"B2"`, `"C1"`).

## 3. Wie der Sync nach deinem Push funktioniert
- **iPhone-PWA:** `.github/workflows/build-cards.yml` mergt neue Einträge aus `custom_cards.json` automatisch nach `docs/cards.json`. Auf dem iPhone lädt ein Tipp auf `Sync` die neuen Karten sofort (FSRS-Stand & private Gist-Karten bleiben unberührt).
- **Laptop-App (`sync_gist.py`):** Importiert `custom_cards.json` beim nächsten Sync automatisch in die lokale SQLite-Datenbank und gleicht den FSRS-Lernstand beider Geräte über das private Gist ab.
