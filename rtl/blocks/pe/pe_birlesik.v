// =============================================================================
//  pe_birlesik.v — Shao Fig. 2'nin PE'si: 9 MAC, altı hesap deseni (FP / BP / WG x stride 1 / 2)
// -----------------------------------------------------------------------------
//  Fig. 2'nin MAC portları ve buradaki karşılıkları (D69):
//    1 Weights/Errors     : FP/BP'de w[r][c]; WG'de c çevrim gecikmeli hata
//    2 Activations/Errors : akis1[r]; çift/tek ayırmalı modlarda (FP s2, WG s2) c = 0 çift, 1 tek, 2 gecikmeli çift
//    3 Psum FIFO          : zincir başları (FP / BP s1: r0c0; BP s2: r0 ve r1'in c0 ile c2'si)
//    4 soldaki MAC        : DSP zinciri (PCOUT -> PCIN); satırın ilk MAC'inde 0
//    5 kendi sonucu       : WG akümülatörü
//  3 / 4 / 5 seçimi DSP48E1'in Z seçicisinde yapılır (mac_dsp.v, D105).
//
//  mod : 0 FP s1, 1 FP s2, 2 BP s1, 3 BP s2, 4 WG s1, 5 WG s2,
//        6 bekle   (akümülatörler korunur),
//        7 boşalt  (D115: her satırın akümülatörleri DSP zinciriyle sağa kayar, m[r][2]'den okunur)
//  Modlar register'ları paylaşır: mod değişince 3 çevrim 0 giriş zinciri temizler.
//
//  rst        : yalnız WG'de akümülatörleri sıfırlar
//  w_flat     : w[i][j] = [8*(3i+j) +: 8]
//  akis1/2/3  : satır r'nin akışı [8r +: 8]; akis2 = tek akış (FP s2, WG s2) ya da hata (WG s1), akis3 = hata (WG s2)
//  ps_sec     : 0 ise A şeritleri (0, 2) kısmi toplam yerine 0 alır
//  ps_flat    : FP / BP s1: şerit 0; BP s2: {psB1, psA1, psB0, psA0}
//  cikis_flat : FP / BP s1: şerit 0; BP s2: 4 şerit. Kullanılmayan şeritler anlamsız (D104).
//  g_flat     : 9 MAC'in sonucu [32*(3r+c) +: 32]
//  Yazan: Claude, 03.11.2026, 24.12.2026
// =============================================================================
`timescale 1ns/1ps

module pe_birlesik (
    input  wire          clk,
    input  wire          rst,
    input  wire [2:0]    mod,
    input  wire [71:0]   w_flat,
    input  wire [23:0]   akis1,
    input  wire [23:0]   akis2,
    input  wire [23:0]   akis3,
    input  wire          ps_sec,
    input  wire [127:0]  ps_flat,
    output wire [127:0]  cikis_flat,
    output wire [287:0]  g_flat
);

    localparam FP_S1 = 3'd0, FP_S2 = 3'd1, BP_S1 = 3'd2, BP_S2 = 3'd3, WG_S1 = 3'd4, WG_S2 = 3'd5, BOSALT = 3'd7;
    localparam Z_SIFIR = 3'b000, Z_SOL = 3'b001, Z_KENDI = 3'b010, Z_PSUM = 3'b011;

    wire zincir   = (mod == FP_S1) || (mod == FP_S2) || (mod == BP_S1);
    wire bp2      = (mod == BP_S2);
    wire wg       = (mod == WG_S1) || (mod == WG_S2);
    wire cift_tek = (mod == FP_S2) || (mod == WG_S2);
    wire bosalt   = (mod == BOSALT);

    // ---- Gecikmeler: çift akış 1 çevrim ("mavi D"), hata 1 ve 2 çevrim ----
    wire [23:0] hata = (mod == WG_S2) ? akis3 : akis2;
    reg  [23:0] cift_d = 24'd0, hata_d1 = 24'd0, hata_d2 = 24'd0;
    always @(posedge clk) begin
        cift_d  <= cift_tek ? akis1 : 24'd0;
        hata_d1 <= wg       ? hata  : 24'd0;
        hata_d2 <= hata_d1;
    end

    // ---- 9 MAC ----
    wire [31:0] m  [0:8];
    wire [47:0] pc [0:8];

    genvar r, c;
    generate
        for (r = 0; r < 3; r = r + 1) begin : satir
            for (c = 0; c < 3; c = c + 1) begin : sutun
                localparam K = 3*r + c;
                localparam BP2_BASI = (r < 2) && (c != 1);           // BP s2'de Psum alan MAC'ler
                localparam A_SERIDI = (c == 0);

                wire [23:0] hata_c   = (c == 0) ? hata  : (c == 1) ? hata_d1 : hata_d2;
                wire [23:0] ayrik_c  = (c == 0) ? akis1 : (c == 1) ? akis2   : cift_d;
                wire [7:0]  p1       = (zincir || bp2) ? w_flat[8*K +: 8] : wg ? hata_c[8*r +: 8] : 8'd0;
                wire [7:0]  p2       = cift_tek ? ayrik_c[8*r +: 8] : akis1[8*r +: 8];
                wire [31:0] p3       = BP2_BASI ? ps_flat[32*(2*r + c/2) +: 32] : 32'd0;

                wire        psum_al  = (bp2 && BP2_BASI) || (zincir && K == 0);
                wire        soldan   = (c == 1) || (c == 2 && !bp2);
                wire [2:0]  z        = !(zincir || bp2 || bosalt)      ? Z_KENDI :
                                       psum_al && (ps_sec || !A_SERIDI) ? Z_PSUM  :
                                       soldan                           ? Z_SOL   : Z_SIFIR;
                mac_dsp u_mac (
                    .clk(clk), .rst(rst & wg), .weight(p1), .activation(p2), .c_in(p3),
                    .pcin((c == 0) ? 48'd0 : pc[(c == 0) ? 0 : K-1]), .zsel(z), .result(m[K]), .pcout(pc[K]));

                assign g_flat[32*K +: 32] = m[K];
            end
        end
    endgenerate

    // ---- Fig. 2'nin iki toplayıcısı ----
    //   FP / BP s1 : top2 = m02 + m12 + m22
    //   BP s2      : top1 = m01 + m21, top2 = m02 + m22; m11 ve m12 doğrudan çıkar
    wire [31:0] top1 = bp2 ? m[1] + m[7] : m[2] + m[5];
    wire [31:0] top2 = (bp2 ? m[2] : top1) + m[8];
    assign cikis_flat = {m[5], m[4], top2, bp2 ? top1 : top2};

endmodule
