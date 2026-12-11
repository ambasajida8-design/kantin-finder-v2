"""
KantinFinder - Smart Food Price Comparator
Project EAS Algoritma dan Pemrograman

Aplikasi Streamlit untuk mencari makanan sesuai budget, membandingkan harga
antar kantin, dan memberi rekomendasi menu termurah.

Aplikasi ini TIDAK memakai AI, API, maupun internet. Semua hasil dihitung
dengan algoritma Python biasa (filter, sorting, perhitungan selisih).

Peta ketentuan EAS di file ini:
  [EAS-FUNGSI]    format_rupiah(), clean_text(), validate_menu_input(),
                  validate_budget(), filter_by_budget(), calculate_price_summary(),
                  count_by_category(), get_comparable_names(), compare_prices(),
                  get_recommendations(), simulate_budget_steps()
  [EAS-CLASS]     class KantinFinder (method add_menu, update_menu, delete_menu,
                  get_menu_data, get_menu_by_id, dll.)
  [EAS-WHILE]     simulate_budget_steps()
  [EAS-FOR]       filter_by_budget(), count_by_category(), compare_prices(), dll.
  [EAS-NUMPY]     calculate_price_summary(), compare_prices()
  [EAS-VALIDASI]  validate_menu_input(), validate_budget(), get_menu_by_id()
"""

import os
import sqlite3

import numpy as np
import pandas as pd
import plotly.express as px
import streamlit as st

# ---------------------------------------------------------------------------
# KONSTANTA
# ---------------------------------------------------------------------------

# File database disimpan di folder yang sama dengan app.py
DB_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "kantinfinder.db")

KATEGORI_LIST = ["Nasi & Lauk", "Mie & Bakso", "Camilan", "Minuman"]

WARNA_UTAMA = "#0F766E"   # hijau toska
WARNA_AKSEN = "#F97316"   # oranye (untuk menandai harga termurah)

# Dataset awal (DATA SIMULASI, bukan harga kantin asli yang terverifikasi).
# Format: (nama_tempat, nama_menu, kategori, harga)
DATA_AWAL = [
    ("Kantin Pusat", "Nasi Pecel", "Nasi & Lauk", 10000),
    ("Kantin Pusat", "Nasi Goreng", "Nasi & Lauk", 13000),
    ("Kantin Pusat", "Ayam Geprek", "Nasi & Lauk", 14000),
    ("Kantin Pusat", "Mie Ayam", "Mie & Bakso", 12000),
    ("Kantin Pusat", "Es Teh", "Minuman", 3000),
    ("Kantin Pusat", "Gorengan", "Camilan", 2000),
    ("Kantin Teknik", "Nasi Pecel", "Nasi & Lauk", 9000),
    ("Kantin Teknik", "Nasi Goreng", "Nasi & Lauk", 12000),
    ("Kantin Teknik", "Ayam Geprek", "Nasi & Lauk", 15000),
    ("Kantin Teknik", "Bakso", "Mie & Bakso", 13000),
    ("Kantin Teknik", "Es Teh", "Minuman", 4000),
    ("Kantin Teknik", "Kopi Susu", "Minuman", 6000),
    ("Kantin Ekonomi", "Nasi Goreng", "Nasi & Lauk", 14000),
    ("Kantin Ekonomi", "Soto Ayam", "Nasi & Lauk", 12000),
    ("Kantin Ekonomi", "Mie Ayam", "Mie & Bakso", 11000),
    ("Kantin Ekonomi", "Bakso", "Mie & Bakso", 12000),
    ("Kantin Ekonomi", "Es Jeruk", "Minuman", 5000),
    ("Kantin Ekonomi", "Roti Bakar", "Camilan", 8000),
    ("Warung Bu Sri", "Nasi Pecel", "Nasi & Lauk", 8000),
    ("Warung Bu Sri", "Soto Ayam", "Nasi & Lauk", 10000),
    ("Warung Bu Sri", "Ayam Geprek", "Nasi & Lauk", 13000),
    ("Warung Bu Sri", "Mie Goreng", "Mie & Bakso", 10000),
    ("Warung Bu Sri", "Es Teh", "Minuman", 3000),
    ("Warung Bu Sri", "Es Jeruk", "Minuman", 4000),
    ("Warung Bu Sri", "Pisang Goreng", "Camilan", 5000),
]


# ---------------------------------------------------------------------------
# [EAS-CLASS] CLASS KANTINFINDER: semua operasi database SQLite
# ---------------------------------------------------------------------------

class KantinFinder:
    """Mengelola data menu di database SQLite (tambah, baca, ubah, hapus)."""

    def __init__(self, db_path=DB_PATH):
        self.db_path = db_path
        self.init_database()

    def _connect(self):
        """Membuka koneksi baru ke database."""
        return sqlite3.connect(self.db_path)

    def init_database(self):
        """Membuat tabel 'menus' jika belum ada.

        Dataset awal hanya dimasukkan SATU KALI, yaitu saat tabel baru dibuat.
        Jadi rerun Streamlit tidak akan menduplikasi data, dan jika pengguna
        menghapus semua menu, data simulasi tidak muncul lagi secara diam-diam.
        """
        conn = self._connect()
        try:
            cursor = conn.cursor()
            cursor.execute(
                "SELECT name FROM sqlite_master WHERE type='table' AND name='menus'"
            )
            tabel_sudah_ada = cursor.fetchone() is not None

            if not tabel_sudah_ada:
                cursor.execute(
                    """
                    CREATE TABLE menus (
                        id INTEGER PRIMARY KEY AUTOINCREMENT,
                        nama_tempat TEXT NOT NULL,
                        nama_menu TEXT NOT NULL,
                        kategori TEXT NOT NULL,
                        harga INTEGER NOT NULL CHECK (harga > 0)
                    )
                    """
                )
                cursor.executemany(
                    "INSERT INTO menus (nama_tempat, nama_menu, kategori, harga) "
                    "VALUES (?, ?, ?, ?)",
                    DATA_AWAL,
                )
            conn.commit()
        finally:
            conn.close()

    def load_sample_data(self):
        """Memasukkan data simulasi secara manual (hanya jika tabel kosong)."""
        if self.count_menu() > 0:
            return False, "Data simulasi tidak dimuat karena katalog masih berisi menu."
        conn = self._connect()
        try:
            conn.executemany(
                "INSERT INTO menus (nama_tempat, nama_menu, kategori, harga) "
                "VALUES (?, ?, ?, ?)",
                DATA_AWAL,
            )
            conn.commit()
            return True, f"{len(DATA_AWAL)} menu simulasi berhasil dimuat."
        except sqlite3.Error as error:
            return False, f"Kesalahan database: {error}"
        finally:
            conn.close()

    def count_menu(self):
        """Menghitung jumlah menu di database."""
        conn = self._connect()
        try:
            return conn.execute("SELECT COUNT(*) FROM menus").fetchone()[0]
        finally:
            conn.close()

    def get_menu_data(self):
        """Mengambil seluruh menu terbaru dari database sebagai DataFrame."""
        conn = self._connect()
        try:
            return pd.read_sql_query(
                "SELECT id, nama_tempat, nama_menu, kategori, harga "
                "FROM menus ORDER BY id",
                conn,
            )
        finally:
            conn.close()

    def get_menu_by_id(self, menu_id):
        """Mengambil satu menu berdasarkan ID. Hasil None jika ID tidak valid."""
        # [EAS-VALIDASI] ID harus bilangan bulat positif
        try:
            menu_id = int(menu_id)
        except (TypeError, ValueError):
            return None
        if menu_id <= 0:
            return None

        conn = self._connect()
        try:
            row = conn.execute(
                "SELECT id, nama_tempat, nama_menu, kategori, harga "
                "FROM menus WHERE id = ?",
                (menu_id,),
            ).fetchone()
        finally:
            conn.close()

        if row is None:
            return None
        return {
            "id": row[0],
            "nama_tempat": row[1],
            "nama_menu": row[2],
            "kategori": row[3],
            "harga": row[4],
        }

    def is_duplicate(self, nama_tempat, nama_menu, kecuali_id=0):
        """Mencari pasangan kantin dan menu yang sama, kecuali baris yang diedit."""
        conn = self._connect()
        try:
            conn.create_function("nama_normal", 1, lambda nama: clean_text(nama).casefold())
            jumlah = conn.execute(
                "SELECT COUNT(*) FROM menus WHERE id != ? "
                "AND nama_normal(nama_tempat) = nama_normal(?) "
                "AND nama_normal(nama_menu) = nama_normal(?)",
                (kecuali_id, nama_tempat, nama_menu),
            ).fetchone()[0]
            return jumlah > 0
        finally:
            conn.close()

    def add_menu(self, nama_tempat, nama_menu, kategori, harga):
        """Menambahkan menu baru. Mengembalikan (berhasil, pesan)."""
        errors = validate_menu_input(nama_tempat, nama_menu, kategori, harga)
        if errors:
            return False, " ".join(errors)

        conn = self._connect()
        try:
            # Kunci penulisan sebelum pemeriksaan agar dua sesi tidak menyimpan duplikat.
            conn.execute("BEGIN IMMEDIATE")
            if self.is_duplicate(nama_tempat, nama_menu):
                return False, "Nama menu sudah terdaftar di kantin ini."
            conn.execute(
                "INSERT INTO menus (nama_tempat, nama_menu, kategori, harga) "
                "VALUES (?, ?, ?, ?)",
                (clean_text(nama_tempat), clean_text(nama_menu), kategori, int(harga)),
            )
            conn.commit()
            return True, f"Menu '{clean_text(nama_menu)}' berhasil ditambahkan."
        except sqlite3.Error as error:
            return False, f"Kesalahan database: {error}"
        finally:
            conn.close()

    def update_menu(self, menu_id, nama_tempat, nama_menu, kategori, harga):
        """Memperbarui menu (termasuk harga). Mengembalikan (berhasil, pesan)."""
        if self.get_menu_by_id(menu_id) is None:
            return False, f"Menu dengan ID {menu_id} tidak ditemukan."

        errors = validate_menu_input(nama_tempat, nama_menu, kategori, harga)
        if errors:
            return False, " ".join(errors)

        conn = self._connect()
        try:
            conn.execute("BEGIN IMMEDIATE")
            if self.is_duplicate(nama_tempat, nama_menu, kecuali_id=menu_id):
                return False, "Nama menu sudah terdaftar di kantin ini."
            cursor = conn.execute(
                "UPDATE menus SET nama_tempat = ?, nama_menu = ?, kategori = ?, harga = ? "
                "WHERE id = ?",
                (clean_text(nama_tempat), clean_text(nama_menu), kategori,
                 int(harga), int(menu_id)),
            )
            conn.commit()
            if not cursor.rowcount:
                return False, f"Menu dengan ID {menu_id} tidak ditemukan."
            return True, f"Menu ID {menu_id} berhasil diperbarui."
        except sqlite3.Error as error:
            return False, f"Kesalahan database: {error}"
        finally:
            conn.close()

    def delete_menu(self, menu_id):
        """Menghapus menu berdasarkan ID. Mengembalikan (berhasil, pesan)."""
        menu = self.get_menu_by_id(menu_id)
        if menu is None:
            return False, f"Menu dengan ID {menu_id} tidak ditemukan."

        conn = self._connect()
        try:
            conn.execute("DELETE FROM menus WHERE id = ?", (int(menu_id),))
            conn.commit()
            return True, f"Menu '{menu['nama_menu']}' ({menu['nama_tempat']}) berhasil dihapus."
        except sqlite3.Error as error:
            return False, f"Kesalahan database: {error}"
        finally:
            conn.close()


# ---------------------------------------------------------------------------
# [EAS-FUNGSI] FUNGSI BUATAN SENDIRI
# ---------------------------------------------------------------------------

def format_rupiah(angka):
    """Mengubah angka menjadi format Rupiah, contoh 12000 -> 'Rp12.000'."""
    angka = int(round(float(angka)))
    teks = f"{abs(angka):,}".replace(",", ".")
    if angka < 0:
        return f"-Rp{teks}"
    return f"Rp{teks}"


def clean_text(teks):
    """Menghapus spasi berlebih di awal, akhir, dan tengah teks."""
    return " ".join(str(teks).split())


def validate_menu_input(nama_tempat, nama_menu, kategori, harga):
    """[EAS-VALIDASI] Memeriksa input menu. Mengembalikan daftar pesan error."""
    errors = []
    if not clean_text(nama_tempat):
        errors.append("Nama kantin tidak boleh kosong.")
    if not clean_text(nama_menu):
        errors.append("Nama menu tidak boleh kosong.")
    if kategori not in KATEGORI_LIST:
        errors.append("Kategori harus dipilih dari daftar yang tersedia.")

    try:
        harga_angka = float(harga)
        if harga_angka <= 0:
            errors.append("Harga harus berupa angka positif (lebih dari 0).")
        elif harga_angka != int(harga_angka):
            errors.append("Harga harus berupa bilangan bulat Rupiah.")
    except (TypeError, ValueError):
        errors.append("Harga harus berupa angka.")
    return errors


def validate_budget(budget):
    """[EAS-VALIDASI] Budget harus angka positif. Mengembalikan (valid, pesan)."""
    try:
        budget = float(budget)
    except (TypeError, ValueError):
        return False, "Budget harus berupa angka."
    if not np.isfinite(budget) or budget <= 0:
        return False, "Budget harus berupa angka positif (lebih dari 0)."
    return True, ""


def filter_by_budget(menus, budget, kategori="Semua"):
    """[EAS-FOR] Memfilter menu yang harganya <= budget, lalu urut termurah.

    menus  : list of dict hasil dari database
    hasil  : list of dict + kolom 'sisa_uang'
    """
    hasil = []
    for menu in menus:
        cocok_harga = menu["harga"] <= budget
        cocok_kategori = kategori == "Semua" or menu["kategori"] == kategori
        if cocok_harga and cocok_kategori:
            data = dict(menu)
            data["sisa_uang"] = budget - menu["harga"]
            hasil.append(data)

    hasil.sort(key=lambda item: item["harga"])
    return hasil


def calculate_price_summary(harga_list, budget):
    """[EAS-NUMPY] Menghitung statistik harga menggunakan numpy.array."""
    if len(harga_list) == 0:
        return None

    harga = np.array(harga_list, dtype=float)
    selisih_budget = budget - harga          # operasi vektor NumPy
    return {
        "jumlah": int(harga.size),
        "minimum": float(np.min(harga)),
        "maksimum": float(np.max(harga)),
        "rata_rata": float(np.mean(harga)),
        "median": float(np.median(harga)),
        "std": float(np.std(harga)),
        "jumlah_sesuai_budget": int(np.sum(harga <= budget)),
        "selisih_budget": selisih_budget,
    }


def rank_kantin(menus):
    """Mengurutkan kantin berdasarkan rata-rata harga, lalu nama jika seri."""
    kelompok = {}
    for menu in menus:
        nama = clean_text(menu["nama_tempat"])
        kelompok.setdefault(nama.casefold(), (nama, []))[1].append(menu["harga"])

    hasil = []
    for nama, harga in kelompok.values():
        rata_rata = np.mean(np.array(harga, dtype=float))
        hasil.append({"Nama Kantin": nama, "Jumlah Menu": len(harga),
                      "Rata-rata Harga": float(rata_rata)})
    hasil.sort(key=lambda row: (row["Rata-rata Harga"], row["Nama Kantin"].casefold()))
    for urutan, row in enumerate(hasil, start=1):
        row["Ranking"] = urutan
    return hasil


def weekly_plan(menus, budget_mingguan, maks_hari=7):
    """Satu pembelian menu termurah per hari untuk memaksimalkan jumlah hari."""
    valid, _ = validate_budget(budget_mingguan)
    if not valid:
        return [], 0, 0, 0
    sisa = float(budget_mingguan)
    pilihan = sorted(menus, key=lambda menu: menu["harga"])
    rencana = []
    total = 0
    while pilihan and len(rencana) < min(maks_hari, 7):
        menu = pilihan[0]
        if menu["harga"] > sisa:
            break
        total += menu["harga"]
        sisa -= menu["harga"]
        rencana.append({"Hari": len(rencana) + 1, **menu})
    return rencana, total, sisa, len(rencana)


def count_by_category(menus):
    """[EAS-FOR] Menghitung jumlah menu pada setiap kategori."""
    jumlah = {}
    for kategori in KATEGORI_LIST:
        jumlah[kategori] = 0
    for menu in menus:
        jumlah[menu["kategori"]] = jumlah.get(menu["kategori"], 0) + 1
    return jumlah


def get_comparable_names(menus):
    """[EAS-FOR] Mencari nama menu yang dijual di minimal 2 tempat berbeda."""
    tempat_per_menu = {}
    nama_tampil = {}
    for menu in menus:
        kunci = menu["nama_menu"].strip().lower()
        if kunci not in tempat_per_menu:
            tempat_per_menu[kunci] = set()
            nama_tampil[kunci] = menu["nama_menu"]
        tempat_per_menu[kunci].add(menu["nama_tempat"].strip().lower())

    hasil = []
    for kunci, daftar_tempat in tempat_per_menu.items():
        if len(daftar_tempat) >= 2:
            hasil.append(nama_tampil[kunci])
    return sorted(hasil)


def compare_prices(menus, nama_menu):
    """[EAS-FOR + EAS-NUMPY] Membandingkan harga menu dengan nama yang SAMA."""
    target = nama_menu.strip().lower()
    hasil = []
    for menu in menus:
        if menu["nama_menu"].strip().lower() == target:
            hasil.append(dict(menu))

    if not hasil:
        return []

    harga = np.array([item["harga"] for item in hasil])
    selisih = harga - np.min(harga)          # selisih terhadap harga termurah
    for index, item in enumerate(hasil):
        item["selisih"] = int(selisih[index])
        item["termurah"] = bool(selisih[index] == 0)

    hasil.sort(key=lambda item: item["harga"])
    return hasil


def get_recommendations(menus, budget, kategori="Semua", maksimal=3):
    """[EAS-FOR] Rekomendasi maksimal 3 menu termurah + alasan transparan."""
    cocok = filter_by_budget(menus, budget, kategori)
    rekomendasi = []
    for urutan, menu in enumerate(cocok[:maksimal], start=1):
        persen_sisa = menu["sisa_uang"] / budget * 100
        alasan = [
            f"Harga {format_rupiah(menu['harga'])} masih di bawah atau sama dengan "
            f"budget {format_rupiah(budget)}.",
        ]
        if kategori == "Semua":
            alasan.append("Dipilih dari semua kategori makanan.")
        else:
            alasan.append(f"Kategori '{menu['kategori']}' sesuai preferensi kamu.")
        alasan.append(f"Peringkat termurah ke-{urutan} dari {len(cocok)} menu yang cocok.")
        if urutan < len(cocok):
            menu_berikut = cocok[urutan]
            beda = menu_berikut["harga"] - menu["harga"]
            if beda > 0:
                alasan.append(
                    f"Lebih murah {format_rupiah(beda)} dibanding pilihan berikutnya "
                    f"({menu_berikut['nama_menu']} - {menu_berikut['nama_tempat']})."
                )
            else:
                alasan.append("Harganya sama dengan pilihan berikutnya.")
        alasan.append(f"Sisa uang {format_rupiah(menu['sisa_uang'])} ({persen_sisa:.0f}% dari budget).")

        data = dict(menu)
        data["urutan"] = urutan
        data["alasan"] = alasan
        rekomendasi.append(data)
    return rekomendasi


def simulate_budget_steps(menus, budget_awal, kenaikan=1000, target=3, maks_langkah=20):
    """[EAS-WHILE] Simulasi menaikkan budget sedikit demi sedikit.

    Loop berhenti jika:
      1. jumlah menu yang cocok sudah mencapai target, ATAU
      2. jumlah langkah sudah mencapai batas maks_langkah.
    Karena ada batas langkah, loop ini pasti berhenti (tidak membuat app freeze).
    """
    langkah = 0
    budget = budget_awal
    jumlah_cocok = len(filter_by_budget(menus, budget))
    riwayat = [{"Langkah": langkah, "Budget": format_rupiah(budget), "Jumlah Menu Cocok": jumlah_cocok}]

    while jumlah_cocok < target and langkah < maks_langkah:
        langkah += 1
        budget += kenaikan
        jumlah_cocok = len(filter_by_budget(menus, budget))
        riwayat.append({"Langkah": langkah, "Budget": format_rupiah(budget), "Jumlah Menu Cocok": jumlah_cocok})

    tercapai = jumlah_cocok >= target
    return riwayat, budget, tercapai


# ---------------------------------------------------------------------------
# FUNGSI BANTU TAMPILAN
# ---------------------------------------------------------------------------

def to_display_table(rows, kolom):
    """Membuat DataFrame rapi untuk ditampilkan, harga diformat Rupiah."""
    tabel = pd.DataFrame(rows)
    if tabel.empty:
        return tabel
    for nama_kolom in ["harga", "sisa_uang", "selisih"]:
        if nama_kolom in tabel.columns:
            tabel[nama_kolom] = tabel[nama_kolom].apply(format_rupiah)
    tabel = tabel[list(kolom.keys())].rename(columns=kolom)
    return tabel


def set_flash(pesan):
    """Menyimpan pesan sukses sementara agar tetap tampil setelah st.rerun()."""
    st.session_state["flash"] = pesan


def apply_style():
    st.markdown(
        f"""
        <style>
        .block-container {{ padding-top: 2rem; padding-bottom: 2rem; max-width: 1200px; }}
        div[data-testid="stMetric"] {{
            background: rgba(15, 118, 110, 0.06);
            border: 1px solid rgba(15, 118, 110, 0.25);
            border-radius: 12px;
            padding: 14px 18px;
        }}
        div[data-testid="stMetricLabel"] p {{ font-weight: 600; }}
        .kf-badge {{
            display: inline-block; padding: 2px 10px; border-radius: 999px;
            background: {WARNA_AKSEN}22; color: {WARNA_AKSEN};
            font-size: 0.8rem; font-weight: 600;
        }}
        </style>
        """,
        unsafe_allow_html=True,
    )


# ---------------------------------------------------------------------------
# HALAMAN: DASHBOARD
# ---------------------------------------------------------------------------

def page_dashboard(df, budget):
    st.title("📊 Dashboard")
    st.caption("Ringkasan seluruh menu yang tersimpan di database SQLite.")

    if df.empty:
        st.info("Database masih kosong. Tambahkan menu di halaman **Katalog Menu**.")
        return

    menus = df.to_dict("records")
    ringkasan = calculate_price_summary(df["harga"].tolist(), budget)

    col1, col2, col3 = st.columns(3)
    col1.metric("🍽️ Total Menu", ringkasan["jumlah"])
    col2.metric("🏪 Total Kantin", df["nama_tempat"].nunique())
    col3.metric("💰 Sesuai Budget", f"{ringkasan['jumlah_sesuai_budget']} menu",
                help=f"Jumlah menu dengan harga ≤ {format_rupiah(budget)}")

    col4, col5, col6 = st.columns(3)
    col4.metric("⬇️ Harga Termurah", format_rupiah(ringkasan["minimum"]))
    col5.metric("⬆️ Harga Termahal", format_rupiah(ringkasan["maksimum"]))
    col6.metric("📈 Rata-rata Harga", format_rupiah(ringkasan["rata_rata"]))

    st.write("")
    kiri, kanan = st.columns(2)

    with kiri:
        st.subheader("Perbandingan Harga per Kantin")
        per_kantin = (
            df.groupby("nama_tempat")["harga"]
            .agg(["min", "mean", "max"])
            .reset_index()
            .rename(columns={"nama_tempat": "Kantin", "min": "Termurah",
                             "mean": "Rata-rata", "max": "Termahal"})
        )
        per_kantin_long = per_kantin.melt(id_vars="Kantin", var_name="Jenis", value_name="Harga")
        fig = px.bar(
            per_kantin_long, x="Kantin", y="Harga", color="Jenis", barmode="group",
            color_discrete_sequence=[WARNA_AKSEN, WARNA_UTAMA, "#94A3B8"],
        )
        fig.update_layout(height=380, margin=dict(l=10, r=10, t=10, b=10),
                          yaxis_title="Harga (Rp)", xaxis_title="", legend_title="")
        st.plotly_chart(fig, width="stretch")

    with kanan:
        st.subheader("Jumlah Menu per Kategori")
        jumlah_kategori = count_by_category(menus)
        data_kategori = pd.DataFrame(
            {"Kategori": list(jumlah_kategori.keys()), "Jumlah": list(jumlah_kategori.values())}
        )
        fig2 = px.bar(data_kategori, x="Kategori", y="Jumlah", text="Jumlah",
                      color_discrete_sequence=[WARNA_UTAMA])
        fig2.update_layout(height=380, margin=dict(l=10, r=10, t=10, b=10),
                           yaxis_title="Jumlah Menu", xaxis_title="")
        st.plotly_chart(fig2, width="stretch")

    st.subheader("Ranking Kantin Paling Hemat")
    ranking = pd.DataFrame(rank_kantin(menus), columns=[
        "Ranking", "Nama Kantin", "Jumlah Menu", "Rata-rata Harga"
    ])
    ranking["Rata-rata Harga"] = ranking["Rata-rata Harga"].apply(format_rupiah)
    st.dataframe(ranking, hide_index=True, width="stretch")

    st.subheader("🧮 Ringkasan Statistik (NumPy)")
    selisih = ringkasan["selisih_budget"]
    statistik = pd.DataFrame(
        {
            "Statistik": ["Harga minimum", "Harga maksimum", "Rata-rata", "Median",
                          "Standar deviasi", "Rata-rata selisih terhadap budget"],
            "Nilai": [format_rupiah(ringkasan["minimum"]), format_rupiah(ringkasan["maksimum"]),
                      format_rupiah(ringkasan["rata_rata"]), format_rupiah(ringkasan["median"]),
                      format_rupiah(ringkasan["std"]), format_rupiah(np.mean(selisih))],
        }
    )
    st.dataframe(statistik, hide_index=True, width="stretch")
    st.caption("Selisih terhadap budget = budget − harga (positif berarti uang masih tersisa).")


# ---------------------------------------------------------------------------
# HALAMAN: KATALOG MENU
# ---------------------------------------------------------------------------

def page_katalog(finder, df):
    st.title("📋 Katalog Menu")
    st.warning("Dataset awal merupakan **data simulasi**, bukan harga kantin real-time yang sudah diverifikasi.",
               icon="⚠️")

    tab_lihat, tab_tambah, tab_edit, tab_hapus = st.tabs(
        ["📋 Daftar Menu", "➕ Tambah Menu", "✏️ Edit Menu / Harga", "🗑️ Hapus Menu"]
    )

    # ----- Daftar menu -----
    with tab_lihat:
        if df.empty:
            st.info("Katalog masih kosong. Tambahkan menu baru atau muat ulang data simulasi.")
            if st.button("📥 Muat Data Simulasi"):
                berhasil, pesan = finder.load_sample_data()
                if berhasil:
                    set_flash(pesan)
                    st.rerun()
                else:
                    st.error(pesan)
        else:
            col1, col2 = st.columns([2, 1])
            kata_kunci = col1.text_input("🔍 Cari nama menu", placeholder="contoh: nasi")
            filter_kategori = col2.selectbox("Filter kategori", ["Semua"] + KATEGORI_LIST,
                                             key="filter_kategori")

            hasil = df.copy()
            if kata_kunci.strip():
                hasil = hasil[hasil["nama_menu"].str.contains(kata_kunci.strip(), case=False, regex=False)]
            if filter_kategori != "Semua":
                hasil = hasil[hasil["kategori"] == filter_kategori]

            if hasil.empty:
                st.info("Tidak ada menu yang cocok dengan pencarian atau filter.")
            else:
                st.caption(f"Menampilkan {len(hasil)} dari {len(df)} menu.")
                tabel = to_display_table(
                    hasil.to_dict("records"),
                    {"id": "ID", "nama_tempat": "Kantin", "nama_menu": "Menu",
                     "kategori": "Kategori", "harga": "Harga"},
                )
                st.dataframe(tabel, hide_index=True, width="stretch")
                katalog = hasil.rename(columns={
                    "id": "ID", "nama_tempat": "Kantin", "nama_menu": "Menu",
                    "kategori": "Kategori", "harga": "Harga"
                })
                st.download_button("Download Katalog CSV",
                                   data=katalog.to_csv(index=False).encode("utf-8-sig"),
                                   file_name="kantinfinder_katalog.csv", mime="text/csv")

    # ----- Tambah menu -----
    with tab_tambah:
        with st.form("form_tambah", clear_on_submit=True):
            col1, col2 = st.columns(2)
            nama_tempat = col1.text_input("Nama kantin / tempat makan")
            nama_menu = col2.text_input("Nama menu")
            col3, col4 = st.columns(2)
            kategori = col3.selectbox("Kategori", KATEGORI_LIST)
            harga = col4.number_input("Harga (Rp)", value=10000, step=500)
            simpan = st.form_submit_button("💾 Simpan Menu", type="primary")

        if simpan:
            berhasil, pesan = finder.add_menu(nama_tempat, nama_menu, kategori, harga)
            if berhasil:
                set_flash(pesan)
                st.rerun()
            else:
                st.error(pesan)

    # ----- Edit menu -----
    with tab_edit:
        if df.empty:
            st.info("Belum ada menu yang dapat diedit.")
        else:
            edit_id = st.number_input("Masukkan ID menu yang akan diedit",
                                      value=int(df["id"].min()), step=1, key="edit_id")
            menu = finder.get_menu_by_id(edit_id)
            if menu is None:
                st.error(f"Menu dengan ID {int(edit_id)} tidak ditemukan. Lihat ID di tab Daftar Menu.")
            else:
                with st.form(f"form_edit_{menu['id']}"):
                    col1, col2 = st.columns(2)
                    e_tempat = col1.text_input("Nama kantin / tempat makan", value=menu["nama_tempat"])
                    e_menu = col2.text_input("Nama menu", value=menu["nama_menu"])
                    col3, col4 = st.columns(2)
                    index_kategori = KATEGORI_LIST.index(menu["kategori"]) if menu["kategori"] in KATEGORI_LIST else 0
                    e_kategori = col3.selectbox("Kategori", KATEGORI_LIST, index=index_kategori)
                    e_harga = col4.number_input("Harga (Rp)", value=int(menu["harga"]), step=500)
                    ubah = st.form_submit_button("💾 Simpan Perubahan", type="primary")

                if ubah:
                    berhasil, pesan = finder.update_menu(menu["id"], e_tempat, e_menu, e_kategori, e_harga)
                    if berhasil:
                        set_flash(pesan)
                        st.rerun()
                    else:
                        st.error(pesan)

    # ----- Hapus menu -----
    with tab_hapus:
        if df.empty:
            st.info("Belum ada menu yang dapat dihapus.")
        else:
            hapus_id = st.number_input("Masukkan ID menu yang akan dihapus",
                                       value=int(df["id"].min()), step=1, key="hapus_id")
            menu = finder.get_menu_by_id(hapus_id)
            if menu is None:
                st.error(f"Menu dengan ID {int(hapus_id)} tidak ditemukan. Lihat ID di tab Daftar Menu.")
            else:
                st.markdown(
                    f"**{menu['nama_menu']}** — {menu['nama_tempat']} · {menu['kategori']} · "
                    f"{format_rupiah(menu['harga'])}"
                )
                yakin = st.checkbox("Saya yakin ingin menghapus menu ini", key=f"yakin_{menu['id']}")
                if st.button("🗑️ Hapus Menu", type="primary", disabled=not yakin):
                    berhasil, pesan = finder.delete_menu(menu["id"])
                    if berhasil:
                        set_flash(pesan)
                        st.rerun()
                    else:
                        st.error(pesan)


# ---------------------------------------------------------------------------
# HALAMAN: SMART BUDGET FINDER
# ---------------------------------------------------------------------------

def page_budget_finder(df, budget):
    st.title("💰 Smart Budget Finder")
    st.caption("Temukan makanan yang bisa dibeli dengan uang yang kamu punya.")

    valid, pesan = validate_budget(budget)
    if not valid:
        st.error(pesan)
        return
    if df.empty:
        st.info("Database masih kosong. Tambahkan menu terlebih dahulu.")
        return

    kategori = st.selectbox("Pilih kategori", ["Semua"] + KATEGORI_LIST, key="kategori_budget")
    menus = df.to_dict("records")
    hasil = filter_by_budget(menus, budget, kategori)

    st.markdown(f"Budget kamu: **{format_rupiah(budget)}** · Kategori: **{kategori}**")

    if not hasil:
        st.warning(f"Tidak ada menu kategori '{kategori}' dengan harga ≤ {format_rupiah(budget)}. "
                   "Coba naikkan budget atau pilih kategori lain.")
    else:
        st.success(f"Ditemukan {len(hasil)} menu yang sesuai budget (diurutkan dari termurah).")
        tabel = to_display_table(
            hasil,
            {"nama_menu": "Menu", "nama_tempat": "Kantin", "kategori": "Kategori",
             "harga": "Harga", "sisa_uang": "Sisa Uang"},
        )
        st.dataframe(tabel, hide_index=True, width="stretch")

        grafik = pd.DataFrame(hasil)
        grafik["Label"] = grafik["nama_menu"] + " (" + grafik["nama_tempat"] + ")"
        fig = px.bar(grafik, x="harga", y="Label", orientation="h",
                     color_discrete_sequence=[WARNA_UTAMA])
        fig.add_vline(x=budget, line_dash="dash", line_color=WARNA_AKSEN,
                      annotation_text="Budget", annotation_position="top")
        fig.update_layout(height=max(300, 32 * len(grafik)), margin=dict(l=10, r=10, t=30, b=10),
                          xaxis_title="Harga (Rp)", yaxis_title="",
                          yaxis={"categoryorder": "total descending"})
        st.plotly_chart(fig, width="stretch")

    with st.expander("🔁 Simulasi Budget Bertahap (loop while)"):
        st.write("Simulasi menaikkan budget sedikit demi sedikit sampai jumlah menu "
                 "yang cocok mencapai target, dengan batas maksimal 20 langkah.")
        col1, col2 = st.columns(2)
        target = col1.number_input("Target jumlah pilihan menu", min_value=1, max_value=50, value=5, step=1)
        kenaikan = col2.number_input("Kenaikan budget per langkah (Rp)", min_value=500,
                                     max_value=10000, value=1000, step=500)
        riwayat, budget_akhir, tercapai = simulate_budget_steps(menus, budget, int(kenaikan), int(target))
        st.dataframe(pd.DataFrame(riwayat), hide_index=True, width="stretch")
        if tercapai:
            tambahan = budget_akhir - budget
            if tambahan == 0:
                st.info(f"Budget saat ini sudah cukup untuk minimal {int(target)} pilihan menu.")
            else:
                st.info(f"Tambah {format_rupiah(tambahan)} (budget {format_rupiah(budget_akhir)}) "
                        f"agar mendapat minimal {int(target)} pilihan menu.")
        else:
            st.warning(f"Setelah 20 langkah (budget {format_rupiah(budget_akhir)}), target "
                       f"{int(target)} menu belum tercapai.")


# ---------------------------------------------------------------------------
# HALAMAN: PRICE COMPARATOR
# ---------------------------------------------------------------------------

def page_comparator(df):
    st.title("⚖️ Price Comparator")
    st.caption("Bandingkan harga menu dengan nama yang sama dari beberapa kantin.")

    if df.empty:
        st.info("Database masih kosong. Tambahkan menu terlebih dahulu.")
        return

    menus = df.to_dict("records")
    pilihan = get_comparable_names(menus)
    if not pilihan:
        st.info("Belum ada menu dengan nama yang sama di 2 kantin atau lebih, jadi belum ada yang bisa dibandingkan.")
        return

    nama_menu = st.selectbox("Pilih menu yang ingin dibandingkan", pilihan, key="menu_compare")
    hasil = compare_prices(menus, nama_menu)
    if not hasil:
        st.warning("Menu tidak ditemukan di database.")
        return

    termurah = hasil[0]
    termahal = hasil[-1]
    col1, col2, col3 = st.columns(3)
    col1.metric("🏆 Kantin Termurah", termurah["nama_tempat"])
    col2.metric("⬇️ Harga Termurah", format_rupiah(termurah["harga"]))
    col3.metric("↕️ Selisih Termahal", format_rupiah(termahal["harga"] - termurah["harga"]))

    for item in hasil:
        item["keterangan"] = "🏆 Termurah" if item["termurah"] else f"+{format_rupiah(item['selisih'])}"
    tabel = to_display_table(
        hasil,
        {"nama_menu": "Menu", "nama_tempat": "Kantin", "harga": "Harga",
         "selisih": "Selisih dari Termurah", "keterangan": "Keterangan"},
    )
    st.dataframe(tabel, hide_index=True, width="stretch")

    grafik = pd.DataFrame(hasil)
    grafik["Status"] = grafik["termurah"].map({True: "Termurah", False: "Lainnya"})
    grafik["Label Harga"] = grafik["harga"].apply(format_rupiah)
    fig = px.bar(grafik, x="nama_tempat", y="harga", color="Status", text="Label Harga",
                 color_discrete_map={"Termurah": WARNA_AKSEN, "Lainnya": WARNA_UTAMA})
    fig.update_layout(height=380, margin=dict(l=10, r=10, t=10, b=10),
                      xaxis_title="Kantin", yaxis_title="Harga (Rp)", legend_title="")
    st.plotly_chart(fig, width="stretch")
    st.caption("Hanya menu dengan nama yang persis sama (tidak membedakan huruf besar/kecil) yang dibandingkan.")


# ---------------------------------------------------------------------------
# HALAMAN: SMART RECOMMENDATION
# ---------------------------------------------------------------------------

def page_recommendation(df, budget):
    st.title("⭐ Smart Recommendation")
    st.caption("Rekomendasi maksimal 3 menu termurah berdasarkan budget dan kategori. "
               "Dihitung dengan algoritma filter + sorting, tanpa AI.")

    valid, pesan = validate_budget(budget)
    if not valid:
        st.error(pesan)
        return
    if df.empty:
        st.info("Database masih kosong. Tambahkan menu terlebih dahulu.")
        return

    kategori = st.selectbox("Preferensi kategori", ["Semua"] + KATEGORI_LIST, key="kategori_rekom")
    rekomendasi = get_recommendations(df.to_dict("records"), budget, kategori)

    if not rekomendasi:
        st.warning(f"Belum ada menu kategori '{kategori}' yang harganya ≤ {format_rupiah(budget)}. "
                   "Coba naikkan budget atau pilih kategori lain.")
        return

    kolom = st.columns(len(rekomendasi))
    for index, item in enumerate(rekomendasi):
        with kolom[index]:
            with st.container(border=True):
                st.markdown(f"<span class='kf-badge'>#{item['urutan']} Rekomendasi</span>",
                            unsafe_allow_html=True)
                st.subheader(item["nama_menu"])
                st.caption(f"🏪 {item['nama_tempat']} · {item['kategori']}")
                st.metric("Harga", format_rupiah(item["harga"]),
                          delta=f"Sisa {format_rupiah(item['sisa_uang'])}", delta_color="off")
                st.markdown("**Alasan rekomendasi:**")
                for alasan in item["alasan"]:
                    st.markdown(f"- {alasan}")


# ---------------------------------------------------------------------------
# PROGRAM UTAMA
# ---------------------------------------------------------------------------

def page_paket_hemat(df):
    st.title("Rencana Makan Mingguan")
    st.caption("Simulasi satu pembelian per hari selama maksimal tujuh hari. "
               "Menu termurah dapat dipilih kembali agar anggaran bertahan lebih lama.")
    budget = st.number_input("Anggaran mingguan (Rp)", value=70000, step=1000)
    valid, pesan = validate_budget(budget)
    if not valid:
        st.error(pesan)
        return
    rencana, total, sisa, hari = weekly_plan(df.to_dict("records"), budget)
    if rencana:
        tabel = to_display_table(rencana, {"Hari": "Hari", "nama_menu": "Menu",
                                 "nama_tempat": "Kantin", "harga": "Harga"})
        st.dataframe(tabel, hide_index=True, width="stretch")
    elif df.empty:
        st.info("Katalog masih kosong. Tambahkan menu terlebih dahulu.")
    else:
        st.info("Anggaran belum cukup untuk membeli menu termurah.")
    kiri, tengah, kanan = st.columns(3)
    kiri.metric("Total pengeluaran", format_rupiah(total))
    tengah.metric("Sisa anggaran", format_rupiah(sisa))
    kanan.metric("Hari yang direncanakan", hari)


def main():
    st.set_page_config(page_title="KantinFinder", page_icon="🍱", layout="wide")
    apply_style()

    # Sidebar: navigasi + budget (disimpan di st.session_state melalui key)
    with st.sidebar:
        st.markdown("## 🍱 KantinFinder")
        st.caption("Smart Food Price Comparator")
        halaman = st.radio(
            "Navigasi",
            ["📊 Dashboard", "📋 Katalog Menu", "💰 Smart Budget Finder",
             "⚖️ Price Comparator", "⭐ Smart Recommendation", "📅 Paket Hemat"],
            key="halaman",
        )
        st.divider()
        budget = st.number_input("💵 Budget kamu (Rp)", value=15000, step=1000, key="budget")
        st.caption(f"Budget aktif: **{format_rupiah(budget)}**")
        st.divider()
        st.caption("Data tersimpan permanen di `kantinfinder.db` (SQLite). Tanpa AI & tanpa internet.")

    # Pesan sukses dari aksi sebelumnya (tambah/edit/hapus)
    if "flash" in st.session_state:
        st.success(st.session_state.pop("flash"), icon="✅")

    # Data menu SELALU dibaca ulang dari SQLite setiap kali halaman dirender
    try:
        finder = KantinFinder()
        df = finder.get_menu_data()
    except sqlite3.Error as error:
        st.error(f"Gagal mengakses database: {error}")
        st.stop()

    if halaman == "📊 Dashboard":
        valid, pesan = validate_budget(budget)
        if not valid:
            st.error(pesan)
        else:
            page_dashboard(df, budget)
    elif halaman == "📋 Katalog Menu":
        page_katalog(finder, df)
    elif halaman == "💰 Smart Budget Finder":
        page_budget_finder(df, budget)
    elif halaman == "⚖️ Price Comparator":
        page_comparator(df)
    elif halaman == "📅 Paket Hemat":
        page_paket_hemat(df)
    else:
        page_recommendation(df, budget)


if __name__ == "__main__":
    main()
