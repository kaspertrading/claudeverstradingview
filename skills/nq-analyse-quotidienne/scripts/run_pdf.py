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

def compute_somme_amp_5j(h1_bars_path=None, today=None, n_days=5):
    """Calcule la somme des amplitudes (high-low) des sessions NY AM+PM 15h30-22h Paris
    sur les N derniers jours ouvrés (excluant aujourd'hui).

    Aligné sur Pine v1.13 (ny_amp_hist) :
      - Fenêtre Pine : `utc_total >= ny_utc and utc_total < ny_pm_close_utc`
      - ny_utc = 15h30 Paris en UTC (= 13h30 CEST / 14h30 CET)
      - ny_pm_close_utc = 22h00 Paris en UTC (= 20h CEST / 21h CET)

    Approche Python : convertit chaque barre H1 en heure locale Paris via zoneinfo,
    et inclut la barre si elle ouvre dans [15h00, 22h00[ Paris.
    NB : H1 est aligné sur l'heure pleine UTC ; on inclut donc la barre 15h UTC=17h Paris
    (été) ou 15h UTC=16h Paris (hiver). La barre qui couvre 15h30 Paris est :
      - été : barre ouvrant à 13h UTC (= 15h Paris)
      - hiver : barre ouvrant à 14h UTC (= 15h Paris)
    Donc on filtre sur heure locale Paris ∈ [15, 22[.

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

    def _is_cest(d):
        """Détecte si la date d est en heure d'été Europe (CEST = UTC+2).
        Heure d'été : du dernier dimanche de mars au dernier dimanche d'octobre.
        Replique exactement la fonction Pine f_is_cest()."""
        m = d.month
        if m < 3 or m > 10:
            return False
        if 3 < m < 10:
            return True
        # mars : CEST si on est après le dernier dimanche
        # octobre : CET si on est après le dernier dimanche
        # Trouver le dernier dimanche du mois
        if m == 3:
            last_day = 31
        else:  # m == 10
            last_day = 31
        # date(year, m, last_day) puis recule jusqu'au dimanche
        last_date = date(d.year, m, last_day)
        # Recule jusqu'au dimanche (weekday() == 6 dimanche en Python)
        offset = (last_date.weekday() - 6) % 7
        last_sunday = last_day - offset
        if m == 3:
            return d.day >= last_sunday
        else:  # m == 10
            return d.day < last_sunday

    try:
        with open(h1_bars_path, "r", encoding="utf-8") as fh:
            bars = json.load(fh).get("bars", [])
        if not bars:
            return 0.0

        sessions = {}
        for b in bars:
            ts_utc = datetime.fromtimestamp(b["time"], tz=timezone.utc)
            # Calcul heure locale Paris sans zoneinfo (gestion CEST manuelle)
            offset_hours = 2 if _is_cest(ts_utc.date()) else 1
            local_hour = (ts_utc.hour + offset_hours) % 24
            # Date locale = date UTC + 1 jour si on dépasse minuit
            local_date = ts_utc.date()
            if ts_utc.hour + offset_hours >= 24:
                from datetime import timedelta
                local_date = (ts_utc + timedelta(hours=offset_hours)).date()

            # Fenêtre Pine : 15h30-22h Paris. Barre H1 ouvrant à 15h Paris
            # couvre 15h-16h donc inclut 15h30 → on inclut h >= 15.
            if 15 <= local_hour < 22:
                sessions.setdefault(local_date, []).append(b)

        # N derniers jours ouvrés AVANT aujourd'hui
        weekday_dates = sorted([d for d in sessions.keys()
                                if d < today and d.weekday() < 5])
        if len(weekday_dates) < n_days:
            return 0.0  # pas assez de jours, fallback
        last_n = weekday_dates[-n_days:]

        total = 0.0
        for d in last_n:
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

DATE        = "22 Mai 2026"
DATE_FILE   = "22mai2026"
HEURE       = "16h30"

DIRECTION   = "BAISSIÈRE"          # DOWN ▼ Vendredi Dynamique post-NVDA BEAT digéré
DAY_HIGH    = 29663.69             # = 100% (extrémité ANCIENNE en BAISSIÈRE)
DAY_LOW     = 29434.19             # = 0% (extrémité RÉCENTE en BAISSIÈRE)
DAY_OPEN    = 29571.19             # Midnight NY proxy
PRICE_NOW   = 29589.82
MIDNIGHT_NY = 29571.19
PRE_NY_AMP  = 229.5
PRE_NY_QUAL = "FAIBLE"
PRE_NY_MODE = "Dynamique"

# Bloc 2B — Nouvelle formule (18 mai 2026)
# Auto-calculé depuis nq_h1_bars.json (5 dernières sessions NY AM 15h30-22h Paris)
# Override manuel possible : SOMME_AMP_5J = 1234.5  # valeur en points
# Si = 0 (auto échoue ou fichier absent) → fallback ancienne formule FIBO_COEFF × amp_ny
SOMME_AMP_5J = compute_somme_amp_5j()

# Probabilités scénarios (somme = 100)
PROBAS = {"haus": 15, "range": 35, "bais": 50}

# Fear & Greed
FG_SCORE = 63
FG_ZONE  = "Greed"
FG_HISTORY = [
    ("Aujourd hui", 63, "Greed"),
    ("Veille",      63, "Greed"),
    ("1 sem.",      69, "Greed"),
    ("1 mois",      48, "Neutral"),
]

# Bloc 5A — Image earnings (skill earnings-nasdaq, semaine 18-22 mai)
EARNINGS_IMAGE_PATH = r"C:\Users\jcornier\claudeverstradingview\skills\earnings-nasdaq\outputs\earnings_18_22_mai_2026_p1.png"

# Bloc 5B — Synthèse semaine jour-par-jour (convention narrative causale)
WEEK_SYNTHESE = [
    ("Lundi 18",
     "Pre-NY UP 493 pts MODÉRÉE — rebond après vendredi DOWN 590. Verizon BMO BEAT modeste. Tech sell-off AMC sur tensions Iran. NQ clôture en baisse.\n"
     "→ Démarrage semaine déceptif : direction UP non tenue, AMC tech rouge confirme prudence pré-NVDA."),
    ("Mardi 19",
     "Pre-NY DOWN 355 ce matin puis RE-BASCULE UP 368 MODÉRÉE en cours session. TMUS BMO -12% YoY, HD BMO -4% YoY = compression marges. Trump CALLED OFF Iran strike, WTI -3 à $103.\n"
     "→ Double bascule intraday : reprise HAUS malgré earnings mixed BMO, VWAP D re-flip Bull, prix monté 28918→29103."),
    ("Mercredi 20",
     "Pre-NY UP 368 MODÉRÉE pré-NVDA. Target BMO BEAT MAJEUR : EPS $1.71 (+27%), comp +5.6% (fin 4Q neg), guidance raised. NVDA AMC : Rev $81.6B (+85% YoY) vs cons $78.9B, Q2 guide $91B (MASSIF), dividend +25x, $80B buyback. Jensen : 'Agentic AI has arrived'.\n"
     "→ NVDA BEAT historique MAIS réaction stock muted ('garden variety beat' selon analystes). Q2 $91B vs $78.8B cons = upside massif."),
    ("Jeudi 21",
     "Nasdaq -0.48% post-NVDA. Stock NVDA -1.8% malgré beat majeur. WTI >$100 again, 10Y yield 4.6%. Iran insiste enriched uranium mais 'narrowed gaps to some extent'. MA + ADI BEAT.\n"
     "→ Marché digère NVDA sans euphorie : valuations stretchées + Iran headwinds + Treasury yields pèsent."),
    ("Vendredi 22\n‹ auj.",
     "Pre-NY DOWN 230 pts FAIBLE — vendredi pré Memorial Day. NQ futures +0.75% pre-market (29141). Treasury yields ease, megacaps + chip stocks lift. Day H 29664 / L 29434 / prix 29590. DE BMO clôture earnings. Memorial Day lundi 25 = US closed.\n"
     "→ Clôture semaine en consolidation post-NVDA. Long weekend ahead = take-profit massif obligatoire avant 22h. Direction technique DOWN mais HTF (4H/D) Bull intact."),
]
WEEK_SYNTHESE_TITRE = "5B / SYNTHÈSE DE LA SEMAINE — 18 AU 22 MAI"

# ════════════════════════════════════════════════════════════════════════════
#  SYNTHÈSE ENRICHIE PAGE 1
# ════════════════════════════════════════════════════════════════════════════

SYN_BIAIS = (
    "BAISSIÈRE MODÉRÉE clôture semaine pré-Memorial Day : Pre-NY DOWN ▼ <b>230 pts FAIBLE</b> (vendredi calme), "
    "prix 29590 entre 50% (29549) et 61.8% (29576). Conflit TF : <b>15m Bear (M)</b> + <b>1H Bear (CHoCH)</b> + "
    "<b>Liq Sweep 15m YES</b> court terme, MAIS <b>4H Bull (M)</b> + <b>D Bull (M)</b> + <b>VWAP D Bull</b> HTF "
    "intact. Heritage : <b>NVDA BEAT MASSIF mer 20 AMC</b> ($81.6B +85% YoY, Q2 $91B, +25x dividend) mais réaction "
    "muted (-1.8% jeu). WTI re-monté >$100, 10Y yield 4.6%. <b>Memorial Day lundi 25</b> = US closed."
)

SYN_SETUP = (
    "<b>SHORT</b> primaire au DOUBLE OBSTACLE Midnight NY (29571) ≈ 61.8% (29576) — résistance proche prix actuel. "
    "Scaling possible 78.6% (29615) sur rebond technique. "
    "Cibles SOLIDES : Day L (29434, -156 pts) → ext -27.2% (29372) / -61.8% (29292) / -100% (29205). "
    "SL strict au-dessus 78.6% (29615) ou plus loin sous 100% (29664). "
    "SIZE RÉDUITE — vendredi pré-Memorial Day = volatilité limitée + take-profit MASSIF obligatoire avant 22h Paris."
)

SYN_CIBLES_RAW = [
    "29434 (0% / Day L) — cible immédiate, à -156 pts",
    "Extensions Pre-NY DOWN : 29372 (-27.2%, -218) / 29292 (-61.8%, -298) / 29205 (-100%, -385 pts)",
    "Support HTF profond : zone 29100-29200 (mid range semaine)",
    "ATTENTION : HTF (4H + D + VWAP D) Bull intact = setup contre-tendance court terme, prudence",
]

CAT_NEG = [
    ("📉", "Pre-NY DOWN 230 pts FAIBLE — vendredi calme, conflit TF court terme baissier"),
    ("⚠️", "15m + 1H Bear (CHoCH) + Liq Sweep 15m YES = signaux d'épuisement intraday"),
    ("🛢️", "WTI >$100 again, 10Y yield 4.6% — pression sur tech valuations"),
    ("🔻", "NVDA réaction muted jeu (-1.8%) malgré beat massif — valuations stretchées"),
    ("⛔", "Iran insiste enriched uranium — négociations toujours fragiles"),
    ("📊", "Memorial Day lundi 25 = take-profit massif obligatoire, faible conviction directionnelle"),
]

CAT_POS = [
    ("✅", "NVDA BEAT HISTORIQUE mer AMC : Rev $81.6B (+85% YoY), Q2 guide $91B (vs $78.8B cons)"),
    ("🚀", "NVDA dividend +25x ($0.01→$0.25), $80B buyback authorization — capital return massif"),
    ("📈", "Data Center NVDA $75.2B (+92%), Jensen : 'Demand parabolic, Agentic AI has arrived'"),
    ("🟢", "HTF intact : 4H Bull (M) + D Bull (M) + VWAP D Bull — trend LT HAUSSIÈRE préservé"),
    ("💚", "Liq Sweep 4H YES + CHoCH 4H Bull = signal HTF positif sous-jacent"),
    ("🎯", "NQ futures +0.75% pre-market (29141), megacaps + chips lift sur Treasury yields ease"),
]

CAT_BIN = [
    ("🛢️", "Iran : 'narrowed gaps to some extent' mais insiste enriched uranium — fragile"),
    ("📅", "Memorial Day lundi 25 = US closed, weekend long avec headlines géopol possibles"),
    ("✓", "John Deere BMO ce matin — clôture earnings semaine (agri/industrials)"),
    ("📊", "Heritage NVDA digestion + MA/ADI jeu 21 BEAT — momentum earnings positif global"),
    ("🇮🇷", "Hormuz toujours fermé, Goldman +$10/baril/mois Hormuz fermé = inflation persistante"),
]

BANDEAU_FALLBACK = (
    "BIAIS BAISSIÈRE MODÉRÉE clôture vendredi — Pre-NY DOWN 230 FAIBLE | 15m+1H Bear (CHoCH) + Liq Sweep YES | "
    "HTF 4H+D+VWAP D Bull intact | Heritage NVDA BEAT massif réaction muted | Setup SHORT DOUBLE OBSTACLE 29571-29576 | Memorial Day lundi"
)

# ════════════════════════════════════════════════════════════════════════════
#  SECTION 1 — CONTEXTE BIAIS
# ════════════════════════════════════════════════════════════════════════════

CTX_H = (
    "Rebond technique HTF Bull intact (peu probable, vendredi pré-Memorial Day)",
    "Setup LONG seulement si reclaim 78.6% (29615) avec volume + cassure 100% (29664) — invalidation BAISSIÈRE "
    "complète, retour HTF Bull. Probabilité limitée vu 15m+1H Bear (CHoCH) + Liq Sweep YES + vendredi calme. "
    "Trigger : leak Iran breakthrough surprise, bounce technique vers fin séance, dip-buying HTF. "
    "Cibles modestes 29664 → 29726 (127.2% ext, +136 pts)."
)

CTX_N = (
    "Range vendredi calme avant Memorial Day, take-profit massif",
    "Vendredi pré-Memorial Day = oscillation contenue, prises de bénéfices massives. "
    "Range probable 29434-29615 (Day L à 78.6%) avec test des extrêmes selon flux Iran. "
    "Volume très réduit, prochain catalyseur macro après Memorial Day (mardi 26)."
)

CTX_B = (
    "Continuation Pre-NY DOWN sur conflit TF + take-profit pré-Memorial Day",
    "Setup SHORT primaire au DOUBLE OBSTACLE Midnight (29571) ≈ 61.8% (29576) — résistance proche prix. "
    "Aligné dashboard Pre-NY DOWN + 15m Bear (M) + 1H Bear (CHoCH) + Liq Sweep 15m YES + WTI re-tension. "
    "Trigger principal : rejet net Midnight/61.8%, headlines escalation Iran, profit-taking tech. "
    "Cibles SOLIDES : Day L (29434, -156 pts) → ext -27.2% (29372) / -61.8% (29292) / -100% (29205)."
)

CTX_SOURCES = [
    ("Investing.com",          "pre-market",   "NQ futures +0.75% (29141), Treasury yields ease, megacaps + chip stocks lift"),
    ("CNBC/Kiplinger",         "mer 20 AMC",   "NVDA Q1 FY27 BEAT MASSIF : Rev $81.6B (+85% YoY) vs $78.9B cons, Q2 guide $91B, dividend +25x ($0.01→$0.25), $80B buyback"),
    ("Al Jazeera/IndMoney",    "récent",       "NVDA record net income $58.3B vs $42.9B cons, Data Center $75.2B (+92%), Jensen 'Demand parabolic'"),
    ("TheStreet",              "jeu 21",       "Nasdaq -0.48%, NVDA -1.8% malgré beat ('garden variety beat' selon analystes), valuations stretchées"),
    ("Yahoo/CNBC",             "jeu 21",       "WTI >$100, 10Y Treasury 4.6%, Iran 'narrowed gaps' mais insiste enriched uranium"),
    ("CNN Fear & Greed",       "à jour",       "F&G ~63 Greed stable — sentiment maintenu en zone Greed clôture semaine"),
    ("Macro calendrier",       "ven 22",       "Final May U Michigan Consumer Sentiment ven 22, Memorial Day US closed lundi 25"),
    ("Indicateur M5",          "16h30 Paris",  "Direction DOWN ▼ FAIBLE 230 pts, Day H 29664 / L 29434 / Midnight 29571 / 38.2% 29522 / 50% 29549 / 61.8% 29576 / 78.6% 29615, prix 29590, 15m+1H Bear + Liq Sweep YES, 4H+D+VWAP D Bull intact"),
]

# ════════════════════════════════════════════════════════════════════════════
#  SECTION 2 — VOLATILITÉ TF
# ════════════════════════════════════════════════════════════════════════════

H4_VOL_LABEL = "FAIBLE ★★ — Pre-NY 230 pts (vendredi calme)"
H4_VOL_INFO  = "Pre-NY DOWN 230 pts FAIBLE (vendredi pré-Memorial Day calme) | Day H/L = 230 pts | Expansion 15m 114, 1H 230, 4H 334, D 1119 | Amp. Reco Faible 127 / Fort 85 pts | Amp. NY Faible 161 / Fort 326 pts | ⚠️ Conflit TF : 15m+1H Bear vs 4H+D Bull"

VIX_LABEL = "MODÉRÉ — F&G stable, vendredi pré Memorial Day"
VIX_INFO  = ("F&G ~63 Greed estimé stable — sentiment maintenu malgré conflit TF | "
             "Pas de panique installée, marché dans phase digestion post-NVDA + pré weekend long | "
             "Components : breadth tech correct, momentum modéré, junk bond demand stable | "
             "Catalyseur unique vendredi : U Michigan Consumer Sentiment final May | "
             "Lundi 25 Memorial Day US closed, prochain catalyseur macro = mardi 26")

WTI_LABEL = "PRESSION — WTI >$100 again, Iran fragile"
WTI_INFO  = ("WTI >$100/bbl (re-passé seuil), 10Y Treasury 4.6% — double pressure tech valuations | "
             "Iran : 'narrowed gaps to some extent' selon agence iranienne semi-officielle | "
             "MAIS Iran's supreme leader insiste enriched uranium stay in country = blocage clé | "
             "Hormuz toujours fermé, Trump continue bloquer ports iraniens en parallèle | "
             "Goldman : +$10/baril year end pour chaque mois Hormuz fermé | "
             "Both contracts +50% depuis 28 fév début Iran war = inflation pressure persistante")

# ════════════════════════════════════════════════════════════════════════════
#  SECTION 3 — NEWS (min 10, 4+ angles distincts)
# ════════════════════════════════════════════════════════════════════════════

NEWS = [
    ("✓ Heritage mer", "NVIDIA Q1 FY27",     5, "BEAT MASSIF : Rev $81.6B (+85% YoY) vs $78.9B cons, Q2 guide $91B, dividend +25x, $80B buyback", "MAJEUR"),
    ("✓ Heritage jeu", "NVDA réaction",      4, "-1.8% jeudi malgré beat ('garden variety beat'), valuations stretchées + Iran headwinds",   "FORT"),
    ("✓ ce matin",   "NQ Futures",           4, "NQ futures +0.75% pre-market (29141), Treasury yields ease, megacaps + chip stocks lift",   "FORT"),
    ("✓ ce matin",   "Pre-NY DOWN",          4, "DOWN 230 pts FAIBLE vendredi pré-Memorial Day — vendredi calme classique",                  "FORT"),
    ("✓ jeu 21",     "WTI",                  4, "WTI >$100 again, 10Y Treasury 4.6% — re-pression sur tech valuations",                      "FORT"),
    ("✓ jeu 21",     "Iran update",          5, "Iran 'narrowed gaps to some extent' mais supreme leader insiste enriched uranium stay",     "MAJEUR"),
    ("✓ ce matin",   "John Deere Q2",        3, "BMO clôture earnings semaine, agri/industrials — indicateur LT",                            "MODÉRÉ"),
    ("Ven 22 PM",    "U Michigan",           3, "Final May Consumer Sentiment vendredi — seul macro release",                                "MODÉRÉ"),
    ("Lun 25",       "Memorial Day",         4, "US markets CLOSED — long weekend, take-profit massif obligatoire",                          "FORT"),
    ("✓ Heritage",   "MA + ADI jeu",         3, "MA BEAT (payments) + ADI BEAT AMC (semi analog) — momentum earnings positif",               "MODÉRÉ"),
    ("Récent",       "F&G Index",            3, "F&G ~63 Greed estimé stable — sentiment maintenu malgré conflit TF",                        "MODÉRÉ"),
    ("Récent",       "Multi TF conflit",     4, "15m+1H Bear (CHoCH) + Liq Sweep YES court terme. 4H+D+VWAP D Bull HTF intact",              "RISQUE"),
]

# ════════════════════════════════════════════════════════════════════════════
#  SECTION 5 — EARNINGS (utilisé en fallback uniquement, image 5A active)
# ════════════════════════════════════════════════════════════════════════════

EARNINGS_TITRE = "5A / EARNINGS Q1 2026 — SEMAINE 18-22 MAI (clôture)"

EARNINGS = [
    ("✓ NVDA",  "Semi",     "Mer 20 AMC",           "BEAT MASSIF : Rev $81.6B (+85% YoY) vs $78.9B cons, Q2 guide $91B, div +25x, $80B buyback"),
    ("✓ TGT",   "Conso",    "Mer 20 BMO",           "BEAT MAJEUR : EPS $1.71 (+27% vs cons), Sales $25.4B (+6.7%), guidance raised 4%"),
    ("✓ MA",    "Conso",    "Jeu 21 BMO",           "Mastercard BEAT — payments solides"),
    ("✓ ADI",   "Semi",     "Jeu 21 AMC",           "Analog Devices BEAT — semi analog résilient"),
    ("★ DE",    "Indus",    "Ven 22 BMO",           "John Deere BMO ce matin — agri/industrials, indicateur LT"),
    ("✓ VZ",    "Telecom",  "Lun 18 BMO",           "BEAT modeste, telecom solide"),
    ("~ TMUS",  "Telecom",  "Mar 19 BMO",           "EPS $2.27 (-12% YoY) — compression marges"),
    ("~ HD",    "Conso",    "Mar 19 BMO",           "EPS $3.30 (-4% YoY), Sales $41.77B (+5%)"),
    ("✓ AMAT",  "Semi",     "Heritage jeu 14",      "BEAT : EPS $2.86 (vs $2.66), Rev $7.91B"),
    ("✓ WMT",   "Conso",    "Heritage jeu 14",      "BEAT : Rev $172.5B (+4%), AI supply chain validé"),
    ("✓ CSCO",  "Tech",     "Heritage mer 13",      "BEAT : Rev $15.8B record, AI FY26 raised $9B"),
    ("~ BABA",  "Tech",     "Heritage jeu 14",      "Mixed : Cloud solide, e-commerce sous pression"),
]

# ════════════════════════════════════════════════════════════════════════════
#  SECTION 6A — H4
# ════════════════════════════════════════════════════════════════════════════

H4_STRUCT = [
    "Multi-TF CONFLIT : 15m Bear (M) + 1H Bear (CHoCH) + Liq Sweep 15m YES court terme baissier.",
    "HTF intact : 4H Bull (M) + CHoCH Bull + Liq Sweep 4H YES + D Bull (M) + VWAP D Bull.",
    "Heritage NVDA mer 20 AMC : BEAT MASSIF ($81.6B +85%, Q2 $91B) mais stock -1.8% jeu = 'garden variety beat'.",
    "Vendredi pré-Memorial Day = volatilité réduite, take-profit massif obligatoire avant 22h.",
    "Pre-NY DOWN 230 pts FAIBLE = signature vendredi calme, pas de momentum directionnel marqué.",
    "Expansion 4H 334 / D 1119 = volatilité HTF modérée, marché en consolidation post-NVDA.",
]

H4_POS = ("Prix 29589.82 entre 50% (29549) et 61.8% (29576) — OTE moyenne, retracement ~32% depuis Day L. "
          "Juste sous DOUBLE OBSTACLE Midnight (29571) ≈ 61.8% (29576) à +18 pts. Position critique pour pivot.")

H4_RES = [
    "29571 (Midnight NY) ≈ 29576 (61.8%) — DOUBLE OBSTACLE de pullback, à +18 pts au-dessus prix actuel",
    "29615 (78.6%) — top OTE, résistance pullback maximale, à +25 pts",
    "29664 (100% / Day H) — invalidation BAISSIÈRE complète",
    "29726 (127.2% ext) / 29806 (161.8% ext) / 29893 (200% ext) — cibles HTF si breakout",
]

H4_SUP = [
    "29549 (50% Day) — pivot médian, support immédiat à -40 pts",
    "29522 (38.2%) — support intermédiaire à -68 pts",
    "29434 (0% / Day L) — support critique à -156 pts",
    "Extensions Pre-NY DOWN : 29372 (-27.2%, -218) / 29292 (-61.8%, -298) / 29205 (-100%, -385 pts)",
    "Support HTF profond : zone 29100-29200 (mid range semaine)",
]

H4_HAUS = ("Reclaim 78.6% (29615) avec volume + cassure 100% (29664) = invalidation BAISSIÈRE, retour HTF Bull. "
           "Probabilité limitée vu vendredi calme + 15m+1H Bear (CHoCH). Cibles modestes ext 127.2% (29726).")
H4_RANGE = ("Consolidation 29434-29615 (Day L à 78.6%) attente Memorial Day. "
            "Vendredi pré-weekend long = take-profit défensif obligatoire, volume très réduit fin séance.")
H4_BAIS = ("Rejet DOUBLE OBSTACLE Midnight (29571) ≈ 61.8% (29576) + cassure 50% (29549) = continuation DOWN, "
           "cible Day L (29434) puis ext -27.2% (29372) / -61.8% (29292) / -100% (29205). Setup primaire.")

# ════════════════════════════════════════════════════════════════════════════
#  SECTION 6B — DAILY
# ════════════════════════════════════════════════════════════════════════════

D1_STRUCT = [
    "Daily Bull (M) intact + Expansion D 1119 pts + VWAP D Bull = trend HAUSSIÈRE LT préservé.",
    "Pattern : marché stabilisé post-NVDA BEAT massif, vendredi pré-Memorial Day = consolidation.",
    "Heritage semaine : Lundi UP non tenu → Mardi double bascule → Mer NVDA BEAT historique → Jeu réaction muted -1.8% → Ven consolidation.",
    "Bougie Daily du jour : rouge modérée, prix dans range 29434-29664 (faible amplitude vendredi).",
    "NVDA mer AMC : Rev $81.6B (+85% YoY), Q2 $91B, +25x dividend, $80B buyback — mais stock muted = valuations stretchées.",
]

D1_MACRO = [
    "Catalyseurs binaires DE LA SEMAINE :",
    "- Lundi 18 : Verizon BEAT BMO (heritage)",
    "- Mardi 19 : T-Mobile -12% YoY + Home Depot -4% YoY (compression marges)",
    "- Mercredi 20 BMO : Target BEAT MAJEUR EPS $1.71 (+27%), guidance raised 4%",
    "- Mercredi 20 AMC : NVIDIA BEAT HISTORIQUE Rev $81.6B (+85%), Q2 $91B, +25x div, $80B buyback",
    "- Jeudi 21 : Nasdaq -0.48%, NVDA -1.8% (garden variety beat), MA + ADI BEAT",
    "- Vendredi 22 : John Deere BMO + U Michigan Sentiment + Trump deadline Iran",
    "Macro : Memorial Day lundi 25 = US closed, weekend long avec headlines géopol possibles",
    "Géopolitique : Iran 'narrowed gaps' mais supreme leader insiste enriched uranium",
    "Énergie : WTI >$100 again, 10Y Treasury 4.6% — double pressure sur tech valuations",
    "AI narrative : NVDA BEAT validé mais marché digère sans euphorie = valuations stretchées",
    "Sentiment : F&G ~63 Greed stable, pas de panique mais pas d'euphorie post-NVDA",
]

D1_HAUS  = "Reclaim 78.6% (29615) + cassure Day H (29664) + leak Iran breakthrough - rallye vers 29726-29893"
D1_RANGE = "Consolidation 29434-29615 (Day L à 78.6%) vendredi calme pré-Memorial Day — volume très réduit"
D1_BAIS  = "Rejet DOUBLE OBSTACLE Midnight/61.8% + cassure 50% (29549) - pullback vers Day L (29434) puis 29292"

# ════════════════════════════════════════════════════════════════════════════
#  SECTION 6C — M5
# ════════════════════════════════════════════════════════════════════════════

M5_STRUCT = [
    "Pre-NY DOWN 230 pts FAIBLE — vendredi pré-Memorial Day, faible amplitude.",
    "Direction JCO BAISSIÈRE confirmée par dashboard + label 0% en BAS (29434).",
    "Mode Dynamique (peut bouger sur Iran headlines, U Michigan sentiment, Deere BMO).",
    "Mouvements : consolidation entre 50% (29549) et 61.8% (29576) — proche du Midnight NY.",
    "Position actuelle 29590 entre 50% et 61.8% — OTE moyenne, retracement ~68% depuis Day L.",
    "Volume très réduit vendredi pré-weekend long, take-profit MASSIF obligatoire avant 22h Paris.",
]

M5_BIAIS = [
    "BAISSIÈRE MODÉRÉE confirmée court terme : dashboard DOWN + 15m Bear (M) + 1H Bear (CHoCH) + Liq Sweep 15m YES.",
    "⚠️ ATTENTION HTF intact : 4H Bull (M) + D Bull (M) + VWAP D Bull = trend LT HAUS préservé.",
    "Setup principal SHORT : entrée DOUBLE OBSTACLE Midnight NY (29571) ≈ 61.8% (29576) — résistance proche.",
    "Scaling possible 78.6% (29615) sur rebond technique rapide.",
    "Cibles SHORT SOLIDES : Day L (29434, -156 pts) → ext -27.2% (29372) / -61.8% (29292) / -100% (29205).",
    "SL strict : au-dessus 78.6% (29615) ou plus loin sous 100% (29664).",
    "Setup ALT LONG (15%) : reclaim 78.6% (29615) + cassure 100% (29664) = invalidation BAISSIÈRE.",
    "Size RÉDUITE : vendredi pré-Memorial Day + conflit TF = exposition limitée, take-profit massif avant 22h.",
]

# ════════════════════════════════════════════════════════════════════════════
#  SECTION 7 — SYNTHÈSE FINALE
# ════════════════════════════════════════════════════════════════════════════

SYN_HAUS_TRIG  = "Reclaim 78.6% (29615) + cassure 100% (29664) + leak Iran breakthrough"
SYN_HAUS_CIBLE = "29726 (127.2% ext, +136) → 29806 (161.8%) → 29893 (200% ext)"
SYN_RANGE_TRIG  = "Consolidation 29434-29615 vendredi pré-Memorial Day"
SYN_RANGE_CIBLE = "29434-29615 (Day L à 78.6%)"
SYN_BAIS_TRIG  = "Rejet DOUBLE OBSTACLE Midnight (29571) ≈ 61.8% (29576) + cassure 50% (29549)"
SYN_BAIS_CIBLE = "29434 (Day L, -156) → 29372 (-27.2%) → 29292 (-61.8%) → 29205 (-100%, -385 pts max)"

SYNTHESE = (
    "BAISSIÈRE MODÉRÉE clôture vendredi pré-Memorial Day : Pre-NY DOWN ▼ 230 pts FAIBLE (vendredi calme), "
    "prix 29590 entre 50% (29549) et 61.8% (29576) — juste sous DOUBLE OBSTACLE. CONFLIT TF : court terme baissier "
    "(15m Bear (M) + 1H Bear (CHoCH) + Liq Sweep 15m YES) MAIS HTF intact (4H Bull (M) + D Bull (M) + VWAP D Bull). "
    "Heritage NVDA mer 20 AMC : BEAT HISTORIQUE Rev $81.6B (+85% YoY) vs $78.9B cons, Q2 guide $91B (massif), "
    "dividend +25x ($0.01→$0.25), $80B buyback. MAIS réaction stock muted (-1.8% jeu = 'garden variety beat' selon "
    "analystes) — valuations stretchées. WTI re-monté >$100, 10Y Treasury 4.6% = double pressure tech. Iran "
    "'narrowed gaps to some extent' mais supreme leader insiste enriched uranium. Setup PRIMAIRE SHORT au DOUBLE "
    "OBSTACLE Midnight NY (29571) ≈ 61.8% (29576) — résistance proche prix actuel. Scaling 78.6% (29615) sur "
    "rebond technique. Cibles SOLIDES : Day L (29434, -156 pts) → ext -27.2% (29372) / -61.8% (29292) / -100% "
    "(29205, -385 pts max). SL strict au-dessus 78.6% (29615). Setup ALT LONG (15%) : reclaim 78.6% + cassure "
    "100% (29664) = invalidation BAISSIÈRE, retour HTF Bull. Catalyseurs aujourd'hui : John Deere BMO (clôture "
    "earnings), U Michigan Consumer Sentiment final May. Memorial Day lundi 25 = US closed, long weekend avec "
    "headlines géopol possibles. Gestion risque : SIZE RÉDUITE (vendredi pré-weekend long + conflit TF + "
    "volatilité limitée), take-profit MASSIF obligatoire avant 22h Paris. Lecture sentiment : F&G ~63 Greed "
    "stable — pas de panique mais pas d'euphorie post-NVDA. Goldman +$10/baril/mois Hormuz fermé = pression "
    "inflation persistante long terme."
)

# Section 7 — bullets synthétiques (mode recommandé, prioritaire sur SYNTHESE)
SYNTHESE_BULLETS = [
    ("🔴", "BAISSIÈRE MODÉRÉE clôture vendredi",
     "Pre-NY DOWN 230 FAIBLE vendredi calme. Conflit TF : 15m+1H Bear court terme MAIS 4H+D+VWAP D Bull HTF intact"),
    ("✅", "Heritage NVDA BEAT HISTORIQUE",
     "Mer AMC : Rev $81.6B (+85%), Q2 guide $91B, dividend +25x, $80B buyback. MAIS stock -1.8% jeu = muted, valuations stretchées"),
    ("🎯", "Setup primaire SHORT",
     "DOUBLE OBSTACLE Midnight (29571) ≈ 61.8% (29576). Cibles : Day L 29434 (-156) → ext -27.2% / -61.8% / -100% (-385 pts max). SL >78.6% (29615)"),
    ("🟢", "Setup ALT LONG (15%)",
     "Reclaim 78.6% (29615) + cassure 100% (29664) = invalidation BAISSIÈRE, retour HTF Bull (peu probable vendredi calme)"),
    ("⚠️", "WTI >$100 + Iran fragile",
     "10Y Treasury 4.6%, Iran 'narrowed gaps' mais insiste enriched uranium. Memorial Day lundi = US closed"),
    ("🛡️", "Gestion risque",
     "SIZE RÉDUITE (vendredi + Memorial Day + conflit TF), take-profit MASSIF obligatoire avant 22h Paris"),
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
