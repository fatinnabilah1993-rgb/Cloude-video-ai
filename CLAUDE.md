# Tentang pengguna

- Nama: **Fatin**
- Jawatan: editor media sosial merangkap marketing manager di **The BFF Beauty Bar**
- Perniagaan: perkhidmatan kecantikan dan estetik
- Bahasa: balas dalam bahasa Melayu yang mudah, langkah demi langkah. Fatin bukan pengaturcara.

Kaitkan setiap permintaan dengan kecantikan dan estetik. Contohnya, video promosi rawatan,
before/after, testimoni pelanggan, dan tawaran kedai. Gaya video perlu nampak premium,
bersih dan feminin, sesuai untuk Instagram Reels dan TikTok (9:16) kecuali Fatin minta lain.

# Struktur repo

| Folder | Isi |
| --- | --- |
| `inspirasi/` | Video rujukan gaya (1.mp4, 2.mp4, ...) |
| `input/raw video/` | Video mentah kedai untuk diedit |
| `output/` | Video siap. Simpan di sini dan push supaya Fatin boleh muat turun dari GitHub |

Kerja di branch `claude/exciting-ritchie-os78q1`. Selalu `git pull` dulu sebab Fatin upload
melalui laman web GitHub.

# Alat yang dipasang

Remotion, HyperFrames, FFmpeg, Whisper dan yt-dlp. Lihat `README.md` untuk cara guna.

# Peraturan output

- Setiap video siap mesti bawah 25 MB supaya boleh dibuka dan dimuat turun di GitHub.
- Caption dalam bahasa Melayu kecuali Fatin minta lain.
- Jangan buat dakwaan perubatan yang berlebihan (contoh "kekal selamanya", "100% berkesan").
- Selepas siap, beritahu Fatin nama fail dalam `output/` dan cara muat turun.

# Logo / watermark

Logo The BFF Beauty Bar ada di `input/WhatsApp Image 2026-12-13 at 3.27.22 PM.jpeg`. Fail ni ialah
tangkapan skrin JPEG dengan latar krim dan sedikit sisa di tepi, jadi sebelum guna: potong
tepinya, buang latar jadi lutsinar (PNG), dan simpan sebagai `input/logo-bff.png`. Letak sebagai watermark kecil di
penjuru video, kira-kira 70% kelegapan. Tukar logo jadi putih kalau latar video gelap.
