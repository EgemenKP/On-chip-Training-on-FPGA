# golden/: Python golden modeller ve test vektörleri

> **Durum:** ✅ Güncel.
> **Ne:** Donanımın "doğru cevabını" hesaplayan bit-exact Python modelleri ve RTL testbench'lerinin okuduğu test vektörleri.
> Her RTL bloğu ve sistem, buradaki modelin ürettiği vektörlerle karşılaştırılarak doğrulanır.
> **Shao'daki karşılığı:** ilgili RTL bloğununki (bkz. [`rtl/README.md`](../rtl/README.md)).

## Klasörler

| Klasör | Model | Vektörler (RTL'in okuduğu) | RTL karşılığı |
|---|---|---|---|
| [`pe/`](pe/) | `pe_golden.py`, `kontrol_pe.py` | `vectors/pe_*.txt` | `rtl/blocks/pe/` |
| [`sru/`](sru/) | `sru_golden.py`, `kontrol_sru.py` | `vectors/sru_*.txt` | `rtl/blocks/sru/` |
| [`clu/`](clu/) | `golden_model.py` | `vectors/vectors.txt` | `rtl/blocks/clu/` |
| [`fe/`](fe/) | `fe_golden.py`, `clu_vektor_uret.py` | `vectors/` (relu, wu, CLU) | `rtl/blocks/fe/` |
| [`clu_round/`](clu_round/) | `clu_yuvarlama.py` | `vectors/stok_yuvarla.txt` | `rtl/blocks/clu_round/` |
| [`system/`](system/) | `sistem_golden.py` (Adım 4), `dizi_golden.py` + `dizi_sistem_golden.py` (Adım 5), performans/GOPS modelleri | `vectors/step4/`, `vectors/array/` | `rtl/system_step4/`, `rtl/system_array/` |

## Ortak kurallar
- **Tek kopya:** her modülün yalnız bir kopyası var, kendi bloğunun klasöründe. Başka klasörden import edilecekse dosyanın
  başındaki tek satır [`_yol.py`](_yol.py)'yi yükler ve kardeş klasörleri import yoluna ekler (ör. `sistem_golden.py`,
  `pe_golden`'ı `golden/pe/`'den alır).
- **Vektör üretimi:** üreticiler kendi klasörlerinde çalıştırılır ve doğrudan `vectors/` altına yazar (ör. `cd golden/system &&
  python dizi_sistem_golden.py`). Üreticiler deterministiktir (sabit seed); 29.11'de bu makinede çalışabilen 12 üreticinin hepsi
  yeniden çalıştırıldı ve repo'daki vektörleri birebir üretti; `clu/gen_vectors.py` ve `sru/gen_array_test.py` başka bir ortamın yolunu (`/home/claude/...`) içerdiği için çalıştırılamadı.
- **Windows notu:** üreticiler dosyalara UTF-8 karakterler yazar; Türkçe Windows'ta `PYTHONUTF8=1` ile çalıştırın, yoksa
  `UnicodeEncodeError` verir.
- `training/hizli_model.py`, `system/dizi_golden.py`'nin GPU'daki bit-exact kopyasıdır (`training/kontrol_hizli.py` doğrular).
