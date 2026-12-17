# rtl/system_array/: 16×16 PE dizili tam sistem (Adım 5, güncel)

> **Durum:** ✅ Güncel sistem. Bir training adımını (FP + CLU + BP + WG + weight update) kendi FSM'iyle baştan sona
> çalıştırır; sonuç golden modelle bit-exact.
> **Ne:** Shao Fig. 8'in bütün blokları: 16×16 PE dizisi, ön-getirme (GMS dahil), satır başına 16 SRU (LMS), çok bankalı veri ve
> ağırlık tamponları, ana denetleyici, function engine.
> **Shao'daki karşılığı:** III-D, Fig. 8 (s. 258).
> **İlgili kararlar:** D72–D107 (dizi açılımı, tamponlar, donanımlaştırma, zamanlama). Ayrıntılı tasarım: [`DESIGN.md`](DESIGN.md).

## Dosyalar

| Dosya | Görevi |
|---|---|
| `sistem_dizi.v` | Tam sistem üst modülü (D93) |
| `master_controller_dizi.v` | Ana denetleyici (FSM), 16×16 dizi için (D85) |
| `dizi_motoru.v` | Dizinin komut yürütücüsü (D91) |
| `pe_dizi.v` | 16×16 PE dizisi (256 `pe_birlesik`) |
| `psum_bellek.v` | 256 PE'nin Psum FIFO'ları, BRAM'da: satır başına bellek, ortak işaretçi (D111) |
| `on_getirme.v` | Giriş ve ağırlık ön-getirme; GMS burada (Fig. 6/8, D78, D84) |
| `grup_kurucu.v` | Satır başına SRU grubu kurucu (D76, D77); yalnız bileşen testi (`tb_grup_kurucu`), tam sistemde gruplamayı `dizi_motoru` yapar |
| `veri_tamponu.v`, `agirlik_tamponu.v` | Çok bankalı veri ve ağırlık tamponları (D79–D82) |
| `tb_*.sv` | Testbench'ler (`tb_pe_dizi`, `tb_grup_kurucu`, `tb_on_getirme`, `tb_dizi_motoru`, `tb_fsm_dizi`, `tb_sistem_dizi`) |
| `run_sim.tcl` | Altı testi XSIM'de koşar |
| `sentez.tcl` | Sentez/zamanlama/güç betiği; çıktıları `sentez_cikti/` |
| [`sentez_cikti/`](sentez_cikti/) | Son sentezin raporları (RESULTS Table I/II'nin kaynağı); `.dcp`/`.log` git dışı |
| `DESIGN.md` | Tasarım belgesi (tampon düzeni, komutlar, ön-getirme) |

## Nasıl test edilir
Vivado Tcl Console: `source C:/<repo yolu>/rtl/system_array/run_sim.tcl` (yalnız bazı testler için önce
`set sadece {tb_sistem_dizi}`). Vektörler: [`golden/system_array/vectors/`](../../golden/system_array/vectors/) (ag1–ag6).

Beklenen (29.11; XSIM'de davranışsal bölücüyle ve Ego'nun Vivado 2026.1 koşusunda gerçek `div_gen` IP'siyle): `tb_pe_dizi` 4.659.456/4.659.456 (17.12, D112: her çevrim 256 PE'nin `a_flat`'ı da denetlenir; D111 kuralıyla 2.329.600, önce 2.363.392) · `tb_grup_kurucu` 664/664 ·
`tb_on_getirme` 25.054.785/25.054.785 · `tb_dizi_motoru` 57.957/57.957 · `tb_fsm_dizi` 80.832/80.832 ·
`tb_sistem_dizi` 65.142/65.142 (419.000 çevrim).

## Sonuçlar
Sentez, zamanlama, güç ve GOPS: [`RESULTS.md`](../../RESULTS.md) (Table I/II).

## Bağımlılıklar
`blocks/pe/` (`mac`, `mac_dsp`, `pe_birlesik`), `blocks/sru/` (bütün `.v`), `blocks/fe/`, `blocks/clu/`
(D111'den beri `system_step4/psum_fifo.v` kullanılmıyor). Golden model: [`golden/system_array/`](../../golden/system_array/) (`dizi_golden.py`, `dizi_sistem_golden.py`).
