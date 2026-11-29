# golden/blocks/pe/: PE golden modeli

> **Durum:** ✅ Güncel. Bu vektörlerle `rtl/blocks/pe/` testleri geçiyor (7 testbench × 2 kaynak seti, hepsi `HATALI=0`).
> **Ne:** Tek PE'nin (9 MAC, 6 mod) çevrim düzeyi bit-exact modeli ve PE testbench'lerinin okuduğu vektörler.
> **Shao'daki karşılığı:** III-A, Fig. 2–5 (s. 256–257). **RTL:** [`rtl/blocks/pe/`](../../../rtl/blocks/pe/).
> **İlgili kararlar:** D10/D14–D23 (PE-a1…a10), D69.

## Ne hesaplar

Vektörler PE'nin girişlerini akış (stream) olarak verir: dolgu (padding), stride 2'de çift/tek ayırma ve sıfır ekleme önceden
yapılmıştır (ön-getirmenin işi). Yani bu vektörler yalnız PE'yi test eder; çıkışlar SRU'dan önceki int32 değerlerdir.

**Modelin varsaydığı donanım**
- **Partial sum zinciri (Fig. 3a):** mux → (+) → D → (+) → D → (+) → D. Her çevrimde bir basamağın yeni değeri = önceki
  basamağın *eski* register değeri + ağırlık × giriş.
- Satırları toplayan sağdaki toplayıcılar kombinasyonel (register yok) (D16, PE-a3).
- Psum FIFO'dan gelen partial sum zincirin başındaki mux'tan girer: FP/BP s1–s2'de satır 0'ın mux'u; BP s2'de satır 0 ve 1'in
  A ve B zincirlerinin mux'ları (D15, PE-a2).
- **Zamanlama:** t. çevrimde girişler uygulanır, çevrim sonundaki saat kenarında register'lar güncellenir; dosyadaki çıkış bu
  kenardan sonraki değerdir ("figür çevrimi" t).

**Modlar**

| Mod (kod) | Çevrim başına giriş şeritleri | Çıkış şeritleri | Geçerli çıktılar | MAC[r][c]'ye yüklenen ağırlık |
|---|---|---|---|---|
| FP_S1 (0) | x_r0, x_r1, x_r2, psum | out | t = 2 … T−1 | W[r][c] |
| FP_S2 (1) | cift_r0, tek_r0, cift_r1, tek_r1, cift_r2, tek_r2, psum | out | t = 2 … T−1 | W[r][c] |
| BP_S1 (2) | e_r0, e_r1, e_r2, psum | out | t = 2 … T−1 | W[2−r][2−c] (180° döndürülmüş) |
| BP_S2 (3) | e_r0, e_r1, e_r2, psA0, psB0, psA1, psB1 | out0, out1, out2, out3 | t = 1 … T−1 | satır r: [W[r][2], W[r][0], W[r][1]] (Fig. 4b) |
| WG_S1 (4) | a_r0, e_r0, a_r1, e_r1, a_r2, e_r2 | yok (case sonunda 9 akümülatör) | — | yok |
| WG_S2 (5) | cift_r0, tek_r0, e_r0, cift_r1, tek_r1, e_r1, cift_r2, tek_r2, e_r2 | yok (case sonunda 9 akümülatör) | — | yok |

- **FP_S1, BP_S1:** x_r (BP'de e_r) satır r'deki 3 MAC'e yayınlanır (broadcast). Çıkış = satır 0 + satır 1 + satır 2 zinciri;
  psum satır 0'ın zincirine girer.
- **FP_S2:** MAC[r][0] çift akışı, MAC[r][1] tek akışı, MAC[r][2] çift akışı 1 çevrim geciktiren D register'ından alır (Fig. 3b,
  mavi D).
- **BP_S2:** her satırda iki zincir, ikisine de aynı e_r girer: A = MAC[r][0] → MAC[r][1] (2 basamak), B = MAC[r][2] (1 basamak).
  out0 = A(satır 0) + A(satır 2), out1 = B(satır 0) + B(satır 2), out2 = A(satır 1), out3 = B(satır 1). psA0/psB0 satır 0'ın,
  psA1/psB1 satır 1'in A/B mux'larına girer; satır 2'ye psum girmez.
- **WG_S1, WG_S2:** MAC[r][c] kendi akümülatöründe a × e biriktirir (output stationary). Hata akışı satırdaki D zincirinden
  geçer: MAC[r][0] e'yi aynı çevrimde, MAC[r][1] 1, MAC[r][2] 2 çevrim gecikmeli görür. WG_S2'de aktivasyon tarafı FP_S2 gibi.
  Akümülatörler case başında sıfırlanır, case sonunda okunur.
- **psum zamanlaması:** FP/BP s1–s2'de j. çıktının psum'ı j. çevrimde (son 2 çevrimde 0). BP_S2'de q. sütun çiftinin psum'ı A
  şeritlerinde q., B şeritlerinde (q+1). çevrimde. İlk kanalın geçişlerinde psum hep 0.

**Katman düzeyi (vektörler nasıl kuruldu)** — üretici her case'i küçük bir katman olarak kurup PE sonucunu matematik
referansıyla karşılaştırır; ön-getirme ve kontrolcü aynı sırayı kullanır:
- **FP:** kanal dışta, çıktı satırı içte (ağırlıklar kanal bitene kadar sabit; III-A-1). i. geçişte satır r ← Xp[s·i + r]; k.
  kanalın i. satır çıktısı FIFO'ya yazılır, (k+1). kanalın i. geçişinde psum olarak döner.
- **Stride 2 çift/tek:** cift = x0, x2, x4, … + 1 boşaltma sıfırı; tek = 0, x1, x3, … ve çift akışla aynı uzunluğa sıfırla.
- **BP_S1:** hata haritası (2 − dolgu) kat sıfırla dolgulanır; m. geçişte satır r ← Ep[m + r]; 180° döndürülmüş çekirdek.
- **BP_S2:** p = 0 … He için satır 0 ve 1 ← [0] + E[p] + [0], satır 2 ← [0] + E[p−1] + [0] (E[−1], E[He] sıfır) (D19, PE-a6).
  Çıkış koordinatları dolguya bağlı (D18, PE-a5): dolgu 0'da out0 → dX[2p][2q], out1 → dX[2p][2q+1], out2 → dX[2p+1][2q],
  out3 → dX[2p+1][2q+1]; dolgu 1'de aynı eşleme her iki koordinattan 1 çıkarılmış (dX[m][n] = dx0[m+1][n+1]).
- **WG:** i. geçişte satır r ← Ap[s·i + r], üç satıra aynı E[i] + boşaltma sıfırları (D20, PE-a7). Stride 1 için diğer geçerli
  seçenek: hepsine aynı A[i], r. satıra E[i−r]; PE'nin davranışı ikisinde de aynı, yalnız ön-getirme değişir. Batch örnekleri arka arkaya;
  akümülatör aralarda sıfırlanmaz.

Kapsam dışı: FC katmanları (D22), SRU ve 16×16 dizi (bkz. `golden/system_array/`).

## Dosyalar

| Dosya | Görevi |
|---|---|
| `pe_golden.py` | Model ve vektör üreticisi (ek kütüphane gerekmez) |
| `kontrol_pe.py` | Golden model değil: Shao Fig. 3–5 okumalarını çevrim düzeyinde simüle edip referans hesapla karşılaştıran tek seferlik kontrol (numpy gerekir) |
| `vectors/pe_<mod>.txt` | Testbench vektörleri: `pe_fp_s1`, `pe_fp_s2`, `pe_bp_s1`, `pe_bp_s2`, `pe_wg_s1`, `pe_wg_s2` |
| `vectors/OKUNUR_case0.txt`, `vectors/CASE_LISTESI.txt` | Üreticinin yan dosyaları (git'te yok): her modun el kontrolü case'i çevrim çevrim; bütün case'lerin açıklaması (boyut, kanal, uç değerler) |

## Vektör biçimi

Yalnız tamsayılar (ondalık, işaretli); boşluk ve satır sonu fark etmez, `$fscanf(fd, "%d", x)` ile sırayla okunur.

```
MOD_KODU  CASE_SAYISI
  her case : CASE_NO  GECIS_SAYISI  KANAL_SAYISI
  her geçiş: GECIS_NO  T  N_CIKTI  N_GIRIS  N_CIKIS
             9 ağırlık: MAC[0][0] MAC[0][1] ... MAC[2][2]   (WG'de 9 sıfır)
             T satır, her biri N_GIRIS sayı                 (yukarıdaki şerit sırasıyla)
             N_CIKTI satır, her biri: FIGUR_CEVRIMI + N_CIKIS sayı (beklenen çıkışlar)
  WG'de case sonunda: 9 beklenen akümülatör G[0][0] ... G[2][2]
```

`pe_fp_s1.txt`'nin başı (case 0):

```
0 8            <- mod FP_S1, 8 case
0 1 1          <- case 0: 1 geçiş, 1 kanal
0 5 3 4 1      <- geçiş 0: T=5 çevrim, 3 çıktı, 4 giriş şeridi, 1 çıkış şeridi
1 2 3 4 5 6 7 8 9   <- MAC ağırlıkları
0 1 2 0        <- t=0: x_r0 x_r1 x_r2 psum
1 2 3 0        <- t=1
2 3 4 0        <- t=2
3 4 0 0        <- t=3
4 0 1 0        <- t=4
2 114          <- figür çevrimi 2'de beklenen out = 114
3 114
4 89
```

Elle kontrol: 114 = (1·0 + 2·1 + 3·2) + (4·1 + 5·2 + 6·3) + (7·2 + 8·3 + 9·4) = 8 + 32 + 74.

Testbench'in vektörü kullanma kuralları: her geçiş başında 9 ağırlık yüklenir (WG'de case başında akümülatör sıfırlanır);
geçerli çıkışlar sırayla karşılaştırılır (RTL'in gecikmesi figürden farklıysa çevrim numarası yerine sıra); geçişler boşluksuz
verilebilir: FP/BP'de geçerli çıkışlar önceki geçişin kalıntısına bağlı değildir, WG'de akış sonundaki sıfırlar hata zincirini
boşaltır (atlanmamalı). Çıkışlar ve partial sum'lar int32; girişler int8; bazı case'lerde ilk katmanı temsil eden −128 aktivasyon
var (D23).

## Çalıştırma ve doğrulama

- Vektör üretimi (bu klasörde): `PYTHONUTF8=1 python pe_golden.py` → `vectors/` (deterministik; repo'daki dosyaları birebir üretir).
- Şekil okumalarının kontrolü: `python kontrol_pe.py` (hata vermeden biter; karşılaştırmalar `True`).
- RTL testi: Vivado'da `source <repo>/rtl/blocks/pe/run_sim.tcl` → 7 testbench × 2 kaynak seti `HATALI=0`.

Modelin kendi doğrulaması (28.10): 300 rastgele adjoint testinde ⟨FP(X), E⟩ = ⟨X, BP(E)⟩ = ⟨W, WG(X, E)⟩ (BP döndürme/dolgu ve
WG indisleri doğru); her case'te çevrim modeli = matematik referansı; dosya geri okumasında 1071 beklenen değerin hepsi;
her moddan 200 ek rastgele durum; kesintisiz akış testi (128 FP/BP geçişi rastgele başlangıç durumundan, 29 case tek akış
olarak); 8 bilinçli hatanın (mutasyon) 8'i yakalandı.

## Geçmiş
- 28.10: model ve vektörler yazıldı (Ömer'in isteğiyle Claude); PE-a2…a7 varsayımları sonradan D15–D20 olarak kayda geçti.
- 03–04.11: vektörler `rtl/blocks/pe/` testlerinde Vivado'da PASS; tek PE (D69) aynı vektörlerle doğrulandı.
- Eski not metni (28.10, testbench kullanım notu): `once-golden-yapi` etiketindeki `golden/pe/README.md`.
