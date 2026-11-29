# golden/blocks/fe/: function engine golden modeli (ReLU ve weight update)

> **Durum:** ✅ Güncel. Bu vektörlerle `rtl/blocks/fe/` testleri geçiyor (`tb_relu` 196.608, `tb_wu` 65.536, `tb_fe_top` 456.144).
> **Ne:** Function engine'in iki biriminin (ReLU ileri/geri, weight update: SRU + çıkarma + doyma) bit-exact modeli ve vektörleri;
> ayrıca `fe_top` testinin CLU yolu vektörleri.
> **Shao'daki karşılığı:** Fig. 8 ve III-D (s. 258). Shao bu birimlerin yalnız adını veriyor; davranış "Shao sessizse NITI"
> kuralıyla NITI'den: Alg. 1 satır 12–14, §3.3 (s. 3252–3253), kod `ti_torch.py` (TiReLU 268–290, UpdateWeight 16–21,
> grad_calc 135–147, int8_clip 71–72). **RTL:** [`rtl/blocks/fe/`](../../../rtl/blocks/fe/).
> **İlgili kararlar:** D39 (pooling yok), D40 (g için hedef m_u), D41 (w − g doyması), D42 (GMS bütün tüketicilerden önce), D59, D60.

## Ne hesaplar

**ReLU**
- İleri (FP): a ← max(0, a). Geri (BP): hata yalnız a > 0 ise geçer; a = 0'da hata 0 (NITI: `act > 0`). Ölçek üssü değişmez.
- Maske için ReLU'nun girişi de çıkışı da kullanılabilir (a > 0 ile relu(a) > 0 her değerde aynı); WG için zaten saklanan
  aktivasyon maske olur, ek bellek gerekmez.
- ReLU, SRU'dan sonra gelir (Fig. 8). SRU doyurmadığı için (D59) ReLU'ya −128 gelebilir: ör. 2040 → LMS → 128 → −128 → ReLU → 0
  (gerçek değer +127,5). ReLU birimi −128..127'nin tamamında doğru çalışır; 65.536 çiftin hepsi test edilir.

**Weight update**
```
g32 (WG çıkışı) → LMS: grup başına ℓ = max(0, B_yerel − m_u)
               → tampon → GMS: Δ = G − ℓ,  G = max(0, B_global − m_u)
               → g8 (|g8| ≤ 2^m_u) → w_yeni = doyur(w − g8, ±127)
```
- Ayrı bir learning rate yok; adım büyüklüğünü m_u belirler; s_w değişmez (NITI §3.1, §3.3).
- m_u modele giriş olarak verilir (vektörlerde case başına yazılı). Training'de kullanılan değerler için bkz. D102 ve
  [`training/`](../../../training/).
- Shao'nun alt yarı kararı (SRU-a1) burada da görülür: 18,75 → 18, 1,94 → 1; büyüklük sıfıra doğru yuvarlanır.
- SRU modeli değiştirilmeden `golden/blocks/sru/sru_golden.py`'den alınır (`golden/_yol.py`).

## Kararlar (`fe_golden.py` başındaki bayraklar)

| Kod | Konu | Güncel seçim | Kayıt |
|---|---|---|---|
| K1 | Pooling birimi | yok; Shao'nun eğittiği VGG16-benzeri ağda max-pooling stride-2 conv ile değiştirilmiş (IV, s. 258). Shao, FC'den önceki son havuzlamanın kalıp kalmadığını yazmıyor; 31.10'da FSM'de pool fazına yer bırakılması planlanmıştı (donanımda max-pool/FC D39 kapsamı dışında; training modelinde var, bkz. `training/kontrol_maxpool_fc.py`) | D39 |
| K2a | Gradyanın SRU hedef genişliği | m_u bit (`HEDEF_G = "m_u"`; NITI Alg. 1 satır 13, §3.3) | D40 |
| K2b | w − g taşarsa | ±127'ye doyur (`WU_DOYMA = True`; NITI `int8_clip`) | D41 |
| K3 | GMS'in yeri | PE'nin yanı sıra weight update ve CLU'dan önce de (`GMS_WU_ONCESI = True`) | D42 |

SRU kararları aynen geçerli (bkz. `golden/blocks/sru/README.md`): alt yarı Shao'daki gibi, SRU'da doyma yok (D59), Δ = G − ℓ,
B = `bit_length`.

**K3'ün gerekçesi** (Claude, Ömer'in "Shao'ya en uygun olanı seç" talimatıyla, 31.10): Shao CLU'nun son katman aktivasyonlarını
tek bir üs s_a ile aldığını yazar (III-C, s. 258), farklı ölçekte kalan gruplar tek s_a ile ifade edilemez; GMS'in gerekçesini
"birlikte işlenen değerler aynı maksimumla ölçeklenmeli" diye verir (III-B, s. 257); iki aşamanın PE dizisinin bütün çıkışlarına
(g dahil) uygulandığını yazar (III-D). Harfiyen okuma ("yalnız PE'ye girerken") g'yi ve CLU'ya giden aktivasyonları GMS'siz bırakır
ve III-C ile çelişir.

Dosya başlıklarındaki ayar kodları: `wu_katman.txt`'nin 1. satırı SRU kodu **`1 1 0 1`**, 2. satırı FE kodu **`1 1 1`** (hedef =
m_u, doyma ±127, GMS weight update'ten önce).

## Dosyalar

| Dosya | Görevi |
|---|---|
| `fe_golden.py` | ReLU ve weight update modeli, vektör üreticisi |
| `fe_clu_vektor_uret.py` | `fe_top` testinin CLU yolu vektörlerini üretir (D60: CLU çıkışında en yakına yuvarlama; `golden/blocks/clu/clu_golden.py` ile 1500 inceleme vektöründe ve üretilen 1940 vektörün hepsinde aynı, 03.11) |
| `vectors/relu.hex` | ReLU birimi: 65.536 satır, bütün (a, e) çiftleri (`tb_relu`, `tb_fe_top`) |
| `vectors/wu_cikarma.hex` | Çıkarma + doyma: 65.536 satır, bütün (w, g8) çiftleri (`tb_wu`, `tb_fe_top`) |
| `vectors/wu_katman.txt` | Katman düzeyi: m_u hedefli LMS/GMS ve güncelleme, 16 case (`rtl/blocks/sru/`'daki `tb_sru_gradyan` okur) |
| `vectors/clu_vektorleri.txt` | 1940 CLU vektörü; 400'ünde a'da −128 var (D59) (`tb_fe_top`) |
| `vectors/OKUNUR.txt`, `vectors/CASE_LISTESI.txt` | Örnekler, el kontrolü case'i, doyma örneği; case açıklamaları |

## Vektör biçimleri

`.hex` dosyaları `$readmemh` içindir. Dış döngü ilk alan (a ya da w, −128…127), iç döngü ikinci alan; satır no = (ilk + 128) · 256
+ (ikinci + 128).

```
relu.hex          : 32 bit/satır  [31:24] a  [23:16] e  [15:8] relu(a)  [7:0] e_geri
wu_cikarma.hex    : 24 bit/satır  [23:16] w  [15:8] g8  [7:0] w_yeni
wu_katman.txt     : 1. satır SRU ayar kodu (4 sayı), 2. satır FE ayar kodu (3 sayı), 3. satır CASE_SAYISI
                    her case : CASE_NO m_u GRUP_SAYISI G B_global
                    her grup : GRUP_NO N M_yerel B_yerel l Δ
                    N satır  : g32 w_eski g8_lms g8 w_yeni
clu_vektorleri.txt: satır başına 22 sayı (onluk): a0..a9 s_a y e0..e9
                    1500 vektör (tohum 303, a ∈ [−127, 127]) + 40 vektör (golden/blocks/clu/vectors/vectors.txt'den,
                    beklenenler yeniden hesaplanıp dosyadakiyle karşılaştırılır) + 400 vektör (a'da −128, tohum 2027)
```

`wu_katman.txt`, case 0:

```
0 5 2 4 9          <- case 0: m_u = 5, 2 grup, G = 4, B_global = 9
0 3 300 9 4 0      <- grup 0: 3 değer, M = 300, B = 9, l = 4, Δ = 0
300 10 18 18 -8    <- g32 = 300 -> LMS 18 (18,75) -> GMS 18 -> w: 10 - 18 = -8
-200 -10 -13 -13 3
50 0 3 3 -3
1 3 31 5 0 4       <- grup 1: M = 31, B = 5, l = 0, Δ = 4
31 5 31 1 4        <- LMS'te aynen geçer, GMS'te 31/16 = 1,94 -> 1 -> w: 5 - 1 = 4
-20 100 -20 -1 101
17 -100 17 1 -101
```

## Çalıştırma ve doğrulama

- Vektör üretimi (bu klasörde): `PYTHONUTF8=1 python fe_golden.py` ve
  `PYTHONUTF8=1 python fe_clu_vektor_uret.py ../clu/vectors/vectors.txt` → `vectors/` (deterministik; repo'daki dosyaları birebir üretir).
- RTL testi: Vivado'da `source <repo>/rtl/blocks/fe/run_sim.tcl` → `tb_relu` 196.608, `tb_wu` 65.536, `tb_fe_top` 456.144 PASS.

Modelin kendi doğrulaması (31.10–03.11): ReLU'nun 65.536 çiftinin hepsi bağımsız bit düzeyi bir tanımla aynı, maskenin girişten
ya da çıkıştan alınması 256 değerin hepsinde aynı; LMS/GMS hedef 7'de SRU modeliyle birebir (500 rastgele katman); SRU kararları
geçici olarak NITI'ye çevrilince tek grupta NITI weight update'inin saf Python yeniden yazımıyla (`grad_calc` + `PstoShift` +
`int8_clip`) birebir (3000 vaka, m_u = 1…5; kapsam dışı: maksimumu 2'nin kuvveti olan vakalar, D28 gereği B 1 bit farklı; 2^24
üstü değerler, NITI maksimumu float32'ye çevirdiği için 1 bit sapabilir [çıkarım: `ti_torch.py` 373]); 500 rastgele katmanda
|g8| ≤ 2^m_u, işaret korunuyor, g8 g32 / 2^G'ye en fazla 2 LSB uzak, w −127…127'de; dosya geri okumasında 65.536 + 65.536 + 558
değerin hepsi; 11 bilinçli hatanın 11'i yakalandı (ör. ReLU'da `>= 0`, hedefin hep 7 olması, GMS'in atlanması, doymanın
kaldırılması, w + g, yanlış ℓ, B_global = min, işaretli maksimum, −128'e izin).

## Geçmiş
- 31.10: model ve vektörler yazıldı (Ömer'in isteğiyle Claude); K1–K3 kararları sonradan D39–D42 olarak kayda geçti. O gün SRU'da
  doyma yoktu.
- 02.11: SRU ±127 doymaya çevrildi (D38): `wu_katman.txt`'nin 1. satırı `1 1 1 1` oldu, `relu.hex` ve `wu_cikarma.hex` değişmedi.
- 03.11: SRU doyması geri alındı (D59): 1. satır yine `1 1 0 1`; gradyan yolunda taşma olmadığı için (|g8| ≤ 2^m_u) değerler
  değişmedi. CLU yolu vektörleri eklendi (`fe_clu_vektor_uret.py`, eski adı `clu_vektor_uret.py`).
- 31.10 notundaki "Adım 4'e kalanlar" kapandı: güncellenen ağırlığın yazma yolu D44/D45, SRU'ya hedef girişi D61, CLU'ya giden son
  katmanın GMS'i D42 ile sistemde.
- Eski not metni (31.10–03.11): `once-golden-yapi` etiketindeki `golden/fe/README.md`.
