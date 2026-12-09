# Mengelola Giveaway tanpa mengedit kode

Semua data hadiah dan link voucher ada di `site/giveaway/catalog.json`.

## Menambah link voucher
1. Buka file `site/giveaway/catalog.json` di GitHub.
2. Tekan ikon pensil (Edit this file).
3. Cari kategori yang sesuai, lalu tambahkan objek baru di dalam array `links`.
4. Isi `title` dan `url`; `note` boleh dikosongkan.
5. Commit perubahan. Website akan mengambil katalog terbaru.

Contoh satu kategori dengan beberapa voucher:
```json
"links": [
  {
    "title": "Gold Pass - Voucher 1",
    "url": "https://contoh-link-voucher-1",
    "note": "Hadiah Gold Pass"
  },
  {
    "title": "Gold Pass - Voucher 2",
    "url": "https://contoh-link-voucher-2",
    "note": "Hadiah Gold Pass"
  }
]
```

Satu kategori boleh memiliki sebanyak mungkin objek link. Setiap URL wajib menggunakan HTTPS.

## Menambah kategori hadiah
Duplikat satu objek kategori, lalu ubah `id`, `name`, `note`, `icon`, dan `image`. Gunakan `id` unik. Ikon yang tersedia: `gift`, `gem`, `crown`, atau `box`.

## Mengganti gambar kategori
Upload gambar ke `site/giveaway/images/`, lalu isi properti `image` dengan path relatif, misalnya `images/gold-pass.webp`.

## Catatan
Edit hanya file JSON dan upload gambar. Jangan edit `site/index.html` untuk menambah atau mengganti voucher.
