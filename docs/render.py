#!/usr/bin/env python3
"""Renderiza el logo de CommandFlow (logo.svg) a PNG/ICO.

Misima geometría que logo.svg (viewBox 512x512), dibujada con
supersampling x4 y remuestreo LANCZOS para bordes limpios.
"""
from pathlib import Path

from PIL import Image, ImageDraw

OUT = Path(__file__).resolve().parent.parent / "frontend" / "public"  # docs/ -> frontend/public/

ORANGE = (255, 128, 0, 255)
BLUE = (16, 64, 249, 255)
DARK = (26, 26, 26, 255)
LIGHT = (230, 230, 230, 255)

ROOF = [(72, 212), (256, 104), (440, 212)]
WALLS = [(124, 212), (124, 404), (388, 404), (388, 212)]
GT = [(172, 232), (224, 260), (172, 288)]
UNDER = [(240, 308), (300, 308)]


def draw_logo(size, scale=1.0, bg=None):
    """size: px del lienzo final. scale: fracción del lienzo que ocupa el viewBox.
    bg: color de fondo RGBA o None (transparente)."""
    ss = 4  # supersampling
    big = size * ss
    img = Image.new("RGBA", (big, big), bg if bg else (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    k = (big / 512) * scale          # factor viewBox -> lienzo grande
    off = (big - 512 * k) / 2        # centrado

    def pts(seq):
        return [(off + x * k, off + y * k) for x, y in seq]

    def polyline(seq, color, width):
        p = pts(seq)
        d.line(p, fill=color, width=int(round(width * k)), joint="curve")
        r = width * k / 2
        for x, y in (p[0], p[-1]):   # tapas redondas en los extremos
            d.ellipse([x - r, y - r, x + r, y + r], fill=color)

    polyline(ROOF, ORANGE, 24)
    polyline(WALLS, ORANGE, 24)
    polyline(GT, BLUE, 18)
    polyline(UNDER, BLUE, 18)
    return img.resize((size, size), Image.LANCZOS)


def main():
    # Iconos PWA (fondo transparente, el viewBox ya trae su propio margen)
    draw_logo(512).save(f"{OUT}/icon-512.png")
    draw_logo(192).save(f"{OUT}/icon-192.png")
    # Maskable: fondo sólido oscuro, logo al 80% (zona segura de recorte)
    draw_logo(512, scale=0.80, bg=DARK).save(f"{OUT}/icon-maskable-512.png")
    # Apple touch: fondo sólido oscuro, logo al 82%
    draw_logo(180, scale=0.82, bg=DARK).save(f"{OUT}/apple-touch-icon.png")
    # Favicon ICO multi-tamaño, fondo transparente
    img48 = draw_logo(48)
    img48.save(f"{OUT}/favicon.ico", format="ICO", sizes=[(16, 16), (32, 32), (48, 48)])
    # Vistas previas para revisión visual
    draw_logo(512, bg=DARK).save(f"{OUT}/preview-dark.png")
    draw_logo(512, bg=LIGHT).save(f"{OUT}/preview-light.png")
    print("OK: icon-512, icon-192, icon-maskable-512, apple-touch-icon, favicon.ico, previews")


if __name__ == "__main__":
    main()
