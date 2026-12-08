import math
import random
import sys
import pygame

# ============================================================
# 1. KONFIGURASI
# ============================================================
WIDTH, HEIGHT = 800, 500      
FPS = 60                      
WATER_Y = 300            
REF_Y = WATER_Y + 35          # sumbu cermin untuk pantulan perahu
DAY_LENGTH = 50.0             

# Orbit matahari & bulan (elips mengelilingi titik tengah horizon)
ORBIT_CX, ORBIT_CY = WIDTH / 2, WATER_Y + 30
ORBIT_RX, ORBIT_RY = 360, 260


# ============================================================
# 2. FUNGSI BANTU (angka & warna)
# ============================================================
def clamp(v, lo=0.0, hi=1.0):
    """Batasi nilai v agar berada di antara lo dan hi."""
    return max(lo, min(hi, v))


def lerp(a, b, t):
    """Interpolasi linear: t=0 -> a, t=1 -> b."""
    return a + (b - a) * t


def lerp_color(c1, c2, t):
    """Campur dua warna RGB sebesar t (0..1)."""
    return tuple(int(lerp(c1[i], c2[i], t)) for i in range(3))


def shade(color, f):
    """Gelapkan warna dengan faktor f (1 = asli, 0.35 = gelap malam).
    Nilai alpha (bila ada) tidak diubah."""
    rgb = tuple(int(c * f) for c in color[:3])
    return rgb + tuple(color[3:])


# Warna langit sepanjang hari: (waktu 0..1, warna atas, warna bawah, terang)
#   0.00 fajar | 0.12 pagi | 0.25 siang | 0.36 sore | 0.44 senja
#   0.52 petang | 0.62-0.90 malam | 1.00 kembali ke fajar
DAY_KEYS = [
    (0.00, (60, 80, 160),  (255, 165, 115), 0.60),
    (0.12, (80, 135, 225), (255, 205, 160), 0.90),
    (0.25, (80, 150, 230), (230, 230, 240), 1.00),
    (0.36, (85, 130, 215), (255, 205, 145), 0.95),
    (0.44, (95, 80, 160),  (255, 125, 65),  0.70),
    (0.52, (30, 35, 90),   (115, 70, 110),  0.45),
    (0.62, (8, 12, 40),    (25, 35, 85),    0.35),
    (0.90, (8, 12, 40),    (25, 35, 85),    0.35),
    (1.00, (60, 80, 160),  (255, 165, 115), 0.60),
]


def sample_day(tod):
    """Hitung warna langit & tingkat terang pada waktu tod (0..1)."""
    for i in range(len(DAY_KEYS) - 1):
        t0, top0, bot0, b0 = DAY_KEYS[i]
        t1, top1, bot1, b1 = DAY_KEYS[i + 1]
        if t0 <= tod <= t1:
            u = (tod - t0) / (t1 - t0)
            return (lerp_color(top0, top1, u), lerp_color(bot0, bot1, u),
                    lerp(b0, b1, u))
    return DAY_KEYS[0][1], DAY_KEYS[0][2], DAY_KEYS[0][3]


# ============================================================
# 3. TRANSFORMASI GEOMETRI 2D (matriks homogen 3x3)
# ============================================================
def mat_mul(a, b):
    """Perkalian dua matriks 3x3 (untuk menggabungkan transformasi)."""
    return [[sum(a[i][k] * b[k][j] for k in range(3)) for j in range(3)]
            for i in range(3)]


def translation(tx, ty):
    """Matriks translasi: menggeser objek sejauh (tx, ty)."""
    return [[1, 0, tx], [0, 1, ty], [0, 0, 1]]


def rotation(deg):
    """Matriks rotasi terhadap titik (0,0) sebesar deg derajat."""
    a = math.radians(deg)
    c, s = math.cos(a), math.sin(a)
    return [[c, -s, 0], [s, c, 0], [0, 0, 1]]


def scaling(sx, sy):
    """Matriks scaling: memperbesar/memperkecil objek.
    Bila sx = -1 atau sy = -1, hasilnya adalah refleksi (pencerminan)."""
    return [[sx, 0, 0], [0, sy, 0], [0, 0, 1]]


def reflection_horizontal(y0):
    """Refleksi (pencerminan) terhadap garis horizontal y = y0.
    Dibuat dari: translasi ke origin -> scale(1,-1) -> translasi balik."""
    m = translation(0, -y0)
    m = mat_mul(scaling(1, -1), m)
    return mat_mul(translation(0, y0), m)


def apply(m, points):
    """Terapkan matriks m ke daftar titik [(x, y), ...]."""
    return [(m[0][0] * x + m[0][1] * y + m[0][2],
             m[1][0] * x + m[1][1] * y + m[1][2]) for x, y in points]


# ============================================================
# 4. ALGORITMA RASTER (menggambar per piksel)
# ============================================================
def put_pixel(surf, x, y, color, thick=1):
    """Menyalakan satu piksel (atau blok kecil bila thick > 1)."""
    x, y = int(round(x)), int(round(y))
    w, h = surf.get_size()
    for dx in range(thick):
        for dy in range(thick):
            px, py = x + dx, y + dy
            if 0 <= px < w and 0 <= py < h:
                surf.set_at((px, py), color)


def line_dda(surf, p1, p2, color, thick=1):
    """Algoritma garis DDA (Digital Differential Analyzer).
    Menghitung kenaikan x dan y per langkah memakai bilangan desimal."""
    x1, y1 = p1
    x2, y2 = p2
    dx, dy = x2 - x1, y2 - y1
    steps = int(max(abs(dx), abs(dy)))
    if steps == 0:
        put_pixel(surf, x1, y1, color, thick)
        return
    x_inc, y_inc = dx / steps, dy / steps
    x, y = x1, y1
    for _ in range(steps + 1):
        put_pixel(surf, x, y, color, thick)
        x += x_inc
        y += y_inc


def line_bresenham(surf, p1, p2, color, thick=1):
    """Algoritma garis Bresenham: hanya memakai operasi bilangan bulat."""
    x1, y1 = int(round(p1[0])), int(round(p1[1]))
    x2, y2 = int(round(p2[0])), int(round(p2[1]))
    dx, dy = abs(x2 - x1), abs(y2 - y1)
    sx = 1 if x1 < x2 else -1
    sy = 1 if y1 < y2 else -1
    err = dx - dy
    while True:
        put_pixel(surf, x1, y1, color, thick)
        if x1 == x2 and y1 == y2:
            break
        e2 = 2 * err
        if e2 > -dy:
            err -= dy
            x1 += sx
        if e2 < dx:
            err += dx
            y1 += sy


def circle_midpoint(surf, cx, cy, r, color, filled=True):
    """Algoritma Midpoint Circle. Cukup hitung 1 oktan (1/8 lingkaran),
    sisanya didapat dari simetri 8 arah."""
    cx, cy, r = int(round(cx)), int(round(cy)), int(round(r))
    x, y = 0, r
    p = 1 - r                      # parameter keputusan awal
    while x <= y:
        if filled:                 # isi dengan garis horizontal
            for yy, half in ((cy + y, x), (cy - y, x), (cy + x, y), (cy - x, y)):
                pygame.draw.line(surf, color, (cx - half, yy), (cx + half, yy))
        else:                      # hanya garis tepi (8 titik simetri)
            for px, py in ((x, y), (y, x), (-x, y), (-y, x),
                           (x, -y), (y, -x), (-x, -y), (-y, -x)):
                put_pixel(surf, cx + px, cy + py, color)
        x += 1
        if p < 0:                  # titik tengah di dalam lingkaran
            p += 2 * x + 1
        else:                      # titik tengah di luar lingkaran
            y -= 1
            p += 2 * (x - y) + 1


def draw_polygon(surf, pts, fill_color, outline_color=None, thick=1):
    """Poligon: isi warna + garis tepi digambar dengan Bresenham."""
    ipts = [(int(round(x)), int(round(y))) for x, y in pts]
    pygame.draw.polygon(surf, fill_color, ipts)
    if outline_color:
        for i in range(len(pts)):
            line_bresenham(surf, pts[i], pts[(i + 1) % len(pts)],
                           outline_color, thick)


# ============================================================
# 5. DEFINISI OBJEK (koordinat)
# ============================================================
# Perahu digambar di sekitar titik (0,0) lalu dipindah dengan matriks
BOAT_HULL = [(-70, -10), (70, -10), (45, 20), (-45, 20)]
BOAT_SAIL = [(0, -95), (0, -20), (55, -20)]
BOAT_FLAG = [(0, -100), (0, -85), (-22, -92)]
BOAT_MAST = [(0, -10), (0, -100)]

MOUNTAINS = [
    [(0, 300), (120, 170), (260, 300)],
    [(180, 300), (340, 150), (520, 300)],
    [(420, 300), (560, 205), (720, 300)],
    [(600, 300), (730, 185), (800, 250), (800, 300)],
]

# Awan = gabungan 4 lingkaran (dx, dy, radius) relatif terhadap pusat awan
CLOUD_PARTS = [(-28, 0, 20), (0, -12, 26), (28, 0, 20), (0, 6, 22)]

# Pulau kecil (pasir + rumput) di sebelah kiri
ISLAND_SAND = [(55, WATER_Y + 8), (85, WATER_Y - 12), (130, WATER_Y - 24),
               (190, WATER_Y - 24), (240, WATER_Y - 10), (275, WATER_Y + 8)]
ISLAND_GRASS = [(85, WATER_Y - 12), (130, WATER_Y - 24), (190, WATER_Y - 24),
                (240, WATER_Y - 10), (200, WATER_Y - 14), (160, WATER_Y - 10),
                (120, WATER_Y - 13)]

# Mercusuar di atas pulau
TOWER_CX = 155                       # titik tengah menara (x)
TOWER_BASE = WATER_Y - 22            # alas menara (y)
TOWER_H = 62                         # tinggi menara
LAMP = (TOWER_CX, TOWER_BASE - TOWER_H - 6)   # posisi lampu (pusat sorot cahaya)


# ============================================================
# 6. STATE ANIMASI (posisi objek yang berubah tiap frame)
# ============================================================
class World:
    def __init__(self):
        self.t = 0.0                           # timeline (detik)
        self.tod = 0.2                         # waktu hari: 0 fajar, .25 siang, .5 senja, .75 malam
        self.auto_time = True                  # siklus siang-malam otomatis
        self.boat_x = -100.0                   # posisi perahu (translasi utama)
        self.boat_speed = 60.0                 # px / detik
        self.dir = 1                           # arah perahu: 1 = kanan, -1 = kiri
        self.face = 1.0                        # skala sumbu x perahu (1 -> -1 saat berbalik)
        self.boost = False                     # True bila tombol panah ditahan
        self.clouds = [                        # x, y, kecepatan, skala
            {"x": 100, "y": 70, "v": 18, "s": 1.2},
            {"x": 380, "y": 120, "v": 12, "s": 0.9},
            {"x": 600, "y": 55, "v": 24, "s": 0.7},
        ]
        self.birds = [
            {"x": 50, "y": 140, "v": 70, "ph": 0.0},
            {"x": -40, "y": 190, "v": 85, "ph": 1.5},
            {"x": -120, "y": 110, "v": 60, "ph": 3.0},
        ]
        rng = random.Random(7)                 # bintang tetap di tempat yang sama
        self.stars = [(rng.randint(0, WIDTH), rng.randint(0, WATER_Y - 70),
                       rng.uniform(0, 6.28), rng.choice((1, 1, 2)))
                      for _ in range(50)]
        self.paused = False
        self.compute_light()

    def compute_light(self):
        """Hitung warna langit dan tingkat terang dari waktu hari (tod)."""
        self.sky_top, self.sky_bot, self.bright = sample_day(self.tod)
        self.night = clamp(1 - (self.bright - 0.35) / 0.65)   # 0 siang .. 1 malam
        self.elev = math.sin(2 * math.pi * self.tod)          # tinggi matahari

    def set_time(self, tod):
        """Loncat ke waktu tertentu (tombol 1-4) dan hentikan siklus otomatis."""
        self.tod = tod
        self.auto_time = False
        self.compute_light()

    def time_label(self):
        t = self.tod
        if t < 0.17 or t >= 0.93:
            return "Pagi"
        if t < 0.34:
            return "Siang"
        if t < 0.50:
            return "Sore"
        return "Malam"

    def update(self, dt):
        if self.paused:
            return
        self.t += dt
        if self.auto_time:
            self.tod = (self.tod + dt / DAY_LENGTH) % 1.0
            self.compute_light()

        # perahu: translasi searah dir, dipercepat bila tombol panah ditahan
        speed = self.boat_speed * (2.5 if self.boost else 1.0)
        self.boat_x += self.dir * speed * dt
        if self.boat_x > WIDTH + 120:
            self.boat_x = -120
        elif self.boat_x < -120:
            self.boat_x = WIDTH + 120
        # berbalik arah secara halus: face bergerak dari 1 ke -1 (refleksi)
        self.face += (self.dir - self.face) * min(1.0, 6 * dt)

        for c in self.clouds:
            c["x"] += c["v"] * dt
            if c["x"] - 60 * c["s"] > WIDTH:
                c["x"] = -80
        for b in self.birds:
            b["x"] += b["v"] * dt
            if b["x"] > WIDTH + 30:
                b["x"] = -30


# ============================================================
# 7. FUNGSI MENGGAMBAR TIAP LAYER
# ============================================================
def draw_sky(screen, w):
    """Gradasi langit digambar per 2 piksel; warnanya berubah sesuai waktu."""
    for y in range(0, WATER_Y, 2):
        k = y / WATER_Y
        pygame.draw.rect(screen, lerp_color(w.sky_top, w.sky_bot, k),
                         (0, y, WIDTH, 2))


def draw_stars(screen, w):
    """Bintang berkedip, hanya terlihat saat malam."""
    inten = clamp((w.night - 0.5) / 0.5)
    if inten <= 0:
        return
    for x, y, ph, size in w.stars:
        twinkle = 0.6 + 0.4 * math.sin(w.t * 3 + ph)      # kedip
        i = inten * twinkle
        put_pixel(screen, x, y, (int(255 * i), int(255 * i), int(235 * i)), size)


def sun_pos(tod):
    """Posisi matahari: bergerak pada orbit elips (translasi sepanjang kurva)."""
    a = 2 * math.pi * tod
    return ORBIT_CX - ORBIT_RX * math.cos(a), ORBIT_CY - ORBIT_RY * math.sin(a)


def moon_pos(tod):
    """Bulan berada di sisi berlawanan dari matahari."""
    a = 2 * math.pi * tod
    return ORBIT_CX + ORBIT_RX * math.cos(a), ORBIT_CY + ORBIT_RY * math.sin(a)


def draw_sun(screen, w):
    """Matahari: lingkaran Midpoint + sinar DDA yang berputar (rotasi)
    dan berdenyut (scaling). Posisinya mengikuti waktu hari."""
    cx, cy = sun_pos(w.tod)
    if cy > WATER_Y + 60:                            # sudah di bawah laut
        return
    r = 38
    low = 1 - clamp(w.elev / 0.8)                    # makin rendah makin oranye
    body = lerp_color((255, 220, 60), (255, 120, 40), low)
    ray = lerp_color((255, 190, 30), (255, 90, 30), low)
    circle_midpoint(screen, cx, cy, r, body)
    pulse = 1 + 0.2 * math.sin(w.t * 3)              # faktor scaling
    for i in range(12):
        angle = i * 30 + w.t * 25                    # rotasi terus-menerus
        m = mat_mul(translation(cx, cy),
                    mat_mul(rotation(angle), scaling(pulse, pulse)))
        a, b = apply(m, [(r + 8, 0), (r + 32, 0)])
        line_dda(screen, a, b, ray, 2)


def draw_moon(screen, w):
    """Bulan: lingkaran Midpoint dengan 3 kawah kecil."""
    cx, cy = moon_pos(w.tod)
    if cy > WATER_Y + 40:
        return
    circle_midpoint(screen, cx, cy, 24, (235, 235, 215))
    for dx, dy, r in ((-8, -6, 5), (7, 5, 4), (4, -10, 3)):
        circle_midpoint(screen, cx + dx, cy + dy, r, (205, 205, 190))


def draw_clouds(screen, w):
    color = shade((255, 255, 255), w.bright)
    for c in w.clouds:
        m = mat_mul(translation(c["x"], c["y"]), scaling(c["s"], c["s"]))
        for dx, dy, r in CLOUD_PARTS:
            (px, py), = apply(m, [(dx, dy)])
            circle_midpoint(screen, px, py, r * c["s"], color)


def draw_mountains(screen, w):
    base = [(110, 130, 160), (90, 110, 145), (120, 140, 165), (95, 115, 150)]
    for poly, col in zip(MOUNTAINS, base):
        draw_polygon(screen, poly, shade(col, w.bright),
                     shade((60, 75, 100), w.bright))


def draw_sea(screen, w):
    pygame.draw.rect(screen, shade((20, 110, 190), w.bright),
                     (0, WATER_Y, WIDTH, HEIGHT - WATER_Y))
    line_bresenham(screen, (0, WATER_Y), (WIDTH, WATER_Y),
                   shade((10, 70, 140), w.bright), 2)


def draw_palm(screen, w, bx, by, h, lean, ph):
    """Pohon kelapa: batang (garis Bresenham) + 5 pelepah yang bergoyang.
    Goyangan = rotasi kecil dengan sudut berubah mengikuti sin(t)."""
    b = w.bright
    top = (bx + lean, by - h)
    line_bresenham(screen, (bx, by), top, shade((110, 75, 40), b), 3)
    for i, ang in enumerate((-170, -135, -90, -45, -10)):
        sway = 6 * math.sin(w.t * 1.5 + ph + i)
        m = mat_mul(translation(*top), rotation(ang + sway))
        p1, p2 = apply(m, [(0, 0), (22, 0)])
        line_bresenham(screen, p1, p2, shade((40, 140, 60), b), 2)


def draw_island(screen, w):
    b = w.bright
    draw_polygon(screen, ISLAND_SAND, shade((222, 196, 130), b),
                 shade((150, 120, 70), b))
    draw_polygon(screen, ISLAND_GRASS, shade((70, 150, 70), b))
    draw_palm(screen, w, 222, WATER_Y - 14, 40, 7, 0.0)
    draw_palm(screen, w, 108, WATER_Y - 10, 30, -5, 2.0)


def draw_lighthouse(screen, w):
    """Mercusuar: menara bergaris merah-putih (4 trapesium), ruang lampu,
    atap, dan pintu. Lampu menyala makin terang saat malam."""
    b = w.bright
    stripes = 4
    h = TOWER_H / stripes

    def half(y):                       # setengah lebar menara di ketinggian y
        return 11 - 4 * (TOWER_BASE - y) / TOWER_H

    for i in range(stripes):
        y0 = TOWER_BASE - i * h
        y1 = y0 - h
        col = (200, 40, 40) if i % 2 == 0 else (245, 245, 245)
        pts = [(TOWER_CX - half(y0), y0), (TOWER_CX + half(y0), y0),
               (TOWER_CX + half(y1), y1), (TOWER_CX - half(y1), y1)]
        draw_polygon(screen, pts, shade(col, b), shade((60, 40, 40), b))

    pygame.draw.rect(screen, shade((70, 40, 20), b),
                     (TOWER_CX - 3, TOWER_BASE - 10, 6, 10))          # pintu
    lamp_col = lerp_color((190, 190, 150), (255, 240, 150), w.night)
    top_y = TOWER_BASE - TOWER_H
    pygame.draw.rect(screen, shade((70, 70, 80), b),
                     (TOWER_CX - 10, top_y - 1, 20, 3))               # balkon
    pygame.draw.rect(screen, lamp_col, (TOWER_CX - 8, top_y - 13, 16, 12))  # ruang lampu
    draw_polygon(screen, [(TOWER_CX - 10, top_y - 13), (TOWER_CX + 10, top_y - 13),
                          (TOWER_CX, top_y - 25)],
                 shade((150, 40, 40), b), shade((60, 20, 20), b))      # atap
    circle_midpoint(screen, LAMP[0], LAMP[1], 4, (255, 250, 200))      # lampu


def boat_matrix(w):
    """Matriks perahu = Translasi(posisi + naik-turun) x Rotasi(oleng)
    x Scaling(face, 1). Saat face = -1 perahu tercermin (berbalik arah)."""
    bob = 4 * math.sin(w.t * 2)                      # naik-turun
    rock = 3 * math.sin(w.t * 1.3)                   # oleng (derajat)
    return mat_mul(translation(w.boat_x, WATER_Y + 15 + bob),
                   mat_mul(rotation(rock), scaling(w.face, 1)))


def draw_boat_shape(surf, m, hull, sail, flag, mast, outline=True):
    """Menggambar perahu memakai matriks m (dipakai juga untuk pantulan)."""
    draw_polygon(surf, apply(m, BOAT_HULL), hull, (40, 20, 10) if outline else None, 2)
    a, b = apply(m, BOAT_MAST)
    line_bresenham(surf, a, b, mast, 3)
    draw_polygon(surf, apply(m, BOAT_SAIL), sail, (200, 200, 200) if outline else None)
    draw_polygon(surf, apply(m, BOAT_FLAG), flag)


def draw_reflection(screen, w, refl_surf):
    """Pantulan perahu di air = REFLEKSI terhadap garis y = REF_Y."""
    b = w.bright
    refl_surf.fill((0, 0, 0, 0))
    m = mat_mul(reflection_horizontal(REF_Y), boat_matrix(w))
    draw_boat_shape(refl_surf, m, shade((90, 50, 30, 110), b),
                    shade((255, 255, 255, 90), b), shade((220, 40, 40, 90), b),
                    shade((60, 40, 20, 110), b), outline=False)
    screen.blit(refl_surf, (0, 0))


def draw_boat(screen, w):
    b = w.bright
    draw_boat_shape(screen, boat_matrix(w), shade((140, 80, 40), b),
                    shade((250, 250, 250), b), shade((220, 40, 40), b),
                    shade((80, 50, 20), b))


def draw_waves(screen, w):
    """Gelombang depan: kurva sinus yang disambung segmen garis DDA."""
    color = shade((180, 220, 250), w.bright)
    for row, base in enumerate((WATER_Y + 28, WATER_Y + 70, WATER_Y + 115, WATER_Y + 165)):
        prev = None
        for x in range(0, WIDTH + 1, 16):
            y = base + 5 * math.sin(x * 0.03 + w.t * 2 + row)
            if prev:
                line_dda(screen, prev, (x, y), color, 2)
            prev = (x, y)


def draw_beams(screen, w, beam_surf):
    """Sorot cahaya mercusuar: 2 berkas berlawanan arah yang berputar.
    Tiap berkas = segitiga yang diputar dengan matriks rotasi di sekitar lampu.
    Tampil hanya saat sore-malam (makin gelap makin terang)."""
    inten = clamp((w.night - 0.3) / 0.7)
    if inten <= 0:
        return
    beam_surf.fill((0, 0, 0, 0))
    lx, ly = LAMP
    angle = w.t * 45                                  # 45 derajat per detik
    for k in range(2):
        m = mat_mul(translation(lx, ly), rotation(angle + k * 180))
        for half_w, alpha in ((26, 40), (17, 70), (9, 110)):   # lapisan lebar -> sempit
            pts = apply(m, [(0, 0), (340, -half_w), (340, half_w)])
            pygame.draw.polygon(beam_surf, (255, 245, 170, int(alpha * inten)),
                                [(int(x), int(y)) for x, y in pts])
    circle_midpoint(beam_surf, lx, ly, 16, (255, 240, 150, int(50 * inten)))
    circle_midpoint(beam_surf, lx, ly, 9, (255, 245, 170, int(120 * inten)))
    screen.blit(beam_surf, (0, 0))


def draw_birds(screen, w):
    for b in w.birds:
        flap = math.sin(w.t * 8 + b["ph"])           # -1..1 (scaling sumbu y)
        y = b["y"] + 15 * math.sin(w.t + b["ph"])
        m = mat_mul(translation(b["x"], y), scaling(1, flap))
        p1, p2, p3 = apply(m, [(-14, -8), (0, 0), (14, -8)])
        line_bresenham(screen, p1, p2, (40, 40, 40), 2)
        line_bresenham(screen, p2, p3, (40, 40, 40), 2)


def draw_text(screen, font, text, pos):
    """Teks putih dengan bayangan tipis agar terbaca di latar apa pun."""
    screen.blit(font.render(text, True, (0, 0, 0)), (pos[0] + 1, pos[1] + 1))
    screen.blit(font.render(text, True, (255, 255, 255)), pos)


def draw_hud(screen, w, font, clock, fps_target):
    mode = "otomatis" if w.auto_time else "manual"
    line1 = (f"FPS target: {fps_target}  |  FPS aktual: {clock.get_fps():.0f}  |  "
             f"Waktu: {w.time_label()} ({mode})")
    line2 = ("[SPASI] pause  [UP/DOWN] FPS  [KIRI/KANAN] arah perahu  "
             "[1-4] waktu  [A] otomatis  [ESC] keluar")
    draw_text(screen, font, line1, (10, HEIGHT - 44))
    draw_text(screen, font, line2, (10, HEIGHT - 24))


# ============================================================
# 8. PROGRAM UTAMA (game loop)
# ============================================================
def main():
    global FPS
    pygame.init()
    screen = pygame.display.set_mode((WIDTH, HEIGHT))
    pygame.display.set_caption("UTS Grafika Komputer - Pemandangan Pantai")
    clock = pygame.time.Clock()
    font = pygame.font.SysFont(None, 22)

    world = World()
    refl_surf = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
    beam_surf = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)

    # LAYERING / Z-ORDER: angka kecil digambar lebih dulu (di belakang)
    layers = [
        (0, draw_sky),                          
        (1, draw_stars),                         
        (2, draw_sun),                           
        (3, draw_moon),                          
        (4, draw_clouds),                        
        (5, draw_mountains),                     
        (6, draw_sea),                           
        (7, draw_island),                        
        (8, draw_lighthouse),                    
        (9, lambda s, w: draw_reflection(s, w, refl_surf)),   
        (10, draw_boat),                         
        (11, draw_waves),                        
        (12, lambda s, w: draw_beams(s, w, beam_surf)),       
        (13, draw_birds),                        
    ]
    layers.sort(key=lambda item: item[0])

    time_keys = {pygame.K_1: 0.12,   # pagi
                 pygame.K_2: 0.25,   # siang
                 pygame.K_3: 0.40,   # sore
                 pygame.K_4: 0.75}   # malam

    running = True
    while running:
        dt = clock.tick(FPS) / 1000.0            # batasi FPS, hasil = detik per frame
        for e in pygame.event.get():
            if e.type == pygame.QUIT:
                running = False
            elif e.type == pygame.KEYDOWN:
                if e.key == pygame.K_ESCAPE:
                    running = False
                elif e.key == pygame.K_SPACE:
                    world.paused = not world.paused
                elif e.key == pygame.K_UP:
                    FPS = min(120, FPS + 10)
                elif e.key == pygame.K_DOWN:
                    FPS = max(10, FPS - 10)
                elif e.key == pygame.K_LEFT:
                    world.dir = -1               # perahu berbalik ke kiri
                elif e.key == pygame.K_RIGHT:
                    world.dir = 1                # perahu berbalik ke kanan
                elif e.key == pygame.K_a:
                    world.auto_time = not world.auto_time
                elif e.key in time_keys:
                    world.set_time(time_keys[e.key])

        keys = pygame.key.get_pressed()          # tombol yang sedang ditahan
        world.boost = ((keys[pygame.K_RIGHT] and world.dir == 1) or
                       (keys[pygame.K_LEFT] and world.dir == -1))

        world.update(dt)
        for _, draw in layers:
            draw(screen, world)
        draw_hud(screen, world, font, clock, FPS)
        pygame.display.flip()                    # tampilkan frame ke layar

    pygame.quit()
    sys.exit()


if __name__ == "__main__":
    main()