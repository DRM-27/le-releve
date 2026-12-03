"""Adresses stables des pages de jeux.

Pourquoi : l'adresse d'une page de jeu était fabriquée avec le nom du jeu (/jeux/<nom>-<id>/). Les studios renomment leurs
jeux sans arrêt (« [UPD 11] », « [DAY 2 🎁] », « 🎄 »…) : au 03/12, 612 jeux sur 1 322 avaient déjà changé d'adresse, et
l'ancienne renvoyait une erreur 404 (5 des 16 pages qui avaient reçu des clics Google).

Règle : chaque jeu reçoit UNE adresse, fixée la première fois qu'on le voit, puis plus jamais modifiée.
Elle est faite du nom nettoyé (sans les crochets, parenthèses et emojis d'événement) suivi de l'identifiant Roblox.
Le registre data/adresses.json garde cette adresse ; il est complété à chaque relevé et commité avec les données.
Toute autre adresse /jeux/<n'importe quoi>-<id>/ est redirigée (301) vers la bonne par functions/_middleware.js.

Ne modifie jamais une adresse existante du registre : c'est tout l'intérêt.
"""
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import DATA, load_games, slugify  # noqa: E402

REGISTRE = DATA / "adresses.json"
_CACHE = None

# Segments d'événement que les studios ajoutent et retirent : [UPD 11], (NEW), 【EVENT】, {2x}…
_BRACKETS = re.compile(r"\[[^\]]*\]|\([^)]*\)|【[^】]*】|\{[^}]*\}|<[^>]*>")


def clean_slug(name):
    """Nom nettoyé pour l'adresse : sans les crochets d'événement ni les emojis, 60 caractères au plus."""
    base = slugify(_BRACKETS.sub(" ", name or ""))
    if base == "article" or not base:          # slugify renvoie « article » quand il ne reste rien
        base = slugify(name or "")
    if base == "article" or not base:
        base = "jeu"
    return base[:60].strip("-") or "jeu"


def charger():
    global _CACHE
    if _CACHE is None:
        try:
            _CACHE = json.loads(REGISTRE.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            _CACHE = {}
    return _CACHE


def adresse(uid, name):
    """Adresse (slug) stable d'un jeu : celle du registre, sinon celle que le registre lui donnera."""
    uid = str(uid)
    return charger().get(uid) or f"{clean_slug(name)}-{uid}"


def completer():
    """Ajoute au registre les jeux qui n'y sont pas encore. Ne touche jamais une adresse existante."""
    reg = dict(charger())
    nouveaux = 0
    for uid, g in load_games().items():
        if uid not in reg:
            reg[uid] = f"{clean_slug(g.get('name') or uid)}-{uid}"
            nouveaux += 1
    if nouveaux or not REGISTRE.exists():
        REGISTRE.write_text(json.dumps(dict(sorted(reg.items(), key=lambda kv: int(kv[0]))), ensure_ascii=False, indent=0) + "\n",
                            encoding="utf-8")
    global _CACHE
    _CACHE = reg
    return nouveaux, len(reg)


if __name__ == "__main__":
    n, total = completer()
    print(f"Adresses stables : {n} nouvelle(s), {total} au total.")
