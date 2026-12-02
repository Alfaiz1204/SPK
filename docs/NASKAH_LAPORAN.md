<!-- COVER -->
LAPORAN PROYEK

# SISTEM PENDUKUNG KEPUTUSAN PRIORITAS PENYALURAN KREDIT MIKRO PADA KOPERASI SIMPAN PINJAM MENGGUNAKAN AHP, TOPSIS, DAN RANDOM FOREST

Disusun oleh:

[Nama Penulis]
[NIM]

2026
<!-- PAGEBREAK -->

## ABSTRAK

Koperasi simpan pinjam kerap menerima pengajuan pinjaman yang jumlahnya melampaui dana tersedia, sehingga pengurus harus memilih pemohon yang didahulukan di antara dua tujuan yang saling bertarik: menjangkau anggota yang paling membutuhkan dan menjaga kredit macet tetap rendah. Penelitian ini membangun sistem pendukung keputusan (SPK) hybrid yang menggabungkan model prediksi probabilitas gagal bayar berbasis Random Forest, basis aturan Indeks Kebutuhan Sosial yang diadaptasi dari kriteria rumah tangga miskin BPS, dan pemeringkatan multikriteria. Enam kriteria dibobot dengan Analytic Hierarchy Process (AHP) dari penilaian tiga pengurus koperasi yang digabung dengan rata-rata geometrik, lalu pemohon diperingkat dengan TOPSIS dan plafon dibagi menurut peringkat dengan batas keras probabilitas gagal bayar 0,60. Data historis memakai Statlog German Credit (1.000 catatan) sebagai proksi yang dilokalkan ke konteks Kota Surakarta. Model Random Forest mencapai AUC-ROC 0,790 pada data uji. Pada simulasi 40 pemohon dengan plafon Rp60 juta, atau 2,6 kali lebih kecil daripada total pengajuan, sistem menyalurkan Rp59 juta kepada 19 pemohon tanpa satu pun kasus macet, dibandingkan 20,2% pada pembagian acak (uji binomial satu sisi, p = 0,0042). Keunggulan pada sisi risiko tidak diikuti sisi sasaran sosial: rata-rata indeks kebutuhan penerima hanya 0,08 poin di atas pembagian acak, sejalan dengan bobot kebutuhan sosial yang rendah (0,061). Sistem diimplementasikan sebagai aplikasi web Streamlit yang dapat diisi langsung oleh petugas koperasi.

**Kata kunci:** sistem pendukung keputusan, AHP, TOPSIS, Random Forest, kredit mikro, koperasi simpan pinjam
<!-- PAGEBREAK -->

## 1. PENDAHULUAN

### 1.1 Latar Belakang

Koperasi simpan pinjam (KSP) menjadi sumber pembiayaan utama bagi rumah tangga berpenghasilan rendah dan pelaku usaha mikro yang sulit menjangkau bank. Dana yang disalurkan berasal dari simpanan anggota, sehingga setiap kredit macet langsung menggerus dana milik anggota lain. Di Jawa Tengah, rata-rata 56 dari 813 peminjam per koperasi simpan pinjam mengalami kredit macet, atau sekitar 6,89% (BPS Provinsi Jawa Tengah, 2020). Angka ini sudah melampaui batas 5% yang lazim dipakai sebagai ambang kredit bermasalah yang sehat (Bank Indonesia, 2011).

Masalah penyaluran makin rumit ketika total pengajuan dalam satu periode melebihi plafon dana. Pengurus harus menentukan siapa yang didahulukan, dan di sini dua tujuan kelembagaan saling bertarik. Misi sosial koperasi menuntut dana sampai ke anggota yang paling membutuhkan, sedangkan keberlanjutan finansial menuntut dana diberikan kepada anggota yang paling mungkin melunasi. Pemohon yang paling membutuhkan tidak selalu yang paling aman, dan sebaliknya. Dalam praktik, keputusan semacam ini sering diambil berdasarkan urutan kedatangan berkas atau penilaian subjektif petugas, sehingga sulit ditelusuri dan sulit dipertanggungjawabkan kepada anggota yang pengajuannya ditunda.

Masalah ini bersifat semi-terstruktur. Komponen risiko dapat diperkirakan dari data historis, tetapi seberapa besar kebutuhan sosial harus ditimbang terhadap risiko adalah pertanyaan kebijakan yang jawabannya tidak ada di dalam data. Masalah semacam ini tepat ditangani sistem pendukung keputusan (SPK), yaitu sistem yang membantu, bukan menggantikan, pengambil keputusan dengan menggabungkan data, model, dan antarmuka dialog (Sprague & Carlson, 1982).

Penelitian ini membangun SPK hybrid untuk memeringkat pemohon kredit mikro. Bagian *data-driven* memakai model Random Forest (Breiman, 2001) untuk memperkirakan probabilitas gagal bayar. Bagian *knowledge-driven* memakai basis aturan Indeks Kebutuhan Sosial yang diadaptasi dari kriteria rumah tangga miskin BPS. Bagian *model-driven* memakai Analytic Hierarchy Process (AHP) untuk membobot kriteria berdasarkan penilaian pengurus koperasi (Saaty, 1980) dan TOPSIS untuk memeringkat pemohon (Hwang & Yoon, 1981). Hasil peringkat kemudian diterjemahkan menjadi keputusan penyaluran di bawah batas plafon.

### 1.2 Rumusan Masalah

1. Bagaimana merancang kriteria dan bobot yang menggabungkan kebutuhan sosial dan risiko gagal bayar pemohon kredit mikro?
2. Bagaimana memeringkat pemohon dan membagi plafon dana yang terbatas berdasarkan kriteria tersebut?
3. Seberapa baik hasil sistem dibandingkan cara pembagian lain, baik dari sisi risiko maupun ketepatan sasaran?

### 1.3 Tujuan

1. Menyusun enam kriteria keputusan beserta bobotnya melalui AHP dari penilaian pengurus koperasi.
2. Membangun model prediksi probabilitas gagal bayar sebagai salah satu kriteria.
3. Memeringkat pemohon dengan TOPSIS dan membagi plafon menurut peringkat dengan batas risiko yang ditetapkan kelembagaan.
4. Mengevaluasi hasil terhadap empat cara pembagian pembanding dan menguji ketahanannya terhadap perubahan metode, bobot, dan skala kriteria.
5. Mengimplementasikan sistem sebagai aplikasi web yang dapat diisi petugas koperasi.

### 1.4 Batasan

Data historis memakai Statlog German Credit karena data kredit mikro Indonesia pada tingkat individu tidak tersedia secara publik. Nilai pinjaman dan pendapatan dilokalkan ke konteks Kota Surakarta. Simulasi periode berjalan memakai 40 pemohon yang diambil dari data uji dengan plafon Rp60.000.000. Bobot AHP berasal dari tiga pengurus sebuah koperasi simpan pinjam, yang dalam laporan ini disebut menurut perannya.

## 2. METODE

### 2.1 Kerangka Sistem

Sistem disusun mengikuti paradigma Data-Dialog-Model (Sprague & Carlson, 1982). Subsistem data menangani ekstraksi, validasi, pembersihan, dan pelokalan. Subsistem model memuat model prediksi gagal bayar, AHP, TOPSIS beserta dua metode pembanding, alokasi plafon, dan analisis sensitivitas. Subsistem pengetahuan memuat aturan yang ditetapkan manusia, yaitu Indeks Kebutuhan Sosial dan skor dampak produktif. Subsistem dialog berupa aplikasi web untuk petugas. Alur kerjanya adalah sebagai berikut.

1. Ekstraksi dan pembersihan data historis.
2. Pemisahan data latih (70%) dan data uji (30%) secara terstratifikasi.
3. Pelatihan dan pemilihan model prediksi gagal bayar pada data latih.
4. Kalibrasi skor riwayat kredit pada data latih.
5. Pembentukan berkas pemohon periode berjalan dan perhitungan enam kriteria.
6. Pembobotan kriteria dengan AHP.
7. Pemeringkatan dengan TOPSIS, lalu alokasi plafon.
8. Evaluasi terhadap cara pembagian lain dan analisis ketahanan.

Urutan ini memastikan setiap komponen yang memakai label lancar atau macet hanya dihitung dari data latih, sehingga data uji tetap bersih untuk evaluasi.

### 2.2 Data

Data historis adalah Statlog German Credit dari UCI Machine Learning Repository (Hofmann, 1994), berisi 1.000 catatan peminjam dengan 20 atribut (7 numerik dan 13 kategorik) serta label 700 lancar dan 300 macet. Pemeriksaan data tidak menemukan nilai hilang, duplikat, maupun kode kategori asing. Pencilan ekstrem pada jumlah kredit (20 catatan) dan jangka waktu (8 catatan) diredam dengan winsorizing. Data dipisah menjadi 700 catatan latih dan 300 catatan uji dengan proporsi label yang sama. Sebanyak 40 pemohon periode berjalan diambil acak dari data uji agar menyerupai berkas baru yang belum pernah dilihat model; 10 di antaranya berlabel macet.

Karena data berdenominasi Deutsche Mark, nilai pinjaman diterjemahkan ke Rupiah dengan pemetaan kuantil: pinjaman pada persentil tertentu di sebaran historis dipetakan ke persentil yang sama pada sebaran rujukan pinjaman koperasi. Sebaran rujukan berbentuk log-normal dan dinyatakan sebagai kelipatan Upah Minimum Kota Surakarta 2026 sebesar Rp2.570.000 (Pemerintah Provinsi Jawa Tengah, 2025), dibatasi 0,4 sampai 6 kali UMK, lalu dibulatkan ke kelipatan Rp50.000. Hasilnya, nilai pengajuan 40 pemohon berkisar Rp1.050.000 sampai Rp14.650.000 dengan total Rp156.100.000, atau 2,60 kali plafon. Pendapatan rumah tangga pemohon contoh diperkirakan dari jenis pekerjaan dan lama bekerja terhadap UMK, dan jumlah anggota rumah tangga dikalibrasi ke rata-rata rumah tangga miskin Jawa Tengah, yaitu 4,31 orang (BPS Provinsi Jawa Tengah, 2026). Angsuran bulanan dihitung dengan rumus anuitas:

[[RUMUS: anuitas]]

dengan $A$ angsuran per bulan, $P$ nominal pinjaman, $i$ bunga per bulan (18% per tahun dibagi 12), dan $t$ jangka waktu dalam bulan.

### 2.3 Kriteria Keputusan

Enam kriteria dipakai, dengan dasar penetapan yang berbeda-beda sesuai sifatnya (Tabel 1).

**Tabel 1.** Kriteria keputusan

| Kode | Kriteria | Arah | Rentang | Dasar penetapan |
|---|---|---|---|---|
| C1 | Indeks Kebutuhan Sosial (IKS) | benefit | 1–11 | Adaptasi kriteria rumah tangga miskin BPS |
| C2 | Kapasitas Angsur | benefit | 0–100 | Transformasi beban angsuran terhadap penghasilan |
| C3 | Riwayat Kredit | benefit | 1–5 | Kalibrasi tingkat macet pada data latih |
| C4 | Dampak Produktif | benefit | 1–5 | Kebijakan pengelola koperasi |
| C5 | Probabilitas Gagal Bayar (PD) | cost | 0–1 | Keluaran model Random Forest |
| C6 | Nilai Pengajuan | cost | Rp1.050.000–Rp15.400.000 | Nominal yang diajukan |

**C1 Indeks Kebutuhan Sosial.** Dari 14 kriteria rumah tangga miskin BPS, sepuluh memiliki padanan atribut pada data, misalnya tidak memiliki tabungan, tidak memiliki aset, tidak menempati rumah sendiri, dan pekerjaan tidak tetap. Empat kriteria lain (luas lantai, jenis lantai, jenis dinding, dan sumber air minum) tidak memiliki padanan dan tidak diimputasi. Setiap indikator $K_k$ bernilai 1 bila terpenuhi dan 0 bila tidak, sehingga:

[[RUMUS: iks]]

dengan skor 1 berarti tidak ada indikator kebutuhan yang terpenuhi dan skor 11 berarti seluruh indikator terpenuhi.

**C2 Kapasitas Angsur.** Atribut beban angsuran berskala ordinal 1–4, dengan 1 berarti angsuran menyerap porsi penghasilan terkecil. Atribut ini dibalik menjadi kriteria benefit:

[[RUMUS: c2]]

dengan $b$ tingkat beban angsuran. Untuk pengajuan yang diisi petugas, $b$ dihitung dari rasio angsuran terhadap penghasilan: di bawah 20% tingkat 1, 20–25% tingkat 2, 25–35% tingkat 3, dan 35% ke atas tingkat 4.

**C3 Riwayat Kredit.** Kelompok riwayat kredit diurutkan menurut tingkat macet pada data latih, lalu diberi skor 5 (macet terendah) sampai 1 (macet tertinggi).

**C4 Dampak Produktif.** Skor ditetapkan pengelola menurut tujuan pinjaman: 5 untuk modal usaha dan pelatihan kerja, 4 untuk pendidikan dan kendaraan bekas, 3 untuk perbaikan rumah, perabot, dan kendaraan baru, 2 untuk peralatan rumah tangga dan lainnya, serta 1 untuk barang elektronik dan liburan.

**C5 Probabilitas Gagal Bayar** adalah keluaran model prediktif (subbab 2.4), dan **C6 Nilai Pengajuan** adalah nominal Rupiah yang diminta.

Skor ordinal C1, C3, dan C4 sengaja dimulai dari 1. Normalisasi TOPSIS bersifat rasio, sehingga nilai nol dibaca sebagai "tidak ada sama sekali", padahal pada skor ordinal angka terendah hanya berarti tingkat paling rendah. C2 dan C5 tetap dapat bernilai nol karena nolnya bermakna: C2 = 0 berarti tidak ada kapasitas angsur tersisa, dan C5 = 0 berarti tidak ada risiko gagal bayar.

### 2.4 Model Prediksi Gagal Bayar

Tiga kandidat model dibandingkan: Logistic Regression, Random Forest, dan Histogram Gradient Boosting. Atribut numerik distandardisasi dan atribut kategorik diubah dengan one-hot encoding di dalam pipeline, sehingga transformasi hanya dipelajari dari data latih. Ketiga model memakai pembobotan kelas seimbang karena label macet hanya 30%. Model dipilih berdasarkan AUC-ROC rata-rata pada validasi silang 5 lipatan terstratifikasi di data latih. Random Forest yang terpilih memakai 500 pohon, kedalaman maksimum 12, dan minimum 8 sampel per daun.

Ambang klasifikasi tidak ditetapkan 0,50, melainkan dipilih untuk meminimalkan biaya salah klasifikasi. Dokumentasi dataset menyatakan bahwa meloloskan peminjam yang kemudian macet lima kali lebih mahal daripada menolak peminjam yang sebenarnya lancar. Ambang dipilih dari prediksi *out-of-fold* data latih, sehingga data uji hanya dipakai sekali untuk pelaporan akhir.

### 2.5 Pembobotan dengan AHP

Bobot kriteria ditetapkan dengan AHP (Saaty, 1980). Tiga pengurus koperasi mengisi kuesioner perbandingan berpasangan secara daring pada 20–21 November 2026: dua orang manajer/bendahara (Responden 1 dan 2) dan ketua pengurus (Responden 3). Setiap responden menjawab 15 pasangan perbandingan dengan skala Saaty 1–9. Matriks ketiga responden digabung dengan rata-rata geometrik per sel (*aggregation of individual judgments*, AIJ), satu-satunya cara rata-rata yang mempertahankan sifat resiprokal matriks (Forman & Peniwati, 1998).

Bobot diperoleh dari vektor eigen utama matriks gabungan. Konsistensi penilaian diuji dengan indeks konsistensi dan rasio konsistensi:

[[RUMUS: ci]]

[[RUMUS: cr]]

dengan $λ_{maks}$ nilai eigen terbesar, $n$ = 6 jumlah kriteria, dan $RI$ = 1,24 indeks acak Saaty untuk enam kriteria. Penilaian dianggap konsisten bila $CR$ ≤ 0,10.

### 2.6 Pemeringkatan dengan TOPSIS

Pemohon diperingkat dengan TOPSIS (Hwang & Yoon, 1981). Langkah pertama adalah normalisasi vektor terhadap nilai mentah $x_{ij}$, yaitu nilai pemohon $i$ pada kriteria $j$:

[[RUMUS: r]]

dengan $m$ jumlah pemohon. Hasil normalisasi kemudian dikalikan bobot kriteria $w_j$:

[[RUMUS: v]]

Solusi ideal positif $A^+$ disusun dari nilai $v_{ij}$ terbaik tiap kriteria, yaitu nilai maksimum untuk kriteria benefit dan nilai minimum untuk kriteria cost. Solusi ideal negatif $A^-$ disusun dari nilai terburuk. Jarak setiap pemohon ke kedua solusi ideal dihitung dengan:

[[RUMUS: dplus]]

[[RUMUS: dmin]]

dengan $n$ jumlah kriteria. Skor kedekatan pemohon terhadap solusi ideal adalah:

[[RUMUS: c]]

Nilai $C_i$ berada antara 0 dan 1, dan pemohon diurutkan dari skor tertinggi.

Sebagai pembanding, pemeringkatan juga dihitung dengan SAW (normalisasi min-max) dan VIKOR dengan v = 0,5 (Opricovic & Tzeng, 2004). Kesesuaian ketiganya diukur dengan korelasi peringkat Spearman.

### 2.7 Alokasi Plafon

Peringkat diterjemahkan menjadi keputusan dengan dua aturan. Pertama, pemohon dengan PD di atas 0,60 ditolak berapa pun peringkatnya. Batas ini ditetapkan sebagai kebijakan kelembagaan karena di atas nilai tersebut tingkat gagal bayar historis melampaui 50%. Aturan ini diperlukan karena TOPSIS bersifat kompensatoris: skor kebutuhan yang sangat tinggi dapat menutupi risiko yang sangat tinggi. Kedua, plafon diberikan berurutan menurut peringkat sampai dana habis. Pemohon yang nominalnya melebihi sisa dana ditunda, dan alokasi dilanjutkan ke peringkat berikutnya.

### 2.8 Evaluasi

Hasil sistem dibandingkan dengan empat cara pembagian lain pada plafon dan batas PD yang sama: (1) hanya risiko, yaitu mendahulukan PD terkecil; (2) hanya kebutuhan, yaitu mendahulukan IKS terbesar; (3) siapa cepat, yaitu menurut urutan berkas; dan (4) undian, yaitu urutan acak yang diulang 2.000 kali. Ukuran yang dipakai adalah tingkat macet aktual penerima dan rata-rata IKS penerima. Klaim tingkat macet diuji dengan uji binomial satu sisi terhadap laju macet kohort.

Ketahanan hasil diuji dengan tiga cara: kesesuaian peringkat TOPSIS, SAW, dan VIKOR; variasi bobot C1 dari 0,05 sampai 0,60 dengan langkah 0,025 (23 skenario); dan perbandingan konvensi skala kriteria. Analisis *what-if* dan *goal seeking* disediakan untuk menelusuri dampak perubahan nilai satu pemohon.

### 2.9 Implementasi

Sistem dibangun dengan Python, memakai pandas untuk pengolahan data, scikit-learn untuk model, Streamlit untuk antarmuka, dan SQLite untuk menyimpan isian pengajuan serta riwayat keputusan. Seluruh tahap memakai random state 42 sehingga hasilnya dapat direproduksi.

## 3. HASIL DAN DISKUSI

### 3.1 Bobot Kriteria

Tabel 2 menunjukkan bobot tiap responden dan bobot gabungan. Probabilitas gagal bayar (C5) memperoleh bobot terbesar, 0,342, diikuti riwayat kredit (C3) 0,251. Kebutuhan sosial (C1) hanya memperoleh 0,061, terkecil kedua setelah nilai pengajuan.

**Tabel 2.** Bobot AHP per responden dan gabungan

| Kriteria | Responden 1 | Responden 2 | Responden 3 | Gabungan |
|---|---|---|---|---|
| C1 Indeks Kebutuhan Sosial | 0,1781 | 0,0279 | 0,0368 | 0,0607 |
| C2 Kapasitas Angsur | 0,1231 | 0,0811 | 0,1713 | 0,1295 |
| C3 Riwayat Kredit | 0,1099 | 0,3576 | 0,2964 | 0,2510 |
| C4 Dampak Produktif | 0,1966 | 0,1060 | 0,1545 | 0,1565 |
| C5 Probabilitas Gagal Bayar | 0,3228 | 0,3911 | 0,2305 | 0,3424 |
| C6 Nilai Pengajuan | 0,0695 | 0,0364 | 0,1105 | 0,0599 |
| Consistency Ratio (CR) | 0,5005 | 0,1634 | 0,2296 | 0,0643 |

Matriks gabungan menghasilkan λmaks = 6,399, CI = 0,080, dan CR = 0,064, di bawah ambang 0,10. Namun ketiga responden secara individual memiliki CR di atas ambang, dengan Responden 1 paling tinggi (0,50). Agregasi rata-rata geometrik meratakan pertentangan antarresponden sehingga matriks gabungan tampak konsisten, padahal penilaian tiap individu belum koheren. Bobot ini sah dipakai untuk prototipe, tetapi wawancara perbandingan berpasangan perlu diulang sebelum sistem dipakai untuk keputusan nyata.

Pola bobot juga menunjukkan bahwa pengurus lebih mengutamakan keberlanjutan finansial daripada misi sosial: gabungan bobot C3 dan C5 mencapai 0,593, sedangkan C1 hanya 0,061. Hanya Responden 1 yang memberi C1 bobot cukup berarti (0,178).

[[GAMBAR: 01_bobot_ahp.png | Gambar 1. Bobot kriteria hasil AHP gabungan tiga pengurus koperasi]]

### 3.2 Model Prediksi Gagal Bayar

Tabel 3 menunjukkan hasil validasi silang. Random Forest memperoleh AUC-ROC tertinggi, 0,775. Selisihnya terhadap Logistic Regression (0,013) masih di dalam rentang simpangan baku, sehingga keunggulannya tidak dapat disebut signifikan.

**Tabel 3.** Perbandingan kandidat model (validasi silang 5 lipatan pada data latih)

| Model | AUC-ROC rata-rata | Simpangan baku |
|---|---|---|
| Random Forest | 0,7746 | 0,0376 |
| Logistic Regression | 0,7619 | 0,0281 |
| Histogram Gradient Boosting | 0,7534 | 0,0254 |

Pada data uji (300 catatan), Random Forest menghasilkan AUC-ROC 0,790, AUC-PR 0,641, dan Brier score 0,186. Dengan ambang biaya-minimum 0,41, model menangkap 74 dari 90 kasus macet (recall 0,822) dengan presisi 0,451. Total biaya salah klasifikasi sebesar 170 unit, lebih rendah daripada 190 unit pada ambang 0,50 dan 450 unit bila semua pemohon diloloskan tanpa model (Gambar 2). Presisi yang rendah adalah konsekuensi yang disengaja: ketika meloloskan pemohon macet lima kali lebih mahal, menolak sebagian pemohon lancar adalah harga yang wajar.

[[GAMBAR: 04_kurva_biaya.png | Gambar 2. Biaya salah klasifikasi pada berbagai ambang; ambang 0,41 dipilih dari prediksi out-of-fold data latih]]

Atribut paling berpengaruh adalah tidak memiliki rekening giro (20,1%), jangka waktu pinjaman (10,8%), jumlah kredit (10,0%), dan usia (7,0%). Kalibrasi skor riwayat kredit memberi temuan yang berlawanan dengan intuisi (Tabel 4). Pemohon yang belum pernah meminjam justru paling sering macet (57,1%), sedangkan pemohon yang memiliki kredit di lembaga lain paling jarang macet (17,6%). Gejala ini dikenal sebagai efek *thin file*: berkas yang kosong bukan berkas yang bersih, melainkan berkas yang belum pernah teruji.

**Tabel 4.** Kalibrasi skor riwayat kredit (C3) pada 700 data latih

| Kelompok riwayat | Tingkat macet | n | Skor C3 |
|---|---|---|---|
| Akun kritis / kredit di lembaga lain | 17,6% | 205 | 5 |
| Kredit berjalan, pembayaran lancar | 31,8% | 362 | 4 |
| Pernah menunggak | 32,8% | 67 | 3 |
| Semua kredit di bank ini lunas | 55,3% | 38 | 2 |
| Belum pernah kredit | 57,1% | 28 | 1 |

### 3.3 Hasil Pemeringkatan dan Alokasi Plafon

Dari 40 pemohon dengan total pengajuan Rp156.100.000, sistem menyetujui 19 pemohon dengan total Rp59.000.000 (98,3% plafon), menunda 15 pemohon karena sisa dana tidak mencukupi, dan menolak 6 pemohon karena PD di atas 0,60. Pemohon yang disetujui adalah peringkat 1 sampai 19. Tabel 5 menampilkan sepuluh peringkat teratas.

**Tabel 5.** Sepuluh peringkat teratas (TOPSIS)

| Peringkat | Pemohon | C1 | C2 | C3 | C4 | C5 | C6 (Rp) | Skor |
|---|---|---|---|---|---|---|---|---|
| 1 | P0716 | 6 | 100,0 | 5 | 4 | 0,192 | 7.750.000 | 0,8360 |
| 2 | P0373 | 9 | 100,0 | 5 | 3 | 0,302 | 3.150.000 | 0,7493 |
| 3 | P0023 | 8 | 100,0 | 5 | 3 | 0,326 | 3.250.000 | 0,7279 |
| 4 | P0437 | 7 | 66,7 | 4 | 3 | 0,265 | 1.050.000 | 0,7140 |
| 5 | P0727 | 6 | 66,7 | 5 | 1 | 0,147 | 2.100.000 | 0,7033 |
| 6 | P0576 | 6 | 66,7 | 5 | 3 | 0,326 | 3.850.000 | 0,6793 |
| 7 | P0672 | 4 | 66,7 | 4 | 5 | 0,355 | 6.000.000 | 0,6624 |
| 8 | P0161 | 4 | 33,3 | 5 | 1 | 0,153 | 3.900.000 | 0,6385 |
| 9 | P0284 | 6 | 0,0 | 5 | 3 | 0,128 | 2.450.000 | 0,6342 |
| 10 | P0545 | 7 | 0,0 | 5 | 3 | 0,150 | 1.900.000 | 0,6296 |

Peringkat teratas tidak ditentukan oleh satu kriteria. P0373, misalnya, memiliki IKS tertinggi di antara sepuluh besar (9, artinya delapan dari sepuluh indikator kebutuhan terpenuhi) dan PD 0,302, tetapi berada di peringkat kedua karena P0716 unggul pada PD (0,192) dan dampak produktif. Setiap peringkat disertai penjelasan kriteria yang paling mengangkat dan paling menekan posisi pemohon dibandingkan rata-rata pemohon lain, sehingga keputusan dapat dibacakan kepada anggota.

Enam pemohon yang ditolak berada di peringkat 27 sampai 40, dan tiga di antaranya memang macet. Dari 15 pemohon yang ditunda, tujuh macet. Seluruh sepuluh kasus macet dalam kohort berada di luar kelompok penerima.

### 3.4 Perbandingan dengan Cara Pembagian Lain

**Tabel 6.** Perbandingan cara pembagian pada plafon Rp60.000.000 dan batas PD 0,60

| Cara pembagian | Penerima | Macet aktual | Rata-rata IKS | Rata-rata PD |
|---|---|---|---|---|
| SPK (AHP + TOPSIS) | 19 | 0,0% | 6,11 | 0,264 |
| Hanya risiko (PD terkecil) | 18 | 5,6% | 6,28 | 0,253 |
| Hanya kebutuhan (IKS terbesar) | 20 | 20,0% | 6,95 | 0,324 |
| Siapa cepat (urutan berkas) | 23 | 21,7% | 6,22 | 0,371 |
| Undian (rata-rata 2.000 kali) | 19,0 | 20,2% | 6,03 | 0,357 |

Pada sisi risiko, sistem tidak hanya lebih baik daripada undian tetapi juga melampaui kebijakan yang semata-mata mengejar risiko terendah (0,0% berbanding 5,6%). Salah satu kemungkinan penyebabnya adalah riwayat kredit (C3) dan kapasitas angsur (C2) membawa informasi risiko yang tidak sepenuhnya tertangkap oleh PD. Namun selisih keduanya hanya satu kasus macet, sehingga keunggulan atas kebijakan tersebut belum dapat dianggap bermakna. Uji binomial satu sisi menunjukkan bahwa bila 19 penerima diambil acak dari kohort dengan laju macet 25%, diharapkan 4,75 kasus macet, sedangkan yang teramati nol (p = 0,0042). Hasil ini juga berada di bawah ambang sehat 5% dan rata-rata KSP Jawa Tengah 6,89% (BPS Provinsi Jawa Tengah, 2020).

Pada sisi ketepatan sasaran, hasilnya jauh lebih lemah. Rata-rata IKS penerima (6,11) hanya 0,08 poin di atas undian dan masih di bawah kebijakan "hanya risiko" maupun "siapa cepat". Sistem menangkap 8,2% dari potensi perbaikan sasaran antara undian dan kebijakan "hanya kebutuhan". Penyebab utamanya adalah bobot C1 yang rendah (0,061): sistem bekerja sesuai preferensi pengurus, dan preferensi itu menempatkan risiko jauh di atas kebutuhan sosial. Bila koperasi ingin misi sosial lebih terasa, yang perlu ditinjau adalah bobot, bukan metodenya.

[[GAMBAR: 05_perbandingan_kebijakan.png | Gambar 3. Tingkat macet dan rata-rata IKS penerima pada lima cara pembagian]]

Hubungan kebutuhan dan risiko juga diperiksa langsung (Gambar 4). Pada 1.000 data historis, IKS berkorelasi positif dengan kejadian macet (r = +0,154): pemohon yang lebih membutuhkan memang lebih berisiko. Pada 40 pemohon periode berjalan, korelasi IKS dengan PD justru −0,077, sehingga pertukaran antara kedua tujuan nyaris tidak mengikat. Pada kohort ini, pemohon berkebutuhan tinggi sebenarnya dapat didahulukan tanpa tambahan risiko berarti, dan bobot C1 yang rendah membuat peluang itu tidak dimanfaatkan. Kondisi ini berlaku untuk kohort ini saja dan perlu diperiksa ulang setiap periode.

[[GAMBAR: 02_tradeoff_iks_pd.png | Gambar 4. Hubungan IKS dan risiko gagal bayar pada populasi historis (kiri) dan periode berjalan (kanan)]]

### 3.5 Ketahanan Hasil

**Antarmetode.** Korelasi Spearman antara peringkat TOPSIS dan SAW sebesar 0,957, TOPSIS dan VIKOR 0,967, serta SAW dan VIKOR 0,966. Urutan pemohon karenanya tidak bergantung kuat pada pilihan metode.

**Terhadap bobot.** Ketika bobot C1 digeser dari 0,05 sampai 0,60, susunan sepuluh besar berubah pada delapan titik (Gambar 5). Empat pemohon (P0023, P0373, P0437, dan P0545) bertahan di sepuluh besar pada seluruh 23 skenario, sehingga keputusan atas mereka dapat diambil dengan yakin. Pemohon di peringkat menengah lebih peka terhadap bobot dan layak ditinjau manual.

[[GAMBAR: 03_sensitivitas_C1.png | Gambar 5. Perubahan peringkat pemohon teratas ketika bobot C1 divariasikan]]

**Terhadap skala kriteria.** Versi awal sistem memakai skala berbasis nol untuk seluruh skor ordinal. Tabel 7 membandingkannya dengan skala akhir dan dengan uji coba yang menggeser semua kriteria.

**Tabel 7.** Pengaruh konvensi skala kriteria terhadap hasil

| Ukuran | Skala berbasis nol | Skala akhir | Semua kriteria digeser |
|---|---|---|---|
| Peringkat TOPSIS yang bergeser | – | 25 dari 40 | 34 dari 40 |
| Peringkat SAW dan VIKOR yang bergeser | – | 0 | 0 |
| Status keputusan yang berubah | – | 0 | 4 |
| Macet aktual pada penerima | 0,0% | 0,0% | 4,8% (1 dari 21) |
| Uji binomial | p = 0,0042 | p = 0,0042 | p = 0,0190 |

SAW dan VIKOR memakai normalisasi selisih yang kebal terhadap pergeseran skala, sedangkan normalisasi vektor TOPSIS tidak. Pada skala akhir urutan tengah bergeser tetapi tidak ada keputusan yang berubah. Uji coba dengan menggeser semua kriteria menunjukkan batas ketahanan itu: empat status berubah dan satu pemohon macet lolos. Klaim 0,0% karenanya sahih untuk konvensi skala yang dipakai, tetapi tidak kebal terhadap pilihan konvensi tersebut.

**Simulasi satu pemohon.** P0871 berada di peringkat 15 dengan PD 0,374. Bila pemohon ini menghadirkan penjamin sehingga PD turun 40% menjadi 0,225, peringkatnya naik ke 7. Penelusuran *goal seeking* menunjukkan PD perlu turun ke 0,158 agar P0871 mencapai peringkat 5. Analisis semacam ini memberi petugas saran konkret yang dapat disampaikan kepada pemohon.

### 3.6 Aplikasi untuk Petugas Koperasi

Sistem diimplementasikan sebagai aplikasi web Streamlit dengan tujuh menu: Input pemohon, Daftar pemohon, Hasil penilaian, Bobot kriteria, Analisis, Evaluasi, dan Riwayat. Pengajuan dikelompokkan per periode bulanan.

Petugas mengisi formulir lima bagian dengan pertanyaan berbahasa sehari-hari: data diri, rumah tangga dan aset, pekerjaan dan penghasilan, riwayat pinjaman, serta pinjaman yang diajukan (Gambar 6). Petugas tidak perlu mengisi nilai kriteria. Sistem menerjemahkan jawaban ke 20 atribut model, memetakan nominal Rupiah ke skala historis dengan pemetaan kuantil terbalik, menghitung angsuran dan rasio beban, lalu menghitung C1–C6 termasuk PD. Setelah disimpan, petugas langsung melihat nilai keenam kriteria beserta keterangannya, misalnya jumlah indikator kebutuhan yang terpenuhi dan persentase angsuran terhadap penghasilan. Peringatan muncul bila angsuran melebihi 30% penghasilan.

[[GAMBAR: 07_aplikasi_input.png | Gambar 6. Formulir input pemohon pada aplikasi petugas]]

Menu Hasil penilaian menampilkan peringkat, status, dan alasan tiap pemohon pada plafon dan batas PD yang dapat diatur petugas (Gambar 7). Rincian tiap pemohon memuat kriteria yang paling mengangkat dan menekan posisinya serta daftar indikator kebutuhan yang terpenuhi. Hasil dapat diunduh dan disimpan sebagai arsip keputusan. Untuk latihan dan demonstrasi tersedia 40 data contoh dari data uji, dan menu Evaluasi hanya aktif bila status pelunasan seluruh pemohon sudah diketahui.

[[GAMBAR: 08_aplikasi_hasil.png | Gambar 7. Halaman hasil penilaian (data contoh ditambah tiga isian uji)]]

### 3.7 Limitasi

1. **Data proksi.** Data historis berasal dari Jerman tahun 1990-an dan berdenominasi Deutsche Mark. Pemetaan kuantil ke Rupiah mengasumsikan struktur risiko bersifat ordinal lintas negara, dan asumsi ini tidak dapat diuji tanpa data angsuran koperasi Indonesia yang berlabel. Grömping (2019) juga melaporkan bahwa sebagian pengodean atribut pada versi UCI dataset ini keliru, sehingga arah beberapa atribut, termasuk beban angsuran yang menjadi dasar C2, perlu diperiksa ulang.
2. **PD bersifat relatif.** Karena model dilatih dengan pembobotan kelas seimbang dan nilai pinjaman dilokalkan, PD sahih sebagai peringkat risiko relatif antarpemohon, bukan sebagai peluang gagal bayar absolut.
3. **Kohort simulasi dan sampel kecil.** Empat puluh pemohon berasal dari data uji, bukan berkas pengajuan nyata. Dengan 19 penerima, satu kasus macet saja menggeser tingkat macet sebesar 5,3 poin persentase.
4. **Konsistensi AHP individual.** CR gabungan memenuhi ambang, tetapi CR ketiga responden di atas 0,10. Wawancara perlu diulang dengan pendampingan agar setiap responden konsisten.
5. **IKS belum lengkap.** Empat dari 14 indikator BPS tidak memiliki padanan data. Indikator status pendatang terpenuhi pada 96,3% catatan sehingga hampir tidak membedakan pemohon.
6. **Kepekaan TOPSIS terhadap skala.** Seperti ditunjukkan Tabel 7, pilihan titik nol skala ordinal ikut menentukan urutan pemohon di tengah.
7. **Kemudahan penggunaan belum diuji pengguna nyata.** Evaluasi heuristik dilakukan pada versi antarmuka sebelumnya, sedangkan kuesioner System Usability Scale belum disebar kepada petugas koperasi.

## 4. KESIMPULAN

Penelitian ini membangun sistem pendukung keputusan hybrid untuk memprioritaskan penyaluran kredit mikro pada koperasi simpan pinjam ketika dana lebih kecil daripada total pengajuan. Sistem menggabungkan model Random Forest untuk probabilitas gagal bayar, basis aturan Indeks Kebutuhan Sosial dari kriteria BPS, pembobotan AHP dari tiga pengurus koperasi, dan pemeringkatan TOPSIS dengan batas keras PD 0,60.

Pada simulasi 40 pemohon dengan plafon Rp60 juta, sistem menyalurkan 98,3% plafon kepada 19 pemohon tanpa kasus macet, sedangkan pembagian acak menghasilkan 20,2% (p = 0,0042). Hasil ini melampaui kebijakan yang hanya mengejar risiko terendah dan berada di bawah ambang sehat 5%. Peringkat juga stabil terhadap pergantian metode, dengan korelasi Spearman 0,957 sampai 0,967.

Keunggulan itu belum diikuti sisi sasaran sosial. Rata-rata indeks kebutuhan penerima hanya sedikit di atas pembagian acak karena pengurus memberi bobot kebutuhan sosial yang rendah. Padahal pada kohort ini kebutuhan dan risiko hampir tidak berkorelasi, sehingga pemohon berkebutuhan tinggi sebenarnya dapat didahulukan tanpa tambahan risiko berarti. Sistem memperlihatkan konsekuensi bobot secara terbuka, sehingga pengurus dapat menilai ulang preferensinya berdasarkan bukti.

Saran untuk pengembangan berikutnya adalah sebagai berikut.

1. Mengulang wawancara AHP dengan pendampingan hingga CR setiap responden di bawah 0,10, serta membahas bobot C1 bersama pengurus dengan memperlihatkan hasil Tabel 6.
2. Melatih ulang model dengan data angsuran koperasi mitra agar PD sahih untuk konteks Indonesia.
3. Melengkapi empat indikator BPS yang belum tersedia melalui formulir pendataan.
4. Menguji aplikasi bersama petugas koperasi dengan System Usability Scale dan menerapkannya pada satu periode penyaluran nyata sebagai uji coba.

## REFERENSI

Badan Pusat Statistik Provinsi Jawa Tengah. (2020). *Statistik koperasi simpan pinjam Provinsi Jawa Tengah*. BPS Provinsi Jawa Tengah.

Badan Pusat Statistik Provinsi Jawa Tengah. (2026). *Profil kemiskinan di Provinsi Jawa Tengah Maret 2026* [Berita Resmi Statistik]. BPS Provinsi Jawa Tengah.

Bank Indonesia. (2011). *Peraturan Bank Indonesia Nomor 13/1/PBI/2011 tentang Penilaian Tingkat Kesehatan Bank Umum*. Bank Indonesia.

Breiman, L. (2001). Random forests. *Machine Learning, 45*(1), 5–32. https://doi.org/10.1023/A:1010933404324

Forman, E., & Peniwati, K. (1998). Aggregating individual judgments and priorities with the analytic hierarchy process. *European Journal of Operational Research, 108*(1), 165–169. https://doi.org/10.1016/S0377-2217(97)00244-0

Grömping, U. (2019). *South German credit data: Correcting a widely used data set* (Reports in Mathematics, Physics and Chemistry No. 4/2019). Beuth University of Applied Sciences Berlin.

Hofmann, H. (1994). *Statlog (German Credit Data)* [Data set]. UCI Machine Learning Repository. https://doi.org/10.24432/C5NC77

Hwang, C. L., & Yoon, K. (1981). *Multiple attribute decision making: Methods and applications*. Springer-Verlag.

Opricovic, S., & Tzeng, G. H. (2004). Compromise solution by MCDM methods: A comparative analysis of VIKOR and TOPSIS. *European Journal of Operational Research, 156*(2), 445–455. https://doi.org/10.1016/S0377-2217(03)00020-1

Pemerintah Provinsi Jawa Tengah. (2025). *Keputusan Gubernur Jawa Tengah Nomor 100.3.3.1/505 Tahun 2025 tentang Upah Minimum Kabupaten/Kota di Provinsi Jawa Tengah Tahun 2026*.

Saaty, T. L. (1980). *The analytic hierarchy process*. McGraw-Hill.

Sprague, R. H., & Carlson, E. D. (1982). *Building effective decision support systems*. Prentice-Hall.
