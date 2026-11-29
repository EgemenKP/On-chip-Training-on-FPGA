# golden/system_step4/: Adım 4 (tek PE'li sistem) golden modeli

> **Durum:** ✅ Testler geçiyor; eski mimarinin referansı. Güncel tasarım `golden/system_array/`. Bu klasördeki `sistem_golden.py`
> güncel modeller için de gerekli: `dizi_golden` ve `dizi_sistem_golden` PE/SRU/FE çağrılarını ve faz sabitlerini buradan alır.
> **Ne:** Tek PE'li küçük sistemin bir training adımı (FP + CLU + BP + WG + weight update) için bit-exact modeli, FSM'in üretmesi
> gereken komut sırası ve Adım 4 testbench'lerinin vektörleri.
> **Shao'daki karşılığı:** Fig. 8'in tek PE'li indirgenmiş hâli (III-D, s. 258). **RTL:** [`rtl/system_step4/`](../../rtl/system_step4/).
> **İlgili kararlar:** D43–D56 (sistem kararları), D63 (64 gruplu SRU), D64–D67 (entegrasyon).

## Modeller

| Dosya | Görevi | Çıktı |
|---|---|---|
| `sistem_golden.py` | Küçük ağın bir training adımı: FSM'in komut sırası, Max Regs olay kaydı (grup başına M ve ℓ, iş başına G, KOPYA/WU başına Δ), PE izi, başlangıç ve beklenen tampon içerikleri | `vectors/` (ag1) ve `vectors/ag2/` |
| `veriyolu_vektor_uret.py` | `tb_veriyolu` bellek dosyaları: `sistem_golden`'ın yazdığı yapılandırma, başlangıç ve beklenen sonuçtan bellek düzenini kurar | `vectors/veriyolu_duzen.txt`, `vectors/veriyolu_bellek.txt` (ag2 dahil) |
| `sru_buyuk_uret.py` | 64 gruplu SRU tamponu testi (D63); `sru_golden.katman()` ile, biçim `sru_katman.txt` ile aynı | `vectors/sru_buyuk.txt` |

Blok modelleri (`pe_golden`, `sru_golden`, `fe_golden`, `clu_yuvarlama`) `golden/blocks/` altından alınır (`golden/_yol.py`).

## Vektörler (`vectors/`)

Kökteki dosyalar ag1'e, `ag2/` ikinci test ağına aittir.

| Dosya | Okuyan testbench'ler |
|---|---|
| `komutlar.txt` | `tb_fsm`, `tb_pe_blok`, `tb_pe_birlesik`, `tb_veriyolu`, `tb_sistem` |
| `maksreg.txt` | `tb_fsm`, `tb_veriyolu`, `tb_sistem` |
| `ag_yapilandirma.txt` | `tb_fsm`, `tb_sistem` |
| `pe_izi.txt` | `tb_veriyolu` |
| `veriyolu_duzen.txt`, `veriyolu_bellek.txt` | `tb_veriyolu`, `tb_sistem` |
| `sru_buyuk.txt` | `tb_sru_buyuk` |
| `baslangic.txt`, `beklenen_sonuc.txt`, `OKUNUR.txt` | `veriyolu_vektor_uret.py`'nin girdisi; okunur döküm |

Dosyaların satır biçimleri üreten fonksiyonların başında yazılıdır.

## Çalıştırma ve doğrulama

- Vektör üretimi (bu klasörde, sırayla): `PYTHONUTF8=1 python sistem_golden.py`, `python veriyolu_vektor_uret.py`,
  `python sru_buyuk_uret.py` → `vectors/` (deterministik; repo'daki dosyaları birebir üretir).
- RTL testi: Vivado'da `source <repo>/rtl/system_step4/run_sim.tcl` → `tb_fsm` 6.206, `tb_sru_buyuk` 8.508, `tb_pe_blok` 380.490,
  `tb_pe_birlesik` 80.357, `tb_veriyolu` 71.048, `tb_sistem` 21.415 (hepsi PASS).

## Geçmiş
- 03.11'e kadar: Adım 4 modelleri yazıldı; 03.11'de FSM iki test ağının birer training adımını kendi komutlarıyla çalıştırdı.
- 29.11: `golden/system/` ikiye ayrıldı; bu klasör eski `golden/system/` içindeki Adım 4 dosyalarını, vektörler eski
  `golden/system/vectors/step4/` içeriğini taşır.
