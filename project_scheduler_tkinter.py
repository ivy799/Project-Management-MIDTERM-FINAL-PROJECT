#!/usr/bin/env python3
# -*- coding: utf-8 -*-

import tkinter as tk
from tkinter import ttk, messagebox, filedialog
from collections import deque
import pandas as pd
import numpy as np
import networkx as nx
import io
import json
from datetime import datetime, timedelta
import os

import matplotlib
matplotlib.use("TkAgg")
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg, NavigationToolbar2Tk
import matplotlib.pyplot as plt


APP_TITLE = "Aplikasi Penjadwalan Proyek - CPM, Network, Gantt"
DATE_FMT = "%Y-%m-%d"

# Palet warna sederhana untuk tampilan modern
COLOR_ACCENT = "#2563eb"     # biru aksen
COLOR_BG = "#f7f7fb"         # latar utama
COLOR_PANEL = "#ffffff"      # panel
COLOR_TEXT = "#1f2937"       # teks
COLOR_SUBTEXT = "#6b7280"    # subteks
COLOR_ROW_ALT = "#f3f6fb"    # zebra row
COLOR_CRIT_BG = "#ffe5e5"    # baris kritis
COLOR_CRIT_FG = "#8b0000"    # teks kritis


class ProjectSchedulerApp(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title(APP_TITLE)
        self.geometry("1500x900")
        self.minsize(1200, 700)
        self.configure(bg=COLOR_BG)

        # Data
        self.activities_df = pd.DataFrame(columns=[
            "Activity", "Duration", "Dependencies"
        ])
        self.cpm_result_df = pd.DataFrame()
        self.graph = nx.DiGraph()
        self.ES = {}
        self.EF = {}
        self.LS = {}
        self.LF = {}
        self.slack = {}
        self.critical = {}
        self.critical_path = []
        self.critical_paths_all = []
        self.project_duration = 0.0

        # Settings
        self.time_unit = tk.StringVar(value="Hari")  # Hari | Minggu
        self.start_date_str = tk.StringVar(value="")  # YYYY-MM-DD
        self.filter_text = tk.StringVar(value="")
        self.current_file_path = None

        # Build UI
        self._setup_style()
        self._build_menubar()
        self._build_statusbar()
        self._build_header()
        self._build_main_layout()

        # Bindings
        self.filter_text.trace_add("write", lambda *_: self._refresh_table())

    # ----------------- UI Setup -----------------
    def _setup_style(self):
        style = ttk.Style(self)
        try:
            style.theme_use("clam")
        except Exception:
            pass

        style.configure(".", font=("Segoe UI", 10))
        style.configure("TButton", padding=6)
        style.configure("Accent.TButton", background=COLOR_ACCENT, foreground="#ffffff")
        style.map("Accent.TButton",
                  background=[("active", "#1d4ed8")],
                  foreground=[("active", "#ffffff")])

        style.configure("TLabel", background=COLOR_BG, foreground=COLOR_TEXT)
        style.configure("Panel.TFrame", background=COLOR_PANEL)
        style.configure("Topbar.TFrame", background=COLOR_PANEL)
        style.configure("Header.TFrame", background=COLOR_ACCENT)
        style.configure("Treeview", rowheight=26)

    def _build_header(self):
        header = ttk.Frame(self, style="Header.TFrame")
        header.pack(side=tk.TOP, fill=tk.X)
        lbl = ttk.Label(
            header,
            text=APP_TITLE,
            font=("Segoe UI Semibold", 14),
            background=COLOR_ACCENT,
            foreground="white"
        )
        lbl.pack(side=tk.LEFT, padx=16, pady=10)
        sub = ttk.Label(
            header,
            text="Hitung CPM • Network Diagram • Gantt Chart",
            font=("Segoe UI", 10),
            background=COLOR_ACCENT,
            foreground="#e5e7eb"
        )
        sub.pack(side=tk.LEFT, padx=(8, 0))

    def _build_menubar(self):
        menubar = tk.Menu(self)

        file_menu = tk.Menu(menubar, tearoff=0)
        file_menu.add_command(label="Proyek Baru", command=self._action_new_project, accelerator="Ctrl+N")
        file_menu.add_command(label="Buka Proyek…", command=self._action_open_project, accelerator="Ctrl+O")
        file_menu.add_command(label="Simpan Proyek", command=self._action_save_project, accelerator="Ctrl+S")
        file_menu.add_separator()
        file_menu.add_command(label="Impor dari Excel…", command=self.import_from_excel)
        file_menu.add_command(label="Ekspor Template Excel…", command=self._action_export_template)
        file_menu.add_command(label="Ekspor Hasil ke Excel…", command=self.export_to_excel)
        file_menu.add_separator()
        file_menu.add_command(label="Keluar", command=self.destroy)
        menubar.add_cascade(label="File", menu=file_menu)

        edit_menu = tk.Menu(menubar, tearoff=0)
        edit_menu.add_command(label="Bersihkan Semua Kegiatan", command=self._action_clear_all)
        edit_menu.add_command(label="Validasi Dependensi", command=self._action_validate_graph)
        menubar.add_cascade(label="Edit", menu=edit_menu)

        help_menu = tk.Menu(menubar, tearoff=0)
        help_menu.add_command(label="Tentang", command=lambda: messagebox.showinfo("Tentang", f"{APP_TITLE}\nCPM, Network Diagram, Gantt\nDukungan: Import/Export Excel, Tema sederhana, Filter, Sortir, Simpan Proyek"))
        menubar.add_cascade(label="Bantuan", menu=help_menu)

        self.config(menu=menubar)

        # Keyboard shortcuts
        self.bind_all("<Control-n>", lambda e: self._action_new_project())
        self.bind_all("<Control-o>", lambda e: self._action_open_project())
        self.bind_all("<Control-s>", lambda e: self._action_save_project())

    def _build_statusbar(self):
        self.status_var = tk.StringVar(value="Siap")
        status = ttk.Frame(self, style="Topbar.TFrame")
        status.pack(side=tk.BOTTOM, fill=tk.X)
        self.lbl_status = ttk.Label(status, textvariable=self.status_var, anchor="w")
        self.lbl_status.pack(side=tk.LEFT, padx=8, pady=6)

    def _set_status(self, text):
        self.status_var.set(text)
        self.after(100, self.update_idletasks)

    def _build_main_layout(self):
        # Top controls row
        topbar = ttk.Frame(self, style="Topbar.TFrame", padding=(8, 8))
        topbar.pack(side=tk.TOP, fill=tk.X, pady=(0, 6))

        ttk.Label(topbar, text="Tanggal Mulai (YYYY-MM-DD)", foreground=COLOR_SUBTEXT).pack(side=tk.LEFT, padx=(0, 6))
        self.ent_start_date = ttk.Entry(topbar, textvariable=self.start_date_str, width=16)
        self.ent_start_date.pack(side=tk.LEFT)

        ttk.Label(topbar, text="Unit Waktu", foreground=COLOR_SUBTEXT).pack(side=tk.LEFT, padx=(16, 6))
        self.cmb_unit = ttk.Combobox(topbar, textvariable=self.time_unit, values=["Hari", "Minggu"], width=10, state="readonly")
        self.cmb_unit.pack(side=tk.LEFT)

        ttk.Label(topbar, text="Cari", foreground=COLOR_SUBTEXT).pack(side=tk.LEFT, padx=(16, 6))
        self.ent_filter = ttk.Entry(topbar, textvariable=self.filter_text, width=24)
        self.ent_filter.pack(side=tk.LEFT)

        ttk.Button(topbar, text="Validasi", command=self._action_validate_graph).pack(side=tk.RIGHT)
        ttk.Button(topbar, text="Hitung & Gambar", style="Accent.TButton", command=self.compute_all).pack(side=tk.RIGHT, padx=(6, 8))

        # Main Paned Window
        self.paned = ttk.Panedwindow(self, orient=tk.HORIZONTAL)
        self.paned.pack(fill=tk.BOTH, expand=True)

        # Left: Form
        self.left_frame = ttk.Frame(self.paned, padding=8, style="Panel.TFrame")
        self._build_left_form(self.left_frame)
        self.paned.add(self.left_frame, weight=1)

        # Middle: Table
        self.middle_frame = ttk.Frame(self.paned, padding=8, style="Panel.TFrame")
        self._build_middle_table(self.middle_frame)
        self.paned.add(self.middle_frame, weight=2)

        # Right: Tabs with vertical + horizontal scroll
        self.right_container = ttk.Frame(self.paned, style="Panel.TFrame")
        self._build_right_tabs(self.right_container)
        self.paned.add(self.right_container, weight=3)

    # ------------- Left form -------------
    def _build_left_form(self, parent):
        title = ttk.Label(parent, text="Input/Update Kegiatan", font=("Segoe UI", 12, "bold"))
        title.pack(anchor="w", pady=(0, 8))

        form = ttk.Frame(parent, style="Panel.TFrame")
        form.pack(fill=tk.X)

        # Activity Name
        ttk.Label(form, text="Nama Kegiatan").grid(row=0, column=0, sticky="w")
        self.var_name = tk.StringVar()
        self.ent_name = ttk.Entry(form, textvariable=self.var_name)
        self.ent_name.grid(row=1, column=0, sticky="ew", padx=(0, 10))

        # Duration
        ttk.Label(form, text="Durasi (angka)").grid(row=2, column=0, sticky="w", pady=(8, 0))
        self.var_duration = tk.StringVar()
        self.ent_duration = ttk.Entry(form, textvariable=self.var_duration)
        self.ent_duration.grid(row=3, column=0, sticky="ew", padx=(0, 10))

        # Dependencies
        ttk.Label(form, text="Dependensi (pisahkan koma)").grid(row=4, column=0, sticky="w", pady=(8, 0))
        self.var_deps = tk.StringVar()
        self.ent_deps = ttk.Entry(form, textvariable=self.var_deps)
        self.ent_deps.grid(row=5, column=0, sticky="ew", padx=(0, 10))

        form.columnconfigure(0, weight=1)

        # Buttons
        btns = ttk.Frame(parent, style="Panel.TFrame")
        btns.pack(fill=tk.X, pady=(12, 0))
        ttk.Button(btns, text="Tambah/Update", command=self.add_or_update_activity).grid(row=0, column=0, sticky="ew")
        ttk.Button(btns, text="Bersihkan Input", command=self.clear_inputs).grid(row=0, column=1, sticky="ew", padx=6)
        ttk.Button(btns, text="Hapus Terpilih", command=self.delete_selected_activity).grid(row=0, column=2, sticky="ew")
        for c in range(3):
            btns.columnconfigure(c, weight=1)

        # Help
        help_fr = ttk.LabelFrame(parent, text="Catatan", style="Panel.TFrame")
        help_fr.pack(fill=tk.X, pady=(12, 0))
        msg = ("Dependensi: daftar nama kegiatan pendahulu, pisahkan dengan koma.\n"
               "Tanggal mulai opsional untuk Gantt berbasis kalender.")
        ttk.Label(help_fr, text=msg, wraplength=360, justify="left").pack(anchor="w", padx=8, pady=6)

    # ------------- Middle table -------------
    def _build_middle_table(self, parent):
        top = ttk.Frame(parent, style="Panel.TFrame")
        top.pack(fill=tk.X)
        ttk.Label(top, text="Tabel Kegiatan", font=("Segoe UI", 12, "bold")).pack(side=tk.LEFT)
        ttk.Button(top, text="Salin Tabel → Clipboard", command=self._copy_table_to_clipboard).pack(side=tk.RIGHT)

        table_frame = ttk.Frame(parent, style="Panel.TFrame")
        table_frame.pack(fill=tk.BOTH, expand=True, pady=(6, 0))

        cols = ("Activity", "Duration", "Dependencies")
        self.tree = ttk.Treeview(table_frame, columns=cols, show="headings", height=20)
        headings = {
            "Activity": "Activity",
            "Duration": "Duration",
            "Dependencies": "Dependencies",
        }
        widths = {"Activity": 180, "Duration": 100, "Dependencies": 480}
        for c in cols:
            self.tree.heading(c, text=headings[c], command=lambda col=c: self._sort_tree(col, False))
            self.tree.column(c, width=widths[c], anchor="w")

        self.tree.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)

        vsb = ttk.Scrollbar(table_frame, orient=tk.VERTICAL, command=self.tree.yview)
        hsb = ttk.Scrollbar(table_frame, orient=tk.HORIZONTAL, command=self.tree.xview)
        self.tree.configure(yscroll=vsb.set, xscroll=hsb.set)
        vsb.pack(side=tk.RIGHT, fill=tk.Y)
        hsb.pack(side=tk.BOTTOM, fill=tk.X)

        self.tree.bind("<<TreeviewSelect>>", self.on_tree_select)
        self.tree.bind("<Double-1>", lambda e: self.on_tree_select(e))

        # Stripe zebra
        self.tree.tag_configure("oddrow", background=COLOR_ROW_ALT)
        self.tree.tag_configure("evenrow", background=COLOR_PANEL)

    # ------------- Right tabs with V + H scroll -------------
    def _build_right_tabs(self, parent):
        container = ttk.Frame(parent, style="Panel.TFrame")
        container.pack(fill=tk.BOTH, expand=True)

        self.right_canvas = tk.Canvas(container, highlightthickness=0, bg=COLOR_PANEL)
        self.right_canvas.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)

        # Vertical + Horizontal scrollbars
        self.right_vsb = ttk.Scrollbar(container, orient="vertical", command=self.right_canvas.yview)
        self.right_vsb.pack(side=tk.RIGHT, fill=tk.Y)
        self.right_hsb = ttk.Scrollbar(container, orient="horizontal", command=self.right_canvas.xview)
        self.right_hsb.pack(side=tk.BOTTOM, fill=tk.X)

        self.right_canvas.configure(yscrollcommand=self.right_vsb.set, xscrollcommand=self.right_hsb.set)

        # Inner frame
        self.right_inner = ttk.Frame(self.right_canvas, style="Panel.TFrame")
        self.right_inner.bind(
            "<Configure>",
            lambda e: self.right_canvas.configure(scrollregion=self.right_canvas.bbox("all"))
        )
        self.right_canvas.create_window((0, 0), window=self.right_inner, anchor="nw")

        # Notebook
        self.notebook = ttk.Notebook(self.right_inner)
        self.tab_cpm = ttk.Frame(self.notebook, padding=8, style="Panel.TFrame")
        self.tab_network = ttk.Frame(self.notebook, padding=8, style="Panel.TFrame")
        self.tab_gantt = ttk.Frame(self.notebook, padding=8, style="Panel.TFrame")
        self.notebook.add(self.tab_cpm, text="Hitung CPM")
        self.notebook.add(self.tab_network, text="Network Diagram")
        self.notebook.add(self.tab_gantt, text="Gantt Chart")
        self.notebook.pack(fill=tk.BOTH, expand=True)

        # CPM: Treeview
        self._build_cpm_table(self.tab_cpm)

        # Network Figure
        self.fig_network = plt.Figure(figsize=(7.5, 5.5), dpi=100)
        self.ax_network = self.fig_network.add_subplot(111)
        self.canvas_network = FigureCanvasTkAgg(self.fig_network, master=self.tab_network)
        self.canvas_network.draw()
        self.canvas_network.get_tk_widget().pack(fill=tk.BOTH, expand=True)
        self.toolbar_network = NavigationToolbar2Tk(self.canvas_network, self.tab_network, pack_toolbar=False)
        self.toolbar_network.update()
        self.toolbar_network.pack(anchor="w")

        # Gantt Figure
        self.fig_gantt = plt.Figure(figsize=(7.5, 5.5), dpi=100)
        self.ax_gantt = self.fig_gantt.add_subplot(111)
        self.canvas_gantt = FigureCanvasTkAgg(self.fig_gantt, master=self.tab_gantt)
        self.canvas_gantt.draw()
        self.canvas_gantt.get_tk_widget().pack(fill=tk.BOTH, expand=True)
        self.toolbar_gantt = NavigationToolbar2Tk(self.canvas_gantt, self.tab_gantt, pack_toolbar=False)
        self.toolbar_gantt.update()
        self.toolbar_gantt.pack(anchor="w")

        # Mouse wheel bindings
        self.right_canvas.bind_all("<MouseWheel>", self._on_mousewheel_vertical)
        self.right_canvas.bind_all("<Shift-MouseWheel>", self._on_mousewheel_horizontal)

    def _build_cpm_table(self, parent):
        top = ttk.Frame(parent, style="Panel.TFrame")
        top.pack(fill=tk.X)
        ttk.Label(top, text="Hasil CPM", font=("Segoe UI", 12, "bold")).pack(side=tk.LEFT)
        ttk.Button(top, text="Salin CPM → Clipboard", command=self._copy_cpm_to_clipboard).pack(side=tk.RIGHT)

        info = ttk.Label(parent, text="", anchor="w", justify="left")
        info.pack(fill=tk.X, pady=(4, 4))
        self.lbl_cpm_info = info

        frame = ttk.Frame(parent, style="Panel.TFrame")
        frame.pack(fill=tk.BOTH, expand=True)

        cols = ["Activity", "Duration", "Predecessors", "ES", "EF", "LS", "LF", "Slack", "Critical"]
        self.tree_cpm = ttk.Treeview(frame, columns=cols, show="headings", height=18)
        widths = (160, 90, 240, 100, 100, 100, 100, 90, 80)
        for c, w in zip(cols, widths):
            self.tree_cpm.heading(c, text=c, command=lambda col=c: self._sort_tree_cpm(col, False))
            self.tree_cpm.column(c, width=w, anchor="w")
        self.tree_cpm.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)

        vsb = ttk.Scrollbar(frame, orient=tk.VERTICAL, command=self.tree_cpm.yview)
        hsb = ttk.Scrollbar(frame, orient=tk.HORIZONTAL, command=self.tree_cpm.xview)
        self.tree_cpm.configure(yscroll=vsb.set, xscroll=hsb.set)
        vsb.pack(side=tk.RIGHT, fill=tk.Y)
        hsb.pack(side=tk.BOTTOM, fill=tk.X)

        # Style tags
        self.tree_cpm.tag_configure("critrow", background=COLOR_CRIT_BG, foreground=COLOR_CRIT_FG)

    # ----------------- Actions -----------------
    def _action_new_project(self):
        if self.activities_df.shape[0] > 0:
            if not messagebox.askyesno("Konfirmasi", "Buat proyek baru dan hapus data saat ini?"):
                return
        self.activities_df = self.activities_df.iloc[0:0].copy()
        self.cpm_result_df = pd.DataFrame()
        self.start_date_str.set("")
        self.time_unit.set("Hari")
        self.current_file_path = None
        self._refresh_table()
        self._render_cpm_tab(clear_only=True)
        self._render_network_tab(clear_only=True)
        self._render_gantt_tab(clear_only=True)
        self._set_status("Proyek baru dibuat.")

    def _action_open_project(self):
        path = filedialog.askopenfilename(
            title="Buka Proyek",
            filetypes=[("Project JSON", "*.json"), ("All Files", "*.*")]
        )
        if not path:
            return
        try:
            with open(path, "r", encoding="utf-8") as f:
                data = json.load(f)
            df = pd.DataFrame(data.get("activities", []))
            for col in ["Activity", "Duration", "Dependencies"]:
                if col not in df.columns:
                    df[col] = "" if col == "Dependencies" else np.nan
            df["Duration"] = pd.to_numeric(df["Duration"], errors="coerce")
            df["Dependencies"] = df["Dependencies"].fillna("").astype(str)
            self.activities_df = df.fillna("")
            self.start_date_str.set(data.get("start_date", ""))
            self.time_unit.set(data.get("time_unit", "Hari"))
            self.current_file_path = path
            self._refresh_table()
            self._set_status(f"Proyek dibuka: {os.path.basename(path)}")
        except Exception as e:
            messagebox.showerror("Gagal Buka", str(e))

    def _action_save_project(self):
        if self.current_file_path is None:
            path = filedialog.asksaveasfilename(
                title="Simpan Proyek",
                defaultextension=".json",
                filetypes=[("Project JSON", "*.json")]
            )
            if not path:
                return
            self.current_file_path = path
        try:
            data = {
                "activities": self.activities_df.to_dict(orient="records"),
                "start_date": self.start_date_str.get().strip(),
                "time_unit": self.time_unit.get()
            }
            with open(self.current_file_path, "w", encoding="utf-8") as f:
                json.dump(data, f, ensure_ascii=False, indent=2)
            self._set_status(f"Disimpan: {os.path.basename(self.current_file_path)}")
        except Exception as e:
            messagebox.showerror("Gagal Simpan", str(e))

    def _action_clear_all(self):
        if not messagebox.askyesno("Konfirmasi", "Hapus semua kegiatan?"):
            return
        self.activities_df = self.activities_df.iloc[0:0].copy()
        self._refresh_table()
        self._render_cpm_tab(clear_only=True)
        self._render_network_tab(clear_only=True)
        self._render_gantt_tab(clear_only=True)

    def _action_validate_graph(self):
        try:
            self._build_graph()
            messagebox.showinfo("Validasi", "Dependensi valid (DAG, tanpa siklus, semua pendahulu ditemukan).")
        except Exception as e:
            messagebox.showerror("Validasi Gagal", str(e))

    def _action_export_template(self):
        path = filedialog.asksaveasfilename(
            title="Simpan Template Excel",
            defaultextension=".xlsx",
            filetypes=[("Excel", "*.xlsx")],
            initialfile="template_kegiatan.xlsx"
        )
        if not path:
            return
        try:
            cols = ["Activity", "Duration", "Dependencies"]
            pd.DataFrame(columns=cols).to_excel(path, index=False)
            messagebox.showinfo("Sukses", f"Template disimpan ke:\n{path}")
        except Exception as e:
            messagebox.showerror("Gagal", str(e))

    # ----------------- Data ops -----------------
    def add_or_update_activity(self):
        name = self.var_name.get().strip()
        duration = self.var_duration.get().strip()
        deps = self.var_deps.get().strip()

        if not name:
            messagebox.showwarning("Validasi", "Nama kegiatan tidak boleh kosong.")
            return

        if duration == "":
            messagebox.showwarning("Validasi", "Durasi harus diisi.")
            return
        try:
            dur = float(duration)
            if dur < 0:
                raise ValueError
        except Exception:
            messagebox.showwarning("Validasi", "Durasi harus angka >= 0.")
            return

        deps_clean = ",".join([d.strip() for d in deps.split(",") if d.strip()]) if deps else ""

        # Insert or update
        if name in self.activities_df["Activity"].values:
            self.activities_df.loc[self.activities_df["Activity"] == name, ["Duration", "Dependencies"]] = [
                dur, deps_clean
            ]
        else:
            self.activities_df.loc[len(self.activities_df)] = [name, dur, deps_clean]
        self._refresh_table()
        self.clear_inputs()

    def clear_inputs(self):
        self.var_name.set("")
        self.var_duration.set("")
        self.var_deps.set("")

    def delete_selected_activity(self):
        selection = self.tree.selection()
        if not selection:
            messagebox.showinfo("Info", "Pilih baris yang akan dihapus.")
            return
        if not messagebox.askyesno("Konfirmasi", "Hapus kegiatan terpilih?"):
            return
        names = []
        for item in selection:
            values = self.tree.item(item, "values")
            names.append(values[0])
        self.activities_df = self.activities_df[~self.activities_df["Activity"].isin(names)].reset_index(drop=True)
        self._refresh_table()

    def on_tree_select(self, event):
        selection = self.tree.selection()
        if not selection:
            return
        item = selection[0]
        values = self.tree.item(item, "values")
        self.var_name.set(values[0])
        self.var_duration.set("" if pd.isna(values[1]) else str(values[1]))
        self.var_deps.set(values[2])

    def _refresh_table(self):
        # Filter
        q = self.filter_text.get().strip().lower()
        df = self.activities_df.copy()
        if q:
            mask = (
                df["Activity"].astype(str).str.lower().str.contains(q) |
                df["Dependencies"].astype(str).str.lower().str.contains(q)
            )
            df = df[mask]

        # Clear and load with zebra tags
        for i in self.tree.get_children():
            self.tree.delete(i)
        for idx, (_, row) in enumerate(df.iterrows()):
            tag = "oddrow" if idx % 2 == 1 else "evenrow"
            self.tree.insert("", "end", values=(
                row.get("Activity", ""),
                row.get("Duration", np.nan),
                row.get("Dependencies", ""),
            ), tags=(tag,))

    def _sort_tree(self, col, descending):
        key_func = None
        if col in ["Duration"]:
            key_func = lambda s: pd.to_numeric(s, errors="coerce")
        else:
            key_func = lambda s: s.astype(str).str.lower()

        order = self.activities_df[col].copy()
        order = key_func(order)
        idx = order.sort_values(ascending=not descending).index
        self.activities_df = self.activities_df.loc[idx].reset_index(drop=True)
        self._refresh_table()
        # Next click toggle
        self.tree.heading(col, command=lambda c=col: self._sort_tree(c, not descending))

    # ----------------- Import / Export -----------------
    def import_from_excel(self):
        file_path = filedialog.askopenfilename(
            title="Pilih File Excel",
            filetypes=[("Excel files", "*.xlsx *.xls")]
        )
        if not file_path:
            return
        try:
            df = pd.read_excel(file_path)
            col_map = self._infer_columns(df.columns)
            df = df.rename(columns=col_map)

            needed = {"Activity", "Duration", "Dependencies"}
            if not needed.issubset(set(df.columns)):
                messagebox.showerror("Error", f"Kolom wajib tidak ditemukan. Butuh: {needed}")
                return

            df = df.copy()
            df["Activity"] = df["Activity"].astype(str).str.strip()
            df["Duration"] = pd.to_numeric(df["Duration"], errors="coerce")
            df["Dependencies"] = df["Dependencies"].fillna("").astype(str)
            df["Dependencies"] = df["Dependencies"].apply(
                lambda s: ",".join([d.strip() for d in s.split(",") if d.strip()])
            )

            df = df.dropna(subset=["Activity"]).reset_index(drop=True)
            self.activities_df = df
            self._refresh_table()
            messagebox.showinfo("Sukses", "Data kegiatan berhasil diimpor.")
        except Exception as e:
            messagebox.showerror("Gagal Impor", f"Terjadi kesalahan saat membaca file:\n{e}")

    def _infer_columns(self, cols):
        normalized = {str(c).lower().strip(): c for c in cols}
        mapping = {}
        # Activity
        for key in ["activity", "nama", "kegiatan", "task", "name", "aktivitas"]:
            if key in normalized:
                mapping[normalized[key]] = "Activity"
                break
        # Duration
        for key in ["duration", "durasi", "hari", "days"]:
            if key in normalized:
                mapping[normalized[key]] = "Duration"
                break
        # Dependencies
        for key in ["dependencies", "dependensi", "predecessors", "pendahulu", "predecessor"]:
            if key in normalized:
                mapping[normalized[key]] = "Dependencies"
                break
        return mapping

    def export_to_excel(self):
        if self.cpm_result_df.empty:
            messagebox.showwarning("Belum Dihitung", "Hitung CPM terlebih dahulu sebelum ekspor.")
            return

        file_path = filedialog.asksaveasfilename(
            title="Simpan Hasil ke Excel",
            defaultextension=".xlsx",
            filetypes=[("Excel file", "*.xlsx")],
            initialfile="hasil_penjadwalan.xlsx",
        )
        if not file_path:
            return

        try:
            with pd.ExcelWriter(file_path, engine="xlsxwriter") as writer:
                # Sheets data
                self.activities_df.to_excel(writer, sheet_name="Kegiatan", index=False)
                self.cpm_result_df.to_excel(writer, sheet_name="CPM", index=False)

                # Conditional formatting untuk Critical
                workbook = writer.book
                ws_cpm = writer.sheets["CPM"]
                crit_format = workbook.add_format({"bg_color": "#FFC7CE", "font_color": "#9C0006"})
                crit_col_idx = list(self.cpm_result_df.columns).index("Critical")
                ws_cpm.conditional_format(1, crit_col_idx, len(self.cpm_result_df), crit_col_idx, {
                    "type": "text",
                    "criteria": "containing",
                    "value": "Yes",
                    "format": crit_format
                })

                # Edges
                edges_df = nx.to_pandas_edgelist(self.graph)
                edges_df.to_excel(writer, sheet_name="NetworkData", index=False)

                # Summary sheet
                ws_sum = workbook.add_worksheet("Ringkasan")
                writer.sheets["Ringkasan"] = ws_sum
                ws_sum.write(0, 0, "Durasi Proyek")
                ws_sum.write(0, 1, self.project_duration)
                ws_sum.write(1, 0, "Jalur Kritis (salah satu)")
                ws_sum.write(1, 1, " -> ".join(self.critical_path) if self.critical_path else "-")
                ws_sum.write(2, 0, "Tanggal Mulai")
                ws_sum.write(2, 1, self.start_date_str.get() or "-")
                ws_sum.write(3, 0, "Unit Waktu")
                ws_sum.write(3, 1, self.time_unit.get())

                # Images (network + gantt)
                net_img = self._figure_to_png_bytes(self.fig_network)
                gantt_img = self._figure_to_png_bytes(self.fig_gantt)

                ws_net = workbook.add_worksheet("NetworkDiagram")
                writer.sheets["NetworkDiagram"] = ws_net
                ws_net.insert_image("B2", "network.png", {"image_data": net_img})

                ws_gantt = workbook.add_worksheet("GanttChart")
                writer.sheets["GanttChart"] = ws_gantt
                ws_gantt.insert_image("B2", "gantt.png", {"image_data": gantt_img})

            messagebox.showinfo("Sukses", f"Hasil berhasil diekspor ke:\n{file_path}")
        except Exception as e:
            messagebox.showerror("Gagal Ekspor", f"Terjadi kesalahan saat ekspor:\n{e}")

    @staticmethod
    def _figure_to_png_bytes(fig):
        buf = io.BytesIO()
        fig.savefig(buf, format="png", dpi=150, bbox_inches="tight")
        buf.seek(0)
        return buf

    # ----------------- Compute -----------------
    def compute_all(self):
        if self.activities_df.empty:
            messagebox.showwarning("Data Kosong", "Tidak ada kegiatan. Tambahkan data terlebih dahulu.")
            return
        try:
            self._build_graph()
            self._compute_cpm()
            self._render_cpm_tab()
            self._render_network_tab()
            self._render_gantt_tab()
            self._set_status("Perhitungan selesai.")
            messagebox.showinfo("Selesai", "Perhitungan CPM, Network Diagram, dan Gantt Chart selesai.")
        except ValueError as ve:
            messagebox.showerror("Validasi", str(ve))
        except Exception as e:
            messagebox.showerror("Error", f"Gagal menghitung/gambar: {e}")

    def _get_effective_duration(self, row):
        d = row.get("Duration", np.nan)
        if pd.isna(d):
            raise ValueError(f"Durasi untuk kegiatan '{row.get('Activity','')}' belum diisi.")
        return float(d)

    def _build_graph(self):
        self.graph = nx.DiGraph()
        # Add nodes with duration
        for _, r in self.activities_df.iterrows():
            name = str(r["Activity"]).strip()
            if not name:
                continue
            dur = self._get_effective_duration(r)
            self.graph.add_node(name, duration=dur)

        # Add edges
        for _, r in self.activities_df.iterrows():
            activity = str(r["Activity"]).strip()
            if not activity:
                continue
            deps = [d.strip() for d in str(r.get("Dependencies", "")).split(",") if d.strip()]
            for d in deps:
                if d not in self.graph:
                    raise ValueError(f"Dependensi '{d}' untuk kegiatan '{activity}' tidak ditemukan.")
                self.graph.add_edge(d, activity)

        # Validate DAG
        if not nx.is_directed_acyclic_graph(self.graph):
            raise ValueError("Graf mengandung siklus. Periksa dependensi agar membentuk DAG (acyclic).")

    def _compute_cpm(self):
        ES = {n: 0.0 for n in self.graph.nodes()}
        EF = {n: 0.0 for n in self.graph.nodes()}
        topo = list(nx.topological_sort(self.graph))
        for n in topo:
            preds = list(self.graph.predecessors(n))
            if preds:
                ES[n] = max(EF[p] for p in preds)
            else:
                ES[n] = 0.0
            dur = float(self.graph.nodes[n].get("duration", 0.0))
            EF[n] = ES[n] + dur
        project_duration = max(EF.values()) if EF else 0.0

        LS = {n: 0.0 for n in self.graph.nodes()}
        LF = {n: 0.0 for n in self.graph.nodes()}
        for n in reversed(topo):
            succs = list(self.graph.successors(n))
            dur = float(self.graph.nodes[n].get("duration", 0.0))
            if succs:
                LF[n] = min(LS[s] for s in succs)
            else:
                LF[n] = project_duration
            LS[n] = LF[n] - dur

        slack = {n: LS[n] - ES[n] for n in self.graph.nodes()}
        critical = {n: abs(slack[n]) < 1e-9 for n in self.graph.nodes()}

        # One critical path (backtrack from node with max EF)
        end_node = max(EF, key=EF.get) if EF else None
        critical_path = []
        if end_node is not None:
            curr = end_node
            critical_path.append(curr)
            while True:
                preds = list(self.graph.predecessors(curr))
                candidates = [p for p in preds if critical[p] and abs(EF[p] - ES[curr]) < 1e-9]
                if not candidates:
                    break
                prev = max(candidates, key=lambda x: EF[x])
                critical_path.append(prev)
                curr = prev
            critical_path.reverse()

        # All critical paths (limited)
        self.critical_paths_all = self._enumerate_all_critical_paths(ES, EF, critical, limit=100)

        # Save
        self.ES, self.EF, self.LS, self.LF = ES, EF, LS, LF
        self.slack, self.critical = slack, critical
        self.critical_path = critical_path
        self.project_duration = float(project_duration)

        # Build CPM dataframe
        rows = []
        for n in topo:
            dur = float(self.graph.nodes[n].get("duration", 0.0))
            preds = ",".join(self.graph.predecessors(n))
            rows.append({
                "Activity": n,
                "Duration": dur,
                "Predecessors": preds,
                "ES": ES[n],
                "EF": EF[n],
                "LS": LS[n],
                "LF": LF[n],
                "Slack": slack[n],
                "Critical": "Yes" if critical[n] else "No"
            })
        self.cpm_result_df = pd.DataFrame(rows)

    def _enumerate_all_critical_paths(self, ES, EF, critical, limit=100):
        crit_edges = []
        for u, v in self.graph.edges():
            if critical.get(u, False) and critical.get(v, False) and abs(EF[u] - ES[v]) < 1e-9:
                crit_edges.append((u, v))
        Gc = nx.DiGraph()
        Gc.add_edges_from(crit_edges)

        sources = [n for n in Gc.nodes() if self.graph.in_degree(n) == 0]
        sinks = [n for n in Gc.nodes() if self.graph.out_degree(n) == 0]
        paths = []

        if not sources:
            sources = [n for n in self.graph.nodes() if self.graph.in_degree(n) == 0 and critical.get(n, False)]
        if not sinks:
            sinks = [n for n in self.graph.nodes() if self.graph.out_degree(n) == 0 and critical.get(n, False)]

        def dfs(path, node):
            if len(paths) >= limit:
                return
            if node in sinks or Gc.out_degree(node) == 0:
                paths.append(list(path))
                return
            for _, v in Gc.out_edges(node):
                path.append(v)
                dfs(path, v)
                path.pop()

        for s in sources:
            if s not in Gc:
                continue
            dfs([s], s)

        uniq = []
        seen = set()
        for p in paths:
            key = tuple(p)
            if key not in seen:
                uniq.append(p)
                seen.add(key)
        return uniq

    # ----------------- Render -----------------
    def _render_cpm_tab(self, clear_only=False):
        for i in self.tree_cpm.get_children():
            self.tree_cpm.delete(i)
        if clear_only or self.cpm_result_df.empty:
            self.lbl_cpm_info.config(text="Belum ada hasil.")
            return

        df = self.cpm_result_df.copy()
        for _, row in df.iterrows():
            vals = [
                row["Activity"],
                f"{row['Duration']:.2f}",
                row["Predecessors"],
                f"{row['ES']:.2f}",
                f"{row['EF']:.2f}",
                f"{row['LS']:.2f}",
                f"{row['LF']:.2f}",
                f"{row['Slack']:.2f}",
                row["Critical"],
            ]
            tags = ("critrow",) if row["Critical"] == "Yes" else ()
            self.tree_cpm.insert("", "end", values=vals, tags=tags)

        cp_one = " -> ".join(self.critical_path) if self.critical_path else "-"
        extra = ""
        if len(self.critical_paths_all) > 1:
            extra = f"\nTerdapat {len(self.critical_paths_all)} jalur kritis (lihat Ringkasan saat ekspor)."
        self.lbl_cpm_info.config(
            text=f"Durasi Proyek: {self.project_duration:.2f} {self.time_unit.get().lower()}\n"
                 f"Jalur Kritis (salah satu): {cp_one}{extra}"
        )

    def _render_network_tab(self, clear_only=False):
        self.ax_network.clear()
        if clear_only or self.graph.number_of_nodes() == 0:
            self.ax_network.text(0.5, 0.5, "Belum ada data untuk digambar.", ha="center", va="center")
            self.canvas_network.draw()
            return

        levels = self._topological_levels()
        pos = {}
        for lvl, nodes in enumerate(levels):
            y_positions = np.linspace(0, 1, num=len(nodes)+2)[1:-1] if nodes else []
            for i, n in enumerate(nodes):
                pos[n] = (lvl * 2.2, y_positions[i] if len(y_positions) else 0.5)

        node_colors = ["#e41a1c" if self.critical.get(n, False) else "#2563eb" for n in self.graph.nodes()]
        edge_colors = []
        for u, v in self.graph.edges():
            is_crit_edge = (self.critical.get(u, False) and self.critical.get(v, False)
                            and abs(self.EF.get(u, 0) - self.ES.get(v, 1)) < 1e-9)
            edge_colors.append("#e41a1c" if is_crit_edge else "#374151")

        nx.draw(self.graph, pos=pos, ax=self.ax_network,
                with_labels=False, node_color=node_colors, edge_color=edge_colors,
                node_size=1400, font_size=9, arrows=True, arrowsize=14, width=2)

        node_labels = {n: f"{n}\n(d={self.graph.nodes[n].get('duration',0):.2f})" for n in self.graph.nodes()}
        nx.draw_networkx_labels(self.graph, pos=pos, labels=node_labels, ax=self.ax_network, font_size=9, font_color="white")

        self.ax_network.set_title("Network Diagram (Merah = Jalur Kritis)")
        self.ax_network.axis("off")
        self.fig_network.tight_layout()
        self.canvas_network.draw()

    def _topological_levels(self):
        indeg = {n: self.graph.in_degree(n) for n in self.graph.nodes()}
        queue = deque([n for n, d in indeg.items() if d == 0])
        levels = []
        while queue:
            level_nodes = list(queue)
            levels.append(level_nodes)
            new_queue = deque()
            for n in level_nodes:
                for s in self.graph.successors(n):
                    indeg[s] -= 1
                    if indeg[s] == 0:
                        new_queue.append(s)
            queue = new_queue
        return levels

    def _render_gantt_tab(self, clear_only=False):
        self.ax_gantt.clear()
        if clear_only or not self.ES:
            self.ax_gantt.text(0.5, 0.5, "Belum ada data untuk digambar.", ha="center", va="center")
            self.canvas_gantt.draw()
            return

        unit = self.time_unit.get()
        factor = 1 if unit == "Hari" else 7  # minggu -> hari

        activities = sorted(self.ES.keys(), key=lambda n: (self.ES[n], n))
        y_pos = np.arange(len(activities))
        heights = 0.5

        is_calendar = False
        start_date = None
        if self.start_date_str.get().strip():
            try:
                start_date = datetime.strptime(self.start_date_str.get().strip(), DATE_FMT)
                is_calendar = True
            except Exception:
                is_calendar = False

        for i, act in enumerate(activities):
            start = self.ES[act]
            dur = float(self.graph.nodes[act].get("duration", 0.0))
            color = "#e41a1c" if self.critical.get(act, False) else "#2563eb"

            if is_calendar:
                left = start * factor
                width = dur * factor
                start_dt = start_date + timedelta(days=left)
                end_dt = start_dt + timedelta(days=width)
                self.ax_gantt.barh(i, width, left=matplotlib.dates.date2num(start_dt), height=heights,
                                   color=color, edgecolor="black", align="center")
                self.ax_gantt.text(matplotlib.dates.date2num(start_dt + (end_dt - start_dt)/2), i, act,
                                   va="center", ha="center", color="white", fontsize=8)
            else:
                self.ax_gantt.barh(i, dur, left=start, height=heights, color=color, edgecolor="black")
                self.ax_gantt.text(start + dur/2, i, act, va="center", ha="center", color="white", fontsize=8)

        self.ax_gantt.set_yticks(y_pos)
        self.ax_gantt.set_yticklabels(activities)
        if is_calendar:
            self.ax_gantt.xaxis_date()
            self.ax_gantt.set_xlabel("Tanggal")
            self.fig_gantt.autofmt_xdate()
        else:
            self.ax_gantt.set_xlabel(unit)
        self.ax_gantt.set_title("Gantt Chart (Merah = Jalur Kritis)")
        self.ax_gantt.invert_yaxis()
        self.ax_gantt.grid(axis="x", linestyle="--", alpha=0.4)

        self.fig_gantt.tight_layout()
        self.canvas_gantt.draw()

    # ----------------- Helpers -----------------
    def _on_mousewheel_vertical(self, event):
        # Windows
        try:
            delta = int(-1 * (event.delta / 120))
        except Exception:
            delta = -1
        self.right_canvas.yview_scroll(delta, "units")

    def _on_mousewheel_horizontal(self, event):
        # Shift + Wheel => horizontal
        try:
            delta = int(-1 * (event.delta / 120))
        except Exception:
            delta = -1
        self.right_canvas.xview_scroll(delta, "units")

    def _copy_table_to_clipboard(self):
        try:
            df = self.activities_df.copy()
            self.clipboard_clear()
            self.clipboard_append(df.to_csv(index=False))
            self._set_status("Tabel kegiatan disalin ke clipboard (CSV).")
        except Exception as e:
            messagebox.showerror("Gagal", str(e))

    def _copy_cpm_to_clipboard(self):
        try:
            df = self.cpm_result_df.copy()
            self.clipboard_clear()
            self.clipboard_append(df.to_csv(index=False))
            self._set_status("Hasil CPM disalin ke clipboard (CSV).")
        except Exception as e:
            messagebox.showerror("Gagal", str(e))

    def _sort_tree_cpm(self, col, descending):
        if self.cpm_result_df.empty:
            return
        df = self.cpm_result_df
        if col in ["Duration", "ES", "EF", "LS", "LF", "Slack"]:
            df = df.sort_values(by=col, ascending=not descending, na_position="last")
        else:
            df = df.sort_values(by=col, ascending=not descending, na_position="last",
                                key=lambda s: s.astype(str).str.lower())
        self.cpm_result_df = df.reset_index(drop=True)
        self._render_cpm_tab()
        self.tree_cpm.heading(col, command=lambda c=col: self._sort_tree_cpm(c, not descending))


def main():
    app = ProjectSchedulerApp()
    app.mainloop()


if __name__ == "__main__":
    main()