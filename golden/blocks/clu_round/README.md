# golden/blocks/clu_round/: CLU çıkışı için stokastik yuvarlama

> **Durum:** 💤 Hazır, kullanılmıyor. D8 için şimdilik en yakına yuvarlama seçildi (D60); bu birim D57'deki stokastik seçenek
> gerekirse diye duruyor. RTL testi geçiyor (`tb_stok_yuvarla` 40.960/40.960).
> **Ne:** CLU'nun son adımındaki >>4 kaydırmasını (D5) NITI'deki gibi stokastik yuvarlayan birimin bit-exact modeli ve vektörleri.
> **Shao'daki karşılığı:** yok; Shao CLU'da bu yuvarlamayı çizmiyor. Davranış NITI'den (aşağıda). **RTL:**
> [`rtl/blocks/clu_round/`](../../../rtl/blocks/clu_round/).
> **İlgili kararlar:** D5, D8, D57, D60.

## Ne hesaplar

CLU'nun son adımında yaklaşık ±2048 aralığındaki e_i değeri 4 bit sağa kaydırılıp int8'e indirilir. Bu birim kaydırmayı
stokastik yuvarlar:

```
q = |x| >> 4,   f = |x| mod 16,   r = LFSR'in alt 4 biti (0..15)
f > r ise q = q + 1        -> yukarı yuvarlama olasılığı f/16, beklenen değer x/16
q = min(q, 127)            -> D9: ±127
y = işaret(x) · q
```

Örnek: x = 40 (40/16 = 2,5). f = 8 olduğu için kullanımların yaklaşık yarısında 3, yarısında 2 çıkar; ortalama 2,5. En yakına
yuvarlama hep 3 verirdi.

| Konu | Seçim | Kaynak |
|---|---|---|
| Yuvarlama türü | stokastik, işaret-büyüklükle | **NITI**: `ti_loss.py` satır 35 `StoShift(out_grad, 4)`, `ti_torch.py` satır 33–46. NITI'nin ortamı PyTorch 1.7 (Dockerfile); bu sürümde `//` sıfıra doğru keser |
| Taşma | ±127'ye kırpma | **NITI** `int8_clip` + D9 |
| Rastgele sayı üreteci | 16 bit Fibonacci LFSR, x^16 + x^14 + x^13 + x^11 + 1 (periyot 65535) | **alternatif**: NITI `torch.randint` kullanıyor |
| Kullanım başına ilerleme | 4 adım (ardışık r'ler örtüşmez) | **alternatif** |
| Kanal başına ayrı LFSR | 10 kanal, tohumlar aynı dizide i · 6553 adım aralıklı | **alternatif**; Fig. 7'de CLU yolu kanal başına çizili (D3) |

Kanal tohumları (hex): `ACE1 166E 490B F205 0A65 3F3B E338 5B00 A0EA DD68`.

NITI'nin rastgele sayıları farklı bir üreteçten geldiği için NITI'yle bit bit aynı sonuç beklenemez, aynı istatistik beklenir.
Aynı r verildiğinde birimin sonucu NITI `StoShift` ile birebir aynıdır.

**RTL modülü** (`rtl/blocks/clu_round/stok_yuvarla.v`): `stok_yuvarla #(W = 16, TOHUM = 16'hACE1)`; portlar `clk`, `rst`
(eşzamanlı, aktif-yüksek; LFSR ← TOHUM), `ilerle` (1 ise saat kenarında LFSR 4 adım ilerler), `x` (W bit işaretli giriş, >>4'ten
önceki e_i), `y` (8 bit işaretli sonuç, −127..127, saatsiz). CLU'ya bağlanırsa: her sınıf kanalı için bir örnek (kanal i'nin
`TOHUM`'u listedeki i. değer), her CLU işleminde her kanalın `ilerle`'si bir kez; CLU çıkışları paylaşılan bölücüyle sırayla
üretiliyorsa kanal başına LFSR durumunu saklayıp kanala göre seçmek aynı sonucu verir.

## Dosyalar

| Dosya | Görevi |
|---|---|
| `clu_yuvarlama.py` | Golden model, öz kontroller ve vektör üreticisi (ek kütüphane gerekmez) |
| `vectors/stok_yuvarla.txt` | 1. satır `N T 4`, 2. satır N tohum, sonra T satır: `x_0 y_0 … x_9 y_9` |
| `vectors/OKUNUR.txt` | Tohumlar ve kanal 0'ın ilk kullanımlarının adım adım dökümü |

## Çalıştırma ve doğrulama

- Vektör üretimi (bu klasörde): `PYTHONUTF8=1 python clu_yuvarlama.py` → `vectors/` (deterministik).
- RTL testi: Vivado'da (açık proje varsa kapatıp) `source <repo>/rtl/blocks/clu_round/run_sim.tcl` →
  `SONUC tb_stok_yuvarla: PASS 40960/40960`. Repo'nun boşluk ve Türkçe karakter içermeyen bir yolda olması önerilir.

Modelin ve RTL'in doğrulaması (02.11): LFSR en uzun periyotlu (65535), 4'er adım ilerletilince de bütün durumları dolaşıyor;
r'nin dağılımı düzgün (0000 bir eksik; yukarı yuvarlama olasılığı f/16'dan en fazla 1,4·10⁻⁵ sapar); aynı r ile NITI
`StoShift`'in bağımsız yeniden yazımıyla x = −40.000…40.000 ve bütün r değerlerinde birebir; vektörler 4096 CLU işlemi × 10
kanal = 40.960 değer, kenar değerleriyle (0, ±15, ±16, ±2047, ±2048, ±32767, −32768); Icarus Verilog 12'de PASS (satırlar arasına
boş çevrimler konarak, LFSR'in yalnız `ilerle` ile ilerlediği de test edildi); RTL'e sokulan 9 bilinçli hatanın 9'u yakalandı
(yuvarlama koşulu, geri besleme biti, adım sayısı, r'nin bitleri, doyma ve doyma sınırı, işaret, `ilerle`, tohum); Verilog-2001
kipinde derleniyor, Yosys'te 23 hücre ve tek 16 bitlik register, latch yok; `run_sim.tcl` sahte Vivado komutlarıyla dört
senaryoda denendi (normal, plusarg yok, açık proje, yolda boşluk); Vivado'da PASS (02.11, Ömer).

## Geçmiş
- 02.11: Ömer D8 için (c) stokastik yuvarlamayı seçti (D57); model, RTL ve vektörler yazıldı (Ömer'in isteğiyle Claude).
- 03.11: D8 için şimdilik (a) en yakına yuvarlama seçildi (D60; Egemen'in CLU'su böyle); bu birim CLU'ya bağlanmadı.
- Eski not metni (02–03.11): `once-golden-yapi` etiketindeki `golden/clu_round/README.md`.
