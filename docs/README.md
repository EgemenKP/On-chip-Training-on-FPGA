# docs/: int8 training çalışmasının belgeleri

Bu klasör, Shao (ISVLSI 2021) int8 on-chip training hızlandırıcısının **yazılım modelinde** yapılan training deneylerini
anlatır. Donanım (RTL) tarafı ayrı: ana [README](../README.md) ve `DEVIATIONS.md`.

## Kısa bağlam

Donanımın bit-exact yazılım modeliyle (`training/hizli_model.py`) VGG16-like ağ CIFAR-10'da int8 eğitildi.
Başlangıçta 200 epoch'ta yalnız %21,6'ya ulaşabiliyordu. 22–26.11 arasındaki "öğrenme etabı" bunu üç değişiklikle
düzeltti: SRU'nun ortak üssünü görüntü başına almak, a/e için round-to-nearest ve kesir bitli weight update (m_u 5 +
kesir 4). Ayrıca bir taşma hatası bulundu. Sonuç: sıfırdan 200 epoch tam int8 **%73,9**; aynı ağın float training'i
**%83,9**. 27–28.11'de kalan 10 puanlık açığın nerede doğduğu ölçüldü. Bu ayarlar şu an yalnız yazılım modelinin teşhis
bayrakları; donanıma (golden/RTL) taşınmadı.

03–09.12: danışmanın He init önerisi denendi (float'ta büyük kazanç, int8'de etkisiz), ana sonuç ikinci seed'le tekrarlandı
(T 74,29 ± 0,22) ve "köprü deneyi"yle NITI'nin aritmetik ayarlarının aynı ağda Xavier başlatmalı float'a (83,96) yetiştiği gösterildi (84,31 ± 0,14); He başlatmalı
float 88,07'de.
Shao'dan en az sapan öğrenen yapılandırma (C2d, "Final Model") iki seed'de T %84,99 ± 0,17 [Kesin]. Bu ayarlar
16.12'de golden'a ve RTL'e taşındı (D109).

## Hangi sırayla okunmalı

| Tarih | Belge | Sorduğu soru | Bulduğu | Durum | Bizi nereye götürdü |
|---|---|---|---|---|---|
| 22.11 | [Öğrenme etabı planı](plans/2026-11-22-ogrenme-etabi.md) | int8 training %26'da takılıyor; kayıp hangi aşamada? | Forward int8 ile eğitmek (T1 %28,24); düzeltmeler eşiği geçmedi; plan dışı test: ortak G'yi kaldırınca %46,50 | ⚠️ sayılar geçerli, yorum inceltildi | Ortak G ve NITI'yle fark → kaynak denetimi |
| 24.11 | [Kaynak denetimi](denetim/2026-11-24-kaynak-denetimi.md) | Aritmetiğimiz Shao ve NITI'den nerede ayrılıyor? | En büyük fark a/e yuvarlaması: NITI RTN, biz Alg. 1; ölçüm RTN lehine | ⚠️ tablo geçerli, bazı öneriler aşıldı | RTN + görüntü başına G ile tam int8 %40 → güncelleme şüphesi |
| 25.11 | [Gece run'ları](denetim/2026-11-25-gece-logu.md) | Tam int8 neden ~%41'de duruyor? | m_u 2 güncellemesi yönünü kaybediyordu; m_u 5 + kesir 4 ile %52,0 | ⚠️ ana bulgu geçerli, mutlak sayılar WG hatasından etkilenmiş olabilir | 200 epoch'a hazırlık: adım nasıl küçültülmeli? |
| 25.11 | [int8 adım denemeleri](denetim/2026-11-25-int8-av.md) | 200 epoch'ta adım m_u ile mi kesirle mi küçültülmeli? | Arm'lar "küçük adım daha iyi" dedi; NITI takvimi seçildi; adım 1472 → 878 ms | ⚠️ hız ✅, arm'lar WG hatasıyla alındı ve doğrulanmadı, takvim korundu | 200 epoch çöktü → WG taşma hatası bulundu ve düzeltildi → %73,9 |
| 27.11 | [Training yolu ölçüm planı](plans/2026-11-27-egitim-yolu-olcum.md) | %73,9 ile %83,9 arasındaki açık nerede doğuyor? | Forward temsilde kayıpsız; ilk 30 epoch'ta (m_u 5) tek adımda yönü bozan aşama yok; en büyük pay int8 forward ile eğitmek (STE) | ⚠️ Faz 1 ✅, Faz 2 eşikleri tek seed'e dayanıyordu | STE incelemesi |
| 28.11 | [Ölçüm defteri](denetim/2026-11-28-olcum-defteri.md) | STE'nin maliyeti nereden geliyor, tam int8'de düzeltilebilir mi? | Karma'da ortak G (+4,4) ve bunun içinde ReLU mask'i (+3,6), tek seed; tam int8'de mask düzeltmesi iki seed'de kazanç göstermedi; seed variance ~2,3 | ⚠️ kayıt doğru, yorumlar seed tekrarıyla zayıfladı | Danışman görüşmesi (açık) |
| 05–28.11 | [D102 ekleri](denetim/2026-11-28-d102-ekleri.md) | Teşhis deneyleri hangi sırayla yapıldı, ne ölçüldü? | Bütün ölçümlerin tarih sırasıyla tam metni; özet tablosu `DEVIATIONS.md` D102'de | ✅ ölçüm kaydı (22.12'de `DEVIATIONS.md`'den taşındı) | D109 |
| 03.12 | [He init deneyi](plans/2026-12-03-he-init-deneyi.md) | Tıkanmanın sebebi init mi (danışman)? | Float'ta He ep25–30'da +8–12 puan, 200 epoch'ta %88,0 (Xavier %83,9); int8'de etki eşik altı: `weight_quant` ve SRU init'i siliyor | ✅ | Float tavanı yükseldi, int8 açığı init dışında |
| 04.12 | [sr_kesir deneyi](plans/2026-12-04-sr-kesir-deneyi.md) | g8 için gerçek stokastik yuvarlama açığı kapatır mı? | T %76,35 (t200'ün iki seed ort.'ndan +2,06), tek seed | ⚠️ tek seed | t200 tohum 2 ile kıyas |
| 04.12 | [t200 tohum 2](plans/2026-12-04-t200-tohum2.md) | Ana sonucun 200 epoch seed farkı? | T 74,50 (seed 1: 74,07) → 74,29 ± 0,22 | ✅ | Köprü deneyi |
| 04–09.12 | [Köprü deneyi](plans/2026-12-04-kopru-fark-tablosu.md) | int8 ↔ float açığı NITI'den ayrıldığımız hangi yerden? Shao'ya en yakın öğrenen ayar hangisi? | NITI modu C1-200 84,31 ± 0,14 ≈ float; C2d-200 T 84,99 ± 0,17 (2 seed); Shao'nun Alg. 1 alt yarısı bu rejimde öğrenmeyi bozuyor | ✅ C2d 2 seed [Kesin] | Final Model; golden/RTL'ye taşıma kararı (açık) |
| 08.12 | [Parametre karşılaştırma tablosu](denetim/2026-12-08-parametre-tablosu.md) | Ağ ve eğitim parametrelerinin Shao et al., NITI ve bu çalışmadaki karşılıkları; testlerde kullanılan Python dosyaları | Üç yapılandırma, aritmetik farklar, kod satırları | ⚠️ taslak (Shao/NITI değerleri makaleden okunacak) | — |
| 16.12 | [D109 taslağı](plans/2026-12-16-d109-taslagi.md) | Final Model'in üç ayarı golden/RTL'e nasıl taşınır, neye mal olur? | g LMS 7, a/e LMS RTN, Alg. 1 NITI alt yarısı; ~+1,5–3k LUT tahmini; D24, D33, D40, D61'i değiştirir | ✅ uygulandı (16.12, D109) | D109; golden ve RTL |

## Durum işaretleri

- ✅ **Geçerli:** sonuç bugün de doğru kabul ediliyor.
- ⚠️ **Kısmen geçersiz / sonradan düzeltildi:** sayılar ölçüldüğü gibi doğru; ama bir kısmı sonradan bulunan bir hatadan etkilendi
  ya da yorumu sonraki bir ölçümle değişti. Belgenin üst kutusu ve "Sonradan ne öğrendik" bölümü neyin değiştiğini ve kanıtını
  yazar.
- ❌ **Geçersiz:** sonuca güvenilmemeli; yerine geçen belge veya ölçüm belirtilir.

Her belge aynı düzende: üstte durum kutusu (Durum · Soru · Kısa sonuç · Önceki / sonraki), sonra "Neden yapıldı", "Ne yapıldı",
"Sonuçlar", "Sonradan ne öğrendik", "Kim / ne zaman". Kararların sonuçtan **önce** yazıldığı yerler açıkça belirtilir; bu,
sonuca bakıp yorum uydurmayı engellemek içindi.

## Sözlük

**Genel**
- **Float / int8:** 32 bit kayan noktalı aritmetik / 8 bit tamsayı aritmetik (Shao'nun donanımı int8).
- **Epoch:** training verisinin tamamının bir kez geçilmesi. **Run:** bir training koşusu.
- **Seed:** rastgele sayı üretecinin başlangıç değeri; başlangıç ağırlıklarını ve verinin sırasını belirler (`--tohum`). Aynı kod
  farklı seed'lerle farklı sonuç verir; bu farka **seed variance** denir.
- **ep25–30 ort.:** 25.–30. epoch'ların ortalama test doğruluğu. Tek epoch 1–2 puan oynadığı için kullanıldı.
- **Arm:** bir deneydeki tek bir koşul (ör. K0, K1). **t200:** sıfırdan 200 epoch tam int8 run'ı (`results/t200_sifirdan_mu5_k4`).
- **Checkpoint (`durum.pt`):** run'ın kaldığı yerden sürmesi (`--devam`) için kaydedilen ağırlıklar ve durum.
- **Watchdog:** uzun run'ı izleyen, takılma veya hatada haber veren betik (`diagnostics/ste_study/bekci.sh`).
- **Cosine similarity:** iki gradient'in yön benzerliği (1 = aynı yön, 0 = ilgisiz).
- **SGD, lr, momentum:** float training'in optimizer'ı (stochastic gradient descent), adım katsayısı (learning rate) ve önceki
  adımların birikimli etkisi. **CE:** cross-entropy loss.
- **cuDNN nondeterminism:** GPU kütüphanesinin aynı girdide küçük farklı sonuçlar vermesi; aynı seed'le bile run'lar biraz ayrışır.
- **Ölü görüntü:** CLU hatası tümden 0 olan, yani ağın kusursuz bildiği görüntü.
- **LSB:** tamsayının en küçük basamağı (1 birim). **XSIM:** Vivado'nun simülatörü.

**Training adımı**
- **Forward pass:** girişten çıkışa hesap. **Backward pass:** hatanın geriye yayılması.
- **BP (backprop error):** katmanlar arasında geriye yayılan hata. **WG (weight gradient):** ağırlık gradient'i.
- **CLU:** Shao'nun cross-entropy loss birimi; çıkış hatasını int8 üretir.
- **Weight update:** ağırlığın gradient'le değiştirilmesi. **g8:** SRU'dan geçmiş, m_u bitlik güncelleme.
- **Kod değişken adları:** `Gw` = int weight gradient, `E` = int backprop error, `s_a` / `s_e` = aktivasyonun / hatanın 2'nin
  kuvveti ölçeği (üssü), `c8` = SRU'nun LMS aşamasından çıkan int8 değer (GMS'ten önce), `Wk` = kesir bitli ağırlık.
- **m_u:** güncellemenin bit genişliği (NITI takvimi 5 → 4 → 3).
- **Kesir N (`--guncelleme kesir --kesir N`):** ağırlık N ek alt bitle saklanır, adım 2^N kat küçülür. Shao'da ve NITI'de yok;
  bizim teşhis eklememiz.
- **STE (straight-through estimator):** forward'da yuvarlanan değerin backward'da "yuvarlanmamış gibi" türevlenmesi. **ReLU-backward
  mask:** backward'da gradient'in yalnız pozitif aktivasyonlardan geçmesi; hangi değerden alındığı D86 kararı.

**SRU ve yuvarlama**
- **SRU:** Shao'nun scaling and rounding birimi; 32 bitlik sonuçları int8'e indirir.
- **LMS / GMS:** SRU'nun iki aşaması. LMS her 16 kanallık grubu kendi ölçeğine getirir; GMS grupları ortak bir üsse (**G**)
  hizalar. Küçük değerli gruplar bu hizalamada bit kaybeder.
- **Batch G / görüntü başına G (`--goruntu_G`):** ortak G'nin bütün batch için tek / her görüntü için ayrı olması.
- **Ortak G'siz (`--gms_yok`):** her grup kendi ölçeğinde kalır; Shao'dan sapma, yalnız teşhis.
- **Alg. 1:** Shao'nun pseudo-stochastic yuvarlaması. **RTN (`--ae round`):** a ve e için round-to-nearest (NITI'nin deney ayarı).
- **a / e / g:** aktivasyon / backward error / weight gradient.
- **Sarma / doyma:** +128'in −128'e dönmesi (D59) / ±127'de kırpılması.

**Modlar ve kod**
- **Karma mod (`--mod karma`):** forward int8 (bit-exact), backward ve update float; aşamaları tek tek int8'e çevirip etkisini
  ölçmek için. **T1 / T2:** yalnız forward int8 / forward + backward error int8.
- **Golden:** donanımın doğru cevabını veren Python modeli. **RTL:** Verilog donanım. **Bit-exact:** iki modelin her bitte aynı
  sonucu vermesi. `hizli_model.py` golden ile bit-exact (`kontrol_hizli.py`).
- **D numarası (D86, D102…):** `DEVIATIONS.md`'deki tasarım kararları. `[Ölçüldü]` / `[Çıkarım]` / `[PDF tam]`: kanıt etiketleri.

## Kanonik kayıt ve dosyalar

- Ölçümlerin kalıcı ve tek kaydı: `DEVIATIONS.md` D102 (özet tablo) ve [`denetim/2026-11-28-d102-ekleri.md`](denetim/2026-11-28-d102-ekleri.md) (**D102 ekleri**, tam metin) (bu belgeler onu anlatır, onun yerine geçmez).
- Run eğrileri: repo'da yalnız 27–28.11 ölçümlerinin dayandığı 9 run'ın `training/results/*/egri.csv` dosyası var
  (`vgg16like_float200`, `t200_sifirdan_mu5_k4`, `f2_*`). Daha eski run'lar (`l_*`, `av_*`, `v_duzeltme_*`, `l200_*`) yalnız
  yerelde; sayıları [D102 eklerinde](denetim/2026-11-28-d102-ekleri.md) kayıtlı.
- Ölçüm betikleri: `training/diagnostics/ste_study/` (kendi README'siyle).
- Belgelerin ilk hâlleri git geçmişinde: `git log -p -- docs/`.
