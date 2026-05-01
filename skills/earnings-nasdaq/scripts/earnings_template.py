"""
╔══════════════════════════════════════════════════════════════════════════════╗
║           EARNINGS NASDAQ — TEMPLATE HEBDOMADAIRE                          ║
║           À mettre à jour chaque lundi matin                               ║
║           v1.1.0 — page 2 Synthèse + Macro                                 ║
╠══════════════════════════════════════════════════════════════════════════════╣
║  INSTRUCTIONS :                                                             ║
║  1. Mettre à jour WEEK_LABEL et GENERATED_DATE                             ║
║  2. Mettre à jour DAYS (5 jours lun→ven)                                   ║
║  3. Remplir/vider le dict `entries` avec les publications de la semaine    ║
║  4. Pour les résultats déjà publiés : result="beat"/"miss"/"mixed"         ║
║  5. Pour les publications à venir  : result="pending"                      ║
║  6. Optionnel : remplir SUMMARY_BLOCKS et MACRO_BLOCKS pour activer la     ║
║     page 2 (synthèse hebdo + lecture macro). Laisser vide → 1 page seule. ║
║                                                                             ║
║  CLÉS entries : (jour_index, slot)                                         ║
║    jour_index : 0=lun, 1=mar, 2=mer, 3=jeu, 4=ven                         ║
║    slot       : 0=pré-marché, 1=after-hours                                ║
║                                                                             ║
║  SECTEURS (av) : FI=Finance  SC=Semi  ST=Streaming/Tech                    ║
║                  PH=Pharma   CO=Conso défensive  TE=Tech généraliste       ║
╚══════════════════════════════════════════════════════════════════════════════╝
"""

from reportlab.lib.pagesizes import A4
from reportlab.lib.units import mm
from reportlab.pdfgen import canvas
from reportlab.lib.colors import HexColor
import os
import shutil
import subprocess

# ══════════════════════════════════════════════════════════════════════════════
#  ①  PARAMÈTRES À MODIFIER CHAQUE SEMAINE
# ══════════════════════════════════════════════════════════════════════════════

WEEK_LABEL     = "Semaine du JJ au JJ Mois AAAA"   # ex: "Semaine du 20 au 24 Avril 2026"
GENERATED_DATE = "JJ Mois AAAA"                     # ex: "20 Avril 2026"
OUTPUT_PATH    = "/mnt/user-data/outputs/earnings_nasdaq_semaine.pdf"

# Export PNG de la page 1 (tableau + légende) pour intégration dans d'autres PDF
# (ex: skill nq-analyse-quotidienne). True → génère le PNG à côté du PDF.
EXPORT_PNG = True
PNG_DPI    = 300   # résolution pour intégration A4 — ne pas descendre sous 200

# Colonne mise en évidence (0=lun … 4=ven) — généralement le jour actuel
TODAY_COL = 0

# En-têtes des 5 colonnes — ajouter "\n◀ auj." sur la colonne du jour actuel
DAYS = [
    "Lun JJ\n◀ auj.",   # modifier JJ
    "Mar JJ",
    "Mer JJ",
    "Jeu JJ",
    "Ven JJ",
]

# ══════════════════════════════════════════════════════════════════════════════
#  ②  DONNÉES EARNINGS — remplir / vider selon la semaine
# ══════════════════════════════════════════════════════════════════════════════
#
#  Structure d'une entrée :
#  dict(
#      ticker   = "AAPL",                      # ticker bourse
#      name     = "Apple",                     # nom affiché
#      av       = "TE",                        # code secteur (voir légende ci-dessus)
#      imp      = "critical",                  # "critical" / "high" / "med"
#      est      = "Est. EPS $X.XX · Rev $XB",  # estimations analystes
#      result   = "pending",                   # "beat" / "miss" / "mixed" / "pending"
#      res_text = "Publication pré-marché Lun XX",  # résultat ou info publication
#  )

entries = {

    # ── LUNDI ─────────────────────────────────────────────────────────────────
    (0, 0): [   # Lundi pré-marché
        dict(ticker="XXX", name="Société A", av="FI", imp="high",
             est="Est. EPS $X.XX · Rev $XB",
             result="pending", res_text="Publication pré-marché Lun XX"),
    ],
    (0, 1): [   # Lundi after-hours
        # dict(ticker="XXX", name="Société B", av="TE", imp="critical",
        #      est="Est. EPS $X.XX · Rev $XB",
        #      result="pending", res_text="Publication after-hours Lun XX ~21h ET"),
    ],

    # ── MARDI ─────────────────────────────────────────────────────────────────
    (1, 0): [   # Mardi pré-marché
        dict(ticker="XXX", name="Société C", av="FI", imp="high",
             est="Est. EPS $X.XX · Rev $XB",
             result="pending", res_text="Publication pré-marché Mar XX"),
    ],
    (1, 1): [   # Mardi after-hours
        # Laisser vide si aucune publication
    ],

    # ── MERCREDI ──────────────────────────────────────────────────────────────
    (2, 0): [   # Mercredi pré-marché
        dict(ticker="XXX", name="Société D", av="SC", imp="critical",
             est="Est. EPS $X.XX · Rev $XB",
             result="pending", res_text="Publication pré-marché Mer XX"),
    ],
    (2, 1): [   # Mercredi after-hours
        # Laisser vide si aucune publication
    ],

    # ── JEUDI ─────────────────────────────────────────────────────────────────
    (3, 0): [   # Jeudi pré-marché
        dict(ticker="XXX", name="Société E", av="SC", imp="critical",
             est="Est. EPS $X.XX · Rev $XB",
             result="pending", res_text="Publication pré-marché Jeu XX"),
    ],
    (3, 1): [   # Jeudi after-hours
        dict(ticker="XXX", name="Société F", av="ST", imp="critical",
             est="Est. EPS $X.XX · Rev $XB",
             result="pending", res_text="Publication after-hours Jeu XX ~21h ET"),
    ],

    # ── VENDREDI ──────────────────────────────────────────────────────────────
    (4, 0): [   # Vendredi pré-marché
        # Laisser vide si aucune publication
    ],
    (4, 1): [   # Vendredi after-hours
        # Laisser vide si aucune publication
    ],
}

# ══════════════════════════════════════════════════════════════════════════════
#  ②.5  SYNTHÈSE & LECTURE MACRO (page 2 — optionnelle)
# ══════════════════════════════════════════════════════════════════════════════
#
#  Si SUMMARY_BLOCKS ET MACRO_BLOCKS sont vides → le PDF reste sur 1 seule page.
#  Si au moins un des deux contient du contenu → une page 2 est ajoutée
#  avec les bandeaux titres "Résumé de la semaine" et "Lecture macro".
#
#  3 types de blocs disponibles :
#    {"type": "para",    "text": "..."}                 → paragraphe en prose
#    {"type": "bullet",  "label": "Mercredi 29",
#                        "text": "..."}                 → pastille jour + texte
#    {"type": "spacer",  "h": 6}                        → espace vertical
#
#  Conseils d'écriture :
#  - Garder un ton dense et concret, orienté trading NQ session NY AM
#  - bullets : 2–4 phrases max, pertinent pour la session de trading
#  - macro : Fed, données économiques, contexte géopolitique, sentiment

SUMMARY_BLOCKS = [
    # Exemple (à adapter ou retirer pour générer 1 seule page) :
    # {"type": "para",
    #  "text": "Semaine [...]"},
    # {"type": "bullet", "label": "Lundi JJ (aujourd'hui)",
    #  "text": "[...]"},
    # {"type": "bullet", "label": "Mercredi JJ",
    #  "text": "[...]"},
]

MACRO_BLOCKS = [
    # Exemple :
    # {"type": "para",
    #  "text": "Le Fed décide [...]"},
    # {"type": "para",
    #  "text": "La saison Q1 2026 [...]"},
]

# ══════════════════════════════════════════════════════════════════════════════
#  ③  MOTEUR PDF — ne pas modifier
# ══════════════════════════════════════════════════════════════════════════════

W, H = A4
margin   = 12 * mm
usable_w = W - 2 * margin
label_w  = 16 * mm
col_w    = (usable_w - label_w) / 5

BG_PAGE      = HexColor("#FFFFFF")
BG_HEADER    = HexColor("#1A1A2E")
BG_COL_HDR   = HexColor("#F0F4F8")
BG_TODAY_HDR = HexColor("#1A4A7A")
BG_TODAY_COL = HexColor("#EAF3FB")
BG_DIVIDER   = HexColor("#E8EDF2")
BG_LABEL     = HexColor("#F5F7FA")
BG_CELL      = HexColor("#FFFFFF")

COL_HDR_TXT  = HexColor("#FFFFFF")
COL_DAY_TXT  = HexColor("#1A2E44")
COL_TODAY_TXT= HexColor("#FFFFFF")
COL_MUTED    = HexColor("#666666")
COL_BORDER   = HexColor("#C8D4DF")
COL_BORDER_H = HexColor("#A0B4C8")
COL_DIV_TXT  = HexColor("#3A5068")
COL_LABEL    = HexColor("#3A5068")

COL_BEAT    = HexColor("#2E7D32")
COL_MISS    = HexColor("#C62828")
COL_MIXED   = HexColor("#E65100")
COL_PENDING = HexColor("#555555")

IMP_CRIT_BG = HexColor("#FDECEA"); IMP_CRIT_FG = HexColor("#B71C1C")
IMP_HIGH_BG = HexColor("#FFF8E1"); IMP_HIGH_FG = HexColor("#E65100")
IMP_MED_BG  = HexColor("#F1F8E9"); IMP_MED_FG  = HexColor("#2E7D32")

SECTOR_COLORS = {
    "FI": HexColor("#1565C0"),
    "SC": HexColor("#4527A0"),
    "ST": HexColor("#BF360C"),
    "PH": HexColor("#2E7D32"),
    "CO": HexColor("#E65100"),
    "TE": HexColor("#00695C"),
}

def wrap_text(c, text, font_name, font_size, max_width):
    words = text.split(" ")
    lines, current = [], ""
    for word in words:
        test = (current + " " + word).strip()
        if c.stringWidth(test, font_name, font_size) <= max_width:
            current = test
        else:
            if current:
                lines.append(current)
            current = word
    if current:
        lines.append(current)
    return lines if lines else [""]

def draw_avatar(c, x, y, r, code, av_type):
    c.setFillColor(SECTOR_COLORS.get(av_type, HexColor("#1565C0")))
    c.circle(x, y, r, fill=1, stroke=0)
    c.setFillColor(HexColor("#FFFFFF"))
    fs = 5.5 if len(code) > 3 else 6.5
    c.setFont("Helvetica-Bold", fs)
    c.drawCentredString(x, y - fs * 0.36, code)

def draw_badge(c, x, y, imp):
    labels = {"critical": "CRITIQUE NQ", "high": "Impact fort NQ", "med": "Impact modéré"}
    bgs    = {"critical": IMP_CRIT_BG, "high": IMP_HIGH_BG, "med": IMP_MED_BG}
    fgs    = {"critical": IMP_CRIT_FG, "high": IMP_HIGH_FG, "med": IMP_MED_FG}
    txt = labels.get(imp, imp)
    c.setFont("Helvetica-Bold", 6)
    tw = c.stringWidth(txt, "Helvetica-Bold", 6)
    pad = 3
    c.setFillColor(bgs.get(imp, IMP_MED_BG))
    c.roundRect(x, y - 1, tw + pad*2, 8, 2, fill=1, stroke=0)
    c.setFillColor(fgs.get(imp, IMP_MED_FG))
    c.drawString(x + pad, y + 1.5, txt)

def draw_entry(c, entry, x, y, cw, is_last):
    pad = 5
    text_max = cw - pad * 2 - 2
    av_r = 7
    cur = y

    draw_avatar(c, x + pad + av_r, cur - av_r - 1, av_r, entry["ticker"], entry["av"])
    c.setFillColor(COL_DAY_TXT)
    c.setFont("Helvetica-Bold", 7.5)
    name_lines = wrap_text(c, entry["name"], "Helvetica-Bold", 7.5, cw - pad*2 - av_r*2 - 6)
    for i, nl in enumerate(name_lines):
        c.drawString(x + pad + av_r*2 + 4, cur - 10 - i*9, nl)
    cur -= av_r*2 + 3 + max(0, (len(name_lines)-1)*9)

    draw_badge(c, x + pad, cur - 8, entry["imp"])
    cur -= 11

    c.setFillColor(COL_MUTED)
    c.setFont("Helvetica", 6.5)
    for raw in entry["est"].split("\n"):
        for wl in wrap_text(c, raw, "Helvetica", 6.5, text_max):
            c.drawString(x + pad, cur - 7, wl)
            cur -= 8

    icons   = {"beat": "✓ ", "miss": "⚠ ", "mixed": "~ ", "pending": "→ "}
    rcolors = {"beat": COL_BEAT, "miss": COL_MISS, "mixed": COL_MIXED, "pending": COL_PENDING}
    result  = entry["result"]
    c.setFillColor(rcolors.get(result, COL_PENDING))
    c.setFont("Helvetica-Bold", 6.5)
    prefix   = icons.get(result, "")
    prefix_w = c.stringWidth(prefix, "Helvetica-Bold", 6.5)
    all_lines = wrap_text(c, entry["res_text"], "Helvetica-Bold", 6.5, text_max - prefix_w)
    for i, wl in enumerate(all_lines):
        c.drawString(x + pad + (0 if i == 0 else prefix_w), cur - 7,
                     (prefix if i == 0 else "") + wl)
        cur -= 8

    if not is_last:
        cur -= 3
        c.setStrokeColor(COL_BORDER)
        c.setLineWidth(0.3)
        c.line(x + pad, cur, x + cw - pad, cur)
        cur -= 3

    return y - cur

def est_height(c, entry, cw):
    pad = 5
    text_max = cw - pad * 2 - 2
    prefix_w = c.stringWidth("✓ ", "Helvetica-Bold", 6.5)
    h = 20 + max(0, (len(wrap_text(c, entry["name"], "Helvetica-Bold", 7.5,
                                    cw - pad*2 - 14 - 6))-1)*9) + 3
    h += 11
    for raw in entry["est"].split("\n"):
        h += len(wrap_text(c, raw, "Helvetica", 6.5, text_max)) * 8
    h += len(wrap_text(c, entry["res_text"], "Helvetica-Bold", 6.5, text_max - prefix_w)) * 8
    h += 6
    return h

def build_pdf(path):
    c = canvas.Canvas(path, pagesize=A4)
    c.setTitle(f"Earnings Nasdaq — {WEEK_LABEL}")

    c.setFillColor(BG_PAGE)
    c.rect(0, 0, W, H, fill=1, stroke=0)

    top = H - margin

    # Titre
    title_h = 22
    c.setFillColor(BG_HEADER)
    c.rect(margin, top - title_h, usable_w, title_h, fill=1, stroke=0)
    c.setFillColor(COL_HDR_TXT)
    c.setFont("Helvetica-Bold", 11)
    c.drawString(margin + 8, top - 15, f"Earnings Nasdaq — {WEEK_LABEL}")
    c.setFont("Helvetica", 7)
    c.drawRightString(margin + usable_w - 6, top - 15, "NQ Futures Impact")
    cur_y = top - title_h

    # En-têtes colonnes
    hdr_h = 18
    c.setFillColor(BG_COL_HDR)
    c.rect(margin, cur_y - hdr_h, usable_w, hdr_h, fill=1, stroke=0)
    c.setFillColor(BG_TODAY_HDR)
    c.rect(margin + label_w + TODAY_COL*col_w, cur_y - hdr_h, col_w, hdr_h, fill=1, stroke=0)
    for i, day in enumerate(DAYS):
        cx = margin + label_w + i*col_w + col_w/2
        lines = day.split("\n")
        c.setFillColor(COL_TODAY_TXT if i == TODAY_COL else COL_DAY_TXT)
        if len(lines) == 2:
            c.setFont("Helvetica-Bold", 8)
            c.drawCentredString(cx, cur_y - 8, lines[0])
            c.setFillColor(HexColor("#B8D8F8") if i == TODAY_COL else COL_MUTED)
            c.setFont("Helvetica", 6.5)
            c.drawCentredString(cx, cur_y - 15, lines[1])
        else:
            c.setFont("Helvetica-Bold", 8)
            c.drawCentredString(cx, cur_y - 11, day)
    c.setStrokeColor(COL_BORDER_H)
    c.setLineWidth(0.6)
    c.rect(margin, cur_y - hdr_h, usable_w, hdr_h, fill=0, stroke=1)
    cx2 = margin + label_w
    for _ in range(5):
        c.line(cx2, cur_y - hdr_h, cx2, cur_y)
        cx2 += col_w
    cur_y -= hdr_h

    # Sections
    for slot, slot_label in [(0, "PRÉ-MARCHÉ"), (1, "APRÈS CLÔTURE — After-hours")]:
        max_h = 0
        for di in range(5):
            elist = entries.get((di, slot), [])
            h = sum(est_height(c, e, col_w) for e in elist) + 8 if elist else 24
            max_h = max(max_h, h)
        row_h = max_h + 6

        div_h = 13
        c.setFillColor(BG_DIVIDER)
        c.rect(margin, cur_y - div_h, usable_w, div_h, fill=1, stroke=0)
        c.setFillColor(COL_DIV_TXT)
        c.setFont("Helvetica-Bold", 7.5)
        c.drawString(margin + 6, cur_y - 9.5, slot_label)
        c.setStrokeColor(COL_BORDER_H)
        c.setLineWidth(0.5)
        c.rect(margin, cur_y - div_h, usable_w, div_h, fill=0, stroke=1)
        cur_y -= div_h

        row_bottom = cur_y - row_h
        for di in range(5):
            cx3 = margin + label_w + di*col_w
            c.setFillColor(BG_TODAY_COL if di == TODAY_COL else BG_CELL)
            c.rect(cx3, row_bottom, col_w, row_h, fill=1, stroke=0)
        c.setFillColor(BG_LABEL)
        c.rect(margin, row_bottom, label_w, row_h, fill=1, stroke=0)
        c.setFillColor(COL_LABEL)
        c.setFont("Helvetica-Bold", 7)
        for li, ll in enumerate(["Pré-", "marché"] if slot == 0 else ["After-", "hours"]):
            c.drawCentredString(margin + label_w/2, cur_y - 10 - li*9, ll)

        for di in range(5):
            cx4 = margin + label_w + di*col_w
            elist = entries.get((di, slot), [])
            ey = cur_y - 4
            if elist:
                for ei, entry in enumerate(elist):
                    ey -= draw_entry(c, entry, cx4, ey, col_w, ei == len(elist)-1)
            else:
                c.setFillColor(COL_MUTED)
                c.setFont("Helvetica-Oblique", 7)
                c.drawCentredString(cx4 + col_w/2, cur_y - row_h/2, "—")

        c.setStrokeColor(COL_BORDER_H)
        c.setLineWidth(0.6)
        c.rect(margin, row_bottom, usable_w, row_h, fill=0, stroke=1)
        cx5 = margin + label_w
        for _ in range(5):
            c.setLineWidth(0.5)
            c.line(cx5, row_bottom, cx5, cur_y)
            cx5 += col_w
        cur_y = row_bottom

    # Légendes
    cur_y -= 7
    c.setFillColor(COL_MUTED)
    c.setFont("Helvetica-Bold", 6.5)
    c.drawString(margin, cur_y - 7, "Secteurs :")
    lx = margin + 38
    for code, label in [("FI","Finance"),("SC","Semi-conducteurs"),("ST","Streaming/Tech"),
                         ("PH","Pharma"),("CO","Conso. déf."),("TE","Tech généraliste")]:
        draw_avatar(c, lx + 5.5, cur_y - 4, 5.5, code, code)
        c.setFillColor(COL_MUTED)
        c.setFont("Helvetica", 6.5)
        c.drawString(lx + 13, cur_y - 7, label)
        lx += c.stringWidth(label, "Helvetica", 6.5) + 22

    cur_y -= 14
    c.setFillColor(COL_MUTED)
    c.setFont("Helvetica-Bold", 6.5)
    c.drawString(margin, cur_y - 7, "Résultats :")
    rx = margin + 40
    for col2, lbl in [(COL_BEAT,"✓ Beat"),(COL_MISS,"⚠ Miss"),
                       (COL_MIXED,"~ Mixed"),(COL_PENDING,"→ À venir")]:
        c.setFillColor(col2)
        c.setFont("Helvetica-Bold", 6.5)
        c.drawString(rx, cur_y - 7, lbl)
        rx += c.stringWidth(lbl, "Helvetica-Bold", 6.5) + 16

    cur_y -= 14
    c.setFillColor(COL_MUTED)
    c.setFont("Helvetica-Bold", 6.5)
    c.drawString(margin, cur_y - 7, "Impact NQ :")
    bx = margin + 44
    for imp, lbl in [("critical","CRITIQUE NQ"),("high","Impact fort NQ"),("med","Impact modéré")]:
        bgs = {"critical":IMP_CRIT_BG,"high":IMP_HIGH_BG,"med":IMP_MED_BG}
        fgs = {"critical":IMP_CRIT_FG,"high":IMP_HIGH_FG,"med":IMP_MED_FG}
        tw = c.stringWidth(lbl, "Helvetica-Bold", 6.5)
        c.setFillColor(bgs[imp])
        c.roundRect(bx, cur_y - 8, tw + 8, 10, 2, fill=1, stroke=0)
        c.setFillColor(fgs[imp])
        c.setFont("Helvetica-Bold", 6.5)
        c.drawString(bx + 4, cur_y - 5.5, lbl)
        bx += tw + 20

    # Position Y (en points, repère ReportLab bas-gauche) du bas de la légende.
    # Sert au crop du PNG pour ne garder que le tableau + légende.
    # On garde ~6 points de respiration sous la dernière ligne de pastilles.
    legend_bottom_pt = cur_y - 14

    c.setFillColor(COL_MUTED)
    c.setFont("Helvetica", 6)
    c.drawCentredString(W/2, margin/2,
        f"Données : recherche web · Généré le {GENERATED_DATE} · Pour usage personnel uniquement")

    # ══════════════════════════════════════════════════════════════════════════
    #  PAGE 2 — Synthèse de la semaine + Lecture macro (conditionnelle)
    # ══════════════════════════════════════════════════════════════════════════
    if SUMMARY_BLOCKS or MACRO_BLOCKS:
        _draw_page_2(c)

    c.save()
    print(f"PDF généré : {path}")

    # Export PNG de la page 1 pour intégration dans d'autres PDF
    if EXPORT_PNG:
        # Bounding box du contenu utile sur la page 1 (en points, repère bas-gauche) :
        # - top    : tout en haut (le header sombre va jusqu'au bord)
        # - bottom : juste sous la légende (exclut le disclaimer en bas)
        # - left/right : 0 → on garde toute la largeur, le tableau touche les bords
        crop_box_pt = dict(
            left_pt=0,
            right_pt=W,
            top_pt=H,                  # haut absolu de la page
            bottom_pt=legend_bottom_pt # juste sous la légende
        )
        _export_page1_png(path, dpi=PNG_DPI, crop_box_pt=crop_box_pt, page_h_pt=H)


def _export_page1_png(pdf_path, dpi=300, crop_box_pt=None, page_h_pt=None):
    """
    Convertit la page 1 du PDF en PNG haute résolution, avec crop optionnel.

    Sortie : même chemin que le PDF avec suffixe '_p1.png'
             (ex: /mnt/.../earnings_nasdaq_semaine.pdf
              →  /mnt/.../earnings_nasdaq_semaine_p1.png)

    crop_box_pt : dict optionnel pour ne conserver qu'une zone du PDF
                  Coordonnées en POINTS, repère ReportLab (bas-gauche) :
                  {
                    "left_pt":   0,            # bord gauche du crop
                    "right_pt":  W,            # bord droit
                    "top_pt":    H,            # haut (= H pour le sommet de page)
                    "bottom_pt": <y_value>,    # bas (= position où couper)
                  }
                  Si None, le PNG contient la page entière.
    page_h_pt : hauteur totale de la page en points (requis si crop_box_pt fourni
                pour la conversion repère ReportLab → repère image PIL).

    Utilise pdftoppm (Poppler) si disponible, sinon pdf2image (Python).
    Le crop est appliqué après rendu via PIL.
    """
    base, _ = os.path.splitext(pdf_path)
    png_path = f"{base}_p1.png"

    full_png = None  # chemin du PNG plein-page intermédiaire

    # Méthode 1 : pdftoppm (rapide, qualité parfaite)
    if shutil.which("pdftoppm"):
        prefix = f"{base}_p1"
        try:
            subprocess.run(
                ["pdftoppm", "-r", str(dpi), "-png", "-f", "1", "-l", "1",
                 pdf_path, prefix],
                check=True, capture_output=True,
            )
            generated = f"{prefix}-1.png"
            if os.path.exists(generated):
                full_png = generated
        except subprocess.CalledProcessError as e:
            print(f"⚠ pdftoppm a échoué : {e.stderr.decode(errors='ignore')[:200]}")

    # Méthode 2 : pdf2image (fallback Python pur)
    if full_png is None:
        try:
            from pdf2image import convert_from_path
            images = convert_from_path(pdf_path, dpi=dpi, first_page=1, last_page=1)
            if images:
                full_png = png_path  # on enregistre directement au chemin final
                images[0].save(full_png, "PNG")
        except ImportError:
            print("⚠ Export PNG ignoré : ni pdftoppm ni pdf2image disponibles")
            print("   Installer poppler-utils OU 'pip install pdf2image'")
            return None
        except Exception as e:
            print(f"⚠ Export PNG échoué : {e}")
            return None

    if full_png is None:
        return None

    # Crop optionnel via PIL : conversion repère ReportLab (bas-gauche, pt)
    # → repère PIL (haut-gauche, px)
    if crop_box_pt and page_h_pt:
        try:
            from PIL import Image
            img = Image.open(full_png)
            scale = dpi / 72.0  # points → pixels
            left_px   = int(round(crop_box_pt["left_pt"]   * scale))
            right_px  = int(round(crop_box_pt["right_pt"]  * scale))
            # Inversion verticale : top_pt repéré depuis le bas → top_px depuis le haut
            top_px    = int(round((page_h_pt - crop_box_pt["top_pt"])    * scale))
            bottom_px = int(round((page_h_pt - crop_box_pt["bottom_pt"]) * scale))
            cropped = img.crop((left_px, top_px, right_px, bottom_px))
            cropped.save(png_path, "PNG")
            # Si le PNG plein-page était à un chemin temporaire, le supprimer
            if full_png != png_path and os.path.exists(full_png):
                os.remove(full_png)
            print(f"PNG généré : {png_path} ({cropped.size[0]}×{cropped.size[1]} px)")
            return png_path
        except ImportError:
            print("⚠ Crop ignoré : Pillow non installé. PNG plein-page conservé.")
        except Exception as e:
            print(f"⚠ Crop échoué : {e}. PNG plein-page conservé.")

    # Pas de crop : déplacer/garder le PNG plein-page comme résultat final
    if full_png != png_path:
        os.replace(full_png, png_path)
    print(f"PNG généré : {png_path}")
    return png_path


def _draw_chapter(c, y_start, title, blocks):
    """
    Dessine un chapitre (bandeau titre + blocs) sur la page 2.
    Retourne le y final après dessin.

    blocks : liste de dicts (voir SUMMARY_BLOCKS / MACRO_BLOCKS)
    """
    text_max = usable_w - 4

    # Bandeau titre chapitre
    c.setFillColor(BG_TODAY_HDR)
    c.rect(margin, y_start - 8*mm, usable_w, 8*mm, fill=1, stroke=0)
    c.setFillColor(COL_HDR_TXT)
    c.setFont("Helvetica-Bold", 11)
    c.drawString(margin + 4*mm, y_start - 5.5*mm, title)
    y = y_start - 8*mm - 5*mm

    for p in blocks:
        if p["type"] == "spacer":
            y -= p.get("h", 4)
            continue

        if p["type"] == "para":
            c.setFillColor(HexColor("#222222"))
            c.setFont("Helvetica", 9.5)
            lines = wrap_text(c, p["text"], "Helvetica", 9.5, text_max)
            for ln in lines:
                c.drawString(margin + 2, y, ln)
                y -= 12
            y -= 4

        elif p["type"] == "bullet":
            # Pastille label bleu foncé
            label = p["label"]
            c.setFont("Helvetica-Bold", 9)
            lw = c.stringWidth(label, "Helvetica-Bold", 9)
            pad_x = 6
            c.setFillColor(BG_TODAY_HDR)
            c.roundRect(margin + 2, y - 9, lw + pad_x*2, 12, 2, fill=1, stroke=0)
            c.setFillColor(COL_HDR_TXT)
            c.drawString(margin + 2 + pad_x, y - 6, label)

            # Texte indenté sous la pastille
            indent = margin + 2 + 8
            avail = usable_w - 8 - 4
            c.setFillColor(HexColor("#222222"))
            c.setFont("Helvetica", 9.5)
            lines = wrap_text(c, p["text"], "Helvetica", 9.5, avail)
            y -= 20  # passer sous la pastille (gap suffisant pour ne pas chevaucher)
            for ln in lines:
                c.drawString(indent, y, ln)
                y -= 12
            y -= 4

    return y


def _draw_page_2(c):
    """Dessine la page 2 : Synthèse + Lecture macro."""
    c.showPage()

    # Fond page
    c.setFillColor(BG_PAGE)
    c.rect(0, 0, W, H, fill=1, stroke=0)

    # Header bandeau
    header_h = 14 * mm
    c.setFillColor(BG_HEADER)
    c.rect(0, H - header_h, W, header_h, fill=1, stroke=0)
    c.setFillColor(COL_HDR_TXT)
    c.setFont("Helvetica-Bold", 14)
    c.drawString(margin, H - header_h + 5 * mm, "Synthèse & Lecture macro")
    c.setFont("Helvetica", 9)
    c.drawRightString(W - margin, H - header_h + 5 * mm, WEEK_LABEL)

    # Chapitres
    y = H - header_h - 6*mm
    if SUMMARY_BLOCKS:
        y = _draw_chapter(c, y, "Résumé de la semaine", SUMMARY_BLOCKS)
    if MACRO_BLOCKS:
        y -= 6
        y = _draw_chapter(c, y, "Lecture macro", MACRO_BLOCKS)

    # Footer page 2
    c.setFillColor(COL_MUTED)
    c.setFont("Helvetica", 6)
    c.drawCentredString(W/2, margin/2,
        f"Données : recherche web · Généré le {GENERATED_DATE} · Pour usage personnel uniquement")
    c.drawRightString(W - margin, margin/2, "Page 2 / 2")

# ══════════════════════════════════════════════════════════════════════════════
#  ④  EXÉCUTION
# ══════════════════════════════════════════════════════════════════════════════
if __name__ == "__main__":
    build_pdf(OUTPUT_PATH)
