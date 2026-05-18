"""
Template wrapper pour generate_pdf.py — analyse NQ quotidienne.

USAGE :
  1. Remplir le bloc « DONNÉES DU JOUR » ci-dessous (~15 valeurs)
  2. Remplir le bloc « BLOCS NARRATIFS » (syn_*, h4_*, d1_*, m5_*, synthese)
  3. python skills/nq-analyse-quotidienne/scripts/run_pdf.py
"""

import json
import os
import subprocess
import sys
from datetime import datetime, timezone, date


# ════════════════════════════════════════════════════════════════════════════
#  HELPER — Auto-calcul SOMME_AMP_5J pour bloc 2B (depuis 18 mai 2026)
# ════════════════════════════════════════════════════════════════════════════

def compute_somme_amp_5j(h1_bars_path=None, today=None):
    """Calcule la somme des amplitudes (high-low) des sessions NY AM 15h30-22h Paris
    sur les 5 derniers jours ouvrés (excluant aujourd'hui).

    Lit le fichier nq_h1_bars.json (300 bars H1, créé par le pipeline /analyse-nq).
    Filtre les heures UTC 13h-19h (= 15h-21h Paris en heure d'été, approxime 15h30-22h).

    Retourne 0.0 en cas d'erreur (fallback ancienne formule FIBO_COEFF × amp_ny).
    """
    if h1_bars_path is None:
        # Chemin par défaut : racine du repo claudeverstradingview
        repo = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
        repo = os.path.dirname(repo)  # remonte de scripts/ → skill/ → skills/ → repo
        h1_bars_path = os.path.join(repo, "nq_h1_bars.json")

    if not os.path.exists(h1_bars_path):
        return 0.0

    if today is None:
        today = date.today()

    try:
        with open(h1_bars_path, "r", encoding="utf-8") as fh:
            bars = json.load(fh).get("bars", [])
        if not bars:
            return 0.0

        # Filtrer sessions NY AM : UTC 13h-19h inclus (= 15h-21h Paris été)
        # NB: en hiver Paris=UTC+1, donc 15h Paris = 14h UTC → utiliser 14h-20h ?
        # On approxime 13-19 UTC qui couvre la majorité du NY AM RTH dans les 2 cas.
        sessions = {}
        for b in bars:
            ts = datetime.fromtimestamp(b["time"], tz=timezone.utc)
            if 13 <= ts.hour < 20:
                d = ts.date()
                sessions.setdefault(d, []).append(b)

        # 5 derniers jours ouvrés AVANT aujourd'hui
        weekday_dates = sorted([d for d in sessions.keys()
                                if d < today and d.weekday() < 5])
        if len(weekday_dates) < 5:
            return 0.0  # pas assez de jours, fallback
        last_5 = weekday_dates[-5:]

        total = 0.0
        for d in last_5:
            day_bars = sessions[d]
            high = max(b["high"] for b in day_bars)
            low  = min(b["low"]  for b in day_bars)
            total += (high - low)

        return round(total, 2)
    except Exception:
        return 0.0


# ════════════════════════════════════════════════════════════════════════════
#  DONNÉES DU JOUR — à remplir
# ════════════════════════════════════════════════════════════════════════════

DATE        = "15 Mai 2026"
DATE_FILE   = "15mai2026"
HEURE       = "15h00"

DIRECTION   = "BAISSIÈRE"          # depuis dashboard JCO Direction Pre-NY DOWN ▼
DAY_HIGH    = 29731.94             # = 100% (extrémité ANCIENNE en BAISSIÈRE)
DAY_LOW     = 29141.82             # = 0% (extrémité RÉCENTE confirme BAISSIÈRE)
DAY_OPEN    = 29562.69             # Midnight NY proxy
PRICE_NOW   = 29180.57
MIDNIGHT_NY = 29562.69
PRE_NY_AMP  = 590.1
PRE_NY_QUAL = "FORTE"
PRE_NY_MODE = "Dynamique"

# Bloc 2B — Nouvelle formule (18 mai 2026)
# Auto-calculé depuis nq_h1_bars.json (5 dernières sessions NY AM 15h30-22h Paris)
# Override manuel possible : SOMME_AMP_5J = 1234.5  # valeur en points
# Si = 0 (auto échoue ou fichier absent) → fallback ancienne formule FIBO_COEFF × amp_ny
SOMME_AMP_5J = compute_somme_amp_5j()

# Probabilités scénarios (somme = 100)
PROBAS = {"haus": 25, "range": 25, "bais": 50}

# Fear & Greed
FG_SCORE = 58
FG_ZONE  = "Greed"
FG_HISTORY = [
    ("Aujourd hui", 58, "Greed"),
    ("Veille",      66, "Greed"),
    ("1 sem.",      69, "Greed"),
    ("1 mois",      48, "Neutral"),
]

# Bloc 5A — Image earnings (skill earnings-nasdaq, semaine 11-15 mai)
EARNINGS_IMAGE_PATH = r"C:\Users\jcornier\claudeverstradingview\skills\earnings-nasdaq\outputs\earnings_11_15_mai_2026_p1.png"

# Bloc 5B — Synthèse semaine jour-par-jour (convention narrative causale)
WEEK_SYNTHESE = [
    ("Lundi 11",
     "Pre-NY UP 173 pts FAIBLE attentiste, divergence VWAP D Bear (avertissement précoce). pos_14d 97% saturation extrême.\n"
     "→ La divergence VWAP D Bear lundi était le signal avant-coureur — confirmée mardi par CPI hot."),
    ("Mardi 12",
     "CPI HOT BEAT (Headline +3.8% vs 3.7%, Core +2.8% vs 2.7%). Pre-NY DOWN 342 FORTE, 1ère rupture après 5j UP.\n"
     "→ Énergie +3.8% MoM = direct Iran/oil shock — réveil hawkish Fed (no-cut 2026), pullback technique sur 6 sem hausse."),
    ("Mercredi 13",
     "REBOND Pre-NY UP 390 FORTE post-CPI. Cisco AMC BEAT MAJEUR : Rev $15.8B record, AI orders Q3 $2.1B, FY26 AI raised à $9B (vs $5B).\n"
     "→ Cisco a revalidé le narrative AI infra — illusion temporaire que le pullback CPI serait court."),
    ("Jeudi 14",
     "Pre-NY DOWN 244 MODÉRÉE — profit-taking post-Cisco. Walmart BEAT (Rev $172.5B +4%), AMAT BEAT AMC (EPS $2.86 vs $2.66).\n"
     "→ Triple binaire validé positivement MAIS marché reste en BAISSIÈRE : signe que la rotation est plus profonde que les beats individuels."),
    ("Vendredi 15",
     "Pre-NY DOWN 590 FORTE — gros come back. Trump/Xi summit échec sans breakthrough majeur, tech rotation : Intel -4%, AMD/Micron -3%, NVDA -2%. NQ futures -1.6%. pos_14d 78% (vs 96% jeu).\n"
     "→ Clôture de semaine en RUPTURE STRUCTURELLE — la combinaison CPI hot + Trump/Xi échec + profit-taking pré-NVDA enfonce le narrative AI Bull. NVDA mardi 20 mai = juge de paix unique."),
]
WEEK_SYNTHESE_TITRE = "5B / SYNTHÈSE DE LA SEMAINE — 11 AU 15 MAI"

# ════════════════════════════════════════════════════════════════════════════
#  SYNTHÈSE ENRICHIE PAGE 1
# ════════════════════════════════════════════════════════════════════════════

SYN_BIAIS = (
    "BAISSIÈRE FORTE confirmée par dashboard JCO Pre-NY DOWN ▼ <b>590 pts FORTE</b> (gros come back vs 244 hier) + "
    "label 0% en BAS (29142) + 1H Bear (M) + <b>VWAP D Bear (4ème jour)</b>. Catalyseur dominant : <b>échec sommet "
    "Trump/Xi</b> sans breakthrough — tech rotation profit-taking pré-NVDA (Intel -4%, AMD/Micron -3%, NVDA -2%). "
    "pos_14d <b>78.3%</b> (vs 95.9% hier) = la rotation structurelle s'installe vraiment."
)

SYN_SETUP = (
    "<b>SHORT</b> primaire au DOUBLE OBSTACLE Midnight NY (29563) ≈ 61.8% (29506) — résistance OTE haute. "
    "Scaling possible 50% (29437) ou 38.2% (29367) sur rebond rapide. "
    "Cibles SOLIDES (Amp. Reco) : 0% (29142, à -39 pts) → ext P50 -81 / P75 -104 / P90 -165 pts. "
    "SL strict au-dessus 78.6% (29606) ou plus loin sous 100% (29732). "
    "SIZE NORMALE — amp Pre-NY FORTE permet exécution propre, mais vendredi pré-weekend = take-profit AMC obligatoire."
)

SYN_CIBLES_RAW = [
    "29142 (0% / Day L) — cible immédiate, à seulement -39 pts",
    "Extensions Pre-NY DOWN : 29061 (P50, -81) / 29038 (P75, -104) / 28977 (P90, -165 pts)",
    "Soutien HTF profond : 28972 vendredi 8 mai (heritage Day H)",
    "ATTENTION : HTF Bull (4H+D) intact = pullback technique CONTINUATION mais limite drawdown LT",
]

CAT_NEG = [
    ("📉", "Direction Pre-NY DOWN 590 pts FORTE — RUPTURE structurelle confirmée"),
    ("⚠️", "Trump/Xi summit ÉCHEC sans breakthrough — tech rotation profit-taking"),
    ("🔻", "Tech sector weakness : Intel -4%, AMD -3%, Micron -3%, NVDA -2% premarket"),
    ("📊", "pos_14d 78.3% (vs 95.9% hier) — rotation structurelle s'installe (-18 pts en 24h)"),
    ("⛔", "VWAP D Bear 4ème jour consécutif — divergence devenue rotation"),
    ("📅", "US Treasury yields rise = hawkish, pression supplémentaire sur tech valuations"),
]

CAT_POS = [
    ("✅", "Heritage tech beats : Cisco (Rev $15.8B record + AI $9B raised) + AMAT (EPS $2.86 vs $2.66)"),
    ("📈", "Walmart BEAT hier : Rev $172.5B (+4%), AI supply chain validé — conso résiliente"),
    ("🚀", "HTF Bull intact : 4H + D Bull (M) — momentum LT préservé malgré pullback"),
    ("💚", "F&G 58 Greed (-8 vs hier 66) mais reste en zone Greed (pas encore Fear)"),
    ("🎯", "Amp. Reco solides : P50 -81 / P75 -104 / P90 -165 pts = setup SHORT à fort potentiel"),
]

CAT_BIN = [
    ("🇨🇳", "Trump/Xi summit échec — pas de policy breakthrough, monitoring suite"),
    ("⚡", "NVDA Q1 mardi 20 mai = catalyseur PIVOT AI : EPS $1.76, implied ±3.32%"),
    ("🛒", "Dick's Sporting Goods BMO ce matin (digestion semaine, pas de catalyseur majeur)"),
    ("🇮🇷", "Iran/Hormuz : ceasefire fragile, oil shock structurel persiste"),
    ("📊", "Take-profit AMC pré-weekend = volatilité aftermarket attendue"),
]

BANDEAU_FALLBACK = (
    "BIAIS BAISSIÈRE FORTE — Pre-NY DOWN 590 (RUPTURE structurelle) | Trump/Xi summit échec | "
    "pos_14d 78% (-18 pts) | VWAP D Bear 4j | Setup SHORT DOUBLE OBSTACLE 29506-29563 | F&G 58 (-8)"
)

# ════════════════════════════════════════════════════════════════════════════
#  SECTION 1 — CONTEXTE BIAIS
# ════════════════════════════════════════════════════════════════════════════

CTX_H = (
    "Rebond technique HTF Bull intact (peu probable)",
    "Setup LONG seulement si reclaim 78.6% (29606) avec volume + cassure 100% (29732) — invalidation BAISSIÈRE "
    "complète. Probabilité limitée vu rupture structurelle (pos_14d -18 pts) + Trump/Xi échec + tech rotation. "
    "Trigger : breakthrough Trump/Xi tardif, dip-buying massif sur HTF 4H/D Bull. Cibles modestes vs setup SHORT préféré."
)

CTX_N = (
    "Range serré pré-weekend, take-profit AMC",
    "Vendredi pré-weekend après gros pullback : prise de bénéfices probable côté SHORT court terme. "
    "Range probable 29142-29606 (Day L à 78.6%) avec test possible des extrêmes. "
    "Volume modéré, prochain catalyseur NVDA mardi 20 mai (semaine prochaine)."
)

CTX_B = (
    "Continuation Pre-NY DOWN sur rupture structurelle",
    "Setup SHORT primaire au DOUBLE OBSTACLE Midnight (29563) ≈ 61.8% (29506) — résistance OTE haute. "
    "Aligné dashboard + 1H Bear + VWAP D Bear (4j) + Trump/Xi échec + tech rotation. "
    "Trigger principal : rebond technique vers OTE puis rejet, ou nouvelle escalation géopol Chine. "
    "Cibles SOLIDES : Day L (29142, à -39 pts) → ext Amp. Reco P50 -81 à P90 -165 pts."
)

CTX_SOURCES = [
    ("CNBC",             "ce matin",     "S&P futures -1.2%, Nasdaq -1.6% sur Trump/Xi échec, tech rotation"),
    ("Yahoo Finance",    "ce matin",     "Tech sector weakness : Intel -4%, AMD -3%, Micron -3%, NVDA -2%"),
    ("Yahoo/AMAT IR",    "hier 22h",     "AMAT BEAT AMC : EPS $2.86 (vs $2.66), Rev $7.91B (vs $7.65B), +2% AMC"),
    ("Yahoo Finance",    "preview",      "NVDA Q1 mardi 20 mai : EPS $1.76, implied ±3.32% — pivot AI"),
    ("Schwab",           "ce matin",     "Early gains follow Retail Sales, Cisco, China trip — sentiment cautious"),
    ("CNN Money",        "à jour",       "F&G 58 Greed (-8 vs hier 66) — premier vrai signal de bascule sentiment"),
    ("Indicateur M5",    "13h00 UTC",    "Direction DOWN, Day H 29732 / L 29142 / Midnight 29563 / 61.8 29506 / 78.6 29606, prix 29181, VWAP D Bear (4j) ⚠️, pos_14d 78% (vs 96% hier)"),
]

# ════════════════════════════════════════════════════════════════════════════
#  SECTION 2 — VOLATILITÉ TF
# ════════════════════════════════════════════════════════════════════════════

H4_VOL_LABEL = "FORTE ★★★★ — Pre-NY 590 pts (gros come back)"
H4_VOL_INFO  = "Pre-NY DOWN 590 pts FORTE (gros come back vs 244 hier MODÉRÉE) — rupture structurelle | Day H/L = 590 pts | Expansion 15m 226, 1H 291, 4H 334, D 531 | Amp. Reco P50 81 / P75 104 / P90 165 pts (cibles SOLIDES) | Amp. NY P50 413 / P75 531 / P90 838 pts"

VIX_LABEL = "PULLBACK — F&G 58 Greed (-8 vs hier 66)"
VIX_INFO  = ("F&G 58 Greed (-8 vs jeudi 66, -11 vs vendredi dernier 69) | F&G a +10 pts vs 1 mois (48→58) | "
             "VIX en hausse, sentiment se dégrade nettement — premier vrai signal de bascule | "
             "Si F&G casse 50 (zone Neutral), confirmation rotation structurelle | "
             "Components : market momentum baissier, breadth se tasse, junk bond demand stable mais en baisse")

WTI_LABEL = "STABLE — driver inflation persistant"
WTI_INFO  = ("WTI/Brent stables ce matin, déjà priced dans CPI mardi (+3.8% MoM = 40% hausse) | "
             "Iran/Hormuz : ceasefire toujours fragile | "
             "Forecasts inflation persistante tant que Brent >100 USD sustained | "
             "BoA confirme : pas de Fed cut 2026, premier cut H2 2027 si CPI persiste")

# ════════════════════════════════════════════════════════════════════════════
#  SECTION 3 — NEWS (min 10, 4+ angles distincts)
# ════════════════════════════════════════════════════════════════════════════

NEWS = [
    ("✓ ce matin",   "Trump/Xi summit",      5, "Échec sans breakthrough, US futures S&P -1.2% / Nasdaq -1.6%",                  "RECORD"),
    ("✓ ce matin",   "Tech sector",          5, "Profit-taking : Intel -4%, AMD -3%, Micron -3%, NVDA -2% premarket",            "RISQUE"),
    ("✓ ce matin",   "NQ Futures",           5, "Pre-NY DOWN 590 pts FORTE — gros come back, rupture structurelle confirmée",    "RECORD"),
    ("✓ hier 22h",   "AMAT Q2",              4, "BEAT AMC : EPS $2.86 vs $2.66, Rev $7.91B vs $7.65B, +2% AMC",                   "FORT"),
    ("✓ hier",       "Walmart Q1",           4, "BEAT BMO : Rev $172.5B (+4%), AI supply chain validé — conso résiliente",       "FORT"),
    ("✓ hier",       "Alibaba Q4",           3, "Mixed BMO : Cloud growth solide mais e-commerce sous pression",                  "MODÉRÉ"),
    ("Ven 15 BMO",   "Dick's Sporting",      2, "BMO ce matin, retail loisirs, pas de catalyseur majeur",                         "INFO"),
    ("✓ ce matin",   "US Treasury yields",   3, "En hausse — pression sur tech valuations, hawkish",                              "RISQUE"),
    ("Mar 20 mai",   "NVDA Q1",              5, "EPS $1.76 attendu, implied ±3.32% — catalyseur PIVOT AI",                       "RISQUE"),
    ("Récent",       "pos_14d",              4, "78.3% (vs 95.9% hier) — rotation structurelle s'installe (-18 pts en 24h)",     "RISQUE"),
    ("Récent",       "VWAP D Bear",          3, "4ème jour consécutif divergent — devenu confirmation pullback structurel",      "RISQUE"),
    ("Récent",       "BoA forecast",         3, "Confirme premier Fed cut H2 2027 si CPI persiste — no-cut 2026",                "RISQUE"),
]

# ════════════════════════════════════════════════════════════════════════════
#  SECTION 5 — EARNINGS (utilisé en fallback uniquement, image 5A active)
# ════════════════════════════════════════════════════════════════════════════

EARNINGS_TITRE = "5A / EARNINGS Q1 2026 — SEMAINE 11-15 MAI (clôture)"

EARNINGS = [
    ("✓ HUYA",  "Streaming","Beat lun AMC",         "Gaming livestream Chine"),
    ("✓ SE",    "Tech",     "Beat lun AMC",         "Sea Ltd : Shopee + Garena, +5% AMC"),
    ("~ UAA",   "Conso",    "Mixed mar BMO",        "Marges sous pression tariffs"),
    ("✓ JD",    "Tech",     "Beat mer BMO",         "JD.com e-commerce Chine résilient"),
    ("✓ CSCO",  "Tech",     "BEAT majeur mer AMC",  "Rev $15.8B record / AI FY26 raised $9B / +5% AMC"),
    ("✓ TME",   "Streaming","Beat mer AMC",         "Tencent Music subs Chine"),
    ("~ BABA",  "Tech",     "Mixed jeu BMO",        "Cloud solide, e-commerce sous pression"),
    ("✓ WMT",   "Conso",    "BEAT jeu BMO",         "Rev $172.5B (+4%), AI supply chain validé"),
    ("✓ AMAT",  "Semi",     "BEAT jeu AMC",         "EPS $2.86 (vs $2.66), Rev $7.91B, +2% AMC"),
    ("★ DKS",   "Conso",    "BMO ce matin",         "Dick's Sporting Goods, retail loisirs"),
    ("★ NVDA",  "Semi",     "Mardi 20 mai",         "EPS $1.76, implied ±3.32% — pivot AI"),
    ("✓ ABNB",  "Tech",     "Beat 8 mai",           "Heritage : rev 2.7B (+18%), guidance raised"),
]

# ════════════════════════════════════════════════════════════════════════════
#  SECTION 6A — H4
# ════════════════════════════════════════════════════════════════════════════

H4_STRUCT = [
    "Multi-TF MIXTE BAISSIER : 1H Bear (M) + VWAP D Bear (4ème jour) court terme baissier — confirmation rotation.",
    "MAIS HTF Bull intact : 4H + D Bull (M) — pullback structurel mais pas inversion LT.",
    "15m CHoCH Bull (rebond technique amorcé) — possible scalp LONG court mais peu de conviction.",
    "Liq Sweep absent partout (vs hier YES sur 1H+4H = retournement avorté).",
    "Heritage : 6 sem hausse → CPI hot mardi → Cisco beat mer → triple binaire jeu (mixed) → Trump/Xi échec ven.",
    "JCO Directional Day : Score +2, MAIS pos_14d 78.3% (-18 pts vs hier) = rotation structurelle.",
]

H4_POS = ("Prix 29180.57 à seulement +39 pts du Day L (29142) — bas du range Fibo, retracement minime ~7%. "
          "Sous DOUBLE OBSTACLE Midnight NY (29563) ≈ 61.8% (29506) à -325/-382 pts. Position OTE basse extrême.")

H4_RES = [
    "29367 (38.2%) — première résistance, à +187 pts au-dessus",
    "29437 (50% Day) — pivot médian",
    "29506 (61.8%) ≈ 29563 (Midnight NY) — DOUBLE OBSTACLE de résistance, top OTE haute",
    "29606 (78.6%) — top OTE extrême, support majeur si reclaim",
    "29732 (100% / Day H) — invalidation BAISSIÈRE complète",
]

H4_SUP = [
    "29142 (0% / Day L) — support immédiat, à -39 pts",
    "Extensions Pre-NY DOWN : 29061 (P50, -81) / 29038 (P75, -104) / 28977 (P90, -165 pts)",
    "Heritage 28972 (vendredi 8 mai Day H) — support HTF profond",
]

H4_HAUS = ("Reclaim 78.6% (29606) avec volume + cassure 100% (29732) = invalidation BAISSIÈRE complète, "
           "retour HTF Bull. Probabilité limitée vu rupture structurelle Trump/Xi + tech rotation.")
H4_RANGE = ("Consolidation 29142-29606 (Day L à 78.6%) en take-profit pré-weekend. "
            "Vendredi calme post-rallye baissier, oscillation contenue jusqu'à clôture US 22h.")
H4_BAIS = ("Rebond vers DOUBLE OBSTACLE Midnight≈61.8% (29506-29563) + rejet + cassure Day L (29142) = "
           "continuation Pre-NY DOWN, cible Amp. Reco P50 -81 à P90 -165 pts (29061-28977). Setup primaire.")

# ════════════════════════════════════════════════════════════════════════════
#  SECTION 6B — DAILY
# ════════════════════════════════════════════════════════════════════════════

D1_STRUCT = [
    "Daily Bull (M) intact + Expansion 531 pts MAIS VWAP D Bear (4ème jour) = rotation structurelle confirmée.",
    "pos_14d 78.3% (-18 pts vs hier 95.9%) — chute structurelle de la saturation = vraie rotation.",
    "Heritage semaine cassée : 6 sem hausse → CPI hot mardi → triple binaire mixed → Trump/Xi échec ven.",
    "Bougie Daily du jour : pullback rouge significatif post-Trump/Xi + tech rotation.",
    "Pattern : narrative AI digérée (Cisco/AMAT beats) MAIS marché pivote sur géopol Chine + macro hawkish.",
]

D1_MACRO = [
    "Catalyseurs binaires DE LA SEMAINE :",
    "- Vendredi 15 mai : ÉCHEC sommet Trump/Xi (catalyseur dominant aujourd'hui)",
    "- Jeudi 14 mai : Walmart BEAT (Rev $172.5B +4%), AMAT BEAT AMC (EPS $2.86 vs $2.66) — DÉJÀ DIGÉRÉ",
    "- Mardi 20 mai prochaine : NVDA Q1 (EPS $1.76, implied ±3.32%) — PIVOT AI critique",
    "Géopolitique : Iran/Hormuz fragile + Trump/Xi échec = double front géopolitique",
    "Énergie : Brent stable ce matin, déjà priced dans CPI mardi",
    "AI narrative : Cisco/AMAT validés mais marché pivote sur risques macro/géopol",
    "Macro : BoA confirme no-cut 2026, US Treasury yields en hausse aujourd'hui (hawkish)",
    "Sentiment : F&G 58 (-8 vs hier 66, -11 vs vendredi dernier 69) — premier vrai signal de bascule",
]

D1_HAUS  = "Breakthrough Trump/Xi tardif + dip-buying HTF Bull massif - rebond technique vers ATH"
D1_RANGE = "Consolidation 29000-29700 take-profit pré-weekend + attente NVDA mardi 20 mai"
D1_BAIS  = "Continuation Trump/Xi sans accord + NVDA miss anticipé - cassure 29000, cible 28700-28800"

# ════════════════════════════════════════════════════════════════════════════
#  SECTION 6C — M5
# ════════════════════════════════════════════════════════════════════════════

M5_STRUCT = [
    "Pre-NY DOWN 590 pts FORTE — gros come back vs 244 hier MODÉRÉE, RUPTURE structurelle confirmée.",
    "Direction JCO BAISSIÈRE confirmée par dashboard + label 0% en BAS (29142).",
    "Mode Dynamique (peut bouger sur news Iran ou take-profit pré-weekend).",
    "Mouvements : pullback puissant overnight post-Trump/Xi échec + tech rotation profit-taking.",
    "Position actuelle 29180 à seulement +39 pts du Day L (29142) — bas du range Fibo, retracement 7%.",
    "Volume modéré post-pullback, vendredi pré-weekend = take-profit AMC inévitable.",
]

M5_BIAIS = [
    "BAISSIÈRE FORTE confirmée par 3 confluences alignées : dashboard + 1H Bear (M) + VWAP D Bear (4j).",
    "Setup principal SHORT : entrée DOUBLE OBSTACLE Midnight NY (29563) ≈ 61.8% (29506) — résistance OTE haute.",
    "Scaling possible 50% (29437) ou 38.2% (29367) sur rebond rapide technique.",
    "Cibles SHORT SOLIDES : 0% (29142, -39 pts) → ext Amp. Reco P50 -81 / P75 -104 / P90 -165 pts.",
    "SL strict : au-dessus du 78.6% (29606) ou plus loin sous 100% (29732).",
    "Setup ALT LONG (25%) : reclaim 78.6% + cassure 100% = invalidation BAISSIÈRE (peu probable).",
    "Size NORMALE : amp Pre-NY FORTE permet exécution propre, mais take-profit AMC pré-weekend obligatoire.",
]

# ════════════════════════════════════════════════════════════════════════════
#  SECTION 7 — SYNTHÈSE FINALE
# ════════════════════════════════════════════════════════════════════════════

SYN_HAUS_TRIG  = "Reclaim 78.6% (29606) + cassure 100% (29732) avec volume + breakthrough Trump/Xi tardif"
SYN_HAUS_CIBLE = "29732 (Day H) → retour HTF Bull rallye"
SYN_RANGE_TRIG  = "Consolidation 29142-29606 take-profit pré-weekend"
SYN_RANGE_CIBLE = "29142-29606 (Day L à 78.6%)"
SYN_BAIS_TRIG  = "Rebond vers DOUBLE OBSTACLE 29506-29563 + rejet + cassure Day L (29142)"
SYN_BAIS_CIBLE = "29061 (P50, -81) → 29038 (P75, -104) → 28977 (P90, -165 pts)"

SYNTHESE = (
    "Direction BAISSIÈRE FORTE confirmée par dashboard JCO Pre-NY DOWN ▼ 590 pts FORTE (gros come back vs 244 "
    "hier MODÉRÉE) + label 0% en BAS (29142) + 1H Bear (M) + VWAP D Bear (4ème jour consécutif). Catalyseur "
    "DOMINANT : ÉCHEC sommet Trump/Xi sans breakthrough majeur — déclenche tech rotation profit-taking pré-NVDA "
    "(Intel -4%, AMD/Micron -3%, NVDA -2% premarket, NQ futures -1.6%). Signal STRUCTUREL : pos_14d chute à 78.3% "
    "(vs 95.9% hier, -18 pts en 24h) = la rotation structurelle s'installe vraiment, pullback CPI+ plus profond. "
    "Setup PRIMAIRE SHORT au DOUBLE OBSTACLE Midnight NY (29563) ≈ 61.8% (29506) — résistance OTE haute. Scaling "
    "50% (29437) ou 38.2% (29367). Cibles SOLIDES : Day L (29142, -39 pts) → ext Amp. Reco P50 -81 / P75 -104 / "
    "P90 -165 pts (29061-28977). SL strict au-dessus 78.6% (29606). Setup ALT LONG (25%) : reclaim 78.6% + "
    "cassure 100% (29732) = invalidation BAISSIÈRE (peu probable). Catalyseurs heritage semaine : Cisco BEAT "
    "majeur (mer, Rev $15.8B / AI $9B raised), Walmart BEAT (jeu, Rev $172.5B +4%), AMAT BEAT (jeu, EPS $2.86 vs "
    "$2.66) — TOUS positifs MAIS marché pivote. Catalyseur PIVOT semaine prochaine : NVDA Q1 mardi 20 mai (EPS "
    "$1.76, implied ±3.32%). Gestion risque : SIZE NORMALE, take-profit AMC pré-weekend obligatoire (close 21h45 "
    "Paris), monitoring Trump/Xi suite weekend. Lecture sentiment : F&G 58 Greed (-8 vs hier 66, -11 vs vendredi "
    "dernier 69) — premier vrai signal de bascule, si casse 50 confirmation rotation. La divergence VWAP D Bear "
    "des 4 derniers jours est désormais validée comme rotation structurelle, pas pullback technique."
)

# Section 7 — bullets synthétiques (mode recommandé, prioritaire sur SYNTHESE)
SYNTHESE_BULLETS = [
    ("🔴", "Direction BAISSIÈRE FORTE",
     "Pre-NY DOWN 590 pts FORTE (vs 244 hier) — RUPTURE structurelle, 3 confluences (dashboard + 1H Bear + VWAP D Bear 4j)"),
    ("⚠️", "Catalyseur dominant : Trump/Xi ÉCHEC",
     "Sommet sans breakthrough — tech rotation profit-taking : Intel -4%, AMD/Micron -3%, NVDA -2%, NQ futures -1.6%"),
    ("🎯", "Setup primaire SHORT",
     "DOUBLE OBSTACLE Midnight (29563) ≈ 61.8% (29506). Cibles SOLIDES : Day L 29142 (-39 pts) → ext P50 -81 / P90 -165 pts. SL >78.6% (29606)"),
    ("🟢", "Setup ALT LONG (25%)",
     "Reclaim 78.6% (29606) + cassure 100% (29732) — invalidation BAISSIÈRE et retour HTF Bull (peu probable post-Trump/Xi)"),
    ("⚡", "PIVOT semaine prochaine : NVDA",
     "Q1 mardi 20 mai, EPS $1.76, implied ±3.32% — juge de paix unique du narrative AI post-CPI/Trump/Xi"),
    ("🛡️", "Gestion risque",
     "SIZE NORMALE (amp FORTE), take-profit AMC pré-weekend obligatoire (close 21h45 Paris), pos_14d -18 pts en 24h = vraie rotation"),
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
        "--somme_amp_5j", str(SOMME_AMP_5J),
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
