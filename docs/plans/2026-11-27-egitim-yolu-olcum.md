# Training yolu ölçüm planı: int8 ile float arasındaki ~10 puan nerede doğuyor? (27.11.2026)

> **Durum:** ⚠️ Plan uygulandı (Faz 1 ve Faz 2). **Faz 1 sonucu ✅ geçerli.** Faz 2'nin karar eşikleri tek seed varsayımıyla
> 1,5 puanlık gürültü sınırına dayanıyordu; 28.11'deki seed tekrarı seed variance'ın ~2,3 puan olduğunu gösterdi. Bu yüzden
> K0 → K1 (−2,0) ve K1 → tam int (−0,5) farkları artık gürültü içinde sayılmalı. Faz 3 yapılmadı.
> **Soru:** int8 training ile float training arasındaki ~9–10 puanlık test açığı training adımının hangi aşamasında doğuyor?
> **Kısa sonuç:** Açığın oluştuğu ilk 30 epoch'ta (m_u 5) tek adımda gradient yönünü bozan aşama yok; yalnız m_u 3'te (son
> çeyrek) g8 güncellemesi eşiği aşıyor (Faz 1). 30 epoch'luk karma arm'lar en büyük payı int8 forward ile
> eğitmeye (STE) verdi: K0 65,4 (float 70,4). Bu bulgu STE incelemesine götürdü.
> **Önceki / sonraki:** önce: [int8 adım denemeleri](../denetim/2026-11-25-int8-av.md) · sonra: [ölçüm defteri](../denetim/2026-11-28-olcum-defteri.md)

## Neden yapıldı

26–27.11'de düzeltilmiş kodla sıfırdan 200 epoch tam int8 run'ı test %73,9'da bitti; aynı ağın float training'i %83,9.
Aynı gün forward pass ölçüldü (27.11):

- t200 ağırlıkları (int8 eğitilmiş ağ) her forward hassasiyetinde ~73,8 veriyor.
- float200 ağı (float eğitilmiş) tam int8 forward pass'ten 83,5 veriyor (float 83,9).

Yani int8 forward pass bir ağı **temsil etmekte** kayıpsız; kayıp **training yolunda**. Açık 30. epoch'ta zaten −8,7
(100.: −8,8, 200.: −10,0); büyük kısmı ilk 30 epoch'ta oluşuyor. Bu yüzden 30 epoch'luk run'lar açığı yakalamaya yeter.

## Training adımının aşamaları

| # | Aşama | int8 yolda | Float referansta |
|---|---|---|---|
| S1 | Forward pass | int8 (elendi) | float |
| S2 | Çıkış hatası | CLU (8 bit, `>>4` ölü bölge: \|e\| < 8/2048 → 0) | softmax-CE gradient |
| S3 | Backprop error | SRU 8 bit, görüntü başına G, grup 16 | float |
| S4 | Weight gradient | int WG + GMS ortak G | float dW |
| S5 | Weight update | g8 (m_u bit, katman max'ına göre normalize), kesir 4, ±127 sınırı, **momentum yok** | SGD lr 0,01, **momentum 0,9** |

## Kurallar

RTL/golden ve `hizli_model.py` / `karma.py` değişmez (Faz 1–2). Yeni D kararı yok. Aynı anda tek GPU işi; uzun run'a
watchdog. Karar kuralları aşağıda sonuçtan **önce** yazıldı ve sonradan değiştirilmedi.

## Faz 1: tek adım gradient fidelity (training yok; ~30 dk yazım + ~10 dk GPU)

Aynı ağırlık ve aynı 4 training batch'i üzerinde, int8 yolun her aşamasının çıkışı aynı int8 forward pass'in float autograd
(STE) gradient'iyle kıyaslanır. Katman başına: cosine similarity ve sıfır oranı.
- Ölçülenler: S2 (CLU e ↔ dL/dlogit), S3 (E_l ↔ dL/dA_l, derinlikle), S4 (Gw ↔ dW), S5 (g8, m_u 3/4/5 ↔ dW).
- Noktalar: seed 1 başlangıcı ve t200 son ağırlıkları (ara checkpoint yok).
- Araç: `olc_bp_gradyan.py` + `olc_g8_kosinus.py` mantığı; repo'da `training/diagnostics/ste_study/faz1_sadakat.py`.
- **Karar:** son ağırlıklarda ortalama cosine'i bir önceki aşamaya göre ≥ 0,2 düşen aşama birincil şüpheli → Faz 2'de önce o
  ayrılır. Hiçbir aşama düşmüyorsa: tek adım yönü sorun değil, şüphe S5'in dinamiğine (momentum, adım normalizasyonu) kayar.
- Sınır: cosine nedensellik değildir (SGD gürültüye dayanıklı); Faz 1 yalnız sırayı belirler.

## Faz 2: nedensel ayrıştırma, 30 epoch'luk arm'lar (kod değişikliği yok; ~1,4 sa/arm tahmini, sıralı)

Mevcut `--mod karma`: forward int8 (bit-exact), istenen aşamalar float. Takvim 200 epoch'luk run'larla aynı: `--epoch 200 --dur
30`, seed 1.

| Arm | İçerik | Komut farkı |
|---|---|---|
| K0 | int8 forward + float hata/BP/WG + float SGD momentum | `--mod karma --goruntu_G --ae round` |
| K1 | K0 + BP hatası int8 (S3) | K0 + `--bp_int` |

Referanslar (30. epoch test): float 72,2 · tam int 63,5.

Karar kuralları (önceden):
- K0 ≥ 70,2 → int8 forward ile eğitmek maliyetsiz. K0 ≤ 68 → forward temsilde değil ama **eğitilebilirlikte** (STE) maliyetli;
  Faz 3'ten önce bu incelenir.
- K0 − K1 ≥ 1,5 → S3 (BP int8) açığın bir parçası; payı = (K0 − K1) / (72,2 − 63,5).
- K1 − 63,5 ≥ 1,5 → kalan pay S2 + S4 + S5'te → Faz 3.
- 1,5 puanın altındaki farklar gürültü sayılır (tek seed; seed variance ölçülmedi).

## Faz 3 (yalnız Faz 2 gerektirirse; Ego + danışman onayı)

S2/S4/S5'i ayırmak için `hizli_model`'e teşhis bayrakları gerekir (ör. float CLU, momentumlu güncelleme). Her bayrak kapalıyken
`kontrol_hizli` bit-exact PASS. Ayrıntılı plan Faz 2 bitince yazılacaktı.

Süre özeti (tahmin): Faz 1 ~40 dk · Faz 2 ~3 sa GPU (iki arm sıralı) · Faz 3 açık.

## Sonuçlar

**Faz 1 (27.11):** sağlamalar: argmax uyumu 1,0000; int E'den hesaplanan float dW ↔ int Gw cosine 1,0000. m_u 5'te CLU, BP ve WG
çıktılarının float gradient'le cosine'i ≥ 0,99, g8 güncellemesinin 0,97; g8 yalnız m_u 3'te 0,77'ye düşüyor (training'in son
çeyreği). Kural yalnız m_u 3'te S5'te tetiklendi (t200 son ağırlıklarında 0,992 → 0,763, düşüş 0,23); m_u 4'te 0,08, m_u 5'te
0,02. Açık ilk 30 epoch'ta, yani m_u 5 döneminde oluştuğu için o dönemde tek adım yönü sorun değil; geç dönem (m_u 3) için g8
yuvarlaması şüpheli kalıyor.

**Faz 2 (27–28.11), ep25–30 ortalama test / 30. epoch:**

| Run | ep25–30 ort. | ep30 |
|---|---|---|
| Float | 70,4 | 72,2 |
| K0 | 65,4 | 66,4 |
| K1 | 63,4 | 65,4 |
| Tam int (t200) | 62,9 | 63,5 |

Kuralların uygulanışı (30. epoch değerleriyle, kuralların yazıldığı ölçüt): K0 66,4 ≤ 68 → **int8 forward ile eğitmek (STE)
maliyetli**; Faz 3'ten önce STE incelemesi. K0 − K1 = 1,0 (ep30) / 2,0 (ep25–30 ort.): iki ölçüt zıt yönde. K1 − tam int =
1,9 (ep30) / 0,5 (ort.). Gerçek süre: K0 118 s/epoch, K1 171 s/epoch (tahmin içinde); sonraki K2 (ortak G'siz, float64 conv) ~277–286 s/epoch,
yani ~2,4 sa.

## Sonradan ne öğrendik

1. **STE incelemesi (28.11):** karma'da ortak G'yi kaldırmak (K2) +4,4, ReLU-backward mask'i GMS öncesi değerden almak (K3) +3,6
   puan verdi (ikisi de tek seed; K3'ün +3,6'sı K2'nin +4,4'ünün içinde, toplanmaz). Tam int8'de mask değişikliği (K4) iki seed'de kazanç göstermedi. Ayrıntı: [ölçüm defteri](../denetim/2026-11-28-olcum-defteri.md).
2. **Gürültü sınırı küçükmüş:** aynı kod, yalnız seed değişince t200'ün ep25–30 ortalaması 62,9 → 65,2 (2,3 puan). Bu plandaki
   "1,5 puan altı gürültü" kuralı bu ölçümden önce yazılmıştı. K0 → K1 ve K1 → tam int farkları gürültü içinde; K0'ın float'tan
   5 puan geride olması gürültüden büyük ama tek seed.
3. **Faz 3 yapılmadı:** sonraki adım danışmana sorulacak (arm başına 2–3 seed ile sürdürmek mi, burada durmak mı).
4. **Ölçüm betikleri repo'da:** `training/diagnostics/ste_study/` (README'si arm ↔ betik eşleşmesini veriyor).

## Kim / ne zaman
27.11: plan ve eşikler Claude tarafından yazıldı, Ego onayladı ("kontrol sende, devam et"); Faz 1–2'yi Claude yürüttü.
Kanonik kayıt: `DEVIATIONS.md` D102, 26–28.11 ekleri.
