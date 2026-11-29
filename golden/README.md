# golden/: Python golden modeller ve test vektörleri

> **Durum:** ✅ Güncel.
> **Ne:** Donanımın "doğru cevabını" hesaplayan bit-exact Python modelleri ve RTL testbench'lerinin okuduğu test vektörleri. Her
> RTL bloğu ve sistem, buradaki modelin ürettiği vektörlerle karşılaştırılarak doğrulanır.
> **Yapı:** klasörler [`rtl/`](../rtl/) ile birebir aynı adı taşır: `rtl/blocks/pe` ↔ `golden/blocks/pe`, `rtl/system_array` ↔
> `golden/system_array`.

## Klasörler

| Klasör | Model | Vektörler (RTL'in okuduğu) | RTL karşılığı |
|---|---|---|---|
| [`blocks/pe/`](blocks/pe/) | `pe_golden.py` | `vectors/pe_*.txt` | `rtl/blocks/pe/` |
| [`blocks/sru/`](blocks/sru/) | `sru_golden.py` | `vectors/sru_*.txt` | `rtl/blocks/sru/` |
| [`blocks/clu/`](blocks/clu/) | `clu_golden.py` | `vectors/vectors.txt` | `rtl/blocks/clu/` |
| [`blocks/fe/`](blocks/fe/) | `fe_golden.py`, `fe_clu_vektor_uret.py` | `vectors/` (ReLU, weight update, CLU yolu) | `rtl/blocks/fe/` |
| [`blocks/clu_round/`](blocks/clu_round/) | `clu_yuvarlama.py` | `vectors/stok_yuvarla.txt` | `rtl/blocks/clu_round/` |
| [`system_step4/`](system_step4/) | `sistem_golden.py` (Adım 4, tek PE) | `vectors/` (ag1, ag2) | `rtl/system_step4/` |
| [`system_array/`](system_array/) | `dizi_golden.py`, `dizi_sistem_golden.py` (güncel 16×16 sistem); performans/GOPS modelleri | `vectors/` (ag1–ag6) | `rtl/system_array/` |

Her klasörün README'si aynı düzende: ne hesaplar, kararlar (D numaralarıyla), dosyalar, vektör biçimleri, çalıştırma ve doğrulama,
geçmiş.

## Ortak kurallar
- **Tek kopya:** her modülün yalnız bir kopyası var, kendi klasöründe. Başka klasörden import edilecekse dosyanın başındaki tek
  satır [`_yol.py`](_yol.py)'yi yükler; `_yol.py` blok ve sistem klasörlerini import yoluna ekler (ör. `dizi_golden.py`,
  `sistem_golden`'ı `system_step4/`'ten, o da `pe_golden`'ı `blocks/pe/`'den alır).
- **Vektör üretimi:** üreticiler kendi klasörlerinde çalıştırılır ve doğrudan `vectors/` altına yazar. Üreticiler deterministiktir
  (sabit seed); bu makinede çalışabilen bütün üreticiler repo'daki vektörleri birebir üretir (29.11). İki üretici başka bir
  ortamın yolunu (`/home/claude/...`) içerdiği için bu haliyle çalışmaz: `blocks/clu/clu_vektor_uret.py` ve
  `blocks/sru/sru_array_vektor_uret.py`; ürettikleri vektörler repo'da hazır.
- **Windows notu:** üreticiler dosyalara UTF-8 karakterler yazar; Türkçe Windows'ta `PYTHONUTF8=1` ile çalıştırın, yoksa
  `UnicodeEncodeError` verir.
- **Kontrol betikleri:** `blocks/pe/kontrol_pe.py` ve `blocks/sru/kontrol_sru.py` golden model değil; ilk model yazılırken kullanılan
  tek seferlik şekil okuma ve ölçüm kontrolleri (hata vermeden biter, PASS satırı basmaz).
- `training/hizli_model.py`, `system_array/dizi_golden.py`'nin GPU'daki bit-exact kopyasıdır (`training/kontrol_hizli.py` doğrular).

## Geçmiş
- 28.10–04.11: blok ve sistem modelleri yazıldı (eski `models/` klasörü, bkz. `archive/`).
- 29.11: `final/models/` repo köküne `golden/` olarak çıktı; aynı gün klasörler `rtl/` ile ayna yapıya getirildi (`blocks/`,
  `system_step4/`, `system_array/`), tutarsız dosya adları düzeltildi ve README'ler yeniden yazıldı. Eski yolların karşılıkları:
  `DEVIATIONS.md` sonundaki eşleme tabloları; eski hâl: `once-golden-yapi` etiketi.
