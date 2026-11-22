# Öğrenme etabı (int8 tıkanma) — teşhis ve düzeltme planı

> Yürütme: superpowers:executing-plans (bu oturumda, görev görev). Adımlar `- [ ]` ile işaretlenir.

**Hedef:** VGG16-like int8 eğitiminin %22'de tıkanmasının hangi aşamada (ileri / geri / güncelleme) doğduğunu bulmak ve
o aşamada en çok 2 düzeltme denemek. **Sınır: en çok 5 eğitim koşusu.** Bu sayı plan boyunca artmaz.

**Yaklaşım:** Çalışan uç (float, 10. epoch %48,5) ile bozuk uç (tam int8, 10. epoch %26,17) arasında aşamaları birer birer
int8'e çeviren "karma" mod. İleri geçiş bit bit hizli_model ile aynı (int), geri geçiş float32 autograd, hata nicemleme
ve güncelleme anahtarla seçilir. Golden/RTL yolu (`GUNCELLEME="shao"`, `kontrol_hizli.py`) değişmez.

**Teknoloji:** PyTorch (CUDA, RTX 3060 Laptop 6 GB), mevcut `hizli_model.py` / `egit.py`.

## Sabitler (her görev için geçerli)
- Ağ `vgg16like`, tohum 1, batch 256, `--isci 2`. Kısa koşu = 10 epoch.
- Karma koşular float30 ile aynı öğrenme ayarı: SGD lr 0,01, momentum 0,9, `--epoch 30 --dur 10` (lr düşüşü 15/22,
  yani ilk 10 epoch'ta lr sabit; float30'un ilk 10 epoch'uyla birebir kıyaslanır).
- Tam int koşular (düzeltme C): `--epoch 200 --dur 10` (m_u 10 epoch boyunca sabit).
- **Eşik (önceden, değişmez):** 10. epoch test doğruluğu **≥ %41** → "çalışıyor"; < %41 → "bozuk".
  Taban: tam int %26,17, float %48,5. Epoch'lar arası gürültü ~4 puan (D102 06.11 eki).
- Koşular arka planda, konsolsuz: `pythonw egit.py ... --log sonuc/<ad>.log` (Invoke-CimMethod Win32_Process Create).
- Her sonuç DEVIATIONS D102 ekine `[Ölçüldü]` ile; benimsenen düzeltme yeni madde **D109**.
- Push: her seferinde Ego'ya sorulur.

## Karar ağacı (koşular başlamadan sabit)
| Sonuç | Yorum | Düzeltme koşuları (en çok 2) |
|---|---|---|
| T1 < %41 | Sorun **ileri geçişte** (int8 ağırlık + SRU aktivasyon) | A1: T1 + `--alt niti` (yansız yuvarlama). A2: T1 + `--ae round` |
| T1 ≥ %41, T2 < %41 | Sorun **geri geçişte** (hata nicemleme) | B1: T2 + `--alt niti`. B2: T2 + `--ae round` |
| T2 ≥ %41 | Sorun **güncellemede** (m_u nicemleme, lr/momentum yok, int8 saklama) veya CLU | C1: tam int `--guncelleme kesir --kesir 7 --mu 5`. C2: aynısı `--mu 3` |

- A/B'deki gerekçe: Shao Alg. 1'in yazımı her yuvarlamada sıfıra doğru −0,26..−0,38 LSB sapıyor (D102 06.11 eki,
  ölçülmüş); 14 katman boyunca birikip sinyali/hatayı küçültebilir. A/B düzeltmeleri karma modda denenir; tutarsa
  tam int'te de aynı bayrakla doğrulama koşusu yapılır (Görev 4).
- **Durdurma kuralı:** seçilen satırın iki düzeltmesi de < %41 ise durulur. Sonuç "sorun X aşamasında, A1/A2 (veya
  B, C) işe yaramadı" diye D102'ye yazılır, fiziksel etaba geçilir. Plana koşu eklenmez.
- Bir düzeltme ≥ %41 → diğeri koşulmaz, doğrudan Görev 4.

## Baştan bilinen riskler (çıkarsa sürpriz sayılmaz)
1. T1 ve T2 de < %41 olabilir; bu durumda satır A geçerli, B'ye bakılmaz.
2. Karma ile tam int arasında CLU farkı var (karma float CE kullanır). Satır C'de kesir tutmazsa CLU şüphelisi kalır;
   durdurma kuralı yine işler, ek koşu yok.
3. Düzeltme Shao'dan sapmadır (yuvarlama veya ağırlık genişliği). RTL'e taşıma bu planın dışında; ayrı plan (Görev 5).
4. Karma koşunun süresi bilinmiyor; Görev 1'de `--olcum` ile ölçülür. Epoch > 10 dk ise Ego'ya söylenir.

---

### Görev 1: Karma mod (`karma.py`) ve doğruluk testi

**Dosyalar:**
- Oluştur: `final/models/cifar/karma.py`
- Oluştur: `final/models/cifar/kontrol_karma.py`
- Değiştir: `final/models/cifar/egit.py` (`--mod karma`, `--bp_int`; `main()` içindeki float dalının yanına)

**Arayüzler:**
- `hata_nicemle(g: Tensor) -> Tensor`: float hata tensörünü SRU ile 8 bite nicemler ve aynı ölçekte geri verir.
  Yöntem: g'yi `2^k` ile tamsayıya çevir (k: en büyük |g| ≈ 2^30 olacak şekilde, int64), `H.sru_katman(Y, 7)` →
  `(E8, G)`, dönüş `E8 · 2^(G − k)` (float32). Bütün değerleri 0 olan tensör/grup 0 döner (NaN yok).
- `class KarmaKatman(torch.autograd.Function)`: `forward(ctx, x_deq, s_x, Wf, s, p, relu, bp_int)` →
  `(çıkış_deq)`; ileri: `W8, sw = weight_quant(Wf)`, `Y = H.conv_fp(x_int, W8, s, p)`, `Y8, G = H.sru_katman(Y, 7)`,
  ReLU, dönüş `Y8 · 2^(s_x + sw + G)`. Geri: gelen `g` ile `dW = conv2d_weight(x_deq, Wf.shape, g)`,
  `dx = conv2d_input(x_deq.shape, W8·2^sw, g)`; `bp_int` ise `dx = hata_nicemle(dx)`; ReLU maskesi kendi çıkışına
  (`çıkış > 0`) göre gelen `g`'ye uygulanır (D86 ile aynı yer). Son katmanda (relu=False) maske yok.
- `class KarmaAg(nn.Module)`: `__init__(ad: str, bp_int: bool)`; ağırlıklar `FloatAg(ad)` ile aynı başlatma
  (aynı tohumla float30'la birebir). `forward(x)`: `float_to_int8(x)` → katmanlar → logits (N, 10).
  `bp_int` ise logits'e de `hata_nicemle` (CLU'nun yerinde) uygulanır.
- `egit.py`: `--mod karma` float dalıyla aynı döngü (SGD, MultiStepLR, `durum.pt`'de model+opt); test, karma'nın
  ileri geçişiyle (`torch.no_grad`). `--devam` karma'da desteklenmez (assert).

- [ ] **Adım 1: Testleri yaz** (`kontrol_karma.py`, proje stili: `python kontrol_karma.py` → her test PASS/FAIL)
  - `test_ileri_bit_bit`: vgg16like, tohum 1, 8 görüntü; `KarmaAg` ileri çıktısı / `2^s` ile `H.ileri` (aynı int8
    ağırlıklarla kurulmuş) her katmanda `torch.equal`.
  - `test_ste_float_esit`: `bp_int=False`, nicemleme etkisini kaldırmak için `KarmaKatman`'ın geri geçişi, aynı
    nicemlenmiş ileri değerlerle elle kurulan float32 autograd grafiğinin dW'siyle `allclose(rtol=1e-4)`.
  - `test_hata_nicemle`: rastgele int8-katı tensör (değerler zaten 8 bit) → değişmeden döner; tamamen sıfır → sıfır;
    16 kanallık grupta en büyük eleman `|E8| ≤ 127`.
  - `test_s2_boyut`: s2 katmanında (32→16 ve 2→1) `dx.shape == x.shape`.
- [ ] **Adım 2: Çalıştır, FAIL gör** — `python kontrol_karma.py` → `ModuleNotFoundError: karma`.
- [ ] **Adım 3: `karma.py`'yi ve `egit.py` değişikliğini yaz.**
- [ ] **Adım 4: Çalıştır, 4/4 PASS** — ayrıca `python kontrol_hizli.py` → 6/6 PASS (golden yolu bozulmadı).
- [ ] **Adım 5: Süre ölç** — `python egit.py --mod karma --olcum 20` ve `--bp_int` ile; adım süresi not edilir.
- [ ] **Adım 6: Commit** — `git add final/models/cifar/karma.py final/models/cifar/kontrol_karma.py final/models/cifar/egit.py`
  `git commit -m "Ogrenme etabi: karma mod (int ileri, float/int8 geri), kontrol_karma 4/4, kontrol_hizli 6/6"`

### Görev 2: Yer bulma koşuları T1, T2 (2 koşu, sırayla)

- [ ] **T1:** `pythonw egit.py --mod karma --epoch 30 --dur 10 --cikti sonuc/l_t1 --log sonuc/l_t1.log`
- [ ] **T2:** `pythonw egit.py --mod karma --bp_int --epoch 30 --dur 10 --cikti sonuc/l_t2 --log sonuc/l_t2.log`
  (T1 bitince; GPU belleği iki koşuya yetmez.)
- [ ] **Karar:** 10. epoch test değerleri karar ağacına konur, satır seçilir. Ego'ya tek satırlık sonuç + seçilen satır.
- [ ] **Kayıt:** D102'ye "Öğrenme etabı 22.11: T1 x%, T2 y% → satır Z" eki; commit.

### Görev 3: Düzeltme koşuları (en çok 2)

- [ ] Karar ağacındaki satırın 1. koşusu (karma satırlar için `egit.py`'ye `--alt`/`--ae` zaten var; `H.ALT_YARI`,
  `H.YUVARLAMA_AE` karma'da da `sru_katman` üzerinden etkili — Görev 1 Adım 4'te `test_hata_nicemle` bunu
  `ALT_YARI="niti"` için de koşar).
- [ ] ≥ %41 → Görev 4'e geç. < %41 → 2. koşu.
- [ ] İkisi de < %41 → durdurma kuralı: D102 eki, commit, Ego'ya "öğrenme etabı kapandı (sınırlama olarak)".

### Görev 4: Doğrulama — tam int, 30 epoch (tek koşu, 5 koşu sınırının son hakkı)

- [ ] **A/B satırı:** düzeltmenin bayrağıyla tam int:
  `pythonw egit.py --mod int --mu 2 --epoch 200 --dur 30 <bayrak> --cikti sonuc/l_dogrulama --log sonuc/l_dogrulama.log`.
  **C satırı:** kazanan kesir koşusu aynı klasörden sürdürülür (`--devam --dur 30`); yeni koşu sayılmaz.
- [ ] Eşikler: 10. epoch ≥ %41 **ve** 30. epoch ≥ %54 (float30 %64,10 − 10).
  A/B'de 10. epoch < %41 çıkarsa koşu orada durdurulur: "düzeltme yalnızca float güncellemeyle çalışıyor; tam int'te
  güncelleme de bozuk" diye yazılır, durdurma kuralı.
- [ ] Geçerse D109: düzeltme, gerekçe (hangi aşama, ölçümler), Shao'dan sapma olarak etiketli. `final/SONUCLAR.md`
  Fig. 9 satırı güncellenir. Commit, push için Ego'ya sorulur.

### Görev 5: RTL'e taşıma kararı (koşu yok)

- [ ] Düzeltme tam int'te çalıştıysa: değişikliğin golden + RTL + vektör + 6 XSIM testi kapsamı tek paragrafla
  Ego'ya sunulur; ayrı plan yazılır. Çarşamba (25.11) sunumunda durum: "neden bulundu, düzeltme modelde çalışıyor,
  RTL'e taşınacak".

---

## Koşu bütçesi (en kötü durum)
T1, T2 (2) + düzeltme (en çok 2) + tam int 30 epoch doğrulama (1) = **en çok 5**. Süre: kısa koşu ~1 sa
(int 5,5 dk/epoch; karma Görev 1'de ölçülür), 30 epoch ~3 sa. Kod (Görev 1) ~3 sa. En kötü durumda toplam
~1,5 gün, salı öğlene kadar.

## Gözden geçirme odağı (testlerin kapsamadığı, en olası 5 hata)
1. Karma ileri geçişin test batch'inde de bit bit olması (test 500'lük batch; giriş ölçeği batch başına, D23) —
   `test_ileri_bit_bit` 8 görüntüyle; Görev 1 Adım 4'te 500'lük bir batch ile bir kez daha.
2. `weight_quant` her adımda dinamik ölçek kullanır (tam int'te sw sabit) — bilinçli fark, D102 ekinde yazılır.
3. `hata_nicemle`'de k seçimi: |g| çok küçükse (1e-12) int64 taşmasın / sıfıra düşmesin — testte 1e-12 ölçekli girdi.
4. GPU belleği (6 GB): karma geri geçiş float32 ara tensörleri tutar; `--olcum` sırasında `torch.cuda.max_memory_allocated`
   yazdırılır, > 5,5 GB ise batch 128 (not edilir, float30 ile kıyas bozulur → Ego'ya sorulur).
5. Logits'e `hata_nicemle` (bp_int) CE gradyanını 8 bite indirir; CLU'nun `(e+8)>>4` ölçeğiyle aynı değil — bilinçli fark.
