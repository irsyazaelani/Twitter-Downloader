# X / Twitter Downloader

Aplikasi web **X / Twitter Downloader** berbasis Python (Flask) dengan tampilan **Light Aura** dan **ZaeCore Engine v2.4**. Dirancang untuk mengunduh video multi-resolusi, GIF, serta foto resolusi asli dari postingan publik X (`x.com` dan `twitter.com`).

## Fitur Utama
- **Multi-Resolution Video (MP4):** Menampilkan beberapa pilihan resolusi/bitrate video yang tersedia dari postingan X / Twitter.
- **GIF & Galeri Multi-Foto:** Mendukung unduhan animasi GIF (dalam format MP4) serta postingan yang berisi hingga 4 foto sekaligus.
- **Cloud-Resilient Resolver:** Menggunakan API publik terstruktur sebagai jalur utama agar tetap stabil di server Vercel, dengan `yt-dlp` sebagai cadangan.
- **Saved Downloads Library:** Menyimpan daftar unduhan sementara di browser agar mudah diunduh ulang kapan saja.

## Struktur File
```text
Twitter-Downloader/
├── index.html                # Halaman utama (UI Light Aura & logo 3D)
├── server.py                 # Backend Flask resolver X/Twitter & proxy CORS
├── twitter-downloader.js     # Logika frontend untuk Video, GIF & Multi-Photo
├── theme-ui.js               # Panel info engine, log aktivitas & notifikasi
├── requirements.txt          # Dependensi Python
└── vercel.json               # Konfigurasi routing deployment Vercel
```

## Cara Menjalankan di Lokal (Laptop / PC)
1. **Pastikan Python 3.9+ sudah terpasang** di komputer kamu.
2. **Clone atau ekstrak project ini**, lalu masuk ke folder project:
   ```bash
   git clone [https://github.com/irsyazaelani/Twitter-Downloader.git](https://github.com/irsyazaelani/Twitter-Downloader.git)
   cd Twitter-Downloader
   ```
3. **Install library yang dibutuhkan:**
   ```bash
   pip install -r requirements.txt
   ```
4. **Jalankan server lokal:**
   ```bash
   python server.py
   ```
5. **Buka di browser:** Kunjungi `http://127.0.0.1:5000`.

## Cara Deploy ke Vercel
1. **Upload seluruh file** ke folder paling luar (*root*) repository GitHub kamu.
2. Buka [vercel.com](https://vercel.com) → **Add New...** → **Project**.
3. Pilih repository **Twitter-Downloader** lalu klik **Deploy**.
4. Tunggu hingga proses *deploy* selesai (**Ready**) dan buka URL aplikasi kamu.

## Cara Menggunakan
1. Pastikan tweet berasal dari akun **publik** (akun yang tidak digembok / *protected*).
2. Salin tautan postingan (`https://x.com/username/status/...` atau `https://twitter.com/username/status/...`).
3. Tempel link di kolom input bagian bawah dan tekan **Enter** atau klik tombol panah.
4. Pilih resolusi video, GIF, atau foto yang diinginkan, lalu klik **Download File**.
