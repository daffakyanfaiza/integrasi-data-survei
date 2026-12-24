# Format berkas aturan

Satu berkas JSON untuk satu bidang survei. Semua pola adalah regex Python dan tidak membedakan huruf besar kecil.

| Isian | Kegunaan |
|---|---|
| `nama`, `deskripsi` | Ditampilkan di halaman Setelan |
| `ambang_cocok`, `ambang_review` | Batas skor untuk cocok otomatis (0,8) dan perlu ditinjau (0,5) |
| `topik` | `{kelompok: {TAG: pola}}`. Dua kalimat yang menyebut TAG berbeda dalam kelompok yang sama tidak akan dicocokkan |
| `sinonim` | `[[pola, pengganti]]`. Diseragamkan sebelum skor dihitung |
| `evaluasi_entitas` | `[{jenis, pola}]`. Pola wajib punya grup `(?P<entitas>...)`, dan boleh punya `(?P<sifat>...)`. Diperiksa dari atas, yang pertama cocok dipakai |
| `kata_kunci_pii` | Kata di label yang menandakan data pribadi |
| `awalan_turunan`, `awalan_paradata` | Awalan kode kolom yang bukan pertanyaan |
| `kelompok_ikut_nama` | Kelompok topik yang tag-nya ditambahkan ke nama variabel usulan |
| `kelompok_penentu_section` | Kelompok topik yang menandai satu bagian kuesioner. Kolom di bagian itu yang tidak menyebut topiknya wajib ditinjau |

Di dalam pola entitas, `(?-i:[A-Z])` memaksa huruf kapital. Itu yang membedakan nama ("Klinik Sehati") dari kata biasa ("biaya angkutan").

## Contoh kecil: survei merek

```json
{
  "nama": "Survei merek",
  "ambang_cocok": 0.8,
  "ambang_review": 0.5,
  "topik": {"aspek": {"HARGA": "\\b(harga|murah|mahal)\\b", "RASA": "\\brasa\\b"}},
  "sinonim": [["\\b(ibu/bapak|saudara|anda)\\b", "anda"]],
  "evaluasi_entitas": [
    {"jenis": "PERNAH_BELI", "pola": "\\bpernah membeli (?P<entitas>(?-i:[A-Z])[^?,]{1,58}?)\\s*\\??$"}
  ],
  "kata_kunci_pii": ["nama responden", "nomor hp"]
}
```
