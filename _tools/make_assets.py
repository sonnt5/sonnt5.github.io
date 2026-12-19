"""Build the link-preview image (og-image.jpg) and the favicons from the site's own images.

Usage: python -I make_assets.py   (run from _tools/; needs Pillow and the Segoe UI fonts on Windows)
"""
import os
from PIL import Image, ImageDraw, ImageFont, ImageOps

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FONTS = r'C:\Windows\Fonts'
BOLD = os.path.join(FONTS, 'segoeuib.ttf')
REG = os.path.join(FONTS, 'segoeui.ttf')


def p(name):
    return os.path.join(ROOT, name)


def og_image():
    W, H = 1200, 630
    img = ImageOps.fit(Image.open(p('banner.webp')).convert('RGB'), (W, H), Image.LANCZOS, centering=(0.5, 0.35))

    # Dark band along the bottom so the text reads on any part of the photo.
    shade = Image.new('L', (1, H))
    for y in range(H):
        t = max(0.0, (y - H * 0.30) / (H * 0.70))
        shade.putpixel((0, y), int(235 * t ** 1.1))
    img.paste(Image.new('RGB', (W, H), (10, 10, 10)), (0, 0), shade.resize((W, H)))

    d = ImageDraw.Draw(img)
    # Avatar with a white ring.
    A, ax, ay = 150, 56, H - 56 - 150
    mask = Image.new('L', (A * 4, A * 4), 0)
    ImageDraw.Draw(mask).ellipse((0, 0, A * 4 - 1, A * 4 - 1), fill=255)
    mask = mask.resize((A, A), Image.LANCZOS)
    d.ellipse((ax - 5, ay - 5, ax + A + 5, ay + A + 5), fill='white')
    img.paste(Image.open(p('avatar.jpg')).convert('RGB').resize((A, A), Image.LANCZOS), (ax, ay), mask)

    tx = ax + A + 34
    name, deg = 'Ngo Tung Son', ', PhD'
    f1, f2, f3 = ImageFont.truetype(BOLD, 64), ImageFont.truetype(REG, 64), ImageFont.truetype(REG, 27)
    ny = ay + 18
    d.text((tx, ny), name, font=f1, fill='white')
    d.text((tx + d.textlength(name, font=f1), ny), deg, font=f2, fill=(205, 205, 205))
    d.text((tx, ny + 86), 'Lecturer, Faculty of Information Assurance', font=f3, fill=(235, 235, 235))
    d.text((tx, ny + 120), 'FPT University, Hanoi Campus', font=f3, fill=(235, 235, 235))

    # University logo on a white plate, top right.
    logo = Image.open(p('fpt-logo.png')).convert('RGBA')
    lw = 230
    logo = logo.resize((lw, round(logo.height * lw / logo.width)), Image.LANCZOS)
    pad, m = 16, 40
    plate = (W - m - lw - 2 * pad, m, W - m, m + logo.height + 2 * pad)
    d.rounded_rectangle(plate, radius=10, fill='white')
    img.paste(logo, (plate[0] + pad, plate[1] + pad), logo)

    img.save(p('og-image.jpg'), quality=86, optimize=True, progressive=True)


def icon(size, text='NTS'):
    s = size * 4
    im = Image.new('RGBA', (s, s), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle((0, 0, s - 1, s - 1), radius=round(s * 0.2), fill=(17, 17, 17))
    fs = s
    while True:  # largest size whose text fits 72% of the width
        f = ImageFont.truetype(BOLD, fs)
        if d.textlength(text, font=f) <= s * 0.72:
            break
        fs -= 2
    d.text((s / 2, s / 2), text, font=f, fill='white', anchor='mm')
    return im.resize((size, size), Image.LANCZOS)


def favicons():
    icon(180).convert('RGB').save(p('apple-touch-icon.png'), optimize=True)
    icon(192).save(p('icon-192.png'), optimize=True)
    icon(32).save(p('favicon-32.png'), optimize=True)
    icon(48).save(p('favicon.ico'), sizes=[(16, 16), (32, 32), (48, 48)])


if __name__ == '__main__':
    og_image()
    favicons()
    print('og-image.jpg, favicon.ico, favicon-32.png, icon-192.png, apple-touch-icon.png')
