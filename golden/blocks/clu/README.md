# golden/blocks/clu/: CLU golden modeli

> **Durum:** ✅ Vektörler güncel; `rtl/blocks/clu/` testi bunlarla geçiyor (`tb_clu` PASS 40/40); üretici bunları
> birebir yeniden üretir.
> **Ne:** Cross-Entropy Loss Unit'in (son katman çıkışından hata vektörü e'yi hesaplayan birim) int8 bit-exact modeli ve test
> vektörleri.
> **Shao'daki karşılığı:** III-C, Algoritma 2, Fig. 7 (s. 257–258). **RTL:** [`rtl/blocks/clu/`](../../../rtl/blocks/clu/).
> **İlgili kararlar:** D1–D9, D57, D60.

## Ne hesaplar

Son katmanın int8 aktivasyonları a0..a9 (ortak üs s_a) ve doğru sınıf y için hata vektörü e0..e9'u hesaplar: softmax'in
tamsayı yaklaşığı (EPU ile 2'nin kuvvetleri, TEU kanal başına) ve bölücü, ardından >>4 ve int8'e kırpma. Modeldeki kararlar
(D1–D8 `clu_golden.py`'nin başında yazılı; D9 dosyadaki `INT8_MIN, INT8_MAX = -127, 127` sabiti):

| Kod | Konu | Seçim |
|---|---|---|
| D1 | g_i | 2^a_i − 1 (NITI kodu + Shao Alg. 2 satır 4) |
| D2 | EPU'nun Shift Unit'i | iki yönlü (s_a ≥ 0 sola, s_a < 0 sağa) |
| D3 | TEU | kanal başına ayrı (fonksiyon düzeyinde N kez çağrılan tek `teu()` ile aynı sonuç) |
| D4 | log2(e) | 184/2^7 (Fig. 7'deki donanım; Alg. 2 metnindeki 47274/2^15 değil) |
| D5 | CLU çıkışı | Shao'nun çizmediği son >>4 + int8'e kırpma (NITI `StoShift` eşdeğeri) |
| D6 | N | 10 (CIFAR-10) |
| D7 | bölücünün yuvarlaması | kesme (truncate) |
| D8 | son >>4'ün yuvarlaması | en yakına yuvarlama (D60; stokastik seçenek D57, `golden/blocks/clu_round/`, askıda) |
| D9 | int8 aralığı | simetrik −127..127 (kırpma ±127) |

Model dosyasının başlığındaki "açık nokta" notları (D5, D7, D8) 28.10 öncesine ait; güncel durum DEVIATIONS'taki D1–D9, D57 ve
D60 maddelerinde.

## Dosyalar

| Dosya | Görevi |
|---|---|
| `clu_golden.py` | CLU'nun bit-exact modeli (`clu_golden()`; eski adı `golden_model.py`) |
| `clu_vektor_uret.py` | `vectors/vectors.txt`'yi üreten betik (eski adı `gen_vectors.py`). 29.11'e kadar başka bir ortamın yolunu (`/home/claude/clu/`) içeriyordu; artık kendi klasörüne göre çalışır |
| `vectors/vectors.txt` | `tb_clu`'nun okuduğu 40 test durumu |

Bu vektörler ayrıca `golden/blocks/fe/fe_clu_vektor_uret.py`'ye girdi olur (`fe_top` testinin CLU yolu).

## Vektör biçimi

Satır başına bir test durumu, boşlukla ayrılmış 22 ondalık sayı:

```
a0 a1 a2 a3 a4 a5 a6 a7 a8 a9 sa y_idx e0 e1 e2 e3 e4 e5 e6 e7 e8 e9
```

`y_idx` doğru sınıfın indeksi (0–9; testbench one-hot'a kendisi çevirir); e0..e9 modelin beklenen çıkışı.

## Çalıştırma ve doğrulama
- Vektör üretimi (bu klasörde): `PYTHONUTF8=1 python clu_vektor_uret.py` → `vectors/vectors.txt` (deterministik, seed 42; repo'daki
  dosyayı birebir üretir).
- RTL testi: Vivado'da `source <repo>/rtl/blocks/clu/run_sim.tcl` → `SONUC tb_clu: PASS 40/40`.
- `fe_clu_vektor_uret.py` bu 40 vektörün beklenenlerini kendi CLU modeliyle yeniden hesaplayıp dosyadakiyle karşılaştırır; iki CLU modeli 1500 inceleme
  vektöründe ve üretilen 1940 vektörün hepsinde birebir aynı (03.11).

## Geçmiş
- 28.10 öncesi: model, üretici ve vektörler Egemen tarafında (claude.ai ortamında) yazıldı; üretici o ortamın yollarıyla duruyor.
- 29.11: dosya adları diğer bloklarla uyumlu hâle getirildi (`golden_model.py` → `clu_golden.py`, `gen_vectors.py` →
  `clu_vektor_uret.py`).
