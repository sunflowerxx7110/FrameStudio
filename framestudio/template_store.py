\
from __future__ import annotations

import json
import re
import shutil
from dataclasses import dataclass
from pathlib import Path


@dataclass
class TemplateData:
    name: str
    canvas_width: int
    canvas_height: int
    frame_path: str
    video_x: float
    video_y: float
    video_width: float
    video_height: float
    scale: float
    fit_mode: str = "cover"

    def as_dict(self) -> dict:
        return {
            "version": 1,
            "name": self.name,
            "canvas": {
                "width": self.canvas_width,
                "height": self.canvas_height,
            },
            "frame": "frame.png",
            "video": {
                "x": round(self.video_x, 3),
                "y": round(self.video_y, 3),
                "width": round(self.video_width, 3),
                "height": round(self.video_height, 3),
                "scale": round(self.scale, 5),
                "fit_mode": self.fit_mode,
            },
        }


def safe_name(value: str) -> str:
    value = value.strip()
    value = re.sub(r'[<>:"/\\\\|?*]+', "_", value)
    value = re.sub(r"\\s+", "_", value)
    return value or "template"


def save_template(
    root: str | Path,
    data: TemplateData,
) -> Path:
    root_path = Path(root)
    folder = root_path / safe_name(data.name)
    folder.mkdir(parents=True, exist_ok=True)

    target_frame = folder / "frame.png"
    shutil.copy2(data.frame_path, target_frame)

    config_path = folder / "template.json"
    config_path.write_text(
        json.dumps(data.as_dict(), ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    return config_path
