# Köprü deneyi, Faz A: bizim int8 kurulumu ↔ NITI farkları (04.12)

> **Durum (09.12):** Faz A–C2 koşuldu; her fazın kuralı koşudan önce, sonucu altında. Son durum: NITI modu C1-200 T 84,31 ± 0,14 (2 seed) ≈ float; C2d-200 (Final Model) T 84,99 ± 0,17 (2 tohum: 85,16 / 84,81) **[Kesin]** (en alttaki bölümler). C2d'nin üç ayarı (g LMS 7, a/e RTN, Alg. 1 satır 6 NITI) golden/RTL'de yok.
> İlk hâli: Faz A (masa başı, koşu yok). Ego onayı: "Evet, Faz A" (04.12 akşam). Faz B/C için koşu onayı ayrıca istenir.
> Yeni D kararı yok; tablo mevcut D maddelerini ve kaynakları bir araya getirir.

## Soru
Bizim int8 ile float arasındaki fark ~7–10 puan (float en iyi 84,10; t200 74,60; sr_kesir 76,82).
NITI yazarının tezinde aynı türden derin ağda (VGG16, BN yok) fark 3,47 (fp32 91,41, int8 87,94; tez Tablo 3.5, PDF s. 55).
Kalan ~4–6 puan bizim kurulumumuzun NITI'den ayrıldığı yerlerin hangisinden geliyor?

## Kaynaklar
- **NITI-TPDS:** NITI makalesi (TPDS 2022). Tablo 3–6 (PDF s. 7–9): VGG-small-7/8/9, a/e RTN, g (pseudo-)stokastik, m_u 5 → 4 → 3, 5 run.
  Kodu (`github.com/wangmaolin/niti`) DEVIATIONS'ta okunmuş; bu tabloda yeniden açılmadı (yerelde kopyası yok).
- **NITI-tez:** M. Wang, HKU 2020 (`materyal/makaleler/Efficient_Training_and_Inference_of_Deep_Neural_Networks_NITI.pdf`),
  Bölüm 3 (PDF s. 43–55). VGG16 sonucunun tek kaynağı. Kurulumu TPDS'ten farklı ve daha az ayrıntılı.
- **Bizim:** `t200_sifirdan_mu5_k4` (`egit.py --ag vgg16like --mod int --goruntu_G --ae round --guncelleme kesir --kesir 4 --mu 5`),
  kod `hizli_model.py` / `egit.py` (04.12'de okundu).

## Fark tablosu

Sütunlar: Kaynağı = farkın nereden geldiği (**Shao**: Shao'nun metni/donanımı gerektiriyor; **teşhis**: RTL'de olmayan, bizim
eğitim modeline eklediğimiz ayar; **belirsiz**: kaynaklar sessiz). "Bayrak" = Faz B'de NITI'ye çekmek için mevcut seçenek.

| # | Konu | Bizim (t200) | NITI-TPDS | NITI-tez (VGG16) | Kaynağı | Bayrak | Önceki ölçüm |
|---|---|---|---|---|---|---|---|
| 1 | Ağ | `vgg16like`: 13 conv + son s2 conv, max-pool yok, FC yok (D87, D101) | VGG-small: max-pool + FC (Tablo 5) | VGG16, BN yok; FC yapısı yazmıyor | Shao IV + bizim çıkarım (D101) | `--ag vgg16` (13 conv + 5 max-pool + FC 512→10) | `vgg16like_shao` m_u 2'de 10 epoch %12,5 (23.11, eski kod) → ağ sonu neden sayılmadı |
| 2 | Dropout | yok (D87: Shao donanımında yok) | var, FC öncesi (Tablo 5) | yazmıyor | Shao | **yok** (int yolunda dropout kodu yok) | ölçülmedi. Açığımız genelleme açığı olduğu için ilgili olabilir `[Çıkarım]` |
| 3 | Ölçek birimi | LMS 16 kanallık grup + GMS ortak G, iki aşama (D30, D76) | tensör başına tek aşama | katman başına üs (tez s. 43) | Shao | `--grup 0` | karma modda ortak G'yi kaldırmak (K2) ep25–30'da +4,4, tek tohum (28.11) |
| 4 | G'nin kapsamı | görüntü başına (FP/BP) | batch boyunca | batch boyunca | teşhis | `--goruntu_G`'yi kaldır. **Zorunlu:** `sru_goruntu` `--grup 0` ile çalışmıyor (`T = C // GRUP`) | batch G'ye dönmek m_u 5 + kesir 4'te çöktü (25.11, eski kod) |
| 5 | a/e yuvarlaması | LMS RTN, GMS Alg. 1 (Shao alt yarı) (`--ae round`; donanımda D33: Alg. 1) | RTN (RoundShift) | pseudo-stochastic (tez s. 44) | teşhis (RTL'de Alg. 1) | `--grup 0 --ae round` → tek aşama RTN (TPDS ile aynı) | e için RTN, dW kosinüsünü 0,43 → 0,996 yaptı (24.11) |
| 6 | g yuvarlaması | Alg. 1, iki aşama, Shao alt yarısı: sıfıra doğru −0,26…−0,38 LSB sapma (D24) | PstoShift, NITI alt yarısı, tek aşama. Tablo 4: SR 90,8 ≈ pseudo 90,7 | pseudo-stochastic | Shao | `--alt niti` (+ `--grup 0` ile tek aşama) | SR g8: son aşamada ≈ +0,5 (04.12, tohum 2 bekleniyor). `--alt niti` karmada ep10 +6 (22.11; gürültü ~4) |
| 7 | m_u | 5 → 4 → 3 | 5 → 4 → 3 | **2, sabit** (VGG11'de 1/2/3/4 → 86,1/87,6/86,9/84,9; tez Tablo 3.4) | belirsiz (Shao vermiyor; D88) | `--mu 2` (30 epoch'luk koşuda takvim değişmez) | — |
| 8 | Ağırlık kesir biti | 4 (`--guncelleme kesir --kesir 4`) | yok | yok | teşhis | `--guncelleme shao` | kesirsiz m_u 2 tam int8 ~%41'de düzleşmişti (24.11). Ama o koşu görüntü G + Alg. 1 g ile ve WG taşması hatası düzeltilmeden önceydi |
| 9 | CLU son >>4 | en yakına yuvarlama (D8 → D60) | StoShift, gerçek stokastik | stokastik (tez s. 51) | belirsiz (Shao çizmemiş, D5) | **yok** (RTL'de LFSR birimi hazır: D57) | ölçülmedi |
| 10 | CLU log2(e) | 184/2⁷ (Fig. 7, D4) | 47274/2¹⁵ (Shao Alg. 2'deki de bu) | 47274/2¹⁵ (tez denk. 3.3) | Shao (Fig. 7) | **yok** | ölçülmedi. Fark küçük: 1,4375 / 1,4426 |
| 11 | ReLU-geri maskesi | GMS'li çıkıştan (D86) | aktivasyon > 0 | yazmıyor | belirsiz (D86 `[Çıkarım]`) | yok (yalnız `teshis/` monkeypatch) | karma K3 +3,6; tam int8 K4 iki tohumda +1,6 / −0,1 → gösterilemedi (28.11) |
| 12 | Batch / epoch | 256 / 200 | 256 / 200 | VGG11 değerlendirmesi 128 / 150; VGG16 için yazmıyor | — | aynı kalır | — |
| 13 | Başlatma | Xavier uniform + `weight_quant` (D88) | uniform (Tablo 3: 90,8; normal 87,3) | yazmıyor | — | aynı | He init ölü kanalı değiştirmedi (03.12) |
| 14 | Float referansı | SGD 0,01 + momentum 0,9, lr ×0,1 ep100 ve ep150'de | aynı (D88) | SGD 0,01 + momentum, **sabit lr** (tez s. 55) | — | 30 epoch'ta lr zaten sabit | — |

Aynı kalanlar (fark yok): int8 ağırlık + sabit s_w (tez s. 43, D88); w − g ve ±127 doyma (D41); BP eski ağırlıkla (D46);
giriş `TiFloatToInt8` (D23); veri artırma (crop + flip).

## Okuma
- **Faz B'de NITI'ye çekilebilen satırlar:** 1, 3, 4, 5, 6, 7, 8 (mevcut bayraklarla).
- **Bayrağı olmayan satırlar:** 2 (dropout), 9–11 (CLU yuvarlaması, log2(e), maske). Faz B bunları bizdeki gibi bırakır.
  Faz B'nin sonucu bu yüzden "NITI'ye yakın" olur, "NITI'nin aynısı" olmaz.
- **Shao'nun gerektirdiği satırlar:** 1, 2, 3, 6, 10. Sebep bunlardan biri çıkarsa düzeltme Shao'dan sapma olur → D maddesi + hoca.
- **Bizim teşhis ayarlarımız (RTL'de yok):** 4, 5, 8. Bunlar zaten t200'ü %21,63'ten %73,9'a çıkaran ayarlar.
- Önceki ölçümlere göre öncelik `[Çıkarım]`: 3 (ortak G, karma'da +4,4) ve 6 (yanlı g yuvarlaması) en güçlü adaylar; 2 (dropout)
  genelleme açığıyla uyumlu ama ölçülmedi.
- NITI-tez'in VGG16 kurulumu (m_u 2, pseudo-stochastic her yerde, FC yapısı) TPDS'ten farklı. Referans sayının (87,94) kurulumu
  bu yüzden tam bilinmiyor.

## Faz B önerisi (koşulmadı; GPU tohum 2 koşusuyla meşgul, yarın ~11:00)
"NITI modu" (1, 3, 4, 5, 6, 7, 8 NITI'ye çekili), 30 epoch, tohum 1, ve aynı ağın float ikizi:

```
python egit.py --ag vgg16 --mod int --epoch 200 --dur 30 --grup 0 --ae round --alt niti --guncelleme shao --mu 2 --cikti results/kopru_niti_modu --log results/kopru_niti_modu.log
python egit.py --ag vgg16 --mod float --epoch 200 --dur 30 --cikti results/kopru_vgg16_float30 --log results/kopru_vgg16_float30.log
```

- Önce 1 epoch'luk duman testi: `--grup 0` + `--mod int` + `vgg16` yolu güncel kodla hiç koşmadı (06.11'deki 2 epoch'luk deneme eski
  kodla).
- Süre: int ~2,5 saat (max-pool'lu ağın epoch süresi ölçülmedi), float ~20 dk.
- Ölçüt: ep25–30 ortalama test, fark D = float − int (aynı ağ). Karşılaştırma: vgg16like'ta ep30'da D ≈ 8,7 (72,2 / 63,5).

| D (ep25–30) | Hüküm | Sonraki |
|---|---|---|
| ≤ 4 | NITI modu NITI'ye benzer farkı veriyor → kalan puanlar 1, 3–8'deki sapmalarımızdan | Faz C: satırları NITI modundan bizim kurulumumuza doğru tek tek (ya da ikişer) aç |
| 4 … 7 | Belirsiz (tohum farkı 30 epoch'ta 2,3) | 2. tohum |
| ≥ 7 | Fark NITI moduna rağmen sürüyor → sebep bayrağı olmayan satırlarda (2, 9–11) ya da ortak aritmetikte | NITI GitHub koduyla satır satır karşılaştırma; dropout ve CLU stokastiği için teşhis kodu |
| int öğrenmiyor (ep10 test < %30) | Kararsızlık; m_u 2'nin kesirsiz adımı bu ağda uygun değil olabilir | Duruma göre `--mu 1` ya da kesir; Ego'ya sorulur |

Riskler:
- 30 epoch ölçütü kısa. Açığın ~7,5 puanı vgg16like'ta ilk 30 epoch'ta oluşuyordu, bu yüzden makul bir vekil.
  Ama genelleme açığı eğitimin geç döneminde büyüyor.
- `vgg16` (max-pool + FC 512→10) NITI-tez'in VGG16'sıyla aynı olmayabilir (FC sayısı yazmıyor).

## Faz B sonucu, tohum 1 (05.12, 16:45)

Duman testi: ep1 test 29,10, 108 s/epoch, alarm yok. Ego onayı: "Faz B (köprü)".

| koşu (30 epoch) | ep1 | ep10 | ep20 | ep30 | ep25–30 test | ep25–30 eğitim | s/epoch |
|---|---|---|---|---|---|---|---|
| `kopru_niti_modu` (int, vgg16, NITI modu) | 29,10 | 65,67 | 74,36 | 78,90 | **78,76** | 81,54 | 106 |
| `kopru_vgg16_float30` (float, vgg16) | 10,00 | 61,88 | 81,07 | 85,55 | **84,04** | 88,12 | 39 |
| karşılaştırma: `t200` int vgg16like, tohum 1 / 2 | 30,49 / 30,95 | 50,08 / 49,76 | 59,19 / 60,45 | 63,48 / 66,31 | 62,91 / 65,17 | 65,79 / 67,15 | ~275 |
| karşılaştırma: `vgg16like_float200` | 12,33 | 47,37 | 62,54 | 72,17 | 70,43 | 72,80 | 38 |

- **D = 84,04 − 78,76 = 5,28** → kuralın 4–7 bandı → 2. tohum (int + float, `--tohum 2`) 16:46'da başlatıldı.
- ep10 int 65,67 > 30 → kararsızlık yok. SAGLIK alarm 0.
- `[Gözlem]` NITI modu int, 30 epoch'ta (78,76) bizim 200 epoch'luk int8 sonucumuzu (74,29) geçti. Ama float da ağ değişince 70,43 → 84,04 oldu:
  sıçramanın büyük kısmı ağdan (satır 1: max-pool + FC) geliyor olabilir. vgg16like'ta aynı ölçütle D ≈ 5,3–7,5 (tohuma göre), burada 5,28 →
  göreli açık yalnızca biraz küçüldü. Ayırmak Faz C'nin işi (önce satır 1'i tek başına).
- Dikkat: `vgg16` (max-pool + FC) Shao donanımında yok (D87, D101). Ağ sebep çıkarsa bu bir Shao sapması olur → D maddesi + hoca.

## Faz B sonucu, tohum 2 (05.12, 18:17)

| ep25–30 test | tohum 1 | tohum 2 | ortalama ± yarı fark |
|---|---|---|---|
| NITI modu int (vgg16) | 78,76 | 78,38 | 78,57 ± 0,19 |
| float (vgg16) | 84,04 | 83,73 | 83,89 ± 0,16 |
| **D** | 5,28 | 5,35 | **5,31 ± 0,04** |

- İki tohum uyumlu; D kuralın 4–7 bandında kesinleşti. Kural 2. tohumdan sonrasını yazmıyor → sonraki adım Ego kararı.
- `[Çıkarım]` NITI modu açığı kapatmıyor, biraz daraltıyor: vgg16like'ta aynı ölçütle D 7,52 / 5,26 (ort. 6,4), NITI modunda 5,31.
  Ama iki D farklı ağlarda; satırlar 3–8'in katkısını ağdan ayırmak için aynı ağda karşılaştırma gerekiyor.
- Risk (baştan yazılı): ep30 vekili kısa. vgg16like'ta int–float açığı ep30'da ~6,4, ep191–200'de ~9,6 → açık eğitimin geç döneminde büyüyor.
  NITI-tez'in 3,47'si eğitim sonu sayısı; ep30 D'si onunla doğrudan kıyaslanamaz.

## Faz C1: vgg16like + NITI modu ayarları (karar kuralı koşudan önce, 05.12)

Ego: "vgg16like + NITI modu". Ağ sabit (vgg16like), satırlar 3–8 NITI'ye çekili; tek değişken = ayarlar.

```
python egit.py --ag vgg16like --mod int --epoch 200 --dur 30 --grup 0 --ae round --alt niti --guncelleme shao --mu 2 --cikti results/kopru_c1_vgg16like_niti --log results/kopru_c1_vgg16like_niti.log
```

Ölçüt: ep25–30 test X; float ikizi `vgg16like_float200` ep25–30 = 70,43 (tek tohum); bizim int (t200 ayarları) 62,91 / 65,17.

| X (ep25–30) | Hüküm |
|---|---|
| ≥ 67,5 (D ≤ 3) | NITI ayarları bizim ağda açığın çoğunu kapatıyor → kaynak satır 3–8'de; Faz C2: satırları tek tek aç |
| 61 … 67,5 | Bizim iki tohumun aralığında (tohum farkı 2,3) → ayarların etkisi bu ölçütle görünmüyor; açık ağa bağlı ya da bayraksız satırlarda (2, 9–11) |
| < 61 | NITI ayarları bu ağda daha kötü (ör. kesirsiz m_u 2 adımı) → bizim teşhis ayarları (4, 5, 8) vgg16like için gerekli |
| ep10 < 30 | Kararsızlık → Ego'ya sorulur |

Sınır: tek tohum ve tohum gürültüsü ~2,3 → ~1 puanlık farklar (6,4 → 5,3 gibi) bu koşuyla ayrılamaz; yalnızca büyük etkiler görünür.
Süre: ~275 s/epoch × 30 ≈ 2,3 saat.

### Faz C1 sonucu (05.12, 19:23; EXIT=0)

| ep25–30 (30 epoch, tohum 1) | test | eğitim | s/epoch |
|---|---|---|---|
| **vgg16like + NITI modu** (`kopru_c1_vgg16like_niti`) | **71,77** | 73,73 | 110 |
| vgg16like, bizim ayarlar (t200 tohum 1 / 2) | 62,91 / 65,17 | 65,79 / 67,15 | ~275 |
| vgg16like float | 70,43 | 72,80 | 38 |

- **X = 71,77 ≥ 67,5 → kuralın ilk satırı:** NITI ayarları bizim ağda ep30 açığını kapatıyor (D = 70,43 − 71,77 = −1,34; int float'un üstünde).
  Kaynak satır 3–8'de. ep10 57,80; SAGLIK alarm 0; son epoch ölü görüntü %14,1.
- Bizim ayarlara göre +6,6 … +8,9 puan (iki tohum); tohum farkının (2,3) ~3 katı.
- Yan bulgu: epoch süresi 275 → 110 s (`--grup 0`, görüntü G yok).
- **Sınırlar:**
  - ep30 vekili. vgg16like'ta bizim ayarlarla açık ep30 ~6,4 → ep191–200 ~9,6 büyüyordu; NITI modunda geç dönemde ne olduğu ölçülmedi.
  - Float tek tohum, NITI modu vgg16like tek tohum.
  - Satır 3–8 birlikte değişti; hangisi(leri) olduğu bilinmiyor. Satır 3 (16'lık grup + GMS) ve 6 (Shao alt yarısı) Shao'nun gerektirdiği satırlar:
    sebep onlarsa düzeltme Shao sapması olur → D maddesi + hoca. Satır 4, 5, 8 bizim teşhis ayarlarımız.

## Faz C1-200: 200 epoch doğrulama (karar kuralı koşudan önce, 05.12)

Ego: "200 epoch doğrulama". `kopru_c1_vgg16like_niti`'nin 30. epoch durum.pt'si yeni klasöre kopyalanıp `--devam` ile 200'e sürdürülür
(aynı `--epoch 200` takvimi, RNG durumları kayıtlı → ep1–30 C1 ile aynı; ~55 dk tasarruf; C1 klasörüne dokunulmaz). Claude kararları:
- **m_u takvimi:** `--mu 2` ile mevcut takvim 2 → 1 (ep100) → 1 (ep150). Tez m_u 2'yi sabit tutuyor; ama float referansımız lr'yi ep100/ep150'de
  ×0,1 düşürüyor ve bütün 200 epoch'luk int koşularımız takvimli. Bedeli: m_u 1 bu ağda fazla küçük adım olabilir; o zaman ep100 sonrası düzleşir.
- Süre: ~110 s × 170 ≈ 5,2 saat.

Ölçüt: ep191–200 ortalama test T. Referans: float 83,96; bizim int8 74,29 ± 0,22 (2 tohum); sr_kesir 76,35.

| T (ep191–200) | Hüküm |
|---|---|
| ≥ 80,0 (açık ≤ 4) | NITI ayarları açığın büyük kısmını eğitim sonunda da kapatıyor; kalan açık NITI-tez'in VGG16 bedeline (3,47) yakın → Faz C2 (hangi satır) |
| 76,4 … 80,0 | Kısmi: bizim ayarlardan ≥ 2 iyi ama açık 4–7,5 → kazancın bir kısmı geç dönemde kayboluyor; Faz C2 + geç dönem teşhisi |
| < 76,4 | ep30 kazancı eğitim sonunda kayboluyor (sr_kesir düzeyinin altında) → ep30 vekili yanıltıcı; köprü bulgusu tezde kullanılmaz |
| ep100 sonrası test 5 epoch boyunca ep91–100 ortalamasından > 3 düşük | m_u 1 geçişi zararlı → koşu sürer, Ego'ya bildirilir; sabit m_u 2 ayrı koşu olarak önerilir |

Sınır: tek tohum (int8 200 epoch tohum farkı 0,43).

## Faz C2a: satır 3'ü RTL'ye geri çevir (karar kuralı koşudan önce, 06.12 00:40)

Ego: "ikinci koşuyu ve gerekli önlemlerini şimdiden al". Claude kararı: C2'nin ilk koşusu satır 3 (tek değişken). Gerekçe: satır 3 hem
Shao'nun gerektirdiği hem donanımda en pahalı satır (tek aşama = katmanın tamamını int32 tutmak); önce onun payını bilmek gerekiyor.
C1 ile tek fark `--grup 0` → `--grup 16` (16'lık grup LMS + ortak G, batch G = RTL kurulumu). Satır 5/6 NITI, kesirsiz, m_u 2 aynı.

```
python egit.py --ag vgg16like --mod int --epoch 200 --dur 30 --grup 16 --ae round --alt niti --guncelleme shao --mu 2 --cikti results/kopru_c2_grup16
```

Başlatma: `results/kopru_zincir_c2.sh`, C1-200 EXIT=0 ve T ≥ 76,4 ve disk ≥ 10 GB ise otomatik. Disk < 7 GB'ta epoch sınırında durur.
Ölçüt: ep25–30 test X. Referans: C1 (yalnız satır 3 farklı) 71,77; bizim ayarlar 62,91 / 65,17; tohum gürültüsü ~2,3.

| X (ep25–30) | Hüküm |
|---|---|
| ≥ 69,5 | Satır 3'ün payı tohum gürültüsü kadar → Shao'nun iki aşamalı SRU'su korunabilir; sonraki C2b: satır 6'yı Shao'ya geri (`--alt shao`) |
| 66,3 … 69,5 | Kısmi; 2. tohum ya da C2b ile birlikte değerlendirilir |
| < 66,3 | Satır 3 açığın çoğunu taşıyor → düzeltme Shao sapması olur (D maddesi + hoca); Ego'ya |
| ep10 < 30 | Kararsızlık (grup 16 + batch G + kesirsiz m_u 2) → Ego'ya |

Sınır: tek tohum, ep30 vekili. Süre: s/epoch bilinmiyor (`--grup 0` 110 s; grup 16 + görüntü G 275 s) → 30 epoch ≈ 1–2,3 saat.

## Faz C1-200 tohum 2 (06.12 00:40, C2a'nın arkasına)

Ego: "evet C2a'nın arkasına ekle". C1-200 ile aynı ayarlar + `--tohum 2`, sıfırdan 200 epoch (`results/kopru_c1_200_t2`).
Fark: tohum 1'in ep1–30'u C1'den `--devam` ile devralındı (veri sırası kesintisiz koşudan biraz farklı); tohum 2 kesintisiz.
Başlatma: `results/kopru_zincir_t2.sh`, yalnız C2a bittiyse ve disk ≥ 10 GB ise. Süre ~115 s × 200 ≈ 6,4 saat.
Ölçüt: T₂ (ep191–200); iki tohumun ortalaması ± yarı fark C1-200 kuralına (≥ 80 / 76,4–80 / < 76,4) uygulanır.

### Faz C1-200 sonucu (06.12, 01:46; EXIT=0)

| | test | eğitim |
|---|---|---|
| **C1-200 T (ep191–200)** | **84,17** | 97,70 |
| ep141–150 | 83,89 | 97,12 |
| ep91–100 (m_u 2) | 82,52 | |
| float `vgg16like_float200` ep191–200 | 83,96 | ~99,5 |
| bizim int8 (t200, 2 tohum) | 74,29 ± 0,22 | |

- **T = 84,17 ≥ 80 → kuralın ilk satırı:** NITI ayarları açığı eğitim sonunda da kapatıyor; int8 float'la aynı düzeyde (+0,21, tek tohum).
- m_u 2 → 1 (ep100) zarar vermedi: ep91–100 82,52 → ep101–200 hiç 79,5'in altına inmedi. Düşüş kuralı tetiklenmedi.
- Eğitim doğruluğu float'tan ~1,8 düşük, test aynı → int8'de daha az ezber.
- Sınır: tek tohum (tohum 2 kuyrukta); NITI modu RTL'den satır 3, 5, 6'da farklı → bu sayı donanımın doğruluğu değil.
- C2a 01:47'de otomatik başladı (ep1: test 27,53, 260 s/epoch → ~04:00 biter).

### Faz C2a sonucu (06.12, 04:00; EXIT=0)

| ep25–30 (30 epoch, tohum 1) | test | eğitim | s/epoch |
|---|---|---|---|
| **C2a: C1 + `--grup 16`** (`kopru_c2_grup16`) | **60,07** | 61,79 | ~263 |
| C1 (`--grup 0`, tek fark) | 71,77 | 73,73 | 110 |
| bizim ayarlar (t200 tohum 1 / 2) | 62,91 / 65,17 | 65,79 / 67,15 | ~275 |
| float | 70,43 | 72,80 | 38 |

- **[Geçici] X = 60,07 < 66,3 → kuralın üçüncü satırı:** satır 3 (16'lık grup LMS + ortak G) ep30'da büyük kayıp üretiyor
  (C1'den −11,7 ≈ tohum farkının 4,8 katı; bizim ayarların bile altında). (06.12 düzeltme: ilk yazımda "açığın tamamı" diyordu.) Satır 5/6'yı NITI'ye çekmek, satır 3 RTL'deyken kazanç vermedi.
- ep10 49,83 (C1 57,80); SAGLIK temiz, ölü görüntü %1,7. Test oynak (ep29 61,38 → ep30 57,68).
- Hüküm: düzeltme Shao sapması olur (satır 3 Shao'nun SRU yapısı) → D maddesi + hoca; Ego'ya. Donanım maliyeti büyük (tek aşama).
- `[Çıkarım]` Ara yollar (koşmadan önce Ego'ya): grup boyunu büyütmek (ör. `--grup 64/256`), LMS'siz yalnız ortak G'li iki aşama vb.
- Sınır: tek tohum, ep30 vekili; ama fark (11,7) tohum farkının (NITI modu 2,46; bkz. "Etiketler") ~5 katı.
- Tohum 2 (C1-200) 04:02'de otomatik başladı.

### Faz C1-200 tohum 2 sonucu (06.12, 10:31; EXIT=0)

| ep191–200 | test | eğitim | ep141–150 |
|---|---|---|---|
| tohum 1 (ep1–30 C1'den `--devam`) | 84,17 | 97,70 | 83,89 |
| tohum 2 (sıfırdan, kesintisiz) | 84,45 | 97,74 | 84,25 |
| **ortalama ± yarı fark** | **84,31 ± 0,14** | | |
| float `vgg16like_float200` (tek tohum) | 83,96 | | |
| bizim int8 (t200, 2 tohum) | 74,29 ± 0,22 | | |

- İki tohum uyumlu (fark 0,28; t200'deki 0,43'ten küçük) → **[Kesin; float tarafı tek tohum] kuralın ilk satırı:** NITI modu ayarlarıyla int8, vgg16like'ta float düzeyine ulaşıyor.
- Tohum 2'de m_u 1 geçişi de zarar vermedi (ep91–100 83,10 → ep131–140 84,53). SAGLIK alarm 0, ölü görüntü sonda %79,6 (tohum 1: %79,8).
- `--devam` kesintisi sonucu değiştirmedi (tohum 1 ve 2 aynı düzeyde).
- Sınır: float tek tohum; NITI modu RTL'den satır 3, 5, 6'da farklı ve C2a'ya göre satır 3 büyük kayıp üretiyor (geçici) → 84,31 donanımın doğruluğu değil, satır 3 düzeltilirse ulaşılabilecek tavan.

### Faz C2b′ (06.12; Ego onayı "evet hazırla, C2b′ koşusunu başlat")

- **Neden:** `--ae round` yalnız LMS aşamasını RoundShift yapıyor; GMS aşaması (Δ = G − l) her zaman Alg. 1 (`hizli_model.sru_katman`).
  Grup 0 ile grup 16'nın son ölçeği aynı (G = B(batch max) − hedef), fark yalnız iki aşamalı yuvarlama. Alg. 1 küçük Δ'da bozuk
  (Δ = 1 kesme; Δ = 2, `--alt niti`: 2 → 1, 3 → 0) `[Kod okuması]`. C2a = satır 3 + GMS'te Alg. 1.
- **Koşu:** C2a + yalnız `--gms_yuv round` (GMS aşaması RoundShift; a, e, g hepsi). 30 epoch, tohum 1, `results/kopru_c2b_gmsrtn`,
  başlatıcı `results/kopru_c2b_baslat.sh`. Bayrak kapalıyken kod yolu değişmedi; 5 kontrol betiği PASS, bayrağın öz-kontrolü PASS.
- **Karar kuralı (koşudan önce; X = ep25–30 test ort.; C1 71,77, C2a 60,07, tohum gürültüsü ~2,3):**
  - X ≥ 69,5 → C2a kaybı GMS'in Alg. 1'i → seçenek 2a (GMS'te RTN; küçük D + hoca).
  - X ≤ 62,4 → GMS yuvarlama modu sebep değil, kesrin LMS'te kaybı → seçenek 2b (koruma bitleri) ya da 3 (tek aşama).
  - Arada → ikisi birden; sıradaki ayrıştırma a/e ile g'yi ayırmak (Ego'ya).
  - ep10 < 30 → Ego'ya.
- Not: Δ = 0'da `round_shift` −128'i −127'ye kırpar (yalnız g'nin Alg. 1'li LMS'i −128 üretebilir); etkisi ihmal edilir `[Çıkarım]`.

### Faz C2b′ sonucu (06.12, 15:21; EXIT=0)

| ep25–30 (30 epoch, tohum 1) | test | eğitim | ep10 test | s/epoch |
|---|---|---|---|---|
| **C2b′: C2a + `--gms_yuv round`** (`kopru_c2b_gmsrtn`) | **61,70** | 64,16 | 51,65 | ~185 |
| C2a (GMS Alg. 1) | 60,07 | 61,79 | 49,83 | ~263 |
| C1 (grup 0) | 71,77 | 73,73 | 57,80 | 110 |

- **[Geçici] X = 61,70 ≤ 62,4 → kuralın ikinci satırı:** GMS'in yuvarlama modu açığın büyük kısmını açıklamıyor (+1,6, tohum farkı
  2,46 içinde → ≤ ~3 puanlık bir etki dışlanamaz). (06.12 düzeltme: ilk yazımda "sebep değil" diyordu.)
  Büyük kayıp iki aşamalı yapının kendisinde `[Çıkarım]`: LMS'te kesrin atılması (çift yuvarlama) → seçenek 2b (koruma bitleri) ya da 3 (tek aşama).
- SAGLIK temiz (alarm 0), ölü görüntü sonda %3,3. Test oynak (60,09–62,85).
- Sınır: tek tohum, ep30 vekili; a/e ile g ayrılmadı (kaybın hangi tensörde olduğu bilinmiyor).

### Faz C2c (06.12; Ego onayı "Evet, ayır")

- **Soru:** iki aşamanın kaybı a/e'de mi, g'de (WG, m_u 2) mi? Kayıp yalnız g'deyse koruma bitleri yalnız ağırlık güncelleme yolunda gerekir.
- **Koşu:** C1 + yalnız `--grup_g 16` (a/e tek aşama, g iki aşama, GMS Alg. 1 = C2a'daki g ile aynı). 30 epoch, tohum 1,
  `results/kopru_c2c_grupg16`, başlatıcı `results/kopru_c2c_baslat.sh`. `--grup_g` yalnız g yolunu değiştiriyor (öz-kontrol PASS);
  bayrak kapalıyken 5 kontrol betiği PASS.
- **Karar kuralı (koşudan önce; X = ep25–30 test ort.; C1 71,77, C2a 60,07, C2b′ 61,70, gürültü ~2,3):**
  - X ≤ 62,4 → kayıp g'de → 2b yalnız WG yolunda (Ego + hoca).
  - X ≥ 69,5 → g sebep değil, kayıp a/e'de → 2b veri tamponunda ya da 3.
  - Arada → ikisi birden.
  - ep10 < 30 → Ego'ya.

### Faz C2c sonucu (06.12, 16:45; EXIT=0)

| ep25–30 (30 epoch, tohum 1) | test | eğitim | ep10 test |
|---|---|---|---|
| **C2c: a/e tek aşama, g iki aşama** (`kopru_c2c_grupg16`) | **58,07** | 61,12 | 49,84 |
| C2a: hepsi iki aşama (GMS Alg. 1) | 60,07 | 61,79 | 49,83 |
| C2b′: hepsi iki aşama (GMS RTN) | 61,70 | 64,16 | 51,65 |
| C1: hepsi tek aşama | 71,77 | 73,73 | 57,80 |

- **[Geçici] X = 58,07 ≤ 62,4 → kuralın ilk satırı: büyük kayıp g'de.** g'nin (WG, m_u 2) iki aşaması tek başına C1'e göre −13,7 üretiyor.
  a/e'yi tek aşamaya almak ölçülebilir kazanç vermedi (C2a ile fark −2,0, tohum farkı içinde) → a/e'nin iki aşamasında (RTL'deki hâli)
  büyük (> ~5) kayıp görülmedi; küçük bir etki dışlanamaz. (06.12 düzeltme: ilk yazımda "açığın tamamı g'de", "a/e maliyetsiz" diyordu.)
- SAGLIK temiz, alarm 0, 121 s/epoch.
- `[Çıkarım]` Mekanizma: g'de LMS hedefi m_u = 2 → her grup 2 bite iner, kesir atılır; GMS'in Δ kaydırması küçük grupları sıfırlar.
  a/e'de LMS 7 bit tutuyor, aynı çift yuvarlama zararsız. → Ucuz aday (C2d): g'nin LMS hedefi 7, GMS kaydırması Δ + (7 − m_u),
  yani m_u'ya tek yuvarlamada GMS'te inilir. 8 bitlik GRAD kelimesinde yer zaten var (bugün yalnız m_u bit dolu) → BRAM değişmez;
  RTL'de SRU'nun WG hedefi ve GMS kaydırma miktarı değişir. Ölçülmedi; D maddesi + hoca gerekir (SRU-a8: Δ = G − l).
- Sınır: tek tohum, ep30 vekili.

### Faz C2d (06.12; Ego onayı "Evet, C2d'yi koş")

- **Koşu:** C2a + yalnız `--g_lms 7` (g'nin LMS hedefi 7 bit; GMS kaydırması G − l₇, yani m_u'ya GMS'te Alg. 1 ile tek seferde inilir;
  a/e RTL'deki gibi iki aşama). 30 epoch, tohum 1, `results/kopru_c2d_glms7`, başlatıcı `results/kopru_c2d_baslat.sh`.
  Öz-kontrol PASS (elle hesapla bit bit aynı; G değişmiyor); bayrak kapalıyken 5 kontrol betiği PASS.
  Sentetik tensörde (m_u 2) sıfır oranı: tek aşama 0,893 / iki aşama 0,933 / C2d 0,910 → C2d arada `[Ölçüldü, sentetik]`.
- **Karar kuralı (koşudan önce; X = ep25–30 test ort.; C1 71,77, C2a 60,07, C2c 58,07, gürültü ~2,3):**
  - X ≥ 69,5 → düzeltme çalışıyor: RTL'de BRAM'siz yol (SRU WG hedefi + GMS kaydırması) → D maddesi + hoca; Ego'ya.
  - X ≤ 62,4 → çalışmıyor; kesir 7 bitte de yetmiyor → tek aşama (g için) ya da koruma bitleri; Ego'ya.
  - Arada → kısmi; Ego'ya.
  - ep10 < 30 → Ego'ya.

### Faz C2d sonucu (06.12, 19:58; EXIT=0)

| ep25–30 (30 epoch, tohum 1) | test | eğitim | ep10 test | s/epoch |
|---|---|---|---|---|
| **C2d: C2a + `--g_lms 7`** (`kopru_c2d_glms7`) | **71,82** | 73,38 | 56,16 | ~303 (259 → 343, sona doğru yavaşladı) |
| C2a: hepsi iki aşama (g LMS hedefi m_u) | 60,07 | 61,79 | 49,83 | ~263 |
| C2c: a/e tek, g iki aşama | 58,07 | 61,12 | 49,84 | 121 |
| C1 tohum 1 / tohum 2: hepsi tek aşama | 71,77 / 74,23 | 73,73 / — | 57,80 / — | 110 |

- **[Geçici] X = 71,82 ≥ 69,5 → kuralın ilk satırı: düzeltme çalışıyor.** C2a'ya göre +11,75 (tohum farkının ~4,8 katı);
  C1 tohum 1 ile aynı (+0,05), C1'in iki tohumunun aralığında (71,77–74,23).
- SAGLIK 30 epoch temiz (alarm 0), ölü kanal %0, ölü görüntü sonda %12,6. Test oynak (69,08–73,64).
- Hüküm (kurala göre): RTL'de BRAM'siz yol (SRU'nun WG LMS hedefi 7 + GMS kaydırması G − l₇) → D maddesi + hoca; Ego'ya. Onay olmadan RTL/golden değişmez.
- Sınırlar:
  - Tek tohum. C2d ile C1 arasındaki ≤ ~2,5 puanlık bir fark bu ölçümle görülemez.
  - ep30 vekili: 200 epoch'taki düzeyi (C1-200: 84,31) ve m_u 2 → 1 geçişini (ep100) ölçmedi.
  - C2d hâlâ RTL değil: satır 5 (`--ae round`) ve 6 (`--alt niti`) NITI modunda. RTL'de ikisi Shao.

## Etiketler ve gürültü tabanı (06.12, C2d sonrası; Ego: "C2d'den sonra")

- **Kesin:** ≥ 2 tohum, aynı ölçü, iki tohum uyumlu. **Geçici:** tek tohum. Fark tohum farkından küçükse hüküm verilmez, yalnız "dışlanamaz" denir.
- **Gürültü tabanı (C2 serisi için):** NITI modu (C1 ayarları), ep25–30 test, tohum 1 71,77 / tohum 2 74,23 → **2,46** (n = 2, kaba tahmin;
  `kopru_c1_200`, `kopru_c1_200_t2`). Karar kurallarında koşudan önce kullanılan "~2,3" başka rejimden ödünçtü: bizim ayarların
  (t200, 62,91 / 65,17) farkı. Kurallar koşudan önce yazıldığı için değiştirilmedi; eşikler iki taban arasındaki farka duyarlı değil.

| Sonuç | Etiket | Sağlam olan | Hüküm verilemeyen |
|---|---|---|---|
| C1-200: NITI modu int8 ≈ float (84,31 ± 0,14 vs 83,96) | Kesin (int 2 tohum; float tek) | int8 bu ayarlarla float düzeyinde | — |
| C2a: satır 3 → 60,07 | Geçici | C1'e göre büyük kayıp (−11,7) | Kaybın tam miktarı |
| C2b′: GMS RTN → 61,70 | Geçici | GMS modu büyük kaybı açıklamıyor | ≤ ~3 puanlık GMS etkisi |
| C2c: yalnız g iki aşama → 58,07 | Geçici | g'nin iki aşaması tek başına büyük kayıp (−13,7) | a/e iki aşamasının küçük etkisi |
| C2d: g LMS 7 → 71,82 / 68,79 (2 tohum) | Belirsiz (kuralın ara satırı; bkz. "C2d tohum 2 sonucu") | İki tohum da C2a'nın çok üstünde (+11,75 / +8,7) | C1'e kalan fark (ort. −2,7); 200 epoch düzeyi |
| C2e: C2d + satır 5/6 Shao → öğrenmiyor (ep10 27,24, ep18'de SAGLIK DUR) | Geçici | RTL ayarlarıyla (satır 5/6 Shao) bu yol öğrenmiyor | Satır 5 mi 6 mı; tek tohum |
| C2f: C2d + yalnız satır 6 Shao → öğrenmiyor (ep10 31,44, ep12'de SAGLIK DUR) | Geçici | Shao alt yarısı tek başına bu rejimi bozuyor | Satır 5'in payı; g mi a/e GMS mi; tek tohum |

### Faz C2d tohum 2 (06.12; Ego onayı "C2d tohum 2")

- **Koşu:** C2d ile birebir aynı, yalnız `--tohum 2`. 30 epoch, `results/kopru_c2d_glms7_t2`, başlatıcı `results/kopru_c2d_t2_baslat.sh`.
  Karşılaştırma: C1 tohum 2 (`kopru_c1_200_t2`, aynı `--tohum 2`, aynı 200 epoch takvimi) ep25–30 74,23.
- **Karar kuralı (koşudan önce; Y = ep25–30 test ort.; C2d tohum 1 71,82; C1 71,77 / 74,23, ort. 73,00; taban 2,46):**
  - Y ≥ 69,5 → **C2d kesinleşir** (iki tohum C2a'nın çok üstünde). Rapor: iki tohum ortalaması C1'in iki tohum ortalamasıyla (73,00) yan yana.
    Sonraki adım Ego'ya: D maddesi taslağı + hoca, ya da satır 5/6 Shao ile RTL'ye yakın koşu.
  - Y ≤ 62,4 → tohum 1 şanstı, C2d geçersiz; Ego'ya.
  - Arada → belirsiz (tohumlar arası fark büyük); Ego'ya.
  - ep10 < 30 → Ego'ya.

### Faz C2d tohum 2 sonucu (06.12, 22:59; EXIT=0)

| ep25–30 (30 epoch) | tohum 1 | tohum 2 | ort. ± yarı fark | ep10 (t1 / t2) |
|---|---|---|---|---|
| **C2d** (g LMS 7) | 71,82 | **68,79** | 70,31 ± 1,52 | 56,16 / 53,11 |
| C1 (hepsi tek aşama) | 71,77 | 74,23 | 73,00 ± 1,23 | 57,80 / — |
| C2a (hepsi iki aşama, g LMS m_u) | 60,07 | — | — | 49,83 / — |

- **Y = 68,79 → 62,4 < Y < 69,5 → kuralın ara satırı: belirsiz; Ego'ya.** Eşiğin 0,71 altında. Eşik koşudan önce yazıldı, kaydırılmadı.
- Sağlam olan: iki tohumda da C2d, C2a'nın çok üstünde (+11,75 / +8,7; taban 2,46) → g'nin LMS hedefini 7 yapmak kaybın büyük kısmını geri getiriyor.
- Hüküm verilemeyen: C1'e kalan fark. Ortalamalar arası −2,7; eşli farklar +0,05 (tohum 1) ve −5,44 (tohum 2), yani dağınık.
  Kaba geri kazanım ≈ %79 (açık 73,00 − 60,07 = 12,93'ün 10,24'ü) `[Çıkarım; C2a tek tohum]`. "Tamamen kapattı" denemez.
- SAGLIK 30 epoch temiz (alarm 0), ölü görüntü sonda %9,9. 23. epoch 469 s (aykırı), ortalama ~300 s.
- Sınırlar: n = 2; ep30 vekili; satır 5/6 hâlâ NITI modunda.

### Faz C2e: C2d + satır 5/6 Shao (06.12; Ego onayı "Satır 5/6 Shao koşusu")

- **Soru:** RTL'deki ayarlarla (satır 3, 5, 6 Shao) g düzeltmesi hâlâ çalışıyor mu? NITI modu RTL'den yalnız satır 3, 5, 6'da farklıydı
  (satır 4 ve 8 teşhis ayarı, RTL'de batch G ve kesirsiz; satır 7 m_u 2 belirsiz). C2e'de geriye tek sapma kalıyor: g'nin LMS hedefi 7.
- **Koşu:** C2d + `--ae alg1 --alt shao` (a/e LMS ve GMS Alg. 1, g Shao alt yarısı = RTL, D33/D24). 30 epoch, tohum 1,
  `results/kopru_c2e_glms7_shao56`, başlatıcı `results/kopru_c2e_baslat.sh`. Yeni kod yok (bayraklar varsayılan değerlerinde).
- **Karar kuralı (koşudan önce; X = ep25–30 test ort.; C2d 71,82 / 68,79, ort. 70,31; taban 2,46):**
  - X ≥ 67,9 (C2d ort. − bir taban) → satır 5/6'yı Shao'ya almak C2d'yi bozmuyor → RTL'ye yakın yol C2d düzeyinde; Ego'ya (D taslağı + hoca).
  - X ≤ 62,4 → satır 5 ve/veya 6 büyük kayıp → sıradaki ayrıştırma: yalnız `--ae alg1` ya da yalnız `--alt shao`; Ego'ya.
  - Arada → kısmi; Ego'ya.
  - ep10 < 30 → Ego'ya.
- Risk: tek tohum; satır 5 ile 6 birlikte değişiyor, kayıp çıkarsa hangisi olduğu bu koşuyla ayrılamaz.
  Önceki ölçüm: e için RTN, dW kosinüsünü 0,43 → 0,996 yaptı (24.11) → satır 5'in kayıp vermesi olası `[Çıkarım]`.

### Faz C2e sonucu (07.12, 01:02; SAGLIK DUR, epoch 18'de durdu)

| Koşu | ep10 test | ep18 eğitim / test | durum |
|---|---|---|---|
| **C2e: C2d + satır 5/6 Shao** (`kopru_c2e_glms7_shao56`) | **27,24** | 31,77 / 34,55 | ep17–18 ALARM (k8 ölü kanal %12–13) → SAGLIK DUR |
| C2d tohum 1 / 2 (satır 5/6 NITI) | 56,16 / 53,11 | — | 30 epoch temiz |

- **[Geçici] ep10 = 27,24 < 30 → kuralın son satırı: Ego'ya.** X (ep25–30) ölçülemedi.
- Ağ öğrenmiyor: eğitim doğruluğu epoch 7'den itibaren ~%32'de düz (30,6 → 31,8), test 28–35 arasında oynuyor.
  Sonra k8'de ölü kanal %12–13 → art arda 2 alarm → koşu kendini durdurdu (`durum.pt` 18. epoch).
- Satır 5 ile 6 birlikte değişti, hangisinin sebep olduğu bu koşuyla ayrılamaz. Önceki kanıt satır 5'i gösteriyor `[Çıkarım]`:
  e için Alg. 1 → RTN, dW kosinüsünü 0,43 → 0,996 yaptı (24.11); bizim t200 de bu yüzden `--ae round` ile koşuyordu.
- Hüküm verilemeyen: satır 6'nın (Shao alt yarısı) payı; tek tohum.
- Not: bekçi `SAGLIK DUR`'u `.out`'ta arıyordu, satır `.log`'a yazılmış → durmayı "BITTI" olarak bildirdi. Bekçi düzeltildi (`.log`'a da bakıyor).

### Faz C2f: C2d + yalnız satır 6 Shao (07.12; Ego onayı "Yalnız satır 6 Shao")

- **Koşu:** C2d + `--alt shao`, `--ae round` kalır. 30 epoch, tohum 1, `results/kopru_c2f_glms7_shao6`, başlatıcı `results/kopru_c2f_baslat.sh`. Yeni kod yok.
- **Kod okuması `[Kod okuması]`:** `ALT_YARI` globaldir; Alg. 1'in her çağrısını etkiler: g'nin LMS ve GMS'i, a/e'nin GMS'i (GMS her zaman Alg. 1).
  `--ae` yalnız a/e'nin LMS aşamasını seçer. → C2f ile C2e arasındaki tek fark a/e LMS yuvarlaması (RTN / Alg. 1).
  C2f, RTL'den yalnız iki yerde sapar: a/e LMS RTN ve g LMS hedefi 7.
- **Karar kuralı (koşudan önce; X = ep25–30 test ort.; C2d 71,82 / 68,79, ort. 70,31; taban 2,46):**
  - X ≥ 67,9 → Shao alt yarısı C2d'yi bozmuyor → C2e'nin çöküşü a/e LMS Alg. 1'de (satır 5) → donanım adayı: a/e LMS RTN + g LMS 7 → D + hoca; Ego'ya.
  - X ≤ 62,4 → Shao alt yarısı tek başına büyük kayıp (satır 5'in payı bilinmiyor); Ego'ya.
  - Arada → ikisinin de payı var; Ego'ya.
  - ep10 < 30 → Ego'ya.

### Faz C2f sonucu (07.12, 02:06; SAGLIK DUR, epoch 12'de durdu)

| Koşu | ep10 test | son eğitim / test | durum |
|---|---|---|---|
| **C2f: C2d + yalnız satır 6 Shao** (`kopru_c2f_glms7_shao6`) | **31,44** | ep12: 28,98 / 31,33 | ep11–12 ALARM (k11 ölü kanal %11–12) → SAGLIK DUR |
| C2e: C2d + satır 5/6 Shao | 27,24 | ep18: 31,77 / 34,55 | ep17–18 ALARM → SAGLIK DUR |
| C2d tohum 1 / 2 (satır 5/6 NITI) | 56,16 / 53,11 | — | 30 epoch temiz |

- **[Geçici] Kural dışı durum:** koşu ep12'de durdu, X ölçülemedi; ep10 31,44 (eşik 30'un hemen üstü). Ölçülen kısım açıkça
  "X ≤ 62,4" dalında: eğitim doğruluğu ~%29'da düz. → Ego'ya.
- **Hüküm [Geçici]:** Shao alt yarısı (`--alt shao`) tek başına bu rejimi (grup 16 + g LMS 7 + kesirsiz + m_u 2) öğrenemez hâle getiriyor.
  C2e'nin çöküşünü açıklamak için satır 5 gerekmiyor.
- **Önceki çıkarımım yanlıştı:** C2e sonrası "önceki kanıt satır 5'i gösteriyor" demiştim; C2f bunu desteklemiyor. Satır 5'in (a/e LMS Alg. 1) payı hâlâ ölçülmedi.
- `[Çıkarım]` Mekanizma adayı: Shao alt yarısı sıfıra doğru −0,26…−0,38 LSB sapma (D24). m_u 2'de g ±1–2 LSB'lik değerler → sapma güncellemeyi
  sistematik küçültüyor; kesir biti yok → kayıp birikmiyor. t200 (m_u 5 + kesir 4) aynı alt yarıyla öğreniyordu; 24.11'de kesirsiz m_u 2 + Alg. 1 g ~%41'de düzleşmişti.
  `ALT_YARI` a/e GMS'ini de değiştiriyor → kaybın g'de mi a/e GMS'inde mi olduğu ayrılmadı.
- Donanım açısından `[Çıkarım]`: NITI alt yarısı = Alg. 1 alt maskesinin h + 1 yerine h bit olması (`hizli_model.sru_yuvarla`, satır 63).
  Ucuz değişiklik, ama Shao'nun metninden sapma → D maddesi + hoca.

### Faz C2g: C2d + yalnız satır 5 Shao (07.12; Ego onayı "Yalnız satır 5 Shao")

- **Koşu:** C2d + `--ae alg1` (a/e LMS Alg. 1 = RTL, D33), `--alt niti` kalır. C2d'den tek fark bu. 30 epoch, tohum 1,
  `results/kopru_c2g_glms7_shao5`, başlatıcı `results/kopru_c2g_baslat.sh`. Yeni kod yok.
- **Karar kuralı (koşudan önce; X = ep25–30 test ort.; C2d 71,82 / 68,79, ort. 70,31; taban 2,46):**
  - X ≥ 67,9 → a/e LMS Alg. 1 C2d'yi bozmuyor → donanım adayı: RTL + iki sapma (g LMS hedefi 7, NITI alt yarısı) → D + hoca; Ego'ya.
  - X ≤ 62,4 → satır 5 de büyük kayıp → üçüncü sapma gerekir (a/e LMS RTN); Ego'ya.
  - Arada → kısmi; Ego'ya.
  - ep10 < 30 → Ego'ya.
  - (C2f'ten ders, koşudan önce eklendi) SAGLIK DUR ile erken durursa ve eğitim doğruluğu düzse → "X ≤ 62,4" dalı sayılır; Ego'ya.

### Eleştiri sonrası kontroller (07.12, 02:26; C2g sürerken, GPU'suz)

- **Bekçi hatasının geriye dönük taraması:** `results/` altındaki bütün `.log`/`.out` dosyalarında `SAGLIK DUR` yalnız C2e ve C2f'te var.
  Raporlanan bütün köprü koşuları (C1, C1-200 ×2, Faz B ×4, C2a, C2b′, C2c, C2d ×2) son epoch'a ulaşmış, ALARM 0, ep25–30 satırı 6/6.
  Ayrıca ep25–30 ortalaması 6 satır gerektirdiği için kesilmiş bir koşu tabloya sayı veremezdi (C2e'de awk sıfıra bölme verdi).
  → Tablodaki sayılar kesilmiş koşulardan gelmiyor `[Ölçüldü]`. Tek `--devam`: C1-200 tohum 1 (önceden belgeli).
- **Ölü kanal zamanlaması (SAGLIK satırlarından) `[Ölçüldü]`:**

  | epoch | C2d ölü / değişen min | C2f ölü / değişen min | C2e ölü / değişen min |
  |---|---|---|---|
  | 1 | %0 / %34,8 | %2 / %29,0 | %0 / %29,5 |
  | 4 | %0 / %34,9 | %6 / %17,0 | %3 / %25,6 |
  | 7 | %0 / %35,2 | %7 / %10,5 | %6 / %24,5 |
  | 10 | %0 / %36,0 | %10 / %8,6 | %4 / %16,0 |
  | son | %1 (ep12) / %36,1 | %12 (ep12) / %7,4 | %13 (ep18) / %10,3 |

  Alarm geç (ep11 / ep17) çalıyor ama ölü kanal artışı ve "değişen" oranının düşüşü ep2–4'te, düzleşmeyle birlikte başlıyor.
  → "Ölü kanal sonuç, sebep değil" bu loglardan çıkmıyor; ikisi aynı anda başlıyor. Ayrılmadı.
  "Değişen" oranının düşmesi (C2d'de sabit ~%35) güncellemelerin küçüldüğü hikâyesiyle uyumlu, ama korelasyon; nedensellik testi değil `[Çıkarım]`.
- **Satır 6 bileşik faktör:** C2e/C2f/C2g tablolarındaki "satır 6" = Alg. 1 alt yarısı, `ALT_YARI` global → g'nin LMS + GMS'i ve a/e'nin GMS'i birlikte.
  "Satır 6 tek başına bozuyor" = "Shao alt yarısı (g + a/e GMS) bozuyor"; g mi a/e GMS mi ayrılmadı.
- **ep10 < 30 eşiği:** "hiç öğrenmiyor" için konmuştu; düzleşmiş C2f (31,44) eşiği geçti → bu rejimde ayırt edici değil.
  Sonraki koşuların kuralına: "ep10 < referansın ep10'u − 10 (C2d için < 45) ya da eğitim doğruluğu ep5–10 arasında < +3 puan → Ego'ya".
  C2g'nin kuralına koşu ep1'deyken (02:26) bilgi amaçlı eklenir; karar dalları değişmez (hepsi zaten Ego'ya).
- "Değişen" sütununun tanımı (`egit.py:193`, `:251`): katman başına epoch içinde değişen ağırlık oranı, katmanlar üzerinden en küçüğü `[Kod okuması]`.

### Faz C2h: C2f + kesir 4, mekanizma yanlışlama testi (07.12; Ego onayı "Evet, C2g'den sonra")

- **Soru:** C2f'in çöküşü "Shao alt yarısının sıfıra doğru sapması × m_u 2 × kesir yok → güncellemeler küçülüp kayboluyor" hikâyesiyle mi açıklanıyor?
  Hikâye doğruysa ağırlığa kesir biti eklemek küçük güncellemeleri biriktirir → ağ öğrenmeli.
- **Koşu:** C2f + `--guncelleme kesir --kesir 4` (t200'deki gibi). 30 epoch, tohum 1, `results/kopru_c2h_shao6_kesir4`,
  başlatıcı `results/kopru_c2h_baslat.sh`. Zincir: C2g bitip süreci kapanınca otomatik başlar (`results/kopru_zincir_c2h.sh`). Yeni kod yok.
- **Karar kuralı (koşudan önce; X = ep25–30 test ort.; C2d 70,31 ort., C2f ep10 31,44 ve düz):**
  - X ≥ 62,4 ve düzleşme yok → hikâye desteklenir (dolaylı): kesir, alt yarı sapmasının zararını telafi ediyor. Ego'ya.
  - Düzleşir (ep10 < 45 ya da ep5–10 eğitim < +3 puan ya da SAGLIK DUR) → güncelleme küçülmesi hikâyesi yetmiyor; mekanizma bilinmiyor. Ego'ya.
  - Arada → kısmi. Ego'ya.
- Sınırlar: kesir g'nin yuvarlamasını değil ağırlık güncellemesini değiştirir → öğrenirse hikâye desteklenir ama tek açıklama olduğu kanıtlanmaz.
  Kontrol koşusu yok (C2d + kesir 4): kesir her durumda yardım ediyorsa ayrılamaz. Tek tohum. kesir + g LMS 7 + m_u 2 birleşimi ilk kez koşuyor.

### İddianın kapsamı ve ep1 kanıtı (07.12, ikinci eleştiri sonrası)

- **Kapsam:** C2d ↔ C2f yalnız şunu gösteriyor: Shao alt yarısı **bu yapılandırmayla** (grup 16, g LMS 7, m_u 2, kesirsiz) uyumsuz.
  "Shao'nun alt yarısı eğitimi bozuyor" denemez: t200 (m_u 5 + kesir 4, aynı alt yarı) öğreniyordu (t200 başka ayarlarda da farklı: görüntü G, g LMS m_u).
  D maddesine ve hocaya giden cümle bu dar hâl olmalı.
- **C2h'nin asıl değeri:** hangi sapmanın gerektiğini seçmek. Kesir biti de RTL'de yok (satır 8, teşhis; ağırlık belleği genişler).
  C2h öğrenirse iki aday olur: (a) NITI alt yarısı, kesirsiz; (b) Shao alt yarısı + kesir biti. İkisi de D maddesi.
- **ep1 kanıtı `[Ölçüldü]`:** ep1 ölü kanal %2, Shao alt yarısının izi değil: C2g'de de %2 (NITI alt yarısı), C2e'de %0 (Shao alt yarısı).
  Ayırt eden ep1 "değişen" oranı: Shao alt yarılı C2e/C2f %29,5 / %29,0; NITI alt yarılı C2d/C2g %34,8 / %37,9.
  Tek tohum, 4 koşu → korelasyon.
- **"Değişen" tanımı `[Kod okuması]`, `egit.py:239`:** epoch başındaki kopyaya (`W0`, satır 221) göre int8 ağırlığı değişen oranı, katman başına; SAGLIK satırı en küçüğünü yazar.
  Kesirli koşuda (C2h) yalnız int8 kısmındaki değişimi sayar, kesir bitlerini görmez.

### Faz C2g sonucu (07.12, ~02:45; SAGLIK DUR, epoch 5'te durdu)

| epoch | eğitim | test | SAGLIK |
|---|---|---|---|
| 1–2 | 23,95 → 28,57 | 29,30 → 27,81 | temiz |
| 3–4 | 24,81 → 19,33 | 22,30 → 19,67 | ep4 ALARM (k11 ölü %32, k13 %12) |
| 5 | 19,91 | 23,14 | ALARM (k13 ölü %48, değişen min %6,1) → SAGLIK DUR |

- **[Geçici] Kuralın son satırı (SAGLIK DUR, eğitim düşüyor) → "X ≤ 62,4" dalı:** a/e LMS Alg. 1 (satır 5) bu yapılandırmada çöküş veriyor;
  C2f'teki düzleşmeden de kötü (eğitim ep2'den sonra geriliyor). → Bu yapılandırmada üçüncü sapma gerekir (a/e LMS RTN). Ego'ya.
- Sonuç tablosu (bu yapılandırma: grup 16, g LMS 7, m_u 2, kesirsiz; hepsi tek tohum hariç C2d):
  satır 5/6 NITI (C2d) öğreniyor; yalnız 6 Shao (C2f) düzleşiyor; yalnız 5 Shao (C2g) çöküyor; ikisi Shao (C2e) düzleşiyor.
- `[Çıkarım]` C2e'nin C2g'den iyi olması tuhaf (iki kötü ayar birlikte daha az kötü); tek tohum, ayrıntıya girilmedi.

## Gece karar ağacı (07.12, 03:05; Ego onayı "tamam … 3-4 saatlik daha iş kurgulayabilirsin"; C2h sonucu görülmeden yazıldı)

**Amaç:** RTL'den en az sapmayla öğrenen yapılandırmayı bulmak. Bugünkü tek aday C2d: 3 sapma (g LMS 7, a/e LMS RTN, NITI alt yarısı).
İki serbest düğme: kesir biti (RTL'de yok → sapma, ağırlık belleği genişler) ve m_u (Shao vermiyor; D102 VGG16-like için 3 seçmişti → sapma değil).

**Ortak tanım (her koşu için, koşudan önce):**
- **Öğrenir (Ö):** 30 epoch tamam, SAGLIK DUR yok, ep5 → ep10 eğitim artışı ≥ +3 puan, X (ep25–30 test) ≥ 62,4.
- **Öğrenmez (Ö̸):** yukarıdakilerden biri tutmuyor (SAGLIK DUR, düzleşme, X < 62,4).
- **Kod hatası (Traceback):** bütün zincir durur, rapor yazılır, kod düzeltilmez.

**Koşular (hepsi 30 epoch, tohum 1 aksi yazmıyorsa; başlatıcılar `results/` altında, komut farkı diff ile doğrulandı):**

| Ad | Tanım | Komşusundan tek farkı | Ö olursa anlamı `[Çıkarım]` |
|---|---|---|---|
| C2i | C2e + kesir 4 | C2h + `--ae alg1` | Kesir satır 5'i de kurtarıyor → aday: 2 sapma (g LMS 7, kesir biti) |
| C2i t2 | C2i, tohum 2 | `--tohum 2` | 2 sapmalı aday iki tohumla |
| C2j | C2f + m_u 3 | C2f + `--mu 3` | Shao alt yarısı m_u 3'te çalışıyor → aday: 2 sapma (g LMS 7, a/e LMS RTN), kesirsiz |
| C2k | C2e + m_u 3 | C2j + `--ae alg1` | m_u 3'te satır 5 de çalışıyor → aday: 1 sapma (g LMS 7) |

**Ağaç:**
- Slot 2 (C2h'den sonra, ~05:25 → ~08:00): C2h Ö → **C2i**; C2h Ö̸ → **C2j**.
- Slot 3 (~08:05 → ~10:40): C2i Ö → **C2i t2**; C2i Ö̸ → **C2j**; C2j Ö → **C2k**; C2j Ö̸ → dur.
- Sınırlar: 10:45'ten sonra yeni koşu başlamaz; önceki süreç kapanmadan ve disk ≥ 10 GB olmadan başlamaz; en fazla 2 koşu (slot 2, 3).
- Hiçbiri D maddesi, RTL/golden değişikliği, commit ya da push içermez. Sonuçlar [Geçici] etiketiyle buraya ve hafızaya yazılır; sabah "Sabah özeti" bölümü.
- Bilinen sınırlar: hepsi tek tohum (C2i t2 hariç); m_u 3 koşuları C2d (m_u 2) ile tek değişkenle kıyaslanamaz, yalnız C2f/C2e ile;
  kesir + Alg. 1 ve m_u 3 + g LMS 7 birleşimleri ilk kez koşuyor.

## Gece karar ağacı — REVİZE (07.12, 03:20; Ego onayı "onaylıyorum" + ara sonuç kuralı; önceki ağacın yerine geçer, önceki silinmedi)

Neden revize: donanım maliyeti asimetrisi (kesir biti ağırlık deposunu ~1,5× büyütür `[Çıkarım]`; m_u RTL'de zaten takvimle değişen bir değer,
ek depolama yok `[Çıkarım; RTL'de doğrulanmadı]`). İkisi de çalışırsa ucuz olanı bilmek daha değerli → m_u koşusu koşulsuz öne alındı.
Revize anında C2h epoch 4'teydi; yalnız ep1 değerleri görülmüştü (ep2–4'e bakılmadı).

**Üç kategori (ağaç kararları için, her koşuya aynı; X = ep25–30 test ort.; C2d ort. 70,31, taban 2,46):**
- **Ö (öğrenir):** 30 epoch tamam, SAGLIK DUR yok, ep5 → ep10 eğitim ≥ +3 puan, ep10 test ≥ 45, **X ≥ 67,9** (C2d ort. − bir taban).
- **Ö̸ (öğrenmez):** SAGLIK DUR, ya da ep5 → ep10 eğitim < +3, ya da ep10 test < 45, ya da X < 62,4.
- **Ara:** ikisine de girmeyen her şey (ör. 30 epoch temiz ama 62,4 ≤ X < 67,9).
- **Kod hatası (Traceback):** zincir durur.

| Slot | Koşul | Ne yaparım |
|---|---|---|
| 2 (~05:25 → ~08:00) | C2h ne çıkarsa çıksın (kod hatası hariç) | **C2j** = C2f + m_u 3 |
| 3 (~08:05 → ~10:40) | C2j Ö | **C2k** = C2e + m_u 3 |
| 3 | C2j Ö̸ **ve** C2h Ö | **C2i** = C2e + kesir 4 |
| 3 | C2j Ö̸ ve C2h Ö̸ | Dur |
| — | **Herhangi bir koşu Ara** (C2h ya da C2j) slot 3 kararını etkiliyorsa | **Hiçbir şey başlatma**; [Geçici] yaz, karar sabaha. (C2h Ara ise slot 2'deki C2j yine koşar; slot 3'te C2i dalı kapanır.) |
| — | Kod hatası ya da disk < 10 GB ya da saat > 10:45 | Dur |

- C2i tohum 2 bu gece yok.
- C2h'nin kendi yorum kuralı (yukarıda, "Faz C2h") değişmedi; bu üç kategori yalnız ağacın hangi koşuyu başlatacağını belirler.
- **Gündüz listesine (geceye değil):** eksik hücreler C2d + m_u 3 (NITI alt yarısı, m_u 3) ve C2d + kesir 4 (NITI alt yarısı, kesir 4) →
  "Shao alt yarısının maliyeti" gibi nicel bir cümle için gerekli. RTL'de m_u'nun nasıl ayarlandığı (çalışma anı mı, parametre mi) ve kesirin BRAM maliyeti hesaplanacak.
  D102 "açık" durumda → m_u 3 seçilirse karar kaydı gerekir ("Shao vermiyor, şunu seçtik çünkü…").
- Hocaya giden cümlenin biçimi: "Shao metnine aykırı sapma(lar) + Shao'nun vermediği parametre seçimi (m_u)"; "tek sapma" denmez.

### Faz C2h sonucu (07.12, 04:57; 30 epoch tamam, SAGLIK DUR yok)

| epoch | eğitim | test | SAGLIK |
|---|---|---|---|
| 1 | 17,09 | 24,10 | temiz (ölü max %4, değişen min %7,3) |
| 5 | 28,00 | 28,80 | temiz (%2, %5,0) |
| 10 | 27,61 | 29,08 | temiz (%6, %4,4) |
| 20 | 25,93 | 27,28 | temiz (%3, %4,0) |
| 25–30 ort. | 25,59 | **24,54** | temiz, hiç ALARM yok (max ölü %7) |

- **[Geçici] Kendi kuralı → "düzleşir" dalı:** ep5→10 eğitim −0,39 (< +3), ep10 test 29,08 (< 45). Eğitim ep7'den sonra yavaşça geriliyor.
  → Kesir 4 bu yapılandırmada Shao alt yarısının zararını telafi etmiyor; "güncelleme küçülmesi" hikâyesi yetmiyor, mekanizma bilinmiyor. Ego'ya.
- **Ağaç kategorisi: Ö̸** (ep5→10 < +3, ep10 < 45, X < 62,4). Slot 3'te C2i dalı kapandı. C2j slot 2'de koşulsuz başladı (04:57).
- **Gözlem `[Ölçüldü]`, tek tohum:** C2h düzleşti ama ölü kanal alarmı hiç çıkmadı (C2e/C2f'te düzleşmeyle birlikte çıkmıştı).
  → Ölü kanallar düzleşmenin zorunlu sebebi değil (en azından kesirli hâlde). "Değişen" burada yalnız int8 kısmını sayar; kesirsizlerle karşılaştırılamaz.
- Sınır: t200 (m_u 5 + kesir 4, aynı alt yarı) öğreniyordu; fark m_u, g LMS hedefi ve görüntü G'de. Bu koşu "kesir yetmez" der, "m_u ilgisiz" demez → C2j bunu ölçüyor.

### Faz C2j sonucu (07.12, 05:15; SAGLIK DUR, epoch 4'te durdu)

| epoch | eğitim | test | SAGLIK |
|---|---|---|---|
| 1 | 17,50 | 27,53 | temiz (ölü max %2, değişen min %32,8) |
| 2 | 22,83 | 24,50 | temiz |
| 3 | 22,57 | 18,73 | ALARM (k11 ölü %11) |
| 4 | 18,55 | 18,51 | ALARM (k11 ölü %11) → SAGLIK DUR |

- **[Geçici] Ağaç kategorisi: Ö̸** (SAGLIK DUR). m_u 3, Shao alt yarısıyla (C2f yapılandırması) öğrenmeyi kurtarmıyor; C2f'ten (m_u 2, ep12'ye kadar düz) daha erken ve sert çöküyor (eğitim ep2'den sonra geriliyor).
- **Ağaç kararı:** C2j Ö̸ ve C2h Ö̸ → slot 3 **dur**. C2k ve C2i başlatılmadı. GPU 05:15'ten beri boş.
- [Çıkarım] m_u büyüdükçe güncelleme genliği büyür (NITI'de m_u güncellemenin bit sayısı); bu yapılandırmada daha büyük güncelleme daha kötü. Tersine yön (m_u 1) ölçülmedi.

## Sabah özeti (07.12, 05:20)

**Gece ne koştu** (hepsi tek tohum, 30 ep; yapılandırma: grup 16, g LMS 7, satır 6 = Shao alt yarısı, satır 5 = RTN):

| Koşu | Fark (C2f'e göre) | Sonuç | Kategori |
|---|---|---|---|
| C2f (dün gece) | — (m_u 2, kesirsiz) | düz ~%29, ep12 SAGLIK DUR | Ö̸ |
| C2h | + kesir 4 | 30 ep temiz ama düz, ep25–30 test 24,54; ölü kanal alarmı yok | Ö̸ |
| C2j | m_u 3 | ep4 SAGLIK DUR, eğitim geriliyor | Ö̸ |

- **[Geçici] Hüküm:** Shao alt yarısını (satır 6) kurtaran tek değişkenli bir ayar bulunamadı; denenenler kesir 4 ve m_u 3. Hâlâ öğrenen tek yapılandırma C2d (satır 5 ve 6 NITI modunda; 2 tohum, ort. 70,31).
- **Kapsam (dar tut):** bu, "Shao alt yarısı eğitimi bozar" demek değil. t200 (m_u 5 + kesir 4 + başka g/G ayarları) aynı alt yarıyla öğreniyordu. Fark birden çok değişkende.
- **Ölü kanal:** C2h alarmsız düzleşti → ölü kanallar düzleşmenin zorunlu sebebi değil (tek tohum).

**Ego'nun kararı bekleyenler:**
1. **Hocaya ne götürülecek:** C2d yapılandırması (g LMS 7 + satır 5 RTN + satır 6 NITI alt yarısı) aday mı? Biçim: "Shao metnine aykırı sapma(lar) + Shao'nun vermediği parametre seçimi"; "tek sapma" denmez. D maddesi (sıradaki D109) Ego + hoca onayıyla.
2. **Sonraki ölçüm adayı (öneri, karar değil):** C2f + m_u 1 (m_u ters yön; m_u 3 kötüleştirdi). Gündüz listesindeki eksik hücreler: C2d + m_u 3, C2d + kesir 4.
3. **Gündüz kontrolleri:** RTL'de m_u nasıl ayarlanıyor (çalışma anı/parametre); kesir bitinin BRAM maliyeti (~1,5× ağırlık belleği [Çıkarım], hesaplanmadı); D102 hâlâ "açık".
4. **Commit edilmemiş dosyalar:** `training/egit.py`, `training/hizli_model.py` (bayraklar `--grup_g`, `--g_lms`, `--gms_yuv`), bu plan dokümanı, `training/results/kopru_c2*_baslat.sh` ve `kopru_zincir_c2h.sh`. Commit/push senin onayınla.

**Danışman hatırlatması:** koşuların kurgusu, ağaç ve yorumlar Claude'dan; ölçümler gerçek koşu çıktısı (`training/results/kopru_c2h_shao6_kesir4`, `kopru_c2j_shao6_mu3`). [Çıkarım] etiketli cümleler doğrulanmadı.

### Düzeltme: C2h karışık (confounded) bir testti (07.12, sabah, dış eleştiri sonrası kod okuması)

- **`[Kod okuması]` `hizli_model.py:285–304`:** `shao` modunda `W −= g8` (|g8| ≤ 2^m_u − 1 LSB). `kesir` modunda `Wk −= g8`; `W = round(Wk / 2^KESIR)`.
  → Kesir 4'te aynı g8, int8 ağırlıkta 16× küçük adım demek. Azami adım: C2f 3 LSB, **C2h 3/16 LSB**, C2j 7 LSB, t200 (m_u 5 + kesir 4) 31/16 ≈ 2 LSB.
- Sonuç: C2h "kesir ekle" değil, "kesir ekle + adımı 16× küçült" testiydi. "Kesir kurtarmıyor" hükmü geri çekildi → **yorumlanamaz**. C2h'nin düşük "değişen" oranı (~%4) bu küçük adımla uyumlu. Tasarım hatası benim (C2h'yi ben kurguladım).
- m_u kolu geçerli: m_u = adım büyüklüğü (doğrulandı). Daha büyük adım (C2j) daha hızlı çöktü → "güncellemeler küçülüp kayboluyor" hikâyesiyle çelişiyor (tek tohum).
- [Çıkarım] Shao alt yarısında adım büyüklüğünün iki yönde de önemi olabilir: 7 LSB hızlı çöküş, 3 LSB düzleşip ölüş, 3/16 LSB sağlıklı ama düz; t200 ~2 LSB + birikim öğreniyor.
- t200 ↔ C2h farkı üç bayrak: `--mu 5` (C2h 2), `--g_lms` yok (C2h 7), `--goruntu_G` (C2h yok). C2h + m_u 5 bunlardan biri.

### Faz C2l: C2h + m_u 5, t200 yönünde bisection adımı 1 (07.12, 17:15; Ego onayı "Evet, başlat")

- **Soru:** Shao alt yarısı, t200'ün güncelleme ayarıyla (kesir 4 + m_u 5, azami adım ~2 LSB + birikim) bu yapılandırmada öğreniyor mu?
- **Koşu:** C2h + `--mu 5` (tek bayrak). 30 epoch, tohum 1, `results/kopru_c2l_shao6_kesir4_mu5`, başlatıcı `results/kopru_c2l_baslat.sh`. Yeni kod yok.
  t200'e kalan fark: `--g_lms 7` (t200'de yok) ve `--goruntu_G` (t200'de var).
- **Taban:** t200 ep25–30 = 62,91 / 65,17 → ort. 64,04, tohum farkı 2,26 (n = 2, aynı m_u 5 dönemi; satır 88).
- **Karar kuralı (koşudan önce; X = ep25–30 test ort.):**
  - **Ö:** SAGLIK DUR yok, ep5→10 eğitim ≥ +3, ep10 ≥ 45, **X ≥ 61,8** (taban − 1 fark) → Shao alt yarısı kesir 4 + m_u 5 ile bu yapılandırmada öğreniyor; g LMS 7 ve görüntü G bu düzeyde gerekmiyor. Aday (b): Shao alt yarısı + kesir biti + m_u 5 (kesir RTL'de yok → D maddesi + BRAM maliyeti). Ego'ya.
  - **Ö̸:** SAGLIK DUR ya da ep5→10 < +3 ya da ep10 < 45 ya da **X < 59,5** (taban − 2 fark) → m_u 5 tek başına yetmiyor; sıradaki bisection adımı `--g_lms` kaldır ya da `--goruntu_G` ekle. Ego'ya; kendiliğimden başlatmam.
  - **Ara:** geri kalan → [Geçici], Ego'ya.
- Sınırlar: tek tohum. C2d'nin 70'i burada çıta değil (C2d NITI alt yarılı). Ö çıkarsa "neden" hâlâ açık; adım büyüklüğü [Çıkarım]ını destekler, kanıtlamaz.

### Kendi hata kontrolü (07.12, ~17:45; dış eleştiri: "D89 tek adım, gizem bug şeklinde")

- **`[Ölçüldü]` `kontrol_hizli.py` mevcut (commit edilmemiş) kodla:** 6 ağda bir adım bit bit aynı, PASS (CPU, 6,6 s).
  06.12 bayrak değişikliğinden sonra koşulduğuna dair kayıt bulamadım → "değişikliğin etki alanı" kuralını ihlal etmiştim; şimdi kapandı.
- **`[Ölçüldü]` Çok adımlı sürüm (scratchpad `kontrol_cok_adim.py`, repo dışı):** aynı 6 ağ, 30 adım, ağırlıklar taşınarak, m_u 2 / 3 / 5:
  her adımda ağırlık, aktivasyon ve s_a golden'la bit bit aynı; ilk→son değişen ağırlık %18–%71 (test boş değil).
  → Golden yolu (Alg. 1 a/e, **Shao alt yarısı**, grup 16, shao güncellemesi) için çok adımda biriken kayma yok.
- **Kapsamadığı:** golden'da olmayan teşhis yolları (`--ae round`, `--alt niti`, `--grup 0`, `--g_lms`, `--gms_yuv`, `kesir`, `--goruntu_G`); bunlar yalnız kod okumasıyla.
  C2d (öğrenen yapılandırma) bu yolları kullanıyor. Gerçek katman boyutları (512 kanal, 32×32, batch 256) ve golden'ın kendisinin RTL'e uyumu da bu testin dışında.
- **t200 tabanı `[Ölçüldü]`:** `t200_sifirdan_mu5_k4` ve `t200_tohum2` egri.csv ep25–30 = 62,91 / 65,17 (yeniden hesaplandı).
  Tohum 2 bayrakları başlatıcıdan doğrulandı; tohum 1'in başlatıcısı yok (kaynak.txt'de bayrak yazmıyor).
- t200 tohum 2'den (04.12) sonraki kod farkı: `GRUP_G`, `G_LMS`, `GMS_YUV`, `--init`. Okumada varsayılanı koruyor; t200 yolunun ölçümle tekrarı yapılmadı.

### Faz C2l sonucu (07.12, 19:10) — [Geçici, tek tohum] Ö̸

| ep | eğitim | test |
|---|---|---|
| 1 | 22,37 | 26,41 |
| 5 | 28,97 | 32,17 |
| 10 | 30,67 | 32,79 |
| 14 | 30,40 | 35,30 (tepe) |
| 20 | 29,09 | 25,00 |
| 23 | 28,04 | 20,38 |

- ep20, 22, 23 ALARM k11 ölü kanal %10–11 → **ep23 SAGLIK DUR**. X (ep25–30) yok.
- Kuraldaki Ö̸ koşullarından üçü birden: SAGLIK DUR; ep5→10 eğitim +1,70 (< +3); ep10 test 32,79 (< 45).
- Gidiş: eğitim ep10–16 ~%30'da düz, sonra düşüyor; ölü kanal oranı ep15'ten itibaren %7–11 bandında, ep20'den sonra eşik üstü.
- Karşılaştırma (aynı 30 ep, tek tohum): C2h (m_u 2) düz ~%29, ölü kanal alarmı yok; C2l (m_u 5) aynı düzlükte, ama geç ölü kanal + SAGLIK DUR.
  t200 (aynı kesir 4 + m_u 5 + Shao alt yarısı + grup 16 + a/e RTN; fark: `--goruntu_G` var, `--g_lms` yok) ep5 42,5–42,8 eğitim / ep10 test 49,8–50,1 ile öğreniyordu (2 tohum, egri.csv).
- **Hüküm (kurala göre):** m_u 5 tek başına Shao alt yarısını bu yapılandırmada kurtarmıyor. Adım büyüklüğü [Çıkarım]ı zayıfladı: ~2 LSB + birikim (t200'ün güncellemesi) burada da öğrenmedi → t200 ile C2l arasındaki fark güncelleme değil, kalan iki bayraktan biri (`--g_lms 7` ya da `--goruntu_G` eksikliği) ya da ikisinin etkileşimi. Tek tohum, ayırt edilmedi.
- **Sıradaki bisection adımı (kural gereği Ego'ya, başlatılmadı):** C2l − `--g_lms 7` ya da C2l + `--goruntu_G`. Biri t200'e tek bayrak uzaklıkta kalır.

### t200 tohum 2 tekrarı, 1 epoch (07.12, 19:15; Ego onayı "Evet, C2l'den sonra") — `[Ölçüldü]`

- Mevcut (commit edilmemiş) kodla ep1: eğitim **22,85**, test **30,95** → 04.12 t200_tohum2 ep1 ile birebir aynı.
- → t200 yolunda (görüntü G + a/e RTN + Shao alt yarısı + grup 16 + kesir 4 + m_u 5) 06.12 kod değişikliklerinden regresyon yok, eğitim bu yolda deterministik. Sınır: yalnız 1 epoch; t200'ün kullanmadığı yollar (`--g_lms`, `--grup_g`, `--gms_yuv`) bu tekrarın dışında.

### Dış eleştiri: "`--g_lms 7` Shao satır 5/6 ile etkileşip öldürüyor" (07.12, 19:15) — başlatıcılardan kontrol

- Başlatıcılardan doğrulanan matris (satır 5 = `--ae`, satır 6 = `--alt`):
  C2a `--ae round --alt niti`, g_lms yok → 60,07 · C2d = C2a + `--g_lms 7` (diff tek satır) → 70,31 ·
  C2e alg1/shao + g_lms → ölü · C2f round/shao + g_lms → ölü · C2g alg1/niti + g_lms → ölü ·
  C2l round/shao + g_lms + kesir 4 + m_u 5 → ölü · t200 round/shao, g_lms yok, + `--goruntu_G` + kesir 4 + m_u 5 → öğreniyor.
- Eleştirideki hatalar: C2a satır 5/6 Shao değil NITI; "C2a–C2e tek fark g_lms" yanlış (3 bayrak); "hiç koşulmamış hücre NITI/NITI + g_lms yok" = C2a'nın kendisi (60,07); önerilen "C2d − g_lms 7" = C2a, zaten koşuldu.
- `--goruntu_G` hesaplama bayrağı (GMS ortak G'si görüntü başına; hizli_model.py:33, 211, 234), gözlem değil → t200 ↔ C2l farkı iki bayrak olarak kalıyor.
- Ayakta kalan kısım `[Çıkarım, test edilmedi]`: satır 6 Shao olan koşulardan yalnız g_lms'siz olan (t200) öğreniyor. Ama t200'ün ayrıca görüntü G'si ve kesir/m_u 5'i var. "g_lms 7 × Shao alt yarısı" etkileşimi açık hipotez.
- Doğrudan testi: **C2f − `--g_lms 7`** (= C2a + `--alt shao`). C2f'ye (ölü) ve C2a'ya (60,07) tek bayrak uzaklıkta, kesirsiz, görüntü G'siz. Önerildi, başlatılmadı (Ego kararı).

### Faz C2m: C2f − `--g_lms 7` (= C2a + `--alt shao`) (07.12, 19:30; Ego onayı "Evet, C2f − g_lms 7'yi başlat")

- **Soru:** Shao alt yarısı (satır 6), g LMS 7 olmadan bu rejimde (grup 16, a/e RTN, kesirsiz, shao güncelleme, m_u 2) öğreniyor mu? Dış eleştirinin "g_lms 7 × Shao alt yarısı etkileşimi" hipotezinin doğrudan testi.
- **Koşu:** C2f'den tek bayrak (`--g_lms 7` kaldırıldı); aynı zamanda C2a'dan tek bayrak (`--alt shao`). 30 epoch, tohum 1, `results/kopru_c2m_shao6_glmsyok`, başlatıcı `results/kopru_c2m_baslat.sh`. Yeni kod yok.
- **Referanslar (egri.csv, tek tohum):** C2a ep5 eğitim 40,22, ep10 test 49,83, X 60,07 · C2f ep5 27,74, ep10 31,44, X ~30,9 (ep12 SAGLIK DUR öncesi). Gürültü tabanı 2,46 (NITI modu, aynı m_u 2 kesirsiz rejim, n = 2, kaba).
- **Karar kuralı (koşudan önce; X = ep25–30 test ort.):**
  - **Ö:** SAGLIK DUR yok, ep5→10 eğitim ≥ +3, ep10 test ≥ 40, **X ≥ 57,6** (C2a − 1 fark) → Shao alt yarısı g LMS 7 olmadan bu rejimde öğreniyor; C2f'nin ölümü g LMS 7 ile etkileşimden. Etkileşim hipotezi desteklenir [Geçici]. Ego'ya.
  - **Ö̸:** SAGLIK DUR ya da ep10 test < 35 ya da **X < 55,1** (C2a − 2 fark) → Shao alt yarısı bu rejimde g LMS 7'den bağımsız öldürüyor; t200'ün öğrenmesi `--goruntu_G` ya da kesir 4 + m_u 5'ten. Ego'ya.
  - **Ara:** geri kalan → [Geçici], Ego'ya.
  - Hiçbir dalda kendiliğimden yeni koşu başlatmam.
- Sınırlar: tek tohum; C2a da tek tohum (referansın kendi gürültüsü var). Ö çıkarsa "neden etkileşiyor" açık kalır.

### Faz C2m sonucu (07.12, 20:32) — [Geçici, tek tohum] Ö̸

| ep | eğitim | test | değişen min |
|---|---|---|---|
| 1 | 21,90 | 26,14 | %5,4 |
| 5 | 25,88 | 21,53 | — |
| 10 | 26,38 | 28,41 | %0,2 |
| 13 | 26,95 | 28,30 | %0,1 |

- ep12–13 ALARM k8 ölü kanal %13 → **ep13 SAGLIK DUR**. Eğitim ep3'ten beri ~%26'da düz. ep10 test 28,41 (< 35) → kuralın Ö̸ dalı (iki koşul birden).
- C2a (tek bayrak farkı, `--alt niti`) ep10 49,83 / X 60,07; C2m ep10 28,41 → fark ~21 puan, gürültü tabanının (2,46) çok üstünde.
- "Değişen min" ep1 %5,4 → ep7'den itibaren %0,1–0,3: en az değişen katmanda ağırlıklar fiilen donmuş. C2a ep1'de %26 idi.
- **Hüküm (kurala göre):** Shao alt yarısı bu rejimde (grup 16, a/e RTN, kesirsiz, m_u 2) g LMS 7 olmadan da öldürüyor → dış eleştirinin "g_lms 7 × Shao alt yarısı etkileşimi" hipotezi bu rejimde **desteklenmedi**. C2f'nin ölümü için g LMS 7 gerekmiyor.
- Sonuç zinciri [Çıkarım, hepsi tek tohum]: satır 6 Shao olan koşulardan yalnız t200 öğreniyor. Ölenler arasında görüntü G'si olan yok. Kesir 4 + m_u 5'li ölü koşu (C2l) g LMS 7'li. → t200'ü ayakta tutan aday: `--goruntu_G` tek başına, ya da kesir 4 + m_u 5'in g LMS'siz hali; ayırt edilmedi.
- Ayırt eden tek koşu: **t200 − `--goruntu_G`** (= C2l − `--g_lms 7`); öğrenen t200'den tek bayrak. Önerildi, başlatılmadı (Ego kararı). Not: `--goruntu_G` golden/RTL'de yok (hizli_model.py:33); t200'ün öğrenmesi ona bağlıysa RTL'deki batch ortak G'si ile Shao alt yarısı birlikte sorun demektir.

### Faz C2n: t200 − `--goruntu_G` (= C2l − `--g_lms 7`) (07.12, 20:40; Ego onayı "Evet, başlat")

- **Soru:** t200'ün Shao alt yarısıyla öğrenmesi görüntü başına G'ye (`--goruntu_G`, golden/RTL'de yok) mi bağlı, yoksa g LMS'siz kesir 4 + m_u 5 yetiyor mu?
- **Koşu:** `--grup 16 --ae round --alt shao --guncelleme kesir --kesir 4 --mu 5`, 30 epoch (`--dur 30`, 200 ep takvimi), tohum 1 (varsayılan). Öğrenen t200'den tek bayrak (`--goruntu_G` yok), ölen C2l'den tek bayrak (`--g_lms 7` yok). `results/kopru_c2n_shao6_kesir4_mu5_gorGyok`, başlatıcı `results/kopru_c2n_baslat.sh`. Yeni kod yok.
- **Taban (egri.csv):** t200 ep5 eğitim 42,5–42,8, ep10 test 49,8–50,1, X 62,91 / 65,17 → ort. 64,04, tohum farkı 2,26. C2l ep10 32,79, ep23 SAGLIK DUR.
- **Karar kuralı (koşudan önce; X = ep25–30 test ort.):**
  - **Ö:** SAGLIK DUR yok, ep5→10 eğitim ≥ +3, ep10 test ≥ 45, **X ≥ 61,8** (taban − 1 fark) → görüntü G'si gerekmiyor; Shao alt yarısı g LMS'siz kesir 4 + m_u 5 ile öğreniyor, C2l'yi g LMS 7 öldürüyor (kesir rejiminde). Ego'ya.
  - **Ö̸:** SAGLIK DUR ya da ep10 test < 40 ya da **X < 59,5** (taban − 2 fark) → t200'ün öğrenmesi görüntü G'sine bağlı; RTL'deki batch ortak G'si + Shao alt yarısı birlikte sorun adayı. Ego'ya.
  - **Ara:** geri kalan → [Geçici], Ego'ya.
  - Hiçbir dalda kendiliğimden yeni koşu başlatmam.
- Sınırlar: tek tohum; t200 tohum 1'in başlatıcısı yok (bayraklar kaynak.txt'de yazmıyor), taban egri.csv'den.

### Faz C2n sonucu (07.12, 22:09) — [Geçici, tek tohum] Ö̸

| ep | eğitim | test | t200 (2 tohum) eğitim / test |
|---|---|---|---|
| 1 | 22,55 | 24,66 | 22,85–24,23 / 30,49–30,95 |
| 5 | 29,70 | 33,68 | 42,49–42,79 / 44,60–45,75 |
| 10 | 29,30 | 32,64 | 50,22–51,45 / 49,76–50,08 |
| 16 | 27,69 | 27,97 | — |

- ep15–16 ALARM k11 ölü kanal %11–13 → **ep16 SAGLIK DUR**. Kuralın Ö̸ dalı: SAGLIK DUR + ep10 test 32,64 (< 40) + ep5→10 eğitim −0,40.
- Gidiş C2l ile neredeyse aynı (C2l ep10 30,67 / 32,79, geç ölü kanal k11, SAGLIK DUR ep23). → `--g_lms 7` bu kesir 4 + m_u 5 rejiminde belirleyici değil.
- **Hüküm (kurala göre):** t200'ün Shao alt yarısıyla öğrenmesi **görüntü başına G'ye (`--goruntu_G`) bağlı**. Görüntü G'si golden/RTL'de yok (hizli_model.py:33, "öğrenme etabı 24.11; golden/RTL DEĞİL").
- Bu akşamki zincirin özeti (hepsi tek tohum, satır 6 Shao):
  C2f (g LMS 7, m_u 2) ölü · C2m (g LMS yok, m_u 2) ölü · C2l (g LMS 7, kesir 4 + m_u 5) ölü · C2n (g LMS yok, kesir 4 + m_u 5) ölü · t200 (C2n + görüntü G) öğreniyor (2 tohum).
  → Satır 6 Shao ile öğrenen tek yapılandırma görüntü G'li. Satır 6 NITI ile görüntü G'siz öğrenen yapılandırmalar var (C2a, C2d).
- [Çıkarım, test edilmedi] Shao alt yarısı (sıfıra doğru sapma) ile batch boyu ortak G birlikte sorun; görüntü başına G bunu telafi ediyor. Mekanizma ölçülmedi.
- Açık: (1) görüntü G'si kesirsiz m_u 2 rejiminde de (C2m + `--goruntu_G`) yetiyor mu; (2) görüntü G'si RTL'de neye mal olur (D maddesi + hoca); (3) tohum 2. Hiçbiri başlatılmadı (Ego kararı).

### Faz C2o: C2m + `--goruntu_G` (kesirsiz, m_u 2) (07.12, 22:10; Ego onayı "Evet, başlat")

- **Soru:** Görüntü başına G, Shao alt yarısını kesirsiz shao güncellemesiyle (m_u 2, RTL'e en yakın güncelleme) de kurtarıyor mu?
- **Kod okuması (koşudan önce, hizli_model.py:322–405):** `--goruntu_G` ayrı bir yol (`_goruntu_ileri` / `_goruntu_adim`). Tek bir "G" değişikliği değil, paket:
  ileri ve BP'de GMS G'si görüntü başına (`sru_goruntu`), CLU görüntü başına s_a ile (`clu_goruntu`), WG'de görüntülerin kısmi toplamları üs farkıyla hizalanıp toplanıyor.
  Ortak kalanlar: `sru_yuvarla` (→ `--alt shao` geçerli, yani t200'de Shao alt yarısı gerçekten açık), `--ae`, `GRUP`, `sru_wg` (g LMS), `_guncelle` (shao/kesir). `--gms_yuv` bu yolda yok sayılıyor (hep alg1; varsayılanla aynı). Yalnız tamamen konvolüsyonel ağ (vgg16like uyuyor, t200 koştu).
  → C2n hükmü "görüntü G paketi" için geçerli; paketin hangi parçası, ayırt edilmedi.
- **Koşu:** C2m + `--goruntu_G` (tek bayrak): `--grup 16 --ae round --alt shao --guncelleme shao --mu 2 --goruntu_G`, 30 ep, tohum 1. `results/kopru_c2o_shao6_gorG_mu2`, başlatıcı `results/kopru_c2o_baslat.sh`. Yeni kod yok.
- **Referanslar (egri.csv, tek tohum):** C2m (ölü) ep10 28,41, ep13 SAGLIK DUR · C2a (satır 6 NITI, görüntü G yok) ep5 eğitim 40,22, ep10 49,83, X 60,07 · t200 (görüntü G, kesir 4 + m_u 5) X 64,04. Gürültü tabanı 2,46 (m_u 2 kesirsiz rejim, n = 2, kaba).
- **Karar kuralı (koşudan önce; X = ep25–30 test ort.; eşikler C2m kuralıyla aynı, C2m ↔ C2o tek bayrak kıyası için):**
  - **Ö:** SAGLIK DUR yok, ep5→10 eğitim ≥ +3, ep10 test ≥ 40, **X ≥ 57,6** (C2a − 1 fark) → görüntü G paketi Shao alt yarısını kesirsiz m_u 2'de de kurtarıyor; kesir RTL için gerekmiyor (bu düzeyde). Aday: Shao alt yarısı + görüntü G + kesirsiz. Ego'ya.
  - **Ö̸:** SAGLIK DUR ya da ep10 test < 35 ya da **X < 55,1** (C2a − 2 fark) → görüntü G tek başına yetmiyor; t200'de kesir 4 + m_u 5 ile birlikte gerekiyor. Ego'ya.
  - **Ara:** geri kalan → [Geçici], Ego'ya.
  - Hiçbir dalda kendiliğimden yeni koşu başlatmam.
- Sınırlar: tek tohum; görüntü G'nin RTL maliyeti bu koşunun dışında.

### Faz C2o sonucu (08.12, 00:40) — [Geçici, tek tohum] Ö̸ (sağlıklı ama yavaş)

| ep | eğitim | test | C2m (görüntü G yok) test | C2a (satır 6 NITI) test |
|---|---|---|---|---|
| 5 | 34,65 | 36,72 | 21,53 | 41,04 |
| 10 | 39,69 | 37,95 | 28,41 | 49,83 |
| 20 | 43,97 | 45,82 | — (ep13 SAGLIK DUR) | — |
| 25–30 (X) | 45,0 ort. | **45,20** | — | 60,07 |

- 30 epoch tamamlandı, **hiç ALARM yok** (ölü kanal max %2–5, değişen min %3,5–7,3). ep13'te ısıl yavaşlama (644 s; GPU 86 °C, saat 1387/2100 MHz); sonucu etkilemez.
- Kural: ep5→10 eğitim +5,04 (≥ +3 ✓), ep10 test 37,95 (Ö için ≥ 40 ✗, Ö̸ için < 35 değil), **X 45,20 < 55,1 → Ö̸**.
- **Hüküm (kurala göre):** görüntü G paketi Shao alt yarısını kesirsiz m_u 2'de C2a düzeyine çıkarmıyor (X farkı ~15 puan, taban 2,46).
- Kuralın tek kutuya koyduğu iki durumdan bu **"sağlıklı ama yavaş"** olanı, "ölüyor" değil: C2m'ye göre (aynı koşu, görüntü G yok) ölümü tamamen önledi, eğri ep30'da hâlâ hafif yükseliyor (~+0,1/epoch eğitim).
- Zincir (satır 6 Shao, tek tohum): görüntü G yok → hepsi ölü (C2f, C2m, C2l, C2n); görüntü G + m_u 2 kesirsiz → sağlıklı ama yavaş, X 45,20 (C2o); görüntü G + kesir 4 + m_u 5 → X 64,04 (t200, 2 tohum).
  [Çıkarım] Görüntü G ölümü önlüyor; t200'deki ek ~19 puan kesir 4 + m_u 5'ten (güncelleme adımı/birikimi). Doğrudan ölçülmedi (t200 − kesir ya da C2o + kesir 4 + m_u 5 = t200).
- Kıyas: C2d (satır 5/6 NITI + g LMS 7, görüntü G'siz, kesirsiz) X 70,31 (2 tohum); t200 X 64,04. 200 epoch'ta C2d ölçülmedi.
- Shao metni (08.12 okuma noktası, Ego okuyacak): GMS paragrafı PDF s. 4 (dergi s. 257) III-B, Fig. 6 altı; batch açılımı PDF s. 5 (s. 258) III-D. "Görüntü başına okunabilir" yorumu 24.11 [Çıkarım].

### Faz C2d-200 tohum 1 (08.12, 02:20; Ego onayı "tohum 1 yap tohum2ye karar veririz")

- **Soru:** C2d (grup 16 + g LMS 7, satır 5/6 NITI, kesirsiz, m_u 2) 200 epoch'ta nereye varıyor? 30 ep vekilinin (70,31) yerine gerçek değer.
- **Koşu:** C2d bayrakları, `--dur` yok: `--epoch 200 --grup 16 --g_lms 7 --ae round --alt niti --guncelleme shao --mu 2`, tohum 1. `results/kopru_c2d_200`, başlatıcı `results/kopru_c2d_200_baslat.sh` (C1-200 tohum 2 başlatıcısından). Yeni kod yok. Tohum 2 Ego kararı.
- **Tabanlar (egri.csv, T = ep191–200 test ort.):** C1-200 84,17 / 84,45 (fark 0,28) · t200 (bizim int8, görüntü G + kesir) 74,07 / 74,50 (fark 0,43) · float 83,96 (tek tohum).
- **Karar kuralı (koşudan önce; tek tohum, 200 ep gürültüsü kaba = 0,43):**
  - **Ö (C1 düzeyi):** SAGLIK DUR yok, **T ≥ 83,3** (C1 alt tohumu − 2×0,43) → g LMS 7, satır 3 (grup 16) kaybını 200 ep'te C1'den ayırt edilemeyecek ölçüde kapatıyor. Ego'ya (tohum 2 + D maddesi + hoca).
  - **Ara:** 75,4 ≤ T < 83,3 → C2d t200'ün üstünde ama C1'in altında; kalan açık ölçüldü. Ego'ya.
  - **Ö̸:** SAGLIK DUR ya da **T < 75,4** (t200 üst tohumu + 2×0,43) → C2d 200 ep'te t200'den iyi değil. Ego'ya.
  - Hiçbir dalda kendiliğimden yeni koşu (tohum 2 dahil) başlatmam.
- Süre: ~15–17 saat (GPU ısınırsa daha uzun); kesilirse `--devam`.

### Faz C2d-200 tohum 1 sonucu (08.12, 16:29 bitti) — **Ö** [Geçici, tek tohum]

| ep | C2d-200 test | C1-200 tohum 1 / 2 |
|---|---|---|
| 10 | 56,16 | 57,80 / 56,29 |
| 30 | 73,07 | 72,84 / 74,86 |
| 100 | 83,40 | 82,33 / 82,35 |
| **T (191–200)** | **85,16** | 84,17 / 84,45 |
| en iyi | 85,60 (ep200) | 84,68 / 85,14 |

- 200 epoch tamamlandı, **SAGLIK DUR yok**, ALARM yok. ep200: ölü kanal %0, değişen min %38,3, s_a[-1] min −1. "Ölü görüntü" %76,2 (son katman hatası tümden 0 = doğru ve doymuş sınıflanan görüntü); C1-200'de %79,6–79,8, aynı geç-eğitim davranışı.
- ep1 30 ep C2d ile birebir aynı (23,28 / 29,39) → aynı bayraklar, deterministik yol. egri.csv'de ep1 satırı iki kez var (255 s / 259 s, değerler aynı); T hesabı epoch'a göre tekilleştirildi, etkisi yok.
- **Kural: T 85,16 ≥ 83,3 ve SAGLIK DUR yok → Ö.**
- **Hüküm:** g LMS 7, satır 3 (grup 16) kaybını 200 epoch'ta C1 düzeyinde kapatıyor. T, C1-200 ortalamasının (84,31) 0,85 üstünde; bu fark C1 tohum farkının (0,28) üstünde ama tek tohum, "C1'den iyi" denemez. Float 83,96 (tek tohum).
- 30 ep vekili (C2d 70,31 vs C1 73,00, kalan ~2,7 "belirsiz") 200 ep'te kapanmış görünüyor; 30 ep farkı erken-eğitim farkıymış [Çıkarım, tek tohum].
- **Sınırlar:** n = 1; satır 5/6 hâlâ NITI modunda (RTL'de Shao; satır 6 Shao bu rejimde ölüyor: C2e/C2f/C2m); g LMS 7 golden/RTL'de yok (D maddesi + hoca gerekir).
- Sıradaki (Ego kararı): tohum 2 (~14 saat) → [Kesin]; D maddesi taslağı (D109) hocaya.

### Faz C2d-200 tohum 2 (08.12, 17:31; Ego: "yarın sabahtan görüşme var, olmadı 150 epocha kadar yapıp yarıda keserim")

- **Koşu:** tohum 1 ile aynı bayraklar + `--tohum 2`. `results/kopru_c2d_200_t2`, başlatıcı `results/kopru_c2d_200_t2_baslat.sh` (tohum 1 başlatıcısından sed; fark yalnız etiket, klasör, `--tohum 2`). Tahmini bitiş ~07:40 (tohum 1: 14 sa 9 dk), ısınmayla ~09:30.
- **Ana kural (tohum 1 ile aynı, değişmedi):** T = ep191–200 test ort. Ö: SAGLIK DUR yok ve T ≥ 83,3 · Ara: 75,4 ≤ T < 83,3 · Ö̸: SAGLIK DUR ya da T < 75,4. İki tohumda da Ö → [Kesin] (≥ 2 tohum).
- **Kesilirse (koşudan önce yazıldı):**
  - Her epoch sonunda `durum.pt` yazılıyor. Kesilen koşu aynı başlatıcı komutu + `--devam` ile sürdürülürse ana kural geçerli; sonuçta "E. epoch'ta sürdürüldü" notu (veri sırası kesintisiz koşudan farklı, aritmetik aynı; egit.py:373–375).
  - Sürdürülmezse (E. epoch'ta bırakılırsa): Ö/Ö̸ hükmü **yok**, yalnız "ara bakış": W = ep(E−9)…E test ort., aynı penceredeki tohum 1 ve C1-200 ile kıyas. Referans ep141–150: C2d tohum 1 84,96 · C1-200 83,89 / 84,25. m_u ep101'de 2 → 1 (üç koşuda da aynı).

#### C2d-200 tohum 2 kesintisi ve sürdürme (09.12)
- 04:12'de C: boş alanı geçici olarak ~4,8 GB'a düştü (nedeni bulunamadı; 200 MB üstü yeni dosya yok, sonra kendiliğinden 30 GB). Başlatıcının disk koruması (< 7 GB) ep134 bitince + 45 s, 04:15'te süreci durdurdu (`DISK DURDURMA`). Çökme değil.
- `durum.pt` sağlam (epoch 134; ağırlık, RNG). Yedek: `durum_ep134_yedek.pt`, `egri_ep134_yedek.csv`.
- 04:23'te Ego onayıyla `--devam` ile sürdürüldü (`kopru_c2d_200_t2_devam.sh`). "Wk yok → kesir bitleri sıfırdan" uyarısı bu koşuda etkisiz: `--guncelleme shao` Wk'yi kullanmıyor (`hizli_model.py:286-288`).
- Etki: ep135'ten sonra veri sırası kesintisiz koşudan farklı (yeni karıştırma tohumu); aritmetik ve m_u takvimi aynı. Önceden yazılmış kural gereği ana kural geçerli; sonuçta "ep134'ten sürdürüldü" notu düşülür.
- **İkinci kesinti (09.12, 05:56):** disk yine 7 GB altına indi; koruma ep154 bitince durdurdu, 05:58'de `--devam` ile sürdürüldü (yedek `durum_ep154_yedek.pt`). Neden `[Ölçüldü]`: eğitim sürecinin özel belleği epoch içinde 6,9 → 10,5 GB zirve yapıyor (+ 4 veri işçisi ~5,6 GB); sistem commit'i 39,7 / 41,6 GB'a çıkınca Windows sayfa dosyasını 15 → 27 GB büyütüyor, disk boşu düşüyor. Süreç kapanınca sayfa dosyası küçülüp disk 23 GB'a döndü. Aynı ayarlarla sürdürüldü (`--isci` değiştirilmedi); bu ritimle ~1,5 saatte bir durma beklenir, her biri `--devam` ile sürdürülür. Gece yetkisi: Ego "bir sıkıntı olursa çöz, koşuları bitirelim".
- **Üçüncü kesinti (06:03, ep155) ve kalıcı çözüm:** ep154'ten sürdürülen koşu ilk epoch'ta yine durduruldu: 7 GB eşiği sayfa dosyasının epoch içi salınımına (~16 GB) göre yüksek. Koruma eşiği değiştirilmedi. Bunun yerine bellek zirvesi küçültüldü: 06:05'te `--isci 0` ile sürdürüldü (veri yükleme ana süreçte; 4 işçi süreci ve ~5,6 GB commit yok). `[Ölçüldü]` ep156: 262 s (yavaşlama yok), epoch boyunca en düşük disk boşu 16 GB. `--isci` aritmetiği değiştirmez; yalnız veri çoğaltmanın rastgele akışını değiştirir (sürdürmeyle zaten bit-aynılık yoktu). Yedekler: `durum_ep134/154/155_yedek.pt`.
- **Dördüncü kesinti (06:29, ep160 sonrası): Windows Update yeniden başlatması.** `[Ölçüldü]` Olay günlüğü: 05:41'den itibaren güncellemeler indirildi/kuruldu (KB5135566 güvenlik güncellemesi, KB5137299 .NET); 06:29 oturum kapatma, 06:30 ve 06:32'de TrustedInstaller kaynaklı iki yeniden başlatma ("İşletim Sistemi: Yükseltme (Planlı)"). Son `durum.pt` 06:27:39 (epoch 160, CPU'da yüklenip doğrulandı); ep161'in ~2 dakikası kayıp. 08:48'de `--devam --isci 0` ile sürdürüldü (yedek `durum_ep160_yedek.pt`). [Çıkarım] 04:12 ve 05:52'deki disk düşüşlerinde güncellemenin indirme/hazırlık alanı da pay sahibi olabilir (05:41–06:00 arası WinRE scratch ve paket hazırlığı).

### Faz C2d-200 tohum 2 sonucu (09.12, 11:53 bitti) — **Ö**; iki tohumda Ö → **[Kesin]**

| ep | C2d-200 tohum 2 | C2d-200 tohum 1 |
|---|---|---|
| 10 | 53,11 | 56,16 |
| 30 | 70,42 | 73,07 |
| 100 | 82,02 | 83,40 |
| 150 | 84,99 | 84,80 |
| **T (191–200)** | **84,81** | 85,16 |
| en iyi | 85,56 (ep148) | 85,60 (ep200) |

- 200 epoch tamamlandı, egri.csv'de ep1–200 eksiksiz ve tekrarsız. **SAGLIK DUR yok** (log ve .out'ta 0). ep200: ölü kanal %0, değişen min %34,3, s_a[-1] min −2, "ölü görüntü" %70,7. Eğitim T %95,65.
- **Kural: T 84,81 ≥ 83,3 ve SAGLIK DUR yok → Ö.** Tohum 1 de Ö → önceden yazılan kurala göre **[Kesin]**: C2d yapılandırması (grup 16 + batch boyunca ortak G korunarak; g LMS 7, a/e RTN, Alg. 1 satır 6 NITI) 200 epoch'ta öğreniyor.
- **İki tohum:** C2d-200 T **84,99 ± 0,17** (C1 ile aynı gösterim: ortalama ± yarı fark). C1-200 84,31 ± 0,14; float 83,96 (tek tohum). C2d ile C1 arası 0,68 puan; n = 2'şer ile "C1'den iyi" denemez, "C1 düzeyinde" denir.
- **Kesinti notu (önceden yazılan kural gereği):** dört kez `--devam` ile sürdürüldü (ep134, 154, 155, 160 sonrası); ep156'dan itibaren `--isci 0`. Veri sırası kesintisiz koşudan farklı, aritmetik ve m_u takvimi aynı. ep141–150 ara bakışı tohum 2'de 84,92 (tohum 1 84,96): sürdürmeler eğriyi kaydırmadı [Çıkarım, n = 1].
- Koşu sonrası `training/kontrol_hizli.py`: **PASS** (6 ağ, hizli_model ↔ golden bit bit aynı); varsayılan yol bozulmadı.
- **Sınırlar (değişmedi):** C2d'nin üç ayarı golden/RTL'de yok; RTL'ye taşıma bir D maddesi (taslak D109) ve danışman onayı gerektirir.
