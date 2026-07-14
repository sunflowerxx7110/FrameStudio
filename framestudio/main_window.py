\
from __future__ import annotations

from pathlib import Path

from PIL import Image
from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QComboBox,
    QFileDialog,
    QFormLayout,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QMainWindow,
    QMessageBox,
    QPushButton,
    QSpinBox,
    QVBoxLayout,
    QWidget,
)

from .alpha_detector import Rect, default_center_rect, detect_transparent_area
from .canvas import PreviewCanvas
from .template_store import TemplateData, save_template


SIZE_OPTIONS = {
    "豎版 720 × 1280": (720, 1280, "720"),
    "方版 1080 × 1080": (1080, 1080, "1080"),
    "橫版 1280 × 720": (1280, 720, "1280"),
}


class MainWindow(QMainWindow):
    def __init__(self) -> None:
        super().__init__()
        self.setWindowTitle("Frame Studio V0.1")
        self.resize(1180, 820)

        self.frame_path: str | None = None
        self.video_path: str | None = None
        self.detected_rect: Rect | None = None

        self.canvas = PreviewCanvas()
        self.canvas.transform_changed.connect(self._update_transform_labels)

        self.size_combo = QComboBox()
        self.size_combo.addItems(SIZE_OPTIONS.keys())
        self.size_combo.currentTextChanged.connect(self._change_canvas_size)

        self.frame_button = QPushButton("匯入 PNG 包框")
        self.video_button = QPushButton("匯入 MP4 / MOV 預覽影片")
        self.reset_button = QPushButton("重設到偵測區域")
        self.save_button = QPushButton("保存模板")

        self.frame_button.clicked.connect(self._choose_frame)
        self.video_button.clicked.connect(self._choose_video)
        self.reset_button.clicked.connect(self._reset_slot)
        self.save_button.clicked.connect(self._save_template)

        self.template_name = QLineEdit()
        self.template_name.setPlaceholderText("例如：TF_橫版_角色左側")

        self.x_label = QLabel("0")
        self.y_label = QLabel("0")
        self.scale_label = QLabel("1.00")
        self.slot_label = QLabel("尚未偵測")
        self.help_label = QLabel(
            "操作：左鍵拖動影片；滑鼠滾輪縮放。\\n"
            "PNG 透明區只負責建立初始影片區域，之後可人工微調。"
        )
        self.help_label.setWordWrap(True)

        controls = QWidget()
        controls.setMaximumWidth(350)
        controls_layout = QVBoxLayout(controls)

        form = QFormLayout()
        form.addRow("輸出尺寸", self.size_combo)
        form.addRow("模板名稱", self.template_name)
        form.addRow("影片 X", self.x_label)
        form.addRow("影片 Y", self.y_label)
        form.addRow("影片縮放", self.scale_label)
        form.addRow("偵測區域", self.slot_label)

        controls_layout.addWidget(self.frame_button)
        controls_layout.addWidget(self.video_button)
        controls_layout.addLayout(form)
        controls_layout.addWidget(self.reset_button)
        controls_layout.addWidget(self.save_button)
        controls_layout.addStretch()
        controls_layout.addWidget(self.help_label)

        central = QWidget()
        layout = QHBoxLayout(central)
        layout.addWidget(self.canvas, 1)
        layout.addWidget(controls)
        self.setCentralWidget(central)

        self._apply_dark_style()

    def _current_canvas(self) -> tuple[int, int, str]:
        return SIZE_OPTIONS[self.size_combo.currentText()]

    def _change_canvas_size(self) -> None:
        width, height, _ = self._current_canvas()
        self.canvas.set_canvas_size(width, height)
        if self.frame_path:
            self.canvas.load_frame(self.frame_path)
            self._detect_and_apply(self.frame_path)

    def _choose_frame(self) -> None:
        path, _ = QFileDialog.getOpenFileName(
            self,
            "選擇 PNG 包框",
            "",
            "PNG 圖片 (*.png)",
        )
        if not path:
            return

        width, height, _ = self._current_canvas()
        try:
            with Image.open(path) as image:
                source_width, source_height = image.size
        except Exception as exc:
            QMessageBox.critical(self, "讀取失敗", str(exc))
            return

        if (source_width, source_height) != (width, height):
            answer = QMessageBox.question(
                self,
                "尺寸不一致",
                f"包框尺寸為 {source_width}×{source_height}，"
                f"目前畫布為 {width}×{height}。\\n"
                "是否仍強制縮放到目前畫布？",
            )
            if answer != QMessageBox.Yes:
                return

        self.frame_path = path
        self.canvas.load_frame(path)
        self.template_name.setText(Path(path).stem)
        self._detect_and_apply(path)

    def _detect_and_apply(self, path: str) -> None:
        width, height, _ = self._current_canvas()
        area = detect_transparent_area(path)

        if area is None:
            answer = QMessageBox.question(
                self,
                "未檢測到透明區域",
                "未檢測到透明影片區域。\\n"
                "是否自動建立中央影片區？",
            )
            if answer != QMessageBox.Yes:
                self.detected_rect = None
                self.slot_label.setText("未建立")
                return
            area = default_center_rect(width, height)
            source = "中央預設"
        else:
            # Alpha detection is based on source pixels. When the frame is
            # force-scaled to the selected canvas, scale the detected rect too.
            with Image.open(path) as image:
                source_width, source_height = image.size
            scale_x = width / source_width
            scale_y = height / source_height
            area = Rect(
                x=round(area.x * scale_x),
                y=round(area.y * scale_y),
                width=max(1, round(area.width * scale_x)),
                height=max(1, round(area.height * scale_y)),
            )
            source = "透明區"

        self.detected_rect = area
        self.canvas.apply_slot(area)
        self.slot_label.setText(
            f"{source}: {area.x}, {area.y}, {area.width}×{area.height}"
        )

    def _choose_video(self) -> None:
        path, _ = QFileDialog.getOpenFileName(
            self,
            "選擇預覽影片",
            "",
            "影片 (*.mp4 *.mov)",
        )
        if not path:
            return
        self.video_path = path
        self.canvas.load_video(path)

    def _reset_slot(self) -> None:
        if self.detected_rect is None:
            QMessageBox.information(self, "尚無區域", "請先匯入包框。")
            return
        self.canvas.apply_slot(self.detected_rect)

    def _save_template(self) -> None:
        if not self.frame_path:
            QMessageBox.warning(self, "缺少包框", "請先匯入 PNG 包框。")
            return

        name = self.template_name.text().strip()
        if not name:
            QMessageBox.warning(self, "缺少名稱", "請輸入模板名稱。")
            return

        width, height, _ = self._current_canvas()
        x, y, video_width, video_height, scale = self.canvas.current_transform()

        data = TemplateData(
            name=name,
            canvas_width=width,
            canvas_height=height,
            frame_path=self.frame_path,
            video_x=x,
            video_y=y,
            video_width=video_width,
            video_height=video_height,
            scale=scale,
        )

        project_root = Path(__file__).resolve().parents[1]
        config_path = save_template(project_root / "templates", data)
        QMessageBox.information(
            self,
            "保存完成",
            f"模板已保存：\\n{config_path}",
        )

    def _update_transform_labels(self, x: float, y: float, scale: float) -> None:
        self.x_label.setText(f"{x:.1f}")
        self.y_label.setText(f"{y:.1f}")
        self.scale_label.setText(f"{scale:.2f}")

    def _apply_dark_style(self) -> None:
        self.setStyleSheet(
            """
            QMainWindow, QWidget {
                background: #20242a;
                color: #f2f2f2;
                font-size: 14px;
            }
            QPushButton {
                background: #343a43;
                border: 1px solid #4b535e;
                border-radius: 6px;
                padding: 10px;
            }
            QPushButton:hover {
                background: #414955;
            }
            QLineEdit, QComboBox {
                background: #171a1f;
                border: 1px solid #4b535e;
                border-radius: 5px;
                padding: 7px;
            }
            QLabel {
                background: transparent;
            }
            """
        )
