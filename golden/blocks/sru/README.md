# golden/blocks/sru/: SRU golden modeli

> **Durum:** ✅ Güncel. Bu vektörlerle `rtl/blocks/sru/` testleri geçiyor (8 testbench PASS; ör. `tb_sround_official` 2297/2297).
> **Ne:** Scaling and Rounding Unit'in (B(m), Alg. 1 yuvarlama, LMS, GMS) bit-exact modeli ve SRU testbench'lerinin okuduğu vektörler.
> **Shao'daki karşılığı:** II-B-1 (s. 255), Algoritma 1 (s. 256), III-B ve Fig. 6 (s. 257), Fig. 8 (s. 258). Hakem: NITI §3.2,
> §3.4, Alg. 1–3 (s. 3252–3254). **RTL:** [`rtl/blocks/sru/`](../../../rtl/blocks/sru/).
> **İlgili kararlar:** D24–D37 (SRU-a1…a14), D59 (doyma yok), D61 (hedef girişi), D63 (64 grup), D71 (|−2^31|).

## Ne hesaplar

İki aşamalı ölçekleme (Shao III-B): **LMS** her grubun int32 değerlerini kendi en büyük değerine göre int8'e indirir; **GMS**
tampondaki int8 değerleri bütün grupların ortak en büyük değerine (ortak üs G) hizalar.

- B(m): m'yi temsil eden en az bit, `bit_length()` (m = 0 → 0) (D28).
- LMS: grup başına M_yerel = max|x|, B_yerel = B(M_yerel), ℓ = bp = max(0, B_yerel − 7); değerler Alg. 1 ile ℓ bit sağa yuvarlanır.
- GMS: G = max(0, B_global − 7), Δ = G − ℓ; LMS çıkışı Δ bit daha yuvarlanır. Çıkış ölçeği s_çıkış = s_giriş + G (D32).
- Hedef genişlik a ve e için 7 (`HEDEF = 7`); gradyan (g) için m_u verilir (D40, D61; bkz. `golden/blocks/fe/`).

## Kararlar (vektörler bunlarla üretildi; `sru_golden.py` başındaki bayraklar)

| Kod | Konu | Güncel seçim | Kayıt |
|---|---|---|---|
| SRU-a1 | Alg. 1 satır 6, alt yarı aralığı | Shao'daki gibi: f[bp/2, 0] (`ALT_YARI = "shao"`) | D24 |
| SRU-a2 | bp tek olunca | f'nin en alt biti atılır, bp − 1 ile devam (`TEK_BP = "makale"`) | D25 |
| SRU-a3 | yuvarlama 128'e ulaşırsa | **doyurulmaz**, 8 bitte sarılır: +128 → −128 (`DOYMA = False`; Shao Alg. 1'de kırpma adımı yok) | D59 (D38'i geri aldı) |
| SRU-a4 | kaydırma miktarı | bp = max(0, B − 7) (NITI Alg. 1 satır 4) | D27 |
| SRU-a5 | B(m) | `bit_length()`; tanım Shao'dan değil NITI §3.2'den (s. 3253) | D28 |
| SRU-a6 | grubun maksimumu | mutlak değerlerin en büyüğü (NITI `torch.max(torch.abs(...))`; işaretli maksimum negatif ağırlıklı veride yanlış ölçek verir) | D29 |
| SRU-a7 | "grup" tanımı | model kendisine verilen listeyi grup sayar; vektörlerde gruplar açıkça yazılı (boy 1–16) | D30 (sonra D63, D76) |
| SRU-a8 | GMS kaydırma miktarı | Δ = G − ℓ (`GMS_KAYDIRMA = "fark"`) | D31 |
| SRU-a9 | ölçek üssü | s_çıkış = s_giriş + G (NITI Alg. 2 satır 1) | D32 |
| SRU-a10 | a ve e için yuvarlama | Alg. 1 (Shao II-B-1) | D33 |

`sru_yuvarla.txt` ve `sru_katman.txt`'nin ilk satırı bu kararların kodudur: **`1 1 0 1`** (alt yarı = shao, tek bp = makale,
doyma = yok, gms = fark). Testbench bunu yazdırırsa yanlış sürüm dosyayla test yapılmaz. Bir kararı değiştirmek için
`sru_golden.py`'nin başındaki bayrağı değiştirip betiği yeniden çalıştırmak yeter.

**Bu kararların ölçülmüş sonuçları** (28.10–02.11; sistem düzeyindeki ag1/ag2 oranları dışında bu klasördeki model ve `kontrol_sru.py` ile):
- **Doyma yok:** rastgele değerlerin %0,30'unda yuvarlama 128'e ulaşır (200.000 rastgele pozitif int32; bp kendi B'sinden) ve
  8 bitte −128'e sarılır. Örnek: 2040 → LMS'te 128 → −128 → GMS'ten sonra −64 (doğrusu ≈ 63,75); grubun en büyük değeri işaret
  değiştirir. 200'er rastgele training adımında aktivasyon sapması %10'u aşan adımların oranı: doyma yokken ag1'de %7, ag2'de
  %18,5; ±127 doymayla hiç yok (ayrıntı: [`rtl/system_step4/FSM_DESIGN.md`](../../../rtl/system_step4/FSM_DESIGN.md) Bölüm 10).
- **Shao'nun alt yarı aralığı:** yuvarlama aşağı yönde sapar: rastgele değerlerde yukarı yuvarlama oranı %18,9, ortalama hata
  −0,27 LSB (NITI aralığında bp = 8 için ≈ −0,03 LSB). bp = 2'de hiç yukarı yuvarlamaz (0…4095'in tamamı denendi). Küçük Δ'da
  (1, 2) Alg. 1 neredeyse kesme gibi davranır (D37).
- **İki aşama ≠ tek aşama:** gruplar farklı ölçekteyse değerlerin %7,1'i tek aşamalı (global) ölçeklemeden 1 LSB farklı çıkar
  (en fazla 1; 3000 rastgele katman, katman başına 2–8 grup × 16 değer). Bütün gruplar aynı B'deyse birebir aynı (D34).

## Dosyalar

| Dosya | Görevi |
|---|---|
| `sru_golden.py` | Model ve vektör üreticisi (ek kütüphane gerekmez) |
| `kontrol_sru.py` | Golden model değil: yukarıdaki ölçülmüş sayıları üreten ve NITI `PstoShift`/`RoundShift` mantığının elle yeniden yazımıyla karşılaştıran tek seferlik kontrol (yalnız standart Python) |
| `sru_array_vektor_uret.py` | `vectors/sru_array_test.txt`'yi üretir: `sru_katman.txt`'nin 2 gruplu 6 case'i 6 SRU kanalında aynı anda, ortak G ile (16 kanallı `tb_sru_array` için). 29.11'e kadar başka bir ortamın yolunu (`/home/claude/...`) içeriyordu; artık kendi klasörüne göre çalışır ve dosyayı birebir üretir |
| `vectors/sru_bm.txt` | B(m) birimi (öncelik kodlayıcı) |
| `vectors/sru_yuvarla.txt` | Alg. 1 yuvarlama birimi |
| `vectors/sru_katman.txt` | LMS + GMS katman testi |
| `vectors/sru_array_test.txt` | 16 kanallı SRU dizisi testi |
| `vectors/*.hex`, `OKUNUR.txt`, `CASE_LISTESI.txt` | Üreticinin yan dosyaları (git'te yok): `$readmemh` biçimleri, Alg. 1'in adım adım dökümü, case açıklamaları |

## Vektör biçimleri

Ondalık dosyalarda yalnız tamsayılar; boşluk ve satır sonu fark etmez (`$fscanf(fd, "%d", x)`). Hex dosyaları `$readmemh` için,
satır başına bir kelime.

```
sru_bm.txt      : N, sonra N satır: m B
sru_bm.hex      : satır başına 40 bit: [39:8] m, [7:0] B
sru_yuvarla.txt : 1. satır ayar kodu (4 sayı), 2. satır N,
                  sonra N satır: q32 bp beklenen_q8 tasma
sru_yuvarla.hex : satır başına 48 bit: [47:16] q32 (ikiye tümleyen), [15:8] bp, [7:0] beklenen q8
sru_katman.txt  : 1. satır ayar kodu, 2. satır CASE_SAYISI
                  her case : CASE_NO GRUP_SAYISI G B_global
                  her grup : GRUP_NO N M_yerel B_yerel l Δ
                  N satır  : x32 lms8 lms_tasma gms8 gms_tasma
```

`sru_katman.txt`'nin başı (case 0):

```
1 1 0 1        <- ayar kodu
12             <- 12 case
0 2 2 9        <- case 0: 2 grup, G = 2, B_global = 9
0 3 300 9 2 0  <- grup 0: 3 değer, M = 300, B = 9, l = 2, Δ = 0
300 75 0 75 0  <- x = 300 -> LMS 75 -> GMS 75 (taşma yok)
-200 -50 0 -50 0
50 12 0 12 0
1 3 31 5 0 2   <- grup 1: 3 değer, M = 31, B = 5, l = 0, Δ = 2
31 31 0 7 0    <- LMS'te aynen geçer, GMS'te 31/4 = 7,75 -> 7
-20 -20 0 -5 0
17 17 0 4 0
```

Taşma vakaları bilerek var: `sru_yuvarla`'da 48 satır, `sru_katman`'da 1 değer. Bu satırlarda beklenen değer 8 bitte sarılmış
sonuçtur (+128 → −128; D59); `tasma` sütunu taşmanın olduğunu gösterir.

## Çalıştırma ve doğrulama

- Vektör üretimi (bu klasörde): `PYTHONUTF8=1 python sru_golden.py` → `vectors/` (deterministik; repo'daki dosyaları birebir üretir).
- Ölçüm kontrolü: `python kontrol_sru.py` (hata vermeden biter; karşılaştırmalar `True` / fark 0).
- RTL testi: Vivado'da `source <repo>/rtl/blocks/sru/run_sim.tcl` → 8 testbench PASS (`tb_sru_gradyan`
  `golden/blocks/fe/vectors/wu_katman.txt`'yi de okur).

Modelin kendi doğrulaması (28.10–02.11): B(m) 0…2^20'nin tamamında ve 2^20…2^31 arası 2'nin kuvvetlerinin çevresinde ayrı bir
hesapla aynı; Alg. 1 bp = 0…25, her bp'de 4000 rastgele değerle makaleyi satır satır bit aralıklarıyla izleyen ayrı bir
uygulamayla aynı; kararlar NITI'ye çevrilince NITI `PstoShift` ile birebir (bp = 1…25, her birinde 2000 değer); 400 rastgele
katman ve 12 case'te her aşama bağımsız ℓ, G, Δ ile yeniden üretildi, taşmasız her çıkış gerçek değere (x / 2^G) 2 LSB'den yakın;
dosya geri okumasında 154 B(m), 2297 yuvarlama ve 538 katman değerinin hepsi; 11 anlamlı mutasyonun 11'i (02.11'de doyma
mantığı için 6 ek mutasyonun 6'sı) yakalandı.

## Geçmiş
- 28.10: model ve vektörler yazıldı (Ömer'in isteğiyle Claude); ayar kodu `1 1 0 1`.
- 02.11: SRU-a3 ±127 doymaya çevrildi (D38, ayar kodu `1 1 1 1`); 03.11: makaleye sadakat için geri alındı (D59, yine `1 1 0 1`).
  Üretilen `sru_bm.txt`, `sru_yuvarla.txt`, `sru_katman.txt` 28.10 sürümüyle birebir aynı (03.11, `cmp`).
- Açık kalanlar 28.10 notunda "D adayı" olarak yazılmıştı; hepsi kayıtta: SRU-a7 → D30, SRU-a12 → D35/D40, SRU-a13 → D36/D49,
  SRU-a14 → D37.
- Eski not metni (28.10–03.11, testbench kullanım notu): `once-golden-yapi` etiketindeki `golden/sru/README.md`.
