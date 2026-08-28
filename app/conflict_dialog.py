"""Notepad++-style conflict editor: side-by-side diff, pick a side, or edit the result."""

from __future__ import annotations

import difflib

from PySide6.QtCore import Qt
from PySide6.QtGui import QColor, QFont, QTextCharFormat, QTextCursor, QTextFormat
from PySide6.QtWidgets import (
    QComboBox,
    QDialog,
    QHBoxLayout,
    QLabel,
    QListWidget,
    QListWidgetItem,
    QMessageBox,
    QPlainTextEdit,
    QPushButton,
    QSplitter,
    QTextEdit,
    QVBoxLayout,
    QWidget,
)

from core.merge import Conflict, MergePlan

from .theme import COLORS


def _read(path) -> str:
    return path.read_text(encoding="utf-8", errors="replace")


class CodeView(QPlainTextEdit):
    def __init__(self, readonly: bool = True, parent=None):
        super().__init__(parent)
        font = QFont("Cascadia Mono", 11)
        if not font.exactMatch():
            font = QFont("Consolas", 11)
        self.setFont(font)
        self.setLineWrapMode(QPlainTextEdit.LineWrapMode.NoWrap)
        self.setReadOnly(readonly)
        self.setTabStopDistance(16)


class ConflictDialog(QDialog):
    def __init__(self, plan: MergePlan, parent=None):
        super().__init__(parent)
        self.plan = plan
        self.setWindowTitle("Zone Utility — конфликты")
        self.resize(1280, 780)
        self.setStyleSheet(parent.styleSheet() if parent else "")

        root = QVBoxLayout(self)
        root.setContentsMargins(12, 12, 12, 12)

        hint = QLabel(
            "Одинаковые файлы уже собраны. Ниже только расхождения. "
            "Выберите источник, отредактируйте результат или задайте приоритет мода."
        )
        hint.setWordWrap(True)
        hint.setStyleSheet(f"color: {COLORS['text_dim']};")
        root.addWidget(hint)

        prio_row = QHBoxLayout()
        prio_row.addWidget(QLabel("Приоритет для неразрешённых:"))
        self.priority = QComboBox()
        mods = []
        for c in plan.conflicts:
            for v in c.versions:
                if v.mod not in mods:
                    mods.append(v.mod)
        self.priority.addItems(mods)
        prio_row.addWidget(self.priority, 1)
        apply_all = QPushButton("ПРИМЕНИТЬ КО ВСЕМ")
        apply_all.clicked.connect(self._apply_priority_all)
        prio_row.addWidget(apply_all)
        root.addLayout(prio_row)

        split = QSplitter()
        self.file_list = QListWidget()
        self.file_list.setMinimumWidth(260)
        split.addWidget(self.file_list)

        editors = QWidget()
        ed_l = QVBoxLayout(editors)
        ed_l.setContentsMargins(0, 0, 0, 0)

        pick = QHBoxLayout()
        self.left_mod = QComboBox()
        self.right_mod = QComboBox()
        pick.addWidget(QLabel("Слева"))
        pick.addWidget(self.left_mod, 1)
        pick.addWidget(QLabel("Справа"))
        pick.addWidget(self.right_mod, 1)
        ed_l.addLayout(pick)

        panes = QSplitter()
        self.left = CodeView(True)
        self.right = CodeView(True)
        self.result = CodeView(False)
        panes.addWidget(self._wrap("ИСТОЧНИК A", self.left))
        panes.addWidget(self._wrap("ИСТОЧНИК B", self.right))
        panes.addWidget(self._wrap("РЕЗУЛЬТАТ  (редактируется)", self.result))
        panes.setSizes([400, 400, 400])
        ed_l.addWidget(panes, 1)

        actions = QHBoxLayout()
        take_l = QPushButton("← ВЗЯТЬ СЛЕВА")
        take_r = QPushButton("ВЗЯТЬ СПРАВА →")
        take_l.clicked.connect(lambda: self._take("left"))
        take_r.clicked.connect(lambda: self._take("right"))
        actions.addWidget(take_l)
        actions.addWidget(take_r)
        actions.addStretch()
        ed_l.addLayout(actions)

        split.addWidget(editors)
        split.setSizes([280, 1000])
        root.addWidget(split, 1)

        bottom = QHBoxLayout()
        status = QLabel("")
        self.status = status
        bottom.addWidget(status, 1)
        cancel = QPushButton("ОТМЕНА")
        cancel.setObjectName("danger")
        cancel.clicked.connect(self.reject)
        save = QPushButton("СОБРАТЬ АРХИВ")
        save.setObjectName("primary")
        save.clicked.connect(self._accept)
        bottom.addWidget(cancel)
        bottom.addWidget(save)
        root.addLayout(bottom)

        self.file_list.currentRowChanged.connect(self._show_conflict)
        self.left_mod.currentIndexChanged.connect(self._refresh_panes)
        self.right_mod.currentIndexChanged.connect(self._refresh_panes)
        self.left.verticalScrollBar().valueChanged.connect(self.right.verticalScrollBar().setValue)
        self.right.verticalScrollBar().valueChanged.connect(self.left.verticalScrollBar().setValue)

        self._fill_list()
        if self.plan.conflicts:
            self.file_list.setCurrentRow(0)

    def _wrap(self, title: str, widget: QWidget) -> QWidget:
        box = QWidget()
        l = QVBoxLayout(box)
        l.setContentsMargins(0, 0, 0, 0)
        lab = QLabel(title)
        lab.setStyleSheet(f"color: {COLORS['amber_dim']}; letter-spacing: 2px; font-size: 10px;")
        l.addWidget(lab)
        l.addWidget(widget, 1)
        return box

    def _fill_list(self) -> None:
        self.file_list.clear()
        for conflict in self.plan.conflicts:
            mark = "●" if conflict.resolution_mod or conflict.merged_text is not None else "○"
            item = QListWidgetItem(f"{mark}  {conflict.rel_path}")
            item.setData(Qt.ItemDataRole.UserRole, conflict)
            self.file_list.addItem(item)
        pending = sum(
            1
            for c in self.plan.conflicts
            if c.resolution_mod is None and c.merged_text is None
        )
        self.status.setText(f"Конфликтов: {len(self.plan.conflicts)}  ·  не разрешено: {pending}")

    def _current(self) -> Conflict | None:
        item = self.file_list.currentItem()
        return item.data(Qt.ItemDataRole.UserRole) if item else None

    def _show_conflict(self, _row: int) -> None:
        conflict = self._current()
        if not conflict:
            return
        names = [v.mod for v in conflict.versions]
        for box in (self.left_mod, self.right_mod):
            box.blockSignals(True)
            box.clear()
            box.addItems(names)
            box.blockSignals(False)
        if len(names) > 1:
            self.right_mod.setCurrentIndex(1)
        if conflict.merged_text is not None:
            self.result.setPlainText(conflict.merged_text)
        else:
            self.result.setPlainText(_read(conflict.versions[0].path))
        self._refresh_panes()

    def _version(self, mod: str, conflict: Conflict):
        return next(v for v in conflict.versions if v.mod == mod)

    def _refresh_panes(self) -> None:
        conflict = self._current()
        if not conflict:
            return
        left = _read(self._version(self.left_mod.currentText(), conflict).path)
        right = _read(self._version(self.right_mod.currentText(), conflict).path)
        self.left.setPlainText(left)
        self.right.setPlainText(right)
        self._paint_diff(left, right)

    def _paint_diff(self, a: str, b: str) -> None:
        a_lines = a.splitlines()
        b_lines = b.splitlines()
        matcher = difflib.SequenceMatcher(None, a_lines, b_lines)
        left_sel = []
        right_sel = []
        fmt_del = QTextCharFormat()
        fmt_del.setBackground(QColor(COLORS["diff_del"]))
        fmt_add = QTextCharFormat()
        fmt_add.setBackground(QColor(COLORS["diff_add"]))
        fmt_chg = QTextCharFormat()
        fmt_chg.setBackground(QColor(COLORS["diff_chg"]))

        def extra(edit, line, fmt):
            block = edit.document().findBlockByNumber(line)
            if not block.isValid():
                return None
            sel = QTextEdit.ExtraSelection()
            sel.format = fmt
            sel.format.setProperty(QTextFormat.Property.FullWidthSelection, True)
            sel.cursor = QTextCursor(block)
            return sel

        for tag, i1, i2, j1, j2 in matcher.get_opcodes():
            if tag == "equal":
                continue
            fmt_l = fmt_del if tag == "delete" else fmt_chg
            fmt_r = fmt_add if tag == "insert" else fmt_chg
            for i in range(i1, i2):
                sel = extra(self.left, i, fmt_l)
                if sel:
                    left_sel.append(sel)
            for j in range(j1, j2):
                sel = extra(self.right, j, fmt_r)
                if sel:
                    right_sel.append(sel)
        self.left.setExtraSelections(left_sel)
        self.right.setExtraSelections(right_sel)

    def _take(self, side: str) -> None:
        conflict = self._current()
        if not conflict:
            return
        text = self.left.toPlainText() if side == "left" else self.right.toPlainText()
        mod = self.left_mod.currentText() if side == "left" else self.right_mod.currentText()
        conflict.merged_text = text
        conflict.resolution_mod = mod
        self.result.setPlainText(text)
        self._fill_list()
        # restore selection
        for i in range(self.file_list.count()):
            item = self.file_list.item(i)
            if item.data(Qt.ItemDataRole.UserRole) is conflict:
                self.file_list.setCurrentRow(i)
                break

    def _store_result(self) -> None:
        conflict = self._current()
        if not conflict:
            return
        conflict.merged_text = self.result.toPlainText()
        if conflict.resolution_mod is None:
            conflict.resolution_mod = self.left_mod.currentText()

    def _apply_priority_all(self) -> None:
        winner = self.priority.currentText()
        for conflict in self.plan.conflicts:
            match = next((v for v in conflict.versions if v.mod == winner), None)
            if match:
                conflict.resolution_mod = winner
                conflict.merged_text = _read(match.path)
        self._fill_list()
        self._show_conflict(self.file_list.currentRow())

    def _accept(self) -> None:
        self._store_result()
        pending = [
            c for c in self.plan.conflicts if c.resolution_mod is None and c.merged_text is None
        ]
        if pending:
            QMessageBox.warning(
                self,
                "Конфликты",
                f"Не разрешено файлов: {len(pending)}.\n"
                "Выберите сторону, отредактируйте результат или задайте приоритет мода.",
            )
            return
        # persist currently visible editor
        current = self._current()
        if current:
            current.merged_text = self.result.toPlainText()
        self.accept()
