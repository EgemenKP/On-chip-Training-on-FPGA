# Kaynak denetimi: öğrenme etabı (24.11.2026)

**Amaç:** eğitim aritmetiğindeki her seçimi Shao, NITI makalesi, NITI tezi ve NITI koduyla madde madde karşılaştırmak; makaleden bağımsız kararları yeniden değerlendirmek. Koşu yok, yalnızca okuma.

**Kaynaklar**
- **Shao:** ISVLSI 2021. Sayfalar basılı numara (255–257).
- **NITI-M:** NITI makalesi, IEEE TPDS 33(11), 2022. Basılı sayfa (3254–3257).
- **NITI-T:** M. Wang, HKU 2020 tezi. PDF sayfası.
- **NITI-K:** `github.com/wangmaolin/niti`, commit d097335 (22.11.2021). `dosya:satır`.

**Etiketler:** `[Okundu]` = metinde veya kodda doğrudan var; `[Ölçüldü]` = bizim ölçümümüz; `[Çıkarım]` = yorum.

---

## 1. Karşılaştırma tablosu

| # | Madde | Shao | NITI-M / NITI-T | NITI-K (varsayılan) | Bizde | Fark? | Durum |
|---|---|---|---|---|---|---|---|
| 1 | **a yuvarlaması** | Alg. 1 pseudo-stochastic, "activations and errors" (s. 255–256; Background, NITI özeti) | M: deneylerde **round-to-nearest** (Tablo 3 notu s. 3256; Tablo 4 notu ve §4.3 s. 3257). T: s. 44'te forward için pseudo-stochastic anlatılıyor | `ACT_ROUND_METHOD = RoundShift` (en yakına), `ti_torch.py:460` | Alg. 1, Shao yazımı (D33) | **Var** | D33 bilerek Shao'yu seçmiş; NITI-K'nın farklı olduğunu kayda geçirmiş |
| 2 | **e yuvarlaması** | Aynı (Alg. 1) | M: **round-to-nearest** (aynı yerler). T: açıkça yazmıyor | `ERROR_ROUND_METHOD = RoundShift`, `ti_torch.py:461` | Alg. 1 (D33) | **Var** | `[Ölçüldü]` 24.11: pseudo-stochastic e, 1. katmanda dW kosinüsünü 0,40–0,43'e düşürüyor; round-to-nearest ile 0,996 |
| 3 | g yuvarlaması | Yazmıyor (g'nin SRU'dan geçtiği D40 kararı) | M Tablo 4: RTN 89,5 / stochastic 90,8 / pseudo 90,7 (s. 3257). T Tablo 3.3 (s. 53): nearest 62,79 / pseudo 86,14 / stochastic 86,36; hangi tensörlerin değiştiği yazmıyor | `GRAD_ROUND_METHOD = PstoShift` (NITI yazımı, sapmasız), `ti_torch.py:463` | Alg. 1, Shao yazımı, m_u hedefli (D40) | Küçük | Yöntem aynı aile; Shao yazımı −0,26..−0,38 LSB sapmalı (`[Ölçüldü]`, DEVIATIONS 1367) |
| 4 | Alg. 1 satır 6 alt yarı | `f[bp/2, 0]` (s. 256) | `f[bp/2 − 1, 0]` (Alg. 3, s. 3255) | `PstoShift`: temiz iki yarı, `ti_torch.py:56–63` | Shao yazımı (`ALT_YARI = "shao"`) | Var | Golden/RTL Shao'ya sadık. Etkisi e için ölçüldü: iki yazım da bozuyor (0,43 / 0,40) |
| 5 | **Taşma (128)** | Alg. 1'de kırpma yok (s. 256) | Yazmıyor | **Doyma:** `int8_clip` ±127, bütün yuvarlamalarda, `ti_torch.py:31, 46, 69, 71–72` | **Sarma** +128 → −128 (D59) | **Var** | `[Ölçüldü]` 24. epoch'ta adım başına 18.707 sarma, hepsi grup maksimumu (en büyük değerin işareti dönüyor). 2 epoch'luk ablasyonda net fark çıkmadı |
| 6 | **Ölçek kapsamı (G)** | "whole layer outputs", "same maximum value is essential" (III-B, s. 257). Gerekçe: bir sonraki katmanın çıkışı önceki katmanın girişlerinin toplamı. Batch'i açıkça söylemiyor | Tensör başına, tek üs (s. 3254) | `RangeEstimate(int32_acc)` **bütün batch tensörü** üzerinden, `ti_torch.py:108, 124, 140, 369–377` | Batch boyunca ortak G (golden/RTL); teşhiste görüntü başına G | Kısmen | NITI batch boyunca tek üsle eğitiyor. Bizim "görüntü başına G daha iyi" ölçümü (28 → 42) **Alg. 1'li a ile** alındı; RTN ile fark kalır mı bilinmiyor |
| 7 | Gruplama (LMS/GMS) | 16'lık gruplar + GMS, Shao'nun katkısı (s. 257) | Yok (tek tensör) | Yok | 16 kanal (D76) | Var (Shao'nun kendisi) | `--grup 0` ablasyonu farkı gürültü bandında `[Ölçüldü]` |
| 8 | GMS aşaması yuvarlaması | Alg. 1 (iki aşama da) | — (tek aşama) | — | Alg. 1; `--ae round`'da bile 2. aşama Alg. 1 | Var | Küçük Δ'da Alg. 1 neredeyse kesme (D37). Ölçüm: 2. aşama da RTN olunca 1. katmanda |q|/|f| 0,87 → 1,10, kosinüs 0,996 → 0,998 |
| 9 | Ağırlık güncellemesi | Function engine'de "weight update" birimi (Fig. 8 metni) | `w − g`, g m_u bitte (s. 3254) | `int8_clip(w − g)`, `ti_torch.py:16–21` | `(W − g8).clamp(±127)` (D41) | Yok | Aynı |
| 10 | m_u | Yazmıyor | M: 5 → 4 → 3 (s. 3257). **T: VGG16 dahil bütün ağlarda sabit m_u = 2** (s. 55); Tablo 3.4 (VGG11): 1 → 86,1, **2 → 87,6**, 3 → 86,9, 4 → 84,9 (s. 54) | `regime` 5 → 4 → 3, VGG-small için, `ti_vgg.py:21–23` | 14 katman için 3 → 2 → 1 (D102); son koşular `--mu 2` | Yok (T ile uyumlu) | D102 tezin VGG16 ayarıyla uyumlu çıkıyor. Not: "m_u 5'te öğrenmiyor" ölçümü Alg. 1'li a/e ile yapıldı |
| 11 | Başlatma | Yazmıyor | M Tablo 3: uniform 90,8 / normal 87,3 (s. 3256) | Xavier-uniform + `weight_quant`, `ti_torch.py:77–85, 334–339, 464` | Aynısı (D88) | Yok | Aynı |
| 12 | Giriş nicemleme | — | — | `TiFloatToInt8` batch başına, `ti_torch.py:341–356` | Aynısı (D88) | Yok | Aynı |
| 13 | CLU son kaydırma | Alg. 2, son kaydırma çizilmemiş (D5) | ImageNet için stochastic gerekli (s. 3255) | `StoShift(out_grad, 4)` gerçek stochastic, `ti_loss.py:35` | En yakına `(e + 8) >> 4` (D60) | Var | 10 sınıfta etkisi ölçülmedi; düşük öncelik |
| 14 | CLU log2(e) | 47274/2^15 (Alg. 2, s. 256) | Aynı | Aynı, `ti_loss.py:14` | 184/2^7 (D4) | Küçük | Fark %0,36; düşük öncelik |
| 15 | Ağ | VGG16-like: "max-pool + ardındaki conv → s2 conv" (IV) | T: VGG11/13/16 (max-pool + FC), BN yok | VGG-small-7/8/9 (6–8 conv + 3 max-pool + dropout + FC), `ti_vgg.py:10–14, 37–40` | vgg16like: 14 conv, max-pool/FC/dropout yok (D87, D101) | Var (Shao'nun ağı) | D101 sonu neden değil `[Ölçüldü]`. vggsmall7 bizim aritmetikle 30 epoch'ta %76,45 `[Ölçüldü]` |
| 16 | 1. katmanda BP | — | — | Yok, `ti_torch.py:403` | Yok (D46) | Yok | Aynı |
| 17 | ReLU-geri maskesi | — | — | `act > 0` (ReLU girişi), `ti_torch.py:289` | Nihai aktivasyon > 0 (D86) | Yok | Aynı sonuç |
| 18 | Batch, epoch, veri çoğaltma | Yazmıyor | 256, 200 | `options.py:3, 17`, `data.py` (kırpma + çevirme) | Aynısı (D88) | Yok | Aynı |
| 19 | Dropout | Donanımda birimi yok | VGG-small'da var | FC öncesi, `ti_torch.py:439–455` | Yok (D87) | Var | FC'siz 14 conv ağda etkisi düşük beklenir `[Çıkarım]` |

---

## 2. Bulgular

### 2.1 En büyük fark: a ve e'nin yuvarlanması (madde 1–2)
- NITI'nin **makalesi ve kodu** açıkça a ve e için round-to-nearest, yalnızca g için pseudo-stochastic kullanıyor.
- Shao'nun II-B-1'i Alg. 1'i a ve e'ye bağlıyor. Ama bu Background bölümü, NITI'yi özetliyor. Shao'nun kendi deney ayarı yok.
- Tezde forward için pseudo-stochastic anlatılıyor (s. 44) ve tezin VGG16'sı %87,94'e ulaşıyor. Tez e'nin yuvarlanmasını ayrıca belirtmiyor. **Bu çelişki metinden çözülemiyor.**
- D33 o tarihte NITI-K'daki farkı bilerek kayda geçirmiş. Karar Shao'ya sadakat için alınmış, öğrenme etkisi ölçülmemişti.
- `[Ölçüldü]` 24.11 tek adım ölçümü:
  - pseudo-stochastic e: 1. katmanda dW kosinüsü 0,40–0,43
  - round-to-nearest: 0,996
- **Derinlikle uyumlu:** aynı aritmetikle 6 katmanlı vggsmall7 öğreniyor (%76,45), 14 katmanlı ağ öğrenmiyor. Bozulma 14. katmandan 1. katmana doğru büyüyor `[Ölçüldü]`. Gürültünün katman sayısıyla birikmesi bu farkı açıklıyor `[Çıkarım]`.

### 2.2 Sarma ve doyma (madde 5)
- NITI her yuvarlamada ±127'ye doyuruyor. Biz sarıyoruz (D59, Ömer 03.11: "makaleye sadık kalıp doymasız yapalım, en kötü sonra yine buraya döneriz").
- Sarma, grubun **en büyük** değerinin işaretini çeviriyor; 24. epoch'ta adım başına 18.707 kez `[Ölçüldü]`.
- Ablasyonlarda tek başına net bir etki görülmedi. Ama hatası açık ve tek yönlü bir bozulma, RTL'deki maliyeti de 4 satır (D38).

### 2.3 Görüntü başına G (madde 6): önceki yorumu zayıflatan bulgu
- NITI-K ölçeği bütün batch tensörünün maksimumundan alıyor ve bununla %90 eğitiyor.
- Bizim "batch G kayıp yaratıyor" ölçümlerimizin hepsinde a, Alg. 1 ile yuvarlanıyordu. Batch boyunca ortak G küçük değerli görüntüleri daha az bitle temsil ediyor. Pseudo-stochastic gürültü de en çok bu küçük değerleri bozuyor. İki etki birbirine karışmış olabilir `[Çıkarım]`.
- Shao'nun gerekçesi ("bir sonraki katman, önceki katmanın bütün girişlerinden hesaplanır", s. 257) tek bir görüntü için de geçerli. Metin batch konusunda belirsiz.
- Arka planda çalışan koşu (tam int8 + görüntü başına G + RTN) ile A2'nin (tam int8 + batch G + RTN, %32,90) farkı, görüntü başına G'nin RTN'nin üstüne bir şey katıp katmadığını gösterecek.

### 2.4 Makaleden bağımsız kararların değerlendirmesi

| Karar | Değerlendirme | Öneri |
|---|---|---|
| D33 (a/e Alg. 1) | Shao'ya sadık; NITI'nin deney ayarına aykırı; ölçüm aleyhine | **RTN'e geçmeyi değerlendir** (yeni D, Ego + danışman onayı) |
| D59 (sarma) | Shao'nun Alg. 1'ine sadık (kırpma yok); NITI doyuruyor; en büyük değerleri bozuyor | **Doymaya dönmeyi değerlendir** (D38 hazır) |
| D102 (m_u 2) | Tezin VGG16 ayarıyla (sabit 2) uyumlu | Kalsın |
| D101 (ağ sonu) | Neden olmadığı ölçüldü | Kalsın |
| D76 (16'lık grup) | Shao'nun katkısı; ablasyonda nötr | Kalsın |
| D60 (CLU en yakına) | 10 sınıfta düşük risk | Kalsın, not düş |
| D4 (184/2^7) | %0,36 fark | Kalsın |
| Görüntü başına G (teşhis) | Kazancı RTN'den bağımsız mı belirsiz; donanım maliyeti var (WG'de görüntü başına kaydırma) | Arka plandaki koşunun sonucuna göre |
| GMS aşamasında Alg. 1 | Küçük Δ'da kesme gibi davranıyor (D37); etkisi küçük (`[Ölçüldü]`, |q|/|f| 0,87) | İkincil; gerekirse RTN |

---

## 3. Süreç dersi
- NITI kodundaki varsayılanlar (`ti_torch.py:457–464`) D33'te zaten kayıtlıydı. Öğrenme etabı başlarken bu tablo çıkarılsaydı, ilk deneylerden biri "NITI'nin kendi ayarı" (a/e RTN + doyma) olurdu.
- Teşhis koşularının çoğu tek değişkeni Shao ayarından saptırarak yapıldı. Önce referansın kendi ayarını üretip sonra Shao'ya doğru tek tek adım atmak daha az koşu gerektirirdi `[Çıkarım]`.
