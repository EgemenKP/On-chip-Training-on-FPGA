# 16×16 dizili sistemin tasarımı (güncel hâl)

> **Durum:** ✅ Güncel (Adım 5c donanımlaştırması ve Faz 2–5 sonrası, D72–D115). Bu belge sistemin **bugünkü** RTL'ini anlatır;
> sayılar `.v` dosyalarındaki parametrelerden ve DEVIATIONS maddelerinden alınmıştır.
> **Ne:** Shao Fig. 8'in bloklarının bu tasarımdaki karşılıkları: tamponlar, ön-getirme, SRU tarafı, function engine, komut seti
> ve FSM döngüleri, parametreler, doğrulama.
> **Shao'daki karşılığı:** III-A (s. 256), III-B ve Fig. 6 (s. 257), III-D, Fig. 8 ve Table I (s. 258). NITI bu bölümdeki
> kararlarda hakem olamıyor: donanım içermiyor.
> **Geçmiş:** 04.11'deki ilk taslağın eskiyen kısımları ve yerini alan kararlar §11'de; taslağın tam metni `once-rtl-belge`
> etiketinde.

**Kanıt düzeyi.** Shao'nun metni ve şekilleri yapıyı verir (16×16 PE dizisi ve PE başına 9 MAC, Fig. 2 ve Fig. 8; çok bankalı
tamponlar ve "her bank bir PE satırına ya da sütununa", III-D; LMS + GMS ve GMS'in PE'ye giderken uygulanması, III-B ve Fig. 6 → D78;
BP s2'de Psum FIFO'nun dört kısmi toplamı birlikte alması, III-A → D74, D98; VC709 ve 200 MHz, IV). Bu belgedeki **ayrıntıların çoğu
bizim mühendislik tercihimizdir, `[Çıkarım]`**, çünkü Shao bunları vermiyor: dizi açılımı (D72, D73), bank ve kelime düzeni (D79–D82),
LMS'in doğrudan tampona yazılması ve BP s2 çakışma çözümü (D83), ön-getirme ayrıntıları (D84, D97, D100), komut seti ve döngü sırası
(D85, D94), donanımlaştırma adımları (D95, D96, D99, D106, D107), parametreler (D103). Her maddenin kanıt etiketi ve Shao alıntısı
ilgili D maddesinde.

---

## 1. Fig. 8'den modüllere

| Fig. 8 | Bu tasarımda (`rtl/system_array/`) | Kararlar |
|---|---|---|
| Master Controller | `master_controller_dizi.v` (FSM, karo döngüleri) + komut yürütücü (`sistem_dizi.v` içinde) | D85, D92, D94 |
| Input Buffer, Output Buffer | `veri_tamponu.v`: **tek** çok bankalı tampon; okuma yüzü ön-getirmeye, yazma yüzü SRU'lara | D79–D81 |
| Weight Buffer | `agirlik_tamponu.v`: 16 bank, sütun başına | D82 |
| Input / Weight Prefetch Module | `on_getirme.v` (`dizi_motoru.v` içinde): line buffer, ağırlık yükleme, **GMS** | D78, D90, D95–D97, D100 |
| PE dizisi | `pe_dizi.v`: 256 `pe_birlesik` (`blocks/pe/`); Psum FIFO'ları `psum_bellek.v`'de, BRAM'da | D72–D75, D104, D105, D111, D115 |
| SRU (satır başına) | `dizi_motoru.v` içinde 16 `lms_group16` + paylaşılan `global_max_reducer16` (`blocks/sru/`) | D76, D83, D106, D107 |
| — | `katman_boyut.v`: katmanın çıkış boyu, karo ve geçiş sayıları; FSM, motor ve ön-getirme aynı modülü kullanır | D115 |
| Function Engine | ReLU / ReLU-geri motorun yazma yolunda; CLU `fe_top` → `clu_top` (`blocks/fe/`, `blocks/clu/`); weight update 9 `wu_unit` | D41, D60, D62, D86, D93 |

`grup_kurucu.v` bir bileşen testidir (D76, D77; `tb_grup_kurucu`): tam sistemde gruplamayı `dizi_motoru` kendisi yapar, bu modül
örneklenmez.

**Bir training adımı:** FSM komut listesini üretir (§7); yürütücü her komutu bir alt bloğa yaptırır. FP'de her katman ön-getirme →
PE dizisi → LMS → (ReLU) → veri tamponu; son katmanın çıkışı CLU'ya gider ve HATA[L] olur; BP katmanları aynı yoldan ReLU-geri ile
geri yürür; WG gradyanları GRAD bölgesine yazar; WU ağırlıkları günceller. Her işin sonunda ÖLÇEK, işin ortak G'sini yazdığı
bölgenin G register'ına koyar; sonraki okuyucu o bölgeyi GMS'ten geçirerek alır.

---

## 2. Veri tamponu

**Tek tampon, iki yüz (D80):** aktivasyonlar, hatalar ve gradyanlar bir training adımı boyunca saklanmalı (BP, AKT[l−1]'i ReLU
maskesi olarak; WG, AKT[l−1] ile HATA[l]'yi okur). Fig. 8'in giriş ve çıkış tamponları aynı belleğin okuma ve yazma yüzleri olarak
kuruldu; ayrı tamponlar katmanlar arasında bir kopya geçişi isterdi, Shao kopyayı yazmıyor. `[Çıkarım]`

- **Bölgeler:** AKT[0..L], HATA[1..L], GRAD[1..L]. Her bölgenin G'si ayrı bir register'da (ÖLÇEK yazar).
- **Kelime = bir SRU grubu (D76, D81):** bir konumdaki 16 kanalın int8 değeri + grubun LMS kaydırması l (Fig. 6'nın Max Regs'i
  kelimenin yanında). `veri_tamponu.v`: kelime 134 bit (`[127:0]` kanallar, `[133:128]` l).
- **Bank = satır mod 16 (D79):** 16 bank (`NB = 16`), bank başına bir okuma ve bir yazma portu, eşzamanlı okuma (BRAM'e eşlenir).
  FP/BP s1'de SRU i doğrudan bank i'ye yazar. GRAD kelimesi (c, ki, kj) konumundaki 16 çıkış kanalı, bank = c mod 16.
- **Adres:** AKT/HATA bölgelerinde bölge tabanı + ((b · n_karo + karo) · ⌈H/16⌉ + satır div 16) · W + x (D81); GRAD bölgesinde
  taban + (o-karo · ⌈Cin/16⌉ + c div 16) · 9 + q, q = 3ki + kj (`sistem_dizi.v`). Çarpımlar yalnız komut başında,
  geri kalanı sayaçla (D96). Sistemde `AW = 13`: bank başına 8192 kelime (D103). İki tampon birlikte sentezde 824 BRAM tile tutar (816 RAMB36 + 16 RAMB18).
- CLU'nun çıkışı (HATA[L]) SRU'dan geçmez: l = 0, bölgenin G'si 0 (D30).

---

## 3. Ağırlık tamponu

16 bank, **bank j = o mod 16**; kelime = w[o][c] (9 × int8 = 72 bit). Adres = katman tabanı + (o div 16) · Cin + c (D82).

| Faz | Sütun j'nin istediği | Okuma |
|---|---|---|
| FP | w[o0 + j][c] | 16 bank paralel, 1 çevrim |
| BP | w[o][c0 + j], s1'de 180° döndürülmüş, s2'de Fig. 4(b) yüklemesi | hepsi bank (o mod 16)'da: 16 çevrim |
| WG | ağırlık yok; sütun hattı hatayı taşır (D73) | — |
| WU | w[o0 + j][c] yaz | 16 bank paralel |

BP'deki 16 çevrimlik yükleme önceki geçişin akışıyla örtüştürülmez (komutlar sırayla, D50). `[Çıkarım]`

---

## 4. SRU tarafı: LMS doğrudan tampona, GMS ön-getirmede

Fig. 6'nın iki aşaması iki ayrı yerde (D78, D83): **LMS** satır sonunda (Fig. 8'in SRU'ları), **GMS** tampondan PE'ye giderken
(ön-getirme, §5). Shao'da bir gerilim var: III-B "Both two stages of the scheme are implemented by this unit" diyor, Fig. 8'de ise
tampondan PE'ye giden yolda SRU yok; GMS alt modülünü ön-getirmeye koymak iki okumayı da kısmen karşılıyor. `[Çıkarım]` (§10)

`dizi_motoru.v`'de bir DİZİ komutunun son geçişinde (son = 1):
1. **Grup (D76):** bir PE satırının bir çevrimde verdiği 16 sütun değeri bir gruptur.
2. **Aşama A → P → B (D106):** A'nın çıkışları (grup, geçerli, adres, maske adresi, bank) bir P register'ında; satır başına
   `lms_group16` P'den çalışır. LMS'in B'leri bir register üzerinden (D107) paylaşılan `global_max_reducer16`'ya gider; işin G'si
   iş sonunda okunur.
3. **ReLU / ReLU-geri ve yazma:** FP'de ReLU LMS çıkışında (D53: GMS ile sırası sonucu değiştirmez). BP'de ReLU-geri maskesi,
   AKT[l−1]'in aynı kelimesinin **GMS'ten geçmiş** hâli (D86): GMS küçük pozitif bir aktivasyonu 0'a yuvarlayabilir (ölçüldü: ag1'de
   464 maskeden 7'si, ag2'de 462'den 4'ü). Tampona yazma bank tarafından seçilir: bank kb, B_bank'ı kb olan son geçerli satırı alır
   (D99).
4. **BP s2:** PE bir çevrimde 4 çıkış üretir; son geçişin çıkışları PE'nin kendi Psum FIFO'sunda (128 bit = 4 şerit) bekler ve
   akıştan sonra (q, şerit) sırasıyla FIFO başından boşaltılır (D98; önceki ayrı kayıt belleği 448 RAMB36'ydı). Satır i ve i + 8 aynı
   banka yazdığı için 8'den fazla satır etkinse her adım iki yarıda (D83). Dolguya düşen konumlar yazılmaz (D52).
5. **WG:** akıştan sonra 9 çevrimde akümülatör q = 3ki + kj grubu → GRAD[l]. Akümülatörler satırın DSP zincirinden sağa kaydırılarak
   okunur, kj = 2, 1, 0 sırasıyla (D115).

**İş başı (İŞ_BAŞLA):** hedef (a/e için 7, gradyan için m_u) tutulur, G toplayıcı ve Psum FIFO'lar sıfırlanır.

---

## 5. Ön-getirme (`on_getirme.v`)

Bir DİZİ komutunda fazlar: **AGR** (ağırlıklar, §3) → **SATIR** (harita satırları line buffer'a) → WG'de **HATA** (hata satırı) →
**AKIŞ** (T çevrim, PE dizisine) → **BEKLE**. Katmanın boyutları, etkin satır/sütun sayıları (nr, nc ≤ 16) ve akış boyu T komutun
`basla`'sında bir kez hesaplanıp register'da tutulur; s ∈ {1, 2} olduğundan bölmeler kaydırmadır (D95).

- **Line buffer (D97):** LP = 33 satırlık pencere; her satır W × 8 bit bir bellek (1 yazma, 2 okuma portu: s2'de çift ve tek sütun).
  Pencerenin tabanı: FP s1 16z − p, FP s2 32z − p, BP s1 16z − 2 + p, BP s2 16z − 1 (z = satır karosu). PE satırı i'nin q. tap'i sabit
  kablolu pencere satırına bağlı (s1 i + q, FP s2 2i + q, BP s2 q = 2 ? i : i + 1); mux yalnız mod seçimi kadar. Haritanın dışındaki
  satırlar 0 okunur.
- **Boyut sınırları:** `WMAX = 32` (W ≤ 32); line buffer H'den bağımsız (satır karoları); H'nin sınırı yapılandırma alanının 8 biti (H ≤ 255). CIFAR-10'un 32×32 haritası sığar.
- **WG:** 3 aktivasyon satırı ve hata satırı birer W × 128 bit bellek; bir kelime 16 kanalı birden verdiği için bir okuma 16 PE
  satırının hepsini (hata tarafında 16 sütunun hepsini) besler.
- **Dolgu, çift/tek ayırma (FP s2, WG s2), BP s2 sıfır ekleme** pencereden akışa geçerken yapılır; zamanlama golden'la çevrim çevrim
  aynı (D66'nın dizi hâli: akışın t. çevriminde golden'ın t. adım girişi).
- **Tek GMS takımı (D100):** tampon okuma portunda bank başına bir `gms_group16` (16 adet). Okuma portunu kullanan her birim (ön-
  getirme, motorun maske okuması, CLU'nun AKT[L] okuması, WU'nun GRAD okuması) aynı takımdan geçer; G, okuma portunu bir önceki
  çevrimde kullanan birimin G'sidir (veri bir çevrim sonra gelir). Fig. 6'da tek "SRU (GMS)" bloğu var; maske ve CLU/WU okumalarının
  da aynı GMS'ten geçmesi şekilde yok. `[Çıkarım]`

**Bilinen sınır (D97):** FP s2 penceresinin z ≥ 1 tabanı (32z − p) test edilmiyor; bu yol yalnız H ≥ 34'lük s2 katmanında çalışır.
Test ağlarında ve VGG16-like'ta en büyük H 32, yani kullanılmıyor.

---

## 6. Function engine

- **ReLU (FP)** ve **ReLU-geri (BP):** motorun yazma yolunda (§4).
- **CLU:** AKT[L] kelimesi (örnek b) GMS'ten geçer → `fe_top` → `clu_top` (Shao Alg. 2, Fig. 7; bölücü Xilinx `div_gen` IP'si, sabit
  77 çevrim bekleme, D62) → HATA[L] kelimesi (l = 0). Etiketler yapılandırma portundan (`cfg_etiket`, örnek başına 4 bit). `[Çıkarım]`
  Ara değerler 48 bit: −22 ≤ s_a ≤ 38 dışında taşar, golden model bu aralıkta `assert` verir (training'de en küçük −13 görüldü).
- **WU (l, o-karo, c):** 16 sütun bankasından ağırlık kelimeleri, bank (c mod 16)'dan 9 GRAD kelimesi (GMS, G = GRAD[l] bölgesinin G'si;
  gradyanın hedefi m_u, D40), 9 `wu_unit` (w − g, ±127'ye doyurma, D41), 16 bankaya geri yazma. Bir komut 9 kelime.

---

## 7. Komut seti ve FSM döngüleri

Komut 10 alanlı (`op faz katman b x y z a1 a2 a3`); FSM (`master_controller_dizi.v`) komutları tek tek verir, yürütücü bitince
`kom_bitti` döner, komutlar sırayla (D50). Adım 4'teki KOPYA komutu yok (GMS ön-getirmede, D78).

| op | Ad | Ne yapar |
|---|---|---|
| 8 | İŞ_BAŞLA | faz, katman, hedef; G toplayıcıyı ve Psum FIFO'ları sıfırlar |
| 1 | DİZİ | bir geçiş: faz, katman, b, x = k0 karosu, y = k1 (kanal / WG'de o-karo), z = satır karosu (WG'de çıkış satırı r), a1 = ilk, a2 = son |
| 2 | ÖLÇEK | işin G'si → yazdığı bölgenin G register'ı (FP l → AKT[l], BP l → HATA[l−1], WG l → GRAD[l]) |
| 4 | SA | her FP katmanının ÖLÇEK'inden sonra güncel s_a = s_a + s_w + G (D32); FSM hesaplar, yürütücü için işlem yok |
| 5 | CLU | örnek b'nin CLU'su |
| 6 | WU | katman, o-karo, c: 9 kelimelik weight update |
| 7 | BİTTİ | training adımı bitti |

**Döngüler (D85, D92; toplanan kanal en içte, D94):**
- FP: o-karo → b → r-karo → c (ilk = c ilk, son = c son)
- BP: c-karo → b → m/p-karo → o
- WG: c-karo → o-karo → b → r (ilk = b, r ilk; son = b, r son)
- WU: o-karo → c

ÖLÇEK'ten sonra: FP → SA; BP → aynı katmanın WG'si; WG → WU'lar. Toplanan kanal en içte olduğu için PE'nin Psum FIFO'sunda en çok bir
geçişin çıkışları bekler (T ≤ W + 4 = 36 ≤ 64), FIFO derinliği batch'ten bağımsızdır (D94).

**Çevrim modeli (D108):** komut başına çevrim formülü RTL'den çıkarıldı (`golden/system_array/gops_modeli.py`) ve `tb_sistem_dizi`'nin
yazdığı komut izine (`komut_cevrim.txt`, ag1–ag6 ve ag9, 8396 komut) karşı komut komut doğrulandı. Çevrimlerin çoğu yükleme ve komut başı/sonu;
etkin başarım ve nedenleri `RESULTS.md` Table II'de.

---

## 8. Parametreler ve sınırlar

| Parametre | Değer | Kaynak |
|---|---|---|
| PE dizisi | 16 × 16 = 256 PE, PE başına 9 MAC (2304 MAC, DSP48E1'de) | `pe_dizi.v` R, C; D69, D105 |
| Psum FIFO | PE başına 128 bit × 64 (4 şerit) | `pe_dizi.v` PS_DERINLIK; D74 |
| Banka sayısı | 16 (veri ve ağırlık) | `sistem_dizi.v` NB |
| Veri tamponu | kelime 134 bit, bank başına 2^13 kelime | `veri_tamponu.v` KW; AW = 13 `sistem_dizi.v`'den (modül varsayılanı 9; D103) |
| Ağırlık tamponu | kelime 72 bit, bank başına 2^13 kelime | `agirlik_tamponu.v`; AW = 13 `sistem_dizi.v`'den (modül varsayılanı 9) |
| Katman sayısı | en çok 15 (`LMAX`) | D103 |
| Batch | en çok 256 (`BMAX`) | D103 |
| Kanal / batch alanları | 16 bit (`cfg_cin`, `cfg_cout`, `cfg_batch`, komutun k1'i); h, w, s, p, b, k0, z 8 bit | D103 |
| Harita | W ≤ 32 (`WMAX`), H ≤ 255 (8 bit alan; line buffer H'den bağımsız); 3×3 conv, s ∈ {1, 2} (test ağlarında ve VGG16-like'ta p ∈ {0, 1}) | D95, D97 |

**Sınırlamalar (Shao'ya göre):** harici bellek (DDR) modellenmedi; batch 256'lık VGG16-like'ın çalışma kümesi çip üstü tampona sığmaz
(D103). Max-pool ve FC donanımda yok (D39, D101). Saat: `RESULTS.md` Table II.

---

## 9. Doğrulama

Golden: `golden/system_array/` (`dizi_golden.py` tensör düzeyi, `dizi_sistem_golden.py` komutlar ve tampon düzeni). Test ağları ag1–ag6
(ag3: 16×16 giriş, 16 satırın hepsi dolu; ag4: 16'dan fazla kanal, karo döngüleri; ag5: 32×32; ag6: VGG ölçeğine yakın, 8 katman,
batch 4; ag9: 15 katman, `LMAX` sınırı; D91, D92, D97, D103). ag7 ve ag8 kanal ölçeği içindir, yalnız `+OLCEK` ile koşar.

| Testbench | Neyi sınar | Sonuç |
|---|---|---|
| `tb_pe_dizi` | 16×16 dizi, 400 komut, akümülatör boşaltması dahil | 4.984.320/4.984.320 |
| `tb_grup_kurucu` | grup kurucu + SRU dizisi (bileşen testi) | 664/664 |
| `tb_on_getirme` | ön-getirmenin her çevrimdeki akışı (7 ağ, 7407 DİZİ komutu) | 25.300.670/25.300.670 |
| `tb_dizi_motoru` | komut listesi + tamponun son hâli | 59.146/59.146 |
| `tb_fsm_dizi` | FSM'in her komutu (8396 komut) | 83.974/83.974 |
| `tb_sistem_dizi` | bir training adımı uçtan uca, 7 ağ, 425.176 çevrim | 66.457/66.457 |

Training adımı başına çevrim (`tb_sistem_dizi`): ag1 2518, ag2 3722, ag3 5736, ag4 9746, ag5 13621, ag6 383657, ag9 6176. Altı test
24.12'de XSIM'de davranışsal bölücüyle geçti; gerçek `div_gen` IP'siyle son koşu 18.12'de, bu yeniden yazımdan önce. Her tasarım adımında bilinçli hata
(mutasyon) testleri yapıldı; sayıları ilgili D maddelerinde.

---

## 10. Açık noktalar

1. **GMS'in yeri (§4):** GMS'i SRU'nun bir parçası sayıp ön-getirmeye koymak bir yorum (D78, D83); tezde açıkça yazılmalı.
2. **WG açılımı (D73):** WG'de PE satırlarına giriş kanalının açılması Shao'nun metninden çözülemiyor; açık soru olarak kayıtlı.
3. **200 MHz tutmuyor:** LMS ve CLU içinde register yok; Shao CLU için "multi-stage pipelines" anıyor. Ölçülen saat: `RESULTS.md`.

---

## 11. 04.11 taslağından bu yana değişenler

| Taslaktaki (04.11) ya da ara RTL'deki (04–06.11) hâl | Bugün | Karar |
|---|---|---|
| "Önerilen" D80–D86 | Ego onayıyla kesinleşti | D80–D86 |
| Ön-getirmede haritanın tamamı satır register'larında, W + 2p ≤ 18 (W ≤ 16) | 33 satırlık line buffer, W ≤ 32, H sınırsız | D97 |
| BP s2 boşaltması ayrı kayıt belleğinde | PE'nin kendi Psum FIFO'sunda | D98 |
| Üç GMS takımı (ön-getirme, maske, CLU/WU) | tampon okuma portunda tek takım | D100 |
| FP döngüsü o-karo → c → b → r-karo; BP c-karo → o → b → m/p-karo | toplanan kanal en içte | D94 |
| Sabitler her çevrimde 32 bit aritmetikle, değişkene bölme | komut başında register, s2 kaydırma | D95 |
| Adres her çevrimde çarpımla | sayaçla, çarpım yalnız komut başında | D96 |
| Motorun yazma seçimi satır tarafında | bank tarafında | D99 |
| AW 9, LMAX 4, 8 bit kanal/batch alanları | AW 13, LMAX 15, 16 bit alanlar | D103 |
| LMS doğrudan aşama A'dan, B doğrudan G'ye | A → P → B aşamaları, B register üzerinden | D106, D107 |
| Doğrulama planı ve süre tahminleri (paket 3a–3e) | hepsi yapıldı; sonuçlar §9 | D90–D93 |
| Açık soru: sütun karosu, W > 16 | kapandı (W ≤ 32) | D97 |
| Açık soru: tampon boyutu / BRAM | 826 BRAM tile (sentez) | D103 |
