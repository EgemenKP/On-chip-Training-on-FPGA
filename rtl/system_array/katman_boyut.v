// =============================================================================
//  katman_boyut.v — l. katmanın (1..LMAX) yapılandırması ve ondan türeyen boyutlar (saatsiz)
// -----------------------------------------------------------------------------
//  ho, wo   : FP çıkış haritası = (h + 2p - 3) / s + 1
//  nbp      : BP'de PE satırı başına geçiş sayısı (D51): s1'de h, s2'de ceil((h + p) / 2)
//  karo_*   : 16'lık karo sayısı, ceil(n / 16)
//  stride 1 ya da 2 (s2 = 1); çekirdek 3x3.
//  Yazan: Claude, 24.12.2026
// =============================================================================
`timescale 1ns/1ps

module katman_boyut #(
    parameter LMAX = 15
) (
    input  wire [3:0]          l,
    input  wire [LMAX*16-1:0]  cfg_cin, cfg_cout,
    input  wire [LMAX*8-1:0]   cfg_h, cfg_w, cfg_s, cfg_p,
    output wire [15:0]         cin, cout,
    output wire [7:0]          h, w, p,
    output wire                s2,
    output wire [7:0]          ho, wo, nbp,
    output wire [11:0]         karo_cin, karo_cout, karo_h, karo_ho, karo_nbp
);

    wire [3:0] i = l - 4'd1;
    assign cin  = cfg_cin [16*i +: 16];
    assign cout = cfg_cout[16*i +: 16];
    assign h    = cfg_h[8*i +: 8];
    assign w    = cfg_w[8*i +: 8];
    assign p    = cfg_p[8*i +: 8];
    assign s2   = (cfg_s[8*i +: 8] == 8'd2);

    function [7:0] cikis_boyu(input [7:0] n, input [7:0] dolgu, input stride2);
        reg [9:0] m;
        begin
            m = n + 2*dolgu - 10'd3;
            cikis_boyu = (stride2 ? m >> 1 : m) + 10'd1;
        end
    endfunction

    function [11:0] karo(input [15:0] n);
        karo = (n + 17'd15) >> 4;
    endfunction

    wire [9:0] h_p = h + p + 10'd1;

    assign ho  = cikis_boyu(h, p, s2);
    assign wo  = cikis_boyu(w, p, s2);
    assign nbp = s2 ? h_p[8:1] : h;

    assign karo_cin  = karo(cin);
    assign karo_cout = karo(cout);
    assign karo_h    = karo(h);
    assign karo_ho   = karo(ho);
    assign karo_nbp  = karo(nbp);

endmodule
