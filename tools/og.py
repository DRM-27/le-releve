"""Images de partage (Open Graph, 1200 × 630) et badges SVG « Classé sur PlayLedgers ».

Les images sont générées à chaque construction, sans être archivées dans le dépôt. Les icônes des jeux sont
téléchargées depuis le CDN de Roblox et gardées en cache ; si le téléchargement échoue, l'image se passe d'icône.
"""
import hashlib
import io
import os
import urllib.request
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

FONT = str(Path(__file__).resolve().parent / "og" / "SchibstedGrotesk.ttf")
CACHE = Path(os.environ.get("OG_CACHE", Path.home() / ".cache" / "releve-icons"))
W, H = 1200, 630
BG, CARD, RULE, INK, MUTED, BLUE, GREEN, RED = "#0b0e14", "#151d2a", "#222f43", "#f8fafc", "#94a3b8", "#3b82f6", "#10b981", "#ef4444"


def font(size, weight="Bold"):
    f = ImageFont.truetype(FONT, size)
    try:
        f.set_variation_by_name(weight)
    except Exception:
        pass
    return f


def get_icon(url, size):
    if not url:
        return None
    CACHE.mkdir(parents=True, exist_ok=True)
    p = CACHE / (hashlib.sha1(url.encode()).hexdigest() + ".png")
    if not p.exists():
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "PlayLedgersBot/1.0"}), timeout=6) as r:
                p.write_bytes(r.read())
        except Exception:
            return None
    try:
        im = Image.open(p).convert("RGBA").resize((size, size), Image.LANCZOS)
    except Exception:
        return None
    mask = Image.new("L", (size, size), 0)
    ImageDraw.Draw(mask).rounded_rectangle((0, 0, size - 1, size - 1), radius=size // 5, fill=255)
    im.putalpha(mask)
    return im


def base():
    im = Image.new("RGB", (W, H), BG)
    d = ImageDraw.Draw(im)
    for x in range(0, W, 40):
        d.line([(x, 0), (x, H)], fill="#0f1520")
    for y in range(0, H, 40):
        d.line([(0, y), (W, y)], fill="#0f1520")
    # marque
    # logo : carré bleu nuit #1b2a41, trois barres vertes #3cc46e (comme assets/icon.svg)
    x0, y0, s = 56, 34, 44
    d.rounded_rectangle((x0, y0, x0 + s, y0 + s), radius=10, fill="#1b2a41")
    k = s / 32
    for bx, by, bh in ((7, 16, 10), (13.5, 6, 20), (20, 11, 15)):
        d.rounded_rectangle((x0 + bx * k, y0 + by * k, x0 + (bx + 5) * k, y0 + (by + bh) * k), radius=2, fill="#3cc46e")
    d.text((112, 40), "PlayLedgers", font=font(30, "ExtraBold"), fill=INK)
    d.text((W - 60, 46), "Chiffres vérifiables", font=font(22, "Medium"), fill=MUTED, anchor="ra")
    return im, d


def wrap(d, text, f, width, max_lines):
    words, lines, cur = text.split(), [], ""
    for w in words:
        t = (cur + " " + w).strip()
        if d.textlength(t, font=f) <= width:
            cur = t
        else:
            lines.append(cur)
            cur = w
    lines.append(cur)
    if len(lines) > max_lines:
        lines = lines[:max_lines]
        lines[-1] = lines[-1].rstrip(" ,.:;") + "…"
    return lines


def spark(d, values, box, color):
    if len(values) < 2:
        return
    x0, y0, x1, y1 = box
    vmin, vmax = min(values), max(values)
    rng = (vmax - vmin) or 1
    pts = [(x0 + i * (x1 - x0) / (len(values) - 1), y1 - (v - vmin) / rng * (y1 - y0)) for i, v in enumerate(values)]
    d.polygon(pts + [(x1, y1), (x0, y1)], fill="#13233d" if color == BLUE else ("#0f2a22" if color == GREEN else "#2a1518"))
    d.line(pts, fill=color, width=5, joint="curve")


def article_card(path, kind, title, date_txt, icons=()):
    im, d = base()
    d.rounded_rectangle((60, 120, 60 + d.textlength(kind.upper(), font=font(20, "Bold")) + 28, 156), radius=6, fill="#13233d")
    d.text((74, 126), kind.upper(), font=font(20, "Bold"), fill="#60a5fa")
    y = 190
    for line in wrap(d, title, font(60, "ExtraBold"), W - 120, 4):
        d.text((60, y), line, font=font(60, "ExtraBold"), fill=INK)
        y += 70
    d.text((60, H - 70), date_txt, font=font(24, "Medium"), fill=MUTED)
    x = W - 60
    for url in list(icons)[:4][::-1]:
        ic = get_icon(url, 72)
        if ic:
            x -= 84
            im.paste(ic, (x, H - 100), ic)
    im.save(path, "PNG", optimize=True)


# ---------------------------------------------------------------- couvertures d'articles (1600 × 900)
CW, CH = 1600, 900
NAVY, NAVY_DEEP, BRAND = (27, 42, 65), (11, 17, 28), (60, 196, 110)


def _gradient():
    """Fond bleu nuit de la marque, plus clair en haut à droite."""
    im = Image.new("RGB", (CW, CH), NAVY_DEEP)
    px = im.load()
    for y in range(0, CH, 2):
        for x in range(0, CW, 2):
            t = max(0.0, 1 - (((x - CW * 0.85) / CW) ** 2 + ((y + CH * 0.1) / CH) ** 2) ** 0.5 / 1.05)
            c = tuple(int(NAVY_DEEP[i] + (NAVY[i] - NAVY_DEEP[i]) * t) for i in range(3))
            px[x, y] = c
            if x + 1 < CW: px[x + 1, y] = c
            if y + 1 < CH:
                px[x, y + 1] = c
                if x + 1 < CW: px[x + 1, y + 1] = c
    return im


_BG = None


def _shadow(im, box, radius, blur=28, alpha=150):
    from PIL import ImageFilter
    sh = Image.new("L", im.size, 0)
    x0, y0, x1, y1 = box
    ImageDraw.Draw(sh).rounded_rectangle((x0, y0 + 18, x1, y1 + 18), radius=radius, fill=alpha)
    sh = sh.filter(ImageFilter.GaussianBlur(blur))
    im.paste(Image.new("RGB", im.size, (3, 6, 12)), (0, 0), sh)


def _seed(key):
    return int(hashlib.sha1(key.encode()).hexdigest()[:8], 16)


GREEN_C, RED_C, SLATE, WHITE = (60, 196, 110), (239, 83, 80), (71, 85, 105), (248, 250, 252)


def _clean(name):
    """Nom de jeu lisible sur l'image : sans balises [UPDATE] ni émojis que la police n'a pas."""
    import re
    n = re.sub(r"[\[\(【][^\]\)】]*[\]\)】]", " ", name)
    n = "".join(ch for ch in n if ord(ch) < 0x2000 or ch in "’–—")
    return " ".join(n.split()) or name


def _fit(d, text, size, width, weight="ExtraBold", min_size=40):
    while size > min_size and d.textlength(text, font=font(size, weight)) > width:
        size -= 4
    return font(size, weight)


def _logo(d, x0, y0, s):
    d.rounded_rectangle((x0, y0, x0 + s, y0 + s), radius=s // 4.5, fill=NAVY + (255,))
    k = s / 32
    for bx, by, bh in ((7, 16, 10), (13.5, 6, 20), (20, 11, 15)):
        d.rounded_rectangle((x0 + bx * k, y0 + by * k, x0 + (bx + 5) * k, y0 + (by + bh) * k), radius=max(2, s // 20), fill=BRAND + (255,))


def _paste_icon(im, url, size, xy):
    ic = get_icon(url, size) if url else None
    if not ic:
        return False
    x, y = xy
    _shadow(im, (x, y, x + size, y + size), size // 5, blur=18, alpha=130)
    ImageDraw.Draw(im, "RGBA").rounded_rectangle((x - 4, y - 4, x + size + 4, y + size + 4), radius=size // 5 + 4, fill=(248, 250, 252, 45))
    im.paste(ic, (x, y), ic)
    return True


def _vis_duo(im, d, v, box):
    """Deux colonnes : moyenne des 7 jours précédents, puis moyenne du jour."""
    x0, y0, x1, y1 = box
    a, b = v["avant"], v["apres"]
    top = max(a["v"], b["v"]) or 1
    bw, gap = 210, 120
    bx = x0 + (x1 - x0 - 2 * bw - gap) // 2
    base = y1 - 70
    hmax = base - y0 - 150
    col = GREEN_C if b["v"] >= a["v"] else RED_C
    for i, (it, c) in enumerate(((a, SLATE), (b, col))):
        h = max(12, int(hmax * it["v"] / top))
        x = bx + i * (bw + gap)
        d.rounded_rectangle((x, base - h, x + bw, base), radius=18, fill=c + (255,))
        f = _fit(d, it["txt"], 56, bw + 110, min_size=44)
        lines = wrap(d, it["txt"], f, bw + 110, 2) if d.textlength(it["txt"], font=f) > bw + 110 else [it["txt"]]
        for j, ln in enumerate(reversed(lines)):
            d.text((x + bw / 2, base - h - 16 - j * (f.size + 6)), ln, font=f, fill=WHITE, anchor="md")
        d.text((x + bw / 2, base + 22), it["lab"], font=font(28, "Medium"), fill=(148, 163, 184), anchor="ma")
    # flèche entre les deux colonnes
    ax, ay = bx + bw + gap / 2, base - hmax * 0.35
    d.line([(ax - 38, ay), (ax + 30, ay)], fill=col + (255,), width=10)
    d.polygon([(ax + 46, ay), (ax + 18, ay - 22), (ax + 18, ay + 22)], fill=col + (255,))


def _vis_podium(im, d, v, box):
    """Classement horizontal : icône, barre proportionnelle, valeur."""
    x0, y0, x1, y1 = box
    rows = v["rows"][:5]
    top = max(r["v"] for r in rows) or 1
    rh = min(118, (y1 - y0) // max(1, len(rows)))
    for i, r in enumerate(rows):
        y = y0 + i * rh
        ic = 84
        d.text((x0, y + ic / 2), str(i + 1), font=font(40, "ExtraBold"), fill=(148, 163, 184), anchor="lm")
        has = _paste_icon(im, r.get("icon"), ic, (x0 + 50, y))
        d = ImageDraw.Draw(im, "RGBA")
        if not has:
            d.rounded_rectangle((x0 + 50, y, x0 + 50 + ic, y + ic), radius=ic // 5, fill=NAVY + (255,))
        bx = x0 + 160
        w = int((x1 - bx - 10) * (0.18 + 0.82 * r["v"] / top))
        c = GREEN_C if i == 0 else (51, 65, 85)
        d.rounded_rectangle((bx, y + 14, bx + w, y + ic - 14), radius=12, fill=c + (255,))
        f = font(34, "Bold")
        tw = d.textlength(r["txt"], font=f)
        if tw + 40 < w:
            d.text((bx + w - 20, y + ic / 2), r["txt"], font=f, fill=NAVY_DEEP if i == 0 else WHITE, anchor="rm")
        else:
            d.text((bx + w + 16, y + ic / 2), r["txt"], font=f, fill=WHITE, anchor="lm")
    return d


def _vis_ladder(im, d, v, box):
    """Les 50 places du classement ; celle du jeu est allumée."""
    x0, y0, x1, y1 = box
    n, pos = v["n"], v["rang"]
    cols, rows = 10, (n + 9) // 10
    cw = (x1 - x0) / cols
    ch = min(120, (y1 - y0) / rows)
    for k in range(n):
        r, c = divmod(k, cols)
        x, y = x0 + c * cw, y0 + r * ch
        on = (k + 1) == pos
        d.rounded_rectangle((x + 8, y + 8, x + cw - 8, y + ch - 8), radius=12,
                            fill=(GREEN_C + (255,)) if on else ((51, 65, 85, 255) if k + 1 < pos else (30, 41, 59, 255)))
        if on or (k + 1) in (1, 10, 20, 30, 40, 50):
            d.text((x + cw / 2, y + ch / 2), str(k + 1), font=font(30 if not on else 38, "ExtraBold"),
                   fill=NAVY_DEEP if on else (148, 163, 184), anchor="mm")


def _vis_waffle(im, d, v, box):
    """Grille de 100 cases : la part dont parle l'article est allumée."""
    x0, y0, x1, y1 = box
    k = max(0, min(100, int(round(v["on"]))))
    side = min((x1 - x0), (y1 - y0))
    cs = side / 10
    gx = x0 + (x1 - x0 - side) / 2
    for i in range(100):
        r, c = divmod(i, 10)
        x, y = gx + c * cs, y0 + r * cs
        d.rounded_rectangle((x + 5, y + 5, x + cs - 5, y + cs - 5), radius=8,
                            fill=(GREEN_C + (255,)) if i < k else (30, 41, 59, 255))


def _vis_bars(im, d, v, box):
    """Motif de la marque : barres montantes (décor, pas des données)."""
    x0, y0, x1, y1 = box
    r = _seed(v.get("key", "x"))
    n, gap = 7, 28
    bw = (x1 - x0 - (n - 1) * gap) / n
    for i in range(n):
        h = (y1 - y0) * (0.25 + 0.75 * i / (n - 1)) + ((r >> (i * 3)) % 5 - 2) * 14
        a = 70 + int(150 * i / (n - 1))
        x = x0 + i * (bw + gap)
        d.rounded_rectangle((x, y1 - h, x + bw, y1), radius=16, fill=BRAND + (a,))


def _vis_logo(im, d, v, box):
    x0, y0, x1, y1 = box
    sz = min(x1 - x0, y1 - y0) - 80
    _logo(d, int(x0 + (x1 - x0 - sz) / 2), int(y0 + (y1 - y0 - sz) / 2), int(sz))


VISUALS = {"logo": _vis_logo, "duo": _vis_duo, "podium": _vis_podium, "ladder": _vis_ladder, "waffle": _vis_waffle, "bars": _vis_bars}


def article_cover(path, spec):
    """Couverture 16:9 (1600 × 900) qui dit le fait de l'article : étiquette, jeu, grand chiffre, visuel du type.

    spec : {kicker, big, tone ("up" | "down" | None), game: {name, icon} | None, sub, date, visual: {kind, ...}}.
    Tous les textes et chiffres viennent de build.py (jetons des faits, déjà mis en forme dans la langue de la page)."""
    global _BG
    if _BG is None:
        _BG = _gradient()
    im = _BG.copy()
    d = ImageDraw.Draw(im, "RGBA")
    for x in range(0, CW, 50):
        d.line([(x, 0), (x, CH)], fill=(148, 163, 184, 9))
    for y in range(0, CH, 50):
        d.line([(0, y), (CW, y)], fill=(148, 163, 184, 9))
    L, R = 80, 760
    # étiquette
    f = font(32, "Bold")
    lab = spec["kicker"].upper()
    w = d.textlength(lab, font=f)
    tone = spec.get("tone")
    pill = RED_C if tone == "down" else BRAND
    d.rounded_rectangle((L, 72, L + w + 44, 126), radius=10, fill=pill + (255,))
    d.text((L + 22, 99), lab, font=f, fill=NAVY_DEEP, anchor="lm")
    y = 172
    g = spec.get("game")
    if g:
        has = _paste_icon(im, g.get("icon"), 150, (L, y))
        d = ImageDraw.Draw(im, "RGBA")
        tx = L + (180 if has else 0)
        lines = wrap(d, _clean(g["name"]), font(48, "ExtraBold"), R - tx, 2)
        ty = y + 75 - (len(lines) * 56) / 2
        for ln in lines:
            d.text((tx, ty), ln, font=font(48, "ExtraBold"), fill=WHITE)
            ty += 56
        y += 190
    else:
        y += 20
    big = spec.get("big")
    if big:
        col = GREEN_C if tone == "up" else (RED_C if tone == "down" else WHITE)
        fb = _fit(d, big, 190 if g else 230, R - L, min_size=80)
        d.text((L - 6, y), big, font=fb, fill=col)
        y += fb.size + 30
    if spec.get("sub"):
        for ln in wrap(d, spec["sub"], font(36, "Medium"), R - L, 3):
            d.text((L, y), ln, font=font(36, "Medium"), fill=(148, 163, 184))
            y += 46
    vis = spec.get("visual") or {"kind": "logo"}
    out = VISUALS[vis["kind"]](im, d, vis, (840, 120, CW - 80, CH - 110))
    d = out or ImageDraw.Draw(im, "RGBA")
    # pied : marque et date
    d.line([(L, CH - 92), (CW - 80, CH - 92)], fill=(148, 163, 184, 40), width=2)
    _logo(d, L, CH - 70, 40)
    d.text((L + 52, CH - 50), "PlayLedgers", font=font(30, "ExtraBold"), fill=WHITE + (230,), anchor="lm")
    if spec.get("date"):
        d.text((CW - 80, CH - 50), spec["date"], font=font(28, "Medium"), fill=(148, 163, 184), anchor="rm")
    path.parent.mkdir(parents=True, exist_ok=True)
    im.convert("RGB").save(path, "JPEG", quality=85, optimize=True, progressive=True)


def game_card(path, name, icon_url, players, rank, values, var=None):
    im, d = base()
    ic = get_icon(icon_url, 150)
    tx = 60
    if ic:
        im.paste(ic, (60, 130), ic)
        tx = 240
    for i, line in enumerate(wrap(d, name, font(54, "ExtraBold"), W - tx - 60, 2)):
        d.text((tx, 135 + i * 62), line, font=font(54, "ExtraBold"), fill=INK)
    d.text((60, 330), f"{players:,}".replace(",", " "), font=font(96, "ExtraBold"), fill=INK)
    d.text((60, 440), "joueurs en ligne" + (f"  ·  {rank}e au classement PlayLedgers" if rank and rank > 1 else ("  ·  n° 1 au classement PlayLedgers" if rank == 1 else "")),
           font=font(28, "Medium"), fill=MUTED)
    color = BLUE if var is None else (GREEN if var >= 0 else RED)
    spark(d, values[-48:], (640, 330, W - 60, 470), color)
    d.text((60, H - 70), "Courbe et chiffres mis à jour toutes les heures", font=font(22, "Medium"), fill=MUTED)
    im.save(path, "PNG", optimize=True)


def site_card(path, tagline):
    im, d = base()
    y = 200
    for line in wrap(d, tagline, font(76, "ExtraBold"), W - 120, 3):
        d.text((60, y), line, font=font(76, "ExtraBold"), fill=INK)
        y += 86
    d.text((60, H - 80), "Classements, tendances et analyses de Roblox, chaque chiffre relié à sa source", font=font(26, "Medium"), fill=MUTED)
    im.save(path, "PNG", optimize=True)


def badge_svg(rank, players, name):
    rk = "n° 1" if rank == 1 else (f"{rank}e" if rank else "suivi")
    left, right = "PlayLedgers", f"{rk} du classement · {players:,} joueurs".replace(",", " ")
    lw, rw = 29 + int(len(left) * 7.4) + 10, 14 + int(len(right) * 7.1)
    w = lw + rw
    esc = lambda s: s.replace("&", "&amp;").replace("<", "&lt;").replace('"', "&quot;")
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="28" role="img" aria-label="{esc(name)} : {esc(right)}, selon PlayLedgers">'
            f'<title>{esc(name)} : {esc(right)}, selon PlayLedgers</title>'
            f'<rect width="{w}" height="28" rx="6" fill="#151d2a"/><rect width="{lw}" height="28" rx="6" fill="#1e293b"/>'
            f'<rect x="{lw - 6}" width="6" height="28" fill="#1e293b"/>'
            f'<g fill="#3b82f6"><rect x="10" y="15" width="3" height="6" rx="1"/><rect x="15" y="8" width="3" height="13" rx="1"/><rect x="20" y="11" width="3" height="10" rx="1"/></g>'
            f'<g font-family="system-ui,-apple-system,Segoe UI,sans-serif" font-size="12" font-weight="700">'
            f'<text x="29" y="18.5" fill="#f8fafc">{esc(left)}</text><text x="{lw + 8}" y="18.5" fill="#cbd5e1">{esc(right)}</text></g></svg>')


def waiting_pdf(path, name, date_txt):
    """PDF d'une page (A4) affiché tant que la première édition du rapport n'est pas sortie."""
    w, h = 1240, 1754
    im = Image.new("RGB", (w, h), BG)
    d = ImageDraw.Draw(im)
    for x in range(0, w, 60):
        d.line([(x, 0), (x, h)], fill="#0f1520")
    for y in range(0, h, 60):
        d.line([(0, y), (w, y)], fill="#0f1520")
    for i, hh in enumerate((20, 44, 32)):
        d.rounded_rectangle((110 + i * 17, 170 - hh, 122 + i * 17, 170), radius=3, fill=BLUE)
    d.text((180, 122), name, font=font(44, "ExtraBold"), fill=INK)
    d.text((110, 560), "RAPPORT MENSUEL", font=font(30, "Bold"), fill="#60a5fa")
    d.text((110, 610), "État de Roblox", font=font(110, "ExtraBold"), fill=INK)
    y = 790
    for line in wrap(d, f"La première édition sort le {date_txt}.", font(46, "Bold"), w - 220, 3):
        d.text((110, y), line, font=font(46, "Bold"), fill=INK)
        y += 62
    y += 30
    for line in wrap(d, "Merci de votre inscription : vous la recevrez par e-mail dès sa sortie, puis chaque nouvelle édition. "
                        "Ce lien affichera toujours la dernière édition.", font(34, "Medium"), w - 220, 6):
        d.text((110, y), line, font=font(34, "Medium"), fill=MUTED)
        y += 48
    d.text((110, h - 150), "Chaque chiffre relié à sa source · données publiques de Roblox", font=font(28, "Medium"), fill="#64748b")
    im.save(path, "PDF", resolution=150)
