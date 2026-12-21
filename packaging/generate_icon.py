"""Generate the multi-resolution Windows .ico icon for MolSivDesigner using PySide6."""

from __future__ import annotations

import os
import struct
from pathlib import Path

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PySide6.QtCore import QBuffer, QIODevice, QPointF, QRectF, Qt
from PySide6.QtGui import (
    QBrush,
    QColor,
    QGuiApplication,
    QImage,
    QLinearGradient,
    QPainter,
    QPainterPath,
    QPen,
)

SIZES = (16, 24, 32, 48, 64, 128, 256)


def render_icon_png(size: int) -> bytes:
    """Render a crisp vector MolSivDesigner icon at the requested square pixel size as PNG bytes."""
    img = QImage(size, size, QImage.Format.Format_ARGB32)
    img.fill(Qt.GlobalColor.transparent)

    painter = QPainter(img)
    painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)
    painter.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform, True)

    margin = size * 0.06
    rect = QRectF(margin, margin, size - 2 * margin, size - 2 * margin)
    radius = size * 0.22

    # Indigo gradient rounded square matching the app's brand badge (#4f46e5 -> #3730a3)
    bg_grad = QLinearGradient(rect.topLeft(), rect.bottomRight())
    bg_grad.setColorAt(0.0, QColor("#6366f1"))
    bg_grad.setColorAt(0.55, QColor("#4f46e5"))
    bg_grad.setColorAt(1.0, QColor("#312e81"))

    bg_path = QPainterPath()
    bg_path.addRoundedRect(rect, radius, radius)
    painter.fillPath(bg_path, QBrush(bg_grad))

    # Subtle glossy inner border
    border_pen = QPen(QColor(255, 255, 255, 55), max(1.0, size * 0.025))
    painter.setPen(border_pen)
    painter.drawPath(bg_path)

    # Stylized molecular sieve vessel / diamond emblem in crisp white & cyan accent
    cx = size * 0.5
    cy = size * 0.5

    # Outer diamond outline (brand mark ◆)
    d_r = size * 0.30
    diamond = QPainterPath()
    diamond.moveTo(QPointF(cx, cy - d_r))
    diamond.lineTo(QPointF(cx + d_r, cy))
    diamond.lineTo(QPointF(cx, cy + d_r))
    diamond.lineTo(QPointF(cx - d_r, cy))
    diamond.closeSubpath()

    diamond_grad = QLinearGradient(QPointF(cx, cy - d_r), QPointF(cx, cy + d_r))
    diamond_grad.setColorAt(0.0, QColor("#ffffff"))
    diamond_grad.setColorAt(1.0, QColor("#c7d2fe"))
    painter.fillPath(diamond, QBrush(diamond_grad))

    # Inner molecular sieve pore dots (3x3 lattice inside diamond, visible at >= 24px)
    if size >= 24:
        dot_color = QColor("#3730a3")
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(QBrush(dot_color))
        step = size * 0.095
        dot_r = max(1.1, size * 0.032)
        offsets = [
            (0, -step),
            (-step, 0),
            (0, 0),
            (step, 0),
            (0, step),
        ]
        for dx, dy in offsets:
            painter.drawEllipse(QPointF(cx + dx, cy + dy), dot_r, dot_r)

        # Highlight center cyan water-capture molecule dot
        painter.setBrush(QBrush(QColor("#06b6d4")))
        painter.drawEllipse(QPointF(cx, cy), dot_r * 1.15, dot_r * 1.15)

    painter.end()

    buf = QBuffer()
    buf.open(QIODevice.OpenModeFlag.WriteOnly)
    img.save(buf, "PNG")
    return bytes(buf.data())


def build_ico(output_path: Path) -> None:
    """Pack multiple PNG-encoded icon sizes into a standard Windows .ico file."""
    png_entries = [(s, render_icon_png(s)) for s in SIZES]

    # ICONDIR header: reserved (2B), type=1 (2B), count (2B)
    header = struct.pack("<HHH", 0, 1, len(png_entries))
    directory = bytearray()
    image_data = bytearray()

    offset = 6 + 16 * len(png_entries)
    for size, data in png_entries:
        dim = 0 if size >= 256 else size
        # ICONDIRENTRY: width, height, colorCount, reserved, planes, bitCount, bytesInRes, imageOffset
        entry = struct.pack("<BBBBHHII", dim, dim, 0, 0, 1, 32, len(data), offset)
        directory.extend(entry)
        image_data.extend(data)
        offset += len(data)

    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_bytes(header + directory + image_data)


def build_iconset(iconset_dir: Path) -> None:
    """Export standard macOS .iconset PNG files for conversion via `iconutil -c icns`."""
    iconset_dir.mkdir(parents=True, exist_ok=True)
    iconset_specs = [
        ("icon_16x16.png", 16),
        ("icon_16x16@2x.png", 32),
        ("icon_32x32.png", 32),
        ("icon_32x32@2x.png", 64),
        ("icon_128x128.png", 128),
        ("icon_128x128@2x.png", 256),
        ("icon_256x256.png", 256),
        ("icon_256x256@2x.png", 512),
        ("icon_512x512.png", 512),
        ("icon_512x512@2x.png", 1024),
    ]
    for filename, px in iconset_specs:
        (iconset_dir / filename).write_bytes(render_icon_png(px))


def main() -> int:
    import sys

    _app = QGuiApplication([])
    repo_root = Path(__file__).resolve().parents[1]
    ico_path = repo_root / "assets" / "molsiv_designer.ico"
    build_ico(ico_path)
    print(f"Generated icon: {ico_path} ({ico_path.stat().st_size:,} bytes)")

    if "--iconset" in sys.argv[1:]:
        iconset_dir = repo_root / "assets" / "molsiv_designer.iconset"
        build_iconset(iconset_dir)
        print(f"Generated macOS iconset: {iconset_dir}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
