// =============================================================================
//  pe_dizi.v — Shao Fig. 8'in 16x16 PE dizisi ve Psum FIFO'ları
// -----------------------------------------------------------------------------
//  III-D (s. 258): "each row shares the same input and each column shares the same weight". Bütün PE'ler
//  aynı çevrimde, aynı kontrolle çalışır. WG'de satır = giriş kanalı, sütun = çıkış kanalı; hata, ağırlıkla
//  aynı sütun hattından (alt 24 bit) gelir (D73).
//
//  Psum FIFO kaydı PE'nin 128 bitlik çıkışıdır (4 şerit). BP s2'nin B şeritleri (1, 3) kaydı A şeritlerinden
//  bir çevrim sonra alır (D66). FIFO'lar tek psum_bellek'te durur (D111).
//
//  rst        : WG akümülatörlerini sıfırlar          mod     : bkz. pe_birlesik.v
//  ps_temizle : FIFO'ları boşaltır                    ps_yaz  : çıkışları FIFO'ya yazar
//  ps_oku     : FIFO başını çıkarır                   ps_sec  : A şeritlerine FIFO başını verir (0: 0)
//  ps_tasma, ps_eksik : FIFO kullanım hatası (yapışkan, hep 0 kalmalı)
//  a_flat     : PE (r, c)'nin SRU'ya giden 32 biti [32*(r*C + c) +: 32]. Seçim PE'nin yanında yapılır ki
//               motora PE başına 448 yerine 32 tel gitsin (D112). a_sec:
//                 0     PE çıkışı, şerit 0 (FP / BP s1)
//                 1..3  iç satır a_sec-1'in son akümülatörü (WG, mod 7 ile birlikte)
//                 4..7  FIFO başının a_sec-4. şeridi (BP s2)
//  Yazan: Claude, 04.11.2026, 24.12.2026
// =============================================================================
`timescale 1ns/1ps

module pe_dizi #(
    parameter R           = 16,
    parameter C           = 16,
    parameter PS_DERINLIK = 64,
    parameter PS_AW       = 6
) (
    input  wire                 clk,
    input  wire                 rst,
    input  wire [2:0]           mod,
    input  wire [R*24-1:0]      satir_akis1_flat,
    input  wire [R*24-1:0]      satir_akis2_flat,
    input  wire [C*72-1:0]      sutun_w_flat,
    input  wire                 ps_temizle,
    input  wire                 ps_yaz,
    input  wire                 ps_oku,
    input  wire                 ps_sec,
    output wire                 ps_tasma,
    output wire                 ps_eksik,
    output wire                 ps_bos,
    input  wire [2:0]           a_sec,
    output wire [R*C*32-1:0]    a_flat
);

    localparam WG_S1 = 3'd4;

    wire [R*C*128-1:0] cikis_flat, bas_flat;
    wire               tasma, gecersiz;
    psum_bellek #(.R(R), .C(C), .DERINLIK(PS_DERINLIK), .AW(PS_AW)) u_ps (
        .clk(clk), .rst(ps_temizle), .yaz(ps_yaz), .oku(ps_oku), .sec(ps_sec),
        .yaz_flat(cikis_flat), .bas_flat(bas_flat), .bos(ps_bos),
        .tasma(tasma), .eksik(ps_eksik), .gecersiz(gecersiz));
    assign ps_tasma = tasma | gecersiz;

    wire kayit_cikti = ps_oku && !ps_bos && !ps_temizle;

    genvar r, c;
    generate
        for (r = 0; r < R; r = r + 1) begin : satir
            for (c = 0; c < C; c = c + 1) begin : sutun
                localparam I = r*C + c;

                wire [127:0] cikis;
                wire [287:0] g;
                wire [127:0] bas = bas_flat[128*I +: 128];

                reg [31:0] b0 = 32'd0, b1 = 32'd0;                 // B şeritlerinin bir çevrimlik gecikmesi
                always @(posedge clk) begin
                    b0 <= kayit_cikti ? bas[32 +: 32] : 32'd0;
                    b1 <= kayit_cikti ? bas[96 +: 32] : 32'd0;
                end

                wire [23:0] sutun_e = sutun_w_flat[72*c +: 24];
                pe_birlesik u_pe (
                    .clk(clk), .rst(rst), .mod(mod),
                    .w_flat(sutun_w_flat[72*c +: 72]),
                    .akis1(satir_akis1_flat[24*r +: 24]),
                    .akis2((mod == WG_S1) ? sutun_e : satir_akis2_flat[24*r +: 24]),
                    .akis3(sutun_e),
                    .ps_sec(ps_sec), .ps_flat({b1, bas[64 +: 32], b0, bas[0 +: 32]}),
                    .cikis_flat(cikis), .g_flat(g));

                assign cikis_flat[128*I +: 128] = cikis;

                wire [255:0] aday = {bas, g[32*8 +: 32], g[32*5 +: 32], g[32*2 +: 32], cikis[31:0]};
                assign a_flat[32*I +: 32] = aday[32*a_sec +: 32];
            end
        end
    endgenerate

endmodule
