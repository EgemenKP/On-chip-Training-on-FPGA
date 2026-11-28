# Ölçüm defteri — plan: docs/plans/2026-11-27-egitim-yolu-olcum.md

> 28.11 akşamı repo'ya kopyalandı. Metindeki "scratchpad/…" betikleri artık `final/models/cifar/teshis/` altında;
> çalışma dizini `final/models/cifar`, örnek: `python teshis/maske_kolu.py test`. Kayıt olduğu gibi bırakıldı (append-only).
Ruling: worktree/TDD yok — repo kodu değişmiyor (ölçüm betikleri scratchpad'de, eğitim mevcut karma modu) — yanlışsa maliyet: yok.
Faz 1: complete (faz1_sadakat.py, 4 batch; çıktı faz1_sonuc.txt). Sağlamalar: argmax uyumu 1,0000; int E'den float dW ↔ Gw cos 1,0000.
  Başlangıç: S2 1,000 · S3kum 0,998 · S4 0,997 · S5 g3/g4/g5 0,771/0,912/0,969
  t200 son : S2 0,993 (ölü görüntü %73,7) · S3kum 0,992 (yalnız BP 0,999, CLU yayılımı 0,994) · S4 0,992 · S5 g3/g4/g5 0,763/0,912/0,968
Faz 1 Ruling: kural m_u 3'te S5'te tetiklendi (0,992→0,763, düşüş 0,23), m_u 4'te 0,08, m_u 5'te 0,02. Açık ilk 30 epochta m_u 5 altında oluştu → o dönem için hiçbir aşama tek adımda yönü bozmuyor; planın "değilse" dalı: şüphe S5 dinamiğine (momentum, adım normalizasyonu) kayar. Geç dönem (m_u 3) için S5 yuvarlaması birincil şüpheli. Faz 2 kolları (K0, K1) plandaki gibi, sıra değişmez — yanlışsa maliyet: K1'in az bilgi vermesi (~1,4 sa).
Faz 2 K0: complete (sonuc/f2_K0_karma_T1, 30 epoch, 118 s/ep, bekçi temiz). 30. epoch test 66,39 (eğitim 70,76); 25.: 67,08. Kural "K0 ≤ 68" tetiklendi → int8 ileri geçişle eğitim (STE) maliyetli: float 72,2 − K0 66,4 = 5,8 puan; Faz 3'ten önce incelenecek.
  Not: float200 ve K0 ilk 4 epoch'ta aynı yavaş başlangıç (test ~12–14) → 30. epoch kıyası adil. Tam int ilk epoch'ta %30 (farklı güncelleme dinamiği).
Faz 2 K1: başladı 18:07 (sonuc/f2_K1_karma_T2), bekçi b8gtvp94r.

## Faz 2 K1 (karma T2 = K0 + BP int8), bitti 27.11 ~19:35, bekçi kod 0 (BITTI), alarm yok
- ep30 test 65,40 / eğitim 68,78; 171 s/epoch.
- Önceden yazılan kurallar (ep30 tek değer):
  - K0 − K1 = 66,39 − 65,40 = 0,99 < 1,5 → BP int8 payı GÜRÜLTÜ sınırında (kural tetiklenmedi).
  - K1 − 63,5 = 1,92 ≥ 1,5 → kalan pay S2+S4+S5'te → Faz 3 (kural tetiklendi).
- Sağlamlık kontrolü (SONRADAN eklendi, önceden yazılmadı; karar kuralı değil): ep25–30 ortalama test
  float 70,43 · K0 65,39 · K1 63,42 · tam int 62,91 → float→K0 5,0; K0→K1 2,0; K1→int 0,5.
  Eğitim doğruluğu ep30: 74,68 / 70,76 / 68,78 / 67,24.
- Ruling: son ~3 puanın BP (S3) ile CLU+WG+güncelleme (S2+S4+S5) arasındaki bölüşümü tek tohumla ÇÖZÜLMEDİ —
  ep30 değeri ve 6 epoch ortalaması zıt yönü gösteriyor. Sağlam olan: açığın en büyük parçası (~5–6 / ~8 puan)
  float→K0, yani int8 ileri geçişten STE ile eğitmek. Maliyet (yanlışsa): Faz 3 yanlış aşamaya odaklanır.
- Faz 3 ve STE incelemesi kod değişikliği ister → Ego + danışman onayı. Burada duruldu.

## STE incelemesi — karar analizi (27.11 akşam, Ego "önce STE", "objektif en doğru karara kadar analiz et")
- Tekrarlanabilirlik gürültüsü: float30 ve float200 aynı tohum + aynı lr ile ep1–15 aynı koşu olmalı; fark ep5–15 ort.
  |Δ| ~0,6, en çok 1,47 (cuDNN belirlenimsizliği). Tohum varyansı ölçülmedi (bundan büyük olabilir).
- Önceki ipucu kıyaslanabilir: K0 (ae round) ep10 42,32 ≈ l_goruntu_G (ae alg1) 41,96 → ae farkı ep10'da önemsiz.
  ep5–10 ort. float200'den açık: gms_yok (l_gms) ~1,1 · K0 ~4,0 · goruntu_G (l_) ~5,8.
- Mekanizma (gms_mekanizma.py, 2 batch, salt okuma): STE maskesinin kestiği pozitif aktivasyon oranı, kat 1–13 ort.:
  başlangıç T1 8,7% · K0 3,9% · gms_yok 0,9%; K0 30. ep: T1 19,2% · K0 7,9% (kat 1: 21%, 2: 14%) · gms_yok 1,3%.
  Göreli L2 hata K0 30. ep 3,3% vs gms_yok 0,8%. Sıra (T1 > K0 > gms_yok) ep10 doğruluk sırasıyla (28 < 42 < 46,5) uyumlu.
  K0'da kesilen oran eğitimle büyüyor, gms_yok'ta sabit. Eşzamanlılık, nedensellik değil.
- Süre düzeltmesi: gms_yok 286 s/epoch (l_gms) → 30 epoch ~2,4 sa (önceki "~1 sa" tahminim yanlıştı). Bekçi epoch sınırı 450 s olmalı.
- K2 karar kuralları (SONUÇTAN ÖNCE; birincil ölçü ep25–30 ort. test; ep30 ve eğitim doğruluğu ikincil raporlanır):
  K0 65,39 · float 70,43 · açık 5,04; kapanma payı = (K2 − 65,39) / 5,04.
  - K2 ≥ 68,9 (≥ %70) → STE maliyetinin çoğu görüntü içi ortak G (GMS).
  - K2 ≤ 66,9 (K0'a 1,5 içinde) → 30 epochta neden GMS değil → B kolları (W-yalnız, akt.-yalnız, maske nicem-öncesi).
  - Arada → kısmi pay raporlanır; kalanı için B Ego'nun kararına.
  - Çökme (assert 2^32) ≥ 15 epochtan sonra olursa yedek pencere ep11–15: K0 47,61 · float 53,49 · açık 5,88;
    ≥ 51,7 → GMS çoğu; ≤ 49,1 → değil. 15'ten önce çökerse sonuç yok sayılır, rapor edilir.
- K2 başladı 27.11 22:03 (sonuc/f2_K2_karma_gmsyok), ep1 283 s, test 12,29; bekçi 450/600; tahmini bitiş ~00:30. Not: Git Bash 'ps' Windows python'unu görmüyor → süreç kontrolü PowerShell (Win32_Process) ile.

## K2 sonucu (bitti 28.11 ~00:20, çıkış kodu 0, 30 epoch, ~277 s/epoch)
- ep25–30 ort. test 69,83 (float 70,43 · K0 65,39) → kapanma payı (69,83 − 65,39) / 5,04 = %88.
- KURAL TETİKLENDİ (≥ 68,9): K0'daki STE maliyetinin çoğu görüntü içi ortak G (GMS).
- İkincil: ep30 71,54 (float 72,17, K0 66,39); eğitim ort. 72,07 (float 72,80); ep11–15 52,11 (float 53,49, K0 47,61 → %77).
  Üç pencere aynı yönde.
- Sınır: tek tohum; tohum varyansı ölçülmedi. gms_yok Shao'dan sapma (grup başına üs); yalnızca karma (float geri/güncelleme)
  modunda gösterildi, tam int8'de denenmedi (hizli_model'de bu mod yok → kod değişikliği, danışman onayı).
- Güncel ayrıştırma (ep25–30 ort.): float 70,4 → K0 65,4 (−5,0; bunun ~4,4'ü GMS) → K1 63,4 (−2,0, BP int8) → tam int 62,9 (−0,5).

## K3 maske kolu (28.11, Ego "test amaçlı koş, geri dönülemez duruma girme")
- Repo dosyaları değişmedi. scratchpad/maske_kolu.py: karma.KarmaKatman'ı çalışma anında MaskeKatman ile değiştirir;
  K0'dan tek fark ReLU-geri maskesi ham LMS çıkışından (c8 > 0) — D86'daki GMS'li değer yerine. Çıktı sonuc/f2_K3_maske/.
- Sağlama PASS (cudnn deterministik, 2 batch × {başlangıç, K0 ep30}): MASKE=gms ↔ karma.py logit + 14 dW bit bit aynı;
  MASKE=lms ileri aynı; dW cos(lms, gms) başlangıç ort ~0,94, K0 ep30 ort ~0,987 → maske gradyanı gerçekten değiştiriyor.
- Karar kuralları (SONUÇTAN ÖNCE; ep25–30 ort. test): K0 65,39 · K2 69,83 · GMS etkisi 4,44; maske payı = (K3 − 65,39) / 4,44.
  - K3 ≥ 68,5 (≥ %70) → ortak G maliyetinin çoğu gradyan maskesinde → Shao içinde kalan aday (D86 değişikliği) güçlü.
  - K3 ≤ 66,9 (K0'a 1,5 içinde) → maske değil; maliyet ileri geçiş hassasiyetinde → düzeltme sapma gerektirir.
  - Arada → iki etki paylaşıyor; pay raporlanır.
  - Çökme ≥ 15. epochtan sonra: yedek ep11–15 (K0 47,61 · K2 52,11): ≥ 50,8 / ≤ 49,1. 15'ten önce: sonuç yok.

### K3 sonucu (28.11, 01:52; 30/30 epoch, bekçi temiz, repo kodu değişmedi)
- ep25–30 ort. **68,99** · ep30 70,40 · ep11–15 51,25 (yedek eşik ≥ 50,8 ile tutarlı).
- Kıyas: K0 65,39 · K2 69,83 · float 70,43.
- Maske payı = (68,99 − 65,39) / 4,44 = **0,81**.
- **Kural tetiklendi: K3 ≥ 68,5 → ortak G maliyetinin çoğu ReLU-geri maskesinde.** Maskeyi GMS'li çıkış yerine LMS ham değerinden (c8 > 0) almak = D86 değişikliği; Shao içinde kalan aday.
- Sınırlar: tek tohum; eşiğin 0,49 üstünde (tohum varyansı ölçülmedi); ep26'da 65,53'e tek epoch düşüş; yalnızca karma modda (geri/güncelleme float), tam int8'de denenmedi. LMS değerinin geri geçişte donanımda gerçekten erişilebilir olduğu D78/Shao metniyle teyit edilmeli.

## K4 — tam int8 + LMS maskesi (28.11; Ego "Evet, başlat"). Kurallar SAĞLAMADAN ve KOŞUDAN ÖNCE yazıldı.
- Betik: scratchpad/tam_maske.py (H._goruntu_adim çalışma anında _adim_lms ile değişir; repo kodu aynı, HEAD 3864d86 = t200'ün kodu).
- Tek fark t200'e göre: BP ReLU-geri maskesi GMS'li aktivasyon yerine LMS c8 > 0. Komut t200 ile aynı + `--dur 30`.
- Sağlama: MASKE=gms ↔ H._goruntu_adim bit bit (A, E, s_a, s_e, G, W, Wk); MASKE=lms ileri aynı. FAIL → koşu yok.
- **Kapı:** t200 son ağırlıklarında ortalama kesilen pozitif (LMS>0, GMS'li = 0; kat 1–13) < %1 → mekanizma tam int8'de
  yok sayılır, GPU koşusu yapılmaz.
- **Karar (ep25–30 ort., referans t200 62,91, gürültü 1,5):** ≥ 64,4 → kazanç tam int8'e taşınıyor (D86 değişikliği
  önerisi güçlü). < 64,4 → taşındığı gösterilemedi (K3 yalnızca teşhis; BP etkileşimi ayrıca incelenmeli).
- Çökme ≥ 15. epochtan sonra: ep11–15 ort. ≥ 54,1 (t200 52,56) → taşınıyor; altı → gösterilemedi. 15'ten önce: sonuç yok.
- Sayı tahmini yok.

### K4 sonucu (28.11, 04:54; 30/30 epoch, bekçi temiz, SAGLIK alarmı 0, repo kodu değişmedi)
- ep25–30 ort. **64,50** · ep30 64,55 · ep11–15 53,44. Referans t200: 62,91 · 63,48 · 52,56. Fark +1,59 (ort.).
- **Kural, yazıldığı gibi: 64,50 ≥ 64,4 → "kazanç tam int8'e taşınıyor" tetiklendi. AMA eşiğin yalnızca 0,10 üstünde.**
  Gürültü sınırı 1,5 tek tohumla seçilmişti; bu sonuç sınırda, güçlü kanıt değil, zayıf destek olarak raporlanır.
- Karma moddaki kazanç (K3 − K0 = +3,6) tam int8'de yaklaşık yarıya iniyor (+1,6). BP int8 vb. ile etkileşim var ya da
  kazanç tam int8'de daha küçük; tek tohumla ayırt edilemez.
- Sağlık ep30: ölü görüntü %5,1 (t200 %4,4); diğer göstergeler benzer.
- Sonraki doğal adım (yapılmadı, onay gerekir): tohum tekrarı (t200 ve K4, tohum 2; ~2×2,4 sa GPU).

## Tohum tekrarı (28.11, Ego "Tohum tekrarı başlat"). Kurallar KOŞUDAN ÖNCE yazıldı.
- Sıralı: (A) t200 tohum 2 = `egit.py --mod int --goruntu_G --ae round --guncelleme kesir --mu 5 --kesir 4 --epoch 200 --dur 30 --tohum 2`
  → sonuc/f2_t200_tohum2; ardından (B) K4 tohum 2 = aynı komut tam_maske.py calistir ile → sonuc/f2_K4_tam_maske_tohum2.
  `--tohum` başlatmayı ve veri sırasını değiştirir. Kod HEAD 3864d86, değişmedi. A çökerse B başlamaz.
- Ölçü: ep25–30 ort. Çift farkları d1 = K4 − t200 (tohum 1) = +1,59; d2 = K4_t2 − t200_t2.
- **Karar:**
  - d2 > 0 ve (d1 + d2)/2 ≥ 1,5 → kazanç tam int8'e taşınıyor, iki tohumda tutarlı.
  - d2 > 0 ama (d1 + d2)/2 < 1,5 → yön tutarlı ama etki gürültü sınırının altında: "küçük".
  - d2 ≤ 0 → tutarsız; taşındığı gösterilemedi (tohum 1 sonucu şans olabilir).
- Yan ölçü: |t200_t2 − t200_t1| ve |K4_t2 − K4_t1| → tohum varyansının ilk kaba tahmini (1,5 sınırının sağlaması).
- Çökme: B 15. epochtan sonra çökerse ep11–15 ile aynı kurallar (d1' = 53,44 − 52,56 = +0,88), eşik ortalama ≥ 1,5 yerine
  yalnızca yön (d2' > 0) raporlanır; A çökerse karar yok. Sayı tahmini yok.

### Tohum tekrarı sonucu (28.11, 17:15)
- Elektrik kesintisi: t200_t2 07:19'da 30/30 bitmişti. K4_t2 28. epochta kesildi; durum.pt (ep28) sağlam, egri.csv'nin 28. satırı
  kaybolmuştu → log'dan geri yazıldı (yedek sonuc/yedek_K4t2_elektrik/), --devam ile 29–30 koşuldu (son 2 epochta veri sırası farklı).
- ep25–30 ort.: t200 t1 62,91 · K4 t1 64,50 · t200 t2 65,17 · K4 t2 65,11.
- d1 = +1,59, **d2 = −0,06**, ortalama +0,77.
- **Kural, yazıldığı gibi: d2 ≤ 0 → tutarsız; LMS maskesinin tam int8'de kazandırdığı GÖSTERİLEMEDİ.** K4 tohum 1 sonucu tohum
  gürültüsü içinde.
- **Tohum varyansı:** t200 iki tohum arası 2,26 puan (K4: 0,61). 1,5'lik gürültü sınırı küçük kalmış. Sonuç: tek tohumla
  verilen bütün Faz 2 kararları (K0, K1, K2, K3 farkları) bu ölçekte yeniden değerlendirilmeli. K2 − K0 (4,4) ve K3 − K0 (3,6)
  2,26'dan büyük ama tek tohumda; K0 → K1 (2,0) ve K1 → tam int (0,5) gürültü içinde.
