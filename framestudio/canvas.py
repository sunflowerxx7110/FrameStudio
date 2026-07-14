\
from __future__ import annotations

from pathlib import Path
from typing import Optional

from PySide6.QtCore import QPointF, QRectF, Qt, QUrl, Signal
from PySide6.QtGui import QBrush, QColor, QPen, QPixmap, QWheelEvent
from PySide6.QtMultimedia import QMediaPlayer
from PySide6.QtMultimediaWidgets import QGraphicsVideoItem
from PySide6.QtWidgets import (
    QGraphicsPixmapItem,
    QGraphicsRectItem,
    QGraphicsScene,
    QGraphicsView,
)

from .alpha_detector import Rect


class PreviewCanvas(QGraphicsView):
    transform_changed = Signal(float, float, float)

    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        self.setRenderHints(self.renderHints())
        self.setBackgroundBrush(QBrush(QColor("#181b20")))
        self.setFrameShape(QGraphicsView.NoFrame)
        self.setAlignment(Qt.AlignCenter)
        self.setDragMode(QGraphicsView.NoDrag)

        self.scene_obj = QGraphicsScene(self)
        self.setScene(self.scene_obj)

        self.canvas_width = 720
        self.canvas_height = 1280
        self.frame_item: Optional[QGraphicsPixmapItem] = None
        self.video_item = QGraphicsVideoItem()
        self.video_item.setZValue(1)
        self.frame_overlay_item: Optional[QGraphicsPixmapItem] = None
        self.slot_outline = QGraphicsRectItem()
        self.slot_outline.setPen(QPen(QColor("#3daee9"), 2, Qt.DashLine))
        self.slot_outline.setZValue(3)
        self.scene_obj.addItem(self.video_item)
        self.scene_obj.addItem(self.slot_outline)

        self.player = QMediaPlayer(self)
        self.player.setVideoOutput(self.video_item)
        self.player.setLoops(QMediaPlayer.Infinite)

        self.slot_rect = Rect(90, 288, 540, 704)
        self.video_scale = 1.0
        self._dragging = False
        self._last_scene_pos = QPointF()

        self.set_canvas_size(720, 1280)
        self.apply_slot(self.slot_rect)

    def set_canvas_size(self, width: int, height: int) -> None:
        self.canvas_width = width
        self.canvas_height = height
        self.scene_obj.setSceneRect(0, 0, width, height)
        self.fitInView(self.scene_obj.sceneRect(), Qt.KeepAspectRatio)

    def load_frame(self, path: str) -> None:
        pixmap = QPixmap(path)
        if pixmap.isNull():
            raise ValueError("無法讀取 PNG 包框。")

        pixmap = pixmap.scaled(
            self.canvas_width,
            self.canvas_height,
            Qt.IgnoreAspectRatio,
            Qt.SmoothTransformation,
        )

        if self.frame_overlay_item is not None:
            self.scene_obj.removeItem(self.frame_overlay_item)

        self.frame_overlay_item = QGraphicsPixmapItem(pixmap)
        self.frame_overlay_item.setZValue(2)
        self.scene_obj.addItem(self.frame_overlay_item)

    def load_video(self, path: str) -> None:
        self.player.setSource(QUrl.fromLocalFile(str(Path(path).resolve())))
        self.player.play()

    def apply_slot(self, rect: Rect) -> None:
        self.slot_rect = rect
        self.video_scale = 1.0
        self.video_item.setPos(rect.x, rect.y)
        self.video_item.setSize(QPointF(rect.width, rect.height).toSizeF())
        self.slot_outline.setRect(
            QRectF(rect.x, rect.y, rect.width, rect.height)
        )
        self._emit_transform()

    def current_transform(self) -> tuple[float, float, float, float, float]:
        size = self.video_item.size()
        return (
            float(self.video_item.x()),
            float(self.video_item.y()),
            float(size.width()),
            float(size.height()),
            float(self.video_scale),
        )

    def reset_video(self) -> None:
        self.apply_slot(self.slot_rect)

    def wheelEvent(self, event: QWheelEvent) -> None:
        if not self.video_item.isVisible():
            return
        factor = 1.08 if event.angleDelta().y() > 0 else 1 / 1.08
        next_scale = max(0.25, min(6.0, self.video_scale * factor))
        factor = next_scale / self.video_scale
        self.video_scale = next_scale

        old_size = self.video_item.size()
        new_size = old_size * factor
        center = QPointF(
            self.video_item.x() + old_size.width() / 2,
            self.video_item.y() + old_size.height() / 2,
        )
        self.video_item.setSize(new_size)
        self.video_item.setPos(
            center.x() - new_size.width() / 2,
            center.y() - new_size.height() / 2,
        )
        self._emit_transform()
        event.accept()

    def mousePressEvent(self, event) -> None:
        if event.button() == Qt.LeftButton:
            self._dragging = True
            self._last_scene_pos = self.mapToScene(event.position().toPoint())
            self.setCursor(Qt.ClosedHandCursor)
            event.accept()
            return
        super().mousePressEvent(event)

    def mouseMoveEvent(self, event) -> None:
        if self._dragging:
            scene_pos = self.mapToScene(event.position().toPoint())
            delta = scene_pos - self._last_scene_pos
            self._last_scene_pos = scene_pos
            self.video_item.moveBy(delta.x(), delta.y())
            self._emit_transform()
            event.accept()
            return
        super().mouseMoveEvent(event)

    def mouseReleaseEvent(self, event) -> None:
        if event.button() == Qt.LeftButton and self._dragging:
            self._dragging = False
            self.unsetCursor()
            self._emit_transform()
            event.accept()
            return
        super().mouseReleaseEvent(event)

    def resizeEvent(self, event) -> None:
        super().resizeEvent(event)
        self.fitInView(self.scene_obj.sceneRect(), Qt.KeepAspectRatio)

    def _emit_transform(self) -> None:
        self.transform_changed.emit(
            float(self.video_item.x()),
            float(self.video_item.y()),
            float(self.video_scale),
        )
