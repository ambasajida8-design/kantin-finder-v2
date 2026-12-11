# 🍱 KantinFinder — Smart Food Price Comparator

Project EAS Algoritma dan Pemrograman | Python + Streamlit + SQLite

## 1. Deskripsi Project

KantinFinder adalah aplikasi web berbasis **Streamlit** yang membantu mahasiswa:

- mencari makanan sesuai budget,
- membandingkan harga makanan yang sama dari beberapa kantin,
- menemukan pilihan makanan termurah,
- mengelola katalog menu (tambah, edit, hapus).

Semua data menu disimpan secara permanen di database **SQLite** (`kantinfinder.db`).

> ⚠️ Dataset awal di aplikasi ini adalah **data simulasi**, bukan harga kantin asli yang sudah diverifikasi.

## 2. Latar Belakang dan Tujuan

Mahasiswa sering harus mengatur uang makan harian dengan budget terbatas. Harga menu yang sama bisa berbeda di setiap kantin, sehingga sulit menentukan tempat makan yang paling hemat.

Tujuan aplikasi:

1. Membantu mahasiswa memilih makanan sesuai uang yang dimiliki.
2. Menunjukkan kantin dengan harga termurah untuk menu yang sama.
3. Memberikan rekomendasi menu secara transparan dengan algoritma Python biasa.
4. Menerapkan materi Algoritma dan Pemrograman: fungsi, class, perulangan, NumPy, dan validasi input.

**Aplikasi ini tidak menggunakan AI, API, API key, web scraping, ataupun internet.**

## 3. Fitur Aplikasi

| Halaman | Fungsi |
|---|---|
| 📊 Dashboard | Total menu, total kantin, harga termurah/termahal, rata-rata harga, jumlah menu sesuai budget, grafik harga per kantin, grafik jumlah menu per kategori, ringkasan statistik NumPy |
| 📋 Katalog Menu | Lihat semua menu, cari berdasarkan nama, filter kategori, tambah menu, edit menu/harga, hapus menu |
| 💰 Smart Budget Finder | Menampilkan menu dengan harga ≤ budget, urut dari termurah, beserta sisa uang. Ada simulasi budget bertahap (loop `while`) |
| ⚖️ Price Comparator | Membandingkan harga menu dengan nama yang sama di beberapa kantin, menampilkan selisih harga dan kantin termurah |
| ⭐ Smart Recommendation | Maksimal 3 menu termurah sesuai budget dan kategori, lengkap dengan alasan rekomendasi |

Budget diisi di **sidebar** dan dipakai oleh Dashboard, Smart Budget Finder, dan Smart Recommendation.

## 4. Teknologi yang Digunakan

- **Python** — bahasa pemrograman utama
- **Streamlit** — antarmuka web
- **SQLite3** — database (library bawaan Python, tidak perlu di-install)
- **Pandas** — pengolahan data tabel
- **NumPy** — perhitungan statistik harga
- **Plotly** — grafik interaktif

## 5. Struktur File

```text
KantinFinder/
│
├── app.py             # seluruh source code aplikasi
├── requirements.txt   # daftar library yang dibutuhkan
├── README.md          # dokumentasi
└── kantinfinder.db    # database SQLite (dibuat otomatis saat aplikasi dijalankan)
```

## 6. Persyaratan

- Python 3.9 atau lebih baru
- pip (pengelola paket Python)

## 7. Instalasi Dependency

Buka terminal di folder project, lalu jalankan:

```bash
pip install -r requirements.txt
```

## 8. Menjalankan Aplikasi

```bash
streamlit run app.py
```

Browser akan terbuka otomatis di alamat `http://localhost:8501`. Aplikasi tetap berjalan tanpa koneksi internet setelah library ter-install.

## 9. Cara Kerja Database SQLite

1. Saat aplikasi dijalankan, class `KantinFinder` memanggil method `init_database()`.
2. Jika file `kantinfinder.db` belum ada, SQLite membuatnya otomatis.
3. Jika tabel `menus` belum ada, tabel dibuat lalu diisi **data simulasi** (25 menu dari 4 kantin).
4. Jika tabel sudah ada, data awal **tidak** dimasukkan lagi. Jadi rerun Streamlit tidak membuat data dobel.
5. Setiap kali halaman ditampilkan, data menu dibaca ulang dari database dengan `get_menu_data()`. Dashboard, Budget Finder, Price Comparator, dan Recommendation selalu memakai data terbaru.
6. Tambah, edit, dan hapus langsung menjalankan `INSERT`, `UPDATE`, dan `DELETE` lalu `commit()`.
7. Semua query memakai **parameterized query** (tanda `?`) agar aman dari SQL injection.
8. Setiap koneksi ditutup dengan `conn.close()` di dalam blok `finally`, sehingga tetap ditutup walaupun terjadi error.

Karena data tersimpan di file `kantinfinder.db`, data **tidak hilang** ketika browser di-refresh atau aplikasi ditutup lalu dijalankan kembali.

`st.session_state` hanya dipakai untuk data sementara: halaman yang dipilih, budget, filter kategori, dan pesan sukses.

Jika semua menu dihapus, katalog akan kosong dan muncul tombol **📥 Muat Data Simulasi** untuk mengisi ulang data contoh. Untuk mengulang dari awal, hapus file `kantinfinder.db` lalu jalankan aplikasi lagi.

## 10. Struktur Tabel `menus`

| Kolom | Tipe | Keterangan |
|---|---|---|
| `id` | INTEGER | Primary Key, Auto Increment |
| `nama_tempat` | TEXT | Nama kantin atau tempat makan |
| `nama_menu` | TEXT | Nama makanan/minuman |
| `kategori` | TEXT | Nasi & Lauk, Mie & Bakso, Camilan, atau Minuman |
| `harga` | INTEGER | Harga dalam Rupiah (harus > 0) |

## 11. Penjelasan Class dan Method

Class **`KantinFinder`** mengurus semua operasi database.

| Method | Kegunaan |
|---|---|
| `__init__(db_path)` | Menyimpan lokasi database dan memanggil `init_database()` |
| `init_database()` | Membuat tabel `menus` dan mengisi data simulasi satu kali |
| `load_sample_data()` | Mengisi ulang data simulasi, hanya jika katalog kosong |
| `count_menu()` | Menghitung jumlah menu |
| `get_menu_data()` | Mengambil semua menu sebagai DataFrame Pandas |
| `get_menu_by_id(menu_id)` | Mengambil satu menu. Hasilnya `None` jika ID tidak valid atau tidak ada |
| `add_menu(...)` | Validasi lalu menambah menu baru |
| `update_menu(...)` | Validasi lalu mengubah menu, termasuk harga |
| `delete_menu(menu_id)` | Menghapus menu berdasarkan ID |

Method tambah/edit/hapus mengembalikan pasangan `(berhasil, pesan)` agar mudah ditampilkan di layar.

## 12. Penjelasan Fungsi Buatan Sendiri

| Fungsi | Kegunaan |
|---|---|
| `format_rupiah(angka)` | Mengubah `12000` menjadi `Rp12.000` |
| `clean_text(teks)` | Menghapus spasi berlebih pada teks input |
| `validate_menu_input(...)` | Memeriksa nama kantin, nama menu, kategori, dan harga |
| `validate_budget(budget)` | Memeriksa budget harus angka positif |
| `filter_by_budget(menus, budget, kategori)` | Memfilter menu ≤ budget, menghitung sisa uang, urut termurah |
| `calculate_price_summary(harga_list, budget)` | Statistik harga dengan NumPy |
| `count_by_category(menus)` | Menghitung jumlah menu per kategori |
| `get_comparable_names(menus)` | Mencari nama menu yang dijual di minimal 2 kantin |
| `compare_prices(menus, nama_menu)` | Membandingkan harga menu yang sama dan menghitung selisih |
| `get_recommendations(menus, budget, kategori)` | Memilih maksimal 3 menu termurah beserta alasannya |
| `simulate_budget_steps(...)` | Simulasi menaikkan budget bertahap (loop `while`) |

Selain itu ada fungsi tampilan seperti `page_dashboard()`, `page_katalog()`, `page_budget_finder()`, `page_comparator()`, `page_recommendation()`, dan `main()`.

## 13. Penjelasan Perulangan `while`

Terdapat di fungsi `simulate_budget_steps()` (halaman Smart Budget Finder → **Simulasi Budget Bertahap**).

```python
while jumlah_cocok < target and langkah < maks_langkah:
    langkah += 1
    budget += kenaikan
    jumlah_cocok = len(filter_by_budget(menus, budget))
```

Budget dinaikkan sedikit demi sedikit (misalnya Rp1.000) sampai jumlah menu yang cocok mencapai target. Loop **pasti berhenti** karena dua kondisi:

1. target jumlah menu sudah tercapai, atau
2. jumlah langkah sudah mencapai batas `maks_langkah` (20).

Hasilnya memberi tahu pengguna berapa tambahan uang yang dibutuhkan agar mendapat lebih banyak pilihan.

## 14. Penjelasan Perulangan `for`

Loop `for` dipakai di banyak tempat, contohnya:

- `filter_by_budget()` — memeriksa setiap menu satu per satu, apakah harganya ≤ budget dan kategorinya cocok.
- `count_by_category()` — menghitung jumlah menu tiap kategori untuk grafik dashboard.
- `get_comparable_names()` — mengelompokkan menu berdasarkan nama untuk mencari menu yang bisa dibandingkan.
- `compare_prices()` — mengambil menu dengan nama yang sama dan memberi nilai selisih harga.
- `get_recommendations()` — menyusun alasan untuk setiap rekomendasi.

## 15. Penjelasan Penggunaan NumPy

Fungsi `calculate_price_summary()` mengubah daftar harga menjadi `numpy.array`, lalu menghitung:

- `np.min()` → harga termurah
- `np.max()` → harga termahal
- `np.mean()` → rata-rata harga
- `np.median()` → median harga
- `np.std()` → standar deviasi
- `np.sum(harga <= budget)` → jumlah menu yang sesuai budget
- `budget - harga` → selisih setiap harga terhadap budget (operasi vektor)

Hasilnya tampil sebagai metric card dan tabel **Ringkasan Statistik (NumPy)** di Dashboard.

Fungsi `compare_prices()` juga memakai NumPy: `harga - np.min(harga)` untuk menghitung selisih setiap kantin terhadap harga termurah.

## 16. Penjelasan Validasi Input

| Kondisi | Penanganan |
|---|---|
| Nama kantin kosong | Ditolak: "Nama kantin tidak boleh kosong." |
| Nama menu kosong | Ditolak: "Nama menu tidak boleh kosong." |
| Harga nol, negatif, atau bukan angka | Ditolak: harga harus angka positif |
| Budget nol atau negatif | Halaman menampilkan pesan error |
| Kategori di luar daftar | Ditolak: kategori harus dari daftar |
| ID menu tidak ada saat edit/hapus | Pesan "Menu dengan ID ... tidak ditemukan." |
| Database kosong | Setiap halaman menampilkan informasi bahwa data kosong |
| Hasil pencarian kosong | Pesan bahwa tidak ada menu yang cocok |
| Error database | Ditangkap dengan `try/except sqlite3.Error` dan ditampilkan sebagai pesan error |

Penghapusan menu juga membutuhkan centang konfirmasi agar tidak terhapus tanpa sengaja.

## 17. Algoritma Smart Budget Finder

1. Pengguna mengisi budget di sidebar dan memilih kategori.
2. Budget divalidasi (harus > 0).
3. Data menu diambil dari SQLite.
4. `filter_by_budget()` memeriksa setiap menu dengan loop `for`: simpan jika `harga <= budget` dan kategori cocok.
5. Untuk setiap menu yang lolos, hitung `sisa_uang = budget - harga`.
6. Hasil diurutkan dari harga termurah.
7. Hasil ditampilkan dalam tabel dan grafik. Jika kosong, tampil pesan agar menaikkan budget atau mengganti kategori.

## 18. Cara Kerja Price Comparator

1. Program mencari nama menu yang dijual di **minimal 2 kantin** (`get_comparable_names()`).
2. Pengguna memilih salah satu nama menu.
3. `compare_prices()` hanya mengambil menu dengan nama yang **sama persis** (huruf besar/kecil diabaikan). Menu berbeda tidak dianggap sama.
4. NumPy menghitung selisih setiap harga terhadap harga termurah.
5. Hasil diurutkan dari termurah, lalu kantin termurah ditandai 🏆 dan ditampilkan di grafik.

## 19. Algoritma Smart Recommendation

1. Pengguna mengisi budget dan memilih kategori (atau "Semua").
2. Program memakai `filter_by_budget()` untuk mendapat menu yang cocok, sudah urut termurah.
3. Diambil maksimal 3 menu teratas.
4. Untuk setiap menu, program menyusun alasan berdasarkan perhitungan:
   - harga ≤ budget,
   - kategori sesuai preferensi,
   - peringkat termurah ke-berapa dari semua menu yang cocok,
   - selisih harga dengan pilihan berikutnya,
   - sisa uang dan persentasenya terhadap budget.
5. Jika tidak ada menu yang cocok, tampil pemberitahuan.

Rekomendasi hanya berasal dari data di SQLite. Program tidak mengarang menu atau harga.

## 20. Keterbatasan Aplikasi

- Data awal adalah **data simulasi**, bukan harga asli yang diperbarui secara real-time.
- Perbandingan harga hanya berdasarkan kesamaan nama menu. Porsi dan kualitas makanan tidak diperhitungkan.
- Belum ada fitur login, jadi semua pengguna di komputer yang sama memakai database yang sama.
- Rekomendasi hanya berdasarkan harga dan kategori, bukan rasa, gizi, atau jarak kantin.
- Database bersifat lokal (satu file), tidak tersinkron antar perangkat.
