\
from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Optional

from PIL import Image


@dataclass(frozen=True)
class Rect:
    x: int
    y: int
    width: int
    height: int

    def as_dict(self) -> dict[str, int]:
        return {
            "x": self.x,
            "y": self.y,
            "width": self.width,
            "height": self.height,
        }


def detect_transparent_area(
    image_path: str | Path,
    alpha_threshold: int = 16,
) -> Optional[Rect]:
    """Return the bounding box of transparent pixels in a PNG.

    V0.1 intentionally uses a robust bounding box rather than trying to infer
    arbitrary-shaped masks. The user can manually reposition/scale afterward.
    """
    path = Path(image_path)
    with Image.open(path) as image:
        rgba = image.convert("RGBA")
        alpha = rgba.getchannel("A")
        transparent = alpha.point(
            lambda value: 255 if value <= alpha_threshold else 0
        )
        bbox = transparent.getbbox()

    if bbox is None:
        return None

    left, top, right, bottom = bbox
    if right <= left or bottom <= top:
        return None

    return Rect(
        x=int(left),
        y=int(top),
        width=int(right - left),
        height=int(bottom - top),
    )


def default_center_rect(canvas_width: int, canvas_height: int) -> Rect:
    width = round(canvas_width * 0.70)
    height = round(canvas_height * 0.55)
    return Rect(
        x=(canvas_width - width) // 2,
        y=(canvas_height - height) // 2,
        width=width,
        height=height,
    )
