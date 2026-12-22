# training/diagnostics/: ölçüm ve teşhis betikleri

> **Durum:** Ölçüm araçları; training kodu değil. Sonuçları `DEVIATIONS.md` D102'de, ayrıntısı [D102 eklerinde](../../docs/denetim/2026-11-28-d102-ekleri.md) ve [`docs/`](../../docs/) belgelerinde.
> **Ne:** int8 training'in neden float'ın gerisinde kaldığını ölçmek için yazılmış betikler, iki dönem halinde.
> Çalışma dizini `training/` (ör. `python diagnostics/olc_g8_kosinus.py`); betikler `hizli_model`/`egit`'i kendi
> konumlarından bulur, run verilerini `results/` altında arar.

## 10–25.11: öğrenme etabı ölçümleri

| Betik | Ne ölçer | Nerede anlatılıyor |
|---|---|---|
| `teshis_agirlik.py` | Başlangıç ↔ son ağırlıklar (hangi katmanlar eğitilmiş) | D102, 10.11 teşhisi (Adım 1) |
| `teshis_gradyan.py` | int8 gradient ↔ aynı ağırlıkların float gradient'i | D102, 10.11 teşhisi (Adım 2) |
| `olc_bp_gradyan.py` | Katman katman backward gradient (int8 ↔ float) | D102, 24.11 |
| `olc_g8_kosinus.py` | g8 güncellemesinin yönü, m_u'ya göre | D102, 25.11; [gece run'ları](../../docs/denetim/2026-11-25-gece-logu.md) |
| `olc_kesir_N.py` | Kesir bit sayısı N'nin ölçümle seçimi | D102, 25.11 |
| `olc_wg_tasma.py` | WG'nin int32 taşması | D102, 24.11 gece |

## 27–28.11: STE incelemesi
[`ste_study/`](ste_study/): forward pass ölçümü, Faz 1 gradient fidelity, ortak G mekanizması, K3/K4 mask arm'ları,
run watchdog'u. Ayrıntı kendi README'sinde; deney kaydı [`docs/denetim/2026-11-28-olcum-defteri.md`](../../docs/denetim/2026-11-28-olcum-defteri.md).

## 03–04.12: He init, g8 yuvarlaması, genelleme
| Betik | Ne ölçer | Nerede anlatılıyor |
|---|---|---|
| `olc_g8_stokastik.py` | g8: Shao Alg. 1 (pseudo-stochastic) ↔ gerçek stokastik yuvarlama; m_u 3/4/5, üç checkpoint | Henüz kayda geçmedi (çıktı `results/olc_g8_stokastik.txt`, yerel) |
| `olc_genelleme_egrisi.py` | Aynı eğitim doğruluğunda test (float, sr_kesir, t200; yalnızca `egri.csv`, GPU yok): açık yavaş öğrenmeden mi, genellemeden mi | Henüz kayda geçmedi (çıktı `results/genelleme_egrisi.txt` + `.png`, yerel) |
| `olc_olu_kanal_float.py` | Float ağda ölü ReLU kanalı, sıfır aktivasyon oranı, katman çıkışı std'si (He init deneyi, 03.12; CPU) | [`docs/plans/2026-12-03-he-init-deneyi.md`](../../docs/plans/2026-12-03-he-init-deneyi.md) (çıktı `results/he_olu_kanal_float.txt`, yerel) |
| `olc_margin.py` | Margin (z_doğru − en büyük diğer logit), CE, ölü oranı; eğitim seti augmentation'sız 50k + test 10k; float/int8 ep200 ve ep30 çiftleri. Ölü görüntü → margin donması hipotezi (beklenti betikte, koşudan önce) | Henüz kayda geçmedi (çıktı `results/margin.txt`, yerel) |
