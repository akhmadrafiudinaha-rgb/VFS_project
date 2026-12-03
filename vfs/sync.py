"""
sync.py - Sinkronisasi dua arah antara VFS dan folder VFS_Drive di Windows.

Cara kerja:
- sync_state.json menyimpan kondisi terakhir kedua sisi.
- Perubahan di VFS diterapkan ke folder, dan perubahan di folder diterapkan ke VFS.
- Kalau kedua sisi berubah bersamaan dan hasilnya beda, versi VFS yang dipakai.
"""
import hashlib
import json
import os
import shutil

from vfs.core import VFSError


def _sig(data):
    return "f:" + hashlib.md5(data).hexdigest()


def _rel(root, full):
    return os.path.relpath(full, root).replace("\\", "/")


def _disk_path(root, rel):
    return os.path.join(root, *rel.split("/"))


def _snapshot_vfs(vfs, base="/", rel=""):
    """Dict: path relatif -> 'dir' atau signature isi file."""
    result = {}
    for item in vfs.ls(base):
        child_rel = f"{rel}/{item['name']}" if rel else item["name"]
        child_path = base.rstrip("/") + "/" + item["name"]
        if item["type"] == "dir":
            result[child_rel] = "dir"
            result.update(_snapshot_vfs(vfs, child_path, child_rel))
        else:
            result[child_rel] = _sig(vfs.read(child_path))
    return result


def _snapshot_disk(root):
    result = {}
    for dirpath, dirnames, filenames in os.walk(root):
        for d in dirnames:
            result[_rel(root, os.path.join(dirpath, d))] = "dir"
        for f in filenames:
            full = os.path.join(dirpath, f)
            with open(full, "rb") as fh:
                result[_rel(root, full)] = _sig(fh.read())
    return result


def _load_state(state_file):
    if not os.path.exists(state_file):
        return {}
    try:
        with open(state_file, "r", encoding="utf-8") as f:
            data = json.load(f)
    except (ValueError, OSError):
        return {}
    if not isinstance(data, dict):
        return {}
    return {k: v for k, v in data.items() if isinstance(v, str)}


def _save_state(state_file, state):
    with open(state_file, "w", encoding="utf-8") as f:
        json.dump(state, f, indent=2)


def _apply(vfs, root, side, rel, sig, exists):
    """Terapkan satu perubahan ke sisi tujuan."""
    vpath = "/" + rel
    dpath = _disk_path(root, rel)

    if side == "disk":                          # VFS -> folder
        if sig is None:
            if os.path.isdir(dpath):
                shutil.rmtree(dpath)
            elif os.path.exists(dpath):
                os.remove(dpath)
        elif sig == "dir":
            os.makedirs(dpath, exist_ok=True)
        else:
            os.makedirs(os.path.dirname(dpath), exist_ok=True)
            with open(dpath, "wb") as f:
                f.write(vfs.read(vpath))
    else:                                       # folder -> VFS
        if sig is None:
            if exists:
                vfs.delete(vpath)
        elif sig == "dir":
            if not exists:
                vfs.mkdir(vpath)
        else:
            with open(dpath, "rb") as f:
                data = f.read()
            if exists:
                vfs.write(vpath, data)
            else:
                vfs.create(vpath, data)


def sync_once(vfs, root, state_file):
    """Jalankan sinkronisasi sekali. Mengembalikan daftar pesan untuk ditampilkan."""
    os.makedirs(root, exist_ok=True)
    state = _load_state(state_file)
    v_now = _snapshot_vfs(vfs)
    d_now = _snapshot_disk(root)
    messages = []
    jobs = []   # (sisi_tujuan, rel, sig_baru, ada_di_tujuan)

    for rel in set(state) | set(v_now) | set(d_now):
        old = state.get(rel)
        v = v_now.get(rel)
        d = d_now.get(rel)
        v_changed = v != old
        d_changed = d != old

        if not v_changed and not d_changed:
            continue
        if v_changed and d_changed:
            if v == d:
                continue
            messages.append(f"Konflik '{rel}': versi VFS yang dipakai")
            jobs.append(("disk", rel, v, d is not None))
        elif v_changed:
            jobs.append(("disk", rel, v, d is not None))
        else:
            jobs.append(("vfs", rel, d, v is not None))

    # Hapus dulu (paling dalam dulu), lalu buat (paling luar dulu)
    deletes = sorted([j for j in jobs if j[2] is None], key=lambda j: -j[1].count("/"))
    creates = sorted([j for j in jobs if j[2] is not None], key=lambda j: j[1].count("/"))

    for side, rel, sig, exists in deletes + creates:
        try:
            _apply(vfs, root, side, rel, sig, exists)
            if sig is None:
                messages.append(f"hapus {rel}")
            else:
                arah = "VFS -> folder" if side == "disk" else "folder -> VFS"
                messages.append(f"{arah}: {rel}")
        except (VFSError, OSError) as e:
            messages.append(f"gagal '{rel}': {e}")

    _save_state(state_file, _snapshot_vfs(vfs))
    return messages