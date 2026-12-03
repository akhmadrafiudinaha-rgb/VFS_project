"""
main.py - Menu terminal untuk Virtual File System.
Cara menjalankan: python main.py
"""
import os
import shlex

from vfs.core import VFS, VFSError
from vfs import operations as op
from vfs import sync as sync_mod

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DISK_PATH = os.path.join(BASE_DIR, "disk.vfs")
STATE_PATH = os.path.join(BASE_DIR, "sync_state.json")
SYNC_DIR = os.path.join(os.path.expanduser("~"), "Desktop", "VFS_Drive")

# Perintah yang mengubah isi VFS; setelahnya sinkronisasi otomatis jalan
MUTATING = {"format", "mkdir", "create", "write", "delete", "copy", "move"}

HELP = """
Perintah:
  format                  Buat disk baru (data lama hilang)
  mkdir <path>            Buat folder
  create <path>           Buat file kosong
  write <path> <teks>     Tulis teks ke file (dibuat jika belum ada)
  read <path>             Baca isi file
  ls [path]               Lihat isi folder
  delete <path>           Hapus file / folder
  copy <src> <dst>        Salin file
  move <src> <dst>        Pindah / ganti nama
  info                    Info disk
  sync                    Sinkronkan VFS dengan folder VFS_Drive
  help                    Tampilkan bantuan
  exit                    Keluar
"""


def usage(text):
    return f"Pemakaian: {text}"


def run_sync(vfs, show_done=False):
    try:
        messages = sync_mod.sync_once(vfs, SYNC_DIR, STATE_PATH)
        for msg in messages:
            print(f"  [sync] {msg}")
        if show_done and not messages:
            print("  [sync] Sudah sama, tidak ada perubahan.")
    except Exception as e:
        print(f"  [sync] gagal: {e}")


def main():
    vfs = VFS(DISK_PATH)
    mounted = False
    try:
        vfs.mount()
        mounted = True
        print("Disk berhasil dimuat.")
    except VFSError as e:
        print(f"{e}")
        print("Ketik 'format' untuk membuat disk baru.")
    print(f"Folder sinkron: {SYNC_DIR}")
    print(HELP)

    while True:
        line = input("vfs> ").strip()
        if not line:
            continue
        cmd, _, rest = line.partition(" ")
        cmd = cmd.lower()
        rest = rest.strip()

        try:
            if cmd in ("exit", "quit"):
                break
            elif cmd == "help":
                print(HELP)
            elif cmd == "format":
                if input("Yakin? Semua data akan hilang (y/n): ").lower() == "y":
                    print(op.cmd_format(vfs))
                    mounted = True
            elif not mounted:
                print("Disk belum dimuat. Ketik 'format' dulu.")
            elif cmd == "sync":
                run_sync(vfs, show_done=True)
            elif cmd == "mkdir":
                print(op.cmd_mkdir(vfs, rest) if rest else usage("mkdir <path>"))
            elif cmd == "create":
                print(op.cmd_create(vfs, rest) if rest else usage("create <path>"))
            elif cmd == "write":
                path, _, text = rest.partition(" ")
                if path:
                    print(op.cmd_write(vfs, path, text))
                else:
                    print(usage("write <path> <teks>"))
            elif cmd == "read":
                print(op.cmd_read(vfs, rest) if rest else usage("read <path>"))
            elif cmd == "ls":
                print(op.cmd_ls(vfs, rest or "/"))
            elif cmd == "delete":
                print(op.cmd_delete(vfs, rest) if rest else usage("delete <path>"))
            elif cmd in ("copy", "move"):
                args = shlex.split(rest)
                if len(args) != 2:
                    print(usage(f"{cmd} <src> <dst>"))
                elif cmd == "copy":
                    print(op.cmd_copy(vfs, args[0], args[1]))
                else:
                    print(op.cmd_move(vfs, args[0], args[1]))
            elif cmd == "info":
                print(op.cmd_info(vfs))
            else:
                print(f"Perintah tidak dikenal: {cmd}. Ketik 'help'.")

            if mounted and cmd in MUTATING:
                run_sync(vfs)
        except VFSError as e:
            print(f"Error: {e}")
        except Exception as e:
            print(f"Error tak terduga: {e}")


if __name__ == "__main__":
    main()