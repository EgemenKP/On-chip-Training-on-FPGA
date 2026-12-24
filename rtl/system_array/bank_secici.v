// =============================================================================
//  bank_secici.v — satır başına bir kelimeden, bank K'nin kelimesini seçer (saatsiz)
// -----------------------------------------------------------------------------
//  Bank K normalde satır K'yi alır. BP s2'de (D52, D83) i. satır 2i + δ - p numaralı bankaya düşer; tersi
//  i = (K + p - δ) / 2, ikinci yarıda + 8. p - δ yalnız -1..2 olabildiği için bölüm K/2 ya da K/2 + 1'dir:
//  bank başına 16 yerine 5 aday yeter. K + p - δ tekse banka kelime düşmez; bunu kullanan denetler.
//  Yazan: Claude, 24.12.2026
// =============================================================================
`timescale 1ns/1ps

module bank_secici #(
    parameter W = 8,
    parameter K = 0
) (
    input  wire [16*W-1:0] satir_flat,
    input  wire            bp2,
    input  wire            yari,
    input  wire            ust,                  // p > δ
    output wire [W-1:0]    bank
);

    localparam ALT = K/2, UST = (K/2 + 1) % 8;

    wire [W-1:0] ilk_yari = ust ? satir_flat[W*UST     +: W] : satir_flat[W*ALT     +: W];
    wire [W-1:0] son_yari = ust ? satir_flat[W*(8+UST) +: W] : satir_flat[W*(8+ALT) +: W];
    assign bank = !bp2 ? satir_flat[W*K +: W] : yari ? son_yari : ilk_yari;

endmodule
