"""Generate the PulseIQ logo (SVG + PNG).  Original artwork - a rounded tile
with a violet->cyan gradient and an ECG 'pulse' line that ends in a rising dot
(payments pulse + growth)."""
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFont

OUT = Path(__file__).resolve().parent.parent / "assets"
OUT.mkdir(exist_ok=True)
PTS = [(92, 300), (170, 300), (214, 200), (270, 372), (322, 232), (356, 300), (420, 300)]
DOT = (420, 300 - 0)

SVG_ICON = f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 512 512" width="512" height="512">
  <defs>
    <linearGradient id="g" x1="0" y1="0" x2="1" y2="1">
      <stop offset="0" stop-color="#7B5CFF"/><stop offset="1" stop-color="#22D3EE"/>
    </linearGradient>
  </defs>
  <rect x="24" y="24" width="464" height="464" rx="112" fill="url(#g)"/>
  <polyline points="{' '.join(f'{x},{y}' for x, y in PTS)}" fill="none" stroke="#fff"
            stroke-width="30" stroke-linecap="round" stroke-linejoin="round"/>
  <circle cx="420" cy="300" r="26" fill="#0B0F1E"/><circle cx="420" cy="300" r="14" fill="#2DD4A8"/>
</svg>'''
(OUT / "logo_icon.svg").write_text(SVG_ICON)
(OUT / "logo_full.svg").write_text(f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1100 512" width="1100" height="512">
  <g>{SVG_ICON.split('</defs>')[1].replace('</svg>','')}</g>
  <defs><linearGradient id="g" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#7B5CFF"/><stop offset="1" stop-color="#22D3EE"/></linearGradient></defs>
  <text x="540" y="318" font-family="Segoe UI, Arial, sans-serif" font-size="190" font-weight="800" fill="#E8ECFF">Pulse<tspan fill="#22D3EE">IQ</tspan></text>
  <text x="546" y="388" font-family="Segoe UI, Arial, sans-serif" font-size="46" fill="#9AA4D6">Digital Payments Intelligence</text>
</svg>''')

S = 4  # supersampling


def icon(size=512, bg=None):
    n = size * S
    sc = n / 512
    a = np.linspace(0, 1, n)
    t = (a[None, :] + a[:, None]) / 2                      # diagonal 0..1
    c0, c1 = np.array([0x7B, 0x5C, 0xFF]), np.array([0x22, 0xD3, 0xEE])
    arr = (c0[None, None, :] * (1 - t[..., None]) + c1[None, None, :] * t[..., None]).astype(np.uint8)
    img = Image.fromarray(arr, "RGB").convert("RGBA")
    mask = Image.new("L", (n, n), 0)
    ImageDraw.Draw(mask).rounded_rectangle([24 * sc, 24 * sc, 488 * sc, 488 * sc], radius=112 * sc, fill=255)
    img.putalpha(mask)
    d = ImageDraw.Draw(img)
    w = int(30 * sc)
    pts = [(x * sc, y * sc) for x, y in PTS]
    d.line(pts, fill="white", width=w, joint="curve")
    for x, y in pts:
        d.ellipse([x - w / 2, y - w / 2, x + w / 2, y + w / 2], fill="white")
    x, y = DOT[0] * sc, DOT[1] * sc
    d.ellipse([x - 26 * sc, y - 26 * sc, x + 26 * sc, y + 26 * sc], fill="#0B0F1E")
    d.ellipse([x - 14 * sc, y - 14 * sc, x + 14 * sc, y + 14 * sc], fill="#2DD4A8")
    img = img.resize((size, size), Image.LANCZOS)
    if bg:
        base = Image.new("RGBA", (size, size), bg); base.alpha_composite(img); return base
    return img


def font(sz, bold=True):
    for p in ["/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf" if bold else "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"]:
        try:
            return ImageFont.truetype(p, sz)
        except OSError:
            pass
    return ImageFont.load_default()


icon(512).save(OUT / "logo_icon.png")
icon(64).save(OUT / "favicon.png")
for name, bg, c1 in (("logo_full_dark.png", (11, 15, 30, 255), "#E8ECFF"), ("logo_full_light.png", (255, 255, 255, 255), "#0B0F1E")):
    W, H = 1400, 420
    canvas = Image.new("RGBA", (W, H), bg)
    canvas.alpha_composite(icon(340), (30, 40))
    d = ImageDraw.Draw(canvas)
    f1, f2 = font(190), font(48, False)
    d.text((420, 70), "Pulse", font=f1, fill=c1)
    wpx = d.textlength("Pulse", font=f1)
    d.text((420 + wpx, 70), "IQ", font=f1, fill="#22D3EE")
    d.text((428, 300), "Digital Payments Intelligence", font=f2, fill="#9AA4D6")
    canvas.save(OUT / name)
print("logo assets:", sorted(p.name for p in OUT.iterdir()))
