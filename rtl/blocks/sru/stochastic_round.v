// =============================================================================
//  stochastic_round.v — sr_cekirdek'in isaretli girisli hali (GMS: W = 8, F = 15)
//  Yazan: Egemen; yeniden yazim: Claude, 24.12.2026
// =============================================================================
`timescale 1ns/1ps

module stochastic_round #(
    parameter W        = 32,
    parameter F        = 31,             // bp <= F (bkz. sr_cekirdek)
    parameter ALT_NITI = 0
) (
    input  wire signed [W-1:0] q32,
    input  wire        [4:0]   bp,
    input  wire                rtn,
    output wire signed [7:0]   q_out,
    output wire                tasma
);

    wire [W-1:0] mag = q32[W-1] ? -q32 : q32;      // -2^(W-1)'in buyuklugu W bit isaretsize sigar

    sr_cekirdek #(.W(W), .F(F), .ALT_NITI(ALT_NITI)) u_sr (
        .isaret(q32[W-1]), .mag(mag), .bp(bp), .rtn(rtn), .q_out(q_out), .tasma(tasma));

endmodule
