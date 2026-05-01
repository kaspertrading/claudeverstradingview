# Widget HTML — Guide de construction

## Structure générale

Le widget est un bloc HTML/CSS rendu inline dans le chat via `show_widget`.
Il ne doit pas dépasser 5 colonnes côte à côte — A4 paysage comme référence mentale.

## Grille principale

```
[label 80px] [lun] [mar] [mer] [jeu] [ven]
```

- Colonne label : `80px` fixe, fond `--color-background-secondary`
- Colonnes jours : `1fr` chacune, `min-width: 820px` sur le conteneur pour éviter l'écrasement
- Colonne aujourd'hui : fond `#f6f9fe` (bleu très clair), header `#E6F1FB` texte `#0C447C`

## Sections

Deux dividers séparent les lignes :
1. `PRÉ-MARCHÉ` — fond `--color-background-secondary`
2. `APRÈS CLÔTURE (after-hours)` — même style

## Entrée par société

Ordre vertical dans chaque cellule :
1. Avatar circulaire 26px + ticker (flex row, gap 7px)
2. Secteur (10px, muted)
3. Badge importance (inline-block, border-radius 4px)
4. Estimation analystes (11px, muted)
5. Résultat ou statut (11px, bold, couleur selon beat/miss/mixed/pending)
6. Séparateur 0.5px entre entrées (sauf la dernière)

## Avatars sectoriels

```css
.av-finance  { background: #B5D4F4; color: #0C447C; }
.av-semi     { background: #CECBF6; color: #3C3489; }
.av-streaming{ background: #F5C4B3; color: #993C1D; }
.av-pharma   { background: #C0DD97; color: #3B6D11; }
.av-conso    { background: #FAC775; color: #854F0B; }
.av-tech     { background: #9FE1CB; color: #085041; }
```

Taille : `width: 26px; height: 26px; border-radius: 50%`
Police : `font-size: 9px; font-weight: 500; letter-spacing: -0.3px`

## Badges importance

```css
.imp-critical { background: #FCEBEB; color: #A32D2D; }  /* CRITIQUE NQ */
.imp-high     { background: #FAEEDA; color: #854F0B; }  /* Impact fort NQ */
.imp-med      { background: #EAF3DE; color: #3B6D11; }  /* Impact modéré */
```

Style commun : `font-size: 10px; padding: 2px 6px; border-radius: 4px; font-weight: 500`

## Couleurs résultats

```css
.beat    { color: #3B6D11; font-weight: 500; }  /* ✓ */
.miss    { color: #A32D2D; font-weight: 500; }  /* ⚠ */
.mixed   { color: #854F0B; font-weight: 500; }  /* ~ */
.pending { color: var(--color-text-secondary); font-style: italic; }  /* → */
```

## Légende en bas

Flex row, gap 10px, fond secondary, font-size 11px :
- Cercles 12px (même couleurs que avatars) + label secteur
- Toujours présente pour que le widget soit autonome

## Règles CSS importantes

- `overflow-x: auto` sur le wrapper — le tableau est plus large que mobile
- Jamais de `position: fixed`
- Toutes les couleurs via CSS variables ou valeurs hex compatibles dark mode
- `border: 0.5px solid var(--color-border-tertiary)` pour les séparateurs fins
- `border-radius: var(--border-radius-lg)` sur le conteneur principal

## Cellules vides

Si aucune publication pour un slot/jour :
```html
<div class="empty">—</div>
```
`font-size: 11px; color: var(--color-text-secondary); font-style: italic`
