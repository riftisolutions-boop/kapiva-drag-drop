"""Builds optimized game assets into ../assets from the source artwork.

Run from anywhere:  python tools/build_assets.py
Originals are never modified.
"""
import json
import os
import shutil
from PIL import Image, ImageChops

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "assets")
ING_OUT = os.path.join(OUT, "ingredients")
PROD_OUT = os.path.join(OUT, "products")
SCR_OUT = os.path.join(OUT, "screens")
for d in (ING_OUT, PROD_OUT, SCR_OUT):
    os.makedirs(d, exist_ok=True)

ING_SIZE = 360

# id -> source (folder file) or ("crop", slide, box)
INGREDIENTS = {
    "shilajit": "Kapiva Shilajit Gold Resin/Shilajit.png",
    "swarna-bhasma": "Kapiva Shilajit Gold Resin/Swarna Bhasma.png",
    "ashwagandha": "Kapiva Shilajit Gold Resin/Ashwagandha.png",
    "black-musli": "Kapiva Shilajit Gold Resin/Black Musli.png",
    "gokshura": "Kapiva Shilajit Gold Resin/Gokshura.png",
    "arjuna": "Kapiva Cholest Fit Juice/Arjun Chhal.png",
    "garlic": "Kapiva Cholest Fit Juice/Garlic.png",
    "garcinia": "Kapiva Cholest Fit Juice/Garcinia.png",
    "ginger": "Kapiva Cholest Fit Juice/Ginger.png",
    "acv": "Kapiva Cholest Fit Juice/Apple Cider Vinegar.png",
    "lemon": "Kapiva Cholest Fit Juice/Lemon.png",
    "aloe-vera": "Kapiva BP Xpert Juice/Aloe Vera Pulp.png",
    "jatamansi": "Kapiva BP Xpert Juice/Jatamansi.png",
    "brahmi": "Kapiva BP Xpert Juice/Brahmi.png",
    "guggul": "Kapiva BP Xpert Juice/Shuddh Guggul.png",
    "shallaki": "Kapiva Arthosure Juice/Shallaki.png",
    "nirgundi": "Kapiva Arthosure Juice/Nirgundi.png",
    "rasna": "Kapiva Arthosure Juice/Rasna.png",
    "punarnava": "Kapiva Arthosure Juice/Punarvana.png",
    "daru-haldi": "Kapiva Arthosure Juice/Daru Haldi.png",
    "amla": "Kapiva Dia Free Juice/Amla.png",
    "karela": "Kapiva Dia Free Juice/Karela.png",
    "jamun": "Kapiva Dia Free Juice/Jamun.png",
    "giloy": "Kapiva Dia Free Juice/Giloy.png",
    "tulsi": "Kapiva Dia Free Juice/Tulsi.png",
    "neem": "Kapiva Dia Free Juice/Neem.png",
    "belpatra": "Kapiva Dia Free Juice/Belpatra.png",
    "methi": "Kapiva Dia Free Juice/Methi.png",
    "vijaysar": "Kapiva Dia Free Juice/Vijaysar.png",
    "gudmar": "Kapiva Dia Free Juice/Gudmar.png",
    "kutki": "Kapiva Dia Free Juice/Kutki.png",
    # Liver Care folder is empty: crop these from its result slide.
    "bhui-amla": ("crop", "Kapiva Liver Care Juice.png", (1080, 357, 1290, 432)),
    "kalmegh": ("crop", "Kapiva Liver Care Juice.png", (1075, 452, 1290, 530)),
    "turmeric": ("crop", "Kapiva Liver Care Juice.png", (1080, 553, 1290, 632)),
}

# Product art cropped from the product chooser (2.png, 1672x941)
PRODUCTS = {
    "shilajit": (80, 355, 315, 560),
    "cholest": (615, 328, 835, 572),
    "liver": (1155, 322, 1375, 576),
    "bp": (100, 600, 305, 852),
    "artho": (640, 600, 835, 852),
    "dia": (1170, 600, 1360, 852),
}

SCREENS = {
    "home": "1.png",
    "choose": "2.png",
    "result-shilajit": "Kapiva Shilajit Gold Resin.png",
    "result-cholest": "Kapiva Cholest Fit Juice.png",
    "result-liver": "Kapiva Liver Care Juice.png",
    "result-bp": "Kapiva BP Xpert Juice.png",
    "result-artho": "Kapiva Arthosure Juice.png",
    "result-dia": "Kapiva Dia Free Juice.png",
}

# Search windows (x0, x1, y0, y1) for the green score pill on each result slide
PILL_SEARCH = {
    "result-shilajit": (650, 1030, 400, 590),
    "result-cholest": (495, 865, 305, 505),
    "result-liver": (598, 930, 330, 520),
    "result-bp": (550, 925, 280, 460),
    "result-artho": (530, 910, 300, 480),
    "result-dia": (485, 828, 320, 505),
}


def to_white_rgb(im):
    if im.mode in ("RGBA", "LA", "P"):
        im = im.convert("RGBA")
        bg = Image.new("RGBA", im.size, (255, 255, 255, 255))
        bg.alpha_composite(im)
        return bg.convert("RGB")
    return im.convert("RGB")


def whiten_background(im, tol=26):
    """Turn the slide's cream background into white (for cropped art)."""
    im = im.convert("RGB")
    ref = im.getpixel((2, 2))
    px = im.load()
    w, h = im.size
    for y in range(h):
        for x in range(w):
            r, g, b = px[x, y]
            d = abs(r - ref[0]) + abs(g - ref[1]) + abs(b - ref[2])
            if d < tol:
                px[x, y] = (255, 255, 255)
            elif d < tol * 2:
                t = (d - tol) / tol
                px[x, y] = tuple(int(255 + (c - 255) * t) for c in (r, g, b))
    return im


def trim_square(im, size, pad_ratio=0.06):
    bg = Image.new("RGB", im.size, (255, 255, 255))
    diff = ImageChops.difference(im, bg).convert("L").point(lambda v: 255 if v > 18 else 0)
    box = diff.getbbox() or (0, 0, *im.size)
    im = im.crop(box)
    w, h = im.size
    side = int(max(w, h) * (1 + pad_ratio * 2))
    canvas = Image.new("RGB", (side, side), (255, 255, 255))
    canvas.paste(im, ((side - w) // 2, (side - h) // 2))
    return canvas.resize((size, size), Image.LANCZOS)


def build_ingredients():
    for iid, src in INGREDIENTS.items():
        if isinstance(src, tuple):
            _, slide, box = src
            im = Image.open(os.path.join(ROOT, slide)).convert("RGB").crop(box)
            im = whiten_background(im)
        else:
            im = to_white_rgb(Image.open(os.path.join(ROOT, src)))
        out = trim_square(im, ING_SIZE)
        out.save(os.path.join(ING_OUT, f"{iid}.webp"), "WEBP", quality=86)
        print("ingredient", iid)


def build_products():
    choose = Image.open(os.path.join(ROOT, "2.png")).convert("RGB")
    for pid, box in PRODUCTS.items():
        im = choose.crop(box)
        scale = 2
        im = im.resize((im.width * scale, im.height * scale), Image.LANCZOS)
        im.save(os.path.join(PROD_OUT, f"{pid}.webp"), "WEBP", quality=90)
        print("product", pid)


# The artwork says "45 seconds"; the game runs for GAME_SECONDS. Box = the "45" digits (x0, y0, x1, baseline).
GAME_SECONDS = 30
TIME_TEXT = {"home": (369, 333, 408, 359), "choose": (593, 240, 631, 265)}
FONT = "C:/Windows/Fonts/segoeuib.ttf"


def patch_seconds(im, box):
    """Paint over the baked-in '45' and write the current game length in the same green."""
    from PIL import ImageDraw, ImageFont
    x0, y0, x1, base = box
    px = im.load()
    ink = sorted((px[x, y] for x in range(x0, x1) for y in range(y0, base) if sum(px[x, y]) < 400),
                 key=sum)
    color = ink[len(ink) // 3] if ink else (80, 120, 20)
    for x in range(x0, x1 + 1):                      # fill each column with a blend of the pixels above/below
        top, bot = px[x, y0 - 3], px[x, base + 4]
        for y in range(y0 - 1, base + 3):
            t = (y - y0 + 1) / (base - y0 + 4)
            px[x, y] = tuple(int(top[i] + (bot[i] - top[i]) * t) for i in range(3))
    size = int((base - y0) / 0.80)                   # sized to match the original digit height
    d = ImageDraw.Draw(im)
    font = ImageFont.truetype(FONT, size)
    w = d.textlength(str(GAME_SECONDS), font=font)
    d.text(((x0 + x1) / 2 - w / 2, base), str(GAME_SECONDS), font=font, fill=color, anchor="ls")
    return im


def build_screens():
    meta = {}
    for sid, src in SCREENS.items():
        im = Image.open(os.path.join(ROOT, src)).convert("RGB")
        if sid in TIME_TEXT:
            im = patch_seconds(im, TIME_TEXT[sid])
        im.save(os.path.join(SCR_OUT, f"{sid}.webp"), "WEBP", quality=92)
        m = {"w": im.width, "h": im.height, "bg": "#%02x%02x%02x" % im.getpixel((6, im.height // 2))}
        if sid in PILL_SEARCH:
            m["pill"] = find_pill(im, PILL_SEARCH[sid])
        meta[sid] = m
        print("screen", sid, m)
    with open(os.path.join(OUT, "screens.json"), "w") as f:
        json.dump(meta, f, indent=2)


def is_pill_green(p):
    r, g, b = p
    return 70 <= g <= 160 and g - r > 12 and b < 45 and r < 130


def find_pill(im, win):
    x0, x1, y0, y1 = win
    px = im.load()
    rows = []
    for y in range(y0, y1):
        c = sum(1 for x in range(x0, x1) if is_pill_green(px[x, y]))
        rows.append(c)
    peak = max(rows)
    # pill rows are long contiguous runs; the caption text below is sparser
    peak_y = y0 + rows.index(peak)
    top = bot = peak_y
    while top > y0 and rows[top - 1 - y0] > peak * 0.25:
        top -= 1
    while bot < y1 - 1 and rows[bot + 1 - y0] > peak * 0.25:
        bot += 1
    cols = []
    for x in range(x0, x1):
        c = sum(1 for y in range(top, bot) if is_pill_green(px[x, y]))
        cols.append(c)
    cpk = max(cols)
    xs = [x0 + i for i, c in enumerate(cols) if c > cpk * 0.15]
    left, right = min(xs), max(xs)
    mid = px[(left + right) // 2 - 70, (top + bot) // 2]
    return {"x": left, "y": top, "w": right - left, "h": bot - top, "color": "#%02x%02x%02x" % mid}


if __name__ == "__main__":
    build_ingredients()
    build_products()
    build_screens()
    logo = Image.open(os.path.join(ROOT, "1.png")).convert("RGB").crop((1405, 26, 1618, 99))
    logo.resize((logo.width * 2, logo.height * 2), Image.LANCZOS).save(os.path.join(OUT, "logo.webp"), "WEBP", quality=92)
    print("done ->", OUT)
