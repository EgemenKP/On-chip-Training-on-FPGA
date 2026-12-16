// ============================================================================
// sr8_round.v -- D110 (17.12.2026): GMS'in 8 bit girisli yuvarlayicisi.
// GMS'in girisi LMS'in 8 bitlik ciktisi; stochastic_round.v ise 32 bitlik q32
// icin genis kaydirici tasiyor. Bu modulun davranisi stochastic_round
// #(.ALT_NITI(A)) ile q32 = isaretle genisletilmis v ve rtn = 0 iken bit bit
// ayni (tb_sr8_esdeger: butun girdi uzayi, 16384 durum). Aritmetik degismez;
// yalnizca LUT azalir (gms_group16: 4.388 -> 1.044 LUT, OOC sentez).
// bp >= 9 ve h >= 9 korumalari: 9 bitlik mag'in tamami kesirli kisma duser.
// ============================================================================
module sr8_round #(parameter ALT_NITI = 0) (
    input  wire signed [7:0] v,
    input  wire        [4:0] bp,
    output wire signed [7:0] q_out,
    output wire              tasma
);
    reg        sign;
    reg [8:0]  mag, f_full, top, bot, q, qext;
    reg [4:0]  eff_bp, h;
    reg signed [9:0] q_signed;
    always @(*) begin
        sign   = v[7];
        mag    = sign ? (9'd0 - {v[7], v}) : {1'b0, v};     // 0..128
        q      = (bp >= 5'd9) ? 9'd0 : (mag >> bp);
        f_full = (bp >= 5'd9) ? mag : (mag & ((9'd1 << bp) - 9'd1));
        eff_bp = bp;
        if (bp[0]) begin f_full = f_full >> 1; eff_bp = bp - 5'd1; end
        h   = eff_bp >> 1;
        top = 9'd0; bot = 9'd0;
        if (eff_bp != 0) begin
            top = (h >= 5'd9) ? 9'd0 : (f_full >> h);
            if (ALT_NITI) bot = (h >= 5'd9) ? f_full : (f_full & ((9'd1 << h) - 9'd1));
            else          bot = (h >= 5'd8) ? f_full : (f_full & ((9'd1 << (h + 5'd1)) - 9'd1));
            qext = (top > bot) ? (q + 9'd1) : q;
        end else qext = q;
        q_signed = sign ? -$signed({1'b0, qext}) : $signed({1'b0, qext});
    end
    assign tasma = (qext >= 9'd128);
    assign q_out = q_signed[7:0];
endmodule
