---
name: earnings-nasdaq
description: >
  Génère un tableau hebdomadaire des earnings d'entreprises cotées au Nasdaq et au S&P 500,
  avec impact sur le NQ Futures. Produit deux formats : un widget HTML interactif affiché
  directement dans le chat, et un PDF téléchargeable via ReportLab (fond blanc, grille
  visible, avatars sectoriels colorés).

  Utiliser cette skill dès que l'utilisateur mentionne : earnings, résultats d'entreprises,
  calendrier des publications financières, EPS, revenus trimestriels, beat/miss, pre-market,
  after-hours, ou demande un tableau de la semaine boursière. Également déclencher si
  l'utilisateur demande à préparer sa semaine de trading NQ ou veut savoir quelles
  publications peuvent impacter le Nasdaq.

  La skill couvre l'ensemble du workflow : recherche web des données → widget chat →
  génération PDF. Elle peut produire l'un ou les deux formats selon la demande.
---

# Earnings Nasdaq — Skill hebdomadaire

## Vue d'ensemble

Cette skill produit un calendrier structuré des earnings de la semaine, orienté impact
sur le **NQ Futures** (Nasdaq-100 E-mini). Elle est conçue pour un trader scalper
travaillant la session NY AM (15h30–17h30 Paris).

Deux sorties possibles, indépendantes ou combinées :
1. **Widget HTML** — affiché inline dans le chat, interactif
2. **PDF ReportLab** — téléchargeable, fond blanc, grille, avatars colorés par secteur

---

## Workflow complet

### Étape 1 — Recherche web

Avant toute génération, toujours effectuer une recherche web pour récupérer les données
à jour. Ne jamais utiliser des données mémorisées — les earnings changent chaque semaine.

Requêtes à lancer (en parallèle si possible) :
```
"Nasdaq earnings calendar week [dates] pre-market after-hours"
"Nasdaq 100 major earnings [semaine] EPS revenue estimates"
"[ticker] earnings results Q[X] [année] EPS revenue actual"  ← pour chaque résultat déjà publié
```

Priorités de sélection des entreprises (par ordre d'impact sur NQ) :
- **CRITIQUE** : Mag7 (AAPL, MSFT, GOOGL, AMZN, META, NVDA, TSLA), TSMC, ASML, Netflix
- **Fort** : grandes banques (JPM, GS, MS, BAC, C, WFC), AMD, Intel, Broadcom, Salesforce
- **Modéré** : S&P 500 hors Nasdaq, pharma, conso défensive (JNJ, PEP, KO...)

Pour chaque entreprise retenue, collecter :
- Ticker + nom complet
- Secteur (voir codification ci-dessous)
- Horaire : pré-marché ou after-hours
- EPS estimé (consensus analystes)
- Revenue estimé
- Si résultat publié : EPS réel, Revenue réel, surprise (beat/miss/mixed), commentaire court

### Étape 2 — Choix du format de sortie

| Demande utilisateur | Action |
|---|---|
| "tableau" / "widget" / "montre-moi" | Widget HTML uniquement |
| "pdf" / "génère un PDF" / "téléchargeable" | PDF uniquement |
| "les deux" / rapport complet | Widget + PDF |
| Pas de précision | Widget par défaut, proposer PDF ensuite |

### Étape 3 — Génération

Pour le widget → voir `references/widget-guide.md`
Pour le PDF → voir `references/pdf-guide.md` et utiliser `scripts/earnings_template.py`

### Étape 4 — Page 2 optionnelle (Synthèse + Macro)

Depuis la version 1.1.0, le template supporte une **page 2 optionnelle** comportant :
- Un chapitre "Résumé de la semaine" : analyse condensée jour par jour, orientée NQ
- Un chapitre "Lecture macro" : Fed, données économiques, contexte géopolitique

Pour activer cette page, remplir les listes `SUMMARY_BLOCKS` et `MACRO_BLOCKS` dans la
section ②.5 du template. Si les deux listes restent vides, le PDF est généré sur 1 page
comme avant.

Trois types de blocs sont disponibles :

| Type | Usage | Exemple |
|------|-------|---------|
| `para` | Paragraphe en prose | Phrase d'intro, contexte macro |
| `bullet` | Pastille jour + texte indenté | Une ligne par jour de la semaine |
| `spacer` | Espace vertical en points | `{"type": "spacer", "h": 6}` |

**Quand proposer la page 2 ?**
- Toujours en proposer la création quand l'utilisateur demande un PDF complet ou un rapport
  préparé pour la semaine entière
- Toujours systématiquement après avoir généré la page 1, pour les semaines denses
  (≥3 Mag7 publient, FOMC dans la semaine, données macro majeures comme PCE/NFP)
- Le contenu doit refléter ce qui aiderait concrètement la session NY AM : timing relatif
  des publications/Fed vs la fenêtre 15h30–17h30 Paris, gaps probables, qualité attendue
  des setups Fibo selon le contexte du jour

### Étape 5 — Export PNG du tableau + légende (depuis v1.2.0, croppé depuis v1.2.1)

Depuis la version 1.2.0, le template exporte automatiquement la page 1 du PDF en PNG
haute résolution. Depuis la version 1.2.1, le PNG est **croppé automatiquement** pour ne
contenir que le tableau et la légende — sans marge de page A4, sans disclaimer du bas.
C'est destiné à être intégré dans d'autres PDF générés par d'autres skills (notamment
`nq-analyse-quotidienne`).

**Sortie** : à côté du PDF, fichier nommé `<nom_du_pdf>_p1.png` (ex : `earnings_nasdaq_27avr_1mai_2026_p1.png`).

**Paramètres** (section ① du template) :
- `EXPORT_PNG = True` : active la génération du PNG (par défaut)
- `PNG_DPI = 300` : résolution — 300 DPI = parfait pour intégration A4

**Crop automatique** : le moteur PDF tracke la position Y exacte du bas de la légende
("Impact NQ : ...") et passe cette information à la fonction d'export. Le PNG résultant
fait typiquement ~2480×2640 px (au lieu de 2481×3508 px en pleine page), ratio L/H ~1.06.

**Méthodes utilisées (par ordre de priorité)** :
1. `pdftoppm` (Poppler) pour le rendu — utilisé par défaut, rapide et fiable
2. `pdf2image` (Python) en fallback si `pdftoppm` absent
3. `Pillow` (PIL) pour le crop — déjà transitivement présent via `pdf2image` ou installable

Si le crop échoue (Pillow absent), le PNG plein-page est conservé avec un avertissement.

**Pour intégrer le PNG dans un autre PDF (ReportLab) :**

```python
# En supposant le PNG ~2480×2640 et une intégration pleine largeur A4
from reportlab.lib.units import mm

c.drawImage("earnings_nasdaq_27avr_1mai_2026_p1.png",
            x=15*mm, y=20*mm,
            width=180*mm, height=192*mm,   # ratio préservé (180/2480*2640)
            preserveAspectRatio=True)
```

---

## Codification des données

### Secteurs (code `av`)

| Code | Secteur | Couleur avatar |
|------|---------|----------------|
| `FI` | Finance / Banques | Bleu #1565C0 |
| `SC` | Semi-conducteurs | Violet #4527A0 |
| `ST` | Streaming / Tech média | Corail #BF360C |
| `PH` | Pharma / Biotech | Vert #2E7D32 |
| `CO` | Conso. défensive | Ambre #E65100 |
| `TE` | Tech généraliste | Teal #00695C |

### Niveaux d'importance (`imp`)

| Valeur | Label affiché | Critère |
|--------|--------------|---------|
| `critical` | CRITIQUE NQ | Mag7, TSMC, ASML, NFLX — poids direct >2% dans NDX |
| `high` | Impact fort NQ | Grandes banques, AMD, AVGO, CRM — poids 0.5–2% ou corrélation forte |
| `med` | Impact modéré | S&P 500 hors NDX, pharma, conso — impact indirect |

### Résultats (`result`)

| Valeur | Icône | Couleur | Condition |
|--------|-------|---------|-----------|
| `beat` | ✓ | Vert | EPS réel > estimé ET/OU Rev réel > estimé |
| `miss` | ⚠ | Rouge | EPS réel < estimé ET/OU Rev réel < estimé |
| `mixed` | ~ | Orange | Un beat + un miss (ex: EPS beat mais Rev miss) |
| `pending` | → | Gris | Résultat pas encore publié |

### Structure `entries`

```python
entries = {
    (jour_index, slot): [liste de dicts],
    # jour_index : 0=lun, 1=mar, 2=mer, 3=jeu, 4=ven
    # slot       : 0=pré-marché, 1=after-hours
}
```

Chaque entrée :
```python
dict(
    ticker   = "NVDA",
    name     = "Nvidia",
    av       = "SC",           # code secteur
    imp      = "critical",     # critical / high / med
    est      = "Est. EPS $X.XX · Rev $XB",
    result   = "pending",      # beat / miss / mixed / pending
    res_text = "Publication after-hours Mar XX ~21h ET",
)
```

**Règle critique sur `res_text`** : le texte doit rester court (1–2 lignes max).
Le moteur PDF wrap automatiquement à la largeur de colonne, mais des textes trop longs
dégradent la mise en page. Viser 60–80 caractères maximum par entrée `res_text`.

---

## Points d'attention spécifiques NQ

- **TSMC pre-market** → impact immédiat sur NVDA, AMD, AVGO à l'ouverture
- **Mag7 after-hours** → gap potentiel le lendemain matin, affecter l'analyse Fibo du jour
- **Grandes banques** → moins d'impact direct sur NQ mais indicateur macro (sentiment risk-on/off)
- **Timing Paris** : pré-marché US = publications entre 12h00–15h30 Paris (avant session NY AM)
  after-hours US = publications après 22h00 Paris (impact le lendemain)
- **Semaine de résultats dense** (type mi-avril, mi-juillet, mi-octobre) : augmenter le niveau
  de prudence sur les niveaux Fibo — les gaps peuvent invalider les setups contrariants

---

## Références

- `references/widget-guide.md` — Structure HTML/CSS du widget chat
- `references/pdf-guide.md` — Notes techniques ReportLab (wrapping, grille, avatars)
- `scripts/earnings_template.py` — Template Python complet prêt à l'emploi
