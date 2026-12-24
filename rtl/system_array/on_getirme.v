// =============================================================================
//  on_getirme.v — Giriş ve ağırlık ön-getirme (Shao Fig. 8, Input/Weight Prefetch Module)
// -----------------------------------------------------------------------------
//  Shao III-A: ön-getirme "arranges the input data in an appropriate manner according to the computation
//  patterns". Bir DİZİ komutunda (D85) sırayla:
//    AGR   : sütunların ağırlıkları. FP'de 16 banktan tek okuma; BP'de kanal k1'in bankından 16 okuma.
//    SATIR : FP / BP'de k1 kanalının bütün haritası, WG'de 3 aktivasyon satırı (16 giriş kanalı birden).
//    HATA  : yalnız WG: hata satırı (16 çıkış kanalı birden).
//    AKIŞ  : T çevrim boyunca PE satırlarının ve sütunlarının girişleri; dolgu, çift / tek ayırma (Fig. 3b, 5b)
//            ve BP s2'nin sıfır eklemesi (Fig. 4b) burada yapılır.
//  Veri tamponundan okunan her kelime GMS'ten geçer (Fig. 6, D78). Sistemde tek GMS takımı vardır (D100): okuma
//  ön-getirmenin değilse kelime dis_G ile ölçeklenip gms_flat'tan dışarı verilir.
//
//  Komut girişleri basla'dan akışın sonuna kadar sabit kalmalı.
//  Adres (D81): taban + ((b * n_karo + karo) * ceil(H / 16) + satır / 16) * W + x;  bank = satır mod 16.
//  Sınır: W <= WMAX (D97).  Golden izi: dizi_sistem_golden.py -> onget_izi.txt
//  Yazan: Claude, 04.11.2026, 24.12.2026
// =============================================================================
`timescale 1ns/1ps

module on_getirme #(
    parameter NB   = 16,
    parameter AW   = 13,
    parameter LMAX = 15,
    parameter WMAX = 32
) (
    input  wire                     clk,
    input  wire                     rst,
    // komut
    input  wire                     basla,
    input  wire [1:0]               faz,
    input  wire [3:0]               l,
    input  wire [7:0]               b, k0, z,
    input  wire [15:0]              k1,               // FP / BP: kanal, WG: o-karo
    // yapılandırma
    input  wire [LMAX*16-1:0]       cfg_cin, cfg_cout,
    input  wire [LMAX*8-1:0]        cfg_h, cfg_w, cfg_s, cfg_p,
    input  wire [(LMAX+1)*AW-1:0]   taban_akt, taban_hata, taban_agr,
    input  wire [(LMAX+1)*6-1:0]    G_akt, G_hata,
    // tamponlar: veri, adresten bir çevrim sonra
    output reg  [NB*AW-1:0]         v_oku_adr,
    input  wire [NB*134-1:0]        v_oku_veri,
    output wire [NB*AW-1:0]         a_oku_adr,
    input  wire [NB*72-1:0]         a_oku_veri,
    input  wire [5:0]               dis_G,
    output wire [NB*128-1:0]        gms_flat,
    // dizi
    output reg  [4:0]               nr, nc,           // etkin PE satırı / sütunu
    output reg  [NB*24-1:0]         satir_akis1_flat, satir_akis2_flat,
    output reg  [NB*72-1:0]         sutun_w_flat,
    output wire                     akis,
    output reg  [7:0]               t,
    output reg  [7:0]               T,
    output wire                     mesgul
);

    localparam FP = 2'd0, BP = 2'd1, WG = 2'd2;
    localparam D_BOS = 3'd0, D_AGR = 3'd1, D_SATIR = 3'd2, D_HATA = 3'd3, D_BEKLE = 3'd4, D_AKIS = 3'd5;

    reg [2:0] durum = D_BOS;
    assign akis   = (durum == D_AKIS);
    assign mesgul = (durum != D_BOS);

    wire wg = (faz == WG);
    wire bp = (faz == BP);

    // ---- Komutun sabitleri: basla'da bir kez hesaplanır (D95, D96) ----
    wire [15:0] k_cin, k_cout;
    wire [7:0]  k_h, k_w, k_p, k_ho, k_wo, k_nbp;
    wire        k_s2;
    wire [11:0] karo_cin, karo_cout, karo_h, karo_ho;
    katman_boyut #(.LMAX(LMAX)) u_kb (
        .l(l), .cfg_cin(cfg_cin), .cfg_cout(cfg_cout), .cfg_h(cfg_h), .cfg_w(cfg_w), .cfg_s(cfg_s), .cfg_p(cfg_p),
        .cin(k_cin), .cout(k_cout), .h(k_h), .w(k_w), .p(k_p), .s2(k_s2), .ho(k_ho), .wo(k_wo), .nbp(k_nbp),
        .karo_cin(karo_cin), .karo_cout(karo_cout), .karo_h(karo_h), .karo_ho(karo_ho), .karo_nbp());

    function [4:0] en_cok16(input [11:0] n);
        en_cok16 = (n > 12'd16) ? 5'd16 : n[4:0];
    endfunction

    wire [11:0] k_w2p     = k_w + 2*k_p;
    wire [11:0] k_T_ileri = k_s2 ? ((k_w2p + 1) >> 1) + 1 : k_w2p;              // FP, WG
    wire [11:0] k_T_geri  = k_s2 ? k_wo + 2 : k_wo + 4 - 2*k_p;                 // BP

    wire [AW-1:0] k_akt_adr  = taban_akt[AW*(l-1) +: AW]
                             + (b * karo_cin + (wg ? k0 : k1 >> 4)) * karo_h * k_w;
    wire [AW-1:0] k_hata_adr = taban_hata[AW*l +: AW]
                             + ((b * karo_cout + (wg ? k1 : k1 >> 4)) * karo_ho + (wg ? z >> 4 : 0)) * k_wo;

    // Penceredeki ilk harita satırı (dolgu yüzünden negatif olabilir)
    reg signed [12:0] k_ilk_satir;
    always @* begin
        case ({faz, k_s2})
            {FP, 1'b0}: k_ilk_satir = 16*z - k_p;
            {FP, 1'b1}: k_ilk_satir = 32*z - k_p;
            {BP, 1'b0}: k_ilk_satir = 16*z + k_p - 2;
            {BP, 1'b1}: k_ilk_satir = 16*z - 1;
            {WG, 1'b0}: k_ilk_satir = z - k_p;
            default:    k_ilk_satir = 2*z - k_p;                                // WG s2
        endcase
    end

    reg                 s2;
    reg [7:0]           harita_h, harita_w, hata_w;   // SATIR'da okunan harita; WG'nin hata satırı
    reg [7:0]           sutun_kay;                    // akışın 0. çevrimindeki sütun = -sutun_kay
    reg signed [12:0]   ilk_satir;
    reg [AW-1:0]        agr_adr, hata_adr;
    reg [AW-1:0]        akt_pay [0:2];                // WG: aktivasyon satırı q'nun (satır / 16) * W payı
    always @(posedge clk) if (basla && !mesgul) begin : komut_al
        integer q;
        reg signed [12:0] aq;
        s2        <= k_s2;
        harita_h  <= bp ? k_ho : k_h;
        harita_w  <= bp ? k_wo : k_w;
        hata_w    <= k_wo;
        T         <= bp ? k_T_geri : k_T_ileri;
        sutun_kay <= !bp ? k_p : k_s2 ? 8'd1 : 8'd2 - k_p;
        ilk_satir <= k_ilk_satir;
        nr        <= en_cok16(wg ? k_cin - 16*k0 : (bp ? k_nbp : k_ho) - 16*z);
        nc        <= en_cok16(bp ? k_cin - 16*k0 : k_cout - 16*(wg ? k1 : k0));
        hata_adr  <= k_hata_adr;
        agr_adr   <= taban_agr[AW*l +: AW] + (bp ? (k1 >> 4) * k_cin + 16*k0 : k0 * k_cin + k1);
        for (q = 0; q < 3; q = q + 1) begin
            aq = k_ilk_satir + q;
            akt_pay[q] <= aq[11:4] * k_w;
        end
    end

    // ---- Okuma sırası ----
    reg [7:0]    x, tur;                              // sütun; 16'lık satır grubu (AGR'de okuma sırası)
    reg [AW-1:0] adr;
    reg          yak_agr = 1'b0, yak_satir = 1'b0, yak_hata = 1'b0;   // bu çevrim gelen veri hangi okumanın
    reg [7:0]    yak_x, yak_tur;

    wire x_son   = (x + 1 >= ((durum == D_HATA) ? hata_w : harita_w));
    wire tur_son = wg || (16*(tur + 1) >= harita_h);

    always @(posedge clk) begin
        yak_agr   <= (durum == D_AGR);
        yak_satir <= (durum == D_SATIR);
        yak_hata  <= (durum == D_HATA);
        yak_x     <= x;
        yak_tur   <= tur;
        case (durum)
            D_BOS: if (basla) begin
                x <= 0; tur <= 0; t <= 0;
                adr   <= bp ? k_hata_adr : k_akt_adr;
                durum <= wg ? D_SATIR : D_AGR;
            end
            D_AGR: begin
                tur <= tur + 1;
                if (!bp || tur == NB-1) begin tur <= 0; durum <= D_SATIR; end
            end
            D_SATIR, D_HATA: begin
                adr <= adr + 1;
                x   <= x + 1;
                if (x_son) begin
                    x   <= 0;
                    tur <= tur + 1;
                    if (tur_son) begin tur <= 0; durum <= D_BEKLE; end
                end
            end
            D_BEKLE: begin                            // son kelime bu çevrim yakalanıyor
                adr   <= hata_adr;
                durum <= (wg && yak_satir) ? D_HATA : D_AKIS;
            end
            D_AKIS: begin
                t <= t + 1;
                if (t + 1 >= T) durum <= D_BOS;
            end
            default: durum <= D_BOS;
        endcase
        if (rst) durum <= D_BOS;
    end

    // Pencere: FP s2'de 16 PE satırı 2*15 + 3 = 33 harita satırına yayılır.
    localparam LP = 33;
    wire signed [12:0] satir [0:LP-1];
    reg  [LP-1:0]      satir_gec;                     // satır haritanın içinde

    assign a_oku_adr = {NB{agr_adr + tur}};
    always @* begin : okuma_adresi
        integer q;
        v_oku_adr = {NB{adr}};
        if (wg && durum == D_SATIR)
            for (q = 0; q < 3; q = q + 1) v_oku_adr[AW*satir[q][3:0] +: AW] = adr + akt_pay[q];
    end

    // ---- GMS ----
    wire [5:0] G = (yak_hata || (yak_satir && bp)) ? G_hata[6*l +: 6] :
                   yak_satir                       ? G_akt[6*(l-1) +: 6] : dis_G;
    genvar k;
    generate
        for (k = 0; k < NB; k = k + 1) begin : gms
            gms_group16 #(.ALT_NITI(1)) u_gms (
                .lms_in_flat(v_oku_veri[134*k +: 128]), .l_in(v_oku_veri[134*k + 128 +: 6]), .G(G),
                .group_out_flat(gms_flat[128*k +: 128]), .tasma_flat());
        end
    endgenerate

    // ---- Ağırlıklar ----
    // BP s1: 180 derece dönmüş çekirdek. BP s2: her satır [w2, w0, w1] (Fig. 4b).
    function [71:0] bp_agirligi(input [71:0] a, input stride2);
        integer i;
        for (i = 0; i < 9; i = i + 1)
            bp_agirligi[8*i +: 8] = stride2 ? a[8*(3*(i/3) + (i+2)%3) +: 8] : a[8*(8-i) +: 8];
    endfunction

    reg [71:0] agirlik [0:NB-1];
    always @(posedge clk) begin : agirlik_al
        integer j;
        if (basla && !mesgul)
            for (j = 0; j < NB; j = j + 1) agirlik[j] <= 72'd0;
        else if (yak_agr) begin
            if (bp) begin
                if (yak_tur < nc) agirlik[yak_tur[3:0]] <= bp_agirligi(a_oku_veri[72*k1[3:0] +: 72], s2);
            end else
                for (j = 0; j < NB; j = j + 1) if (j < nc) agirlik[j] <= a_oku_veri[72*j +: 72];
        end
    end

    // ---- Akışta okunan sütunlar: çift (ya da ayırma yoksa tek) akış ve tek akış ----
    wire               ayir    = s2 && !bp;
    wire signed [9:0]  sutun_1 = $signed({1'b0, ayir ? {t, 1'b0} : {1'b0, t}}) - $signed({1'b0, sutun_kay});
    wire signed [9:0]  sutun_2 = sutun_1 - 10'sd1;
    wire               gec_1   = akis && (sutun_1 >= 0) && (sutun_1 < $signed({1'b0, harita_w}));
    wire               gec_2   = akis && ayir && (sutun_2 >= 0) && (sutun_2 < $signed({1'b0, harita_w}));

    // ---- Satır tamponu: her pencere satırı ayrı küçük bellek (D97) ----
    // FP / BP: K. bellek k1 kanalının satir[K]'ı.  WG: aynı ilk üç satırın 16 kanalı ve hata satırı.
    wire [8*LP-1:0] pencere_1, pencere_2;
    wire [3*128-1:0] akt_1, akt_2;
    generate
        for (k = 0; k < LP; k = k + 1) begin : pencere
            assign satir[k] = ilk_satir + k;
            always @(posedge clk) satir_gec[k] <= (satir[k] >= 0) && (satir[k] < $signed({1'b0, harita_h}));

            reg [7:0] m [0:WMAX-1];
            always @(posedge clk)
                if (yak_satir && satir_gec[k] && satir[k][11:4] == yak_tur)
                    m[yak_x] <= gms_flat[128*satir[k][3:0] + 8*k1[3:0] +: 8];
            assign pencere_1[8*k +: 8] = (gec_1 && satir_gec[k]) ? m[sutun_1[7:0]] : 8'd0;
            assign pencere_2[8*k +: 8] = (gec_2 && satir_gec[k]) ? m[sutun_2[7:0]] : 8'd0;
        end
        for (k = 0; k < 3; k = k + 1) begin : akt
            reg [127:0] m [0:WMAX-1];
            always @(posedge clk) if (yak_satir) m[yak_x] <= gms_flat[128*satir[k][3:0] +: 128];
            assign akt_1[128*k +: 128] = (gec_1 && satir_gec[k]) ? m[sutun_1[7:0]] : 128'd0;
            assign akt_2[128*k +: 128] = (gec_2 && satir_gec[k]) ? m[sutun_2[7:0]] : 128'd0;
        end
    endgenerate

    reg [127:0] hata_m [0:WMAX-1];
    always @(posedge clk) if (yak_hata) hata_m[yak_x] <= gms_flat[128*z[3:0] +: 128];
    wire [127:0] hata = (akis && t < hata_w) ? hata_m[t] : 128'd0;

    // ---- Dizi girişleri ----
    function integer pencere_satiri(input integer i, input integer r);       // PE satırı i'nin iç satırı r
        pencere_satiri = (bp && s2) ? ((r == 2) ? i : i + 1) : s2 ? 2*i + r : i + r;
    endfunction

    always @* begin : dizi_girisleri
        integer i, j, r, n;
        satir_akis1_flat = 0;
        satir_akis2_flat = 0;
        for (i = 0; i < NB; i = i + 1) if (i < nr)
            for (r = 0; r < 3; r = r + 1) begin
                n = pencere_satiri(i, r);
                satir_akis1_flat[24*i + 8*r +: 8] = wg ? akt_1[128*r + 8*i +: 8] : pencere_1[8*n +: 8];
                satir_akis2_flat[24*i + 8*r +: 8] = wg ? akt_2[128*r + 8*i +: 8] : pencere_2[8*n +: 8];
            end
        for (j = 0; j < NB; j = j + 1)
            sutun_w_flat[72*j +: 72] = !wg ? agirlik[j] : (j < nc) ? {48'd0, {3{hata[8*j +: 8]}}} : 72'd0;
    end

endmodule
