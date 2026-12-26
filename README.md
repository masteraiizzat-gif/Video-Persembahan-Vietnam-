# PAK SU DEN — FROM MALAYSIA TO THE WORLD
Video persembahan 58 saat untuk **2026 K-STAR MASTER SHOW, VIETNAM**.

## Hasil siap (`deliverables/`)
| Fail | Kegunaan |
|---|---|
| `PAK_SU_DEN_KSTAR_VIETNAM_2026_EPIC.mp4` | Versi utama 9:16, 1080×1920, 58 s (TikTok, Reels, Shorts) |
| `PAK_SU_DEN_KSTAR_VIETNAM_2026_EPIC_16x9.mp4` | Versi skrin pentas 16:9, 1920×1080, 58 s |
| `PAK_SU_DEN_KSTAR_VIETNAM_2026_PREVIEW.mp4` | Pratonton ringan versi penuh |
| `PAK_SU_DEN_KSTAR_VIETNAM_2026_THUMBNAIL_9x16.png`, `..._16x9.png` | Thumbnail |

## Projek boleh edit (`project/`)
Teks, masa, transisi dan muzik semuanya kekal boleh edit. `project/vertical` dan `project/horizontal` ialah projek HyperFrames (HTML + GSAP). Perlu Node.js 22.19+ dan FFmpeg.

```bash
cd project/vertical
npx hyperframes@0.10.73 preview
```
```bash
npx hyperframes@0.10.73 render --quality high
```

- `index.html`: garis masa utama, semua babak video, muzik dan teks (panel *Variables*).
- `compositions/*.html`: satu fail bagi setiap babak grafik (`hook`, `nations`, `reveal`, `stage`, `art`, `climax`, `pride`, `legacy`) serta `atmos` (habuk emas, kilauan cahaya).
- `assets/video/*.mp4`: satu fail bagi setiap shot. Ganti fail dengan nama sama untuk menukar shot. Klip di sini dimampatkan sedikit untuk repo; `pipeline/shots.py` menjana versi penuh.
- `assets/audio/master.wav`: runut bunyi siap adun. Stem berasingan ada dalam `audio/`.

## Bina semula daripada rakaman asal (`pipeline/`)
| Skrip | Fungsi |
|---|---|
| `shots.json` | Pilihan shot: fail sumber, masa, kelajuan, bingkai 9:16 dan 16:9 |
| `mattes.py`, `shots.py` | Pemisahan latar, penstabilan, pembesaran, gred warna |
| `flags.py` | Bendera kain (nisbah rasmi) dan peta laluan emas |
| `music.py` | Muzik asal dan kesan bunyi |
| `posters.py`, `thumbnail.py` | Potret poster dan thumbnail |
| `build_project.py` | Menjana kedua-dua projek HyperFrames |

Jika rakaman asal beresolusi lebih tinggi diperoleh, letakkan dengan nama fail yang sama (`raw0.mp4` … `raw5.mp4`), skalakan koordinat dalam `shots.json`, dan jalankan semula skrip.

## Struktur masa
0–3 Hook · 3–8 Tiga negara · 8–14 Pengenalan Grand Master · 14–21 Pentas · 21–37 Seni urutan · 37–48 Klimaks (senyap 44.7, gong 44.98) · 48–54 Kebanggaan · 54–58 Penutup

## Kredit alat
Fon Cinzel dan Montserrat (SIL OFL). Bunyi instrumen: FluidR3 GM dan MuseScore General (MIT). Muzik digubah khas untuk video ini.
