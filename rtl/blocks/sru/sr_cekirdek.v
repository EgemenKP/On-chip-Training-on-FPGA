// =============================================================================
//  sr_cekirdek.v — Shao Alg. 1 (s. 256): isaret-buyukluk sozde-stokastik yuvarlama
// -----------------------------------------------------------------------------
//  q_out = isaret * (mag >> bp), atilan bp bite gore +1 ya da +0. Atilan bitler ikiye bolunur
//  (bp tekse en alt bit dusurulur, SRU-a2); ust yari alt yaridan buyukse yukari yuvarlanir.
//    F        : en buyuk bp. LMS'te B - hedef: hedef 7 ise 25, hedef 1'e inebiliyorsa 31; GMS'te 15.
//    ALT_NITI : alt yarinin genisligi. 1 = h bit (NITI, D109), 0 = h + 1 bit (Shao'nun yazimi, D24)
//    rtn      : 1 = en yakina yuvarla ve +-127'ye doyur (a/e'nin LMS'i, D109); 0 = Alg. 1, doyma yok (D59)
//  tasma: yuvarlanan buyukluk 127'yi asti.
//  Yazan: Claude, 24.12.2026
// =============================================================================
`timescale 1ns/1ps

module sr_cekirdek #(
    parameter W        = 32,
    parameter F        = 31,
    parameter ALT_NITI = 0
) (
    input  wire         isaret,
    input  wire [W-1:0] mag,
    input  wire [4:0]   bp,
    input  wire         rtn,
    output wire [7:0]   q_out,
    output wire         tasma
);

    localparam H = F / 2;                                       // yarilarin en buyuk genisligi

    // Atilan bitler `kesir`de sola dayali durur; ust yari bp'den bagimsiz olarak hep en ustten baslar.
    wire [W+F-1:0] kaymis  = {mag, {F{1'b0}}} >> bp;
    wire [7:0]     q       = kaymis[F +: 8];
    wire [F-1:0]   kesir   = kaymis[F-1:0];

    wire [3:0]     h       = bp[4:1];                           // yarinin genisligi: floor(bp / 2)
    wire [F-1:0]   kesir_h = kesir << h;
    wire [H-1:0]   ust     = kesir[F-1 -: H] & ~({H{1'b1}} >> h);
    wire [H-1:0]   alt     = kesir_h[F-1 -: H];

    // Shao'nun h + 1 bitlik alt yarisi ust yarinin son bitini de icerir: o bit 1 ise alt her zaman daha buyuk.
    wire           ust_tek = |(ust & ({1'b1, {H-1{1'b0}}} >> (h - 4'd1)));
    wire           sr_arti = (ust > alt) && (ALT_NITI != 0 || !ust_tek);

    wire           arti    = rtn ? kesir[F-1] : sr_arti;
    assign         tasma   = q[7] | (&q[6:0] & arti);

    wire           doy     = rtn & tasma;
    wire [7:0]     q_son   = doy ? 8'd127 : q;
    assign         q_out   = (q_son ^ {8{isaret}}) + {7'd0, isaret ^ (arti & ~doy)};   // isaret ? -(q+arti) : q+arti

endmodule
