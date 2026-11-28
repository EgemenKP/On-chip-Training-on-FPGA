# Eğitim yolu ölçüm planı (27.11.2026)

**Soru:** int8 eğitim ile float eğitim arasındaki ~9–10 puanlık test açığı eğitim yolunun hangi aşamasında doğuyor?

**Bilinen (ölçüldü, 27.11):** kayıp ileri yolda değil. t200 ağırlıkları her ileri yol hassasiyetinde ~73,8; float200 ağı tam int8 ileri yoldan 83,5 (float 83,9). Açık 30. epochta zaten −8,7 (100.: −8,8, 200.: −10,0) → açığın büyük kısmı ilk 30 epochta oluşuyor; 30 epochluk kollar onu yakalar.

**Kurallar:** RTL/golden ve `hizli_model.py`/`karma.py` değişmez (Faz 1–2). Yeni D kararı yok. Tek GPU işi aynı anda; uzun koşuya bekçi. Kararlar aşağıda sonuçtan ÖNCE yazıldı; gece/sonuç sonrası değiştirilmez.

## Aşamalar (int8 eğitim adımı, sırayla)

| # | Aşama | int8 yolda | Float referansta |
|---|---|---|---|
| S1 | İleri geçiş | int8 (elendi) | float |
| S2 | Çıkış hatası | CLU (8 bit, `>>4` ölü bölge: |e| < 8/2048 → 0) | softmax-CE gradyanı |
| S3 | Geri yayılım hatası | SRU 8 bit, görüntü başına G, grup 16 | float |
| S4 | Ağırlık gradyanı | int WG + GMS ortak G | float dW |
| S5 | Güncelleme | g8 (m_u bit, katman max'ına göre normalize), kesir 4, ±127 sınırı, **momentum yok** | SGD lr 0,01, **momentum 0,9** |

## Faz 1 — tek adım gradyan sadakati (eğitim yok, ~30 dk yazım + ~10 dk GPU)

Aynı ağırlık + aynı 4 eğitim batch'i: int8 yolun her aşama çıkışı, aynı int8 ileri geçişin float autograd (STE) gradyanıyla kıyaslanır. Katman başına: kosinüs, sıfır oranı.

- Ölçülenler: S2 (CLU e ↔ dL/dlogit), S3 (E_l ↔ dL/dA_l, derinlikle), S4 (Gw ↔ dW), S5 (g8, m_u 3/4/5 ↔ dW).
- Noktalar: tohum 1 başlangıcı ve t200 son ağırlıkları (ara checkpoint yok).
- Araç: `olc_bp_gradyan.py` + `olc_g8_kosinus.py` mantığı; int checkpoint'i karma biçimine çeviren küçük betik (scratchpad).
- **Karar:** son ağırlıklarda ortalama kosinüsü bir önceki aşamaya göre ≥ 0,2 düşen aşama birincil şüpheli → Faz 2'de önce o ayrılır. Hiçbir aşama düşmüyorsa: tek adım yönü sorun değil, şüphe S5'in dinamiğine (momentum, adım normalizasyonu) kayar.
- Sınır: kosinüs nedensellik değildir (SGD gürültüye dayanıklı); Faz 1 yalnızca sırayı belirler.

## Faz 2 — nedensel ayrıştırma, 30 epoch kolları (kod değişikliği yok, ~1,4 sa/kol, sıralı)

Mevcut `--mod karma` modu. Takvim 200 epochluk koşularla aynı: `--epoch 200 --dur 30`, tohum 1.

| Kol | İçerik | Komut farkı |
|---|---|---|
| K0 | int8 ileri + float hata/BP/WG + float SGD momentum | `--mod karma --goruntu_G --ae round` |
| K1 | K0 + BP hatası int8 (S3) | K0 + `--bp_int` |

Referanslar (30. epoch test): float 72,2 · tam int 63,5.

- K0 ≥ 70,2 → int8 ileri geçişle eğitim maliyetsiz. K0 ≤ 68 → ileri yol temsilde değil ama **eğitilebilirlikte** (STE) maliyetli; Faz 3'ten önce bu incelenir.
- K0 − K1 ≥ 1,5 → S3 (BP int8) açığın bir parçası; payı = (K0 − K1) / (72,2 − 63,5).
- K1 − 63,5 ≥ 1,5 → kalan pay S2 + S4 + S5'te → Faz 3.
- 1,5 puan altı farklar gürültü sayılır (tek tohum; tohum varyansı ölçülmedi).

## Faz 3 — yalnızca Faz 2 sonucu gerektirirse (Ego + danışman onayı)

S2/S4/S5'i ayırmak için `hizli_model`'e teşhis bayrakları gerekir (ör. float CLU, momentumlu güncelleme). Her bayrak kapalıyken `kontrol_hizli` bit-exact PASS; ayrıntılı plan Faz 2 bitince yazılır.

## Süre özeti

Faz 1 ~40 dk · Faz 2 ~3 sa GPU (iki kol sıralı) · Faz 3 açık.
