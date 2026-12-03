"""
buat_ikon.py - Membuat semua ikon PNG untuk folder assets.
Jalankan sekali: python buat_ikon.py
"""
import os
import struct
import zlib

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
ASSETS_DIR = os.path.join(BASE_DIR, "assets")

T = (0, 0, 0, 0)
BLUE = (47, 125, 225, 255)
DARK_BLUE = (26, 95, 180, 255)
LIGHT_BLUE = (95, 168, 255, 255)
YELLOW = (255, 200, 87, 255)
DARK_YELLOW = (217, 154, 36, 255)
PAPER = (232, 238, 247, 255)
GRAY = (142, 163, 192, 255)
RED = (217, 83, 79, 255)
DARK_RED = (170, 55, 52, 255)


def save_png(path, w, h, rows):
    raw = bytearray()
    for row in rows:
        raw.append(0)
        for px in row:
            raw += bytes(px)

    def chunk(tag, data):
        body = tag + data
        return struct.pack(">I", len(data)) + body + struct.pack(">I", zlib.crc32(body) & 0xFFFFFFFF)

    header = struct.pack(">IIBBBBB", w, h, 8, 6, 0, 0, 0)
    png = (b"\x89PNG\r\n\x1a\n"
           + chunk(b"IHDR", header)
           + chunk(b"IDAT", zlib.compress(bytes(raw), 9))
           + chunk(b"IEND", b""))
    with open(path, "wb") as f:
        f.write(png)


class Canvas:
    def __init__(self, w, h):
        self.w, self.h = w, h
        self.px = [[T] * w for _ in range(h)]

    def _set(self, x, y, color):
        if 0 <= x < self.w and 0 <= y < self.h:
            self.px[y][x] = color

    def rect(self, x0, y0, x1, y1, color):
        for y in range(y0, y1):
            for x in range(x0, x1):
                self._set(x, y, color)

    def ellipse(self, cx, cy, rx, ry, color):
        for y in range(cy - ry, cy + ry + 1):
            for x in range(cx - rx, cx + rx + 1):
                if ((x - cx) / rx) ** 2 + ((y - cy) / ry) ** 2 <= 1:
                    self._set(x, y, color)

    def ring(self, cx, cy, r_out, r_in, color):
        for y in range(cy - r_out, cy + r_out + 1):
            for x in range(cx - r_out, cx + r_out + 1):
                d = (x - cx) ** 2 + (y - cy) ** 2
                if r_in ** 2 <= d <= r_out ** 2:
                    self._set(x, y, color)

    def triangle(self, p1, p2, p3, color):
        def edge(ax, ay, bx, by, px, py):
            return (px - bx) * (ay - by) - (ax - bx) * (py - by)

        xs = [p1[0], p2[0], p3[0]]
        ys = [p1[1], p2[1], p3[1]]
        for y in range(min(ys), max(ys) + 1):
            for x in range(min(xs), max(xs) + 1):
                d1 = edge(p1[0], p1[1], p2[0], p2[1], x, y)
                d2 = edge(p2[0], p2[1], p3[0], p3[1], x, y)
                d3 = edge(p3[0], p3[1], p1[0], p1[1], x, y)
                has_neg = d1 < 0 or d2 < 0 or d3 < 0
                has_pos = d1 > 0 or d2 > 0 or d3 > 0
                if not (has_neg and has_pos):
                    self._set(x, y, color)

    def save(self, path):
        save_png(path, self.w, self.h, self.px)


# ---------- Ikon utama ----------
def icon_logo():
    c = Canvas(48, 48)
    c.ellipse(24, 34, 18, 6, DARK_BLUE)
    c.rect(6, 14, 42, 34, BLUE)
    c.ellipse(24, 34, 18, 6, DARK_BLUE)
    c.ellipse(24, 14, 18, 6, LIGHT_BLUE)
    c.rect(6, 22, 42, 24, DARK_BLUE)
    return c


def icon_folder():
    c = Canvas(64, 64)
    c.rect(4, 12, 28, 22, DARK_YELLOW)
    c.rect(4, 18, 60, 54, DARK_YELLOW)
    c.rect(4, 26, 60, 54, YELLOW)
    return c


def icon_file():
    c = Canvas(64, 64)
    c.rect(12, 4, 52, 60, PAPER)
    c.rect(12, 4, 52, 12, BLUE)
    c.rect(20, 22, 44, 25, GRAY)
    c.rect(20, 32, 44, 35, GRAY)
    c.rect(20, 42, 36, 45, GRAY)
    return c


# ---------- Ikon tombol (32x32) ----------
def icon_format():
    c = Canvas(32, 32)
    c.rect(3, 8, 29, 25, BLUE)
    c.rect(3, 8, 29, 12, LIGHT_BLUE)
    c.rect(6, 17, 12, 20, PAPER)
    c.ellipse(24, 21, 2, 2, PAPER)
    return c


def icon_list():
    c = Canvas(32, 32)
    for y in (8, 15, 22):
        c.rect(5, y, 9, y + 3, BLUE)
        c.rect(12, y, 27, y + 3, GRAY)
    return c


def icon_delete():
    c = Canvas(32, 32)
    c.rect(12, 4, 20, 8, RED)
    c.rect(6, 8, 26, 11, RED)
    c.rect(8, 12, 24, 28, DARK_RED)
    c.rect(12, 15, 14, 25, PAPER)
    c.rect(18, 15, 20, 25, PAPER)
    return c


def icon_copy():
    c = Canvas(32, 32)
    c.rect(4, 4, 21, 24, GRAY)
    c.rect(10, 8, 28, 28, BLUE)
    c.rect(13, 13, 25, 15, PAPER)
    c.rect(13, 19, 25, 21, PAPER)
    return c


def icon_move():
    c = Canvas(32, 32)
    c.rect(4, 14, 19, 19, BLUE)
    c.triangle((29, 16), (17, 6), (17, 26), BLUE)
    return c


def icon_info():
    c = Canvas(32, 32)
    c.ellipse(16, 16, 13, 13, BLUE)
    c.rect(15, 8, 17, 10, PAPER)
    c.rect(15, 13, 17, 24, PAPER)
    return c


def icon_refresh():
    c = Canvas(32, 32)
    c.ring(16, 16, 12, 8, BLUE)
    c.rect(16, 0, 32, 14, T)
    c.triangle((18, 2), (26, 6), (18, 10), BLUE)
    return c


if __name__ == "__main__":
    os.makedirs(ASSETS_DIR, exist_ok=True)
    icons = {
        "logo.png": icon_logo(),
        "folder.png": icon_folder(),
        "file.png": icon_file(),
        "format.png": icon_format(),
        "list.png": icon_list(),
        "delete.png": icon_delete(),
        "copy.png": icon_copy(),
        "move.png": icon_move(),
        "info.png": icon_info(),
        "refresh.png": icon_refresh(),
    }
    for name, canvas in icons.items():
        path = os.path.join(ASSETS_DIR, name)
        canvas.save(path)
        print(f"Dibuat: {path} ({canvas.w}x{canvas.h})")
    print("Selesai.")