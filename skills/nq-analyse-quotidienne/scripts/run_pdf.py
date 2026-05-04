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

DATE        = "4 Mai 2026"
DATE_FILE   = "04mai2026"
HEURE       = "15h00"

DIRECTION   = "BAISSIÈRE"          # depuis dashboard JCO Direction Pre-NY DOWN ▼
DAY_HIGH    = 27964.44             # = 100% (extrémité ANCIENNE en BAISSIÈRE)
DAY_LOW     = 27662.57             # = 0% (extrémité RÉCENTE confirme BAISSIÈRE)
DAY_OPEN    = 27929.94             # Midnight NY proxy
PRICE_NOW   = 27831.82
MIDNIGHT_NY = 27929.94
PRE_NY_AMP  = 301.9
PRE_NY_QUAL = "MODÉRÉE"
PRE_NY_MODE = "Dynamique"

# Probabilités scénarios (somme = 100)
PROBAS = {"haus": 20, "range": 35, "bais": 45}

# Fear & Greed
FG_SCORE = 67
FG_ZONE  = "Greed"
FG_HISTORY = [
    ("Aujourd hui", 67, "Greed"),
    ("Veille",      67, "Greed"),
    ("1 sem.",      63, "Greed"),
    ("1 mois",      22, "Extreme Fear"),
]

# Bloc 5A — Image earnings (skill earnings-nasdaq, semaine 4-8 mai)
EARNINGS_IMAGE_PATH = r"C:\Users\jcornier\claudeverstradingview\skills\earnings-nasdaq\outputs\earnings_4_8_mai_2026_p1.png"

# Bloc 5B — Synthèse semaine jour-par-jour (convention narrative causale)
# Format : 1 phrase factuelle + 1 phrase causale préfixée par "→"
WEEK_SYNTHESE = [
    ("Lundi 4",
     "Reprise post-records vendredi (SP500/Nasdaq ATH) sur fond de réescalade Iran/Hormuz : Brent +3.6% à 112 USD, WTI +3.5% à 105.\n"
     "→ Pre-NY DOWN 302 pts MODÉRÉE pose le ton : marché digère les records pendant que la prime de risque géopol grimpe, semaine sans Mag 7 pour amortir."),
    ("Mardi 5",
     "Triple AMC tech-relevant : Palantir (AI/govt), AMD (datacenter MI300 vs NVDA), Toyota. Shell BMO en bénéficiaire oil.\n"
     "→ AMD = test grandeur nature du momentum AI post-Mag 7 — un beat dovish sur datacenter capex pourrait réinjecter de l'optimisme tech ; un miss accentuerait le doute META-style."),
    ("Mercredi 6",
     "Disney AMC (streaming/parks/ESPN) + Uber AMC (mobility/AV).\n"
     "→ Disney sera lu comme thermomètre conso discrétionnaire : si beat + guidance forte, signe que le consommateur US absorbe le choc oil ; sinon, narrative récessionniste se renforce avant NFP."),
    ("Jeudi 7",
     "Pfizer BMO (pipeline obesity post-COVID) + HSBC BMO (exposition Asie/HK).\n"
     "→ Journée pré-NFP de positionnement : flux défensifs vers pharma probables, banques européennes lues comme proxy growth global — risk-off s'installe avant data."),
    ("Vendredi 8",
     "[À venir] NFP avril 14h30 Paris (BLS) — référence mars +178K (vs 60K attendu). Airbnb BMO en parallèle.\n"
     "→ Donnée structurelle de la semaine : un beat consoliderait le narrative \"économie résistante malgré oil shock\", un miss enclencherait le pivot Fed et un rally bonds/tech."),
]
WEEK_SYNTHESE_TITRE = "5B / SYNTHÈSE DE LA SEMAINE — 4 AU 8 MAI"

# ════════════════════════════════════════════════════════════════════════════
#  SYNTHÈSE ENRICHIE PAGE 1
# ════════════════════════════════════════════════════════════════════════════

SYN_BIAIS = (
    "BAISSIÈRE confirmée par 2 sources : dashboard JCO Direction Pre-NY DOWN ▼ + label 0% en BAS (27662). "
    "Amplitude Pre-NY 301.9 pts (MODÉRÉE) — conviction directionnelle réelle. Catalyseur dominant : "
    "réescalade Iran/Hormuz (Brent +3.6% à 112), ship US warship reports — flux risk-off cohérents avec "
    "BAISSIÈRE. Semaine sans Mag 7 = peu d'amortisseurs haussiers."
)

SYN_SETUP = (
    "<b>SHORT</b> primaire au 78.6% (27899) ≈ Midnight NY (27929) — <b>double obstacle</b> classique. "
    "Zone OTE 61.8-78.6% (27849-27899) prioritaire. SL strict au-dessus 100% (27964). "
    "Cibles : 50% (27813) → 38.2% (27777) → 0% (27662) → -19/-75 pts (P50/P90). "
    "SIZE NORMALE — amp Pre-NY MODÉRÉE permet une exécution propre."
)

SYN_CIBLES_RAW = [
    "27813 (50% Day) — pivot médian",
    "27777 (38.2%) — support technique",
    "27662 (Day L, 0%) — invalidation rotation Bull",
    "Extensions : -19 (P50, 39 pts) → -38 (P75, 55 pts) → -75 pts (P90, NY full)",
]

CAT_NEG = [
    ("📉", "Direction Pre-NY DOWN 301.9 pts MODÉRÉE (dashboard JCO autoritative)"),
    ("🛢️", "Brent +3.6% à 112 USD, WTI +3.5% à 105 — réescalade Iran/Hormuz"),
    ("⚠️", "Reports d'attaque iranienne sur warship US, ship turned back from Hormuz"),
    ("📊", "Pas de Mag 7 cette semaine = peu de catalyseurs haussiers (NVDA reporté 20 mai)"),
    ("💰", "Exxon CEO : « le marché n'a pas vu l'impact total » du conflit Iran"),
]

CAT_POS = [
    ("✅", "Heritage AAPL +4% vendredi (rev 111.2B / EPS 2.01 / +3.4% AMC) reste fresh"),
    ("📈", "S&P 500 / Nasdaq ATH vendredi 1er mai, momentum LT préservé"),
    ("💚", "F&G 67 Greed maintenu — sentiment toujours positif malgré Iran"),
    ("🚀", "Nasdaq +15% MTD avril (best month since 2020) — base solide"),
    ("🎯", "AMD AMC mardi peut réinjecter optimisme AI si beat datacenter"),
]

CAT_BIN = [
    ("🇮🇷", "Iran/Hormuz : monitoring continu, Trump plans \"free\" stranded ships"),
    ("📅", "NFP avril vendredi 8 mai 14h30 Paris — référence mars +178K vs 60K attendu"),
    ("⚡", "Mardi AMC : PLTR + AMD (test momentum AI post-Mag 7)"),
    ("🎬", "Mercredi AMC : Disney (thermomètre conso) + Uber"),
]

BANDEAU_FALLBACK = (
    "BIAIS BAISSIÈRE — Pre-NY DOWN 302 pts MODÉRÉE | Iran/Hormuz reescalation, Brent 112 (+3.6%) | "
    "Setup SHORT au 78.6%/Midnight | F&G 67 Greed | Pas de Mag 7 cette semaine"
)

# ════════════════════════════════════════════════════════════════════════════
#  SECTION 1 — CONTEXTE BIAIS
# ════════════════════════════════════════════════════════════════════════════

CTX_H = (
    "Rebond technique post-pullback overnight",
    "Setup LONG seulement si reclaim 78.6% (27899) + cassure 100% (27964) avec volume — invalidation "
    "BAISSIÈRE et continuation rallye vendredi. Trigger : désescalade rapide Iran (Trump \"free ships\" "
    "concrétisé), AMD beat AMC mardi. Probabilité limitée : la prime géopol pèse, et pas de Mag 7 pour "
    "soutenir le narrative haussier."
)

CTX_N = (
    "Range serré pré-AMD/Disney + attente NFP",
    "Marché en consolidation : lundi sans catalyseur tech, Iran en latence, attente AMD mardi AMC + "
    "Disney mercredi + NFP vendredi. Range probable 27662-27964 (Day H/L), test possible des extrêmes "
    "sans cassure franche jusqu'à clarté géopol et data macro."
)

CTX_B = (
    "Continuation Pre-NY DOWN sur catalyseur Iran",
    "Setup SHORT primaire au double obstacle 78.6% (27899) / Midnight NY (27929) — résistance classique. "
    "Aligné dashboard JCO + flux risk-off oil. Trigger : nouvelle escalade Iran (warship attack confirmé, "
    "Hormuz tanker hit), Brent >115 USD, simple rejet technique zone OTE. Cibles 50% → 38.2% → 0% → "
    "extensions P50/P90 (-39 à -75 pts NY)."
)

CTX_SOURCES = [
    ("TheStreet",       "ce matin",     "NQ futures +0.11% à 27866, Iran war news pèse"),
    ("CNBC",            "ce matin",     "Oil prices rising, Trump plans \"free\" ships stranded Hormuz"),
    ("Cryptonomist",    "ce matin",     "Brent +3.61% à 112.08, WTI +3.54% à 105.55"),
    ("CNBC",            "1er mai",      "Exxon CEO : oil market « hasn't seen full impact » Iran war"),
    ("ING Think",       "récent",       "Forecasts oil revised higher, Hormuz disruption persiste"),
    ("CNN Money",       "à jour",       "F&G 67 Greed maintenu vs vendredi"),
    ("Indicateur M5",   "13h00 UTC",    "Direction DOWN, Day H 27964 / L 27662 / 50 27813 / Midnight 27929 / 78.6 27899, prix 27831"),
]

# ════════════════════════════════════════════════════════════════════════════
#  SECTION 2 — VOLATILITÉ TF
# ════════════════════════════════════════════════════════════════════════════

H4_VOL_LABEL = "MODÉRÉE ★★★ — Pre-NY 302 pts"
H4_VOL_INFO  = "Pre-NY DOWN 301.9 pts MODÉRÉE | Day H/L = 302 pts | ATR H4 zone 250-400 pts post-records"

VIX_LABEL = "MODÉRÉ — F&G 67 Greed maintenu"
VIX_INFO  = ("F&G 67 Greed inchangé vs vendredi 67 | F&G a +45 pts vs 1 mois (22→67) | "
             "VIX neutral malgré Iran — marché refuse pour l'instant la panique, momentum sentiment positif")

WTI_LABEL = "FORTE HAUSSE — WTI 105.55 USD (+3.54%)"
WTI_INFO  = ("Brent 112.08 USD (+3.61%), WTI 105.55 USD (+3.54%) | Réescalade Iran/Hormuz | "
             "Hormuz fermé (largest disruption history IEA) | Trump plans \"free\" stranded ships | "
             "Risque récession globale si Brent >125 USD sustained (analystes)")

# ════════════════════════════════════════════════════════════════════════════
#  SECTION 3 — NEWS (min 10, 4+ angles distincts)
# ════════════════════════════════════════════════════════════════════════════

NEWS = [
    ("✓ overnight",  "Iran/Hormuz",          5, "Reports attaque warship US, ship turned back, oil surges",      "RISQUE"),
    ("✓ ce matin",   "Brent / WTI",          5, "Brent +3.6% à 112.08 USD, WTI +3.5% à 105.55 USD",              "RISQUE"),
    ("✓ ce matin",   "NQ Futures",           3, "Premarket +0.11% à 27866, futures down sur Iran news",           "INFO"),
    ("✓ ce matin",   "Trump",                4, "Plans \"free\" ships stranded Hormuz, désescalade tentée",       "MODÉRÉ"),
    ("✓ 1er mai",    "Heritage AAPL",        4, "+4% vendredi sur Q2 beat (rev 111.2B / EPS 2.01)",               "FORT"),
    ("✓ avril",      "Nasdaq performance",   4, "+15% MTD avril, best month since 2020 (record close vendredi)", "RECORD"),
    ("Lun 4 22h",    "Palantir AMC",         4, "AI/govt revenue, retail favorite, Est. EPS $0.13",               "MODÉRÉ"),
    ("Lun 4 22h",    "Toyota AMC",           3, "FY guidance + tariff impact, Est. EPS $4.20",                    "INFO"),
    ("Mar 5 22h",    "AMD AMC",              5, "Test momentum AI post-Mag 7, datacenter MI300 vs NVDA",          "FORT"),
    ("Mer 6 22h",    "Disney AMC",           4, "Streaming/ESPN/parks, thermomètre conso discrétionnaire",        "MODÉRÉ"),
    ("Jeu 7 BMO",    "Pfizer / HSBC",        3, "Pharma + banque Asie, flux défensifs pré-NFP",                   "INFO"),
    ("Ven 8 14h30",  "NFP avril",            5, "BLS — référence mars +178K (vs 60K attendu beat majeur)",        "RISQUE"),
]

# ════════════════════════════════════════════════════════════════════════════
#  SECTION 5 — EARNINGS (utilisé en fallback uniquement, image 5A active)
# ════════════════════════════════════════════════════════════════════════════

EARNINGS_TITRE = "5A / EARNINGS Q1 2026 — SEMAINE 4-8 MAI (post-Mag 7)"

EARNINGS = [
    ("★ PLTR",  "Tech",     "AMC ce soir",        "AI/govt, EPS $0.13 / Rev $872M"),
    ("★ TM",    "Auto",     "AMC ce soir",        "Toyota, FY guidance + tariffs"),
    ("★ AMD",   "Semi",     "AMC mardi",          "Test AI momentum, datacenter MI300"),
    ("★ SHEL",  "Énergie",  "BMO mardi",          "Beneficiaire oil $112"),
    ("★ RACE",  "Auto",     "BMO mardi",          "Ferrari, marges + tariffs"),
    ("★ DIS",   "Streaming","AMC mercredi",       "Disney : streaming + parks + ESPN"),
    ("★ UBER",  "Tech",     "AMC mercredi",       "Mobility + delivery + AV"),
    ("★ PFE",   "Pharma",   "BMO jeudi",          "Pipeline obesity post-COVID"),
    ("★ HSBC",  "Finance",  "BMO jeudi",          "Asia/HK exposure"),
    ("★ ABNB",  "Tech",     "BMO vendredi",       "Demande voyages été"),
    ("✓ AAPL",  "Tech",     "Beat vendredi",      "Rev 111.2B (+1.7%), EPS 2.01 (+3.6%), +3.4% AMC"),
]

# ════════════════════════════════════════════════════════════════════════════
#  SECTION 6A — H4
# ════════════════════════════════════════════════════════════════════════════

H4_STRUCT = [
    "Multi-TF Trend non disponible aujourd'hui (indicateur JCO Swings Trend Multi TF non chargé sur le chart).",
    "Heritage vendredi 1er mai : SP500/Nasdaq fresh records, Day H 27904, AAPL +4% post-earnings.",
    "Overnight 4 mai : pullback significatif overnight de 302 pts (Day H 27964 → Day L 27662).",
    "Cause : réescalade Iran/Hormuz (warship reports, oil +3.5%) — flux risk-off géopol.",
    "Session NY AM : marché entre 50% (27813) et 61.8% (27849), retracement ~56% du Pre-NY swing.",
    "Pas de Mag 7 pour amortir cette semaine — sensibilité accrue aux nouvelles géopolitiques et AMD AMC mardi.",
]

H4_POS = ("Prix 27831.82 entre 50% (27813) et 61.8% (27849) — retracement ~56% du Pre-NY swing DOWN. "
          "Sous Midnight NY (27929) et Day H (27964). Très proche du bottom OTE.")

H4_RES = [
    "27849 (61.8%) — bottom OTE, premier obstacle SHORT",
    "27899 (78.6%) — top OTE, résistance majeure",
    "27929 (Midnight NY) — pivot session, double obstacle avec 78.6%",
    "27964 (Day H / 100%) — résistance ultime, invalidation SHORT",
]

H4_SUP = [
    "27813 (50% Day) — pivot médian, support immédiat",
    "27777 (38.2%) — premier support technique",
    "27662 (0% / Day L) — support majeur, end of Pre-NY swing",
    "Extensions 127.2 / 161.8 / 200% : 27580 / 27476 / 27360 (masquées sur chart M5)",
]

H4_HAUS = ("Reclaim 78.6% (27899) + cassure 100% (27964) = invalidation BAISSIÈRE, continuation "
           "rallye vendredi. Cible ATH new highs si AMD beat mardi + désescalade Iran.")
H4_RANGE = ("Consolidation 27662-27964 jusqu'à AMD AMC mardi puis Disney mercredi puis NFP vendredi. "
            "Lundi calme, peu de catalyseurs aujourd'hui.")
H4_BAIS = ("Rejet 78.6%/Midnight (double obstacle 27899-27929) + cassure 50% (27813) = continuation "
           "Pre-NY DOWN, cible 38.2 → 0% → extensions P50/P90 (-39 à -75 pts).")

# ════════════════════════════════════════════════════════════════════════════
#  SECTION 6B — DAILY
# ════════════════════════════════════════════════════════════════════════════

D1_STRUCT = [
    "Daily structure post-records — vendredi 1er mai close à des ATH (Day H 27904).",
    "Avril clôturé : Nasdaq +15% MTD, S&P close > 7200, best month since 2020.",
    "Bougie Daily du jour : pullback overnight significatif (302 pts) sur news Iran.",
    "Pattern : digestion post-Mag 7 superweek + AAPL beat, nouveau cycle de risque géopolitique.",
    "Multi-TF data partiellement indisponible (Swings Trend Multi TF non chargé).",
]

D1_MACRO = [
    "Catalyseurs binaires DE LA SEMAINE :",
    "- Iran/Hormuz : monitoring continu, Trump plans \"free\" ships",
    "- Mardi 5 mai AMC : AMD (test momentum AI post-Mag 7)",
    "- Mercredi 6 mai AMC : Disney (thermomètre conso)",
    "- Vendredi 8 mai 14h30 Paris : NFP avril (référence mars +178K beat)",
    "Géopolitique : Iran/Hormuz réescalation, attaque warship US reportée",
    "Énergie : Brent 112 USD (+3.6%), WTI 105 USD (+3.5%) — risque récession si Brent >125",
    "Earnings : pas de Mag 7 cette semaine (NVDA reporté 20 mai), focus AMD/Disney/Pfizer/Airbnb",
    "Sentiment : F&G 67 Greed maintenu malgré Iran, Nasdaq +15% MTD avril",
]

D1_HAUS  = "Désescalade Iran rapide + AMD beat + NFP modéré - retour ATH continuation rallye"
D1_RANGE = "Consolidation 27500-28000 digestion records + earnings + attente Iran/NFP"
D1_BAIS  = "Iran escalation (Brent >115) OU AMD miss OU NFP fort hawkish - cassure 27500"

# ════════════════════════════════════════════════════════════════════════════
#  SECTION 6C — M5
# ════════════════════════════════════════════════════════════════════════════

M5_STRUCT = [
    "Pre-NY DOWN 301.9 pts MODÉRÉE — swing 27964 → 27662, conviction directionnelle réelle.",
    "Direction JCO BAISSIÈRE confirmée par dashboard + label 0% en BAS (convention corrigée 30 avr).",
    "Mode Dynamique (peut bouger en cours de session si breakout).",
    "Mouvements : pullback significatif overnight, rebond technique partiel matin (~56% retracement).",
    "Position actuelle 27831.82 entre 50% (27813) et 61.8% (27849) — bottom OTE en approche.",
    "Volume modéré, lundi sans catalyseur tech US (premier earnings AMC = PLTR ce soir).",
]

M5_BIAIS = [
    "BAISSIÈRE confirmée par dashboard JCO + 2 sources concordantes (label 0% en BAS).",
    "Setup principal SHORT : entrée 78.6% (27899) ≈ Midnight NY (27929) — DOUBLE OBSTACLE classique.",
    "Zone OTE 61.8-78.6% (27849-27899) prioritaire pour scaling, scalp possible au 61.8% si rejet rapide.",
    "Cibles SHORT : 27813 (50) → 27777 (38.2) → 27662 (0%) → extensions -39/-75 pts (P50/P90).",
    "SL strict : au-dessus du 100% (27964) — invalidation rotation Bull post-records.",
    "Setup ALT LONG : reclaim 78.6% + cassure 100% (27964) = continuation rallye vendredi.",
    "Size NORMALE : amp Pre-NY MODÉRÉE permet exécution propre, mais surveiller news Iran intra-day.",
]

# ════════════════════════════════════════════════════════════════════════════
#  SECTION 7 — SYNTHÈSE FINALE
# ════════════════════════════════════════════════════════════════════════════

SYN_HAUS_TRIG  = "Reclaim 78.6% (27899) + cassure 100% (27964) avec volume + désescalade Iran"
SYN_HAUS_CIBLE = "27964 (Day H) → ATH new highs (continuation rallye vendredi)"
SYN_RANGE_TRIG  = "Maintien 27662-27964 jusqu'à AMD AMC mardi puis NFP vendredi"
SYN_RANGE_CIBLE = "27662-27964 (Day H/L)"
SYN_BAIS_TRIG  = "Rejet 78.6%/Midnight (27899-27929) + cassure 50% (27813)"
SYN_BAIS_CIBLE = "27777 (38.2%) → 27662 (Day L, 0%) → extensions -39/-75 pts (P50/P90 NY)"

SYNTHESE = (
    "Direction BAISSIÈRE confirmée par 2 sources concordantes : dashboard JCO Direction Pre-NY DOWN ▼ "
    "+ label 0% en BAS (27662). Amplitude Pre-NY 301.9 pts MODÉRÉE — conviction directionnelle réelle. "
    "Catalyseur dominant : réescalade Iran/Hormuz overnight (Brent +3.6% à 112 USD, WTI +3.5% à 105, "
    "reports d'attaque warship US, ships turned back). Catalyseurs négatifs : Iran escalation, oil shock "
    "persistant, pas de Mag 7 cette semaine pour amortir. Catalyseurs positifs : heritage AAPL +4% "
    "vendredi, Nasdaq +15% MTD avril (best month since 2020), F&G 67 Greed maintenu. Setup PRIMAIRE "
    "SHORT au double obstacle 78.6% (27899) ≈ Midnight NY (27929) — résistance classique zone OTE. "
    "Cibles SHORT : 27813 (50%) → 27777 (38.2%) → 27662 (Day L 0%) → extensions -39 à -75 pts P50/P90. "
    "SL strict au-dessus 100% (27964). Setup ALT LONG : reclaim 78.6% + cassure 100% (27964) = "
    "invalidation BAISSIÈRE, retour ATH. Catalyseurs BINARY semaine : AMD AMC mardi (test AI momentum "
    "post-Mag 7), Disney AMC mercredi (thermomètre conso), NFP vendredi 8 mai (référence mars +178K). "
    "Gestion risque : SIZE NORMALE, surveiller news Iran intra-day, ne pas tenir au-dessus 21h45 Paris. "
    "Lecture sentiment : F&G 67 Greed proche extreme (75+), VIX neutral malgré Iran — marché refuse la "
    "panique mais structure 5B narrative causale alerte sur la fragilité géopol. Limitation : multi-TF "
    "Trend non disponible aujourd'hui (indicateur JCO Swings Trend Multi TF non chargé)."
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
