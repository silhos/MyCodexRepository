import sys
import json
from pathlib import Path
from functools import partial
from PySide6.QtCore import Qt, QThreadPool, Signal, QUrl, QTimer
from PySide6.QtGui import QIcon, QDesktopServices, QColor
from PySide6.QtWidgets import (
    QApplication, QWidget, QVBoxLayout, QHBoxLayout, QLabel, QPushButton,
    QTableWidget, QTableWidgetItem, QHeaderView, QFileDialog, QMessageBox,
    QAbstractItemView, QFrame, QSizePolicy
)
from convert import INPUT, OUTPUT, RES, convert

T = json.loads((RES / "zh.json").read_text(encoding="utf8"))


def label(text, name=""):
    return QLabel(text, objectName=name)


def row(parent):
    layout = QHBoxLayout()
    layout.setSpacing(12)
    parent.addLayout(layout)
    return layout


def button(layout, key, callback, name=""):
    widget = QPushButton(T[key], objectName=name)
    widget.setCursor(Qt.PointingHandCursor)
    widget.clicked.connect(callback)
    layout.addWidget(widget)
    return widget


def card(parent, stretch):
    frame = QFrame(objectName="card")
    parent.addWidget(frame, stretch)
    layout = QVBoxLayout(frame)
    layout.setContentsMargins(22, 20, 22, 20)
    layout.setSpacing(14)
    return layout


def size_text(size):
    for unit in ("B", "KB", "MB", "GB"):
        if size < 1000 or unit == "GB":
            return f"{size:.2f} {unit}"
        size /= 1000


class Window(QWidget):
    update_job = Signal(int, str, str)

    def __init__(self):
        super().__init__()
        self.setWindowTitle(T["title"])
        self.setWindowIcon(QIcon(str(RES / "app.ico")))
        self.pool = QThreadPool(self)
        self.pool.setMaxThreadCount(4)
        self.update_job.connect(self.receive)
        self.paths = []
        self.jobs = {}
        self.pending = 0
        self.setAcceptDrops(True)
        screen = self.screen()
        area = screen.availableGeometry()
        scale = screen.devicePixelRatio()
        self.resize(min(area.width(), max(1200, round(1920 / scale))),
                    min(area.height() - 42, max(760, round(1080 / scale))))
        self.move(area.center() - self.rect().center())

        base = QVBoxLayout(self)
        base.setContentsMargins(0, 0, 0, 0)
        base.setSpacing(0)
        bar = QFrame(objectName="bar")
        nav = QHBoxLayout(bar)
        nav.setContentsMargins(38, 12, 38, 12)
        logo = label("")
        logo.setPixmap(self.windowIcon().pixmap(40, 40))
        nav.addWidget(logo)
        nav.addWidget(label(T["title"], "heading"))
        nav.addStretch()
        nav.addWidget(label(T["batch"], "accent"))
        base.addWidget(bar)
        body = QVBoxLayout()
        base.addLayout(body, 1)
        body.setContentsMargins(40, 20, 40, 18)
        body.setSpacing(14)
        header = row(body)
        self.heading = label("", "title")
        header.addWidget(self.heading)
        header.addStretch()
        self.badge = label("", "badge")
        header.addWidget(self.badge)
        self.summary = label("", "muted")
        self.summary.setWordWrap(True)
        body.addWidget(self.summary)
        panels = row(body)
        body.setStretchFactor(panels, 1)
        left = card(panels, 7)
        tools = row(left)
        tools.addWidget(label(T["folder"], "bold"))
        self.count = label("", "muted")
        tools.addWidget(self.count)
        tools.addStretch()
        self.remove = button(tools, "remove", self.delete_rows)
        self.clear = button(tools, "clear", lambda: self.delete_rows(True))

        self.table = table = QTableWidget(0, 4)
        table.setHorizontalHeaderLabels([T[k] for k in ("file", "size", "stage", "status")])
        table.verticalHeader().hide()
        table.verticalHeader().setDefaultSectionSize(54)
        table.setSelectionBehavior(QAbstractItemView.SelectRows)
        table.setEditTriggers(QAbstractItemView.NoEditTriggers)
        table.setShowGrid(False)
        table.setWordWrap(False)
        table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        for col, width in ((1, 106), (3, 105)):
            table.horizontalHeader().setSectionResizeMode(col, QHeaderView.Fixed)
            table.setColumnWidth(col, width)
        table.itemSelectionChanged.connect(self.selection)
        table.cellDoubleClicked.connect(lambda i, c: self.details(i))
        left.addWidget(table, 1)
        self.drop = QFrame(objectName="drop")
        drop = QHBoxLayout(self.drop)
        drop.addWidget(label(T["drop"], "bold"))
        self.browse = button(drop, "browse", self.pick)
        left.addWidget(self.drop)
        actions = row(left)
        self.detail = button(actions, "details", self.details)
        actions.addStretch()
        self.retry = button(actions, "retry", lambda: self.start(True))
        self.start_btn = button(actions, "start", self.start, "primary")

        right = card(panels, 3)
        right.addWidget(label(T["audio"], "heading"))
        banner = QFrame(objectName="banner")
        banner_layout = QHBoxLayout(banner)
        banner_layout.setContentsMargins(18, 14, 18, 14)
        banner_layout.addWidget(label("MP3", "mp3"))
        banner_layout.addStretch()
        banner_layout.addWidget(label("320 kbps", "accent"))
        right.addWidget(banner)
        for key, value in [("codec", "libmp3lame"), ("frame", T["second"]),
                           ("kind", T["front"]), ("tag", "ID3v2.3")]:
            line = row(right)
            line.addWidget(label(T[key], "muted"))
            line.addStretch()
            line.addWidget(label(value, "bold"))
            right.addStretch()
        path = label(T["output"], "muted")
        path.setToolTip(str(OUTPUT))
        right.addWidget(path)
        button(right, "open", self.open_output)
        self.note = label(T["note"], "muted")
        self.note.setWordWrap(True)
        body.addWidget(self.note)
        self.refresh()
        try:
            INPUT.mkdir(exist_ok=True)
            OUTPUT.mkdir(exist_ok=True)
            self.add(sorted(INPUT.glob("*.mp4")))
        except OSError as exc:
            QTimer.singleShot(0, partial(self.alert, str(exc)))

    def alert(self, message):
        QMessageBox.warning(self, T["error"], message)

    def open_output(self):
        if not QDesktopServices.openUrl(QUrl.fromLocalFile(str(OUTPUT))):
            self.alert(str(OUTPUT))

    def pick(self):
        names, _ = QFileDialog.getOpenFileNames(self, T["browse"], str(INPUT), T["filter"])
        self.add(map(Path, names))

    def dragEnterEvent(self, event):
        if not self.pending and event.mimeData().hasUrls():
            event.acceptProposedAction()
            self.drop.setStyleSheet("QFrame#drop {background:#dcf5ef;border-color:#009981;}")

    def dragLeaveEvent(self, event):
        self.drop.setStyleSheet("")

    def dropEvent(self, event):
        self.drop.setStyleSheet("")
        if not self.pending:
            self.add(Path(url.toLocalFile()) for url in event.mimeData().urls())
            event.setDropAction(Qt.CopyAction)
            event.accept()

    def add(self, paths):
        seen = set(self.paths)
        skipped = 0
        for path in paths:
            try:
                path = path.resolve()
                if path in seen or path.suffix.lower() != ".mp4" or not path.is_file():
                    skipped += 1
                    continue
                size = path.stat().st_size
            except OSError:
                skipped += 1
                continue
            seen.add(path)
            i = len(self.paths)
            self.paths.append(path)
            self.jobs[path] = ["waiting", "", ""]
            self.table.insertRow(i)
            for col, text in enumerate((path.name, size_text(size), "—", T["waiting"])):
                item = QTableWidgetItem(text)
                item.setToolTip(str(path))
                self.table.setItem(i, col, item)
        self.refresh()
        if skipped:
            self.note.setText(T["skip"].format(skipped))

    def delete_rows(self, all_rows=False):
        if self.pending:
            return
        indices = range(len(self.paths)) if all_rows else [x.row() for x in self.table.selectionModel().selectedRows()]
        for i in sorted(indices, reverse=True):
            self.table.removeRow(i)
            del self.jobs[self.paths.pop(i)]
        self.refresh()

    def selection(self):
        selected = self.table.selectionModel().selectedRows()
        self.remove.setEnabled(bool(selected) and not self.pending)
        self.detail.setEnabled(any(self.jobs[self.paths[x.row()]][0] == "failed" for x in selected))

    def details(self, index=False):
        indices = [index] if type(index) is int else [x.row() for x in self.table.selectionModel().selectedRows()]
        for i in indices:
            path = self.paths[i]
            status, stage, error = self.jobs[path]
            if status == "failed":
                box = QMessageBox(self)
                box.setWindowTitle(T["details"])
                box.setTextFormat(Qt.PlainText)
                box.setText(f"{T['source']}\n{path}\n\n{T['reason']}　{T[stage]}\n\n{error}")
                box.exec()
                return

    def start(self, retry=False):
        if self.pending:
            return
        targets = [(i, p) for i, p in enumerate(self.paths)
                   if self.jobs[p][0] == ("failed" if retry else "waiting")]
        self.pending = len(targets)
        for i, path in targets:
            self.jobs[path] = ["waiting", "", ""]
            self.paint_row(i)
            self.pool.start(partial(self.work, i, path))
        self.refresh()

    # Workers only send signals. Row order remains fixed while the batch runs.
    def work(self, i, path):
        try:
            result = convert(path, lambda stage: self.update_job.emit(i, stage, ""))
            self.update_job.emit(i, "ok", str(result))
        except Exception as exc:
            self.update_job.emit(i, "failed", str(exc))

    def receive(self, i, event, data):
        job = self.jobs[self.paths[i]]
        if event in ("ok", "failed"):
            job[0], job[2] = event, data
            self.pending -= 1
        else:
            job[:] = ["processing", event, ""]
        self.paint_row(i)
        self.refresh()

    def paint_row(self, i):
        status, stage, data = self.jobs[self.paths[i]]
        item = self.table.item(i, 2)
        item.setText(Path(data).name if status == "ok" else T.get(stage, "—"))
        item.setToolTip(data or item.text())
        state = self.table.item(i, 3)
        state.setText(T[status])
        state.setForeground(QColor({"ok": "#007967", "failed": "#a12e35"}.get(status, "#414ad2")))

    def refresh(self):
        states = [v[0] for v in self.jobs.values()]
        n = len(states)
        wait, active, ok, fail = [states.count(k) for k in ("waiting", "processing", "ok", "failed")]
        busy = bool(self.pending)
        key = ("running" if busy else "input" if wait or not n else
               "partial" if fail and ok else "failed" if fail else "done")
        self.heading.setText(T[key])
        self.badge.setText(T["waiting" if key == "input" else key])
        self.count.setText(T["count"].format(n))
        self.summary.setText(T["hint"] if not busy and not (ok or fail)
                             else T["summary"].format(n, wait, active, ok, fail))
        self.note.setText(T["info" if fail else "note"])
        self.drop.setVisible(not busy)
        self.clear.setEnabled(bool(n) and not busy)
        self.detail.setVisible(bool(fail))
        self.retry.setVisible(bool(fail) and not busy)
        self.start_btn.setEnabled(bool(wait) and not busy)
        self.selection()

    def closeEvent(self, event):
        if self.pending:
            event.ignore()
            self.alert(T["busy"])
        else:
            self.pool.waitForDone()
            event.accept()


if __name__ == "__main__":
    app = QApplication(sys.argv)
    app.setStyle("Fusion")
    app.setStyleSheet((RES / "styles.qss").read_text(encoding="utf8"))
    window = Window()
    window.show()
    sys.exit(app.exec())
