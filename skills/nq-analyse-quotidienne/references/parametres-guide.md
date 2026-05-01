# NQ Analyse — Guide des paramètres CLI

Référence rapide des arguments `generate_pdf.py`.
Voir `SKILL.md` pour la documentation complète.

## Arguments obligatoires
- `--date` : ex. "21 Avril 2026"
- `--date_file` : ex. "21avr2026"
- `--heure` : ex. "15h02"
- `--day_high` / `--day_low` / `--day_open` / `--price_now`
- `--direction` : "HAUSSIÈRE" ou "BAISSIÈRE"
- `--fibo` : "38.2:26854,50.0:26839,61.8:26825,78.6:26805"
- `--bandeau` : texte contextuel (vert si HAUSSIÈRE, rouge si BAISSIÈRE)
- `--synthese` : texte du bandeau bas de dernière page
- `--fg_score` / `--fg_zone` / `--fg_history`

## Séparateurs
- `§` : sépare les lignes dans `--news`, `--earnings`, `--ctx_sources`
- `|` : sépare les champs dans chaque ligne
- `\n` : saut de ligne dans les textes longs (h4_struct, m5_biais, etc.)
