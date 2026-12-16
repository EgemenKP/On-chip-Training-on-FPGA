# golden/system_array/: 16×16 dizili sistemin golden ve performans modelleri

> **Durum:** ✅ Güncel. Güncel tasarımın (Adım 5) referansı; `rtl/system_array/` testlerinin altısı bu vektörlerle geçiyor
> (`tb_sistem_dizi` 65.142/65.142, 419.000 çevrim).
> **Ne:** 16×16 PE dizili sistemin bir training adımı (FP + CLU + BP + WG + weight update) için bit-exact modeli, FSM'in üretmesi
> gereken komut listesi, tampon içerikleri; ayrıca çevrim ve GOPS modelleri.
> **Shao'daki karşılığı:** III-D, Fig. 8 (s. 258); GOPS için Table II. **RTL:** [`rtl/system_array/`](../../rtl/system_array/).
> **İlgili kararlar:** D72–D93 (dizi ve sistem), D94–D107 (donanımlaştırma, VGG ölçeği), D108 (GOPS), D109 (Final Model aritmetiği: `dizi_golden.py` başında `FE.D109 = True`, `SRU.ALT_YARI = "niti"`).

## Golden modeller

| Dosya | Görevi | Çıktı |
|---|---|---|
| `dizi_golden.py` | Bir training adımı, işin 16×16 PE'ye dağılımı ve SRU gruplarının içeriğiyle (tensör düzeyi; D72, D73, D76). Konvolüsyon aritmetiği Adım 4'le aynı, ama LMS grup başına yuvarladığı için sayılar Adım 4'ünkiyle aynı değil | `vectors/dizi_grup.txt` |
| `dizi_sistem_golden.py` | FSM'in üretmesi gereken DİZİ komut listesi (D85) ve komut yorumlayıcı: veri tamponu (16 bank, kelime = 16 kanal + ℓ, bank = satır mod 16; D80, D81), bölge başına G, ağırlık tamponu (bank = o mod 16; D82), ön-getirmede GMS (D78, D84) | `vectors/` geri kalanı, ag1–ag6 |

`dizi_golden` ve `dizi_sistem_golden`, Adım 4 modelinden (`golden/system_step4/sistem_golden.py`) PE/SRU/FE çağrılarını ve faz
sabitlerini alır; blok modelleri `golden/blocks/` altından gelir (`golden/_yol.py`). Training'in GPU modeli
`training/hizli_model.py`, `dizi_golden`'ın bit-exact kopyasıdır (`training/kontrol_hizli.py` doğrular).

## Performans modelleri (golden değil)

| Dosya | Görevi | Çıktı |
|---|---|---|
| `performans_modeli.py` | Komut başına çevrim modeli (RTL simülasyonunda ölçülen sürelerden) ve GOPS tahmini; 4 test ağının ölçülen training adımı sürelerini (2448, 3608, 5614, 9450 çevrim) vermeli (Adım 5b dönemi) | ekrana |
| `gops_modeli.py` | Table II'nin GOPS'u için RTL'in çevrim modeli (D108): tepe = 2304 MAC × 2 × 200 MHz = 921,6 GOPS; etkin = adımın yararlı işlemi / adımın süresi. `vectors/`'tan yalnız `ag_yapilandirma.txt`'yi okur; analitik modeli `tb_sistem_dizi`'nin simülasyonda yazdığı komut izine (`komut_cevrim.txt`, ag1–ag6) karşı doğrular (`--iz` ile verilirse); VGG16-like için etkin GOPS'u hesaplar | ekrana |

## Vektörler (`vectors/`)

Kökteki dosyalar ag1'e aittir; `ag2/` … `ag6/` alt klasörleri aynı dosyaları diğer test ağları için içerir (ağların tanımı:
`dizi_sistem_golden.py` ve [`rtl/system_array/DESIGN.md`](../../rtl/system_array/DESIGN.md)).

| Dosya | Okuyan testbench'ler |
|---|---|
| `ag_yapilandirma.txt`, `bolgeler.txt` | `tb_on_getirme`, `tb_dizi_motoru`, `tb_fsm_dizi`, `tb_sistem_dizi` |
| `komutlar_dizi.txt` | `tb_on_getirme`, `tb_dizi_motoru`, `tb_fsm_dizi` |
| `veri_baslangic.txt`, `agirlik_baslangic.txt` | `tb_dizi_motoru`, `tb_sistem_dizi` (ağırlık: ayrıca `tb_on_getirme`) |
| `veri_beklenen.txt` | `tb_on_getirme`, `tb_dizi_motoru`, `tb_sistem_dizi` |
| `agirlik_beklenen.txt` | `tb_sistem_dizi` |
| `onget_izi.txt` | `tb_on_getirme` |
| `dizi_grup.txt` | `tb_grup_kurucu` |
| `etiket.txt` | `tb_sistem_dizi` |

Dosyaların satır biçimleri üreten fonksiyonların başında yazılıdır (`dizi_sistem_golden.py`, `dizi_golden.py`).

## Çalıştırma ve doğrulama

- Vektör üretimi (bu klasörde): `PYTHONUTF8=1 python dizi_golden.py` ve `PYTHONUTF8=1 python dizi_sistem_golden.py` → `vectors/`
  (deterministik; repo'daki dosyaları birebir üretir).
- Performans: `python gops_modeli.py [--iz <komut_cevrim.txt>]`, `python performans_modeli.py` (ekrana yazar).
- RTL testi: Vivado'da `source <repo>/rtl/system_array/run_sim.tcl` → `tb_pe_dizi` 2.363.392, `tb_grup_kurucu` 664,
  `tb_on_getirme` 25.054.785, `tb_dizi_motoru` 57.957, `tb_fsm_dizi` 80.832, `tb_sistem_dizi` 65.142 (hepsi PASS).

## Geçmiş
- 04.11: Adım 5b modelleri yazıldı; 05–07.11: donanımlaştırma, VGG ölçeği (D103) ve ag5–ag6 ile genişledi.
- 29.11: `golden/system/` ikiye ayrıldı; bu klasör eski `golden/system/` içindeki Adım 5 ve performans dosyalarını, vektörler eski
  `golden/system/vectors/array/` içeriğini taşır.
