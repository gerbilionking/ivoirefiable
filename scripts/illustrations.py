#!/usr/bin/env python3
"""Génère les illustrations originales des catégories de l'annuaire (SVG).

Usage : python3 scripts/illustrations.py
Sortie : assets/illustrations/<categorie>.svg       (bannière des fiches, 1200×300)
         assets/illustrations/<categorie>-icon.svg  (icône des listes, carré)

Dessins 100 % IvoireFiable (formes simples), aucune image externe.
Chaque pictogramme est dessiné dans un carré 100×100 avec trois teintes :
D = couleur foncée, A = couleur d'accent, W = blanc.
"""
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "assets" / "illustrations"

# Familles de couleurs : (fond clair, accent, foncé)
FOOD = ("#fff1e0", "#f77f00", "#8a4a00")
HEALTH = ("#e3f5ec", "#009e60", "#00573a")
MONEY = ("#e8eef7", "#3b74ad", "#1d3a57")
BEAUTY = ("#f8e9f1", "#c2528a", "#6e2a4c")
TECH = ("#e6f3f5", "#1f8a9c", "#124a55")
LEARN = ("#fdf4d9", "#d99a00", "#6b4a00")

W = "#ffffff"

# Pictogrammes : fonctions (D, A) -> SVG dans un carré 100×100
PICTOS = {
    "restaurants": (FOOD, lambda D, A: f"""
<circle cx="50" cy="52" r="27" fill="{W}" stroke="{D}" stroke-width="5"/>
<circle cx="50" cy="52" r="15" fill="none" stroke="{A}" stroke-width="4"/>
<rect x="9" y="22" width="5" height="64" rx="2.5" fill="{D}"/>
<path d="M4 20 v16 q0 7 7.5 7 q7.5 0 7.5 -7 v-16" fill="none" stroke="{D}" stroke-width="4" stroke-linecap="round"/>
<path d="M92 86 V18 q-11 7 -11 28 v8 h6 v32 z" fill="{D}"/>"""),
    "fast-food": (FOOD, lambda D, A: f"""
<path d="M16 46 q0 -26 34 -26 q34 0 34 26 z" fill="{A}"/>
<circle cx="38" cy="32" r="2" fill="{W}"/><circle cx="52" cy="28" r="2" fill="{W}"/><circle cx="64" cy="34" r="2" fill="{W}"/>
<path d="M14 52 q9 -7 18 0 t18 0 t18 0 t18 0" fill="none" stroke="#3aa35b" stroke-width="6" stroke-linecap="round"/>
<rect x="15" y="57" width="70" height="11" rx="5.5" fill="{D}"/>
<path d="M16 73 h68 q0 11 -12 11 h-44 q-12 0 -12 -11 z" fill="{A}"/>"""),
    "cafes": (FOOD, lambda D, A: f"""
<path d="M18 42 h50 v20 q0 22 -25 22 q-25 0 -25 -22 z" fill="{D}"/>
<path d="M68 48 h6 q10 0 10 10 q0 10 -10 10 h-8" fill="none" stroke="{D}" stroke-width="6"/>
<rect x="10" y="86" width="66" height="6" rx="3" fill="{A}"/>
<path d="M32 34 q-6 -7 0 -14 q6 -7 0 -14" fill="none" stroke="{A}" stroke-width="4" stroke-linecap="round"/>
<path d="M48 34 q-6 -7 0 -14 q6 -7 0 -14" fill="none" stroke="{A}" stroke-width="4" stroke-linecap="round"/>"""),
    "bars": (FOOD, lambda D, A: f"""
<path d="M22 30 h42 v48 q0 8 -8 8 h-26 q-8 0 -8 -8 z" fill="{A}"/>
<path d="M64 40 h8 q10 0 10 12 v8 q0 12 -10 12 h-8" fill="none" stroke="{D}" stroke-width="6"/>
<path d="M18 30 q0 -14 14 -14 q4 -8 14 -6 q10 -6 18 4 q8 2 6 16 z" fill="{W}" stroke="{D}" stroke-width="4" stroke-linejoin="round"/>
<rect x="31" y="42" width="5" height="34" rx="2.5" fill="{W}" opacity=".55"/>
<rect x="46" y="42" width="5" height="34" rx="2.5" fill="{W}" opacity=".55"/>"""),
    "boulangeries": (FOOD, lambda D, A: f"""
<g transform="rotate(-35 44 44)">
<rect x="2" y="32" width="84" height="24" rx="12" fill="{A}"/>
<path d="M20 38 l8 12 M36 38 l8 12 M52 38 l8 12 M68 38 l8 12" stroke="{D}" stroke-width="4" stroke-linecap="round"/>
</g>
<ellipse cx="70" cy="74" rx="24" ry="17" fill="{D}"/>
<path d="M58 68 q4 6 0 12 M70 64 q4 8 0 18 M82 68 q4 6 0 12" fill="none" stroke="{A}" stroke-width="3.5" stroke-linecap="round"/>"""),
    "supermarches": (FOOD, lambda D, A: f"""
<path d="M6 18 h12 l10 46 h50 l10 -34 h-64" fill="none" stroke="{D}" stroke-width="6" stroke-linejoin="round" stroke-linecap="round"/>
<path d="M26 36 h58 l-7 22 h-46 z" fill="{A}"/>
<circle cx="34" cy="80" r="7" fill="{D}"/><circle cx="72" cy="80" r="7" fill="{D}"/>"""),
    "hotels": (LEARN, lambda D, A: f"""
<rect x="8" y="22" width="8" height="64" rx="3" fill="{D}"/>
<rect x="84" y="46" width="8" height="40" rx="3" fill="{D}"/>
<rect x="12" y="58" width="76" height="16" rx="4" fill="{D}"/>
<rect x="18" y="44" width="22" height="14" rx="7" fill="{W}" stroke="{D}" stroke-width="3"/>
<path d="M42 58 v-12 q0 -6 6 -6 h34 q6 0 6 6 v12 z" fill="{A}"/>"""),
    "pharmacies": (HEALTH, lambda D, A: f"""
<rect x="12" y="12" width="76" height="76" rx="18" fill="{A}"/>
<path d="M40 24 h20 v16 h16 v20 h-16 v16 h-20 v-16 h-16 v-20 h16 z" fill="{W}"/>"""),
    "cliniques": (HEALTH, lambda D, A: f"""
<rect x="16" y="26" width="68" height="62" rx="5" fill="{D}"/>
<rect x="36" y="10" width="28" height="22" rx="4" fill="{A}"/>
<path d="M47 14 h6 v5 h5 v6 h-5 v5 h-6 v-5 h-5 v-6 h5 z" fill="{W}"/>
<rect x="24" y="38" width="12" height="10" rx="2" fill="{W}"/><rect x="44" y="38" width="12" height="10" rx="2" fill="{W}"/><rect x="64" y="38" width="12" height="10" rx="2" fill="{W}"/>
<rect x="24" y="54" width="12" height="10" rx="2" fill="{W}"/><rect x="64" y="54" width="12" height="10" rx="2" fill="{W}"/>
<path d="M42 88 v-20 h16 v20" fill="{A}"/>"""),
    "dentistes": (HEALTH, lambda D, A: f"""
<path d="M50 24 q-8 -8 -20 -6 q-16 3 -14 22 q1 12 6 22 q4 9 6 22 q2 8 7 6 q4 -2 5 -14 q1 -10 10 -10 q9 0 10 10 q1 12 5 14 q5 2 7 -6 q2 -13 6 -22 q5 -10 6 -22 q2 -19 -14 -22 q-12 -2 -20 6 z" fill="{W}" stroke="{D}" stroke-width="5" stroke-linejoin="round"/>
<path d="M30 34 q4 -6 12 -4" fill="none" stroke="{A}" stroke-width="4" stroke-linecap="round"/>"""),
    "banques": (MONEY, lambda D, A: f"""
<path d="M50 8 l40 20 h-80 z" fill="{D}"/>
<rect x="12" y="30" width="76" height="6" rx="2" fill="{D}"/>
<rect x="18" y="40" width="9" height="34" rx="2" fill="{A}"/><rect x="36" y="40" width="9" height="34" rx="2" fill="{A}"/>
<rect x="55" y="40" width="9" height="34" rx="2" fill="{A}"/><rect x="73" y="40" width="9" height="34" rx="2" fill="{A}"/>
<rect x="8" y="78" width="84" height="10" rx="3" fill="{D}"/>
<circle cx="50" cy="22" r="4" fill="{W}"/>"""),
    "assurances": (MONEY, lambda D, A: f"""
<path d="M50 8 l34 12 v24 q0 30 -34 46 q-34 -16 -34 -46 v-24 z" fill="{D}"/>
<path d="M50 18 l24 8 v18 q0 22 -24 34 z" fill="{A}"/>
<path d="M34 48 l11 11 l21 -22" fill="none" stroke="{W}" stroke-width="7" stroke-linecap="round" stroke-linejoin="round"/>"""),
    "notaires": (MONEY, lambda D, A: f"""
<path d="M18 8 h44 l18 18 v66 h-62 z" fill="{W}" stroke="{D}" stroke-width="5" stroke-linejoin="round"/>
<path d="M62 8 v18 h18" fill="none" stroke="{D}" stroke-width="5" stroke-linejoin="round"/>
<path d="M28 34 h30 M28 46 h40 M28 58 h24" stroke="{D}" stroke-width="4" stroke-linecap="round"/>
<circle cx="64" cy="72" r="12" fill="{A}"/>
<path d="M58 82 l-4 14 l10 -6 l10 6 l-4 -14" fill="{A}"/>"""),
    "avocats": (MONEY, lambda D, A: f"""
<rect x="47" y="14" width="6" height="66" rx="3" fill="{D}"/>
<rect x="28" y="80" width="44" height="8" rx="4" fill="{D}"/>
<rect x="14" y="22" width="72" height="5" rx="2.5" fill="{D}"/>
<circle cx="50" cy="16" r="6" fill="{A}"/>
<path d="M20 27 l-12 28 M20 27 l12 28 M80 27 l-12 28 M80 27 l12 28" stroke="{D}" stroke-width="2.5"/>
<path d="M4 55 h32 q-2 14 -16 14 q-14 0 -16 -14 z" fill="{A}"/>
<path d="M64 55 h32 q-2 14 -16 14 q-14 0 -16 -14 z" fill="{A}"/>"""),
    "agences-immobilieres": (MONEY, lambda D, A: f"""
<path d="M10 46 l40 -34 l40 34" fill="none" stroke="{D}" stroke-width="7" stroke-linecap="round" stroke-linejoin="round"/>
<path d="M20 40 v48 h60 v-48 l-30 -25 z" fill="{A}"/>
<rect x="42" y="60" width="16" height="28" rx="2" fill="{D}"/>
<rect x="26" y="50" width="12" height="12" rx="2" fill="{W}"/><rect x="62" y="50" width="12" height="12" rx="2" fill="{W}"/>
<circle cx="78" cy="18" r="7" fill="none" stroke="{D}" stroke-width="4"/>
<path d="M78 25 v16 m0 -6 h5 m-5 -5 h4" stroke="{D}" stroke-width="4" stroke-linecap="round"/>"""),
    "coiffeurs": (BEAUTY, lambda D, A: f"""
<circle cx="26" cy="74" r="12" fill="none" stroke="{D}" stroke-width="6"/>
<circle cx="56" cy="80" r="12" fill="none" stroke="{D}" stroke-width="6"/>
<path d="M33 64 l40 -52 M48 70 l-6 -58" stroke="{D}" stroke-width="6" stroke-linecap="round"/>
<rect x="72" y="18" width="14" height="70" rx="4" fill="{A}"/>
<path d="M72 28 h-7 M72 36 h-7 M72 44 h-7 M72 52 h-7 M72 60 h-7 M72 68 h-7 M72 76 h-7" stroke="{A}" stroke-width="3" stroke-linecap="round"/>"""),
    "beaute": (BEAUTY, lambda D, A: f"""
<rect x="20" y="44" width="38" height="44" rx="10" fill="{A}"/>
<rect x="29" y="30" width="20" height="16" rx="3" fill="{D}"/>
<rect x="33" y="8" width="12" height="24" rx="5" fill="{D}"/>
<rect x="26" y="52" width="6" height="26" rx="3" fill="{W}" opacity=".6"/>
<path d="M70 30 l3 8 l8 3 l-8 3 l-3 8 l-3 -8 l-8 -3 l8 -3 z" fill="{A}"/>
<path d="M80 60 l2 5 l5 2 l-5 2 l-2 5 l-2 -5 l-5 -2 l5 -2 z" fill="{D}"/>"""),
    "salles-de-sport": (BEAUTY, lambda D, A: f"""
<rect x="28" y="46" width="44" height="8" rx="4" fill="{D}"/>
<rect x="16" y="28" width="12" height="44" rx="4" fill="{A}"/><rect x="72" y="28" width="12" height="44" rx="4" fill="{A}"/>
<rect x="6" y="36" width="10" height="28" rx="4" fill="{D}"/><rect x="84" y="36" width="10" height="28" rx="4" fill="{D}"/>"""),
    "garages": (TECH, lambda D, A: f"""
<path d="M70 10 a20 20 0 0 0 -20 26 l-38 38 a8 8 0 0 0 12 12 l38 -38 a20 20 0 0 0 26 -20 l-12 10 l-12 -4 l-4 -12 z" fill="{D}"/>
<circle cx="18" cy="80" r="3.5" fill="{W}"/>
<circle cx="80" cy="78" r="13" fill="none" stroke="{A}" stroke-width="5"/>
<circle cx="80" cy="78" r="4" fill="{A}"/>"""),
    "stations-service": (TECH, lambda D, A: f"""
<rect x="14" y="14" width="46" height="74" rx="6" fill="{D}"/>
<rect x="22" y="22" width="30" height="20" rx="3" fill="{W}"/>
<rect x="8" y="84" width="58" height="8" rx="3" fill="{D}"/>
<path d="M60 40 h10 q6 0 6 6 v28 q0 6 6 6 q6 0 6 -6 v-38 l-10 -10" fill="none" stroke="{A}" stroke-width="5" stroke-linecap="round" stroke-linejoin="round"/>
<path d="M30 54 q7 -10 7 -14 q0 0 7 9 q3 6 -1 10 q-6 5 -13 -5 z" fill="{A}"/>"""),
    "telephonie": (TECH, lambda D, A: f"""
<rect x="26" y="6" width="48" height="88" rx="10" fill="{D}"/>
<rect x="31" y="16" width="38" height="62" rx="3" fill="{W}"/>
<rect x="43" y="10" width="14" height="3" rx="1.5" fill="{W}" opacity=".6"/>
<circle cx="50" cy="86" r="3.5" fill="{W}" opacity=".7"/>
<path d="M40 40 q10 -10 20 0 M44 46 q6 -6 12 0" fill="none" stroke="{A}" stroke-width="4" stroke-linecap="round"/>
<circle cx="50" cy="54" r="3.5" fill="{A}"/>"""),
    "ecoles": (LEARN, lambda D, A: f"""
<path d="M50 24 q-16 -10 -40 -8 v64 q24 -2 40 8 z" fill="{A}"/>
<path d="M50 24 q16 -10 40 -8 v64 q-24 -2 -40 8 z" fill="{D}"/>
<path d="M18 30 q14 -1 24 4 M18 42 q14 -1 24 4 M18 54 q14 -1 24 4" stroke="{W}" stroke-width="3" stroke-linecap="round" opacity=".8"/>
<path d="M58 34 q10 -5 24 -4 M58 46 q10 -5 24 -4 M58 58 q10 -5 24 -4" stroke="{W}" stroke-width="3" stroke-linecap="round" opacity=".5"/>"""),
    "universites": (LEARN, lambda D, A: f"""
<path d="M50 14 l44 20 l-44 20 l-44 -20 z" fill="{D}"/>
<path d="M24 44 v20 q26 18 52 0 v-20 l-26 12 z" fill="{D}"/>
<path d="M50 34 l30 6 v26" fill="none" stroke="{A}" stroke-width="3.5" stroke-linecap="round"/>
<rect x="76" y="64" width="8" height="16" rx="3" fill="{A}"/>"""),
}


def picto(cat):
    (bg, accent, dark), draw = PICTOS[cat]
    return bg, accent, dark, draw(dark, accent)


def icon_svg(cat):
    bg, accent, dark, g = picto(cat)
    return f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 120 120" role="img" aria-hidden="true">
<rect width="120" height="120" rx="28" fill="{bg}"/>
<g transform="translate(18 18) scale(.84)">{g}</g>
</svg>
"""


def banner_svg(cat):
    bg, accent, dark, g = picto(cat)
    # Motif discret de losanges (inspiré des tissages), cercles décoratifs, pictogramme au centre
    diamonds = "".join(
        f'<path d="M{x} {y} l7 -7 l7 7 l-7 7 z" fill="{accent}" opacity="{.10 if (x // 28 + y // 28) % 2 else .18}"/>'
        for x in range(0, 1200, 28) for y in (272, 300))
    return f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1200 300" preserveAspectRatio="xMidYMid slice" role="img" aria-hidden="true">
<rect width="1200" height="300" fill="{bg}"/>
<circle cx="140" cy="40" r="120" fill="{W}" opacity=".45"/>
<circle cx="1080" cy="250" r="150" fill="{W}" opacity=".45"/>
<circle cx="330" cy="200" r="34" fill="none" stroke="{accent}" stroke-width="6" opacity=".25"/>
<circle cx="880" cy="70" r="22" fill="{accent}" opacity=".18"/>
<circle cx="960" cy="150" r="9" fill="{dark}" opacity=".18"/>
<circle cx="250" cy="110" r="7" fill="{dark}" opacity=".18"/>
<path d="M410 70 q20 -20 40 0 t40 0" fill="none" stroke="{accent}" stroke-width="5" stroke-linecap="round" opacity=".3"/>
<path d="M720 230 q20 -20 40 0 t40 0" fill="none" stroke="{accent}" stroke-width="5" stroke-linecap="round" opacity=".3"/>
{diamonds}
<circle cx="600" cy="140" r="104" fill="{W}"/>
<circle cx="600" cy="140" r="104" fill="none" stroke="{accent}" stroke-width="4" opacity=".35"/>
<g transform="translate(530 70) scale(1.4)">{g}</g>
</svg>
"""


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    for cat in PICTOS:
        (OUT / f"{cat}.svg").write_text(banner_svg(cat), encoding="utf-8")
        (OUT / f"{cat}-icon.svg").write_text(icon_svg(cat), encoding="utf-8")
    print(f"{len(PICTOS)} catégories -> {OUT}")


if __name__ == "__main__":
    main()
