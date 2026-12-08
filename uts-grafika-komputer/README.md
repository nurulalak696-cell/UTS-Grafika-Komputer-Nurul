# Animasi 2D "Pemandangan Pantai: Siang ke Malam"

## Deskripsi dan Tujuan Animasi
Animasi 2D berupa pemandangan pantai yang berubah dari pagi, siang, sore,
sampai malam. Matahari dan bulan bergerak mengikuti orbit, langit berganti
warna, bintang berkedip di malam hari, dan sorot lampu mercusuar berputar
di pulau kecil. Sebuah perahu berlayar di laut lengkap dengan pantulannya,
sementara awan dan burung melintas.

Tujuannya menerapkan konsep dasar grafika komputer (algoritma garis,
lingkaran, poligon, dan transformasi geometri) dalam aplikasi grafika 2D
sederhana menggunakan Python.

## Konsep Grafika Komputer yang Digunakan
1. Sistem koordinat dan representasi objek 2D (titik, garis, piksel)
2. Algoritma garis DDA dan Bresenham
3. Algoritma lingkaran Midpoint dan poligon
4. Transformasi geometri 2D (matriks homogen 3x3)
5. Animasi 2D (FPS, timeline, pergerakan objek)
6. Pemodelan dan komposisi objek dari geometric primitives
7. Layering, scene composition, dan Z-order (14 layer)

## Transformasi dan Teknik Animasi
| Transformasi | Penerapan |
|---|---|
| Translasi (utama) | Perahu, awan, burung bergerak melintasi layar; matahari dan bulan bergerak mengikuti orbit |
| Rotasi | Sinar matahari berputar; sorot lampu mercusuar berputar; pelepah kelapa bergoyang; perahu oleng |
| Scaling | Sinar matahari berdenyut; sayap burung mengepak; ukuran awan berbeda; perahu berbalik arah |
| Refleksi | Pantulan perahu di permukaan air; perahu tercermin saat berbalik arah |

Teknik animasi:
- Game loop dengan target FPS 60 yang dapat diubah saat program berjalan.
- Pergerakan berbasis delta time, sehingga kecepatan tetap sama walau FPS berubah.
- Timeline waktu dan siklus siang-malam (satu putaran sekitar 50 detik)
  dengan interpolasi warna langit dan tingkat terang.
- Layering dengan Z-order (langit, bintang, matahari, bulan, awan, gunung,
  laut, pulau, mercusuar, pantulan, perahu, gelombang, sorot cahaya, burung).

## Library
- Python 3.9 atau lebih baru (diuji pada Python 3.13)
- Pygame (`pip install pygame`)
- Catatan: untuk Python 3.14 ke atas, gunakan `pip install pygame-ce`

## Struktur Proyek
- `main.py` : source code program
- `requirements.txt` : daftar library
- `assets/` : folder aset (kosong; seluruh objek dibuat dari geometric primitives)

## Cara Menjalankan
```bash
git clone https://github.com/USERNAME/NAMA-REPO.git
cd NAMA-REPO
pip install -r requirements.txt
python main.py
```

Kontrol:
| Tombol | Fungsi |
|---|---|
| `1` `2` `3` `4` | Pagi / Siang / Sore / Malam |
| `A` | Hidupkan atau matikan siklus siang-malam otomatis |
| `KIRI` / `KANAN` | Ubah arah perahu (tahan untuk mempercepat) |
| `SPASI` | Pause / lanjut |
| `UP` / `DOWN` | Ubah target FPS |
| `ESC` | Keluar |

## Pembuat
Nama: Nurul Hidayati
NIM : 2455201063