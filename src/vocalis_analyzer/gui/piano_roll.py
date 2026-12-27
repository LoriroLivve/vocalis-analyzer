"""Piano roll: notes drawn over the F0 curve, with mouse editing.

Scene coordinates: x = seconds * px_per_second, y = (TOP_PITCH - pitch) * ROW_HEIGHT,
so higher notes appear higher. A note with MIDI pitch p fills the row from
y(p) to y(p) + ROW_HEIGHT. Drags only move the item on screen (a preview); on
release one signal is emitted and the window applies the edit via NoteEditor.
"""

import math
from dataclasses import dataclass

import numpy as np
from PySide6.QtCore import QLineF, QPointF, QRectF, Qt, Signal
from PySide6.QtGui import QColor, QPainter, QPainterPath, QPen
from PySide6.QtWidgets import QGraphicsRectItem, QGraphicsScene, QGraphicsView

from vocalis_analyzer.core.editing import snap_to_grid
from vocalis_analyzer.core.export_common import bar_ticks
from vocalis_analyzer.core.model import TICKS_PER_QUARTER, Note, Project
from vocalis_analyzer.core.notes import hz_to_midi, is_low_confidence, midi_to_name

TOP_PITCH = 96  # C7
BOTTOM_PITCH = 36  # C2
ROW_HEIGHT = 14
DEFAULT_PX_PER_SECOND = 100.0
MIN_PX_PER_SECOND, MAX_PX_PER_SECOND = 20.0, 800.0
RESIZE_MARGIN = 6  # pixels at a note's right edge that start a resize
CLICK_DISTANCE = 3  # pixels: smaller movements count as a click, not a drag
MIN_NOTE_LENGTH = 0.03  # seconds
BLACK_KEYS = {1, 3, 6, 8, 10}

WHITE_ROW = QColor(255, 255, 255)
BLACK_ROW = QColor(238, 240, 244)
C_LINE = QColor(180, 180, 190)
LABEL_COLOR = QColor(120, 120, 130)
BEAT_COLOR = QColor(225, 225, 230)
BAR_COLOR = QColor(170, 170, 185)
NOTE_FILL = QColor(100, 149, 237)
NOTE_BORDER = QColor(40, 80, 160)
LOW_FILL = QColor(255, 200, 120)
LOW_BORDER = QColor(200, 120, 0)
SELECTED_BORDER = QColor(220, 30, 30)
TEXT_COLOR = QColor(0, 0, 0)
F0_COLOR = QColor(20, 20, 20, 170)
PLAYHEAD_COLOR = QColor(220, 40, 40)


def pitch_to_y(pitch: float) -> float:
    return (TOP_PITCH - pitch) * ROW_HEIGHT


def y_to_pitch(y: float) -> int:
    return TOP_PITCH - math.floor(y / ROW_HEIGHT)


class NoteItem(QGraphicsRectItem):
    def __init__(self, row: int, note: Note, rect: QRectF):
        super().__init__(rect)
        self.row = row
        self.note = note
        self.selected = False
        self.low = is_low_confidence(note)
        self.setZValue(2)
        tip = f"{midi_to_name(note.pitch)}   {note.start:.2f}-{note.end:.2f} s"
        if self.low:
            tip += "\nUncertain: listen to it and correct it if needed."
        self.setToolTip(tip)

    def paint(self, painter, option, widget=None):
        painter.setBrush(LOW_FILL if self.low else NOTE_FILL)
        if self.selected:
            pen = QPen(SELECTED_BORDER, 2.5)
        else:
            pen = QPen(LOW_BORDER if self.low else NOTE_BORDER, 1.5)
            if self.low:
                pen.setStyle(Qt.PenStyle.DashLine)
        painter.setPen(pen)
        painter.drawRoundedRect(self.rect(), 3, 3)
        if self.note.lyric:
            painter.setPen(TEXT_COLOR)
            painter.drawText(
                self.rect().adjusted(3, 0, -2, 0),
                Qt.AlignmentFlag.AlignVCenter | Qt.AlignmentFlag.AlignLeft,
                self.note.lyric,
            )


@dataclass
class _Drag:
    item: NoteItem
    mode: str  # "move" or "resize"
    press: QPointF  # scene position where the drag started


class PianoRollView(QGraphicsView):
    note_clicked = Signal(int)  # row
    note_edited = Signal(int, float, float, int, str)  # row, start, end, pitch, what
    add_requested = Signal(float, int)  # start seconds, pitch
    seek_requested = Signal(float)  # seconds
    lyric_edit_requested = Signal(int)  # row

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setScene(QGraphicsScene(self))
        self.setRenderHint(QPainter.RenderHint.Antialiasing)
        # Repaint everything on scroll so the note labels on the left stay correct
        self.setViewportUpdateMode(QGraphicsView.ViewportUpdateMode.FullViewportUpdate)
        self.setAlignment(Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignTop)
        self.project: Project | None = None
        self.duration = 0.0
        self.px_per_second = DEFAULT_PX_PER_SECOND
        self.snap = False
        self._items: list[NoteItem] = []
        self._selected_row: int | None = None
        self._position = 0.0
        self._playhead = None
        self._drag: _Drag | None = None

    # ----- coordinates -------------------------------------------------------

    def _x(self, seconds: float) -> float:
        return seconds * self.px_per_second

    def _seconds(self, x: float) -> float:
        return x / self.px_per_second

    def _note_rect(self, start: float, end: float, pitch: int) -> QRectF:
        return QRectF(
            self._x(start), pitch_to_y(pitch), self._x(end - start), ROW_HEIGHT
        )

    def _scene_pos(self, event) -> QPointF:
        return self.mapToScene(event.position().toPoint())

    # ----- content -----------------------------------------------------------

    def set_project(self, project: Project | None, duration: float) -> None:
        """Show a (new) project and scroll to its first note."""
        self.project = project
        self.duration = duration
        self._selected_row = None
        self.rebuild()
        if self._items:
            self.centerOn(self._items[0])
        else:
            self.centerOn(0, pitch_to_y(60))

    def rebuild(self) -> None:
        """Recreate all items from the project (after any edit)."""
        scene = self.scene()
        scene.clear()
        self._items = []
        self._playhead = None
        if self.project is None:
            return
        notes = self.project.notes
        end = max([self.duration, 10.0] + [n.end for n in notes])
        height = (TOP_PITCH - BOTTOM_PITCH + 1) * ROW_HEIGHT
        scene.setSceneRect(0, 0, self._x(end) + 200, height)

        self._add_f0_curve()
        for row, note in enumerate(notes):
            item = NoteItem(
                row, note, self._note_rect(note.start, note.end, note.pitch)
            )
            scene.addItem(item)
            self._items.append(item)

        self._playhead = scene.addLine(QLineF(), QPen(PLAYHEAD_COLOR, 2))
        self._playhead.setZValue(5)
        self.set_position(self._position)
        self.select_row(self._selected_row, scroll=False)

    def _add_f0_curve(self) -> None:
        f0 = self.project.f0
        if f0 is None:
            return
        freqs = np.array(f0.frequencies, dtype=float)  # None becomes NaN
        with np.errstate(invalid="ignore", divide="ignore"):
            midi = hz_to_midi(freqs)
        path = QPainterPath()
        drawing = False
        for t, m in zip(f0.times, midi, strict=True):
            if not np.isfinite(m):
                drawing = False  # unvoiced frame: break the line
                continue
            point = QPointF(self._x(t), pitch_to_y(float(m)) + ROW_HEIGHT / 2)
            if drawing:
                path.lineTo(point)
            else:
                path.moveTo(point)
                drawing = True
        item = self.scene().addPath(path, QPen(F0_COLOR, 1.5))
        item.setZValue(3)
        item.setAcceptedMouseButtons(Qt.MouseButton.NoButton)

    def set_position(self, seconds: float, follow: bool = False) -> None:
        self._position = seconds
        if self._playhead is None:
            return
        x = self._x(seconds)
        self._playhead.setLine(QLineF(x, 0, x, self.scene().sceneRect().height()))
        if follow:
            center_y = self.mapToScene(self.viewport().rect().center()).y()
            self.ensureVisible(QRectF(x, center_y, 1, 1), 80, 0)

    def select_row(self, row: int | None, scroll: bool = True) -> None:
        self._selected_row = row
        for item in self._items:
            selected = item.row == row
            if item.selected != selected:
                item.selected = selected
                item.update()
        if scroll and row is not None and 0 <= row < len(self._items):
            self.ensureVisible(self._items[row], 60, 40)

    def set_zoom(self, px_per_second: float) -> None:
        center = self.mapToScene(self.viewport().rect().center())
        seconds = self._seconds(center.x())
        self.px_per_second = min(
            max(px_per_second, MIN_PX_PER_SECOND), MAX_PX_PER_SECOND
        )
        self.rebuild()
        self.centerOn(self._x(seconds), center.y())

    # ----- drawing -----------------------------------------------------------

    def drawBackground(self, painter, rect) -> None:
        painter.fillRect(rect, WHITE_ROW)
        lowest = max(BOTTOM_PITCH, y_to_pitch(rect.bottom()))
        highest = min(TOP_PITCH, y_to_pitch(rect.top()))
        for pitch in range(lowest, highest + 1):
            y = pitch_to_y(pitch)
            if pitch % 12 in BLACK_KEYS:
                painter.fillRect(
                    QRectF(rect.left(), y, rect.width(), ROW_HEIGHT), BLACK_ROW
                )
            if pitch % 12 == 0:  # line and label under every C
                painter.setPen(C_LINE)
                bottom = y + ROW_HEIGHT
                painter.drawLine(QLineF(rect.left(), bottom, rect.right(), bottom))
                painter.setPen(LABEL_COLOR)
                painter.drawText(
                    QPointF(rect.left() + 4, bottom - 3), midi_to_name(pitch)
                )
        if self.project is not None:
            self._draw_beat_grid(painter, rect)

    def _draw_beat_grid(self, painter, rect) -> None:
        project = self.project
        bar = bar_ticks(project.time_signature)
        beat_px = self._x(60.0 / project.tempo_bpm)
        step = TICKS_PER_QUARTER if beat_px >= 6 else bar  # avoid crowded lines
        tick = project.seconds_to_ticks(self._seconds(rect.left())) // step * step
        last = project.seconds_to_ticks(self._seconds(rect.right()))
        while tick <= last:
            x = self._x(project.ticks_to_seconds(tick))
            painter.setPen(BAR_COLOR if tick % bar == 0 else BEAT_COLOR)
            painter.drawLine(QLineF(x, rect.top(), x, rect.bottom()))
            tick += step

    # ----- mouse -------------------------------------------------------------

    def _item_at(self, event) -> NoteItem | None:
        for item in self.items(event.position().toPoint()):
            if isinstance(item, NoteItem):
                return item
        return None

    def _in_resize_zone(self, item: NoteItem, scene_pos: QPointF) -> bool:
        return scene_pos.x() >= item.rect().right() - RESIZE_MARGIN

    def mousePressEvent(self, event) -> None:
        if event.button() != Qt.MouseButton.LeftButton or self.project is None:
            super().mousePressEvent(event)
            return
        scene_pos = self._scene_pos(event)
        item = self._item_at(event)
        if item is None:
            self.select_row(None)
            self.seek_requested.emit(max(0.0, self._seconds(scene_pos.x())))
            return
        self.select_row(item.row, scroll=False)
        self.note_clicked.emit(item.row)
        mode = "resize" if self._in_resize_zone(item, scene_pos) else "move"
        self._drag = _Drag(item, mode, scene_pos)

    def mouseMoveEvent(self, event) -> None:
        scene_pos = self._scene_pos(event)
        if self._drag is not None:
            start, end, pitch = self._drag_result(self._drag, scene_pos)
            self._drag.item.setRect(self._note_rect(start, end, pitch))
            return
        item = self._item_at(event)
        if item is None:
            cursor = Qt.CursorShape.ArrowCursor
        elif self._in_resize_zone(item, scene_pos):
            cursor = Qt.CursorShape.SizeHorCursor
        else:
            cursor = Qt.CursorShape.SizeAllCursor
        self.viewport().setCursor(cursor)
        super().mouseMoveEvent(event)

    def mouseReleaseEvent(self, event) -> None:
        if self._drag is None:
            super().mouseReleaseEvent(event)
            return
        drag, self._drag = self._drag, None
        scene_pos = self._scene_pos(event)
        moved = (scene_pos - drag.press).manhattanLength() >= CLICK_DISTANCE
        if not moved:
            return  # a plain click only selects the note
        start, end, pitch = self._drag_result(drag, scene_pos)
        what = "Resize note" if drag.mode == "resize" else "Move note"
        self.note_edited.emit(drag.item.row, start, end, pitch, what)

    def mouseDoubleClickEvent(self, event) -> None:
        if self.project is None:
            return
        item = self._item_at(event)
        if item is not None:
            self.lyric_edit_requested.emit(item.row)
            return
        scene_pos = self._scene_pos(event)
        start = max(0.0, self._seconds(scene_pos.x()))
        if self.snap:
            start = max(0.0, snap_to_grid(self.project, start))
        pitch = min(max(y_to_pitch(scene_pos.y()), BOTTOM_PITCH), TOP_PITCH)
        self.add_requested.emit(start, pitch)

    def _drag_result(self, drag: _Drag, scene_pos: QPointF) -> tuple[float, float, int]:
        """Start, end and pitch the dragged note would get at scene_pos."""
        note = drag.item.note
        dt = self._seconds(scene_pos.x() - drag.press.x())
        if drag.mode == "move":
            start = max(0.0, note.start + dt)
            if self.snap:
                start = max(0.0, snap_to_grid(self.project, start))
            end = start + note.duration
            rows_up = round((drag.press.y() - scene_pos.y()) / ROW_HEIGHT)
            pitch = min(max(note.pitch + rows_up, BOTTOM_PITCH), TOP_PITCH)
        else:
            start, pitch = note.start, note.pitch
            end = note.end + dt
            if self.snap:
                end = snap_to_grid(self.project, end)
            end = max(end, start + MIN_NOTE_LENGTH)
        return start, end, pitch

    def wheelEvent(self, event) -> None:
        if event.modifiers() & Qt.KeyboardModifier.ControlModifier:
            factor = 1.25 if event.angleDelta().y() > 0 else 0.8
            self.set_zoom(self.px_per_second * factor)
            event.accept()
        else:
            super().wheelEvent(event)
