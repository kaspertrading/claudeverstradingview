---
description: Génère le PDF d'analyse NQ NY AM du jour en mode AUTO (charts + recherches web + PDF enrichi)
---

Exécute l'analyse NQ NY AM du jour en mode AUTO complet. Référence : `skills/nq-analyse-quotidienne/SKILL.md`.

## Pipeline

### 1. Vérification MCP TradingView
- `tv_health_check` — confirme CDP connecté + ticker `BLACKBULL:USTEC.F` actif
- Si ticker différent : `chart_set_symbol` avec `symbol="BLACKBULL:USTEC.F"`

### 2. Capture des données (rester en M5 d'abord !)
- `chart_set_timeframe` à `5`
- `data_get_pine_tables` avec `study_filter="JCO"` → direction Pre-NY (UP/DOWN), amplitude, mode (Fige/Dynamique), trends multi-TF (15m/1H/4H/D)
- `data_get_pine_labels` avec `study_filter="JCO NY Amplitude Levels"` → Day H/L, 50%, Midnight NY (et Fibo si exposés)
- `quote_get` → prix actuel
- Si l'indicateur n'expose pas 38.2/61.8/78.6 (mode Fige) : calculer depuis Day H/L et direction
  - HAUSSIÈRE : `day_high - amp * pct/100`
  - BAISSIÈRE : `day_low + amp * pct/100`

### 3. Génération des 3 charts dans le dossier de la skill
Pour chaque timeframe : `chart_set_timeframe`, puis fetch via CLI Node + `_run_chart.py`.

```bash
cd /c/Users/jcornier/claudeverstradingview

# M5 (avec hide_extensions=1)
node src/cli/index.js ohlcv -n 300 > nq_m5_bars.json
node src/cli/index.js data labels -f "JCO NY Amplitude Levels" > nq_m5_fibo_levels.json
python scripts/_run_chart.py nq_m5_bars.json nq_m5_fibo_levels.json \
  "C:/Users/jcornier/claudeverstradingview/skills/nq-analyse-quotidienne/outputs/chart_m5.png" 2 M5 "" 1

# H4 (avec HTF Swing Zones)
node src/cli/index.js ohlcv -n 300 > nq_h4_bars.json
node src/cli/index.js data boxes -f "HTF Swing Zones" > nq_h4_boxes.json
python scripts/_run_chart.py nq_h4_bars.json "" \
  "C:/Users/jcornier/claudeverstradingview/skills/nq-analyse-quotidienne/outputs/chart_h4.png" 0 H4 nq_h4_boxes.json

# Daily (sans levels)
node src/cli/index.js ohlcv -n 300 > nq_daily_bars.json
python scripts/_run_chart.py nq_daily_bars.json "" \
  "C:/Users/jcornier/claudeverstradingview/skills/nq-analyse-quotidienne/outputs/chart_d1.png" 0 D

# H1 (300 bars ≈ 12 jours calendaires) — pour auto-calcul SOMME_AMP_5J bloc 2B
# Pas de chart à générer, juste le fichier JSON lu par run_pdf.py
# IMPORTANT : utiliser mcp__claudeverstradingview__chart_set_timeframe avec timeframe="60" avant
node src/cli/index.js ohlcv -n 300 > nq_h1_bars.json
```

**Note** : après la capture H1, repasser au timeframe Daily (1D) via le tool MCP pour laisser le chart dans un état propre.

### 4. Recherches web (minimum 4, idéalement 5-6)
Adapter à la date courante. Recherches obligatoires :

1. `Nasdaq NQ <DATE> earnings market today`
2. `Iran Hormuz oil price <DATE>` (si tensions en cours)
3. `CNN Fear Greed index <DATE>`
4. `<DATE> earnings calendar Mag 7 tech FOMC`

Recherches additionnelles selon contexte : FOMC, GDP/CPI/PCE, événements géopolitiques majeurs.

### 5. Édition de `run_pdf.py`
Edit ciblés sur les **variables du haut** de `skills/nq-analyse-quotidienne/scripts/run_pdf.py` :

- `DATE`, `DATE_FILE`, `HEURE` (heure Paris actuelle)
- `DIRECTION`, `DAY_HIGH/LOW/OPEN`, `PRICE_NOW`, `MIDNIGHT_NY`, `PRE_NY_AMP`, `PRE_NY_QUAL`, `PRE_NY_MODE`
- `PROBAS` (somme = 100, calibré selon contexte FOMC/earnings/divergences TF)
- `FG_SCORE`, `FG_ZONE`, `FG_HISTORY`
- `SYN_BIAIS`, `SYN_SETUP`, `SYN_CIBLES_RAW`
- `CAT_NEG`, `CAT_POS`, `CAT_BIN` (listes de tuples `(icône, texte)`)
- `BANDEAU_FALLBACK`
- `CTX_H/N/B`, `CTX_SOURCES` (min 5 + ligne "Indicateur M5")
- `H4_VOL_LABEL/INFO`, `VIX_LABEL/INFO`, `WTI_LABEL/INFO`
- `NEWS` (min 8), `EARNINGS` (min 8), `EARNINGS_TITRE`
- `H4_STRUCT/POS/RES/SUP/HAUS/RANGE/BAIS`
- `D1_STRUCT/MACRO/HAUS/RANGE/BAIS`
- `M5_STRUCT/BIAIS`
- `SYN_HAUS/RANGE/BAIS_TRIG/CIBLE`
- `SYNTHESE` (8-12 lignes)

Respecter les exigences de richesse définies dans SKILL.md (Étape 3).

### 6. Lancement
```bash
python skills/nq-analyse-quotidienne/scripts/run_pdf.py
```

Le wrapper :
- valide PROBAS=100, NEWS≥8, EARNINGS≥8, CTX_SOURCES≥5, présence "Indicateur M5"
- calcule auto les Fibo selon DIRECTION
- convertit listes Python → format `§`-séparé
- appelle `generate_pdf.py` via subprocess (pas de quoting bash)

### 7. Confirmation
- Vérifie taille PDF (~400 KB attendu) dans `skills/nq-analyse-quotidienne/outputs/NQ_Analyse_NY_AM_<date_file>.pdf`
- Donne un résumé synthétique : direction, niveaux clés, setup primaire, probas, catalyseurs binaires du jour, sources

## Notes

- Date courante : utilise `Today's date` du contexte
- Heure : prends l'heure Paris du moment où tu lances (~heure d'invocation)
- Les ETAPE 0 (mode AUTO/MANUEL) du SKILL.md est court-circuitée : ce slash command présuppose mode AUTO
- Si `tv_health_check` échoue : signaler et proposer mode MANUEL (uploads de captures)
