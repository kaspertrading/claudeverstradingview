---
name: nq-analyse-quotidienne
description: >
  Génère le rapport PDF d'analyse quotidienne NQ Nasdaq pour la session NY AM
  (15h30–17h30 Paris). Produit un PDF dark-theme multi-pages avec : niveaux Fibo
  lus sur l'indicateur Pine Script, tableaux volatilité TF/VIX/WTI, tableaux Fibo
  2A/2B, contexte macro Iran/earnings, jauge Fear & Greed, et 3 charts intégrés
  (M5 · H4 · Daily) avec KeepTogether titre+chart.

  UTILISER CETTE SKILL dès que l'utilisateur envoie des graphiques NQ/Nasdaq
  pour une analyse du jour, mentionne "analyse du jour", "PDF NQ", "rapport NQ",
  "charts pour l'analyse", "fais l'analyse", ou demande un rapport de trading
  Nasdaq pour la session NY AM.

  Cette skill fonctionne en deux modes :
  - MODE AUTO : si le MCP TradingView est disponible (Claude Code + TV Desktop ouvert),
    proposer de lire automatiquement les niveaux Fibo et générer les charts.
  - MODE MANUEL : si l'utilisateur envoie 3 captures (M5, H4, Daily), procéder
    comme avant avec lecture visuelle.
---

# NQ Analyse Quotidienne — Skill (version locale Windows)

## Vue d'ensemble

Cette skill produit le PDF d'analyse NQ NY AM complet de Jérôme.
Elle peut fonctionner en deux modes :
- AUTO : lecture directe des niveaux Fibo via MCP TradingView, génération
  automatique des 3 charts via `chart_generator.py`
- MANUEL : lecture visuelle des niveaux sur 3 captures uploadées

Dans les deux cas, elle enrichit avec les news du jour (web search), génère une
jauge Fear & Greed, et compile le tout en un PDF dark-theme via ReportLab.

**Skill liée** : `earnings-nasdaq` (v1.2.0+) — exécutée à l'étape 2bis pour produire l'image PNG du calendrier earnings de la semaine, intégrée dans le bloc 5A du PDF. Sans cette skill (ou sans son output), le bloc 5A retombe automatiquement en mode tableau via `--earnings`.

---

## Étape 0 — Détection du mode

Au démarrage, vérifier la disponibilité du MCP TradingView :
- Tester `tv_health_check` (silencieusement)
- Si succès → proposer le mode AUTO
- Si échec → utiliser le mode MANUEL

Demander explicitement à l'utilisateur :
> "Je peux générer ton analyse NQ de deux façons :
> 1. Mode auto — je lis directement TradingView via MCP (recommandé)
> 2. Mode manuel — tu m'envoies les 3 captures M5, H4, Daily
>
> Quelle option préfères-tu ?"

---

## Étape 1 — Lecture des charts et niveaux

### Mode AUTO (MCP TradingView disponible)

```
1. Vérifier que TradingView affiche bien le bon ticker (USTEC.F ou MNQ1!)
2. Capturer données + niveaux via la CLI Node (redirige le JSON dans des fichiers,
   évite de charger ~150 KB de bougies dans le contexte) :
   - bars  : node src/cli/index.js ohlcv -n 300 > nq_<tf>_bars.json
   - labels: node src/cli/index.js data labels -f "JCO NY Amplitude Levels" > nq_m5_fibo_levels.json
   - boxes : node src/cli/index.js data boxes  -f "HTF Swing Zones"          > nq_h4_boxes.json
3. Générer les 3 charts via le wrapper scripts\_run_chart.py
   (le wrapper extrait les listes depuis les wrappers MCP {success, studies:[...]}) :
   - M5    : python scripts/_run_chart.py nq_m5_bars.json nq_m5_fibo_levels.json <out>/nq_m5.png 2 M5 "" 1
   - H4    : python scripts/_run_chart.py nq_h4_bars.json "" <out>/nq_h4.png 0 H4 nq_h4_boxes.json
   - Daily : python scripts/_run_chart.py nq_daily_bars.json "" <out>/nq_daily.png 0 D

   Signature : BARS LEVELS OUTPUT DAYS [TIMEFRAME] [BOXES] [HIDE_EXTENSIONS]
   - HIDE_EXTENSIONS = "1" masque les niveaux Fibo > 100% (127.2%, 161.8%, 200%)
     et recale automatiquement l'échelle de prix sur la zone 0-100%. Recommandé pour le M5.
4. Les charts sont sauvegardés dans le work_dir

⚠️ Ne pas appeler chart_generator.py directement avec les fichiers JSON capturés —
il attend des listes brutes en argument CLI, pas les wrappers {success, studies:[...]}.
Toujours passer par _run_chart.py qui gère la dénormalisation (clés bars/levels/labels/zones).
```

### Mode MANUEL (captures uploadées)

Vérifier que le message contient bien 3 images :
- Chart M5 avec indicateur Fibo visible
- Chart H4
- Chart Daily

Si un ou plusieurs charts manquent → demander explicitement :
> "Il me manque [le chart M5 / H4 / Daily] pour faire l'analyse. Peux-tu l'envoyer ?"

Copier les charts dans le work_dir :
```powershell
Copy-Item <fichier_m5>.png  C:\Users\jcornier\claudeverstradingview\skills\nq-analyse-quotidienne\outputs\chart_m5.png
Copy-Item <fichier_h4>.png  C:\Users\jcornier\claudeverstradingview\skills\nq-analyse-quotidienne\outputs\chart_h4.png
Copy-Item <fichier_d1>.png  C:\Users\jcornier\claudeverstradingview\skills\nq-analyse-quotidienne\outputs\chart_d1.png
```

### Lecture des niveaux Fibo

Les niveaux sont affichés par l'indicateur Pine Script "JCO NY Amplitude Levels".

Mode AUTO : valeurs récupérées directement par `data_get_pine_labels`.

Mode MANUEL : lire directement sur l'image (priorité absolue sur tout calcul).

#### Convention des labels Fibo (RÈGLE CORRIGÉE 30 avr 2026)

Le label `0%` est **toujours** placé sur l'extrémité atteinte en **DERNIER chronologiquement** par le mouvement Pre-NY (= `f_end` dans le code Pine de l'indicateur). Le label `100%` est sur l'extrémité chronologiquement **la plus ancienne** (= `f_start`).

| Élément | Description |
|---------|-------------|
| `0%` | Ligne orange **haut du jour** (HAUSSIÈRE) ou **bas du jour** (BAISSIÈRE) — extrémité chronologiquement RÉCENTE |
| `100%` | Ligne orange **bas du jour** (HAUSSIÈRE) ou **haut du jour** (BAISSIÈRE) — extrémité chronologiquement ANCIENNE |
| `38,2%` | Ligne rouge |
| `50,0%` | Ligne verte |
| `61,8%` | Ligne bleue |
| `78,6%` | Ligne violette |
| `Midnight NY` | Ligne bleue pointillée |

**Règle mnémonique** : *« le label 0% est toujours sur l'extrémité chronologiquement la plus RÉCENTE atteinte par le Pre-NY ».*

Si les niveaux ne sont pas lisibles → calculer :
- HAUSSIÈRE : `fibo_price[p] = round(day_high - amp * p/100)`
- BAISSIÈRE  : `fibo_price[p] = round(day_low  + amp * p/100)`

#### Détermination de la direction Pre-NY

La direction Pre-NY (HAUSSIÈRE / BAISSIÈRE) est déterminée par la **chronologie d'apparition** des extrêmes sur le mouvement Pre-NY (de l'open CME Globex à l'ouverture NY AM 15h30 Paris) :

- Si le **HIGH apparaît AVANT le LOW** chronologiquement → mouvement Pre-NY **DOWN = BAISSIÈRE**
- Si le **LOW apparaît AVANT le HIGH** chronologiquement → mouvement Pre-NY **UP = HAUSSIÈRE**

**Cas concrets selon direction :**

| Direction | Label `0%` (récent) | Label `100%` (ancien) |
|-----------|---------------------|------------------------|
| **HAUSSIÈRE** | HIGH (en haut) | LOW (en bas) |
| **BAISSIÈRE** | LOW (en bas) | HIGH (en haut) |

**Lecture des retracements selon la direction :**

- **HAUSSIÈRE** : retracements depuis le HAUT vers le BAS = **supports LONG** (entrées long sur pullback)
- **BAISSIÈRE** : retracements depuis le BAS vers le HAUT = **résistances SHORT** (entrées short sur rebond)

#### Sources de vérité par ordre de priorité

Pour confirmer la direction Pre-NY, utiliser ces 3 méthodes par ordre décroissant de fiabilité :

1. **Dashboard JCO** (source autoritative) — la ligne *"Direction Pre-NY UP ▲ / DOWN ▼"* du dashboard de l'indicateur donne directement la direction. C'est la source la plus fiable quand le dashboard est visible sur le chart. En mode AUTO, lire via `data_get_pine_tables` avec `study_filter="JCO NY Amplitude Levels"`.
2. **Position du label `0%` sur le chart** (règle fiable) — si `0%` est sur la ligne orange du **HAUT** → HAUSSIÈRE ; si `0%` est sur la ligne orange du **BAS** → BAISSIÈRE.
3. **Chronologie du mouvement racontée par les news** (confirmation) — ex. *"ATH atteint à 4h Paris puis pullback vers 8h"* confirme que le HIGH est apparu APRÈS le LOW → HAUSSIÈRE.

> ⚠️ **ERREUR FRÉQUENTE** — ne pas confondre la direction Pre-NY avec la position actuelle du prix par rapport à Midnight NY ou aux niveaux Fibo. Ces éléments servent au **contexte du setup** (biais session, zone d'entrée), pas à **déterminer la direction**. La direction est figée à l'ouverture NY (snapshot 15h30 Paris) et ne change plus pendant la session, indépendamment de l'évolution du prix.

#### Checklist de validation direction

Avant d'enregistrer la valeur de `--direction` dans la commande PDF, vérifier :

- [ ] Direction confirmée par **2 sources concordantes** (dashboard JCO + chronologie OU dashboard + label 0%)
- [ ] Label `0%` cohérent avec la direction choisie (HAUT pour HAUSSIÈRE, BAS pour BAISSIÈRE)
- [ ] Retracements correctement interprétés (supports LONG en HAUSSIÈRE, résistances SHORT en BAISSIÈRE)
- [ ] Position du prix actuel par rapport aux niveaux notée dans le bloc M5 du PDF (ne sert pas à choisir la direction)

### Lecture H4 et Daily
- H4 : noter ATR, supports/résistances grisés visibles, position du prix
- Daily : structure LT, supports clés, dernière bougie

### Confluences Multi-TF (indicateur JCO Swings Trend Multi TF)

Capturé via `data_get_pine_tables` avec `study_filter="JCO Swings Trend"`. Le tableau croise plusieurs indicateurs sur 4 timeframes (15m / 1H / 4H / D) plus une lecture VWAP Daily globale en dernière ligne.

**Structure du tableau :**

```
              15m       1H        4H        D
Trend       | x        | x        | x        | x         ← swing trend par TF
CHoCH       | x        | x        | x        | x         ← change of character
Liq Sweep   | x        | x        | x        | x         ← liquidité balayée
Expansion   | x.x      | x.x      | x.x      | x.x       ← amplitude points
VWAP S      | ?        | VWAP D   | Bull/Bear/?         ← dernière case = VWAP D
```

**5 indicateurs à intégrer dans les confluences :**

| Indicateur | Lecture | Apport au narratif |
|---|---|---|
| **Trend** (Bull (M)/Bull (C)/Bear (M)/Bear (C)/?) | Structure swing par TF | Tendance dominante par horizon |
| **CHoCH** (Bull/Bear/Cont) | Change of character | Détection rotation structurelle (Bull/Bear = nouveau, Cont = continuation) |
| **Liq Sweep** (Yes/No) | Balayage liquidité | Yes = potentiel point de retournement (low/high récent sweepé) |
| **Expansion** (points) | Amplitude swing en cours | Calibration volatilité vs Pre-NY amp |
| **VWAP D** (Bull/Bear/?) — *dernière case bas-droite* | Baseline structurelle Daily | Anchored VWAP haussière/baissière du jour, sert souvent de magnet/support |

**Règle d'intégration** :
- Compter les confluences haussières vs baissières sur les 5 indicateurs
- VWAP D **renforce** ou **affaiblit** le bias Pre-NY selon alignement
- Exemple : Pre-NY UP + VWAP D Bull + 1H + D Bull (M) = 4 confluences alignées → setup LONG agressif
- Exemple : Pre-NY UP + VWAP D Bear = divergence majeure → prudence sur LONG, monitorer pullback OTE

**Cas où la confluence VWAP D est critique** :
- Quand le Trend multi-TF est mixte (?, ?, Bull, Bull) → VWAP D départage
- Quand 15m/1H sont en divergence court terme avec Daily → VWAP D confirme la baseline

---

## Étape 2 — Collecte des news (web search)

### Profondeur d'analyse macro — 7 angles génériques

L'analyse NQ NY AM doit couvrir au minimum **4 angles distincts** parmi les 7 catégories suivantes (selon ce qui domine l'actualité du jour) :

| # | Catégorie | Exemples concrets (variables selon contexte) |
|---|-----------|---------------------------------------------|
| 1 | **Géopolitique majeure** | conflits, sanctions, tensions, élections, accords commerciaux, briefings militaires |
| 2 | **Énergie / matières premières** | WTI, Brent, gaz naturel, métaux, agricoles — quand l'impact marché est notable |
| 3 | **Politique monétaire** | Fed (FOMC, dissents, discours Powell), BCE, BoJ — taux, balance sheet, forward guidance |
| 4 | **Données macro US** | emploi (NFP, jobless claims), inflation (CPI, PCE), GDP, ISM, confiance conso, retail sales |
| 5 | **Earnings & corporate news** | beats/miss du jour, sociétés qui bougent les indices, guidance, M&A, IPO |
| 6 | **Capex / spending corporate** | quand cycle d'investissement majeur en cours (AI, infra, énergie, etc.) |
| 7 | **Sentiment de marché** | F&G, VIX, breadth, positionnement institutionnel, flux ETF |

⚠️ Cette liste est **agnostique au contexte du jour** — les sujets concrets changent, mais les catégories restent valables.

### Recherches web obligatoires

Effectuer **5-7 recherches web minimum** :

```
1. "Nasdaq NQ [DATE] futures premarket today"
2. "[DATE] earnings calendar this week tech"
3. "CNN Fear Greed index [DATE]"
4. "FOMC Fed rate [DATE]" (si Fed actif)
5. Recherche dédiée à l'angle géopolitique principal du jour
6. Recherche dédiée à l'énergie si impact marché (WTI, Brent variations)
7. Recherche complémentaire sur le secteur / catalyseur dominant
```

Si une recherche revient avec peu de résultats, **lancer une recherche complémentaire** avant de passer à la suivante.

### Règle de diversité dans le top 5 catalyseurs

Lors de la construction de la synthèse enrichie page 1 (`syn_cat_neg`, `syn_cat_pos`, `syn_cat_binary`), **panacher les angles** :

- ❌ **NE PAS** mettre 5 catalyseurs négatifs tous sur le même sujet (ex: 5 sur les earnings tech)
- ✅ **DOIT** couvrir au moins 3 angles différents parmi les 7 catégories ci-dessus

### Données à collecter (exhaustivité requise)

**Géopolitique / Macro** :
- Situation dominante du moment — citer **source précise + heure Paris + chiffre clé**
- Prix WTI et Brent en USD avec **variation % du jour** (toujours, même si pas dominant)
- Données macro publiées le jour (ISM, CPI, GDP, PCE, jobless, etc.)
- Décisions/discours banques centrales à venir

**Earnings de la semaine** :
- **Tous les beats/miss** publiés le jour avec chiffres (EPS, revenus, % stock, guidance)
- **Tous les earnings à venir** dans la semaine
- Inclure aussi les **hors-Mag7 qui bougent les indices** (mouvement >3%)
- Capex / guidance / M&A si annoncés

**Sentiment** :
- Score Fear & Greed actuel + zone (Extreme Fear / Fear / Neutral / Greed / Extreme Greed)
- Historique 4 points : aujourd'hui · veille · 1 semaine · 1 mois
- VIX actuel + tendance
- Components F&G si données disponibles (momentum, breadth, options, junk-bond)

**Sources** :
- Toujours noter : nom publication + heure Paris + info clé chiffrée
- Privilégier sources premium : Reuters, Bloomberg, CNBC, WSJ, FT, Yahoo Finance, MarketWatch, Benzinga, Stocktwits
- **Diversifier** : ne pas répéter 3 fois la même publication dans `ctx_sources`

---

## Étape 2bis — Génération du calendrier earnings (skill earnings-nasdaq)

**Pourquoi** : le bloc 5A du PDF NQ intègre une image PNG du calendrier earnings de la semaine. Cette image est produite par la skill **`earnings-nasdaq`** (v1.2.0+) qui fait sa propre recherche web mais réutilise les mêmes données macro que l'étape 2 (mutualisation).

**Quand** : juste après l'étape 2, avant la génération du PDF NQ.

**Comment** : invoquer la skill `earnings-nasdaq` en lui demandant le calendrier de la semaine en cours. Elle produit automatiquement deux fichiers :

- `skills/earnings-nasdaq/outputs/earnings_<semaine>.pdf` (PDF complet)
- `skills/earnings-nasdaq/outputs/earnings_<semaine>_p1.png` (image PNG page 1, 300 DPI, croppée tableau+légende)

Le path du PNG est ensuite passé à `generate_pdf.py` via `--earnings_image` (étape 4).

**Si la skill earnings-nasdaq n'est pas disponible** (ou si le PNG n'existe pas) : ne pas bloquer l'analyse. Le bloc 5A retombe automatiquement en mode tableau via `--earnings` (fallback). L'analyse NQ reste fonctionnelle sans la skill earnings.

**Contenu rédactionnel pour le bloc 5B** : pendant cette étape, en parallèle de la génération de l'image earnings, rédiger la synthèse jour-par-jour de la semaine (paramètre `--week_synthese`) en s'appuyant sur :
- Les données earnings collectées (publiés + à venir)
- Les niveaux NQ et événements de la semaine en cours
- Les catalyseurs macro déjà identifiés à l'étape 2

Format : `Lundi 27|résumé jour 1 § Mardi 28|résumé jour 2 § ...` avec sauts de ligne via `\n` si besoin.

---

## Étape 3 — Exigences de contenu — RICHESSE OBLIGATOIRE

⚠️ **Section critique** : un PDF avec contenu trop succinct est inexploitable
pour la session de trading. Respecter scrupuleusement les minima ci-dessous.

### Section 1 — Contexte (`--ctx_h`, `--ctx_n`, `--ctx_b`, `--ctx_sources`)

- **`ctx_h/n/b`** : chaque scénario doit faire **3-5 phrases minimum** :
  - Citer des catalyseurs précis (sociétés nommées, événements, niveaux chiffrés)
  - Mentionner des cibles chiffrées (niveaux de prix précis)
  - Expliquer le mécanisme déclencheur, pas juste le résultat
- **`ctx_sources`** : **minimum 5 entrées au total** :
  - **4-5 sources web distinctes** (pas la même publication dupliquée)
  - **+ 1 ligne Indicateur M5** obligatoire en dernière position
  - **Heures Paris précises** (ex: "13h27 Paris", "hier 22h", "24 avr") — JAMAIS "aujourd'hui" seul
  - **Détails factuels** : chiffres exacts ou citations courtes (<15 mots)
  - **Diversité des sources** : varier entre Bloomberg, Reuters, CNBC, WSJ, TheStreet,
    Yahoo Finance, Benzinga, Schwab, etc. Ne pas répéter 3 fois la même publication.
  - **Pertinence temporelle** : mélanger
    - Sources du jour (events en cours)
    - Sources de la veille (hier 22h, hier soir)
    - Sources des derniers jours pour le contexte (24 avr, ven dernier)

  **Exemple cible** (5 lignes minimum) :
  ```
  Bloomberg|13h Paris|S&P futures little changed avant earnings AMC §
  CNBC|hier 22h|NDX -0.9%, S&P -0.5%, Russell -1.2% §
  Reuters|hier|OpenAI CFO concerns paiement compute §
  Schwab|24 avr|Powell criminal investigation dropped §
  Bloomberg|hier|UAE QUITTE OPEC le 1er mai §
  Indicateur M5|13h20 UTC|0%=27316 100%=27190 38.2=27268 50=27253 61.8=27238 78.6=27217 Midnight=27282
  ```

### Section 2 — Volatilité (`--h4_vol_info`, `--vix_info`, `--wti_info`)

- **Toujours inclure des valeurs chiffrées** :
  - ATR H4 en points
  - Prix actuels WTI/Brent + variations % du jour
  - Niveaux de support/résistance H4 chiffrés
  - Comparaison avec la veille (record/stable/baisse)

### Section 3 — News (`--news`)

- **Minimum 10 entrées**, idéalement 12-14
- **Diversité d'angles obligatoire** : couvrir au moins 4 des 7 catégories génériques (cf. Étape 2)
- **Couverture temporelle complète** :
  - Événements passés du jour (préfixés `✓`)
  - Événements en cours / publiés aujourd'hui
  - Événements à venir (ce soir AMC, demain, cette semaine)
  - Si pertinent : événements des 24-48h précédentes qui pèsent encore
- **Concrétude** : chaque ligne doit avoir
  - Nom précis de la source ou société
  - Chiffre clé OU détail factuel concret
  - Pas de phrase vague type "marché incertain"
- **Hiérarchie d'impact** :
  - 5★ : événements majeurs (FOMC, Mag7 earnings, géopolitique brûlante, conflits ouverts)
  - 4★ : événements significatifs (grosses earnings non-Mag7, données macro Fed-sensitives, oil moves >5%)
  - 3★ : événements modérés (data macro standard, earnings mid-cap, sentiment shifts)
  - 2★ : contexte général

### Section 5 — Earnings (`--earnings`)

- **Minimum 10 sociétés** publiées dans la semaine (idéalement 12)
- **Mag 7 prioritaires** : toujours inclure ceux du jour ou de la semaine
  (MSFT, GOOG, META, AAPL, AMZN, NVDA, TSLA)
- **Hors-Mag7 obligatoires** : inclure systématiquement les sociétés qui ont fait
  des mouvements >3% le jour ou la veille (auto, conso, finance, énergie, pharma...)
  Exemples typiques : GM, F, KO, PEP, JPM, BAC, GS, V, MA, XOM, CVX, LLY, JNJ, etc.
- **Concrétude requise** : chaque ligne doit avoir un chiffre
  - EPS attendu/publié
  - Revenus
  - % stock après publication
  - Guidance haussée/baissée
  - Capex annoncé si pertinent
- **Mélange temporel** :
  - `✓` Beats/miss déjà publiés (tous, pas juste les Mag7)
  - `★` Earnings à venir (ce soir AMC, demain, cette semaine)
  - `✗` Miss avec raison

### Section 6A — Analyse H4

- **`h4_struct`** : **minimum 4-5 lignes** (séparées par `\n`) couvrant :
  - Structure HTF (tendance dominante, ATH récent, pullback)
  - Momentum (RSI, divergences)
  - ATR et amplitude récente
  - Niveaux clés cassés ou défendus récemment
  - Contexte session (consolidation, breakout, etc.)
- **`h4_pos`** : 1-2 lignes décrivant la position du prix vs structure
- **`h4_res`** : énumérer **minimum 3 résistances** avec valeurs chiffrées et description courte
- **`h4_sup`** : énumérer **minimum 3 supports** avec valeurs chiffrées et description courte
- **Scénarios H4** (`h4_haus`, `h4_range`, `h4_bais`) : **2-3 phrases** chacun avec :
  - Déclencheur précis (cassure de niveau, événement, volume)
  - Cible chiffrée
  - Contexte de validité

### Section 6B — Analyse Daily

- **`d1_struct`** : **minimum 4-5 lignes** (séparées par `\n`) couvrant :
  - Structure LT (rally/correction, % du mouvement)
  - Records récents (ATH, dates clés)
  - Bougie Daily du jour (signal, taille relative)
  - Pattern technique (essoufflement, breakout, divergence)
  - Comparaison structure D1 vs H4
- **`d1_macro`** : **minimum 5-7 lignes** énumérant les facteurs macro :
  - Catalyseurs binaires de la semaine (earnings, FOMC)
  - Géopolitique (Iran, conflits)
  - Énergie (WTI, Brent)
  - Données macro à venir
  - Sentiment (F&G, VIX)
- **Scénarios D1** : 2-3 phrases chacun avec déclencheurs et cibles

### Section 6C — Analyse M5

- **`m5_struct`** : **minimum 5-6 lignes** (séparées par `\n`) décrivant la session du jour :
  - Amplitude Pre-NY en points + qualification (FAIBLE/MODÉRÉE/FORTE)
  - Direction confirmée par le dashboard JCO
  - Mouvements clés heure par heure (ex: rally overnight, cassure 06h UTC)
  - Niveaux Fibo touchés/défendus
  - Position actuelle vs Fibo
  - Volume / momentum observé
- **`m5_biais`** : **minimum 5-7 lignes** détaillant :
  - Direction confirmée
  - Setup principal (LONG/SHORT) avec niveaux d'entrée précis
  - Zone OTE (61.8% – 78.6%)
  - Niveaux pivots majeurs (78.6% + Midnight NY = double obstacle si applicable)
  - Risque de squeeze / inversion
  - Gestion du SL (au-dessus/en-dessous de quel niveau)
  - Recommandation de size (réduite si pré-events binaires)

### Section 7 — Synthèse finale

**Mode RECOMMANDÉ : bullets synthétiques (`--synthese_bullets`)**

5-6 bullets max, format `emoji|label|texte § ...`, lisibles d'un coup d'œil. Le contenu détaillé est déjà dans les sections amont (1/Contexte, H4/D1/M5, 5A/5B), donc la Section 7 doit synthétiser **les 5-6 points majeurs à retenir/surveiller**, pas dupliquer.

**Convention emojis suggérée** :
- 🟢 / 🔴 : direction principale (couleur selon HAUSSIÈRE/BAISSIÈRE)
- ⚠️ : alerte / divergence / signal d'attention
- 🎯 : setup primaire avec niveaux d'entrée + SL + cibles
- 🔴 / 🟢 : setup ALT (couleur inverse de la direction)
- ⚡ : catalyseurs binaires à venir (CPI, earnings, FOMC)
- 🛡️ : gestion risque (size, monitoring, close)
- 💡 / 📅 : lecture stratégique ou timing si pertinent

**Style visuel** : pastille gold inline, label en gold gras inline, texte en blanc, fond panel gris, barre verticale gold à gauche (cohérent avec bloc 5B).

**Mode LEGACY : paragraphe mono-bloc (`--synthese`)**

Conservé pour rétrocompatibilité. Si `--synthese_bullets` est vide, fallback sur le paragraphe long classique (8-12 lignes récapitulatives). Déconseillé — moins lisible et redondant avec sections amont.

### Synthèse enrichie page 1 (`--syn_biais`, `--syn_setup`, etc.)

Si la synthèse multi-blocs est utilisée :
- **`syn_biais`** : 2-3 lignes claires sur la direction + contexte technique
- **`syn_setup`** : 2-3 lignes décrivant le setup prioritaire
- **`syn_cibles`** : énumérer **3 niveaux de cibles minimum** avec probabilités
- **`syn_cat_neg`** : minimum **5 catalyseurs négatifs** avec icône + texte précis
  - **Diversité requise** : au moins 3 angles distincts (pas 5 sur le même sujet)
  - Chaque catalyseur doit avoir un chiffre OU une source datée
- **`syn_cat_pos`** : minimum **5 catalyseurs positifs** s'il y en a
  - Même règle de diversité (3 angles distincts minimum)
  - Chaque catalyseur doit avoir un chiffre OU une source datée
- **`syn_cat_binary`** : tous les events binaires de la semaine
  - Earnings AMC du jour et de demain
  - Données macro à venir (PCE, CPI, NFP, GDP, ISM)
  - Décisions Fed / banques centrales
  - Briefings / annonces géopolitiques attendus

### Bandeau principal (`--bandeau`) — fallback

Si non remplacé par la synthèse enrichie :
- **3-5 informations clés** séparées par `—` ou `|`
- Toujours inclure :
  - Direction + amplitude
  - Catalyseur macro principal (Iran, FOMC, etc.)
  - Événement binaire imminent (earnings AMC, etc.)
  - Niveau de prix vs ATH/support clé
  - Score F&G

---

## Étape 4 — Génération du PDF

### Chemins Windows local

Les scripts sont dans :
```
C:\Users\jcornier\claudeverstradingview\skills\nq-analyse-quotidienne\scripts\
```

Le PDF est généré dans :
```
C:\Users\jcornier\claudeverstradingview\skills\nq-analyse-quotidienne\outputs\
```

### Lancement du script

Pour ne pas surcharger les commandes PowerShell, on définit les chemins en variables :

```powershell
$skill = "C:\Users\jcornier\claudeverstradingview\skills\nq-analyse-quotidienne"
$out   = "$skill\outputs"
$py    = "$skill\scripts\generate_pdf.py"

python $py `
  --output_dir $out `
  --work_dir   $out `
  --chart_m5   "$out\chart_m5.png" `
  --chart_h4   "$out\chart_h4.png" `
  --chart_d1   "$out\chart_d1.png" `
  --date "20 Avril 2026" `
  --date_file "20avr2026" `
  --heure "15h06" `
  --day_high 26773.69 `
  --day_low  26536.19 `
  --day_open 26542.69 `
  --price_now 26765.44 `
  --direction "HAUSSIÈRE" `
  --fibo "38.2:26683,50.0:26655,61.8:26627,78.6:26587" `
  --midnight "26677.82" `
  --dow "" `
  --bandeau "Texte du bandeau" `
  --ctx_h "50–55 %:sous-titre haussier:texte détaillé" `
  --ctx_n "30–35 %:sous-titre neutre:texte détaillé" `
  --ctx_b "15–20 %:sous-titre baissier:texte détaillé" `
  --ctx_sources "Source1|heure|info § Indicateur M5|heure|niveaux" `
  --news "✓ heure|Publication|étoiles|détail|LABEL § ..." `
  --earnings "Société|Secteur|Résultat|Note § ..." `
  --earnings_titre "5 / BILAN EARNINGS Q1 2026 — SEMAINE DU XX" `
  --h4_vol_label "FORTE ★★★★" `
  --h4_vol_info "ATR H4 ~400–600 pts" `
  --vix_label "MODÉRÉ — ~18-20 (VIX)" `
  --vix_info "VIX stabilisé" `
  --wti_label "HAUSSE — WTI ~90 USD" `
  --wti_info "WTI ~90 USD/b | Brent ~95 USD/b" `
  --h4_struct "texte multi-ligne" `
  --h4_pos "position actuelle" `
  --h4_res "résistances" `
  --h4_sup "supports" `
  --h4_haus "scénario haussier H4" --h4_haus_p "50–55 %" `
  --h4_range "scénario range H4"   --h4_range_p "30–35 %" `
  --h4_bais "scénario baissier H4" --h4_bais_p "15–20 %" `
  --d1_struct "structure Daily LT" `
  --d1_macro "facteurs macro" `
  --d1_haus "scénario haussier Daily" --d1_haus_p "45–50 %" `
  --d1_range "scénario range Daily"   --d1_range_p "35–40 %" `
  --d1_bais "scénario baissier Daily" --d1_bais_p "10–15 %" `
  --m5_struct "structure M5" `
  --m5_biais "biais NY AM" `
  --syn_haus_trig "déclencheur principal" `
  --syn_haus_cible "cible principale" `
  --syn_haus_p "50–55 %" `
  --syn_range_trig "déclencheur range" `
  --syn_range_cible "26536–26773" `
  --syn_range_p "30–35 %" `
  --syn_bais_trig "déclencheur contre-tendance" `
  --syn_bais_cible "cible baissière" `
  --syn_bais_p "15–20 %" `
  --fg_score 42 `
  --fg_zone "Fear" `
  --fg_history "Aujourd'hui:42:Fear,Veille:38:Fear,1 sem.:52:Neutral,1 mois:15:Extreme Fear" `
  --synthese "Synthèse finale"
```

Notes PowerShell :
- Le backtick `` ` `` est le caractère de continuation de ligne
- Les `$` dans les chaînes doivent être échappés avec `` ` `` ou remplacés par "USD"
- Les caractères accentués passent normalement avec PowerShell 7+

---

## Format des paramètres complexes

### `--ctx_h / --ctx_n / --ctx_b`
Format : `proba:sous_titre:texte_détaillé`

### `--ctx_sources`
Séparateur `§`, format par ligne : `Source|Heure Paris|Info clé`
- Toujours terminer par la ligne Indicateur M5

### `--news`
Séparateur `§`, format par ligne : `heure|Publication|nb_étoiles|détail|LABEL`
- `heure` : préfixer par `✓ ` si événement passé
- `nb_étoiles` : 1 à 5 (5=rouge, 4=orange, 3=gold, 2=gris)
- `LABEL` : NÉGATIF / RECORD / RISQUE / FORT / MODÉRÉ / INFO

### `--earnings`
Séparateur `§`, format par ligne : `Société|Secteur|Résultat|Note clé`

### `--fibo`
Format : `38.2:prix,50.0:prix,61.8:prix,78.6:prix`
- Priorité absolue aux valeurs Pine Script

---

## Couleurs automatiques

| Élément | Règle |
|---------|-------|
| Bandeau contextuel | Vert (HAUSSIÈRE) / Rouge (BAISSIÈRE) |
| Titre 2A | "ENTRÉES LONG" (HAUSSIÈRE) / "ENTRÉES SHORT" (BAISSIÈRE) |
| VIX HAUSSE | Rouge | VIX RÉDUIT | Vert |
| WTI HAUSSE | Rouge | WTI BAISSE | Vert |
| H4/M5 FORTE | Orange | MODÉRÉE | Gold | FAIBLE | Vert |

---

## Paramètres clés

| Paramètre | Valeur fixe |
|-----------|-------------|
| Coef amplitude entrée (2A) | 0,65 |
| Tick value MNQ | 2 USD/pt |
| Probas | 38,2%→99% · 50%→95% · 61,8%→84% · 78,6%→56% |
| OTE | 61,8% → 78,6% |
| FIBO_COEFF (2B) | 0,1965 |
| Thème PDF | Dark #0D0D0D · Gold #F0B429 |

### Ratios NY/PreNY par jour de la semaine (bloc 2B)

| Jour | P90 Faible | P75 Modéré | P50 Fort |
|------|-----------|-----------|---------|
| Lundi    | 1,27 | 0,92 | 0,65 |
| Mardi    | 1,26 | 1,02 | 0,77 |
| Mercredi | 1,79 | 1,22 | 0,78 |
| Jeudi    | 1,33 | 1,03 | 0,78 |
| Vendredi | 1,42 | 0,90 | 0,70 |

Formule : `amp_reco = round( 0.1965 × ratio_jour × amp_preny )`

---

## Structure du PDF

| Page | Contenu |
|------|---------|
| 1 | Header · Bandeau · 1/Contexte biais · 2/Volatilité · 3/News · 4/F&G · 5/Earnings |
| 2 | 6A/H4 · 6B/Daily |
| 3 | 6C/M5 · 7/Synthèse |

---

## Workflow opérationnel via `run_pdf.py` (recommandé)

`scripts/generate_pdf.py` accepte ~80 arguments CLI longs (accents, emojis, séparateurs `§`, balises HTML). Les passer directement via bash/PowerShell est fragile (échappements, longueur de commande).

Le wrapper `scripts/run_pdf.py` est la **manière recommandée** d'invoquer la skill : variables Python en haut du fichier, helpers de conversion en bas, appel `subprocess.run(generate_pdf.py, args)` propre (pas de quoting shell).

### Structure du wrapper

| Bloc | Contenu | À éditer chaque jour ? |
|------|---------|------------------------|
| DONNÉES DU JOUR | DATE, DIRECTION, DAY_HIGH/LOW, PRICE_NOW, MIDNIGHT_NY, PRE_NY_AMP, PROBAS, FG | ✅ |
| SYNTHÈSE PAGE 1 | SYN_BIAIS, SYN_SETUP, SYN_CIBLES_RAW, CAT_NEG/POS/BIN, BANDEAU_FALLBACK | ✅ |
| SECTIONS 1-7 | CTX_H/N/B, CTX_SOURCES, NEWS, EARNINGS, H4_*, D1_*, M5_*, SYN_HAUS/RANGE/BAIS_*, SYNTHESE | ✅ |
| LOGIQUE COMMUNE | `compute_fibo`, `cat_to_string`, `news_to_string`, `validate`, `main` | ❌ (figé) |

### Calculs automatiques

- **Niveaux Fibo 38.2 / 50 / 61.8 / 78.6** : calculés depuis `DAY_HIGH` / `DAY_LOW` selon `DIRECTION`
  - HAUSSIÈRE → `day_high - amp * pct/100` (supports)
  - BAISSIÈRE → `day_low + amp * pct/100` (résistances)
- **Cibles synthèse** : `SYN_CIBLES_RAW = []` → reconstruit auto depuis 50% / Midnight / Day H

### Conversions automatiques

| Variable Python | Format CLI généré |
|-----------------|-------------------|
| `[(icon, txt), ...]` (CAT_NEG/POS/BIN) | `icon|txt § icon|txt § ...` |
| `[(heure, src, ★, detail, label), ...]` (NEWS) | `heure|src|★|detail|label § ...` |
| `[(soc, sec, res, note), ...]` (EARNINGS) | `soc|sec|res|note § ...` |
| `[(src, heure, info), ...]` (CTX_SOURCES) | `src|heure|info § ...` |
| `[(label, score, zone), ...]` (FG_HISTORY) | `label:score:zone,label:score:zone` |
| Liste de strings (H4_STRUCT, D1_MACRO, M5_BIAIS) | jointes par `<br/>` |
| Liste de strings (H4_RES, H4_SUP) | jointes par ` ; ` |

### Validations intégrées (`validate()`)

Le wrapper plante avant l'appel PDF si :
- `DIRECTION` ∉ {HAUSSIÈRE, BAISSIÈRE}
- `DAY_HIGH <= DAY_LOW`
- `sum(PROBAS.values()) != 100`
- `len(NEWS) < 8` (exigence richesse SKILL.md)
- `len(EARNINGS) < 8`
- `len(CTX_SOURCES) < 5`
- pas de ligne `Indicateur M5` dans `CTX_SOURCES`

### Lancement

```powershell
python C:\Users\jcornier\claudeverstradingview\skills\nq-analyse-quotidienne\scripts\run_pdf.py
```

Le wrapper auto-détecte `output_dir`, `chart_*` paths via `os.path.dirname(__file__)` — aucun argument CLI à passer.

### Workflow complet en mode AUTO

1. `tv_health_check` → confirme MCP TradingView connecté
2. Capture données : `data_get_pine_tables` (direction + amp dashboard JCO), `data_get_pine_labels` (Day H/L/50 + Midnight), `quote_get` (prix actuel)
3. Capture bars + génération 3 charts via `_run_chart.py` (cf. Étape 1)
4. Recherches web (min 4) — Iran/oil, F&G, earnings, FOMC/macro
5. **Edit ciblés sur les variables du haut de `run_pdf.py`** (~30 valeurs scalaires + 4-5 listes)
6. `python run_pdf.py` → PDF dans `outputs/NQ_Analyse_NY_AM_<date_file>.pdf`

---

## Bloc 5A — Earnings (deux modes)

Le bloc 5A du PDF supporte deux modes selon les paramètres fournis :

### Mode normal (par défaut) — image earnings PNG

Si `--earnings_image` est fourni et que le fichier existe, le PDF intègre directement l'image PNG produite par la skill **`earnings-nasdaq`** (v1.2.0+). L'image est centrée, plafonnée à 200mm de hauteur, ratio préservé. Le titre + l'image sont enveloppés dans un `KeepTogether` pour rester sur la même page.

**Workflow recommandé** : exécuter la skill `earnings-nasdaq` **en parallèle des recherches web** (étape 2 de l'analyse NQ). La skill earnings utilise les mêmes recherches web que l'analyse NQ → pas de double travail. Elle produit automatiquement :

- `skills/earnings-nasdaq/outputs/earnings_<semaine>.pdf` (PDF complet)
- `skills/earnings-nasdaq/outputs/earnings_<semaine>_p1.png` (PNG haute résolution de la page 1, 300 DPI, croppé)

Le path du PNG est ensuite passé à `generate_pdf.py` via `--earnings_image`.

### Mode simplifié (fallback) — tableau via `--earnings`

Si `--earnings_image` n'est pas fourni (ou si le fichier n'existe pas), le PDF retombe sur le tableau classique généré par `--earnings`.

**Format `--earnings`** : sociétés séparées par `§`, chaque ligne au format `Société|Secteur|Résultat|Note clé`.

---

## Bloc 5B — Synthèse de la semaine (optionnel)

Le bloc 5B est un résumé jour-par-jour de la semaine en cours, placé **directement après le bloc 5A** (même page si possible, sinon page suivante automatiquement via `KeepTogether`).

Activation : il suffit de fournir `--week_synthese`. Si ce paramètre est vide, le bloc 5B n'apparaît pas dans le PDF (rétrocompatibilité totale).

### Format `--week_synthese`

Jours séparés par `§`, chaque jour au format `Label|Texte` :

```
"Lundi 27|résumé du lundi § Mardi 28|résumé multi-ligne\navec saut de ligne § Mercredi 29|... § Jeudi 30|... § Vendredi 1|[À venir] projection"
```

- **Label** (cellule gauche, ~18% largeur) : nom du jour + date courte (ex. `Lundi 27`)
- **Texte** (cellule droite, ~82% largeur) : résumé du jour. Sauts de ligne via `\n` → convertis en `<br/>` HTML
- Pour les **jours futurs** : préfixer par `[À venir]` pour signaler la projection

### Marqueur "‹ auj." automatique

Le jour courant (détecté via `detect_dow(args.date)`) est mis en surbrillance :
- **Background ambré sombre** (`#1A1408`) sur toute la ligne
- **Annotation "‹ auj."** en italique gold sous le label du jour

Cette détection est automatique et ne nécessite aucune configuration.

### Style visuel

- **Pastille gold** (●) devant chaque label de jour
- **Label en gold bold** (cellule gauche)
- **Texte en blanc** (cellule droite)
- **Barre verticale gold** à gauche pour cohérence avec les autres blocs structurés
- **Alternance subtile panel/dark** sur les jours non-courants

### Style rédactionnel — Approche narrative causale

Le bloc 5B a une valeur unique dans le PDF : c'est le **seul endroit qui propose une lecture inter-jours** de la semaine. Les autres blocs (5A, 3, synthèse page 1) donnent des informations factuelles flat — le 5B doit apporter la **causalité et la chronologie**.

**Convention rédactionnelle pour chaque jour** : 2 phrases équilibrées.

1. **Phrase factuelle courte** — ce qui s'est passé (earnings, niveaux NQ, événements macro)
2. **Phrase causale ou narrative** — pourquoi ça compte pour la semaine, ce que ça enclenche pour les jours suivants

**Ce qu'il faut viser** :
- Les **chaînes causales inter-jours** : « MSFT capex 190 Md$ mercredi soir → contagion META jeudi (-9%) → reset positif vendredi avec ISM »
- Les **impacts différés** : « Le beat AMZN d'hier soir explique partiellement le rally d'aujourd'hui »
- Les **surprises vs anticipations** : « MSFT était attendu en super-beat, le marché a été déçu d'un simple beat »
- La **rotation sectorielle** : « Mardi auto solide → mercredi tech mixed → jeudi pharma porteur »

**Ce qu'il faut éviter** (déjà couvert ailleurs dans le PDF) :
- Détails EPS / Revenue par société (déjà dans l'image earnings 5A)
- Impact instantané d'un catalyseur (déjà dans bloc 3 / news du jour)
- Liste plate des catalyseurs (déjà dans synthèse page 1)

**Exemple AVANT (factuel seul, risque de doublon)** :
```
Mercredi 29 | FOMC hold 3.50-3.75% (vote 8-4). Mag 7 AMC : MSFT/GOOGL/AMZN beats, META -9% sur capex 125-145B.
```

**Exemple APRÈS (factuel + narrative causale)** :
```
Mercredi 29 | FOMC hold 3.50-3.75% (vote 8-4), Powell hawkish FINAL meeting.
Mag 7 AMC : MSFT/GOOGL/AMZN beats mais MSFT vendu (-3.9%) sur capex 190 Md$, META -9% sur 125-145B.
→ Début de doute marché sur ROI AI buildout, thème qui pèsera jeudi avant reset par AAPL.
```

La phrase causale (préfixée idéalement par `→`) donne la **lecture stratégique** que le lecteur ne peut reconstituer ni depuis l'image earnings, ni depuis le bloc 3.

---

## Synthèse enrichie multi-blocs (page 1)

Le bandeau intro 1-ligne d'origine peut être remplacé par une synthèse multi-blocs structurée. Si au moins un des paramètres `--syn_biais`, `--syn_setup`, `--syn_cibles`, `--syn_cat_neg`, `--syn_cat_pos`, `--syn_cat_binary` est fourni, la synthèse enrichie remplace `--bandeau`. Sinon fallback sur l'ancien bandeau.

### Blocs disponibles

1. **BIAIS** — `--syn_biais` : encadré coloré direction (vert/rouge), 2-3 lignes décrivant le contexte technique
2. **SETUP + CIBLES** — `--syn_setup` et `--syn_cibles` : panneau gris avec barre verticale colorée, supporte le HTML basique (`<b>`, `<i>`)
3. **CATALYSEURS** — 3 catégories optionnelles avec layout adaptatif :
   - `--syn_cat_neg` (rouge) — catalyseurs négatifs du jour
   - `--syn_cat_pos` (vert) — catalyseurs positifs du jour
   - `--syn_cat_binary` (orange) — catalyseurs binary / events à venir

### Format des catalyseurs

Items séparés par `§`, chaque item au format `icône|texte` :

```
--syn_cat_neg "📉|Trump skeptique sur Iran § 🛢️|Brent 111$ +3.1% § ❌|Oracle -5.2%"
```

Chaque catégorie peut avoir un titre custom :
```
--syn_cat_neg_titre "CATALYSEURS NÉGATIFS DU JOUR"
--syn_cat_pos_titre "CATALYSEURS POSITIFS DU JOUR"
--syn_cat_binary_titre "CATALYSEURS BINARY À VENIR"
```

### Layout adaptatif catalyseurs

Le rendu s'adapte automatiquement au nombre de catégories actives :

| Catégories actives | Layout |
|--------------------|--------|
| 1 seule (N, P ou B) | 1 colonne pleine largeur |
| 2 (NP, NB ou PB) | 2 colonnes équilibrées 50/50 |
| 3 (NPB) | 2 lignes : (NEG + POS) en haut côte à côte, BINARY pleine largeur en bas |

---

## Validation finale avant lancement

Avant de lancer `generate_pdf.py`, **vérifier le checklist** :

- [ ] News : **minimum 10 entrées** avec heures précises, chiffres, et **4 angles distincts minimum**
- [ ] Earnings : **minimum 10 sociétés** avec chiffres concrets (Mag7 + hors-Mag7 qui bougent)
- [ ] Sources ctx_sources : **minimum 5 entrées** (4-5 sources web distinctes + Indicateur M5)
- [ ] Sources : diversité des publications (pas de doublons), heures Paris précises
- [ ] **Recherches web : 5-7 recherches effectuées** couvrant des angles distincts
- [ ] **Catalyseurs synthèse enrichie : minimum 5 négatifs + 5 positifs avec 3 angles distincts chacun**
- [ ] h4_struct : minimum 4-5 lignes
- [ ] d1_struct : minimum 4-5 lignes
- [ ] d1_macro : minimum 5-7 lignes couvrant **plusieurs angles** (pas juste un sujet)
- [ ] m5_struct : minimum 5-6 lignes
- [ ] m5_biais : minimum 5-7 lignes
- [ ] synthese : minimum 8-12 lignes
- [ ] Direction Pre-NY confirmée par 2 sources concordantes (dashboard JCO + chronologie OU dashboard + label 0%)
- [ ] Niveaux Fibo cohérents avec direction (HAUSSIÈRE : 0% en haut, BAISSIÈRE : 0% en bas)
- [ ] Tous les chiffres clés présents (WTI, Brent, F&G, VIX, ATR)

Si un élément manque → enrichir avant génération, ne pas se contenter d'un contenu minimal.

---

## Corrections & améliorations

### Session 2 juin 2026 — Alignement Bloc 2A/2B sur Pine v1.13 (formule unique, sémantique v1.10)

| Fix | Description |
|-----|-------------|
| Pb identifié | Écart bloc 2A entre PDF et indicateur live : ma ligne FAIBLE affichait P90 (maxi) alors que Pine v1.10 affiche P50 (mini). Calcul amp_reco aussi divergent (3 niveaux × coef 0.30 vs 2 niveaux × coefs 0.30/0.20). |
| Sémantique corrigée | Pine v1.10 : « petite amp = faible risque, grande amp = gros risque ». PDF FAIBLE = P50 (vert, mini) en haut, FORT = P90 (rouge, maxi) en bas. Modéré (P75) supprimé du rendu (cohérent Pine v1.9). |
| Formule alignée | `avg_reco = (amp_ny_P90 + Σ Amp NY 5j) / 6` puis `reco_faible = round(0.30 × avg)` et `reco_fort = round(0.20 × avg)`. Constantes `AMP_RECO_COEF_FAIBLE=0.30` / `AMP_RECO_COEF_FORT=0.20` / `AMP_RECO_N_DAYS=5`. |
| Validation chiffrée | Dashboard live mardi : Pre-NY=266.9, Σ5j=1685 → Pine affiche Reco 101/67. Mon Python avec mêmes inputs : 101/67 ✓ MATCH PARFAIT. |
| DOW_RATIOS réordonnés | Anciennement `(P90, P75, P50)` (= "Faible, Modéré, Fort" inversé). Maintenant `(P50, P75, P90)` (= "Faible, info, Fort" aligné Pine v1.10). |
| Tableau 2A | Passe de 3 lignes à **2 lignes** (FAIBLE/FORT). Header sous-titre montre `avg_reco`, `Σ5j`, coefs appliqués. % dépassement corrigé : FAIBLE=50%, FORT=10%. |
| Tableau 2B | Référence DD passe de `amp_ny_modere` (P75) à `amp_ny_fort` (P90) — cohérent avec Pine où avg_reco utilise P90. 2 lignes au lieu de 3. |
| Fenêtre Σ5j alignée | `compute_somme_amp_5j()` utilise maintenant fenêtre Pine 15h00-22h Paris (proxy de 15h30-22h car barres H1 alignées sur heures pleines). Détection CEST/CET en Python pur (sans zoneinfo/tzdata). |
| Approximation H1 | Écart résiduel ~10-15% sur `Σ5j` vs Pine live à cause de la granularité H1 (Pine accumule sur la timeframe courante, plus fine). Acceptable pour usage analyse quotidienne. |
| Backward compat | Fallback ancienne formule `FIBO_COEFF × amp_ny` conservé si `somme_amp_5j=0`. Niveau MODÉRÉ conservé en interne (`amp_reco_modere`) pour scripts narratifs existants mais non affiché en bloc 2A/2B. |

### Session 19 mai 2026 — Bloc 2B : coef moyenne pondérée 0.25 → 0.3

| Fix | Description |
|-----|-------------|
| Demande | Élargir l'amplitude recommandée — coef 0.25 trop conservateur sur scénarios à grosse volatilité |
| Nouveau paramètre | Constante `AMP_RECO_AVG_COEF = 0.3` ajoutée dans `generate_pdf.py` (proche de `AMP_RECO_STEP_RATIO`). Remplace le hardcode `0.25`. |
| Nouvelle formule | `amp_reco[risque] = AMP_RECO_AVG_COEF × (somme_amp_5j + amp_ny[risque]) / 6` (au lieu de × 0.25) |
| Validation chiffrée | Scénario amp_ny_modere=453, somme_5j=2500 → ANCIEN amp_reco=123 / NOUVEAU amp_reco=148 (+25 pts, +20%) |
| Effet attendu | Premier point d'entrée plus loin = moins de trades dans le 2B (DD légèrement plus large mais moins d'expositions) |
| Ajustabilité | Modifier `AMP_RECO_AVG_COEF` selon retour : 0.2 = très conservateur, 0.3 = défaut, 0.4 = très agressif |

### Session 18 mai 2026 (bis) — Bloc 2B : ratio d'espacement trades 0.5 → 0.6

| Fix | Description |
|-----|-------------|
| Demande | Réduire le nombre de trades générés par `calc_amp_plan` — 5 trades sur scénario typique trop dense, viser 3-4 trades plus espacés |
| Nouveau paramètre | Constante `AMP_RECO_STEP_RATIO = 0.6` ajoutée dans `generate_pdf.py` (proche de `FIBO_COEFF`). Remplace le hardcode `amp_reco / 2`. |
| Nouvel algo | 1er trade à `amp_reco`, trades suivants tous les `amp_reco × 0.6` (au lieu de `amp_reco / 2` = ×0.5), continue tant que `level ≤ amp_estimée` |
| Validation chiffrée | `amp_reco=100, total=300` → ANCIEN trades=[100,150,200,250,300]=5 / NOUVEAU trades=[100,160,220,280]=4 trades, DD = 200+140+80+20 = 440 pts (vs 500) |
| Effet attendu | Moins de trades, espacement plus large, DD légèrement réduit, exécution plus sélective sur les retournements forts |
| Ajustabilité | Modifier `AMP_RECO_STEP_RATIO` (0.5 = max trades, 0.7+ = très peu de trades) selon retour expérience |

### Session 18 mai 2026 — Refonte bloc 2B (formule moyenne 6j + algo trades amp_reco/2)

| Fix | Description |
|-----|-------------|
| Nouvelle formule amp_reco | `amp_reco[risque] = 0.25 × (somme_amp_5j + amp_ny[risque]) / 6` — moyenne sur 5 jours passés + jour courant estimé, puis 25%. Remplace l'ancienne `FIBO_COEFF × amp_ny`. |
| Source `somme_amp_5j` | Auto-calculé par `compute_somme_amp_5j()` dans `run_pdf.py` à partir de `nq_h1_bars.json` (300 bars H1, capturé par le pipeline `/analyse-nq`). Filtre les sessions NY AM 13h-19h UTC (= 15h-21h Paris été) sur les 5 derniers jours ouvrés. |
| Override manuel possible | Remplacer `SOMME_AMP_5J = compute_somme_amp_5j()` par `SOMME_AMP_5J = 1234.5` dans `run_pdf.py` si besoin de test/ajustement. |
| Fallback rétrocompat | Si `somme_amp_5j = 0` (auto échoue, fichier H1 absent, etc.) → ancienne formule `FIBO_COEFF × amp_ny` réactivée automatiquement. |
| Nouvel algo `calc_amp_plan` | 1er trade à `amp_reco`, trades suivants tous les `amp_reco/2`, continue tant que `level ≤ amp_estimée`. Ex : `amp_reco=100, total=300` → trades [100, 150, 200, 250, 300] = 5 trades, DD = 200+150+100+50+0 = 500 pts. |
| Nouveau pipeline `/analyse-nq` | Étape capture H1 ajoutée après Daily : `chart_set_timeframe 60` puis `node src/cli/index.js ohlcv -n 300 > nq_h1_bars.json`. Puis retour Daily. |
| Stabilité params | Formules hardcodées dans `generate_pdf.py` (pas lues de l'indicateur Pine) — l'indicateur peut varier pour tests, le script garde sa logique stable, ajustable explicitement si besoin. |

### Session 11 mai 2026 (4) — Section 7 wrap KeepTogether (page unique)

| Fix | Description |
|-----|-------------|
| Demande | Forcer la Section 7 (Synthèse NY AM) à rester sur une seule page — c'est le résumé du document, indissociable visuellement |
| Solution | Tous les flowables de la Section 7 (header `sec()` + tableau scénarios + bullets/paragraphe + bandeau F&G) collectés dans une liste `section7`, puis `story.append(KeepTogether(section7))` à la fin |
| Comportement | ReportLab essaie de garder la section sur une seule page ; si elle déborde (cas extrême avec très long `--synthese` legacy), un page break propre intervient en début de section au lieu de couper au milieu |
| Aucun changement d'API | Pas de nouveau paramètre, comportement transparent pour le wrapper `run_pdf.py` |

### Session 11 mai 2026 (ter) — Fix marqueur "◀ auj." (tofu Geometric Shapes)

| Fix | Description |
|-----|-------------|
| Bug résiduel | Le caractère `◀` (U+25C0 BLACK LEFT-POINTING TRIANGLE) du marqueur "auj." dans bloc 5B (NQ) et headers DAYS (earnings) s'affichait en tofu — bloc Geometric Shapes pas couvert par WinAnsi/CP1252 |
| Solution | Remplacement `◀ auj.` → `‹ auj.` (U+2039 SINGLE LEFT-POINTING ANGLE QUOTATION MARK, dans CP1252 = 100% sûr Helvetica) |
| Fichiers modifiés | `generate_pdf.py` ligne 952 (rendu hardcoded), `earnings_template.py` ligne 51 (default DAYS), `_run_week.py` (wrapper test) |
| EMOJI_MAP étendu | Ajout `◀ → ‹ gold` + `▶ → › gold` en filet de sécurité si user met ces chars dans labels |
| Leçon | Tous les chars Unicode BMP ne sont pas garantis dans Helvetica WinAnsi — Geometric Shapes (◀▶▲▼◆●■), Stars (★☆), Card suits (♥♦♠♣) peuvent ou non rendre. Privilégier CP1252 + tester avant de confirmer |

### Session 11 mai 2026 (bis) — Fix tofu emojis (substitution BMP colorée)

| Fix | Description |
|-----|-------------|
| Bug rendu emojis | Helvetica/Times built-in ReportLab n'ont pas les glyphs Unicode astral (U+1F000+) → tous les emojis (🟢 🔴 🎯 ⚡ 🛡️ 📉 🛢️ 📊 etc.) s'affichaient en carrés `.notdef` de la couleur du texte |
| Solution adoptée (Option A) | Table `EMOJI_MAP` dans `generate_pdf.py` mappant chaque emoji → `(symbole_BMP, couleur_HTML)` ; helper `replace_emojis()` qui scan/substitue avec `<font color="...">{sym}</font>` |
| Symboles BMP utilisés | ● (cercle), ▲▼ (triangles direction), ◆ (losange), ■ (carré), ★ (étoile), ✓✗ (check/croix), ► (flèche), ♥ (cœur) — tous supportés par Helvetica natif |
| Couleurs sémantiques | 🟢→●vert / 🔴→●rouge / ⚠️→▲gold / 🎯→◆gold / ⚡→★orange / 🛡️→■blanc / 📉→▼rouge / 🚀→▲vert / ✅→✓vert / 🛢️→◆gris / 📊→◆blanc / 📅→►gold / drapeaux→◆coloré |
| Application systématique | Modifié `cell()` pour appliquer auto sur tous les rendus tableaux + ciblage explicite sur Paragraph(args.X) directs (syn_biais/setup/cibles, bandeau, synthese legacy, CAT bullets, WEEK_SYNTHESE, SYNTHESE_BULLETS) |
| Zero dépendance externe | Pas de TTF supplémentaire à installer, fonctionne immédiatement sur tous les setups Windows/Mac/Linux |
| Contrepartie | Visuel moins « moderne » qu'emoji color, mais cohérent avec thème dark/gold du PDF et plus pro |

### Session 11 mai 2026 — Section 7 refondue en bullets synthétiques

| Fix | Description |
|-----|-------------|
| Problème identifié | Section 7 (paragraphe mono-bloc 15-20 lignes) trop dense, difficile à lire d'un coup d'œil, redondance avec sections amont (1/Contexte, H4/D1/M5, 5A/5B) |
| Nouveau mode bullets | `--synthese_bullets` format `emoji\|label\|texte § ...` — 5-6 bullets max, label gold bold inline, texte blanc, barre verticale gold à gauche, fond panel |
| Wrapper run_pdf.py | Nouvelle var `SYNTHESE_BULLETS = [(emoji, label, texte), ...]` + helper `synthese_bullets_to_string()` ; ancien `SYNTHESE` conservé pour fallback |
| Rétrocompatibilité | Si `--synthese_bullets` vide → fallback paragraphe mono-bloc legacy via `--synthese` |
| Convention emojis | 🟢/🔴 direction, ⚠️ divergence, 🎯 setup primaire, 🔴/🟢 setup ALT, ⚡ catalyseurs, 🛡️ gestion risque |
| Bandeau F&G | Conservé sous les bullets en couleur direction (vert/rouge) — cohérence visuelle préservée |

### Session 7 mai 2026 — VWAP D ajoutée aux confluences tendance

| Fix | Description |
|-----|-------------|
| Indicateur JCO Swings Trend Multi TF étendu | Nouvelle ligne en bas du tableau exposant la VWAP Daily (Bull/Bear/?) — dernière case bas-droite |
| Nouvelle confluence | VWAP D = baseline structurelle haussière/baissière du jour, distincte du Trend swing — sert souvent de magnet/support |
| Documentation | Nouvelle sous-section "Confluences Multi-TF" dans l'Étape 1 (lecture des charts/niveaux) — détaille les 5 indicateurs à intégrer (Trend, CHoCH, Liq Sweep, Expansion, VWAP D) |
| Règle d'intégration | Compter confluences haussières vs baissières ; VWAP D renforce/affaiblit le bias Pre-NY ; critique quand multi-TF mixte ou 15m/1H en divergence court terme |
| Aucune modif code | Le tableau est lu brut via `data_get_pine_tables`, l'interprétation est dans les narratifs (`SYN_BIAIS`, `H4_STRUCT`, `M5_BIAIS`) |

### Session 4 mai 2026 — Fix mapping Section 7 (syn_*_p) selon direction

| Fix | Description |
|-----|-------------|
| Bug mapping Section 7 en BAISSIÈRE | Le tableau de synthèse mappait toujours `syn_haus_*` → ligne 1 et `syn_bais_*` → ligne 3, indépendamment de la direction. En BAISSIÈRE, ligne 1 = "SHORT (continuation)" recevait la proba HAUSSIÈRE (et inversement) — affichage incohérent avec les sections 1 / H4 / D1 / M5 |
| Impact | Visible quand probas asymétriques (ex: 20%/35%/45%) — invisible quand symétriques (33%/33%/33%) — bug latent depuis l'origine du bloc |
| Fix `generate_pdf.py` | Mapping conditionnel : en HAUSSIÈRE ligne 1 = `syn_haus_*` / ligne 3 = `syn_bais_*` ; en BAISSIÈRE inversé |
| Convention `syn_*` confirmée | `syn_haus_*` = scénario haussier toujours / `syn_bais_*` = scénario baissier toujours (peu importe direction) — sémantique absolue préservée |
| Aucun changement run_pdf.py | Le wrapper continue à passer les args sans transformation, le mapping se fait côté generate_pdf.py |

### Session 1er mai 2026 (4) — Bloc 5B : style rédactionnel narrative causale

| Fix | Description |
|-----|-------------|
| Convention de style ajoutée | Section "Style rédactionnel — Approche narrative causale" dans la doc du bloc 5B |
| Format cible par jour | 2 phrases équilibrées : (1) factuelle courte (2) causale/narrative préfixée par `→` |
| Valeur unique du 5B | Seul endroit du PDF qui propose une **lecture inter-jours** (chaînes causales, impacts différés, rotation sectorielle) — distinct du factuel flat des autres blocs |
| Anti-doublon | Éviter détails EPS/Revenue (déjà 5A), impact instantané (déjà 3), liste plate catalyseurs (déjà synthèse page 1) |
| Aucune modif code | Directive purement rédactionnelle — `generate_pdf.py` inchangé |

### Session 1er mai 2026 (ter) — Fix detect_dow() suffixes ordinaux français

| Fix | Description |
|-----|-------------|
| Bug détection jour courant | `detect_dow("1er Mai 2026")` retournait `'Mercredi'` (fallback) au lieu de `'Vendredi'` — la regex `\d{1,2}\s+` exigeait un espace immédiat après les chiffres, rejetant "1er", "2nd", "3e", "21ème" |
| Impact concret | Bloc 5B marquait le mauvais jour avec "‹ auj." (mercredi 29 au lieu de vendredi 1er) |
| Fix regex | Ajout `(?:er\|nde\|nd\|ème\|e)?` après `\d{1,2}` pour absorber les suffixes ordinaux français optionnels |
| Cas couverts validés | "1er", "2nd", "2nde", "3e", "21ème" + format standard "29" sans suffixe |

### Session 1er mai 2026 (bis) — Bloc 5B Synthèse de la semaine

| Fix | Description |
|-----|-------------|
| Nouveau bloc 5B | Tableau jour-par-jour (Lundi → Vendredi) résumant les sessions et publications earnings de la semaine |
| Placement | Après le bloc 5A (même page si possible, sinon page suivante via `KeepTogether`) |
| Paramètre `--week_synthese` | Format unifié `Label\|Texte § Label\|Texte § ...`. Optionnel — si vide, le bloc 5B n'apparaît pas |
| Paramètre `--week_synthese_titre` | Titre du bloc, défaut `5B / SYNTHÈSE DE LA SEMAINE` |
| Marqueur "‹ auj." automatique | Détection du jour courant via `detect_dow(args.date)` → background ambré + annotation gold |
| Style cohérent | Pastille gold ●, label gold bold, texte blanc, barre verticale gold à gauche, alternance panel/dark |
| Renommage bloc 5 → 5A | Le bloc Earnings est désormais `5A` (titre par défaut `5A / RÉSULTATS ENTREPRISES`) |

### Session 1er mai 2026 — Bloc 5 earnings : mode image (par défaut) + simplifié

| Fix | Description |
|-----|-------------|
| Bloc 5 refondu | Le bloc Earnings supporte deux modes : mode normal (image PNG via `--earnings_image`) ou mode simplifié (tableau via `--earnings`) |
| Mode normal par défaut | Si `--earnings_image` fourni et fichier existe → image PNG en grand, plafond hauteur 200mm, ratio préservé, centrée |
| Mode simplifié (fallback) | Si pas d'image → tableau actuel via `--earnings` (rétrocompatibilité totale) |
| KeepTogether | Titre + image enveloppés ensemble pour rester sur la même page |
| Workflow earnings-nasdaq | Étape recommandée : exécuter la skill `earnings-nasdaq` (v1.2.0+) en parallèle des recherches web — elle produit automatiquement le PDF + PNG via `pdftoppm` |
| Paramètre `--earnings_image` | Optionnel, default vide. Path absolu vers le PNG (typiquement `skills/earnings-nasdaq/outputs/earnings_<semaine>_p1.png`) |
| Import `mm` | Ajout de `mm` aux imports `reportlab.lib.units` pour calculer les dimensions image |

### Session 30 avr 2026 — Correction convention direction Fibo

| Fix | Description |
|-----|-------------|
| Convention 0%/100% inversée corrigée | Le label 0% est sur l'extrémité chronologiquement RÉCENTE (et NON l'inverse comme indiqué précédemment). En HAUSSIÈRE : 0%=HIGH ; en BAISSIÈRE : 0%=LOW. |
| Sous-section "Détermination de la direction Pre-NY" | Nouvelle section qui explique les 3 méthodes par ordre de priorité : dashboard JCO, label 0%, chronologie news |
| Avertissement "ERREUR FRÉQUENTE" | Ajouté pour distinguer la direction Pre-NY (figée) de la position actuelle du prix |
| Checklist de validation direction | Ajoutée pour forcer la confirmation par 2 sources concordantes avant de figer la direction |

### Session 30 avr 2026 — Profondeur d'analyse macro

| Fix | Description |
|-----|-------------|
| 7 angles génériques d'analyse macro | Liste de catégories agnostiques au contexte (géopolitique, énergie, monétaire, macro, earnings, capex, sentiment) — au minimum 4 angles distincts à couvrir par analyse |
| Recherches web : 4 → 5-7 | Renforcement du nombre minimum de recherches web obligatoires |
| News : 8 → 10 (idéal 12-14) | Augmentation du minimum + diversité d'angles obligatoire (4 catégories minimum) |
| Earnings : 8 → 10 (idéal 12) | Augmentation du minimum + obligation d'inclure les hors-Mag7 qui bougent les indices |
| Catalyseurs synthèse enrichie : 3 → 5 négatifs + 5 positifs | Avec règle de diversité (3 angles distincts minimum) pour éviter la concentration sur un seul sujet |
| Sources premium privilégiées | Liste élargie : Reuters, Bloomberg, CNBC, WSJ, FT, Yahoo Finance, MarketWatch, Benzinga, Stocktwits |

### Session 29 avr 2026 — Template wrapper `run_pdf.py`

| Fix | Description |
|-----|-------------|
| Wrapper Python paramétrable | Nouveau `scripts/run_pdf.py` : variables Python en haut (data + narratifs), helpers de conversion en bas, `subprocess.run(generate_pdf.py, args)` propre |
| Fin du quoting bash | Plus de commande shell géante avec accents/emojis/§/balises HTML — tout passe par `subprocess` avec listes Python |
| Calculs Fibo automatiques | 38.2/50/61.8/78.6 calculés depuis `DAY_HIGH/DAY_LOW` et `DIRECTION` (formules HAUSSIÈRE/BAISSIÈRE) |
| Conversions auto | Listes Python `[(icon, txt), ...]` → format `§`-séparé via `cat_to_string` / `news_to_string` / `earnings_to_string` |
| Validations intégrées | `validate()` plante avant le PDF si DIRECTION invalide, DAY_HIGH<=DAY_LOW, PROBAS≠100, NEWS<8, EARNINGS<8, CTX_SOURCES<5, pas de ligne "Indicateur M5" |
| Auto-détection chemins | `output_dir`, `chart_*` paths résolus via `os.path.dirname(__file__)` — aucun arg CLI à passer |
| Économie tokens | ~80% des output tokens en moins vs réécriture d'un wrapper jetable par jour |

### Session 28 avr 2026 — Exigences de contenu

| Fix | Description |
|-----|-------------|
| Section "Exigences de contenu" | Nouvelle section avec minima par bloc (news ≥8, earnings ≥8, etc.) |
| Étape 2 enrichie | Passage de 2 à 4+ recherches web obligatoires, données à collecter détaillées |
| Checklist de validation | Liste de vérification avant lancement du script |
| Étape 3 (génération) | Renumérotée en Étape 4 pour insérer les exigences entre collecte et génération |

### Session 28 avr 2026 — Synthèse enrichie page 1

| Fix | Description |
|-----|-------------|
| Bandeau intro remplacé | Le bandeau 1-ligne devient optionnel ; remplacé par synthèse multi-blocs structurée si paramètres fournis |
| Bloc BIAIS | Encadré coloré direction (vert haussier / rouge baissier), 2-3 lignes |
| Bloc SETUP + CIBLES | Panneau gris avec barre verticale colorée, supporte HTML basique |
| Bloc CATALYSEURS | 3 catégories optionnelles : NÉGATIFS (rouge) / POSITIFS (vert) / BINARY (orange) |
| Layout adaptatif | 1 / 2 colonnes ou 2 lignes selon le nombre de catégories actives |
| Rétrocompatibilité | Ancien `--bandeau` reste fonctionnel si aucun `syn_*` fourni |

---

## Fichiers de la skill

- `scripts/run_pdf.py` — **Wrapper recommandé** : variables Python en haut, calculs/conversions/validations auto, appelle `generate_pdf.py` via subprocess
- `scripts/generate_pdf.py` — Script principal du PDF (chemins paramétrables, ~80 args CLI)
- `scripts/fear_greed_gauge.py` — Jauge PNG Fear & Greed (Pillow)
- `references/parametres-guide.md` — Guide des paramètres
- `outputs/` — PDFs générés et fichiers intermédiaires (charts, jauge)
