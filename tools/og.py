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


def article_cover(path, key, icons=()):
    """Couverture 16:9 sans texte autre que la marque (la même image sert aux 4 langues) : fond bleu nuit, barres vertes
    de la marque et icônes des jeux cités. Même article, même image ; aucune donnée tapée à la main."""
    global _BG
    if _BG is None:
        _BG = _gradient()
    im = _BG.copy()
    d = ImageDraw.Draw(im, "RGBA")
    for x in range(0, CW, 50):
        d.line([(x, 0), (x, CH)], fill=(148, 163, 184, 10))
    for y in range(0, CH, 50):
        d.line([(0, y), (CW, y)], fill=(148, 163, 184, 10))
    # barres de la marque, en relief discret, hauteur propre à chaque article
    r = _seed(key)
    n, bw, gap, base_y = 9, 92, 34, CH - 90
    x = CW - 80 - n * bw - (n - 1) * gap
    for i in range(n):
        h = int(150 + (i / (n - 1)) * 470 + ((r >> (i * 3)) % 7 - 3) * 22)
        a = 40 + int(i / (n - 1) * 70)
        d.rounded_rectangle((x, base_y - h, x + bw, base_y), radius=14, fill=BRAND + (a,))
        x += bw + gap
    d.line([(80, base_y + 1), (CW - 80, base_y + 1)], fill=BRAND + (120,), width=3)
    # icônes des jeux cités : la première en grand, les suivantes en éventail
    ics = [u for u in icons if u][:4]
    sizes = [320, 230, 200, 170]
    spots = [(160, 230), (560, 380), (860, 250), (1140, 420)]
    placed = 0
    for url, size, (px_, py_) in zip(ics, sizes, spots):
        ic = get_icon(url, size)
        if not ic:
            continue
        _shadow(im, (px_, py_, px_ + size, py_ + size), size // 5)
        d = ImageDraw.Draw(im, "RGBA")
        d.rounded_rectangle((px_ - 6, py_ - 6, px_ + size + 6, py_ + size + 6), radius=size // 5 + 6, fill=(248, 250, 252, 40))
        im.paste(ic, (px_, py_), ic)
        placed += 1
    d = ImageDraw.Draw(im, "RGBA")
    if not placed:
        # pas d'icône : grand logo au centre gauche
        x0, y0, s = 170, 220, 400
        d.rounded_rectangle((x0, y0, x0 + s, y0 + s), radius=80, fill=NAVY + (255,))
        k = s / 32
        for bx, by, bh in ((7, 16, 10), (13.5, 6, 20), (20, 11, 15)):
            d.rounded_rectangle((x0 + bx * k, y0 + by * k, x0 + (bx + 5) * k, y0 + (by + bh) * k), radius=14, fill=BRAND + (255,))
    # marque, en bas à gauche
    x0, y0, s = 80, CH - 66, 40
    d.rounded_rectangle((x0, y0, x0 + s, y0 + s), radius=9, fill=NAVY + (255,))
    k = s / 32
    for bx, by, bh in ((7, 16, 10), (13.5, 6, 20), (20, 11, 15)):
        d.rounded_rectangle((x0 + bx * k, y0 + by * k, x0 + (bx + 5) * k, y0 + (by + bh) * k), radius=2, fill=BRAND + (255,))
    d.text((132, y0 + 3), "PlayLedgers", font=font(30, "ExtraBold"), fill=(248, 250, 252, 230))
    im.convert("RGB").save(path, "JPEG", quality=84, optimize=True, progressive=True)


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
