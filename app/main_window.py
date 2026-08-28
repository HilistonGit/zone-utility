"""Zone Utility main window — frameless pak workshop."""

from __future__ import annotations

from pathlib import Path

from PySide6.QtCore import QPoint, Qt
from PySide6.QtGui import QFont, QDragEnterEvent, QDropEvent, QIcon, QMouseEvent, QPixmap
from PySide6.QtWidgets import (
    QCheckBox,
    QComboBox,
    QFileDialog,
    QFrame,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QListWidget,
    QMainWindow,
    QMessageBox,
    QPlainTextEdit,
    QProgressBar,
    QPushButton,
    QSizeGrip,
    QStackedWidget,
    QStatusBar,
    QVBoxLayout,
    QWidget,
)

from app import APP_NAME, __version__
from app.conflict_dialog import ConflictDialog
from app.theme import COLORS, QSS
from app.worker import start_task
from core import merge as merge_mod
from core import paths, repak


def _btn(text: str, primary: bool = False) -> QPushButton:
    b = QPushButton(text)
    if primary:
        b.setObjectName("primary")
    return b


class DropList(QListWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setAcceptDrops(True)
        self.setSelectionMode(QListWidget.SelectionMode.ExtendedSelection)

    def dragEnterEvent(self, event: QDragEnterEvent) -> None:
        if event.mimeData().hasUrls():
            event.acceptProposedAction()
        else:
            super().dragEnterEvent(event)

    def dragMoveEvent(self, event) -> None:
        event.acceptProposedAction()

    def dropEvent(self, event: QDropEvent) -> None:
        win = self.window()
        checkbox = getattr(win, "merge_recursive", None)
        recursive = checkbox.isChecked() if checkbox is not None else False
        added = 0
        for url in event.mimeData().urls():
            path = Path(url.toLocalFile())
            for pak in paths.collect_paks(path, recursive=recursive):
                before = self.count()
                self.add_pak(pak)
                if self.count() > before:
                    added += 1
        event.acceptProposedAction()
        log = getattr(win, "_log", None)
        if callable(log) and added:
            log(f"Добавлено архивов: {added}")

    def add_pak(self, path: Path) -> None:
        path = path.resolve()
        existing = [self.item(i).data(Qt.ItemDataRole.UserRole) for i in range(self.count())]
        if str(path) in existing:
            return
        self.addItem(str(path))
        self.item(self.count() - 1).setData(Qt.ItemDataRole.UserRole, str(path))

    def paths(self) -> list[Path]:
        return [Path(self.item(i).data(Qt.ItemDataRole.UserRole)) for i in range(self.count())]


def _icon() -> QIcon:
    file = paths.app_dir() / "assets" / "zone-utility-icon.png"
    if file.exists():
        return QIcon(str(file))
    return QIcon()


class TitleBar(QFrame):
    def __init__(self, host: QMainWindow):
        super().__init__(host)
        self._host = host
        self._drag: QPoint | None = None
        self.setObjectName("titlebar")
        self.setFixedHeight(40)
        lay = QHBoxLayout(self)
        lay.setContentsMargins(10, 0, 4, 0)
        lay.setSpacing(8)

        mark = QLabel()
        pix = QPixmap(str(paths.app_dir() / "assets" / "zone-utility-icon.png"))
        if not pix.isNull():
            mark.setPixmap(pix.scaled(22, 22, Qt.AspectRatioMode.KeepAspectRatio, Qt.TransformationMode.SmoothTransformation))
        lay.addWidget(mark)

        title = QLabel("ZONE UTILITY")
        title.setObjectName("titleBrand")
        lay.addWidget(title)
        ver = QLabel(f"v{__version__}")
        ver.setStyleSheet(f"color: {COLORS['text_dim']}; font-size: 11px;")
        lay.addWidget(ver)
        lay.addStretch(1)

        self.btn_min = QPushButton("–")
        self.btn_max = QPushButton("□")
        self.btn_close = QPushButton("×")
        self.btn_min.setObjectName("winbtn")
        self.btn_max.setObjectName("winbtn")
        self.btn_close.setObjectName("winclose")
        for b in (self.btn_min, self.btn_max, self.btn_close):
            lay.addWidget(b)
        self.btn_min.clicked.connect(host.showMinimized)
        self.btn_max.clicked.connect(self._toggle_max)
        self.btn_close.clicked.connect(host.close)

    def _toggle_max(self) -> None:
        if self._host.isMaximized():
            self._host.showNormal()
        else:
            self._host.showMaximized()

    def mousePressEvent(self, event: QMouseEvent) -> None:
        if event.button() == Qt.MouseButton.LeftButton:
            self._drag = event.globalPosition().toPoint() - self._host.frameGeometry().topLeft()
            event.accept()
        else:
            super().mousePressEvent(event)

    def mouseMoveEvent(self, event: QMouseEvent) -> None:
        if self._drag is not None and event.buttons() & Qt.MouseButton.LeftButton:
            if self._host.isMaximized():
                return
            self._host.move(event.globalPosition().toPoint() - self._drag)
            event.accept()
        else:
            super().mouseMoveEvent(event)

    def mouseReleaseEvent(self, event: QMouseEvent) -> None:
        self._drag = None
        super().mouseReleaseEvent(event)

    def mouseDoubleClickEvent(self, event: QMouseEvent) -> None:
        if event.button() == Qt.MouseButton.LeftButton:
            self._toggle_max()
        else:
            super().mouseDoubleClickEvent(event)


class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle(APP_NAME)
        self.setWindowIcon(_icon())
        self.setWindowFlags(Qt.WindowType.FramelessWindowHint | Qt.WindowType.Window)
        self.resize(1180, 760)
        self.setMinimumSize(960, 640)
        self.setStyleSheet(QSS)
        self.setAcceptDrops(True)

        self._cfg = paths.load_config()
        self._busy = False

        chrome = QFrame()
        chrome.setObjectName("chrome")
        outer = QVBoxLayout(chrome)
        outer.setContentsMargins(1, 1, 1, 1)
        outer.setSpacing(0)
        outer.addWidget(TitleBar(self))

        body_wrap = QWidget()
        body_outer = QVBoxLayout(body_wrap)
        body_outer.setContentsMargins(14, 12, 14, 8)
        body_outer.setSpacing(10)

        body = QHBoxLayout()
        body.setSpacing(10)
        body.addWidget(self._build_sidebar())
        self.stack = QStackedWidget()
        self.page_unpack = self._page_unpack()
        self.page_pack = self._page_pack()
        self.page_merge = self._page_merge()
        self.page_inspect = self._page_inspect()
        self.page_settings = self._page_settings()
        for page in (
            self.page_unpack,
            self.page_pack,
            self.page_merge,
            self.page_inspect,
            self.page_settings,
        ):
            self.stack.addWidget(page)
        stage = QFrame()
        stage.setObjectName("stage")
        sl = QVBoxLayout(stage)
        sl.setContentsMargins(16, 16, 16, 16)
        sl.addWidget(self.stack)
        body.addWidget(stage, 1)
        body_outer.addLayout(body, 1)
        body_outer.addWidget(self._build_log())

        status_row = QHBoxLayout()
        status = QStatusBar()
        self._status = QLabel()
        status.addWidget(self._status, 1)
        status_row.addWidget(status, 1)
        grip = QSizeGrip(self)
        status_row.addWidget(grip, 0, Qt.AlignmentFlag.AlignBottom | Qt.AlignmentFlag.AlignRight)
        body_outer.addLayout(status_row)

        outer.addWidget(body_wrap, 1)
        self.setCentralWidget(chrome)
        self._refresh_status()
        self._nav_buttons[0].setChecked(True)

    def _build_sidebar(self) -> QFrame:
        frame = QFrame()
        frame.setObjectName("sidebar")
        frame.setFixedWidth(210)
        lay = QVBoxLayout(frame)
        lay.setContentsMargins(8, 16, 8, 16)
        lay.setSpacing(4)
        self._nav_buttons: list[QPushButton] = []
        labels = [
            ("01  РАСПАКОВКА", 0),
            ("02  ЗАПАКОВКА", 1),
            ("03  СЛИЯНИЕ", 2),
            ("04  СОДЕРЖИМОЕ", 3),
            ("05  НАСТРОЙКИ", 4),
        ]
        for text, idx in labels:
            b = QPushButton(text)
            b.setObjectName("nav")
            b.setCheckable(True)
            b.clicked.connect(lambda _=False, i=idx: self._goto(i))
            lay.addWidget(b)
            self._nav_buttons.append(b)
        lay.addStretch(1)
        note = QLabel("Моды → ~mods/*_P.pak")
        note.setWordWrap(True)
        note.setStyleSheet(f"color: {COLORS['text_dim']}; font-size: 11px;")
        lay.addWidget(note)
        return frame

    def _goto(self, index: int) -> None:
        self.stack.setCurrentIndex(index)
        for i, b in enumerate(self._nav_buttons):
            b.setChecked(i == index)

    def _build_log(self) -> QFrame:
        frame = QFrame()
        frame.setObjectName("logdock")
        lay = QVBoxLayout(frame)
        lay.setContentsMargins(10, 8, 10, 8)
        cap = QLabel("ЖУРНАЛ")
        cap.setObjectName("kicker")
        lay.addWidget(cap)
        self.log = QPlainTextEdit()
        self.log.setReadOnly(True)
        self.log.setMaximumHeight(140)
        font = QFont("Consolas", 10)
        self.log.setFont(font)
        lay.addWidget(self.log)
        self.progress = QProgressBar()
        self.progress.setVisible(False)
        self.progress.setTextVisible(False)
        lay.addWidget(self.progress)
        return frame

    def _log(self, msg: str) -> None:
        self.log.appendPlainText(msg)
        self.log.verticalScrollBar().setValue(self.log.verticalScrollBar().maximum())

    def _refresh_status(self) -> None:
        rep = paths.find_repak()
        game = paths.find_game_dir()
        bits = []
        if rep:
            bits.append(f"repak: {rep.name}")
        else:
            bits.append("repak: НЕ НАЙДЕН")
        bits.append("каталог игры найден" if game else "каталог игры не указан")
        self._status.setText("  ·  ".join(bits))

    def _aes(self) -> str:
        return self.aes_edit.text().strip()

    def _set_busy(self, busy: bool) -> None:
        self._busy = busy
        if busy:
            self.progress.setVisible(True)
            self.progress.setRange(0, 0)
        else:
            self.progress.setRange(0, 1)
            self.progress.setValue(1)
            self.progress.reset()
            self.progress.setVisible(False)

    # ----- pages -----

    def _page_unpack(self) -> QWidget:
        w = QWidget()
        l = QVBoxLayout(w)
        l.addWidget(QLabel("Распаковать один .pak или все архивы из папки."))
        row = QHBoxLayout()
        self.unpack_path = QLineEdit()
        self.unpack_path.setPlaceholderText("Файл .pak или папка")
        browse = _btn("ФАЙЛ")
        browse.clicked.connect(self._browse_unpack)
        browse_dir = _btn("ПАПКА")
        browse_dir.clicked.connect(self._browse_unpack_dir)
        row.addWidget(self.unpack_path, 1)
        row.addWidget(browse)
        row.addWidget(browse_dir)
        l.addLayout(row)

        self.unpack_recursive = QCheckBox("включая подпапки")
        l.addWidget(self.unpack_recursive)

        out_row = QHBoxLayout()
        self.unpack_out = QLineEdit(str(paths.default_output_dir() / "unpackedfiles"))
        out_row.addWidget(QLabel("Куда:"))
        out_row.addWidget(self.unpack_out, 1)
        l.addLayout(out_row)

        go = _btn("РАСПАКОВАТЬ", primary=True)
        go.clicked.connect(self._do_unpack)
        l.addWidget(go, alignment=Qt.AlignmentFlag.AlignLeft)
        l.addStretch(1)
        return w

    def _page_pack(self) -> QWidget:
        w = QWidget()
        l = QVBoxLayout(w)
        l.addWidget(QLabel("Собрать папку мода в .pak. В корне папки должна быть структура Content/…"))
        row = QHBoxLayout()
        self.pack_dir = QLineEdit()
        self.pack_dir.setPlaceholderText("Папка мода")
        browse = _btn("ОБЗОР")
        browse.clicked.connect(self._browse_pack_dir)
        row.addWidget(self.pack_dir, 1)
        row.addWidget(browse)
        l.addLayout(row)

        name_row = QHBoxLayout()
        self.pack_name = QLineEdit("~mods_mymod_P")
        name_row.addWidget(QLabel("Имя:"))
        name_row.addWidget(self.pack_name, 1)
        self.pack_ver = QComboBox()
        self.pack_ver.addItems(["V11", "V3", "V8B"])
        name_row.addWidget(self.pack_ver)
        l.addLayout(name_row)

        self.pack_out = QLineEdit(str(paths.default_output_dir() / "packedfiles"))
        l.addWidget(self.pack_out)

        go = _btn("ЗАПАКОВАТЬ", primary=True)
        go.clicked.connect(self._do_pack)
        l.addWidget(go, alignment=Qt.AlignmentFlag.AlignLeft)
        l.addStretch(1)
        return w

    def _page_merge(self) -> QWidget:
        w = QWidget()
        l = QVBoxLayout(w)
        l.addWidget(
            QLabel(
                "Добавьте файлы или укажите папку с модами. Совместимые файлы соберутся сами. "
                "При конфликте откроется редактор расхождений."
            )
        )
        self.merge_list = DropList()
        l.addWidget(self.merge_list, 1)
        self.merge_recursive = QCheckBox("при добавлении папки — включая подпапки")
        l.addWidget(self.merge_recursive)
        btns = QHBoxLayout()
        add = _btn("ДОБАВИТЬ PAK")
        add.clicked.connect(self._browse_merge)
        add_dir = _btn("ПАПКА")
        add_dir.clicked.connect(self._browse_merge_dir)
        rm = _btn("УБРАТЬ")
        rm.setObjectName("danger")
        rm.clicked.connect(self._remove_merge)
        up = _btn("ВЫШЕ")
        down = _btn("НИЖЕ")
        up.clicked.connect(lambda: self._move_merge(-1))
        down.clicked.connect(lambda: self._move_merge(1))
        btns.addWidget(add)
        btns.addWidget(add_dir)
        btns.addWidget(rm)
        btns.addWidget(up)
        btns.addWidget(down)
        btns.addStretch(1)
        l.addLayout(btns)

        name_row = QHBoxLayout()
        self.merge_name = QLineEdit("~mods_merged_P")
        name_row.addWidget(QLabel("Имя сборки:"))
        name_row.addWidget(self.merge_name, 1)
        l.addLayout(name_row)

        go = _btn("СЛИТЬ В ОДИН PAK", primary=True)
        go.clicked.connect(self._do_merge)
        l.addWidget(go, alignment=Qt.AlignmentFlag.AlignLeft)
        return w

    def _page_inspect(self) -> QWidget:
        w = QWidget()
        l = QVBoxLayout(w)
        row = QHBoxLayout()
        self.inspect_path = QLineEdit()
        browse = _btn("ОБЗОР")
        browse.clicked.connect(self._browse_inspect)
        info = _btn("INFO")
        listing = _btn("СПИСОК ФАЙЛОВ")
        info.clicked.connect(self._do_info)
        listing.clicked.connect(self._do_list)
        row.addWidget(self.inspect_path, 1)
        row.addWidget(browse)
        row.addWidget(info)
        row.addWidget(listing)
        l.addLayout(row)
        self.inspect_view = QPlainTextEdit()
        self.inspect_view.setReadOnly(True)
        self.inspect_view.setFont(QFont("Consolas", 10))
        l.addWidget(self.inspect_view, 1)
        return w

    def _page_settings(self) -> QWidget:
        w = QWidget()
        l = QVBoxLayout(w)
        l.addWidget(QLabel("Инструменты и пути. AES нужен только для зашифрованной ванили."))

        self.aes_edit = QLineEdit()
        self.aes_edit.setEchoMode(QLineEdit.EchoMode.Password)
        self.aes_edit.setPlaceholderText("AES-256 hex, с 0x или без  ·  для модов оставьте пустым")
        show = QCheckBox("Показать ключ")
        show.toggled.connect(
            lambda on: self.aes_edit.setEchoMode(
                QLineEdit.EchoMode.Normal if on else QLineEdit.EchoMode.Password
            )
        )
        l.addWidget(QLabel("AES-256"))
        l.addWidget(self.aes_edit)
        l.addWidget(show)

        self.game_dir_edit = QLineEdit(self._cfg.get("game_dir", ""))
        if not self.game_dir_edit.text():
            g = paths.find_game_dir()
            if g:
                self.game_dir_edit.setText(str(g))
        gbtn = _btn("ПАПКА ИГРЫ")
        gbtn.clicked.connect(self._browse_game)
        grow = QHBoxLayout()
        grow.addWidget(self.game_dir_edit, 1)
        grow.addWidget(gbtn)
        l.addLayout(grow)

        self.repak_edit = QLineEdit(self._cfg.get("repak_path", ""))
        r = paths.find_repak()
        if r and not self.repak_edit.text():
            self.repak_edit.setText(str(r))
        rbtn = _btn("REPAK.EXE")
        rbtn.clicked.connect(self._browse_repak)
        rrow = QHBoxLayout()
        rrow.addWidget(self.repak_edit, 1)
        rrow.addWidget(rbtn)
        l.addLayout(rrow)

        save = _btn("СОХРАНИТЬ", primary=True)
        save.clicked.connect(self._save_settings)
        l.addWidget(save, alignment=Qt.AlignmentFlag.AlignLeft)
        l.addStretch(1)

        # AES field lives on settings page but unpack needs it — keep a shared widget.
        # Other pages read self.aes_edit.
        return w

    # ----- actions -----

    def _browse_unpack(self) -> None:
        start = str(paths.paks_dir() or Path.home())
        fn, _ = QFileDialog.getOpenFileName(self, "Pak", start, "Pak (*.pak)")
        if fn:
            self.unpack_path.setText(fn)

    def _browse_unpack_dir(self) -> None:
        start = str(paths.paks_dir() or Path.home())
        d = QFileDialog.getExistingDirectory(self, "Папка с архивами", start)
        if d:
            self.unpack_path.setText(d)

    def _browse_pack_dir(self) -> None:
        d = QFileDialog.getExistingDirectory(self, "Папка мода")
        if d:
            self.pack_dir.setText(d)

    def _browse_inspect(self) -> None:
        fn, _ = QFileDialog.getOpenFileName(self, "Pak", str(Path.home()), "Pak (*.pak)")
        if fn:
            self.inspect_path.setText(fn)

    def _browse_merge(self) -> None:
        files, _ = QFileDialog.getOpenFileNames(self, "Моды", str(Path.home()), "Pak (*.pak)")
        for fn in files:
            self.merge_list.add_pak(Path(fn))

    def _browse_merge_dir(self) -> None:
        d = QFileDialog.getExistingDirectory(self, "Папка с модами")
        if d:
            self._add_paks_from(Path(d))

    def _add_paks_from(self, source: Path) -> int:
        recursive = self.merge_recursive.isChecked()
        paks = paths.collect_paks(source, recursive=recursive)
        if not paks:
            QMessageBox.information(self, APP_NAME, "В указанном месте нет .pak файлов.")
            return 0
        added = 0
        for pak in paks:
            before = self.merge_list.count()
            self.merge_list.add_pak(pak)
            if self.merge_list.count() > before:
                added += 1
        self._log(f"Добавлено архивов: {added} из {source}")
        return added

    def _browse_game(self) -> None:
        d = QFileDialog.getExistingDirectory(self, "Корень игры")
        if d:
            self.game_dir_edit.setText(d)

    def _browse_repak(self) -> None:
        fn, _ = QFileDialog.getOpenFileName(self, "repak", str(Path.home()), "Executable (*.exe);;All (*.*)")
        if fn:
            self.repak_edit.setText(fn)

    def _save_settings(self) -> None:
        self._cfg["game_dir"] = self.game_dir_edit.text().strip()
        self._cfg["repak_path"] = self.repak_edit.text().strip()
        self._cfg["output_dir"] = str(paths.default_output_dir())
        paths.save_config(self._cfg)
        self._refresh_status()
        self._log("Настройки сохранены.")
        QMessageBox.information(self, APP_NAME, "Сохранено.")

    def _remove_merge(self) -> None:
        for item in self.merge_list.selectedItems():
            self.merge_list.takeItem(self.merge_list.row(item))

    def _move_merge(self, delta: int) -> None:
        row = self.merge_list.currentRow()
        nxt = row + delta
        if row < 0 or nxt < 0 or nxt >= self.merge_list.count():
            return
        item = self.merge_list.takeItem(row)
        self.merge_list.insertItem(nxt, item)
        self.merge_list.setCurrentRow(nxt)

    def _do_unpack(self) -> None:
        if self._busy:
            return
        source = Path(self.unpack_path.text().strip())
        if not source.exists():
            QMessageBox.warning(self, APP_NAME, "Укажите существующий .pak или папку")
            return
        recursive = self.unpack_recursive.isChecked()
        paks = paths.collect_paks(source, recursive=recursive)
        if not paks:
            QMessageBox.warning(self, APP_NAME, "В указанном месте нет .pak файлов")
            return
        dest_root = Path(self.unpack_out.text().strip())
        if len(paks) > 1:
            answer = QMessageBox.question(
                self,
                APP_NAME,
                f"Найдено архивов: {len(paks)}.\nРаспаковать все в\n{dest_root} ?",
            )
            if answer != QMessageBox.StandardButton.Yes:
                return

        self._set_busy(True)
        self._log(f"Unpack {len(paks)} → {dest_root}")

        def work(*, on_line):
            last = dest_root
            for i, pak in enumerate(paks, 1):
                dest = paths.unpack_dest(dest_root, source, pak)
                on_line(f"[{i}/{len(paks)}] {pak.name} → {dest}")
                repak.unpack(pak, dest, aes_key=self._aes(), on_line=on_line)
                last = dest
            return last

        start_task(
            self,
            work,
            on_line=self._log,
            on_ok=lambda last: self._done(
                True,
                f"Готово ({len(paks)}):\n{last if len(paks) == 1 else dest_root}",
            ),
            on_fail=lambda e: self._done(False, e),
        )

    def _do_pack(self) -> None:
        if self._busy:
            return
        src = Path(self.pack_dir.text().strip())
        if not src.exists():
            QMessageBox.warning(self, APP_NAME, "Укажите папку мода")
            return
        name = self.pack_name.text().strip()
        if not name.endswith(".pak"):
            name += ".pak"
        dest = Path(self.pack_out.text().strip()) / name
        ver = self.pack_ver.currentText()
        self._set_busy(True)
        self._log(f"Pack → {dest.name} ({ver})")

        def work(*, on_line):
            return repak.pack(src, dest, version=ver, on_line=on_line)

        start_task(
            self,
            work,
            on_line=self._log,
            on_ok=lambda _r: self._done(True, f"Собран:\n{dest}"),
            on_fail=lambda e: self._done(False, e),
        )

    def _do_info(self) -> None:
        self._inspect_cmd("info")

    def _do_list(self) -> None:
        self._inspect_cmd("list")

    def _inspect_cmd(self, kind: str) -> None:
        pak = Path(self.inspect_path.text().strip())
        if not pak.exists():
            QMessageBox.warning(self, APP_NAME, "Укажите .pak")
            return
        self._set_busy(True)

        def work(*, on_line):
            if kind == "info":
                return repak.info(pak, aes_key=self._aes(), on_line=on_line)
            return "\n".join(repak.list_files(pak, aes_key=self._aes(), on_line=on_line))

        def ok(text):
            self.inspect_view.setPlainText(str(text))
            self._done(True, None)

        start_task(self, work, on_line=self._log, on_ok=ok, on_fail=lambda e: self._done(False, e))

    def _do_merge(self) -> None:
        if self._busy:
            return
        paks = self.merge_list.paths()
        if len(paks) < 2:
            QMessageBox.warning(self, APP_NAME, "Добавьте хотя бы два .pak")
            return
        name = self.merge_name.text().strip()
        if not name.endswith(".pak"):
            name += ".pak"
        dest = paths.default_output_dir() / "packedfiles" / name
        self._set_busy(True)
        self._log(f"Merge {len(paks)} paks → {dest.name}")

        # Unpack+plan on worker, conflict UI on GUI, pack on worker.
        workdir = paths.default_output_dir() / "_merge_work"

        def work(*, on_line):
            if workdir.exists():
                import shutil

                shutil.rmtree(workdir, ignore_errors=True)
            workdir.mkdir(parents=True, exist_ok=True)
            unpacked = merge_mod.unpack_paks(
                paks, workdir / "unpacked", aes_key=self._aes(), on_line=on_line
            )
            staging = workdir / "staging"
            staging.mkdir(parents=True, exist_ok=True)
            plan = merge_mod.build_plan(unpacked, staging)
            merge_mod.apply_copies(plan)
            return {"plan": plan, "staging": staging, "dest": dest}

        def after_plan(payload):
            plan: merge_mod.MergePlan = payload["plan"]
            staging: Path = payload["staging"]
            dest_pak: Path = payload["dest"]
            if plan.conflicts:
                dlg = ConflictDialog(plan, self)
                if dlg.exec() != ConflictDialog.DialogCode.Accepted:
                    self._done(False, "Слияние отменено.")
                    return
                try:
                    merge_mod.apply_resolutions(plan)
                except Exception as exc:  # noqa: BLE001
                    self._done(False, str(exc))
                    return
            else:
                self._log("Конфликтов нет — собираю архив.")

            def pack_work(*, on_line):
                return repak.pack(staging, dest_pak, version="V11", on_line=on_line)

            start_task(
                self,
                pack_work,
                on_line=self._log,
                on_ok=lambda _r: self._done(True, f"Сборка готова:\n{dest_pak}"),
                on_fail=lambda e: self._done(False, e),
            )

        start_task(
            self,
            work,
            on_line=self._log,
            on_ok=after_plan,
            on_fail=lambda e: self._done(False, e),
        )

    def _done(self, ok: bool, message: str | None) -> None:
        self._set_busy(False)
        if message:
            prefix = "Успех: " if ok else "Ошибка: "
            self._log(prefix + message.replace("\n", " "))
        if ok:
            self._status.setText((message or "Готово").split("\n")[0])
        elif message:
            QMessageBox.critical(self, APP_NAME, message)
        self._refresh_status()

    def dragEnterEvent(self, event: QDragEnterEvent) -> None:
        if event.mimeData().hasUrls():
            event.acceptProposedAction()

    def dropEvent(self, event: QDropEvent) -> None:
        added = 0
        page = self.stack.currentIndex()
        for url in event.mimeData().urls():
            path = Path(url.toLocalFile())
            if not path.exists():
                continue
            if path.is_file() and path.suffix.lower() != ".pak":
                continue
            if page == 0 or path.is_file():
                self.unpack_path.setText(str(path))
            if path.is_file():
                self.inspect_path.setText(str(path))
            if page == 2 or path.is_file():
                recursive = self.merge_recursive.isChecked() if path.is_dir() else False
                for pak in paths.collect_paks(path, recursive=recursive):
                    before = self.merge_list.count()
                    self.merge_list.add_pak(pak)
                    if self.merge_list.count() > before:
                        added += 1
        event.acceptProposedAction()
        if added:
            self._log(f"Добавлены pak из drag-and-drop: {added}")
