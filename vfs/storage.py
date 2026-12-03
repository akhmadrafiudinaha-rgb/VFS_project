import json
from pathlib import Path


# ==========================================
# 1. KONFIGURASI DISK VFS
# ==========================================

UKURAN_DISK = 10 * 1024 * 1024  # 10 MiB
UKURAN_BLOK = 512               # 512 byte
UKURAN_SUPERBLOCK = 512         # 512 byte

UKURAN_INODE = 128              # 128 byte
MAX_INODE = 100                 # 100 inode

AWAL_TABEL_INODE = UKURAN_SUPERBLOCK

UKURAN_TABEL_INODE = (
    UKURAN_INODE * MAX_INODE
)

AWAL_DATA = (
    AWAL_TABEL_INODE + UKURAN_TABEL_INODE
)

TOTAL_BLOK_DATA = (
    UKURAN_DISK - AWAL_DATA
) // UKURAN_BLOK

MAGIC = "VFS1"
VERSI_VFS = 1

# Lokasi disk.vfs di folder utama proyek
FOLDER_PROYEK = Path(__file__).resolve().parent.parent
NAMA_FILE = FOLDER_PROYEK / "disk.vfs"


# ==========================================
# 2. MEMBUAT SUPERBLOCK
# ==========================================

def buat_superblock():

    data = {
        "magic": MAGIC,
        "versi": VERSI_VFS,
        "ukuran_disk": UKURAN_DISK,
        "ukuran_blok": UKURAN_BLOK,
        "ukuran_inode": UKURAN_INODE,
        "max_inode": MAX_INODE,
        "awal_tabel_inode": AWAL_TABEL_INODE,
        "awal_data": AWAL_DATA,
        "total_blok_data": TOTAL_BLOK_DATA
    }

    teks = json.dumps(data).encode("utf-8")

    if len(teks) > UKURAN_SUPERBLOCK:
        raise ValueError("Superblock terlalu besar")

    return teks.ljust(UKURAN_SUPERBLOCK, b"\x00")


# ==========================================
# 3. FORMAT DISK
# ==========================================

def format_disk():

    with open(NAMA_FILE, "wb") as file:

        # Membuat disk berukuran 10 MiB
        file.truncate(UKURAN_DISK)

        # Menulis superblock
        file.seek(0)
        file.write(buat_superblock())

        # Membuat inode root
        root = "0|/|folder|0"

        inode_root = root.encode("utf-8")
        inode_root = inode_root.ljust(
            UKURAN_INODE, b"\x00"
        )

        # Menulis inode root
        file.seek(AWAL_TABEL_INODE)
        file.write(inode_root)

    return "Disk VFS berhasil diformat"


# ==========================================
# 4. MEMBACA SUPERBLOCK
# ==========================================

def baca_superblock():

    with open(NAMA_FILE, "rb") as file:

        file.seek(0)
        data = file.read(UKURAN_SUPERBLOCK)

    teks = data.rstrip(b"\x00").decode("utf-8")

    return json.loads(teks)


# ==========================================
# 5. MEMERIKSA VALIDITAS DISK
# ==========================================

def disk_valid():

    if not NAMA_FILE.exists():
        return False

    if NAMA_FILE.stat().st_size != UKURAN_DISK:
        return False

    try:
        superblock = baca_superblock()

        return (
            superblock.get("magic") == MAGIC
            and superblock.get("versi") == VERSI_VFS
            and superblock.get("ukuran_disk") == UKURAN_DISK
        )

    except (ValueError, OSError, json.JSONDecodeError):
        return False


# ==========================================
# 6. MEMBACA DATA BERDASARKAN POSISI BYTE
# ==========================================

def baca_data(posisi, ukuran):

    if posisi < 0 or ukuran < 0:
        raise ValueError("Posisi atau ukuran tidak valid")

    if posisi + ukuran > UKURAN_DISK:
        raise ValueError("Pembacaan melewati batas disk")

    with open(NAMA_FILE, "rb") as file:

        file.seek(posisi)
        return file.read(ukuran)


# ==========================================
# 7. MENULIS DATA BERDASARKAN POSISI BYTE
# ==========================================

def tulis_data(posisi, data):

    if posisi < 0:
        raise ValueError("Posisi tidak valid")

    if posisi + len(data) > UKURAN_DISK:
        raise ValueError("Penulisan melewati batas disk")

    with open(NAMA_FILE, "r+b") as file:

        file.seek(posisi)
        file.write(data)


# ==========================================
# 8. INFORMASI DISK
# ==========================================

def informasi_disk():

    return {
        "nama_disk": NAMA_FILE.name,
        "kapasitas": UKURAN_DISK,
        "ukuran_blok": UKURAN_BLOK,
        "ukuran_inode": UKURAN_INODE,
        "max_inode": MAX_INODE,
        "awal_data": AWAL_DATA,
        "total_blok_data": TOTAL_BLOK_DATA
    }