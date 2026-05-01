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

DATE        = "1er Mai 2026"
DATE_FILE   = "01mai2026"
HEURE       = "16h30"

DIRECTION   = "BAISSIÈRE"          # depuis dashboard JCO Direction Pre-NY DOWN ▼ (figée 15h30)
DAY_HIGH    = 27904.94             # Day H actuel (rally continue)
DAY_LOW     = 27535.19             # Day L (Pre-NY swing low)
DAY_OPEN    = 27641.32             # Midnight NY proxy
PRICE_NOW   = 27878.69             # post-breakout, prix continue à monter
MIDNIGHT_NY = 27641.32
PRE_NY_AMP  = 137.0                # amplitude Pre-NY (figée), le swing intraday total est plus large
PRE_NY_QUAL = "FAIBLE"
PRE_NY_MODE = "Fige"

# Probabilités scénarios (somme = 100) — recalibrées rally étendu
PROBAS = {"haus": 65, "range": 25, "bais": 10}

# Fear & Greed
FG_SCORE = 67
FG_ZONE  = "Greed"
FG_HISTORY = [
    ("Aujourd hui", 67, "Greed"),
    ("Veille",      70, "Greed"),
    ("1 sem.",      60, "Greed"),
    ("1 mois",      18, "Extreme Fear"),
]

# Bloc 5A — Image earnings (skill earnings-nasdaq)
EARNINGS_IMAGE_PATH = r"C:\Users\jcornier\claudeverstradingview\skills\earnings-nasdaq\outputs\earnings_27avr_1mai_2026_p1.png"

# Bloc 5B — Synthèse semaine jour-par-jour
WEEK_SYNTHESE = [
    ("Lundi 27",   "Semaine calme avant le rush. WM beat pré-marché. Marché stable autour des records après week-end."),
    ("Mardi 28",   "GM/KO/NUE beats matin. Démarrage Mag 7 superweek.\nNQ stabilisé près de l'ATH, calme avant la tempête."),
    ("Mercredi 29","FOMC hold 3.50-3.75% (vote 8-4), Powell hawkish oil/inflation (FINAL meeting).\nMag 7 AMC : MSFT/GOOGL/AMZN beats, META -9% sur capex 125-145B."),
    ("Jeudi 30",   "AAPL beat AMC (rev 111.2B +1.7%, EPS 2.01 +3.6%, +3.4%).\nGDP/PCE in-line. SP500 close > 7200 record historique. Best month since 2020 : Nasdaq +15% MTD."),
    ("Vendredi 1", "[En cours] ISM Manufacturing 54.0 BEAT (vs 52.5) → rally NQ +343 pts (27535 → 27878).\nAAPL +4%, AMD/INTC retour aux hauts. Day H 27904 nouveaux records. Setup HAUSSIÈRE pleinement confirmé."),
]
WEEK_SYNTHESE_TITRE = "5B / SYNTHÈSE DE LA SEMAINE — 27 AVR au 1ER MAI"

# ════════════════════════════════════════════════════════════════════════════
#  SYNTHÈSE ENRICHIE PAGE 1
# ════════════════════════════════════════════════════════════════════════════

SYN_BIAIS = (
    "BAISSIÈRE figée par dashboard (Pre-NY DOWN ▼ 137 pts FAIBLE) MAIS <b>rally puissant continue</b> : "
    "prix 27878 (Day H 27904) au-dessus du 78.6% Pre-NY (27642), +343 pts depuis Day L. "
    "Multi-TF Bull (M) tout aligné, ISM Manufacturing 54.0 BEAT + AAPL +4% — momentum haussier "
    "très fort, on approche des cibles psychologiques 28000."
)

SYN_SETUP = (
    "<b>LONG</b> primaire sur pullback vers Day 50% (27720) ou Midnight NY (27641) si retracement. "
    "Cible immédiate : 28000 (psychologique majeur), puis 28100-28200 si breakout. SL : sous Midnight NY (27641). "
    "Setup ALT (peu probable) : double rejet du Day H (27904) avec volume → SHORT court terme vers Day 50%. "
    "SIZE NORMALE — vendredi mais momentum exceptionnel post-ISM beat."
)

SYN_CIBLES_RAW = [
    "27904 (Day H actuel — résistance immédiate)",
    "28000 (cible psychologique majeure +95 pts)",
    "28100-28200 (extension breakout)",
    "Ratios P50/P90 NY : déjà +343 pts atteints, P90 (+195) largement dépassé",
]

CAT_NEG = [
    ("📉", "Direction Pre-NY DOWN figée (dashboard) — discordance avec breakout actuel"),
    ("🛢️", "WTI ~106 USD persistant, Hormuz fermé (largest supply disruption IEA)"),
    ("⚠️", "META -9% mer + MSFT -3.9% sem (capex AI 725B$ inquiète encore)"),
    ("💰", "ISM Prices Index 78.3 mars (high since June 22) — pression inflationniste"),
    ("📊", "Risque pullback technique après Nasdaq +15% MTD (best month since 2020)"),
]

CAT_POS = [
    ("✅", "ISM Manufacturing avril 54.0 BEAT (vs 52.5 attendu, +1.7) — strongest since May 2022"),
    ("🚀", "AAPL +4% post-beat (rev 111.2B +1.7%, EPS 2.01 +3.6%, guidance Q3 +14-17%)"),
    ("📈", "Multi-TF tout Bull (M) : 15m + 4H + D, CHoCH Bull confirmé sur 4H"),
    ("💚", "S&P 500 + Nasdaq fresh intraday records ce matin, Apple jump 4%"),
    ("🎯", "AMD/INTC back at highs, AI demand boom narrative confirmée"),
    ("⚡", "F&G 67 Greed maintenu, momentum sentiment positif"),
]

CAT_BIN = [
    ("📅", "ISM Manufacturing 16h00 — DÉJÀ publié 54.0 BEAT (cf. catalyseurs positifs)"),
    ("🇪🇺", "Vendredi férié EU (May Day) — volume institutionnel européen amorti"),
    ("⏭️", "Semaine prochaine : NFP avril vendredi 8 mai (BLS 8h30 ET)"),
    ("🛢️", "Évolution Iran/Hormuz à monitorer week-end (Trump blocus naval maintenu)"),
]

BANDEAU_FALLBACK = (
    "BIAIS HAUSSIÈRE post-breakout — Pre-NY DOWN figée mais SHORT invalidé | "
    "Prix 27795 > 78.6% (27642) | ISM 54.0 BEAT + AAPL +4% | F&G 67 Greed"
)

# ════════════════════════════════════════════════════════════════════════════
#  SECTION 1 — CONTEXTE BIAIS
# ════════════════════════════════════════════════════════════════════════════

CTX_H = (
    "Continuation HAUSSIÈRE post-breakout ISM",
    "Setup LONG primaire après cassure du Day 50% (27671) puis Midnight NY (27641) puis 78.6% Pre-NY. "
    "Catalyseurs alignés : ISM Manufacturing 54.0 BEAT (strongest since May 2022), AAPL +4% post-earnings, "
    "multi-TF tout Bull (M) confirmé. Trigger maintenu si défense de 27671 (Day 50%) sur pullback. "
    "Cibles : 27807 (Day H) → 27850 → 27900-28000 (cibles psychologiques)."
)

CTX_N = (
    "Range serré pré-weekend EU férié",
    "Marché en consolidation post-rally : breakout digéré, vendredi 1er mai férié EU (May Day) → volume "
    "institutionnel européen absent, amplitude amortie. Range probable 27671 (Day 50%) - 27807 (Day H), "
    "test possible des extrêmes mais pas de cassure franche. Compatible avec PRE_NY_AMP FAIBLE 137 pts."
)

CTX_B = (
    "Pullback technique post-rally",
    "Setup SHORT court terme uniquement si double rejet du Day H (27807) avec volume + cassure 27671 (Day 50%). "
    "Probabilité faible — multi-TF tout Bull, momentum positif, ISM beat. Trigger : choc géopolitique "
    "Iran (week-end), profit-taking pré-weekend. Cibles modérées : 27641 (Midnight) → 27600 → 27535 (Day L)."
)

CTX_SOURCES = [
    ("Yahoo Finance",    "ce matin",     "S&P/Nasdaq fresh intraday records, Apple +4%"),
    ("ISM/S&P Global",   "16h00 Paris",  "ISM Manufacturing avril 54.0 (vs 52.5 attendu, vs 52.3 mars)"),
    ("Yahoo Finance",    "hier 22h",     "AAPL beat : rev 111.2B (+1.7%), EPS 2.01 (+3.6%), guidance Q3 +14-17%"),
    ("FXLeaders",        "ce matin",     "WTI ~106 USD, Hormuz toujours fermé"),
    ("CNN Money",        "à jour",       "F&G 67 Greed (+1 pt), sentiment positif"),
    ("CNBC",             "hier 22h",     "Mag 7 wrap : MSFT/GOOGL/AMZN beats, META -9% capex"),
    ("Indicateur M5",    "14h00 UTC",    "Direction DOWN (figée), Day H 27904 / L 27535 / 50 27720 / Midnight 27641, prix 27878"),
]

# ════════════════════════════════════════════════════════════════════════════
#  SECTION 2 — VOLATILITÉ TF
# ════════════════════════════════════════════════════════════════════════════

H4_VOL_LABEL = "MODÉRÉE ★★★ — Day H/L 273 pts post-breakout"
H4_VOL_INFO  = "Pre-NY DOWN 137 pts (FAIBLE figé) | Day H/L 27807-27535 = 273 pts | Expansion H4 459, Daily 531 pts"

VIX_LABEL = "MODÉRÉ — F&G 67 Greed (+1 pt)"
VIX_INFO  = ("F&G 67 Greed maintenu vs veille 70 | F&G a +52 pts vs 1 mois (15→67) | "
             "VIX neutral, marché digère bien post-Mag 7 + AAPL beat | momentum/breadth en greed")

WTI_LABEL = "STABLE — WTI ~106 USD"
WTI_INFO  = ("WTI ~106 USD aujourd'hui, Brent stabilisé après pic 126 hier (4-yr high) | "
             "Hormuz fermé : largest supply disruption history (IEA) | Goldman Brent avg >100 USD 2026 | "
             "Trump maintient blocus naval Iran")

# ════════════════════════════════════════════════════════════════════════════
#  SECTION 3 — NEWS
# ════════════════════════════════════════════════════════════════════════════

NEWS = [
    ("✓ 16h00",     "ISM Manufacturing",    5, "PMI avril 54.0 BEAT (vs 52.5 attendu, vs 52.3 mars) — strongest since May 2022", "RECORD"),
    ("✓ ce matin",  "NQ Futures",           5, "Breakout +186 pts depuis 14h, prix 27795 vs 27609 — fresh intraday record",       "RECORD"),
    ("✓ hier 22h",  "AAPL Q1",              5, "Rev 111.2B (+1.7% beat), EPS 2.01 (+3.6%), +4% post-earnings",                    "FORT"),
    ("✓ hier 22h",  "AAPL guidance",        5, "Q3 +14-17% YoY (vs +10% attendu), Services record 30.98B",                        "FORT"),
    ("✓ hier",      "S&P 500",              4, "Close > 7200 record historique, Nasdaq record close, AMD/INTC back at highs",     "RECORD"),
    ("✓ semaine",   "Mag 7 wrap",           4, "GOOG/AMZN beats, META -8.6% MSFT -3.9% (capex 725B AI inquiète)",                 "RISQUE"),
    ("✓ avril",     "Nasdaq performance",   5, "+15% MTD, best month since avril 2020, Apple +4% catalyseur clôture",             "RECORD"),
    ("✓ overnight", "WTI/Brent",            3, "WTI ~106 USD stable, Hormuz fermé (largest disruption IEA)",                      "MODÉRÉ"),
    ("ce jour",     "Vendredi férié EU",    3, "May Day — volume institutionnel européen amorti",                                 "INFO"),
    ("✓ ce matin",  "Apple",                4, "Stock +4% post-earnings, traction iPhone services + guidance forte",              "FORT"),
    ("8 mai 14h30", "NFP avril",            4, "BLS — Bureau Labor Stats publication la semaine prochaine",                       "INFO"),
    ("semaine prox","Continuation earnings",3, "XOM/CVX BMO ce matin (oil context), reste Q1 reporting",                          "INFO"),
]

# ════════════════════════════════════════════════════════════════════════════
#  SECTION 5 — EARNINGS (utilisé en fallback uniquement, vu qu'on a EARNINGS_IMAGE_PATH)
# ════════════════════════════════════════════════════════════════════════════

EARNINGS_TITRE = "5A / EARNINGS Q1 2026 — CLÔTURE MAG 7 SUPERWEEK + HORS-MAG7"

EARNINGS = [
    ("✓ AAPL",  "Tech",     "Beat hier AMC",       "Rev 111.2B / EPS 2.01 / +4% / Services record"),
    ("✓ MSFT",  "Tech",     "Beat AMC mer",        "AI capex focus / -3.9% semaine"),
    ("✓ GOOGL", "Tech",     "Beat AMC mer",        "Cloud + AI strong"),
    ("✓ AMZN",  "Tech",     "Beat blockbuster",    "+2% AMC, AWS retail"),
    ("✓ META",  "Tech",     "Beat mais -8.6%",     "Capex 125-145B (concern AI)"),
    ("✓ GM",    "Auto",     "Beat Q1 + raise",     "Bullish 2026 guidance"),
    ("✓ F",     "Auto",     "Q1 BMO mer",          "±5.81% implied"),
    ("✓ KO",    "Boissons", "Beat Q1 + outlook",   "+3%"),
    ("✓ NUE",   "Steel",    "Beat Q1",             "+3.8% pré-marché lun"),
    ("✓ ABBV",  "Pharma",   "Q1 BMO mer",          "±4.79% implied"),
    ("✓ SOFI",  "Fintech",  "Q1 BMO mer",          "±10.24% implied"),
    ("★ XOM",   "Énergie",  "BMO ce matin",        "Q1 dans contexte oil pullback"),
    ("★ CVX",   "Énergie",  "BMO ce matin",        "Q1 même contexte oil"),
]

# ════════════════════════════════════════════════════════════════════════════
#  SECTION 6A — H4
# ════════════════════════════════════════════════════════════════════════════

H4_STRUCT = [
    "Multi-TF tout Bull (M) : 15m + 4H + D confirmés, 1H ? indéterminé.",
    "CHoCH Bull confirmé sur 15m + 4H, Cont sur 1H + D — momentum haussier puissant.",
    "Liq Sweep absent partout — pas de balayage, structure linéaire haussière.",
    "Breakout matin du 78.6% Pre-NY (27642) puis du Day H précédent → fresh intraday record.",
    "Catalyseurs : ISM Manufacturing 54.0 BEAT (strongest since May 22) + AAPL +4%.",
    "Session : breakout digéré, prix consolide juste sous Day H 27807, momentum intact.",
]

H4_POS = ("Prix 27795.07 juste sous Day H 27807, post-breakout matin. Au-dessus de TOUS les "
          "niveaux Pre-NY (Midnight 27641, 78.6% 27642, 100% 27672) — setup SHORT initial complètement invalidé.")

H4_RES = [
    "27807 (Day H actuel) — résistance immédiate à casser",
    "27850 (cible breakout +50 pts) — extension naturelle",
    "27900-28000 (cibles psychologiques majeures)",
    "ATH précédents au-dessus 28000 (à confirmer chart H4)",
]

H4_SUP = [
    "27671 (Day 50%) — premier support post-breakout",
    "27641 (Midnight NY) — support psychologique session",
    "27535 (Day L / 0% Pre-NY) — support majeur, invalidation rotation Bull",
    "Zones HTF Swing inférieures sur chart H4",
]

H4_HAUS = ("Défense 27671 (Day 50%) sur pullback puis cassure 27807 (Day H) avec volume → "
           "cible 27850 puis 27900-28000. Soutenu par ISM beat + AAPL momentum.")
H4_RANGE = ("Consolidation 27671-27807 jusqu'à clôture US 22h. Vendredi férié EU, "
            "amplitude amortie post-breakout. Probable digestion sans nouveau breakout.")
H4_BAIS = ("Double rejet 27807 + cassure 27671 (Day 50%) = pullback technique. "
           "Cibles 27641 (Midnight) → 27535 (Day L). Setup peu probable vu momentum.")

# ════════════════════════════════════════════════════════════════════════════
#  SECTION 6B — DAILY
# ════════════════════════════════════════════════════════════════════════════

D1_STRUCT = [
    "Daily Bull (M) intact — CHoCH Cont, Expansion 531 pts.",
    "Avril clôturé : Nasdaq +15% MTD, S&P close > 7200 record historique, best month since 2020.",
    "Records SP500/Nasdaq successifs Apr 27 → Apr 30 → May 1 (intraday today), momentum exceptionnel.",
    "Bougie Daily du jour : continuation breakout post-Mag 7 + AAPL beat + ISM beat.",
    "Pattern : digestion réussie post-records, breakout confirmé par catalyseurs ce matin.",
]

D1_MACRO = [
    "Catalyseurs binaires AUJOURD HUI :",
    "- 16h00 Paris : ISM Manufacturing avril 54.0 BEAT (publié - bullish marché)",
    "- AAPL +4% post-beat hier soir (continuation)",
    "Géopolitique : Iran/Hormuz fermé (largest supply disruption IEA), Trump blocus naval",
    "Énergie : WTI ~106 USD stable, Brent modéré post-pic 126 hier",
    "FOMC mer : 8-4 hold 3.50-3.75%, Powell hawkish oil/inflation (FINAL meeting)",
    "Mag 7 wrap : GOOG/AMZN beats, META -9% (capex 125-145B), MSFT mixed",
    "Sentiment : F&G 67 Greed (+1), Nasdaq +15% avril (best since 2020)",
    "Spécifique : vendredi 1er mai férié EU (May Day) — volume amorti mais momentum US fort",
    "Semaine prochaine : NFP avril vendredi 8 mai 14h30 Paris",
]

D1_HAUS  = "Continuation Bull post-ISM beat + AAPL momentum + Mag 7 digestion - cible ATH new highs continus"
D1_RANGE = "Consolidation 27600-27900 digestion records + earnings + ISM avant nouvelles données macro"
D1_BAIS  = "Choc Iran week-end OU profit-taking massif - pullback vers 27500 (Day L cassé)"

# ════════════════════════════════════════════════════════════════════════════
#  SECTION 6C — M5
# ════════════════════════════════════════════════════════════════════════════

M5_STRUCT = [
    "Pre-NY DOWN 137 pts (FAIBLE) figé en mode Fige — swing pré-NY 27672 → 27535.",
    "Direction JCO BAISSIÈRE figée 15h30 Paris (snapshot indicateur).",
    "MAIS breakout massif post-ISM 16h00 : prix passe de 27609 → 27795 (+186 pts en 1h).",
    "Multi-TF tout Bull (M) confirmé : 15m + 4H + D, CHoCH Bull sur 15m/4H.",
    "Position actuelle 27795.07 = au-dessus de TOUS les niveaux Pre-NY (78.6%, 100%, Midnight).",
    "Volume post-ISM élevé, momentum très haussier — vendredi mais énergie haussière puissante.",
]

M5_BIAIS = [
    "BAISSIÈRE figée par dashboard MAIS REALITÉ HAUSSIÈRE — breakout invalide setup SHORT initial.",
    "Setup principal LONG sur pullback : entrée 27671 (Day 50%) ou 27641 (Midnight NY) si retracement.",
    "Cibles LONG : 27807 (Day H) → 27850 → 27900-28000 (cibles psychologiques).",
    "SL strict : sous 27641 (Midnight NY) — invalidation rotation Bull.",
    "Setup ALT SHORT (peu probable) : double rejet Day H + cassure 27671 → cible 27641.",
    "Risque : digestion latérale post-breakout, pas de moyenne sur SHORT contrariant.",
    "Size NORMALE : vendredi férié EU mais momentum US fort, ne pas tenir au-dessus de 21h45 Paris.",
]

# ════════════════════════════════════════════════════════════════════════════
#  SECTION 7 — SYNTHÈSE FINALE
# ════════════════════════════════════════════════════════════════════════════

SYN_HAUS_TRIG  = "Défense 27671 (Day 50%) sur pullback puis cassure 27807 (Day H) avec volume"
SYN_HAUS_CIBLE = "27850 (extension breakout) → 27900-28000 (cibles psychologiques)"
SYN_RANGE_TRIG  = "Maintien 27671-27807 jusqu'à clôture US 22h"
SYN_RANGE_CIBLE = "27671-27807 (pré-breakout digestion)"
SYN_BAIS_TRIG  = "Double rejet 27807 + cassure 27671 (Day 50%) avec volume"
SYN_BAIS_CIBLE = "27641 (Midnight NY) → 27535 (Day L) si choc géopolitique"

SYNTHESE = (
    "Direction BAISSIÈRE figée par dashboard JCO (Pre-NY DOWN ▼ 137 pts FAIBLE) MAIS situation "
    "complètement renversée : breakout matin post-ISM Manufacturing 54.0 BEAT a invalidé le setup "
    "SHORT au 78.6%/Midnight. Prix 27795 au-dessus de TOUS les niveaux Pre-NY (78.6%, 100%, Midnight). "
    "Catalyseurs négatifs résiduels : direction dashboard discordante, WTI 106 USD persistant, "
    "META/MSFT semaine -8.6%/-3.9% (capex AI), risque pullback technique post-rally. Catalyseurs "
    "positifs forts : ISM Manufacturing avril 54.0 BEAT (strongest since May 22), AAPL +4% post-beat, "
    "multi-TF tout Bull (M) confirmé, S&P/Nasdaq fresh intraday records, Apple/AMD/INTC back at highs. "
    "Setup PRIMAIRE LONG : entrée pullback 27671 (Day 50%) ou 27641 (Midnight NY). Cibles : 27807 (Day H) "
    "→ 27850 → 27900-28000. SL strict sous 27641 (Midnight). Setup ALT SHORT (peu probable) : double "
    "rejet Day H + cassure 27671 → 27641 → 27535. Catalyseurs BINARY : ISM DÉJÀ publié BEAT (catalyseur "
    "positif déjà digéré), vendredi férié EU = volume amorti, NFP vendredi prochain 8 mai. Gestion "
    "risque : SIZE NORMALE, pas de moyenne sur SHORT contrariant, ne pas tenir au-dessus 21h45 Paris. "
    "Lecture sentiment : F&G 67 Greed proche extreme (75+), Nasdaq +15% avril best since 2020. "
    "Méfiance : direction dashboard figée discordante avec breakout — privilégier la réalité du prix "
    "(LONG) sur la convention figée (SHORT)."
)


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
    """Liste [(label, texte), ...] → 'label|texte § label|texte § ...'.
    Sauts de ligne dans texte préservés (convertis en <br/> par generate_pdf.py)."""
    return " § ".join(f"{lbl}|{txt}" for (lbl, txt) in week_list)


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
