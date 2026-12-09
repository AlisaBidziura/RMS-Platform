from pathlib import Path

from PIL import Image, ImageDraw


PROJECT_DIR = Path(__file__).resolve().parent.parent
MAPS_DIR = PROJECT_DIR / "static" / "maps"


def generate_map_images() -> None:
    MAPS_DIR.mkdir(parents=True, exist_ok=True)

    for floor in range(1, 4):
        image_path = MAPS_DIR / f"floor-{floor}.png"

        if image_path.exists():
            continue

        image = Image.new(
            "RGB",
            (1200, 800),
            "#f2f4f7",
        )

        draw = ImageDraw.Draw(image)

        draw.rectangle(
            (40, 40, 1160, 760),
            outline="#344054",
            width=8,
        )

        for x in range(100, 1100, 200):
            draw.line(
                (x, 80, x, 720),
                fill="#98a2b3",
                width=4,
            )

        for y in range(180, 700, 160):
            draw.line(
                (60, y, 1140, y),
                fill="#98a2b3",
                width=4,
            )

        draw.text(
            (60, 60),
            f"RMS FLOOR {floor}",
            fill="#101828",
        )

        draw.text(
            (80, 120),
            "Room 101",
            fill="#344054",
        )

        draw.text(
            (280, 280),
            "Room 102",
            fill="#344054",
        )

        draw.text(
            (680, 440),
            "Room 103",
            fill="#344054",
        )

        draw.text(
            (900, 620),
            "Storage",
            fill="#344054",
        )

        image.save(image_path, format="PNG")