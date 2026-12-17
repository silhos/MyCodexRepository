from PySide6.QtGui import QImage, QPainter, QColor, QPen
from PySide6.QtCore import Qt

image = QImage(256, 256, QImage.Format_ARGB32)
image.fill(Qt.transparent)
p = QPainter(image)
p.setRenderHint(QPainter.Antialiasing)
p.setBrush(QColor("#464ee0"))
p.setPen(Qt.NoPen)
p.drawRoundedRect(0, 0, 256, 256, 70, 70)
p.setPen(QPen(Qt.white, 20, Qt.SolidLine, Qt.RoundCap))
for x, h in enumerate([20, 54, 82, 42, 16]):
    p.drawLine(56 + x * 36, 128 - h, 56 + x * 36, 128 + h)
p.end()
assert image.save("app.ico")
