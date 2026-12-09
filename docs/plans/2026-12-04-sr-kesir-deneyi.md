# sr_kesir deneyi: g8 için gerçek stokastik yuvarlama + kesir 4 (04.12)

> **Durum:** Koşuldu (`training/results/sr_kesir200`, 04–05.12; T %76,35, tek seed). Sonuç tablosu ve yorumu [t200 tohum 2 belgesinde](2026-12-04-t200-tohum2.md#sonuç-0512-1420-koşu-exit0). Belgenin geri kalanı koşudan önce yazıldı. Teşhis deneyi; golden/RTL'de karşılığı yok.
> Yeni D kararı yok. Sonuç olumluysa D numarası ve danışman görüşü ayrıca istenir.

## Neden

- `training/diagnostics/olc_g8_stokastik.py` (04.12, çıktı `training/results/olc_g8_stokastik.txt`):
  aynı ağırlık ve aynı batch üzerinde, g8 ile float dW arasındaki kosinüs (katman ortalaması). Birikmiş değer 8 batch üzerinden.

  | Checkpoint | m_u 5 (Alg. 1 / SR) | m_u 4 | m_u 3 |
  |---|---|---|---|
  | `f2_t200_tohum2`, 30. epoch | 0,978 / 0,988 | 0,947 / 0,983 | 0,847 / 0,965 |
  | `t200_sifirdan_mu5_k4`, 200. epoch | 0,943 / 0,962 | 0,891 / 0,950 | 0,757 / 0,915 |

- Mekanizma: Shao Alg. 1, $m < 2^{bp/2}$ olan değerleri her zaman 0'a götürüyor.
  - m_u 3'te elemanların %90'ı sıfırlanıyor; kaybolan pay $\sum|G_w|$'nin %64'ü.
  - Hata yanlı: biriktirince sönmüyor (Alg. 1'de tek adım 0,753, birikmiş 0,757; SR'de 0,808 → 0,915).

## Beklenti (koşudan önce yazıldı)

- SR'nin etkisi neredeyse yalnızca m_u 4 ve 3 aşamasında (100. epoch sonrası) beklenir. m_u 5'te fark 0,01.
- `t200_sifirdan_mu5_k4` son 100 epoch'ta yalnızca +1,38 puan kazanıyor (ep91–100 72,69 → ep191–200 74,07).
  Float aynı aralıkta +2,23 kazanıyor (81,73 → 83,96). Açığın büyük kısmı (7,5 puan) zaten ilk 30 epoch'ta, m_u 5'te oluşuyor.
- **Gerçekçi beklenti küçük:** SR, int8'in son aşamasını float kadar verimli yapsa bile kazanç yaklaşık +1 puan.
  Daha fazlası ancak SR durağanlığı float'tan da fazla kırarsa olur; bu öngörülemiyor.

## Kurulum

`t200_sifirdan_mu5_k4` ile aynı; tek fark `--guncelleme sr_kesir`. Tohum 1, 200 epoch, NITI takvimi 5→4→3.

```
python egit.py --ag vgg16like --mod int --epoch 200 --goruntu_G --ae round --guncelleme sr_kesir --kesir 4 --mu 5 --cikti results/sr_kesir200 --log results/sr_kesir200.log
```

- SR'nin rastgele sayıları CUDA RNG'sinden geliyor (`torch.rand_like`); veri karıştırma CPU RNG'sinde.
  Veri sırası büyük olasılıkla t200 ile aynı. Doğrulanmadı.
- Süre: ~283 s/epoch × 200 ≈ **16 saat** (GPU tek koşu; başka GPU işi yok).

## Karar kuralı (koşudan önce, tek seed)

Ana ölçüt: ep191–200 ortalama test doğruluğu. Δ = sr_kesir − 74,07.

| Δ | Hüküm | Sonraki adım |
|---|---|---|
| ≥ +2,0 | Olumlu | 2. seed (`--tohum 2`, 16 saat), sonra DEVIATIONS kaydı + danışman |
| −1,0 … +2,0 | Belirsiz (tek seed'le hüküm yok) | "Sadakat arttı, doğruluk farkı gürültü içinde" diye raporlanır |
| ≤ −1,0 | Olumsuz | Fikir düşer |

- Bağlam olarak raporlanacak:
  - son aşama kazancı ep191–200 − ep91–100 (t200: +1,38);
  - ep91–100 sağlama değeri: t200'ün 72,69'una yakın beklenir, çünkü m_u 5'te SR farkı küçük.
- 200 epoch'luk seed variance bilinmiyor; 30 epoch'ta iki seed arası fark 2,26.

## Kod değişikliği (commit edilmedi)

- `hizli_model._guncelle`: `"sr_kesir"` kolu. G, `sru_wg` ile aynı formül; g8 yerine $\lfloor |g| + U \rfloor \cdot \mathrm{sign}(g)$, ±(2^m_u − 1) kırpma; sonra kesir yolu. `"kesir"` yolu bit bit aynı kaldı.
- `egit.py`: `--guncelleme sr_kesir` seçeneği; devamda Wk `sr_kesir` için de yükleniyor.
- Kontroller:
  - 5 `kontrol_*.py` testi (sonuç aşağıda).
  - Sonuç: 5/5 PASS.
  - Duman testi (`results/deneme_sr_kesir`, 1 epoch): test %31,78, 273 s, SAGLIK temiz, değişen ağırlık min %26,4.
    t200'ün 1. epoch'u: %30,49, 271 s, %22,6. Yalnızca "çalışıyor" anlamına gelir.
  - Birim kontrolü: kesir yolu eskisiyle aynı; G = `sru_wg` G'si; $E[g8_{SR}] = G_w/2^G$ (400 çekilişte en büyük sapma 0,105); $G_w = 0$ iken ağırlık değişmiyor.
