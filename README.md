# Aplikasi Penjadwalan Proyek — CPM, Network Diagram, dan Gantt Chart (Tkinter)

Aplikasi desktop berbasis Python (Tkinter) untuk membantu menyusun jadwal proyek menggunakan metode Critical Path Method (CPM). Aplikasi ini mendukung:
- Input kegiatan (nama, durasi, dan dependensi)
- Perhitungan CPM (ES, EF, LS, LF, Slack)
- Penandaan Jalur Kritis (warna merah)
- Network Diagram (graf aktivitas) dan Gantt Chart interaktif
- Impor dari Excel dan ekspor hasil (tabel CPM, Network Diagram, Gantt Chart) ke Excel
- Simpan/muat proyek ke/dari file JSON
- Validasi dependensi (cek siklus dan pendahulu yang hilang)
- Scroll vertikal dan horizontal pada panel hasil (Shift + scroll untuk horizontal)

Didesain dengan antarmuka modern sederhana: header bar aksen, panel rapi, zebra stripes pada tabel, highlight baris kritis pada tabel CPM, toolbar interaktif pada diagram.

---

## Fitur Utama

- Input dan edit kegiatan:
  - Nama Kegiatan (unik)
  - Durasi (angka, >= 0)
  - Dependensi (daftar pendahulu, dipisah koma, mis. `A,B,C`)
- Tabel kegiatan (sortir, cari/filter, zebra stripes, double-click untuk edit)
- Perhitungan CPM:
  - ES, EF, LS, LF, Slack
  - Jalur Kritis otomatis (node/bar berwarna merah)
- Network Diagram:
  - Tata letak berlapis berdasarkan urutan topologis
  - Node jalur kritis merah, edge kritis merah
  - Toolbar (zoom/pan)
- Gantt Chart:
  - Berbasis unit waktu (Hari/Minggu)
  - Opsional menggunakan tanggal mulai (kalender) untuk sumbu waktu
- Impor/ekspor Excel:
  - Impor kegiatan dari Excel
  - Ekspor CPM + Network Diagram (gambar) + Gantt Chart (gambar)
- Simpan/Muat Proyek (JSON)
- Validasi dependensi (DAG, tanpa siklus)
- Scrollbar:
  - Tabel kegiatan: vertikal & horizontal
  - Panel hasil (kanan): vertikal & horizontal (Shift + scroll untuk horizontal)
- Tombol cepat:
  - Salin Tabel/CPM ke clipboard (CSV)
  - Ekspor template Excel kosong

Catatan: Fitur PERT telah dihapus agar aplikasi fokus pada CPM.

---

## Persyaratan Sistem

- Python 3.9 atau lebih baru
- OS: Windows, macOS, atau Linux
- Paket Python (lihat instalasi di bawah)

---

## Instalasi

1. Clone atau unduh source code (file berikut):
   - `project_scheduler_tkinter.py`
   - `requirements.txt`

2. Buat dan aktifkan virtual environment (opsional, direkomendasikan):
   ```bash
   python -m venv .venv
   # Windows
   .venv\Scripts\activate
   # macOS/Linux
   source .venv/bin/activate
   ```

3. Instal dependensi:
   ```bash
   pip install -r requirements.txt
   ```

4. Jalankan aplikasi:
   ```bash
   python project_scheduler_tkinter.py
   ```

---

## Penggunaan

### Alur Kerja Dasar
1. Tambahkan kegiatan di panel kiri:
   - Isi Nama Kegiatan, Durasi (angka), dan Dependensi (opsional, pisah dengan koma).
   - Klik “Tambah/Update”.
2. Ulangi untuk seluruh kegiatan.
3. (Opsional) Isi Tanggal Mulai (format `YYYY-MM-DD`) dan pilih Unit Waktu (Hari/Minggu) di bar atas.
4. Klik “Validasi” untuk memastikan tidak ada siklus dan semua pendahulu valid.
5. Klik “Hitung & Gambar”:
   - Tab “Hitung CPM” menampilkan tabel hasil (ES, EF, LS, LF, Slack, Critical).
   - Tab “Network Diagram” menampilkan graf aktivitas.
   - Tab “Gantt Chart” menampilkan jadwal batang. Kegiatan kritis ditandai merah.
6. Ekspor ke Excel via File → “Ekspor Hasil ke Excel…”.

### Struktur Antarmuka
- Panel Kiri: Form Input/Update kegiatan + tombol aksi.
- Panel Tengah: “Tabel Kegiatan” (sortir dengan klik header, filter di bar atas, double-click baris untuk muat ke form).
- Panel Kanan: Tab hasil (CPM, Network Diagram, Gantt Chart) dengan scrollbar vertikal & horizontal.
  - Gunakan Shift + scroll untuk geser horizontal.

### Impor dari Excel
- Menu: File → “Impor dari Excel…”
- Kolom wajib:
  - `Activity` (string)
  - `Duration` (angka)
  - `Dependencies` (string, opsional; nama pendahulu dipisah koma, mis. `A,B,C`)
- Nama kolom fleksibel (aplikasi mencoba memetakan otomatis dari variasi umum: “Nama/Kegiatan/Task”, “Durasi/Hari/Days”, “Dependensi/Predecessors/Pendahulu”).
- Data akan dibersihkan: trim spasi, normalisasi daftar dependensi.

### Ekspor ke Excel
- Menu: File → “Ekspor Hasil ke Excel…”
- Sheet yang dihasilkan:
  - `Kegiatan`: data input
  - `CPM`: hasil perhitungan (dengan conditional formatting untuk kolom Critical)
  - `NetworkData`: daftar edge graf
  - `Ringkasan`: durasi proyek, jalur kritis (salah satu), tanggal mulai, unit waktu
  - `NetworkDiagram`: gambar diagram jaringan
  - `GanttChart`: gambar diagram gantt

### Simpan/Muat Proyek
- File → “Simpan Proyek” (format `.json`)
- File → “Buka Proyek” untuk memulihkan data kegiatan, tanggal mulai, unit waktu.

### Validasi
- Edit → “Validasi Dependensi” untuk:
  - Mendeteksi siklus (graf harus DAG)
  - Memastikan semua pendahulu terdaftar sebagai kegiatan

---

## Format Data

- Activity: nama unik (huruf/angka/spasi diperbolehkan; disarankan singkat, mis. A, B, C atau “Desain UI”).
- Duration: angka >= 0 (boleh desimal).
- Dependencies: daftar nama kegiatan pendahulu, pisahkan dengan koma.
  - Contoh: `A,B,C` (tanpa spasi atau dengan spasi tidak masalah, akan dinormalisasi).

Contoh minimal (CSV/Excel):
```csv
Activity,Duration,Dependencies
A,5,
B,3,A
C,2,B
```

Contoh bercabang:
```csv
Activity,Duration,Dependencies
A,2,
B,4,A
C,3,A
D,5,B,C
E,6,A
F,2,D,E
```

---

## Tips dan Praktik Terbaik

- Hindari nama kegiatan duplikat.
- Durasi boleh desimal untuk ketelitian lebih tinggi.
- Dependensi gunakan koma `,` sebagai pemisah.
- Gunakan “Validasi” sebelum menghitung untuk meminimalkan error.
- Untuk Gantt berbasis tanggal, isi “Tanggal Mulai” (mis. `2025-11-01`).
- Unit waktu “Minggu” akan dikonversi ke hari (1 minggu = 7 hari) untuk plot berbasis tanggal.

---

## Pintasan Keyboard

- Ctrl + N: Proyek baru
- Ctrl + O: Buka proyek
- Ctrl + S: Simpan proyek
- Shift + Scroll: Geser horizontal panel hasil (kanan)

---

## Pemecahan Masalah (Troubleshooting)

- “Graf mengandung siklus”: Cek dependensi yang saling mengacu (mis. A → B → A). Perbaiki agar DAG.
- “Dependensi 'X' … tidak ditemukan”: Pastikan nama pendahulu ada di kolom Activity.
- Tidak muncul gambar di Excel: Pastikan ekspor selesai tanpa error dan Excel mendukung penyisipan gambar (engine `xlsxwriter` sudah disertakan).
- Tampilan tidak muat: Gunakan scrollbar (kanan/bawah) atau perbesar jendela. Anda juga bisa zoom/pan di toolbar plot.

---

## Build Standalone (Opsional)

Anda dapat membuat executable (mis. Windows) dengan PyInstaller:
```bash
pip install pyinstaller
pyinstaller --noconsole --name "ProjectScheduler" --add-data "project_scheduler_tkinter.py;." project_scheduler_tkinter.py
```
Catatan:
- Beberapa platform memerlukan penambahan data untuk Matplotlib. Lihat dokumentasi PyInstaller/Matplotlib jika terjadi error.

---

## Dependensi

Lihat `requirements.txt`:
```
pandas>=2.0.0
numpy>=1.24.0
matplotlib>=3.7.0
networkx>=3.0
xlsxwriter>=3.1.0
openpyxl>=3.1.0
```

---

## Batasan

- Hanya mendukung hubungan ketergantungan FS (finish-to-start) tanpa lead/lag.
- Tidak mencakup resource leveling atau penugasan sumber daya.
- Kalender kerja sederhana (hari kalender). Gantt berbasis tanggal tidak mengabaikan akhir pekan/hari libur.

---

## Kontak

Bila Anda ingin menambahkan fitur lain (tema gelap, ikon toolbar, pengaturan kalender kerja, ekspor PDF, dsb.), ajukan permintaan atau hubungi pengembang proyek.