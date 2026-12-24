// =============================================================================
//  teu.v — Taylor Expansion Unit (Shao Fig. 7, Alg. 2 satir 6), s_a <= -7 dali
// -----------------------------------------------------------------------------
//  gi = 2^(1 - 2*s_a) + a_i * 2^(1 - s_a) + a_i^2.  s_a >= -22 olmali: daha kucugunde 2^(1 - 2*s_a) 48 bite sigmaz.
//  Yazan: Egemen; yeniden yazim: Claude, 24.12.2026
// =============================================================================
`timescale 1ns/1ps

module teu #(
    parameter GI_W = 48
) (
    input  wire signed [7:0]      ai,
    input  wire signed [7:0]      sa,
    output wire signed [GI_W-1:0] gi
);

    wire signed [GI_W-1:0] bir    = 1;
    wire signed [GI_W-1:0] a      = ai;                    // isaretle genisler
    wire        [8:0]      kay_sa = 9'sd1 - sa;            // 1 - s_a
    wire        [8:0]      kay_2sa = 9'sd1 - (sa <<< 1);   // 1 - 2*s_a
    wire signed [15:0]     kare   = ai * ai;

    assign gi = (bir <<< kay_2sa) + (a <<< kay_sa) + kare;

endmodule
