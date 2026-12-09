# He init deneyi (03.12.2026) — önceden yazılmış karar kuralı

**Soru (danışman, 03.12):** int8 training'in tıkanmasının sebebi weight initialization olabilir mi? ReLU'lu ağda He init
kullanılmazsa ölü nöron sayısı artar.

**Bizim durumumuz:** ağırlıklar Xavier uniform ile başlatılıyor, int8'de ardından NITI'nin `weight_quant`'ı (D88).

**Run'lardan önce bilinen (ölçüm, 03.12):**
- Aynı seed'de He ve Xavier aynı rastgele sayıları katman başına sabit bir katsayıyla ölçekler. `weight_quant` her katmanın
  en büyük ağırlığını 127'ye ölçeklediği için int8 ağırlıklar aynı kalır (vgg16like, seed 1: %99,9994 aynı), yalnız ölçek
  üsleri sw değişir (14 katmanda +2 0 1 1 1 0 0 1 1 1 1 1 1 0, toplam +11). SRU her katmanda yeniden ölçeklediği için int8
  training'de bu fark yalnız CLU'ya giren logit ölçeğini değiştirir. Başlangıçtaki ölü kanal sayısı ikisinde aynıdır.
- Float'ta He, ağırlıkların std'sini katman başına ×1,41–1,73 (ilk katman ×4,7) büyütür.
- Sağlık kayıtlı 5 int8 run'da (teşhis ayarları açık) ölü kanal en çok %2,3.

**Run'lar** (kod: `egit.py --init he`; varsayılan `xavier` bit bit eskisiyle aynı, 5 kontrol betiği PASS):

| Run | Komut | Baz (aynı seed 1, aynı takvim) | Baz ep. 25–30 |
|---|---|---|---|
| `he_float30` | `--mod float --init he --epoch 200 --dur 30` | `vgg16like_float200` | %70,43 |
| `he_int_bitexact30` | `--mod int --mu 2 --init he --epoch 200 --dur 30 --saglik_dur 0` | `vgg16like_int` | %22,82 |

**Ölçüt:** ep. 25–30 ortalama test doğruluğu, He − baz.

**Karar kuralı** (seed variance ~2,3 puan, tek seed):
- **Δ ≥ +2,5:** init etkili → aynı run'ı seed 2 ile tekrarla; int8'de etkiliyse ana sonucun ayarlarıyla da dene.
- **|Δ| < 2,5:** tek seed'le etki gösterilemedi; danışmana bu şekilde raporlanır.
- **Δ ≤ −2,5:** He daha kötü.
- Ek gözlem (karar ölçütü değil): int8 He run'ının `saglik.csv`'sindeki ölü kanal oranı; float run'larında ölü kanal 30.
  epoch ağırlıklarından ayrıca ölçülür.

**Gece sırası (03.12 ~03:00, Ego "testleri yap, sabah bakarım"; run'lar başlamadan yazıldı):**
- `he_float30` sonucu: ep. 25–30 %82,17 (Xavier %70,43, Δ +11,7) → kural gereği seed 2 tekrarı. Xavier'in seed 2 float
  run'ı olmadığı için ikisi de koşulur: `xavier_float30_tohum2`, `he_float30_tohum2` (`--tohum 2`).
- `he_int_bitexact30` Δ ≥ +2,5 ise (yalnız o zaman): ana sonucun ayarları + He, seed 1 ve 2
  (`he_tam_ayar30`, `he_tam_ayar30_tohum2`; bazlar `t200_sifirdan_mu5_k4` ep. 25–30 %62,91 ve `f2_t200_tohum2` %65,17).
  Bu ikisi hem seed tekrarı hem "kazançlar toplanıyor mu" sorusu.
- He + yalnız görüntü başına G ertelendi: Xavier'li 30 epoch'luk bazı yok (`l_tamint_goruntu_G` 25. epoch'a varmadan durmuş);
  baz + He birlikte ~5 saat.
- **02:50 güncellemesi (Ego: ~6 saat, olumlu/olumsuz dallı rota):** int8 run'ı ~05:20'de biter; GPU 5,7/6 GB dolu
  olduğu için run'lar sırayla. Float seed 2 çiftinden sonra ölü kanal ölçümü (`diagnostics/olc_olu_kanal_float.py`,
  başlangıç ve 30. epoch, Xavier ve He). Olumlu dal: yukarıdaki iki tam ayar + He run'ı (ikincisi ~10:45'te biter).
  Olumsuz dal: `he_float200` (float + He, 200 epoch, ~2,2 saat): int8'e etkisi yoksa bile float referansı (%83,91)
  Xavier yüzünden zayıf olabilir; Fig. 9 ve int8–float açığı için yeni referans adayı.
- **Run'lardan önce ölçülen (seed 1, başlangıç ağırlıkları):** ölü kanal Xavier ve He'de aynı (en çok %0,6), sıfır
  aktivasyon ikisinde de ~%50. Fark sinyal ölçeğinde: katman çıkışı std'si Xavier'de 0,16 → 0,00027 (13 ReLU boyunca
  ~600 kat söner), He'de 0,76 → 0,15. He'li float run'ı 30. epoch'ta da ölü kanal %0. Yani float'taki kazanç ölü
  nöron azalmasından değil, sinyalin sönmemesinden geliyor gibi (Xavier'in 30. epoch ölçümü seed 2 run'ından gelecek).
- int8 run'ları `--saglik_dur 0` ile (alarm run'ı durdurmasın, kayıt sürer); aritmetiği etkilemez.

## Sonuçlar (03.12 sabah)

| Run | ep. 25–30 | Baz (Xavier, aynı seed) | Δ | Kural |
|---|---|---|---|---|
| `he_float30` (seed 1) | %82,17 | `vgg16like_float200` %70,43 | +11,7 | etkili |
| `he_float30_tohum2` | %82,42 | `xavier_float30_tohum2` %73,91 | +8,5 | etkili (tekrarlandı) |
| `he_int_bitexact30` (seed 1) | %24,81 | `vgg16like_int` %22,82 | +2,0 | etki gösterilemedi |
| `he_float200` (seed 1, 200 epoch) | %81,64 | `vgg16like_float200` %70,43 | +11,2 | son %88,01, en iyi %88,26 (Xavier son %83,91; Shao ~%88) |

`he_float200` ile `he_float30` aynı seed ve ayarla ilk 30 epoch'ta %81,64 / %82,17 verdi: veri yükleyicinin rastgeleliği
yüzünden aynı seed'de ~0,5 puanlık run-run farkı. Float tavanı He ile %88,0; ana sonuçla (int8 %73,88) açık 10'dan 14,1
puana çıkar.

Ölü kanal (float, seed 2, `results/he_olu_kanal_float.txt`): başlangıçta Xavier ve He'de aynı (en çok %0,6), 30. epoch'ta
ikisinde de %0. Başlangıç logit std'si Xavier 0,00022, He 0,12. **Float'taki kazanç ölü nöron azalmasından değil, Xavier'in
BN'siz 14 katmanda sinyali söndürmesinin önlenmesinden geliyor.** int8'de etki eşik altı: `weight_quant` ve SRU her
katmanda yeniden ölçeklediği için int8 değerler init'ten bağımsız, fark yalnız CLU'daki logit ölçeğinde.
int8 He run'ında son üç ReLU katmanında ölü kanal %4–10 (bit-exact model; Xavier'li bit-exact run'ın sağlık kaydı yok,
kıyaslanamaz). Ayrı bir gözlem, karar ölçütü değil. Olumsuz dal çalıştı: `xavier_float30_tohum2_cift_kosu_bozuk` iki kuyruk
kopyasının aynı klasöre yazdığı ~3 dk'lık bozuk çıktı, sonuçlarda kullanılmadı.

He ana sonuca girerse DEVIATIONS'a yeni madde (D109) gerekir. Plan ve analiz: Claude; deney kararı: Ego, 03.12.

**Karar (03.12 sabah, Ego):** float referansı şimdilik Xavier (%83,91) kalır; He'ye çevirmek danışmana sorulacak.
RESULTS, README ve Fig. 9 değişmedi.
