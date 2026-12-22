# Tasarım Kararları ve Makaleden Sapmalar — Shao/NITI Verilog Gerçeklemesi

> **Bu dosya nedir:** projenin bütün tasarım kararlarının ve Shao (ISVLSI 2021) makalesinden sapmaların tek kaydı. Her karar bir D
> numarası taşır (D1–D108) ve **ne, neden/kanıt, durum** biçimindedir; kanıtın gücü etiketle verilir (`[PDF tam]`, `[PDF şekil]`,
> `[NITI GitHub]`, `[Ölçüldü]`, `[Çıkarım]`, `[Varsayım]`).
> **Her maddenin başlığının altında** projeyi bilmeyen bir okuyucu için tek satırlık **Özet** var (Shao ne diyor → ne seçildi →
> neden → bugünkü durum); proje terimleri aşağıdaki **Terimler** tablosunda.
> **Nasıl okunur:** önce aşağıdaki **Güncel durum** tablosu ve **D dizini** (her maddenin bugünkü durumu ve onu kapatan ya da yerini alan
> madde). Maddeler yazıldıkları sırada (28.10'dan 07.11'e; Adım 6 maddeleri D87–D89, D101, D102, D108 dosyada Adım 5c'den sonra) durur, eski maddeler silinmez; bir kararın son hâli için dizindeki
> "kapatan / yerini alan" sütununa bakın. Maddelerdeki dosya yolları yazıldıkları günün yollarıdır; bugünkü karşılıkları dosyanın sonundaki
> eşleme tablolarında.

## Terimler

Maddelerin gövdesinde geçen proje terimleri (makale terimleri — PE, MAC, SRU, LMS, GMS, CLU, FP/BP/WG, stride, Psum FIFO — makalelerdeki
anlamıyla kullanılır):

| Terim | Anlamı |
|---|---|
| golden (model) | Donanımın bit bit doğru çıktısını hesaplayan Python referans modeli; RTL testleri bunun ürettiği vektörlerle karşılaştırılır |
| ag1–ag6 | Donanım testlerinde kullanılan küçük test ağları (ag1, ag2 küçük; ag3 16×16 giriş, 16 PE satırının hepsi dolu; ag4 16'dan fazla kanal; ag5 32×32 giriş; ag6 32×32 giriş, 8 katman, en çok 48 kanal, batch 4, VGG'nin 2×2 → 1×1 stride 2 sonu) |
| AKT[l], HATA[l], GRAD[l] | l. katmanın aktivasyonu, hatası (backward'daki gradyan sinyali) ve ağırlık gradyanı; tampondaki bölgelerin adları |
| ℓ (l), G, Δ | ℓ: LMS'in bir gruba uyguladığı kaydırma; G: bütün gruplar için ortak kaydırma (ortak üs); Δ = G − ℓ: GMS'in ek kaydırması |
| bp, B | bp: Alg. 1'deki kaydırma miktarı; B: bir değeri temsil etmek için gereken bit sayısı |
| m_u | Ağırlık güncellemesinin bit genişliği (NITI): gradyan en çok m_u bitlik bir sayıya indirilir |
| s_a, s_w | Aktivasyonun ve ağırlığın ölçek üssü (int8 değer × 2^s) |
| karma mod | Teşhis için: forward int8, backward ve güncelleme float |
| STE | Straight-through estimator: forward'da yuvarlanan değerin gradyanının yuvarlama yokmuş gibi geçirilmesi (karma modda) |
| RTN, round | Round-to-nearest, en yakına yuvarlama (NITI'nin aktivasyon/hata yuvarlaması) |
| görüntü başına G / batch G | GMS'in ortak üssünün her görüntü için ayrı (teşhis ayarı) ya da bütün batch için tek (donanım) hesaplanması |
| kesir N | Ağırlığın N ek alt bitle tutulduğu teşhis ayarı (donanımda ağırlık int8) |
| bit-exact, bayraksız | Training modelinin hiçbir teşhis ayarı açılmadan, donanımla bit bit aynı hesap yapan hâli |
| T1, T2, A1, A2, K0–K4 | Training teşhis deneylerinin kol (arm) adları; tanımları ilgili maddede ve `docs/` belgelerinde |
| karo | 16'şar kanal ya da 16'şar satırlık parça; 16×16 dizi büyük katmanları karolar hâlinde işler |
| şerit | PE'nin bir çevrimde verdiği kısmi toplamlardan biri (BP stride 2'de dört şerit) |
| T | Bir geçişte PE dizisine verilen akışın çevrim sayısı |
| DİZİ, ÖLÇEK, SA, CLU, WU, İŞ_BAŞLA, BİTTİ, KOPYA | Denetleyicinin komutları: dizi geçişi; işin ortak üssünü kaydetme; s_a güncelleme; CLU; ağırlık güncelleme; iş başlangıcı; adımın sonu; (yalnız tek PE'li sistemde) GMS'li kopyalama |
| Adım 3 / 4 / 5 (5a, 5b) / 5c / 6 | Projenin aşamaları: 3 function engine ve SRU düzeltmeleri, 4 tek PE'li sistem, 5 16×16 dizili sistem (5a dizi, 5b tam sistem), 5c donanımlaştırma (Faz 2–7 alt adımları), 6 CIFAR-10 training |
| `final/`, `rtl/sistem/`, `models/…` | Maddelerin yazıldığı günlerdeki klasör adları; bugünkü karşılıkları dosyanın sonundaki eşleme tablolarında |
| Ömer, Egemen (Ego) | Projede çalışan iki kişi; bazı maddeler kimin karar verdiğini kaydeder |

## Kayıt kuralları (yeni madde eklerken)

**Eğer bu projede Claude ile çalışıyorsan (Ömer Faruk dahil), yeni bir blok
veya açık nokta üzerinde çalışmaya başlamadan ÖNCE bu dosyanın tamamını oku.**
Burada kayıtlı her karar, iki kişinin (Egemen + Ömer Faruk) ayrı ayrı PDF'leri
(Shao ISVLSI 2021, NITI TPDS 2022), NITI'nin gerçek GitHub koduna
(github.com/wangmaolin/niti) ve birbirinin bağımsız RTL/golden-model
çıktılarına karşı **çapraz doğruladığı** sonuçlardır. Amaç: aynı soruyu
sıfırdan tekrar sormamak, zaten verilmiş bir kararı farkında olmadan tersine
çevirmemek, ve makaleye sadakat önceliğini (aşağıda) bozmamak.

**Öncelik sırası (çakışmada):** 1) Bu dosyadaki kesinleşmiş karar; 2) Shao'nun
kendi metni/şekli (makale numarası ve sayfa verilmiş); 3) NITI yalnızca
Shao'nun sessiz kaldığı ya da kendi içinde çeliştiği yerlerde **hakem**
olarak kullanılır, asla doğrudan tasarım kaynağı değil; 4) açık/karara
bağlanmamış noktalarda mühendislik tercihi, D-numarasıyla işaretlenip burada
kayda geçirilir.

**Yeni bir D maddesi eklerken:** Sıradaki boş numaradan devam et (şu an
**D113**), asla eskisini silme veya numarayı tekrar kullanma — eski bir D
kapandıysa bile tarihi referans olarak dursun. Her madde: **ne, neden/kanıt,
durum**. Kanıt seviyesini etiketle: `[PDF tam]` (makale metninden doğrudan),
`[PDF şekil]` (yalnızca şekilden, daha zayıf), `[NITI GitHub]` (kod
referansı, dosya adı + satır belirt), `[Ölçüldü]` (bir kontrol betiğiyle
sayısal olarak doğrulanmış), `[Çıkarım]` (hiçbir kaynağa dayanmayan mühendislik
tercihi), `[Varsayım]` (geçici, netleşmemiş).
Başlığın hemen altına tek satırlık sade bir özet yaz: `> **Özet:** <Shao ne diyor ya da neyi söylemiyor> → <ne seçildi>,
<neden> (<kanıt türü>). Durum: <geçerli / değişti / açık / Adım 4 / bilgi>.` Özete proje içi ad (test ağı adları, dosya ve
modül adları, kişi adları) yazma; maddeyi aynı anda dosyanın başındaki D dizinine de ekle.

**Dosya yolları (29.11.2026):** repo yeniden düzenlendi (`final/` → kök: `rtl/`, `golden/`, `training/`; eski kök
`rtl/` ve `models/` → `archive/`). Aşağıdaki maddelerdeki yollar yazıldıkları günün yollarıdır; yeni karşılıkları
dosyanın sonundaki "Dosya yolu eşlemesi" tablosundadır.

## Güncel durum (30.11.2026)

Bütün testler 29.11'de XSIM'de (davranışsal bölücü) ve Ego'nun Vivado 2026.1 koşusunda (gerçek `div_gen` IP'si) geçti: 7 betik, 39 test.
Ayrıntı ve beklenen sayılar: [`rtl/README.md`](rtl/README.md). Eski özet tablo (03–07.11) `once-kok-belge` etiketinde.

| Blok / sistem | Bugünkü yolu | Durum | Testler (29.11) | Kararlar |
|---|---|---|---|---|
| PE (9 MAC, 6 mod) | `rtl/blocks/pe/` | ✅ güncel (`pe_birlesik`, MAC'ler DSP48E1'de) | 7 testbench × 2 kaynak seti, hepsi `HATALI=0` | D10–D23, D69, D104, D105 |
| SRU (LMS + GMS) | `rtl/blocks/sru/` | ✅ güncel (doymasız, hedef girişli, 64 grup) | 8 testbench PASS (ör. `tb_sround_official` 2.297) | D24–D37, D59, D61, D63, D70, D71, D109 (16×16'da parametreyle) |
| CLU | `rtl/blocks/clu/` | ✅ güncel (son >>4 en yakına yuvarlama) | `tb_clu` 40/40 | D1–D9, D60, D62 |
| Function engine (ReLU, weight update, `fe_top`) | `rtl/blocks/fe/` | ✅ güncel | `tb_relu` 196.608, `tb_wu` 65.536, `tb_fe_top` 456.144 | D39–D42, D62 |
| CLU stokastik yuvarlama | `rtl/blocks/clu_round/` | 💤 hazır, kullanılmıyor | `tb_stok_yuvarla` 40.960 | D57, D60 |
| Adım 4: tek PE'li tam sistem | `rtl/system_step4/` | ⚠️ eski mimari, testli | 6 test (ör. `tb_sistem` 21.415) | D43–D56, D64–D67 |
| Adım 5: 16×16 dizili tam sistem | `rtl/system_array/` | ✅ güncel sistem | 6 test (ör. `tb_sistem_dizi` 65.142, 419.000 çevrim) | D72–D86, D90–D100, D103–D107, D109 (Final Model aritmetiği, 16–17.12) |
| Sentez (VC709, 200 MHz hedefi) | `rtl/system_array/sentez_cikti/` | ✅ sığıyor (sentez): LUT %79,0, BRAM %87,1 (D110/D111 ile; önce %102,9), WNS −11,85 ns (~59 MHz) | sentez sonrası, place & route yok | D103–D107, D109–D111; `RESULTS.md` |
| GOPS modeli | `golden/system_array/gops_modeli.py` | ✅ RTL'in komut izine komut komut eşit | etkin 54,4 GOPS | D108 |
| CIFAR-10 training (Fig. 9) | `training/` | ✅ 200 epoch int8 (ağırlık deposu int8 + 4 kesir biti) %73,9, teşhis ayarlarıyla ve m_u 5 → 4 → 3; bayraksız (D109 öncesi bit-exact, m_u 2 → 1) %21,63; Final Model (D109 sonrası bit-exact) T %84,99 ± 0,17; float %83,9 | `kontrol_hizli` ve 4 `kontrol_*` PASS | D87–D89, D101, D102 (ve ekleri), D109 |

## D dizini

Durum: **geçerli** (bugünkü tasarımda böyle) · **değişti** (yerini sonraki madde aldı; madde tarihi kayıt) · **açık** (karara bağlanmadı)
· **Adım 4** (yalnız tek PE'li eski sistemde geçerli, dizili sistemde karşılığı başka) · **bilgi** (ölçüm ya da açıklama). D11 numarası hiç
kullanılmadı.

| D | Konu | Durum | Kapatan / yerini alan / güncelleyen | Bölüm |
|---|---|---|---|---|
| D1 | CLU: g_i = 2^a_i − 1 | geçerli | — | CLU |
| D2 | EPU'nun Shift Unit'i iki yönlü | geçerli | — | CLU |
| D3 | TEU kanal başına ayrı | geçerli | — | CLU |
| D4 | log2(e) ≈ 184/2^7 (Fig. 7) | geçerli | — | CLU |
| D5 | CLU sonunda >>4 + int8 kırpma (Shao'da çizilmemiş) | açık (uygulandı; Shao'nun cevabı yok) | yuvarlaması D57 → D60 | CLU |
| D6 | Sınıf sayısı N = 10 | geçerli | — | CLU |
| D7 | Bölmede yuvarlama yok (kesme) | geçerli (`[Varsayım]`) | — | CLU |
| D8 | Son kaydırmada düz yuvarlama | geçerli (D60 ile yeniden) | D57 (stokastik, 02.11) → D60 (yeniden en yakına, 03.11) | CLU |
| D9 | int8 aralığı simetrik −127..127 | geçerli | D59 (doymasız SRU −128 üretebilir; ReLU ve CLU −128'i doğru işler) | CLU |
| D10/D14 | PE: MAC mux'larının her modda seçtiği | geçerli | — | PE |
| D12/D17 | Psum FIFO derinliği/genişliği | geçerli (derinlik 64; açıkça kapatılmadı) | D74 (PE içinde, 128 bit × 64), D94/D97 (64'ün yettiğinin gerekçesi), D111 (BRAM'da) | PE |
| D13 | `mac.v`'nin `sel` kodlaması | geçerli (Egemen'in referans PE'lerinde) | D105 (`pe_birlesik` `mac_dsp`'nin Z seçicisini kullanır) | PE |
| D15 | Satır başı mux'un girişleri | geçerli | — | PE |
| D16 | Mux zamanlaması, boşaltma çevrimleri | geçerli | — | PE |
| D18 | BP s2 çıktı grubu ↔ çekirdek alt kümesi | geçerli | D58 (golden doğruladı) | PE |
| D19 | BP s2 hata satırı ↔ PE satırı | geçerli | D58 | PE |
| D20 | WG'de a/e satırlarının sırası | geçerli | D58 | PE |
| D21 | WG birikiminin int32'ye sığması, batch üst sınırı | geçerli (ölçüldü) | D21'in güvenli sınırı batch 130; D103 batch'i 256'ya çıkardı; batch 256'da taşma olmadığı ölçüldü (D102 eki) | PE |
| D22 | FC katmanlarının PE'ye eşlenmesi | değişti | D101 (FC yok, son katman s2 conv) | PE |
| D23 | İlk katmanda −128 girişi | geçerli | — | PE |
| D24 | SRU-a1: Alg. 1 alt yarı (kanıt) | değişti (16×16 sistemde; blok/Adım 4'te geçerli) | D109 | SRU |
| D25 | SRU-a2: tek bp (kanıt) | geçerli | — | SRU |
| D26 | SRU-a3: 128 durumu (kanıt) | geçerli (D38'de değişti, D59'da geri döndü) | D38 → D59 | SRU |
| D27 | bp = max(0, B − 7) | geçerli | hedef m_u için D40 | SRU |
| D28 | B(V) = `bit_length()` | geçerli | — | SRU |
| D29 | Maksimum = mutlak değerlerin maksimumu | geçerli | — | SRU |
| D30 | "Grup" tanımı | geçerli (daraltıldı) | D63 (64 grup), D76 (dizide grup) | SRU |
| D31 | SRU-a8: Δ = G − ℓ (kanıt) | geçerli | — | SRU |
| D32 | Ölçek üssü s_çıkış = s_giriş + G | geçerli | — | SRU |
| D33 | a ve e için yuvarlama Alg. 1 | değişti (16×16 sistemde; blok/Adım 4'te geçerli) | training'deki `--ae round` teşhis ayarı, D102 ekleri; D109 | SRU |
| D34 | İki aşama ≠ tek aşama (beklenen fark) | bilgi | — | SRU |
| D35 | WG çıktıları (g) SRU'dan geçiyor mu | değişti (kapandı) | D40 | SRU |
| D36 | Max Regs yalnız B saklar | geçerli | RTL'deki hâli D49 | SRU |
| D37 | Küçük Δ'da Alg. 1 kesme gibi | bilgi | — | SRU |
| D38 | SRU-a3: 128 → ±127 doyma | değişti | D59 | Sistem (02–03.11) |
| D39 | Pooling birimi yok | geçerli | D101 | Sistem (02–03.11) |
| D40 | Gradyan SRU'dan m_u hedefiyle | değişti (16×16 sistemde LMS 7, m_u GMS'te) | RTL'i D61; D109 | Sistem (02–03.11) |
| D41 | w − g ±127'ye doyurulur | geçerli | — | Sistem (02–03.11) |
| D42 | GMS bütün tüketicilerden önce | geçerli | dizide yeri D78, D100 | Sistem (02–03.11) |
| D43 | Test ağı: 1 PE; son katman 3×3 conv | Adım 4 | dizili sistem D72–D93 | Sistem (02–03.11) |
| D44 | GMS + ReLU ayrı kopyalama geçişinde | değişti | D78 (GMS PE'ye giderken) | Sistem (02–03.11) |
| D45 | Weight update tampona doğrudan yazar | geçerli | dizide D93 | Sistem (02–03.11) |
| D46 | Faz sırası: BP eski ağırlıkla, WG, WU | geçerli | — | Sistem (02–03.11) |
| D47 | Döngü sırası (Adım 4) | Adım 4 | dizide D85 → D94 | Sistem (02–03.11) |
| D48 | Katman batch'in tamamı için bitirilir | geçerli | — | Sistem (02–03.11) |
| D49 | Max Regs SRU'nun içinde; G SRU'dan | Adım 4 | dizide ℓ kelimenin yanında (D81), G bölge register'ında (D83, D93) | Sistem (02–03.11) |
| D50 | Tek komut, tek "bitti"; boru hattı yok | geçerli | etkisi D108 | Sistem (02–03.11) |
| D51 | BP s2'de kırpılacak geçişler atlanır | geçerli | — | Sistem (02–03.11) |
| D52 | Dolguya düşen BP s2 çıktıları yazılmaz | geçerli | — | Sistem (02–03.11) |
| D53 | ReLU ile GMS'in sırası sonucu değiştirmez | geçerli | maske tarafı D86 | Sistem (02–03.11) |
| D54 | Katman tablosu FSM'e portlardan | geçerli | — | Sistem (02–03.11) |
| D55 | Sistem golden'ında CLU yer tutucusu | geçerli | D60 (yer tutucu yeniden en yakına yuvarlama) | Sistem (02–03.11) |
| D56 | İŞ_BAŞLA komutu | geçerli | — | Sistem (02–03.11) |
| D57 | CLU'nun >>4'ü stokastik (LFSR) | değişti (askıda) | D60; birim `clu_round/`'da hazır | Sistem (02–03.11) |
| D58 | BP s2 akışları ve dolgu: golden doğrulaması | bilgi | — | Sistem (02–03.11) |
| D59 | SRU-a3: doyma yok | geçerli | — | Adım 3 |
| D60 | D8: en yakına yuvarlama | geçerli | — | Adım 3 |
| D61 | SRU'ya hedef girişi | geçerli (16×16 sistemde hedef yalnız G'yi ve a/e–g ayrımını belirler) | D70 (tek SRU); D109 | Adım 3 |
| D62 | CLU'nun "hazır" sinyali: sabit gecikme | geçerli | — | Adım 3 |
| D63 | SRU tamponu 64 grup | Adım 4 | dizide GMS tamponu yok, D83 | Adım 3 |
| D64 | Entegrasyonun arayüz sözleşmesi | Adım 4 | — | Adım 4 |
| D65 | Golden'da float kontrolü | geçerli (Adım 4 ve dizi golden'ı) | dizi golden'ı da doymalı referansı kullanır | Adım 4 |
| D66 | PE motoru: satır tamponlu ön-getirme | Adım 4 | dizide D90 → D97 | Adım 4 |
| D67 | Test belleği ve komut yürütücü | Adım 4 | — | Adım 4 |
| D68 | `stochastic_round.v`'de latch uyarısı | geçerli (kapandı) | 03.11 akşam güncellemesi: `final/`'de düzeltildi, Vivado'da latch yok | Adım 4 |
| D69 | Tek PE: 9 MAC, 6 mod | geçerli | D75 (MAC'ler DSP'de), D104, D105 | `final/` düzeltmeleri |
| D70 | Tek SRU (hedef girişli + 64 grup) | geçerli | — | `final/` düzeltmeleri |
| D71 | LMS'te −2^31'in mutlak değeri için 33 bit | geçerli | — | `final/` düzeltmeleri |
| D72 | FP/BP'de satırlara çıkış satırı | geçerli | — | Adım 5 |
| D73 | WG'de satırlara giriş kanalı | açık (soru) | D73 eki (hata sütun hattından) | Adım 5 |
| D74 | Psum FIFO PE'nin içinde, 128 bit × 64 | geçerli (mantıkta; fiziksel yer D111) | D94, D98, D111 | Adım 5 |
| D75 | MAC'ler DSP'de | geçerli | D105 (DSP48E1 Z seçicisi) | Adım 5 |
| D76 | Dizide SRU grubu | geçerli | — | Adım 5 |
| D77 | Grup kurucu: son grup bekletme | bilgi (bileşen testi) | tam sistemde kullanılmıyor, D83 | Adım 5 |
| D78 | GMS PE'ye giderken | geçerli | D100 (tek GMS takımı) | Adım 5 |
| D79 | Giriş bankı = satır mod 16 | geçerli | — | Adım 5 |
| D80–D86 | Tamponlar, ön-getirme, komut seti (D80 tek tampon, D81 kelime + ℓ, D82 ağırlık bankı, D83 LMS doğrudan tampona, D84 ön-getirme, D85 komut seti, D86 maske GMS'li) | geçerli; D84 değişti | D84 → D97 (line buffer), D100 (tek GMS); D85 döngü sırası → D94; D83'teki açık soru (Fig. 6 / Fig. 8 gerilimi) sürüyor | Adım 5 |
| D87 | VGG16 benzeri ağın tanımı | değişti (sonu) | D101 | Adım 6 |
| D88 | Training ayarları NITI'den | geçerli (ana sonuç NITI'nin m_u 5 → 4 → 3 takvimiyle) | D102 3 → 2 → 1 önerdi; ana sonuç 5 → 4 → 3 ve kesir 4 ile (D102 ekleri) | Adım 6 |
| D89 | Hızlı model (`hizli_model.py`) | geçerli | — | Adım 6 |
| D90 | Ön-getirme RTL'i ve tamponlar | değişti (ön-getirme yapısı) | D95, D96, D97, D100 | Adım 5 |
| D91 | Dizi motoru | geçerli (güncellendi) | D98, D99, D106, D107 | Adım 5 |
| D92 | FSM'in dizi hâli ve AG4 | geçerli | D94, D103 | Adım 5 |
| D93 | Dizili tam sistem | geçerli | — | Adım 5 |
| D94 | Toplanan kanal döngüsü en içte | geçerli | — | Adım 5c |
| D95 | Komut sabitleri register'da | geçerli | — | Adım 5c |
| D96 | Adresler sayaçla | geçerli | — | Adım 5c |
| D97 | Line buffer, WMAX 32 | geçerli | — | Adım 5c |
| D98 | BP s2 çıkışları PE FIFO'sunda | geçerli | — | Adım 5c |
| D99 | Tampona yazma bank tarafından | geçerli | — | Adım 5c |
| D100 | Tek GMS takımı | geçerli | — | Adım 5c |
| D101 | VGG16-like tamamen conv | geçerli | — | Adım 6 |
| D102 | m_u takvimi 3 → 2 → 1 (ve training teşhis ekleri) | açık (takvim fiilen kullanılmıyor); ekler bilgi | bayraksız %21,63 run'ı `--mu 2` (2 → 1); ana sonuç 5 → 4 → 3 (D88); kesir takvimi için D109 taslağı bekliyor (D102 eki) | Adım 6 |
| D103 | VGG ölçeği parametreler | geçerli | — | Adım 5c |
| D104 | PE'de gereksiz sıfırlama kapıları kalktı | geçerli | — | Adım 5c |
| D105 | MAC seçicisi DSP48E1'in Z seçicisinde | geçerli | — | Adım 5c |
| D106 | Motorda zamanlama: P aşaması | geçerli | — | Adım 5c |
| D107 | LMS'in B'si G'ye register üzerinden | geçerli | — | Adım 5c |
| D108 | GOPS: komut başına çevrim modeli | geçerli | — | Adım 6 |
| D109 | Final Model aritmetiği golden/RTL'e (g LMS 7, a/e LMS RTN, Alg. 1 NITI alt yarısı) | geçerli (16×16 sistemde) | D24, D33, D40, D61'i değiştirir | Adım 6 |
| D110 | GMS yuvarlayıcısı 8 bit girişli (`sr8_round`), davranış aynı | geçerli | — | Adım 6 |
| D111 | Psum FIFO'ları BRAM'da (`psum_bellek`: satır başına bellek, ortak işaretçi) | geçerli (16×16 sistemde) | D74'ün fiziksel yeri | Adım 6 |

---

## CLU (Cross-Entropy Loss Unit)

### D1 — gi = 2^ai - 1 (-1 dahil)
> **Özet:** Shao'nun Alg. 2'si g_i = 2^a_i − 1 yazıyor ama Fig. 7'deki donanımda −1 görünmüyor → metindeki gibi −1 dahil edildi, çünkü NITI'nin kodu da aynı formülü kullanıyor (makale + NITI kodu). Durum: geçerli.
- **Ne:** Algoritma 2 satır 4'teki gi=2^ai-1 formülündeki "-1" terimi.
- **Neden karar gerekti:** Fig. 7'nin donanım şemasında (`1<<` bloğu) bu
  -1 hiç görünmüyor, sadece Algoritma 2'nin metninde var.
- **Kanıt:** Hem Shao'nun Algoritma 2'si HEM DE NITI'nin gerçek GitHub
  kodu (`ti_loss.py`: `out_grad = 2**s-1`) -1'i içeriyor. Yalnızca
  NITI'nin makale metnindeki (basitleştirilmiş) türetim -1'i atlıyor.
- **Durum:** Kesinleşti, -1 dahil edildi.

### D2 — EPU'nun Shift Unit'i iki yönlü
> **Özet:** Shao CLU'daki EPU'nun kaydırma yönünü yazmıyor → kaydırma s_a'nın işaretine göre sola ya da sağa yapılıyor; NITI'nin kodu da böyle (NITI kodu). Durum: geçerli.
- **Ne:** EPU içindeki kaydırma biriminin s_a'nın işaretine göre hem
  sola hem sağa kayabilmesi.
- **Kanıt:** `[NITI GitHub]` `ti_loss.py` (satır ~15-18, `TiLoss.forward`
  içinde): `if out_exp>=0: s=s*2**out_exp else: s=s/(2**-out_exp)`.
- **Durum:** Kesinleşti.

### D3 — TEU kanal başına ayrı örnek (paylaşımlı değil)
> **Özet:** Fig. 7'de TEU'nun her sınıf için ayrı mı, paylaşımlı mı olduğu açık değil → EPU gibi her sınıf için ayrı bir TEU kullanıldı, çünkü şekilde ikisi aynı biçimde çizilmiş (şekil). Durum: geçerli.
- **Ne:** Fig. 7'de TEU'nun N kere mi çizildiği, yoksa zaman-paylaşımlı
  tek bir TEU mu olduğu.
- **Kanıt:** `[PDF şekil]` Fig. 7'de TEU, EPU ile AYNI çizim kuralıyla
  (N kez stacklenmiş) gösterilmiş.
- **Durum:** Kesinleşti, N ayrı örnek.

### D4 — EPU'da log2(e) yaklasik 184/2^7 (Algoritma 2'nin 47274/2^15'i DEĞİL)
> **Özet:** Shao log2(e) için Alg. 2'de 47274/2^15, Fig. 7'de 184/2^7 veriyor (makalenin kendi içinde çelişki) → donanım şemasına sadık kalınıp 184/2^7 kullanıldı (makale metni + şekli). Durum: geçerli.
- **Ne:** log2(e) sabiti için iki farklı değer: Algoritma 2 metninde
  47274/2^15, Fig. 7'nin donanım bloğunda 184/2^7.
- **Neden:** Makalenin KENDİ İÇİNDE bir tutarsızlığı — iki değer
  farklı hassasiyette (184/128=1.4375 vs 47274/32768≈1.4426,
  gerçek değer ≈1.4427).
- **Durum:** Donanım şemasına (Fig.7) sadık kalındı, 184/2^7 kullanıldı
  `[PDF tam + PDF şekil]`.

### D5 — Son >>4 kaydırma + int8 kırpma (Shao'da çizilmemiş) — AÇIK, Shao'ya mail atıldı
> **Özet:** Fig. 7'de CLU'nun çıkışı int8'e indirilmeden (yaklaşık ±2048) çıkıyor; Shao CLU'nun yazılımla aynı sonucu verdiğini söylediği için bu adımın bir yerde olması gerekiyor → NITI'deki gibi sona 4 bit sağa kaydırma ve ±127'ye kırpma eklendi; Shao'ya soruldu, cevap gelmedi (makale metni, NITI kodu). Durum: açık.
- **Ne:** CLU çıkışının (e_i) son mux'tan sonra hâlâ ~12-bit (±2048
  civarı) olması, int8'e (-127..127) hiç indirgenmemesi.
- **Kanıt:** `[NITI GitHub]` son adım `StoShift(out_grad, 4)` + int8 clip
  var, ama Fig. 7'nin son mux'ından direkt e_i çıkıyor, ara blok yok.
  `[PDF tam]` Shao'nun metninde "CLU yazılımla aynı sonucu veriyor" cümlesi
  de bu adımın bir yerde olması gerektiğini destekliyor.
- **Durum:** EKLENDİ ama **HENÜZ KESİNLEŞMEDİ** — Shao'ya mail atıldı
  (hkshao@smail.nju.edu.cn), cevap bekleniyor. SRU'dan geçmediği `[PDF tam]`
  Fig.8 + metninden kesin (SRU yalnızca PE çıktıları için, bkz. D30).

### D6 — N (sınıf sayısı) = 10, sabit
> **Özet:** CLU'nun sınıf sayısı N, CIFAR-10 için 10 olarak sabitlendi; parametrik değil (varsayım). Durum: geçerli.
- **Ne:** CIFAR-10 için N=10, henüz parametrik değil. `[Varsayım]`

### D7 — Bölmede yuvarlama yok (truncate)
> **Özet:** Shao CLU'daki bölmenin yuvarlamasını yazmıyor → bölme kesmeyle (aşağı yuvarlama) yapılıyor (varsayım). Durum: geçerli.
- **Ne:** `(gi<<11)/sum1` bölme işleminin yuvarlama davranışı.
- **Neden:** Makalede bu bölme için ayrı bir yuvarlama şeması belirtilmiyor.
- **Durum:** `[Varsayım]`, düz bölme (aşağı yuvarlama) kullanıldı.

### D8 — Son kaydırmada stokastik değil, düz yuvarlama — AÇIK
> **Özet:** CLU'nun son 4 bitlik kaydırmasının yuvarlaması Shao'da yok; NITI burada gerçek rastgele sayılı stokastik yuvarlama kullanıyor → en yakına yuvarlama seçildi; arada stokastik seçenek denendi (D57), sonra yine en yakına dönüldü (D60). Durum: geçerli.
- **Ne:** D5'teki son >>4 kaydırmanın yuvarlama tipi.
- **Kanıt:** `[NITI GitHub]` `ti_loss.py` satır 35: `StoShift(out_grad.type(torch.int32), 4)`,
  ve `StoShift` (`ti_torch.py`) içinde `torch.randint(...)` ile **gerçek
  rastgele sayı** üretiliyor — Algoritma 1/3'teki deterministik, bit-tabanlı
  `PstoShift` DEĞİL. İkisi tamamen farklı mekanizma, karıştırılmamalı.
- **Kapatma seçenekleri (karar bekliyor):**
  - (a) En-yakına yuvarlama kalsın (şimdiki basitleştirme, uygulanan)
  - (b) Algoritma 1 (deterministik, `stochastic_round.v` ile aynı) kullanılsın
    — donanım dostu ama NITI'nin gerçek loss kodundan (StoShift) ayrı bir
    sapma olur
  - (c) Gerçek stokastik (LFSR tabanlı) yuvarlama — NITI'ye en sadık ama
    Python/RTL'in aynı LFSR'yi aynı tohumla kullanması gerekir (zor)
- **Durum:** (a) ile devam ediliyor. SRU'da Algoritma 1 ayrı bir yerde zaten
  var ama CLU'nun D8'ini otomatik çözmüyor (CLU çıkışı SRU'dan geçmiyor, D30).
- **Güncelleme (02.11):** Ömer (c)'yi seçti; ayrıntı ve hazır birim D57'de.
- **Güncelleme (03.11):** Ömer şimdilik (a)'ya döndü; bkz. D60.

### D9 — int8 aralığı simetrik: -127..127 (-128 değil)
> **Özet:** Shao int8 aralığını açıkça vermiyor → NITI'deki gibi simetrik −127..127 kabul edildi (NITI); ancak doymasız SRU (D59) −128 üretebilir, alt bloklar −128'i de doğru işler. Durum: geçerli.
- **Kanıt:** `[NITI GitHub]` NITI metni açıkça "±127" doyma ve "a_i<=127" diyor.
- **Durum:** Kesinleşti.

---

## PE (Processing Element) — 6 mod, tamamlandı

### Doğrulanan (varsayım değil): PE'nin temel yapısı
- **Kanıt:** `[PDF tam]` s.256: "nine multiply-accumulate units (MACs),
  several multiplexers, and a partial sum (Psum) FIFO queue". 9 MAC, 3x3
  dizilim. **Not:** Projenin erken bir aşamasında bu yanlışlıkla "3 MAC, 4
  mux, Psum regfile" olarak yazılmıştı — bu, SiPS 2020 öncül makalesinin
  (farklı makale, "A Reconfigurable DNN Training Accelerator on FPGA") PE
  tanımıyla karıştırılmasından kaynaklanıyordu. Düzeltildi.
- **Kanıt:** `[PDF tam]` s.255: "The computation results of the int8
  parameters are accumulated in int32 precision" — MAC'ın iç toplama/mux
  yolu 32-bit, varsayım değil.
- **Kanıt:** `[PDF tam]` 6 çalışma modu var (FP/BP/WG x stride1/2), "1x1 conv"
  modu Shao'da YOK (yine SiPS makalesiyle karışmıştı, düzeltildi).

### D10/D14 (PE-a1) — MAC mux'larının her modda ne seçtiği — ÇÖZÜLDÜ
> **Özet:** Shao Fig. 2'deki mux'ların her modda (FP/BP/WG, stride 1/2) neyi seçtiğini tek tek yazmıyor → şekillerden çıkarılan davranış iki bağımsız gerçeklemeyle (Python modeli ve Verilog) birebir doğrulandı (ölçüm). Durum: geçerli.
- **Ne:** Fig.2'deki mux/toplayıcıların FP/BP/WG x s1/s2'ye göre tam davranışı.
- **Kanıt:** Ömer Faruk'un `pe_golden.py` + `README_PE_GOLDEN.md`'si (6 modun
  tam mux/zincir davranışını) adjoint-özdeşlik testi (300 rastgele), dosya
  geri-okuma testi (1071 değer), mutasyon testi (8/8) ile çıkardı.
  **Çapraz doğrulama:** Egemen bu belgeyi hiç görmeden, yalnızca ham vektör
  dosyalarından (`pe_fp_s1.txt` vb.) RTL'i (`pe_chain3.v`, `pe_fp_s2.v`,
  `pe_bp_s2.v`, `pe_wg_s1.v`, `pe_wg_s2.v`) bağımsız yazdı — iki yöntem
  (yazılı spesifikasyon vs. ham veriden tersine mühendislik) **7 ayrı
  mimari iddiada birebir örtüştü** (psum giriş noktası, satır toplayıcının
  kombinasyonel olması, FP_S2'nin gecikme register'ı, BP_S2'nin A/B
  zincirleri ve çıkış formülü, WG'nin gecikme zinciri — tam liste için bkz.
  `README_PE_GOLDEN.md` Bölüm 3). RTL ayrıca Vivado'da 138/138 geçti.
- **Durum:** Kesinleşti. Kesinleşen davranış: psum yalnızca satır 0'ın zincir
  başına girer (D15); FP_S1=BP_S1 aynı donanım (yalnızca 180°-döndürülmüş
  ağırlık farklı, döndürme donanım dışında/ön-getirmede yapılıyor); FP_S2'de
  MAC2 çift akışın 1-çevrim-gecikmeli halini alıyor; BP_S2'de her satırda
  A(2 MAC)+B(1 MAC) ayrı zincir var; WG'de her MAC kendi akümülatöründe
  birikiyor, hata sinyali sütun başına 0/1/2 çevrim gecikmeli.

### D15 (PE-a2) — Satır başı mux'un girişleri — ÇÖZÜLDÜ
> **Özet:** Shao satır başlarındaki küçük mux'lara neyin bağlı olduğunu yazmıyor → kısmi toplam yalnız ilk satırın zincirine girer, diğer satırlarda 0 (şekillerden çıkarım, ölçümle doğrulandı). Durum: geçerli.
- **Ne:** Her satırın başındaki küçük mux'a ne bağlı.
- **Kanıt:** `pe_golden.py`: psum yalnızca satır 0'ın zincir başına girer;
  satır 1-2'de her zaman 0.
- **Durum:** Kesinleşti, RTL'e işlendi (`pe_chain3.v`, `pe_fp_s2.v`).

### D16 (PE-a3) — Mux kontrol zamanlaması, boşaltma (flush) çevrimleri
> **Özet:** Shao kontrol sinyallerinin zamanlamasını vermiyor → stride 2'de akışın sonuna bir ek boşaltma çevrimi gerektiği bulundu ve her modun gecikmesi sabitlendi (ölçüm). Durum: geçerli.
- **Ne:** Kontrol sinyallerinin ne zaman değiştiği, stride=2'de kaç ek
  çevrim gerektiği.
- **Kanıt:** `[Ölçüldü]` (`kontrol_pe.py`): stride=2 modellerinde (FP ve WG)
  1 ek boşaltma çevrimi gerekti, referans fonksiyonla eşleşmesi için.
- **Durum:** Davranış modeli doğrulandı ve RTL'e işlendi.
- **Not (03.11):** PE testbench'leri çıkışı 0–7 çevrimlik herhangi bir kaymada
  aradığı için gecikme testte sabitlenmiyordu. `[Ölçüldü]` Her modda sabit:
  FP s1, BP s1 ve FP s2'de kayma 2, BP s2'de 1 (bütün geçişlerde aynı).

### D12/D17 (PE-a4) — Psum FIFO queue derinliği/genişliği — AÇIK
> **Özet:** Shao Psum FIFO'nun derinliğini ve genişliğini vermiyor → bugünkü tasarımda FIFO her PE'nin içinde, kayıt başına 4 kısmi toplam (128 bit), derinlik 64; bu derinliğin yettiği ölçülerek gösterildi ama ayrıca karara bağlanmadı (bizim çıkarımımız, ölçüm). Durum: geçerli.
- **Ne:** Makalede hiç sayı verilmemiş.
- **Durum:** Açık. Şimdilik RTL'de gerçek bir FIFO yok, doğrudan port.
- **Not (03.11):** Tek PE (D43) ve D47'deki döngü sırasıyla test ağında en çok
  128 int32 gerekiyor.

### D13 — mac.v'nin `sel` kodlaması
> **Özet:** Tek MAC biriminin üç girişten hangisini seçeceğinin 2 bitlik kodlaması belirlendi; bugünkü PE'de bu seçim DSP bloğunun içinde yapılıyor (D105) (bizim tercihimiz). Durum: geçerli.
- **Ne:** `mac.v`'deki 2-bit `sel` (00=partial_sum, 01=passed_value,
  10=accumulated_value) kodlaması.
- **Durum:** Kesinleşti, D10/D14 çözümüyle tutarlı.

### D18 (PE-a5) — BP stride=2'de çıktı grubu - çekirdek alt kümesi eşlemesi
> **Özet:** BP stride 2'de dört çıktı grubunun çekirdeğin hangi satır/sütunlarını kullandığı ileri geçişteki dolguya bağlı; Shao dolguyu yazmıyor → eşleme matematiksel olarak türetildi ve doğrulandı (ölçüm). Durum: geçerli.
- **Ne:** Çift/tek satır-sütun grubu (4 grup) ile kullanılan çekirdek
  satır/sütun alt kümesi arasındaki ilişki, ileri geçişteki dolguya bağlı.
- **Kanıt:** `[Ölçüldü]` (`kontrol_pe.py`, adjoint testiyle): dolgu=0'da çift
  grup çekirdek satır/sütun {0,2}'yi, dolgu=1'de {1}'i kullanıyor. Shao
  dolguyu hiç yazmıyor; NITI'nin varsayılan conv dolgusu 1 `[NITI GitHub:
  ti_torch.py, TiConv2d]`.
- **Durum:** Matematiksel olarak doğrulandı, dolgu varsayımı (1) açık.
- **Not (03.11):** Dolgu 0 ve dolgu 1 sistem golden'da doğrulandı; bkz. D58.

### D19 (PE-a6) — BP s2'de hata satırı - PE satırı eşlemesi
> **Özet:** Fig. 4(b)'deki BP stride 2 için hata satırlarının PE satırlarına dağılımı metinde yok → şekilden okunan eşleme kullanıldı ve doğrulandı (şekil, ölçüm). Durum: geçerli.
- **Ne:** Fig.4(b)'deki satır-indis eşlemesi. `[PDF şekil]`, metinde yok.
- **Durum:** Açık, ön-getirme modülünün işi.
- **Not (03.11):** Eşleme sistem golden'ın komut yorumlayıcısında var ve
  doğrulandı; bkz. D58.

### D20 (PE-a7) — WG'de a/e satırlarının MAC'lere veriliş sırası
> **Özet:** Fig. 5'teki WG'de aktivasyon ve hata satırlarının MAC'lere sırası metinde yok → şekilden okunan sıra kullanıldı; sonucun doğru olduğu ölçüldü (şekil, ölçüm). Durum: geçerli.
- **Ne:** Fig.5'teki indis ataması. `[PDF şekil]`.
- **Durum:** Açık ama matematiksel sonuç `[Ölçüldü]` ile doğrulandı.

### D21 (PE-a8) — WG birikiminin int32'ye sığması, batch üst sınırı
> **Özet:** WG'de batch boyunca biriken toplamın int32'ye sığması için en kötü durumda batch 130 ile sınırlı olduğu hesaplandı; tasarım sonradan batch 256'ya çıktı ve gerçek verilerde taşma olmadığı ölçüldü (hesap, ölçüm). Durum: geçerli.
- **Kanıt:** `[Çıkarım+Ölçüldü]`: 512 kanallı FP'de en kötü durum
  74.322.432 < 2^31-1, güvenli. WG'de 32x32 haritada batch <= 130
  (127^2*32*32*B < 2^31-1 için B<=130).
- **Durum:** Üst sınır hesaplandı, kesin batch boyutu açık.

### D22 (PE-a9) — FC katmanlarının PE'ye eşlenmesi — AÇIK, düşük öncelik
> **Özet:** Shao FC katmanlarının PE dizisine nasıl eşlendiğini anlatmıyor → konu sonradan kapsam dışına çıktı: ağın sonu FC yerine stride 2 bir konvolüsyonla yapıldı (D101). Durum: değişti.
- **Ne:** Metinde yalnızca "diğer desenler çıktı-durağan" deniyor `[PDF tam]`.

### D23 (PE-a10) — İlk katmanda -128 girişi
> **Özet:** NITI ilk katmanın girişini −128..127 aralığına kırpıyor, diğer katmanlar simetrik −127..127 (D9) → PE'nin ilk katmanda −128'i de doğru işlemesi gerekiyor; test vektörlerine −128 eklendi (NITI kodu). Durum: geçerli.
- **Ne:** D9 ile bağlantılı: NITI'nin `TiFloatToInt8` fonksiyonu girişi
  -128..127'ye (asimetrik) kırpıyor `[NITI GitHub]`, CLU/PE içindeki
  değerler -127..127 simetrik (D9). İlk katman girişinde -128 görülebilir.
- **Öneri:** PE test vektörlerine -128 dahil edildi (CASE_LISTESI.txt).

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

### SRU-a1/a2/a3/a8 — RESMİ KARARLAR (Ömer Faruk'un sru_golden.py'si, 28.10.2026)

Bu dört karar, `sru_yuvarla.txt`/`sru_katman.txt` dosyalarının ilk satırındaki
**ayar kodu `1 1 0 1`** ile kayıtlı:

- **SRU-a1 (alt yarı aralığı): "shao"** — Algoritma 1 satır 6'nın KENDİ
  yazımı f[h,0] (h+1 bit). **Egemen'in PDF'ten tekrar doğrudan okuduğu
  transkripsiyon ile teyit edildi:** satır 6 harfiyen "if f[bp-1,bp/2] >
  f[bp/2,0]" — yani bu, NITI'nin "düzeltmesi" değil, **Shao'nun yazdığının
  birebir kendisi**. (NITI'nin kendi Algoritma 3'ü f[bp/2-1,0] yazıyor —
  Shao bunu NITI'den uyarlarken "-1"i düşürmüş olabilir, ama elimizdeki tek
  somut kanıt Shao'nun kendi metni, o yüzden literal okuma doğru öncelik.)
- **SRU-a3 (doyma): YOK** — ±127'ye kırpma yok, sonuç 8 bitte doğal olarak
  sarıyor (128 -> -128, iki tümleyen taşması). Algoritma 1 satır 9'da bitiyor,
  hiçbir kırpma adımı yok — bu da literal okuma. **Risk (makalenin kendi
  eksiği, bizim sapmamız değil):** NITI'nin gerçek kodu (`int8_clip`) kırpma
  yapıyor; Shao'nun algoritması muhtemelen bunu "örtük" sayıp atlamış. Sonuç:
  pozitif büyük bir değer yuvarlamayla işaret değiştirip NEGATİF çıkabiliyor
  (örn. 2040 -> LMS'te 128 -> 8 bitte -128). **Makaleye sadakat önceliği
  gereği düzeltilmedi, olduğu gibi gerçeklendi** — tez tartışmasında
  mutlaka gündeme gelmeli, muhtemelen Shao'ya ikinci bir soru.
  **Güncelleme (02.11):** Ömer ±127 doymaya çevirdi; bkz. D38 (ayar kodu artık
  `1 1 1 1`). **Güncelleme (03.11):** Yeniden doymasız, makaleye sadakat; bkz. D59.
- **SRU-a2 (tek bp):** "makale" (f'nin en alt biti atılır, bp-1 ile devam).
- **SRU-a8 (GMS kaydırma):** Delta = G - l (kaydırma miktarlarının farkı).

`stochastic_round.v` bu kararlara göre yazıldı, resmi 2297 satırlık
`sru_yuvarla.txt` ile **2297/2297** doğrulandı.

### D24 (SRU-a1 kanıt detayı)
> **Özet:** SRU yuvarlamasında (Alg. 1 satır 6) alt yarının bit aralığı Shao'da f[bp/2, 0], NITI'de f[bp/2 − 1, 0] → Shao'nun yazdığı harfiyen alındı; bunun yuvarlamayı biraz sıfıra doğru kaydırdığı ölçüldü (makale, ölçüm). Durum: geçerli.
- **Kanıt:** `[Ölçüldü]` (`kontrol_sru.py`): Shao'nun yazımı bp=2'de hiç
  yukarı yuvarlamıyor (oran 0.000); NITI aralığıyla oran 0.249. bp=8'de
  ort. hata Shao-yazımı -0.28 LSB, NITI aralığı -0.03 LSB.

### D25 (SRU-a2 kanıt detayı)
> **Özet:** Kaydırma miktarı bp tek sayı olduğunda Shao'nun yazdığı yöntem (en alt bit atılıp bp − 1 ile devam) kullanıldı; NITI'nin kodundan farklı sonuç verdiği ölçüldü (makale, ölçüm). Durum: geçerli.
- **Kanıt:** `[Ölçüldü]`: örneklerin %26-50'si NITI koduyla farklı sonuç
  veriyor (bp=1'de en kötü).

### D26 (SRU-a3 kanıt detayı)
> **Özet:** Yuvarlama sonucu 128'e ulaşırsa ne olacağı Shao'da yok; Alg. 1'de kırpma adımı yok → sonuç 8 bitte sarılır (+128 → −128); arada ±127'ye doyurma denendi (D38), makaleye sadakat için geri dönüldü (D59) (makale, ölçüm). Durum: geçerli.
- **Kanıt:** `[Ölçüldü]`: rastgele 200.000 değerin ~%0.3-0.8'inde klipsiz
  sonuç 128 çıkıyor.
- **Not (02.11):** Karar ±127 doymaya çevrildi; bkz. D38.
- **Not (03.11):** Geri alındı, doyma yok; bkz. D59.

### D27 (SRU-a4) — bp = max(0, B-7)
> **Özet:** SRU'nun kaydırma miktarı bp = max(0, B − 7): en büyük değerin bit sayısı 7'yi aşıyorsa fazlası kadar sağa kaydırılır (Shao ve NITI). Durum: geçerli.
- **Kanıt:** `[NITI GitHub + makale]` "If b=B(V)>7, shifted right by b-7".

### D28 (SRU-a5) — B(V) tanımı: bit_length(), ceil(log2) DEĞİL
> **Özet:** Shao "en büyük etkin bit genişliği" diyor ama formül vermiyor → NITI makalesindeki tanım alındı: değeri temsil etmek için gereken en az bit sayısı (NITI'nin kodundaki log2 hesabından yalnız 2'nin tam kuvvetlerinde ayrışır) (NITI makalesi, ölçüm). Durum: geçerli.
- **Ne:** Makale "en büyük değeri temsil etmek için gereken en az bit"
  diyor; bu `bit_length()` demek, NITI kodunun `ceil(log2(max))`'ı değil.
  **Düzeltme:** Bu tanım Shao'dan değil **NITI makalesinden** geliyor
  (Bölüm 3.2, s.3253) — Shao kendi formül vermiyor, yalnızca "en büyük
  etkin bit genişliği" diyor.
- **Kanıt:** `[Ölçüldü]`: yalnızca 2'nin tam kuvvetlerinde ayrışıyor.
- **Durum:** Kesinleşti, `bit_length32.v` ile RTL'e işlendi, resmi 154
  değerlik `sru_bm.txt` ile **154/154** doğrulandı.

### D29 (SRU-a6) — Maksimum = mutlak değerlerin maksimumu
> **Özet:** Grubun "en büyük değeri" mutlak değerlerin en büyüğü olarak alındı; NITI'nin kodu da böyle (NITI kodu). Durum: geçerli.
- **Kanıt:** `[NITI GitHub]` `torch.max(torch.abs(input))`.

### D30 (SRU-a7) — "Grup" tanımı — KISMEN ÇÖZÜLDÜ (mimari kararla)
> **Özet:** Shao LMS'in çalıştığı "grup"u "katman çıktısının bir parçası" diye tanımlıyor, boyunu vermiyor; Fig. 8'de her PE satırının sonunda bir SRU var → grup bir PE satırının ürettiği değerler olarak alındı; tek PE'li sistemde grup tamponu büyütüldü (D63), 16×16 dizide tanım daraltıldı (D76) (makale, şekil, bizim çıkarımımız). Durum: geçerli.
- **Ne:** LMS'in üzerinde çalıştığı "grup"un tanımı.
- **Kanıt:** `[PDF tam: III-B]` "PEs finish their computation and produce a
  group of int32 output data, which is part of the full-layer outputs".
  Fig.8'de SRU her PE satırının sonunda bir tane (16 satır = 16 SRU).
- **Mimari karar (`sru_array.v`):** Bir "grup" = bir PE satırının bir
  geçişte ürettikleri; 16 satır = 16 paralel SRU kanalı (`sru_channel.v`),
  hepsi **TEK bir paylaşılan G**'yi kullanıyor (`global_max_reducer16.v`,
  Fig.6'nın "global maximum value of ALL outputs" ifadesiyle tutarlı — her
  satırın kendi G'si DEĞİL). `[Çıkarım]` — 16 satırın "lockstep" (aynı
  cevrimde aynı grup indeksi) çalıştığı varsayıldı, makale bunu açıkça
  yazmıyor, sistolik dizinin doğal çalışma şeklinden çıkarım.
- **Hâlâ açık:** MAX_GROUPS=16 sınırı (bir katmandaki maksimum geçiş
  sayısı) `[Varsayım]`, doğrudan metinden gelmiyor.
- **03.11:** Entegrasyon kopyasında 64; bkz. D63.
- **Not (03.11):** Tek PE ile (D43) bir işte 56–60 grup oluşuyor; MAX_GROUPS ≥ 64
  ve 7 bitlik sayaçlar gerekiyor.

### D31 (SRU-a8 kanıt detayı) — Delta=(G-l), B(M)-B(Mg) DEĞİL
> **Özet:** GMS'teki ek kaydırma Δ, iki aşamanın kaydırma miktarlarının farkı (G − ℓ) olarak alındı; bit sayılarının farkıyla hesaplamanın küçük gruplarda yanlış sonuç verdiği ölçüldü (ölçüm). Durum: geçerli.
- **Kanıt:** `[Ölçüldü]`: B(M)-B(Mg) okuması küçük gruplarda (B<7) yanlış
  sonuç veriyor.

### D32 (SRU-a9) — Ölçek üssü güncellemesi: s_çıkış = s_giriş + G
> **Özet:** SRU'dan çıkan değerin ölçek üssü, girişin üssüne yapılan toplam kaydırma (G) eklenerek güncellenir (NITI Alg. 2). Durum: geçerli.
- **Kanıt:** `[NITI GitHub + makale]` Alg.2 satır 1: "sq <- sq32 + bp".

### D33 (SRU-a10) — a ve e için yuvarlama tipi Algoritma 1
> **Özet:** NITI aktivasyon ve hata için düz yuvarlama, gradyan için Alg. 1 kullanıyor; Shao hepsi için Alg. 1 anlatıyor → donanımda a ve e için de Alg. 1 kullanıldı (makale). Training deneylerinde düz yuvarlama yalnız bir teşhis ayarı olarak denendi. Durum: geçerli.
- **Kanıt:** `[NITI GitHub]` NITI'nin varsayılanı aktivasyon/hata için
  `RoundShift`, yalnızca ağırlık gradyanı için `PstoShift` — ama Shao'ya
  sadık kalınarak a ve e için de Algoritma 1 kullanıldı.

### D34 (SRU-a11) — İki aşamalı != tek aşamalı (beklenen fark, hata değil)
> **Özet:** İki aşamalı ölçekleme (LMS + GMS), bütün katmanı tek seferde ölçeklemekten bazı değerlerde 1 LSB farklı sonuç verir; bu yöntemin doğal sonucu, hata değil (ölçüm). Durum: bilgi.
- **Kanıt:** `[Ölçüldü, sentetik]`: farklı ölçekli gruplarda değerlerin
  %7-26'sı 1 LSB farklı (daha fazla değil).

### D35 (SRU-a12) — WG çıktıları (g) SRU'dan geçiyor mu? — AÇIK
> **Özet:** Shao WG çıkışlarının (ağırlık gradyanları) SRU'dan hangi hedef genişlikle geçtiğini yazmıyor; NITI m_u bit kullanıyor → soru D40 ile kapandı: gradyan SRU'dan m_u bit hedefle geçer. Durum: değişti.
- **Ne:** NITI, g'yi b-m_u ile kaydırıyor (m_u=1-5 bit, deneysel); Shao
  m_u'dan hiç bahsetmiyor, PE dizisinin TÜM çıktıları SRU'dan geçiyor gibi
  anlatılıyor `[PDF tam: III-D]`.
- **Öneri:** Hedef genişlik parametrize edilsin; Shao'ya sadık kalmak
  isteniyorsa muhtemelen hep 7.
- **Güncelleme (31.10):** Kapandı; bkz. D40 (hedef m_u).

### D36 (SRU-a13) — Max Regs. yalnızca B saklıyor (32-bit değil)
> **Özet:** SRU'nun ortak üssü (G) için bütün değeri değil yalnız en büyük bit genişliğini (B, 6 bit) saklamak yeter, çünkü en büyük değerin B'si B'lerin en büyüğüdür (bizim çıkarımımız). Durum: geçerli.
- **Kanıt:** `[Çıkarım]` B monoton olduğundan B(max)=max(B); `global_max_b.v`
  ve `global_max_reducer16.v` bu şekilde (6-bit) yazıldı, RTL'e işlendi.
- **Not (03.11):** Ömer bu yapıyı onayladı ("Egemen'inkine uygun gidelim");
  FSM tarafı için bkz. D49.

### D37 (SRU-a14) — Küçük Delta'da Algoritma 1 neredeyse kesme gibi davranıyor
> **Özet:** Ek kaydırma Δ 1 ya da 2 olduğunda Alg. 1 neredeyse kesme gibi davranır (yukarı yuvarlama çok seyrek); bu yöntemin özelliği, kodlama hatası değil (ölçüm). Durum: bilgi.
- **Not:** Kodlama hatası değil, yöntemin doğal özelliği.

---

## Ömer tarafı ve sistem kararları (02–03.11.2026)

Bu bölüm, Ömer'in ayrı tuttuğu karar dosyasındaki maddelerin bu dosyaya
birleştirilmiş hâlidir. O dosyada geçici olarak D29–D54 numaraları
kullanılmıştı; buradaki numaralarla çakıştığı için yeniden numaralandı.
Yukarıda zaten bulunan SRU kararları tekrar yazılmadı.

| Ömer'in dosyasındaki geçici no | Bu dosyada |
|---|---|
| D28 | D28 (aynı madde) |
| D29 (SRU-a1) | Zaten var: SRU-a1 resmi kararı + D24 |
| D30 (SRU-a2) | Zaten var: SRU-a2 resmi kararı + D25 |
| D32 (SRU-a4) | Zaten var: D27 (hedef m_u için bkz. D40) |
| D33 (SRU-a6) | Zaten var: D29 |
| D34 (SRU-a7) | Zaten var: D30 |
| D35 (SRU-a8) | Zaten var: SRU-a8 resmi kararı + D31 |
| D36 (SRU-a9) | Zaten var: D32 (s_giriş = s_a + s_w) |
| D31 (SRU-a3, ±127 doyma) | D38 |
| D37–D44 (K1, K2a, K2b, K3, K4+K5, K6a, K6b, K7) | D39–D46 |
| D45–D54 (T1, T2, T4, T5, T6, T7, T8, T10, T11, T12) | D47–D56 |
| D8'in 02.11 güncellemesi | D57 |
| — | D58 (yeni) |

Ayrıntılı tasarım: Adım 4 tasarım belgesi `rtl/sistem/TASARIM_FSM.md` (T maddeleri, Bölüm 9).

### D38 — SRU-a3 değişti: 128'e ulaşan sonuç ±127'ye doyurulur
> **Özet:** Yuvarlama sonucu 128'e ulaşınca pozitif bir değerin −128'e sarılıp işaret değiştirmesini önlemek için ±127'ye doyurma denendi (NITI'nin kırpması gibi); makaleye sadakat için 03.11'de geri alındı (D59). Durum: değişti.
- **03.11: GERİ ALINDI**, bkz. D59. Aşağıdaki kanıt ve ölçümler kayıt için duruyor.
- **Ne:** Alg. 1'in yukarı yuvarlamasından sonra |q| = 128 olursa sonuç ±127'ye
  kırpılır: +128 → 127, −128 → −127.
- **Neden:** Doyma yokken pozitif bir değer −128'e sarılıp işaret değiştiriyor;
  taşan değerlerin %98–100'ü grubun en büyük değeri `[Ölçüldü]`.
- **Kanıt:**
  - `[PDF tam]` Shao Alg. 1 (s. 256) taşma adımı içermiyor ama çıkışı
    "rounded 8-bit integer" olarak tanımlıyor; +128 8 bite sığmadığı için bu
    durum metinde tanımsız.
  - `[NITI GitHub]` `ti_torch.py` 23–72: RoundShift, StoShift ve PstoShift
    sonucu `int8_clip` ile ±127'ye kırpıyor.
  - D9: int8 aralığı −127..127.
  - `[Ölçüldü]` Sistem golden, ağ başına 200 rastgele eğitim adımı: aktivasyon
    sapması %10'u aşan adımlar doyma yokken %7 (ag1) ve %18,5 (ag2), doymayla
    hiç yok. En kötü sapma %147 ve %183'ten %6,9 ve %7,0'a iniyor.
- **Donanım:** İşaret uygulanmadan önce `q[6:0] | {7{q[7]}}`; q en fazla 128
  olabildiği için min(q, 127) ile aynı.
- **Durum:** Ömer, 02.11: "şuanlık öyle yapalım ileride değiştiririz". Vektör
  ayar kodu `1 1 1 1`. `stochastic_round.v` için 4 satırlık düzeltme önerisi hazır;
  yeni vektörlerle bütün SRU testleri geçiyor. Egemen'in onayı bekleniyor.
  - **Not:** Yukarıdaki "SRU-a3: YOK" kaydı, Claude'un 28.10'da Ömer'in
    "Doyurma" cevabını "doyurma yapma" diye okumasından çıktı. Bu karar,
    Egemen'in "makaleye sadakat" gerekçesiyle çelişiyor; ekip olarak
    netleştirilmeli.

### D39 — Pooling birimi şimdilik yok (K1)
> **Özet:** Pooling birimi gerçeklenmedi, çünkü Shao'nun eğittiği VGG16 benzeri ağda max-pooling yerine stride 2 konvolüsyon kullanılıyor (makale, IV). Durum: geçerli.
- **Kanıt:** `[PDF tam]` Shao IV (s. 258): eğittikleri VGG16 benzeri ağda
  max-pooling yerine stride 2 conv kullanılıyor.
- **Durum:** Ömer, 31.10. Gerekirse sonra eklenir.

### D40 — Gradyan (g) SRU'dan m_u hedefiyle geçer (K2a) — D35'i kapatır
> **Özet:** Shao m_u'dan söz etmiyor; NITI ağırlık gradyanını en çok m_u bitlik bir güncellemeye indiriyor → gradyan SRU'dan 7 yerine m_u bit hedefle geçer; bu, ayrı bir öğrenme oranı olmadan adım büyüklüğünü belirler (NITI makalesi ve kodu). Durum: geçerli.
- **Kanıt:** Shao m_u'dan bahsetmiyor. `[NITI GitHub + makale]` NITI Alg. 1
  satır 13 ve §3.3: g, b − m_u kadar kaydırılır; m_u takvimi 5 → 4 → 3.
- **Durum:** Ömer, 31.10. Bu yolda taşma olamaz (m_u ≤ 6).
- **Gerektirdiği RTL değişikliği:** SRU'da sabit 7 yerine hedef girişi
  (`lms_group16.v`, `global_max_b.v`, `global_max_reducer16.v`).
- **03.11:** Ömer "aynen koruyalım" dedi; RTL'i D61.

### D41 — w − g taşarsa ±127'ye doyurulur (K2b)
> **Özet:** Shao ağırlık güncellemesinin taşmasını yazmıyor → w − g sonucu ±127'ye doyurulur; NITI'nin kodu da böyle, sarma ağırlığın işaretini çevirirdi (NITI kodu). Durum: geçerli.
- **Kanıt:** `[NITI GitHub]` `ti_torch.py` 21 (`weight_update`) ve 71–72
  (`int8_clip`); D9.
- **Durum:** Ömer, 31.10. `wu_unit.v` ile RTL'e işlendi, Vivado'da 65.536/65.536.

### D42 — GMS bütün tüketicilerden önce uygulanır (K3)
> **Özet:** Shao GMS'i yalnız PE'ye giden yolda anlatıyor → GMS ağırlık güncellemeden ve CLU'dan önce de uygulanır, çünkü CLU son katmanın değerlerini tek bir ölçek üssüyle alıyor ve farklı ölçekte kalan gruplar tek üsle ifade edilemez (makale III-B/C/D'den çıkarım). Durum: geçerli.
- **Ne:** GMS, PE'ye giden yolun yanı sıra ağırlık güncellemeden ve CLU'dan önce
  de uygulanır.
- **Kanıt:** `[PDF tam: III-B, III-C, III-D]` III-C: CLU son katman
  aktivasyonlarını tek bir s_a ile alıyor; farklı ölçekte kalan gruplar tek üsle
  ifade edilemez. III-B: birlikte işlenen değerler aynı maksimumla
  ölçeklenmeli. III-D (s. 258): "The outputs of PE array are scaled and rounded
  by SRU before transmitted to the output buffer." GMS'in ağırlık güncelleme ve
  CLU yolundaki yeri metinde açıkça yazmıyor; sonuç bu cümlelerden çıkarım.
- **Durum:** Claude, Ömer'in "Shao'ya en uygun olanı seç" talimatıyla, 31.10.

### D43 — Test ağı: 1 PE; son katman 3×3 conv = FC eşdeğeri (K4 + K5)
> **Özet:** İlk tam sistem (Adım 4) 16×16 dizi yerine tek PE ile kuruldu, son katman FC yerine 3×3 konvolüsyon; bütün akışı küçük ölçekte doğrulamak içindi (bizim tercihimiz). Güncel 16×16 sistemde karşılığı D72–D93. Durum: Adım 4.
- **Ne:** 16×16 dizi yerine tek PE; dizinin satırları zamanla taklit edilir. Son
  katman 3×3 girişte dolgusuz 3×3 conv (36 girişli FC eşdeğeri); çıkışı CLU'ya
  (N = 10) gider.
- **Sonuçları:**
  - Bir işte 56–60 grup oluşur; D30'daki MAX_GROUPS = 16 yetmez, ≥ 64 gerekir.
  - Psum FIFO B kat büyür (D47).
- **Durum:** Ömer, Adım 4.

### D44 — GMS + ReLU bir kopyalama geçişinde, sonuç aktivasyon deposuna yazılır (K6a)
> **Özet:** Tek PE'li sistemde GMS ve ReLU ayrı bir kopyalama geçişinde yapılıyordu; bu, Shao Fig. 6'daki "GMS tampondan PE'ye giderken" yapısından sapıyordu → 16×16 sistemde Fig. 6'ya dönüldü (D78). Durum: değişti.
- **Not:** Shao Fig. 6'da GMS, tampondan PE'ye giden yolda anında yapılıyor; bu
  karar ondan sapıyor. Egemen'in SRU'sunda GMS çıkışı akış hâlinde geldiği için
  bu geçiş, akışın ReLU'dan geçip depoya yazılmasına dönüşüyor.
- **Durum:** Ömer, Adım 4.

### D45 — Ağırlık güncelleme tampona doğrudan yazar; GMS + w − g + yazma tek geçişte (K6b, T9)
> **Özet:** Güncellenen ağırlığın nereye yazılacağı belirlendi: ağırlık güncellemesi tek geçişte GMS, w − g ve tampona geri yazmayı yapar (bizim tercihimiz). Durum: geçerli.
- **Durum:** Ömer, Adım 4.

### D46 — Faz sırası: BP eski ağırlıkla, sonra WG, sonra WU; 1. katmanda BP yok (K7, T3)
> **Özet:** Shao bir training adımındaki işlerin sırasını yazmıyor → NITI'nin sırası alındı: BP eski ağırlıklarla, sonra WG, sonra ağırlık güncellemesi; ilk katmanda BP yok (NITI kodu). Durum: geçerli.
- **Kanıt:** Shao iş sırasını yazmıyor; `[NITI GitHub]` NITI'nin kod sırası.
- **Durum:** Kesinleşti.

### D47 — Döngü sırası: örnek döngüsü kanal çiftinin içinde (T1)
> **Özet:** Tek PE'li sistemde döngü sırası Shao'nun "ağırlıklar kanal bitene kadar sabit" kuralına göre seçildi: FP çıkış kanalı → giriş kanalı → örnek → satır, BP giriş kanalı → çıkış kanalı → örnek → satır, WG FP gibi; bedeli kısmi toplam kuyruğunun 128 değere büyümesi (makale III-A, III-D). 16×16 sistemde döngü sırası D85 ve D94'te. Durum: Adım 4.
- **Ne:** FP o→c→b→r, BP c→o→b→p, WG o→c→b→r.
- **Kanıt:** `[PDF tam]` III-D (s. 258): girişler batch ya da satır boyunca PE
  satırlarına, ağırlıklar çıkış kanalı boyunca sütunlara açılır. III-A-1:
  ağırlıklar kanal bitene kadar sabit.
- **Bedel:** Tek PE ile (D43) Psum FIFO test ağında 64'ten 128 int32'ye çıkıyor
  (bkz. D12/D17).
- **Durum:** Ömer, 02.11.

### D48 — Bir katman, sonrakine geçmeden batch'in bütün örnekleri için bitirilir (T2)
> **Özet:** Bir katman, sonrakine geçmeden batch'in bütün örnekleri için bitirilir; katman başına tek ölçek üssü bunu gerektirir (makale III-D, NITI). Durum: geçerli.
- **Kanıt:** `[PDF tam]` III-D + `[NITI GitHub]` katman başına tek ölçek üssü.
- **Durum:** Kesinleşti.

### D49 — Max Regs SRU'nun içinde; FSM G'yi SRU'dan alır (T4)
> **Özet:** Tek PE'li sistemde SRU'nun yerel maksimumları ve ortak üssü SRU'nun kendi tamponunda tutuluyor, denetleyici ortak üssü SRU'dan alıyordu (bizim tercihimiz). 16×16 sistemde yerel kaydırma her verinin yanında tamponda, ortak üs bölge register'ında (D81, D83). Durum: Adım 4.
- **Ne:** D36'daki yapı (6 bitlik B'nin yürüyen maksimumu, grup başına ℓ SRU
  tamponunda) aynen kullanılır. FSM'deki ayrı `maks_reg` bloğu entegrasyonda
  çıkarılır.
- **Durum:** Ömer, 03.11 ("Egemen'inkine uygun gidelim"). 02.11'de onaylanan ayrı
  blok ve 32 bitlik maksimum önerisi bununla geri alındı.

### D50 — Tek komut, tek "bitti"; boru hattı yok; komutlar arası en az 1 çevrim boşluk (T5)
> **Özet:** Shao denetleyicinin bloklarla nasıl konuştuğunu tanımlamıyor → komutlar tek tek verilir, her komut bitince "bitti" döner, boru hattı yok (bizim çıkarımımız). Bedeli düşük başarım (D108). Durum: geçerli.
- **Durum:** `[Çıkarım]` İki kaynak da kontrol arayüzünü tanımlamıyor. Hangi
  bloğun "bitti" vereceği 4.0 arayüz sözleşmesinde belirlenecek.

### D51 — BP stride 2'de tamamen kırpılacak geçişler atlanır: ⌈(H + p)/2⌉ geçiş (T6)
> **Özet:** BP stride 2'de tamamen dolguya düşecek geçişler hiç yapılmaz; Shao'nun amacı stride 2'de boşa giden işlemleri ayıklamak (makale I, III-A). Durum: geçerli.
- **Kanıt:** `[PDF tam]` Shao'nun amacı stride 2'de boşa giden (dummy)
  işlemleri ayıklamak (I, III-A, V). Geçişin kendisi metinde yok.
- **Durum:** Kesinleşti.

### D52 — Dolguya düşen BP stride 2 çıktıları SRU grubuna girmez, yazılmaz (T7)
> **Özet:** BP stride 2'de dolguya düşen çıktılar SRU grubuna girmez ve yazılmaz, çünkü var olmayan değerler grubun en büyük değerini belirlememeli (makale III-B'den çıkarım). Durum: geçerli.
- **Kanıt:** `[PDF tam]` III-B: grup, PE çıktılarının bir parçası; var olmayan
  değerler yerel maksimumu belirlememeli.
- **Durum:** Kesinleşti.

### D53 — ReLU ile GMS'in sırası sonucu değiştirmez (T8)
> **Özet:** ReLU'yu GMS'ten önce ya da sonra uygulamanın sonucu değiştirmediği bütün durumlar denenerek gösterildi; bu, ReLU'nun LMS çıkışında uygulanmasına izin verir (ölçüm). Durum: geçerli.
- **Kanıt:** `[Ölçüldü]` Bütün int8 değerleri × 0..31 kaydırma × maskenin işaret
  sınıfları (49.152 durum) ve sistem düzeyinde bit bit aynı.
- **Durum:** Egemen'in SRU'suyla (D49) sıra fiilen "önce GMS, sonra ReLU".

### D54 — Katman tablosu FSM'e giriş portlarından gelir (T10)
> **Özet:** Katmanların boyutları (kanal, harita, stride, dolgu) denetleyiciye giriş portlarından verilir (bizim tercihimiz). Durum: geçerli.
- **Durum:** `[Çıkarım]` Testbench dosyadan sürüyor; entegrasyonda bir
  yapılandırma register'ı sürecek.

### D55 — Sistem golden modelinde CLU bir yer tutucu fonksiyonla hesaplanır (T11)
> **Özet:** Sistem düzeyindeki referans modelde CLU, gerçek CLU ile bit bit aynı sonucu veren basit bir fonksiyonla hesaplanır; bugün en yakına yuvarlamayla (D60) (ölçüm). Durum: geçerli.
- **Kanıt:** `[Ölçüldü]` D8 = (a) iken yer tutucu, Egemen'in `golden_model.py`'si
  ve `clu_top.v`'siyle 1500 rastgele vektörde (EPU ve TEU dalları) bit bit aynı.
- **Durum:** D57 (c) yer tutucuda uygulandı; D5 hâlâ açık.

### D56 — İŞ_BAŞLA komutu (T12)
> **Özet:** Her işin başında bir İŞ_BAŞLA komutu tamponları sıfırlar ve SRU'nun hedef genişliğini (7 ya da m_u) ayarlar (bizim tercihimiz). Durum: geçerli.
- **Ne:** Her PE işinden önce gelir; tamponları sıfırlar, SRU'nun `rst`'ünü ve
  hedef genişliğini (7 ya da m_u, D40) sürer.
- **Durum:** `[Çıkarım]` Ömer, 02.11.

### D57 — D8 kararı: CLU'nun son >>4'ü LFSR'li stokastik yuvarlanır (seçenek c)
> **Özet:** CLU'nun son 4 bitlik kaydırması için NITI'deki gibi stokastik yuvarlama seçildi; rastgele sayı için kanal başına bir LFSR (NITI kodu, üreteç bizim tercihimiz). 03.11'de en yakına yuvarlamaya dönüldü (D60); birim hazır bekliyor. Durum: değişti.
- **03.11: ASKIDA**, şimdilik (a); bkz. D60. Birim hazır duruyor.
- **Kanıt:** `[NITI GitHub]` `ti_loss.py` 35 `StoShift(out_grad, 4)`;
  `ti_torch.py` 33–46. NITI'nin ortamı PyTorch 1.7 (Dockerfile); bu sürümde `//`
  sıfıra doğru kestiği için yuvarlama işaret-büyüklükle yapılıyor: q = |x| >> 4,
  f = |x| mod 16, f > r ise q + 1, ardından ±127.
- **LFSR (alternatif, iki kaynakta da yok):**
  - 16 bit Fibonacci, x^16 + x^14 + x^13 + x^11 + 1 (periyot 65535)
  - r = alt 4 bit; kullanım başına 4 adım ilerler
  - kanal başına ayrı LFSR (D3); tohumlar i · 6553 adım aralıklı
- **D8'deki "zor" notu çözüldü:** `[Ölçüldü]` Python modeli ile `stok_yuvarla.v`
  40.960/40.960 bit bit aynı (Icarus ve Vivado). Aynı r verildiğinde NITI
  StoShift ile 80.001 × 16 durumda birebir aynı.
- **Durum:** Ömer, 02.11. Birim hazır (`rtl/clu_yuvarlama/`, `models/clu_yuvarlama/`). Egemen'in `clu_top.v`'si
  hâlâ (a); son aşamaya bağlanması bekliyor.

### D58 — BP stride 2 akışları ve dolgu: ön-getirme golden'ı doğrulandı (D18, D19, D20 için)
> **Özet:** BP stride 2'nin akışları ve dolgu davranışı, ön-getirmenin referans modelinde iki dolgu değeriyle doğrulandı; D18–D20'deki eşlemelerin sistem içinde de doğru olduğunu gösterir (ölçüm). Durum: bilgi.
- **Kanıt:** `[Ölçüldü]` Sistem golden'ın komut yorumlayıcısı ön-getirme
  mantığını (dolgu, çift/tek ayırma, BP s2 satır akışları, şerit yerleşimi ve
  kırpma) içeriyor. Katman fonksiyonlarıyla bit bit aynı çıkıyor: dolgu 0 (ag1,
  2. katman) ve dolgu 1 (ag2, 2. katman).
- **Durum:** Ön-getirme modülünün RTL'i için golden olarak kullanılacak.

---

## Adım 3 kararları (03.11.2026)

### D59 — SRU-a3 yeniden: doyma yok (D38 geri alındı)
> **Özet:** Shao'nun Alg. 1'inde kırpma adımı yok → yuvarlama 128 üretirse sonuç kırpılmaz, 8 bitte sarılır (+128 → −128); makaleye sadakat için D38'deki doyurma geri alındı. Bedeli: test ağlarında training adımlarının %7–18,5'inde aktivasyonların %10'dan fazla saptığı ölçüldü (makale, ölçüm). Durum: geçerli.
- **Ne:** Alg. 1'in yukarı yuvarlaması 128 üretirse sonuç kırpılmaz, 8 bitte sarılır
  (+128 → −128). 28.10'daki "SRU-a3: YOK" kaydının davranışı.
- **Neden:** Ömer, 03.11: "makaleye sadık kalıp doymasız yapalım, en kötü sonra yine
  buraya döneriz". `[PDF tam]` Alg. 1'de (s. 256) kırpma adımı yok.
- **Bilinen bedeli (D38'deki ölçümler geçerli):** `[Ölçüldü]` ag1'de bu adımdaki tek
  taşma, 1. katmanın float'a göre en büyük sapmasını %1,3'ten %40'a çıkarıyor
  (Adım 4 sistem golden'ının OKUNUR.txt'si); 200 rastgele adımda sapması %10'u aşan adımlar %7 (ag1) ve
  %18,5 (ag2), doymayla hiç yok. Tez tartışmasında yer almalı.
- **D9 ile çelişki:** D9 "−127..127, −128 yok" diyor; doymasız SRU −128 üretebilir.
  `[Ölçüldü]` Alt bloklar −128'i doğru işliyor: PE (D23, vektörlerde var), ReLU ve WU
  (bütün 256 değer), Egemen'in CLU'su (a'da −128 olan 400 yeni vektörün hepsi
  golden'la aynı, 03.11).
- **Durum:** `sru_golden.py`'de `DOYMA = False`, ayar kodu `1 1 0 1`. Üretilen vektörler
  Egemen'in repodaki 28.10 vektörleriyle birebir aynı. Egemen'in `stochastic_round.v`'si
  değişmeden kullanılıyor. ±127'ye dönmek gerekirse: golden'da tek bayrak, RTL'de hazır
  4 satır (D38'deki `q[6:0] | {7{q[7]}}`).

### D60 — D8: şimdilik (a), en yakına yuvarlama (D57 askıda)
> **Özet:** CLU'nun son 4 bitlik kaydırması en yakına yuvarlanır; NITI stokastik yuvarlamanın 1000 sınıflı veri kümelerinde gerekli olduğunu söylüyor, bizim ağımız 10 sınıflı (NITI makalesi, bizim tercihimiz; farkın etkisi ölçülmedi). Durum: geçerli.
- **Ne:** CLU'nun son >>4'ü `(e + 8) >> 4` ile en yakına yuvarlanır (Egemen'in
  `clu_top.v`'si ve `golden_model.py`'si böyle).
- **Neden:** Ömer, 03.11. `[PDF tam: NITI §3.5, s. 3255]` "For a dataset with 1000
  classes like ImageNet, stochastic rounding is necessary to avoid round bias in e_i."
  Bizim ağlar 10 sınıflı; farkın etkisi ölçülmedi.
- **Durum:** `rtl/clu_yuvarlama/` (D57) hazır ama kullanılmıyor. Sistem golden'ındaki CLU yer
  tutucusu Adım 4'e geçerken (a)'ya döndürülecek; (a) hâli Egemen'in golden modeliyle
  1940 vektörde birebir aynı `[Ölçüldü]`.

### D61 — SRU'ya hedef girişi (D40'ın RTL'i)
> **Özet:** D40'ın donanım karşılığı: SRU'daki sabit 7 yerine bir hedef girişi eklendi; aktivasyon ve hata için 7, gradyan için m_u (bizim tasarımımız). Durum: geçerli.
- **Ne:** `lms_group16.v`, `global_max_b.v` ve `global_max_reducer16.v`'deki sabit 7
  yerine 3 bitlik `hedef` girişi; `sru_top.v`, `sru_channel.v` ve `sru_array.v` bunu
  aşağı iletir. a ve e için 7, g için m_u. Değer 1..7 olmalı ve bir iş boyunca sabit
  kalmalı (D56: İŞ_BAŞLA sürer).
- **Neden:** D40 (Ömer, 03.11: "aynen koruyalım").
- **Nasıl:** Egemen'in dosyalarının kopyası `rtl/sru_hedefli/` (modül adları aynı olduğu için `rtl/sru` ile
  aynı Vivado projesine eklenmemeli); başka satır değişmedi,
  her dosyanın başında değişiklik notu var. Asılları değişmedi; repoya Egemen'in onayıyla
  girer.
- **Kanıt:** `[Ölçüldü]`
  - Egemen'in bütün SRU testleri (hedef = 7 bağlanarak) aynen geçiyor: 154, 2297, 52,
    12, 52, 12.
  - Yeni `tb_sru_gradyan`: `wu_katman.txt`'nin 16 case'i (m_u 1..5), SRU + `wu_unit`,
    1865/1865.
  - Bilerek sokulan 4 hatanın 4'ü yakalandı.

### D62 — CLU'nun "hazır" sinyali: sabit gecikme, Egemen'in koduna dokunmadan
> **Özet:** CLU'nun sonucu ne zaman hazır olduğunu bildiren bir sinyali yok → CLU başlatıldıktan sonra sabit 77 çevrim beklenip çıkış alınır; 77 = bölücünün 66 çevrimlik gecikmesi + 10 kanalın sırayla girişi + 1 (bizim tercihimiz, ölçüm). Durum: geçerli.
- **Ne:** `fe_top.v`, `clu_basla`'da girişleri tutuyor, 77 çevrim sayıp çıkışları yakalıyor
  ve `clu_bitti` veriyor. Egemen'in `valid`'i (ilk dolumdan sonra hep 1) kullanılmıyor.
- **Neden:** Ömer, 03.11 (seçenek a: "zorunda kalmadıkça değişiklik yok"). Egemen'in kendi
  testbench'i de sabit süre bekliyor.
- **77'nin kaynağı:** 10 kanal kenar 1..10'da bölücüye giriyor, 66 çevrim sonra (en geç
  kenar 76) yazılıyor; kenar 77'de yakalanıyor. `[Ölçüldü]` 77 ile 1940 vektörün hepsi
  doğru, 76 ile hatalı. Egemen'in `DIV_LATENCY = 66`'sına ve IP'nin 66 çevrimine bağlı.
- **Durum:** `tb_fe_top` 456.144/456.144: Icarus'ta davranışsal bölücüyle, Vivado'da gerçek
  IP'yle (Ömer, 03.11). `tb_sru_gradyan` de Vivado'da 1865/1865.

---

## Adım 4 kararları (03.11.2026)

### D63 — SRU tamponu 64 grup, grup sayaçları 7 bit (D30'daki MAX_GROUPS = 16'nın yerine)
> **Özet:** Tek PE'li sistemde bir işte 60'a yakın SRU grubu oluştuğu için SRU'nun grup tamponu 16'dan 64'e büyütüldü (ölçüm). 16×16 sistemde bu tampon kullanılmıyor (D83). Durum: Adım 4.
- **Ne:** `sru_top.v` ve `sru_channel.v`'de `MAX_GROUPS = 64`; `wr_ptr`, `rd_ptr`, `n_groups`
  7 bit (`PW`). Başka satır değişmedi.
- **Neden:** Tek PE ile (D43) bir işte en çok 56 (ag1) ve 60 (ag2) grup oluşuyor `[Ölçüldü]`.
- **Nasıl:** D61'deki kopyanın kopyası, `rtl/sru_64/` (`rtl/sru/` ve `rtl/sru_hedefli/` ile aynı projeye eklenmemeli: aynı modül adları). Egemen'in asılları ve `rtl/sru_hedefli/`'deki
  kopya değişmedi.
- **Kanıt:** `[Ölçüldü]`
  - Yeni `tb_sru_buyuk` (64, 60, 56, 17, 1 grup ve boyu karışık 64 grup): 8508/8508.
  - Eski 16 gruplu SRU aynı testte 1241 hata veriyor.
  - Egemen'in altı SRU testi ve `tb_sru_gradyan` aynen geçiyor.

### D64 — Entegrasyonun arayüz sözleşmesi (Adım 4.0)
> **Özet:** Tek PE'li sistemin blokları arasındaki arayüz sözleşmesi: denetleyici değişmeden kalır, komutları tek bir yürütücü bloklara dağıtır, SRU'nun GMS çıkışı bir FIFO'ya yazılır (bizim tasarımımız). Durum: Adım 4.
- **Ne:** `rtl/sistem/ARAYUZ_SOZLESMESI.md`. Özet:
  - **A1:** FSM değişmiyor; `maks_reg` çıkıyor, `maks_G` ← SRU `G_out`.
  - **A2:** Tek komut yürütücüsü, bütün `kom_bitti`'leri o veriyor.
  - **A3:** SRU'nun durdurulamayan GMS akışı 64 gruplu bir FIFO'ya yazılıyor; her KOPYA/WU
    bir grup alıyor.
  - **A4:** Son grup bir kayıtta bekletiliyor, ÖLÇEK onu `last_group` ile itiyor.
  - **A5:** Bellekler register dizisi; adres düzeni belgede.
  - **A6:** Psum FIFO düz int32 FIFO, derinlik 256 (ag2'de en çok 144).
  - **A7:** Tek kanal SRU, 64 grup (D63).
- **Neden:** Ömer, 03.11. A3 için "Egemen'in SRU'su değişmeden kalsın"; diğer maddelere itiraz
  yok. Shao arayüzleri tanımlamıyor; hepsi `[Çıkarım]`.
- **Not:** A3 GMS'i tüketiciye giderken değil, SRU'nun akışında yapıyor. Shao Fig. 6'ya geri
  basınç daha yakın olurdu; 16×16 ölçeğinde (Adım 5) yeniden düşünülebilir.

### D65 — Sistem golden'ında float kontrolü: sıkı eşikler doymalı referansta
> **Özet:** Referans modelde int8 sonucun float sonuca yakınlığı denetleniyor; doymasız SRU (D59) bu kontrolü bozduğu için sıkı eşikler doymalı bir referans çalıştırmasında denetleniyor, doymasız sapma yalnız raporlanıyor (ölçüm). Durum: geçerli.
- **Ne:** Yazılan vektörler doymasız (D59). Sıkı eşikler (FP sapması < 0,1, kosinüs > 0,95)
  aynı adımın doymalı bir referans çalıştırmasında denetleniyor; doymasız sonucun sapması
  yalnızca raporlanıyor.
- **Neden:** Ömer, 03.11: "ana şablonda ne ise öyle kalsın, Egemen'in sistemine uygun olanı al ve
  makaleye bağlı kal". `[Ölçüldü]` Doymasızda ag1'in 1. katman sapması 0,40 (eşik 0,1), ag2'de
  0,04; doymalı referansta en çok 0,035 ve 0,043.
- **Durum:** `sistem_golden.py` (Adım 4; III-a, III-b). `komutlar.txt`'ler değişmedi; `tb_fsm` yeni
  vektörlerle 6206/6206 (Icarus).

### D66 — PE motoru: satır tamponlu ön-getirme, golden'la çevrim çevrim aynı akış
> **Özet:** Tek PE'li sistemde bir PE komutu, ön-getirmeyle satır tamponu üzerinden yürütülür: dolgu ve kaydırma satırlar tampona yazılırken yerleşir ve akış referans modelle çevrim çevrim aynıdır (bizim tasarımımız, ölçüm). Durum: Adım 4.
- **Ne:** Bir PE komutu (`pe_motoru.v`) sırayla: 9 ağırlık (1 çevrim), 3 kaynak satır (3 çevrim;
  dolgu ve sütun kayması satır tamponuna yazılırken yerleşir), WG'de hata satırı (1 çevrim),
  `ilk = 0` ise kısmi toplamlar Psum FIFO'dan, akış, sonra `son = 0` ise çıkışlar FIFO'ya ya da
  `son = 1` ise grup. Akışın t. çevriminde golden'ın t. çevrim girişi verilir; golden'ın t. çevrim
  çıkışı bir sonraki çevrimde alınır.
  - BP s2'de 4 şerit Psum FIFO'da art arda durur (şerit 0'ın n değeri, sonra 1, 2, 3); okuma da
    aynı sırayla.
  - BP s2 grubu, şeritlerden dX koordinatlarına yerleştirilip dolgu kırpılarak kurulur (D52'nin RTL'i).
- **Kanıt:** Shao Fig. 8'de Input/Weight Prefetch var, zamanlaması yok: `[Çıkarım]`. Çevrim kuralı
  `[Ölçüldü]`: `tb_veriyolu` her akış çevriminde PE'nin 13 girişini, her geçerli çıkışı ve her grubu
  golden'ın izine (`pe_izi.txt`) karşı karşılaştırıyor; ag1'de 944, ag2'de 1908 geçişin hepsi aynı.
  D16'daki "kayma 2/1" Egemen'in testbench'lerinin dizinlemesi; RTL çıkışı golden'ın figür çevrimiyle aynı.
- **Sınırlar (test sistemi):** w ve wo ≤ 16 (bir satır tek okumada), w + 2p ≤ 30, grup ≤ 16 eleman,
  bir geçişin kısmi toplamı ≤ 64 int32. 16×16 dizide (Adım 5) yeniden tasarlanacak.
- **Durum:** Claude, 03.11, Paket 2. Icarus'ta ve Vivado'da (Ömer, 03.11, gerçek bölücü IP'siyle) geçti.

### D67 — Test belleği ve komut yürütücüsünün ayrıntıları (A2, A5'in uygulanması)
> **Özet:** Tek PE'li sistemin testinde veri, ayrı tamponlar yerine tek bir bayt dizisi biçiminde test belleğinde tutulur; komut yürütücü bu belleği iki okuma ve bir yazma portuyla kullanır (bizim tasarımımız). 16×16 sistemde yerini çok bankalı tamponlar aldı. Durum: Adım 4.
- **Ne:**
  - Tek bayt dizisi (`bellek.v`, 8 KB). Bir çevrimde art arda 16 bayt okunur ya da yazılır. İki
    okuma portu (A: PE motoru ve yürütücü, B: CLU'nun etiketi), bir yazma portu. Bölge tabanları
    yapılandırma portlarından (`cfg_taban_*`); adres düzeni sözleşmenin Bölüm 4'ündeki gibi.
  - BP s2'de bir grubun iki dX satırı bellekte bitişik: KOPYA tek yazmayla (2w ≤ 16 bayt) yazar,
    ReLU-geri maskesini de tek okumayla alır.
  - Her KOPYA ve WU 1 çevrimde GMS FIFO'dan bir grup alır; ReLU ya da w − g fonksiyon motorunda
    saatsiz, yazma bir sonraki kenarda.
  - ÖLÇEK'te bekleyen grup yoksa yürütücü takılmadan bitirir ve hata bayrağı verir. FIFO'ların
    taşma/eksik bayrakları da dışarı veriliyor; testte hepsi 0.
- **Neden:** Shao'nun çok bankalı tamponları (III-D) 16×16 diziyle birlikte Adım 5'in işi; bu bellek
  yalnızca test ağının (~2 KB) simülasyonu için. `[Çıkarım]`
- **Not:** Test, bölgeler arasına 16 baytlık boşluk koyuyor; boşluklar ve çıkış bölgeleri başlangıçta
  sabit bir desenle dolu. Satır dışını okumak ya da yazılmamış yeri okumak böylece sonuca yansıyor.
- **Durum:** Claude, 03.11, Paket 2.

### D68 — Egemen'in `stochastic_round.v`'sinde latch uyarısı — AÇIK (Egemen'in kararı)
> **Özet:** SRU'nun yuvarlama devresinde (Alg. 1) sentez aracının latch uyarısı veren bir kodlama biçimi vardı; işlevi etkilemiyordu, 03.11'de düzeltildi ve uyarı kalktı (ölçüm). Durum: geçerli.
- **Ne:** `top` ve `bot`, `always @(*)` içinde yalnızca `eff_bp != 0` dalında atanıyor; Yosys bu iki
  değişken için latch çıkarıyor `[Ölçüldü, Yosys, 03.11]`.
- **Etkisi:** İşlevsel değil. Tutulan değer hiçbir yerde kullanılmıyor (yalnızca aynı dalda okunuyor);
  bütün SRU testleri geçiyor. FPGA sentezinde de latch uyarısı beklenir `[Emin değilim]`; kaynak
  raporunu ve zamanlama analizini kirletebilir.
- **Öneri:** Bloğun başında `top = 0; bot = 0;` atanması. Dosyaya dokunulmadı; karar Egemen'in.
- **Durum:** Açık.
- **03.11 (akşam): KAPANDI, `final/`'de.** Egemen'in kararıyla öneri uygulandı (`final/rtl/sru/stochastic_round.v`,
  2 satır). `[Ölçüldü]` Bütün SRU testleri aynen geçiyor (154, 12, 2297, 12, 52, 52, gradyan 1865).
  Vivado 2026.1 sentezi (OOC, xc7vx690t) eski ve yeni dosyada 0 latch, aynı LUT sayısı veriyor: latch
  yalnızca Yosys'te görülüyordu, Vivado kullanılmayan değeri zaten atıyor. Düzeltme yine de kalıyor
  (kod her araçta temiz).

---

## Adım 5 öncesi düzeltmeler — `final/` klasörü (03.11.2026, akşam)

Ego'nun kararı: projenin kalanı Ego + Claude. Mevcut `rtl/` ve `models/` `final/` altına kopyalandı;
değişiklikler yalnızca `final/`'de, eski düzen karşılaştırma için değişmeden duruyor. Doğrulama:
Claude Vivado 2026.1 XSIM'i komut satırından (xvlog/xelab/xsim, davranışsal bölücü) çalıştırdı; gerçek
bölücü IP'li `run_sim.tcl` koşusu Ego'da (Claude'un başlattığı batch Vivado'da `launch_simulation`
"Spawn failed" veriyor).

### D69 — Tek PE: Shao Fig. 2'nin 9 MAC'i, 6 mod (`final/rtl/pe/pe_birlesik.v`)
> **Özet:** Shao Fig. 2'deki gibi 9 MAC'lik tek bir yeniden yapılandırılabilir PE altı modun (FP/BP/WG × stride 1/2) hepsini yapar; önceden beş ayrı devre (toplam 45 MAC) vardı (makale III-A, Fig. 2). Durum: geçerli.
- **Ne:** Sistemdeki PE, Egemen'in beş ayrı devresini (45 MAC) seçen `pe_sarmalayici` yerine 9 MAC'lik
  tek bir yeniden yapılandırılabilir PE. Portları sarmalayıcıyla aynı; `pe_motoru.v`'de yalnızca modül
  adı değişti. `mac.v` değişmedi.
- **Kanıt:** `[PDF tam]` Shao III-A (s. 256): "nine multiply-accumulate units (MACs), several
  multiplexers, and a partial sum (Psum) FIFO queue". `[PDF şekil]` Fig. 2: MAC'in dış portları
  1 = Weights/Errors, 2 = Activations/Errors; iç portları 3 = Partial sum, 4 = Passed value/0,
  5 = Accumulated value; satır sonlarında iki toplayıcı ve Psum FIFO'ya giden mux'lar.
- **Eşleme (Fig. 2 yorumu, `[Çıkarım]`):** port 3 yalnızca zincir başlarında Psum FIFO'dan (FP/BP s1:
  r0c0; BP s2: A/B zincirlerinin satır 0-1 başları); port 4 soldaki MAC'in sonucu ya da 0 (satır 1-2
  başları, BP s2'nin B zinciri); port 5 WG akümülatörü. WG'de port 1 = hata (c çevrim gecikmeli),
  port 2 = aktivasyon (Egemen'in WG devrelerinde tersiydi; çarpım aynı). Çıkışta iki toplayıcı:
  FP/BP s1 `(m02 + m12) + m22`, BP s2 `m01 + m21` ve `m02 + m22`.
- **Fark (`[Çıkarım]`):** zincir, mavi D ve hata gecikme register'ları modlar arasında ortak. Mod
  değişince önceki modun değerleri en çok 3 çevrimde 0 akışla temizleniyor; PE motoru her komuttan önce
  en az 4 çevrim 0 akış veriyor (D_AGIRLIK + D_SATIR). WG akümülatörleri boşta (mod 6/7) korunur ama
  başka bir modda çalışılınca bozulur; PE motoru bir WG işinin komutları arasına başka mod koymuyor (D47).
- **Kanıt:** `[Ölçüldü]`
  - `tb_pe_birlesik` (yeni): eski sarmalayıcıya karşı adım adım, PE motorunun komut düzeniyle; 3000
    komut, 6 mod, 1255 mod geçişi: 80.357/80.357. Bilerek sokulan 5 hatanın 5'i yakalandı.
  - Egemen'in PE testbench'leri değişmeden, `pe_birlesik_kabuklar.sv` üzerinden: 38+38+34+24+32+5+5.
  - Sistem: `tb_veriyolu` 71.048/71.048 (PE girişleri ve çıkışları golden izine karşı çevrim çevrim),
    `tb_sistem` 21.415/21.415, `tb_pe_blok` 380.490, `tb_fsm` 6206, `tb_sru_buyuk` 8508.
  - Sentez (Vivado 2026.1, OOC, xc7vx690t): eski sarmalayıcı LUT 5127 / FF 1366, birleşik PE LUT 1445 /
    FF 360; ikisinde de DSP 0 (8×8 çarpımlar LUT'a eşleniyor), latch 0. Zamanlama analizi yapılmadı.
- **Durum:** Claude, 03.11, `final/`. Egemen'in beş devresi referans olarak duruyor (`tb_pe_blok`,
  `tb_pe_birlesik`). 16×16 dizi (Adım 5) bu PE'den kurulacak.

### D70 — Tek SRU: `rtl/sru_hedefli/` ve `rtl/sru_64/` kopyaları `final/rtl/sru/`'da birleşti
> **Özet:** SRU'nun hedef girişli ve 64 gruplu kopyaları tek bir SRU'da birleştirildi; aynı adlı modüller aynı projede kullanılamıyordu (bizim tercihimiz). Durum: geçerli.
- **Ne:** D61 (hedef girişi) ve D63 (64 grup, 7 bitlik sayaçlar) kopyalarının son hâli
  (`rtl/sru_64/`) `final/rtl/sru/`'ya taşındı; iki kopya klasörü `final/`'de yok. Egemen'in değişmeyen
  alt blokları (`bit_length32`, `gms_group16`, `stochastic_round`) aynı klasörde. Egemen'in SRU
  testbench'lerine yalnızca `.hedef(3'd7)` bağlandı; `tb_sru_gradyan` `rtl/sru/`'ya taşındı.
- **Neden:** Aynı modül adlarıyla üç klasör aynı projeye eklenemiyordu (D61, D63 notları); Adım 5'te
  16 kanal (`sru_array`) hedef girişi ve 64 grupla gerekiyor. `[Çıkarım]`
- **Kanıt:** `[Ölçüldü]` Egemen'in altı SRU testi (154, 12, 2297, 12, 52, 52), `tb_sru_gradyan` 1865,
  `tb_sru_buyuk` 8508, sistem testleri: hepsi PASS.
- **Durum:** Claude, 03.11, `final/`.

### D71 — LMS'te |−2^31|: mutlak değerler 33 bitle karşılaştırılıyor (araç tuzağı 9'u kapatır)
> **Özet:** LMS'te −2^31'in mutlak değeri 32 bitte negatif göründüğü için en büyük değer yanlış bulunuyordu → mutlak değerler 33 bitle karşılaştırılıyor (hata düzeltmesi, ölçüm). Durum: geçerli.
- **Ne:** `final/rtl/sru/lms_group16.v`: mutlak değerler `{1'b0, |x|}` olarak 33 bitlik işaretli
  `max_tree`'ye veriliyor. 32 bitte |−2^31| = 2^31 negatif görünüyordu.
- **Kanıt:** `[Ölçüldü]` Yeni `tb_lms_uc` (uç gruplar + 20.000 rastgele grup, hedef 1..7): yeni LMS
  20.013/20.013; eski LMS aynı testte [−2^31, 5] için B = 3 (doğrusu 32), [−2^31] için B = 0 veriyor.
  Diğer bütün SRU testleri değişmedi. `global_max_reducer16` yalnızca 6 bitlik pozitif B'leri
  karşılaştırdığı için etkilenmiyor.
- **Durum:** Claude, 03.11, `final/`. PE çıktıları pratikte −2^31'e ulaşmaz; düzeltme doğruluk için.

### 04.11 notu — `final/` Vivado koşusu (gerçek bölücü IP'si, Ego)
- `[Ölçüldü]` sistem: fsm 6206, sru_buyuk 8508, pe_blok 380.490, pe_birlesik 80.357, veriyolu 71.048,
  sistem 21.415. pe: ASIL ve BIRLESIK 38+38+34+24+32+5+5 = 176/176 (D69'daki "138" yanlış toplamdı).
  sru: 154, 12, 2297, 12, 52, 52, lms_uc 20.013, gradyan 1865. clu 40/40. fe: relu 196.608, wu 65.536,
  fe_top 456.144. Hepsi PASS.
- `tb_sru_gradyan` `fe/run_sim.tcl`'den çıkarıldı (D70 ile `rtl/sru/`'ya taşınmıştı, `sru` script'inde
  geçiyor). fe script'inin tek `sim_1` fileset'inde `launch_simulation` "failed due to earlier errors"
  verdi; log'larda ERROR yoktu, kök neden bulunamadı. Aynı dosya setiyle komut satırında xsim 1865/1865.
  Tasarım değişikliği değil, test düzeni.

---

## Adım 5 kararları — 16×16 PE dizisi (04.11.2026, `final/`)

Ego'nun talimatı: tercihler makaleye sadık seçilsin, şekiller tek başına değil Shao'nun metniyle
birlikte yorumlansın. Kaynaklar: III-A (s. 256), III-B (s. 257), III-D, Fig. 8 ve Table I (s. 258).

**D30 Fig. 8'le teyit edildi (yeni madde değil):** Fig. 8'de her PE satırının çıkışları (yeşil)
satırın sonundaki tek bir SRU'ya giriyor; 16 satır, 16 SRU, hepsi çıkış tamponuna yazıyor. III-D:
"The outputs of PE array are scaled and rounded by SRU before transmitted to the output buffer."
Grup = bir satırın 16 PE çıkışı (sütunlar farklı çıkış kanalları), tek paylaşılan G (Fig. 6).

### D72 — FP ve BP'de PE satırlarına çıkış satırı (row), sütunlara çıkış kanalı açılır
> **Özet:** Shao "her satır aynı girişi, her sütun aynı ağırlığı paylaşır" diyor (III-D) → FP ve BP'de PE satırları çıkış haritasının satırlarını, sütunlar çıkış kanallarını hesaplar (makale, açılımın ayrıntısı bizim çıkarımımız). Durum: geçerli.
- **Ne:** Satır r'deki PE'ler çıkış haritasının r. satırını, sütun c'dekiler c. çıkış kanalını
  hesaplar. Satır r'nin 16 PE'si aynı 3 giriş satırını, sütun c'nin 16 PE'si c kanalının 9
  ağırlığını alır.
- **Kanıt:** `[PDF tam]` III-D (s. 258): "each row shares the same input and each column shares the
  same weight"; "Inputs are unrolled along the batch or row dimensions for different PE rows,
  meanwhile, weights are unrolled along the output channel dimension for different PE columns."
  `[PDF şekil]` Fig. 8: giriş tamponunun her bankası bir satıra (mavi, yatay), ağırlık tamponunun
  her bankası bir sütuna (kırmızı, dikey). III-A + Fig. 3: bir PE 3 giriş satırından bir çıkış
  satırı üretiyor.
- **Seçim:** Metindeki iki seçenekten (batch ya da row) "row". Test ağlarında batch 2–3; batch
  açılımı 16 satırın 13–14'ünü boş bırakırdı. Sapma değil, metindeki seçeneklerden biri. `[Çıkarım]`
- **Durum:** Claude, Ego'nun onayıyla, 04.11. Dizi modülü (`pe_dizi.v`) açılımdan bağımsız; açılım
  ön-getirmenin (5b) işi.

### D73 — WG'de PE satırlarına giriş kanalı açılır (Shao'nun metni bu fazı çözmüyor) — AÇIK SORU
> **Özet:** Shao'nun metni WG'de işin PE dizisine nasıl dağıtıldığını çözmüyor → satırlara giriş kanalları, sütunlara çıkış kanalları açıldı; her PE bir kanal çiftinin 3×3 gradyanını kendisi biriktirir (bizim çıkarımımız). Shao'nun kastettiği bu mu, belli değil. Durum: açık.
- **Ne:** WG'de PE (r, c) giriş kanalı r ile çıkış kanalı c arasındaki 3×3 gradyanı kendi
  akümülatörlerinde batch ve konum üzerinden tam biriktirir. Satıra r kanalının aktivasyonu,
  sütun boyunca c kanalının hatası gelir.
- **Neden:** WG'de toplama batch ve konum üzerinden. Satırlara batch ya da row açılırsa her PE satırı
  aynı gradyanın bir parçasını hesaplar ve parçaların satırlar arasında toplanması gerekir; Fig. 8'de
  satırlar arası toplayıcı yok. Parçaları satırların ayrı SRU'larından geçirmek de olmaz (farklı ölçek).
- **Kanıt:** `[PDF tam]` III-A: WG output-stationary. `[PDF şekil]` Fig. 2: port 1 "Weights/Errors"
  (WG'de hata), port 5 akümülatör; Fig. 8: satırlar arası toplayıcı yok. III-D'deki "batch or row"
  cümlesi FP/BP için yazılmış sayıldı; bu bir yorum. `[Çıkarım]`
- **Not:** Fig. 8'de sütunlara giden hat ağırlık tamponundan geliyor; WG'de hatanın hangi tampondan
  geleceği metinde yok. Shao'ya sorulabilir (D5'teki gibi).
- **Durum:** Claude, Ego'nun onayıyla, 04.11. 5b'de ön-getirme ve golden'da uygulanacak.

### D74 — Psum FIFO her PE'nin içinde; kayıt 128 bit (4 şerit), derinlik 64
> **Özet:** Shao Psum FIFO'yu PE'nin parçası olarak çiziyor (Fig. 2) → her PE'nin kendi FIFO'su var; bir kayıt PE'nin bir çevrimlik çıkışı (BP stride 2'de dört kısmi toplam, 128 bit), derinlik 64 (makale; boyutlar bizim seçimimiz). Durum: geçerli.
- **Ne:** `pe_dizi.v`'de her PE'nin kendi FIFO'su (`psum_fifo`, `GENISLIK = 128`). Bir kayıt PE'nin
  bir çevrimlik çıkışı (`cikis_flat`): FP/BP s1'de yalnızca şerit 0, BP s2'de 4 şerit. Okumada BP
  s2'nin B şeritleri (1, 3) bir çevrim gecikmeli verilir; tek PE'deki (D66) psA(t) = psum[t],
  psB(t) = psum[t − 1] ile aynı. Kontroller (yaz, oku, seç, temizle) dizi geneli.
- **Kanıt:** `[PDF tam]` III-A: PE "nine MACs, several multiplexers, and a partial sum (Psum) FIFO
  queue" içeriyor. `[PDF şekil]` Fig. 2'de FIFO PE'nin içinde; Fig. 8'de PE dışında FIFO yok.
  Adım 4'teki tek dış FIFO (D64 A6) tek PE içindi.
- **Derinlik:** Hâlâ açık (D12). 64: satır açılımında (D72) PE başına bir kanal geçişi için batch × wo
  kayıt (test ağında ≤ 3 × 16 = 48). `[Çıkarım]`
- **Durum:** Claude, 04.11.

### D75 — MAC'ler DSP'ye eşlenir (`use_dsp`)
> **Özet:** Shao, PE dizisindeki MAC'lerin DSP bloklarını tükettiğini söylüyor (Table I: 2324 DSP; 256 × 9 = 2304 MAC) → MAC'ler DSP bloklarına eşlendi; bu PE başına LUT kullanımını yarıya indirdi (makale, ölçüm). Durum: geçerli.
- **Ne:** `final/rtl/pe/mac.v` modülüne `(* use_dsp = "yes" *)`. Davranış aynı.
- **Kanıt:** `[PDF tam]` IV + Table I (s. 258): 2324 DSP, "the MACs in PE array consume the most DSP";
  256 × 9 = 2304 MAC. `[Ölçüldü]` Vivado 2026.1 OOC, xc7vx690t: `pe_birlesik` DSP 0 → 9, LUT 1445 →
  723, FF 360 → 72 (MAC'in toplayıcısı ve register'ı da DSP'ye giriyor). DSP'siz 256 PE ≈ 370 bin LUT
  olurdu (VC709: 433 bin).
- **Durum:** Claude, 04.11.

### Adım 5a — `pe_dizi.v` (16×16) ve testi
- **Ne:** `final/rtl/dizi/pe_dizi.v`: 256 `pe_birlesik`, satır başına akış, sütun başına ağırlık,
  PE içi Psum FIFO (D74). Grubun SRU'ya kurulması ve dizi kontrolü 5b'de.
- **Kanıt:** `[Ölçüldü]` `tb_pe_dizi`: 256 ayrı `pe_birlesik` + testbench'te SV kuyruklarıyla yazılmış
  FIFO/B gecikmesi referansına karşı, her satıra ve sütuna her çevrim farklı rastgele değer, 400
  rastgele komut (6 mod, rastgele FIFO kontrolleri), her çevrim 256 PE'nin bütün çıkışları:
  2.363.392/2.363.392 (XSIM CLI).
- **Mutasyon:** `[Ölçüldü]` Bilerek sokulan 7 hatanın 7'si yakalandı (60 komutluk kısa testle): akış
  satır yerine sütun indisiyle, ağırlık sütun yerine satır indisiyle, B gecikmesi yok, `ps_sec`
  yok sayılıyor, BP s2 şeritleri yer değiştirmiş, FIFO'ya şerit 0 yazılmıyor, akis3 komşu satırdan.
- **Sentez:** `[Ölçüldü]` Vivado 2026.1 OOC, xc7vx690t, `pe_dizi` 16×16: DSP 2304 (%64; Shao Table I
  bütün sistem için 2324), LUT 243.689 (%56; 199.657 mantık + 44.032 LUTRAM, PE içi FIFO'lar), FF
  27.808, BRAM 0, latch 0. Zamanlama analizi yapılmadı.
- **Not (karşılaştırma):** Shao'nun bütün sistemi 171.248 LUT; bizim yalnızca dizimiz bunu aşıyor.
  Muhtemel nedenler `[Çıkarım]`: PE'deki 6 modluk mux'lar (PE başına ~780 LUT) ve FIFO'ların LUTRAM'de
  olması (Shao'nun 896 BRAM'i tamponlar için). FIFO'yu BRAM'e taşımak 5b'de değerlendirilebilir.
- **Durum:** Claude, 04.11, `final/rtl/dizi/`. `dizi/run_sim.tcl` Vivado'da 2.363.392/2.363.392 PASS (Ego, 04.11).

### D73 eki (04.11, 5b) — WG'de hata sütun hattından geliyor
> **Özet:** D73'ün açılımında WG'de hata her sütuna farklı gelmeli → hata, FP/BP'de ağırlığı taşıyan sütun hattından verilecek şekilde düzeltildi; Fig. 2'de aynı port FP/BP'de ağırlığı, WG'de hatayı taşıyor (şekil). Durum: açık (D73'ün kendisi açık soru; bu düzeltme geçerli).
- **Ne:** D73'e göre PE (c, o) o kanalının hatasını almalı, yani hata sütuna göre değişir. 5a'daki
  `pe_dizi.v` hatayı satır hattından veriyordu; düzeltildi: WG s1/s2'de PE'nin hata girişi (pe_birlesik'in
  akis2/akis3'ü) sütun hattının alt 24 bitinden sürülüyor.
- **Kanıt:** `[PDF şekil]` Fig. 2: port 1 "Weights/Errors" — aynı port FP/BP'de ağırlığı, WG'de hatayı
  alıyor; Fig. 8'de bu port sütun hattına (kırmızı) bağlı. `[Ölçüldü]` `tb_pe_dizi`'nin referansı da
  bağımsız olarak güncellendi: 2.363.392/2.363.392; eski bağlantı (hata satırdan) mutasyon olarak 55.808 hata verdi.

### D76 — Dizide SRU grubu: bir PE satırının bir çevrimde verdiği, sütun başına bir değer (D30'u daraltır)
> **Özet:** Shao SRU grubunun boyunu vermiyor (III-B) → 16×16 dizide bir grup, bir PE satırının bir çevrimde ürettiği 16 değerdir, çünkü satırda 16 PE var ve satırın SRU'su 16 değer alıyor (Fig. 8; bizim çıkarımımız). Durum: geçerli.
- **Ne:** Satır i'nin grubu, sütunlardan birer değer (en çok 16):
  - FP / BP: aynı (örnek, konum)daki en çok 16 kanal. BP s2'de dolguya düşen konumlar gruba girmez (D52).
  - WG: aynı (giriş kanalı, ki, kj)deki en çok 16 çıkış kanalı (bir satırın 9 grubu).
  Satır i'nin grupları i. SRU kanalına gider, G bütün kanallarda ortak (D30).
- **Neden:** D30 "bir PE satırının bir geçişte ürettikleri" diyordu; tek PE'de (Adım 4) bu wo değerdi.
  16×16'da bir satır bir geçişte 16 × wo değer üretiyor, ama Egemen'in SRU kanalı (`lms_group16`) en çok 16
  değerlik grup alıyor. `[PDF şekil]` Fig. 8: satırın 16 PE çıkışı aynı anda satırın SRU'suna gidiyor.
  `[PDF tam]` III-B: "a group of int32 output data, which is part of the full-layer outputs". Grubun
  boyu metinde yok; 16 = satırın sütun sayısı = Egemen'in SRU genişliği. `[Çıkarım]`
- **Sonucu:** LMS grup başına yuvarladığı için sonuçlar Adım 4'ün (tek PE) sayılarıyla aynı değil
  `[Ölçüldü]`: ag1'de AKT1 %3, AKT2 %22, AKT3 %80 (son katman: Adım 4'te her sınıf ayrı grup, şimdi 10
  sınıf tek grup), son ağırlıklar %32 farklı; ag2'de %1, %7, %23, %10. s_a'lar aynı.
- **Kanıt (golden):** `[Ölçüldü]` `final/models/sistem/dizi_golden.py`:
  - (I') dizi yorumlayıcı (geçiş geçiş, PE başına pe_golden çevrim modeli ve Psum FIFO, satır başına grup)
    ile (II') tensör düzeyi (ref_fp/bp/wg + aynı grup tanımı) ag1 ve ag2'de bit bit aynı (8 iş, 324 grup).
  - Float (doymalı referans, D65): FP sapması ≤ 0,047, kosinüs ≥ 0,968. Doymasız ag1'de 0,402 (D59, Adım
    4'teki ile aynı).
  - SRU kanalı başına bir işte en çok 30 grup (≤ 64, D63); PE başına Psum FIFO en çok 15 kayıt (≤ 64, D74).
- **Durum:** Claude, 04.11, 5b. RTL'de grup kurulumu sıradaki adım.

### D77 — Grup kurucu: satır başına son grup bekletilir, iş sonunda bütün satırlar birlikte last_group ile iter
> **Özet:** Satır başına SRU gruplarını kuran ara bir bileşen tasarlandı ve ayrı bir testle doğrulandı; tam sistemde gruplama başka yerde yapıldığı için bu bileşen kullanılmıyor (D83) (bizim tasarımımız). Durum: bilgi.
- **Ne:** `final/rtl/dizi/grup_kurucu.v`. Moda göre her satırın grubunu seçer (PE şeridi ya da WG
  akümülatörü, D76), dolu sütunların dışını 0 yapar ve `sru_array`'e verir. Her satırın en son grubu bir
  kayıtta bekletilir: yeni grup gelince bekleyen itilir, `son_it`'te bekleyenlerin hepsi aynı çevrimde
  `last_group = 1` ile itilir.
- **Neden:** Egemen'in `sru_array`'i bütün kanalların son grubunu aynı çevrimde varsayıyor (paylaşılan G,
  "lockstep", D30). Dizide satırların grup sayısı farklı olabiliyor (BP s2'de dolgu kırpması D52, boş
  satırlar), son grupları farklı çevrimlere düşüyor. Adım 4'teki A4 (D64) çözümünün dizi hâli. `[Çıkarım]`
- **Kanıt:** `[Ölçüldü]` `tb_grup_kurucu` (`grup_kurucu` + `sru_array`, dizi golden'ının
  `adim5_vektorleri/dizi_grup.txt`'sine karşı; kayıtta olmayan PE'ler ve dolu sütunların dışı rastgele):
  ag1 + ag2, 16 iş, 648 grup + 16 G: 664/664 (XSIM CLI). Bilerek sokulan 6 hatanın 6'sı yakalandı (sütun
  maskesi yok, şerit seçimi yok, akümülatör indisi 3 bit, son grup itilmiyor, satır/sütun indisi ters,
  last_group yalnızca satır 0'ın maskesiyle).
- **Durum:** Claude, 04.11, 5b. `dizi/run_sim.tcl`'ye eklendi; Vivado GUI'de `tb_pe_dizi` 2.363.392/2.363.392 ve
  `tb_grup_kurucu` 664/664 PASS (Ego, 04.11, araç tuzağı 13'ün düzeltmesinden sonra).

### 5b-3 kararları (04.11, Ego): tam Shao sistemi
Ego'nun seçimi: 5b'nin kalanı Fig. 8'in tam yapısıyla (ayrı giriş/ağırlık/çıkış tamponları, çok bankalı,
dizi için yeni FSM komutları, tam sistem testi). NITI'nin kaynak kodu bu kararlar için incelendi
(`github.com/wangmaolin/niti`: README, `ti_torch.py`, `ti_net.py`, `ti_loss.py`, 04.11): NITI GPU üzerinde
çalışan bir PyTorch/CUDA eğitim kodu; tampon, bank, ön-getirme, PE dizisi ya da döngü çizelgesi içermiyor.
Ölçekleme bütün tensör için tek kaydırmayla yapılıyor (`RangeEstimate`, `act_calc`, `err_calc`,
`grad_calc`); grup kavramı yok. Bu yüzden aşağıdaki kararlarda NITI hakem olamıyor `[NITI GitHub]`.

### D78 — GMS, Fig. 6'daki yerinde: tampondan PE'ye giderken uygulanır (D44'ü geri alır)
> **Özet:** Shao "değerler bir sonraki aşama için PE'lere verilmeden önce GMS ile ölçeklenir" diyor ve Fig. 6'da GMS tampon ile PE arasında → LMS çıkışı tampona yazılır, GMS ön-getirme sırasında PE'ye giderken uygulanır; tek PE'li sistemdeki ayrı kopyalama geçişi kalktı (makale III-B, Fig. 6). Shao'nun "iki aşama aynı birimde" cümlesiyle gerilim D83'te açık soru. Durum: geçerli.
- **Ne:** SRU'nun LMS çıkışı (int8) çıkış tamponuna yazılır, grubun l'si saklanır. Sonraki işte ön-getirme
  her değere kendi grubunun Δ = G − l kaydırmasını uygulayarak PE'ye verir. Adım 4'teki ayrı KOPYA
  geçişi (D44, D64 A3) dizi sisteminde yok.
- **Kanıt:** `[PDF tam]` III-B (s. 257): "Before the int8 values are passed to PEs for the next stage
  computation, they need to be scaled by the second stage (GMS)". `[PDF şekil]` Fig. 6: GMS tampon ile PE
  arasında. ReLU ile GMS'in sırası sonucu değiştirmiyor (D53), ReLU LMS çıkışında uygulanabilir.
- **Durum:** Ego, 04.11 ("Fig. 6: PE'ye giderken"). Uygulama 5b-3'te.

### D79 — Giriş tamponu: giriş satırı r, bank (r mod 16)'da; ön-getirme satırları PE satırlarına dağıtır
> **Özet:** Shao "tamponlar çok bankalıdır, her bank bir PE satırına ya da sütununa karşılık gelir" diyor (III-D) → giriş satırı r, bank r mod 16'ya yazılır; ön-getirme bankları PE satırlarına yönlendirir, veri kopyalanmaz (makale; örtüşen satırların yerleşimi bizim çıkarımımız). Durum: geçerli.
- **Ne:** III-D'deki "each bank corresponds to one PE row" için: 16 bank, satır r → bank r mod 16. Stride 1'de
  PE satırı i, i, i+1, i+2 satırlarını ister; ön-getirme modülü bankları PE satırlarına yönlendirir, kopya
  yok. Ağırlık tamponu: bank j = dizinin j. sütunu (çıkış kanalı, D72; WG'de hata, D73).
- **Kanıt:** `[PDF tam]` III-D: "multi-bank manner, and each bank corresponds to one PE row or column".
  `[PDF şekil]` Fig. 8: Input Prefetch Module tampon ile PE'ler arasında; III-A: ön-getirme "arranges the
  input data in an appropriate manner according to the computation patterns". Örtüşen satırların bankalara
  nasıl yerleştiği metinde yok. `[Çıkarım]`
- **Durum:** Ego, 04.11. Uygulama 5b-3'te.

### D80–D86 — Dizili sistemin tampon, ön-getirme ve komut kararları (Ego onayı, 04.11)
> **Özet:** Shao 16×16 sistemin tampon kullanımını, ön-getirmesini ve komutlarını ayrıntılı vermiyor → yedi karar: Fig. 8'de ayrı çizilen giriş ve çıkış tamponu tek bir tamponun iki yüzü olarak yorumlandı (D80); tampon kelimesi bir SRU grubu ve grubun kaydırması (D81); ağırlık bankı = çıkış kanalı mod 16 (D82); LMS sonucu doğrudan tampona, GMS ön-getirmede (D83) — Shao'nun "iki aşama aynı birimde" cümlesiyle gerilim açık soru; ön-getirmenin yapısı (D84); komut seti ve döngüler (D85); ReLU-geri maskesi GMS'ten geçmiş değerden (D86) (hepsi bizim çıkarımımız). Durum: geçerli; D84'ün yapısı D97 ve D100 ile, D85'in döngü sırası D94 ile değişti.
Ayrıntı ve gerekçeler: `final/rtl/dizi/TASARIM_DIZI.md` (§2–§7). Hepsi `[Çıkarım]`; Shao'nun dayanak cümleleri
belgede. Özet:
- **D80:** Fig. 8'in giriş ve çıkış tamponları aynı çok bankalı veri tamponunun okuma (ön-getirme) ve yazma
  (SRU) yüzleri; bölgeler AKT[0..L], HATA[1..L], GRAD[1..L]. Ayrı tamponlar katmanlar arası kopya isterdi,
  Shao kopyayı yazmıyor.
- **D81:** Kelime = bir grup (D76: bir konumdaki 16 kanal) + grubun l'si (Fig. 6'nın Max Regs'i kelimenin
  yanında). Bank = satır mod 16 (D79); FP/BP s1'de SRU i doğrudan bank i'ye yazar. Bölgenin G'si ayrı register.
- **D82:** Ağırlık bankı = o mod 16, kelime = w[o][c] (9 bayt). FP'de 1, BP'de 16 çevrimlik yükleme.
- **D83:** Tam sistemde `sru_channel`'ın GMS tamponu kullanılmaz: satır sonunda `lms_group16` + paylaşılan
  `global_max_reducer16`, LMS çıkışı (ReLU/ReLU-geri ile) doğrudan tampona; GMS ön-getirmede (D78). Shao'nun
  "Both two stages ... implemented by this unit" cümlesiyle Fig. 8 arasındaki gerilim belgede (§4, §10) açık
  soru olarak duruyor. BP s2'de bank çakışması: şerit adımı iki yarıda yazılır.
- **D84:** Ön-getirmede satır register'ları (W + 2p ≤ 18) ve bank başına `gms_group16`; dolgu, çift/tek ayırma,
  BP s2 sıfır ekleme akışa geçerken (D66'nın zamanlaması).
- **D85:** Komut seti: KOPYA yok; DİZİ geçiş komutu (faz, l, b, x = k0 karosu, y = k1, z = satır karosu / WG'de
  satır, ilk, son); WU komutu (l, o karosu, c) 9 kelime. Döngüler: FP o-karo → c → b → r-karo; BP c-karo → o →
  b → m/p-karo; WG c-karo → o-karo → b → r.
- **D86:** BP'nin ReLU-geri maskesi AKT[l−1]'in GMS'ten geçmiş değerinden (GMS küçük pozitif değeri 0'a
  yuvarlayabilir). D53 ile birlikte, LMS çıkışında uygulanan ReLU/ReLU-geri ile Adım 4'ün "önce GMS" sırası aynı
  sonucu verir. `[Ölçüldü]` Maske olarak kullanılan aktivasyonlardan ag1'de 464'ün 7'sinde, ag2'de 462'nin
  4'ünde ham LMS değeriyle GMS'li değerin işareti farklı (pozitif → 0): maske ham değerden alınsa sonuç değişirdi.

### Adım 5b-3a — Dizili sistemin golden'ı (`dizi_sistem_golden.py`)
- **Ne:** D85'in komut listesi + (III'') tampon modelli komut yorumlayıcı: veri tamponu (16 bank, kelime = 16
  kanal + l, D80/D81), bölge G'leri, ağırlık tamponu (D82), GMS'li ön-getirme (D78, D84), LMS'in ReLU/ReLU-geri
  ile doğrudan yazılması (D83, D86), WU.
- **Kanıt:** `[Ölçüldü]` Tamponun son hâli çözülünce `dizi_golden.py`'nin tensör düzeyiyle (II') bit bit aynı:
  aktivasyonlar, hatalar, son ağırlıklar, s_a ve iş başına G + grup olayları (M, l, Δ), ag1 ve ag2. Bu,
  D53/D86'nın (ReLU'yu LMS çıkışında uygulamak = Adım 4'ün "önce GMS"i) uçtan uca kontrolü.
- **Sayılar:** ag1 102 komut (Adım 4'te 1186: dizi geçişleri 944 PE komutunun yerine 70 DİZİ; KOPYA yok), ag2
  150 komut. Veri tamponu ag1'de 424 kelime (bank başına 85 adres), ağırlık 64 kelime.
- **Vektörler:** `adim5_vektorleri/` (ve `ag2/`): `komutlar_dizi.txt`, `bolgeler.txt`, `veri_baslangic.txt`,
  `veri_beklenen.txt`, `agirlik_baslangic.txt`, `agirlik_beklenen.txt`.
- **Durum:** Claude, 04.11.

### D90 — Ön-getirme RTL'i (`on_getirme.v`) ve tamponlar (Adım 5b-3b)
> **Özet:** 16×16 sistemin ön-getirmesinin ve tamponlarının ilk donanım gerçeklemesi: haritanın tamamı register'larda tutuluyordu ve harita 16×16'yla sınırlıydı (bizim tasarımımız). Yapı sonradan değişti (D95, D96, D97, D100). Durum: değişti.
- **Ne:** `veri_tamponu.v` (16 bank, 134 bitlik kelime = 16 × int8 + l, eşzamanlı okuma), `agirlik_tamponu.v`
  (16 bank, 72 bit), `on_getirme.v`. Ön-getirme bir DİZİ komutunda:
  - **AGR:** FP'de 16 bank paralel 1 okuma; BP'de bank (o mod 16)'dan 16 ardışık okuma, s1'de 180° döndürme, s2'de
    Fig. 4(b) yüklemesi (D82).
  - **SATIR:** FP/BP'de okunan kanalın **bütün haritası** satır register'larına (H ≤ HMAX = 16, W ≤ WMAX = 16);
    WG'de 3 aktivasyon satırı (bir kelime 16 PE satırının kanallarını verir) ve hata satırı (16 sütunun kanalları).
    Her kelime okunurken bank başına bir `gms_group16`'dan geçer (D78).
  - **AKIŞ:** T çevrim; dolgu, çift/tek ayırma (FP s2, WG s2), BP s2 sıfır ekleme satır register'larından akışa
    geçerken. Etkin olmayan satır ve sütunlar 0.
  - Bir okuma fazından sonraki faza geçerken 1 çevrim bekleme (son okumanın yakalanması sırasında bölge ve G
    değişmesin).
- **Neden "bütün harita":** Test ağında haritalar ≤ 7×7. Satır karosu (D79'un 16 satırdan büyük haritalar için
  pencere yüklemesi) ve W > 16 kapsam dışı; CIFAR boyutunda RTL gelecek iş. `[Çıkarım]`
- **Kanıt:** `[Ölçüldü]` `tb_on_getirme`: tamponlar golden'ın hâliyle yüklenip (veri: son hâl, her bölge bir kez
  yazılıyor; ağırlık: başlangıç hâli, D46), her DİZİ komutunun akışının her çevriminde 16 satırın akis1/2/3'ü,
  16 sütunun hattı, mod ve T golden'ın `onget_izi.txt`'sine karşı: ag1 + ag2, 184 komut, 6 mod:
  241.128/241.128 (XSIM CLI; ag3 eklenince 489.430/489.430, D91). Bilerek sokulan 8 hatanın 8'i yakalandı (GMS yok, BP s1 döndürme yok, BP s2
  yükleme sırası, FP s2 tek akış kayık, BP s1 dolgusu, WG hata kayık, WG hata bölgesine geçmiyor (zaman aşımı),
  kanal baytı seçimi yok).
- **Durum:** Claude, 04.11.

### D91 — Dizi motoru (`dizi_motoru.v`, Adım 5b-3c)
> **Özet:** Bir dizi komutunu baştan sona yürüten birim: ön-getirme → PE dizisi → gruplama → satır başına LMS → ReLU / ReLU-geri → tampona yazma (bizim tasarımımız); sonradan donanımlaştırma adımlarıyla güncellendi (D98, D99, D106, D107). Durum: geçerli.
- **Ne:** Bir DİZİ komutunu yürütür: ön-getirme → `pe_dizi` → (son = 1) grup → satır başına `lms_group16` (B'ler
  paylaşılan `global_max_reducer16`'ya) → ReLU / ReLU-geri (maske GMS'li AKT[l−1], D86) → veri tamponuna kelime + l.
  - Zamanlama D66'nın dizi hâli: akışın t. çevriminde golden'ın t. adım girişi, t. adım çıkışı t + 1. çevrimde;
    akıştan sonra 1 yakalama çevrimi (mod tutulur, girişler 0). Psum: ilk = 0 ise t < T − 2 (BP s2'de T − 1)
    çevrimlerinde FIFO okunur; son = 0 ise geçerli çıkışlar FIFO'ya yazılır.
  - **BP s2, son = 1:** bir çevrimde satır başına 4 grup çıkıyor, LMS ve tampon çevrim başına satır başına bir grup
    alıyor. Çıkışlar satır başına bir kayıt tamponunda (q ≤ WMAX/2 + 2) bekletilip (q, şerit) sırasıyla
    boşaltılıyor; 8'den fazla satır etkinse her adım iki yarıda (satır i ve i + 8 aynı banka yazıyor, D83).
    Shao bu durumu yazmıyor (yalnızca "The Psum FIFO queue receives four partial sums in parallel").
    Bedeli: 16 satır × 16 PE × 128 bit × q kayıt. `[Çıkarım]`
  - **WG, son = 1:** akıştan sonra mod tutulur (girişler 0, akümülatörler sabit), 9 çevrimde akümülatör grupları.
  - İŞ_BAŞLA: hedef tutulur, G toplayıcı ve Psum FIFO'lar sıfırlanır. Komutlar sırayla (D50).
- **AG3 (yeni test ağı, yalnızca dizi sistemi için):** 16×16 giriş, 4 katman (2→3 s1p1, 3→4 s2p1, 4→5 s2p0,
  5→10 s1p0). 1. katmanda 16 PE satırının hepsi dolu; 2. katmanın BP s2'sinde 9 geçiş (iki yarı yolu). ag1 ve ag2'de
  en çok 4 satır etkin olduğu için bu yollar sınanmıyordu.
- **Kanıt:** `[Ölçüldü]` `tb_dizi_motoru`: golden'ın komut listesi sırayla (İŞ_BAŞLA, DİZİ, ÖLÇEK'te motorun G'si
  ve Psum FIFO'ların boşluğu), sonunda veri tamponunun golden'da yazılı bütün kelimeleri (tampon her ağdan önce
  sıfırlanıyor): ag1 + ag2 + ag3, 306 DİZİ komutu, 2784 kelime: 2841/2841 (XSIM CLI). `tb_on_getirme` de ag3 ile:
  489.430/489.430. Bilerek sokulan 9 hatanın 9'u yakalandı (maske GMS'siz, FP ReLU yok, Psum okuma sayısı,
  son'da FIFO'ya yazma (FIFO boşluğu kontrolü eklenince), BP s2 geçerlilik başlangıcı, WG sıfırlama yok, l
  yazılmıyor, m_u yok sayılıyor, BP s2 kayıt indisi).
- **`pe_dizi.v`'ye ek:** `ps_bos` çıkışı (bütün FIFO'lar boş).
- **Durum:** Claude, 04.11.

### D92 — FSM'in dizi hâli (`master_controller_dizi.v`, Adım 5b-3d) ve AG4
> **Özet:** Denetleyicinin 16×16 dizi için hâli: tek PE'li sistemin komutları yerine dizi geçiş komutları ve 16'şar kanallık parçalar (karo) üzerinden döngüler; 16'dan fazla kanallı bir test ağıyla doğrulandı (bizim tasarımımız). Durum: geçerli.
- **Ne:** Adım 4'ün `master_controller.v`'sinin (değişmeden duruyor) D85 komut setiyle kopyası: KOPYA yok, PE
  komutu yerine DİZİ geçişi ve karo döngüleri (FP o-karo → c → b → r-karo; BP c-karo → o → b → m/p-karo; WG c-karo
  → o-karo → b → r; WU o-karo → c), ÖLÇEK'ten sonra FP → SA, BP → aynı katmanın WG'si, WG → WU'lar. Portlar ve el
  sıkışma aynı.
- **AG4 (yeni test ağı):** 3→20 (s1p1), 20→18 (s2p0), 18→10 (s1p0), 7×7 giriş, batch 2. 16'dan fazla kanal: FP'de 2
  o-karosu, BP'de 2 c-karosu, WG'de 2×2 karo, WU'da 2 o-karosu. ag1–ag3'te bütün karo sayıları 1'di; karo
  döngüleri RTL'de ilk kez AG4 ile sınandı (hızlı model 2–3 karoyu `kontrol_hizli.py`'de sınamıştı, D89).
- **Kanıt:** `[Ölçüldü]` `tb_fsm_dizi`: FSM'in her komutu (10 alan) golden'ın listesine karşı, ÖLÇEK'te golden G'si,
  s_a FSM'de hesaplanıyor; ag1–ag4 art arda, aralarında reset yok: 799 komut, 7998/7998. AG4 ile `tb_on_getirme`
  890.446/890.446 (602 DİZİ komutu), `tb_dizi_motoru` 4000/4000 (3926 kelime). Bilerek sokulan 7 FSM hatasının 6'sı
  yakalandı; yakalanmayan (BP s1'de satır karosu h yerine geçiş sayısından) D90'ın H ≤ 16 sınırı içinde eşdeğer:
  desteklenen her ağda iki sayı da 1 karo.
- **Durum:** Claude, 04.11.

### D93 — Dizili tam sistem (`sistem_dizi.v`, Adım 5b-3e): bir eğitim adımı uçtan uca
> **Özet:** Fig. 8'in bütün bloklarını içeren tam sistem bir training adımını (FP, CLU, BP, WG, ağırlık güncelleme) kendi denetleyicisiyle baştan sona çalıştırır; sonuç referans modelle bit bit aynı (ölçüm). Durum: geçerli.
- **Ne:** Fig. 8'in bütün blokları: `master_controller_dizi` (D92) + komut yürütücü + `dizi_motoru` (D91) +
  `veri_tamponu` / `agirlik_tamponu` (D80–D82) + fonksiyon motoru (Egemen'in CLU'su `fe_top` üzerinden, D60/D62;
  `wu_unit`, D41). Yürütücü:
  - ÖLÇEK: motorun G'si işin yazdığı bölgenin G register'ına (FP l → AKT[l], BP l → HATA[l−1], WG l → GRAD[l]).
  - CLU: AKT[L] kelimesi (örnek b) GMS'ten geçer → CLU (s_a komuttan, etiket yapılandırmadan) → HATA[L] kelimesi
    (l = 0, HATA[L]'nin G'si 0; CLU çıkışı SRU'dan geçmez, D30).
  - WU (l, o-karo, c): 16 sütun bankasından ağırlık kelimeleri, bank (c mod 16)'dan 9 GRAD kelimesi (GMS, G = GRAD[l]
    bölgesininki), 9 `wu_unit`, 16 bankaya geri yazma.
  - Etiketler yapılandırma portundan (`cfg_etiket`, örnek başına 4 bit). `[Çıkarım]` (Adım 4'te bellekteydi.)
- **Kanıt:** `[Ölçüldü]` `tb_sistem_dizi`: başlangıçta yalnızca AKT0 ve ağırlıklar; sistem `basla` ile bir eğitim
  adımını kendi FSM'iyle koşturuyor; bitince veri tamponunun golden'da yazılı bütün kelimeleri (aktivasyonlar,
  hatalar, CLU çıkışı, gradyanlar; 16 int8 + l), ağırlık tamponunun bütün kelimeleri (WU sonrası) ve bölge
  G'leri golden'la karşılaştırılıyor. ag1–ag4 art arda, aralarında reset yok: 4829/4829, 4774 kelime (XSIM CLI,
  davranışsal bölücü). Bilerek sokulan 6 hatanın 5'i yakalandı; yakalanmayan (WU'da ağırlığı bir çevrim geç
  yakalamak) eşdeğer: WU boyunca ağırlık okuma adresi sabit.
- **Süre (çevrim, eğitim adımı başına):** ag1 2448 (Adım 4'ün tek PE'li sistemi 25.434), ag2 3608 (Adım 4: 48.828),
  ag3 5614, ag4 9450.
- **Durum:** Claude, 04.11. `dizi/run_sim.tcl` gerçek bölücü IP'siyle (Adım 4'ün script'iyle aynı IP üretimi).

## Adım 5c — Donanımlaştırma (05.11.2026, `final/`)

3f'nin sentezi (04.11 gece): `pe_dizi` tek başına LUT 251.531, DSP 2304, BRAM 0, sentez sonrası WNS +1,067 ns
(200 MHz), vektörsüz güç 13,6 W. Sistemin geri kalanı (`pe_dizi` kara kutu; `-directive RuntimeOptimized
-no_timing_driven`, varsayılan ayarla Timing Optimization 2 sa 13 dk'da bitmedi) LUT 1.498.830 (VC709'un %346'sı),
RAMB36 496 (448'i BP s2 kayıt belleği), DSP 31, WNS −55 ns. `[Ölçüldü]` (`final/rtl/dizi/sentez.tcl`, raporlar
`sentez_cikti/`, git dışı). Nedenler (kodda): değişkene bölmeler (`/ s`), `adres()`'teki 32 bit değişkenli
çarpmalar, ön-getirmenin 256'ya 1 mux'lu saatsiz akışı. RTL simülasyonda bit bit doğru ama bu yazımla FPGA'ya
sığmıyor. Plan: (e) döngü sırası, (a) sabitler register'da, (b) sayaçlı adres, (c) kaydırmalı line buffer
(WMAX 32), (d) BP s2 kayıt belleği. Her adımda davranış aynı kalır, 6 testbench bit bit.

### D94 — FP/BP'de toplanan kanal döngüsü en içte (Psum FIFO derinliği batch'ten bağımsız)
> **Özet:** Shao döngü sırasını vermiyor → FP ve BP'de toplanan kanal döngüsü en içe alındı; böylece PE'nin kısmi toplam kuyruğunda en çok bir geçişin sonuçları bekler ve kuyruğun boyu batch'ten bağımsız olur (bizim çıkarımımız). Durum: geçerli.
- **Ne:** D85'in karo döngüleri: FP `o-karo → b → r-karo → c` (önceden `o-karo → c → b → r-karo`), BP
  `c-karo → b → m/p-karo → o` (önceden `c-karo → o → b → m/p-karo`). WG ve WU değişmedi. `ilk` / `son` aynı
  (toplanan kanalın ilki / sonuncusu). `master_controller_dizi.v`'de sayaç iç içeliği FP/BP için k1 en içte;
  golden `dizi_sistem_golden.py` `is_komutlari()`.
- **Neden:** Eski sırada toplanan kanal batch'in ve satır karosunun dışındaydı: her PE bir sonraki kanal gelene
  kadar bütün batch'in kısmi toplamlarını tutmalıydı, B × ⌈Ho/16⌉ × T kayıt. Test ağlarında ≤ 48 (FIFO 64),
  CIFAR VGG16 benzeri ağda (batch 256, 32×32) ≈ 256 × 2 × 34 ≈ 17.400 kayıt, PE başına; hiçbir FPGA'ya sığmaz.
  Yeni sırada PE başına en çok bir geçişin çıkışları bekler (T ≤ W + 4), batch'ten bağımsız. Çevrim maliyeti yok:
  ön-getirme her geçişte zaten yeni bir harita ve sütun ağırlıkları yüklüyor (D90).
- **Kanıt:** `[PDF tam]` III-A: "The Psum FIFO queue saves the partial sum of convolution until the final outputs
  are obtained" (PE içinde, Fig. 2); döngü sırasını Shao vermiyor. `[Çıkarım]` PE içi bir kuyruğun batch'le
  büyümemesi gerekir. `[Ölçüldü]` golden: PE başına en çok bekleyen geçiş 1 (ag1–ag4; eski sırada B × karo).
  Beklenen veri ve ağırlık dosyaları değişmedi (yalnızca `komutlar_dizi.txt`, `onget_izi.txt`). XSIM CLI:
  `tb_fsm_dizi` 7998/7998, `tb_on_getirme` 890446/890446, `tb_dizi_motoru` 4000/4000, `tb_sistem_dizi`
  4829/4829, 21120 çevrim (önceki sırayla aynı). Eski FSM yeni vektörlere karşı: 730 hata / 7998 (test sırayı
  yakalıyor). `tb_pe_dizi`, `tb_grup_kurucu` bu değişiklikten etkilenmiyor (kendi vektörleri).
- **FIFO derinliği (D12, D74):** 64 kalıyor; T ≤ 64 olan her harita için batch'ten bağımsız yeter (WMAX 32'de
  T ≤ 36). (c) adımında WMAX'e göre yeniden boyutlanacak.
- **Durum:** Claude, 05.11.

### D95 — Komut sabitleri basla'da register'a, "/ s" kaydırma (Adım 5c-a)
> **Özet:** Katman boyutlarından türeyen değerler her çevrimde değil komut başında bir kez hesaplanıp register'da tutulur; stride 1 ya da 2 olduğu için bölme bir kaydırmaya indi. Davranış aynı; donanım etkisi D96 ile birlikte ölçüldü (bizim tercihimiz). Durum: geçerli.
- **Ne:** `on_getirme.v` ve `dizi_motoru.v`: katmanın boyutları (cin, cout, h, w, s, p, Ho, Wo), ön-getirmede
  etkin satır/sütun sayıları (nr, nc ≤ 16) ve akış boyu T, motorda ReLU bayrakları komutun `basla`'sında komut
  girişlerinden bir kez hesaplanıp register'da tutulur. `s ∈ {1, 2}` olduğundan Ho = (H + 2p − 3)/s + 1 bir
  kaydırma: s2 ? ((H + 2p − 3) >> 1) + 1 : H + 2p − 2. `s·z` çarpımı da mux (s2 ? 2z : z). Önceden bu değerler
  her çevrimde `ll`'den 32 bit `integer` aritmetiğiyle, değişkene bölmeyle hesaplanıyordu.
- **Neden:** 3f sentezinde `/ s` her modülde ayrı bir 32 bit kombinasyonel bölücüye dönüşüyordu (Adım 5c girişi).
  Değerler komut boyunca sabit; Shao'nun FSM'i PE'leri ve ön-getirmeyi "according to different training phases"
  yapılandırıyor (IV), yani komut başında yapılandırma. `[Çıkarım]`
- **Varsayım:** s ∈ {1, 2} (3×3 conv, D87; Shao Fig. 3–5 yalnızca s1 ve s2). s başka bir değer alırsa s1 gibi
  davranır; test ağları ve VGG16 benzeri ağ yalnızca 1 ve 2 kullanıyor.
- **Kanıt:** `[Ölçüldü]` XSIM CLI: `tb_on_getirme` 890446/890446, `tb_dizi_motoru` 4000/4000, `tb_sistem_dizi`
  4829/4829 (21120 çevrim, öncekiyle aynı). Mutasyon: BP s2'de T − 1 → 210 hata; ReLU-geri maskesinin katmanı
  bir kayık → 1462 hata (ikisi de yakalandı). Kaynak etkisi ayrı ölçülmedi: tam sistem sentezi 1,5 sa ve
  13 GB sürüyor; (a) + (b) birlikte ölçülecek.
- **Durum:** Claude, 05.11.

### D96 — Adresler sayaçla, çarpımlar yalnızca komut başında (Adım 5c-b)
> **Özet:** Tampon adresleri her çevrimde çarpmayla değil sayaçla üretilir; çarpımlar yalnız komut başında. Davranış aynı, donanım küçüldü (bizim tercihimiz, ölçüm). Durum: geçerli.
- **Ne:** D81'in adres formülü (taban + ((b·n_karo + karo)·⌈H/16⌉ + satır/16)·W + x) artık her çevrimde ve her
  bank/satır için ayrı ayrı 32 bit `integer` çarpımlarıyla hesaplanmıyor:
  - `on_getirme.v`: bölge tabanları (AKT[l−1], HATA[l]), ağırlık adresi, WG'nin 3 aktivasyon satırının ve hata
    satırının satır payı `basla`'da bir kez (AW bit). FP/BP SATIR'da 16 bankın adresi aynı (satır = 16·tur + k,
    k < 16 → satır/16 = tur) ve ardışık: taban + `o_say` (her SATIR çevriminde +1). WG: taban + satır payı + x.
  - `dizi_motoru.v`: yazma tabanı (FP AKT[l], BP HATA[l−1], WG GRAD[l]) ve BP maske tabanı (AKT[l−1]) `basla`'da;
    akışta taban + sütun (BP s2: satır bloğu 2z − 1 / 2z / 2z + 1 → −W / 0 / +W). Bank = satır[3:0].
  - `sistem_dizi.v`: CLU adresleri taban + b; WU adresleri komut alanlarından tek kopya.
  - Adres AW bitte sarar; önceki 32 bit hesabın alt AW biti ile aynı (yalnızca + ve ·).
- **Neden:** 3f sentezinde `adres()` motorda 48, ön-getirmede 16'dan fazla kopya 32 bit değişkenli çarpıma
  dönüşüyordu (sistemde yalnızca 31 DSP). Donanımda adres üreteci sayaç + toplayıcıdır. `[Çıkarım]`
- **Kanıt:** `[Ölçüldü]` XSIM CLI: `tb_on_getirme` 890446/890446, `tb_dizi_motoru` 4000/4000, `tb_sistem_dizi`
  4829/4829 (21120 çevrim). Mutasyon: WU GRAD adresinde c/16 yok → 78 hata; BP ağırlık adresinde c-karosu yok →
  8250 hata (yakalandı). BP s2'de ikinci satır bloğunun +W payı 0 → yakalanmadı: H ≤ 16 sınırında (D90) satır
  hep ilk blokta, eşdeğer. Aynı nedenle WG satır payı ve hata satırı payı bugünkü testlerde hep 0; bu yollar
  (c) adımının H = 32'lik test ağıyla kapsanacak.
- **Durum:** Claude, 05.11.

**Ara ölçüm, (a) + (b) sonrası sistem sentezi (05.11 gece):** aynı ayarlar (`pe_dizi` kara kutu, RuntimeOptimized,
`-flatten_hierarchy none` ile modül başına doğru döküm; `sentez.tcl` `duzlestir`). LUT 1.498.830 → 1.315.312
(−%12), TNS −656.210 → −208.706 ns, WNS −55,3 → −54,5 ns, RAMB36 ve DSP aynı (496 + 16 RAMB18, 31). Modül başına:
`dizi_motoru`'nun kendi mantığı 930.251 LUT (toplamın %71'i; 448 RAMB36'lık BP s2 kayıt belleği de burada),
`on_getirme` 127.357, 16 LMS + 32 GMS grubu ≈ 167.000, CLU 11.834, FSM 338. `[Ölçüldü]` Bu koşu (c)'yi içermiyor.
Sonuç: asıl alan motorun yazma/seçme mantığında; (d) ve ardından motorun çıkış yolu ele alınmalı. Sentez 56 dk;
sentez sonrası `report_power` iki koşuda da 25 dk'dan fazla ilerlemedi, durduruldu (güç place & route'tan alınacak).

### D97 — Ön-getirmede satır başına line buffer, WMAX 32 (Adım 5c-c)
> **Özet:** Shao ön-getirmenin PE'lere veriyi satır satır bir line buffer'la verdiğini anlatıyor → haritanın tamamını register'da tutmak yerine 33 satırlık bir line buffer kullanıldı; harita genişliği 32'ye (CIFAR-10) çıktı, yükseklik sınırı kalktı (makale/şekil, ayrıntılar bizim çıkarımımız). Durum: geçerli.
- **Ne:** `on_getirme.v`: Haritanın tamamını tutan yazmaç dizisi (LR / LRW / LE) ve her tap'i 256'ya 1 mux'la okuyan
  akış kaldırıldı. Yerine:
  - **Pencere:** LP = 33 satırlık line buffer; satır K, harita satırı `taban + K`'yı tutar (FP s1 16z − p, FP s2
    32z − p, BP s1 16z − 2 + p, BP s2 16z − 1). Her satır W × 8 bit bir bellek (1 yazma, 2 okuma portu: s2'de
    çift ve tek sütun). Haritanın dışındaki satırlar (`r_satir_gec`, `basla`'da) 0 okunur.
  - **Yazma:** SATIR okumasında bank k'nin kanal baytı, harita satırı 16·tur + k pencereye düşüyorsa satır
    16·tur + k − taban'a, sütun x'e yazılır.
  - **Okuma:** her çevrimde tek sütun (iki port), sütun t'den (FP s1 t − p, s2 2t − p ve 2t − 1 − p, BP s1
    t − 2 + p, BP s2 t − 1). PE satırı i'nin q. tap'i sabit kablolu pencere satırına bağlı (s1 i + q, FP s2 2i + q,
    BP s2 q = 2 ? i : i + 1). Mux yalnızca mod seçimi kadar.
  - **WG:** 3 aktivasyon satırı ve hata satırı birer W × 128 bit bellek (`lw`, `le_m`).
  - `WMAX` 16 → 32 (`on_getirme.v`, `dizi_motoru.v`); H için sınır yok (satır karoları). Test ağı AG5 (golden'da,
    `adim5_vektorleri/ag5/`): 32×32 giriş, s1/s2, p 0/1, 6 katman, 223 komut. Testbench'lerde `LMAX` 4 → 8.
- **Neden:** 3f sentezinde haritanın tamamı yazmaçtı ve her PE tap'i 256'ya 1 mux'tan okunuyordu; bu yapıyla
  harita 16×16'dan büyüyemiyordu (CIFAR 32×32). Shao Fig. 2 / III-A: ön-getirme "line buffer" ile PE dizisine
  satır satır veri akıtıyor. `[PDF şekil]` `[Çıkarım]` Satır başına bellek ve sabit kablolu tap'ler bu yapının
  donanımdaki karşılığı.
- **Kanıt:** `[Ölçüldü]` XSIM CLI (5 ağ): `tb_on_getirme` 1595333/1595333 (759 DIZI komutu), `tb_fsm_dizi`
  10230/10230 (1022 komut), `tb_dizi_motoru` 10001/10001, `tb_sistem_dizi` 10961/10961 (34584 çevrim). Mutasyon
  (yakalandı): BP s2 pencere tabanı −1 → 0 (5176 hata), BP s2 tap satırı (1856), pencere dışı satır 0'lanmıyor
  (1642), WG'de geçersiz satır 0'lanmıyor (398), BP s1 sütun bir kayık (6572), motorda BP s2 ikinci bloğun +W payı
  0 (1850; D96'da H ≤ 16 yüzünden kaçan mutant artık yakalanıyor).
- **Bilinen sınır:** FP s2 penceresinin z ≥ 1 tabanı (32z − p) test edilmiyor: mutant (32z → 16z) yakalanmadı.
  Bu yol yalnızca H ≥ 34'lük s2 katmanında çalışır (Ho > 16). Test ağlarında da VGG16 benzeri CIFAR ağında da
  (D87) en büyük H 32, yani kullanılmıyor.
- **PE Psum FIFO (D94):** T ≤ W + 4 = 36 ≤ 64; derinlik 64 kalıyor.
- **Durum:** Claude, 05.11. Kaynak etkisi (c) + (d) sonrası sentezde ölçülecek.

### D98 — BP s2 son geçişinin çıkışları PE'nin Psum FIFO'sunda (ayrı kayıt belleği kaldırıldı, Adım 5c-d)
> **Özet:** Shao BP stride 2'de Psum FIFO'nun dört kısmi toplamı birlikte aldığını söylüyor (III-A) → son geçişin çıkışları da ayrı bir bellek yerine PE'nin kendi FIFO'sunda bekletilir; 448 BRAM'lık ayrı bellek kalktı (makale, ölçüm). Durum: geçerli.
- **Ne:** BP s2'de PE bir çevrimde 4 çıkış (çift-çift, çift-tek, tek-çift, tek-tek) üretiyor; LMS ve tampon satır
  başına çevrimde bir grup aldığı için son geçişin çıkışları bekletilmeli. Önceden `dizi_motoru.v`'de satır başına
  ayrı bir kayıt belleği vardı (`bufr`, 16 × 18 × 2048 bit; sentezde 448 RAMB36, VC709'un %30'u). Artık son geçişin
  çıkışları da ara geçişlerdeki gibi PE'nin kendi Psum FIFO'suna (128 bit = 4 şerit, D74) yazılıyor. Akıştan sonra
  motor FIFO başını (`pe_dizi` yeni çıkışı `ps_bas_flat`) okuyor, kayıt q'nun 4 şeridi (ve 8'den fazla satırda
  iki yarısı) bitince çıkarıyor. Boşaltma sırası ve çevrim sayısı aynı.
- **Kanıt:** `[PDF tam]` III-A (Fig. 4(b) açıklaması): "The Psum FIFO queue receives four partial sums in parallel
  when the PE works in this case." `[Çıkarım]` FIFO başının PE dışına (satırın LMS'ine) çıkması Fig. 2'deki Psum
  FIFO'nun yorumu; Shao boşaltma sırasını vermiyor. FIFO'da bir geçişten fazlası beklemez (D94): T − 1 ≤ 17 ≤ 64.
  `[Ölçüldü]` XSIM CLI (5 ağ): `tb_dizi_motoru` 10001/10001 (iş sonunda FIFO boş, taşma / eksik yok),
  `tb_sistem_dizi` 10961/10961, 34584 çevrim (D97 ile aynı), `tb_pe_dizi` 2363392/2363392 (yeni port, davranış aynı). Mutasyon (yakalandı): FIFO'dan
  hiç çıkarılmıyor (3214 hata), çıkarma şerit 3 yerine 2'de (2229), son geçişte FIFO'ya yazılmıyor (3283).
- **Durum:** Claude, 05.11.

**Ara ölçüm, (c) + (d) sonrası sistem sentezi (05.11 gece):** LUT 1.315.312 → 1.235.919, RAMB36 496 → 48 (D98),
`on_getirme`'nin kendi mantığı 14.997 LUT (D97; GMS takımı hariç), WNS −53,9 ns. `dizi_motoru`'nun kendi mantığı
hâlâ 893.203 LUT. `[Ölçüldü]` Önce tahmin edilen neden (BP s2 şerit seçiminin 8 bitlik sayaçla 256'ya 1 mux'a
açılması) yalnızca ~37k LUT'luk etki gösterdi (yine de düzeltildi, D99). Checkpoint'te motorun kendi seviyesindeki
LUT hücreleri sinyal adına göre sayıldı: ~1.024.000 hücre `v_yaz_veri` (tampona yazma), ~55.000 `lms`, gerisi
< 10.000. Sentez 33 dk, bellek tepesi 7,2 GB (önceki 56 dk, 13,2 GB).

### D99 — Motorun çıkış yolu: tampona yazma bank tarafından, değişken indisli seçimler daraltıldı (Adım 5c)
> **Özet:** Tampona yazma seçimi satır tarafından değil bank tarafından yapılır; mimari aynı, yalnız seçicilerin yazımı değişti ve donanımın en büyük kalemi küçüldü (bizim tercihimiz, ölçüm). Durum: geçerli.
- **Ne:** `dizi_motoru.v`:
  - **Tampona yazma (asıl kalem):** önceden her satır kendi B_bank'ına değişken indisle yazıyor, ReLU-geri
    maskesini de değişken indisle 16 bankın GMS çıkışından seçiyordu. Artık bank kb kendi kaynağını seçiyor:
    B_bank'ı kb olan son geçerli satır (önceki "son yazan kazanır" ile aynı), veri 16'ya 1; maske kb'nin kendi
    GMS çıkışı (maske aynı banktan okunduğu için değişken seçim gereksiz).
  - BP s2 boşaltmasında şerit `ds[1:0]` ile (4'e 1; önceden 8 bitlik `ds` × 32 → 256'ya 1), WG akümülatörü
    `akum_sec` ile 9'a 1 (önceden 4 bitlik `wq` × 32 → 16'ya 1, komşu PE'ye taşan indisler dahil).
- **Neden:** Mimari aynı (satır başına SRU → tampon bankı, D79/D83); yalnızca seçicilerin yazımı. `[Çıkarım]`
- **Kanıt:** `[Ölçüldü]` yukarıdaki LUT dökümü. XSIM CLI (5 ağ): `tb_dizi_motoru` 10001/10001, `tb_sistem_dizi`
  10961/10961, 34584 çevrim (aynı). Mutasyon: maske kaynak satırın bankından (kb yerine) → 2986 hata (yakalandı).
  Kaynak etkisi aşağıda (D100 ile birlikte ölçüldü).
- **Durum:** Claude, 05.11.

### D100 — Tek GMS takımı: tampon okuma portunda bank başına bir GMS (Fig. 6)
> **Özet:** Fig. 6'da tampon ile PE arasında tek bir GMS bloğu var → üç ayrı GMS takımı yerine tampon okuma portunda tek bir takım kullanılır; maske, CLU ve ağırlık güncelleme okumaları da aynı takımdan geçer (şekil, paylaşımı bizim çıkarımımız). Durum: geçerli.
- **Ne:** Önceden aynı tampon okuma portunun çıkışını üç ayrı 16'lık `gms_group16` takımı işliyordu: ön-getirmede
  (PE'ye giden veri, D78), motorda (ReLU-geri maskesi AKT[l−1], D86) ve yürütücüde (CLU'nun AKT[L]'si, WU'nun
  GRAD'ı). Tamponun tek okuma portu olduğundan üçü hiçbir zaman aynı anda gerçek veri işlemiyordu. Artık yalnızca
  ön-getirmedeki takım var; G, okuma portunu bir önceki çevrimde kullanan birimin G'si (veri bir çevrim sonra
  geldiği için sahip bir register'da): ön-getirmenin yükleme fazı → kendi G'si, motorun maske okuması →
  G_akt[l−1], yürütücü → CLU'da G_akt[L], WU'da G_grad[l].
- **Kanıt:** `[PDF şekil]` Fig. 6: tek "SRU (GMS)" bloğu, Buffer → GMS → PE yolunda; `[PDF tam]` III-B: "Before
  the int8 values are passed to PEs for the next stage computation, they need to be scaled by the second stage
  (GMS)". `[Çıkarım]` Maske ve CLU / WU okumalarının da aynı GMS'ten geçmesi Fig. 6'da yok; veri aynı tampondan
  geldiği için ortak kullanıldı. Fig. 6'ya önceki yapıdan daha yakın (iki ek takım şekilde yoktu).
  `[Ölçüldü]` XSIM CLI (5 ağ): `tb_on_getirme` 1595333/1595333, `tb_dizi_motoru` 10001/10001, `tb_sistem_dizi`
  10961/10961, 34584 çevrim. Mutasyon: maske G'si ön-getirmenin G'si → 3817 hata; yürütücünün G'si seçilmiyor →
  3426 hata (yakalandı). Sahibin register'sız (aynı çevrimin) seçimi → yakalanmadı: bugünkü komut akışında sahip
  hiçbir zaman bir okuma ile verisinin arasında değişmiyor (ön-getirmenin son verisi D_BEKLE'de, motorun son maske
  verisi M_SON'da, sonraki okuma ancak yeni komutla), iki yazım eşdeğer; register'lı hâl her akış için doğru
  olduğundan o tutuldu.
- **Durum:** Claude, 05.11.

### D103 — VGG ölçeği parametreler: kanal ve batch alanları 16 bit, LMAX 15, AW 13 (Faz 2)
> **Özet:** D101'deki VGG16 benzeri ağın (14 katman, 512 kanal, NITI'nin batch 256'sı) donanımın yapılandırma alanlarına sığması için alanlar genişletildi (katman alanı 4 bit, en çok 15 katman); tampon boyu Shao'nun BRAM sayısına yakın seçildi. Bu ölçekte veri çip üstüne sığmaz, harici bellek yok (bizim çıkarımımız, ölçüm). Durum: geçerli.
- **Ne:** VGG16-like'ın (D101: 14 katman, 512 kanal, batch 256) donanımın yapılandırma alanlarına sığması için:
  - `cfg_cin`, `cfg_cout` katman başına 8 → 16 bit; `cfg_batch` 8 → 16 bit; komutun k1'i (FP/BP kanal, WG o-karo,
    WU kanal) 8 → 16 bit. `cfg_h/w/s/p/relu/sw`, b, k0, z 8 bitte kaldı (VGG16-like'ta en çok 32, 255, 32, 1).
  - FSM sayaçları (CW) 8 → 16 bit. **Hata düzeltmesi:** `karo()` 8 bitte n + 15 hesaplıyordu, n ≥ 241'de taşıyordu
    (karo(255) = 0); artık 17 bit.
  - LMAX 4 (FSM'de 8) → 15 (4 bitlik katman alanının sınırı), BMAX 8 → 256, AW 9 → 13 (tampon bank başına 8192
    kelime; tahmin ≈ 832 RAMB36, Shao Table I 896 — Shao tampon boyutu vermiyor, kıyaslanabilir boyut `[Çıkarım]`).
  - Sentez ve 4 testbench artık aynı parametrelerle (önceden sentez LMAX 4, testbench'ler 8).
  - Testbench'lerdeki komut dizileri 1024 → 32768, katman başına G dizileri 9 → 16; aşılırsa `$fatal` (önceden
    sessizce taşardı).
- **Sınırlama (değişmedi):** batch 256'lık VGG16-like'ın çalışma kümesi tampona sığmaz (ağırlıkları bile ≈ 118 Mbit = 14.756.544 × 8 bit; 22.12'ye kadar burada yanlışlıkla 151 yazıyordu,
  VC709'un BRAM'i ≈ 54 Mbit); harici bellek (DDR) yok, Shao da anlatmıyor.
- **Kanıt:** `[Ölçüldü]` XSIM CLI, ag1–ag5: `tb_fsm_dizi` 10230/10230, `tb_on_getirme` 1595333/1595333,
  `tb_dizi_motoru` 10001/10001, `tb_sistem_dizi` 10961/10961 (34584 çevrim, aynı). Yeni AG6 (golden'da;
  3 → 40 → 33 → 48 → 36 → 20 → 17 → 16 → 10 kanal, 32×32 → 1×1, batch 4, 8 katman, D101'in 2×2 → 1×1 s2 sonu; 7060 komut,
  bank başına 3307 adres) dahil ag1–ag6: `tb_fsm_dizi` 80832/80832 (8082 komut), `tb_on_getirme` 25054785/25054785,
  `tb_dizi_motoru` 57957/57957, `tb_sistem_dizi` 65142/65142 (411757 çevrim). İlk kez denenen birleşimler: 3 kanal
  karosu × iki satır karosu, batch 4, 8 katman, 1×1 çıkışlı s2 son katman.
- **Ek (18.12): ölçek doğrulaması, ag7 ve ag8.** `[Ölçüldü]` XSIM CLI (davranışsal bölücü; testte CLU atlanıyor),
  `tb_dizi_motoru` ag1–ag8: 129927/129927 (21459 DİZİ komutu, 129701 kelime; ag1–ag6 57957'ydi), 14 dk 42 sn.
  - ag7: 3 → 64 → 64 kanal, 32×32, sonra s2 zinciriyle 1×1×10; 7 katman, batch 1, 2526 komut, bank başına 1402 veri /
    396 ağırlık kelimesi.
  - ag8: 3 → 64 (8×8) → 256 (s2, 4×4) → 256, sonra 1×1×10; 5 katman, batch 1, 17574 komut, bank başına 3403 veri /
    5404 ağırlık kelimesi.
  - İlk kez denenen: 64 ve 256 kanal (önce en çok 48), 32×32'de 64 kanal karosu, ağırlık tamponunun %66'sı.
  - Kapsam dışı (sığmıyor, ön hesap `[Ölçüldü]`): 512 kanal (512→512 ağırlığı tek başına bank başına 16384 kelime >
    8192, RTL sınırı); ag8 batch 4'te 53982 komut > testbench KMAX 32768; VGG16-like hiçbir batch'te. Batch 256 ve
    512 kanal RTL'de koşulmadı, tez sınırlaması olarak kalıyor.
  - **Kapsam (batch × kanal):** batch > 1 yalnız 48 kanala kadar doğrulandı (ag1–ag6: batch 1–4, en çok 48 kanal; ag6
    batch 4 / 48 kanal); 64 ve 256 kanal yalnız batch 1'de (ag7, ag8). Batch > 1 ile > 48 kanal birlikte hiç koşulmadı.
    Ölçüde tez cümlesi: "batch 256 test edilmedi" değil, "batch > 1 yalnız 48 kanala kadar doğrulandı".
  - **Regresyon bayrağı (18.12):** ag7/ag8 yalnız `+OLCEK` plusarg'ıyla koşar (`run_sim.tcl`'de `set olcek 1`); varsayılan
    ag1–ag6, 57957/57957. Gerekçe: durma kuralı yüzünden RTL değişmiyor, her koşuya eklenen ~9 dk bir şey korumuyor;
    vektörler repo'da kalıyor (iddia tekrarlanabilir). `[Ölçüldü]` XSIM CLI: bayraksız 57957/57957 (6 dk 11 sn), bayraklı
    129927/129927 (14 dk 47 sn). `run_sim.tcl` yolu (GUI) koşulmadı; property adı Vivado batch'te doğrulandı.
  - Bu test motoru (ön-getirme + dizi + grup + LMS + yazma) sınar; CLU, WU ve FSM'i değil (`tb_sistem_dizi`'ye
    eklenmedi). Vektörler `golden/system_array/vectors/ag7`, `ag8` (21 + 24 MB; golden ag7 için ~19 dk).
  - Durum: Ego "Evet, koş" (18.12); yazan ve koşan Claude.
- **Durum:** Claude, 05.11.

### D104 — PE'de gereksiz sıfırlama kapıları kaldırıldı (Faz 3, yazım küçültmesi)
> **Özet:** PE'de seçilmeyen çıkışları 0'a çeken gereksiz kapılar kaldırıldı; Shao Fig. 2'de böyle kapılar yok ve bu çıkışları kimse okumuyor. Davranış aynı, PE küçüldü (şekil, ölçüm). Durum: geçerli.
- **Ne:** (1) `pe_birlesik.v`: seçili olmayan modda `cikis_flat` / `g_flat`'ı 0'a çeken kapılar kalktı; çıkış
  `{m5, m4, top2, bp2 ? top1 : top2}`, akümülatörler doğrudan. (2) `pe_dizi.v`: Psum FIFO başının üst şeritlerini
  (1–3) BP s2 dışında 0'a çeken 96 bitlik mux kalktı. İlk geçişte kısmi toplamı 0 yapan `ps_sec` ve `b_gec`
  sıfırlamaları (işlevsel) kaldı.
- **Neden:** Shao Fig. 2'de bu kapılar yok; tüketiciler moda göre doğru şeridi zaten seçiyor (motor FP / BP s1'de
  şerit 0, BP s2'de 4 şerit, WG'de akümülatör; pe_birlesik'te port 3'ü yalnızca FP/BP zincir başı (0,0) ve BP s2'nin
  zincir başları seçer). Tek PE ölçümü (sentez, `flatten none`): 1006 → 622 LUT. Mimari aynı. `[Ölçüldü]` `[Çıkarım]`
- **Kanıt:** `[Ölçüldü]` Egemen'in 7 PE testi (kendi vektörleri, kabuklarla) 38/38, 38/38, 34/34, 24/24, 32/32, 5/5,
  5/5; `tb_pe_dizi` 2363392/2363392 (referansı kısmi toplamı kendisi kurduğu için (2)'yi bağımsız sınar);
  `tb_dizi_motoru` 57957/57957, `tb_sistem_dizi` 65142/65142 (411757 çevrim, aynı). Not: `tb_pe_dizi`'nin referansı
  `pe_birlesik`'in kendisi, (1) için tek başına kanıt değil. Mutasyon (yakalandı): FP/BP s1'de şerit 0 = top1 →
  PE testlerinde 21–32 hata; (2)'de şerit 1 b_gec yerine a_ps → 430043 hata; şerit 0 a_ps yerine b_gec → 1895162 hata.
  Kaynak etkisi Faz 3 ölçüm kapısı A'da (sentez, eğitim koşuları arasında).
- **Durum:** Claude, 05.11.

### D105 — MAC'in 3'e 1 seçicisi DSP48E1'in Z seçicisinde (Faz 3 adım 3, yazım küçültmesi)
> **Özet:** MAC'in üç girişten birini seçen mux'u DSP bloğunun kendi iç seçicisine taşındı; Shao'nun düşük LUT sayısı da böyle bir kullanımı düşündürüyor. Davranış aynı, PE başına LUT yarıdan aza indi (bizim çıkarımımız, ölçüm). Durum: geçerli.
- **Ne:** Yeni `final/rtl/pe/mac_dsp.v`: P = Z + A·B tek bir DSP48E1'de; Fig. 2'nin port 3'ü (Psum FIFO) → C girişi
  (Z = 011), port 4 (soldaki MAC'in sonucu) → PCIN, DSP zinciri (Z = 001; c = 0'da ve BP s2'nin c = 2'sinde 0,
  Z = 000), port 5 (kendi sonucu, WG) → P geri beslemesi (Z = 010). `pe_birlesik.v` artık mac_dsp kullanıyor;
  Egemen'in `mac.v`'si kendi 5 PE devresi (ASIL testler) için değişmeden duruyor. Çıkış P[31:0]: 48 bitlik toplamın
  alt 32 biti 32 bitte sarmalı toplamla aynı (+ ve · modüler).
- **Simülasyon notu:** Xilinx `glbl` modülü simülasyonun ilk 100 ns'inde GSR'yi tutar; DSP'nin P register'ı ilk
  hesabı kaçırır (yalnızca simülasyonda; donanımda GSR konfigürasyon sırasında biter). Bu yüzden `mac_dsp.v`'de
  `SIM_DAVRANISSAL` tanımlıyken aynı veri yolunun davranışsal hâli kullanılır; Vivado `run_sim.tcl`'leri bunu tanımlar
  (`xsim.compile.xvlog.more_options -d SIM_DAVRANISSAL`). Sentez her zaman primitifi kullanır.
- **Neden:** Tek PE sentezi (`flatten none`): 622 → 273 LUT, DSP 9 (aynı). Shao Table I: LUT 171k, DSP 2324 — DSP'nin
  iç seçicisinin kullanıldığını düşündürüyor `[Çıkarım]`. Mimari aynı (Fig. 2'nin 3 girişi ve seçim kuralı).
- **Kanıt:** `[Ölçüldü]` Egemen'in 7 PE testi hem primitifle (XSIM CLI, unisims_ver, ROC_WIDTH = 0'lı glbl) hem
  davranışsal modelle 38/38, 38/38, 34/34, 24/24, 32/32, 5/5, 5/5 (orijinal glbl ile primitifte her testte tam 1 hata,
  ilk kontrol — GSR hipotezi ROC_WIDTH = 0 ile doğrulandı). Mutasyon (PE testleri, yakalandı): port 4'te Z = P →
  166 hata; PCIN yanlış komşudan → 134; BP s2'nin B zincirinde 0 yerine PCIN → 24. Sistem testleri (davranışsal
  modelle; 2304 primitifle XSIM'de `tb_pe_dizi` tek başına 46 dakikayı geçti, durduruldu): `tb_pe_dizi`
  2363392/2363392, `tb_dizi_motoru` 57957/57957, `tb_sistem_dizi` 65142/65142 (411757 çevrim, aynı). Primitif ile
  davranışsal model PE testlerinde aynı; sistem testlerinin sınadığı bağlantılar (zsel, PCIN zinciri) iki modda ortak.
- **Durum:** Claude, 05.11–06.11.

### D106 — Motorda zamanlama: komut başı sınırlar register'da, LMS önüne P aşaması (Faz 4)
> **Özet:** 200 MHz'i zorlayan uzun yolu kısaltmak için komut başında sınırlar register'a alındı ve LMS'in önüne bir boru hattı aşaması eklendi; komut başına 1 çevrim uzar, sonuç aynı (bizim tercihimiz, ölçüm). Durum: geçerli.
- **Ne:** `dizi_motoru.v`: (1) Etkin satır/sütun sayıları (nr, nc) ve BP s2'nin satır/sütun sınırları, satır payı eşiği
  komutun `basla`'sında bir kez register'a (r_nr, r_nc, r_umin = p − 32z, r_umax = h + p − 32z, r_vmax = w + p,
  r_p16 = p + 16); boşaltmada satır içi u = 2i + ds[1], sütun v = 2q + ds[0] ile küçük karşılaştırmalar (önceden her
  satırda 32 bit R = 2(16z + i) + ds/2 − p, e = R − 32z). (2) Aşama A'nın çıkışları (grup, geçerli, adres, maske adresi,
  bank) bir P register'ında; LMS, global G'ye gönderim ve maske okuması P'den, B bir çevrim sonra. Son grup için
  M_SON'dan önce bir bekleme durumu (M_BEK): DIZI komutu başına +1 çevrim, veri aynı.
- **Neden:** (c) + (d) sonrası sistem sentezinde en kötü yol r_h → BP s2 sınır kontrolü → A_gec → LMS → global G'nin
  CE'si, 72 mantık seviyesi, WNS −18,2 ns (200 MHz). Shao 200 MHz'de çalışıyor (IV); boru hattının ayrıntısını vermiyor.
  `[Çıkarım]`
- **Kanıt:** `[Ölçüldü]` XSIM CLI, ag1–ag6: (1) sonrası `tb_dizi_motoru` 57957/57957, `tb_sistem_dizi` 65142/65142
  (411757 çevrim); (2) sonrası `tb_dizi_motoru` 57957/57957, `tb_sistem_dizi` 65142/65142, 419000 çevrim
  (= 411757 + 7243 DIZI komutu, beklenen +1). Mutasyon (`tb_dizi_motoru`, yakalandı): r_umax bir fazla → 3339 hata;
  satır payı eşiği p + 15 → 4725; B'nin adresi P yerine A'dan → 51203. Zamanlama etkisi Faz 3/4 sentezinde.
- **Durum:** Claude, 06.11.

**Faz 3/4 ölçümü (D103–D106 sonrası sentez, 06.11 gece; `flatten none`, sistem RuntimeOptimized):** `pe_dizi` LUT
315.801 → 148.214 (PE başına 862 → 271; LUTRAM 44.032 aynı), DSP 2304, WNS +1,000 ns. Sistem parçası LUT 274.397
(motorun kendi mantığı 68.284, on_getirme 86.405 — 16 GMS'i dahil, 16 LMS ≈ 97k), RAMB36 824 (AW 13; tahmin 832),
DSP 55, WNS −12,234 ns (önceki −18,198; en kötü yol artık P_grup → LMS → global G'nin CE'si, 51 seviye). **Toplam:**
LUT 422.611 (VC709'un %97,6'sı; Shao 171.248), RAMB36 824 (%56; Shao 896), DSP 2.359 (Shao 2.324). `[Ölçüldü]`
Kapı B: hedef ~%85 tutmadı → Ego kararı (LMS/GMS yazım küçültmesi ya da bitirme yolu). Sentez süresi pe_dizi 8 dk 43 sn,
sistem 9 dk 19 sn, bellek tepesi 6,6 GB.

### D107 — LMS'in B çıkışı global G'ye bir register üzerinden (Faz 4, zamanlama)
> **Özet:** LMS'in bit genişliği çıkışı ortak üssü hesaplayan birime bir register üzerinden gider; ortak üs iş sonunda okunduğu için sonuç değişmez, en uzun yol kısalır. Bu adımdan sonra en kötü yol CLU → bölücü (bizim tercihimiz, ölçüm). Durum: geçerli.
- **Ne:** `dizi_motoru.v`: P aşamasındaki LMS'in B'leri ve geçerli bitleri (Q_B, Q_gec) bir register'dan sonra
  `global_max_reducer16`'ya gider. G yalnızca işin sonunda (ÖLÇEK, bitti'den sonra) okunduğu için bir çevrim gecikme
  sonucu değiştirmez; son gönderim M_SON çevrimine düşer, çevrim sayısı değişmez.
- **Neden:** D106 sonrası sentezde en kötü yol P_grup → LMS → G'nin CE'si (51 seviye, WNS −12,2 ns). `[Çıkarım]`
- **Kanıt:** `[Ölçüldü]` `tb_dizi_motoru` 57957/57957, `tb_sistem_dizi` 65142/65142 (419000 çevrim, aynı). Mutasyon:
  gönderim P'den, B Q'dan (hizasız) → 14 hata (yakalandı). Zamanlama etkisi bir sonraki sentezde.
- **Regresyon (D104/D105 etkisi, aynı commit):** Adım 4 (`final/rtl/sistem/run_sim.tcl`) listesine `mac_dsp.v` +
  `SIM_DAVRANISSAL`; `tb_pe_birlesik` ve `tb_veriyolu` yalnızca modun okunan şeritlerini karşılaştırıyor (D104
  sonrası seçilmeyen şeritler 0 değil). XSIM CLI: `tb_fsm` 6206, `tb_sru_buyuk` 8508, `tb_pe_blok` 380490,
  `tb_pe_birlesik` 80357, `tb_veriyolu` 71048, `tb_sistem` 21415 — altısı PASS (run_sim.tcl'deki beklenenlerle aynı).
- **Tam regresyon (Faz 7, 06.11 öğleden sonra):** kalan dört klasör XSIM CLI ile, run_sim.tcl'lerin dosya listeleriyle
  (bölücü davranışsal model): sru `tb_bm_official` 154, `tb_global_max_b` 12, `tb_sround_official` 2297, `tb_sru_array`
  12, `tb_sru_katman` 52, `tb_sru_top` 52, `tb_lms_uc` 20013, `tb_sru_gradyan` 1865; clu `tb_clu` 40; clu_yuvarlama
  `tb_stok_yuvarla` 40960; fe `tb_relu` 196608, `tb_wu` 65536, `tb_fe_top` 456144 — 13'ü PASS. Böylece yedi klasörün
  (pe, sru, clu, clu_yuvarlama, fe, sistem, dizi) hepsi D107 sonrası PASS. Gerçek bölücü IP'siyle Vivado koşusu: Ego.
- **Faz 4 ölçümü (D107 sonrası, 07.11 gece; sistem zamanlamaya duyarlı sentez, `flatten none`, 15 dk):** sistem LUT
  288.126 (hızlı sentezde 274.397), FF 28.176, RAMB36 824, DSP 50; WNS −11,849 ns (önceki −12,234). En kötü yol artık
  motorda değil, CLU'da: `u_fe/a_r_reg` → bölücü IP girişi, 68 seviye (46 CARRY4); ilk 10 yolun hepsi bu. Toplam
  (pe_dizi + sistem): LUT 436.340 (%100,7), FF 68.368, LUTRAM 45.174, RAMB36 824, DSP 2.354; ulaşılan frekans tahmini
  ~59 MHz. Güç (`report_power`, vektörsüz, 200 MHz, güven Medium): pe_dizi 9,47 W (dinamik 9,03; DSP 4,67), sistem
  15,26 W (dinamik 14,64; BRAM 4,37), toplam ≈ 24,3 W (statik bir kez) → etkin 2,24 GOPS/W (D108). `[Ölçüldü]`
  CLU yolu sınırlama olarak yazıldı (Shao CLU bölümünde "multi-stage pipelines" anıyor); durdurma kuralı gereği değiştirilmedi.
- **Durum:** Claude, 06.11.

---

## Adım 6 — CIFAR-10 deneyi (Shao Fig. 9'un karşılığı, 04.11.2026)

Shao IV (s. 258): VGG16 benzeri ağ CIFAR-10'da eğitiliyor, test hata eğrisi NITI ile karşılaştırılıyor (Fig. 9);
eğitimin FPGA'da mı yazılım modelinde mi yapıldığı metinde yazmıyor. NITI kodu ve makalesi bu bölümde hakem
(Shao ağın ayrıntısını ve eğitim ayarlarını vermiyor). NITI kaynakları okundu: `ti_vgg.py`, `main.py`, `options.py`,
`data.py`, `ti_net.py`, `ti_torch.py`, `train_vgg_cifar10.sh`; NITI makalesi §4.3, Tablo 5–6.

### D87 — VGG16 benzeri ağın tanımı
> **Özet:** Shao VGG16 benzeri ağını "max-pool ve ardından gelen stride 1 konvolüsyon yerine stride 2 konvolüsyon" kuralıyla tanımlıyor ama katman listesini vermiyor → kural VGG16'ya uygulanarak katmanlar tanımlandı; sondaki max-pool + FC önce bırakıldı, sonradan stride 2 konvolüsyona çevrildi (D101) (makale IV, NITI kodu, bizim çıkarımımız). Durum: değişti.
- **Ne:** VGG16 (CIFAR): 64,64,M,128,128,M,256×3,M,512×3,M,512×3,M + FC. Her "M + ardından gelen s1 conv" bir s2 conv
  olur: conv64, conv64, conv128/s2, conv128, conv256/s2, conv256, conv256, conv512/s2, conv512, conv512, conv512/s2,
  conv512, conv512, maxpool (2×2 → 1×1), FC 512 → 10. Bütün conv 3×3, dolgu 1, ReLU'lu; FC'den sonra ReLU yok.
- **Kanıt:** `[PDF tam]` Shao IV: "replace the max-pooling layer and its subsequent convolutional layer (stride=1)
  with a convolutional layer (stride=2)". Son max-pool'un ardından conv yok; onu bıraktım: Fig. 8'in fonksiyon
  motorunda "Pooling" birimi var `[PDF şekil]`. FC başlığı (tek FC) `[NITI GitHub]` `ti_vgg.py`. NITI'nin FC öncesi
  dropout'u alınmadı: Shao'nun donanımında dropout birimi yok. `[Çıkarım]`
- **Fig. 9'un "VGG16" eğrisi:** aynı ağın max-pool'lu hâli (`vgg16`); NITI'nin deposunda VGG16 yok (yalnızca
  VGG-small-7/8/9, NITI makalesi Tablo 5), Shao'nun NITI ile eğittiği VGG16'nın tanımını vermiyor.

### D88 — Eğitim ayarları NITI'den
> **Özet:** Shao training ayarlarını vermiyor → NITI'nin ayarları alındı (başlatma, batch 256, m_u takvimi 5 → 4 → 3) (NITI kodu). Ana sonuç (%73,9) bu takvimle ama RTL'de olmayan teşhis ayarları ve ağırlıkta 4 kesir bitiyle alındı; D102'nin m_u 3 önerisi denendi, bit-exact run ise 2 → 1 kullandı. Durum: geçerli.
- **Ne:** batch 256, 200 epoch, m_u 5 → 4 (100. epoch) → 3 (150. epoch), ağırlık başlatma xavier-uniform →
  `weight_quant` (round(W / max|W| · 127), s_w = ⌈log2 max|W|⌉ − 7), giriş `TiFloatToInt8` (batch başına,
  −128..127, D23), veri çoğaltma: 4 piksel dolgulu rastgele kırpma + yatay çevirme + normalizasyon. Öğrenme oranı
  yok (w − g, D41). Float referans: SGD momentum 0.9, lr 0.01 → 0.001 → 0.0001 (100., 150. epoch).
- **Kanıt:** `[NITI GitHub]` `ti_vgg.py` (regime), `options.py` (batch 256, epoch 200), `data.py`, `ti_torch.py`;
  `[PDF tam]` NITI §4.3 (s. 3255).

### D89 — Hızlı model (`final/models/cifar/hizli_model.py`)
> **Özet:** CIFAR-10 training'i için donanımın bit bit aynısını hesaplayan hızlı bir GPU modeli yazıldı; donanımın referans modeliyle bit bit aynı olduğu doğrulandı (ölçüm). Durum: geçerli.
- **Ne:** Dizi golden'ının tensör düzeyinin (II') GPU'daki kopyası: konvolüsyonlar im2col + `torch._int_mm`
  (int8 × int8 → int32 birikim, PE'nin MAC'i gibi taşmada sarar), SRU (D76 grupları, Alg. 1, doymasız), CLU yer
  tutucusu, ReLU-geri maskesi (D86), WU (D41). Max-pool (FP: en büyük, BP: hata en büyüğün konumuna) ve FC (çıktı
  grupları 16 sınıf, gradyan grupları 16 çıkış) golden'da yok, bu dosyada eklendi.
- **Kanıt:** `[Ölçüldü]` `kontrol_hizli.py`: ag1, ag2 ve 16'dan fazla kanallı (2–3 karolu) 4 rastgele ağda bir
  eğitim adımı golden'la bit bit aynı (aktivasyonlar, hatalar, son ağırlıklar, s_a, iş başına G).
- **Bilinen sınır:** WG birikimi int32'de; 32×32 haritada batch 256 en kötü durumda taşabilir (D21: batch ≤ 130).
  Donanım da int32 biriktirdiği için taşma aynı şekilde sarar; NITI de int32 biriktiriyor.
- **Süre:** RTX 3060 Laptop'ta VGG16 benzeri, int: 1,65 s/adım (200 epoch ≈ 18 saat); float: 0,16 s/adım.

### D101 — VGG16-like tamamen konvolüsyonel: son max-pool + FC yerine tek s2 conv (D87'nin sonunun yerine)
> **Özet:** Shao, ağında max-pooling yerine stride 2 konvolüsyon kullandığını söylüyor ama son max-pool ve FC katmanının ne olduğunu yazmıyor → aynı kuralla ağın sonu da tek bir stride 2 konvolüsyon yapıldı; ağ tamamen konvolüsyonel (makale IV'ten çıkarım). Sonradan FC'li son da denendi ve daha kötü sonuç verdi (D102 eki). Durum: geçerli.
- **Ne:** D87'deki "maxpool (2×2 → 1×1), FC 512 → 10" çifti, Shao'nun kuralı aynen uygulanarak tek bir 3×3, s2, p1
  conv 512 → 10 (2×2 → 1×1, ReLU yok) olur. Ağ: 13 conv (D87'deki gibi) + bu son conv = 14 katman, hepsi 3×3 conv,
  s ∈ {1, 2}: her katman RTL'in modlarında, 4 bitlik katman alanına sığar. Eski hâli `egit.py --ag vgg16like_d87`.
  Fig. 9'un "VGG16" referans eğrisi (`vgg16`, max-pool'lu) değişmedi.
- **Neden:** Ego 05.11 (karar 2a): RTL'e max-pool / FC eklenmiyor (1a); D87'nin sonu yalnızca yazılımda kalırdı.
  Shao'nun kuralı "max-pool + ardından gelen katman → s2 conv"; son max-pool'un ardından gelen katman FC.
- **Kanıt:** `[PDF tam]` Shao IV: "replace the max-pooling layer and its subsequent convolutional layer (stride=1)
  with a convolutional layer (stride=2)". `[Çıkarım]` Kuralın FC'yi izleyen son max-pool'a da uygulanması (Shao son
  katmanları tarif etmiyor). `[Ölçüldü]` `kontrol_hizli.py`: bu sonla biten 4 katmanlı ağ (`d101_son`: 8 → 4 → 2 → 1,
  33 kanal) golden'la (II') bit bit aynı (6/6 PASS). `kontrol_maxpool_fc.py`: hizli_model'in max-pool ve FC yolları
  (yalnızca VGG16 referans eğrisi kullanıyor) döngülü bağımsız referansa karşı PASS (FC'de int32 taşması denenmedi;
  VGG16'nın FC'sinde K = 512, taşma olamaz).
- **Durum:** Claude, 05.11.

### D102 — m_u takvimi 14 katmanlı ağlar için 3 → 2 → 1 (D88'deki NITI 5 → 4 → 3 yerine)
> **Özet:** VGG16 benzeri 14 katmanlı ağ NITI'nin m_u takvimiyle (5 → 4 → 3) hiç öğrenmedi (%12–20), m_u 3 ile %69'a çıktı → 3 → 2 → 1 önerildi (ölçüm). Sonraki teşhis deneylerinde (ekler) ana sonuç (%73,9) yine 5 → 4 → 3 ile ama RTL'de olmayan ayarlarla (görüntü başına ortak üs, a/e için en yakına yuvarlama, ağırlıkta 4 kesir biti) alındı; RTL'e bit bit eşit ayarla %21,63. Bu takvim fiilen kullanılmıyor. Durum: açık.
- **Ne:** `egit.py --mu 3`: güncelleme bit genişliği m_u ilk yarıda 3, 100. epoch'ta 2, 150. epoch'ta 1 (NITI'nin takvim
  biçimi aynı, başlangıç 2 bit aşağıda). VGG16-like ve Fig. 9'un VGG16 referansı için. vggsmall7 için 5 kalır.
- **Neden:** İlk 2 epoch'luk deneme (m_u 5) öğrenmedi (test %11,2 / %9,8, rastgele %10). Kök neden araştırması
  (sabit 64'lük batch'i 40–60 adımda ezberleme testi, `[Ölçüldü]`):
  - NITI'nin 6 katmanlı vggsmall7'si bizim int8 aritmetiğimizle m_u 5'te 40 adımda %92 → aritmetik, CLU, WU doğru.
  - 14 katmanlı vgg16like, eski sonlu vgg16like_d87 ve max-pool'lu vgg16: m_u 5'te öğrenmiyor (%12–20), son katman
    çıkışı 0'a çöküyor, ReLU'lar ölüyor, her adımda ağırlıkların %5–90'ı değişiyor → D101 neden değil, derinlik.
  - Grup ölçeklemesi neden değil: `--grup 0` (NITI'nin tensör başına ölçeği) ile de öğrenmiyor.
  - vgg16like, yalnızca m_u değişerek: 5 → %14, **3 → %69**, **2 → %66**, 1 → %28 (60 adım).
  - Aynı ağın float hâli (xavier, SGD lr 0,01 momentum 0,9) de 80 adımda kaybı 2,302'den indiremedi: BN'siz derin
    düz VGG bu başlatmayla zor; sorun int aritmetiğine özgü değil.
- **Kanıt:** `[PDF tam]` NITI §3.3: "values of mu in the range of 1 to 5 bits performed well in general" (m_u ayarlanan
  bir hiperparametre). `[NITI GitHub]` 5 → 4 → 3 takvimi `ti_vgg.py`'de VGG-small için. Shao m_u'yu vermiyor.
  `[Ölçüldü]` yukarıdaki tablo; gerçek veriyle 2 epoch sonucu aşağıda.
- **Durum:** Claude, 05.11.
- **06.11 eki (gözlem ve sorun giderme, karar değişmedi):** m_u 3 koşusu 12 epoch'ta eğitim ~%21'de düzleşti; m_u 2
  ile yeniden başlatılan koşu 11. epoch'ta %28 / test %31'e çıkıp 24. epoch'ta ~%24'e geriledi (Ego onayıyla durduruldu,
  `sonuc/vgg16like_int/durum.pt`). Ortak aritmetik kararlar NITI'ye karşı incelendi:
  - SRU yuvarlaması (SRU-a1, `ALT_YARI = "shao"`): Shao Alg. 1 satır 6 `f[bp/2, 0]`, NITI Alg. 3 `f[bp/2 − 1, 0]`; Shao'nun
    yazımı her yuvarlamada sıfıra doğru −0,26..−0,38 LSB sapma veriyor (NITI ≈ 0; rastgele 200 bin değerle `[Ölçüldü]`).
  - D59 sarması: 24. epoch ağırlıklarıyla bir eğitim adımında 18.707 değer (+128 → −128), hepsi grup maksimumu.
  - 2 epoch'luk ablasyonlar (vgg16like, m_u 2, `--isci 1`, tohum 1), 2. epoch eğitim / test: taban %28,9 / %29,5;
    `--alt niti --doyma` %31,5 / %35,1; `--grup 0` %30,1 / %31,7; `--alt niti` %27,0 / %22,2; `--doyma` %19,9 / %21,5;
    `--ae round` %19,4 / %21,4. Aynı aritmetikle iki koşu arasında 1. epoch'ta ~4 puan fark (veri çoğaltması) →
    farkların çoğu gürültü bandında; açık ve tutarlı bir iyileşme yok. Karar: değişiklik yapılmadı (Ego ile 06.11 gece
    anlaşması: belirsiz sonuçta değiştirme). Yanlı yuvarlama kuramsal olarak gerçek; etkisini göstermek için daha uzun
    / çok tohumlu koşu gerekir. Ego'nun kararına bırakıldı.
- **06.11 NITI doğrulaması (çerçevenin kanıtı):** Aynı çerçeve (Shao'nun yazımıyla SRU, golden/RTL ile bit bit) NITI'nin
  kendi ağında (vggsmall7, NITI ayarları m_u 5 → 4 → 3; GPU belleği yüzünden batch 128, NITI 256) 30 epoch'ta test
  %76,45, eğitim %74,73 (1. epoch %36,1; 10. %68,2; 20. %71,8). Önceden belirlenen eşik ≥ %70 → çerçeve sağlam
  (NITI'nin 200 epoch sonucu %90,7). Sonuç: VGG16-like'ın ~%25'i çerçevedeki bir hatadan değil, 14 katmanlı BN'siz ağın
  bu ayarlarla eğitilmesinden. `[Ölçüldü]` `sonuc/niti_vggsmall7_b128/egri.csv` (30. epoch'ta durduruldu, durum.pt saklı).
- **07.11 düzeltmesi:** Yukarıdaki "float da 80 adımda öğrenmedi → sorun int'e özgü değil" çıkarımı tutmadı. Aynı ağ float32
  ile 30 epoch'ta test %64,10 (ilk 4 epoch şans düzeyinde, ~800. adımdan sonra kalkıyor); int aynı noktada %22,92
  `[Ölçüldü]` (`final/SONUCLAR.md`). Ağ eğitilebilir; tıkanma int8 eğitiminde.
- **10.11 teşhisi (danışman isteğiyle; karar değişmedi, ölçüm):** `final/models/cifar/teshis_agirlik.py`, `teshis_gradyan.py`.
  - Adım 1 (başlangıç ↔ 200. epoch ağırlıkları): 9–13. katmanlar başlangıçla kosinüs 0,996–0,999 (float 30 epoch'ta
    ~0,986), yani derin orta katmanlar pratikte hiç eğitilmemiş. 1. katmanın %22'si ±127'de (başta %0,6) `[Ölçüldü]`.
  - Adım 2 (aynı ağırlık + batch, int8 gradyanı ↔ aynı ağırlıkların float autograd gradyanı, 4 × 256 görüntü):
    | | hata yönü cos_E (1. → son) | uygulanan güncellemenin yönü cos_g8 | güncellenen ağırlık oranı/adım |
    |---|---|---|---|
    | vggsmall7, m_u 5, başlangıç (öğreniyor) | 0,50 → 1,00 | 0,78–0,98 | %24–87 |
    | vggsmall7, 30. epoch | 0,66–0,97 | 0,78–0,94 | %5–89 |
    | vgg16like, m_u 2, başlangıç | 0,49 → 1,00 | 0,26–0,38 (son katman 0,71) | 2–13. katmanda %0,2–2,8 |
    | vgg16like, 200. epoch | 0,35–0,89 | 8–13. katmanda 0,23–0,29 | 8–13. katmanda < %0,05 |
    `[Ölçüldü]`. Hata yönünün derinlikle bozulması öğrenen ağda da benzer (başlangıçta 1. katmanda 0,50) → birincil neden
    değil. Ayıran fark güncelleme: m_u bitlik yuvarlama katman genelindeki en büyük gradyana göre ölçekli (GMS ortak G);
    m_u 2'de ondan ~4 kat küçük gradyanlar 0'a gider, Alg. 1'in yuvarlaması küçük değerleri yukarı almaz. D102'deki
    ikilem: m_u 5'te güncelleme yoğun ama adım çok büyük (en büyük eleman 31 LSB; ağ dağılıyor), m_u 2'de adım uygun ama
    güncelleme seyrek (derin katmanlar donuyor). Tek m_u hem çözünürlüğü hem adım büyüklüğünü belirliyor `[Çıkarım]`.
    100 adımlık net hareket oranı |ΣΔW|/Σ|ΔW| ayırt edici çıkmadı (öğrenen vggsmall7'de de 0,03–0,22).
  - Adım 3 (koşuyor): iki hedefli 10 epoch koşusu, eşik önceden: 10. epoch testi ≥ %41 (taban %26,17 + 15) → neden
    doğrulandı. (a) `--guncelleme kesir --kesir 3 --mu 5`: ağırlığa 3 alt bit eklenir, adım ~31/8 LSB, çözünürlük 5 bit;
    (b) `--guncelleme sr --mu 2`: katman ölçekli gerçek stokastik yuvarlama. İkisi de golden/RTL'den sapma (yalnızca
    teşhis; `hizli_model.GUNCELLEME` varsayılanı "shao", `kontrol_hizli.py` 6/6 PASS).
  - Adım 3 sonucu (10.11 gece): **ikisi de eşiğin altında, ikisi de tabandan kötü** `[Ölçüldü]`. 10. epoch testi: kesir
    %17,05, sr %21,46 (taban %26,17). İkisinde de desen aynı: 2.–4. epoch ~%25–29, sonra gerileme. → "Seyrek güncelleme
    tek neden" hipotezi doğrulanmadı; güncellemeyi yoğunlaştırmak kötüleştirdi.
  - Ek ölçüm (eğitimsiz, bir adım, başlangıç ağırlıkları): katman başına adım büyüklüğü ||ΔW||/||W||. vgg16like: shao
    m_u 2 5e-4–1,2e-2; sr 3,6e-3–1,5e-2; kesir 1,5e-3–1,4e-2; float SGD lr 0,01 1,5e-5–6e-5 (int 30–200 kat büyük;
    yoğun varyantlar daha da büyük). vggsmall7 (öğreniyor): shao m_u 5 1,4e-2–1e-1, float 2,5e-4–3,5e-3 (oran 25–130
    kat). İki ağda int/float oranı benzer → tek başına ayırt edici değil; derin ağın aşırı büyük adıma daha duyarlı
    olması bir çıkarım, ölçülmedi. Sıradaki deney (adım küçültme, örn. `--kesir 7`) plan dışı, Ego'nun kararına bırakıldı.
- **22.11 öğrenme etabı (Ego onaylı plan: `docs/plans/2026-11-22-ogrenme-etabi.md`; en çok 5 koşu, eşik 10. epoch ≥ %41):**
  `final/models/cifar/karma.py` — ileri geçiş int (hizli_model ile bit bit, `kontrol_karma.py` 5/5), geri geçiş float32
  autograd (STE), güncelleme float SGD (float30 ile aynı: lr 0,01, momentum 0,9, aynı başlatma). Ağırlıklar her adımda
  `float_to_int8` ile (tam int'teki sabit sw'den farklı, bilinçli).
  - Yer bulma `[Ölçüldü]`, 10. epoch test: **T1** (yalnızca ileri int8) **%28,24** (8. epoch'ta tepe %31,98; float aynı
    noktada %48,50); **T2** (ileri + geri hatası int8) **%11,33** (şans düzeyine çöktü). Karar ağacı → **satır A: tıkanma
    ileri geçişte** (int8 ağırlık + SRU aktivasyon nicemlemesi); geri geçişin nicemlemesi ayrıca kötüleştiriyor.
    Not: T1 float'tan 2–3 epoch geç kalkıyor; "yalnızca gecikme" ihtimali dışlanmadı, karar önceden sabit eşiğe göre.
  - Satır A düzeltmeleri (karma, T1 ayarı + tek bayrak) `[Ölçüldü]`, 10. epoch test: **A1** `--alt niti` (yansız
    yuvarlama) **%34,58**; **A2** `--ae round` (NITI RoundShift) **%32,90**. İkisi de eşiğin altında → **durdurma
    kuralı: öğrenme etabı burada kapandı (sınırlama).** İkisi de T1'den 5–6 puan iyi ve 10. epoch'a kadar düşmeden
    çıkıyor (gürültü ~4 puan; Shao yazımındaki sıfıra doğru sapmanın katkısı olası ama tek başına açıklamıyor).
  - Sonuç: tıkanmanın birincil kaynağı ileri geçişin int8 nicemlemesi; yuvarlama yönü değil. Plan dışı, ölçülmemiş
    sıradaki aday `[Çıkarım]`: SRU'nun katman başına ortak G'si (GMS) — küçük değerli 16'lık kanal grupları en büyük
    gruba göre kaydırılınca bitlerini kaybediyor. Yeni koşu Ego'nun kararına bırakıldı.
  - **23.11 GMS testi (Ego onayı, 5. koşu)** `[Ölçüldü]`: T1 ayarı + `--gms_yok` (karma; her 16'lık grup kendi l'siyle
    7 bit, ortak G yok; conv float64'te tam, `kontrol_karma.py` 6/6 — tek grupta eski yolla bit bit aynı). 10. epoch test
    **%46,50** (float %48,50; T1 %28,24). Eşik ≥ %41 tuttu → **ileri geçişteki tıkanmanın birincil nedeni SRU'nun katman
    başına ortak G'si (GMS).** Eğri float'la neredeyse üst üste (8. epoch %41,85 / float %43,14).
  - Kapsam sınırı: bu yalnızca ileri geçişte gösterildi; geri geçişin hata nicemlemesi (T2'de çöküş) de aynı ortak G'yi
    kullanıyor, orada ölçülmedi. Tam int (güncelleme dahil) ve RTL'de ortak G'siz çalışma denenmedi; donanım karşılığı
    (grup başına üs saklama, GMS'in değişmesi) Shao'dan sapma olur. Sıradaki adım Ego'nun kararına bırakıldı.
  - **23.11 T2 ortak G'siz (Ego onayı)** `[Ölçüldü]`: T2 + `--gms_yok` (ileri ve geri hatası grup başına ölçekli,
    `kontrol_karma.py` 7/7). 10. epoch test **%14,59**; 4.–5. epoch'ta %20–22'ye çıkıp 6.–7. epoch'ta tam %10,00'a
    (tek sınıf) çöktü. Eşik tutmadı → geri geçişte ortak G dışında bir sorun daha var. Ölçülmemiş aday `[Çıkarım]`:
    D59 sarması — grup maksimumu yukarı yuvarlanınca 128 → −128; hatada bu, grubun en büyük gradyanının işaretini
    çeviriyor (ileri geçişte ReLU sarmış değeri sıfırladığı için etkisi daha küçük). Ego'nun kararına bırakıldı.
  - **23.11 sarma testi (Ego onayı, son koşu)** `[Ölçüldü]`: T2 + `--gms_yok` + `--doyma` (sarma yerine ±127 kırpma).
    10. epoch test **%10,88**; 6. epoch'ta %29,20'ye çıkıp 7. epoch'ta %10,00'a çöktü. → D59 sarması geri geçişteki
    çöküşün nedeni değil. Geri geçişin ikinci nedeni bulunamadı; öğrenme etabı burada durduruldu (Ego ile 23.11 anlaşması:
    bu son koşu). Açık adaylar `[Çıkarım]`, ölçülmedi: (a) `karma.py`'nin geri geçişinde hata (geri geçiş için bağımsız
    test yok; ileri geçiş bit bit testli), (b) logits gradyanının 8 bite nicemlenmesi (CLU'nun yerinde), (c) float SGD
    + momentumun nicemlenmiş hatayla kararsızlaşması (çöküş ani: bir epoch'ta %29 → %10).
  - **Öğrenme etabı özeti (22–23.11, 7 koşu):** ileri geçişteki tıkanmanın birincil nedeni SRU'nun ortak G'si (kaldırınca
    %46,50, float %48,50) `[Ölçüldü]`; geri geçiş ayrıca çöküyor, nedeni açık. Yuvarlama yönü (A1/A2) ve D59 sarması
    birincil neden değil. Tam int8 ve RTL'de denenmedi.
  - **23.11 kaynak düzeltmesi (Ego'nun sorusuyla):** Shao IV (s. 258): VGG16-like, VGG [13]'ten türetilmiş; Fig. 9'daki
    eğriler "bizim eğitimimiz ve orijinal NITI baseline'ı" → Fig. 9'un **VGG16 eğrisi büyük ihtimalle NITI'nin kendi
    sonucu**, Shao'nun ayrıca int8 eğittiği bir referans değil `[Çıkarım]`. NITI'nin yazarının doktora tezi
    (M. Wang, HKU 2020, `materyal/makaleler/Efficient_Training_and_Inference_of_Deep_Neural_Networks_NITI.pdf`,
    Table 3.5, PDF s. 55): CIFAR-10 int8 **VGG16 %87,94** (fp32 %91,41), VGG13 %88,24, VGG11 %87,57; BN yok `[PDF tam]`.
    Bu, Fig. 9'daki VGG16 eğrisinin ~%12 hatasıyla uyumlu. **Sonuç:** tensör başına ortak ölçekli int8 eğitim (NITI)
    16 katmanlı VGG'yi eğitebiliyor; bizim `--grup 0` (NITI tarzı) ablasyonumuz öğrenmedi → çerçevemiz NITI'nin VGG16
    kurulumundan bir yerde ayrılıyor. Yukarıdaki "ortak G Shao'nun tasarımı gereği derinlikte bozuyor" yorumu bu yüzden
    zayıfladı: ortak G'yi kaldırmak karma modda işe yarıyor, ama NITI ortak ölçekle de başarıyor. Bu tez D102'de
    kullanılmamıştı (yalnızca NITI makalesinin vggsmall7'si). Sıradaki iş (koşusuz): tezin 3. bölümündeki VGG16
    kurulumunu (m_u, başlatma, ölçek başlatma, yuvarlama, ağ yapısı) bizim çerçeveyle madde madde karşılaştırmak.
  - **23.11 Shao'nun birebir ağı (Ego onayı)** `[Ölçüldü]`: `vgg16like_shao` = Shao IV kuralı yalnızca ardında conv olan
    4 max-pool'a; son max-pool + VGG [13]'ün FC'leri 4096-4096-10 (ilk ikisinde ReLU; FC boyu Shao'da yok, VGG'ninki,
    Ego 23.11). 13 conv + 3 FC = 16 ağırlıklı katman (bizim D101'li ağ 14). Tam int, m_u 2 (tabanla aynı), 10 epoch:
    test **%12,53** (bütün epoch'lar %11–12,5; taban D101'li ağ %26,17). → Ağın sonu (D101) tıkanmanın nedeni değil;
    Shao'nun birebir ağı aynı aritmetikle daha da kötü (şans düzeyi). D101 sapması kayıtlı kalır, karar değişmedi.
  - **23.11 gece kontrolleri** `[Ölçüldü]`: (i) `kontrol_karma.py` `test_bp_int_bagimsiz`: karma'nın bp_int geri geçişi,
    standart autograd + kancalarla kurulan ikinci uygulamayla aynı (göreli fark 0) → T2 çöküşleri araç hatası değil.
    (ii) `kontrol_vgg_olcek.py`: hizli_model ↔ dizi golden, vgg16like'ın kanal genişlikleri (64…512, 14 katman, 8×8 giriş,
    batch 2) bir eğitim adımında bit bit aynı (118 s). Kalan gece işleri `final/models/cifar/gece_kuyrugu.sh`.
  - **24.11 gece kuyruğu sonuçları** `[Ölçüldü]` (`sonuc/gece/OZET.txt`):
    - **Görüntü başına G** (karma, T1 ayarı + `--goruntu_G`: LMS grup başına, GMS'in ortak G'si batch boyunca değil
      görüntü başına; int8 PE ile uyumlu, `test_goruntu_G` bit bit): 10. epoch **%41,96** (9. epoch %37,01). Eşik
      (≥ %41) **tuttu, ama sınırda** (gürültü ~4 puan). Shao III-B'nin "katmanın bütün çıkışları" ifadesinin görüntü
      başına okunması `[Çıkarım]`; makaleyle çelişmeyen, donanımda uygulanabilir tek aday. Ortak G'siz %46,50, T1 %28,24.
    - **Tek yuvarlama** (karma T1 + `--grup 0`: LMS grubu = tensör, l = G): %34,93 < %41 → çift yuvarlama birincil
      neden değil (A1/A2 ile aynı bantta).
    - **WG int32 taşması yok:** batch 256'da en büyük |G| 1,87·10^6 (başlangıç ve 200. epoch, 14 katman, 2 batch);
      sınır 2,1·10^9, sarmış eleman 0 → aday elendi.
    - `kontrol_vgg_olcek.py --h0 32`: gerçek 32×32 girişte de hizli_model ↔ golden bit bit aynı (350 s).
  - Bu noktada ölçülenler: ileri geçişteki kayıp, G'nin batch boyunca ortak olmasından; görüntü başına G bunu büyük ölçüde
    gideriyor (karma, güncelleme float). Tam int8'de (görüntü başına G hem ileri hem geri geçişte, int güncelleme) ve
    RTL'de denenmedi. Sıradaki adım Ego'nun kararına bırakıldı.
  - **Tam int8, görüntü başına G (Ego onayı)** `[Ölçüldü]`: `hizli_model.GORUNTU_G` (ileri ve geri geçişte görüntü başına
    G; WG batch boyunca topladığı için görüntü katkıları ortak üsse kaydırılarak hizalanır — donanımda WG birikiminde
    görüntü başına kaydırma demek, yani "int8 PE olduğu gibi kalır" yalnızca FP/BP için doğru; CLU görüntü başına s_a ile).
    `kontrol_goruntu_int.py` 5/5 (her görüntü tek başına standart yolla bit bit aynı; WG hizalı toplam; 14/15 katmanda
    üsler farklı). `--mod int --goruntu_G --mu 2 --epoch 200 --dur 10`: 10. epoch test **%30,53** (eğri 30,7 31,5 29,3
    34,5 34,2 32,4 29,3 30,4 33,4 30,5; taban aynı epoch'larda 23,4–29,4, 10. epoch %26,17). Eşik tutmadı. Her epoch
    tabanın üstünde (+3…+15 puan), ama ~%30–34'te düzleşiyor. → Tam int8'de görüntü başına G tek başına yetmiyor;
    karma'daki %41,96 güncelleme/geri geçiş float iken alınmıştı. Kalan kayıp geri geçiş hatası nicemlemesinde (T2
    çöküşleri) ve/veya int güncellemede `[Çıkarım]`; ayrılmadı.
  - **Ayırma koşusu: karma T2 + görüntü başına G (Ego onayı, 24.11)** `[Ölçüldü]`: `hata_nicemle`'ye görüntü başına G
    eklendi (BP hatası da görüntü başına; `test_hata_nicemle_goruntu`: her görüntü tek başına standart yolla bit bit
    aynı; kontrol_karma 10/10). `--mod karma --bp_int --goruntu_G`, güncelleme float: test 12,2 13,0 16,0 22,6 22,0,
    6. epoch'tan itibaren **%10,00** (çöküş; T2 GMS'siz de 6. epoch'ta çökmüştü). Ağırlıklar patlamış: en büyük |W|
    4,7·10^11 (T1/karma görüntü başına G ~0,27–0,31; T2 33; T2 GMS'siz 12,6; T2 GMS'siz + doyma 0,22 ama o da çöktü).
    → İnt8 BP hata nicemlemesi G'nin türünden (batch, görüntü, yok) bağımsız olarak eğitimi bozuyor; G dışında bir
    neden var `[Ölçüldü]`. Nedeni (ağırlık büyümesi mekanizması) henüz bilinmiyor.
  - **Katman katman BP gradyan ölçümü (Ego onayı, 24.11)** `[Ölçüldü]`: `olc_bp_gradyan.py`, aynı ağırlık + aynı batch
    (4 × 256), karma float BP ile int8 BP karşılaştırması. Başlangıçta (tohum 1), katman 1 → 14:
    - Katman çıkışına gelen hata iyi korunuyor: kosinüs 0,95–1,00 (batch G), 0,96–1,00 (görüntü G), 0,98–1,00 (GMS'siz).
    - Ama dW ilk katmanlarda bozuk: katman 1'de kosinüs 0,39 / 0,43 / 0,69 ve büyüklük oranı |q|/|f| 2,04 / 2,37 / 1,37
      (batch G / görüntü G / GMS'siz); katman 8'den sonra kosinüs > 0,95 ve oran ≈ 1.
    - Sağlıklı 10. epoch ağırlıklarında (l_goruntu_G) bozulma çok daha az: dW kosinüs 0,94–1,00, oran 0,82–1,00.
    → Hata tek tek iyi nicemleniyor; dW = Σ_n x_n ⊗ e_n batch toplamında bozuluyor. Başlangıçta ilk katmanların gerçek
    dW'si görüntüler arası büyük ölçüde birbirini götürüyor; nicemleme hatası ise götürmüyor (deterministik yuvarlama
    hatası görüntüler arasında ilişkili olabilir) ve dW'ye 1,4–2,4 kat fazla, yanlış yönde enerji ekliyor `[Çıkarım]`.
    Erken epoch'larda ilk katmanlar fazla ve gürültülü güncelleniyor; ağırlık patlamasıyla uyumlu `[Çıkarım]`.
  - **Kaynak okuması: a/e yuvarlaması (24.11)** `[Makale]`: Shao II-B-1 (PDF s. 2) Alg. 1'i (pseudo stochastic, PDF s. 3)
    aktivasyon ve hatalara bağlıyor (Background, NITI özeti). NITI (TPDS 2022) Alg. 3 (PDF s. 6) aynı algoritma, satır
    6 `f[bp/2 − 1, 0]`; ama NITI'nin CIFAR deneyleri **a ve e için round-to-nearest**, yalnızca g için (pseudo)
    stochastic kullanıyor (Tablo 3 notu PDF s. 7; Tablo 4 ve §4.3 PDF s. 8; Tablo 4 yalnızca g'nin yuvarlamasını
    karşılaştırıyor: RTN 89,5 / stochastic 90,8 / pseudo 90,7). D33 (a, e için Alg. 1) Shao'nun metnine uygun; NITI'nin
    deney ayarından farklı.
  - **BP gradyan ölçümü, yuvarlamaya göre (Ego onayı, 24.11)** `[Ölçüldü]`: `olc_bp_gradyan.py --goruntu_G` başlangıçta,
    katman 1 dW kosinüsü / |q|/|f| (gelen hata kosinüsü):
    - Alg. 1, Shao yazımı (D33): 0,43 / 2,37 (0,957)
    - Alg. 1, NITI yazımı (`--alt niti`, sapmasız; |q|/|f| hata ≈ 1,03): 0,40 / 2,49 (0,957)
    - RoundShift 1. aşama, GMS Alg. 1 (`--ae round`, A2 ile aynı): **0,996 / 0,87** (0,996)
    - RoundShift iki aşama (NITI ayarı): **0,998 / 1,10** (0,998)
    → dW bozulmasının kaynağı Shao yazımının sapması değil, e'nin pseudo stochastic yuvarlanması (her elemana RTN'den
    büyük gürültü; ilk katmanlarda batch toplamında baskın). e için RTN bozulmayı gideriyor `[Ölçüldü]`. Eğitimde
    (çöküşü önlüyor mu) henüz denenmedi. D33 değişmedi.
  - **Tam int8 + görüntü başına G + a/e RTN (Ego onayı, 24.11)** `[Ölçüldü]`: `--mod int --goruntu_G --ae round --mu 2
    --epoch 200 --dur 10`: test 28,2 32,7 29,8 35,6 38,2 36,0 37,3 35,4 39,3 **40,03** (eğitim 22,9 → 37,2, her epoch
    artıyor). Karşılaştırma (10. epoch test / eğitim): taban 26,17; A2 (batch G + RTN) 32,90 / 29,4, yavaş başlıyor
    (ilk 4 epoch ~%12); görüntü G + Alg. 1 30,53 / 28,6, ~%30'da düzleşiyor. → İki düzeltme birbirini tamamlıyor:
    görüntü başına G hızlı başlangıç, e/a RTN düzleşmeyi kaldırıyor `[Ölçüldü]`. Eşiğin (%41) 1 puan altında,
    koşular arası gürültü ~4 puan. Doyma (D59) bayrağı kapalı (ama bkz. sonraki madde). Kaynak denetimi: `docs/denetim/2026-11-24-kaynak-denetimi.md`.
  - **Düzeltme: RTN ayarında doyma zaten var (24.11)** `[Ölçüldü]`: `round_shift` kendi içinde ±127'ye kırpıyor; GMS
    aşaması int8'i Δ ≥ 1 sağa kaydırdığı için 128 üretemiyor; g m_u hedefli. 10. epoch ağırlıklarıyla (`durum_ep10_yedek.pt`)
    bir adım, 8 görüntü, CPU: `DOYMA` False/True aktivasyon, hata ve güncel ağırlıklar bit bit aynı, hiçbir a/e'de −128 yok.
    → `--goruntu_G --ae round` koşularında (ve A2'de) sarma zaten yok; `--doyma` bu ayarda etkisiz. Başlatılıp
    durdurulan doyma koşusu bilgi vermeyecekti. RTL'e RTN taşınırsa kırpma onun parçası olur.
  - **30 epoch (aynı koşu, 10. epoch'tan `--devam`, 24.11)** `[Ölçüldü]`: test 11–30: 40,3 38,9 40,6 41,6 40,2 39,3 43,4
    43,3 42,4 41,1 43,1 41,9 43,0 40,2 42,1 40,1 41,2 41,7 40,8 **42,84**; eğitim 17. epoch'tan sonra %40,2–41,0'da düz.
    Float (vgg16like_float30) 20. epoch 62,8, 30. epoch **64,10** (eğitim 66,2). → Tam int8 ~%41–43'te düzleşiyor;
    eğitim doğruluğu da düz (ağ eğitim verisine bile uymuyor). Float'la ~21 puan fark kalıyor. Öğrenme etabı bitmedi.
    Kalan aday: int ağırlık güncellemesi (int8 W − g8, m_u 2, alt bit birikimi yok) `[Çıkarım]`; ayrılmadı.
  - **Güncellemeyi ayırma: karma, FP + BP int8 (görüntü G + RTN), güncelleme float (Ego onayı, 24.11)** `[Ölçüldü]`:
    `--mod karma --bp_int --goruntu_G --ae round --epoch 30 --dur 20` (float30 ile aynı lr takvimi, 15. epoch'ta düşüş).
    Test (eğitim), epoch 10 / 15 / 20:

    | koşu | 10 | 15 | 20 |
    |---|---|---|---|
    | tam int8 (görüntü G + RTN) | 40,0 (37,2) | 40,2 (39,8) | 41,1 (40,5), düz |
    | **karma, güncelleme float** | 42,3 (39,6) | 49,1 (49,5) | **54,0 (55,7)**, yükseliyor |
    | float | 48,5 (44,5) | 54,6 (56,7) | 62,8 (64,2) |

    → 20. epoch'taki 21,7 puanlık farkın ~12,9 puanı int güncellemeden, ~8,8 puanı int8 FP + BP'den `[Ölçüldü]`. lr
    düşüşünden önce (15. epoch) bile güncelleme farkı ~9 puan; yalnızca takvim farkı değil. Tam int8'in düzleşmesi
    güncellemeden; karma düzleşmiyor. Önceki ölçüm (yukarıda, 10.11): int adım büyüklüğü ||ΔW||/||W|| float'ın 30–200 katı.
  - **Kesir 7: ağırlıkta 7 ek alt bit (tam int8, görüntü G + RTN, 24–25.11)** `[Ölçüldü]`: `--mod int --goruntu_G --ae round
    --guncelleme kesir --kesir 7 --mu 2 --dur 20` (`Wk = W << 7`, `Wk −= g8`, `W = round(Wk >> 7)`). Test (eğitim), epoch
    1 / 5 / 10 / 15 / 20: 11,7 (11,0) / 15,5 (15,2) / 21,1 (19,0) / 25,7 (23,3) / **27,3 (25,2)**; kesirsiz tam int8 aynı
    epoch'larda 28,2 / 38,2 / 40,0 / 40,2 / 41,1. → Kesir 7 kesirsizden belirgin yavaş; 20. epoch'ta ~14 puan altında.
    Eğri düzleşmedi (son 5 epoch ~0,3 puan/epoch), kesirsizin 17. epoch düzleşmesinden farklı `[Ölçüldü]`. Yorum: adım
    2⁷ = 128 kat küçüldü; kesir yolunda momentum yok (float tarafında 0,9 etkin adımı ~10 kat büyütüyor), adım float'ın
    etkin adımının altında kalıyor olabilir `[Çıkarım]`. "Kesir işe yaramıyor" sonucu çıkmaz; yalnızca 7 fazla. Ara
    değer (4–5) denenmedi. Not: `Wk` durum.pt'ye yazılmıyor; `--devam` alt bitleri kaybeder.
  - **Kesir N ölçümle (25.11, `olc_kesir_N.py`, eğitim koşusu değil)** `[Ölçüldü]`: ölçüt, kesirli int adımı
    g8·2^(sw−N) = karma koşusunun float SGD adımı (lr 0,01, momentum 0,9). Tohum 1 başlangıcı, katman başına N = log2(int/float).
    Yol 1, tek nokta (4 batch, momentumsuz float): medyan 6,46, aralık 4,82–8,17, toplam norm 5,86; momentum ×10 varsayılırsa
    ~2,5. Yol 2, aynı başlangıç ve aynı batch sırasıyla 196 adımlık gerçek yörünge (int kesir 7, float SGD + momentum): adım
    başı ||Δ|| medyan 1,29 (aralık 0,63–2,47, toplam 1,54); net yer değiştirme ||ΣΔ|| medyan 1,13 (0,35–2,09, toplam 1,30).
    Tutarlılık |ΣΔ|/Σ|Δ|: int 0,23–0,30, float 0,28–0,40. → Doğrudan ölçen iki Yol 2 ölçütü N ≈ 1–1,5'te birleşiyor; Yol 1
    başlangıç noktasında ve momentumsuz olduğu için daha yüksek (ilk epoch'ta float gradyanı büyüyor `[Çıkarım]`). **Kesir 7
    erken evrede ~2^5,7 ≈ 50 kat küçük adımdı**; yavaşlığı açıklıyor. Kesirsiz (N = 0) ilk epoch'ta float'tan yalnızca ~2,5 kat
    büyük (10.11'deki 30–200 kat başka evre ve m_u'daydı). Sınırlar: katmanlar arası ~2 bit fark; float'ın lr düşüşü (×0,1)
    sonrası eşdeğer N ~3,3 bit artar; ölçüm yalnızca ilk epoch.
  - **g8 yönü m_u'ya göre (25.11, `olc_g8_kosinus.py`, eğitim koşusu değil)** `[Ölçüldü]`: aynı ağırlık + aynı 4 batch;
    tam int (görüntü G + RTN) WG'si ve ondan üretilen g8, karma koşusunun float dW'siyle (FP + BP nicemlemesi iki tarafta
    aynı). Katman ortalaması, başlangıç / tam int 10. epoch / 30. epoch (düz bölge):
    cos(Gw, dW) 1,000 / 0,995 / 0,993; cos(g8, dW) m_u 2: **0,52 / 0,53 / 0,55** (derin katmanlarda 0,26–0,40), m_u 3: 0,77 /
    0,76 / 0,76, m_u 4: 0,91 / 0,90 / 0,89, m_u 5: **0,97 / 0,96 / 0,96**; g8 sıfır oranı m_u 2: %97–98 (adım başına
    ağırlıkların ~%2–3'ü değişiyor), m_u 5: %65–84. → WG doğru hesaplanıyor; güncellemenin yönü m_u 2 yuvarlamasında
    yarıya iniyor. Tek adımlık ölçüm; adımlar boyunca ortalamada ne kadar düzeldiği ayrıca ölçülmedi.
    ||g8|| oranı m_u 5 / m_u 2 = 15,5–16,7 (+3,95…4,06 bit, katmanlarda 3,2–4,7).
  - **m_u 5 ile gereken kesir N (25.11)** `[Ölçüldü]`: hesap 1 (türetme): m_u 2'deki N (1,3–1,5) + 4,0 bit = 5,3–5,5.
    Hesap 2 (`olc_kesir_N.py --mu 5 --N0 5`, 196 adım gerçek yörünge): adım başı ||Δ|| medyan 5,19 (4,67–6,35, toplam 5,33);
    net yer değiştirme ||ΣΔ|| medyan 3,88 (2,59–5,24, toplam 3,80). Tutarlılık int 0,07–0,19, float (momentumlu)
    0,28–0,40: int adımları birbirini daha çok götürüyor (momentum yok) `[Çıkarım]`. → Adım boyu ölçütüyle N ≈ 5, net ilerleme
    ölçütüyle N ≈ 4. Gereken kesir m_u'ya bağlı: m_u 2'de ~1, m_u 5'te 4–5. D102'nin m_u'yu 2'ye indirmesi kesirsiz int8
    ağırlıkta adımı küçültmek içindi; kesir adım boyunu m_u'dan ayırıyor.
  - **m_u 5 + kesir 4 koşusu (tam int8, görüntü G + RTN, 25.11 gece)** `[Ölçüldü]`: `--mod int --goruntu_G --ae round
    --guncelleme kesir --kesir 4 --mu 5 --epoch 200 --dur 20`. Test (eğitim) 5 / 10 / 15 / 20: 44,1 (42,6) / 49,6 (48,5) /
    49,0 (49,8) / **52,0 (52,4)**; kesirsiz m_u 2: 38,2 / 40,0 / 40,2 / 41,1 (düz); karma 15 / 20: 49,1 / 54,0. → m_u 2
    yuvarlaması tam int8'in ~%41 tavanının ana nedeniydi; 15. epoch'ta tam int8 karmaya eşit. 20. epoch'taki 2 puanlık fark
    karmanın 15. epoch lr düşüşüyle açıklanabilir `[Çıkarım]`. Ayrıntı: `docs/denetim/2026-11-25-gece-logu.md`.
  - **Batch G + RTN + m_u 5 + kesir 4 (25.11 gece; yukarıdakinden tek fark `--goruntu_G` yok)** `[Ölçüldü]`: test (eğitim)
    4 / 10 / 20: 31,1 (27,6) / 26,0 (25,6) / **18,1 (19,1)**; 4. epochtan sonra eğitim doğruluğu da düşüyor. → Bu ayarda görüntü
    başına G gerekli. Batch G için ayrı adım boyu denenmedi; gerileme nedeni ölçülmedi.
  - **Görüntü G + RTN + m_u 5 + kesir 5 (25.11 gece)** `[Ölçüldü]`: test (eğitim) 5 / 10 / 15 / 20: 41,5 (37,8) / 45,8 (45,0) /
    48,5 (48,8) / 49,7 (48,9); eğitim 16. epochtan sonra ~49,5'te düz. Kesir 4 (52,0 / 52,4) daha iyi. BP'de GMS'i de RTN yapmak
    (`olc_bp_gradyan --ae round_hepsi`) dW kosinüsünü 0,997 → 0,998 değiştirdi; gereksiz. Gece özeti: `docs/denetim/2026-11-25-gece-logu.md`.
  - **Float tavanı, 200 epoch (25.11, Ego ile plan: önce iskelet, sonra int8)** `[Ölçüldü]`: `egit.py --mod float --epoch 200`
    (vgg16like, Xavier, SGD 0,01 + momentum 0,9, lr ×0,1 100. ve 150. epoch'ta; D88), 40 s/epoch, 2 sa 11 dk. Test 20 / 30 / 100 /
    200: 62,5 / 72,2 / 82,2 / **83,9** (en iyi 84,1, 122. epoch); eğitim 200. epoch'ta **99,7**. → İskelet öğreniyor (eğitim
    verisine oturuyor); önceki float30'un %64'ü sıkıştırılmış lr takvimindendi. Ön karar kuralı (Claude'un seçtiği eşikler:
    ≥ 85 iskelet sağlam, < 75 önce iskelet) "arada"ya düştü: int8'in ulaşabileceği tavan bu kurulumda ~%84; NITI tezinin fp32
    VGG16'sı %91,4, int8 %87,9, Shao Fig. 9 ~%88 (göz kararı). Kalan ~7 puanlık iskelet farkının kaynağı ölçülmedi; adaylar
    `[Çıkarım]`: dropout yok (D87), weight decay yok, D101 ağ sonu. Eğitim–test arası 16 puan → ezberleme (düzenlileştirme eksik).
    Aynı epoch'ta tam int8 (m_u 5 + kesir 4) 52,0 → int8 farkı 20. epoch'ta ~10,5 puan.
  - **Int8 adım küçültme denemeleri (25.11)** `[Ölçüldü]`: plan ve kurallar sonuçlardan önce `docs/denetim/2026-11-25-int8-av.md`.
    Koşu 1'in 20. epoch noktasından 4 kol × 5 epoch; ölçüt 23–25. epoch ortalaması (test / eğitim): A m_u 5 + kesir 4 (taban)
    51,2 / 53,1; B m_u 4 + kesir 4 53,3 / 55,3; C m_u 5 + kesir 5 53,6 / 55,4; D m_u 5 + kesir 7 **55,2 / 56,6**. Hiçbir kol
    kararsız değil. Kural 3 tetiklendi (D, B'yi 1,85 puan geçti) → kesir takvimi aday; D109 taslağı + Ego kararı bekliyor.
    `[Çıkarım]` Aynı adım küçültmede (½) B ≈ C: m_u 4'ün yön kaybı (kos 0,91) bu adımda fark yaratmıyor; D'nin üstünlüğü
    adımın daha çok (~1/8) küçülmesinden. Taban A'nın eğitimi 20. epoch'ta ~53'te düz → sabit adımda int8 erken tıkanıyor
    (float aynı epoch'ta eğitimde ilerliyordu). Sınır: adım 20. epoch'ta küçültüldü; 100. epoch'taki etkiyi birebir söylemez.
  - **Hız profili (25.11)** `[Ölçüldü]`: adım 1472 ms (≈ 289 s/epoch). conv_bp %50 (içinde float64 fold ~860 ms, int_mm ~77 ms),
    sru_goruntu %25, conv_wg %10, conv_fp %5,5, sru_wg %4,4, güncelleme %0,4. Ardından (Ego onayı) conv_bp col2im'i float64
    fold'dan int64 dilim toplamına alındı; aritmetik aynı, `kontrol_hizli` ve `kontrol_vgg_olcek` bit bit PASS. Adım 878 ms
    (≈ 172 s/epoch, test hariç).
  - **200 epoch tam int8, NITI takvimi (25–26.11)** `[Ölçüldü]`: m_u 5→4→3 (100./150. epoch), kesir 4, görüntü G, RTN;
    20. epoch noktasından. Test 30 / 100 / 150 / 200: 52,6 / 54,0 / 50,2 / 52,5; en iyi 59,6 (108. epoch). m_u 4'e geçiş
    +4 puan; ardından eğitim 111–120 ort. 61,0 → 141–150 ort. 54,8 (m_u 3'ten ÖNCE çöküş). Önceden yazılan 150. epoch kuralı
    biçimsel olarak tetiklendi (151–160 eğitim 54,18 < 141–150 54,84) ama öncülü (kayıp m_u 3'ten) veriyle çelişiyor; Y'ye
    geçilmedi.
  - **Çöküşün nedeni: `_goruntu_adim` WG hizalama taşması (26.11, hata, D numarası değil)** `[Ölçüldü]`: ağ bir görüntüyü
    kusursuz bilince CLU hatası tümden 0 → o görüntünün Gn'si 0, s_e'si canlı görüntülerden katman başına ~11 geride
    (200. epoch ağırlıkları: t aralığı 12. katmanda 20, 1. katmanda 145; canlılar arasında 7–9). WG toplamındaki
    `<< (tv - tmin)` 63'ü aşınca int64 taşıyor: 8–9. katman Gw'si çöp, 1–7. katmanda g8 %100 sıfır (donma). Sıfır hatalı
    görüntü içeren batch: 20. epoch 2/20, 25. epoch 8/20, 200. epoch 20/20 → hata erkenden beri aktif, ağ öğrendikçe büyüyor.
    Düzeltme: sıfır hatalı görüntüler tmin'den (ve toplamdan; katkıları zaten 0) çıkarıldı + taşma assert'i; yeni
    `kontrol_goruntu_int.test_sifir_hata` eski kodda FAIL (1–13. katman), yenide 6/6 PASS; `kontrol_hizli`, `kontrol_karma`,
    `kontrol_maxpool_fc`, `kontrol_vgg_olcek` PASS. Yalnızca GORUNTU_G teşhis yolu; golden/RTL etkilenmez. `[Çıkarım]` A–D kolları
    ve yukarıdaki 200 epoch sonuçları bu hatayla alındı; adım/takvim yorumları düzeltilmiş kodla yeniden sınanmalı.
  - **Düzeltme doğrulaması (26.11)** `[Ölçüldü]`: aynı 20. epoch noktası ve RNG, tek fark düzeltme; m_u 5, kesir 4, 20 epoch
    (`sonuc/v_duzeltme_mu5_k4`). Eğitim / test ort. 21–30: hatalı 53,2 / 51,5 → düzeltilmiş 56,8 / 55,1; 31–40: 54,7 / 53,3 →
    **62,3 / 59,9**; 40. epoch 64,4 / 62,0 (hatalı koşunun 200 epoch boyunca en iyisi 59,6'ydı). Eğitim epoch başına ~0,5 puan
    artıyor, düz değil. Önceden yazılan kural (≥ 1 puan → hata tıkanmaya da katkı yapıyordu) tetiklendi: "sabit adımda int8
    erken tıkanıyor" yorumunun önemli bir kısmı bu hataydı. Float aynı (30.) epoch'ta 72,2; açık ~15 puana indi, kapanmadı.
  - **Sıfırdan 200 epoch, düzeltilmiş kod (26–27.11, Ego "Sıfırdan başlat")** `[Ölçüldü]`: görüntü G, RTN, m_u 5→4→3, kesir 4,
    tohum 1 (`sonuc/t200_sifirdan_mu5_k4`, kod dc7a0e8/3864d86). Test 30 / 100 / 150 / 200: 63,5 / 73,4 / 74,2 / **73,9**
    (en iyi 74,6, 157. epoch); eğitim 200. epoch'ta 97,5. Float tavanı 83,9 → açık ~10 puan; açığın büyük kısmı ilk 30
    epoch'ta (30. epoch: float 72,2 / int 63,5).
  - **Forward pass elendi (27.11)** `[Ölçüldü]`: float200 ağırlıkları full int8 forward pass'ten 83,5 (float 83,9); t200
    ağırlıkları float forward pass'ten ~73,8. Kayıp temsilde değil, training yolunda. Betikler `final/models/cifar/teshis/ileri_yol_*.py`.
  - **Faz 1, tek adım gradient fidelity (27.11)** `[Ölçüldü]`: m_u 5'te CLU, BP, WG çıktılarının float STE gradient'iyle
    cosine'i ≥ 0,99, g8 0,97; g8 m_u 3'te 0,77. İlk 30 epoch'ta tek adımda yönü bozan aşama yok (`teshis/faz1_sadakat.py`).
  - **Faz 2, karma arm'lar, 30 epoch, tohum 1 (27–28.11)** `[Ölçüldü]`: forward int8 (hizli_model ile bit-exact), backward ve
    update float (SGD 0,01 + momentum). Ölçüt ep25–30 ort. test; kurallar run'lardan önce `docs/denetim/2026-11-28-olcum-defteri.md`.
    Float 70,4 · K2 (common G yok, `--gms_yok`) 69,8 · K3 (K0 + ReLU-backward mask GMS öncesi LMS'ten, `teshis/maske_kolu.py`)
    69,0 · K0 (görüntü G) 65,4 · K1 (K0 + BP int8) 63,4 · full int8 62,9. Mekanizma ölçümü (`teshis/gms_mekanizma.py`):
    GMS'in kestiği pozitif activation oranı K0 ağırlıklarında %7,9, common G'siz %1,3. Hiçbiri yeni karar değil; K2 Shao'dan
    sapma, K3 D86'nın alternatifi (D86 `[Çıkarım]`).
  - **K4: full int8 + LMS mask, iki tohum (28.11)** `[Ölçüldü]`: `teshis/tam_maske.py` (H._goruntu_adim monkeypatch, bit-exact
    sağlama PASS; t200 ağırlıklarında GMS'in kestiği pozitif oranı %4,5). ep25–30 ort., t200 / K4: tohum 1 62,9 / 64,5;
    tohum 2 65,2 / 65,1. Fark +1,6 / −0,1 → önceden yazılan kural "tutarsız": LMS mask'in full int8 kazancı **gösterilemedi**.
    Aynı kodda iki tohum arası 2,3 puan (seed variance): tek tohumla ölçülen Faz 2 farklarından K0→K1 (2,0) ve K1→full int8
    (0,5) noise içinde, K2/K3 farkları (4,4 / 3,6) noise'dan büyük ama tek tohum. K4 tohum 2 elektrik kesintisinde 28. epoch'ta
    durdu, checkpoint'ten sürdürüldü. D86 değişmedi; sonraki adım danışmanla.

### D108 — Table II'nin GOPS'u: RTL'in komut başına çevrim modeli, tepe ve etkin GOPS (Faz 5)
> **Özet:** Shao 771 GOPS'u nasıl hesapladığını yazmıyor → tepe başarım 2304 MAC × 2 işlem × 200 MHz = 921,6 GOPS, etkin başarım bir training adımının yararlı işlemi bölü süresi olarak tanımlandı; süre, donanımın komut izine eşit bir modelden. Sonuç: etkin 54,4 GOPS (tepenin %5,9'u; Shao 771) (bizim çıkarımımız, ölçüm). Durum: geçerli.
- **Ne:** `final/models/sistem/gops_modeli.py`. Bir eğitim adımının çevrimi = FSM'in komut listesi (golden'ın
  `komut_sablonu` döngüleri, analitik sayılır) × komut başına çevrim formülü (RTL'in durum sırasından):
  FP 12 + w·⌈h/16⌉ + T; BP 27 + wo·⌈ho/16⌉ + T (+ s2 son geçişte 4(T−1), etkin satır > 8 ise ×2); WG
  11 + w + wo + T (+1 ilk, +9 son); ÖLÇEK / SA / İŞ_BAŞLA / BİTTİ 4, CLU 85, WU 15. `tb_sistem_dizi`'ye
  komut izi eklendi (`komut_cevrim.txt`; PASS/FAIL'i etkilemez).
- **Neden:** Shao GOPS'un hesabını yazmıyor (Table II ve s. 1'de yalnızca "771 GOPS ... at 200MHz"). Tepe
  2304 MAC × 2 × 200 MHz = 921,6 GOPS; 771 bunun %83,7'si `[Çıkarım]` (Shao bu oranı söylemiyor).
- **Kanıt:** `[Ölçüldü]` Model, `tb_sistem_dizi`'nin izine karşı 8082 komutun hepsinde 0 sapma; ağ toplamları
  ag1–ag6 2518, 3722, 5736, 9746, 13621, 383657 çevrim, izle aynı (sim PASS 65142/65142, 419000 çevrim).
  Kontrol: VGG16-like'ın görüntü başına FP MAC'i 313,2 M (VGG16'nın CIFAR'daki konvolüsyon MAC'iyle aynı mertebe).
- **Sonuç (VGG16-like D101, batch 256, bir adım FP + CLU + BP + WG + WU):** 58,95 M komut, 1.766 M çevrim =
  8,83 s @ 200 MHz; 480,2 GOP (2 × MAC) → **etkin 54,4 GOPS (tepenin %5,9'u; Shao 771)**. Döküm: çevrimlerin %20'si
  akış, %80'i yükleme + komut başı/sonu. Akış çevrimlerinde MAC kullanımı %29,5 (küçük haritalarda 16 satırın
  azı dolu: 4×4, 2×2 katmanlar; akış boyuna dolgu sütunları dahil). `[Ölçüldü (model, RTL'e komut komut eşit)]`
- **Ek (19.12): iki tavan (`gops_modeli.py`; 19.12 düzeltme: 06.11'den beri burada "Yükleme tam örtüşseydi üst sınır
  272 GOPS" yazıyordu; 272 örtüşmenin değil, yükleme işinin sıfırlanmasının tavanı):

  | GOPS | 200 MHz | 40 MHz (teslim edilen) |
  |---|---|---|
  | Şimdiki | 54,4 | 10,9 |
  | Yalnız örtüşme, süre = max(akış dışı, akış) (1,25×) | 68,0 | 13,6 |
  | Yükleme işi sıfır, süre = akış (5,0×) | 272,1 | 54,4 |

  Örtüşme tek başına az kazandırır, çünkü akış dışı çevrimler (%80) akışın (%20) 4 katı. İkisi de tavan: max'ı toplam
  üzerinden almak komut başına max'tan iyimser; örtüşme satır register'larının çift tamponlanmasını ister. Dikkat: 40
  MHz tavanı (54,4) ile 200 MHz'deki şimdiki değer (54,4) aynı sayı; frekans her zaman yazılır.
- **Fark nedeni (dürüst):** (1) D50: komutlar sırayla; her DİZİ komutu kanalın haritasını tampondan yeniden
  yükler, yükleme akışla örtüşmez (Shao Fig. 8'de ön-getirme ayrı modül; çift tamponlama ima edilebilir ama metinde
  yok). (2) Dizi eşlemesi (D72/D73): FP/BP'de satırlara çıkış satırı; derin katmanlarda harita 16 satırdan küçük.
  Bunlar mimari tercih; durdurma kuralı gereği değiştirilmiyor, tezde sınırlama olarak yazılır.
- **Sınırlama:** Bütün verinin çip üstünde olduğu varsayılır (VGG16-like batch 256 gerçekte 824 RAMB36'ya sığmaz;
  harici bellek modeli yok, Shao da anlatmıyor). GOPS/W için güç: Faz 4'ün `report_power`'ı (henüz yok).
- **Ek (18.12): katman × faz dökümü** (`gops_modeli.py --dokum`, aynı model; toplamlar değişmedi: VGG16-like 1.766.043.904
  çevrim, ag1–ag6 2518 … 383657 `[Ölçüldü (model)]`). Etkin başarım = tepenin %5,9'u; bu oran frekanstan bağımsız.

  | Giriş haritası (katmanlar) | Çevrim payı | MAC payı | MAC kullanımı |
  |---|---|---|---|
  | 32×32 (1–3) | %5,0 | %18,5 | %21,9 |
  | 16×16 (4–5) | %5,6 | %18,1 | %19,0 |
  | 8×8 (6–8) | %19,5 | %30,2 | %9,2 |
  | 4×4 (9–11) | %44,2 | %27,2 | %3,6 |
  | 2×2 (12–14) | %25,6 | %6,1 | %1,4 |

  Faza göre: FP çevrimin %33,9'u (kullanım %5,8), BP %55,1 (%3,6), WG %10,9 (%18,0); SA + CLU + WU + BİTTİ %0,09. Her işin
  çevriminde akış %16–25, kalanı yükleme ve komut başı/sonu (D50). Akış sırasında MAC doluluğu FP/BP'de %23, WG'de %73.
  Yorum `[Çıkarım]`: kayıp iki kaynaktan çarpımsal: (1) yükleme akışla örtüşmüyor (her işte ~4 çevrimden 3'ü), (2) derin
  katmanlarda harita 16 satırı doldurmuyor (4×4 ve 2×2: çevrimin %70'i, MAC'in %33'ü). Shao'ya göre 771 / 10,9 ≈ 71 kat farkın
  5'i frekans (200 → 40 MHz), 14,2'si verim (771 / 54,4). bf16 dizi boyutu için girdi: daha büyük dizi derin katmanlarda
  doluluğu daha da düşürür; eşleme (D72/D73) ve yükleme örtüşmesi dizi boyutundan önce gelir.
- **Ek (18.12): yükleme + komut başı/sonu (%79,9) kırılımı** (`gops_modeli.py --yukleme`; bileşenler toplamı modelin
  `yukleme_ek`'ine eşit, betik assert'le sınıyor). VGG16-like, batch 256, toplam çevrimin yüzdesi `[Ölçüldü]` (RTL'e
  çevrim-eşit model, D108):

  | Faz | Harita yükleme | Ağırlık okuma (AGR) | Komut başı/sonu ek | Akış |
  |---|---|---|---|---|
  | FP | 7,4 | 1,5 | 16,4 | 8,6 |
  | BP | 5,9 | **23,9** | 16,5 | 8,7 |
  | WG | 4,5 | 0 | 3,8 | 2,7 |
  | **Toplam** | **17,8** | **25,4** | **36,7** | 20,0 |

  Yükleme + ek = 17,8 + 25,4 + 36,7 = 79,9 (s2 BP son geçiş eki M_BP2 < %0,05); sabit komutlar %0,1. Batch 1: harita
  14,4 / AGR 20,7 / ek 30,5 / akış 16,2, sabit komutlar 18,1 (CLU/WU payı batch'le küçülüyor).
  - Terimler `dizi_cevrimi`'den: harita = FP `w·⌈h/16⌉`, BP `wo·⌈ho/16⌉`, WG `w + wo`; ek = 12 / 27 / 11 sabitinin
    AGR dışındaki kısmı (+ WG ilk 1, son 9). AGR sayısı `[Kod okuması]` `on_getirme.v:10` ve D90:
    FP'de 16 bank paralel 1 okuma; BP'de tek banktan (o mod 16) 16 **ardışık** okuma, çünkü ağırlık bankları çıkış
    kanalına göre dizili (D82) ve BP'de sütunlar giriş kanalı ister.
  - Sonuç: harita yükleme değil, sabit komut başına maliyet baskın (AGR + ek = %62,1). Dış görüşün (Claude chat, Ego'nun
    aktardığı) hesaptan önce kaydettiği tahmin buydu ("⌈h/16⌉ = 1 olan küçük haritalarda sabit terim baskın"); Claude'un
    tahmini (harita yükleme baskın) yanlış çıktı. Tek büyük kalem BP'nin seri ağırlık okuması (%23,9).
  - Yorum `[Çıkarım]`: yükleme baskın olsaydı çare veri yeniden kullanımı olurdu; sabit baskın olduğu için çare daha az
    ve daha büyük komut (komut başına sabiti çok işe yaymak) ve BP için ağırlığı transpoze okunabilir saklamak. İkisi de
    bf16 / gelecek iş; bu tasarımda değişiklik yok.
- **Durum:** Claude, 06.11. (18.12: sayılar 200 MHz içindir; place & route sonrası 40 MHz karşılığı D113'te.)

### D109 — Final Model aritmetiği golden/RTL'e: g LMS hedefi 7, a/e LMS'inde RTN, Alg. 1 satır 6'da NITI alt yarısı (D24, D33, D40/D61'i değiştirir)
> **Özet:** Shao a ve e için de Alg. 1'i ve satır 6'da f[bp/2, 0] alt yarısını yazıyor, m_u'dan hiç söz etmiyor → gradyanın LMS hedefi 7 bit (m_u'ya GMS'te inilir), a ve e'nin LMS aşaması en yakına yuvarlama, Alg. 1'in alt yarısı f[bp/2 − 1, 0] seçildi; çünkü donanımın önceki aritmetiği VGG16-like'ı 200 epoch'ta %21,6'da bırakırken bu üç ayarla aynı ağ 2 seed'de %84,99'a ulaşıyor (makaleden sapma, ölçüm). Durum: geçerli (16×16 sistemde).
- **Ne:** SRU'nun üç davranışı değişir; ağ, grup tanımı (D76), batch boyunca ortak G, ağırlık güncellemesi (`w − g8`, ±127),
  m_u takvimi (2 → 1) ve diğer bütün bloklar aynı kalır.
  1. **g için LMS hedefi 7:** WG gradyanında LMS kaydırması `l = max(0, B − 7)`; ortak üs `G = max(0, B_max − m_u)`
     değişmez; GMS kaydırması `Δ = G − l`. Gradyan yine en çok m_u bitle ağırlığa ulaşır. `l ≥ 0` olduğu için `Δ ≤ G`.
  2. **a ve e için LMS'te en yakına yuvarlama (RTN):** atılan en üst bit 1 ise büyüklük 1 artar (işaret-büyüklük), sonuç
     ±127'ye kırpılır. GMS aşaması Alg. 1 kalır; gradyanın LMS'i Alg. 1 kalır.
  3. **Alg. 1 satır 6'nın alt yarısı f[bp/2 − 1, 0]:** alt maske h + 1 yerine h bit; Alg. 1'in kullanıldığı her yerde
     (gradyanın LMS'i, bütün GMS'ler).
- **Shao ne diyor:**
  - Alg. 1 (PDF s. 3, basılı s. 256) a, e ve g için tek yuvarlama algoritması olarak anlatılıyor; satır 6'da alt yarı
    f[bp/2, 0] `[PDF tam]` (D24, D33).
  - LMS'in hedef bit genişliği ve m_u Shao'da yok; gradyanın m_u hedefi NITI'den alınmıştı (D40, D61) `[NITI GitHub]`.
  - NITI'de a ve e için RoundShift (en yakına), g için PstoShift; PstoShift'in alt yarısı f[bp/2 − 1, 0] (NITI Alg. 3)
    `[PDF tam]`; NITI'de iki aşama yok (tensör başına tek üs).
- **Shao'dan sapma (açıkça):** (2) ve (3) Shao'nun metnine aykırı. (1) Shao'nun vermediği bir parametrenin seçimi; NITI'nin
  seçimi de değil (NITI tek aşamada doğrudan m_u bite iniyor). NITI burada hakem değil, gerekçe ölçülen öğrenme kaybı.
  `[Çıkarım, kontrol edilmedi]` Shao'nun Alg. 1'i NITI'nin PstoShift'inin aktarımı olduğu için satır 6'daki fark bir yazım
  farkı olabilir; Shao'nun metninde bunu gösteren bir şey yok.
- **Neden / kanıt:** `[Ölçüldü]` CIFAR-10, VGG16-like (D87, D101), batch 256, 200 epoch, m_u 2 → 1, `training/egit.py --mod int`.
  T = son 10 epoch (191–200) ortalama test doğruluğu.

  | Yapılandırma | T | Seed | Kaynak |
  |---|---|---|---|
  | Önceki golden/RTL (bayraksız, bit-exact) | %20,70 (son epoch %21,63) | 1 | `results/vgg16like_int` |
  | Bu madde ("Final Model": `--g_lms 7 --ae round --alt niti`) | **%84,99 ± 0,17** (85,16 / 84,81) | 2 | `results/kopru_c2d_200`, `kopru_c2d_200_t2` |
  | NITI modu (tek aşama, tensör başına üs) | %84,31 ± 0,14 | 2 | `results/kopru_c1_200`, `kopru_c1_200_t2` |
  | Float32, aynı ağ | %83,96 | 1 | `results/vgg16like_float200` |

  Her ayarın payı (30 epoch, Final Model'den tek ayar geri alınarak; tek seed, geçici): satır 6'yı Shao'ya geri almak →
  öğrenmiyor, ep12–13'te ölü kanal alarmıyla durdu (C2f, C2m); a/e'yi Alg. 1'e geri almak → ep5'te çöktü (C2g); g LMS
  hedefini m_u'ya geri almak → %60,07, NITI modunun 73,00 ± 1,23'üne göre ~−13 puan (C2a; hedef 7 ile 70,31 ± 1,52, C2d).
  Ayrıntı: `docs/plans/2026-12-04-kopru-fark-tablosu.md`. Mekanizma ölçülmedi; aday `[Çıkarım]`: Shao alt yarısının sıfıra
  doğru −0,26…−0,38 LSB sapması (D24).
- **Uygulama (16–17.12, `d109-final-model` dalı):**
  - Golden: `fe_golden.D109` bayrağı (LMS hedefi 7, hedef 7 iken `rtn_yuvarla`) ve `sru_golden.ALT_YARI = "niti"`;
    ikisini yalnız `golden/system_array/dizi_golden.py` açar. Blok ve Adım 4 golden'ı ile vektörleri değişmedi.
    `system_array/vectors` yeniden üretildi.
  - RTL: `stochastic_round` `ALT_NITI` parametresi + `rtn` girişi; `lms_group16` `D109` parametresi (LMS hedefi 7,
    `rtn = (hedef == 7)`; hedef girişi WG'de m_u olduğundan seçim işin türünü verir); `gms_group16` `ALT_NITI`;
    `sru_channel`/`sru_array` `D109` geçişi. Varsayılanlar 0 (eski davranış); 16×16 sistemde `dizi_motoru` (LMS),
    `on_getirme` (GMS) ve `tb_grup_kurucu` 1 verir. `global_max_reducer16` WG'de m_u almaya devam eder.
  - `training/`: `egit.py`'nin varsayılanları değişmedi (önceki koşuların `kaynak.txt` komutları aynı anlamı korusun);
    RTL'in aritmetiği `--g_lms 7 --ae round --alt niti`. `kontrol_hizli` iki aritmetiği de sınar (6 ağ × 2, bit bit aynı),
    `kontrol_vgg_olcek` varsayılan D109, `--eski` önceki aritmetik (ikisi de PASS) `[Ölçüldü]`.
- **Maliyet:** tahmin `[Çıkarım]` ~+1,5–3k LUT'tu; ölçüm `[Ölçüldü]` (17.12, "sistem" parçası, 07.11'le aynı ayar: zamanlamaya
  duyarlı, `flatten none`) **+9.353 LUT**: sistem 288.126 → 297.479. Dağılım: 16 LMS × +454 = +7.264 (şerit başına +22…+43;
  RTN'nin değişken konumlu bit seçimi `mag[bp − 1]` ve ±127 kırpma), 16 GMS × +112 = +1.792 (şerit başına +7; NITI alt maskesi),
  motorun kendi mantığı +295. FF, LUTRAM, BRAM, DSP değişmedi; WNS −11,849 ns aynı (en kötü yol CLU → bölücü). Tahmin 3–6 kat
  düşük kalmıştı. Toplam (pe_dizi 148.214 değişmedi + sistem 297.479) **445.693 LUT, %102,9** (önce %100,7): sığmama bu
  maddeden önce de vardı, D109 açığı ~9k büyüttü (`RESULTS.md` §1).
- **Test batch'i (18.12) `[Ölçüldü]`:** C2d-200 koşularının test doğruluğu `--test_batch 500` ile ölçülmüştü; donanım komutunun
  `b` alanı 8 bit (batch ≤ 256), int ileri geçişin giriş ölçeği ve ortak G'si batch boyunca. 200. epoch ağırlıklarıyla
  (`durum.pt`) 500 / 250 / 200: tohum 1 %85,60 / 85,53 / 85,60, tohum 2 %84,64 / 84,67 / 84,67 (500 `egri.csv`'yle aynı). Fark
  ≤ 0,07 puan: Final Model'in test doğruluğu (84,99 ± 0,17) donanımın batch sınırına duyarsız (`training/diagnostics/olc_test_batch.py`).
- **Kaynak notları (18.12):**
  - **Satır 6, üç kaynak `[PDF tam]` (Ego'nun okuması):** Shao Alg. 1 satır 6 `f[bp/2, 0]`; NITI TPDS Alg. 3 satır 6 ve NITI
    tezi Alg. 8 (s. 36) `f[bp/2 − 1, 0]`. Örtüşme (bp/2 biti iki yarıda) yalnız Shao'da. Shao Alg. 1'i "NITI Training
    Framework" başlıklı II-B'de, "NITI adopted …" cümlesinin ardından veriyor; "NITI'den alındı" diyen cümle yok. Yukarıdaki
    "aktarım farkı olabilir" çıkarımı bu üç kaynakla tutarlı; D24'ün ölçtüğü sıfıra doğru sapmanın kaynağı bu bit.
  - **(2)'nin dayanağı NITI'nin kodu `[NITI GitHub]`:** `wangmaolin/niti` commit `d09733516edb524531d6fa50b96612bf13c731e2`,
    `ti_torch.py:460–461` `ACT_ROUND_METHOD = ERROR_ROUND_METHOD = RoundShift`, `:463` `GRAD_ROUND_METHOD = PstoShift`
    (kullanım `:112`, `:127`, `:147`; başka dosya bunları değiştirmiyor, `main.py:42–44` yalnız logluyor). `RoundShift`'in
    docstring'i "stochastic rounding" diyor ama gövdesi (`:28–31`) en yakına yuvarlama + `int8_clip`. Yani (2) Shao'nun
    metninden sapma, NITI'nin yayımlanmış gerçeklemesiyle uyumlu. Negatif tam yarılarda (ör. −2,5) NITI ile aynı
    davranıp davranmadığımız **belirlenemedi** (bizimki işaret-büyüklük, eşitlikte sıfırdan uzağa). (18.12 düzeltme: bu
    notun ilk hâli "NITI tabana bölüyor, −2,5 → NITI −2, biz −3" diyordu; Python'un taban bölmesiyle yapılmış bir yeniden
    yazıma dayanıyordu, geri çekildi.) NITI'nin ortamında (Dockerfile `pytorch:1.7.0`) tensör `//` sıfıra doğru kesiyor
    olabilir; öyleyse davranışlar örtüşür `[Çıkarım: tensör // → floor_divide; kanıt PyTorch 1.13 dokümanının "Before
    PyTorch 1.13 torch.floor_divide() incorrectly performed truncation division" cümlesi]`. Teslim buna bağlı değil;
    PyTorch 1.7'de koşturulmadı.
  - **C2g'de karışıklık `[Kod okuması]`:** C2g (`--ae alg1`, `--alt niti`) a/e'yi NITI'nin doğru alt yarısıyla
    (`hizli_model.py:63`, h bit) ama doymasız (`DOYMA = False`, D59; 127 + 1 → −128) yuvarladı; RTN yolu (`round_shift`)
    ±127'ye kırpıyor. C2g iki şeyi birlikte değiştirdi (pseudo-stochastic / RTN ve sarma / kırpma); çöküşün hangisinden
    geldiği ayrılmadı. LMS hedefi 7'de grup maksimumu 64–127'de, yukarı yuvarlanırsa en büyük elemanın işareti döner;
    aday bu `[Çıkarım, sarma sayısı ölçülmedi]`. Doymalı pseudo-stochastic a/e denenmedi; `--doyma` global (g ve GMS'i de
    değiştirir), tek faktörlü koşu değil. Gelecek iş.
  - **NITI tezi Tablo 3.3 tek faktörlü değil (Ego'nun okuması):** §3.4 girişi şemanın a, e ve g'ye birlikte uygulandığını
    söylüyor; tablo m_u = 1 ile (nearest 62,79 / pseudo 86,14 / stochastic 86,36). a/e'nin payı g'ninkinden ayrılamaz, (2)'ye
    karşı delil sayılmaz; NITI'nin kendi kodu da a/e'de RoundShift kullanıyor.
  - Durum: Ego "Evet, ekle" (18.12); Shao/NITI PDF okumaları Ego'nun, kod okumaları ve yazım Claude'un; dış görüşle tartışıldı.
- **Değiştirdiği maddeler:** D24 (alt yarı), D33 (a/e yuvarlaması), D40 ve D61 (gradyanın LMS hedefi). Bu maddeler blok
  testlerinde ve Adım 4'te (parametre varsayılanı 0) aynen geçerli; 16×16 sistemde yerlerini D109 aldı.
- **Durum:** Ego'nun kararı (16.12, "uygulamaya geçelim"); danışmana sunulacak. Taslak: `docs/plans/2026-12-16-d109-taslagi.md`.
  Hazırlayan Claude; sayısal sonuçlar Ego'nun koşuları; Shao/NITI atıflarını Ego makaleden kontrol edecek.

### D110 — GMS yuvarlayıcısı 8 bit girişli (`sr8_round`); davranış aynı
> **Özet:** Shao GMS'in donanımını ayrıntılandırmıyor → GMS'in girişi LMS'in 8 bitlik çıkışı olduğu için yuvarlayıcı 32 bit yerine 8 bitlik girişle kuruldu; davranış bütün girdi uzayında bit bit aynı, LUT dörtte bire indi (mühendislik tercihi, ölçüm). Durum: geçerli.
- **Ne:** `gms_group16`'nın 16 şeridi `stochastic_round` (32 bitlik `q32`, işaretle genişletilmiş giriş) yerine
  `rtl/blocks/sru/sr8_round.v`'yi kullanır: 9 bitlik büyüklük, `bp ≥ 9` ve `h ≥ 9` için koruma (bütün büyüklük kesirli kısma
  düşer). `ALT_NITI` parametresi aynı. `gms_group16`'nın portları değişmedi; blok testleri, Adım 4 ve 16×16 sistem aynı
  modülü kullanır. LMS'in yuvarlayıcısı (`stochastic_round`) değişmedi.
- **Shao ne diyor:** GMS tampondan PE'ye giden yolda yapılıyor (Fig. 6, D78) `[PDF şekil]`; GMS yuvarlayıcısının bit genişliği
  ve yapısı yok (sayfa/şekil Ego kontrol edecek).
- **Neden / kanıt:** VC709'a sığmak (D109 sonrası LUT %102,9). `[Ölçüldü]` `tb_sr8_esdeger`: v = −128…127, bp = 0…31,
  ALT_NITI 0/1 → 16.384/16.384 aynı; ALT_NITI bilerek karıştırılınca fark yakalanıyor (spike, 17.12). Etki alanındaki
  21 test (blocks/sru 9, system_step4 6, system_array 6) beklenen sayılarla PASS.
- **Maliyet / kazanç `[Ölçüldü]`** (17.12, zamanlamaya duyarlı sentez, `flatten none`): GMS grubu 4.454 → 1.126 LUT
  (bağlam içinde); `on_getirme` 87.861 → 34.615; sistem parçası 297.479 → 243.920 (**−53.559**). FF, BRAM, DSP aynı;
  WNS −11,849 ns aynı (yol CLU → bölücü).
- **Durum:** Claude'un önerisi, Ego'nun onayı (17.12; tasarım `docs/plans/2026-12-17-lut-sigdirma-tasarim.md`).

### D111 — Psum FIFO'ları BRAM'da: satır başına bellek, ortak işaretçi, saatli okuma (D74'ün fiziksel yeri)
> **Özet:** Shao Psum FIFO'yu PE'nin içinde çiziyor (Fig. 2) ama belleğin türünü vermiyor → 256 FIFO'nun işaretçileri hep aynı olduğu için mantıkta PE başına FIFO korunup fiziksel olarak tek modülde, satır başına bir BRAM'da toplandı; LUTRAM 44k → 0, BRAM +456 tile (mühendislik tercihi, ölçüm). Durum: geçerli (16×16 sistemde).
- **Ne:** `rtl/system_array/psum_bellek.v`: tek işaretçi seti (yaz/oku/doluluk), satır başına `(* ram_style = "block" *)`
  bellek (16 PE × 128 bit = 2.048 bit × 64), PE (r,c)'nin kaydı satır r belleğinin `[128c +: 128]` dilimi. Baş kayıt saatli
  okunur (FWFT: okuma adresi bir sonraki baş). Yönlendirme yok: bir kenarda yazılan kayıt o kenarda baş olduysa çıkış bir
  çevrim eskidir; kayıt en erken iki kenar sonra kullanılabilir. **Koruma:** o çevrimde baş kullanılırsa (`ps_oku` ya da
  `ps_sec`, FIFO boş değilken) yapışkan `gecersiz` bayrağı kalkar, `pe_dizi` onu `ps_tasma`'ya VEYA'lar. **Bayrağın sınırı:**
  yalnız `ps_oku`/`ps_sec` ile kullanımı görür; BP s2 boşaltması (`dizi_motoru` A_grup) başı onlarsız okur ve kapsanmaz.
  O yolda eski baş için son geçişin tek kayıt yazması (og_T = 2) gerekir, bu olmuyor `[Çıkarım]` (17.12 gözden geçirmesi,
  simülasyonla değil); motorun zamanlaması değişirse yeniden bakılmalı. `pe_dizi`'nin
  portları değişmedi. `rtl/system_step4/psum_fifo.v` (Adım 4) değişmedi.
- **Shao ne diyor:** PE "nine MACs, several multiplexers, and a partial sum (Psum) FIFO queue" içeriyor (III-A), Fig. 2'de
  FIFO PE'nin içinde `[PDF tam]`. Belleğin türü, boyutu yok. Table I'deki 24.704 LUTRAM'ın Psum FIFO'larından gelip
  gelmediği yazmıyor `[Çıkarım]`.
- **Shao'dan sapma:** mantıkta yok (her PE'nin kendi kuyruğu, D74); fiziksel olarak FIFO PE'nin dışında, satırın ortak
  belleğinde. Table I karşılaştırmasında BRAM satırı Shao'dan uzaklaşıyor (896'ya karşı 1.280).
- **Neden / kanıt:** VC709'a sığmak. `[Ölçüldü]` spike (17.12): BRAM davranışlı model (çarpışmada X) ile `tb_dizi_motoru`,
  `tb_fsm_dizi`, `tb_sistem_dizi` PASS, X kullanımı 0 → motorun zamanlaması (D98 BP s2 boşaltması dahil) yazılan kaydı en
  erken iki çevrim sonra kullanıyor. Gerçek modülle system_array 6/6 PASS. Bayraklar her İŞ_BAŞLA'da sıfırlandığı için
  `tb_pe_dizi`, `tb_dizi_motoru`, `tb_sistem_dizi` 17.12'den beri bayrağı her çevrim izliyor (yapışkan); bununla da PASS, bayrak
  hiçbir çevrimde kalkmadı. İzlemenin işe yaradığı ölçüldü: bayrağı bir kez kaldıran mutant eski testlerde PASS, yenilerde FAIL. `tb_pe_dizi`'nin kendi
  rastgele uyaranı bu kurala uyacak şekilde kısıtlandı (beklenen 2.363.392 → 2.329.600); aynı uyaran eski `psum_fifo` ile de
  2.329.600/2.329.600 PASS; eski uyaranla yeni modül FAIL + `ps_tasma = 1` (bayrak ihlali yakalıyor).
  Sınır: güvence 6 test ağına dayanıyor (en çok 48 kanal, batch 4); daha büyük ağlarda bayrak ihlali raporlar, düzeltmez.
- **Maliyet / kazanç `[Ölçüldü]`** (17.12, "dizi" parçası): LUT 148.214 → 98.465 (**−49.749**; LUTRAM 44.032 → 0, 256 kopya
  işaretçi mantığı da kalktı); FF 40.192 → 34.981; BRAM 0 → 456 tile (448 RAMB36 + 16 RAMB18; satır başına 28 + 1);
  `psum_bellek` 414 LUT, 165 FF. `pe_dizi` tek başına WNS +1,000 → +0,954 ns.
- **Toplam (D110 + D111):** LUT 342.385 (**%79,0**; önce 445.693, %102,9), BRAM 1.280 tile (%87,1), FF 63.157, DSP 2.354.
  Place & route yapılmadı.
- **Not:** BRAM 512 derinlikli; derinlik 64'ten (D74, D12) büyütülse bile BRAM sayısı değişmez (açık nokta olarak kalır).
- **Durum:** Claude'un önerisi, Ego'nun onayı (17.12; tasarım `docs/plans/2026-12-17-lut-sigdirma-tasarim.md`).

### D112 — A_grup'un kaynak seçimi PE dizisinde (`pe_dizi.a_flat`); dizi→motor sınırı 114.688 → 8.192 tel
> **Özet:** Birleşik place & route sıkışıklıkta (global congestion level 7) düştü; kök neden ölçüldü: motor her PE'nin 448 bitini alıp 32'sini seçiyordu. Seçim üreticinin yanına (pe_dizi) taşındı; aritmetik ve gecikme aynı, 6 test aynı sayılarla PASS. Yerleşim sıkışıklığı azaldı ama route yine level 7'de düştü (mühendislik tercihi, ölçüm). Durum: geçerli; route açık.
- **Ne:** `pe_dizi` yeni portlar `a_sec[1:0]` (0: `cikis` şerit 0, 1: FIFO başının `a_ds` kelimesi, 2: akümülatör `a_wq`,
  `a_wq ≥ 8` → 8; 3 → 0 gibi), `a_ds[1:0]`, `a_wq[3:0]`, çıkış `a_flat[R*C*32]` (kombinasyonel, PE başına 32 bit).
  `dizi_motoru`: `a_sec = (durum == M_BP2) ? 1 : (durum == M_WG) ? 2 : 0`, `a_ds = ds[1:0]`, `a_wq = wq`; A_grup'un dört dalı
  `a_v`'den okur, satır/sütun geçerliliği (A_gec, `j < nc`, BP s2 sınırları) motorda kaldı. D99'un 4'e 1 / 9'a 1 seçicileri
  (ps_bas şeridi, `akum_sec`) motordan kalktı. `cikis_flat`, `g_flat`, `ps_bas_flat` pe_dizi'de port olarak duruyor
  (tb_pe_dizi kullanıyor), motor bağlamıyor. `sentez.tcl` kara kutusu güncellendi.
- **Varsayım:** kaynak dizi genelinde tek sinyal; FP/BP s1 çıkışı alınırken durum M_BP2 / M_WG olmamalı (kod okuması
  `[Çıkarım]`). Simülasyon denetimi (`translate_off`, "HATA D112") 6 testte hiç tetiklenmedi `[Ölçüldü]`.
- **Shao ne diyor:** Fig. 8'de satır çıkışları SRU'ya gidiyor, seçimin nerede yapıldığı yok `[PDF şekil]`. Sapma yok
  (mantık aynı); fiziksel yerleşim tercihi.
- **Neden / kanıt `[Ölçüldü]` (17.12):** D112 öncesi birleşik P&R (iki koşu: varsayılan ve AltSpreadLogic_high +
  AlternateCLBRouting) route'ta level 7 ile düştü; sıkışık pencerelerde u_dizi %24–44, u_motor %20–23. Dizi→motor sınırı
  256 × 448 = 114.688 tel, kullanılan 8.192 (14×). Pencerelerdeki BRAM'ların ~%56'sı D111'in `u_ps`'i (geri alınamaz).
- **Test gücü (mutant kapısı) `[Ölçüldü]`** (17.12, XSIM komut satırı, davranışsal bölücü; gerçek IP ile yeniden koşulmadı: mutant'lar PE
  seçimini hedefliyor, bölücüye dokunmuyor): motorda PE 255'in A_grup'u PE 254'ten seçilince 4 modun 4'ü FAIL
  (`tb_dizi_motoru`: FP 26.159, BP s1 1.269, BP s2 321, WG 189 hata / 57.957; `tb_sistem_dizi`: 32.207 / 1.476 / 356 / 211
  hata / 65.142). D112 sonrası pe_dizi'de aynı mutant `tb_pe_dizi`'de FAIL 8.719. `tb_pe_dizi` her çevrim 256 PE'nin `a_flat`'ını
  rastgele `a_sec`/`a_ds`/`a_wq` ile modele karşı denetliyor: 4.659.456/4.659.456 PASS (önce 2.329.600). Diğer 5 test aynı
  sayılar (davranışsal bölücü, xsim). **Gerçek bölücü IP ile Vivado'da (Ego, 18.12) 6/6 PASS, aynı sayılar** (`tb_sistem_dizi`
  65.142/65.142, 419.000 çevrim). `tb_on_getirme` ilk denemede GUI'nin "Spawn failed" hatası (Common 17-180, araç tuzağı) yüzünden
  koşmadı; tek başına tekrarında PASS 25.054.785/25.054.785.
  Çevrim sayısının iki bölücüde aynı çıkması tasarım gereği: IP'nin gecikmesi 66 çevrim (`div_gen_0Z.xci`, `C_LATENCY` 66),
  davranışsal model de 66 aşamalı kaydırma hattı (`sim_model/div_gen_0Z_davranissal.v`); CLU sonucu `tvalid`'e bakmadan sabit
  66 çevrimlik etiket hattıyla okuyor (`clu_top.v`, `DIV_LATENCY = 66`). Gecikme değişirse (IP'nin yeniden üretilmesi, Vivado
  sürümü, başka cihaz) CLU hata vermeden yanlış kanala yazar `[Çıkarım, koddan]`; gerçek IP ile PASS iki gecikmenin bugün eşit
  olduğunu gösteriyor.
- **Maliyet `[Ölçüldü]`** (iki parçalı sentez): dizi LUT 98.465 → 147.315 (+48.850; PE başına ~190, tahminim 40–60 yanlıştı),
  sistem 243.920 → 186.606 (−57.314); toplam 342.385 → 333.921 (%77,1). BRAM, DSP aynı. Birleşik opt sonrası 333.454 LUT.
- **Sonuç `[Ölçüldü]`** (direktifli P&R, aynı direktifler):

  | | D112 öncesi | D112 |
  |---|---|---|
  | Placer tahmini (N/S/E/W pencere) | 16 / **64** / 16 / 16 | 16 / 16 / 32 / 16 |
  | Place 46-14 "highly congested" | var | yok |
  | En kötü yerleşim penceresi | South level 6, 103% (u_og 49%, u_dizi 24%, u_motor 21%) | East level 5, 104% (**u_og 84%**) |
  | Post-place WNS / başarısız uç | −14,76 ns / 252.368 | −13,69 ns / 250.525 |
  | Route max (N / S / E / W) | 108,8 / 103,3 / 90,4 / 97,7 % | 100,7 / 99,2 / 93,5 / **117,5** % (W 32×32) |
  | Route | level 7, düştü | **level 7, düştü** (1 sa 13 dk, tepe 10,0 GB) |

  Yorum `[Çıkarım]`: dizi kaynaklı sıcak nokta kalktı; kalan yerleşim sıcak noktası on_getirme (Rent 0,65, 40k instance,
  17.12 karmaşıklık raporu). Route'un level 7'si D112 ile değişmedi; çip seviyesinde ikinci bir sıkışıklık kaynağı var.
- **Ders (bf16/FP32 çalışması için de geçerli):** genişliği daralan seçiciyi tüketicide değil üreticinin yanına koy; sentez
  raporu (LUT) bunu göstermez, sınırdaki tel sayısı gösterir. Bu tasarımda tek başına yetmedi.
- **Durum:** Claude'un önerisi, Ego'nun onayı (17.12, "D112, 3 gün kutu"; plan `docs/plans/2026-12-17-d112-plan.md`). Durma
  kuralı gereği on_getirme'ye Ego'suz başlanmadı; sıradaki adım Ego'nun kararı (kutu sonu 20.12).

### D113 — Birleşik place & route kapandı: satır bantlı pblock kat planı, saat 25 ns (40 MHz); RTL değişmedi
> **Özet:** D112'den sonra da route level 7'de düşüyordu; ölçüm PE dizisinin ve LMS'in çipe dağınık yerleştiğini gösterdi → PE satırı r, o satırın Psum belleği, P_grup[r] ve LMS[r] aynı yatay banda bağlandı (16 pblock). Route ilk kez tamamlandı (0 hatalı net). 5 ns'e ulaşılamıyor (WNS −18,4 ns); 25 ns'te bütün zamanlama kısıtları tutuyor (WNS +0,173 ns). Raporlanan frekans 40 MHz, Shao 200 MHz (mühendislik tercihi, ölçüm). Durum: geçerli.
- **Ne:** `rtl/system_array/yerlesim.tcl` (RTL ve sentez aynı). `adim kuru`: iki sentez checkpoint'i tek netliste
  (`link_design`, pe_dizi kara kutuya) + `opt_design`. `adim kat`: saat kısıtı (`saat_ns`, varsayılan 25), 16 pblock, place
  (`AltSpreadLogic_high`), route (`AlternateCLBRouting`), raporlar. Bantlar: cihazın 500 SLICE satırı 5'erli birimlere
  (1 birim = 1 RAMB36 = 2 DSP48 satırı) bölünür, 100 birim = 12 × 6 + 4 × 7; her bant çipin bütün genişliği. Banda bağlananlar:
  `u_motor/u_dizi/satir[r]`, `u_motor/u_dizi/u_ps/satir[r]`, `u_motor/P_grup_reg[k]` (k / 512 = r), `u_motor/lms[r]`
  (bant başına ~18 bin hücre; LUT ~%41, DSP %57–67, BRAM %27–34 dolu). FSM, ön-getirme, tamponlar, CLU, WU serbest.
  Betik 17–18.12'de iki parça hâlinde koştu (birleştirme + pblock); repo'daki hâli ikisinin birleşimi. Repo betiği pblock
  aşamasına kadar koşturuldu: ürettiği pblock XDC'si (54.354 satır) gece koşusununkiyle birebir aynı `[Ölçüldü]`; place/route
  bu hâliyle yeniden koşulmadı.
- **Shao ne diyor:** P&R, floorplan ve kısıt yazmıyor; Table II ve s. 1 "at 200MHz" `[PDF]`. **Sapma:** frekans 200 → 40 MHz.
  Kat planı fiziksel yerleşim tercihi, mantık aynı.
- **Teşhis `[Ölçüldü]`** (17.12, D112 yerleşimi, scratchpad betiği, repo'da yok): sınır netlerinin yarı çevre tel boyu (HPWL,
  dikey, INT ızgara birimi). Tasarımın toplam dikey talebi ~5,7 M (1/40 örnekten, kaba). motor ↔ pe_dizi ~1,41 M (~%25):
  `a_flat` 8.192 net 763 k (net başına ortalama 93 satır), motor → PE yayın 2.310 net / 296 k pin 652 k (ortalama 282 satır).
  on_getirme ~0,27 M (~%5). Yerleşimde ön-getirmenin kalanı Y 13–491'e, LMS'ler (130 k hücre) çipin tamamına yayılmıştı.
  Sonuç: sıkışıklığın kaynağı mantığın büyüklüğü değil yerleşimin dağınıklığı; on_getirme'ye RTL müdahalesi gerekmedi.
- **Sonuç `[Ölçüldü]`** (aynı netlist, aynı direktifler; değişen yalnızca pblock ve saat):

  | | D112 (pblock yok, 5 ns) | pblock, 5 ns | pblock, 25 ns |
  |---|---|---|---|
  | Placer tahmini (N/S/E/W pencere) | 16 / 16 / 32 / 16 | 16 / 16 / 16 / 16 | 16 / 8 / 32 / 8 |
  | En kötü yerleşim penceresi | East level 5, %104 (u_og %84) | level 5 üstü yok | East level 5, %100 (lms[5] %38, u_dizi %36) |
  | Yerleşim sonrası WNS | −13,69 ns | −14,74 ns | +0,849 ns |
  | Route | level 7, **düştü** | **tamam**, 574.353 / 574.353 net | **tamam**, 573.559 / 573.559 net |
  | Route max sıkışıklık (N/S/E/W) | 100,7 / 99,2 / 93,5 / 117,5 % | 86,2 / 86,1 / 85,2 / 86,7 % (8×8–16×16) | router tablo basmadı (eşik altı `[Çıkarım]`) |
  | Global routing kullanımı (dikey / yatay) | — | %49,0 / %53,6 | %47,1 / %51,2 |
  | Route sonrası WNS / TNS / WHS | — | −18,442 ns / −3,24 M ns / +0,094 ns | **+0,173 ns / 0 / +0,062 ns** |
  | Süre place + route / tepe bellek | route 1 sa 13 dk (düştü) / 10,0 GB | 37 dk + 7 sa 43 dk / 12,6 GB | 19 dk + 49 dk / 10,6 GB |

  5 ns koşusunda router 8 rip-up turunun her birinde çakışmayı sıfıra indirdi, ulaşılamaz zamanlama için yeniden söktü;
  25 ns'te tek turda sıfır. Yani 5 ns'te de route edilebilir; süreyi zamanlama kovalamak uzatıyor `[Çıkarım]`.
- **Kritik yol (25 ns, route sonrası) `[Ölçüldü]`:** `u_motor/FSM_sequential_durum_reg[1]` → `u_vt/bank[12].mem_reg_22/ENARDEN`,
  24,44 ns: mantık 0,35 ns, tel 24,09 ns (%99), 2 seviye. İlk 20 yolun (benzersiz uç) hepsi iki kaynaktan: bu FSM biti → veri
  tamponu bank'larının BRAM enable'ı, `m_is_basla_reg` → Psum satır 0 BRAM'larının yazma izni; hepsi 2 seviye, tel ~%98–99.
  Çipe yayılan kontrol netleri; aritmetik değil.
  Yerleşim sonrası ikinci yol LMS'ti (`P_grup` → `B_c8`, 23,76 ns, 49 seviye, tel %79). 5 ns route'unda en kötü yol LMS
  (23,41 ns, 42–47 seviye, tel %83).
- **Frekans:** kısıtı tutan saat 25 ns → **40 MHz** (raporlanan). Bu yerleşimin en kötü yolundan 1 / (25 − 0,173) ≈ 40,3 MHz
  `[Çıkarım]`; başka bir saatle yeni yerleşim başka yol verir. 20 ns denenmedi: gece planındaki eşik WNS ≥ +6 ns idi (Ego onayı,
  18.12), +0,173 altında.
- **Kaynak (route sonrası) `[Ölçüldü]`:** 25 ns'te LUT 300.493 (%69,4), FF 62.212, BRAM 1.280 (%87,1), DSP 2.354; 5 ns'te LUT
  328.623 (%75,9). Sentez toplamı 333.921. Farkı placer'ın LUT birleştirmesi ve zamanlama kopyalaması açıklıyor olabilir
  `[Çıkarım]`; Table I sentez sayısında kalır.
- **Güç (40 MHz) `[Ölçüldü]`:** route sonrası vektörsüz `report_power`, güven "Medium", bağlamsız (I/O yok): **4,683 W** = dinamik
  4,226 (BRAM 1,533, sinyal 1,441, LUT 0,699, DSP 0,409, saat 0,145) + statik 0,457 (Tj 30,3 °C). Sentez sonrası 200 MHz tahmini
  24,3 W idi (Table II'nin eski satırı); 5 kat düşük frekansla tutarlı `[Çıkarım]`. DRC: 0 hata, uyarılar DSP pipeline önerileri
  (DPIP/DPOP) ve CFGBVS. Gerçek anahtarlama verisi (SAIF) yok.
- **GOPS (40 MHz) `[Çıkarım]`, D108'in çevrim modeliyle:** çevrim sayısı frekanstan bağımsız ve D111/D112'den sonra değişmedi
  (`tb_sistem_dizi` 17.12'de yine 419.000 çevrim `[Ölçüldü]`). Tepe 2304 × 2 × 40 MHz = **184,3 GOPS** (200 MHz'de 921,6). Etkin:
  480,2 GOP / (1.766 M çevrim / 40 MHz = 44,15 s) = **10,9 GOPS** (200 MHz'de 54,4; Shao 771). Verim 10,9 / 4,683 = **2,32 GOPS/W**
  (tepe ile 39,4; Shao 47,38). Etkin/tepe oranı (%5,9) frekansla değişmez.
- **Ne değil:** frekansı yükseltmek için RTL'e dokunulmadı. Yükseltecek adaylar `[Çıkarım]`: yüksek fanout'lu kontrol netlerini
  kopyalamak (`MAX_FANOUT` / register çoğaltma; ilk 20 yolun hepsi bu tip) ve 0 FF'li LMS/GMS ağaçlarına pipeline (LUT'ların ~%37'si
  bu iki blokta: LMS ~105,6 k + GMS ~18 k, ikisinde de FF 0; 17.12 hiyerarşi raporları). İkisi de yeni doğrulama ister, teslim öncesi yapılmadı; gelecek iş.
  Aynı listede: bölücüde el sıkışması yok, CLU sabit gecikmeyle okuyor (betikle korunuyor, D114).
- **Ders (bf16/FP32 çalışması için de geçerli):** sentezde sığan tasarım yerleşimde dağılabilir; büyük düzenli dizilerde mantığı
  veri akışına göre bantlara bağlamak (kat planı) RTL değiştirmeden route'u kapattı. Saat kısıtı ulaşılabilir seçilmeli:
  ulaşılamaz kısıt route süresini 9 kat uzattı.
- **Ek (19.12): tekrar üretilebilirlik.** Repo'daki `yerlesim.tcl` (6bb062f, değiştirilmeden) ayrı bir klasörde baştan
  koşuldu: `kuru 25` (23:58 → 00:07, kara kutu 0) ardından `kat 25` (00:07 → 01:25; place 00:30, route ~55 dk). Girdi:
  17.12'deki iki sentez checkpoint'i (`dizi_sentez.dcp`, `sistem_sentez.dcp`; git dışı). Sonuç `[Ölçüldü]` 18.12 ile aynı:
  WNS +0,173 ns, WHS +0,062 ns, 413.772 uç; 573.559 net tamamen route'lu, 0 hata; 4,683 W; LUT 300.493, FF 62.212, BRAM 1280,
  DSP 2354. Dört raporun (zamanlama, kaynak, route durumu, güç) farkı yalnız başlık satırları (tarih, host, komut yolu).
  Kapsam: betik + checkpoint'ten bitstream öncesine kadar tekrar üretilebilir; Vivado aynı girdide deterministik olduğu için
  bu gürültü ölçümü değil. Sentez yeniden koşulmadı (RTL → checkpoint adımı bu ekin dışında).
- **Durum:** Claude'un önerisi (kat planı: Ego, 17.12 "Pblock kat planı dene"; 25 ns: dış görüşün önerisi, Ego "Evet, sıraya al";
  gece planı ve eşik: Ego "Onaylıyorum", 18.12). Raporlar `rtl/system_array/sentez_cikti/*_birlesik_kat25_*`, 5 ns
  `*_birlesik_kat_*`; checkpoint'ler git dışı.

### D114 — Bölücü gecikmesi betikle denetleniyor: IP, davranışsal model ve CLU aynı sayıyı görmezse Vivado akışı durur
> **Özet:** CLU bölücü sonucunu `tvalid`'e bakmadan sabit 66 çevrimlik etiket hattıyla okuyor; IP'nin gecikmesi "Automatic" yapılandırmalı, yani IP yeniden üretilince değişebilir ve o zaman CLU hata vermeden yanlış kanala yazar → beş Vivado betiğinin başına ve IP'nin `upgrade_ip`'inden sonrasına sayıları karşılaştıran bir kontrol eklendi (mühendislik tercihi, ölçüm). RTL değişmedi. Durum: geçerli.
- **Ne:** `rtl/blocks/clu/gecikme_kontrol.tcl`, `bolucu_gecikme_kontrol repo ?ip?`: `clu_top.v` `DIV_LATENCY`,
  `sim_model/div_gen_0Z_davranissal.v` `GECIKME`, `ip/div_gen_0Z.xci` `C_LATENCY` ve verilirse açık projedeki IP'nin
  `CONFIG.latency`'si. Biri farklıysa `error`, betik durur. Çağrılan yerler: `blocks/clu`, `blocks/fe`, `system_step4`,
  `system_array` `run_sim.tcl`'leri ve `system_array/sentez.tcl` (dosya denetimi `repo` tanımlanınca; IP denetimi
  `upgrade_ip`'ten sonra, `run_sim`'lerde davranışsal modele düşüşü yakalayan `catch`'in dışında, yani uyuşmazlık sessizce
  davranışsal modele geçmez).
- **Neden:** `div_gen_0Z.xci`'de `latency_configuration` = "Automatic", `latency` 66 `[Ölçüldü]`. Davranışsal model ve CLU
  66'yı elle taşıyor; gerçek IP ile 6/6 PASS (D112) bugün eşit olduklarını gösteriyor, yarın için koruma değil. Vivado sürümü,
  IP'nin yeniden üretilmesi ya da başka cihaz (bf16 çalışması) sayıyı değiştirebilir `[Çıkarım]`.
- **Kanıt `[Ölçüldü]`** (18.12, Vivado 2026.1 batch): gerçek dosyalar 66 = 66 = 66, `upgrade_ip` sonrası IP 66 → geçer.
  `clu_top.v` kopyasında 65 → `BOLUCU GECIKMESI UYUSMUYOR`. IP elle Manual / 60 → aynı hata.
- **Ne değil:** CLU'ya `tvalid` el sıkışması eklenmedi (RTL, durdurma kuralı); gelecek iş, D113'ün listesinde.
- **Durum:** dış görüşün önerisi (Ego'nun aktardığı), Ego "Gecikme kontrol betiğini yaz" (18.12); yazan Claude.

---

## Mimari zayıflıklar (makalenin kendi sorunları, tez tartışması için)

- CLU'nun N paralel divider'ı sınıf sayısıyla ölçeklenmiyor (**doğrulandı**:
  Vivado BASIC lisansının 50.000 instance sınırına çarptık, 10x64-bit
  divider 80.053 instance'a çıktı — tek paylaşımlı + zaman-paylaşımlı
  tasarıma geçildi, CLU'da çözüldü)
- GMS (SRU'nun 2. aşaması) katmanın tamamı bitene kadar pipeline'ı durduruyor
- EPU ve TEU her zaman ikisi de hesaplanıyor, güç israfı
- 16x16 sabit PE dizisi, 16'nın katı olmayan kanal sayılarında yetersiz
  kullanılıyor
- Yalnızca düz SGD destekleniyor, momentum/Adam yok
- Batch-level paralellik hiç ele alınmamış
- TEU dalının ürettiği gi değerleri EPU'dan milyonlarca kat büyük olabiliyor
  (ölçüldü: sa=-10'da ~2.2M vs EPU'nun max 1023) — ortak boru hattı TEU'nun
  en kötü durumuna göre boyutlanmak zorunda
- SRU'nun doyma yapmaması (SRU-a3), pozitif değerlerin sessizce negatife
  dönmesine yol açabiliyor — makalenin kendi eksiği, bkz. yukarı (02.11'de
  D38 ile ±127 doymaya çevrildi; 03.11'de geri alındı, D59)

---

## Araç/dil tuzakları (yeni blok yazarken karşına çıkabilir)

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
   çalışıp hata verir. **Not:** Bu projedeki GÜNCEL dosyaların çoğu (PE,
   SRU) saf Verilog-2001, bu işarete gerek duymuyor — yalnızca eski/ilk
   CLU denemelerinde gerekmişti.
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
   (`rtl/fe` ve `rtl/clu_yuvarlama` script'leri böyle).
8. **Testbench'te bir darbeyi verdiğin kenarda DUT'un register'ını okursan eski
   değeri görürsün.** Örnek: `basla`'dan hemen sonra `bitti` hâlâ önceki turun
   1'i. Çözüm: bir kenar daha bekleyip sonra kontrol et.
9. **İşaretli bir karşılaştırıcıya mutlak değer verilirse |−2^31| = 2^31 negatif
   görünür.** Örnek: `lms_group16.v`'de mutlak değerler işaretli `max_tree`'ye
   gidiyor; [−2^31, 5] grubunda B = 3 çıkıyor, 32 olmalı `[Ölçüldü]`. Çözüm:
   mutlak değerleri işaretsiz karşılaştır. PE çıktıları pratikte bu değere
   ulaşmaz, düşük öncelikli. **`final/`'de düzeltildi (D71).**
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
- **Vivado 2026.1, project modu simülasyon (07.11):** `create_fileset -simset` ile kurulan simset'te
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
| `dc7a0e8` | `b020b16` | DEVIATIONS (D102 eki), `training/results/t200_sifirdan_mu5_k4/kaynak.txt` |
| `3864d86` | `99c179c` | DEVIATIONS (D102 eki), `docs/denetim/2026-11-28-olcum-defteri.md`, `training/results/*/kaynak.txt` (8 run) |

Geri dönüş etiketleri (`once-…`, `onceki-main-22.11`) yeni kimliklere taşındı; içerikleri aynı.
