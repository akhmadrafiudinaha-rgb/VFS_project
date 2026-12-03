"""
gui.py - Antarmuka VFS tema gelap: panel VFS (kiri) dan folder VFS_Drive (kanan).
Jalankan: python gui.py
"""
import os
import tkinter as tk
from tkinter import ttk

from vfs.core import VFS, VFSError
from vfs import operations as op
from vfs import sync as sync_mod

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
ASSETS_DIR = os.path.join(BASE_DIR, "assets")
DISK_PATH = os.path.join(BASE_DIR, "disk.vfs")
STATE_PATH = os.path.join(BASE_DIR, "sync_state.json")
SYNC_DIR = os.path.join(os.path.expanduser("~"), "Desktop", "VFS_Drive")
SYNC_INTERVAL_MS = 1000

BG = "#0b1626"
PANEL = "#132238"
PANEL_LIGHT = "#1a2d47"
ACCENT = "#2f7de1"
TEXT = "#e6edf7"
MUTED = "#8ea3c0"

# Ikon tiap tombol toolbar (nama file di folder assets)
ICON_FILES = {
    "Format": "format.png", "Mkdir": "folder.png", "Create": "file.png",
    "Write": "file.png", "Read": "file.png", "LS / Dir": "list.png",
    "Delete": "delete.png", "Copy": "copy.png", "Move": "move.png",
    "Info": "info.png", "Refresh": "refresh.png",
}


def _fmt(n):
    if n >= 1024 * 1024:
        return f"{n / 1024 / 1024:.2f} MB"
    if n >= 1024:
        return f"{n / 1024:.1f} KB"
    return f"{n} B"


def load_icon(name, target):
    """Muat PNG dari folder assets lalu perkecil. Kembalikan None jika gagal."""
    path = os.path.join(ASSETS_DIR, name)
    if not os.path.exists(path):
        return None
    try:
        img = tk.PhotoImage(file=path)
    except tk.TclError:
        return None
    factor = max(1, round(img.width() / target))
    return img.subsample(factor) if factor > 1 else img


class App:
    def __init__(self, root):
        self.root = root
        self.root.title("Virtual File System (VFS)")
        self.root.configure(bg=BG)
        os.makedirs(SYNC_DIR, exist_ok=True)

        self.vfs = VFS(DISK_PATH)
        self.mounted = False
        try:
            self.vfs.mount()
            self.mounted = True
        except VFSError:
            pass

        self.vfs_path = "/"
        self.disk_path = SYNC_DIR
        self.images = {}
        self.status = tk.StringVar(
            value="Sinkron otomatis aktif." if self.mounted
            else "Disk belum ada. Klik Format dulu.")
        self.capacity = tk.StringVar(value="-")
        self.inode_text = tk.StringVar(value="-")

        self._setup_style()
        self._build_header()
        self._build_toolbar()
        self._build_statusbar()
        self._build_panels()

        self.refresh_all()
        self._center(1100, 640)
        self.root.minsize(900, 500)
        self.root.after(SYNC_INTERVAL_MS, self._auto_sync)

    # ---------- Tema & tampilan ----------
    def _setup_style(self):
        style = ttk.Style(self.root)
        style.theme_use("clam")
        style.configure(".", background=BG, foreground=TEXT, font=("Segoe UI", 9))
        style.configure("TFrame", background=BG)
        style.configure("Panel.TFrame", background=PANEL)
        style.configure("TLabel", background=BG, foreground=TEXT)
        style.configure("Title.TLabel", background=BG, foreground=TEXT,
                        font=("Segoe UI", 14, "bold"))
        style.configure("Sub.TLabel", background=BG, foreground=MUTED)
        style.configure("Path.TLabel", background=PANEL, foreground=TEXT)
        style.configure("Status.TLabel", background=PANEL, foreground=MUTED)
        style.configure("Dark.TButton", background=PANEL_LIGHT, foreground=TEXT,
                        borderwidth=0, focusthickness=0, padding=(10, 6))
        style.map("Dark.TButton", background=[("active", ACCENT), ("pressed", ACCENT)])
        style.configure("Treeview", background=PANEL, fieldbackground=PANEL,
                        foreground=TEXT, rowheight=24, borderwidth=0)
        style.map("Treeview", background=[("selected", ACCENT)],
                  foreground=[("selected", "#ffffff")])
        style.configure("Treeview.Heading", background=PANEL_LIGHT, foreground=MUTED,
                        relief="flat", font=("Segoe UI", 9, "bold"))
        style.map("Treeview.Heading", background=[("active", PANEL_LIGHT)])
        style.configure("Blue.Horizontal.TProgressbar", background=ACCENT,
                        troughcolor=PANEL_LIGHT, bordercolor=PANEL_LIGHT,
                        lightcolor=ACCENT, darkcolor=ACCENT)
        style.configure("Vertical.TScrollbar", background=PANEL_LIGHT,
                        troughcolor=PANEL, bordercolor=PANEL, arrowcolor=TEXT)
        style.configure("Panel.TLabelframe", background=PANEL, bordercolor=PANEL_LIGHT)
        style.configure("Panel.TLabelframe.Label", background=PANEL, foreground=TEXT,
                        font=("Segoe UI", 9, "bold"))

    def _icon(self, name, target):
        if name not in self.images:
            self.images[name] = load_icon(name, target)
        return self.images[name]

    def _build_header(self):
        header = ttk.Frame(self.root, padding=(14, 10))
        header.pack(fill="x")
        logo = self._icon("logo.png", 36)
        if logo:
            ttk.Label(header, image=logo).pack(side="left", padx=(0, 10))
        ttk.Label(header, text="Virtual File System (VFS)", style="Title.TLabel").pack(side="left")
        ttk.Label(header, text="Kelola file virtual & lokal", style="Sub.TLabel").pack(side="right")

    def _tool_button(self, parent, text, cmd):
        icon = self._icon(ICON_FILES[text], 32) if text in ICON_FILES else None
        return tk.Button(
            parent, text=text, command=cmd, image=icon or "", compound="top",
            bg=PANEL_LIGHT, fg=TEXT, activebackground=ACCENT,
            activeforeground="#ffffff", relief="flat", bd=0,
            padx=14, pady=8, cursor="hand2")

    def _build_toolbar(self):
        outer = ttk.Frame(self.root, padding=(10, 2, 10, 8))
        outer.pack(fill="x")
        bar = tk.Frame(outer, bg=BG)
        bar.pack()
        actions = [
            ("Format", self.do_format), ("Mkdir", self.do_mkdir),
            ("Create", self.do_create), ("Write", self.do_write),
            ("Read", self.do_read), ("LS / Dir", self.refresh_all),
            ("Delete", self.do_delete), ("Copy", self.do_copy),
            ("Move", self.do_move), ("Info", self.do_info),
            ("Refresh", self.refresh_all),
        ]
        for text, cmd in actions:
            self._tool_button(bar, text, cmd).pack(side="left", padx=3)

    def _build_statusbar(self):
        bar = ttk.Frame(self.root, style="Panel.TFrame", padding=(10, 6))
        bar.pack(fill="x", side="bottom")
        ttk.Label(bar, textvariable=self.status, style="Status.TLabel").pack(side="left")
        ttk.Label(bar, textvariable=self.inode_text, style="Status.TLabel").pack(
            side="right", padx=(12, 0))
        ttk.Label(bar, textvariable=self.capacity, style="Status.TLabel").pack(
            side="right", padx=(12, 0))
        self.bar = ttk.Progressbar(bar, style="Blue.Horizontal.TProgressbar",
                                   length=180, maximum=100)
        self.bar.pack(side="right", padx=(12, 0))

    def _build_panels(self):
        body = ttk.Frame(self.root, padding=(10, 0, 10, 0))
        body.pack(fill="both", expand=True)
        body.columnconfigure(0, weight=1, uniform="panel")
        body.columnconfigure(1, weight=1, uniform="panel")
        body.rowconfigure(0, weight=1)

        left = ttk.LabelFrame(body, text=" Virtual File System (VFS) ",
                              style="Panel.TLabelframe", padding=6)
        left.grid(row=0, column=0, sticky="nsew", padx=(0, 5))
        nav = ttk.Frame(left, style="Panel.TFrame")
        nav.pack(fill="x", pady=(0, 6))
        ttk.Button(nav, text="Naik", style="Dark.TButton", command=self.vfs_up).pack(side="left")
        self.vfs_label = ttk.Label(nav, text="/", style="Path.TLabel")
        self.vfs_label.pack(side="left", padx=8)
        self.vfs_tree = self._make_tree(left)
        self.vfs_tree.bind("<Double-1>", self.vfs_open)

        right = ttk.LabelFrame(body, text=" Local Storage (Folder VFS_Drive) ",
                               style="Panel.TLabelframe", padding=6)
        right.grid(row=0, column=1, sticky="nsew", padx=(5, 0))
        nav2 = ttk.Frame(right, style="Panel.TFrame")
        nav2.pack(fill="x", pady=(0, 6))
        ttk.Button(nav2, text="Naik", style="Dark.TButton", command=self.disk_up).pack(side="left")
        ttk.Button(nav2, text="Buka Lokasi", style="Dark.TButton",
                   command=self.open_explorer).pack(side="right")
        self.disk_label = ttk.Label(nav2, text=SYNC_DIR, style="Path.TLabel")
        self.disk_label.pack(side="left", padx=8)
        self.disk_tree = self._make_tree(right)
        self.disk_tree.bind("<Double-1>", self.disk_open)

    def _make_tree(self, parent):
        tree = ttk.Treeview(parent, columns=("tipe", "ukuran", "inode"),
                            show="tree headings", selectmode="browse")
        tree.heading("#0", text="Nama")
        tree.column("#0", width=180)
        tree.heading("tipe", text="Tipe")
        tree.column("tipe", width=60, anchor="center")
        tree.heading("ukuran", text="Ukuran")
        tree.column("ukuran", width=80, anchor="e")
        tree.heading("inode", text="Inode")
        tree.column("inode", width=60, anchor="e")
        sb = ttk.Scrollbar(parent, orient="vertical", command=tree.yview)
        tree.configure(yscrollcommand=sb.set)
        sb.pack(side="right", fill="y")
        tree.pack(fill="both", expand=True)
        return tree

    def _center(self, w=1100, h=640):
        self.root.update_idletasks()
        x = (self.root.winfo_screenwidth() - w) // 2
        y = max(0, (self.root.winfo_screenheight() - h) // 3)
        self.root.geometry(f"{w}x{h}+{x}+{y}")

    # ---------- Dialog gelap ----------
    def _dark_win(self, title):
        win = tk.Toplevel(self.root)
        win.title(title)
        win.configure(bg=BG)
        win.transient(self.root)
        win.resizable(False, False)
        win.grab_set()
        return win

    def _center_win(self, win):
        win.update_idletasks()
        w, h = win.winfo_reqwidth(), win.winfo_reqheight()
        x = self.root.winfo_rootx() + (self.root.winfo_width() - w) // 2
        y = self.root.winfo_rooty() + (self.root.winfo_height() - h) // 3
        win.geometry(f"+{max(0, x)}+{max(0, y)}")

    def _dark_button(self, parent, text, cmd, primary=False):
        return tk.Button(
            parent, text=text, command=cmd,
            bg=ACCENT if primary else PANEL_LIGHT, fg="#ffffff",
            activebackground=ACCENT, activeforeground="#ffffff",
            relief="flat", bd=0, padx=16, pady=6, cursor="hand2")

    def show_msg(self, title, text):
        win = self._dark_win(title)
        tk.Label(win, text=text, bg=BG, fg=TEXT, wraplength=420, justify="left",
                 font=("Segoe UI", 10)).pack(padx=20, pady=(18, 12), anchor="w")
        self._dark_button(win, "OK", win.destroy, True).pack(pady=(0, 16))
        self._center_win(win)
        win.wait_window()

    def confirm(self, title, text):
        win = self._dark_win(title)
        result = {"v": False}

        def yes():
            result["v"] = True
            win.destroy()

        tk.Label(win, text=text, bg=BG, fg=TEXT, wraplength=420, justify="left",
                 font=("Segoe UI", 10)).pack(padx=20, pady=(18, 12), anchor="w")
        row = tk.Frame(win, bg=BG)
        row.pack(pady=(0, 16))
        self._dark_button(row, "Ya", yes, True).pack(side="left", padx=6)
        self._dark_button(row, "Tidak", win.destroy).pack(side="left", padx=6)
        self._center_win(win)
        win.wait_window()
        return result["v"]

    def ask_line(self, title, prompt, initial=""):
        win = self._dark_win(title)
        result = {"v": None}
        tk.Label(win, text=prompt, bg=BG, fg=TEXT,
                 font=("Segoe UI", 10)).pack(padx=20, pady=(16, 6), anchor="w")
        entry = tk.Entry(win, width=48, bg=PANEL, fg=TEXT, insertbackground=TEXT,
                         relief="flat", font=("Segoe UI", 10))
        entry.insert(0, initial)
        entry.pack(padx=20, ipady=5)
        entry.focus_set()
        entry.select_range(0, "end")

        def ok(_event=None):
            result["v"] = entry.get()
            win.destroy()

        entry.bind("<Return>", ok)
        entry.bind("<Escape>", lambda _e: win.destroy())
        row = tk.Frame(win, bg=BG)
        row.pack(pady=14)
        self._dark_button(row, "OK", ok, True).pack(side="left", padx=6)
        self._dark_button(row, "Batal", win.destroy).pack(side="left", padx=6)
        self._center_win(win)
        win.wait_window()
        return result["v"]

    def _ask_text(self, title, initial="", readonly=False):
        win = self._dark_win(title)
        txt = tk.Text(win, width=60, height=14, wrap="word", bg=PANEL, fg=TEXT,
                      insertbackground=TEXT, relief="flat", padx=8, pady=8)
        txt.pack(padx=12, pady=(12, 8))
        txt.insert("1.0", initial)
        result = {"v": None}

        def ok():
            result["v"] = txt.get("1.0", "end-1c")
            win.destroy()

        btns = tk.Frame(win, bg=BG)
        btns.pack(pady=(0, 12))
        if readonly:
            txt.config(state="disabled")
            self._dark_button(btns, "Tutup", win.destroy, True).pack(side="left", padx=4)
        else:
            self._dark_button(btns, "Simpan", ok, True).pack(side="left", padx=4)
            self._dark_button(btns, "Batal", win.destroy).pack(side="left", padx=4)
        self._center_win(win)
        win.wait_window()
        return result["v"]

    # ---------- Isi panel & status ----------
    def refresh_all(self):
        self.refresh_vfs()
        self.refresh_disk()
        self.update_status_bar()

    def update_status_bar(self):
        if not self.mounted:
            self.capacity.set("Disk belum dibuat")
            self.inode_text.set("Inode: -")
            self.bar["value"] = 0
            return
        info = self.vfs.info()
        total = info["total_bytes"]
        used = info["used_bytes"]
        self.bar["value"] = (used / total * 100) if total else 0
        self.capacity.set(f"Kapasitas: {_fmt(used)} / {_fmt(total)}")
        self.inode_text.set(f"Inode: {info['used_inode']} / {info['total_inode']}")

    def refresh_vfs(self):
        tree = self.vfs_tree
        tree.delete(*tree.get_children())
        self.vfs_label.config(text=self.vfs_path)
        if not self.mounted:
            return
        try:
            items = self.vfs.ls(self.vfs_path)
        except VFSError:
            self.vfs_path = "/"
            self.vfs_label.config(text="/")
            items = self.vfs.ls("/")
        for it in items:
            size = "-" if it["type"] == "dir" else f"{it['size']} B"
            name = it["name"] + ("/" if it["type"] == "dir" else "")
            tree.insert("", "end", iid=it["name"], text=name,
                        values=(it["type"], size, it["inode"]))

    def refresh_disk(self):
        tree = self.disk_tree
        tree.delete(*tree.get_children())
        if not os.path.isdir(self.disk_path):
            self.disk_path = SYNC_DIR
        self.disk_label.config(text=self.disk_path)
        for name in sorted(os.listdir(self.disk_path)):
            full = os.path.join(self.disk_path, name)
            if os.path.isdir(full):
                tree.insert("", "end", iid=name, text=name + "/",
                            values=("dir", "-", "-"))
            else:
                tree.insert("", "end", iid=name, text=name,
                            values=("file", f"{os.path.getsize(full)} B", "-"))

    # ---------- Navigasi ----------
    @staticmethod
    def _join(base, name):
        return base.rstrip("/") + "/" + name

    def vfs_open(self, _event=None):
        sel = self.vfs_tree.selection()
        if sel and self.vfs_tree.item(sel[0], "values")[0] == "dir":
            self.vfs_path = self._join(self.vfs_path, sel[0])
            self.refresh_vfs()

    def vfs_up(self):
        parts = [p for p in self.vfs_path.split("/") if p]
        self.vfs_path = "/" + "/".join(parts[:-1])
        self.refresh_vfs()

    def disk_open(self, _event=None):
        sel = self.disk_tree.selection()
        if sel and self.disk_tree.item(sel[0], "values")[0] == "dir":
            self.disk_path = os.path.join(self.disk_path, sel[0])
            self.refresh_disk()

    def disk_up(self):
        parent = os.path.dirname(self.disk_path)
        if os.path.abspath(parent).startswith(os.path.abspath(SYNC_DIR)):
            self.disk_path = parent
            self.refresh_disk()

    def open_explorer(self):
        os.startfile(self.disk_path)

    # ---------- Sinkronisasi otomatis ----------
    def sync_now(self):
        if not self.mounted:
            return []
        try:
            msgs = sync_mod.sync_once(self.vfs, SYNC_DIR, STATE_PATH)
        except Exception as e:
            self.status.set(f"Sinkron gagal: {e}")
            return []
        if msgs:
            self.status.set("Sinkron: " + " | ".join(msgs))
        return msgs

    def _auto_sync(self):
        if self.sync_now():
            self.refresh_all()
        self.root.after(SYNC_INTERVAL_MS, self._auto_sync)

    # ---------- Helper ----------
    def _ready(self):
        if not self.mounted:
            self.show_msg("Belum diformat", "Klik Format dulu untuk membuat disk.")
            return False
        return True

    def _selected(self, warn=True):
        sel = self.vfs_tree.selection()
        if not sel:
            if warn:
                self.show_msg("Pilih item", "Pilih item di panel VFS dulu.")
            return None
        iid = sel[0]
        kind = self.vfs_tree.item(iid, "values")[0]
        return self._join(self.vfs_path, iid), kind

    def _run(self, fn):
        if not self._ready():
            return
        try:
            msg = fn()
        except VFSError as e:
            self.show_msg("Error", str(e))
            return
        except Exception as e:
            self.show_msg("Error", f"Tak terduga: {e}")
            return
        self.sync_now()
        self.refresh_all()
        self.status.set(msg)

    # ---------- Aksi tombol ----------
    def do_format(self):
        if not self.confirm("Format", "Semua data VFS dan isi VFS_Drive akan hilang. Lanjutkan?"):
            return
        try:
            msg = op.cmd_format(self.vfs)
        except VFSError as e:
            self.show_msg("Error", str(e))
            return
        self.mounted = True
        self.vfs_path = "/"
        self.sync_now()
        self.refresh_all()
        self.status.set(msg)

    def do_mkdir(self):
        if not self._ready():
            return
        name = self.ask_line("Mkdir", "Nama folder baru:")
        if name and name.strip():
            path = self._join(self.vfs_path, name.strip())
            self._run(lambda: op.cmd_mkdir(self.vfs, path))

    def do_create(self):
        if not self._ready():
            return
        name = self.ask_line("Create", "Nama file baru:")
        if name and name.strip():
            path = self._join(self.vfs_path, name.strip())
            self._run(lambda: op.cmd_create(self.vfs, path))

    def do_write(self):
        if not self._ready():
            return
        sel = self._selected(warn=False)
        if sel and sel[1] == "file":
            path = sel[0]
        else:
            name = self.ask_line("Write", "Nama file (contoh: catatan.txt):")
            if not name or not name.strip():
                return
            path = self._join(self.vfs_path, name.strip())
        initial = ""
        try:
            initial = self.vfs.read(path).decode("utf-8", errors="replace")
        except VFSError:
            pass
        text = self._ask_text(f"Write: {path}", initial)
        if text is None:
            return
        self._run(lambda: op.cmd_write(self.vfs, path, text))

    def do_read(self):
        sel = self._selected()
        if sel is None:
            return
        if sel[1] != "file":
            self.show_msg("Read", "Pilih file, bukan folder.")
            return
        try:
            content = op.cmd_read(self.vfs, sel[0])
        except VFSError as e:
            self.show_msg("Error", str(e))
            return
        self._ask_text(f"Read: {sel[0]}", content, readonly=True)

    def do_delete(self):
        sel = self._selected()
        if sel is None:
            return
        if self.confirm("Delete", f"Hapus {sel[0]}?"):
            self._run(lambda: op.cmd_delete(self.vfs, sel[0]))

    def do_copy(self):
        self._two_paths("Copy", op.cmd_copy)

    def do_move(self):
        self._two_paths("Move", op.cmd_move)

    def _two_paths(self, title, fn):
        sel = self._selected()
        if sel is None:
            return
        dst = self.ask_line(title, "Path tujuan (contoh /tugas/b.txt):", initial=sel[0])
        if dst and dst.strip():
            src, d = sel[0], dst.strip()
            self._run(lambda: fn(self.vfs, src, d))

    def do_info(self):
        if not self._ready():
            return
        self.show_msg("Info Disk", op.cmd_info(self.vfs))


if __name__ == "__main__":
    root = tk.Tk()
    App(root)
    root.mainloop()