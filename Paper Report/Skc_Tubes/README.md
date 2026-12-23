# Template Laporan IEEE: CII4K3 ML-Based Intrusion Detection (UNSW-NB15)

Template LaTeX format IEEE conference (2 kolom), blok penulis 5 anggota mengikuti contoh template Sikamcer (Telkom University). Batas laporan: 5-6 halaman.

## Cara upload ke Overleaf
1. Buka https://www.overleaf.com lalu login.
2. Klik **New Project > Upload Project**, pilih file `ieee-report.zip` (jangan di-extract dulu).
3. Overleaf otomatis compile `main.tex`. Kalau belum, klik **Recompile**.
   Compiler default (pdfLaTeX) sudah benar, tidak perlu diubah.

## Cara share ke teman sekelompok
1. Di project Overleaf, klik **Share** (kanan atas).
2. Masukkan email teman, pilih **Can edit**, lalu **Share**.
   Akun gratis Overleaf punya batas jumlah kolaborator, kalau mentok pakai
   opsi **Turn on link sharing** (link edit) lalu bagikan ke grup.
3. Pakai **Review > Track changes** dan **Comments** biar revisi gampang dilacak.

## Isi project
| File | Isi | Penanggung jawab |
|---|---|---|
| `main.tex` | Setting grup, judul, nama anggota, urutan section | Eval & report lead |
| `sections/00-abstract.tex` | Abstract (~150 kata, tulis paling akhir) | Eval & report lead |
| `sections/01-introduction.tex` | Introduction | Eval & report lead |
| `sections/02-dataset.tex` | Audit data, distribusi kelas, keputusan cleaning | Data lead (+ pipeline lead) |
| `sections/03-method.tex` | Model, tuning, imbalance, protokol evaluasi | Pipeline lead + modelling leads |
| `sections/04-results.tex` | Tabel Task A/B, confusion matrix, top-10 fitur | Modelling leads + eval lead |
| `sections/05-unseen.tex` | Tes serangan unseen (held-out attack) | Modelling lead 2 |
| `sections/06-discussion.tex` | Error analysis, keterbatasan dataset, tabel kelas | Semua, dikoordinir eval lead |
| `sections/07-conclusion.tex` | Kesimpulan | Eval & report lead |
| `sections/08-contribution-ai.tex` | Tabel kontribusi + pernyataan penggunaan AI | Eval & report lead |
| `refs.bib` | Daftar pustaka (2 paper UNSW-NB15 wajib sudah ada) | Semua |
| `figures/` | Gambar (lihat `figures/README.txt`) | Semua |

Tiap orang edit file section masing-masing biar tidak tabrakan.

## Yang harus diisi pertama kali
Di `main.tex`, bagian **GROUP CONFIGURATION**, ganti:
- `\groupno` → nomor grup (misal `G4`)
- `\assignedmodel` dan `\modelshort` → model grup (misal `Support Vector Machine (SVM)` dan `SVM`)
- `\heldout` → attack yang di-hold-out (misal `DoS`)

Semua tulisan **merah** di PDF = placeholder yang belum diisi. Cari juga kata
`TODO` (Ctrl+Shift+F di Overleaf) untuk lihat instruksi tiap section dan siapa
yang pegang. Sebelum submit, pastikan tidak ada teks merah lagi.

Kalau grup kalian G10 (Autoencoder, Task A only): hapus subsection Task B,
Tabel V-VI dan Fig. 2 di `sections/04-results.tex`.

## Tips biar tetap 5-6 halaman
- Abstract maks 150 kata, Introduction maks ~setengah kolom.
- Tabel Task A sudah lebar 2 kolom (`table*`), sisanya 1 kolom.
- Gambar pakai lebar 1 kolom; gabungkan confusion matrix kalau halaman lebih.
- Referensi model lain di `refs.bib` cuma muncul kalau di-`\cite`, jadi aman dibiarkan.
