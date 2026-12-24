// =============================================================================
//  gms_group16.v — Global Maximum Scaling (Shao Fig. 6), 16 elemanlik grup
// -----------------------------------------------------------------------------
//  LMS'in int8 ciktisi, isin ortak kaydirmasi G ile grubun kendi kaydirmasi l arasindaki fark kadar
//  (SRU-a8: G - l) daha kaydirilir. Yuvarlama her zaman Alg. 1.
//  Yazan: Egemen; yeniden yazim: Claude, 24.12.2026
// =============================================================================
`timescale 1ns/1ps

module gms_group16 #(
    parameter ALT_NITI = 0                       // D109: 16x16 sistemde 1
) (
    input  wire signed [16*8-1:0] lms_in_flat,
    input  wire        [5:0]      l_in,
    input  wire        [5:0]      G,
    output wire signed [16*8-1:0] group_out_flat,
    output wire        [15:0]     tasma_flat
);

    // 8 bitlik girdide delta >= 16 her zaman 0 verir (ust yari bos kalir); yuvarlayici 4 bit kaydirir.
    wire [5:0] delta = G - l_in;
    wire       sifir = |delta[5:4];

    genvar i;
    generate
        for (i = 0; i < 16; i = i + 1) begin : round_inst
            wire [7:0] q;
            wire       tasma;
            stochastic_round #(.W(8), .F(15), .ALT_NITI(ALT_NITI)) u_sr (
                .q32(lms_in_flat[8*i +: 8]), .bp({1'b0, delta[3:0]}), .rtn(1'b0),
                .q_out(q), .tasma(tasma));
            assign group_out_flat[8*i +: 8] = sifir ? 8'd0 : q;
            assign tasma_flat[i]            = !sifir && tasma;
        end
    endgenerate

endmodule
