"""
Aplikasi petugas: penilaian prioritas pinjaman koperasi.

Jalankan dari akar proyek:
    streamlit run app/app.py

Petugas mengisi formulir pengajuan, sistem menghitung kriteria C1-C6, lalu
memeringkat pemohon dan membagi plafon periode berjalan.
"""

from __future__ import annotations

import json
import sqlite3
import sys
from datetime import date
from pathlib import Path

import numpy as np
import pandas as pd
import streamlit as st

AKAR = Path(__file__).resolve().parents[1]
if str(AKAR) not in sys.path:
    sys.path.insert(0, str(AKAR))

from src import config as cfg                                   # noqa: E402
from src import evaluasi, formulir, pipeline, sensitivity       # noqa: E402
from src.mcdm import ranking                                    # noqa: E402

NAMA_LEMBAGA = "Koperasi Simpan Pinjam"
NAMA_APLIKASI = "Penilaian Prioritas Pinjaman"
BULAN = ["Januari", "Februari", "Maret", "April", "Mei", "Juni", "Juli",
         "Agustus", "September", "Oktober", "November", "Desember"]
MENU = ["Input pemohon", "Daftar pemohon", "Hasil penilaian",
        "Bobot kriteria", "Analisis", "Evaluasi", "Riwayat"]
SINGKAT = {"C1": "C1 IKS", "C2": "C2 Kapasitas", "C3": "C3 Riwayat",
           "C4": "C4 Produktif", "C5": "C5 PD", "C6": "C6 Nominal"}
STATUS = {"DISETUJUI": "Disetujui", "DITUNDA": "Ditunda", "DITOLAK": "Ditolak"}

IKON = AKAR / "app" / "ikon.png"
st.set_page_config(
    page_title=NAMA_APLIKASI,
    page_icon=str(IKON) if IKON.exists() else None,
    layout="wide",
)

CSS = """
<style>
.block-container {padding-top: 2.4rem; padding-bottom: 3rem; max-width: 1180px;}
h2 {font-size: 1.35rem !important; font-weight: 600 !important; padding-bottom: 0 !important;}
.subjudul {color: #5B6B63; font-size: .92rem; margin: -.2rem 0 1.2rem;}
.bagian {font-weight: 600; font-size: .93rem; color: #1F6F50;
         border-bottom: 1px solid #D5E0DA; padding-bottom: .25rem; margin: 1.2rem 0 .5rem;}
.ringkas {display: grid; grid-template-columns: repeat(4, minmax(0, 1fr)); gap: .6rem; margin: .4rem 0 1rem;}
.ringkas div {border: 1px solid #D5E0DA; border-radius: 4px; padding: .5rem .75rem; background: #FAFCFB;}
.ringkas span {display: block; font-size: .78rem; color: #5B6B63;}
.ringkas b {font-size: 1.05rem; font-weight: 600;}
.identitas {font-size: .82rem; color: #5B6B63; line-height: 1.4; margin-bottom: .6rem;}
.identitas b {color: #1E2A24; font-size: .95rem;}
.catatan {font-size: .8rem; color: #5B6B63; margin-top: 1.5rem;}
@media (max-width: 800px) {.ringkas {grid-template-columns: repeat(2, minmax(0, 1fr));}}
</style>
"""


# --------------------------------------------------------------------------
# ALAT BANTU TAMPILAN
# --------------------------------------------------------------------------
def rupiah(nilai: float) -> str:
    return f"Rp{nilai:,.0f}".replace(",", ".")


def kode_periode(tgl: date) -> str:
    return f"{tgl.year}-{tgl.month:02d}"


def label_periode(kode: str) -> str:
    tahun, bulan = kode.split("-")
    return f"{BULAN[int(bulan) - 1]} {tahun}"


def judul(teks: str, keterangan: str | None = None) -> None:
    st.markdown(f"## {teks}")
    if keterangan:
        st.markdown(f"<p class='subjudul'>{keterangan}</p>", unsafe_allow_html=True)


def bagian(teks: str) -> None:
    st.markdown(f"<div class='bagian'>{teks}</div>", unsafe_allow_html=True)


def ringkasan(isi: list[tuple[str, str]]) -> None:
    kotak = "".join(f"<div><span>{label}</span><b>{nilai}</b></div>" for label, nilai in isi)
    st.markdown(f"<div class='ringkas'>{kotak}</div>", unsafe_allow_html=True)


def pilih(label: str, kolom: str, **kwargs):
    """Kotak pilihan formulir: menyimpan kode atribut, menampilkan label."""
    opsi = [kode for kode, _ in formulir.PILIHAN[kolom]]
    return st.selectbox(
        label, opsi, format_func=formulir.LABEL[kolom].get, key=f"f_{kolom}", **kwargs
    )


def nama_pemohon(df: pd.DataFrame):
    peta = dict(zip(df["id_pemohon"], df["nama_pemohon"]))
    return lambda pid: f"{pid}  ·  {peta.get(pid, '')}"


def tabel_kriteria(df: pd.DataFrame) -> pd.DataFrame:
    return pd.DataFrame({
        SINGKAT[k]: df[cfg.CRITERIA_COLUMNS[k]].to_numpy()
        for k in cfg.CRITERIA_CODES if k != "C6"
    })


FORMAT_KRITERIA = {
    "C2 Kapasitas": st.column_config.NumberColumn(format="%.0f"),
    "C5 PD": st.column_config.NumberColumn(format="%.3f"),
    "Skor": st.column_config.NumberColumn(format="%.4f"),
}


# --------------------------------------------------------------------------
# DATA DAN STATE
# --------------------------------------------------------------------------
@st.cache_resource(show_spinner="Menyiapkan model penilaian (sekitar 20 detik, hanya sekali)...")
def muat_sistem() -> dict:
    return pipeline.siapkan_sistem()


@st.cache_data(show_spinner=False, max_entries=50)
def hitung_isian(isian_json: str, _sistem: dict) -> pd.DataFrame:
    return formulir.hitung_kriteria(json.loads(isian_json), _sistem)


def siapkan_state(sistem: dict) -> None:
    ss = st.session_state
    for kunci, nilai in formulir.ISIAN_AWAL.items():
        ss.setdefault(f"f_{kunci}", nilai)
    ss.setdefault("periode", kode_periode(date.today()))
    ss.setdefault("menu", MENU[0])
    ss.setdefault("pakai_contoh", False)
    ss.setdefault("plafon", int(cfg.PLAFON_PERIODE))
    ss.setdefault("pd_batas", float(cfg.PD_HARD_LIMIT))
    ss.setdefault("metode", "TOPSIS")
    for i, kode in enumerate(cfg.CRITERIA_CODES):
        ss.setdefault(f"w_{kode}", round(float(sistem["hasil_ahp"].bobot[i]), 4))

    # Streamlit membuang nilai widget yang tidak tampil di halaman aktif.
    # Menulis ulang nilainya menjaga isian dan pengaturan saat pindah menu.
    for kunci in list(ss.keys()):
        if kunci.startswith(("f_", "w_")) or kunci in ("plafon", "pd_batas", "metode"):
            ss[kunci] = ss[kunci]


def data_pemohon(sistem: dict, periode: str) -> pd.DataFrame:
    """Gabungan berkas isian petugas dan, bila dimuat, 40 data contoh."""
    bagian_data = []
    isian = formulir.muat_isian(periode)
    if isian:
        bagian_data.append(hitung_isian(json.dumps(isian, sort_keys=True), sistem))
    if st.session_state.pakai_contoh:
        contoh = sistem["df_contoh"].copy()
        contoh["nama_pemohon"] = "Pemohon contoh"
        contoh["no_anggota"] = ""
        contoh["sumber"] = "Contoh"
        bagian_data.append(contoh)
    if not bagian_data:
        return pd.DataFrame()
    return pd.concat(bagian_data, ignore_index=True, sort=False)


def bobot_aktif() -> np.ndarray | None:
    w = np.array([max(float(st.session_state[f"w_{k}"]), 0.0) for k in cfg.CRITERIA_CODES])
    return w / w.sum() if w.sum() > 0 else None


def nilai_pemohon(df: pd.DataFrame, bobot: np.ndarray) -> tuple[pd.DataFrame, np.ndarray, list]:
    """Peringkat, penjelasan, dan alokasi plafon dengan pengaturan aktif."""
    ss = st.session_state
    matriks, _, benefit = pipeline.bentuk_matriks_keputusan(df)
    fungsi = {"TOPSIS": ranking.topsis, "SAW": ranking.saw, "VIKOR": ranking.vikor}
    skor = fungsi[ss.metode](matriks, bobot, benefit)["skor"]

    hasil = df.copy()
    hasil["skor"] = skor
    hasil["rank_TOPSIS"] = (-skor).argsort().argsort() + 1
    hasil["total_alternatif"] = len(hasil)
    V = ranking.topsis(matriks, bobot, benefit)["matriks_terbobot"]
    hasil["penjelasan"] = [
        pipeline.jelaskan_peringkat(baris, V, i)
        for i, (_, baris) in enumerate(hasil.iterrows())
    ]
    keputusan = pipeline.alokasikan_plafon(hasil, plafon=ss.plafon, pd_batas=ss.pd_batas)
    return keputusan, matriks, benefit


# --------------------------------------------------------------------------
# AKSI (dipanggil sebagai callback agar boleh mengubah state widget)
# --------------------------------------------------------------------------
def kosongkan_form() -> None:
    for kunci, nilai in formulir.ISIAN_AWAL.items():
        st.session_state[f"f_{kunci}"] = nilai


def proses_form(periode: str) -> None:
    ss = st.session_state
    isian = {k: ss[f"f_{k}"] for k in formulir.ISIAN_AWAL}
    galat = formulir.validasi_isian(isian)
    if galat:
        ss["galat_form"] = galat
        return
    diubah = ss.get("ubah_id")
    id_berkas = formulir.simpan_isian(isian, periode, diubah)
    baris = formulir.hitung_kriteria([{**isian, "id_pemohon": id_berkas}], muat_sistem())
    ss["hasil_simpan"] = {"id": id_berkas, "diubah": bool(diubah), "baris": baris.iloc[0].to_dict()}
    ss.pop("ubah_id", None)
    kosongkan_form()


def mulai_ubah(id_berkas: str, periode: str) -> None:
    ss = st.session_state
    isian = next(i for i in formulir.muat_isian(periode) if i["id_pemohon"] == id_berkas)
    for kunci in formulir.ISIAN_AWAL:
        ss[f"f_{kunci}"] = isian[kunci]
    ss["ubah_id"] = id_berkas
    ss["menu"] = "Input pemohon"
    ss.pop("hasil_simpan", None)


def batal_ubah() -> None:
    st.session_state.pop("ubah_id", None)
    kosongkan_form()


def hapus_berkas(id_berkas: str) -> None:
    formulir.hapus_isian([id_berkas])
    st.session_state.pop("konfirmasi_hapus", None)


def atur_contoh(nilai: bool) -> None:
    st.session_state.pakai_contoh = nilai


def kembalikan_bobot(bobot_ahp: np.ndarray) -> None:
    for i, kode in enumerate(cfg.CRITERIA_CODES):
        st.session_state[f"w_{kode}"] = round(float(bobot_ahp[i]), 4)


# --------------------------------------------------------------------------
# HALAMAN: INPUT PEMOHON
# --------------------------------------------------------------------------
def tampilkan_hasil_simpan(info: dict) -> None:
    b = info["baris"]
    ss = st.session_state
    aksi = "diperbarui" if info["diubah"] else "disimpan"
    with st.container(border=True):
        st.markdown(f"**Berkas {info['id']} atas nama {b['nama_pemohon']} sudah {aksi}.**")
        n_indikator = int(b["iks_jumlah_indikator"])
        tabel = pd.DataFrame({
            "Kriteria": [f"{k} {cfg.CRITERIA_NAMES[k]}" for k in cfg.CRITERIA_CODES],
            "Nilai": [
                str(int(b["iks_skor"])),
                f"{b['kapasitas_angsur']:.0f}",
                str(int(b["skor_riwayat"])),
                str(int(b["skor_produktif"])),
                f"{b['pd_model']:.3f}",
                rupiah(b["nilai_pengajuan_rp"]),
            ],
            "Keterangan": [
                f"{n_indikator} dari {len(cfg.IKS_RULES)} indikator kebutuhan terpenuhi",
                f"Angsuran {rupiah(b['angsuran_bulanan'])}/bulan, "
                f"{b['rasio_angsuran_pendapatan']:.0%} dari penghasilan",
                formulir.LABEL["riwayat_kredit"][b["riwayat_kredit"]],
                formulir.LABEL["tujuan_pinjaman"][b["tujuan_pinjaman"]],
                "Di atas batas penolakan" if b["pd_model"] > ss.pd_batas
                else f"Di bawah batas penolakan {ss.pd_batas:.2f}",
                f"Jangka waktu {int(b['durasi_bulan'])} bulan",
            ],
        })
        st.dataframe(tabel, hide_index=True, width="stretch")
        if b["rasio_angsuran_pendapatan"] > 0.30:
            st.warning(
                "Angsuran melebihi 30% penghasilan rumah tangga. Pertimbangkan "
                "nominal yang lebih kecil atau jangka waktu yang lebih panjang."
            )
        st.button("Tutup", on_click=lambda: ss.pop("hasil_simpan", None))


def halaman_input(periode: str) -> None:
    ss = st.session_state
    judul("Input pemohon",
          f"Pengajuan periode {label_periode(periode)}. Nilai kriteria dihitung "
          "otomatis setelah data disimpan.")

    if ss.get("hasil_simpan"):
        tampilkan_hasil_simpan(ss["hasil_simpan"])
    if ss.get("ubah_id"):
        kiri, kanan = st.columns([5, 1])
        kiri.info(f"Mengubah berkas {ss.ubah_id}. Data lama akan ditimpa saat disimpan.")
        kanan.button("Batal ubah", on_click=batal_ubah, width="stretch")
    for galat in ss.pop("galat_form", []):
        st.error(galat)

    with st.form("form_pemohon"):
        bagian("A. Data diri")
        k1, k2, k3 = st.columns([2, 1, 1])
        k1.text_input("Nama lengkap", key="f_nama")
        k2.text_input("No. anggota", key="f_no_anggota", placeholder="Boleh dikosongkan")
        k3.number_input("Usia (tahun)", min_value=18, max_value=75, step=1, key="f_usia")
        k1, k2, k3 = st.columns(3)
        with k1:
            pilih("Jenis kelamin", "jenis_kelamin")
        with k2:
            pilih("Status perkawinan", "status_kawin")
        with k3:
            pilih("Status kependudukan", "pekerja_asing")
        k1, k2, _ = st.columns(3)
        with k1:
            pilih("Lama tinggal di alamat sekarang", "lama_domisili")
        with k2:
            pilih("Punya nomor HP atas nama sendiri", "telepon")

        bagian("B. Rumah tangga dan aset")
        k1, k2, k3 = st.columns(3)
        with k1:
            pilih("Status tempat tinggal", "status_rumah")
        with k2:
            pilih("Aset paling berharga", "kepemilikan_aset")
        with k3:
            pilih("Tabungan", "tabungan")
        k1, k2, k3 = st.columns(3)
        with k1:
            pilih("Rekening bank", "status_rekening")
        k2.number_input("Jumlah anggota rumah tangga", min_value=1, max_value=15,
                        step=1, key="f_anggota_rt")
        with k3:
            pilih("Orang yang ditanggung pemohon", "jumlah_tanggungan")

        bagian("C. Pekerjaan dan penghasilan")
        k1, k2, k3 = st.columns(3)
        with k1:
            pilih("Pekerjaan utama", "jenis_pekerjaan")
        with k2:
            pilih("Lama bekerja", "lama_bekerja")
        k3.number_input("Penghasilan rumah tangga per bulan (Rp)", min_value=0,
                        step=50_000, format="%d", key="f_penghasilan_rp")

        bagian("D. Riwayat pinjaman")
        k1, k2, k3 = st.columns(3)
        with k1:
            pilih("Riwayat pinjaman", "riwayat_kredit")
        with k2:
            pilih("Pinjaman yang pernah tercatat di koperasi", "jumlah_kredit_aktif")
        with k3:
            pilih("Cicilan lain yang sedang berjalan", "cicilan_lain")

        bagian("E. Pinjaman yang diajukan")
        k1, k2, k3, k4 = st.columns(4)
        k1.number_input("Nominal (Rp)", min_value=formulir.NOMINAL_MIN,
                        max_value=formulir.NOMINAL_MAKS, step=50_000, format="%d",
                        key="f_nominal_rp")
        k2.number_input("Jangka waktu (bulan)", min_value=formulir.TENOR_MIN,
                        max_value=formulir.TENOR_MAKS, step=1, key="f_tenor_bulan")
        with k3:
            pilih("Keperluan", "tujuan_pinjaman")
        with k4:
            pilih("Penjamin", "penjamin")

        st.write("")
        st.form_submit_button("Simpan dan hitung", type="primary",
                              on_click=proses_form, args=(periode,))


# --------------------------------------------------------------------------
# HALAMAN: DAFTAR PEMOHON
# --------------------------------------------------------------------------
def halaman_daftar(df: pd.DataFrame, periode: str) -> None:
    ss = st.session_state
    judul("Daftar pemohon", f"Seluruh berkas periode {label_periode(periode)}.")

    if ss.pakai_contoh:
        st.button("Sembunyikan data contoh", on_click=atur_contoh, args=(False,))
    else:
        st.button("Muat 40 data contoh", on_click=atur_contoh, args=(True,),
                  help="Pemohon dari data uji historis, untuk latihan dan demonstrasi.")

    if df.empty:
        st.info("Belum ada pemohon pada periode ini. Isi lewat menu Input pemohon, "
                "atau muat data contoh.")
        return

    total = df["nilai_pengajuan_rp"].sum()
    ringkasan([
        ("Jumlah pemohon", str(len(df))),
        ("Diisi petugas", str(int((df["sumber"] == "Petugas").sum()))),
        ("Total pengajuan", rupiah(total)),
        ("Terhadap plafon", f"{total / ss.plafon:.2f} kali".replace(".", ",")),
    ])

    tabel = pd.concat([
        pd.DataFrame({
            "No. berkas": df["id_pemohon"],
            "Nama": df["nama_pemohon"],
            "Nominal": df["nilai_pengajuan_rp"].map(rupiah),
            "Tenor (bln)": df["durasi_bulan"].astype(int),
            "Keperluan": df["tujuan_pinjaman"].map(formulir.LABEL["tujuan_pinjaman"]),
        }),
        tabel_kriteria(df),
        pd.DataFrame({"Sumber": df["sumber"]}),
    ], axis=1)
    st.dataframe(tabel, hide_index=True, width="stretch", column_config=FORMAT_KRITERIA,
                 height=min(38 * (len(tabel) + 1), 520))
    st.download_button(
        "Unduh daftar (CSV)", tabel.to_csv(index=False).encode("utf-8"),
        file_name=f"daftar_pemohon_{periode}.csv", mime="text/csv",
    )

    petugas = df[df["sumber"] == "Petugas"]
    if petugas.empty:
        return
    bagian("Ubah atau hapus berkas")
    id_pilih = st.selectbox("Berkas", petugas["id_pemohon"], format_func=nama_pemohon(petugas))
    k1, k2, _ = st.columns([1, 1, 4])
    k1.button("Ubah data", on_click=mulai_ubah, args=(id_pilih, periode), width="stretch")
    if k2.button("Hapus berkas", width="stretch"):
        ss["konfirmasi_hapus"] = id_pilih
    if ss.get("konfirmasi_hapus") == id_pilih:
        st.warning(f"Hapus berkas {id_pilih}? Data yang dihapus tidak dapat dikembalikan.")
        k1, k2, _ = st.columns([1, 1, 4])
        k1.button("Ya, hapus", type="primary", on_click=hapus_berkas, args=(id_pilih,),
                  width="stretch")
        k2.button("Batal", on_click=lambda: ss.pop("konfirmasi_hapus", None), width="stretch")


# --------------------------------------------------------------------------
# HALAMAN: HASIL PENILAIAN
# --------------------------------------------------------------------------
def halaman_hasil(df: pd.DataFrame, periode: str, bobot: np.ndarray) -> None:
    ss = st.session_state
    judul("Hasil penilaian",
          f"Peringkat prioritas dan pembagian plafon periode {label_periode(periode)}.")
    if len(df) < 2:
        st.info("Penilaian membutuhkan minimal dua pemohon.")
        return

    k1, k2, k3 = st.columns(3)
    k1.number_input("Plafon dana periode ini (Rp)", min_value=1_000_000,
                    max_value=10_000_000_000, step=1_000_000, format="%d", key="plafon")
    k2.number_input("Batas penolakan PD", min_value=0.30, max_value=0.95, step=0.01,
                    format="%.2f", key="pd_batas",
                    help="Pemohon dengan probabilitas gagal bayar di atas batas ini "
                         "ditolak, berapa pun peringkatnya.")
    k3.selectbox("Metode pemeringkatan", ["TOPSIS", "SAW", "VIKOR"], key="metode",
                 help="TOPSIS adalah metode utama. SAW dan VIKOR disediakan sebagai pembanding.")

    kep, matriks, benefit = nilai_pemohon(df, bobot)
    setuju = kep[kep["status_keputusan"] == "DISETUJUI"]
    tersalur = setuju["nilai_pengajuan_rp"].sum()
    ringkasan([
        ("Pemohon", str(len(kep))),
        ("Disetujui", f"{len(setuju)} orang"),
        ("Dana tersalur", rupiah(tersalur)),
        ("Sisa plafon", rupiah(ss.plafon - tersalur)),
    ])

    tabel = pd.concat([
        pd.DataFrame({
            "Peringkat": kep["rank_TOPSIS"].astype(int),
            "No. berkas": kep["id_pemohon"],
            "Nama": kep["nama_pemohon"],
            "Skor": kep["skor"],
            "Nominal": kep["nilai_pengajuan_rp"].map(rupiah),
        }).reset_index(drop=True),
        tabel_kriteria(kep).reset_index(drop=True),
        pd.DataFrame({
            "Status": kep["status_keputusan"].map(STATUS),
            # Alasan hanya ditulis untuk yang tidak disetujui; untuk yang
            # disetujui, alasannya sudah jelas dari peringkat.
            "Keterangan": np.where(kep["status_keputusan"] == "DISETUJUI", "",
                                   kep["alasan"]),
        }).reset_index(drop=True),
    ], axis=1)
    st.dataframe(tabel, hide_index=True, width="stretch", column_config=FORMAT_KRITERIA,
                 height=min(38 * (len(tabel) + 1), 560))
    st.download_button(
        "Unduh hasil (CSV)", tabel.to_csv(index=False).encode("utf-8"),
        file_name=f"hasil_penilaian_{periode}.csv", mime="text/csv",
    )

    bagian("Rincian pemohon")
    pid = st.selectbox("Pemohon", kep["id_pemohon"], format_func=nama_pemohon(kep))
    b = kep[kep["id_pemohon"] == pid].iloc[0]
    kiri, kanan = st.columns(2)
    with kiri:
        st.markdown(
            f"Peringkat **{int(b['rank_TOPSIS'])}** dari {len(kep)}, skor {b['skor']:.4f}.  \n"
            f"Status: **{STATUS[b['status_keputusan']]}**. {b['alasan']}."
        )
        V = ranking.topsis(matriks, bobot, benefit)["matriks_terbobot"]
        terkuat, terlemah = pipeline.faktor_peringkat(V, df["id_pemohon"].tolist().index(pid))
        st.markdown(
            f"Paling mengangkat: {terkuat} {cfg.CRITERIA_NAMES[terkuat]}.  \n"
            f"Paling menekan: {terlemah} {cfg.CRITERIA_NAMES[terlemah]}.  \n"
            "Keduanya dibandingkan dengan rata-rata pemohon lain."
        )
        st.markdown(
            f"Angsuran {rupiah(b['angsuran_bulanan'])} per bulan selama "
            f"{int(b['durasi_bulan'])} bulan, {b['rasio_angsuran_pendapatan']:.0%} "
            f"dari penghasilan {rupiah(b['pendapatan_rt_rp'])}."
        )
    with kanan:
        terpenuhi = [formulir.LABEL_INDIKATOR[k] for k in cfg.IKS_RULES if b.get(k, 0) == 1]
        st.markdown(f"**Indikator kebutuhan terpenuhi: {len(terpenuhi)} dari "
                    f"{len(cfg.IKS_RULES)}** (skor C1 = {int(b['iks_skor'])})")
        st.markdown("\n".join(f"- {t}" for t in terpenuhi) or "- Tidak ada")

    st.markdown(
        "<p class='catatan'>Hasil ini adalah rekomendasi. Keputusan akhir tetap "
        "berada pada pengurus koperasi.</p>", unsafe_allow_html=True,
    )


# --------------------------------------------------------------------------
# HALAMAN: BOBOT KRITERIA
# --------------------------------------------------------------------------
def halaman_bobot(sistem: dict) -> None:
    judul("Bobot kriteria",
          "Bobot hasil AHP dari tiga pengurus koperasi, digabung dengan rata-rata geometrik.")
    hasil_ahp = sistem["hasil_ahp"]

    tabel = sistem["tabel_responden"].copy()
    tabel.index = [f"Responden {i + 1}" for i in range(len(tabel) - 1)] + ["Gabungan"]
    tampil = tabel[cfg.CRITERIA_CODES].T
    tampil.index = [f"{k} {cfg.CRITERIA_NAMES[k]}" for k in cfg.CRITERIA_CODES]
    tampil.loc["Consistency Ratio (CR)"] = tabel["CR"].to_numpy()
    st.dataframe(tampil, width="stretch", column_config={
        c: st.column_config.NumberColumn(format="%.4f") for c in tampil.columns})
    status_cr = "memenuhi" if hasil_ahp.konsisten else "tidak memenuhi"
    n_lewat = int((tabel["CR"].iloc[:-1] > cfg.CR_THRESHOLD).sum())
    teks = f"CR gabungan {hasil_ahp.cr:.4f} {status_cr} batas {cfg.CR_THRESHOLD}."
    if n_lewat:
        teks += (f" CR {n_lewat} dari {len(tabel) - 1} responden masih di atas batas, "
                 "sehingga penilaian berpasangan sebaiknya diulang bersama pengurus.")
    st.markdown(teks)

    bagian("Penyesuaian bobot untuk simulasi")
    kolom = st.columns(3)
    for i, kode in enumerate(cfg.CRITERIA_CODES):
        kolom[i % 3].number_input(
            f"{kode} {cfg.CRITERIA_NAMES[kode]}", min_value=0.0, max_value=1.0,
            step=0.01, format="%.4f", key=f"w_{kode}",
        )
    st.button("Kembalikan ke bobot AHP", on_click=kembalikan_bobot, args=(hasil_ahp.bobot,))

    bobot = bobot_aktif()
    if bobot is None:
        st.error("Semua bobot bernilai nol. Isi setidaknya satu bobot.")
        return
    banding = pd.DataFrame({
        "Kriteria": [f"{k} {cfg.CRITERIA_NAMES[k]}" for k in cfg.CRITERIA_CODES],
        "Bobot AHP": hasil_ahp.bobot,
        "Bobot dipakai": bobot,
    })
    st.dataframe(banding, hide_index=True, width="stretch", column_config={
        c: st.column_config.NumberColumn(format="%.4f") for c in ("Bobot AHP", "Bobot dipakai")})
    if not np.allclose(bobot, hasil_ahp.bobot, atol=5e-4):
        st.warning("Bobot yang dipakai berbeda dari hasil AHP. Gunakan untuk simulasi, "
                   "bukan untuk keputusan resmi.")
    st.caption("Bobot otomatis dinormalisasi sehingga jumlahnya 1.")


# --------------------------------------------------------------------------
# HALAMAN: ANALISIS
# --------------------------------------------------------------------------
def halaman_analisis(df: pd.DataFrame, bobot: np.ndarray) -> None:
    judul("Analisis", "Kepekaan peringkat terhadap bobot dan simulasi satu pemohon. "
                      "Seluruh analisis memakai TOPSIS.")
    if len(df) < 3:
        st.info("Analisis membutuhkan minimal tiga pemohon.")
        return

    kep, matriks, benefit = nilai_pemohon(df, bobot)
    ids = df["id_pemohon"].tolist()
    label = nama_pemohon(df)

    bagian("Kepekaan terhadap bobot")
    k1, k2 = st.columns([2, 1])
    kode = k1.selectbox("Kriteria yang bobotnya diubah", cfg.CRITERIA_CODES,
                        format_func=lambda k: f"{k} {cfg.CRITERIA_NAMES[k]}")
    n_besar = k2.number_input("Pantau n peringkat teratas", min_value=3,
                              max_value=max(3, min(20, len(df))),
                              value=min(10, len(df)))
    idx = cfg.CRITERIA_CODES.index(kode)
    sens = sensitivity.analisis_sensitivitas_bobot(matriks, bobot, benefit, ids, idx)

    teratas = kep.nsmallest(min(8, len(kep)), "rank_TOPSIS")["id_pemohon"].tolist()
    grafik = sens[sens["id_pemohon"].isin(teratas)].pivot(
        index="bobot", columns="id_pemohon", values="peringkat")
    st.line_chart(grafik, height=320, x_label=f"Bobot {kode}", y_label="Peringkat")
    st.caption("Garis yang saling berpotongan menandakan pergantian urutan. "
               "Angka peringkat kecil berarti lebih diprioritaskan.")

    kiri, kanan = st.columns(2)
    with kiri:
        st.markdown(f"**Perubahan susunan {n_besar} besar**")
        titik = sensitivity.titik_balik_peringkat(sens, n_teratas=int(n_besar))
        if len(titik):
            st.dataframe(titik.rename(columns={
                "bobot_dari": "Dari bobot", "bobot_ke": "Ke bobot",
                "masuk_n_besar": "Masuk", "keluar_n_besar": "Keluar"}),
                hide_index=True, width="stretch")
        else:
            st.markdown("Tidak ada perubahan pada seluruh rentang bobot yang diuji.")
    with kanan:
        st.markdown(f"**Pemohon yang paling sering bertahan di {n_besar} besar**")
        stabil = sensitivity.stabilitas_peringkat_teratas(sens, n_teratas=int(n_besar))
        st.dataframe(stabil.head(10).rename(columns={
            "id_pemohon": "No. berkas", "jumlah_skenario": "Skenario",
            "persen_stabilitas": "Bertahan (%)"}), hide_index=True, width="stretch")

    bagian("Simulasi satu pemohon")
    kiri, kanan = st.columns(2)
    with kiri:
        st.markdown("**Bagaimana jika nilai kriteria berubah?**")
        pid = st.selectbox("Pemohon", ids, format_func=label, key="wi_id")
        kode_wi = st.selectbox("Kriteria", cfg.CRITERIA_CODES, key="wi_krit",
                               format_func=lambda k: f"{k} {cfg.CRITERIA_NAMES[k]}")
        j = cfg.CRITERIA_CODES.index(kode_wi)
        nilai_kini = float(matriks[ids.index(pid), j])
        lo, hi = cfg.CRITERIA_RANGE[kode_wi]
        lo = float(lo) if lo is not None else float(matriks[:, j].min())
        hi = float(hi) if hi is not None else float(matriks[:, j].max())
        langkah = {"C5": 0.01, "C6": 50_000.0}.get(kode_wi, 1.0)
        nilai_baru = st.slider(f"Nilai baru (sekarang {nilai_kini:,.3f})", lo, hi, nilai_kini,
                               step=langkah, key=f"wi_{pid}_{kode_wi}")
        hasil = sensitivity.what_if_pemohon(matriks, bobot, benefit, ids, pid, {j: nilai_baru})
        st.markdown(
            f"Peringkat {hasil['peringkat_sebelum']} menjadi "
            f"**{hasil['peringkat_sesudah']}**; {hasil['alternatif_lain_bergeser']} "
            "pemohon lain ikut bergeser."
        )
    with kanan:
        st.markdown("**Nilai berapa yang dibutuhkan untuk mencapai peringkat tertentu?**")
        pid_gs = st.selectbox("Pemohon", ids, format_func=label, key="gs_id")
        kode_gs = st.selectbox("Kriteria yang boleh berubah", cfg.CRITERIA_CODES, key="gs_krit",
                               format_func=lambda k: f"{k} {cfg.CRITERIA_NAMES[k]}")
        target = st.number_input("Peringkat yang dituju", 1, len(ids), 1, key="gs_target")
        if st.button("Hitung"):
            gs = sensitivity.goal_seeking(matriks, bobot, benefit, ids, pid_gs,
                                          cfg.CRITERIA_CODES.index(kode_gs), int(target))
            if gs["tercapai"]:
                st.markdown(
                    f"{kode_gs} perlu berubah dari {gs['nilai_awal']:,.3f} menjadi "
                    f"**{gs['nilai_dibutuhkan']:,.3f}** untuk mencapai peringkat "
                    f"{gs['peringkat_tercapai']}."
                )
            else:
                st.markdown("Peringkat itu tidak tercapai walaupun kriteria ini diubah "
                            "sampai batas wajarnya. Kelemahan pemohon ada pada kriteria lain.")


# --------------------------------------------------------------------------
# HALAMAN: EVALUASI
# --------------------------------------------------------------------------
def halaman_evaluasi(df: pd.DataFrame, sistem: dict, bobot: np.ndarray) -> None:
    ss = st.session_state
    judul("Evaluasi", "Pengujian sistem terhadap pemohon yang status pelunasannya sudah diketahui.")
    if df.empty or "target_macet" not in df or df["target_macet"].isna().any():
        st.info("Evaluasi hanya dapat dijalankan pada data contoh tanpa berkas isian "
                "petugas, karena membutuhkan status lancar atau macet yang sudah "
                "diketahui. Muat data contoh dari menu Daftar pemohon, lalu pilih "
                "periode yang belum berisi berkas.")
        return

    kep, matriks, benefit = nilai_pemohon(df, bobot)
    tabel = evaluasi.bandingkan_kebijakan(kep, plafon=ss.plafon, pd_batas=ss.pd_batas)
    uji = evaluasi.uji_signifikansi(kep, tabel)

    bagian("Perbandingan dengan cara pembagian lain")
    tampil = pd.DataFrame({
        "Penerima": tabel["n_penerima"].round(1),
        "Dana terpakai": tabel["dana_terpakai"].map(rupiah),
        "Macet (%)": (tabel["tingkat_macet"] * 100).round(1),
        "Rata-rata IKS": tabel["iks_rata2"].round(2),
        "Rata-rata PD": tabel["pd_rata2"].round(3),
    })
    tampil.index.name = "Cara pembagian"
    st.dataframe(tampil, width="stretch")
    st.markdown(
        f"Penerima yang dipilih sistem: {uji['macet_teramati']} macet dari "
        f"{uji['n_penerima']} orang, sedangkan pemilihan acak diperkirakan "
        f"{uji['macet_diharapkan_jika_acak']:.2f} orang. Uji binomial satu sisi "
        f"p = {uji['p_value']:.4f}."
    )

    bagian("Kinerja model probabilitas gagal bayar")
    m = sistem["hasil_model"].metrik_uji
    st.dataframe(pd.DataFrame({
        "Ukuran": ["AUC-ROC", "AUC-PR", "Brier score", "Recall kelas macet",
                   "Ambang klasifikasi"],
        "Nilai": [m["auc"], m["auc_pr"], m["brier"], m["recall"],
                  sistem["hasil_model"].ambang_optimal],
    }).round(4), hide_index=True, width="stretch")

    bagian("Kesesuaian antarmetode")
    banding = ranking.bandingkan_metode(matriks, bobot, benefit, df["id_pemohon"].tolist())
    korelasi = ranking.korelasi_peringkat(banding)
    korelasi.index = korelasi.columns = ["TOPSIS", "SAW", "VIKOR"]
    st.dataframe(korelasi, width="stretch")
    st.caption("Korelasi Spearman antarperingkat. Nilai mendekati 1 berarti "
               "urutan pemohon tidak bergantung pada pilihan metode.")


# --------------------------------------------------------------------------
# HALAMAN: RIWAYAT
# --------------------------------------------------------------------------
def halaman_riwayat(df: pd.DataFrame, periode: str, sistem: dict, bobot: np.ndarray) -> None:
    ss = st.session_state
    judul("Riwayat", "Hasil penilaian yang sudah disimpan sebagai arsip keputusan.")

    if len(df) >= 2:
        kep, _, _ = nilai_pemohon(df, bobot)
        k1, k2 = st.columns([4, 1])
        catatan = k1.text_input("Catatan", placeholder="Misalnya: hasil rapat pengurus 5 Desember")
        k2.write("")
        k2.write("")
        if k2.button("Simpan hasil", type="primary", width="stretch"):
            teks = f"{label_periode(periode)}; {ss.metode}; {catatan}".strip("; ")
            id_skenario = pipeline.simpan_skenario(
                kep, bobot, sistem["hasil_ahp"].cr, ss.plafon, teks, kolom_skor="skor")
            st.success(f"Tersimpan sebagai {id_skenario}.")
    else:
        st.info("Belum ada hasil penilaian untuk disimpan pada periode ini.")

    pipeline.pastikan_tabel_riwayat()
    try:
        with sqlite3.connect(cfg.DB_PATH) as conn:
            arsip = pd.read_sql_query(
                "SELECT s.id_skenario, s.waktu, s.plafon, s.catatan, "
                "COUNT(k.id_pemohon) AS pemohon, "
                "SUM(k.status = 'DISETUJUI') AS disetujui, SUM(k.nominal) AS tersalur "
                "FROM skenario s LEFT JOIN keputusan k USING (id_skenario) "
                "GROUP BY s.id_skenario ORDER BY s.waktu DESC LIMIT 30", conn)
    except Exception:
        arsip = pd.DataFrame()
    if arsip.empty:
        st.markdown("Arsip masih kosong.")
        return
    arsip["plafon"] = arsip["plafon"].map(rupiah)
    arsip["tersalur"] = arsip["tersalur"].fillna(0).map(rupiah)
    st.dataframe(arsip.rename(columns={
        "id_skenario": "Kode", "waktu": "Waktu", "plafon": "Plafon", "catatan": "Catatan",
        "pemohon": "Pemohon", "disetujui": "Disetujui", "tersalur": "Tersalur"}),
        hide_index=True, width="stretch")


# --------------------------------------------------------------------------
# UTAMA
# --------------------------------------------------------------------------
def gambar_sidebar() -> str:
    ss = st.session_state
    opsi = sorted(
        set(formulir.daftar_periode()) | {kode_periode(date.today()), ss.periode},
        reverse=True,
    )
    with st.sidebar:
        st.markdown(f"<div class='identitas'><b>{NAMA_LEMBAGA}</b><br>{NAMA_APLIKASI}</div>",
                    unsafe_allow_html=True)
        st.selectbox("Periode", opsi, format_func=label_periode, key="periode")
        st.radio("Menu", MENU, key="menu", label_visibility="collapsed")
    return ss.periode


def main() -> None:
    st.markdown(CSS, unsafe_allow_html=True)
    sistem = muat_sistem()
    siapkan_state(sistem)
    periode = gambar_sidebar()
    df = data_pemohon(sistem, periode)

    with st.sidebar:
        st.divider()
        st.markdown(
            f"<div class='identitas'>{len(df)} pemohon<br>"
            f"Plafon {rupiah(st.session_state.plafon)}</div>", unsafe_allow_html=True)

    bobot = bobot_aktif()
    menu = st.session_state.menu
    if bobot is None and menu not in ("Input pemohon", "Daftar pemohon", "Bobot kriteria"):
        st.error("Semua bobot kriteria bernilai nol. Perbaiki di menu Bobot kriteria.")
        return

    if menu == "Input pemohon":
        halaman_input(periode)
    elif menu == "Daftar pemohon":
        halaman_daftar(df, periode)
    elif menu == "Hasil penilaian":
        halaman_hasil(df, periode, bobot)
    elif menu == "Bobot kriteria":
        halaman_bobot(sistem)
    elif menu == "Analisis":
        halaman_analisis(df, bobot)
    elif menu == "Evaluasi":
        halaman_evaluasi(df, sistem, bobot)
    else:
        halaman_riwayat(df, periode, sistem, bobot)


main()
