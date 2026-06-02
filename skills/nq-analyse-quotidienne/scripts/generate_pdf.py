#!/usr/bin/env python3
"""
NQ Analyse NY AM — Générateur PDF quotidien
Usage : voir SKILL.md pour les arguments complets
"""
import argparse, os, sys, re
from datetime import datetime
sys.path.insert(0, os.path.dirname(__file__))

from reportlab.lib.pagesizes import A4
from reportlab.lib import colors
from reportlab.lib.units import cm, mm
from reportlab.platypus import (
    SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle,
    HRFlowable, Image as RLImage, PageBreak, KeepTogether
)
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from fear_greed_gauge import make_fear_greed_gauge

# ── Couleurs ──────────────────────────────────────────────────────────────────
C_BG    = colors.HexColor('#0D0D0D')
C_PANEL = colors.HexColor('#141414')
C_BORDER= colors.HexColor('#2A2A2A')
C_GOLD  = colors.HexColor('#F0B429')
C_WHITE = colors.HexColor('#E8E8E8')
C_GREY  = colors.HexColor('#8A8A8A')
C_RED   = colors.HexColor('#E05252')
C_GREEN = colors.HexColor('#4CAF7D')
C_ORANGE= colors.HexColor('#F97316')
C_YELLOW= colors.HexColor('#FBBF24')

# ── EMOJI → BMP coloré (Helvetica ne supporte pas les emojis Unicode astral) ──
# Substitution par symboles BMP simples + couleur HTML <font color="...">
# Garde la sémantique visuelle (icône + couleur) sans rendu "tofu" carré ".notdef"
EMOJI_MAP = {
    # Direction principale
    "🟢": ("●",  "#4CAF7D"),  # cercle vert
    "🔴": ("●",  "#E05252"),  # cercle rouge
    # Alertes / signaux
    "⚠️": ("▲",  "#F0B429"),  # triangle gold (warning)
    "⚠":  ("▲",  "#F0B429"),  # variante sans VS
    "⛔": ("✗",  "#E05252"),  # croix rouge (stop)
    "🔻": ("▼",  "#E05252"),  # flèche bas rouge
    "📉": ("▼",  "#E05252"),  # idem (chart down)
    "📈": ("▲",  "#4CAF7D"),  # flèche haut vert
    "🚀": ("▲",  "#4CAF7D"),  # rocket = montée
    # Setup / cibles
    "🎯": ("◆",  "#F0B429"),  # losange gold (target)
    "🛡️": ("■",  "#E8E8E8"),  # carré blanc (shield)
    "🛡":  ("■",  "#E8E8E8"),
    # Catalyseurs / events
    "⚡": ("★",  "#F97316"),  # étoile orange (binary)
    "🔥": ("★",  "#F97316"),  # idem (hot)
    "📅": ("►",  "#F0B429"),  # flèche pointe gold (calendar)
    "⏭️": ("►",  "#787B86"),  # flèche grise (next/upcoming)
    "⏭":  ("►",  "#787B86"),
    "💡": ("●",  "#F0B429"),  # cercle gold (idée)
    # Validation
    "✅": ("✓",  "#4CAF7D"),  # check vert
    "❌": ("✗",  "#E05252"),  # croix rouge
    "✓":  ("✓",  "#4CAF7D"),  # déjà BMP, on s'assure de la couleur (utilisé en news ✓ heure)
    "✗":  ("✗",  "#E05252"),  # idem
    "★":  ("★",  "#F0B429"),  # déjà BMP, gold (news ★ à venir)
    "💚": ("♥",  "#4CAF7D"),  # coeur vert
    "🏆": ("★",  "#F0B429"),  # étoile gold (trophée)
    # Secteurs / thèmes
    "🛢️": ("◆",  "#787B86"),  # losange gris (oil)
    "🛢":  ("◆",  "#787B86"),
    "💰": ("◆",  "#F0B429"),  # losange gold (money)
    "📊": ("◆",  "#E8E8E8"),  # losange blanc (data/chart)
    "💼": ("◆",  "#1565C0"),  # losange bleu (finance)
    "🏦": ("■",  "#1565C0"),  # carré bleu (banque)
    "🍎": ("●",  "#E05252"),  # cercle rouge (Apple)
    "🎬": ("●",  "#BF360C"),  # cercle corail (cinéma/streaming)
    "🛍️": ("●",  "#F97316"),  # cercle orange (shopping)
    "🛍":  ("●",  "#F97316"),
    "✈️": ("►",  "#E8E8E8"),  # flèche blanche (avion)
    "✈":  ("►",  "#E8E8E8"),
    "🎤": ("◆",  "#F0B429"),  # losange gold (mic)
    # Drapeaux → losanges colorés
    "🇮🇷": ("◆",  "#E05252"),  # rouge (Iran)
    "🇪🇺": ("◆",  "#2962FF"),  # bleu (UE)
    "🇺🇸": ("◆",  "#2962FF"),  # bleu (US)
    "🔵": ("●",  "#2962FF"),
    # Paix / désescalade
    "🕊️": ("◆",  "#4CAF7D"),  # losange vert (paix)
    "🕊":  ("◆",  "#4CAF7D"),
    # Flèches Geometric Shapes (pas dans CP1252) → angle quotes
    "◀":  ("‹",  "#F0B429"),  # left-pointing
    "▶":  ("›",  "#F0B429"),  # right-pointing
}


def replace_emojis(text):
    """Remplace les emojis Unicode astral par symboles BMP colorés (HTML font color).
    Helvetica/Times built-in ReportLab n'ont pas les glyphs emoji → tofu carré.
    Cette fonction applique la table EMOJI_MAP. Idempotente (string sans emoji passe inchangé).
    À appeler sur tout passage user-fourni avant rendu Paragraph."""
    if not text:
        return text
    for emoji, (sym, col) in EMOJI_MAP.items():
        if emoji in text:
            text = text.replace(emoji, f'<font color="{col}">{sym}</font>')
    return text


PAGE_W, PAGE_H = A4
MARGIN  = 1.8 * cm
USABLE  = PAGE_W - 2 * MARGIN

# ── Styles ────────────────────────────────────────────────────────────────────
_styles = getSampleStyleSheet()

def sty(name, **kw):
    return ParagraphStyle(name, parent=_styles['Normal'], **kw)

S_TITLE = sty('T',  fontSize=19, textColor=C_GOLD,   spaceAfter=2,  leading=23, fontName='Helvetica-Bold')
S_SUB   = sty('S',  fontSize=9,  textColor=C_GREY,   spaceAfter=0,  leading=13, fontName='Helvetica')
S_H1    = sty('H1', fontSize=12, textColor=C_GOLD,   spaceAfter=3,  leading=15, fontName='Helvetica-Bold', spaceBefore=8)
S_H2    = sty('H2', fontSize=9,  textColor=C_GOLD,   spaceAfter=3,  leading=13, fontName='Helvetica-Bold')
S_SMALL = sty('Sm', fontSize=7.5,textColor=C_GREY,   spaceAfter=2,  leading=11, fontName='Helvetica')
S_WARN  = sty('W',  fontSize=8.5,textColor=C_ORANGE, spaceAfter=2,  leading=13, fontName='Helvetica-Bold',
              backColor=colors.HexColor('#1A0F00'), borderPadding=5)
S_GREEN = sty('G',  fontSize=8.5,textColor=C_GREEN,  spaceAfter=2,  leading=13, fontName='Helvetica-Bold',
              backColor=colors.HexColor('#001A08'), borderPadding=5)
S_INFO  = sty('IN', fontSize=8.5,textColor=C_YELLOW, spaceAfter=2,  leading=13, fontName='Helvetica-Bold',
              backColor=colors.HexColor('#1A1400'), borderPadding=5)

BASE_TS = [
    ('BACKGROUND',  (0,0),(-1,0),  C_BORDER),
    ('TEXTCOLOR',   (0,0),(-1,0),  C_GOLD),
    ('FONTNAME',    (0,0),(-1,0),  'Helvetica-Bold'),
    ('FONTSIZE',    (0,0),(-1,0),  8),
    ('FONTSIZE',    (0,1),(-1,-1), 8.5),
    ('TEXTCOLOR',   (0,1),(-1,-1), C_WHITE),
    ('FONTNAME',    (0,1),(-1,-1), 'Helvetica'),
    ('ROWBACKGROUNDS',(0,1),(-1,-1),[C_PANEL, C_BG]),
    ('GRID',        (0,0),(-1,-1), 0.3, C_BORDER),
    ('VALIGN',      (0,0),(-1,-1), 'MIDDLE'),
    ('TOPPADDING',  (0,0),(-1,-1), 4),
    ('BOTTOMPADDING',(0,0),(-1,-1),4),
    ('LEFTPADDING', (0,0),(-1,-1), 6),
    ('RIGHTPADDING',(0,0),(-1,-1), 6),
]

def hr(c=C_BORDER, t=0.5):
    return HRFlowable(width='100%', thickness=t, color=c, spaceAfter=4, spaceBefore=2)

def sec(txt):
    return [Spacer(1, 5), Paragraph(txt, S_H1), hr(C_GOLD, 0.8)]

def sec_with_chart(txt, chart_path, usable_w, ratio=780/1536):
    """Groupe titre + chart dans un KeepTogether pour éviter la séparation inter-page."""
    header = [Spacer(1, 5), Paragraph(txt, S_H1), hr(C_GOLD, 0.8)]
    if chart_path and os.path.exists(chart_path):
        img = RLImage(chart_path, width=usable_w, height=usable_w * ratio)
        return [KeepTogether(header + [img, Spacer(1, 5)])]
    else:
        return header

def cell(txt, color=C_WHITE, bold=False, size=8):
    # replace_emojis appliqué pour éviter les tofu carrés (Helvetica n'a pas les glyphs emoji)
    return Paragraph(replace_emojis(txt), sty(f'c{id(txt)}', fontSize=size, textColor=color,
                               leading=size+3,
                               fontName='Helvetica-Bold' if bold else 'Helvetica'))

def mkt(data, widths, extra=None):
    cw = [w / sum(widths) * USABLE for w in widths]
    t  = Table(data, colWidths=cw, repeatRows=1)
    t.setStyle(TableStyle(list(BASE_TS) + (extra or [])))
    return t

# ── Calculs Fibo ──────────────────────────────────────────────────────────────
FIBO_PCTS   = [38.2, 50.0, 61.8, 70.5, 78.6]
PROBA_REACH = {38.2:0.990, 50.0:0.947, 61.8:0.840, 70.5:0.707, 78.6:0.556}
FIBO_ZONES  = {
    38.2: 'Premier support',
    50.0: 'Pivot mid-range',
    61.8: 'Début OTE ★★★',
    70.5: 'Milieu OTE ★★★★',
    78.6: 'Fin OTE ★★★★★',
}
ENTRY_PLANS = {
    38.2: [38.2, 50.0, 61.8, 70.5, 78.6],
    50.0: [50.0, 61.8, 70.5, 78.6],
    61.8: [61.8, 70.5, 78.6],
    70.5: [70.5, 78.6],
    78.6: [78.6],
}
FCMAP = {38.2:C_GREEN, 50.0:C_YELLOW, 61.8:C_ORANGE, 70.5:C_RED, 78.6:C_RED}

COEF = 0.65
TICK = 2.0


#
# Ratios percentiles NY/PreNY par jour de la semaine
# Source : Pine Script JCO NY Amplitude Levels v1.13 — stats NQ 2024-2026
# Index 0=Lundi ... 4=Vendredi
#
# Sémantique v1.10 (Pine) :
#   P50 = Faible risque (50% jours dépassent — petite amplitude attendue)
#   P90 = Fort risque   (10% jours dépassent — grande amplitude attendue)
#   (P75 ancien "Modéré" supprimé en Pine v1.9 — conservé ici en informatif)
#
DOW_RATIOS = {
    # jour:    (P50_faible, P75_info, P90_fort)
    'Lundi':     (0.65, 0.92, 1.27),
    'Mardi':     (0.77, 1.02, 1.26),
    'Mercredi':  (0.78, 1.22, 1.79),
    'Jeudi':     (0.78, 1.03, 1.33),
    'Vendredi':  (0.70, 0.90, 1.42),
}

# FIBO_COEFF = moyenne des 4 distances inter-niveaux Fibo (0/38.2/50/61.8/78.6)
# (0.382 + 0.118 + 0.118 + 0.168) / 4 = 0.1965
FIBO_COEFF = 0.1965

# AMP_RECO_STEP_RATIO = espacement entre trades successifs (bloc 2B)
# 1er trade à amp_reco, puis trades suivants tous les amp_reco × ratio
# 0.5 → 5 trades, 0.6 → 4 trades (moins de trades, plus espacés)
AMP_RECO_STEP_RATIO = 0.6

# Coefficients Amp Reco — alignés sur Pine v1.13 (changelog v1.11)
# Formule Pine : avg_reco = (amp_ny_P90 + somme_amp_5j) / (N+1)
#   amp_reco_faible = round(AMP_RECO_COEF_FAIBLE × avg_reco)   # 0.30 défaut Pine
#   amp_reco_fort   = round(AMP_RECO_COEF_FORT   × avg_reco)   # 0.20 défaut Pine
AMP_RECO_COEF_FAIBLE = 0.30
AMP_RECO_COEF_FORT   = 0.20
AMP_RECO_N_DAYS      = 5       # somme sur 5 jours précédents (Pine default)


def build_fibo(day_high, day_low, direction, fibo_override, dow='Mercredi', somme_amp_5j=0):
    amp = day_high - day_low  # amplitude Pre-NY

    prices = {}
    for p in FIBO_PCTS:
        if fibo_override.get(p, 0) > 0:
            prices[p] = fibo_override[p]
        elif direction == 'HAUSSIÈRE':
            prices[p] = round(day_high - amp * p / 100)
        else:
            prices[p] = round(day_low  + amp * p / 100)

    if direction == 'HAUSSIÈRE':
        pts = {p: round(day_high - prices[p]) for p in FIBO_PCTS}
    else:
        pts = {p: round(prices[p] - day_low)  for p in FIBO_PCTS}

    amp_e = {p: max(round(pts[p] * COEF / 5) * 5, 5) for p in FIBO_PCTS}

    def dd_max(plan):
        return round(sum(amp * (100 - ep) / 100 for ep in plan) * TICK)

    # Bloc 2A — calcul des amp_ny par percentile × jour (ratios DOW)
    # Sémantique Pine v1.10 :
    #   FAIBLE risque = P50 ratio (mini amp) — 50% jours dépassent
    #   FORT risque   = P90 ratio (maxi amp) — 10% jours dépassent
    ratios = DOW_RATIOS.get(dow, DOW_RATIOS['Mercredi'])
    ratio_faible, ratio_modere, ratio_fort = ratios

    amp_ny_faible = ratio_faible * amp   # P50 × Pre-NY (mini)
    amp_ny_modere = ratio_modere * amp   # P75 × Pre-NY (info uniquement)
    amp_ny_fort   = ratio_fort   * amp   # P90 × Pre-NY (maxi)

    # Bloc 2A — calcul des amp_reco aligné sur Pine v1.13 :
    # Pine utilise UN SEUL avg_reco basé sur amp_ny_P90 (la plus grande) :
    #   avg_reco = (amp_ny_P90 + somme_amp_5j) / (N+1)
    # Puis deux coefficients distincts :
    #   amp_reco_faible = round(0.30 × avg_reco)
    #   amp_reco_fort   = round(0.20 × avg_reco)
    # Fallback rétrocompat si somme_amp_5j = 0 : ancienne formule FIBO_COEFF × amp_ny
    reco_div = AMP_RECO_N_DAYS + 1   # 5 jours + 1 = 6

    if somme_amp_5j > 0:
        # Formule Pine v1.13 — avg unique basé sur P90 (= amp_ny_fort dans notre sémantique)
        avg_reco = (amp_ny_fort + somme_amp_5j) / reco_div
        amp_reco_faible = round(AMP_RECO_COEF_FAIBLE * avg_reco)
        amp_reco_fort   = round(AMP_RECO_COEF_FORT   * avg_reco)
        # Modéré conservé pour compat narrative : avg avec P75 + coef faible
        amp_reco_modere = round(AMP_RECO_COEF_FAIBLE * (amp_ny_modere + somme_amp_5j) / reco_div)
    else:
        # Fallback : ancienne formule FIBO_COEFF × amp_ny (sans historique 5j)
        amp_reco_faible = round(FIBO_COEFF * amp_ny_faible)
        amp_reco_modere = round(FIBO_COEFF * amp_ny_modere)
        amp_reco_fort   = round(FIBO_COEFF * amp_ny_fort)
        avg_reco = 0  # pas calculé en fallback

    return dict(amp=amp, prices=prices, pts=pts, amp_e=amp_e,
                dd_max=dd_max, dow=dow, somme_amp_5j=somme_amp_5j,
                ratio_faible=ratio_faible, ratio_modere=ratio_modere, ratio_fort=ratio_fort,
                amp_ny_faible=amp_ny_faible, amp_ny_modere=amp_ny_modere, amp_ny_fort=amp_ny_fort,
                amp_reco_faible=amp_reco_faible,
                amp_reco_modere=amp_reco_modere,
                amp_reco_fort=amp_reco_fort,
                avg_reco=avg_reco)


def calc_amp_plan(amp_reco, total, tick):
    """Méthode (18 mai 2026, ratio ajusté) :
    - 1er trade à amp_reco
    - Trades suivants tous les amp_reco × AMP_RECO_STEP_RATIO (défaut 0.6)
    - On continue tant que level <= total (amp_estimée du niveau de risque)

    Ex avec ratio=0.6 : amp_reco=100, total=300 → trades [100, 160, 220, 280] = 4 trades
        DD = 200 + 140 + 80 + 20 = 440 pts × tick = USD
    """
    if amp_reco <= 0:
        return 0, 0, []
    entries = []
    step = amp_reco * AMP_RECO_STEP_RATIO  # espacement entre trades suivants
    level = amp_reco                       # premier trade
    while level <= total:
        entries.append(level)
        level += step
    if not entries:
        return 0, 0, []
    dd   = sum(total - e for e in entries)
    pcts = [f'{e / total * 100:.0f}%' for e in entries]
    return len(entries), round(dd * tick), pcts


# ── Détection jour de la semaine depuis args.date ────────────────────────────
MOIS_FR = {
    'janvier':1,'janv':1,'février':2,'fevrier':2,'févr':2,'fevr':2,
    'mars':3,'avril':4,'avr':4,'mai':5,'juin':6,'juillet':7,'juil':7,
    'août':8,'aout':8,'septembre':9,'sept':9,'octobre':10,'oct':10,
    'novembre':11,'nov':11,'décembre':12,'decembre':12,'déc':12,'dec':12,
}
DOW_FR = ['Lundi','Mardi','Mercredi','Jeudi','Vendredi','Samedi','Dimanche']

def detect_dow(date_str):
    """Parse 'JJ Mois AAAA' et retourne nom du jour ('Lundi'...'Vendredi').
       Fallback 'Mercredi' si parsing échoue ou weekend."""
    try:
        # Suffixe ordinal français optionnel : "1er", "2nd", "2nde", "3e", "21ème"…
        m = re.match(r'\s*(\d{1,2})(?:er|nde|nd|ème|e)?\s+([A-Za-zéèûôîàâ]+)\s+(\d{4})', date_str.strip())
        if not m:
            return 'Mercredi'
        jour = int(m.group(1))
        mois_str = m.group(2).lower()
        annee = int(m.group(3))
        mois = MOIS_FR.get(mois_str)
        if not mois:
            return 'Mercredi'
        d = datetime(annee, mois, jour)
        dow_name = DOW_FR[d.weekday()]
        # Si weekend → Mercredi (jour médian, ratios les plus représentatifs)
        if dow_name in ('Samedi','Dimanche'):
            return 'Mercredi'
        return dow_name
    except Exception:
        return 'Mercredi'


# ── Page callback ─────────────────────────────────────────────────────────────
def make_on_page(date_label, footer_note):
    def on_page(canvas, doc):
        canvas.saveState()
        canvas.setFillColor(C_BG)
        canvas.rect(0, 0, PAGE_W, PAGE_H, fill=1, stroke=0)
        canvas.setFont('Helvetica', 7)
        canvas.setFillColor(C_GREY)
        canvas.drawString(MARGIN, 0.8*cm, f'NQ Nasdaq — Session NY A.M. — {date_label}  |  GMT+2  |  {footer_note}')
        canvas.drawRightString(PAGE_W - MARGIN, 0.8*cm, f'Page {doc.page}')
        canvas.restoreState()
    return on_page


# ── Génération PDF ────────────────────────────────────────────────────────────
def generate(args):
    # Parse Fibo override
    fibo_override = {}
    if args.fibo:
        for item in args.fibo.split(','):
            pct_str, val_str = item.split(':')
            fibo_override[float(pct_str)] = round(float(val_str))

    # Parse Fear & Greed history
    fg_history = []
    if args.fg_history:
        for item in args.fg_history.split(','):
            parts = item.split(':')
            fg_history.append((parts[0], int(parts[1]), parts[2]))

    # Détermination du jour de la semaine
    dow = args.dow if args.dow else detect_dow(args.date)

    f = build_fibo(args.day_high, args.day_low, args.direction, fibo_override,
                   dow=dow, somme_amp_5j=args.somme_amp_5j)
    amp        = f['amp']
    prices     = f['prices']
    pts        = f['pts']
    amp_e      = f['amp_e']
    dd_max     = f['dd_max']
    # Nouvelle logique percentiles (v1.3)
    ratio_faible    = f['ratio_faible']
    ratio_modere    = f['ratio_modere']
    ratio_fort      = f['ratio_fort']
    amp_ny_faible   = f['amp_ny_faible']
    amp_ny_modere   = f['amp_ny_modere']
    amp_ny_fort     = f['amp_ny_fort']
    amp_reco_faible = f['amp_reco_faible']
    amp_reco_modere = f['amp_reco_modere']
    amp_reco_fort   = f['amp_reco_fort']

    signe = '–' if args.direction == 'HAUSSIÈRE' else '+'
    ote_lo, ote_hi = prices[61.8], prices[78.6]

    OUTPUT = os.path.join(args.output_dir, f'NQ_Analyse_NY_AM_{args.date_file}.pdf')
    doc    = SimpleDocTemplate(OUTPUT, pagesize=A4,
                               leftMargin=MARGIN, rightMargin=MARGIN,
                               topMargin=1.5*cm, bottomMargin=1.5*cm)
    story  = []

    footer = f'{args.fg_score} {args.fg_zone} | {args.direction} | Amp {amp:.0f} pts'
    on_page = make_on_page(args.date, footer)

    # ── HEADER ────────────────────────────────────────────────────────────────
    story.append(Paragraph('NASDAQ NQ — ANALYSE SESSION NY A.M.', S_TITLE))
    story.append(Paragraph(
        f'{args.date}  |  {args.heure} Paris  |  Prix : {args.price_now:.0f} pts  |  '
        f'Spread : 2,71 pts  |  Offset +6h (GMT+2)', S_SUB))
    story.append(hr(C_GOLD, 1.2))
    story.append(Spacer(1, 3))
    if args.direction == 'HAUSSIÈRE':
        S_BANDEAU = sty('BH', fontSize=8.5, textColor=C_GREEN, leading=13, fontName='Helvetica-Bold',
                        backColor=colors.HexColor('#001A08'), borderPadding=5)
        DIR_COL    = C_GREEN
        DIR_BG     = colors.HexColor('#001A08')
        DIR_BG_DEEP= colors.HexColor('#002010')
    else:
        S_BANDEAU = sty('BB', fontSize=8.5, textColor=C_RED, leading=13, fontName='Helvetica-Bold',
                        backColor=colors.HexColor('#1A0000'), borderPadding=5)
        DIR_COL    = C_RED
        DIR_BG     = colors.HexColor('#1A0000')
        DIR_BG_DEEP= colors.HexColor('#200000')

    # Synthèse enrichie multi-blocs (si paramètres fournis), sinon fallback bandeau simple
    has_synthese_riche = bool(args.syn_biais or args.syn_setup or args.syn_cibles
                              or args.syn_cat_neg or args.syn_cat_pos or args.syn_cat_binary)

    if has_synthese_riche:
        # Styles dédiés synthèse enrichie
        S_SYN_BIAIS = sty('SYNB', fontSize=9.5, textColor=DIR_COL, leading=13,
                          fontName='Helvetica-Bold', backColor=DIR_BG, borderPadding=5)
        S_SYN_LBL   = sty('SYNL', fontSize=8, textColor=C_GOLD, leading=11,
                          fontName='Helvetica-Bold')
        S_SYN_TXT   = sty('SYNT', fontSize=8.5, textColor=C_WHITE, leading=12,
                          fontName='Helvetica')
        S_SYN_BUL   = sty('SYNBL', fontSize=8, textColor=C_WHITE, leading=12,
                          fontName='Helvetica', leftIndent=8)

        # Bloc 1 : Biais (encadré coloré direction)
        if args.syn_biais:
            story.append(Paragraph(f'BIAIS : {replace_emojis(args.syn_biais)}', S_SYN_BIAIS))
            story.append(Spacer(1, 3))

        # Bloc 2 : Setup + Cibles (panneau gris)
        setup_rows = []
        if args.syn_setup:
            setup_rows.append([
                Paragraph('SETUP', S_SYN_LBL),
                Paragraph(replace_emojis(args.syn_setup), S_SYN_TXT),
            ])
        if args.syn_cibles:
            setup_rows.append([
                Paragraph('CIBLES', S_SYN_LBL),
                Paragraph(replace_emojis(args.syn_cibles), S_SYN_TXT),
            ])
        if setup_rows:
            tbl_setup = Table(setup_rows, colWidths=[USABLE * 0.10, USABLE * 0.90])
            tbl_setup.setStyle(TableStyle([
                ('BACKGROUND',  (0, 0), (-1, -1), C_PANEL),
                ('VALIGN',      (0, 0), (-1, -1), 'TOP'),
                ('TOPPADDING',  (0, 0), (-1, -1), 5),
                ('BOTTOMPADDING',(0, 0), (-1, -1), 5),
                ('LEFTPADDING', (0, 0), (-1, -1), 7),
                ('RIGHTPADDING',(0, 0), (-1, -1), 7),
                ('LINEBEFORE',  (0, 0), (0, -1), 2, DIR_COL),
                ('GRID',        (0, 0), (-1, -1), 0.3, C_BORDER),
            ]))
            story.append(tbl_setup)
            story.append(Spacer(1, 3))

        # Bloc 3 : Catalyseurs (layout adaptatif selon présence NEG / POS / BINARY)
        # Format attendu : items séparés par '§', chaque item 'icône|texte'
        def parse_cat(s):
            items = []
            if not s:
                return items
            for raw in s.split('§'):
                raw = raw.strip()
                if not raw:
                    continue
                if '|' in raw:
                    icon, txt = raw.split('|', 1)
                    items.append((icon.strip(), txt.strip()))
                else:
                    items.append(('•', raw))
            return items

        cat_neg    = parse_cat(args.syn_cat_neg)
        cat_pos    = parse_cat(args.syn_cat_pos)
        cat_binary = parse_cat(args.syn_cat_binary)

        # Style header par catégorie
        S_HDR_NEG = sty('SYNHN', fontSize=8, textColor=C_RED,    leading=11, fontName='Helvetica-Bold')
        S_HDR_POS = sty('SYNHP', fontSize=8, textColor=C_GREEN,  leading=11, fontName='Helvetica-Bold')
        S_HDR_BIN = sty('SYNHB', fontSize=8, textColor=C_ORANGE, leading=11, fontName='Helvetica-Bold')

        # Couleurs de fond par catégorie
        BG_NEG = colors.HexColor('#1A0808')
        BG_POS = colors.HexColor('#081A0F')
        BG_BIN = colors.HexColor('#1A1208')

        def build_cat_inner(items, col_width):
            """Mini-table verticale des bullets pour une catégorie."""
            if not items:
                return Table([['']], colWidths=[col_width])
            rows = [[Paragraph(f'{replace_emojis(icon)}  {replace_emojis(txt)}', S_SYN_BUL)] for icon, txt in items]
            inner = Table(rows, colWidths=[col_width])
            inner.setStyle(TableStyle([
                ('VALIGN',       (0, 0), (-1, -1), 'TOP'),
                ('TOPPADDING',   (0, 0), (-1, -1), 1),
                ('BOTTOMPADDING',(0, 0), (-1, -1), 1),
                ('LEFTPADDING',  (0, 0), (-1, -1), 0),
                ('RIGHTPADDING', (0, 0), (-1, -1), 0),
            ]))
            return inner

        def make_cat_block(cats):
            """cats = liste de tuples (items, titre, S_HDR, BG_color).
            Construit une Table à 1 ligne et N colonnes équilibrées."""
            if not cats:
                return None
            n = len(cats)
            col_w = USABLE / n
            inner_w = col_w - 14  # marge interne (LEFTPADDING + RIGHTPADDING ≈ 7+7)
            headers = []
            inners  = []
            bgs     = []
            for items, titre, S_HDR, bg in cats:
                headers.append(Paragraph(titre, S_HDR))
                inners.append(build_cat_inner(items, inner_w))
                bgs.append(bg)
            tbl = Table([headers, inners], colWidths=[col_w] * n)
            style = [
                ('VALIGN',       (0, 0), (-1, -1), 'TOP'),
                ('TOPPADDING',   (0, 0), (-1, -1), 5),
                ('BOTTOMPADDING',(0, 0), (-1, -1), 5),
                ('LEFTPADDING',  (0, 0), (-1, -1), 7),
                ('RIGHTPADDING', (0, 0), (-1, -1), 7),
                ('GRID',         (0, 0), (-1, -1), 0.3, C_BORDER),
                ('LINEBELOW',    (0, 0), (-1, 0),  0.4, C_BORDER),
            ]
            for i, bg in enumerate(bgs):
                style.append(('BACKGROUND', (i, 0), (i, -1), bg))
            tbl.setStyle(TableStyle(style))
            return tbl

        # Construction des catégories actives
        active = []  # liste (items, titre, S_HDR, bg, code)
        if cat_neg:
            active.append((cat_neg,    args.syn_cat_neg_titre,    S_HDR_NEG, BG_NEG, 'N'))
        if cat_pos:
            active.append((cat_pos,    args.syn_cat_pos_titre,    S_HDR_POS, BG_POS, 'P'))
        if cat_binary:
            active.append((cat_binary, args.syn_cat_binary_titre, S_HDR_BIN, BG_BIN, 'B'))

        if active:
            codes = ''.join(c[4] for c in active)
            if codes == 'NPB':
                # 3 catégories → 2 lignes : (NEG + POS) en haut, BINARY pleine largeur en bas
                top    = make_cat_block([(c[0], c[1], c[2], c[3]) for c in active if c[4] in 'NP'])
                bottom = make_cat_block([(c[0], c[1], c[2], c[3]) for c in active if c[4] == 'B'])
                story.append(top)
                story.append(Spacer(1, 2))
                story.append(bottom)
            else:
                # 1 ou 2 catégories → 1 ligne, colonnes équilibrées
                blk = make_cat_block([(c[0], c[1], c[2], c[3]) for c in active])
                story.append(blk)
            story.append(Spacer(1, 4))
    else:
        # Fallback : ancien bandeau simple 1 ligne
        story.append(Paragraph(replace_emojis(args.bandeau), S_BANDEAU))
        story.append(Spacer(1, 4))

    # ── 1. CONTEXTE ───────────────────────────────────────────────────────────
    story += sec('1 / CONTEXTE — BIAIS DIRECTIONNEL')

    # Tableau scénarios si fourni
    if args.ctx_h or args.ctx_n or args.ctx_b:
        def parse_ctx(s, default_label):
            """Format accepté :
            - 'proba:sous_titre:texte'  → ('proba', 'LABEL (sous_titre)', 'texte')
            - 'proba:texte'             → ('proba', 'LABEL', 'texte')
            - 'texte'                   → ('—', 'LABEL', 'texte')
            """
            parts = s.split(':', 2)
            if len(parts) == 3:
                return parts[0].strip(), parts[1].strip(), parts[2].strip()
            elif len(parts) == 2:
                return parts[0].strip(), '', parts[1].strip()
            return '—', '', s.strip()

        ctx_data = [['BIAIS', 'PROBA', 'SUJETS DÉCLENCHEURS']]
        for raw, default_lbl, col in [
            (args.ctx_h, 'HAUSSIER CT', C_GREEN),
            (args.ctx_n, 'NEUTRE / RANGE', C_YELLOW),
            (args.ctx_b, 'BAISSIER', C_RED),
        ]:
            if not raw:
                continue
            proba, sous_titre, texte = parse_ctx(raw, default_lbl)
            biais_txt = f'{default_lbl}\n({sous_titre})' if sous_titre else default_lbl
            ctx_data.append([
                cell(biais_txt, col, True),
                cell(proba, col, True),
                cell(texte, C_WHITE),
            ])
        ct = Table(ctx_data, colWidths=[USABLE*w for w in [0.20, 0.12, 0.68]], repeatRows=1)
        ct.setStyle(TableStyle(list(BASE_TS) + [
            ('VALIGN', (0,0), (-1,-1), 'TOP'),
            ('TOPPADDING',    (0,0),(-1,-1), 6),
            ('BOTTOMPADDING', (0,0),(-1,-1), 6),
        ]))
        story.append(ct)
        story.append(Spacer(1, 6))

    # Tableau sources si fourni
    if args.ctx_sources:
        src_rows = [s.strip() for s in args.ctx_sources.split('§') if s.strip()]
        src_data = [['SOURCE', 'HEURE PARIS', 'INFO CLÉ']]
        for row in src_rows:
            parts = row.split('|')
            if len(parts) >= 3:
                src_data.append([cell(parts[0].strip(), C_GREY), cell(parts[1].strip(), C_GREY), cell(parts[2].strip(), C_WHITE)])
        st2 = Table(src_data, colWidths=[USABLE*w for w in [0.22,0.18,0.60]], repeatRows=1)
        st2.setStyle(TableStyle(list(BASE_TS)))
        story.append(st2)
    story.append(Spacer(1, 8))

    # ── 2. FIBO ───────────────────────────────────────────────────────────────
    story += sec('2 / VOLATILITÉ & NIVEAUX FIBO DU JOUR')

    # Tableau TF introductif (H4 / M5 / VIX / WTI)
    vix_label  = getattr(args, 'vix_label',  None) or '—'
    vix_info   = getattr(args, 'vix_info',   None) or '—'
    wti_label  = getattr(args, 'wti_label',  None) or f'WTI ~{getattr(args,"wti_price","?")}'
    wti_info   = getattr(args, 'wti_info',   None) or '—'
    h4_vol_label = getattr(args, 'h4_vol_label', None) or 'FORTE ★★★★'
    h4_vol_info  = getattr(args, 'h4_vol_info',  None) or f'ATR H4 ~400–600 pts | Supports : {args.h4_sup or "—"}'

    amp_str = f'{amp:.0f} pts'
    dir_str = args.direction
    m5_vol_label = 'FORTE ★★★★' if amp >= 200 else ('MODÉRÉE ★★★' if amp >= 120 else 'FAIBLE ★★')
    m5_vol_col   = C_ORANGE if amp >= 200 else (C_YELLOW if amp >= 120 else C_GREEN)
    m5_vol_info  = (f'Direction {dir_str} | Amplitude {amp_str}\n'
                    f'0% = {args.day_low:.0f}  |  100% = {args.day_high:.0f}\n'
                    f'Prix {args.price_now:.0f}'
                    + (f'  |  Midnight NY : {args.midnight}' if args.midnight else ''))

    def vol_col(lbl):
        """Couleur basée sur le sens du signal pour le marché :
        - Signal positif/calme (VIX bas, WTI baisse, volatilité faible) → vert
        - Signal neutre/modéré → gold
        - Signal négatif/fort (VIX haut, WTI hausse, forte volatilité) → rouge/orange
        """
        l = lbl.upper()
        # Volatilité amplitude
        if 'FORTE' in l or 'ÉLEVÉ' in l:    return C_ORANGE
        if 'MODÉRÉE' in l:                   return C_YELLOW
        if 'FAIBLE' in l:                    return C_GREEN
        # VIX — hausse = mauvais, baisse/réduit = bon
        if 'HAUSSE' in l and 'VIX' in l:     return C_RED
        if 'RÉDUIT' in l or 'BAS' in l:      return C_GREEN
        # WTI — hausse = risque géopolitique = rouge, baisse = bon = vert
        if 'HAUSSE' in l:                    return C_RED
        if 'BAISSE' in l:                    return C_GREEN
        return C_WHITE

    tf_data = [['TF', 'NIVEAU', 'INDICATEURS']]
    tf_data.append(['H4',        cell(h4_vol_label, vol_col(h4_vol_label), True), cell(h4_vol_info, C_WHITE)])
    tf_data.append(['M5',        cell(m5_vol_label, m5_vol_col, True),            cell(m5_vol_info, C_WHITE)])
    tf_data.append(['VIX',       cell(vix_label, vol_col(vix_label), True),       cell(vix_info, C_WHITE)])
    tf_data.append(['WTI/Brent', cell(wti_label, vol_col(wti_label), True),       cell(wti_info, C_WHITE)])

    tft = Table(tf_data, colWidths=[USABLE*w for w in [0.10, 0.28, 0.62]], repeatRows=1)
    tft.setStyle(TableStyle(list(BASE_TS) + [
        ('VALIGN', (0,0), (-1,-1), 'TOP'),
        ('TOPPADDING',    (0,0),(-1,-1), 6),
        ('BOTTOMPADDING', (0,0),(-1,-1), 6),
    ]))
    story.append(tft)
    story.append(Spacer(1, 6))

    # Ligne direction — couleur selon biais
    dir_col    = C_GREEN if args.direction == 'HAUSSIÈRE' else C_RED
    dir_bg     = colors.HexColor('#001A08') if args.direction == 'HAUSSIÈRE' else colors.HexColor('#1A0000')
    S_DIR_LINE = sty('DL', fontSize=8.5, textColor=dir_col, leading=13, fontName='Helvetica-Bold',
                     backColor=dir_bg, borderPadding=4)
    story.append(Paragraph(
        f'Direction : {args.direction}  |  '
        f'Bas (0%) : {args.day_low:.0f}  |  Haut (100%) : {args.day_high:.0f}  |  '
        f'Amplitude : {amp:.0f} pts  |  Heure : {args.heure} Paris  |  '
        f'Zone OTE : {ote_lo}–{ote_hi}'
        + (f'  |  Midnight NY : {args.midnight}' if args.midnight else ''),
        S_DIR_LINE))
    story.append(Spacer(1, 8))

    # 2A — Amplitudes d'entrée recommandées (aligné Pine v1.13)
    story.append(Paragraph(
        f"2A — AMPLITUDES D'ENTRÉE : FAIBLE / FORT — {dow.upper()}",
        S_H2))
    story.append(Paragraph(
        f"Amplitude Pre-NY = {amp:.0f} pts  |  Σ Amp. NY 5j = {round(f['somme_amp_5j'])} pts  |  "
        f"avg_reco = (Amp NY P90 + Σ5j) / 6 = {round(f['avg_reco'])} pts  |  "
        f"Reco Faible = {int(AMP_RECO_COEF_FAIBLE*100)}% × avg · Reco Fort = {int(AMP_RECO_COEF_FORT*100)}% × avg",
        S_SMALL))
    story.append(Spacer(1, 4))

    amp_notes = {
        'FAIBLE':  '50% des jours dépassent (mini)',
        'FORT':    '10% des jours dépassent (maxi)',
    }
    amp_data = [['RISQUE','% DÉP.','RATIO','AMP. NY\n(estimée)','AMP. ENTRÉE\n(recommandée)','NOTE']]
    # Ordre Pine v1.10 : FAIBLE (P50, amp mini) en haut, FORT (P90, amp maxi) en bas
    for label, pct_dep, ratio, amp_ny, amp_reco, zcol in [
        ('FAIBLE', '50%', ratio_faible, amp_ny_faible, amp_reco_faible, C_GREEN),
        ('FORT',   '10%', ratio_fort,   amp_ny_fort,   amp_reco_fort,   C_RED),
    ]:
        amp_data.append([
            cell(label,                    zcol,   True),
            cell(pct_dep,                  C_GREY, True),
            cell(f'{ratio:.2f}x',          C_WHITE, True),
            cell(f'{round(amp_ny)} pts',   C_GREY),
            cell(f'{amp_reco} pts',        zcol,   True),
            cell(amp_notes[label],         C_GREY),
        ])
    at = Table(amp_data,
               colWidths=[USABLE*w for w in [0.11,0.09,0.10,0.17,0.20,0.33]],
               repeatRows=1)
    at.setStyle(TableStyle([
        ('BACKGROUND',  (0,0),(-1,0), C_BORDER),
        ('TEXTCOLOR',   (0,0),(-1,0), C_GOLD),
        ('FONTNAME',    (0,0),(-1,0), 'Helvetica-Bold'),
        ('FONTSIZE',    (0,0),(-1,0), 7.5),
        ('FONTSIZE',    (0,1),(-1,-1),8.5),
        ('FONTNAME',    (0,1),(-1,-1),'Helvetica'),
        ('ROWBACKGROUNDS',(0,1),(-1,-1),[C_PANEL,C_BG]),
        ('GRID',        (0,0),(-1,-1),0.4,C_BORDER),
        ('VALIGN',      (0,0),(-1,-1),'MIDDLE'),
        ('TOPPADDING',  (0,0),(-1,-1),6),
        ('BOTTOMPADDING',(0,0),(-1,-1),6),
        ('LEFTPADDING', (0,0),(-1,-1),4),
        ('RIGHTPADDING',(0,0),(-1,-1),4),
    ]))
    story.append(at)
    story.append(Spacer(1,5))
    story.append(Paragraph(
        f'Jour : {dow}  |  FAIBLE = {amp_reco_faible} pts · FORT = {amp_reco_fort} pts  |  '
        f'1 MNQ = 2$/pt (4 ticks × 0,50$)', S_SMALL))
    story.append(Spacer(1, 12))

    # 2B — Amplitude & Drawdown (référence = Amp NY P90 / FORT, cf Pine)
    story.append(Paragraph(
        "2B — AMPLITUDE & DRAWDOWN — 1 MICRO PAR ENTRÉE",
        S_H2))
    story.append(Paragraph(
        f"Calcul du drawdown maximal par rapport à l'amplitude NY estimée P90/FORT "
        f"({round(amp_ny_fort)} pts) — référence Pine pour avg_reco. "
        f"Trades de 1 micro (MNQ = 2$/pt). 1ère entrée à l'amplitude recommandée, "
        f"entrées suivantes espacées de {int(AMP_RECO_STEP_RATIO*100)}% de l'amplitude recommandée.",
        S_SMALL))
    story.append(Spacer(1, 4))

    dd_data = [['RISQUE', 'AMPLITUDE\n(recommandée)', 'NB ENTRÉES', 'DD MAX']]
    # Ordre Pine v1.10 : FAIBLE (amp_reco la plus grande) en haut, FORT (la plus petite) en bas
    # Référence DD = amp_ny_fort (P90) — cohérent avec Pine où avg_reco utilise P90
    for label, amp_reco, zcol in [
        ('FAIBLE', amp_reco_faible, C_GREEN),
        ('FORT',   amp_reco_fort,   C_RED),
    ]:
        n, dd_usd, _ = calc_amp_plan(amp_reco, amp_ny_fort, TICK)
        dd_data.append([
            cell(label,                zcol,   True),
            cell(f'{amp_reco} pts',    zcol,   True),
            cell(f'{n}',               zcol,   True),
            cell(f'{dd_usd} $',        zcol,   True),
        ])
    ddt = Table(dd_data,
                colWidths=[USABLE*w for w in [0.18, 0.27, 0.22, 0.33]],
                repeatRows=1)
    ddt.setStyle(TableStyle([
        ('BACKGROUND',  (0,0),(-1,0), C_BORDER),
        ('TEXTCOLOR',   (0,0),(-1,0), C_GOLD),
        ('FONTNAME',    (0,0),(-1,0), 'Helvetica-Bold'),
        ('FONTSIZE',    (0,0),(-1,0), 7.5),
        ('FONTSIZE',    (0,1),(-1,-1),8.5),
        ('FONTNAME',    (0,1),(-1,-1),'Helvetica'),
        ('ROWBACKGROUNDS',(0,1),(-1,-1),[C_PANEL,C_BG]),
        ('GRID',        (0,0),(-1,-1),0.4,C_BORDER),
        ('VALIGN',      (0,0),(-1,-1),'MIDDLE'),
        ('TOPPADDING',  (0,0),(-1,-1),6),
        ('BOTTOMPADDING',(0,0),(-1,-1),6),
        ('LEFTPADDING', (0,0),(-1,-1),4),
        ('RIGHTPADDING',(0,0),(-1,-1),4),
    ]))
    story.append(ddt)
    story.append(Spacer(1, 5))
    story.append(Paragraph(
        f'Référence amplitude NY FORT (P90) : {round(amp_ny_fort)} pts  |  '
        f'Espacement entrées : {int(AMP_RECO_STEP_RATIO*100)}% de l\'amplitude recommandée  |  '
        f'1 MNQ = 2$/pt', S_SMALL))

    # ── 3. NEWS ───────────────────────────────────────────────────────────────
    story += sec('3 / NEWS DU JOUR — IMPACT NASDAQ (heures Paris, offset +6h)')
    if args.news:
        STAR_MAP = {1:'★', 2:'★★', 3:'★★★', 4:'★★★★', 5:'★★★★★'}
        # Couleur colonne IMPACT selon nb étoiles
        IMP_COL  = {1:C_GREY, 2:C_GREY, 3:C_YELLOW, 4:C_ORANGE, 5:C_RED}
        # Labels textuels par défaut selon nb étoiles (peut être surchargé par champ 5)
        IMP_LABEL_DEFAULT = {1:'INFO', 2:'FAIBLE', 3:'MODÉRÉ', 4:'FORT', 5:'MAJEUR'}
        # Couleur HEURE PARIS : passé=rouge, en cours=gold, futur=vert
        def heure_col(h):
            h = h.lower()
            if any(x in h for x in ['hier', 'soir', 'matin', '✓', 'vendredi', 'jeudi', 'dim.']):
                return C_RED
            if any(x in h for x in ['continu', 'en cours', 'now']):
                return C_ORANGE
            if any(x in h for x in ['semaine', 'pro', 'mardi', 'mercredi', 'jeudi semaine', 'lundi']):
                return C_YELLOW
            return C_GOLD

        news_rows = [n.strip() for n in args.news.split('§') if n.strip()]
        news_data = [['HEURE PARIS', 'PUBLICATION', 'IMPACT', 'DÉTAIL']]
        for row in news_rows:
            parts = row.split('|')
            if len(parts) >= 4:
                heure_txt = parts[0].strip()
                pub_txt   = parts[1].strip()
                try:
                    imp_n = int(parts[2].strip())
                except ValueError:
                    imp_n = 3
                detail_txt = parts[3].strip()
                # Label textuel : champ 5 optionnel sinon défaut
                imp_label = parts[4].strip() if len(parts) >= 5 and parts[4].strip() else IMP_LABEL_DEFAULT.get(imp_n, 'FORT')
                imp_col   = IMP_COL.get(imp_n, C_YELLOW)
                stars_txt = STAR_MAP.get(imp_n, '★★★')
                h_col     = heure_col(heure_txt)
                # Colonne IMPACT : label + étoiles
                imp_cell  = Paragraph(
                    f'<font color="#{imp_col.hexval()[2:] if hasattr(imp_col,"hexval") else "FBBF24"}"><b>{imp_label}</b></font><br/>'
                    f'<font color="#{imp_col.hexval()[2:] if hasattr(imp_col,"hexval") else "FBBF24"}">{stars_txt}</font>',
                    sty(f'ic{id(row)}', fontSize=8, leading=12, fontName='Helvetica'))

                # Utiliser cell() pour les autres colonnes
                news_data.append([
                    cell(heure_txt, h_col, True),
                    cell(pub_txt, C_YELLOW, True),
                    cell(f'{imp_label}\n{stars_txt}', imp_col, True),
                    cell(detail_txt, C_WHITE),
                ])
        nt = Table(news_data, colWidths=[USABLE*w for w in [0.16, 0.18, 0.12, 0.54]], repeatRows=1)
        nt.setStyle(TableStyle(list(BASE_TS) + [
            ('VALIGN', (0,0), (-1,-1), 'TOP'),
            ('TOPPADDING',    (0,0),(-1,-1), 6),
            ('BOTTOMPADDING', (0,0),(-1,-1), 6),
        ]))
        story.append(nt)
    else:
        story.append(Paragraph('⚠ Section à compléter avec les news collectées (étape 2).',
            sty('nx', fontSize=8, textColor=C_GREY, leading=12, fontName='Helvetica')))

    # ── 4. FEAR & GREED ───────────────────────────────────────────────────────
    gauge_path = os.path.join(args.work_dir, 'fear_greed_gauge_today.png')
    make_fear_greed_gauge(args.fg_score, args.fg_zone, fg_history,
                          gauge_path, width=700, height=280)
    story += sec_with_chart('4 / FEAR & GREED INDEX — SENTIMENT MARCHÉ',
                            gauge_path, USABLE, ratio=280/700)
    story.append(Spacer(1,4))

    if args.fg_score < 20:
        fg_interp = 'EXTREME FEAR — signal achat contrarien historiquement fort'
        fg_col    = C_RED
    elif args.fg_score < 40:
        fg_interp = 'FEAR — pessimisme élevé, opportunités contrariens disponibles'
        fg_col    = C_ORANGE
    elif args.fg_score < 60:
        fg_interp = 'NEUTRAL — marché en équilibre, pas de signal de surchauffe'
        fg_col    = C_YELLOW
    elif args.fg_score < 80:
        fg_interp = 'GREED — optimisme, marge haussière disponible avant surchauffe (>80)'
        fg_col    = C_GREEN
    else:
        fg_interp = 'EXTREME GREED — zone de surchauffe, prudence pour les nouveaux longs'
        fg_col    = C_RED

    story.append(Paragraph(
        f'Score actuel : {args.fg_score} — {fg_interp}',
        sty('fg', fontSize=8, textColor=fg_col, leading=12, fontName='Helvetica-Bold',
            backColor=colors.HexColor('#0A0A0A'), borderPadding=4)))

    # ── 5. EARNINGS ───────────────────────────────────────────────────────────
    # Mode par défaut (si --earnings_image fourni et fichier existe) : image earnings
    # Mode simplifié (fallback) : tableau actuel via --earnings
    if args.earnings_image and os.path.exists(args.earnings_image):
        # Mode image : titre + PNG en grand, KeepTogether pour rester sur même page
        header = [Spacer(1, 5), Paragraph(args.earnings_titre, S_H1), hr(C_GOLD, 0.8)]
        # Calcul dimensions image avec ratio préservé et hauteur plafonnée
        try:
            from reportlab.lib.utils import ImageReader
            ir = ImageReader(args.earnings_image)
            iw, ih = ir.getSize()
            ratio = iw / ih if ih else 1.0
            max_w = USABLE
            max_h = 200 * mm  # plafond hauteur (image earnings recadrée fait ratio ~0.9)
            if max_w / ratio <= max_h:
                target_w = max_w
                target_h = max_w / ratio
            else:
                target_h = max_h
                target_w = max_h * ratio
        except Exception:
            target_w = USABLE
            target_h = USABLE * 0.71  # ratio A4 portrait par défaut
        img = RLImage(args.earnings_image, width=target_w, height=target_h, hAlign='CENTER')
        story.append(KeepTogether(header + [img, Spacer(1, 5)]))
    else:
        # Mode simplifié : tableau actuel via --earnings
        story += sec(args.earnings_titre)
        if args.earnings:
            earn_rows = [e.strip() for e in args.earnings.split('§') if e.strip()]
            earn_data = [['SOCIÉTÉ', 'SECTEUR', 'RÉSULTAT Q1', 'NOTE CLÉ']]
            for row in earn_rows:
                parts = row.split('|')
                if len(parts) >= 4:
                    res = parts[2].strip()
                    rl  = res.lower()
                    if any(x in rl for x in ['+', 'beat', 'record', 'fort', 'forts', 'hausse']):
                        rc = C_GREEN
                    elif any(x in rl for x in ['-', 'miss', 'négatif', 'premarket']):
                        rc = C_RED
                    elif any(x in rl for x in ['semaine', 'prochaine', 'à venir', 'mardi', 'mercredi', 'jeudi', 'soir', '★']):
                        rc = C_YELLOW
                    else:
                        rc = C_GREY
                    earn_data.append([
                        cell(parts[0].strip(), C_WHITE, True),
                        cell(parts[1].strip(), C_GREY),
                        cell(res, rc, True),
                        cell(parts[3].strip(), C_WHITE),
                    ])
            et = Table(earn_data, colWidths=[USABLE*w for w in [0.18, 0.14, 0.20, 0.48]], repeatRows=1)
            et.setStyle(TableStyle(list(BASE_TS) + [
                ('VALIGN', (0,0), (-1,-1), 'TOP'),
                ('TOPPADDING',    (0,0),(-1,-1), 6),
                ('BOTTOMPADDING', (0,0),(-1,-1), 6),
            ]))
            story.append(et)
        else:
            story.append(Paragraph('⚠ Section à compléter avec les earnings du jour.',
                sty('ex', fontSize=8, textColor=C_GREY, leading=12, fontName='Helvetica')))

    # ── 5B. SYNTHÈSE DE LA SEMAINE ────────────────────────────────────────────
    if args.week_synthese:
        # Parse format : "Lundi 27|texte § Mardi 28|texte § ..."
        days_raw = [d.strip() for d in args.week_synthese.split('§') if d.strip()]
        days_data = []
        for raw in days_raw:
            if '|' in raw:
                label, text = raw.split('|', 1)
                days_data.append((label.strip(), text.strip()))

        if days_data:
            # Détection automatique du jour courant pour marquer "◀ auj."
            current_dow = detect_dow(args.date)  # 'Lundi' / 'Mardi' / ...

            # Styles spécifiques bloc 5B
            S_DAY_LBL = sty('5BD', fontSize=9, textColor=C_GOLD, leading=12,
                            fontName='Helvetica-Bold')
            S_DAY_TXT = sty('5BT', fontSize=8.5, textColor=C_WHITE, leading=12.5,
                            fontName='Helvetica')
            S_DAY_TODAY = sty('5BC', fontSize=7.5, textColor=C_GOLD, leading=10,
                              fontName='Helvetica-Oblique')

            # Construction des lignes : pastille gold + label jour | texte
            week_rows = []
            for label, text in days_data:
                # Détecter si c'est le jour courant (ex. "Mardi 28" contient "Mardi")
                is_today = current_dow and current_dow.lower() in label.lower()

                # Cellule gauche : pastille + label + éventuellement "‹ auj."
                # (◀ U+25C0 pas dans CP1252 → ‹ U+2039 est safe Helvetica)
                left_lines = [
                    f'<font color="#F0B429">●</font>  <b>{replace_emojis(label)}</b>',
                ]
                if is_today:
                    left_lines.append('<font color="#F0B429" size="7">‹ auj.</font>')
                left_para = Paragraph('<br/>'.join(left_lines), S_DAY_LBL)

                # Cellule droite : texte du jour (avec retours \n convertis en <br/>)
                text_html = replace_emojis(text).replace('\n', '<br/>')
                right_para = Paragraph(text_html, S_DAY_TXT)

                # Background différencié pour le jour courant
                bg = colors.HexColor('#1A1408') if is_today else None
                week_rows.append((left_para, right_para, bg))

            # Construction de la table : 2 colonnes (label 18% / texte 82%)
            tbl_data = [[lp, rp] for lp, rp, _ in week_rows]
            week_tbl = Table(tbl_data, colWidths=[USABLE * 0.18, USABLE * 0.82])

            # Style : grille fine + backgrounds par ligne
            ts = [
                ('VALIGN',       (0, 0), (-1, -1), 'TOP'),
                ('TOPPADDING',   (0, 0), (-1, -1), 6),
                ('BOTTOMPADDING',(0, 0), (-1, -1), 6),
                ('LEFTPADDING',  (0, 0), (-1, -1), 7),
                ('RIGHTPADDING', (0, 0), (-1, -1), 7),
                ('GRID',         (0, 0), (-1, -1), 0.3, C_BORDER),
                ('LINEBEFORE',   (0, 0), (0, -1), 2, C_GOLD),  # barre gold à gauche
            ]
            # Backgrounds : alternance + jour courant en surbrillance
            for i, (_, _, bg) in enumerate(week_rows):
                if bg:
                    ts.append(('BACKGROUND', (0, i), (-1, i), bg))
                else:
                    ts.append(('BACKGROUND', (0, i), (-1, i), C_PANEL if i % 2 == 0 else C_BG))
            week_tbl.setStyle(TableStyle(ts))

            # Header + table dans KeepTogether
            header_5B = [
                Spacer(1, 8),
                Paragraph(args.week_synthese_titre, S_H1),
                hr(C_GOLD, 0.8),
                Spacer(1, 3),
            ]
            story.append(KeepTogether(header_5B + [week_tbl]))

    # ── PAGE 2 ────────────────────────────────────────────────────────────────
    story.append(PageBreak())

    TS_HTF = TableStyle(list(BASE_TS) + [
        ('VALIGN',        (0,0), (-1,-1), 'TOP'),
        ('TOPPADDING',    (0,0), (-1,-1), 6),
        ('BOTTOMPADDING', (0,0), (-1,-1), 6),
        ('FONTSIZE',      (0,1), (-1,-1), 8.5),
    ])

    # 6A H4
    chart_h4_path = args.chart_h4 or os.path.join(args.work_dir, 'chart_h4.png')
    story += sec_with_chart('6A / TENDANCE H4', chart_h4_path, USABLE)
    h4d = [
        [cell('CRITÈRE', C_GOLD, True), cell('LECTURE', C_GOLD, True), cell('PROBA', C_GOLD, True)],
        [cell('Structure HTF', C_GREY),    cell(args.h4_struct or '⚠', C_WHITE), cell('55 %', C_YELLOW, True)],
        [cell('Position actuelle', C_GREY), cell(args.h4_pos or f'Prix {args.price_now:.0f}', C_WHITE), cell('—', C_GREY)],
        [cell('Résistances H4', C_GREY),   cell(args.h4_res or '—', C_WHITE), cell('—', C_GREY)],
        [cell('Supports H4', C_GREY),      cell(args.h4_sup or '—', C_WHITE), cell('—', C_GREY)],
        [cell('Scénario haussier', C_GREEN, True), cell(args.h4_haus or '—', C_WHITE), cell(args.h4_haus_p or '—', C_GREEN, True)],
        [cell('Scénario range',    C_YELLOW,True), cell(args.h4_range or '—', C_WHITE), cell(args.h4_range_p or '—', C_YELLOW, True)],
        [cell('Scénario baissier', C_RED,  True), cell(args.h4_bais or '—', C_WHITE), cell(args.h4_bais_p or '—', C_RED, True)],
    ]
    ht = Table(h4d, colWidths=[USABLE*w for w in [0.22, 0.60, 0.18]], repeatRows=1)
    ht.setStyle(TS_HTF)
    story.append(ht)
    story.append(Spacer(1,6))

    # 6B Daily
    chart_d1_path = args.chart_d1 or os.path.join(args.work_dir, 'chart_d1.png')
    story += sec_with_chart('6B / VUE DAILY', chart_d1_path, USABLE)
    d1d = [
        [cell('CRITÈRE', C_GOLD, True), cell('LECTURE', C_GOLD, True), cell('PROBA', C_GOLD, True)],
        [cell('Bougie Daily', C_GREY),
         cell(f'O {args.day_open:.0f}  H {args.day_high:.0f}  Amp {amp:.0f} pts', C_WHITE),
         cell('—', C_GREY)],
        [cell('Structure Daily LT', C_GREY), cell(args.d1_struct or '—', C_WHITE), cell('55 %', C_YELLOW, True)],
        [cell('Facteurs macro', C_GREY),     cell(args.d1_macro  or '—', C_WHITE), cell('—', C_GREY)],
        [cell('Scénario haussier', C_GREEN, True), cell(args.d1_haus  or '—', C_WHITE), cell(args.d1_haus_p  or '—', C_GREEN, True)],
        [cell('Scénario range',    C_YELLOW,True), cell(args.d1_range or '—', C_WHITE), cell(args.d1_range_p or '—', C_YELLOW, True)],
        [cell('Scénario baissier', C_RED,  True), cell(args.d1_bais  or '—', C_WHITE), cell(args.d1_bais_p  or '—', C_RED, True)],
    ]
    dt2 = Table(d1d, colWidths=[USABLE*w for w in [0.22, 0.60, 0.18]], repeatRows=1)
    dt2.setStyle(TS_HTF)
    story.append(dt2)

    # ── PAGE 3 ────────────────────────────────────────────────────────────────
    story.append(PageBreak())

    # 6C M5
    chart_m5_path = args.chart_m5 or os.path.join(args.work_dir, 'chart_m5.png')
    story += sec_with_chart('6C / TENDANCE M5 — INDICATEUR FIBO', chart_m5_path, USABLE)

    # Libellé Niveaux Fibo selon direction
    if args.direction == 'HAUSSIÈRE':
        fibo_critere = 'Niveaux Fibo\n(supports LONG)'
    else:
        fibo_critere = 'Niveaux Fibo\n(résistances SHORT)'

    # Calcul position Midnight NY par rapport aux niveaux
    if args.midnight:
        try:
            mn_val = float(args.midnight.replace(' ', ''))
            # Trouver entre quels niveaux se situe le Midnight
            all_levels = {
                f'0%': args.day_low if args.direction == 'HAUSSIÈRE' else args.day_high,
                '38,2%': prices[38.2], '50,0%': prices[50.0],
                '61,8%': prices[61.8], '70,5%': prices[70.5],
                '78,6%': prices[78.6],
                f'100%': args.day_high if args.direction == 'HAUSSIÈRE' else args.day_low,
            }
            sorted_levels = sorted(all_levels.items(), key=lambda x: x[1])
            mn_pos = ''
            for i in range(len(sorted_levels)-1):
                lo_lbl, lo_val = sorted_levels[i]
                hi_lbl, hi_val = sorted_levels[i+1]
                if lo_val <= mn_val <= hi_val:
                    mn_pos = f' ≈ entre {lo_lbl} et {hi_lbl}'
                    break
            mn_line = f'\nMidnight NY = {args.midnight}{mn_pos}'
        except Exception:
            mn_line = f'\nMidnight NY : {args.midnight}'
    else:
        mn_line = ''

    # Date du jour pour la structure M5
    m5_struct_label = f'Structure M5\n({args.date})'

    fibo_lecture = (
        f'38,2% = {prices[38.2]}  ({signe}{pts[38.2]} pts, entrée dès {amp_e[38.2]} pts)\n'
        f'50,0% = {prices[50.0]}  ({signe}{pts[50.0]} pts, entrée dès {amp_e[50.0]} pts)\n'
        f'61,8% = {prices[61.8]}  ({signe}{pts[61.8]} pts, entrée dès {amp_e[61.8]} pts) ← début OTE\n'
        f'70,5% = {prices[70.5]}  ({signe}{pts[70.5]} pts, entrée dès {amp_e[70.5]} pts)\n'
        f'78,6% = {prices[78.6]}  ({signe}{pts[78.6]} pts, entrée dès {amp_e[78.6]} pts) ← fin OTE'
        + mn_line
    )

    m5d = [
        ['CRITÈRE', 'LECTURE'],
        [cell(m5_struct_label, C_GREY), cell(args.m5_struct or '⚠ À compléter', C_WHITE)],
        [cell(fibo_critere, C_GREY),    cell(fibo_lecture, C_WHITE)],
        [cell('Biais NY AM', C_GREY),   cell(args.m5_biais or '⚠ À compléter', C_WHITE)],
    ]
    m5t = Table(m5d, colWidths=[USABLE*w for w in [0.27, 0.73]], repeatRows=1)
    m5t.setStyle(TableStyle(list(BASE_TS) + [
        ('VALIGN',        (0,0), (-1,-1), 'TOP'),
        ('TOPPADDING',    (0,0), (-1,-1), 6),
        ('BOTTOMPADDING', (0,0), (-1,-1), 6),
        ('FONTSIZE',      (0,1), (-1,-1), 8.5),
    ]))
    story.append(m5t)

    # 7 Synthèse — KeepTogether pour garder toute la section sur une seule page
    # (résumé du document, indissociable visuellement)
    section7 = []
    section7 += sec('7 / SYNTHÈSE NY A.M. — 15h30–17h30 Paris')
    # Mapping primaire/inverse selon direction :
    # - args.syn_haus_* = scénario haussier (peu importe direction)
    # - args.syn_bais_* = scénario baissier (peu importe direction)
    # Ligne 1 = scénario PRIMAIRE (aligné direction = continuation)
    # Ligne 3 = scénario INVERSE (contre-tendance / rebond)
    if args.direction == 'HAUSSIÈRE':
        dir_label  = 'LONG (continuation)'
        inv_label  = 'CONTRE-TENDANCE'
        primary_trig, primary_cible, primary_p = args.syn_haus_trig, args.syn_haus_cible, args.syn_haus_p
        inverse_trig, inverse_cible, inverse_p = args.syn_bais_trig, args.syn_bais_cible, args.syn_bais_p
        primary_default_cible = f'{prices[38.2]} → {prices[50.0]}'
        inverse_default_cible = f'{prices[61.8]} → {prices[78.6]}'
    else:
        dir_label  = 'SHORT (continuation)'
        inv_label  = 'REBOND'
        primary_trig, primary_cible, primary_p = args.syn_bais_trig, args.syn_bais_cible, args.syn_bais_p
        inverse_trig, inverse_cible, inverse_p = args.syn_haus_trig, args.syn_haus_cible, args.syn_haus_p
        primary_default_cible = f'{prices[61.8]} → {prices[78.6]}'
        inverse_default_cible = f'{prices[38.2]} → {prices[50.0]}'
    anti_label = 'RANGE / Pull-back'
    primary_color = C_GREEN if args.direction == 'HAUSSIÈRE' else C_RED
    inverse_color = C_RED   if args.direction == 'HAUSSIÈRE' else C_GREEN
    synd = [
        ['SCÉNARIO','DÉCLENCHEUR','CIBLE','PROBA'],
        [cell(dir_label, primary_color, True),
         cell(primary_trig  or '—', C_WHITE),
         cell(primary_cible or primary_default_cible, C_WHITE),
         cell(primary_p or '—', primary_color, True)],
        [cell(anti_label, C_YELLOW, True),
         cell(args.syn_range_trig  or '—', C_WHITE),
         cell(args.syn_range_cible or f'{args.day_low:.0f}–{args.day_high:.0f}', C_WHITE),
         cell(args.syn_range_p or '—', C_YELLOW, True)],
        [cell(inv_label, inverse_color, True),
         cell(inverse_trig  or '—', C_WHITE),
         cell(inverse_cible or inverse_default_cible, C_WHITE),
         cell(inverse_p or '—', inverse_color, True)],
    ]
    synt = Table(synd, colWidths=[USABLE*w for w in [0.16, 0.40, 0.28, 0.16]], repeatRows=1)
    synt.setStyle(TableStyle(list(BASE_TS) + [
        ('VALIGN',        (0,0), (-1,-1), 'TOP'),
        ('TOPPADDING',    (0,0), (-1,-1), 6),
        ('BOTTOMPADDING', (0,0), (-1,-1), 6),
        ('WORDWRAP',      (0,0), (-1,-1), True),
    ]))
    section7.append(synt)
    section7.append(Spacer(1,6))

    fg_line = (f'Fear & Greed : {args.fg_score} {args.fg_zone.upper()} — '
               + ('marge haussière disponible avant surchauffe (>80)'
                  if args.fg_score < 80
                  else 'zone de surchauffe — prudence'))

    if args.direction == 'HAUSSIÈRE':
        S_SYNTHESE = sty('SH', fontSize=8.5, textColor=C_GREEN, leading=13,
                         fontName='Helvetica-Bold', backColor=colors.HexColor('#001A08'),
                         borderPadding=5)
    else:
        S_SYNTHESE = sty('SB', fontSize=8.5, textColor=C_RED, leading=13,
                         fontName='Helvetica-Bold', backColor=colors.HexColor('#1A0000'),
                         borderPadding=5)

    # Mode bullets (recommandé) : --synthese_bullets prioritaire, format "emoji|label|texte § ..."
    # Fallback : --synthese paragraphe mono-bloc (legacy)
    if args.synthese_bullets:
        bullets_raw = [b.strip() for b in args.synthese_bullets.split('§') if b.strip()]
        bullet_data = []
        for raw in bullets_raw:
            parts = raw.split('|', 2)  # split max 2 fois pour préserver | dans texte
            if len(parts) == 3:
                bullet_data.append((parts[0].strip(), parts[1].strip(), parts[2].strip()))

        if bullet_data:
            # Style bullets : emoji + label gold bold inline + texte blanc
            S_BULLET = sty('SBUL', fontSize=8.5, textColor=C_WHITE, leading=13,
                           fontName='Helvetica')

            rows = []
            for emoji, label, texte in bullet_data:
                # Emoji rendu via EMOJI_MAP (couleur native), label gold gras, texte blanc
                emoji_html = replace_emojis(emoji)
                texte_html = replace_emojis(texte)
                html = (f'{emoji_html}  <font color="#F0B429"><b>{label}</b></font>'
                        f' &nbsp;&mdash;&nbsp; {texte_html}')
                rows.append([Paragraph(html, S_BULLET)])

            bullets_tbl = Table(rows, colWidths=[USABLE])
            bullets_tbl.setStyle(TableStyle([
                ('VALIGN',       (0, 0), (-1, -1), 'TOP'),
                ('TOPPADDING',   (0, 0), (-1, -1), 5),
                ('BOTTOMPADDING',(0, 0), (-1, -1), 5),
                ('LEFTPADDING',  (0, 0), (-1, -1), 8),
                ('RIGHTPADDING', (0, 0), (-1, -1), 8),
                ('LINEBEFORE',   (0, 0), (0, -1), 2, C_GOLD),
                ('BACKGROUND',   (0, 0), (-1, -1), C_PANEL),
                ('GRID',         (0, 0), (-1, -1), 0.3, C_BORDER),
            ]))
            section7.append(bullets_tbl)
            section7.append(Spacer(1, 6))

            # F&G ligne en bandeau coloré direction (cohérent avec PDF)
            section7.append(Paragraph(fg_line, S_SYNTHESE))
        else:
            # bullets parse vide → fallback legacy
            section7.append(Paragraph(f'{replace_emojis(args.synthese)}  |  {fg_line}', S_SYNTHESE))
    else:
        # Mode legacy : paragraphe mono-bloc
        section7.append(Paragraph(f'{replace_emojis(args.synthese)}  |  {fg_line}', S_SYNTHESE))

    # Wrap toute la section 7 dans KeepTogether → empêche le découpage inter-pages
    story.append(KeepTogether(section7))

    doc.build(story, onFirstPage=on_page, onLaterPages=on_page)
    print(f'OK → {OUTPUT}')
    return OUTPUT


# ── Main ──────────────────────────────────────────────────────────────────────
if __name__ == '__main__':
    parser = argparse.ArgumentParser(description='NQ Analyse NY AM — Générateur PDF')
    parser.add_argument('--date',      required=True,  help='Ex: "17 Avril 2026"')
    parser.add_argument('--date_file', required=True,  help='Ex: "17avr2026"')
    parser.add_argument('--heure',     required=True,  help='Ex: "14h50"')
    parser.add_argument('--day_high',  type=float, required=True)
    parser.add_argument('--day_low',   type=float, required=True)
    parser.add_argument('--day_open',  type=float, required=True)
    parser.add_argument('--price_now', type=float, required=True)
    parser.add_argument('--direction', required=True,  choices=['HAUSSIÈRE','BAISSIÈRE'])
    parser.add_argument('--dow',       default='', choices=['', 'Lundi','Mardi','Mercredi','Jeudi','Vendredi'],
                        help='Jour de la semaine (pour ratios percentiles 2B). Auto-détecté si vide.')
    parser.add_argument('--somme_amp_5j', type=float, default=0.0,
                        help='Somme amplitudes (high-low) sessions NY AM 15h30-22h Paris des 5 derniers jours ouvrés. '
                             'Si >0 → nouvelle formule 2B : amp_reco = AMP_RECO_AVG_COEF × (somme + amp_ny) / 6. '
                             'Si =0 → fallback ancienne formule FIBO_COEFF × amp_ny.')
    parser.add_argument('--fibo',      default='',
                        help='Ex: "38.2:26620,50.0:26586,61.8:26552,70.5:26527,78.6:26504"')
    parser.add_argument('--fg_score',  type=int, required=True)
    parser.add_argument('--fg_zone',   required=True)
    parser.add_argument('--fg_history',default='',
                        help='Ex: "Aujourd\'hui:65:Greed,Veille:60:Greed,1 sem.:37:Fear,1 mois:20:Extreme Fear"')
    parser.add_argument('--bandeau',   default='',
                        help='Bandeau intro 1-ligne (legacy). Ignoré si syn_biais/syn_setup/... fournis.')
    parser.add_argument('--syn_biais', default='',
                        help='Synthèse enrichie : ligne biais (ex: "BAISSIÈRE NY AM TRÈS confirmé — premier red day...").')
    parser.add_argument('--syn_setup', default='',
                        help='Synthèse enrichie : description du setup prioritaire.')
    parser.add_argument('--syn_cibles',default='',
                        help='Synthèse enrichie : cibles (ex: "27 000 → 26 800 → 26 600 (gap H4)").')
    parser.add_argument('--syn_cat_neg', default='',
                        help='Catalyseurs négatifs format "icône|texte" séparés par §. Ex: "📉|Trump skeptique § 🛢️|Brent 111$".')
    parser.add_argument('--syn_cat_neg_titre', default='CATALYSEURS NÉGATIFS',
                        help='Titre colonne catalyseurs négatifs.')
    parser.add_argument('--syn_cat_pos', default='',
                        help='Catalyseurs positifs format "icône|texte" séparés par §. Ex: "✅|GM beat + raise § 🚀|TSM record".')
    parser.add_argument('--syn_cat_pos_titre', default='CATALYSEURS POSITIFS',
                        help='Titre colonne catalyseurs positifs.')
    parser.add_argument('--syn_cat_binary', default='',
                        help='Catalyseurs binary/à venir format "icône|texte" séparés par §.')
    parser.add_argument('--syn_cat_binary_titre', default='CATALYSEURS BINARY À VENIR',
                        help='Titre colonne catalyseurs binary.')
    parser.add_argument('--synthese',  required=True,  help='Texte bandeau synthèse bas de page 4 (legacy mono-bloc, fallback si --synthese_bullets vide)')
    parser.add_argument('--synthese_bullets', default='',
                        help='Synthèse bullets format "emoji|label|texte § emoji|label|texte § ...". Si fourni → mode bullets (recommandé). Sinon fallback paragraphe mono-bloc.')
    # Volatilité TF intro
    parser.add_argument('--h4_vol_label', default='', help='Ex: "FORTE ★★★★"')
    parser.add_argument('--h4_vol_info',  default='', help='Détail ligne H4 tableau volatilité')
    parser.add_argument('--vix_label',    default='', help='Ex: "TRÈS RÉDUIT — ~18 (VIX)"')
    parser.add_argument('--vix_info',     default='', help='Détail VIX')
    parser.add_argument('--wti_label',    default='', help='Ex: "HAUSSE — WTI ~90 $/b (+6,9 %%)"')
    parser.add_argument('--wti_info',     default='', help='Détail WTI/Brent')
    # Contexte biais
    parser.add_argument('--ctx_h',   default='', help='Contexte haussier (proba:texte)')
    parser.add_argument('--ctx_n',   default='', help='Contexte neutre (proba:texte)')
    parser.add_argument('--ctx_b',   default='', help='Contexte baissier (proba:texte)')
    parser.add_argument('--ctx_sources', default='', help='Sources séparées par § format: heure|source|info')
    # News structurées
    parser.add_argument('--news',    default='', help='News format: heure|pub|impact_nb|detail§...')
    # Earnings
    parser.add_argument('--earnings', default='', help='Earnings format: soc|secteur|result|note§...')
    parser.add_argument('--earnings_titre', default='5A / RÉSULTATS ENTREPRISES', help='Titre section earnings (5A)')
    parser.add_argument('--earnings_image', default='',
                        help='Path vers PNG earnings (mode normal). Si fourni → image en pleine largeur. Sinon → tableau via --earnings (mode simplifié).')
    parser.add_argument('--week_synthese', default='',
                        help='Synthèse semaine jour-par-jour. Format : "Lundi 27|texte § Mardi 28|texte § ...". Sauts de ligne via \\n.')
    parser.add_argument('--week_synthese_titre', default='5B / SYNTHÈSE DE LA SEMAINE',
                        help='Titre section synthèse semaine (5B)')
    # H4
    parser.add_argument('--h4_struct',  default='', help='H4 structure HTF')
    parser.add_argument('--h4_pos',     default='', help='H4 position actuelle')
    parser.add_argument('--h4_res',     default='', help='H4 résistances')
    parser.add_argument('--h4_sup',     default='', help='H4 supports')
    parser.add_argument('--h4_haus',    default='', help='H4 scénario haussier')
    parser.add_argument('--h4_haus_p',  default='', help='H4 proba haussier')
    parser.add_argument('--h4_range',   default='', help='H4 scénario range')
    parser.add_argument('--h4_range_p', default='', help='H4 proba range')
    parser.add_argument('--h4_bais',    default='', help='H4 scénario baissier')
    parser.add_argument('--h4_bais_p',  default='', help='H4 proba baissier')
    # Daily
    parser.add_argument('--d1_struct',  default='', help='Daily structure')
    parser.add_argument('--d1_macro',   default='', help='Daily facteurs macro')
    parser.add_argument('--d1_haus',    default='', help='Daily scénario haussier')
    parser.add_argument('--d1_haus_p',  default='', help='Daily proba haussier')
    parser.add_argument('--d1_range',   default='', help='Daily scénario range')
    parser.add_argument('--d1_range_p', default='', help='Daily proba range')
    parser.add_argument('--d1_bais',    default='', help='Daily scénario baissier')
    parser.add_argument('--d1_bais_p',  default='', help='Daily proba baissier')
    # M5
    parser.add_argument('--m5_struct',  default='', help='M5 structure')
    parser.add_argument('--m5_biais',   default='', help='M5 biais NY AM')
    parser.add_argument('--midnight',   default='', help='Niveau Midnight NY')
    # Synthèse scénarios
    parser.add_argument('--syn_haus_trig',  default='', help='Synthèse déclencheur haussier')
    parser.add_argument('--syn_haus_cible', default='', help='Synthèse cible haussier')
    parser.add_argument('--syn_haus_p',     default='', help='Synthèse proba haussier')
    parser.add_argument('--syn_range_trig', default='', help='Synthèse déclencheur range')
    parser.add_argument('--syn_range_cible',default='', help='Synthèse cible range')
    parser.add_argument('--syn_range_p',    default='', help='Synthèse proba range')
    parser.add_argument('--syn_bais_trig',  default='', help='Synthèse déclencheur baissier')
    parser.add_argument('--syn_bais_cible', default='', help='Synthèse cible baissier')
    parser.add_argument('--syn_bais_p',     default='', help='Synthèse proba baissier')

    # ── Chemins (optionnels — pour adaptation Web/Local) ──────────────────────
    parser.add_argument('--output_dir', default='/mnt/user-data/outputs',
                        help='Dossier de sortie du PDF (défaut: /mnt/user-data/outputs)')
    parser.add_argument('--work_dir',   default='/home/claude',
                        help='Dossier de travail pour fichiers intermédiaires (défaut: /home/claude)')
    parser.add_argument('--chart_m5',   default='',
                        help='Chemin du chart M5 PNG (défaut: <work_dir>/chart_m5.png)')
    parser.add_argument('--chart_h4',   default='',
                        help='Chemin du chart H4 PNG (défaut: <work_dir>/chart_h4.png)')
    parser.add_argument('--chart_d1',   default='',
                        help='Chemin du chart Daily PNG (défaut: <work_dir>/chart_d1.png)')

    args = parser.parse_args()
    generate(args)
