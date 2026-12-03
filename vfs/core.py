"""
core.py - Inti Virtual File System (VFS)

Susunan disk.vfs (10 MB):
  Blok 0            : Superblock (info disk)
  Blok 1 - 128      : Metadata (tabel inode, disimpan dalam format JSON)
  Blok 129 - 20479  : Blok data (isi file)
"""
import json
import math
import os
import time

BLOCK_SIZE = 512
DISK_SIZE = 10 * 1024 * 1024              # 10 MB
TOTAL_BLOCKS = DISK_SIZE // BLOCK_SIZE    # 20480 blok
INODE_COUNT = 128

SUPERBLOCK = 0
META_START = 1
META_BLOCKS = 128                         # 64 KB untuk tabel inode
DATA_START = META_START + META_BLOCKS     # blok data mulai dari sini
MAGIC = "VFS1"


class VFSError(Exception):
    pass


def _to_bytes(data):
    return data.encode("utf-8") if isinstance(data, str) else data


def _now():
    return time.strftime("%Y-%m-%d %H:%M:%S")


class VFS:
    def __init__(self, disk_path):
        self.disk_path = disk_path
        self.inodes = [None] * INODE_COUNT

    # ---------- Format & mount ----------
    def format(self):
        """Bikin disk baru: isi nol 10 MB, tulis superblock, buat folder root."""
        with open(self.disk_path, "wb") as f:
            f.truncate(DISK_SIZE)
        self.inodes = [None] * INODE_COUNT
        self.inodes[0] = self._new_inode("/", "dir")
        self._write_superblock()
        self._save_meta()

    def mount(self):
        """Buka disk yang sudah ada dan baca metadatanya."""
        if not os.path.exists(self.disk_path):
            raise VFSError("disk.vfs belum ada. Jalankan format dulu.")
        sb = json.loads(self._read_block(SUPERBLOCK).rstrip(b"\x00"))
        if sb.get("magic") != MAGIC:
            raise VFSError("disk.vfs tidak valid atau belum diformat.")
        with open(self.disk_path, "rb") as f:
            f.seek(META_START * BLOCK_SIZE)
            raw = f.read(META_BLOCKS * BLOCK_SIZE)
        self.inodes = json.loads(raw.rstrip(b"\x00"))["inodes"]

    def _write_superblock(self):
        sb = {
            "magic": MAGIC,
            "block_size": BLOCK_SIZE,
            "total_blocks": TOTAL_BLOCKS,
            "inode_count": INODE_COUNT,
            "created": _now(),
        }
        self._write_block(SUPERBLOCK, json.dumps(sb).encode())

    def _save_meta(self):
        """Simpan tabel inode ke blok metadata."""
        data = json.dumps({"inodes": self.inodes}).encode()
        size = META_BLOCKS * BLOCK_SIZE
        if len(data) > size:
            raise VFSError("Metadata terlalu besar.")
        with open(self.disk_path, "r+b") as f:
            f.seek(META_START * BLOCK_SIZE)
            f.write(data.ljust(size, b"\x00"))

    # ---------- Baca & tulis blok ----------
    def _write_block(self, index, data):
        with open(self.disk_path, "r+b") as f:
            f.seek(index * BLOCK_SIZE)
            f.write(data[:BLOCK_SIZE].ljust(BLOCK_SIZE, b"\x00"))

    def _read_block(self, index):
        with open(self.disk_path, "rb") as f:
            f.seek(index * BLOCK_SIZE)
            return f.read(BLOCK_SIZE)

    # ---------- Inode & blok ----------
    def _new_inode(self, name, ntype):
        return {
            "name": name,
            "type": ntype,          # "file" atau "dir"
            "size": 0,
            "blocks": [],
            "created": _now(),
            "children": {},         # hanya dipakai folder: nama -> nomor inode
        }

    def _free_inode_id(self):
        for i in range(1, INODE_COUNT):   # inode 0 dipakai root
            if self.inodes[i] is None:
                return i
        raise VFSError("Inode habis.")

    def _used_blocks(self):
        used = set()
        for node in self.inodes:
            if node and node["type"] == "file":
                used.update(node["blocks"])
        return used

    def _alloc_blocks(self, n):
        used = self._used_blocks()
        free = [b for b in range(DATA_START, TOTAL_BLOCKS) if b not in used]
        if len(free) < n:
            raise VFSError("Ruang disk tidak cukup.")
        return free[:n]

    def _store_data(self, iid, data):
        """Tulis isi data ke blok-blok data dan catat di inode."""
        node = self.inodes[iid]
        old_blocks = node["blocks"]
        node["blocks"] = []                       # lepas blok lama sementara
        needed = math.ceil(len(data) / BLOCK_SIZE)
        try:
            new_blocks = self._alloc_blocks(needed)
        except VFSError:
            node["blocks"] = old_blocks           # kembalikan jika gagal
            raise
        for i, b in enumerate(new_blocks):
            self._write_block(b, data[i * BLOCK_SIZE:(i + 1) * BLOCK_SIZE])
        node["blocks"] = new_blocks
        node["size"] = len(data)

    # ---------- Path ----------
    def _split(self, path):
        return [p for p in path.split("/") if p]

    def _lookup(self, path):
        cur = 0
        for part in self._split(path):
            node = self.inodes[cur]
            if node["type"] != "dir" or part not in node["children"]:
                raise VFSError(f"Path tidak ditemukan: {path}")
            cur = node["children"][part]
        return cur

    def _parent(self, path):
        parts = self._split(path)
        if not parts:
            raise VFSError("Path tidak boleh root '/'.")
        parent_id = self._lookup("/" + "/".join(parts[:-1]))
        if self.inodes[parent_id]["type"] != "dir":
            raise VFSError("Induk harus folder.")
        return parent_id, parts[-1]

    def _node(self, path):
        return self.inodes[self._lookup(path)]

    # ---------- Perintah VFS ----------
    def mkdir(self, path):
        parent_id, name = self._parent(path)
        if name in self.inodes[parent_id]["children"]:
            raise VFSError("Nama sudah ada.")
        iid = self._free_inode_id()
        self.inodes[iid] = self._new_inode(name, "dir")
        self.inodes[parent_id]["children"][name] = iid
        self._save_meta()

    def create(self, path, data=b""):
        parent_id, name = self._parent(path)
        if name in self.inodes[parent_id]["children"]:
            raise VFSError("Nama sudah ada.")
        iid = self._free_inode_id()
        self.inodes[iid] = self._new_inode(name, "file")
        self.inodes[parent_id]["children"][name] = iid
        try:
            self._store_data(iid, _to_bytes(data))
        except VFSError:                          # rollback jika gagal
            del self.inodes[parent_id]["children"][name]
            self.inodes[iid] = None
            raise
        self._save_meta()

    def write(self, path, data):
        node = self._node(path)
        if node["type"] != "file":
            raise VFSError("Itu folder, bukan file.")
        self._store_data(self._lookup(path), _to_bytes(data))
        self._save_meta()

    def read(self, path):
        node = self._node(path)
        if node["type"] != "file":
            raise VFSError("Itu folder, bukan file.")
        data = b"".join(self._read_block(b) for b in node["blocks"])
        return data[:node["size"]]

    def ls(self, path="/"):
        node = self._node(path)
        if node["type"] != "dir":
            raise VFSError("Itu file, bukan folder.")
        result = []
        for name, iid in sorted(node["children"].items()):
            child = self.inodes[iid]
            result.append({"name": name, "type": child["type"],
                           "size": child["size"], "inode": iid})
        return result

    def delete(self, path):
        parent_id, name = self._parent(path)
        iid = self.inodes[parent_id]["children"].get(name)
        if iid is None:
            raise VFSError("Item tidak ditemukan.")
        self._delete_inode(iid)
        del self.inodes[parent_id]["children"][name]
        self._save_meta()

    def _delete_inode(self, iid):
        node = self.inodes[iid]
        if node["type"] == "dir":
            for child in list(node["children"].values()):
                self._delete_inode(child)
        self.inodes[iid] = None

    def copy(self, src, dst):
        self.create(dst, self.read(src))          # hanya file

    def move(self, src, dst):
        if dst.startswith(src.rstrip("/") + "/"):
            raise VFSError("Tidak bisa memindahkan folder ke dalam dirinya sendiri.")
        sp, sname = self._parent(src)
        iid = self.inodes[sp]["children"].get(sname)
        if iid is None:
            raise VFSError("Item sumber tidak ditemukan.")
        dp, dname = self._parent(dst)
        if dname in self.inodes[dp]["children"]:
            raise VFSError("Nama tujuan sudah ada.")
        del self.inodes[sp]["children"][sname]
        self.inodes[dp]["children"][dname] = iid
        self.inodes[iid]["name"] = dname
        self._save_meta()

    def info(self):
        data_blocks = TOTAL_BLOCKS - DATA_START
        used_blocks = len(self._used_blocks())
        used_inodes = sum(1 for n in self.inodes if n is not None)
        return {
            "block_size": BLOCK_SIZE,
            "total_bytes": data_blocks * BLOCK_SIZE,
            "used_bytes": used_blocks * BLOCK_SIZE,
            "free_bytes": (data_blocks - used_blocks) * BLOCK_SIZE,
            "total_inode": INODE_COUNT,
            "used_inode": used_inodes,
            "free_inode": INODE_COUNT - used_inodes,
        }


# ---------- Tes cepat ----------
if __name__ == "__main__":
    path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "disk.vfs")

    vfs = VFS(path)
    vfs.format()
    vfs.mkdir("/dokumen")
    vfs.create("/dokumen/laporan.txt", "Halo VFS!")

    # Buka ulang dari awal untuk cek data tersimpan di disk
    vfs2 = VFS(path)
    vfs2.mount()
    print("Isi file :", vfs2.read("/dokumen/laporan.txt").decode())
    print("Isi root :", vfs2.ls("/"))
    print("Info     :", vfs2.info())