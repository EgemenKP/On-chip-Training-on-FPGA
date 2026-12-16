// =============================================================================
//  tb_sr8_esdeger.sv — sr8_round (D110) ile stochastic_round'un (rtn = 0) eşdeğerliği
// -----------------------------------------------------------------------------
//  Bütün girdi uzayı: v = -128..127, bp = 0..31, ALT_NITI 0 ve 1 → 2 × 8192 = 16384 durum.
//  stochastic_round'a v işaretle 32 bite genişletilerek verilir (gms_group16'nın D110 öncesi bağlantısı).
//  Sonuç: "SONUC tb_sr8_esdeger: PASS 16384/16384"
//  Yazan: Claude, 17.12.2026 (D110)
// =============================================================================
`timescale 1ns/1ps
module tb_sr8_esdeger;
    reg signed [7:0] v = 0; reg [4:0] bp = 0;
    wire signed [7:0] qa0, qb0, qa1, qb1; wire ta0, tb0, ta1, tb1;
    stochastic_round #(.ALT_NITI(0)) a0 (.q32({{24{v[7]}}, v}), .bp(bp), .rtn(1'b0), .q_out(qa0), .tasma(ta0));
    sr8_round        #(.ALT_NITI(0)) b0 (.v(v), .bp(bp), .q_out(qb0), .tasma(tb0));
    stochastic_round #(.ALT_NITI(1)) a1 (.q32({{24{v[7]}}, v}), .bp(bp), .rtn(1'b0), .q_out(qa1), .tasma(ta1));
    sr8_round        #(.ALT_NITI(1)) b1 (.v(v), .bp(bp), .q_out(qb1), .tasma(tb1));
    integer i, j, n = 0, hata = 0;
    initial begin
        for (i = 0; i < 256; i = i + 1) for (j = 0; j < 32; j = j + 1) begin
            v = i; bp = j; #1; n = n + 2;
            if (qa0 !== qb0 || ta0 !== tb0) begin hata = hata + 1; if (hata < 5) $display("FARK ALT_NITI=0 v=%0d bp=%0d: %0d/%0d vs %0d/%0d", v, bp, qa0, ta0, qb0, tb0); end
            if (qa1 !== qb1 || ta1 !== tb1) begin hata = hata + 1; if (hata < 5) $display("FARK ALT_NITI=1 v=%0d bp=%0d: %0d/%0d vs %0d/%0d", v, bp, qa1, ta1, qb1, tb1); end
        end
        if (hata) $display("SONUC tb_sr8_esdeger: FAIL %0d hata / %0d", hata, n);
        else      $display("SONUC tb_sr8_esdeger: PASS %0d/%0d", n, n);
        $finish;
    end
endmodule
