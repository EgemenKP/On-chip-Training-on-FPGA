# Tasarım Kararları ve Makaleden Sapmalar — Shao/NITI Verilog Gerçeklemesi

> **Bu dosya nedir:** projenin bütün tasarım kararlarının ve Shao (ISVLSI 2021) makalesinden sapmaların tek kaydı (D1–D116).
> **Nasıl okunur:** önce **Güncel durum** ve **D dizini**. Her maddenin altındaki tek satırlık **Özet**, projeyi bilmeyen okuyucu için: Shao ne diyor → ne seçildi → neden →
> bugünkü durum. Bir kararın son hâli için dizindeki "kapatan / yerini alan" sütununa bakın.
> **Dosya yolları:** 30.11'den önce yazılan maddelerde eski yol geçebilir; karşılıkları dosyanın sonundaki tabloda.
> **22.12.2026 düzenlemesi:** bütün maddeler iki kez denetlendi, yanlış sayılar düzeltildi, geçersiz kalan ayrıntılar kısaltıldı. Hiçbir D maddesi silinmedi. Uzun hâli git geçmişinde:
> commit `524a963`.

## Terimler

Makale terimleri (PE, MAC, SRU, LMS, GMS, CLU, FP/BP/WG, stride, Psum FIFO) makaledeki anlamıyla kullanılır.

| Terim | Anlamı |
|---|---|
| golden (model) | Donanımın doğru çıktısını bit bit hesaplayan Python modeli; RTL testleri onun vektörleriyle karşılaştırılır |
| mutasyon | RTL'e bilerek konan hata; testin onu yakalayıp yakalamadığına bakılır |
| ag1–ag8 | Test ağları. ag1, ag2 küçük; ag3 16×16 giriş; ag4 16'dan fazla kanal; ag5 32×32 giriş; ag6 8 katman, en çok 48 kanal, batch 4; ag7, ag8 64 ve 256 kanal, yalnız dizi motoru (D103 eki) |
| VGG16-like | CIFAR-10'da eğitilen 14 katmanlı ağ (D87, D101) |
| Final Model | Donanımın bugünkü aritmetiği (D109) |
| AKT[l], HATA[l], GRAD[l] | l. katmanın aktivasyonu, hatası ve ağırlık gradyanı; tampondaki bölgeler |
| ℓ, G, Δ | ℓ: LMS'in bir gruba uyguladığı kaydırma; G: bütün grupların ortak kaydırması (ortak üs); Δ = G − ℓ: GMS'in kaydırması |
| bp, B | bp: Alg. 1'deki kaydırma miktarı; B: bir değeri yazmak için gereken bit sayısı |
| sarma | 8 bite sığmayan sonucun işaret değiştirmesi (+128 → −128) |
| m_u | Ağırlık güncellemesinin bit genişliği (NITI): gradyan en çok m_u bitlik bir sayıya indirilir |
| s_a, s_w | Aktivasyonun ve ağırlığın ölçek üssü (int8 değer × 2^s) |
| RTN | Round-to-nearest, en yakına yuvarlama |
| karma mod | Teşhis için: forward int8, backward ve güncelleme float |
| görüntü başına G / batch G | Ortak üssün her görüntü için ayrı (teşhis ayarı) ya da bütün batch için tek (donanım) olması |
| kesir N | Ağırlığın N ek alt bitle tutulduğu teşhis ayarı (donanımda ağırlık int8) |
| karo | 16'şar kanallık ya da 16'şar satırlık parça |
| şerit | PE'nin bir çevrimde verdiği kısmi toplamlardan biri (BP s2'de dört) |
| T | Bir geçişte PE dizisine verilen akışın çevrim sayısı |
| DİZİ, ÖLÇEK, SA, CLU, WU, İŞ_BAŞLA, BİTTİ | Denetleyicinin komutları: dizi geçişi; ortak üssü kaydetme; s_a güncelleme; CLU; ağırlık güncelleme; iş başlangıcı; adımın sonu |
| Adım 3 / 4 / 5 / 5c / 6 | Projenin aşamaları: 3 function engine ve SRU düzeltmeleri, 4 tek PE'li sistem, 5 16×16 sistem, 5c donanımlaştırma, 6 CIFAR-10 training, Final Model ve yerleşim |
| Ömer, Egemen (Ego), Claude | Kararı veren ya da maddeyi yazan |

## Kayıt kuralları

- **Öncelik (çakışmada):** 1) bu dosyadaki kesinleşmiş karar; 2) Shao'nun metni ya da şekli; 3) NITI, yalnız Shao'nun sessiz kaldığı ya da çeliştiği yerde hakem; 4) mühendislik tercihi.
- **Yeni madde:** sıradaki boş numara **D117**. Eski madde silinmez, numarası tekrar kullanılmaz.
- **Biçim:** ne, neden/kanıt, durum. Başlığın altına `> **Özet:** … Durum: <geçerli / değişti / açık / Adım 4 / bilgi>.` Özete dosya, modül ve kişi adı yazılmaz. Madde D dizinine de eklenir.
- **Kanıt etiketleri:**
  - `[PDF tam]`: makale metninden. `[PDF şekil]`: yalnız şekilden, daha zayıf.
  - `[NITI GitHub]`: `github.com/wangmaolin/niti` kodundan.
  - `[Ölçüldü]`: bir betik, simülasyon ya da araç raporuyla.
  - `[Çıkarım]`: kaynağı olmayan, bizim yorumumuz. `[Varsayım]`: geçici.

## Güncel durum (25.12.2026)

| Blok / sistem | Yolu | Durum | Testler | Kararlar |
|---|---|---|---|---|
| PE (9 MAC, 6 mod) | `rtl/blocks/pe/` | ✅ güncel | 176/176, iki kaynak setiyle | D10–D23, D69, D104, D105 |
| SRU (LMS + GMS) | `rtl/blocks/sru/` | ✅ güncel | 9 test (ör. `tb_sround_official` 2.297, `tb_sr_referans` 1.016.384) | D24–D37, D59, D61, D70, D71, D109, D110 |
| CLU | `rtl/blocks/clu/` | ✅ güncel | `tb_clu` 40/40 | D1–D9, D60, D62, D114 |
| Function engine (ReLU, weight update) | `rtl/blocks/fe/` | ✅ güncel | `tb_relu` 196.608, `tb_wu` 65.536, `tb_fe_top` 456.144 | D39–D42, D62 |
| CLU stokastik yuvarlama | `rtl/blocks/clu_round/` | 💤 hazır, kullanılmıyor | `tb_stok_yuvarla` 40.960 | D57, D60 |
| Adım 4: tek PE'li sistem | `rtl/system_step4/` | ⚠️ eski mimari, testli | 6 test (ör. `tb_sistem` 21.415) | D43–D56, D63–D67 |
| **16×16 sistem** | `rtl/system_array/` | ✅ **güncel sistem** | 6 test (ör. `tb_pe_dizi` 4.984.320, `tb_sistem_dizi` 66.457; 425.176 çevrim) | D72–D86, D90–D100, D103–D116 |
| Yerleşim (VC709) | `rtl/system_array/sentez_cikti/` | ✅ route tamam, **50 MHz** (WNS +0,010 ns), LUT 202.529 (%46,8), BRAM 1.282 (%87,2), DSP 2.323, 5,533 W | Vivado 2026.1 | D103–D107, D109–D113, D115, D116 |
| GOPS hesabı | `golden/system_array/gops_modeli.py` | ✅ etkin **13,6 GOPS** (50 MHz), 54,4 (200 MHz) | RTL'in 8396 komutunda fark 0 | D108 |
| CIFAR-10 training (Fig. 9) | `training/` | ✅ Final Model **%84,99 ± 0,17** (2 seed); float: Xavier %83,96, He %88,07 (1'er seed) | `kontrol_*` PASS | D87–D89, D101, D102, D109 |

- **Simülasyon:** bütün testler XSIM'de davranışsal bölücüyle geçti. Gerçek bölücü IP'siyle Vivado'da (Ego): 29.11'de o günkü 39 test, 18.12'de 16×16 sistemin 6 testi. D115 RTL'iyle bölücüyü kullanan dört test gerçek IP'yle XSIM CLI'da geçti (25.12).
- **Yapılmayan:** tasarım fiziksel kartta çalıştırılmadı. RTL en çok 48 kanal ve batch 4 ile uçtan uca doğrulandı; VGG ölçeği yazılım modeliyle (D89, D103).
- **Beklenen test sayıları:** `rtl/README.md` ve her klasörün `run_sim.tcl`'i.

## D dizini

Durum: **geçerli** (bugünkü tasarımda böyle) · **değişti** (yerini başka madde aldı) · **açık** (cevabı yok) · **Adım 4** (yalnız tek PE'li eski sistemde)
· **bilgi** (ölçüm ya da açıklama). D11 hiç kullanılmadı.

| D | Konu | Durum | Kapatan / yerini alan / güncelleyen | Bölüm |
|---|---|---|---|---|
| D1 | CLU: g_i = 2^a_i − 1 | geçerli | — | CLU |
| D2 | EPU'nun Shift Unit'i iki yönlü | geçerli | — | CLU |
| D3 | TEU kanal başına ayrı | geçerli | — | CLU |
| D4 | log2(e) ≈ 184/2^7 (Fig. 7) | geçerli | — | CLU |
| D5 | CLU sonunda >>4 + int8 kırpma (Shao'da çizilmemiş) | açık (uygulandı; Shao'dan cevap yok) | yuvarlaması D8, D60 | CLU |
| D6 | Sınıf sayısı N = 10 | geçerli | — | CLU |
| D7 | Bölmede yuvarlama yok (kesme) | geçerli (`[Varsayım]`) | — | CLU |
| D8 | CLU'nun son >>4'ünde en yakına yuvarlama | geçerli | D57 (stokastik, 02.11) → D60 (yeniden en yakına, 03.11) | CLU |
| D9 | int8 aralığı simetrik −127..127 | geçerli | SRU −128 üretebilir (D59); bloklar onu doğru işler | CLU |
| D10/D14 | PE: MAC mux'larının her modda seçtiği | geçerli | — | PE |
| D12/D17 | Psum FIFO derinliği/genişliği: 64 × 128 bit | geçerli | D74 (PE içinde), D94 ve D97 (64'ün gerekçesi), D111 (BRAM'da) | PE |
| D13 | `mac.v`'nin `sel` kodlaması | geçerli (Egemen'in referans PE'lerinde) | D105 (seçim DSP48E1'in içinde) | PE |
| D15 | Satır başı mux'un girişleri | geçerli | — | PE |
| D16 | Mux zamanlaması, boşaltma çevrimleri | geçerli | — | PE |
| D18 | BP s2 çıktı grubu ↔ çekirdek alt kümesi | geçerli | D58 (golden doğruladı) | PE |
| D19 | BP s2 hata satırı ↔ PE satırı | geçerli | D58 | PE |
| D20 | WG'de a/e satırlarının sırası | geçerli | D58 | PE |
| D21 | WG birikiminin int32'ye sığması | geçerli | batch 130'a kadar garantili; batch 256'da (D103) taşma olmadığı ölçüldü | PE |
| D22 | FC katmanlarının PE'ye eşlenmesi | değişti | D101 (ayrı FC katmanı yok; son s2 conv tek FC'ye denk) | PE |
| D23 | İlk katmanda −128 girişi | geçerli | — | PE |
| D24 | SRU-a1: Alg. 1'in alt yarısı | değişti (blok testleri ve Adım 4'te geçerli) | D109 | SRU |
| D25 | SRU-a2: tek bp | geçerli | — | SRU |
| D26 | SRU-a3: yuvarlama 128 olursa sarılır | geçerli (16×16 sistemde yalnız gradyanın LMS'i) | D38 → D59, D109 | SRU |
| D27 | bp = max(0, B − 7) | geçerli | hedef m_u için D40 | SRU |
| D28 | B(V) = `bit_length()` | geçerli | — | SRU |
| D29 | Maksimum = mutlak değerlerin maksimumu | geçerli | — | SRU |
| D30 | "Grup" tanımı | geçerli (daraltıldı) | D63 (64 grup), D76 (dizide grup) | SRU |
| D31 | SRU-a8: Δ = G − ℓ | geçerli | — | SRU |
| D32 | Ölçek üssü s_çıkış = s_giriş + G | geçerli | — | SRU |
| D33 | a ve e için yuvarlama Alg. 1 | değişti (blok testleri ve Adım 4'te geçerli) | D109 (LMS'te RTN) | SRU |
| D34 | İki aşama ≠ tek aşama | bilgi | — | SRU |
| D35 | Gradyan SRU'dan geçiyor mu | değişti (kapandı) | D40 | SRU |
| D36 | Max Regs yalnız B saklar | geçerli | RTL'deki hâli D49 | SRU |
| D37 | Küçük kaydırmada Alg. 1 kesme gibi | bilgi | D109 | SRU |
| D38 | SRU-a3: ±127'ye doyurma | değişti (geri alındı) | D59 | Sistem (02–03.11) |
| D39 | Pooling birimi yok (Shao'nun function engine'inde var) | geçerli | D101 | Sistem (02–03.11) |
| D40 | Gradyan SRU'dan m_u hedefiyle | değişti (16×16 sistemde LMS 7, m_u GMS'te) | RTL'i D61; D109 | Sistem (02–03.11) |
| D41 | w − g ±127'ye doyurulur | geçerli | — | Sistem (02–03.11) |
| D42 | GMS bütün tüketicilerden önce | geçerli | dizide yeri D78, D100 | Sistem (02–03.11) |
| D43 | Test ağı: 1 PE; son katman 3×3 conv | Adım 4 | dizili sistem D72–D93 | Sistem (02–03.11) |
| D44 | GMS + ReLU ayrı kopyalama geçişinde | değişti | D78 (GMS PE'ye giderken) | Sistem (02–03.11) |
| D45 | Weight update tampona doğrudan yazar | geçerli | dizide D93 | Sistem (02–03.11) |
| D46 | Faz sırası: BP eski ağırlıkla, WG, WU | geçerli | — | Sistem (02–03.11) |
| D47 | Döngü sırası (Adım 4) | Adım 4 | dizide D94 | Sistem (02–03.11) |
| D48 | Katman batch'in tamamı için bitirilir | geçerli | — | Sistem (02–03.11) |
| D49 | Max Regs SRU'nun içinde; G SRU'dan | Adım 4 | dizide ℓ kelimenin yanında (D81), G bölge register'ında (D83, D93) | Sistem (02–03.11) |
| D50 | Tek komut, tek "bitti"; boru hattı yok | geçerli | etkisi D108 | Sistem (02–03.11) |
| D51 | BP s2'de kırpılacak geçişler atlanır | geçerli | — | Sistem (02–03.11) |
| D52 | Dolguya düşen BP s2 çıktıları yazılmaz | geçerli | — | Sistem (02–03.11) |
| D53 | ReLU ile GMS'in sırası sonucu değiştirmez | geçerli | maske tarafı D86 | Sistem (02–03.11) |
| D54 | Katman tablosu FSM'e portlardan | geçerli | — | Sistem (02–03.11) |
| D55 | Sistem golden'ında CLU yer tutucusu | geçerli | D60 | Sistem (02–03.11) |
| D56 | İŞ_BAŞLA komutu | geçerli | — | Sistem (02–03.11) |
| D57 | CLU'nun >>4'ü stokastik (LFSR) | değişti (askıda) | D60; birim `clu_round/`'da hazır | Sistem (02–03.11) |
| D58 | BP s2 akışları ve dolgu: golden doğrulaması | bilgi | — | Sistem (02–03.11) |
| D59 | SRU-a3: doyma yok | geçerli (16×16 sistemde yalnız gradyanın LMS'i) | D109 | Adım 3 |
| D60 | D8: en yakına yuvarlama | geçerli | — | Adım 3 |
| D61 | SRU'ya hedef girişi | değişti (16×16 sistemde yalnız G'yi ve yuvarlama türünü seçer) | D70, D109 | Adım 3 |
| D62 | CLU'nun "hazır" sinyali: sabit gecikme | geçerli | — | Adım 3 |
| D63 | SRU tamponu 64 grup | Adım 4 | dizide GMS tamponu yok, D83 | Adım 3 |
| D64 | Entegrasyonun arayüz sözleşmesi | Adım 4 | — | Adım 4 |
| D65 | Golden'da float kontrolü doymalı referansta | geçerli | — | Adım 4 |
| D66 | PE motoru: satır tamponlu ön-getirme | Adım 4 | dizide D90 → D97 | Adım 4 |
| D67 | Test belleği ve komut yürütücü | Adım 4 | — | Adım 4 |
| D68 | `stochastic_round.v`'de latch uyarısı | geçerli (kapandı) | — | Adım 4 |
| D69 | Tek PE: 9 MAC, 6 mod | geçerli | D75 (MAC'ler DSP'de), D104, D105 | `final/` düzeltmeleri |
| D70 | Tek SRU (hedef girişli + 64 grup) | geçerli | — | `final/` düzeltmeleri |
| D71 | LMS'te −2^31'in mutlak değeri için 33 bit | geçerli | — | `final/` düzeltmeleri |
| D72 | FP/BP'de satırlara çıkış satırı | geçerli | — | Adım 5 |
| D73 | WG'de satırlara giriş kanalı | açık (soru) | D73 eki (hata sütun hattından) | Adım 5 |
| D74 | Psum FIFO PE'nin içinde, 128 bit × 64 | geçerli (mantıkta; fiziksel yer D111) | D94, D98, D111 | Adım 5 |
| D75 | MAC'ler DSP'de | geçerli | D105 (DSP48E1 Z seçicisi) | Adım 5 |
| D76 | Dizide SRU grubu | geçerli | — | Adım 5 |
| D77 | Grup kurucu | bilgi (test bileşeni) | D83 | Adım 5 |
| D78 | GMS PE'ye giderken | geçerli | D100 (tek GMS takımı) | Adım 5 |
| D79 | Giriş bankı = satır mod 16 | geçerli | — | Adım 5 |
| D80–D86 | Tampon, ön-getirme ve komut kararları | geçerli; D84 ve D85'in döngü sırası değişti | D84 → D97, D100; D85 → D94; D83'teki soru açık | Adım 5 |
| D87 | VGG16 benzeri ağın tanımı | değişti (sonu) | D101 | Adım 6 |
| D88 | Training ayarları NITI'den | geçerli | m_u takvimi Final Model'de 2 → 1 (D102, D109) | Adım 6 |
| D89 | Hızlı model (`hizli_model.py`) | geçerli | — | Adım 6 |
| D90 | İlk ön-getirme RTL'i ve tamponlar | değişti (tampon düzeni geçerli) | D95, D96, D97, D100 | Adım 5 |
| D91 | Dizi motoru | geçerli (güncellendi) | D98, D99, D106, D107 | Adım 5 |
| D92 | FSM'in dizi hâli ve ag4 | geçerli | D94, D103 | Adım 5 |
| D93 | Dizili tam sistem | geçerli | D100, D103 | Adım 5 |
| D94 | Toplanan kanal döngüsü en içte | geçerli | — | Adım 5c |
| D95 | Komut sabitleri register'da | geçerli | — | Adım 5c |
| D96 | Adresler sayaçla | geçerli | — | Adım 5c |
| D97 | Line buffer, genişlik sınırı 32 | geçerli | — | Adım 5c |
| D98 | BP s2 çıkışları PE'nin FIFO'sunda | geçerli | D111, D112 | Adım 5c |
| D99 | Tampona yazma bank tarafından | geçerli | D112 (çıkış seçimi) | Adım 5c |
| D100 | Tek GMS takımı | geçerli | — | Adım 5c |
| D101 | VGG16-like tamamen conv | geçerli | — | Adım 6 |
| D102 | m_u takvimi ve training teşhis deneyleri | değişti (Final Model 2 → 1) | D109; ayrıntı `docs/denetim/2026-11-28-d102-ekleri.md` | Adım 6 |
| D103 | VGG ölçeği parametreler; ölçek doğrulaması (ag7, ag8) | geçerli | — | Adım 5c |
| D104 | PE'de gereksiz sıfırlama kapıları kalktı | geçerli | — | Adım 5c |
| D105 | MAC seçicisi DSP48E1'in Z seçicisinde | geçerli | — | Adım 5c |
| D106 | LMS'in önüne boru hattı aşaması | geçerli | — | Adım 5c |
| D107 | LMS'in B'si G'ye register üzerinden | geçerli | — | Adım 5c |
| D108 | GOPS hesabı: komut başına çevrim | geçerli | güncel saat 50 MHz: D115 | Adım 6 |
| D109 | Final Model aritmetiği: g LMS hedefi 7, a/e LMS RTN, Alg. 1 NITI alt yarısı | geçerli | D24, D33, D40, D61'i değiştirir | Adım 6 |
| D110 | GMS yuvarlayıcısı 8 bit girişli | geçerli | — | Adım 6 |
| D111 | Psum FIFO'ları BRAM'da | geçerli | D74'ün fiziksel yeri | Adım 6 |
| D112 | Çıkış seçimi PE dizisinde (`a_flat`) | geçerli | route'u D113 kapattı | Adım 6 |
| D113 | Place & route: satır bantlı kat planı, 40 MHz | geçerli | kat planı aynı; saat ve sayılar D115, D116 | Adım 6 |
| D114 | Bölücü gecikmesi betikle denetleniyor | geçerli | D62'nin riski | Adım 6 |
| D115 | Akümülatörler DSP zincirinden okunuyor; RTL sadeleştirmesi | geçerli (`temiz-kod` dalı) | D112'nin seçim girişleri, D110'un modül adı; yerleşim sayıları D116 | Adım 6 |
| D116 | Zamanlama analizine saat ağı katıldı; 50 MHz route sonrası optimizasyonla kapanıyor | geçerli (`temiz-kod` dalı) | D113 ve D115'in WNS/WHS sayıları | Adım 6 |

---

## CLU (Cross-Entropy Loss Unit)

### D1 — g_i = 2^a_i − 1 (−1 dahil)
> **Özet:** Shao'nun Alg. 2'si g_i = 2^a_i − 1 yazıyor ama Fig. 7'deki donanımda −1 görünmüyor → metindeki gibi −1 dahil edildi, çünkü NITI'nin kodu da aynı formülü kullanıyor (makale + NITI kodu). Durum: geçerli.
- **Sorun:** Alg. 2 satır 4'te −1 var, Fig. 7'nin `1<<` bloğunda yok.
- **Kanıt:** `[PDF tam]` Shao Alg. 2; `[NITI GitHub]` `ti_loss.py`: `out_grad = 2**s-1`. NITI makalesinin sadeleştirilmiş türetimi
  −1'i atlıyor.
- **Durum:** Kesin.

### D2 — EPU'nun Shift Unit'i iki yönlü
> **Özet:** Shao CLU'daki EPU'nun kaydırma yönünü yazmıyor → kaydırma s_a'nın işaretine göre sola ya da sağa yapılıyor; NITI'nin kodu da böyle (NITI kodu). Durum: geçerli.
- **Kanıt:** `[NITI GitHub]` `ti_loss.py` (`TiLoss.forward`): `if out_exp>=0: s=s*2**out_exp else: s=s/(2**-out_exp)`.
- **Durum:** Kesin.

### D3 — TEU kanal başına ayrı (paylaşımlı değil)
> **Özet:** Fig. 7'de TEU'nun her sınıf için ayrı mı, paylaşımlı mı olduğu açık değil → EPU gibi her sınıf için ayrı bir TEU kullanıldı, çünkü şekilde ikisi aynı biçimde çizilmiş (şekil). Durum: geçerli.
- **Kanıt:** `[PDF şekil]` Fig. 7'de TEU, EPU gibi N kez üst üste çizilmiş.
- **Durum:** Kesin, N ayrı örnek.

### D4 — EPU'da log2(e) ≈ 184/2^7 (Alg. 2'nin 47274/2^15'i değil)
> **Özet:** Shao log2(e) için Alg. 2'de 47274/2^15, Fig. 7'de 184/2^7 veriyor (makalenin kendi içinde çelişki) → donanım şemasına sadık kalınıp 184/2^7 kullanıldı (makale metni + şekli). Durum: geçerli.
- **Sayılar:** 184/2^7 = 1,4375; 47274/2^15 = 1,4427; gerçek değer 1,4427. Seçilen sabitin hatası −%0,36.
- **Kanıt:** `[PDF tam]` Alg. 2, `[PDF şekil]` Fig. 7.
- **Durum:** Kesin; donanım şeması esas alındı.

### D5 — CLU sonunda >>4 + int8 kırpma (Shao'da çizilmemiş) — AÇIK
> **Özet:** Fig. 7'de CLU'nun çıkışı int8'e indirilmeden (yaklaşık ±2048) çıkıyor → NITI'deki gibi sona 4 bit sağa kaydırma ve ±127'ye kırpma eklendi. Shao'ya soruldu, cevap gelmedi (makale metni, NITI kodu). Durum: açık.
- **Kanıt:** `[NITI GitHub]` son adım `StoShift(out_grad, 4)` + int8 kırpma. `[PDF tam]` Shao, CLU'nun yazılımla aynı sonucu
  verdiğini yazıyor; bu adım olmadan aynı sonuç çıkmaz.
- **SRU'dan geçmez:** `[PDF tam]` Fig. 8 ve metin: SRU yalnız PE çıkışlarını işler (D30).
- **Durum:** Uygulandı. Shao'ya mail atıldı, cevap yok. Yuvarlaması D8 / D60.

### D6 — Sınıf sayısı N = 10, sabit
> **Özet:** CLU'nun sınıf sayısı N, CIFAR-10 için 10 olarak sabitlendi; parametrik değil (varsayım). Durum: geçerli.
- **Durum:** `[Varsayım]` CIFAR-10 için sabit, parametrik değil.

### D7 — Bölmede yuvarlama yok (kesme)
> **Özet:** Shao CLU'daki bölmenin yuvarlamasını yazmıyor → bölme kesmeyle (aşağı yuvarlama) yapılıyor (varsayım). Durum: geçerli.
- **Ne:** `(gi << 11) / sum1` tam sayı bölmesi, aşağı yuvarlar.
- **Durum:** `[Varsayım]` Makalede yuvarlama belirtilmiyor.

### D8 — CLU'nun son >>4'ünde en yakına yuvarlama
> **Özet:** CLU'nun son 4 bitlik kaydırmasının yuvarlaması Shao'da yok; NITI burada rastgele sayılı yuvarlama kullanıyor → en yakına yuvarlama seçildi; arada stokastik seçenek denendi (D57), sonra geri dönüldü (D60). Durum: geçerli.
- **Seçenekler:** (a) en yakına yuvarlama, (b) SRU'nun Alg. 1'i, (c) LFSR'li gerçek stokastik yuvarlama.
- **Kanıt:** `[NITI GitHub]` `ti_loss.py` 35 `StoShift(..., 4)`, içinde `torch.randint`. Bu, SRU'daki deterministik
  `PstoShift`'ten (Alg. 1) farklı bir yöntem.
- **Durum:** (a). 02.11'de (c) seçildi (D57), 03.11'de (a)'ya dönüldü (D60).

### D9 — int8 aralığı simetrik: −127..127
> **Özet:** Shao int8 aralığını açıkça vermiyor → NITI'deki gibi simetrik −127..127 kabul edildi (NITI); ancak doymasız SRU (D59) −128 üretebilir, alt bloklar −128'i de doğru işler. Durum: geçerli.
- **Kanıt:** `[NITI GitHub]` NITI metni "±127" doyma ve "a_i<=127" diyor.
- **Durum:** Kesin.

---

## PE (Processing Element) — 6 mod, tamamlandı

### PE'nin temel yapısı (makaleden, varsayım değil)
- `[PDF tam]` s. 256: "nine multiply-accumulate units (MACs), several multiplexers, and a partial sum (Psum) FIFO queue"; 3×3
  dizilim.
- `[PDF tam]` s. 255: "The computation results of the int8 parameters are accumulated in int32 precision" → MAC'in toplama yolu 32 bit.
- `[PDF tam]` Altı mod var: FP / BP / WG × stride 1 / 2. 1×1 konvolüsyon modu yok (o, aynı grubun SiPS 2020 makalesinde).

### D10/D14 (PE-a1) — MAC mux'larının her modda seçtiği
> **Özet:** Shao Fig. 2'deki mux'ların her modda (FP/BP/WG, stride 1/2) neyi seçtiğini tek tek yazmıyor → şekillerden çıkarılan davranış iki bağımsız gerçeklemeyle (Python modeli ve Verilog) birebir doğrulandı (ölçüm). Durum: geçerli.
- **Davranış:**
  - Kısmi toplam yalnız satır 0'ın zincir başına girer (D15).
  - FP s1 ile BP s1 aynı donanımdır; ağırlığın 180° döndürülmesi ön-getirmede yapılır.
  - FP s2'de MAC2, çift akışın 1 çevrim gecikmeli hâlini alır.
  - BP s2'de her satırda iki zincir var: A (2 MAC) ve B (1 MAC).
  - WG'de her MAC kendi akümülatöründe biriktirir; hata sütun başına 0 / 1 / 2 çevrim gecikir.
- **Kanıt:** `[Ölçüldü]` Ömer'in golden'ı: 300 rastgele adjoint testi, 1071 değerlik dosya testi, 8/8 mutasyon. Egemen RTL'i bu
  belgeyi görmeden, yalnız vektörlerden yazdı; ikisi örtüştü. RTL 176/176 (38+38+34+24+32+5+5).
- **Durum:** Kesin.

### D15 (PE-a2) — Satır başı mux'un girişleri
> **Özet:** Shao satır başlarındaki küçük mux'lara neyin bağlı olduğunu yazmıyor → kısmi toplam yalnız ilk satırın zincirine girer, diğer satırlarda 0 (şekillerden çıkarım, ölçümle doğrulandı). Durum: geçerli.
- **Kanıt:** `pe_golden.py`; RTL'de `pe_chain3.v`, `pe_fp_s2.v`.
- **Durum:** Kesin.

### D16 (PE-a3) — Mux zamanlaması, boşaltma çevrimleri
> **Özet:** Shao kontrol sinyallerinin zamanlamasını vermiyor → stride 2'de akışın sonuna bir ek boşaltma çevrimi gerektiği bulundu ve her modun gecikmesi sabitlendi (ölçüm). Durum: geçerli.
- **Kanıt:** `[Ölçüldü]` `kontrol_pe.py`: stride 2'de (FP ve WG) 1 ek boşaltma çevrimi gerekiyor. Testbench dizinlemesinde çıkış
  kayması sabit: FP s1, BP s1, FP s2'de 2, BP s2'de 1 çevrim.
- **Durum:** Kesin.

### D12/D17 (PE-a4) — Psum FIFO'nun derinliği ve genişliği
> **Özet:** Shao Psum FIFO'nun boyutlarını vermiyor → her PE'nin kendi FIFO'su var; kayıt 128 bit (4 kısmi toplam), derinlik 64. En çok 36 kayıt beklediği için 64 yetiyor (bizim çıkarımımız, ölçüm). Durum: geçerli.
- **Genişlik:** 128 bit, çünkü BP s2'de PE çevrimde 4 int32 üretir (D74).
- **Derinlik:** PE başına en çok bir geçişin çıkışı bekler (D94): T ≤ W + 4 = 36 (W = 32, D97). 64 yeter, batch'ten bağımsız.
- **Fiziksel yer:** BRAM (D111).

### D13 — `mac.v`'nin `sel` kodlaması
> **Özet:** Tek MAC biriminin üç girişten hangisini seçeceğinin 2 bitlik kodlaması belirlendi; bugünkü PE'de bu seçim DSP bloğunun içinde yapılıyor (D105) (bizim tercihimiz). Durum: geçerli.
- **Ne:** 00 = partial_sum, 01 = passed_value, 10 = accumulated_value.
- **Durum:** Kesin; Egemen'in referans PE'lerinde geçerli. Bugünkü PE'de seçim DSP48E1'in içinde (D105).

### D18 (PE-a5) — BP s2'de çıktı grubu ↔ çekirdek alt kümesi
> **Özet:** BP stride 2'de dört çıktı grubunun çekirdeğin hangi satır/sütunlarını kullandığı ileri geçişteki dolguya bağlı; Shao dolguyu yazmıyor → eşleme matematiksel olarak türetildi ve doğrulandı (ölçüm). Durum: geçerli.
- **Kural:** Çift grup, ileri dolgu 0 iken çekirdeğin {0, 2}, dolgu 1 iken {1} satır/sütununu kullanır.
- **Kanıt:** `[Ölçüldü]` `kontrol_pe.py` (adjoint testi) ve sistem golden'ı, dolgu 0 ve 1 (D58).
- **Dolgu değeri:** Shao'da yok; NITI'nin varsayılanı 1 `[NITI GitHub: ti_torch.py, TiConv2d]`. RTL ikisini de destekler.
- **Durum:** Kesin.

### D19 (PE-a6) — BP s2'de hata satırı ↔ PE satırı
> **Özet:** Fig. 4(b)'deki BP stride 2 için hata satırlarının PE satırlarına dağılımı metinde yok → şekilden okunan eşleme kullanıldı ve doğrulandı (şekil, ölçüm). Durum: geçerli.
- **Kanıt:** `[PDF şekil]` Fig. 4(b); metinde yok. `[Ölçüldü]` Sistem golden'ında doğrulandı (D58).
- **Durum:** Kesin.

### D20 (PE-a7) — WG'de a/e satırlarının MAC'lere sırası
> **Özet:** Fig. 5'teki WG'de aktivasyon ve hata satırlarının MAC'lere sırası metinde yok → şekilden okunan sıra kullanıldı; sonucun doğru olduğu ölçüldü (şekil, ölçüm). Durum: geçerli.
- **Kanıt:** `[PDF şekil]` Fig. 5; metinde yok. `[Ölçüldü]` Sonuç matematiksel tanımla aynı (D58).
- **Durum:** Kesin.

### D21 (PE-a8) — WG birikiminin int32'ye sığması
> **Özet:** WG'de toplam bütün batch boyunca birikir; en kötü durumda int32 yalnız batch 130'a kadar garantili. Tasarım batch 256 kullanıyor: garanti yok, ama gerçek veride taşma olmadığı ölçüldü (hesap, ölçüm). Durum: geçerli.
- **FP hesabı:** 512 kanal: 127² · 9 · 512 = 74.322.432 < 2³¹ − 1.
- **WG hesabı:** 32×32 harita: 127² · 1024 · B < 2³¹ − 1 → B ≤ 130. İlk katmanın girişi −128 olabildiği için (D23) orada B ≤ 129.
- **Ölçüm (22.12, Final Model aritmetiği) `[Ölçüldü]`:** Batch 256'da en büyük toplam int32 sınırının FP'de %0,18'i, BP'de %0,29'u, WG'de %0,21'i
  (başlangıç, ilk epoch, 30., 134. ve 200. epoch ağırlıkları; her birinde 2 batch). 24.11'de eski aritmetikle WG'de en büyük |G| 1,87·10⁶ idi.
- **Taşarsa:** Donanım ve yazılım modeli aynı şekilde sarar (D89).

### D22 (PE-a9) — FC katmanlarının PE'ye eşlenmesi
> **Özet:** Shao FC katmanlarının PE dizisine nasıl eşlendiğini anlatmıyor → konu sonradan kapsam dışına çıktı: ağın sonu FC yerine stride 2 bir konvolüsyonla yapıldı (D101). Durum: değişti.
- **Durum:** Kapandı: ağda ayrı FC katmanı yok; son s2 conv tek FC'ye denk (D101). `[PDF tam]` Shao yalnız "output-stationary dataflow for other computation patterns" diyor.

### D23 (PE-a10) — İlk katmanda −128 girişi
> **Özet:** NITI ilk katmanın girişini −128..127 aralığına kırpıyor, diğer katmanlar simetrik −127..127 (D9) → PE'nin ilk katmanda −128'i de doğru işlemesi gerekiyor; test vektörlerine −128 eklendi (NITI kodu). Durum: geçerli.
- **Kanıt:** `[NITI GitHub]` `TiFloatToInt8` girişi −128..127'ye kırpıyor.
- **Durum:** Kesin; PE test vektörlerinde −128 var.

---

## SRU (Scaling and Rounding Unit) — tamamlandı (tek kanal + 16-paralel)

**Kaynaklar:** Shao II-B-1 (s.255, algoritma) + Algoritma 1 (s.256) + III-B
ve Fig.6 (s.257, donanım) + Fig.8 (s.258, sistem). NITI hakem: bp formülü ve
B(V) tanımı (s.3252-3253), Alg. 1-3 (s.3252-3254).

**Doğrulanan (varsayım değil):**
- SRU, int32/int8 veri + shifting-bit alıp int8 üretiyor; LMS ve GMS AYNI
  donanım birimiyle yapılıyor `[PDF tam: III-B]`.
- Fig.6 bit alanı: 32-bit = [üst bitler | 8 | shift-bit]; shift-bit alanı
  üst yarı (a) ve alt yarı (b)'ye ayrılıyor; a>b ise +1 `[PDF şekil,
  doğrudan tekrar incelendi]`.
- Shao'nun SRU'sunda **hiç bölücü yok**, yalnızca kaydırma+yuvarlama
  `[PDF tam: III-B, III-C]` — CLU'daki tek bölücüyle (divider IP)
  karıştırılmamalı.

### SRU-a1, a2, a3, a8 — dört seçim bir arada
Vektör dosyalarının ilk satırındaki ayar kodu `1 1 0 1` bu dört seçimi tutar. Tek SRU testinde 2297/2297 `[Ölçüldü]`.

| Kod | Soru | Seçim | Ayrıntı |
|---|---|---|---|
| SRU-a1 | Alg. 1 satır 6'nın alt yarısı | Shao'nun yazımı f[bp/2, 0]; 16×16 sistemde NITI'ninki (D109) | D24 |
| SRU-a2 | Tek bp | f'nin en alt biti atılır, bp − 1 ile devam | D25 |
| SRU-a3 | Sonuç 128 olursa | Kırpma yok, 8 bitte sarılır (+128 → −128); 16×16 sistemde a/e'nin LMS'i kırpar (D109) | D26, D59 |
| SRU-a8 | GMS kaydırması | Δ = G − ℓ | D31 |

**Tezde yazılacak risk (SRU-a3):** Alg. 1'de kırpma adımı yok, NITI'nin kodunda var (`int8_clip`). Kırpma olmayınca büyük bir pozitif
değer negatife dönebilir: 2040 → 128 → −128.

### D24 (SRU-a1) — Alg. 1 satır 6'da alt yarı
> **Özet:** SRU yuvarlamasında (Alg. 1 satır 6) alt yarının bit aralığı Shao'da f[bp/2, 0], NITI'de f[bp/2 − 1, 0] → önce Shao'nun yazdığı alındı; bunun sonucu sıfıra doğru kaydırdığı ölçüldü. 16×16 sistemde NITI'nin aralığı kullanılıyor (D109); blok testleri ve Adım 4'te Shao'nunki (makale, ölçüm). Durum: değişti.
- **Kanıt:** `[PDF tam]` Shao satır 6: "f[bp-1,bp/2] > f[bp/2,0]". `[Ölçüldü]`

  | bp | Shao: yukarı yuvarlama oranı / ort. hata | NITI: aynı |
  |---|---|---|
  | 2 | 0 / −0,38 LSB | 0,25 / −0,13 LSB |
  | 8 | 0,22 / −0,28 LSB | 0,47 / −0,03 LSB |

### D25 (SRU-a2) — bp tek olduğunda
> **Özet:** Kaydırma miktarı bp tek sayı olduğunda Shao'nun yazdığı yöntem (en alt bit atılıp bp − 1 ile devam) kullanıldı; NITI'nin kodundan farklı sonuç verdiği ölçüldü (makale, ölçüm). Durum: geçerli.
- **Kanıt:** `[Ölçüldü]` Örneklerin %26–50'si NITI'nin koduyla farklı (en çok bp = 1'de).

### D26 (SRU-a3) — Yuvarlama sonucu 128 olursa
> **Özet:** Alg. 1'de kırpma adımı yok → sonuç 8 bitte sarılır (+128 → −128). ±127'ye doyurma denendi (D38), makaleye sadakat için geri dönüldü (D59). 16×16 sistemde a ve e'nin LMS aşaması ±127'ye kırpar (D109); sarma yalnız gradyanın LMS aşamasında kalır (makale, ölçüm). Durum: geçerli.
- **Kanıt:** `[Ölçüldü]` Rastgele 200.000 değerin %0,3–0,8'i 128'e ulaşıyor.

### D27 (SRU-a4) — bp = max(0, B − 7)
> **Özet:** SRU'nun kaydırma miktarı bp = max(0, B − 7): en büyük değerin bit sayısı 7'yi aşıyorsa fazlası kadar sağa kaydırılır (Shao ve NITI). Durum: geçerli.
- **Kanıt:** `[NITI makalesi]` "If b := B(V) > 7, then the 32-bit results are shifted right by b − 7 bit". Gradyanın hedefi m_u: D40.

### D28 (SRU-a5) — B(V) = `bit_length()`, ceil(log2) değil
> **Özet:** Shao "en büyük etkin bit genişliği" diyor ama formül vermiyor → NITI makalesindeki tanım alındı: değeri temsil etmek için gereken en az bit sayısı (NITI'nin kodundaki log2 hesabından yalnız 2'nin tam kuvvetlerinde ayrışır) (NITI makalesi, ölçüm). Durum: geçerli.
- **Kanıt:** NITI §3.2 (s. 3253): "minimum number of bits required to fully represent the maximum value". `[Ölçüldü]` NITI kodunun
  `ceil(log2(max))`'ı yalnız 2'nin tam kuvvetlerinde farklı (ör. 128: 8'e karşı 7).
- **Durum:** Kesin; `bit_length32.v` 154/154.

### D29 (SRU-a6) — Maksimum = mutlak değerlerin maksimumu
> **Özet:** Grubun "en büyük değeri" mutlak değerlerin en büyüğü olarak alındı; NITI'nin kodu da böyle (NITI kodu). Durum: geçerli.
- **Kanıt:** `[NITI GitHub]` `torch.max(torch.abs(input))`.

### D30 (SRU-a7) — "Grup" tanımı
> **Özet:** Shao LMS'in çalıştığı "grup"u "katman çıktısının bir parçası" diye tanımlıyor, boyunu vermiyor; Fig. 8'de her PE satırının sonunda bir SRU var → grup, bir PE satırının ürettiği değerler. 16×16 dizide bir grup = satırın bir çevrimde verdiği 16 değer (D76) (makale, şekil, bizim çıkarımımız). Durum: geçerli.
- **Kanıt:** `[PDF tam: III-B]` "a group of int32 output data, which is part of the full-layer outputs". `[PDF şekil]` Fig. 8: 16 satır,
  16 SRU.
- **Ortak G:** 16 SRU tek bir G kullanır; `[PDF tam]` III-B global maksimumu bütün çıkışlar üzerinden tanımlıyor.
- **Varsayım:** 16 satır eş zamanlı çalışır `[Çıkarım]`.
- **Grup sayısı sınırı:** Tek PE'li sistemde 64 (D63); dizide sınır yok (D83).

### D31 (SRU-a8) — Δ = G − ℓ, B(M) − B(M_g) değil
> **Özet:** GMS'teki ek kaydırma Δ, iki aşamanın kaydırma miktarlarının farkı (G − ℓ) olarak alındı; bit sayılarının farkıyla hesaplamanın küçük gruplarda yanlış sonuç verdiği ölçüldü (ölçüm). Durum: geçerli.
- **Kanıt:** `[Ölçüldü]` B farkı, B < 7 olan küçük gruplarda yanlış sonuç veriyor (ℓ orada 0'da kalır, B azalmaya devam eder).

### D32 (SRU-a9) — Ölçek üssü: s_çıkış = s_giriş + G
> **Özet:** SRU'dan çıkan değerin ölçek üssü, girişin üssüne yapılan toplam kaydırma (G) eklenerek güncellenir (NITI Alg. 2). Durum: geçerli.
- **Kanıt:** `[NITI makalesi + GitHub]` Alg. 2 satır 1. Konvolüsyonda s_giriş = s_a + s_w.

### D33 (SRU-a10) — a ve e için yuvarlama tipi
> **Özet:** Shao a ve e için de Alg. 1'i anlatıyor; NITI'nin kodu a ve e'de en yakına yuvarlama, yalnız gradyanda Alg. 1 kullanıyor → önce Shao'ya uyuldu. 16×16 sistemde a ve e'nin LMS aşaması en yakına yuvarlar (D109); blok testleri ve Adım 4'te Alg. 1 (makale, ölçüm). Durum: değişti.
- **Kanıt:** `[NITI GitHub]` a/e için `RoundShift`, gradyan için `PstoShift`.

### D34 (SRU-a11) — İki aşamalı ölçekleme tek aşamalıyla aynı sonucu vermez
> **Özet:** İki aşamalı ölçekleme (LMS + GMS), bütün katmanı tek seferde ölçeklemekten bazı değerlerde 1 LSB farklı sonuç verir; bu yöntemin doğal sonucu, hata değil (ölçüm). Durum: bilgi.
- **Kanıt:** `[Ölçüldü, sentetik]` Farklı ölçekli gruplarda değerlerin %7–26'sı 1 LSB farklı, daha fazlası yok.

### D35 (SRU-a12) — Gradyan (g) SRU'dan geçiyor mu
> **Özet:** Shao WG çıkışlarının (ağırlık gradyanları) SRU'dan hangi hedef genişlikle geçtiğini yazmıyor; NITI m_u bit kullanıyor → soru D40 ile kapandı: gradyan SRU'dan m_u bit hedefle geçer. Durum: değişti.
- **Durum:** Kapandı (31.10): D40. Shao'nun metni (III-D) PE dizisinin bütün çıkışlarının SRU'dan geçtiğini söylüyor `[PDF tam]`.

### D36 (SRU-a13) — Max Regs yalnız B'yi saklar (6 bit)
> **Özet:** SRU'nun ortak üssü (G) için bütün değeri değil yalnız en büyük bit genişliğini (B, 6 bit) saklamak yeter, çünkü en büyük değerin B'si B'lerin en büyüğüdür (bizim çıkarımımız). Durum: geçerli.
- **Kanıt:** `[Çıkarım]` B monoton → B(max) = max(B). RTL: `global_max_b.v`, `global_max_reducer16.v`.
- **Durum:** Kesin (Ömer onayladı, 03.11).

### D37 (SRU-a14) — Küçük kaydırmada Alg. 1 kesme yapar
> **Özet:** Kaydırma 1, 2 ya da 3 bit iken Shao'nun yazdığı Alg. 1 hiç yukarı yuvarlamaz, yani düz kesmedir; NITI'nin alt yarısıyla (D109) bu yalnız 1 bitte olur. Yöntemin özelliği, kod hatası değil (ölçüm). Durum: bilgi.
- **Neden:** Tek bp'de en alt bit atılır, yani bp = 1 → 0 bit, bp = 3 → 2 bit kalır. 2 bitte Shao'nun alt yarısı üst yarıyı da içerir;
  üst yarı ondan büyük olamaz.
- **Kanıt:** `[Ölçüldü, 22.12]` Bütün kesir değerleri denendi. Yukarı yuvarlama oranı, bp = 1 / 2 / 3 / 4: Shao 0 / 0 / 0 / 0,125;
  NITI 0 / 0,25 / 0,25 / 0,375.

---

## Ömer tarafı ve sistem kararları (02–03.11.2026)

Ömer'in ayrı dosyasındaki maddeler buraya yeniden numaralanarak taşındı; o dosyanın geçici D29–D54 numaraları artık kullanılmıyor.
Başlıklardaki K ve T kodları o dosyadan. Adım 4'ün ayrıntılı tasarımı: `rtl/system_step4/FSM_DESIGN.md`.

### D38 — SRU-a3: ±127'ye doyurma (geri alındı)
> **Özet:** Yuvarlama sonucu 128'e ulaşınca pozitif bir değerin −128'e sarılıp işaret değiştirmesini önlemek için ±127'ye doyurma denendi (NITI'nin kırpması gibi); makaleye sadakat için 03.11'de geri alındı (D59). Durum: değişti.
- **Durum:** Geri alındı, yerini D59 aldı. Ölçümler D59'un bedelini gösterdiği için duruyor.
- **Ölçümler:** `[Ölçüldü]` Ağ başına 200 rastgele training adımı:

  | | ag1 | ag2 |
  |---|---|---|
  | Doyma yok: sapması %10'u aşan adımlar | %7 | %18,5 |
  | Doyma yok: en kötü sapma | %147 | %183 |
  | Doymalı: en kötü sapma | %6,9 | %7,0 |

- **Kaynaklar:** `[PDF tam]` Shao Alg. 1'de taşma adımı yok, çıkış "rounded 8-bit integer". `[NITI GitHub]` `ti_torch.py` 23–72: üç
  yuvarlamada da `int8_clip` var.
- **Geri dönmek gerekirse:** işaretten önce `q[6:0] | {7{q[7]}}` (q ≤ 128 iken min(q, 127) ile aynı).

### D39 — Pooling birimi yok (K1)
> **Özet:** Shao'nun function engine'inde pooling birimi var, ama eğittiği VGG16 benzeri ağda max-pooling yerine stride 2 konvolüsyon kullanılıyor → pooling gerçeklenmedi (makale III-D, IV). Durum: geçerli.
- **Kanıt:** `[PDF tam]` III-D (s. 258): function engine "ReLU, pooling, and weight update" içeriyor; IV (s. 258): max-pooling yerine s2 conv.
- **Sapma:** Fig. 8'e göre bir birim eksik. Bizim ağımız onu kullanmıyor (D101).
- **Durum:** Ömer, 31.10.

### D40 — Gradyan (g) SRU'dan m_u hedefiyle geçer (K2a); D35'i kapatır
> **Özet:** Shao m_u'dan söz etmiyor; NITI gradyanı en çok m_u bitlik bir güncellemeye indiriyor → gradyan SRU'dan m_u bit hedefle çıkar; ayrı bir öğrenme oranı yok, adım büyüklüğünü m_u belirler. 16×16 sistemde LMS 7 bite, GMS m_u'ya indirir (D109) (NITI makalesi ve kodu). Durum: değişti.
- **Kanıt:** `[NITI GitHub + makale]` Alg. 1 satır 13, §3.3: g, b − m_u kadar kaydırılır.
- **Taşma:** LMS hedefi m_u ≤ 6 iken |q| ≤ 2^m_u ≤ 64, taşma olamaz. LMS hedefi 7 olunca (D109) bu garanti kalkar: bkz. D109 "Gradyanda sarma".
- **RTL:** D61.
- **Durum:** Ömer, 31.10.

### D41 — w − g ±127'ye doyurulur (K2b)
> **Özet:** Shao ağırlık güncellemesinin taşmasını yazmıyor → w − g sonucu ±127'ye doyurulur; NITI'nin kodu da böyle, sarma ağırlığın işaretini çevirirdi (NITI kodu). Durum: geçerli.
- **Kanıt:** `[NITI GitHub]` `ti_torch.py` 21 (`weight_update`), 71–72 (`int8_clip`).
- **Durum:** Ömer, 31.10. `wu_unit.v` 65.536/65.536.

### D42 — GMS bütün tüketicilerden önce uygulanır (K3)
> **Özet:** Shao GMS'i yalnız PE'ye giden yolda anlatıyor → GMS ağırlık güncellemeden ve CLU'dan önce de uygulanır, çünkü CLU son katmanın değerlerini tek bir ölçek üssüyle alıyor ve farklı ölçekte kalan gruplar tek üsle ifade edilemez (makale III-B/C/D'den çıkarım). Durum: geçerli.
- **Kanıt:** `[PDF tam]` III-C: CLU son katmanı tek s_a ile alıyor. III-D (s. 258): "The outputs of PE array are scaled and rounded by SRU
  before transmitted to the output buffer." Ağırlık güncelleme ve CLU yolunda GMS metinde açıkça yazmıyor `[Çıkarım]`.
- **Durum:** Claude, Ömer'in onayıyla, 31.10.

### D43 — Test ağı: 1 PE; son katman 3×3 conv (K4 + K5)
> **Özet:** İlk tam sistem (Adım 4) 16×16 dizi yerine tek PE ile kuruldu, son katman FC yerine 3×3 konvolüsyon; bütün akışı küçük ölçekte doğrulamak içindi (bizim tercihimiz). Güncel 16×16 sistemde karşılığı D72–D93. Durum: Adım 4.
- **Ne:** Dizinin satırları zamanla taklit edilir. Son katman 3×3 girişte dolgusuz 3×3 conv (36 girişli FC'ye eşdeğer), çıkışı CLU'ya gider.
- **Durum:** Ömer, Adım 4.

### D44 — GMS + ReLU ayrı bir kopyalama geçişinde (K6a)
> **Özet:** Tek PE'li sistemde GMS ve ReLU ayrı bir kopyalama geçişinde yapılıyordu; bu, Shao Fig. 6'daki "GMS tampondan PE'ye giderken" yapısından sapıyordu → 16×16 sistemde Fig. 6'ya dönüldü (D78). Durum: değişti.
- **Durum:** Ömer, Adım 4. Dizili sistemde yok (D78).

### D45 — Ağırlık güncelleme tampona doğrudan yazar (K6b, T9)
> **Özet:** Güncellenen ağırlığın nereye yazılacağı belirlendi: ağırlık güncellemesi tek geçişte GMS, w − g ve tampona geri yazmayı yapar (bizim tercihimiz). Durum: geçerli.
- **Durum:** Ömer, Adım 4. Dizili sistemdeki hâli D93.

### D46 — Faz sırası: BP eski ağırlıkla, sonra WG, sonra WU; 1. katmanda BP yok (K7, T3)
> **Özet:** Shao bir training adımındaki işlerin sırasını yazmıyor → NITI'nin sırası alındı: BP eski ağırlıklarla, sonra WG, sonra ağırlık güncellemesi; ilk katmanda BP yok (NITI kodu). Durum: geçerli.
- **Kanıt:** `[NITI GitHub]` NITI'nin kod sırası.
- **Durum:** Kesin.

### D47 — Döngü sırası, Adım 4 (T1)
> **Özet:** Tek PE'li sistemde döngü sırası Shao'nun "ağırlıklar kanal bitene kadar sabit" kuralına göre seçildi: FP çıkış kanalı → giriş kanalı → örnek → satır, BP giriş kanalı → çıkış kanalı → örnek → satır, WG FP gibi; bedeli kısmi toplam kuyruğunun büyümesi: test ağlarında en çok 144 değer (makale III-A, III-D). 16×16 sistemde döngü sırası D85 ve D94'te. Durum: Adım 4.
- **Ne:** FP o→c→b→r, BP c→o→b→p, WG o→c→b→r.
- **Kanıt:** `[PDF tam]` III-D (s. 258) ve III-A-1: ağırlıklar kanal bitene kadar sabit.
- **Durum:** Ömer, 02.11.

### D48 — Bir katman, batch'in bütün örnekleri bitmeden kapanmaz (T2)
> **Özet:** Bir katman, sonrakine geçmeden batch'in bütün örnekleri için bitirilir; katman başına tek ölçek üssü bunu gerektirir (makale III-D, NITI). Durum: geçerli.
- **Kanıt:** `[PDF tam]` III-D; `[NITI GitHub]` katman başına tek ölçek üssü.
- **Durum:** Kesin.

### D49 — Max Regs SRU'nun içinde; FSM G'yi SRU'dan alır (T4)
> **Özet:** Tek PE'li sistemde SRU'nun yerel maksimumları ve ortak üssü SRU'nun kendi tamponunda tutuluyor, denetleyici ortak üssü SRU'dan alıyordu (bizim tercihimiz). 16×16 sistemde yerel kaydırma her verinin yanında tamponda, ortak üs bölge register'ında (D81, D83). Durum: Adım 4.
- **Durum:** Ömer, 03.11, Adım 4. Yapı D36'daki gibi.

### D50 — Tek komut, tek "bitti"; boru hattı yok (T5)
> **Özet:** Shao denetleyicinin bloklarla nasıl konuştuğunu tanımlamıyor → komutlar tek tek verilir, her komut bitince "bitti" döner, boru hattı yok (bizim çıkarımımız). Bedeli düşük başarım (D108). Durum: geçerli.
- **Ayrıntı:** İki komut arasında en az 1 çevrim boşluk var. Yükleme ile akış bu yüzden örtüşmez.
- **Durum:** `[Çıkarım]` Shao da NITI de kontrol arayüzünü tanımlamıyor.

### D51 — BP s2'de tamamen kırpılacak geçişler atlanır: ⌈(H + p)/2⌉ geçiş (T6)
> **Özet:** BP stride 2'de tamamen dolguya düşecek geçişler hiç yapılmaz; Shao'nun amacı stride 2'de boşa giden işlemleri ayıklamak (makale I, III-A). Durum: geçerli.
- **Kanıt:** `[PDF tam]` Shao'nun amacı boşa giden (dummy) işlemleri ayıklamak (I, III-A, V); bu geçiş metinde yok.
- **Durum:** Kesin.

### D52 — Dolguya düşen BP s2 çıktıları gruba girmez, yazılmaz (T7)
> **Özet:** BP stride 2'de dolguya düşen çıktılar SRU grubuna girmez ve yazılmaz, çünkü var olmayan değerler grubun en büyük değerini belirlememeli (makale III-B'den çıkarım). Durum: geçerli.
- **Kanıt:** `[PDF tam]` III-B'den çıkarım.
- **Durum:** Kesin.

### D53 — ReLU ile GMS'in sırası sonucu değiştirmez (T8)
> **Özet:** ReLU'yu GMS'ten önce ya da sonra uygulamanın sonucu değiştirmediği bütün durumlar denenerek gösterildi; bu, ReLU'nun LMS çıkışında uygulanmasına izin verir (ölçüm). Durum: geçerli.
- **Kanıt:** `[Ölçüldü]` Bütün int8 değerleri × 0–31 kaydırma × maskenin işaret sınıfları (49.152 durum) ve sistem düzeyinde bit bit aynı.
- **Dikkat:** ReLU-geri maskesi için geçerli değil; maske GMS'ten sonraki değerden alınır (D86).

### D54 — Katman tablosu FSM'e giriş portlarından gelir (T10)
> **Özet:** Katmanların boyutları (kanal, harita, stride, dolgu) denetleyiciye giriş portlarından verilir (bizim tercihimiz). Durum: geçerli.
- **Durum:** `[Çıkarım]` Testbench dosyadan sürüyor.

### D55 — Sistem golden'ında CLU yer tutucu fonksiyonla hesaplanır (T11)
> **Özet:** Sistem düzeyindeki referans modelde CLU, gerçek CLU ile bit bit aynı sonucu veren basit bir fonksiyonla hesaplanır; bugün en yakına yuvarlamayla (D60) (ölçüm). Durum: geçerli.
- **Kanıt:** `[Ölçüldü]` Egemen'in golden modeli ve `clu_top.v` ile 1500 rastgele vektörde (EPU ve TEU dalları) bit bit aynı.

### D56 — İŞ_BAŞLA komutu (T12)
> **Özet:** Her işin başında bir İŞ_BAŞLA komutu tamponları sıfırlar ve SRU'nun hedef genişliğini (7 ya da m_u) ayarlar (bizim tercihimiz). Durum: geçerli.
- **Durum:** `[Çıkarım]` Ömer, 02.11.

### D57 — CLU'nun son >>4'ü için LFSR'li stokastik yuvarlama (askıda)
> **Özet:** CLU'nun son 4 bitlik kaydırması için NITI'deki gibi stokastik yuvarlama seçildi; rastgele sayı için kanal başına bir LFSR (NITI kodu, üreteç bizim tercihimiz). 03.11'de en yakına yuvarlamaya dönüldü (D60); birim hazır bekliyor. Durum: değişti.
- **Yöntem:** q = |x| >> 4, f = |x| mod 16; f > r ise q + 1, sonra ±127. r, 16 bit Fibonacci LFSR'nin (x^16 + x^14 + x^13 + x^11 + 1,
  periyot 65.535) alt 4 biti. Kanal başına ayrı LFSR.
- **Kanıt:** `[NITI GitHub]` `ti_loss.py` 35, `ti_torch.py` 33–46. `[Ölçüldü]` Python = RTL 40.960/40.960; aynı r ile NITI'nin
  `StoShift`'iyle 80.001 × 16 durumda aynı.
- **Durum:** Ömer, 02.11; 03.11'de askıya alındı (D60). Birim `rtl/blocks/clu_round/`'da, CLU'ya bağlı değil.

### D58 — BP s2 akışları ve dolgu: golden doğrulaması (D18, D19, D20 için)
> **Özet:** BP stride 2'nin akışları ve dolgu davranışı, ön-getirmenin referans modelinde iki dolgu değeriyle doğrulandı; D18–D20'deki eşlemelerin sistem içinde de doğru olduğunu gösterir (ölçüm). Durum: bilgi.
- **Kanıt:** `[Ölçüldü]` Komut yorumlayıcı katman fonksiyonlarıyla bit bit aynı: dolgu 0 (ag1, 2. katman), dolgu 1 (ag2, 2. katman).

---

## Adım 3 kararları (03.11.2026)

### D59 — SRU-a3: doyma yok (D38 geri alındı)
> **Özet:** Shao'nun Alg. 1'inde kırpma adımı yok → yuvarlama 128 üretirse sonuç 8 bitte sarılır (+128 → −128). Bedeli ölçüldü: test ağlarında adımların %7–18,5'inde aktivasyonlar %10'dan fazla saptı. 16×16 sistemde a ve e'nin LMS aşaması artık kırpıyor (D109); kural yalnız gradyanın LMS aşamasında etkili (makale, ölçüm). Durum: geçerli.
- **Kanıt:** `[PDF tam]` Alg. 1 (s. 256). Bedelin ölçümleri D38'de; ag1'de tek bir sarma 1. katmanın en büyük sapmasını %1,3'ten %40'a
  çıkarıyor `[Ölçüldü]`.
- **GMS saramaz:** bütün girdiler denendi (giriş −128..127, kaydırma 1–31), en büyük sonuç 64 `[Ölçüldü, 22.12]`.
- **D9 ile ilişki:** SRU −128 üretebilir. PE, ReLU, WU ve CLU −128'i doğru işliyor `[Ölçüldü]`.
- **Durum:** Ömer, 03.11: makaleye sadakat. `sru_golden.py`'de `DOYMA = False`, ayar kodu `1 1 0 1`.

### D60 — CLU'nun son >>4'ü en yakına yuvarlanır (D8; D57 askıda)
> **Özet:** CLU'nun son 4 bitlik kaydırması en yakına yuvarlanır; NITI stokastik yuvarlamanın 1000 sınıflı veri kümelerinde gerekli olduğunu söylüyor, bizim ağımız 10 sınıflı (NITI makalesi, bizim tercihimiz; farkın etkisi ölçülmedi). Durum: geçerli.
- **Ne:** `(e + 8) >> 4`.
- **Kanıt:** `[PDF tam: NITI §3.5, s. 3255]` "For a dataset with 1000 classes like ImageNet, stochastic rounding is necessary to avoid
  round bias in e_i."
- **Durum:** Ömer, 03.11. Farkın training'e etkisi ölçülmedi.

### D61 — SRU'ya hedef girişi (D40'ın RTL'i)
> **Özet:** SRU'daki sabit 7 yerine 3 bitlik bir hedef girişi var: a ve e için 7, gradyan için m_u. 16×16 sistemde LMS her işte 7 bite iner; hedef girişi yalnız ortak üssü (G) ve yuvarlama türünü seçer (D109) (bizim tasarımımız). Durum: değişti.
- **Ne:** `lms_group16.v`, `global_max_b.v`, `global_max_reducer16.v`'de `hedef` girişi. Değer 1–7, bir iş boyunca sabit (D56).
- **Kanıt:** `[Ölçüldü]` Hedef 7 ile eski SRU testleri aynen geçiyor; `tb_sru_gradyan` (m_u 1–5) 1865/1865; 4/4 mutasyon yakalandı.
- **Durum:** Ömer, 03.11.

### D62 — CLU'nun "hazır" sinyali: sabit 77 çevrim
> **Özet:** CLU'nun sonucu ne zaman hazır olduğunu bildiren bir sinyali yok → CLU başlatıldıktan sonra sabit 77 çevrim beklenip çıkış alınır; 77 = bölücünün 66 çevrimlik gecikmesi + 10 kanalın sırayla girişi + 1 (bizim tercihimiz, ölçüm). Durum: geçerli.
- **77 = 66 + 10 + 1:** 10 kanal sırayla bölücüye girer, son sonuç 66 çevrim sonra yazılır, bir çevrim sonra yakalanır.
- **Kanıt:** `[Ölçüldü]` 77 ile 1940 vektörün hepsi doğru, 76 ile hatalı. `tb_fe_top` 456.144/456.144 (gerçek IP'yle de).
- **Risk:** Bölücünün gecikmesi 66'dan farklı üretilirse sonuç sessizce bozulur; betik denetliyor (D114).
- **Durum:** Ömer, 03.11.

---

## Adım 4 kararları (03.11.2026)

### D63 — SRU tamponu 64 grup (Adım 4)
> **Özet:** Tek PE'li sistemde bir işte 60'a yakın SRU grubu oluştuğu için SRU'nun grup tamponu 16'dan 64'e büyütüldü (ölçüm). 16×16 sistemde bu tampon kullanılmıyor (D83). Durum: Adım 4.
- **Ne:** `MAX_GROUPS = 64`, sayaçlar 7 bit. Bir işte en çok 56 (ag1) ve 60 (ag2) grup oluşuyor `[Ölçüldü]`.
- **Kanıt:** `[Ölçüldü]` `tb_sru_buyuk` 8508/8508; 16 gruplu SRU aynı testte 1241 hata veriyor.

### D64 — Entegrasyonun arayüz sözleşmesi (Adım 4)
> **Özet:** Tek PE'li sistemin blokları arasındaki arayüz sözleşmesi: denetleyici değişmeden kalır, komutları tek bir yürütücü bloklara dağıtır, SRU'nun GMS çıkışı bir FIFO'ya yazılır (bizim tasarımımız). Durum: Adım 4.
- **Belge:** `rtl/system_step4/INTERFACE.md`. Maddeleri:
  - **A1:** FSM değişmez; G'yi SRU verir.
  - **A2:** Tek komut yürütücü bütün "bitti"leri verir.
  - **A3:** SRU'nun GMS akışı 64 gruplu bir FIFO'ya yazılır.
  - **A4:** Son grup bekletilir, ÖLÇEK komutu iter.
  - **A5:** Bellekler register dizisi.
  - **A6:** Psum FIFO 256 × int32.
  - **A7:** Tek kanallı SRU, 64 grup.
- **Durum:** `[Çıkarım]` Ömer, 03.11. Shao arayüzleri tanımlamıyor.

### D65 — Golden'da float kontrolü doymalı referansta yapılır
> **Özet:** Referans modelde int8 sonucun float sonuca yakınlığı denetleniyor; doymasız SRU (D59) bu kontrolü bozduğu için sıkı eşikler doymalı bir referans çalıştırmasında denetleniyor, doymasız sapma yalnız raporlanıyor (ölçüm). Durum: geçerli.
- **Eşikler:** FP sapması < 0,1 ve kosinüs > 0,95, doymalı referansta.
- **Kanıt:** `[Ölçüldü]` 1. katman sapması doymasız 0,40 (ag1) ve 0,04 (ag2); doymalı en çok 0,035 ve 0,043.
- **Durum:** Ömer, 03.11.

### D66 — PE motoru: satır tamponlu ön-getirme (Adım 4)
> **Özet:** Tek PE'li sistemde bir PE komutu, ön-getirmeyle satır tamponu üzerinden yürütülür: dolgu ve kaydırma satırlar tampona yazılırken yerleşir ve akış referans modelle çevrim çevrim aynıdır (bizim tasarımımız, ölçüm). Durum: Adım 4.
- **Sıra:** 9 ağırlık (1 çevrim) → 3 kaynak satır (3 çevrim) → WG'de hata satırı (1 çevrim) → akış → çıkışlar FIFO'ya ya da gruba.
- **Kanıt:** `[Ölçüldü]` `tb_veriyolu`: her akış çevriminde PE'nin 13 girişi, çıkışları ve gruplar golden'la aynı (ag1 944, ag2 1908 geçiş).
- **Durum:** `[Çıkarım]` Claude, 03.11. Dizideki karşılığı D90, D97.

### D67 — Test belleği ve komut yürütücü (Adım 4)
> **Özet:** Tek PE'li sistemin testinde veri, ayrı tamponlar yerine tek bir bayt dizisi biçiminde test belleğinde tutulur; komut yürütücü bu belleği iki okuma ve bir yazma portuyla kullanır (bizim tasarımımız). 16×16 sistemde yerini çok bankalı tamponlar aldı. Durum: Adım 4.
- **Ne:** 8 KB'lik tek bayt dizisi, çevrimde 16 bayt; iki okuma, bir yazma portu. Bölgeler arasında 16 baytlık desenli boşluk var, böylece
  bölge dışına taşan okuma testte görünür.
- **Durum:** `[Çıkarım]` Claude, 03.11. Dizide yerini çok bankalı tamponlar aldı (D79–D82).

### D68 — `stochastic_round.v`'de latch uyarısı (kapandı)
> **Özet:** SRU'nun yuvarlama devresinde (Alg. 1) sentez aracının latch uyarısı veren bir kodlama biçimi vardı; işlevi etkilemiyordu, 03.11'de düzeltildi ve uyarı kalktı (ölçüm). Durum: geçerli.
- **Çözüm:** `always` bloğunun başında `top = 0; bot = 0;`.
- **Kanıt:** `[Ölçüldü]` Latch yalnız Yosys'te görülüyordu; Vivado eski ve yeni dosyada 0 latch ve aynı LUT sayısını verdi. Bütün SRU testleri
  aynen geçiyor.

---

## Adım 5 öncesi düzeltmeler (03.11.2026)

Bu noktadan sonra projeyi Ego ve Claude yürüttü. Testler iki yolla koşuldu: XSIM komut satırı (davranışsal bölücü) ve Ego'nun Vivado
koşusu (gerçek bölücü IP'si).

### D69 — Tek PE: Fig. 2'nin 9 MAC'i, 6 mod (`pe_birlesik.v`)
> **Özet:** Shao Fig. 2'deki gibi 9 MAC'lik tek bir yeniden yapılandırılabilir PE altı modun (FP/BP/WG × stride 1/2) hepsini yapar; önceden beş ayrı devre (toplam 45 MAC) vardı (makale III-A, Fig. 2). Durum: geçerli.
- **Fig. 2'nin portları:** `[PDF şekil]` 1 = Weights/Errors, 2 = Activations/Errors, 3 = Partial sum, 4 = Passed value / 0, 5 = Accumulated value.
- **Eşleme `[Çıkarım]`:**
  - Port 3 yalnız zincir başlarında (FP/BP s1: satır 0; BP s2: A/B zincirlerinin satır 0–1 başları).
  - Port 4 soldaki MAC'in sonucu ya da 0.
  - Port 5 WG akümülatörü. WG'de port 1 = hata, port 2 = aktivasyon.
  - Çıkış: FP/BP s1 `(m02 + m12) + m22`; BP s2 `m01 + m21` ve `m02 + m22`.
- **Mod geçişi `[Çıkarım]`:** Register'lar modlar arasında ortak; eski değerler en çok 3 çevrimlik 0 akışıyla temizlenir. Motor en az 4 çevrim
  bekler. WG akümülatörü başka moda geçince bozulur, bu yüzden WG komutlarının arasına başka mod girmez.
- **Kanıt:** `[Ölçüldü]` `tb_pe_birlesik` 80.357/80.357 (3000 komut, 1255 mod geçişi), 5/5 mutasyon. Bugünkü sayı 79.512 (D115'te boşta geçen çevrimlerin rastgele modu kalktı, uyarı dizisi değişti). Egemen'in PE testleri 176/176.
  Kaynak: LUT 5127 → 1445, FF 1366 → 360 (DSP'ye geçiş D75'te).
- **Durum:** Claude, 03.11. Egemen'in beş devresi referans olarak duruyor.

### D70 — Tek SRU: hedef girişi + 64 grup aynı klasörde
> **Özet:** SRU'nun hedef girişli ve 64 gruplu kopyaları tek bir SRU'da birleştirildi; aynı adlı modüller aynı projede kullanılamıyordu (bizim tercihimiz). Durum: geçerli.
- **Kanıt:** `[Ölçüldü]` Bütün SRU ve sistem testleri PASS.
- **Durum:** Claude, 03.11.

### D71 — LMS'te |−2^31| 33 bitle karşılaştırılır
> **Özet:** LMS'te −2^31'in mutlak değeri 32 bitte negatif göründüğü için en büyük değer yanlış bulunuyordu → mutlak değerler 33 bitle karşılaştırılıyor (hata düzeltmesi, ölçüm). Durum: geçerli.
- **Kanıt:** `[Ölçüldü]` `tb_lms_uc` 20.013/20.013. Eski LMS [−2^31, 5] grubunda B = 3 buluyordu, doğrusu 32.
- **Durum:** Claude, 03.11. PE çıkışları pratikte −2^31'e ulaşmaz.

### 04.11 notu — Vivado koşusu (gerçek bölücü IP'si, Ego)
- `[Ölçüldü]` Hepsi PASS: PE 176, SRU 8 test, CLU 40, FE 3 test, Adım 4 sistemi 6 test.
- `tb_sru_gradyan` FE betiğinde `launch_simulation` hatası verdi; kök neden bulunamadı. Test SRU betiğinde geçiyor. Tasarımı etkilemez.

---

## Adım 5 kararları — 16×16 PE dizisi (04.11.2026)

Kaynaklar: Shao III-A (s. 256), III-B (s. 257), III-D ve Fig. 8 (s. 258), Table I (s. 259).

**D30, Fig. 8'le uyumlu:** her PE satırının çıkışları satırın sonundaki SRU'ya girer (16 satır, 16 SRU) ve çıkış tamponuna yazılır. Grup =
satırın 16 PE çıkışı, G ortak (Fig. 6).

### D72 — FP ve BP'de PE satırlarına çıkış satırı, sütunlara çıkış kanalı açılır
> **Özet:** Shao "her satır aynı girişi, her sütun aynı ağırlığı paylaşır" diyor (III-D) → FP ve BP'de PE satırları çıkış haritasının satırlarını, sütunlar çıkış kanallarını hesaplar (makale, açılımın ayrıntısı bizim çıkarımımız). Durum: geçerli.
- **Ne:** Satır r çıkış haritasının r. satırını, sütun c c. çıkış kanalını hesaplar. Bir satırın 16 PE'si aynı 3 giriş satırını, bir
  sütunun 16 PE'si aynı 9 ağırlığı alır.
- **Kanıt:** `[PDF tam]` III-D (s. 258): "each row shares the same input and each column shares the same weight"; "Inputs are unrolled along
  the batch or row dimensions for different PE rows, meanwhile, weights are unrolled along the output channel dimension for different PE
  columns." `[PDF şekil]` Fig. 8: giriş bankası → satır, ağırlık bankası → sütun.
- **Seçim `[Çıkarım]`:** Metnin verdiği iki seçenekten (batch / satır) satır seçildi; test ağlarında batch 2–3 olduğu için batch açılımı 16 satırın
  13–14'ünü boş bırakırdı. Sapma değil.
- **Bedel:** Derin katmanlarda harita 16 satırdan küçük olduğu için satırlar boş kalır (D108).
- **Durum:** Claude, Ego'nun onayıyla, 04.11.

### D73 — WG'de PE satırlarına giriş kanalı açılır — AÇIK SORU
> **Özet:** Shao'nun metni WG'de işin PE dizisine nasıl dağıtıldığını çözmüyor → satırlara giriş kanalları, sütunlara çıkış kanalları açıldı; her PE bir kanal çiftinin 3×3 gradyanını kendisi biriktirir (bizim çıkarımımız). Shao'nun kastettiği bu mu, belli değil. Durum: açık.
- **Ne:** PE (r, c), giriş kanalı r ile çıkış kanalı c'nin 3×3 gradyanını batch ve konum boyunca kendi akümülatörlerinde biriktirir.
- **Neden:** Satırlara batch ya da harita satırı açılsaydı her satır aynı gradyanın bir parçasını hesaplardı. Parçaları toplayacak satırlar arası
  toplayıcı Fig. 8'de yok.
- **Kanıt:** `[PDF tam]` III-A: FP/BP dışındaki desenler output-stationary. `[PDF şekil]` Fig. 2 (port 1 "Weights/Errors", port 5 akümülatör),
  Fig. 8. `[Çıkarım]` III-D'deki "batch or row" cümlesinin yalnız FP/BP için yazıldığı kabul edildi.
- **Durum:** Claude, Ego'nun onayıyla, 04.11. Shao'ya sorulmadı.

### D74 — Psum FIFO her PE'nin içinde; kayıt 128 bit (4 şerit), derinlik 64
> **Özet:** Shao Psum FIFO'yu PE'nin parçası olarak çiziyor (Fig. 2) → her PE'nin kendi FIFO'su var; bir kayıt PE'nin bir çevrimlik çıkışı (BP stride 2'de dört kısmi toplam, 128 bit), derinlik 64 (makale; boyutlar bizim seçimimiz). Durum: geçerli.
- **Ne:** Kayıt, PE'nin bir çevrimlik çıkışıdır: FP/BP s1'de yalnız şerit 0, BP s2'de 4 şerit. BP s2'nin B şeritleri (1, 3) bir çevrim gecikmeli
  okunur. Kontroller dizi geneli.
- **Kanıt:** `[PDF tam]` III-A: "nine multiply-accumulate units (MACs), several multiplexers, and a partial sum (Psum) FIFO queue". `[PDF şekil]`
  Fig. 2'de FIFO PE'nin içinde, Fig. 8'de PE dışında FIFO yok.
- **Derinliğin gerekçesi:** D12/D17. **Fiziksel yeri:** BRAM (D111).
- **Durum:** Claude, 04.11.

### D75 — MAC'ler DSP'ye eşlenir (`use_dsp`)
> **Özet:** Shao, PE dizisindeki MAC'lerin DSP bloklarını tükettiğini söylüyor (Table I: 2324 DSP; 256 × 9 = 2304 MAC) → MAC'ler DSP bloklarına eşlendi; bu PE başına LUT kullanımını yarıya indirdi (makale, ölçüm). Durum: geçerli.
- **Kanıt:** `[PDF tam]` IV ve Table I (s. 259): 2324 DSP, "the MACs in PE array consume the most DSP resource"; 256 × 9 = 2304 MAC.
  `[Ölçüldü]` PE başına DSP 0 → 9, LUT 1445 → 723, FF 360 → 72. DSP'siz 256 PE ≈ 370 bin LUT olurdu (VC709: 433 bin).
- **Durum:** Claude, 04.11.

### Adım 5a — `pe_dizi.v` (16×16) ve testi
- **Ne:** 256 `pe_birlesik`; akış satır başına, ağırlık sütun başına. Psum FIFO PE'nin içinde (D74).
- **Kanıt:** `[Ölçüldü]` `tb_pe_dizi` 2.363.392/2.363.392 (400 rastgele komut, 6 mod, her çevrim bütün PE çıkışları); 7/7 mutasyon yakalandı.
- **Sentez (04.11) `[Ölçüldü]`:** DSP 2304, LUT 243.689 (44.032'si LUTRAM), FF 27.808, BRAM 0. Bugünkü değerler D112 ve D113'te.
- **Durum:** Claude, 04.11; Vivado'da PASS (Ego, 04.11).

### D73 eki (04.11) — WG'de hata sütun hattından gelir
> **Özet:** D73'ün açılımında WG'de her sütun farklı bir hata almalı → hata, FP/BP'de ağırlığı taşıyan sütun hattından veriliyor; Fig. 2'de de aynı port FP/BP'de ağırlığı, WG'de hatayı taşıyor (şekil). Durum: geçerli (D73'ün kendisi açık).
- **Kanıt:** `[PDF şekil]` Fig. 2, port 1 "Weights/Errors"; Fig. 8'de bu port sütun hattına bağlı. `[Ölçüldü]` `tb_pe_dizi` PASS; hatayı satırdan
  veren eski bağlantı 55.808 hata veriyor.

### D76 — Dizide SRU grubu: bir PE satırının bir çevrimde verdiği 16 değer (D30'u daraltır)
> **Özet:** Shao SRU grubunun boyunu vermiyor (III-B) → 16×16 dizide bir grup, bir PE satırının bir çevrimde ürettiği 16 değerdir, çünkü satırda 16 PE var ve satırın SRU'su 16 değer alıyor (Fig. 8; bizim çıkarımımız). Durum: geçerli.
- **Ne:** Sütun başına bir değer, en çok 16:
  - FP / BP: aynı (örnek, konum)daki 16 kanal. BP s2'de dolguya düşenler girmez (D52).
  - WG: aynı (giriş kanalı, ki, kj)deki 16 çıkış kanalı.
- **Kanıt:** `[PDF şekil]` Fig. 8: satırın 16 çıkışı satırın SRU'suna gidiyor. `[PDF tam]` III-B: "a group of int32 output data, which is part of the
  full-layer outputs". 16 sayısı metinde yok `[Çıkarım]`.
- **Sonucu:** Grup değiştiği için sayılar Adım 4'le aynı değil `[Ölçüldü]`: ag1'de son ağırlıkların %32'si, ag2'de %10'u farklı. Beklenen bir fark.
- **Doğrulama:** `[Ölçüldü]` Geçiş geçiş çalışan model ile tensör düzeyindeki model bit bit aynı (8 iş, 324 grup).
- **Durum:** Claude, 04.11.

### D77 — Grup kurucu (tam sistemde kullanılmıyor)
> **Özet:** Satır başına SRU gruplarını kuran ara bir bileşen tasarlandı ve ayrı bir testle doğrulandı; tam sistemde gruplama başka yerde yapıldığı için bu bileşen kullanılmıyor (D83) (bizim tasarımımız). Durum: bilgi.
- **Kanıt:** `[Ölçüldü]` `tb_grup_kurucu` 664/664, 6/6 mutasyon yakalandı.
- **Durum:** Claude, 04.11. Yerini D83 aldı; test bileşeni olarak duruyor.

### 5b-3 kararları (04.11, Ego): Fig. 8'in tam yapısı
Çok bankalı tamponlar, dizi için yeni komutlar ve tam sistem testi. NITI bu kararlarda hakem olamıyor: kodu GPU'da çalışan bir PyTorch
programı; tampon, bank, ön-getirme ya da PE dizisi içermiyor, ölçeklemeyi bütün tensör için tek kaydırmayla yapıyor `[NITI GitHub]`.

### D78 — GMS, tampondan PE'ye giderken uygulanır (Fig. 6; D44'ün yerine)
> **Özet:** Shao "değerler bir sonraki aşama için PE'lere verilmeden önce GMS ile ölçeklenir" diyor ve Fig. 6'da GMS tampon ile PE arasında → LMS çıkışı tampona yazılır, GMS ön-getirme sırasında PE'ye giderken uygulanır; tek PE'li sistemdeki ayrı kopyalama geçişi kalktı (makale III-B, Fig. 6). Shao'nun "iki aşama aynı birimde" cümlesiyle gerilim D83'te açık soru. Durum: geçerli.
- **Ne:** LMS çıkışı (int8) ve grubun ℓ'si tampona yazılır. Sonraki işte ön-getirme her değere Δ = G − ℓ kaydırmasını uygular.
- **Kanıt:** `[PDF tam]` III-B (s. 257): "Before the int8 values are passed to PEs for the next stage computation, they need to be scaled by the
  second stage (Global Maximum Scaling, GMS)". `[PDF şekil]` Fig. 6. ReLU'nun yeri sonucu değiştirmiyor (D53).
- **Durum:** Ego, 04.11.

### D79 — Giriş satırı r, bank (r mod 16)'da
> **Özet:** Shao "tamponlar çok bankalıdır, her bank bir PE satırına ya da sütununa karşılık gelir" diyor (III-D) → giriş satırı r, bank r mod 16'ya yazılır; ön-getirme bankları PE satırlarına yönlendirir, veri kopyalanmaz (makale; örtüşen satırların yerleşimi bizim çıkarımımız). Durum: geçerli.
- **Ne:** Stride 1'de PE satırı i; i, i+1, i+2 giriş satırlarını ister, ön-getirme bunları bankalardan yönlendirir. Ağırlık tamponunda bank j = dizinin
  j. sütunu.
- **Kanıt:** `[PDF tam]` III-D: "multi-bank manner, and each bank corresponds to one PE row or column"; III-A: ön-getirme "arranges the input data in an
  appropriate manner according to the computation patterns". Örtüşen satırların yerleşimi metinde yok `[Çıkarım]`.
- **Durum:** Ego, 04.11.

### D80–D86 — Dizili sistemin tampon, ön-getirme ve komut kararları
> **Özet:** Shao 16×16 sistemin tampon kullanımını, ön-getirmesini ve komutlarını ayrıntılı vermiyor → yedi karar alındı (aşağıdaki tablo); hepsi bizim çıkarımımız. Shao'nun "iki aşama aynı birimde" cümlesiyle Fig. 6 / Fig. 8 arasındaki gerilim açık soru (D83). Durum: geçerli; D84'ün yapısı D97 ve D100 ile, D85'in döngü sırası D94 ile değişti.

| D | Karar |
|---|---|
| D80 | Fig. 8'in giriş ve çıkış tamponu, tek bir çok bankalı veri tamponunun okuma ve yazma yüzleri. Bölgeler: AKT[0..L], HATA[1..L], GRAD[1..L]. Ayrı tamponlar katmanlar arası kopya isterdi; Shao kopyadan söz etmiyor |
| D81 | Tampon kelimesi = bir grup (16 kanal) + grubun ℓ'si. Bank = satır mod 16. Bölgenin G'si ayrı register'da |
| D82 | Ağırlık bankı = çıkış kanalı mod 16, kelime = w[o][c] (9 bayt). Yükleme FP'de 1, BP'de 16 çevrim |
| D83 | LMS çıkışı ReLU'dan geçip doğrudan tampona yazılır; `sru_channel`'ın kendi tamponu kullanılmaz. GMS ön-getirmede (D78) |
| D84 | Ön-getirmede satır register'ları ve bank başına GMS → bugün line buffer (D97) ve tek GMS takımı (D100) |
| D85 | Komutlar: DİZİ geçişi (faz, katman, örnek, karolar, ilk, son), WU, ÖLÇEK, CLU, SA. Kopyalama yok. Bugünkü döngüler: FP o-karo → b → r-karo → c; BP c-karo → b → m/p-karo → o (D94); WG c-karo → o-karo → b → r |
| D86 | ReLU-geri maskesi, aktivasyonun GMS'ten geçmiş değerinden alınır; GMS küçük bir pozitif değeri 0'a indirebilir |

- **D83'teki açık soru:** `[PDF tam]` "Both two stages ... implemented by this unit" iki aşamayı tek birimde gösteriyor; Fig. 8'de ise SRU, PE çıkışında.
- **D86'nın kanıtı:** `[Ölçüldü]` Maskede kullanılan aktivasyonlardan ag1'de 464'ün 7'si, ag2'de 462'nin 4'ü GMS'te pozitiften 0'a iniyor; ham
  değerden alınan maske farklı sonuç verirdi.
- **Ayrıntı:** `rtl/system_array/DESIGN.md` §2–§7.
- **Durum:** Ego'nun onayı, 04.11.

### Adım 5b-3a — Dizili sistemin golden'ı (`dizi_sistem_golden.py`)
- **Ne:** D85'in komut listesi ve tampon modelli komut yorumlayıcı.
- **Kanıt:** `[Ölçüldü]` Tamponun son hâli tensör düzeyindeki modelle bit bit aynı (ag1, ag2): aktivasyonlar, hatalar, ağırlıklar, s_a, G.
- **Komut sayısı:** ag1 102 (Adım 4'te 1186), ag2 150.
- **Durum:** Claude, 04.11.

### D90 — İlk ön-getirme RTL'i ve tamponlar (`on_getirme.v`)
> **Özet:** 16×16 sistemin ön-getirmesinin ve tamponlarının ilk donanım gerçeklemesi: haritanın tamamı register'larda tutuluyordu ve harita 16×16'yla sınırlıydı (bizim tasarımımız). Yapı sonradan değişti (D95, D96, D97, D100). Durum: değişti.
- **Bugün de geçerli olan:**
  - Veri tamponu 16 bank, kelime 134 bit (16 × int8 + ℓ); ağırlık tamponu 16 bank, 72 bit.
  - Ağırlık okuma: FP'de 16 bank paralel 1 okuma; BP'de tek banktan 16 ardışık okuma.
  - Sıra: ağırlık okuma → satırları yükleme → akış.
- **Değişen:** Haritanın tamamını register'da tutan yapı ve 16×16 sınırı (→ D97), 32 bitlik adres hesabı (→ D95, D96), ayrı GMS takımları (→ D100).
- **Kanıt:** `[Ölçüldü]` `tb_on_getirme` akışı her çevrimde golden'la karşılaştırır; 8/8 mutasyon yakalandı.
- **Durum:** Claude, 04.11.

### D91 — Dizi motoru (`dizi_motoru.v`)
> **Özet:** Bir dizi komutunu baştan sona yürüten birim: ön-getirme → PE dizisi → gruplama → satır başına LMS → ReLU / ReLU-geri → tampona yazma (bizim tasarımımız); sonradan donanımlaştırma adımlarıyla güncellendi (D98, D99, D106, D107). Durum: geçerli.
- **Zamanlama:**
  - Akışın t. girişinin çıkışı t + 1. çevrimde alınır.
  - BP s2'nin son geçişinde satır başına 4 grup çıkar; LMS çevrimde bir grup aldığı için çıkışlar Psum FIFO'da bekletilip sırayla boşaltılır (D98).
    8'den fazla satır doluysa boşaltma iki yarıda yapılır.
  - WG'nin sonunda 9 çevrimde akümülatörler okunur.
- **ag3:** 16 PE satırının hepsini ve iki yarılı boşaltmayı sınamak için eklendi (16×16 giriş, 4 katman).
- **Kanıt:** `[Ölçüldü]` `tb_dizi_motoru` ag1–ag3 2841/2841, 9/9 mutasyon yakalandı. Bugünkü sayı 59.146 (ag9 dahil, D115).
- **Durum:** Claude, 04.11.

### D92 — FSM'in dizi hâli (`master_controller_dizi.v`) ve ag4
> **Özet:** Denetleyicinin 16×16 dizi için hâli: tek PE'li sistemin komutları yerine dizi geçiş komutları ve 16'şar kanallık parçalar (karo) üzerinden döngüler; 16'dan fazla kanallı bir test ağıyla doğrulandı (bizim tasarımımız). Durum: geçerli.
- **Ne:** Adım 4'ün FSM'i D85'in komutlarıyla. Akış: ÖLÇEK'ten sonra FP → SA, BP → aynı katmanın WG'si, WG → WU.
- **ag4:** 16'dan fazla kanal için eklendi (3 → 20 → 18 → 10); karo döngüleri ilk kez onunla sınandı.
- **Kanıt:** `[Ölçüldü]` `tb_fsm_dizi` 7998/7998 (799 komut). 7 mutasyonun 6'sı yakalandı; kalanı desteklenen ağlarda eşdeğer.
- **Durum:** Claude, 04.11.

### D93 — Dizili tam sistem (`sistem_dizi.v`)
> **Özet:** Fig. 8'in bütün bloklarını içeren tam sistem bir training adımını (FP, CLU, BP, WG, ağırlık güncelleme) kendi denetleyicisiyle baştan sona çalıştırır; sonuç referans modelle bit bit aynı (ölçüm). Durum: geçerli.
- **Yürütücü:**
  - ÖLÇEK: motorun G'si, işin yazdığı bölgenin G register'ına.
  - CLU: AKT[L] → GMS → CLU → HATA[L]. CLU'nun çıkışı SRU'dan geçmez (D30), G'si 0.
  - WU: 9 `wu_unit`, 16 sütunun ağırlığını okur, günceller, geri yazar.
  - Etiketler yapılandırma portundan, örnek başına 4 bit `[Çıkarım]`.
- **Kanıt:** `[Ölçüldü]` `tb_sistem_dizi`: başlangıçta yalnız giriş ve ağırlıklar verilir; adım bitince bütün tampon kelimeleri ve G'ler golden'la
  aynı, ag1–ag4 4829/4829. 6 mutasyonun 5'i yakalandı; kalanı eşdeğer. Bugünkü sayı 66.457 (ag9 dahil, D115).
- **Süre (04.11):** ag1 2448, ag2 3608 çevrim; Adım 4'ün tek PE'li sisteminde 25.434 ve 48.828.
- **Durum:** Claude, 04.11.

---

## Adım 5c — Donanımlaştırma (05–07.11.2026)

İlk RTL simülasyonda doğruydu ama FPGA'ya sığmıyordu: sistemin PE dizisi dışındaki kısmı tek başına 1.498.830 LUT (VC709'un %346'sı). Nedenleri:
değişkene bölmeler, 32 bitlik adres çarpımları ve ön-getirmedeki 256'ya 1 mux'lar. D94–D107 bunları giderdi; sonuç her adımda bit bit aynı kaldı.

**LUT ve zamanlama, adım adım `[Ölçüldü]`** (Vivado, sentez sonrası, 200 MHz hedefi; sentez iki parça: sistem ve PE dizisi):

| Tarih | Ölçüm noktası | Sistem LUT | PE dizisi LUT | BRAM (sistem + dizi) | WNS (sistem) |
|---|---|---|---|---|---|
| 04.11 | başlangıç | 1.498.830 | 251.531 | 504 + 0 | −55,3 ns |
| 05.11 | D95, D96 | 1.315.312 | — | 504 | −54,5 ns |
| 05.11 | D97, D98 | 1.235.919 | — | 48 | −53,9 ns |
| 05.11 | D99, D100 | **279.591** | 315.801 | 48 | −18,2 ns |
| 06.11 | D103–D106 | 274.397 | **148.214** | 824 | −12,2 ns |
| 07.11 | D107 | 288.126 | 148.214 | 824 | −11,8 ns |
| 17.12 | D109 | 297.479 | 148.214 | 824 | −11,8 ns |
| 17.12 | D110 | 243.920 | 148.214 | 824 | −11,8 ns |
| 17.12 | D111 | 243.920 | 98.465 | 824 + 456 | −11,8 ns |
| 17.12 | D112 | **186.606** | **147.315** | 824 + 456 | −11,8 ns |

06.11'e kadarki sistem ölçümleri hızlı sentez, 07.11'den sonrakiler zamanlamaya duyarlı sentezdir; 274.397 → 288.126 artışı bu ayardan. PE dizisinin
ilk iki değeri de farklı sentez ayarlarıyla alındı. BRAM artışı D103'ün büyüttüğü tampondan. Yerleşim ve route sonucu D113'te.

### D94 — FP/BP'de toplanan kanal döngüsü en içte
> **Özet:** Shao döngü sırasını vermiyor → FP ve BP'de toplanan kanal döngüsü en içe alındı; böylece PE'nin kısmi toplam kuyruğunda en çok bir geçişin sonuçları bekler ve kuyruğun boyu batch'ten bağımsız olur (bizim çıkarımımız). Durum: geçerli.
- **Ne:** FP `o-karo → b → r-karo → c`, BP `c-karo → b → m/p-karo → o`. Önceki sırada (D85) toplanan kanal batch döngüsünün dışındaydı. WG ve WU değişmedi.
- **Neden:** Eski sırada her PE bütün batch'in kısmi toplamlarını tutardı: B × ⌈Ho/16⌉ × T ≈ 256 × 2 × 34 ≈ 17.400 kayıt. Yeni sırada en çok
  bir geçiş bekler: T ≤ W + 4 = 36, 64'lük FIFO'ya sığar. Çevrim sayısı aynı.
- **Kanıt:** `[PDF tam]` III-A: "The Psum FIFO queue saves the partial sum of convolution until the final outputs are obtained". `[Ölçüldü]` Golden'da PE başına
  en çok 1 geçiş bekliyor; bütün testler PASS.
- **Durum:** Claude, 05.11.

### D95 — Komut sabitleri register'da, bölme yerine kaydırma
> **Özet:** Katman boyutlarından türeyen değerler her çevrimde değil komut başında bir kez hesaplanıp register'da tutulur; stride 1 ya da 2 olduğu için bölme bir kaydırmaya indi. Davranış aynı; donanım etkisi D96 ile birlikte ölçüldü (bizim tercihimiz). Durum: geçerli.
- **Ne:** Katman boyutları, etkin satır/sütun sayıları ve akış boyu T, komut başında bir kez hesaplanır. s ∈ {1, 2} olduğu için bölme bir bit kaydırmadır.
- **Varsayım:** Stride yalnız 1 ya da 2 (Shao Fig. 3–5, D87). Başka bir değer 1 gibi davranır.
- **Kanıt:** `[Ölçüldü]` Bütün testler PASS, çevrim sayısı aynı; 2/2 mutasyon yakalandı.
- **Durum:** Claude, 05.11.

### D96 — Adresler sayaçla, çarpımlar yalnız komut başında
> **Özet:** Tampon adresleri her çevrimde çarpmayla değil sayaçla üretilir; çarpımlar yalnız komut başında. Davranış aynı, donanım küçüldü (bizim tercihimiz, ölçüm). Durum: geçerli.
- **Ne:** Adres = taban + ((b·n_karo + karo)·⌈H/16⌉ + satır/16)·W + x (D81). Taban komut başında bir kez hesaplanır, gerisi +1 sayaçtır.
- **Neden:** Eski yazım motorda 48, ön-getirmede 16'dan fazla 32 bitlik çarpım kopyası üretiyordu.
- **Kanıt:** `[Ölçüldü]` Bütün testler PASS, çevrim sayısı aynı. BP s2'nin ikinci satır bloğu bu adımda sınanamıyordu; D97'nin 32×32'lik test ağı onu kapsıyor.
- **Durum:** Claude, 05.11.

### D97 — Ön-getirmede satır başına line buffer, genişlik sınırı 32
> **Özet:** Shao ön-getirmenin veriyi hesap desenine göre dizdiğini söylüyor ama yapısını vermiyor → haritanın tamamını register'da tutmak yerine 33 satırlık bir line buffer kullanıldı; harita genişliği 32'ye (CIFAR-10) çıktı, yükseklik sınırı kalktı (bizim tercihimiz, ölçüm). Durum: geçerli.
- **Ne:** 33 satırlık pencere; her satır W × 8 bitlik bir bellek (1 yazma, 2 okuma portu). Her PE sabit bir pencere satırına bağlı. WG'de 3 aktivasyon ve 1 hata satırı
  için W × 128 bitlik ayrı bellekler var. Ayrıntı: `rtl/system_array/DESIGN.md`.
- **Neden:** Eski yapı haritanın tamamını register'da tutuyordu ve 16×16'dan büyük haritayla çalışamıyordu.
- **Kaynak:** `[PDF tam]` III-A yalnız ön-getirmenin görevini anlatıyor; "line buffer" makalede geçmiyor, yapı bizim seçimimiz `[Çıkarım]`.
- **Kanıt:** `[Ölçüldü]` 32×32 girişli yeni ağ ag5 dahil bütün testler PASS; 6/6 mutasyon yakalandı.
- **Test edilmeyen yol:** FP s2'de yüksekliği 34 ve üstü olan harita. VGG16-like'ta en büyük yükseklik 32, kullanılmıyor.
- **Durum:** Claude, 05.11.

### D98 — BP s2 son geçişinin çıkışları PE'nin Psum FIFO'sunda
> **Özet:** Shao BP stride 2'de Psum FIFO'nun dört kısmi toplamı birlikte aldığını söylüyor (III-A) → son geçişin çıkışları da ayrı bir bellek yerine PE'nin kendi FIFO'sunda bekletilir; 448 BRAM'lık ayrı bellek kalktı (makale, ölçüm). Durum: geçerli.
- **Ne:** BP s2'de PE çevrimde 4 çıkış üretir, LMS satır başına çevrimde bir grup alır. Son geçişin çıkışları FIFO'da bekler, motor onları sırayla boşaltır.
- **Kanıt:** `[PDF tam]` III-A: "The Psum FIFO queue receives four partial sums in parallel when the PE works in this case." Boşaltma sırası Shao'da yok
  `[Çıkarım]`. `[Ölçüldü]` Bütün testler PASS, çevrim sayısı aynı; 3/3 mutasyon yakalandı.
- **Durum:** Claude, 05.11.

### D99 — Tampona yazma seçimi bank tarafından
> **Özet:** Tampona yazma seçimi satır tarafından değil bank tarafından yapılır; mimari aynı, yalnız seçicilerin yazımı değişti ve donanımın en büyük kalemi küçüldü (bizim tercihimiz, ölçüm). Durum: geçerli.
- **Ne:** Eskiden her satır yazacağı bankı değişken indisle seçiyordu. Şimdi her bank kendi kaynağını 16'ya 1 seçiyor. ReLU-geri maskesi de aynı bankın GMS çıkışından geliyor.
- **Neden:** Checkpoint sayımında motorun LUT hücrelerinin ~1.024.000'i bu yazma seçicisindeydi `[Ölçüldü]`.
- **Sonuç:** `[Ölçüldü]` D99 ve D100 birlikte sistem LUT'unu 1.235.919'dan 279.591'e indirdi. Bütün testler PASS, çevrim sayısı aynı.
- **Durum:** Claude, 05.11.

### D100 — Tek GMS takımı, tampon okuma portunda (Fig. 6)
> **Özet:** Fig. 6'da tampon ile PE arasında tek bir GMS bloğu var → üç ayrı GMS takımı yerine tampon okuma portunda tek bir takım kullanılır; maske, CLU ve ağırlık güncelleme okumaları da aynı takımdan geçer (şekil, paylaşımı bizim çıkarımımız). Durum: geçerli.
- **Ne:** Tamponun tek okuma portu var; onu kullanan üç birim (ön-getirme, maske, CLU/WU) hiç aynı anda okumaz. Bu yüzden tek GMS takımı yetiyor. G, portu bir önceki çevrimde
  kullanan birimden seçilir.
- **Kanıt:** `[PDF şekil]` Fig. 6: Buffer → tek "SRU (GMS)" → PE. `[PDF tam]` III-B: "Before the int8 values are passed to PEs for the next stage computation, they need to be
  scaled by the second stage (Global Maximum Scaling, GMS)". Maske ve CLU/WU okumalarının ortak kullanımı `[Çıkarım]`. `[Ölçüldü]` Bütün testler PASS.
- **Durum:** Claude, 05.11.

### D103 — VGG ölçeği parametreler
> **Özet:** D101'deki VGG16 benzeri ağın (14 katman, 512 kanal, NITI'nin batch 256'sı) donanımın yapılandırma alanlarına sığması için alanlar genişletildi (katman alanı 4 bit, en çok 15 katman); tampon boyu Shao'nun BRAM sayısına yakın seçildi. Bu ölçekte veri çip üstüne sığmaz, harici bellek yok (bizim çıkarımımız, ölçüm). Durum: geçerli.
- **Ne:**
  - Kanal, batch ve komutun kanal alanı 8 → 16 bit. En çok 15 katman, batch 256.
  - Tampon adresi 9 → 13 bit: bank başına 8192 kelime, toplam 824 BRAM. Shao tampon boyunu vermiyor; değer Table I'in 896 BRAM'ine yakın seçildi `[Çıkarım]`.
  - Düzeltilen hata: karo sayısı 8 bitte hesaplanıyordu, 241 ve üstü kanalda taşıyordu.
- **Çip üstüne sığmayan:** VGG16-like'ın yalnız ağırlıkları 14.756.544 × 8 bit ≈ 118 Mbit; VC709'un BRAM'i ≈ 54 Mbit. Harici bellek yok, Shao da anlatmıyor.
- **Kanıt:** `[Ölçüldü]` ag6 (32×32 → 1×1, 8 katman, en çok 48 kanal, batch 4) dahil ag1–ag6 PASS: `tb_fsm_dizi` 80.832, `tb_on_getirme` 25.054.785,
  `tb_dizi_motoru` 57.957, `tb_sistem_dizi` 65.142.
- **D103 eki (18.12): daha büyük ağlar, ag7 ve ag8.** `[Ölçüldü]` `tb_dizi_motoru` ag1–ag8: 129.927/129.927.

  | Ağ | En çok kanal | Batch | Sınanan |
  |---|---|---|---|
  | ag1–ag6 | 48 | 1–4 | tam sistem |
  | ag7 (7 katman, 32×32) | 64 | 1 | yalnız dizi motoru |
  | ag8 (5 katman, 8×8) | 256 | 1 | yalnız dizi motoru; ağırlık tamponunun %66'sı dolu |

  - **Kapsam (batch × kanal):** batch > 1 yalnız 48 kanala kadar doğrulandı. 512 kanal ve batch 256 RTL'de hiç koşulmadı: 512→512 katmanının ağırlığı bank başına 16.384
    kelime ister, tampon 8.192.
  - **Regresyon bayrağı:** ag7 ve ag8 yalnız `+OLCEK` ile koşar (`run_sim.tcl`'de `set olcek 1`); varsayılan ag1–ag6. Süre 15 dakikaya karşı 6 dakika.
- **Durum:** Claude, 05.11; ek Ego'nun onayıyla, 18.12.

### D104 — PE'de gereksiz sıfırlama kapıları kaldırıldı
> **Özet:** PE'de seçilmeyen çıkışları 0'a çeken gereksiz kapılar kaldırıldı; Shao Fig. 2'de böyle kapılar yok ve bu çıkışları kimse okumuyor. Davranış aynı, PE küçüldü (şekil, ölçüm). Durum: geçerli.
- **Kanıt:** `[PDF şekil]` Fig. 2'de bu kapılar yok. `[Ölçüldü]` Tek PE 1006 → 622 LUT; Egemen'in PE testleri 176/176, sistem testleri PASS, mutasyonlar yakalandı.
- **Durum:** Claude, 05.11.

### D105 — MAC'in 3'e 1 seçicisi DSP48E1'in içinde (`mac_dsp.v`)
> **Özet:** MAC'in üç girişten birini seçen mux'u DSP bloğunun kendi iç seçicisine taşındı; Shao'nun düşük LUT sayısı da böyle bir kullanımı düşündürüyor. Davranış aynı, PE başına LUT yarıdan aza indi (bizim çıkarımımız, ölçüm). Durum: geçerli.
- **Ne:** P = Z + A·B tek bir DSP48E1'de. Z seçicisi Fig. 2'nin portlarını seçer: port 3 → C, port 4 → PCIN, port 5 → P. Çıkış, 48 bitlik toplamın alt 32 biti; 32 bitte
  sarmalı toplamla aynıdır.
- **Neden:** `[Ölçüldü]` Tek PE 622 → 273 LUT, DSP 9 (aynı). Shao'nun 171 bin LUT'u da DSP'nin iç seçicisini kullandığını düşündürüyor `[Çıkarım]`.
- **Simülasyon:** Xilinx'in `glbl` modülü ilk 100 ns'de DSP register'ını sıfırda tutar. Bu yüzden simülasyonda `SIM_DAVRANISSAL` ile davranışsal model, sentezde
  gerçek DSP kullanılır.
- **Kanıt:** `[Ölçüldü]` PE testleri 176/176, hem gerçek DSP'yle hem davranışsal modelle; 3/3 mutasyon yakalandı.
- **Durum:** Claude, 05–06.11.

### D106 — LMS'in önüne bir boru hattı aşaması
> **Özet:** 200 MHz'i zorlayan uzun yolu kısaltmak için komut başında sınırlar register'a alındı ve LMS'in önüne bir boru hattı aşaması eklendi; komut başına 1 çevrim uzar, sonuç aynı (bizim tercihimiz, ölçüm). Durum: geçerli.
- **Neden:** `[Ölçüldü]` D100'den sonraki sentezde en uzun yol 72 mantık seviyesiydi (WNS −18,2 ns): BP s2 sınır kontrolü → LMS → ortak G.
- **Kanıt:** `[Ölçüldü]` Bütün testler PASS. Toplam 411.757 → 419.000 çevrim: 7243 dizi komutunun her birinde +1. 3/3 mutasyon yakalandı.
- **Durum:** Claude, 06.11.

### D107 — LMS'in B çıkışı ortak G'ye bir register üzerinden
> **Özet:** LMS'in bit genişliği çıkışı ortak üssü hesaplayan birime bir register üzerinden gider; ortak üs iş sonunda okunduğu için sonuç değişmez, en uzun yol kısalır. Bu adımdan sonra en kötü yol CLU → bölücü (bizim tercihimiz, ölçüm). Durum: geçerli.
- **Kanıt:** `[Ölçüldü]` Bütün testler PASS, 419.000 çevrim (aynı).
- **07.11 sentezi `[Ölçüldü]`:** toplam 436.340 LUT (%100,7), FF 68.368, BRAM 824, DSP 2.354, WNS −11,849 ns (~59 MHz). En uzun yol artık CLU → bölücü, 68 seviye.
  Güç tahmini (vektörsüz, 200 MHz): 24,3 W → 2,24 GOPS/W. Teslim edilen değerler D113'te.
- **CLU yolu:** değiştirilmedi, sınırlama olarak yazıldı. Shao CLU için "multi-stage pipelines" diyor `[PDF tam]`.
- **Durum:** Claude, 06.11.

---

## Adım 6 — CIFAR-10 training, Final Model ve yerleşim (04.11–18.12.2026)

Shao IV (s. 258): VGG16 benzeri ağ CIFAR-10'da eğitiliyor, test hata eğrisi NITI'yle karşılaştırılıyor (Fig. 9). Eğitimin FPGA'da mı yazılımda mı yapıldığı metinde
yazmıyor. Ağın ayrıntısı ve eğitim ayarları da yok; bu bölümde NITI hakem.

### D87 — VGG16 benzeri ağın tanımı
> **Özet:** Shao VGG16 benzeri ağını "max-pool ve ardından gelen stride 1 konvolüsyon yerine stride 2 konvolüsyon" kuralıyla tanımlıyor ama katman listesini vermiyor → kural VGG16'ya uygulanarak katmanlar tanımlandı; sondaki max-pool + FC önce bırakıldı, sonradan stride 2 konvolüsyona çevrildi (D101) (makale IV, NITI kodu, bizim çıkarımımız). Durum: değişti.
- **Katmanlar:** conv64, conv64, conv128/s2, conv128, conv256/s2, conv256, conv256, conv512/s2, conv512, conv512, conv512/s2, conv512, conv512. Hepsi 3×3,
  dolgu 1, ReLU'lu. Son: D101.
- **Kanıt:** `[PDF tam]` Shao IV: "replace the max-pooling layer and its subsequent convolutional layer (stride=1) with a convolutional layer
  (stride=2)". NITI'nin dropout'u alınmadı; Shao'nun donanımında karşılığı yok `[Çıkarım]`.
- **Fig. 9'un "VGG16" eğrisi:** Shao tanımını vermiyor. Büyük ihtimalle NITI'nin kendi sonucu `[Çıkarım]`: NITI tezinde CIFAR-10 int8 VGG16 %87,94,
  fp32 %91,41 (Table 3.5) `[PDF tam]`.

### D88 — Eğitim ayarları NITI'den
> **Özet:** Shao training ayarlarını vermiyor → NITI'nin ayarları alındı (başlatma, batch 256, 200 epoch, veri çoğaltma). Tek fark m_u takvimi: NITI 5 → 4 → 3, Final Model 2 → 1 (D102, D109) (NITI kodu, ölçüm). Durum: geçerli.
- **Ne:**
  - Batch 256, 200 epoch. m_u 100. ve 150. epoch'ta birer azalır (en az 1).
  - Başlatma: xavier-uniform → round(W / max|W| · 127), s_w = ⌈log2 max|W|⌉ − 7.
  - Veri: 4 piksel dolgulu rastgele kırpma + yatay çevirme + normalizasyon.
  - Öğrenme oranı yok (w − g, D41).
  - Float referans: SGD, momentum 0,9, lr 0,01 → 0,001 → 0,0001.
- **Kanıt:** `[NITI GitHub]` `ti_vgg.py`, `options.py`, `data.py`, `ti_torch.py`; `[PDF tam]` NITI §4.3 (s. 3255).

### D89 — Hızlı model (`training/hizli_model.py`)
> **Özet:** CIFAR-10 training'i için donanımın bit bit aynısını hesaplayan hızlı bir GPU modeli yazıldı; donanımın referans modeliyle bit bit aynı olduğu doğrulandı (ölçüm). Durum: geçerli.
- **Ne:** Dizi golden'ının GPU'daki kopyası; int8 × int8 → int32, taşmada PE gibi sarar.
- **Kanıt:** `[Ölçüldü]` `kontrol_hizli.py`: bir training adımı golden'la bit bit aynı. `kontrol_vgg_olcek.py`: VGG16-like'ın 14 katmanı ve
  64–512 kanalıyla da aynı (batch 2). İkisi D109 aritmetiğiyle de PASS.
- **Sınır:** Max-pool ve FC golden'da yok, yalnız bu dosyada (VGG16 referansı için). int32 taşması: D21.

### D101 — VGG16-like tamamen konvolüsyonel: son max-pool + FC yerine tek s2 conv
> **Özet:** Shao ağının VGG'den tek farkını "max-pool ve ardından gelen konvolüsyon yerine stride 2 konvolüsyon" diye veriyor, FC'den söz etmiyor; VGG max-pool ve üç FC ile bittiği için Shao'nun ağında FC büyük ihtimalle var `[Çıkarım]` → bizde son max-pool ve FC'lerin yerinde tek bir stride 2 konvolüsyon var; bu katman 2×2 girişte tek bir FC'ye denk (bizim tercihimiz, ölçüm). Durum: geçerli.
- **Ne:** Son katman 3×3, s2, p1 conv 512 → 10 (2×2 → 1×1, ReLU yok). Ağ 14 katman; hepsi RTL'in desteklediği modlarda. Neden: RTL'de max-pool ve FC yok (D39).
- **FC'ye denklik `[Ölçüldü]` (23.12):** Filtre tek konumda durur ve 2×2'nin tamamını görür: 2048 girişli, 10 çıkışlı, bias'sız FC. Rastgele tam sayılarla çıkış, geri giden hata ve gradyan birebir aynı. Filtrenin 9 ağırlığından 5'i hep dolguya denk gelir, etkisizdir.
- **Kaynak `[PDF tam]`:** VGG (arXiv 1409.1556) §2.1: ağ üç FC ile biter (4096, 4096, 1000); §3.2: test sırasında FC'ler konvolüsyona çevrilir. NITI Table 5: "maxpool + dropout + FC". Shao s. 258 FC'yi kaldırdığını yazmıyor; FC sayısı ve boyu belirsiz. **Sapma:** son max-pool ve (Shao'da varsa) 4096'lık FC'ler bizde yok.
- **Kanıt:** `[Ölçüldü]` Bu sonla biten 4 katmanlı ağ golden'la bit bit aynı. Üç FC'li son (4096-4096-10) eski aritmetikle, tek koşuda 10. epoch'ta %12,53'te kaldı, bu ağ %26,17: öğrenme sorunu ağın sonundan gelmiyordu. Final Model aritmetiğiyle (D109) denenmedi.
- **Durum:** Ego, 05.11. Açıklama 23.12'de düzeltildi: önceki metin bu sonu Shao'nun kuralının devamı sayıyordu.

### D102 — m_u takvimi: 3 → 2 → 1 önerildi, Final Model 2 → 1 kullanıyor
> **Özet:** 14 katmanlı ağ NITI'nin m_u takvimiyle (5 → 4 → 3) öğrenmedi → önce 3 → 2 → 1 önerildi; teşhis deneylerinden sonra Final Model 2 → 1 ile eğitildi ve %84,99'a ulaştı (D109). Teşhis deneylerinin özeti aşağıda, ayrıntısı ayrı belgede (ölçüm). Durum: değişti.
- **İlk ölçüm (05.11) `[Ölçüldü]`:** 64 görüntülük sabit bir batch'i 60 adımda ezberleme doğruluğu: m_u 5 → %14, 3 → %69, 2 → %66, 1 → %28. Bunlar test
  doğruluğu değil. Aynı aritmetik 6 katmanlı vggsmall7'yi %92 ezberledi; sorun derinlikte çıktı.
- **Kaynak:** `[PDF tam]` NITI §3.3: "values of mu in the range of 1 to 5 bits performed well in general". Shao m_u'dan söz etmiyor.
- **Teşhis deneyleri (06–28.11) `[Ölçüldü]`:** Doğruluklar CIFAR-10 testi.

  | Tarih | Soru | Ölçüm | Sonuç |
  |---|---|---|---|
  | 06.11 | Yazılım çerçevesi sağlam mı? | vggsmall7, NITI ayarları, 30 epoch: %76,45 | Sağlam |
  | 07.11 | Ağ float'ta öğreniyor mu? | 30 epoch: float %64,10, int8 %22,92 | Tıkanma int8 training'de |
  | 10.11 | Hangi katmanlar öğrenmiyor? | 9–13. katmanların ağırlığı başlangıçla kosinüs 0,996–0,999 | Derin katmanlar neredeyse hiç değişmiyor |
  | 23.11 | Ortak G'nin payı? (karma mod, 10 epoch) | Ortak G ile %28,24, ortak G'siz %46,50, float %48,50 | İleri geçişteki kaybın çoğu ortak G'den |
  | 24.11 | Görüntü başına G + a/e RTN | Tam int8, 10 / 30 epoch: %40,03 / %42,84 | İyileşiyor, sonra düzleşiyor |
  | 24.11 | WG'de int32 taşması var mı? | En büyük G 1,87·10⁶, sınır 2,15·10⁹ | Yok (D21) |
  | 25.11 | m_u gradyanın yönünü bozuyor mu? | Float gradyanla kosinüs: m_u 2'de 0,52–0,55; m_u 5'te 0,96–0,97 | m_u 2 yönün yarısını kaybediyor |
  | 25.11 | m_u 5 + kesir 4 | 20. epoch: %52,0 | %41 tavanı aşıldı |
  | 25.11 | Float referansı | 200 epoch: %83,9 | Xavier başlatmayla; He ile %88,07 (03.12), yani bu değer ağın tavanı değil |
  | 26.11 | WG hizalama hatası | Hatası tümden 0 olan görüntü üssü taşırıyordu | Düzeltildi; yalnız görüntü başına G yolundaydı, golden/RTL etkilenmedi |
  | 27.11 | Sıfırdan 200 epoch, teşhis ayarlarıyla (m_u 5 → 4 → 3) | %73,9 | Float'la ~10 puan fark |
  | 28.11 | Maske GMS'ten önce alınsa (iki seed) | Fark +1,6 / −0,1 puan | Kazanç gösterilemedi; seed farkı 2,3 puan |

  26.11'den önceki görüntü başına G satırları o hatayla ölçüldü; mutlak değerleri düşük çıkmış olabilir.
- **Sonrası:** Köprü deneyi (04–09.12) üç ayarla float'a ulaştı ve D109'a dönüştü.
- **Ayrıntı:** bütün D102 ekleri kelimesi kelimesine [`docs/denetim/2026-11-28-d102-ekleri.md`](docs/denetim/2026-11-28-d102-ekleri.md)'de.
- **Durum:** Claude, 05.11; koşular Ego'nun onayıyla.

### D108 — GOPS hesabı: komut başına saat çevrimi
> **Özet:** Shao 771 GOPS'u nasıl hesapladığını yazmıyor → tepe başarım 2304 MAC × 2 işlem × frekans; etkin başarım, bir training adımının işlem sayısı bölü süresi. Süre, her komutun kaç çevrim sürdüğü hesaplanarak bulundu; hesap RTL'in komut kaydıyla birebir aynı. Sonuç: 200 MHz'de 54,4, teslim edilen 50 MHz'de 13,6 GOPS; tepenin %5,9'u (bizim çıkarımımız, ölçüm). Durum: geçerli.
- **Hesap (`golden/system_array/gops_modeli.py`):** toplam çevrim = komut sayısı × komut başına çevrim.

  | Komut | Çevrim |
  |---|---|
  | FP | 12 + w·⌈h/16⌉ + T |
  | BP | 27 + wo·⌈ho/16⌉ + T; s2'nin son geçişinde + 4(T − 1), etkin satır > 8 ise bu ek ×2 |
  | WG | 11 + w + wo + T; ilk geçişte +1, son geçişte +9 |
  | CLU / WU / diğerleri | 85 / 15 / 4 |

- **Güncel saat (D115, D116):** 50 MHz: tepe 230,4, etkin 13,6 GOPS, bir adım 35,3 s. Aşağıdaki 40 MHz sütunu D113'ün koşusudur.
- **Doğrulama `[Ölçüldü]`:** RTL'in izindeki 8082 komutun hepsinde fark 0. Ağ toplamları da aynı: ag1–ag6 2518, 3722, 5736, 9746, 13.621, 383.657.
- **Sonuç (VGG16-like, batch 256, bir training adımı):** 58,95 M komut, 1.766 M çevrim, 480,2 GOP.

  | | 200 MHz | 40 MHz (D113) |
  |---|---|---|
  | Tepe | 921,6 GOPS | 184,3 GOPS |
  | Bir adımın süresi | 8,83 s | 44,15 s |
  | **Etkin** | **54,4 GOPS** | **10,9 GOPS** |
  | Üst sınır: yükleme hesapla örtüşseydi (1,25×) | 68,0 | 13,6 |
  | Üst sınır: yükleme hiç olmasaydı (5,0×) | 272,1 | 54,4 |

  54,4 iki yerde geçer; yanına her zaman frekans yazılır. Üst sınırlar iyimserdir: örtüşme komut başına değil toplam üzerinden hesaplandı.
- **Shao ile fark:** 50 MHz'de 771 / 13,6 ≈ 57 kat = 4 (frekans) × 14,2 (verim); 14,2 = 2,59 (boş satırlar) × 4,49 (yükleme, komut ekleri) × 1,22 (kalan). Döküm: `RESULTS.md` §2.1. 771, bizim tepe tanımımızın %83,7'si; bu oranı Shao yazmıyor `[Çıkarım]`.
- **Verim neden düşük:**
  1. Komutlar sırayla çalışır (D50): çevrimlerin %80'inde veri yüklenir ya da komut başlatılır, %20'sinde hesap yapılır.
  2. Derin katmanlarda harita 16 satırı doldurmaz (D72): hesap yapılan çevrimlerde MAC'lerin %29,5'i kullanılır.
- **Harita boyuna göre `[Ölçüldü (hesap)]`:**

  | Giriş haritası (katmanlar) | Çevrim payı | MAC payı | MAC kullanımı |
  |---|---|---|---|
  | 32×32 (1–3) | %5,0 | %18,5 | %21,9 |
  | 16×16 (4–5) | %5,6 | %18,1 | %19,0 |
  | 8×8 (6–8) | %19,5 | %30,2 | %9,2 |
  | 4×4 (9–11) | %44,2 | %27,2 | %3,6 |
  | 2×2 (12–14) | %25,6 | %6,1 | %1,4 |

  4×4 ve 2×2 katmanlar çevrimin %70'ini alıp işlemin %33'ünü yapıyor.
- **Çevrimler nereye gidiyor (toplamın yüzdesi) `[Ölçüldü (hesap)]`:**

  | Faz | Harita yükleme | Ağırlık okuma | Komut başı/sonu | Hesap (akış) | Toplam |
  |---|---|---|---|---|---|
  | FP | 7,4 | 1,5 | 16,4 | 8,6 | 33,9 |
  | BP | 5,9 | **23,9** | 16,5 | 8,7 | 55,1 |
  | WG | 4,5 | 0 | 3,8 | 2,7 | 10,9 |
  | **Toplam** | **17,8** | **25,4** | **36,7** | **20,0** | 99,9 |

  Kalan %0,1 sabit komutlar (SA, CLU, WU, BİTTİ). Satır toplamları yuvarlama yüzünden 0,1 oynayabilir. En büyük tek kalem BP'nin ağırlık okuması:
  bankalar çıkış kanalına göre dizili, BP giriş kanalı istediği için 16 okuma art arda yapılır (D82, D90).
- **Gelecek iş için `[Çıkarım]`:** Daha az ve daha büyük komut, BP için transpoze okunabilen ağırlık belleği, yüklemeyle hesabın örtüşmesi. Bunlar diziyi
  büyütmekten önce gelir; büyük dizi derin katmanlarda daha da boş kalır.
- **Sınırlama:** Bütün verinin çip üstünde olduğu varsayılır; VGG16-like batch 256 sığmaz (D103), harici bellek hesaba katılmadı. GOPS/W: D113.
- **Durum:** Claude, 06.11; tablolar 18–19.12. 06.11–19.12 arasında burada "yükleme tam örtüşseydi 272 GOPS" yazıyordu; 272, yüklemenin hiç olmadığı durumun
  sayısıdır.

### D109 — Final Model aritmetiği golden ve RTL'de
> **Özet:** Shao a ve e için de Alg. 1'i ve satır 6'da f[bp/2, 0] alt yarısını yazıyor, m_u'dan hiç söz etmiyor → gradyanın LMS hedefi 7 bit (m_u'ya GMS'te inilir), a ve e'nin LMS aşaması en yakına yuvarlama, Alg. 1'in alt yarısı f[bp/2 − 1, 0] seçildi; çünkü donanımın önceki aritmetiği VGG16-like'ı 200 epoch'ta %21,6'da bırakırken bu üç ayarla aynı ağ 2 seed'de %84,99'a ulaşıyor (makaleden sapma, ölçüm). Durum: geçerli (16×16 sistemde).
- **Ne değişti (yalnız SRU):**
  1. **Gradyanın LMS hedefi 7 bit:** LMS kaydırması ℓ = max(0, B − 7). Ortak üs aynı: G = max(0, B_max − m_u). m_u'ya GMS'te inilir: Δ = G − ℓ.
  2. **a ve e'nin LMS'i en yakına yuvarlar (RTN)** ve ±127'ye kırpar. GMS'leri Alg. 1 kalır.
  3. **Alg. 1 satır 6'nın alt yarısı f[bp/2 − 1, 0]**, Alg. 1'in kullanıldığı her yerde.
- **Shao'dan sapma:** (2) ve (3) Shao'nun metnine aykırı. (1), Shao'nun hiç vermediği bir parametre; NITI de böyle yapmıyor (tek aşamada m_u bite iniyor). Gerekçe ölçülen
  öğrenme farkı.
- **Kanıt `[Ölçüldü]`:** CIFAR-10, VGG16-like, batch 256, 200 epoch, m_u 2 → 1. T = son 10 epoch'un (191–200) ortalama test doğruluğu.

  | Yapılandırma | T | Seed |
  |---|---|---|
  | Önceki donanım aritmetiği | %20,70 (son epoch %21,63) | 1 |
  | **Final Model (bu madde)** | **%84,99 ± 0,17** (85,16 / 84,81) | 2 |
  | NITI modu (tek aşama, tensör başına üs) | %84,31 ± 0,14 | 2 |
  | Float32, aynı ağ, Xavier başlatma (int8'le aynı) | %83,96 | 1 |
  | Float32, aynı ağ, He başlatma | %88,07 | 1 |

- **Her ayarın payı `[Ölçüldü]`** (30 epoch, tek seed, geçici; Final Model'den bir ayar geri alınarak):

  | Geri alınan | Sonuç |
  |---|---|
  | (3) alt yarı | Öğrenmiyor, 12–13. epoch'ta durdu |
  | (2) a/e yuvarlaması ve kırpması | 5. epoch'ta çöktü. İkisi birlikte geri alındığı için payları ayrılamıyor |
  | (1) g hedefi | %60,07; hedef 7 ile %70,31 ± 1,52 |

  Neden işe yaradığı ölçülmedi. Aday `[Çıkarım]`: Shao'nun alt yarısı sonucu sıfıra doğru 0,28–0,38 LSB kaydırıyor (D24).
- **Gradyanda sarma (22.12) `[Ölçüldü]`:** LMS hedefi 7 olunca gradyan grubunun en büyük değeri 128'e yuvarlanıp −128'e dönebilir (ör. 510 → −128); LMS'te gradyan
  kırpılmıyor. Final Model ağırlıklarında (batch 256, 3 batch) sıfırdan farklı güncellemelerin %0,07–0,17'si ters yöne gidiyor, neredeyse hepsi 1 birim. Yazılım modeli de aynısını yaptığı için %84,99 bu etkiyi içeriyor; sarmasız eğitim denenmedi, payı bilinmiyor.
- **Kaynaklar:**
  - Satır 6: Shao Alg. 1 `f[bp/2, 0]`; NITI makalesi Alg. 3 ve NITI tezi Alg. 8 (s. 36) `f[bp/2 − 1, 0]` `[PDF tam]`. Shao algoritmayı NITI'yi anlattığı bölümde (II-B) veriyor;
    fark bir aktarım hatası olabilir `[Çıkarım]`.
  - a/e için RTN: `[NITI GitHub]` `ti_torch.py:460–463` (commit `d097335`): a ve e `RoundShift`, g `PstoShift`. (2), NITI'nin koduyla uyumlu. Negatif tam yarılarda
    (ör. −2,5) aynı davranıp davranmadığı belirlenemedi.
  - NITI tezi Tablo 3.3 a/e için kanıt sayılmaz: yuvarlama a, e ve g'de birlikte değiştirilmiş.
- **RTL:** `stochastic_round` (`ALT_NITI`, `rtn`), `lms_group16` (`D109`), `gms_group16` (`ALT_NITI`). Varsayılan 0 = eski davranış; yalnız 16×16 sistem 1 verir. D24, D33, D40, D61
  blok testlerinde ve Adım 4'te aynen geçerli.
- **Yazılım:** RTL'in aritmetiği `egit.py --g_lms 7 --ae round --alt niti`. `kontrol_hizli` ve `kontrol_vgg_olcek` bit bit aynı `[Ölçüldü]`.
- **Maliyet `[Ölçüldü]`:** +9.353 LUT (16 LMS +7.264, 16 GMS +1.792, motor +295; toplamları yuvarlamayla 9.351). FF, BRAM, DSP, WNS aynı. Toplam 445.693 LUT (%102,9); D110–D112 ile sığdı.
- **Test batch'i `[Ölçüldü]`:** Doğruluk batch 500 ile ölçüldü, donanımın sınırı 256. Batch 200 ve 250 ile fark en çok 0,07 puan.
- **Ayrıntı:** `docs/plans/2026-12-04-kopru-fark-tablosu.md`, `docs/plans/2026-12-16-d109-taslagi.md`.
- **Durum:** Ego'nun kararı, 16.12; hazırlayan Claude. Shao ve NITI makale okumaları Ego'nun, kod okumaları Claude'un.

### D110 — GMS yuvarlayıcısı 8 bit girişli (`sr8_round`)
> **Özet:** Shao GMS'in donanımını ayrıntılandırmıyor → GMS'in girişi LMS'in 8 bitlik çıkışı olduğu için yuvarlayıcı 32 bit yerine 8 bitlik girişle kuruldu; davranış bütün girdi uzayında bit bit aynı, LUT dörtte bire indi (mühendislik tercihi, ölçüm). Durum: geçerli.
- **D115 notu:** `sr8_round` artık ayrı dosya değil, `sr_cekirdek`'in 8 bitlik hâli.
- **Ne:** GMS'in 16 şeridi 32 bitlik `stochastic_round` yerine `sr8_round` kullanır. LMS'in yuvarlayıcısı değişmedi.
- **Kanıt:** `[Ölçüldü]` Bütün girdiler denendi (v −128…127, bp 0…31, iki alt yarı): 16.384/16.384 aynı. Etkilenen 21 testin hepsi PASS.
- **Kazanç `[Ölçüldü]`:** GMS grubu 4.454 → 1.126 LUT, sistem −53.559 LUT. FF, BRAM, DSP, WNS aynı.
- **Durum:** Claude'un önerisi, Ego'nun onayı, 17.12.

### D111 — Psum FIFO'ları BRAM'da (`psum_bellek.v`)
> **Özet:** Shao Psum FIFO'yu PE'nin içinde çiziyor (Fig. 2) ama belleğin türünü vermiyor → 256 FIFO'nun işaretçileri hep aynı olduğu için mantıkta PE başına FIFO korunup fiziksel olarak tek modülde, satır başına bir BRAM'da toplandı; LUTRAM 44k → 0, BRAM +456 tile (mühendislik tercihi, ölçüm). Durum: geçerli (16×16 sistemde).
- **Ne:** Tek işaretçi takımı; satır başına bir bellek (16 PE × 128 bit × 64). Okuma saatli.
- **Shao ne diyor:** `[PDF tam]` III-A: PE'de "a partial sum (Psum) FIFO queue" var. Belleğin türü ve boyu yazmıyor.
- **Sapma:** Mantıkta yok, her PE'nin kendi kuyruğu duruyor. Fiziksel olarak bellek PE'nin dışında. BRAM Shao'nunkinden fazla: 896'ya karşı 1.280.
- **Kural:** Yazılan kayıt en erken iki çevrim sonra okunabilir. Erken okuma `gecersiz` bayrağını kaldırır; testler bayrağı her çevrim izliyor.
- **Bayrağın görmediği yer:** BP s2 boşaltması. Orada erken okuma olmuyor `[Çıkarım, koddan]`; motorun zamanlaması değişirse yeniden bakılmalı.
- **Kanıt:** `[Ölçüldü]` Sistemin 6 testi PASS, bayrak hiç kalkmadı. Güvence test ağlarıyla sınırlı (en çok 48 kanal, batch 4).
- **Kazanç `[Ölçüldü]`:** dizi −49.749 LUT (LUTRAM 44.032 → 0), BRAM +456. D110 ile birlikte toplam 342.385 LUT (%79,0).
- **Durum:** Claude'un önerisi, Ego'nun onayı, 17.12.

### D112 — Çıkış seçimi PE dizisinde (`pe_dizi.a_flat`)
> **Özet:** Tasarım sentezde sığıyordu ama route sıkışıklıktan (congestion level 7) düştü; motor her PE'nin 448 bitini alıp 32'sini kullanıyordu → seçim PE dizisine taşındı, aradaki tel 114.688'den 8.192'ye indi. Aritmetik ve gecikme aynı. Tek başına yetmedi, route'u D113 kapattı (mühendislik tercihi, ölçüm). Durum: geçerli.
- **Ne:** `pe_dizi`'ye seçim girişleri (`a_sec`, `a_ds`, `a_wq`) ve 32 bitlik `a_flat` çıkışı eklendi. Hangi satır ve sütunun geçerli olduğuna motor karar veriyor.
- **Shao ne diyor:** `[PDF şekil]` Fig. 8'de satır çıkışları SRU'ya gidiyor; seçimin yeri yok. Sapma yok.
- **Kanıt `[Ölçüldü]`:**
  - `tb_pe_dizi` artık `a_flat`'ı da denetliyor: 4.659.456/4.659.456. Diğer beş testin sayısı değişmedi.
  - Gerçek bölücü IP'siyle Vivado'da 6/6 PASS (Ego, 18.12); `tb_sistem_dizi` 65.142/65.142, 419.000 çevrim.
  - Yanlış PE'yi seçen mutasyon dört modda da yakalandı.
- **LUT `[Ölçüldü]`:** dizi +48.850 (PE başına ~191), sistem −57.314; toplam 333.921 (%77,1).
- **Yerleşim `[Ölçüldü]`:** PE dizisinden gelen sıkışıklık kayboldu, kalan sıcak nokta ön-getirme. Route yine level 7'de düştü.
- **Ders:** Veriyi daraltan seçiciyi tüketicinin değil üreticinin yanına koy. LUT raporu bunu göstermez, iki blok arasındaki tel sayısı gösterir.
- **Durum:** Claude'un önerisi, Ego'nun onayı, 17.12. Plan: `docs/plans/2026-12-17-d112-plan.md`.

### D113 — Place & route kapandı: satır bantlı kat planı, 40 MHz
> **Özet:** D112'den sonra da route level 7'de düşüyordu; ölçüm PE dizisinin ve LMS'in çipe dağınık yerleştiğini gösterdi → PE satırı r, o satırın Psum belleği, P_grup[r] ve LMS[r] aynı yatay banda bağlandı (16 pblock). Route ilk kez tamamlandı (0 hatalı net). 5 ns'e ulaşılamıyor (WNS −18,4 ns); 25 ns'te bütün zamanlama kısıtları tutuyor (WNS +0,173 ns). Raporlanan frekans 40 MHz, Shao 200 MHz (mühendislik tercihi, ölçüm). Durum: geçerli.
- **Ne (`rtl/system_array/yerlesim.tcl`):** Çip 16 yatay banda bölündü. PE satırı r, onun Psum belleği, P_grup'u ve LMS'i r. bantta. FSM, ön-getirme, tamponlar, CLU ve WU serbest.
  Saat 25 ns. RTL değişmedi.
- **Shao ne diyor:** `[PDF tam]` 200 MHz; kat planı ve kısıtlar yazmıyor. **Sapma:** frekans 200 → 40 MHz.
- **Teşhis `[Ölçüldü]`:** PE dizisi ve LMS çipin tamamına dağılmıştı. Motor ile PE dizisi arasındaki teller dikey tel talebinin ~%25'i, ön-getirme ~%5'i (kaba örnekleme).
- **Sonuç `[Ölçüldü]`** (aynı netlist):

  | | Kat planı yok, 5 ns | Kat planı, 5 ns | **Kat planı, 25 ns** |
  |---|---|---|---|
  | Route | level 7, düştü | tamam | **tamam, 573.559 net, 0 hata** |
  | WNS (route sonrası) | — | −18,442 ns | **+0,173 ns** |
  | WHS | — | +0,094 ns | **+0,062 ns** |
  | LUT | — | 328.623 (%75,9) | **300.493 (%69,4)** |
  | Place + route süresi | route 1 sa 13 dk | 37 dk + 7 sa 43 dk | 19 dk + 49 dk |

- **Teslim edilen kaynak (25 ns):** LUT 300.493, FF 62.212, BRAM 1.280 (%87,1), DSP 2.354. Table I karşılaştırması sentez sayısıyla (333.921) yapılıyor.
- **Frekans:** 25 ns → 40 MHz. 20 ns denenmedi: önceden konan eşik WNS ≥ +6 ns idi.
- **En uzun yol `[Ölçüldü]`:** 24,44 ns; %99'u tel, 2 mantık seviyesi. FSM'den veri tamponunun BRAM'lerine giden kontrol sinyali. İlk 20 yolun hepsi bu türden; hesap yolu değil.
- **Güç (40 MHz) `[Ölçüldü]`:** 4,683 W = dinamik 4,226 (BRAM 1,533, sinyal 1,441, LUT 0,699, DSP 0,409, saat 0,145) + statik 0,457. Vektörsüz `report_power`, güven
  "Medium", I/O yok; gerçek anahtarlama verisi kullanılmadı.
- **GOPS `[Çıkarım]`, D108'in hesabıyla:** tepe 184,3, etkin 10,9. Verim 10,9 / 4,683 = **2,32 GOPS/W** (Shao 47,38); tepe değerle 39,4.
- **Frekansı yükseltecek adaylar `[Çıkarım]`, yapılmadı:** kontrol sinyallerini kopyalamak; LMS ve GMS'e pipeline koymak (ikisi LUT'ların ~%37'si, içlerinde FF yok).
- **Ders:** Sentezde sığan tasarım yerleşimde dağılabilir; düzenli diziyi veri akışına göre bantlara bağlamak RTL'e dokunmadan route'u kapattı. Ulaşılamayan bir saat hedefi route
  süresini 9 kat uzattı.
- **D113 eki (19.12), tekrar:** `yerlesim.tcl` aynı iki sentez checkpoint'inden baştan koşuldu; WNS, WHS, güç ve kaynak aynı çıktı `[Ölçüldü]`. Sentez yeniden koşulmadı.
- **Durum:** Ego'nun onayı, 17–18.12; 25 ns önerisi Claude chat'ten. Raporlar: `rtl/system_array/sentez_cikti/*_birlesik_kat25_*`; checkpoint'ler git dışında.

### D114 — Bölücü gecikmesi betikle denetleniyor
> **Özet:** CLU, bölücünün sonucunu "hazır" sinyaline bakmadan 66 çevrim sonra okuyor; bölücü IP'si başka bir gecikmeyle yeniden üretilirse sonuç hata vermeden yanlış kanala yazılır → Vivado betikleri IP, simülasyon modeli ve CLU'daki sayıları karşılaştırır, farklıysa durur. RTL değişmedi (mühendislik tercihi, ölçüm). Durum: geçerli.
- **Ne:** `rtl/blocks/clu/gecikme_kontrol.tcl`; dört `run_sim.tcl` (clu, fe, system_step4, system_array) ve `sentez.tcl` çağırıyor.
- **Neden:** `[Ölçüldü]` IP'de gecikme ayarı "Automatic". Vivado sürümü ya da cihaz değişince sayı değişebilir `[Çıkarım]`.
- **Kanıt:** `[Ölçüldü]` Bugünkü dosyalarda üçü de 66, geçiyor. CLU'da 65 ya da IP'de 60 yazılınca betik duruyor.
- **Yapılmayan:** CLU'ya `tvalid` el sıkışması eklenmedi (RTL değişikliği ister).
- **Durum:** Ego'nun onayı, 18.12; öneri Claude chat'ten, yazan Claude.

### D115 — Akümülatörler DSP zincirinden okunuyor; RTL sadeleştirmesi
> **Özet:** WG sonunda 9 akümülatörden birini seçmek için PE başına geniş bir seçici vardı → akümülatörler satırın DSP zincirinde kaydırılarak okunuyor, seçici küçüldü. Aynı turda LMS seçimi, katman boyutları ve TEU sadeleştirildi. Aritmetik ve çevrim sayısı aynı; toplam LUT %77,1'den %50,4'e indi, saat 40 MHz'den 50 MHz'e çıktı (mühendislik tercihi, ölçüm). Durum: geçerli, `temiz-kod` dalında.
- **Akümülatör okuma:** `mod = 7` akümülatörleri `PCIN → P` yolundan bir sağa kaydırır. Her satırın 3 akümülatörü art arda aynı uçtan çıkar: kj = 2, 1, 0. Grup yine 9 çevrimde boşalır; D112'nin `a_ds` ve `a_wq` girişleri kalktı.
- **LMS:** B, en büyük mutlak değeri bulan ağaç yerine mutlak değerlerin VEYA'sından hesaplanır; en üst 1 biti aynı yerdedir, sonuç değişmez. Yuvarlama tek modülde: `sr_cekirdek` (LMS 32 bit, GMS 8 bit; D110'un `sr8_round`'u bunun W = 8 hâli).
- **Katman boyutları:** FSM, motor ve ön-getirme aynı `katman_boyut.v`'yi kullanır; önceden üç ayrı kopya vardı.
- **TEU:** çarpma yerine kaydır-topla, DSP kullanmaz.
- **Shao ne diyor:** `[PDF tam]` Akümülatörün nasıl okunduğunu, LMS'in B'yi nasıl bulduğunu yazmıyor. Sapma yok.
- **Kanıt `[Ölçüldü]`:** Blok, Adım 4 ve 16×16 testlerinin hepsi PASS (davranışsal bölücü). ag1–ag6 yine 419.000 çevrim. 15 katmanlı ag9 ve rastgele üretilen iki ağ takımı da geçti.
- **Gerçek bölücü IP'siyle `[Ölçüldü]`, 25.12, XSIM CLI:** `tb_clu` geçti; `tb_fe_top` 456.144, `tb_sistem` 21.415, `tb_sistem_dizi` 66.457 (425.176 çevrim), hepsi PASS. Bölücüyü kullanan testler bunlar.
- **Kazanç `[Ölçüldü]`, sentez:**

| Yer | Önce | Sonra | Fark |
|---|---|---|---|
| Çıkış seçimi (`pe_dizi`) | 77.483 | 22.547 | −54.936 |
| 16 LMS grubu | 105.600 | 60.960 | −44.640 |
| Motorun kendisi (16 `bank_secici` dahil) | 23.667 | 8.348 | −15.319 |
| Diğer (ön-getirme −967, CLU +982, üst düzey…) | 127.171 | 126.634 | −537 |
| **Toplam LUT** | **333.921** | **218.489** | **−115.432** |

  DSP 2.354 → 2.323, BRAM 1.280 → 1.282. PE'nin kendisi değişmedi (271 LUT).
- **Place & route `[Ölçüldü]`, 25.12** (D113'ün kat planı ve ayarları, yalnız saat 25 → 20 ns):

| | D113 | D115 |
|---|---|---|
| Saat | 25 ns, 40 MHz | **20 ns, 50 MHz** |
| WNS / WHS | +0,173 / +0,062 ns | **+0,028 / +0,094 ns** |
| Route | 573.559 net, 0 hata | 420.187 net, 0 hata |
| LUT | 300.493 (%69,4) | 201.445 (%46,5) |
| Güç | 4,683 W | 5,544 W (dinamik 5,074 + statik 0,470) |
| Etkin / tepe GOPS | 10,9 / 184,3 | 13,6 / 230,4 |
| GOPS/W (etkin) | 2,32 | 2,45 |

- **En uzun yol `[Ölçüldü]`:** 19,96 ns, CLU'da `a_r` → bölücü girişi, 64 seviye, %68'i tel. CLU dışında 19,81 ns, %99'u tel (Psum FIFO'sunun yazma işaretçisi). İkisi başa baş: saati yükseltmek için ikisi de değişmeli.
- **Payın küçüklüğü:** WNS +0,028 ns; RTL'de her değişiklikten sonra place & route yeniden koşulmalı.
- **D116 notu:** bu tablodaki WNS/WHS ve en uzun yollar saat ağı gecikmesiz sayılarak ölçüldü. Güncel yerleşim sayıları D116'da.
- **Durum:** Ego'nun isteği (temiz ve optimize RTL, ayrı dalda), 24.12; yazan Claude.

### D116 — Zamanlama analizine saat ağı katıldı; 50 MHz route sonrası optimizasyonla kapanıyor
> **Özet:** Place & route betiği saatin kaynağını belirtmiyordu; Vivado saat ağını gecikmesiz saydı ve D113 ile D115'in setup/hold payları iyimser çıktı → betiğe saat kaynağı (`HD.CLK_SRC`) eklendi. Saat ağıyla 20 ns yalnız route ile 0,042 ns farkla tutmuyor, route sonrası `phys_opt_design` ile tutuyor (WNS +0,010, WHS +0,052 ns). Frekans 50 MHz kaldı, pay çok ince. RTL değişmedi (mühendislik tercihi, ölçüm). Durum: geçerli, `temiz-kod` dalında.
- **Ne (`rtl/system_array/yerlesim.tcl`):** yerleşimden önce `HD.CLK_SRC = BUFGCTRL_X0Y0`; route'tan sonra `phys_opt_design -directive AggressiveExplore`. Kat planı ve diğer ayarlar D113'ün aynısı.
- **Shao ne diyor:** `[PDF tam]` 200 MHz; zamanlama analizinin nasıl yapıldığını yazmıyor. Yeni sapma yok.
- **Sonuç `[Ölçüldü]`, 25.12** (D115 RTL'i, hepsinde 0 hatalı net):

  | | WNS | WHS | LUT | Güç | Etkin GOPS |
  |---|---|---|---|---|---|
  | 20 ns, yalnız route | −0,042 ns (2 uç) | +0,052 ns | 202.528 | 5,533 W | — |
  | **20 ns, route + phys_opt (50 MHz)** | **+0,010 ns** | **+0,052 ns** | **202.529 (%46,8)** | **5,533 W** (dinamik 5,063 + statik 0,470) | **13,6** |
  | 20,833 ns (48 MHz), yalnız route'lu devre yeniden zamanlandı | +0,791 ns | +0,052 ns | 202.528 | 5,328 W | 13,1 |
  | 25 ns (40 MHz), yalnız route | +1,201 ns | +0,063 ns | 200.315 (%46,2) | 4,470 W | 10,9 |

  Koyu satır betiğin baştan sona koşusu; aynı sonuç ayrı bir oturumda da çıktı. Verim 13,6 / 5,533 = 2,46 GOPS/W.
- **En uzun yol `[Ölçüldü]`:** 19,97 ns, CLU'da `a_r` → bölücü girişi, 69 seviye, %66'sı tel. CLU dışında 19,74 ns (pay +0,307 ns), %96'sı tel: FSM'in komut register'ı → veri tamponunun adresi.
- **Pay ne kadar ince:** +0,010 ns, 20 ns'in binde 0,5'i. Analizde kart üstü saat üretecinin jitter'ı yok; gerçek kartta bu payı aşabilir `[Çıkarım]`. 48 MHz'de pay 0,79 ns. FPGA'da çalıştırılmadı.
- **Reset süresi `[Ölçüldü]`:** `sistem_dizi.v`'deki `m_basla` ve `dizi_motoru.v`'deki `og_basla` reset'te sıfırlanmıyor. DİZİ komutunun başına denk gelen 1–2 çevrimlik reset'in hemen ardından `basla` verilince 64 denemenin 5'inde sonuç yanlış; 3 çevrimlik reset'te 32 denemede 0. Reset en az 3 çevrim sürmeli. Testler reset'i yalnız açılışta veriyor, etkilenmiyor. RTL düzeltilmedi.
- **Ders:** Bağlamsız (out-of-context) akışta saat kaynağı verilmezse "bütün kısıtlar tutuyor" cümlesi saat ağını içermez.
- **Durum:** Ego'nun onayı, 25.12; bulan ve yazan Claude.

---

## Mimari zayıflıklar (tez tartışması için)

Shao'nun tasarımından gelenler:

- **CLU'nun bölücüsü sınıf sayısıyla büyüyor.** Fig. 7'de N paralel bölücü var. 10 adet 64 bitlik bölücü simülasyonda 80.053 instance'a çıktı, Vivado
  BASIC lisansının sınırı 50.000 `[Ölçüldü]`. Bizde tek bölücü sırayla kullanılıyor.
- **GMS bütün katmanı bekler.** Ortak G, katmanın son değeri çıkmadan bilinmez.
- **EPU ve TEU her zaman birlikte hesaplanır**, yalnız biri kullanılır.
- **TEU'nun değer aralığı EPU'nunkinden çok geniş.** s_a = −10, a = 127 için TEU 2.373.377 üretiyor, EPU'nun en büyüğü 1023: ~2.320 kat `[Ölçüldü]`. Ortak
  toplayıcı ve bölücü TEU'ya göre boyutlanmak zorunda.
- **16×16 dizi sabit.** 16'nın katı olmayan kanal sayılarında ve 16 satırdan küçük haritalarda PE'ler boş kalır (D72, D108).
- **Ağırlık güncellemesi yalnız w − g**; momentum ya da Adam yok.
- **Alg. 1'de kırpma yok.** Büyük bir pozitif değer −128'e dönebilir (D59).

Metinde belirsiz kalanlar:

- **Batch açılımı:** Shao PE satırlarına "batch or row" açıldığını yazıyor (III-D), hangisinin ne zaman kullanıldığını yazmıyor. Biz satırı seçtik (D72).

---

## Araç tuzakları

1. **Verilog `{concatenation}` her zaman unsigned.** `ai * ({...} <<< x)`
   gibi bir ifadede negatif `ai` yanlış yorumlanır. Çözüm: `$signed(...)`
   ile sarmalayın. (CLU'nun TEU'sunda gerçek bir hataya yol açmıştı,
   testbench yakaladı.)
2. **Vivado XSIM, port olarak tanımlı diziyi kabul etmiyor**
   (`input [W-1:0] x[0:N-1]` port olarak yasak, Icarus'ta sorun yoktu).
   Çözüm: flat bus (`input [N*W-1:0] x_flat`) + modül içinde unpack.
   Projedeki her modül bu kuralı izliyor (`max_tree.v`, `sru_array.v` vb.).
3. **Xilinx IP core'ları (Divider Generator vb.) tek başına binlerce
   simülasyon "instance"ı.** N paralel kopya hızla BASIC/WebPACK
   lisansının 50.000 sınırını aşar. Çözüm: tek paylaşımlı IP + zaman
   paylaşımlı (round-robin) besleme, sonucu etiketli (tag) bir gecikme
   hattıyla doğru kanala geri yazma (CLU'daki `div_stage_ip.v`).
4. **`.v` uzantılı ama SystemVerilog sözdizimi (`longint`, dizi port vb.)
   kullanan dosyalar Vivado'da "File Type: SystemVerilog" olarak
   işaretlenmeli**, yoksa `xvlog` eski Verilog-2001 kurallarıyla derlemeye
   çalışıp hata verir.
5. **Divider Generator IP saatli (clocked), sabit latency'li.** IP kullanan
   her blok saatsiz (combinational) kalamaz — clk portu ve testbench'te
   sabit bekleme süresi (latency + pay) gerekir.
6. **Testbench'teki başlangıç register'ları (ilklendirilmemiş `reg`)
   X (tanımsız) olarak başlar.** Reset ile gerçek veri arasındaki bir
   "boşluk" çevriminde bu X sızıp akümülatörlere karışabilir (SRU'nun WG
   benzeri akümülatör tabanlı testlerinde gerçek bir hataya yol açmıştı).
   Çözüm: tüm giriş register'larını deklarasyonda `=0` ile ilklendirin.
7. **Vivado'da proje yolunda boşluk varsa `-testplusarg` ile verilen klasör yolu
   bozulur**, testbench dosyayı bulamaz. Çözüm: testbench dosyayı bulamazsa
   çalışma klasörüne baksın; Vivado script'i vektörleri oraya da kopyalasın
   (`rtl/blocks/fe` ve `rtl/blocks/clu_round` script'leri böyle).
8. **Testbench'te bir darbeyi verdiğin kenarda DUT'un register'ını okursan eski
   değeri görürsün.** Örnek: `basla`'dan hemen sonra `bitti` hâlâ önceki turun
   1'i. Çözüm: bir kenar daha bekleyip sonra kontrol et.
9. **İşaretli bir karşılaştırıcıya mutlak değer verilirse |−2^31| = 2^31 negatif
   görünür.** Örnek: `lms_group16.v`'de mutlak değerler işaretli `max_tree`'ye
   gidiyor; [−2^31, 5] grubunda B = 3 çıkıyor, 32 olmalı `[Ölçüldü]`. Çözüm:
   mutlak değerleri işaretsiz karşılaştır. Düzeltildi (D71).
10. **XSIM, geniş bir task girişine doğrudan verilen karşılaştırma ifadesini bozuk
   değerlendirebiliyor.** Örnek: `tb_pe_blok`'ta `kontrol_et(f_bos, (k_say == 0), ...)`,
   288 bitlik girişte Icarus'ta doğru, Vivado XSIM'de anlamsız bir değer (`1b13...XXXz...`)
   verdi; DUT doğruydu `[Ölçüldü, 03.11]`. Çözüm: beklenen değeri önce bir değişkene ata,
   task'a değişkeni ver.
11. **XSIM (`xvlog`) UTF-8 BOM'lu kaynak dosyayı reddediyor** (`unexpected non-printable
   character with the hex value '0xef'`). Windows PowerShell 5.1'in `Set-Content -Encoding utf8`'i
   BOM ekler. Çözüm: dosyaları BOM'suz UTF-8 yaz (`[IO.File]::WriteAllText(..., UTF8Encoding($false))`)
   `[Ölçüldü, 03.11]`.
12. **Komut satırından `xsim.bat ... -testplusarg AD=deger` verilince `=` argümanı bölüyor** (cmd'nin
   `.bat` argüman ayrıştırması). Vivado GUI/Tcl'deki `xsim.simulate.xsim.more_options` yolu etkilenmez.
   Çözüm: komut satırında vektörleri çalışma klasörüne kopyala (testbench'lerin yedek yolu, tuzak 7).
13. **Vivado GUI'de `launch_simulation`, üst seviyedeki bütün sinyalleri dalga penceresine ekliyor; çok
   geniş register'lı (~100 bin bit) ve SV kuyruk dizili bir testbench'te GUI'nin dalga görünümü (Java)
   çöküyor** (`hs_err_pid*.log`: `WVExecutive_getGraphicsDataSize`, EXCEPTION_ACCESS_VIOLATION). Simülasyon
   değil arayüz çöküyor; `tb_grup_kurucu`'da görüldü `[Ölçüldü, 04.11]`. `xsim.simulate.custom_tcl` ayarı
   batch'te kabul edildi ama GUI koşusunda kullanılmadı (yine `add_wave /`). Çözüm: testbench'i sinyalsiz
   bir üst modülün içine koy (`module tb; tb_govde govde (); endmodule`); başlatma script'i üst seviyede
   sinyal bulamayınca dalga açmıyor (`get_objects` = 0, `[Ölçüldü]`).
14. **Vivado 2026.1, project modu simülasyon (07.11):** `create_fileset -simset` ile kurulan simset'te
  `xsim.compile.xvlog.more_options` (ve `verilog_define`) ayarlanıyor, `get_property` ile okunuyor ama simset **etkin
  değilse** `compile.bat`'e yazılmıyor; `launch_simulation -simset` bunu sessizce atlıyor. Sonuç: `-d SIM_DAVRANISSAL`
  düştü, 2304 DSP48E1 primitifi simüle edildi (`tb_dizi_motoru` 1 saatte bitmedi). Çözüm: `launch_simulation`'dan önce
  `current_fileset -simset [get_filesets $ss]` `[Ölçüldü]` (batch'te `-scripts_only` ile 4 deneme). dizi, pe, sistem
  `run_sim.tcl`'lerine eklendi; tanım derlemeye geçmezse OZET'e "UYARI" satırı yazılıyor. Önceki GUI koşusunda biten
  `tb_pe_dizi`, `tb_grup_kurucu`, `tb_on_getirme` PASS'leri primitifle alındı (geçerli).

---

## Dosya yolu eşlemesi (29.11.2026)

Repo yeniden yapılandırıldı (dosya içerikleri değişmedi; yalnız yol/import satırları ve açıklamalar). Eski maddelerdeki yollar
için bu tablo kullanılır. Geri dönüş etiketi: `once-yeniden-yapi`.

| Eski yol | Yeni yol |
|---|---|
| `final/rtl/pe/` | `rtl/blocks/pe/` |
| `final/rtl/sru/` | `rtl/blocks/sru/` |
| `final/rtl/clu/` (`ip/`, `sim_model/`) | `rtl/blocks/clu/` |
| `final/rtl/fe/` | `rtl/blocks/fe/` |
| `final/rtl/clu_yuvarlama/` | `rtl/blocks/clu_round/` |
| `final/rtl/sistem/` (`README_ADIM4.md`, `TASARIM_FSM.md`, `ARAYUZ_SOZLESMESI.md`) | `rtl/system_step4/` (`README.md`, `FSM_DESIGN.md`, `INTERFACE.md`) |
| `final/rtl/dizi/` (`TASARIM_DIZI.md`, `sentez_cikti/`) | `rtl/system_array/` (`DESIGN.md`, `sentez_cikti/`) |
| `final/models/pe/` (`pe_vectors/`, `README_PE_GOLDEN.md`) | `golden/pe/` (`vectors/`, `README.md`) |
| `final/models/sru/` (`sru_*.txt`, `README_SRU_GOLDEN.md`) | `golden/sru/` (`vectors/sru_*.txt`, `README.md`) |
| `final/models/clu/` (`vectors.txt`) | `golden/clu/` (`vectors/vectors.txt`) |
| `final/models/fe/` (`fe_vektorleri/`, `README_FE_GOLDEN.md`) | `golden/fe/` (`vectors/`, `README.md`) |
| `final/models/clu_yuvarlama/` (`vektorler/`, `README_CLU_YUVARLAMA.md`) | `golden/clu_round/` (`vectors/`, `README.md`) |
| `final/models/sistem/` (`adim4_vektorleri/`, `adim5_vektorleri/`) | `golden/system/` (`vectors/step4/`, `vectors/array/`) |
| `final/models/sistem/{pe_golden,sru_golden,fe_golden,clu_yuvarlama}.py`, `final/models/fe/sru_golden.py` | birebir kopyalardı, kaldırıldı; tek kopya `golden/pe/`, `golden/sru/`, `golden/fe/`, `golden/clu_round/` (import: `golden/_yol.py`) |
| `final/models/cifar/` (`egit.py`, `hizli_model.py`, `karma.py`, `kontrol_*.py`) | `training/` |
| `final/models/cifar/olc_*.py`, `teshis_agirlik.py`, `teshis_gradyan.py` | `training/diagnostics/` |
| `final/models/cifar/teshis/` | `training/diagnostics/ste_study/` |
| `final/models/cifar/fig9_ciz.py`, `gece_kuyrugu.sh` | `training/tools/` |
| `final/models/cifar/sonuc/` | `training/results/` |
| `final/SONUCLAR.md` | `RESULTS.md` |
| `final/.gitignore` | `.gitignore` |
| kök `rtl/` (03.11 öncesi; `sru_64/`, `sru_hedefli/` dahil) | `archive/rtl_2026-11-03/` |
| kök `models/` (03.11 öncesi) | `archive/models_2026-11-03/` |

Doğrulama (29.11): taşımadan önce ve sonra bütün dosyaların envanteri (hash) karşılaştırıldı; RTL testleri (7 `run_sim.tcl`,
39 koşu, XSIM, davranışsal bölücü) ve Python testleri (7) tabanla birebir aynı sonucu verdi. Bu makinede çalışabilen 12 vektör
üreticisinin hepsi (`fe/clu_vektor_uret.py` argümanıyla) yeni yapıda repo'daki vektörleri birebir üretti; `clu/gen_vectors.py` ve `sru/gen_array_test.py` başka bir ortamın yolunu (`/home/claude/...`) içerdiği için çalıştırılamadı.

## Dosya yolu eşlemesi — golden eki (29.11.2026)

Aynı gün `golden/` `rtl/` ile ayna yapıya getirildi (dosya içerikleri değişmedi; yalnız yol/import satırları, iki dosyanın
baş yorumu ve README'ler). Yukarıdaki tabloda `golden/...` ile biten yollar için bu tablo uygulanır. Geri dönüş etiketi:
`once-golden-yapi`.

| Eski yol | Yeni yol |
|---|---|
| `golden/pe/` | `golden/blocks/pe/` |
| `golden/sru/` (`gen_array_test.py`) | `golden/blocks/sru/` (`sru_array_vektor_uret.py`) |
| `golden/clu/` (`golden_model.py`, `gen_vectors.py`) | `golden/blocks/clu/` (`clu_golden.py`, `clu_vektor_uret.py`) |
| `golden/fe/` (`clu_vektor_uret.py`) | `golden/blocks/fe/` (`fe_clu_vektor_uret.py`) |
| `golden/clu_round/` | `golden/blocks/clu_round/` |
| `golden/system/sistem_golden.py`, `veriyolu_vektor_uret.py`, `sru_buyuk_uret.py`; `golden/system/vectors/step4/` | `golden/system_step4/`; `golden/system_step4/vectors/` |
| `golden/system/dizi_golden.py`, `dizi_sistem_golden.py`, `performans_modeli.py`, `gops_modeli.py`; `golden/system/vectors/array/` | `golden/system_array/`; `golden/system_array/vectors/` |

Doğrulama (29.11): taşımadan önce ve sonra RTL testleri (7 `run_sim.tcl`, 39 koşu, XSIM, davranışsal bölücü), Python testleri (7)
ve bu makinede çalışabilen 12 vektör üreticisi tabanla birebir aynı sonucu verdi; dosya envanteri karşılaştırması: kayıp yok.

**Ek (29.11, üretici yolları):** `golden/blocks/clu/clu_vektor_uret.py` ve `golden/blocks/sru/sru_array_vektor_uret.py`'deki
`/home/claude/...` yolları betiğin kendi klasörüne göre düzeltildi (yalnız yol satırları; hesaplama aynı). İkisi de repo'daki
`vectors/vectors.txt` ve `vectors/sru_array_test.txt`'yi byte byte aynı üretiyor; böylece 14 üreticinin hepsi çalışıyor.

## Commit kimliği eşlemesi (30.11.2026)

30.11'de commit geçmişi yeniden yazıldı: yalnız commit mesajları düzenlendi; dosyaların içeriği, yazarlar ve tarihler aynı. Bu yüzden
commit kimlikleri (hash) değişti. Belgelerde ve `training/results/*/kaynak.txt` dosyalarında geçen eski kimliklerin karşılıkları:

| Eski | Yeni | Geçtiği yer |
|---|---|---|
| `ecbcede` | `a3ff4ab` | `docs/denetim/2026-11-25-gece-logu.md` |
| `2174600` | `2f5d67d` | `training/results/t200_sifirdan_mu5_k4/kaynak.txt` |
| `dc7a0e8` | `b020b16` | `docs/denetim/2026-11-28-d102-ekleri.md`, `training/results/t200_sifirdan_mu5_k4/kaynak.txt` |
| `3864d86` | `99c179c` | `docs/denetim/2026-11-28-d102-ekleri.md`, `docs/denetim/2026-11-28-olcum-defteri.md`, `training/results/*/kaynak.txt` (8 run) |

Geri dönüş etiketleri (`once-…`, `onceki-main-22.11`) yeni kimliklere taşındı; içerikleri aynı.
