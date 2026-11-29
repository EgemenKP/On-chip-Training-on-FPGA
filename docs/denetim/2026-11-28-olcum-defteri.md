# Ölçüm defteri: STE incelemesi ve seed tekrarı (27–28.11.2026)

> **Durum:** ⚠️ Kayıt doğru: her deneyin karar kuralı sonuçtan önce yazıldı, sayılar `results/*/egri.csv` dosyalarından.
> Ama K1, K2 ve K3'ün yorumları tek seed'le verildi; defterin son bölümündeki seed tekrarı seed variance'ın ~2,3 puan olduğunu
> gösterdi ve bu yorumları zayıflattı. En güncel değerlendirme son bölümde.
> **Soru:** int8 training'in float'a göre kaybettiği puanlar training adımının neresinde doğuyor? Özellikle int8 forward ile
> eğitmenin (STE) maliyeti nereden geliyor ve tam int8'de düzeltilebilir mi?
> **Kısa sonuç:** Karma modda kaybın en büyük parçası SRU'nun görüntü içi ortak G'si (K2: +4,4) ve bunun büyük kısmı ReLU-backward
> mask'inden (K3: +3,6), ama tek seed. Mask düzeltmesi tam int8'de iki seed'de kazanç göstermedi (K4: +1,6 / −0,1). Aynı kodun iki
> seed'i 2,3 puan ayrışıyor.
> **Önceki / sonraki:** önce: [training yolu ölçüm planı](../plans/2026-11-27-egitim-yolu-olcum.md) · sonra: danışman görüşmesi (açık)

## Bu defter nasıl okunmalı

Her deney aynı sırayla yazıldı: **neden** → **kural (sonuçtan önce)** → **sonuç** → **değerlendirme**. Kuralların sonuçtan önce
yazılması, sonuca bakıp yorum uydurmayı engellemek içindi. Ölçümlerin ortak ayarı: 30 epoch, `--epoch 200 --dur 30` (200 epoch'luk
lr takvimi), seed 1. Birincil ölçü (STE incelemesinden itibaren): **ep25–30 ortalama test doğruluğu**, çünkü tek epoch güvenilir
değil.

**Arm'lar:**

| Arm | İçerik | Klasör |
|---|---|---|
| Float | float her şey | `results/vgg16like_float200` (ilk 30 epoch) |
| K0 | karma: int8 forward (görüntü başına G, `--ae round`), float backward/update | `results/f2_K0_karma_T1` |
| K1 | K0 + backprop error int8 (`--bp_int`) | `results/f2_K1_karma_T2` |
| K2 | K0 ama ortak G yok (`--gms_yok`, her 16'lık grup kendi ölçeğinde) | `results/f2_K2_karma_gmsyok` |
| K3 | K0 ama ReLU-backward mask GMS öncesi LMS değerinden | `results/f2_K3_maske` |
| K4 | tam int8 (t200 ayarı) ama mask LMS'ten | `results/f2_K4_tam_maske`, `..._tohum2` |
| t200 | tam int8 referansı: seed 1 = sıfırdan 200 epoch run'ının ilk 30 epoch'u; seed 2 = aynı ayarla ayrı 30 epoch run'ı | `results/t200_sifirdan_mu5_k4`, `f2_t200_tohum2` |

Betikler: `training/diagnostics/ste_study/` (çalışma dizini `training`, örnek: `python diagnostics/ste_study/maske_kolu.py test`). Defterin
ilk hâlinde betikler geçici klasördeydi; 28.11 akşamı repo'ya taşındı.

## 1. Faz 1: tek adım gradient fidelity

**Neden:** her aşamanın (S2 CLU, S3 BP, S4 WG, S5 g8 update) tek adımda gradient yönünü ne kadar bozduğunu görmek
(`diagnostics/ste_study/faz1_sadakat.py`, 4 batch; çıktı `diagnostics/ste_study/faz1_sonuc.txt`). Repo kodu değişmedi; ölçüm betikleri ve mevcut karma modu
yeterli olduğu için ayrı bir test altyapısı kurulmadı.

**Sağlamalar:** argmax uyumu 1,0000; int E'den hesaplanan float dW ↔ int Gw cosine 1,0000.

**Sonuç (katman ortalaması cosine):**
- Başlangıç: S2 1,000 · S3 (birikimli) 0,998 · S4 0,997 · S5 g3/g4/g5 0,771/0,912/0,969
- t200 son: S2 0,993 (ölü görüntü %73,7: CLU hatası tümden 0 olan, yani ağın kusursuz bildiği görüntülerin oranı) · S3 (birikimli) 0,992 (yalnız BP 0,999, CLU yayılımı 0,994) · S4 0,992 · S5 g3/g4/g5
  0,763/0,912/0,968

**Değerlendirme:** "≥ 0,2 düşen aşama" kuralı yalnız m_u 3'te S5'te tetiklendi (0,992 → 0,763, düşüş 0,23); m_u 4'te 0,08, m_u
5'te 0,02. Açık ilk 30 epoch'ta, yani m_u 5 döneminde oluşuyor → o dönemde hiçbir aşama tek adımda yönü bozmuyor. Planın
"değilse" dalı: şüphe S5 dinamiğine (momentum, adım normalizasyonu) kayar. Geç dönem (m_u 3) için S5 yuvarlaması birincil
şüpheli. Faz 2 arm'ları plandaki sırayla koşuldu (yanlış çıkarsa maliyet: K1'in az bilgi vermesi, ~1,4 sa).

## 2. Faz 2: K0 ve K1

**K0** (30 epoch, 118 s/epoch, watchdog temiz): 30. epoch test 66,39 (training 70,76); 25. epoch 67,08. Kural "K0 ≤ 68"
tetiklendi → **int8 forward ile eğitmek (STE) maliyetli**: float 72,2 − K0 66,4 = 5,8 puan; Faz 3'ten önce incelenecek. Not:
float200 ve K0 ilk 4 epoch'ta aynı yavaş başlangıcı yapıyor (test ~12–14) → 30. epoch kıyası adil. Tam int ilk epoch'ta %30
(farklı güncelleme dinamiği).

**K1** (27.11, 18:07 → ~19:35, 171 s/epoch, watchdog kod 0, alarm yok): ep30 test 65,40 / training 68,78. Önceden yazılan
kurallar (ep30 tek değer):
- K0 − K1 = 66,39 − 65,40 = 0,99 < 1,5 → BP int8 payı gürültü sınırında (kural tetiklenmedi).
- K1 − 63,5 = 1,92 ≥ 1,5 → kalan pay S2 + S4 + S5'te → Faz 3 (kural tetiklendi).

**Sağlamlık kontrolü (sonradan eklendi, karar kuralı değil):** ep25–30 ortalama test float 70,43 · K0 65,39 · K1 63,42 · tam int
62,91 → float→K0 5,0; K0→K1 2,0; K1→int 0,5. Training doğruluğu ep30: 74,68 / 70,76 / 68,78 / 67,24.

**Değerlendirme:** son ~3 puanın BP (S3) ile CLU + WG + update (S2 + S4 + S5) arasındaki bölüşümü tek seed'le çözülmedi; ep30
değeri ve 6 epoch ortalaması zıt yönü gösteriyor. Sağlam görünen: açığın en büyük parçası (~5–6 / ~8 puan) float→K0, yani int8
forward'dan STE ile eğitmek. Faz 3 ve STE incelemesi kod değişikliği ister → Ego + danışman onayı; burada duruldu.

## 3. STE incelemesi: hazırlık analizi (27.11 akşam; Ego: "önce STE", "objektif en doğru karara kadar analiz et")

- **Tekrarlanabilirlik gürültüsü:** float30 ve float200 aynı seed + aynı lr ile ep1–15'te aynı run olmalı; fark ep5–15 ort. |Δ|
  ~0,6, en çok 1,47 (cuDNN nondeterminism). Seed variance o gün ölçülmemişti (bundan büyük olabileceği not edildi).
- **Önceki ipucu kıyaslanabilir:** K0 (ae round) ep10 42,32 ≈ l_goruntu_G (ae alg1) 41,96 → ae farkı ep10'da önemsiz. ep5–10
  ortalamasında float200'den açık: gms_yok (l_gms) ~1,1 · K0 ~4,0 · goruntu_G (l_) ~5,8.
- **Mekanizma** (`diagnostics/ste_study/gms_mekanizma.py`, 2 batch, salt okuma): STE mask'inin kestiği pozitif activation oranı, layer 1–13 ort.:
  başlangıç T1 8,7% · K0 3,9% · gms_yok 0,9%; K0 30. epoch: T1 19,2% · K0 7,9% (layer 1: 21%, layer 2: 14%) · gms_yok 1,3%.
  Göreli L2 hata K0 30. epoch 3,3% / gms_yok 0,8%. Sıra (T1 > K0 > gms_yok) ep10 doğruluk sırasıyla (28 < 42 < 46,5) uyumlu. K0'da
  kesilen oran training'le büyüyor, gms_yok'ta sabit. Bu eşzamanlılık; nedensellik değil.
- **Süre düzeltmesi:** gms_yok 286 s/epoch (l_gms) → 30 epoch ~2,4 sa (önceki "~1 sa" tahmini yanlıştı). Watchdog epoch sınırı
  450 s.

## 4. K2: ortak G'yi kaldırmak

**Kural (sonuçtan önce; birincil ölçü ep25–30 ort. test; ep30 ve training ikincil):** K0 65,39 · float 70,43 · açık 5,04;
kapanma payı = (K2 − 65,39) / 5,04.
- K2 ≥ 68,9 (≥ %70) → STE maliyetinin çoğu görüntü içi ortak G (GMS).
- K2 ≤ 66,9 (K0'a 1,5 içinde) → 30 epoch'ta neden GMS değil → B arm'ları (W-yalnız, aktivasyon-yalnız, mask nicem-öncesi).
- Arada → kısmi pay raporlanır; kalanı için B Ego'nun kararına.
- Çökme (assert 2^32) ≥ 15 epoch'tan sonra olursa yedek pencere ep11–15: K0 47,61 · float 53,49 · açık 5,88; ≥ 51,7 → GMS
  çoğu; ≤ 49,1 → değil. 15'ten önce çökerse sonuç yok sayılır.

**Run:** 27.11 22:03 → 28.11 ~00:20 (`results/f2_K2_karma_gmsyok`), ep1 283 s, test 12,29; ~277 s/epoch, çıkış kodu 0; watchdog
450/600. Not: Git Bash `ps` Windows Python sürecini görmüyor → süreç kontrolü PowerShell (Win32_Process) ile.

**Sonuç:** ep25–30 ort. test **69,83** (float 70,43 · K0 65,39) → kapanma payı (69,83 − 65,39) / 5,04 = **%88**. Kural tetiklendi
(≥ 68,9): K0'daki STE maliyetinin çoğu görüntü içi ortak G. İkincil: ep30 71,54 (float 72,17, K0 66,39); training ort. 72,07
(float 72,80); ep11–15 52,11 (float 53,49, K0 47,61 → %77). Üç pencere aynı yönde.

**Sınır:** tek seed. gms_yok Shao'dan sapma (grup başına exponent saklamak); yalnız karma modda gösterildi, tam int8'de denenmedi
(`hizli_model`'de bu mod yok → kod değişikliği ve danışman onayı gerekir). Ara ayrıştırma (ep25–30 ort.): float 70,4 → K0 65,4
(−5,0; bunun ~4,4'ü GMS) → K1 63,4 (−2,0, BP int8) → tam int 62,9 (−0,5).

## 5. K3: ReLU-backward mask'i GMS öncesi değerden almak (karma)

**Neden:** ortak G iki yoldan zarar verebilir: (a) forward'da küçük grupların hassasiyeti düşer, (b) STE mask'i GMS'te 0'a düşen
küçük pozitiflerin gradient'ini keser. K3 yalnız (b)'yi kaldırır. (b) baskınsa düzeltme Shao'nun içinde kalır: mask kaynağı bizim
D86 kararımız; D78'e göre LMS değeri buffer'da duruyor.

**Kurulum:** `diagnostics/ste_study/maske_kolu.py`, `karma.KarmaKatman`'ı çalışma anında `MaskeKatman` ile değiştirir; K0'dan tek fark mask'in ham
LMS çıkışından (c8 > 0) alınması. Repo dosyaları değişmedi (Ego: "test amaçlı koş, geri dönülemez duruma girme"). **Sağlama
PASS** (deterministic cuDNN, 2 batch × {başlangıç, K0 ep30}): MASKE=gms ↔ `karma.py` logit + 14 dW bit-exact; MASKE=lms forward
aynı; dW cos(lms, gms) başlangıçta ort ~0,94, K0 ep30'da ~0,987 → mask gradient'i gerçekten değiştiriyor.

**Kural (sonuçtan önce; ep25–30 ort.):** K0 65,39 · K2 69,83 · GMS etkisi 4,44; mask payı = (K3 − 65,39) / 4,44.
- K3 ≥ 68,5 (≥ %70) → ortak G maliyetinin çoğu mask'te → Shao içinde kalan aday (D86 değişikliği) güçlü.
- K3 ≤ 66,9 (K0'a 1,5 içinde) → mask değil; maliyet forward hassasiyetinde → düzeltme sapma gerektirir.
- Arada → iki etki paylaşıyor; pay raporlanır.
- Çökme ≥ 15. epoch'tan sonra: yedek ep11–15 (K0 47,61 · K2 52,11): ≥ 50,8 / ≤ 49,1. 15'ten önce: sonuç yok.

**Sonuç (28.11 01:52; 30/30 epoch, watchdog temiz):** ep25–30 ort. **68,99** · ep30 70,40 · ep11–15 51,25 (yedek eşikle tutarlı).
Mask payı = (68,99 − 65,39) / 4,44 = **0,81**. Kural tetiklendi: ortak G maliyetinin çoğu ReLU-backward mask'inde.

**Sınır:** tek seed; eşiğin 0,49 üstünde; ep26'da tek epoch 65,53'e düşüş; yalnız karma modda. LMS değerinin backward'da
donanımda erişilebilir olduğu D78'e dayanan bir varsayım.

## 6. K4: aynı mask düzeltmesi tam int8'de

**Kurulum:** `diagnostics/ste_study/tam_maske.py`, `H._goruntu_adim`'ı çalışma anında `_adim_lms` ile değiştirir; repo kodu aynı (HEAD 3864d86,
t200'ün kodu). t200'den tek fark: BP ReLU-backward mask'i GMS'li aktivasyon yerine LMS c8 > 0. Komut t200 ile aynı + `--dur 30`.
Kurallar sağlamadan ve run'dan önce yazıldı.
- Sağlama: MASKE=gms ↔ `H._goruntu_adim` bit-exact (A, E, s_a, s_e, G, W, Wk); MASKE=lms forward aynı. FAIL → run yok.
  Sonuç: PASS.
- **Kapı:** t200 son ağırlıklarında ortalama kesilen pozitif (LMS > 0, GMS'li = 0; layer 1–13) < %1 → mekanizma tam int8'de yok
  sayılır, GPU run'ı yapılmaz. Ölçülen %4,47 → kapı açık.
- **Karar (ep25–30 ort., referans t200 62,91, gürültü 1,5):** ≥ 64,4 → kazanç tam int8'e taşınıyor (D86 değişikliği önerisi güçlü).
  < 64,4 → taşındığı gösterilemedi (K3 yalnız teşhis; BP etkileşimi ayrıca incelenmeli).
- Çökme ≥ 15. epoch'tan sonra: ep11–15 ort. ≥ 54,1 (t200 52,56) → taşınıyor; altı → gösterilemedi. 15'ten önce: sonuç yok.
- Sayı tahmini yapılmadı.

**Sonuç (28.11 04:54; 30/30 epoch, watchdog temiz, sağlık alarmı 0):** ep25–30 ort. **64,50** · ep30 64,55 · ep11–15 53,44.
Referans t200: 62,91 · 63,48 · 52,56. Fark +1,59 (ort.). Kural yazıldığı gibi tetiklendi (64,50 ≥ 64,4), **ama eşiğin yalnız
0,10 üstünde**; gürültü sınırı tek seed'le seçildiği için zayıf destek olarak raporlandı. Karma moddaki kazanç (K3 − K0 = +3,6)
tam int8'de yaklaşık yarıya iniyor (+1,6); ya BP int8 vb. ile etkileşim var ya da kazanç tam int8'de daha küçük, tek seed'le
ayırt edilemez. Sağlık ep30: ölü görüntü %5,1 (t200 %4,4); diğer göstergeler benzer.

## 7. Seed tekrarı (Ego: "Tohum tekrarı başlat")

**Kurulum (kurallar run'dan önce):** sıralı (A) t200 seed 2 = `egit.py --mod int --goruntu_G --ae round --guncelleme kesir --mu 5
--kesir 4 --epoch 200 --dur 30 --tohum 2` → `results/f2_t200_tohum2`; ardından (B) K4 seed 2 = aynı komut `tam_maske.py calistir`
ile → `results/f2_K4_tam_maske_tohum2`. `--tohum` başlatmayı ve data shuffle sırasını değiştirir. Kod HEAD 3864d86, değişmedi. A
çökerse B başlamaz.

**Ölçü:** ep25–30 ort. çift farkları d1 = K4 − t200 (seed 1) = +1,59; d2 = K4_t2 − t200_t2.

**Karar:**
- d2 > 0 ve (d1 + d2)/2 ≥ 1,5 → kazanç tam int8'e taşınıyor, iki seed'de tutarlı.
- d2 > 0 ama (d1 + d2)/2 < 1,5 → yön tutarlı ama etki gürültü sınırının altında: "küçük".
- d2 ≤ 0 → tutarsız; taşındığı gösterilemedi (seed 1 sonucu şans olabilir).
- Yan ölçü: |t200_t2 − t200_t1| ve |K4_t2 − K4_t1| → seed variance'ın ilk kaba tahmini (1,5 sınırının sağlaması).
- Çökme: B 15. epoch'tan sonra çökerse ep11–15 ile aynı kurallar (d1' = 53,44 − 52,56 = +0,88), eşik ortalama ≥ 1,5 yerine
  yalnız yön (d2' > 0); A çökerse karar yok. Sayı tahmini yok.

**Elektrik kesintisi:** t200_t2 07:19'da 30/30 bitmişti. K4_t2 28. epoch'ta kesildi; checkpoint (`durum.pt`, ep28) sağlam, `egri.csv`'nin
28. satırı kaybolmuştu → log'dan geri yazıldı (yedek `results/yedek_K4t2_elektrik/`, yalnız yerelde), `--devam` ile 29–30 koşuldu
(son 2 epoch'ta data shuffle sırası kesintisiz run'dan farklı).

**Sonuç (28.11 17:15):** ep25–30 ort.: t200 t1 62,91 · K4 t1 64,50 · t200 t2 65,17 · K4 t2 65,11. d1 = +1,59, **d2 = −0,06**,
ortalama +0,77. Kural yazıldığı gibi: **d2 ≤ 0 → tutarsız; LMS mask'inin tam int8'de kazandırdığı gösterilemedi.** K4'ün seed 1
sonucu seed gürültüsü içinde.

## Güncel değerlendirme (seed tekrarından sonra)

- **Seed variance:** t200'ün iki seed'i arası 2,26 puan (K4'te 0,61). Önceki 1,5'lik gürültü sınırı küçük kalmış.
- **Bu yüzden tek seed'le verilen Faz 2 kararları (K0, K1, K2, K3 farkları) bu ölçekte yeniden okunmalı:** K2 − K0 (4,4) ve
  K3 − K0 (3,6) 2,26'dan büyük ama tek seed; K0 → K1 (2,0) ve K1 → tam int (0,5) gürültü içinde. Float − K0 (5,0) da tek seed.
- **Değişmeyen:** forward pass temsilde kayıpsız; kayıp training yolunda; açığın oluştuğu ilk 30 epoch'ta (m_u 5) tek adımda
  yönü bozan aşama yok (Faz 1).
- **Açık:** K2/K3'ün ikinci seed'le doğrulanması ve neden karma kazancının tam int8'e taşınmadığı. Hangi yöne gidileceği danışmana
  sorulacak. D86 değişmedi; yeni D kararı yok.

## Kim / ne zaman
27–28.11: deney tasarımı, karar kuralları, betikler ve run'ların yürütülmesi Claude; her run'ın onayı ve seed tekrarı kararı Ego.
Kanonik kayıt: `DEVIATIONS.md` D102, 26–28.11 ekleri.
