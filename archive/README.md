# archive/: eski kopyalar (yalnız karşılaştırma için)

> **Durum:** 🗄️ Arşiv. Güncel çalışmada kullanılmaz.
> **Ne:** Projenin 03.11.2026 akşamına kadarki RTL ve Python golden modelleri. O akşam bütün çalışma `final/` klasörüne
> kopyalandı ve geliştirme orada sürdü (bkz. `DEVIATIONS.md`, "Adım 5 öncesi düzeltmeler"). 29.11.2026'daki yeniden
> yapılandırmada `final/`'in içeriği repo köküne çıktı; bu eski kopyalar karışıklık yaratmasın diye buraya taşındı.
> **Güncel karşılığı:** [`rtl/`](../rtl/), [`golden/`](../golden/).

| Klasör | İçerik | Güncel karşılığı |
|---|---|---|
| `rtl_2026-11-03/` | Tek tek bloklar (PE, SRU, CLU, fonksiyon motoru), SRU'nun hedefli ve 64 gruplu kopyaları, Adım 4 tam sistemi | `rtl/blocks/`, `rtl/system_step4/` |
| `models_2026-11-03/` | Python golden modeller ve test vektörleri (Adım 4'e kadar) | `golden/` |
| `kontrol_pe.py`, `kontrol_sru.py` | 28.10–02.11'de şekil okumalarını ve NITI karşılaştırmasını denetleyen tek seferlik betikler (24.12'de `golden/blocks/`'tan taşındı; DEVIATIONS D16 ve D52 bunlara atıf yapar) | — |
| `performans_modeli.py` | Adım 5b'nin çevrim modeli; sayıları eskidi (24.12'de taşındı) | `golden/system_array/gops_modeli.py` |

**Not:** buradaki `run_sim.tcl` betikleri repo kökünü kendi konumlarına göre bulduğu için bu klasörden çalışmaz; çalıştırmak gerekirse `once-yeniden-yapi` etiketindeki hâlleri kullanın.

Neden silinmedi: `DEVIATIONS.md`'nin 03.11 öncesi maddeleri bu klasörlerdeki dosyalara atıf yapıyor (ör. `rtl/sru_64/`,
`rtl/sru_hedefli/`) ve eski/yeni karşılaştırması gerekirse elde dursun diye. Eski yolların yeni karşılıkları için
`DEVIATIONS.md` sonundaki "Dosya yolu eşlemesi" tablosuna bakın.
