---
description: Génère uniquement les 3 charts NQ (M5/H4/Daily) dans le dossier de la skill — sans PDF ni recherches web
---

Génère les 3 charts NQ (M5, H4, Daily) dans `skills/nq-analyse-quotidienne/outputs/`. Pas de PDF, pas de recherches web — juste les charts à jour.

Cas d'usage typiques :
- Rafraîchir les charts en cours de session sans regénérer tout le PDF
- Préparer les 3 charts avant de lancer `/analyse-nq` (gain de temps si la capture data est lente)
- Vérifier visuellement l'état du marché à un instant T

## Pipeline

### 1. Vérification MCP TradingView
- `tv_health_check` — confirme CDP connecté + ticker `BLACKBULL:USTEC.F` actif
- Si ticker différent : `chart_set_symbol` avec `symbol="BLACKBULL:USTEC.F"`

### 2. Génération séquentielle des 3 charts

```bash
cd /c/Users/jcornier/claudeverstradingview
```

**M5** (avec niveaux Fibo + Midnight NY, extensions 127/162/200% masquées) :
```bash
# Outils MCP : chart_set_timeframe avec timeframe="5"
node src/cli/index.js ohlcv -n 300 > nq_m5_bars.json
node src/cli/index.js data labels -f "JCO NY Amplitude Levels" > nq_m5_fibo_levels.json
python scripts/_run_chart.py nq_m5_bars.json nq_m5_fibo_levels.json \
  "C:/Users/jcornier/claudeverstradingview/skills/nq-analyse-quotidienne/outputs/chart_m5.png" 2 M5 "" 1
```

**H4** (avec zones HTF Swing) :
```bash
# Outils MCP : chart_set_timeframe avec timeframe="240"
node src/cli/index.js ohlcv -n 300 > nq_h4_bars.json
node src/cli/index.js data boxes -f "HTF Swing Zones" > nq_h4_boxes.json
python scripts/_run_chart.py nq_h4_bars.json "" \
  "C:/Users/jcornier/claudeverstradingview/skills/nq-analyse-quotidienne/outputs/chart_h4.png" 0 H4 nq_h4_boxes.json
```

**Daily** (sans levels) :
```bash
# Outils MCP : chart_set_timeframe avec timeframe="1D"
node src/cli/index.js ohlcv -n 300 > nq_daily_bars.json
python scripts/_run_chart.py nq_daily_bars.json "" \
  "C:/Users/jcornier/claudeverstradingview/skills/nq-analyse-quotidienne/outputs/chart_d1.png" 0 D
```

### 3. Confirmation
- Lister `chart_m5.png`, `chart_h4.png`, `chart_d1.png` avec leurs tailles
- Donner un mini-récap : symbole confirmé, dernière timeframe active, prix actuel approximatif

## Notes

- Les 3 charts atterrissent toujours sous les noms `chart_m5.png` / `chart_h4.png` / `chart_d1.png` (overwrite à chaque run, prêts à être consommés par `run_pdf.py`)
- Les fichiers JSON intermédiaires (`nq_*_bars.json`, etc.) restent à la racine du projet — utiles pour debugging ou réutilisation, peuvent être nettoyés sans impact
- Si l'utilisateur veut un output dans un autre dossier (ex: Downloads), demander confirmation et adapter les chemins
- Pas de capture des labels/dashboard JCO en plus — l'utilisateur peut le faire à la main avec `data_get_pine_*` s'il veut juste lire les niveaux sans regénérer le PDF
