"""Draw the page background for the Manufacturing report: a warm sand canvas, a petrol gradient header band with
fine diagonal texture and a copper rule, and copper or petrol accent bars beside each insight card."""
from PIL import Image, ImageDraw, ImageFilter

W, H, BAND = 1600, 1000, 78
SAND, SAND_LIGHT = (243, 239, 232), (249, 246, 241)
DEEP, MID = (10, 52, 64), (21, 92, 108)
COPPER = (192, 101, 42)


def hex_rgb(h):
    h = h.lstrip("#")
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


def draw_background(path, accents):
    s = 2  # draw at double size, then scale down for smooth edges
    img = Image.new("RGB", (W * s, H * s), SAND)
    # soft light falling from the top right of the canvas
    glow = Image.new("L", (W * s, H * s), 0)
    ImageDraw.Draw(glow).ellipse((W * s * 0.45, -H * s * 0.6, W * s * 1.5, H * s * 0.9), fill=150)
    glow = glow.filter(ImageFilter.GaussianBlur(160 * s))
    img = Image.composite(Image.new("RGB", img.size, SAND_LIGHT), img, glow)
    d = ImageDraw.Draw(img)
    # header band: left to right gradient
    for x in range(W * s):
        t = x / (W * s)
        c = tuple(int(DEEP[i] + (MID[i] - DEEP[i]) * t) for i in range(3))
        d.line([(x, 0), (x, BAND * s)], fill=c)
    # fine diagonal texture on the right of the band
    tex = Image.new("RGBA", img.size, (0, 0, 0, 0))
    td = ImageDraw.Draw(tex)
    for x in range(int(W * s * 0.55), W * s + BAND * s, 14 * s):
        td.line([(x, 0), (x - BAND * s, BAND * s)], fill=(255, 255, 255, 14), width=s)
    img.paste(tex, (0, 0), tex)
    d = ImageDraw.Draw(img)
    d.rectangle((0, BAND * s, W * s, (BAND + 3) * s), fill=COPPER)
    # accent bars beside insight cards
    for x, y, h, colour in accents:
        d.rounded_rectangle(((x - 9) * s, (y + 6) * s, (x - 4) * s, (y + h - 6) * s), radius=3 * s, fill=hex_rgb(colour))
    img.resize((W, H), Image.LANCZOS).save(path)
