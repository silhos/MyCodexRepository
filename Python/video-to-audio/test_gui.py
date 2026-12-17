import tempfile
import shutil
from time import monotonic
from unittest.mock import patch
import main
from main import QApplication, Window, Path, T, QUrl
from PySide6.QtCore import QMimeData, QPointF, Qt
from PySide6.QtGui import QDropEvent

app = QApplication([])
app.setStyle("Fusion")
app.setStyleSheet(Path("styles.qss").read_text())
source = next(main.INPUT.glob("*.mp4"))


def wait():
    limit = monotonic() + 60
    peak = 0
    while w.pending:
        app.processEvents()
        peak = max(peak, w.pool.activeThreadCount())
        assert monotonic() < limit
    print("workers", peak, [v[0] for v in w.jobs.values()])
    return peak


with tempfile.TemporaryDirectory() as folder:
    root = Path(folder)
    main.INPUT = root / "input"
    main.OUTPUT = root / "output"
    original = main.convert
    main.convert = lambda p, report: original(p, report, main.OUTPUT)
    w = Window()
    print(w.size(), w.screen().devicePixelRatio())
    bad = root / "bad.mp4"
    bad.write_bytes(b"bad")
    files = []
    for name in ("a", "b", "c"):
        (root / name).mkdir()
        files.append(Path(shutil.copy(source, root / name / "\u6e2c\u8a66 01.mp4")))
    with patch.object(main.QFileDialog, "getOpenFileNames", return_value=([str(bad), str(files[0])], "")):
        w.browse.click()
    mime = QMimeData()
    mime.setUrls([QUrl.fromLocalFile(str(f)) for f in files])
    w.dropEvent(QDropEvent(QPointF(), Qt.CopyAction, mime, Qt.LeftButton, Qt.NoModifier))
    assert len(w.paths) == 4
    w.start_btn.click()
    assert wait() == 4
    assert w.jobs[bad][0] == "failed" and w.jobs[bad][2]
    assert len(list(main.OUTPUT.glob("*.mp3"))) == 3
    shutil.copy(source, bad)
    w.retry.click()
    wait()
    assert all(j[0] == "ok" for j in w.jobs.values())
    assert len(list(main.OUTPUT.iterdir())) == 4
    w.table.selectRow(1)
    w.remove.click()
    assert len(w.paths) == 3
    w.clear.click()
    assert not w.paths and bad.exists()
    print("PASS")
