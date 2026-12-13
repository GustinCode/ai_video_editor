#!/usr/bin/env python3
"""Gera imagens locais determinísticas em `examples/references/` para testes de referência e comerciais."""

from __future__ import annotations

from pathlib import Path

from PIL import Image, ImageDraw

REF_DIR = Path(__file__).resolve().parent / "references"


def _draw_grid(draw: ImageDraw.ImageDraw, w: int, h: int, step: int, color: tuple[int, int, int]) -> None:
    for x in range(0, w, step):
        draw.line([(x, 0), (x, h)], fill=color, width=1)
    for y in range(0, h, step):
        draw.line([(0, y), (w, y)], fill=color, width=1)


def create_reference_images() -> None:
    REF_DIR.mkdir(parents=True, exist_ok=True)

    # 1. Estação de computador / diagnóstico (include)
    img1 = Image.new("RGB", (1280, 800), (10, 15, 24))
    d1 = ImageDraw.Draw(img1)
    _draw_grid(d1, 1280, 800, 40, (20, 30, 48))
    d1.rounded_rectangle((180, 130, 1100, 620), radius=24, fill=(18, 28, 45), outline=(18, 130, 255), width=5)
    d1.rounded_rectangle((220, 175, 760, 560), radius=14, fill=(12, 20, 34), outline=(0, 212, 255), width=3)
    for idx, bar_h in enumerate([120, 210, 165, 260, 190, 295]):
        bx = 265 + idx * 75
        d1.rounded_rectangle((bx, 520 - bar_h, bx + 46, 520), radius=8, fill=(18, 130, 255))
    d1.rounded_rectangle((800, 175, 1060, 350), radius=14, fill=(14, 24, 40), outline=(0, 212, 255), width=3)
    d1.rounded_rectangle((800, 385, 1060, 560), radius=14, fill=(14, 24, 40), outline=(18, 130, 255), width=3)
    d1.rectangle((540, 620, 740, 680), fill=(30, 42, 62))
    d1.rounded_rectangle((420, 680, 860, 706), radius=10, fill=(42, 58, 84))
    img1.save(REF_DIR / "pc_diagnostic_workstation.png")

    # 2. Componentes internos e refrigeração térmica (include)
    img2 = Image.new("RGB", (1280, 800), (8, 12, 20))
    d2 = ImageDraw.Draw(img2)
    _draw_grid(d2, 1280, 800, 32, (18, 26, 40))
    d2.rounded_rectangle((160, 100, 1120, 700), radius=28, fill=(16, 24, 38), outline=(0, 212, 255), width=4)
    # Cooler / dissipador circular
    d2.ellipse((250, 210, 630, 590), fill=(11, 17, 28), outline=(18, 130, 255), width=6)
    d2.ellipse((340, 300, 540, 500), fill=(18, 130, 255), outline=(0, 212, 255), width=4)
    # Slots de memória e VRM
    for i in range(4):
        sx = 720 + i * 72
        d2.rounded_rectangle((sx, 180, sx + 42, 620), radius=8, fill=(22, 36, 58), outline=(0, 212, 255), width=3)
    img2.save(REF_DIR / "pc_thermal_components.png")

    # 3. Bancada técnica organizada (include)
    img3 = Image.new("RGB", (1280, 800), (11, 16, 26))
    d3 = ImageDraw.Draw(img3)
    _draw_grid(d3, 1280, 800, 48, (22, 32, 50))
    d3.rectangle((0, 540, 1280, 800), fill=(20, 28, 42))
    d3.rounded_rectangle((140, 220, 580, 540), radius=18, fill=(15, 24, 38), outline=(18, 130, 255), width=4)
    d3.rounded_rectangle((660, 160, 1130, 540), radius=18, fill=(15, 24, 38), outline=(0, 212, 255), width=4)
    d3.ellipse((835, 275, 955, 395), fill=(0, 212, 255))
    img3.save(REF_DIR / "tech_service_bench.png")

    # 4. Logotipo RGBA transparente da assistência técnica (include, role=logo)
    logo = Image.new("RGBA", (420, 120), (0, 0, 0, 0))
    dl = ImageDraw.Draw(logo)
    dl.rounded_rectangle((6, 12, 102, 108), radius=22, fill=(18, 130, 255, 255), outline=(0, 212, 255, 255), width=4)
    dl.ellipse((34, 40, 74, 80), fill=(11, 15, 20, 255))
    dl.rounded_rectangle((124, 30, 406, 90), radius=14, fill=(20, 28, 44, 235), outline=(0, 212, 255, 220), width=3)
    dl.rectangle((148, 52, 380, 68), fill=(245, 248, 255, 255))
    logo.save(REF_DIR / "techcare_logo.png")

    # 5. Moodboard somente de inspiração visual (usage=inspiration — NÃO deve aparecer como mídia no vídeo)
    insp = Image.new("RGB", (800, 800), (8, 11, 20))
    di = ImageDraw.Draw(insp)
    di.ellipse((120, 120, 680, 680), fill=(18, 97, 255), outline=(0, 212, 255), width=12)
    insp.save(REF_DIR / "inspiration_blue_tech_mood.png")


if __name__ == "__main__":
    create_reference_images()
    print(f"Imagens de referência geradas em: {REF_DIR}")
