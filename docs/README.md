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

## Hangi sırayla okunmalı

| Tarih | Belge | Sorduğu soru | Bulduğu | Durum | Bizi nereye götürdü |
|---|---|---|---|---|---|
| 22.11 | [Öğrenme etabı planı](plans/2026-11-22-ogrenme-etabi.md) | int8 training %26'da takılıyor; kayıp hangi aşamada? | Forward int8 ile eğitmek (T1 %28,24); düzeltmeler eşiği geçmedi; plan dışı test: ortak G'yi kaldırınca %46,50 | ⚠️ sayılar geçerli, yorum inceltildi | Ortak G ve NITI'yle fark → kaynak denetimi |
| 24.11 | [Kaynak denetimi](denetim/2026-11-24-kaynak-denetimi.md) | Aritmetiğimiz Shao ve NITI'den nerede ayrılıyor? | En büyük fark a/e yuvarlaması: NITI RTN, biz Alg. 1; ölçüm RTN lehine | ⚠️ tablo geçerli, bazı öneriler aşıldı | RTN + görüntü başına G ile tam int8 %40 → güncelleme şüphesi |
| 25.11 | [Gece run'ları](denetim/2026-11-25-gece-logu.md) | Tam int8 neden ~%41'de duruyor? | m_u 2 güncellemesi yönünü kaybediyordu; m_u 5 + kesir 4 ile %52,0 | ⚠️ ana bulgu geçerli, mutlak sayılar WG hatasından etkilenmiş olabilir | 200 epoch'a hazırlık: adım nasıl küçültülmeli? |
| 25.11 | [int8 adım denemeleri](denetim/2026-11-25-int8-av.md) | 200 epoch'ta adım m_u ile mi kesirle mi küçültülmeli? | Arm'lar "küçük adım daha iyi" dedi; NITI takvimi seçildi; adım 1472 → 878 ms | ⚠️ hız ✅, arm'lar WG hatasıyla alındı ve doğrulanmadı, takvim korundu | 200 epoch çöktü → WG taşma hatası bulundu ve düzeltildi → %73,9 |
| 27.11 | [Training yolu ölçüm planı](plans/2026-11-27-egitim-yolu-olcum.md) | %73,9 ile %83,9 arasındaki açık nerede doğuyor? | Forward temsilde kayıpsız; ilk 30 epoch'ta (m_u 5) tek adımda yönü bozan aşama yok; en büyük pay int8 forward ile eğitmek (STE) | ⚠️ Faz 1 ✅, Faz 2 eşikleri tek seed'e dayanıyordu | STE incelemesi |
| 28.11 | [Ölçüm defteri](denetim/2026-11-28-olcum-defteri.md) | STE'nin maliyeti nereden geliyor, tam int8'de düzeltilebilir mi? | Karma'da ortak G (+4,4) ve bunun içinde ReLU mask'i (+3,6), tek seed; tam int8'de mask düzeltmesi iki seed'de kazanç göstermedi; seed variance ~2,3 | ⚠️ kayıt doğru, yorumlar seed tekrarıyla zayıfladı | Danışman görüşmesi (açık) |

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

- Ölçümlerin kalıcı ve tek kaydı: `DEVIATIONS.md`, **D102 ekleri** (bu belgeler onu anlatır, onun yerine geçmez).
- Run eğrileri: repo'da yalnız 27–28.11 ölçümlerinin dayandığı 9 run'ın `training/results/*/egri.csv` dosyası var
  (`vgg16like_float200`, `t200_sifirdan_mu5_k4`, `f2_*`). Daha eski run'lar (`l_*`, `av_*`, `v_duzeltme_*`, `l200_*`) yalnız
  yerelde; sayıları `DEVIATIONS.md` D102 eklerinde kayıtlı.
- Ölçüm betikleri: `training/diagnostics/ste_study/` (kendi README'siyle).
- Belgelerin ilk hâlleri git geçmişinde: `git log -p -- docs/`.
