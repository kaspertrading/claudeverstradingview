"""
Template wrapper pour generate_pdf.py — analyse NQ quotidienne.

USAGE :
  1. Remplir le bloc « DONNÉES DU JOUR » ci-dessous (~15 valeurs)
  2. Remplir le bloc « BLOCS NARRATIFS » (syn_*, h4_*, d1_*, m5_*, synthese)
  3. python skills/nq-analyse-quotidienne/scripts/run_pdf.py
"""

import os
import subprocess
import sys

# ════════════════════════════════════════════════════════════════════════════
#  DONNÉES DU JOUR — à remplir
# ════════════════════════════════════════════════════════════════════════════

DATE        = "11 Mai 2026"
DATE_FILE   = "11mai2026"
HEURE       = "15h00"

DIRECTION   = "HAUSSIÈRE"          # depuis dashboard JCO Direction Pre-NY UP ▲
DAY_HIGH    = 29398.19             # = 0% (extrémité RÉCENTE en HAUSSIÈRE)
DAY_LOW     = 29224.69             # = 100% (extrémité ANCIENNE en HAUSSIÈRE)
DAY_OPEN    = 29323.19             # Midnight NY proxy
PRICE_NOW   = 29300.32
MIDNIGHT_NY = 29323.19
PRE_NY_AMP  = 173.5
PRE_NY_QUAL = "FAIBLE"
PRE_NY_MODE = "Dynamique"

# Probabilités scénarios (somme = 100) — recalibrées sur signaux saturation
PROBAS = {"haus": 40, "range": 40, "bais": 20}

# Fear & Greed
FG_SCORE = 67
FG_ZONE  = "Greed"
FG_HISTORY = [
    ("Aujourd hui", 67, "Greed"),
    ("Veille",      69, "Greed"),
    ("1 sem.",      69, "Greed"),
    ("1 mois",      32, "Fear"),
]

# Bloc 5A — Image earnings (skill earnings-nasdaq, semaine 11-15 mai)
EARNINGS_IMAGE_PATH = r"C:\Users\jcornier\claudeverstradingview\skills\earnings-nasdaq\outputs\earnings_11_15_mai_2026_p1.png"

# Bloc 5B — Synthèse semaine jour-par-jour (convention narrative causale)
WEEK_SYNTHESE = [
    ("Lundi 11",
     "Pre-NY UP 173.5 pts FAIBLE après vendredi euphorique (+2.35% Nasdaq, 6ème semaine consécutive). Sea Ltd + HUYA AMC mineurs.\n"
     "→ Lundi de positionnement avant CPI demain : signaux saturation s'accumulent (VWAP D Bear, pos_14d 97%, P(expl) 12%, F&G 67) — le marché stocke ses gains avant le test inflation."),
    ("Mardi 12",
     "JOUR CPI avril 14h30 Paris — consensus headline +3.8% YoY (vs +2.7% mars), core +2.7%. Cisco BMO + Under Armour BMO en marge.\n"
     "→ Catalyseur DOMINANT semaine : un beat dovish (<3.6%) prolongerait la narrative AI/Goldilocks ; un miss inflation (>4%) bloquerait Fed cuts 2026 (BoA push first cut H2 2027) et casserait le rallye 6 semaines."),
    ("Mercredi 13",
     "Cisco AMC (EPS $1.04 +8.3%, rev +10%, networking AI infra) + JD BMO + Tencent Music AMC.\n"
     "→ Cisco = baromètre AI infrastructure post-NVDA reporté : un beat capex confirmerait la demande networking AI ; un miss alimenterait le doute capex après META semaine dernière. JD = thermomètre conso Chine pré-Alibaba jeudi."),
    ("Jeudi 14",
     "Triple binaire : Walmart BMO (conso US/tariffs) + Alibaba BMO (e-commerce/cloud Chine, geopol) + Applied Materials AMC (semi capex).\n"
     "→ Lendemain CPI : si CPI in-line, Walmart confirme conso résiliente, AMAT confirme cycle AI ; si CPI choc, ces 3 publications deviennent test de résistance des narratives consommation/tech/Chine."),
    ("Ven 15",
     "[À venir] Dick's Sporting Goods BMO. Pas de catalyseur majeur après semaine binaire CPI + earnings.\n"
     "→ Vendredi de digestion et take-profit pré-weekend, début de positionnement pour NVDA mardi 20 mai = catalyseur pivot AI semaine prochaine."),
]
WEEK_SYNTHESE_TITRE = "5B / SYNTHÈSE DE LA SEMAINE — 11 AU 15 MAI"

# ════════════════════════════════════════════════════════════════════════════
#  SYNTHÈSE ENRICHIE PAGE 1
# ════════════════════════════════════════════════════════════════════════════

SYN_BIAIS = (
    "HAUSSIÈRE confirmée par dashboard (Pre-NY UP ▲ 173.5 pts FAIBLE) + 5 confluences "
    "(15m/4H/D Bull (M) + 4H CHoCH Bull + Liq Sweep YES) <b>MAIS divergence VWAP D Bear ⚠️</b> "
    "= signal d'attention. Multiples signaux de saturation : <b>pos_14d 97.1%</b> (marché à 97% du range "
    "14 jours), P(expl) 12% (jour calme attendu), F&G 67 proche extreme. Lundi de positionnement avant CPI demain."
)

SYN_SETUP = (
    "<b>LONG</b> primaire mais prudent — privilégier pullback OTE 78.6-61.8% (29262-29291) ou Day L (29225). "
    "Prix 29300 entre 50% (29311) et 61.8% (29291), proche bottom OTE. "
    "Cibles modestes : 50% (29311) → 38.2% (29332) → Midnight (29323) → Day H (29398) → ext P50 +22 / P90 +43 pts. "
    "SL strict sous 78.6% (29262) ou plus loin sous 100% (29225). "
    "SIZE RÉDUITE — divergence VWAP D + saturation pos_14d 97% + amp FAIBLE + veille CPI = quadruple signal de prudence."
)

SYN_CIBLES_RAW = [
    "29311 (50% Day) — pivot médian, à 11 pts au-dessus du prix",
    "29323 (Midnight NY) — résistance proche",
    "29332 (38.2%) — résistance intermédiaire",
    "29398 (0% / Day H) — résistance Pre-NY",
    "Amp. Reco P50 +22 / P75 +31 / P90 +43 pts (cibles modestes lundi calme)",
]

CAT_NEG = [
    ("⚠️", "VWAP D Bear vs direction Pre-NY UP — DIVERGENCE structurelle, signal d'attention"),
    ("📊", "pos_14d 97.1% — marché à 97% du range 14 jours = saturation extrême"),
    ("🔻", "P(expl) 12% — faible probabilité d'expansion aujourd'hui (jour calme attendu)"),
    ("💰", "F&G 67 Greed (-2 vs vendredi 69) — sentiment se tasse, proche extreme greed (75+)"),
    ("📅", "Veille CPI mardi : marché en ATTENTE, catalyseur dominant déjà priced partiellement"),
]

CAT_POS = [
    ("✅", "5 confluences haussières : 15m/4H/D Bull (M) + 4H CHoCH Bull + Liq Sweep YES"),
    ("🚀", "Heritage vendredi : Nasdaq +1.7% à 26247 (record), 6ème semaine consécutive (longest since 2024)"),
    ("📈", "NFP avril 115K BEAT (Goldilocks) digéré, narrative AI/conso solide"),
    ("🎯", "Liq Sweep YES sur 15m — signal retournement haussier confirmé"),
    ("🏆", "Day H 29398 = +426 pts vs vendredi 28972 (continuation rallye nocturne)"),
]

CAT_BIN = [
    ("⚡", "CPI avril MARDI 14h30 Paris — consensus +3.8% YoY (Iran-oil-driven), risque Fed no-cut 2026"),
    ("🔵", "Cisco MERCREDI AMC — baromètre AI infrastructure post-NVDA reporté"),
    ("🛍️", "Walmart + Alibaba JEUDI BMO — thermomètres conso US et Chine"),
    ("🚀", "NVDA MARDI 20 MAI semaine prochaine — catalyseur pivot AI"),
    ("🇮🇷", "Iran/Hormuz : ceasefire toujours fragile (vendredi US a tiré sur 2 tankers iraniens)"),
]

BANDEAU_FALLBACK = (
    "BIAIS HAUSSIÈRE — Pre-NY UP 173 FAIBLE | DIVERGENCE VWAP D Bear ⚠️ | "
    "Saturation pos_14d 97% | F&G 67 Greed | CPI demain wild card | Setup LONG prudent OTE"
)

# ════════════════════════════════════════════════════════════════════════════
#  SECTION 1 — CONTEXTE BIAIS
# ════════════════════════════════════════════════════════════════════════════

CTX_H = (
    "Continuation HAUSSIÈRE prudente — confluences vs divergence",
    "Setup LONG primaire si défense OTE 78.6-61.8% (29262-29291) ou Day L (29225). "
    "5 confluences haussières (15m/4H/D Bull + 4H CHoCH Bull + Liq Sweep YES) MAIS VWAP D Bear "
    "et pos_14d 97.1% = signaux saturation. Trigger maintenu sur cassure 38.2% (29332) avec volume + "
    "CPI demain in-line (<3.7%). Cibles modestes Amp. Reco P50 +22 / P90 +43 pts."
)

CTX_N = (
    "Range étroit pré-CPI — P(expl) 12% confirme",
    "Marché en consolidation pré-CPI mardi : P(expl) 12% signale faible probabilité d'expansion aujourd'hui. "
    "Range probable 29225 (Day L) - 29398 (Day H) avec test possible des extrêmes. "
    "Lundi calme typique veille data macro majeure. Amp. Reco modestes (22-43 pts) confirment l'attente."
)

CTX_B = (
    "Pullback technique sur divergence VWAP D + saturation",
    "Setup SHORT court terme si rejet 38.2% (29332) ou Midnight (29323) + cassure 78.6% (29262). "
    "Probabilité réelle (20%) — VWAP D Bear + pos_14d 97% + F&G proche extreme = trio classique de retournement. "
    "Trigger principal : take-profit pre-CPI massif, ou nouvelle escalade Iran (vendredi US a tiré sur tankers). "
    "Cibles : 29291 (61.8%) → 29262 (78.6%) → 29225 (Day L 100%), invalidation sous 29225."
)

CTX_SOURCES = [
    ("Investing.com",    "ce matin",     "NQ futures -0.16% à 29284, slight pullback après vendredi +2.35%"),
    ("TheStreet",        "vendredi",     "Nasdaq +1.7% à 26247 record, S&P +0.8% à 7399, 6ème semaine consécutive"),
    ("CNBC",             "vendredi",     "Oil close : Brent 101.29 / WTI 95.42, perte hebdo -6%+, US a tiré sur 2 tankers Iran"),
    ("Kiplinger",        "preview",      "CPI avril mardi 12 mai expected +3.8% YoY (Iran-oil-driven), core +2.7%"),
    ("CNN Money",        "à jour",       "F&G 67 Greed (-2 vs vendredi 69), proche extreme greed (75+)"),
    ("CNBC Outlook",     "ce matin",     "Week ahead : CPI is key, Cisco mer, Walmart/Alibaba/AMAT jeu, NVDA 20 mai"),
    ("Indicateur M5",    "13h00 UTC",    "Direction UP, Day H 29398 / L 29224 / 50 29311 / Midnight 29323 / 78.6 29262, prix 29300, VWAP D Bear ⚠️, Liq Sweep 15m YES, pos_14d 97.1%"),
]

# ════════════════════════════════════════════════════════════════════════════
#  SECTION 2 — VOLATILITÉ TF
# ════════════════════════════════════════════════════════════════════════════

H4_VOL_LABEL = "FAIBLE ★★ — Pre-NY 174 pts (lundi calme)"
H4_VOL_INFO  = "Pre-NY UP 173.5 pts FAIBLE | Day H/L = 174 pts | Expansion 15m 99, 1H 99, 4H 845, D 531 | P(expl) 12% (jour calme), pos_14d 97.1% (saturation), Amp. Reco P50 22 / P75 31 / P90 43"

VIX_LABEL = "MODÉRÉ — F&G 67 (-2 vs vendredi 69)"
VIX_INFO  = ("F&G 67 Greed (-2 vs vendredi 69, -2 vs jeudi 69) | F&G a +35 pts vs 1 mois (32→67) | "
             "VIX neutral mais sentiment se tasse | Premier signal d'essoufflement : F&G plafonne entre 67-69 | "
             "Warren Buffett warning évoqué : « Be fearful when others are greedy »")

WTI_LABEL = "STABLE — Brent $101 (post -6% semaine)"
WTI_INFO  = ("Brent close vendredi 101.29 USD, WTI 95.42 USD — perte hebdo -6%+ malgré rebond final | "
             "Vendredi : US a tiré sur 2 tankers iraniens, Iran a tiré missiles UAE — escalade pré-weekend | "
             "Trump insiste : ceasefire toujours en place malgré violations multiples | "
             "Memo 14-point en cours mais Trump exprime doute sur acceptation Iran ('big assumption') | "
             "Forecasts : Goldman Brent avg >100 USD 2026 si Hormuz reste fermé")

# ════════════════════════════════════════════════════════════════════════════
#  SECTION 3 — NEWS (min 10, 4+ angles distincts)
# ════════════════════════════════════════════════════════════════════════════

NEWS = [
    ("✓ vendredi",   "Nasdaq close",         5, "+1.7% à 26247 (Composite record), 6ème semaine consécutive longest since 2024",  "RECORD"),
    ("✓ vendredi",   "S&P 500 close",        4, "+0.8% à 7399, NFP 115K BEAT a porté le marché malgré tirs Iran tankers",         "FORT"),
    ("✓ ce matin",   "NQ Futures",           3, "-0.16% à 29284 — slight pullback post-rallye, attente CPI demain",               "INFO"),
    ("✓ vendredi",   "US/Iran",              4, "US a tiré sur 2 tankers iraniens trying to evade blockade, Iran missiles UAE",  "RISQUE"),
    ("✓ vendredi",   "Brent/WTI",            3, "Close Brent 101.29 / WTI 95.42, perte hebdo -6%+ malgré rebond final",          "MODÉRÉ"),
    ("Mar 12 14h30", "CPI avril",            5, "Consensus headline +3.8% YoY (Iran-oil-driven), core +2.7% — wild card semaine", "RISQUE"),
    ("Mer 13 22h",   "Cisco AMC",            4, "EPS $1.04 (+8.3%), Rev $15.6B (+10%) attendu — baromètre AI infrastructure",     "FORT"),
    ("Jeu 14 BMO",   "Walmart + Alibaba",    5, "Thermomètres conso US (tariffs) et Chine (geopol) lendemain CPI",                "FORT"),
    ("Jeu 14 22h",   "Applied Materials",    4, "Semiconductor capex, indicateur cycle AI post-NVDA reporté",                     "MODÉRÉ"),
    ("20 mai prox.", "NVDA Q1",              5, "Catalyseur pivot AI semaine prochaine, focus datacenter post-AMD beat",          "RISQUE"),
    ("Récent",       "Iren-NVDA partnership",3, "Multi-year AI deal annoncé vendredi, Iren +50% premarket",                       "FORT"),
    ("Récent",       "BoA forecast",         3, "Push first Fed cut to H2 2027 si CPI persistant (oil-driven inflation)",         "RISQUE"),
]

# ════════════════════════════════════════════════════════════════════════════
#  SECTION 5 — EARNINGS (utilisé en fallback uniquement, image 5A active)
# ════════════════════════════════════════════════════════════════════════════

EARNINGS_TITRE = "5A / EARNINGS Q1 2026 — SEMAINE 11-15 MAI"

EARNINGS = [
    ("★ HUYA",  "Streaming","AMC ce soir",        "Gaming livestream Chine"),
    ("★ SE",    "Tech",     "AMC ce soir",        "Sea Ltd : Shopee + Garena SE Asia"),
    ("★ UAA",   "Conso",    "BMO mardi",          "Under Armour, marges + tariffs"),
    ("★ JD",    "Tech",     "BMO mercredi",       "JD.com e-commerce Chine"),
    ("★ CSCO",  "Tech",     "AMC mercredi",       "Cisco EPS $1.04 (+8.3%), Rev +10%, AI infra"),
    ("★ TME",   "Streaming","AMC mercredi",       "Tencent Music subs Chine"),
    ("★ BABA",  "Tech",     "BMO jeudi",          "Alibaba e-commerce + cloud + AI Chine"),
    ("★ WMT",   "Conso",    "BMO jeudi",          "Walmart conso US, baromètre tariffs"),
    ("★ AMAT",  "Semi",     "AMC jeudi",          "Applied Materials, capex semiconductor"),
    ("★ DKS",   "Conso",    "BMO vendredi",       "Dick's Sporting Goods, retail loisirs"),
    ("✓ ABNB",  "Tech",     "Beat 8 mai",         "Heritage : rev 2.7B (+18%), guidance raised"),
    ("★ NVDA",  "Semi",     "20 mai prochain",    "Catalyseur clé semaine suivante"),
]

# ════════════════════════════════════════════════════════════════════════════
#  SECTION 6A — H4
# ════════════════════════════════════════════════════════════════════════════

H4_STRUCT = [
    "Multi-TF aligné HAUSSIÈRE : 15m Bull (M) + 4H Bull (M) + 4H CHoCH Bull + D Bull (M) + Liq Sweep YES = 5 confluences.",
    "MAIS divergence majeure : VWAP D Bear vs direction Pre-NY UP — premier signal d'attention structurel.",
    "1H Trend ? indéterminé — transition possible vers nouveau cycle court terme.",
    "Heritage vendredi : Nasdaq +1.7% à 26247 (record), Day H 29398 = +426 pts vs vendredi 28972.",
    "Lundi : Pre-NY UP FAIBLE 173 pts, retracement modeste, prix entre 50% et 61.8%.",
    "JCO Directional Day : pos_14d 97.1% (saturation extrême), P(expl) 12% (lundi calme attendu), Score 0.",
]

H4_POS = ("Prix 29300.32 entre 50% (29311.44) et 61.8% (29290.97) — retracement ~57% du Pre-NY swing modeste. "
          "Sous Midnight NY (29323) à -23 pts, sous Day H (29398) à -98 pts. Position OTE haute.")

H4_RES = [
    "29311 (50% Day) — pivot médian, à 11 pts au-dessus",
    "29323 (Midnight NY) — résistance proche, double avec 50%",
    "29332 (38.2%) — résistance intermédiaire",
    "29398 (0% / Day H) — résistance Pre-NY",
]

H4_SUP = [
    "29291 (61.8%) — bottom OTE, à 9 pts sous le prix",
    "29262 (78.6%) — top OTE, support majeur, SL serré",
    "29225 (100% / Day L) — invalidation HAUSSIÈRE",
    "Vendredi 28972 (heritage Day H) — support HTF profond",
]

H4_HAUS = ("Cassure 38.2% (29332) avec volume + CPI demain in-line (<3.7%) = continuation rallye, "
           "cible Day H (29398) puis ext modestes P50 +22 à P90 +43 pts. Soutenu par 5 confluences.")
H4_RANGE = ("Consolidation 29225-29398 jusqu'à CPI mardi 14h30. Lundi calme typique veille data macro, "
            "P(expl) 12% confirme l'attente.")
H4_BAIS = ("Rejet 38.2%/Midnight (29323-29332) + cassure 78.6% (29262) = pullback technique. "
           "Cibles 29225 (Day L) → 28972 (heritage). Probabilité réelle 20% via divergence VWAP D + saturation.")

# ════════════════════════════════════════════════════════════════════════════
#  SECTION 6B — DAILY
# ════════════════════════════════════════════════════════════════════════════

D1_STRUCT = [
    "Daily Bull (M) intact mais VWAP D BEAR — première divergence structurelle après semaine de hausse.",
    "Mai accumule un rallye historique : Day L lundi 4 mai 27662 → vendredi 28972 = +1310 pts en 5 jours.",
    "Aujourd'hui Day H 29398 = +426 pts vs vendredi (continuation overnight).",
    "Bougie Daily du jour : consolidation modeste post-rallye, pos_14d 97.1% saturation extrême.",
    "Pattern : 6ème semaine consécutive de hausse (longest since 2024), F&G plafonne 67-69 (proche extreme).",
]

D1_MACRO = [
    "Catalyseurs binaires DE LA SEMAINE :",
    "- Mardi 12 mai 14h30 Paris : CPI avril (consensus +3.8% YoY, Iran-oil-driven)",
    "- Mercredi 13 mai AMC : Cisco (AI infrastructure)",
    "- Jeudi 14 mai BMO : Walmart + Alibaba (conso US/Chine)",
    "- Jeudi 14 mai AMC : Applied Materials (semi capex)",
    "Géopolitique : Iran/Hormuz fragile, US a tiré sur 2 tankers iraniens vendredi",
    "Énergie : Brent 101.29 / WTI 95.42 (perte hebdo -6%+ malgré rebond), Goldman Brent avg >100 USD 2026",
    "AI narrative : NVDA 20 mai = catalyseur pivot, Iren-NVDA deal annoncé vendredi (+50%)",
    "Macro : BoA push first Fed cut H2 2027 si CPI persistant — forecasts hawkish",
    "Sentiment : F&G 67 (proche extreme 75+), Warren Buffett warning évoqué dans presse",
]

D1_HAUS  = "CPI in-line (<3.7%) + Cisco beat + Walmart beat - continuation rallye ATH new highs"
D1_RANGE = "Consolidation 29000-29400 digestion 6 semaines de hausse + attente CPI/earnings"
D1_BAIS  = "CPI choc (>4%) hawkish OU Iran reescalation OU take-profit massif F&G extreme - pullback 28500"

# ════════════════════════════════════════════════════════════════════════════
#  SECTION 6C — M5
# ════════════════════════════════════════════════════════════════════════════

M5_STRUCT = [
    "Pre-NY UP 173.5 pts FAIBLE — décélération nette après vendredi +2.35% Nasdaq, swing 29225 → 29398.",
    "Direction JCO HAUSSIÈRE confirmée par dashboard + label 0% en HAUT (29398).",
    "VWAP D Bear ⚠️ — DIVERGENCE majeure avec direction Pre-NY UP, premier signal de fragilité.",
    "Mode Dynamique (peut bouger sur news Iran ou positionnement pré-CPI).",
    "Position actuelle 29300.32 entre 50% (29311) et 61.8% (29291) — retracement ~57%.",
    "Volume modeste lundi pré-CPI, JCO Directional Day : pos_14d 97.1% saturation, P(expl) 12% jour calme.",
]

M5_BIAIS = [
    "HAUSSIÈRE confirmée par 5 confluences (15m/4H/D Bull + 4H CHoCH Bull + Liq Sweep YES).",
    "MAIS DIVERGENCE VWAP D Bear ⚠️ + pos_14d 97% saturation = signaux d'attention forts.",
    "Setup principal LONG : entrée pullback OTE 78.6-61.8% (29262-29291) ou Day L (29225).",
    "Scaling possible 50%/Midnight (29311-29323) si pullback rapide — actuellement très proche du prix.",
    "Cibles LONG : 29332 (38.2%) → 29398 (Day H) → ext P50 +22 / P75 +31 / P90 +43 pts (cibles modestes).",
    "SL strict : sous 78.6% (29262) ou plus loin sous 100% (29225).",
    "Setup ALT SHORT (20%) : rejet 38.2%/Midnight + cassure 78.6% sur take-profit pré-CPI ou Iran news.",
    "Size RÉDUITE : divergence VWAP D + saturation pos_14d 97% + amp FAIBLE + veille CPI = quadruple prudence.",
]

# ════════════════════════════════════════════════════════════════════════════
#  SECTION 7 — SYNTHÈSE FINALE
# ════════════════════════════════════════════════════════════════════════════

SYN_HAUS_TRIG  = "Cassure 38.2% (29332) avec volume + CPI demain in-line (<3.7%)"
SYN_HAUS_CIBLE = "29398 (Day H) → ext Amp. Reco P50 +22 / P75 +31 / P90 +43 pts"
SYN_RANGE_TRIG  = "Consolidation 29225-29398 jusqu'à CPI mardi 14h30"
SYN_RANGE_CIBLE = "29225-29398 (zone Day H/L)"
SYN_BAIS_TRIG  = "Rejet 38.2%/Midnight (29323-29332) + cassure 78.6% (29262)"
SYN_BAIS_CIBLE = "29291 (61.8%) → 29262 (78.6%) → 29225 (Day L) → 28972 (heritage vendredi)"

SYNTHESE = (
    "Direction HAUSSIÈRE confirmée par dashboard JCO Direction Pre-NY UP ▲ + label 0% en HAUT (29398) + "
    "5 confluences (15m/4H/D Bull (M) + 4H CHoCH Bull + Liq Sweep YES). MAIS premier signal d'attention "
    "structurel : DIVERGENCE VWAP D Bear vs Pre-NY UP. JCO Directional Day révèle saturation extrême : "
    "pos_14d 97.1% (marché à 97% du range 14 jours), P(expl) 12% (jour calme attendu), Score 0 État Orange "
    "moyen. Amplitude Pre-NY 173.5 pts FAIBLE confirme l'attente. Catalyseurs négatifs : VWAP D Bear "
    "(divergence), pos_14d 97% (saturation), F&G 67 (-2 vs vendredi 69, proche extreme), veille CPI mardi "
    "wild card, Iran fragile (US a tiré sur 2 tankers iraniens vendredi). Catalyseurs positifs : 5 "
    "confluences haussières, heritage vendredi (Nasdaq +1.7% à 26247 record, 6ème semaine consécutive), "
    "NFP avril 115K BEAT digéré, Liq Sweep YES sur 15m signal retournement, Day H 29398 = +426 pts vs "
    "vendredi 28972. Setup PRIMAIRE LONG prudent : entrée pullback OTE 78.6-61.8% (29262-29291) ou Day L "
    "(29225). Scaling 50%/Midnight (29311-29323) si pullback rapide. Cibles : 29332 (38.2%) → 29398 (Day H) "
    "→ ext modestes Amp. Reco P50 +22 / P75 +31 / P90 +43 pts. SL strict sous 78.6% (29262). Setup ALT "
    "SHORT (20% probabilité réelle) : rejet 38.2%/Midnight + cassure 78.6% sur take-profit pré-CPI ou Iran "
    "news. Catalyseurs BINARY semaine : CPI avril MARDI 14h30 (consensus +3.8% YoY, risque Fed no-cut 2026 "
    "si choc), Cisco mer AMC, Walmart+Alibaba+AMAT jeudi, NVDA 20 mai pivot AI. Gestion risque : SIZE "
    "RÉDUITE (quadruple prudence : divergence VWAP D + saturation pos_14d + amp FAIBLE + veille CPI), "
    "monitoring news Iran intra-day, ne pas tenir position au-dessus 21h45 Paris. Lecture sentiment : "
    "F&G plafonne 67-69 = premier signal d'essoufflement, Warren Buffett warning évoqué. VWAP D Bear = "
    "à surveiller — si VWAP D bascule Bull, signal de continuation forte ; si reste Bear sur cassure 78.6%, "
    "confirmation pullback technique. Lundi de positionnement, vrai catalyseur = CPI demain."
)

# Section 7 — bullets synthétiques (mode recommandé, prioritaire sur SYNTHESE)
# Liste de tuples (emoji, label, texte). Vide → fallback paragraphe SYNTHESE.
# Convention : 5-6 bullets max pour rester lisible. Emoji choisi selon contenu :
#   🟢/🔴 direction, ⚠️ alerte/divergence, 🎯 setup primaire, 🔴 setup ALT,
#   ⚡ catalyseur, 🛡️ risque, 📅 timing, 💡 lecture, etc.
SYNTHESE_BULLETS = [
    ("🟢", "Direction HAUSSIÈRE confirmée",
     "Pre-NY UP 173 pts FAIBLE (dashboard JCO + label 0% en HAUT 29398)"),
    ("⚠️", "Divergence d'attention",
     "5 confluences ↑ (15m/4H/D Bull + Liq Sweep YES) MAIS VWAP D Bear + pos_14d 97% saturation + P(expl) 12%"),
    ("🎯", "Setup primaire LONG prudent",
     "entrée OTE 29262-29291 (pullback) ou scaling 29311-29323 si rapide. SL strict <29262. Cibles modestes 29398 → +22/+43 pts"),
    ("🔴", "Setup ALT SHORT (20%)",
     "rejet 38.2%/Midnight + cassure 78.6% sur take-profit pré-CPI ou news Iran"),
    ("⚡", "Wild card semaine",
     "CPI mardi 14h30 (+3.8% YoY consensus), Cisco mer AMC, Walmart+Alibaba+AMAT jeu, NVDA 20 mai"),
    ("🛡️", "Gestion risque",
     "SIZE RÉDUITE (quadruple prudence), watch VWAP D + Iran intra-day, close max 21h45 Paris"),
]


# ════════════════════════════════════════════════════════════════════════════
#  ════════════════════════ LOGIQUE COMMUNE ════════════════════════════════
# ════════════════════════════════════════════════════════════════════════════

def compute_fibo(direction, day_high, day_low):
    amp = day_high - day_low
    out = {}
    for pct in (38.2, 50.0, 61.8, 78.6):
        if direction == "HAUSSIÈRE":
            out[pct] = round(day_high - amp * pct / 100, 2)
        else:
            out[pct] = round(day_low + amp * pct / 100, 2)
    return out


def fmt_fibo_arg(fibo):
    return ",".join(f"{k}:{int(round(v))}" for k, v in fibo.items())


def cat_to_string(cat_list):
    return " § ".join(f"{icon}|{txt}" for icon, txt in cat_list)


def news_to_string(news_list):
    return " § ".join(
        f"{heure}|{src}|{etoiles}|{detail}|{label}"
        for (heure, src, etoiles, detail, label) in news_list
    )


def earnings_to_string(earnings_list):
    return " § ".join(
        f"{soc}|{sec}|{res}|{note}"
        for (soc, sec, res, note) in earnings_list
    )


def sources_to_string(sources_list):
    return " § ".join(f"{s}|{h}|{i}" for (s, h, i) in sources_list)


def fg_history_to_string(history):
    return ",".join(f"{lbl}:{score}:{zone}" for (lbl, score, zone) in history)


def week_synthese_to_string(week_list):
    return " § ".join(f"{lbl}|{txt}" for (lbl, txt) in week_list)


def synthese_bullets_to_string(bullets_list):
    """Liste [(emoji, label, texte), ...] → 'emoji|label|texte § emoji|label|texte § ...'."""
    return " § ".join(f"{emoji}|{label}|{texte}" for (emoji, label, texte) in bullets_list)


def lines_to_br(lines):
    return "<br/>".join(lines)


def list_to_semicol(items):
    return " ; ".join(items)


def ctx_arg(ctx_tuple, proba_pct):
    return f"{proba_pct}%:{ctx_tuple[0]}:{ctx_tuple[1]}"


def validate():
    assert DIRECTION in ("HAUSSIÈRE", "BAISSIÈRE"), f"DIRECTION invalide: {DIRECTION!r}"
    assert DAY_HIGH > DAY_LOW, f"DAY_HIGH ({DAY_HIGH}) <= DAY_LOW ({DAY_LOW})"
    s = sum(PROBAS.values())
    assert s == 100, f"PROBAS doit sommer à 100, actuellement {s}"
    assert len(NEWS) >= 10, f"NEWS doit contenir min 10 entrées, actuellement {len(NEWS)}"
    assert len(EARNINGS) >= 10, f"EARNINGS doit contenir min 10 entrées, actuellement {len(EARNINGS)}"
    assert len(CTX_SOURCES) >= 5, f"CTX_SOURCES min 5, actuellement {len(CTX_SOURCES)}"
    assert any("Indicateur M5" in s[0] for s in CTX_SOURCES), \
        "CTX_SOURCES doit inclure une ligne 'Indicateur M5'"
    assert len(CAT_NEG) >= 5, f"CAT_NEG min 5, actuellement {len(CAT_NEG)}"
    assert len(CAT_POS) >= 5, f"CAT_POS min 5, actuellement {len(CAT_POS)}"


def main():
    validate()

    fibo = compute_fibo(DIRECTION, DAY_HIGH, DAY_LOW)
    cibles_str = " → ".join(SYN_CIBLES_RAW) if SYN_CIBLES_RAW else \
        f"{int(fibo[50.0])} (50%) → {int(MIDNIGHT_NY)} (Midnight) → {int(DAY_HIGH)} (Day H)"

    skill = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    out   = os.path.join(skill, "outputs")
    py    = os.path.join(skill, "scripts", "generate_pdf.py")

    args = [
        sys.executable, py,
        "--output_dir", out, "--work_dir", out,
        "--chart_m5", os.path.join(out, "chart_m5.png"),
        "--chart_h4", os.path.join(out, "chart_h4.png"),
        "--chart_d1", os.path.join(out, "chart_d1.png"),
        "--date", DATE, "--date_file", DATE_FILE, "--heure", HEURE,
        "--day_high", str(DAY_HIGH), "--day_low", str(DAY_LOW),
        "--day_open", str(DAY_OPEN), "--price_now", str(PRICE_NOW),
        "--direction", DIRECTION,
        "--fibo", fmt_fibo_arg(fibo),
        "--midnight", str(int(MIDNIGHT_NY)),
        "--syn_biais", SYN_BIAIS,
        "--syn_setup", SYN_SETUP,
        "--syn_cibles", cibles_str,
        "--syn_cat_neg", cat_to_string(CAT_NEG),
        "--syn_cat_pos", cat_to_string(CAT_POS),
        "--syn_cat_binary", cat_to_string(CAT_BIN),
        "--bandeau", BANDEAU_FALLBACK,
        "--ctx_h", ctx_arg(CTX_H, PROBAS["haus"]),
        "--ctx_n", ctx_arg(CTX_N, PROBAS["range"]),
        "--ctx_b", ctx_arg(CTX_B, PROBAS["bais"]),
        "--ctx_sources", sources_to_string(CTX_SOURCES),
        "--news", news_to_string(NEWS),
        "--earnings", earnings_to_string(EARNINGS),
        "--earnings_titre", EARNINGS_TITRE,
        "--earnings_image", EARNINGS_IMAGE_PATH,
        "--week_synthese", week_synthese_to_string(WEEK_SYNTHESE),
        "--week_synthese_titre", WEEK_SYNTHESE_TITRE,
        "--h4_vol_label", H4_VOL_LABEL, "--h4_vol_info", H4_VOL_INFO,
        "--vix_label", VIX_LABEL, "--vix_info", VIX_INFO,
        "--wti_label", WTI_LABEL, "--wti_info", WTI_INFO,
        "--h4_struct", lines_to_br(H4_STRUCT),
        "--h4_pos", H4_POS,
        "--h4_res", list_to_semicol(H4_RES),
        "--h4_sup", list_to_semicol(H4_SUP),
        "--h4_haus", H4_HAUS, "--h4_haus_p", f"{PROBAS['haus']}%",
        "--h4_range", H4_RANGE, "--h4_range_p", f"{PROBAS['range']}%",
        "--h4_bais", H4_BAIS, "--h4_bais_p", f"{PROBAS['bais']}%",
        "--d1_struct", lines_to_br(D1_STRUCT),
        "--d1_macro",  lines_to_br(D1_MACRO),
        "--d1_haus", D1_HAUS, "--d1_haus_p", f"{PROBAS['haus']}%",
        "--d1_range", D1_RANGE, "--d1_range_p", f"{PROBAS['range']}%",
        "--d1_bais", D1_BAIS, "--d1_bais_p", f"{PROBAS['bais']}%",
        "--m5_struct", lines_to_br(M5_STRUCT),
        "--m5_biais", lines_to_br(M5_BIAIS),
        "--syn_haus_trig", SYN_HAUS_TRIG, "--syn_haus_cible", SYN_HAUS_CIBLE, "--syn_haus_p", f"{PROBAS['haus']}%",
        "--syn_range_trig", SYN_RANGE_TRIG, "--syn_range_cible", SYN_RANGE_CIBLE, "--syn_range_p", f"{PROBAS['range']}%",
        "--syn_bais_trig", SYN_BAIS_TRIG, "--syn_bais_cible", SYN_BAIS_CIBLE, "--syn_bais_p", f"{PROBAS['bais']}%",
        "--fg_score", str(FG_SCORE), "--fg_zone", FG_ZONE,
        "--fg_history", fg_history_to_string(FG_HISTORY),
        "--synthese", SYNTHESE,
        "--synthese_bullets", synthese_bullets_to_string(SYNTHESE_BULLETS),
    ]

    env = os.environ.copy()
    env["PYTHONIOENCODING"] = "utf-8"
    result = subprocess.run(args, env=env, capture_output=True, text=True)
    print(result.stdout, end="")
    if result.returncode != 0:
        print("STDERR:", result.stderr, file=sys.stderr)
    return result.returncode


if __name__ == "__main__":
    sys.exit(main())
