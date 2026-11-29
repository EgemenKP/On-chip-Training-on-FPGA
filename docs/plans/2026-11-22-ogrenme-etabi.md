# Öğrenme etabı planı: int8 training neden takılıyor? (22.11.2026)

> **Durum:** ⚠️ Tarihsel plan. Uygulandı ve kendi durdurma kuralıyla 23.11'de kapandı; sonra Ego'nun onayıyla plan dışı
> run'larla sürdü. Bu planın kendi run'ları (T1, T2, A1, A2) karma modda olduğu için 26.11'de bulunan WG hizalama
> hatasından etkilenmedi; sayıları geçerli. "Tıkanma forward pass'te" yorumu sonradan inceltildi (aşağıda).
> **Soru:** VGG16-like int8 training ~%22'de takılıyor (200 epoch run'ı; 10. epoch'ta %26,17, float %48,5). Kayıp hangi aşamada doğuyor:
> forward pass, backward pass mi, weight update mi?
> **Kısa sonuç:** T1 %28,24, T2 %11,33 → sorun int8 forward pass ile eğitmekte (satır A). Satır A'nın iki düzeltmesi
> (A1 %34,58, A2 %32,90) eşiği geçmedi → plan durdu. Plan dışı GMS testi (%46,50) ana nedenin SRU'nun ortak G'si
> olduğunu gösterdi.
> **Önceki / sonraki:** önce: `DEVIATIONS.md` D102'nin 10.11 teşhisi · sonra: [kaynak denetimi](../denetim/2026-11-24-kaynak-denetimi.md)

## Neden yapıldı

Shao'nun int8 training aritmetiğiyle (`hizli_model.py`, golden ve RTL ile bit-exact) VGG16-like ağ öğrenmiyordu:
tam int8 10. epoch test %26,17, aynı ağın float training'i %48,5. Daha önceki tek adımlık ölçümler (D102, 10.11)
güncellemeyi şüpheli gösteriyordu, ama hangi aşamanın asıl neden olduğu ayrılmamıştı. Bu plan, aşamaları teker teker
int8'e çevirerek kaybın yerini bulmak ve o aşamada en çok 2 düzeltme denemek için yazıldı. **Bütçe: en çok 5 eğitim
run'ı**, plan boyunca artmaz.

## Yöntem: "karma" mod

İki uç arasında bir ara mod kuruldu (`training/karma.py`):

- **Forward pass:** int8, `hizli_model` ile bit-exact (int8 ağırlık, SRU ile 8 bit aktivasyon).
- **Backward pass:** float32 autograd. Yuvarlamalar geri geçişte "yokmuş gibi" davranır (STE, straight-through estimator).
- **Weight update:** float SGD.
- Anahtarlar: backward error'ı da int8'e nicemle (`--bp_int`), güncelleme türü.

Böylece aşamalar birer birer int8'e çevrilir: **T1** = yalnız forward int8; **T2** = forward + backward error int8.
Golden/RTL yolu (`GUNCELLEME="shao"`, `kontrol_hizli.py`) değişmez.

Donanım: PyTorch (CUDA, RTX 3060 Laptop 6 GB), mevcut `hizli_model.py` / `egit.py`.

### Sabitler (her run için)
- Ağ `vgg16like`, seed 1, batch 256, `--isci 2`. Kısa run = 10 epoch.
- Karma run'lar float30 ile aynı öğrenme ayarı: SGD lr 0,01, momentum 0,9, `--epoch 30 --dur 10` (lr düşüşü 15/22,
  yani ilk 10 epoch'ta lr sabit; float30'un ilk 10 epoch'uyla birebir kıyaslanır).
- Tam int run'lar (düzeltme C): `--epoch 200 --dur 10` (m_u 10 epoch boyunca sabit).
- **Eşik (önceden yazıldı, değişmez):** 10. epoch test doğruluğu **≥ %41** → "çalışıyor"; < %41 → "bozuk".
  Taban: tam int %26,17, float %48,5. Epoch'lar arası gürültü ~4 puan (D102 06.11 eki).
- Run'lar arka planda, konsolsuz: `pythonw egit.py ... --log results/<ad>.log` (Invoke-CimMethod Win32_Process Create).
- Her sonuç DEVIATIONS D102 ekine `[Ölçüldü]` etiketiyle yazılır; benimsenen düzeltme yeni madde **D109** olur.
- Push her seferinde Ego'ya sorulur.

### Karar ağacı (run'lar başlamadan sabitlendi)

| Sonuç | Yorum | Düzeltme run'ları (en çok 2) |
|---|---|---|
| T1 < %41 | Sorun **forward pass'te** (int8 ağırlık + SRU aktivasyon) | A1: T1 + `--alt niti` (yansız yuvarlama). A2: T1 + `--ae round` |
| T1 ≥ %41, T2 < %41 | Sorun **backward pass'te** (hata nicemleme) | B1: T2 + `--alt niti`. B2: T2 + `--ae round` |
| T2 ≥ %41 | Sorun **güncellemede** (m_u nicemleme, lr/momentum yok, int8 saklama) veya CLU | C1: tam int `--guncelleme kesir --kesir 7 --mu 5`. C2: aynısı `--mu 3` |

- A/B düzeltmelerinin gerekçesi: Shao Alg. 1'in yazımı her yuvarlamada sıfıra doğru −0,26..−0,38 LSB sapıyor (D102
  06.11 eki, ölçüldü); 14 katman boyunca birikip sinyali/hatayı küçültebilir. A/B karma modda denenir; tutarsa tam
  int'te aynı bayrakla doğrulanır (Görev 4).
- **Durdurma kuralı:** seçilen satırın iki düzeltmesi de < %41 ise durulur. Sonuç "sorun X aşamasında, A1/A2 (veya
  B, C) işe yaramadı" diye D102'ye yazılır, fiziksel etaba geçilir. Plana run eklenmez.
- Bir düzeltme ≥ %41 → diğeri koşulmaz, doğrudan Görev 4.

### Baştan bilinen riskler
1. T1 ve T2 de < %41 olabilir; o durumda satır A geçerli, B'ye bakılmaz.
2. Karma ile tam int arasında CLU farkı var (karma float cross-entropy kullanır). Satır C'de kesir tutmazsa CLU şüphesi
   kalır; durdurma kuralı yine işler.
3. Her düzeltme Shao'dan sapmadır (yuvarlama veya ağırlık genişliği). RTL'e taşıma bu planın dışında (Görev 5).
4. Karma run süresi bilinmiyordu; Görev 1'de `--olcum` ile ölçülecekti. Epoch > 10 dk ise Ego'ya söylenecekti.

## Görevler (planlandığı gibi)

**Görev 1: Karma mod ve doğruluk testi.** Dosyalar: `karma.py`, `kontrol_karma.py` (yeni), `egit.py` (`--mod karma`,
`--bp_int`).
- `hata_nicemle(g)`: float hatayı SRU ile 8 bite nicemler, aynı ölçekte geri verir. g, `2^k` ile tamsayıya çevrilir
  (k: en büyük |g| ≈ 2^30, int64), `H.sru_katman(Y, 7)` → `(E8, G)`, dönüş `E8 · 2^(G − k)` (float32). Tamamen sıfır
  tensör/grup 0 döner (NaN yok).
- `KarmaKatman` (autograd Function): forward'da `W8, sw = weight_quant(Wf)`, `Y = H.conv_fp(x_int, W8, s, p)`,
  `Y8, G = H.sru_katman(Y, 7)`, ReLU, dönüş `Y8 · 2^(s_x + sw + G)`. Backward'da `dW = conv2d_weight(x_deq, Wf.shape, g)`,
  `dx = conv2d_input(x_deq.shape, W8·2^sw, g)`; `bp_int` ise `dx = hata_nicemle(dx)`. ReLU mask'i katmanın kendi
  çıkışından (`çıkış > 0`, D86 ile aynı yer); son katmanda (relu=False) mask yok.
- `KarmaAg`: ağırlıklar `FloatAg` ile aynı başlatma (aynı seed'le float30'la birebir). `bp_int` ise logits'e de
  `hata_nicemle` (CLU'nun yerinde).
- `egit.py --mod karma`: float dalıyla aynı döngü (SGD, MultiStepLR, `durum.pt`'de model + optimizer); `--devam` karma'da
  desteklenmez.
- Testler (`python kontrol_karma.py`): `test_ileri_bit_bit` (8 görüntü, her katmanda `H.ileri` ile `torch.equal`),
  `test_ste_float_esit` (`bp_int=False`, elle kurulan float32 autograd dW'siyle `allclose(rtol=1e-4)`),
  `test_hata_nicemle` (zaten 8 bitlik tensör değişmez; sıfır → sıfır; 16 kanallık grupta `|E8| ≤ 127`), `test_s2_boyut`
  (s2 katmanında 32→16 ve 2→1, `dx.shape == x.shape`). Önce FAIL (`ModuleNotFoundError: karma`), sonra 4/4 PASS;
  `kontrol_hizli.py` 6/6 PASS. Süre: `python egit.py --mod karma --olcum 20` (ve `--bp_int`).
- Commit: "Ogrenme etabi: karma mod (int ileri, float/int8 geri), kontrol_karma 4/4, kontrol_hizli 6/6".

**Görev 2: Yer bulma run'ları (sırayla; GPU belleği iki run'a yetmez).**
`pythonw egit.py --mod karma --epoch 30 --dur 10 --cikti results/l_t1 --log results/l_t1.log` (T1), ardından aynısı
`--bp_int` ile `results/l_t2` (T2). 10. epoch değerleri karar ağacına konur; D102'ye "T1 x%, T2 y% → satır Z" eki.

**Görev 3: Düzeltme run'ları (en çok 2).** `--alt` / `--ae` bayrakları karma'da da `sru_katman` üzerinden etkili
(`H.ALT_YARI`, `H.YUVARLAMA_AE`; `test_hata_nicemle` bunu `ALT_YARI="niti"` için de koşar). ≥ %41 → Görev 4. İkisi de
< %41 → durdurma kuralı.

**Görev 4: Doğrulama, tam int 30 epoch (5 run sınırının son hakkı).** A/B satırı:
`pythonw egit.py --mod int --mu 2 --epoch 200 --dur 30 <bayrak> --cikti results/l_dogrulama --log results/l_dogrulama.log`.
C satırı: kazanan kesir run'ı aynı klasörden `--devam --dur 30` ile sürer (yeni run sayılmaz). Eşikler: 10. epoch ≥ %41
**ve** 30. epoch ≥ %54 (float30 %64,10 − 10). A/B'de 10. epoch < %41 ise "düzeltme yalnız float güncellemeyle çalışıyor"
diye yazılır. Geçerse D109 (Shao'dan sapma etiketiyle) ve `final/SONUCLAR.md` (bugün `RESULTS.md`) Fig. 9 satırı güncellenir.

**Görev 5: RTL'e taşıma kararı (run yok).** Düzeltme tam int'te çalışırsa golden + RTL + vektör + 6 XSIM testi kapsamı
Ego'ya sunulur, ayrı plan yazılır. 25.11 sunumunda hedeflenen durum: "neden bulundu, düzeltme modelde çalışıyor".

**Run bütçesi (en kötü durum):** T1, T2 (2) + düzeltme (en çok 2) + doğrulama (1) = **en çok 5**. Süre: kısa run ~1 sa
(int 5,5 dk/epoch), 30 epoch ~3 sa, kod ~3 sa; toplam ~1,5 gün.

**Testlerin kapsamadığı, önceden yazılan 5 risk:** (1) karma forward'un 500'lük test batch'inde de bit-exact olması
(giriş ölçeği batch başına, D23); (2) `weight_quant` her adımda dinamik ölçek kullanır, tam int'te sw sabittir (bilinçli
fark); (3) `hata_nicemle`'de |g| çok küçükse (1e-12) int64 taşmaması / sıfıra düşmemesi; (4) GPU belleği (6 GB): >
5,5 GB ise batch 128 gerekir, float30 kıyası bozulur; (5) logits'e `hata_nicemle` CE gradient'ini 8 bite indirir,
CLU'nun `(e+8)>>4` ölçeğiyle aynı değil (bilinçli fark).

## Sonuçlar (D102 ekleri, 22–23.11)

| Run | Ayar | 10. epoch test | Karar |
|---|---|---|---|
| T1 | karma, yalnız forward int8 | **%28,24** | < %41 → **satır A** (sorun forward'da) |
| T2 | T1 + backward error int8 | **%11,33** (şans düzeyine çöktü) | backward nicemleme ayrıca kötüleştiriyor |
| A1 | T1 + `--alt niti` (yansız yuvarlama) | **%34,58** | < %41 |
| A2 | T1 + `--ae round` (NITI RoundShift) | **%32,90** | < %41 → **durdurma kuralı, plan kapandı** |

A1 ve A2, T1'den 5–6 puan iyi ama eşiğin altında: yuvarlama yönü (Shao yazımındaki sapma) ana neden değil. Karma
forward pass `kontrol_karma.py` 5/5 ile bit-exact doğrulandı.

## Sonradan ne öğrendik

1. **Plan dışı GMS testi (23.11, Ego onayı):** T1 + `--gms_yok` (her 16'lık kanal grubu kendi ölçeğinde, ortak G yok)
   10. epoch **%46,50**; eşik tuttu. Forward'daki kaybın ana nedeni SRU'nun katman başına **ortak G**'si (GMS).
   Ardından **görüntü başına G** karma'da %41,96 verdi: eşik tuttu ama sınırda (gürültü ~4 puan). Görüntü başına G, Shao III-B'nin
   "katmanın bütün çıkışları" ifadesinin görüntü başına okunması; makaleyle çelişmeyen, donanımda uygulanabilir bir okuma `[Çıkarım]`.
   → Devamı: [kaynak denetimi](../denetim/2026-11-24-kaynak-denetimi.md) ve [gece logu](../denetim/2026-11-25-gece-logu.md).
2. **Backward çöküşleri (T2) G'den bağımsız çıktı:** ortak G'siz T2 %14,59, ek olarak doyma ile %10,88; ikisi de çöktü.
   24.11'deki tek adımlık ölçüm dW bozulmasının kaynağını gösterdi: hatanın pseudo-stochastic yuvarlanması ilk katmanların
   dW'sini bozuyor (1. katman cosine 0,43), RTN (`--ae round`) gideriyor (0,996). Bunun çöküşün nedeni olduğu `[Çıkarım]`; tek
   başına eğitimde denenmedi. Sonraki karma run'ı (backward int8 + görüntü başına G + RTN) çökmedi (20. epoch 54,0), ama RTN
   orada görüntü başına G ile birlikteydi.
3. **"Sorun forward pass'te" yorumu inceltildi (27.11):** forward pass temsilde kayıpsız (float eğitilmiş ağ int8
   forward'dan 83,5 / float 83,9). Kayıp, **int8 forward ile eğitilebilirlikte** (STE). Bkz.
   [training yolu ölçüm planı](2026-11-27-egitim-yolu-olcum.md).
4. **Bütçe aşıldı:** 5 run sınırı plan kapandıktan sonra Ego'nun tek tek onaylarıyla aşıldı (22–23.11'de 7 run, sonra
   devam). Her ek run D102'ye kaydedildi.

## Kim / ne zaman
22.11: plan Claude tarafından yazıldı, Ego onayladı. Run'lar 22–23.11, Ego onayıyla Claude yürüttü. Kanonik kayıt:
`DEVIATIONS.md` D102, "22.11 öğrenme etabı" ve sonraki ekler.
