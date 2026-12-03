"""
operations.py - Perintah VFS dalam bentuk fungsi yang mudah dipanggil.
Dipakai oleh main.py dan nanti oleh GUI.
"""
from vfs.core import VFSError


def _fmt(n):
    if n >= 1024 * 1024:
        return f"{n / 1024 / 1024:.2f} MB"
    if n >= 1024:
        return f"{n / 1024:.1f} KB"
    return f"{n} B"


def cmd_format(vfs):
    vfs.format()
    return "Disk baru berhasil dibuat (10 MB) dan diformat."


def cmd_mkdir(vfs, path):
    vfs.mkdir(path)
    return f"Folder dibuat: {path}"


def cmd_create(vfs, path):
    vfs.create(path, b"")
    return f"File kosong dibuat: {path}"


def cmd_write(vfs, path, text):
    # Kalau file belum ada, otomatis dibuat dulu
    try:
        vfs.write(path, text)
    except VFSError:
        vfs.create(path, text)
    return f"Berhasil menulis {len(text.encode('utf-8'))} byte ke {path}"


def cmd_read(vfs, path):
    return vfs.read(path).decode("utf-8", errors="replace")


def cmd_ls(vfs, path="/"):
    items = vfs.ls(path)
    if not items:
        return "(folder kosong)"
    lines = [f"{'Nama':<24}{'Tipe':<6}{'Ukuran':>12}{'Inode':>8}"]
    for it in items:
        name = it["name"] + ("/" if it["type"] == "dir" else "")
        size = "-" if it["type"] == "dir" else f"{it['size']} B"
        lines.append(f"{name:<24}{it['type']:<6}{size:>12}{it['inode']:>8}")
    return "\n".join(lines)


def cmd_delete(vfs, path):
    vfs.delete(path)
    return f"Dihapus: {path}"


def cmd_copy(vfs, src, dst):
    vfs.copy(src, dst)
    return f"Disalin: {src} -> {dst}"


def cmd_move(vfs, src, dst):
    vfs.move(src, dst)
    return f"Dipindah: {src} -> {dst}"


def cmd_info(vfs):
    i = vfs.info()
    return "\n".join([
        f"Ukuran blok    : {i['block_size']} B",
        f"Kapasitas data : {_fmt(i['total_bytes'])}",
        f"Terpakai       : {_fmt(i['used_bytes'])}",
        f"Kosong         : {_fmt(i['free_bytes'])}",
        f"Inode total    : {i['total_inode']}",
        f"Inode terpakai : {i['used_inode']}",
        f"Inode kosong   : {i['free_inode']}",
    ])