# golden/system/: tam sistem golden modelleri

> **Durum:** ✅ Güncel. Adım 5 (dizili sistem) modelleri güncel tasarımın referansı; Adım 4 modelleri eski mimarinin
> referansı olarak duruyor ve testleri geçiyor.
> **Ne:** Bir training adımının (FP + CLU + BP + WG + weight update) bütün sistem için bit-exact modeli, RTL'in komut listesi ve
> tampon içeriği; ayrıca çevrim/GOPS modelleri.
> **İlgili kararlar:** D64–D67 (Adım 4), D76–D93 (Adım 5), D108 (GOPS).

| Dosya | Görevi | Çıktı |
|---|---|---|
| `dizi_golden.py` | Adım 5: 16×16 PE dizisiyle bir training adımı (tensör düzeyi) | `vectors/array/` (grup vektörleri) |
| `dizi_sistem_golden.py` | Adım 5: dizili sistemin komutları ve tampon düzeni, ag1–ag6 | `vectors/array/` |
| `sistem_golden.py` | Adım 4: tek PE'li sistemin bir training adımı | `vectors/step4/` |
| `veriyolu_vektor_uret.py` | Adım 4 `tb_veriyolu` bellek dosyaları | `vectors/step4/` |
| `sru_buyuk_uret.py` | Adım 4 64 gruplu SRU testi (D63) | `vectors/step4/sru_buyuk.txt` |
| `performans_modeli.py` | Dizili sistemin çevrim modeli ve GOPS tahmini | ekrana |
| `gops_modeli.py` | Table II'nin GOPS'u için RTL'in çevrim modeli (D108) | ekrana |

`pe_golden`, `sru_golden`, `fe_golden` ve `clu_yuvarlama` modülleri kendi klasörlerinden alınır (`golden/_yol.py`).

**Çalıştırma:** `cd golden/system && PYTHONUTF8=1 python dizi_sistem_golden.py` (Türkçe Windows'ta `PYTHONUTF8=1` gerekli).
29.11'de bu klasördeki üreticilerin hepsi yeniden çalıştırıldı; `vectors/` altındaki dosyaların hepsi birebir aynı çıktı.
