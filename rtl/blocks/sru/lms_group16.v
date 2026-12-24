// =============================================================================
//  lms_group16.v — Local Maximum Scaling (Shao Fig. 6), 16 elemanlik grup
// -----------------------------------------------------------------------------
//  B = grubun en buyuk mutlak degerinin bit uzunlugu, l = max(0, B - hedef); grup l bit saga kaydirilip
//  int8'e yuvarlanir. Kucuk gruplar 0 ile doldurulur.
//    hedef : 7 (a, e) ya da m_u (g), 1..7 (D40, D61)
//    D109  : 1 = Final Model. LMS hedefi her iste 7 (g'nin m_u'ya inisi GMS'te), a/e en yakina yuvarlanir.
//            0 = D109 oncesi aritmetik (blok ve Adim 4 testleri).
//  Yazan: Egemen; yeniden yazim: Claude, 24.12.2026
// =============================================================================
`timescale 1ns/1ps

module lms_group16 #(
    parameter D109 = 0
) (
    input  wire signed [16*32-1:0] group_in_flat,
    input  wire        [2:0]       hedef,
    output wire signed [16*8-1:0]  group_out_flat,
    output wire        [15:0]      tasma_flat,
    output wire        [5:0]       l_out,
    output wire        [5:0]       B_out
);

    wire [31:0] mag [0:15];
    wire [31:0] veya [0:16];
    assign veya[0] = 32'd0;

    wire [2:0] lms_hedef = D109 ? 3'd7 : hedef;
    wire       rtn       = D109 && (hedef == 3'd7);

    genvar i;
    generate
        for (i = 0; i < 16; i = i + 1) begin : round_inst
            wire [31:0] x = group_in_flat[32*i +: 32];
            assign mag[i]    = x[31] ? -x : x;
            assign veya[i+1] = veya[i] | mag[i];
            sr_cekirdek #(.W(32), .F(D109 ? 25 : 31), .ALT_NITI(D109)) u_sr (
                .isaret(x[31]), .mag(mag[i]), .bp(l_out[4:0]), .rtn(rtn),
                .q_out(group_out_flat[8*i +: 8]), .tasma(tasma_flat[i]));
        end
    endgenerate

    // En buyugu bulmaya gerek yok: maks(|x|) ile VEYA(|x|)'in en ust 1 biti ayni yerdedir.
    bit_length32 u_bl (.m(veya[16]), .b(B_out));
    assign l_out = (B_out > lms_hedef) ? B_out - lms_hedef : 6'd0;

endmodule
