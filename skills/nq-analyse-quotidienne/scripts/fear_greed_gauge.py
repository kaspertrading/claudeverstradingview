from PIL import Image, ImageDraw, ImageFont
import math

def make_fear_greed_gauge(score, zone_label, history, output_path,
                           width=700, height=300):
    W, H = width, height
    img = Image.new('RGB', (W, H), (255, 255, 255))
    draw = ImageDraw.Draw(img)

    try:
        fnt_base = '/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf'
        fnt_bold = '/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf'
        font_score  = ImageFont.truetype(fnt_bold, 44)
        font_zone   = ImageFont.truetype(fnt_bold, 15)
        font_small  = ImageFont.truetype(fnt_base, 10)
        font_hist_l = ImageFont.truetype(fnt_base, 11)
        font_hist_v = ImageFont.truetype(fnt_bold, 11)
        font_note   = ImageFont.truetype(fnt_base, 9)
    except:
        font_score = font_zone = font_small = font_hist_l = font_hist_v = font_note = ImageFont.load_default()

    def lerp_color(c1, c2, t):
        return tuple(int(c1[i] + (c2[i]-c1[i])*t) for i in range(3))

    arc_stops = [
        (0.00, (192, 57,  43)),
        (0.25, (211, 84,   0)),
        (0.50, (200, 180,  20)),
        (0.75, (39,  174,  96)),
        (1.00, (26,  122,  74)),
    ]
    def arc_color(pct):
        for i in range(len(arc_stops)-1):
            p0,c0 = arc_stops[i]; p1,c1 = arc_stops[i+1]
            if p0 <= pct <= p1:
                return lerp_color(c0, c1, (pct-p0)/(p1-p0))
        return arc_stops[-1][1]

    def score_color(v):
        if v < 20:  return (192,57,43)
        if v < 40:  return (211,84,0)
        if v < 60:  return (150,130,20)
        if v < 80:  return (39,174,96)
        return (26,122,74)

    # ── Géométrie ────────────────────────────────────────────────────────
    # Jauge centrée sur la moitié gauche
    cx   = W // 2 - 80
    cy   = H - 55
    ROUT = 155
    RIN  = 105
    THICK = ROUT - RIN   # 50px

    # Arc fond gris : dessiné par tranches de 1° avec pieslice
    # Angle Pillow : 0=droite, 180=gauche, arc de 180° à 360° (demi-cercle haut)
    STEPS = 180
    for s in range(STEPS):
        pct   = s / STEPS
        a_deg = 180 + s          # de 180° (gauche) à 360° (droite) = demi-cercle
        bbox_out = [cx-ROUT, cy-ROUT, cx+ROUT, cy+ROUT]
        # fond gris
        draw.arc(bbox_out, a_deg, a_deg+1.5, fill=(220,220,220), width=THICK)

    # Arc coloré par segment
    for s in range(STEPS):
        pct   = s / STEPS
        a_deg = 180 + s
        col   = arc_color(pct)
        draw.arc([cx-ROUT, cy-ROUT, cx+ROUT, cy+ROUT],
                 a_deg, a_deg+1.5, fill=col, width=THICK-4)

    # Graduations
    ticks = [(0,'0'),(25,'25'),(50,'50'),(75,'75'),(100,'100')]
    for tv, tl in ticks:
        a = math.pi + (tv/100)*math.pi
        xi = cx + (RIN-8)*math.cos(a);  yi = cy + (RIN-8)*math.sin(a)
        xo = cx + (ROUT+8)*math.cos(a); yo = cy + (ROUT+8)*math.sin(a)
        draw.line([(round(xi),round(yi)),(round(xo),round(yo))],
                  fill=(160,160,160), width=1)
        xt = cx + (ROUT+18)*math.cos(a); yt = cy + (ROUT+18)*math.sin(a)
        draw.text((round(xt),round(yt)), tl,
                  fill=(150,150,150), font=font_small, anchor='mm')

    # Labels zones sur l'arc intérieur
    zone_info = [
        (0.08, 'Extreme\nFear',  (192,57,43)),
        (0.26, 'Fear',           (211,84,0)),
        (0.50, 'Neutral',        (140,120,20)),
        (0.74, 'Greed',          (39,174,96)),
        (0.92, 'Extreme\nGreed', (26,122,74)),
    ]
    for pct, lbl, col in zone_info:
        a  = math.pi + pct*math.pi
        lx = cx + (RIN-28)*math.cos(a)
        ly = cy + (RIN-28)*math.sin(a)
        for i, line in enumerate(lbl.split('\n')):
            draw.text((round(lx), round(ly)-5+i*11),
                      line, fill=col, font=font_small, anchor='mm')

    # Aiguille
    na = math.pi + (score/100)*math.pi
    nx = cx + (RIN-10)*math.cos(na)
    ny = cy + (RIN-10)*math.sin(na)
    draw.line([(cx+1,cy+1),(round(nx)+1,round(ny)+1)], fill=(200,200,200), width=4)
    draw.line([(cx,cy),(round(nx),round(ny))], fill=(30,30,30), width=4)
    draw.ellipse([cx-7,cy-7,cx+7,cy+7], fill=(50,50,50))
    draw.ellipse([cx-3,cy-3,cx+3,cy+3], fill=(220,220,220))

    # Score + zone
    sc = score_color(score)
    draw.text((cx, cy-48), str(score), fill=sc, font=font_score, anchor='mm')
    draw.text((cx, cy-18), zone_label.upper(), fill=sc, font=font_zone, anchor='mm')
    draw.text((cx, cy-4), 'CNN Fear & Greed Index',
              fill=(170,170,170), font=font_note, anchor='mm')

    # ── Historique (colonne droite, bien séparée) ────────────────────────
    hx    = cx + ROUT + 40   # démarre après la jauge + marge
    hy    = 30
    bar_w = 110

    draw.text((hx, hy), 'Historique récent',
              fill=(80,80,80), font=font_zone, anchor='lm')
    hy += 24

    for (lbl, val, zone_str) in history:
        col = score_color(val)
        draw.text((hx, hy), lbl, fill=(120,120,120), font=font_hist_l, anchor='lm')
        bar_y = hy + 14
        draw.rectangle([hx, bar_y, hx+bar_w, bar_y+7], fill=(225,225,225))
        bw = max(round(val/100*bar_w), 2)
        draw.rectangle([hx, bar_y, hx+bw, bar_y+7], fill=col)
        draw.text((hx+bar_w+8, bar_y+3),
                  f'{val}  {zone_str}', fill=col, font=font_hist_v, anchor='lm')
        hy += 34

    # Ligne séparatrice + note
    note_y = H - 22
    draw.line([(14, note_y-10),(W-14, note_y-10)], fill=(210,210,210), width=1)
    note = ('Contrarian : Extreme Fear (<20) = signal achat historique. '
            f'À {score} ({zone_label}), marge haussière disponible avant surchauffe (>80).')
    draw.text((14, note_y), note, fill=(150,150,150), font=font_note, anchor='lm')

    img.save(output_path, dpi=(150,150))
    return output_path


if __name__ == '__main__':
    history = [
        ("Aujourd'hui",    60, "Greed"),
        ("Veille clôture", 56, "Greed"),
        ("Il y a 1 sem.",  37, "Fear"),
        ("Il y a 1 mois",  20, "Extreme Fear"),
    ]
    make_fear_greed_gauge(60, 'Greed', history,
                          '/home/claude/fear_greed_v2.png')
    print("OK")
