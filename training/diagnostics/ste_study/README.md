# Teşhis betikleri (27–28.11.2026, int8 training açığı)

Yalnızca ölçüm ve test arm'ları; `hizli_model.py`, `karma.py`, `egit.py` değişmez. K3/K4 arm'ları ilgili fonksiyonu
çalışma anında (monkeypatch) değiştirir ve önce bit-exact sağlamadan geçer.

Çalışma dizini: `training/`. Örnek: `python diagnostics/ste_study/maske_kolu.py test`. (28.11'de bu klasörün adı `final/models/cifar/teshis/` idi.)

| Betik | Ne ölçer | Sonuç / run |
|---|---|---|
| `ileri_yol_olc.py`, `ileri_yol_ters.py` | Forward pass temsil kaybı (int8 ↔ float, iki yön) | Defter, 27.11 |
| `faz1_sadakat.py` | Faz 1: tek adım gradient fidelity (CLU, BP, WG, g8 ↔ float STE) | `faz1_sonuc.txt` |
| `gms_mekanizma.py` | Common G'nin STE mask'inde kestiği pozitif activation oranı | `gms_mekanizma_sonuc.txt` |
| `maske_kolu.py` | K3: karma, ReLU-backward mask LMS'ten (`test` / `calistir <egit args>`) | `results/f2_K3_maske` |
| `tam_maske.py` | K4: full int8, mask LMS'ten (`test` / `calistir <egit args>`) | `results/f2_K4_tam_maske*` |
| `maske_sadakat.py` | Maske sadakati (04.12): dört gradyanın (karma/int × GMS/LMS maskesi) saf float gradyanına kosinüsü; K3 karma'da kazanç verip K4 tam int8'de neden tutarsız | Henüz kayda geçmedi (yerel çıktı) |
| `bekci.sh` | Run watchdog: `BITIS=30 bash diagnostics/ste_study/bekci.sh results/<run> <epoch sınırı s> <takılma s>` | — |

Plan: `docs/plans/2026-11-27-egitim-yolu-olcum.md` · Defter (kurallar run'lardan önce yazıldı):
`docs/denetim/2026-11-28-olcum-defteri.md`.
