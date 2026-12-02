"""
Formulir pendataan pemohon untuk petugas koperasi.

Petugas menjawab pertanyaan berbahasa sehari-hari. Modul ini menerjemahkan
jawaban itu ke atribut yang dipakai basis aturan dan model prediktif, lalu
menghitung kriteria C1-C6 dengan fungsi yang sama seperti data contoh,
sehingga tidak ada dua jalur perhitungan yang bisa berbeda diam-diam.

Isian disimpan apa adanya (bukan nilai kriterianya) pada tabel `pengajuan`
di spk.db. Kriteria selalu dihitung ulang saat dibaca, sehingga perubahan
model atau peta skor langsung berlaku untuk seluruh berkas.
"""

from __future__ import annotations

import json
import sqlite3
from datetime import datetime

import numpy as np
import pandas as pd

from . import config as cfg
from . import etl, knowledge, lokalisasi, ml_model


# --------------------------------------------------------------------------
# PILIHAN JAWABAN
# --------------------------------------------------------------------------
# Format: (kode atribut, label untuk petugas). Urutan daftar = urutan tampil.
# Batas Rupiah pada tabungan adalah asumsi pelokalan dari kelas DM aslinya.
PILIHAN = {
    "status_rekening": [
        ("A14", "Tidak punya rekening bank"),
        ("A11", "Punya rekening, saldo sering minus atau menunggak"),
        ("A12", "Punya rekening, saldo kecil"),
        ("A13", "Punya rekening, saldo cukup atau gaji masuk rekening"),
    ],
    "tabungan": [
        ("A65", "Tidak punya / tidak diketahui"),
        ("A61", "Kurang dari Rp1 juta"),
        ("A62", "Rp1 juta sampai Rp5 juta"),
        ("A63", "Rp5 juta sampai Rp10 juta"),
        ("A64", "Rp10 juta atau lebih"),
    ],
    "kepemilikan_aset": [
        ("A121", "Tanah atau rumah"),
        ("A122", "Tabungan perumahan atau asuransi jiwa"),
        ("A123", "Kendaraan atau barang berharga lain"),
        ("A124", "Tidak punya aset"),
    ],
    "status_rumah": [
        ("A152", "Milik sendiri"),
        ("A151", "Sewa / kontrak"),
        ("A153", "Menumpang"),
    ],
    "jenis_pekerjaan": [
        ("A171", "Tidak bekerja"),
        ("A172", "Buruh harian, pedagang kecil, atau pekerja lepas"),
        ("A173", "Karyawan atau pekerja terampil"),
        ("A174", "Wiraswasta, pengelola usaha, atau tenaga ahli"),
    ],
    "lama_bekerja": [
        ("A71", "Tidak bekerja"),
        ("A72", "Kurang dari 1 tahun"),
        ("A73", "1 sampai 4 tahun"),
        ("A74", "4 sampai 7 tahun"),
        ("A75", "7 tahun atau lebih"),
    ],
    "riwayat_kredit": [
        ("A30", "Belum pernah meminjam"),
        ("A31", "Pernah meminjam di koperasi ini, semua sudah lunas"),
        ("A32", "Ada pinjaman berjalan, angsuran lancar"),
        ("A33", "Pernah terlambat membayar angsuran"),
        ("A34", "Punya pinjaman aktif di lembaga lain"),
    ],
    "cicilan_lain": [
        ("A143", "Tidak ada"),
        ("A141", "Di bank atau lembaga keuangan lain"),
        ("A142", "Di toko / kredit barang"),
    ],
    "tujuan_pinjaman": [
        ("A49", "Modal usaha"),
        ("A48", "Pelatihan kerja / kursus"),
        ("A46", "Biaya pendidikan"),
        ("A41", "Kendaraan bekas"),
        ("A40", "Kendaraan baru"),
        ("A45", "Perbaikan rumah"),
        ("A42", "Perabot / peralatan kerja"),
        ("A44", "Peralatan rumah tangga"),
        ("A43", "Barang elektronik"),
        ("A47", "Liburan / rekreasi"),
        ("A410", "Lainnya"),
    ],
    "penjamin": [
        ("A101", "Tidak ada"),
        ("A102", "Diajukan bersama (pasangan / rekan)"),
        ("A103", "Ada penjamin"),
    ],
    "telepon": [
        ("A192", "Ya"),
        ("A191", "Tidak"),
    ],
    "pekerja_asing": [
        ("A202", "Penduduk setempat"),
        ("A201", "Pendatang / perantau"),
    ],
    # Atribut ordinal 1-4 pada data sumber.
    "lama_domisili": [
        (1, "Kurang dari 1 tahun"),
        (2, "1 sampai 4 tahun"),
        (3, "4 sampai 7 tahun"),
        (4, "7 tahun atau lebih"),
    ],
    "jumlah_kredit_aktif": [
        (1, "1 pinjaman"),
        (2, "2 sampai 3 pinjaman"),
        (3, "4 sampai 5 pinjaman"),
        (4, "6 pinjaman atau lebih"),
    ],
    "jumlah_tanggungan": [
        (1, "1 orang atau kurang"),
        (2, "2 orang atau lebih"),
    ],
    "jenis_kelamin": [("L", "Laki-laki"), ("P", "Perempuan")],
    "status_kawin": [
        ("lajang", "Belum menikah"),
        ("menikah", "Menikah"),
        ("cerai_hidup", "Cerai hidup"),
        ("cerai_mati", "Cerai mati"),
    ],
}

LABEL = {kolom: dict(daftar) for kolom, daftar in PILIHAN.items()}

# Kalimat untuk tiap indikator IKS (config.IKS_RULES), dipakai pada rincian
# pemohon agar petugas dapat membacakan alasan skor C1.
LABEL_INDIKATOR = {
    "K1_tanpa_rekening": "Tidak punya rekening bank atau saldo sering minus",
    "K2_tanpa_tabungan": "Tabungan kurang dari Rp1 juta atau tidak ada",
    "K3_tanpa_aset": "Tidak punya aset",
    "K4_rumah_tidak_milik": "Tidak menempati rumah milik sendiri",
    "K5_pekerjaan_rentan": "Tidak bekerja atau bekerja tanpa keterampilan khusus",
    "K6_kerja_tidak_tetap": "Tidak bekerja atau masa kerja kurang dari 1 tahun",
    "K7_tanpa_telepon": "Tidak punya nomor telepon atas nama sendiri",
    "K8_tanpa_penjamin": "Tidak ada penjamin",
    "K9_status_rentan": "Status keluarga rentan (perempuan, atau laki-laki cerai)",
    "K10_pekerja_asing": "Pendatang / perantau",
}

ISIAN_AWAL = {
    "nama": "",
    "no_anggota": "",
    "usia": 35,
    "jenis_kelamin": "P",
    "status_kawin": "menikah",
    "pekerja_asing": "A202",
    "lama_domisili": 3,
    "telepon": "A192",
    "status_rumah": "A152",
    "kepemilikan_aset": "A124",
    "tabungan": "A61",
    "status_rekening": "A14",
    "anggota_rt": 4,
    "jumlah_tanggungan": 2,
    "jenis_pekerjaan": "A172",
    "lama_bekerja": "A73",
    "penghasilan_rp": 2_500_000,
    "riwayat_kredit": "A30",
    "jumlah_kredit_aktif": 1,
    "cicilan_lain": "A143",
    "nominal_rp": 3_000_000,
    "tenor_bulan": 12,
    "tujuan_pinjaman": "A49",
    "penjamin": "A101",
}

# Batas nominal dan tenor mengikuti produk pinjaman mikro dan rentang data
# latih model (tenor 6-60 bulan setelah winsorizing).
NOMINAL_MIN, NOMINAL_MAKS = 500_000, 50_000_000
TENOR_MIN, TENOR_MAKS = 6, 60

# Kelas beban angsuran (atribut A8) dari rasio angsuran terhadap penghasilan.
# Batas kelas mengikuti kelas atribut sumber: <20%, 20-25%, 25-35%, >=35%.
# Tingkat 1 = beban teringan, sesuai tafsiran pada knowledge.py.
BATAS_TINGKAT_ANGSURAN = [0.20, 0.25, 0.35]


def kode_status_personal(jenis_kelamin: str, status_kawin: str) -> str:
    """Gabungkan jenis kelamin dan status perkawinan menjadi kode A91-A95."""
    if jenis_kelamin == "P":
        return "A95" if status_kawin == "lajang" else "A92"
    return {
        "lajang": "A93", "menikah": "A94",
        "cerai_hidup": "A91", "cerai_mati": "A94",
    }[status_kawin]


def tingkat_beban_angsuran(rasio: np.ndarray) -> np.ndarray:
    """Petakan rasio angsuran/penghasilan ke tingkat ordinal 1-4."""
    return 1 + np.searchsorted(BATAS_TINGKAT_ANGSURAN, np.asarray(rasio), side="right")


# --------------------------------------------------------------------------
# VALIDASI
# --------------------------------------------------------------------------
def validasi_isian(isian: dict) -> list[str]:
    """Kembalikan daftar kesalahan isian. Daftar kosong berarti isian sah."""
    galat = []
    if not str(isian.get("nama", "")).strip():
        galat.append("Nama pemohon belum diisi.")
    if not 18 <= int(isian["usia"]) <= 75:
        galat.append("Usia harus antara 18 dan 75 tahun.")
    if float(isian["penghasilan_rp"]) <= 0:
        galat.append("Penghasilan rumah tangga harus lebih dari nol.")
    if not NOMINAL_MIN <= float(isian["nominal_rp"]) <= NOMINAL_MAKS:
        galat.append(
            f"Nominal pinjaman harus antara Rp{NOMINAL_MIN:,.0f} dan "
            f"Rp{NOMINAL_MAKS:,.0f}.".replace(",", ".")
        )
    if not TENOR_MIN <= int(isian["tenor_bulan"]) <= TENOR_MAKS:
        galat.append(f"Jangka waktu harus antara {TENOR_MIN} dan {TENOR_MAKS} bulan.")
    if int(isian["anggota_rt"]) < 1:
        galat.append("Jumlah anggota rumah tangga minimal 1 orang.")
    tidak_bekerja = isian["jenis_pekerjaan"] == "A171"
    if tidak_bekerja != (isian["lama_bekerja"] == "A71"):
        galat.append(
            "Jenis pekerjaan dan lama bekerja tidak cocok: pilih 'Tidak bekerja' "
            "pada keduanya, atau tidak sama sekali."
        )
    return galat


# --------------------------------------------------------------------------
# PERHITUNGAN KRITERIA
# --------------------------------------------------------------------------
def isian_ke_atribut(isian: dict, sebaran_historis: np.ndarray) -> dict:
    """Terjemahkan satu isian formulir menjadi satu baris atribut mentah."""
    nominal = float(isian["nominal_rp"])
    tenor = int(isian["tenor_bulan"])
    penghasilan = float(isian["penghasilan_rp"])

    beban = lokalisasi.hitung_beban_angsuran(
        np.array([nominal]), np.array([tenor]), np.array([penghasilan])
    )
    rasio = float(beban["rasio_angsuran_pendapatan"][0])

    return {
        "status_rekening": isian["status_rekening"],
        "durasi_bulan": tenor,
        "riwayat_kredit": isian["riwayat_kredit"],
        "tujuan_pinjaman": isian["tujuan_pinjaman"],
        "jumlah_kredit": float(
            lokalisasi.petakan_rupiah_ke_historis([nominal], sebaran_historis)[0]
        ),
        "tabungan": isian["tabungan"],
        "lama_bekerja": isian["lama_bekerja"],
        "rasio_angsuran": int(tingkat_beban_angsuran([rasio])[0]),
        "status_personal": kode_status_personal(
            isian["jenis_kelamin"], isian["status_kawin"]
        ),
        "penjamin": isian["penjamin"],
        "lama_domisili": int(isian["lama_domisili"]),
        "kepemilikan_aset": isian["kepemilikan_aset"],
        "usia": int(isian["usia"]),
        "cicilan_lain": isian["cicilan_lain"],
        "status_rumah": isian["status_rumah"],
        "jumlah_kredit_aktif": int(isian["jumlah_kredit_aktif"]),
        "jenis_pekerjaan": isian["jenis_pekerjaan"],
        "jumlah_tanggungan": int(isian["jumlah_tanggungan"]),
        "telepon": isian["telepon"],
        "pekerja_asing": isian["pekerja_asing"],
        "nilai_pengajuan_rp": nominal,
        "pendapatan_rt_rp": penghasilan,
        "anggota_rt": int(isian["anggota_rt"]),
    }


def hitung_kriteria(daftar_isian: list[dict], sistem: dict) -> pd.DataFrame:
    """
    Hitung kriteria C1-C6 untuk sekumpulan isian formulir.

    `sistem` adalah keluaran pipeline.siapkan_sistem(). Setiap isian wajib
    membawa kunci `id_pemohon`.
    """
    if not daftar_isian:
        return pd.DataFrame()

    baris = []
    for isian in daftar_isian:
        atribut = isian_ke_atribut(isian, sistem["sebaran_historis"])
        baris.append({
            "id_pemohon": isian["id_pemohon"],
            "nama_pemohon": isian["nama"].strip(),
            "no_anggota": isian.get("no_anggota", "").strip(),
            **atribut,
        })

    df = pd.DataFrame(baris)
    df = knowledge.terapkan_aturan_iks(df)
    df = etl.tambah_label_terbaca(df)
    df = knowledge.terapkan_kriteria_turunan(df, sistem["peta_riwayat"])
    df["pd_model"] = ml_model.prediksi_pd(sistem["hasil_model"].pipeline, df)
    df["jumlah_kredit_historis"] = df["jumlah_kredit"]
    df = lokalisasi.lengkapi_beban_dan_kesejahteraan(df)
    df["sumber"] = "Petugas"
    return df


# --------------------------------------------------------------------------
# PENYIMPANAN ISIAN
# --------------------------------------------------------------------------
def _koneksi() -> sqlite3.Connection:
    cfg.DATA_PROCESSED.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(cfg.DB_PATH)
    conn.execute("""
        CREATE TABLE IF NOT EXISTS pengajuan (
            id_pemohon  TEXT PRIMARY KEY,
            periode     TEXT NOT NULL,
            waktu       TEXT NOT NULL,
            isian_json  TEXT NOT NULL
        )
    """)
    return conn


def _id_berikutnya(conn: sqlite3.Connection) -> str:
    """Nomor berkas berurutan B0001, B0002, ... lintas periode."""
    terakhir = conn.execute(
        "SELECT id_pemohon FROM pengajuan ORDER BY id_pemohon DESC LIMIT 1"
    ).fetchone()
    nomor = int(terakhir[0][1:]) + 1 if terakhir else 1
    return f"B{nomor:04d}"


def simpan_isian(isian: dict, periode: str, id_pemohon: str | None = None) -> str:
    """Simpan isian baru, atau timpa isian lama bila `id_pemohon` diberikan."""
    with _koneksi() as conn:
        id_pemohon = id_pemohon or _id_berikutnya(conn)
        data = {k: isian[k] for k in ISIAN_AWAL}
        conn.execute(
            "INSERT OR REPLACE INTO pengajuan VALUES (?,?,?,?)",
            (id_pemohon, periode, datetime.now().isoformat(timespec="seconds"),
             json.dumps(data, ensure_ascii=False)),
        )
    return id_pemohon


def muat_isian(periode: str) -> list[dict]:
    """Seluruh isian pada satu periode, urut nomor berkas."""
    with _koneksi() as conn:
        baris = conn.execute(
            "SELECT id_pemohon, isian_json FROM pengajuan "
            "WHERE periode = ? ORDER BY id_pemohon", (periode,)
        ).fetchall()
    return [{**json.loads(isian), "id_pemohon": pid} for pid, isian in baris]


def hapus_isian(id_pemohon: list[str]) -> None:
    with _koneksi() as conn:
        conn.executemany(
            "DELETE FROM pengajuan WHERE id_pemohon = ?", [(i,) for i in id_pemohon]
        )


def daftar_periode() -> list[str]:
    """Periode yang sudah punya isian, berformat YYYY-MM."""
    with _koneksi() as conn:
        return [r[0] for r in conn.execute(
            "SELECT DISTINCT periode FROM pengajuan ORDER BY periode"
        ).fetchall()]
