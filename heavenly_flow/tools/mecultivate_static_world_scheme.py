"""Render the composition guide for the permanent MeCultivate world map.

This is deliberately a diagram, not player-facing art.  It gives ImageGen and
the gameplay data one shared geography: terrain masses, waterways, authored
roads and clear sockets where separate settlement/sect icons may later sit.
"""

from __future__ import annotations

from pathlib import Path

from PIL import Image, ImageDraw, ImageFont


WIDTH = 1600
HEIGHT = 900
OUTPUT = (
    Path(__file__).resolve().parents[2]
    / "docs"
    / "design"
    / "map_concepts"
    / "static-world-layout-guide-v1.png"
)


def point(x: float, y: float) -> tuple[int, int]:
    return round(x * WIDTH), round(y * HEIGHT)


def polygon(*coords: tuple[float, float]) -> list[tuple[int, int]]:
    return [point(x, y) for x, y in coords]


def line(draw: ImageDraw.ImageDraw, coords: tuple[tuple[float, float], ...],
         *, fill: str, width: int) -> None:
    draw.line([point(x, y) for x, y in coords], fill=fill, width=width,
              joint="curve")


def font(size: int) -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
    for candidate in (
        "C:/Windows/Fonts/segoeui.ttf",
        "C:/Windows/Fonts/arial.ttf",
    ):
        try:
            return ImageFont.truetype(candidate, size)
        except OSError:
            pass
    return ImageFont.load_default()


def main() -> None:
    image = Image.new("RGB", (WIDTH, HEIGHT), "#eee6d2")
    draw = ImageDraw.Draw(image, "RGBA")

    # Broad readable terrain masses.  Shapes overlap intentionally so the art
    # pass can turn their seams into foothills and transitional vegetation.
    draw.polygon(polygon(
        (0.02, 0.03), (0.52, 0.03), (0.58, 0.18), (0.46, 0.34),
        (0.25, 0.38), (0.04, 0.27),
    ), fill="#6f756fdd", outline="#3e4b4ee8", width=5)
    draw.polygon(polygon(
        (0.58, 0.04), (0.98, 0.05), (0.98, 0.34), (0.85, 0.43),
        (0.68, 0.36), (0.54, 0.20),
    ), fill="#879397d0", outline="#4f5d62e8", width=5)
    draw.polygon(polygon(
        (0.22, 0.27), (0.69, 0.24), (0.83, 0.52), (0.69, 0.76),
        (0.35, 0.79), (0.14, 0.58),
    ), fill="#b7bd91cc", outline="#7c815ee0", width=4)
    draw.polygon(polygon(
        (0.02, 0.43), (0.23, 0.40), (0.39, 0.70), (0.30, 0.97),
        (0.02, 0.97),
    ), fill="#8ca183c9", outline="#60745edd", width=4)
    draw.polygon(polygon(
        (0.27, 0.72), (0.69, 0.66), (0.83, 0.98), (0.25, 0.98),
    ), fill="#657d68c9", outline="#425b49dd", width=4)
    draw.polygon(polygon(
        (0.72, 0.39), (0.98, 0.32), (0.98, 0.98), (0.76, 0.98),
        (0.65, 0.75),
    ), fill="#94a59fc2", outline="#5b7272dd", width=4)

    # Major river basin: cool water is part of the base illustration, not a
    # runtime highway.  Tributaries converge in the central valley.
    main_river = (
        (0.55, -0.02), (0.52, 0.12), (0.56, 0.25), (0.52, 0.38),
        (0.56, 0.51), (0.50, 0.64), (0.43, 0.77), (0.31, 1.02),
    )
    east_river = ((1.01, 0.27), (0.85, 0.32), (0.72, 0.38), (0.56, 0.51))
    west_river = ((-0.01, 0.50), (0.17, 0.48), (0.34, 0.54), (0.50, 0.64))
    for coords, broad, narrow in (
        (main_river, 28, 16), (east_river, 17, 9), (west_river, 16, 8)
    ):
        line(draw, coords, fill="#497982d8", width=broad)
        line(draw, coords, fill="#a5d0c7f0", width=narrow)

    # A restrained ochre road network.  The art pass should render these as
    # fine earth paths with bridges and passes, never bright UI centerlines.
    roads = (
        ((0.13, 0.76), (0.29, 0.66), (0.50, 0.64), (0.68, 0.62), (0.84, 0.70)),
        ((0.29, 0.66), (0.28, 0.49), (0.34, 0.32), (0.45, 0.20)),
        ((0.28, 0.49), (0.43, 0.43), (0.52, 0.38), (0.69, 0.33), (0.84, 0.28)),
        ((0.69, 0.33), (0.78, 0.48), (0.84, 0.70)),
        ((0.50, 0.64), (0.56, 0.78), (0.69, 0.87)),
    )
    for coords in roads:
        line(draw, coords, fill="#876c3ecf", width=8)
        line(draw, coords, fill="#d5bc7bdc", width=3)

    # Icon sockets are guides only.  The final generated base must leave
    # believable clearings here but must not paint these symbols or buildings.
    sockets = (
        (0.13, 0.76, "T"), (0.29, 0.66, "T"), (0.28, 0.49, "T"),
        (0.34, 0.32, "S"), (0.45, 0.20, "S"), (0.52, 0.38, "C"),
        (0.69, 0.33, "C"), (0.84, 0.28, "S"), (0.78, 0.48, "T"),
        (0.84, 0.70, "T"), (0.69, 0.87, "T"),
    )
    title_font = font(25)
    socket_font = font(19)
    for x, y, kind in sockets:
        px, py = point(x, y)
        radius = 16 if kind == "C" else 12
        color = "#d8b65cf4" if kind == "C" else "#72b9aaf4" if kind == "S" else "#eee1b9f4"
        draw.ellipse((px - radius, py - radius, px + radius, py + radius),
                     fill="#17272ddd", outline=color, width=4)
        box = draw.textbbox((0, 0), kind, font=socket_font)
        draw.text((px - (box[2] - box[0]) / 2, py - (box[3] - box[1]) / 2 - 2),
                  kind, font=socket_font, fill="#f9f3df")

    draw.rounded_rectangle((22, 20, 700, 96), radius=18,
                           fill="#f9f2dfdd", outline="#786d55cc", width=2)
    draw.text((45, 32), "STATIC WORLD · COMPOSITION GUIDE",
              font=title_font, fill="#263b3d")
    draw.text((45, 65), "C city socket · T town/origin · S sect · symbols are NOT final art",
              font=font(17), fill="#5e665d")

    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    image.save(OUTPUT, optimize=True)
    print(OUTPUT)


if __name__ == "__main__":
    main()
