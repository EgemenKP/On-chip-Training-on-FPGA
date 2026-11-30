# training/results/: run sonuçları

> **Durum:** ✅ Git'teki 10 run'ın dizini. Ana sonuç `t200_sifirdan_mu5_k4` (int8 training, teşhis ayarlarıyla, 200 epoch, test %73,88); float referansı
> `vgg16like_float200` (%83,91); donanımın bit-exact modeliyle aynı ağ `vgg16like_int` (%21,63). Diğer yedisi 30 epoch'luk teşhis
> run'larıdır, ana sonuç değildir.
> **Önemli:** ana sonuç ve teşhis run'ları golden/RTL'de olmayan ayarlarla alındı (aşağıda **kalın**: golden/RTL'de olmayan modlar, bayraklar ve mask değişiklikleri; anlamları
> [`../README.md`](../README.md) bayrak tablosunda). Bayraksız `--mod int` donanımın bit-exact modelidir.
> **Ne var:** her run klasöründe `egri.csv` (epoch başına training/test doğruluğu, test hatası, süre, m_u) ve `kaynak.txt` (kodun
> commit'i, tarih, kim onayladı). Checkpoint'ler (`durum.pt`) ve log'lar büyük olduğu için git dışı, yalnız yerelde.

Sayılar `egri.csv`'den: "son" son epoch'un, "en iyi" bütün epoch'ların en yüksek, "ep. 25–30" 25–30. epoch'ların ortalama test doğruluğu
(teşhis kıyaslarının ölçütü). 30 epoch'luk run'lar 200 epoch'luk takvimle (m_u ve öğrenme oranı takvimi aynı) başlatılıp 30. epoch'ta
durduruldu (`--epoch 200 --dur 30`), yani 200'lük run'ların ilk 30 epoch'uyla kıyaslanabilir; ana sonucun ep. 25–30 değeri bu kıyasın
referansıdır. Seed variance ~2,3 puan (aynı ayarla iki seed); ölçüm planındaki "1,5 puanın altı gürültü" kuralı bu yüzden sonradan
yetersiz bulundu (ölçüm defterinin son bölümü): 2–3 puanın altındaki tek seed'li farklar kesin sayılmamalı.

| Run | Ne sınadı | Ayarlar | Epoch | Son | En iyi | Ep. 25–30 | Anlatıldığı yer | Durum |
|---|---|---|---|---|---|---|---|---|
| `t200_sifirdan_mu5_k4` | int8 VGG16-like, sıfırdan (Shao Fig. 9'un karşılığı); 2. epoch'tan sürdürüldü (`kaynak.txt`) | `--mod int` **`--goruntu_G --ae round --guncelleme kesir --kesir 4`** `--mu 5 --epoch 200` | 200 | %73,88 | %74,60 | %62,91 | `RESULTS.md` Fig. 9; DEVIATIONS D102 ekleri; [`docs/denetim/2026-11-25-int8-av.md`](../../docs/denetim/2026-11-25-int8-av.md) | ana sonuç |
| `vgg16like_int` | Aynı ağ, donanımın bit-exact modeliyle (hiçbir teşhis ayarı yok); 24. ve 86. epoch'larda sürdürüldü (`devam_kaydi.txt`) | `--mod int --mu 2 --epoch 200` (m_u 2 → 1) | 200 | %21,63 | %31,16 | %22,82 | `RESULTS.md` Fig. 9 (ilk durum); DEVIATIONS D102 | bit-exact referans |
| `vgg16like_float200` | Aynı ağın float32 training'i (tavan) | **`--mod float`** `--epoch 200` | 200 | %83,91 | %84,10 | %70,43 | `RESULTS.md` Fig. 9; DEVIATIONS D102 eki (float tavanı) | float referansı |
| `f2_t200_tohum2` | Ana sonucun ayarı, seed 2 (seed variance) | `--mod int` **`--goruntu_G --ae round --guncelleme kesir --kesir 4`** `--mu 5 --tohum 2 --dur 30` | 30 | %66,31 | %66,31 | %65,17 | [`docs/denetim/2026-11-28-olcum-defteri.md`](../../docs/denetim/2026-11-28-olcum-defteri.md) §7 | teşhis |
| `f2_K0_karma_T1` | K0: forward int8, backward ve update float (STE) | **`--mod karma --goruntu_G --ae round`** `--dur 30` | 30 | %66,39 | %67,08 | %65,39 | [`docs/plans/2026-11-27-egitim-yolu-olcum.md`](../../docs/plans/2026-11-27-egitim-yolu-olcum.md); defter §2 | teşhis |
| `f2_K1_karma_T2` | K1: K0 + backprop hatası int8 | K0 + **`--bp_int`** | 30 | %65,40 | %65,40 | %63,42 | plan; defter §2 | teşhis |
| `f2_K2_karma_gmsyok` | K2: karma, SRU'nun ortak G'si yok (her 16'lık grup kendi ölçeğinde) | **`--mod karma --gms_yok --ae round`** `--dur 30` | 30 | %71,54 | %71,54 | %69,83 | defter §4 | teşhis |
| `f2_K3_maske` | K3: K0, ReLU-backward mask GMS öncesi LMS değerinden | K0 ayarı + **mask değişikliği** (`diagnostics/ste_study/maske_kolu.py calistir`) | 30 | %70,40 | %70,75 | %68,99 | defter §5; [`../diagnostics/ste_study/`](../diagnostics/ste_study/) | teşhis |
| `f2_K4_tam_maske` | K4: ana sonucun ayarı, mask LMS'ten | ana sonucun bayrakları + `--dur 30` + **mask değişikliği** (`diagnostics/ste_study/tam_maske.py calistir`) | 30 | %64,55 | %65,61 | %64,50 | defter §6 | teşhis |
| `f2_K4_tam_maske_tohum2` | K4, seed 2 | K4 + `--tohum 2` | 30 | %66,73 | %66,73 | %65,11 | defter §7 | teşhis |

K3 ve K4 arm'ları `hizli_model.py`'yi değiştirmez: ilgili fonksiyonu çalışma anında değiştirir (monkeypatch) ve önce bit-exact
sağlamadan geçer. `f2_K4_tam_maske_tohum2`'nin 28. epoch satırı elektrik kesintisinde `egri.csv`'den kaybolmuş, log'dan geri yazılmıştır
(`kaynak.txt`'de).

**Bu run'lardan çıkan sonuç (kısaca; ayrıntı defterde):** int8 training'in float'a göre kaybı forward pass'te değil training yolunda;
tek seed'le en güçlü sinyal SRU'nun ortak G'si (K2 − K0, karma'da ep. 25–30 ortalamasıyla +4,4 puan) ve bunun büyük kısmı ReLU-backward
mask'ten (K3 − K0, +3,6); mask düzeltmesi tam int8'de iki seed'de kazanç göstermedi (seed 1'de K4 − ana sonucun ilk 30 epoch'u = +1,6,
seed 2'de K4_tohum2 − `f2_t200_tohum2` = −0,1). Seed variance ~2,3 puan olduğu için tek seed'li yorumlar kesin
değildir.

**Grafik:** [`fig9.png`](fig9.png): Shao Fig. 9'un karşılığı, ana sonuç ve float referansının epoch'a göre test hatası.

**Git dışı (yalnız yerelde):** 22–26.11 öğrenme etabının ve önceki denemelerin run'ları (`l_*`, `av_*`, `abl_*`, `v_*`, `t3_*`,
`vgg16like_int*`, `niti_vggsmall7_b128` …). Belgelerde atıf yapılanlar adlarıyla geçer; git'e yalnız belgelerde sonucu kullanılan
bu 10 run eklendi.
