"""
Aturan yang ditetapkan manusia, bukan dipelajari dari data.

Memuat Indeks Kebutuhan Sosial (adaptasi kriteria BPS), skor dampak produktif
(kebijakan pengelola), dan skor riwayat kredit (dikalibrasi ke data latih).
Dipisahkan dari ml_model.py agar batas antara kebijakan dan pola data terlihat
pada tingkat berkas.
"""

from __future__ import annotations

import pandas as pd

from . import config as cfg


# --------------------------------------------------------------------------
# INDEKS KEBUTUHAN SOSIAL
# --------------------------------------------------------------------------
def terapkan_aturan_iks(df: pd.DataFrame) -> pd.DataFrame:
    """
    Hasilkan satu kolom biner per indikator deprivasi, lalu jumlahkan.

    Kolom per indikator dipertahankan agar antarmuka dapat menyebut indikator
    mana yang menyusun skor seorang pemohon.
    """
    df = df.copy()
    for nama_indikator, (kolom, kode_deprivasi) in cfg.IKS_RULES.items():
        df[nama_indikator] = df[kolom].isin(kode_deprivasi).astype(int)
    df["iks_jumlah_indikator"] = df[list(cfg.IKS_RULES.keys())].sum(axis=1)
    # Skala 1-11: skor dasar 1 ditambah satu poin per indikator terpenuhi.
    df["iks_skor"] = cfg.IKS_SKOR_DASAR + df["iks_jumlah_indikator"]
    return df


def jelaskan_iks(baris: pd.Series) -> list[str]:
    """Kembalikan daftar indikator deprivasi yang terpenuhi untuk satu pemohon."""
    terpenuhi = []
    for nama_indikator, (kolom, _) in cfg.IKS_RULES.items():
        if baris.get(nama_indikator, 0) == 1:
            label = cfg.CODE_LABELS.get(kolom, {}).get(baris[kolom], baris[kolom])
            terpenuhi.append(f"{nama_indikator}: {label}")
    return terpenuhi


# --------------------------------------------------------------------------
# KALIBRASI SKOR RIWAYAT KREDIT
# --------------------------------------------------------------------------
def kalibrasi_skor_riwayat(df_latih: pd.DataFrame) -> dict[str, int]:
    """
    Turunkan skor riwayat kredit dari tingkat gagal bayar yang teramati.

    Hanya boleh menerima data latih: memakai data uji membocorkan target dan
    membuat metrik evaluasi tidak sah.

    Kode dengan tingkat macet terendah memperoleh skor 5, tertinggi skor 1.
    """
    tingkat_macet = (
        df_latih.groupby("riwayat_kredit")["target_macet"].mean().sort_values()
    )
    return {
        kode: cfg.SKOR_RIWAYAT_MAKS - i
        for i, kode in enumerate(tingkat_macet.index)
    }


def ambil_peta_skor_riwayat(df_latih: pd.DataFrame | None = None) -> dict[str, int]:
    """Pilih peta skor sesuai versi aktif pada konfigurasi."""
    if cfg.VERSI_SKOR_RIWAYAT_AKTIF == "V1":
        return cfg.SKOR_RIWAYAT_V1_PAKAR
    if df_latih is not None:
        return kalibrasi_skor_riwayat(df_latih)
    return cfg.SKOR_RIWAYAT_V2_KALIBRASI


# --------------------------------------------------------------------------
# KRITERIA TURUNAN
# --------------------------------------------------------------------------
def terapkan_kriteria_turunan(
    df: pd.DataFrame, peta_riwayat: dict[str, int]
) -> pd.DataFrame:
    """Hitung C2, C3, C4 beserta target biner."""
    df = df.copy()

    # C2 Kapasitas angsur. Kolom rasio_angsuran berskala ordinal 1-4, di mana
    # 1 berarti angsuran menyerap porsi terkecil dari pendapatan disposabel.
    # Dibalik lalu diskalakan ke 0-100 supaya menjadi kriteria benefit. Nilai
    # 0 bermakna: angsuran menyerap porsi pendapatan terbesar.
    df["kapasitas_angsur"] = (4 - df["rasio_angsuran"]) / 3 * 100

    # C3 Riwayat kredit. fillna(3) memberi nilai tengah netral skala 1-5 bila
    # muncul kode baru yang belum pernah terlihat saat kalibrasi.
    df["skor_riwayat"] = df["riwayat_kredit"].map(peta_riwayat).fillna(3).astype(int)

    # C4 Dampak produktif. Kode tak terdaftar disamakan dengan "lainnya" (2).
    df["skor_produktif"] = (
        df["tujuan_pinjaman"].map(cfg.SKOR_PRODUKTIF).fillna(2).astype(int)
    )

    # Label hanya ada pada data historis. Pengajuan baru dari petugas belum
    # punya label, dan tidak boleh diisi 0 diam-diam seolah-olah lancar.
    if "label_risiko" in df.columns:
        df["target_macet"] = (df["label_risiko"] == 2).astype(int)
    return df
