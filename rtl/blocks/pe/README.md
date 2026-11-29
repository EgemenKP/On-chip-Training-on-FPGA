# rtl/blocks/pe/: Processing Element (PE)

> **Durum:** ✅ Güncel; `system_array` bu klasördeki `pe_birlesik.v` ve `mac_dsp.v`'yi kullanır.
> **Ne:** Konvolüsyonun temel hesap birimi. Dokuz multiply-accumulate (MAC) birimi, multiplexer'lar ve partial sum (Psum)
> yolu; FP, BP ve WG fazlarını stride 1 ve 2 için (6 mod) hesaplar.
> **Shao'daki karşılığı:** III-A, Fig. 2 (PE yapısı) ve Fig. 3–5 (FP, BP, WG veri akışları), s. 256–257.
> **İlgili kararlar:** D69 (tek PE, 9 MAC), D74 (Psum FIFO PE'nin içinde), D75 (MAC'ler DSP'de), D104, D105.

## Dosyalar

| Dosya | Görevi |
|---|---|
| `pe_birlesik.v` | Güncel tek PE: 9 MAC, 6 mod (D69) |
| `mac.v` | MAC birimi (Fig. 2, sol üst kutu) |
| `mac_dsp.v` | MAC'in DSP48E1'e eşlenen hâli; 3'e 1 seçici DSP'nin Z seçicisinde (D105). `SIM_DAVRANISSAL` tanımıyla davranışsal |
| `pe_chain3.v`, `pe_fp_s2.v`, `pe_bp_s2.v`, `pe_wg_s1.v`, `pe_wg_s2.v` | Eski ayrı mod devreleri (FP/BP s1 ortak, FP s2, BP s2, WG s1, WG s2); referans ve karşılaştırma için |
| `pe_birlesik_kabuklar.sv` | Yalnız test: eski testbench'leri `pe_birlesik` üzerinde koşturan kabuklar |
| `tb_pe_*.sv` | Mod başına testbench'ler |
| `run_sim.tcl` | Testleri iki kaynak setiyle koşar (eski devreler ve `pe_birlesik`) |

## Nasıl test edilir
Vivado Tcl Console: `source C:/<repo yolu>/rtl/blocks/pe/run_sim.tcl`. Vektörler: [`golden/blocks/pe/vectors/`](../../../golden/blocks/pe/vectors/).
Beklenen: 7 testbench'in her biri iki kaynak setinde `HATALI=0` (ör. `tb_pe_fp_s1_run` 38/38, `tb_pe_wg_s1` 5/5 case).
29.11: Ego'nun Vivado 2026.1 koşusunda da bu sayılarla geçti.

## Bağımlılıklar
Golden model: [`golden/blocks/pe/`](../../../golden/blocks/pe/). Bu blok tek başına test edilir; sistemlerde `system_step4` ve
`system_array` tarafından kullanılır.
