# PDF ReportLab — Notes techniques

## Utilisation du template

Toujours partir de `scripts/earnings_template.py`.
Seules les **sections ①, ② et ②.5** doivent être modifiées — le moteur (③) ne change jamais.

```
①   Paramètres    → WEEK_LABEL, GENERATED_DATE, TODAY_COL, DAYS
②   Données       → dict entries {(jour, slot): [liste d'entrées]}
②.5 Page 2 (opt.) → SUMMARY_BLOCKS et MACRO_BLOCKS (vides → 1 page)
③   Moteur PDF    → NE PAS MODIFIER
④   Exécution     → if __name__ == "__main__"
```

## Page 2 (synthèse + macro) — depuis v1.1.0

Génération conditionnelle : si `SUMMARY_BLOCKS` ou `MACRO_BLOCKS` contient au moins un
bloc, une page 2 est ajoutée automatiquement avec deux chapitres ("Résumé de la semaine"
et "Lecture macro"). Les deux listes vides → 1 seule page comme avant.

Types de blocs supportés :
- `{"type": "para", "text": "..."}` — paragraphe simple, wrapping automatique
- `{"type": "bullet", "label": "Mercredi 29", "text": "..."}` — pastille bleue + texte
  indenté (idéal pour une analyse jour par jour dans le résumé)
- `{"type": "spacer", "h": 6}` — espace vertical en points

Le moteur page 2 utilise les helpers `_draw_chapter()` et `_draw_page_2()` qui réutilisent
les couleurs et fonts de la page 1 pour garantir la cohérence visuelle (header sombre
`BG_HEADER`, bandeaux titres `BG_TODAY_HDR`, pastilles `BG_TODAY_HDR`).

## Export PNG de la page 1 — depuis v1.2.0 (croppé depuis v1.2.1)

Le template exporte automatiquement la page 1 (tableau + légende) en PNG haute résolution
à côté du PDF, pour intégration dans d'autres rapports PDF.

**Activation et paramètres** (section ①) :
- `EXPORT_PNG = True` (défaut) : active l'export
- `PNG_DPI = 300` (défaut) : résolution recommandée pour A4

**Sortie** : `<chemin_pdf>_p1.png` à côté du PDF.

**Implémentation** :
- Le moteur tracke `legend_bottom_pt` lors du dessin de la légende et le passe à
  `_export_page1_png()` dans le paramètre `crop_box_pt`
- La fonction utilise `pdftoppm` (Poppler) en priorité, fallback `pdf2image`
- Le crop est appliqué via Pillow (PIL) après le rendu, sur la base de la bounding box
- Si Pillow n'est pas disponible, le PNG plein-page est conservé avec un avertissement

Cette approche garantit un PNG **pixel-parfait identique** au PDF (même moteur de rendu),
sans dupliquer la logique de dessin, et avec un crop précis basé sur la position réelle
du contenu (pas de constantes empiriques).

**Format de sortie typique** : ~2480×2640 pixels à 300 DPI (ratio L/H ~1.06).

**Intégration dans un autre PDF ReportLab** :

```python
from reportlab.lib.units import mm

c.drawImage("/mnt/user-data/outputs/earnings_nasdaq_27avr_1mai_2026_p1.png",
            x=15*mm, y=20*mm,
            width=180*mm, height=192*mm,   # ratio préservé
            preserveAspectRatio=True)
```

## Mise en page

- Format : A4 portrait (595 × 842 pt)
- Marges : 12mm de chaque côté
- Largeur colonne label : 16mm
- Largeur colonne jour : `(usable_width - label_width) / 5`

## Wrapping automatique

**Point critique** : ReportLab `drawString` ne wrappe pas nativement.
Le template inclut `wrap_text(c, text, font, size, max_width)` qui :
1. Découpe le texte mot par mot
2. Teste la largeur avec `c.stringWidth()`
3. Retourne une liste de lignes respectant `max_width`

La `max_width` pour le contenu texte d'une cellule est :
```python
text_max = col_w - pad * 2 - 2   # pad=5pt de chaque côté + 2pt de sécurité
```

Le préfixe d'icône (ex: `"✓ "`) est soustrait de la largeur de la première ligne :
```python
prefix_w = c.stringWidth(prefix, "Helvetica-Bold", 6.5)
all_lines = wrap_text(c, res_text, "Helvetica-Bold", 6.5, text_max - prefix_w)
```

## Calcul de hauteur dynamique

La hauteur de chaque section est calculée **avant** le dessin via `est_height()`.
Cette fonction simule le wrapping pour chaque entrée et somme :
- 20pt : avatar + nom
- 11pt : badge
- `n_lignes_est × 8pt` : estimation (après wrapping)
- `n_lignes_res × 8pt` : résultat (après wrapping)
- 6pt : séparateur

La hauteur de section = `max(est_height de toutes les colonnes) + 6pt de padding`.

⚠️ Si `est_height()` et `draw_entry()` ne sont pas synchronisés, les contenus dépassent
les bordures. Toute modification du dessin doit être répercutée dans l'estimation.

## Grille

Les bordures sont dessinées **après** les fonds de cellules (ordre de dessin important) :
1. `rect` fond de chaque cellule (fill=1, stroke=0)
2. `rect` bordure externe (fill=0, stroke=1, lineWidth=0.6)
3. `line` séparateurs verticaux internes (lineWidth=0.5)

Couleurs :
- Bordure externe + séparateurs forts : `#A0B4C8`
- Séparateurs internes légers : `#C8D4DF`
- Séparateurs intra-entrée : `#C8D4DF`, lineWidth=0.3

## Avatars

Dessinés avec `c.circle(x, y, r, fill=1, stroke=0)` :
- Rayon : 7pt dans les cellules, 5.5pt dans la légende
- Texte centré : `c.drawCentredString(x, y - fs*0.36, code)`
- Le facteur `0.36` compense l'absence de baseline verticale dans ReportLab

Police avatar :
- 4 caractères ou plus → `font-size: 5.5`
- 1–3 caractères → `font-size: 6.5`

## Palette PDF (fond blanc)

```python
BG_PAGE      = #FFFFFF   # fond page
BG_HEADER    = #1A1A2E   # bandeau titre (sombre pour contraste)
BG_COL_HDR   = #F0F4F8   # fond en-têtes colonnes
BG_TODAY_HDR = #1A4A7A   # en-tête colonne aujourd'hui
BG_TODAY_COL = #EAF3FB   # fond cellules colonne aujourd'hui
BG_DIVIDER   = #E8EDF2   # fond dividers PRÉ-MARCHÉ / AFTER-HOURS
BG_LABEL     = #F5F7FA   # fond colonne label gauche
```

## Footer

Toujours inclure en bas de page :
```python
f"Données : recherche web · Généré le {GENERATED_DATE} · Pour usage personnel uniquement"
```
Font : Helvetica 6pt, centré, couleur muted `#666666`, à `margin/2` du bas.

## Dépendances

```bash
pip install reportlab --break-system-packages
```
ReportLab version testée : 4.4.10
Aucune autre dépendance externe (pas de PIL, pas de numpy).
