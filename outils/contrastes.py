"""Vérifie les contrastes WCAG AA (4,5:1) des couleurs de texte de site/style.css, en clair et en sombre.

Usage : python outils/contrastes.py   (code de sortie 1 si une paire échoue)
"""

import re
import sys
from pathlib import Path

CSS = (Path(__file__).resolve().parent.parent / "site" / "style.css").read_text()

# (texte, fond) : toutes les paires où du texte se pose sur une couleur de la palette.
PAIRES = [
    ("encre", "fond"), ("encre", "surf"), ("gris", "fond"), ("gris", "surf"),
    ("accent-texte", "surf"), ("accent-texte", "fond"),
    ("blanc", "nuit"), ("bande-texte", "nuit"), ("bande-attenue", "nuit"),
    ("sur-lilas", "lilas"), ("sur-puce-active", "puce-active"),
]


def variables(bloc: str) -> dict[str, str]:
    return dict(re.findall(r"--([\w-]+):\s*([^;]+);", bloc))


def palettes() -> dict[str, dict[str, str]]:
    clair = variables(re.search(r":root\s*{(.*?)}", CSS, re.S).group(1))
    sombre_bloc = re.search(r"prefers-color-scheme:\s*dark\)\s*{\s*:root\s*{(.*?)}", CSS, re.S).group(1)
    sombre = {**clair, **variables(sombre_bloc)}
    return {"clair": clair, "sombre": sombre}


def resoudre(nom: str, vars_: dict[str, str]) -> str:
    if nom == "blanc":
        return "#FFFFFF"
    v = vars_[nom].split("/*")[0].strip()
    m = re.fullmatch(r"var\(--([\w-]+)\)", v)
    return resoudre(m.group(1), vars_) if m else v


def luminance(hexa: str) -> float:
    r, g, b = (int(hexa.lstrip("#")[i:i + 2], 16) / 255 for i in (0, 2, 4))
    lin = [c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4 for c in (r, g, b)]
    return 0.2126 * lin[0] + 0.7152 * lin[1] + 0.0722 * lin[2]


def ratio(a: str, b: str) -> float:
    la, lb = sorted((luminance(a), luminance(b)), reverse=True)
    return (la + 0.05) / (lb + 0.05)


def main() -> int:
    echecs = 0
    for mode, vars_ in palettes().items():
        for texte, fond in PAIRES:
            ct, cf = resoudre(texte, vars_), resoudre(fond, vars_)
            r = ratio(ct, cf)
            ok = r >= 4.5
            echecs += not ok
            print(f"{mode:7} {texte:>16} {ct} sur {fond:<12} {cf}  {r:5.2f}  {'OK' if ok else 'ÉCHEC'}")
    return 1 if echecs else 0


if __name__ == "__main__":
    sys.exit(main())
