// =============================================================================
//  sistem_dizi.v — 16x16 dizili tam sistem (Shao Fig. 8; D93)
// -----------------------------------------------------------------------------
//    Master Controller                         : master_controller_dizi
//    PE dizisi, Psum FIFO, ön-getirme, SRU'lar : dizi_motoru
//    Input / Output Buffer                     : veri_tamponu (tek bellek, iki yüz; D80)
//    Weight Buffer                             : agirlik_tamponu
//    Function Engine                           : fe_top'un CLU yolu ve wu_unit. ReLU motorun yazma yolunda (D83).
//
//  Bu modülün kendi mantığı komut yürütücüdür: FSM'in komutunu ilgili bloğa yaptırır, bitince kom_bitti verir.
//    İŞ_BAŞLA, DİZİ : motor
//    ÖLÇEK          : motorun G'si işin yazdığı bölgenin G register'ına (FP AKT[l], BP HATA[l-1], WG GRAD[l])
//    CLU            : AKT[L]'nin b. kelimesi -> GMS -> CLU -> HATA[L]'nin b. kelimesi (l = 0)
//    WU             : 16 bankadan birer ağırlık kelimesi, 9 GRAD kelimesi (GMS'ten) -> w - g -> aynı 16 kelime
//    SA, BİTTİ      : yalnız kom_bitti
//  Tamponların dış portları dis_aktif = 1 iken geçerlidir (yükleme ve sonuç okuma).
//  Golden: dizi_sistem_golden.py
//  Yazan: Claude, 04.11.2026, 24.12.2026
// =============================================================================
`timescale 1ns/1ps

module sistem_dizi #(
    parameter NB   = 16,
    parameter AW   = 13,                               // bank başına 2^AW kelime (D103)
    parameter LMAX = 15,
    parameter BMAX = 256
) (
    input  wire                     clk,
    input  wire                     rst,
    input  wire                     basla,             // meşgulken yok sayılır
    output wire                     bitti,
    output wire                     mesgul,
    // yapılandırma
    input  wire [3:0]               cfg_L,
    input  wire [15:0]              cfg_batch,
    input  wire [3:0]               cfg_m_u,
    input  wire [7:0]               cfg_s_a0,
    input  wire [LMAX*16-1:0]       cfg_cin, cfg_cout,
    input  wire [LMAX*8-1:0]        cfg_h, cfg_w, cfg_s, cfg_p, cfg_relu, cfg_sw,
    input  wire [(LMAX+1)*AW-1:0]   taban_akt, taban_hata, taban_grad, taban_agr,
    input  wire [BMAX*4-1:0]        cfg_etiket,
    // izleme
    output reg  [(LMAX+1)*6-1:0]    G_akt, G_hata, G_grad,
    output wire                     ps_tasma, ps_eksik,
    // tamponların dış portları
    input  wire                     dis_aktif,
    input  wire [NB*AW-1:0]         dis_v_oku_adr,
    output wire [NB*134-1:0]        dis_v_oku_veri,
    input  wire [NB-1:0]            dis_v_yaz_en,
    input  wire [NB*AW-1:0]         dis_v_yaz_adr,
    input  wire [NB*134-1:0]        dis_v_yaz_veri,
    input  wire [NB*AW-1:0]         dis_a_oku_adr,
    output wire [NB*72-1:0]         dis_a_oku_veri,
    input  wire [NB-1:0]            dis_a_yaz_en,
    input  wire [NB*AW-1:0]         dis_a_yaz_adr,
    input  wire [NB*72-1:0]         dis_a_yaz_veri
);

    // ---- FSM ----
    localparam KAW = 16;
    localparam OP_DIZI = 4'd1, OP_OLCEK = 4'd2, OP_CLU = 4'd5, OP_WU = 4'd6, OP_IS_BASLA = 4'd8;
    localparam FP = 2'd0, BP = 2'd1;

    wire              kom_gecerli;
    reg               kom_bitti = 1'b0;
    wire [10*KAW-1:0] kom;
    wire [5:0]        G_motor;
    master_controller_dizi #(.AW(KAW), .LMAX(LMAX)) u_fsm (
        .clk(clk), .rst(rst), .basla(basla), .cfg_L(cfg_L), .cfg_batch(cfg_batch), .cfg_m_u(cfg_m_u),
        .cfg_s_a0(cfg_s_a0), .cfg_cin(cfg_cin), .cfg_cout(cfg_cout), .cfg_h(cfg_h), .cfg_w(cfg_w), .cfg_s(cfg_s),
        .cfg_p(cfg_p), .cfg_sw(cfg_sw), .maks_G(G_motor), .kom_bitti(kom_bitti),
        .kom_gecerli(kom_gecerli), .kom(kom), .mesgul(mesgul), .bitti(bitti));

    wire [3:0]  k_op  = kom[KAW*0 +: 4];
    wire [1:0]  k_faz = kom[KAW*1 +: 2];
    wire [3:0]  k_l   = kom[KAW*2 +: 4];
    wire [7:0]  k_b   = kom[KAW*3 +: 8];
    wire [7:0]  k_x   = kom[KAW*4 +: 8];
    wire [15:0] k_y   = kom[KAW*5 +: 16];
    wire [7:0]  k_z   = kom[KAW*6 +: 8];
    wire        k_ilk = kom[KAW*7];
    wire        k_son = kom[KAW*8];

    // ---- Tamponlar: dış port, motor ya da yürütücü ----
    wire              m_mesgul;
    wire [NB*AW-1:0]  m_v_oku_adr, m_v_yaz_adr, m_a_oku_adr;
    wire [NB-1:0]     m_v_yaz_en;
    wire [NB*134-1:0] m_v_yaz_veri, v_veri;
    wire [NB*72-1:0]  a_veri;
    wire [AW-1:0]     y_v_oku_adr, y_v_yaz_adr, y_a_adr;        // yürütücü bütün bankalara aynı adresi verir
    wire              y_v_yaz_en;                               // yalnız bank 0
    wire [79:0]       y_v_yaz_veri;
    wire [NB-1:0]     y_a_yaz_en;
    wire [NB*72-1:0]  y_a_yaz_veri;

    veri_tamponu #(.NB(NB), .AW(AW)) u_vt (
        .clk(clk), .oku_veri(v_veri),
        .oku_adr (dis_aktif ? dis_v_oku_adr  : m_mesgul ? m_v_oku_adr  : {NB{y_v_oku_adr}}),
        .yaz_en  (dis_aktif ? dis_v_yaz_en   : m_mesgul ? m_v_yaz_en   : {{NB-1{1'b0}}, y_v_yaz_en}),
        .yaz_adr (dis_aktif ? dis_v_yaz_adr  : m_mesgul ? m_v_yaz_adr  : {NB{y_v_yaz_adr}}),
        .yaz_veri(dis_aktif ? dis_v_yaz_veri : m_mesgul ? m_v_yaz_veri : {NB{54'd0, y_v_yaz_veri}}));
    agirlik_tamponu #(.NB(NB), .AW(AW)) u_at (
        .clk(clk), .oku_veri(a_veri),
        .oku_adr (dis_aktif ? dis_a_oku_adr  : m_mesgul ? m_a_oku_adr : {NB{y_a_adr}}),
        .yaz_en  (dis_aktif ? dis_a_yaz_en   : y_a_yaz_en),
        .yaz_adr (dis_aktif ? dis_a_yaz_adr  : {NB{y_a_adr}}),
        .yaz_veri(dis_aktif ? dis_a_yaz_veri : y_a_yaz_veri));
    assign dis_v_oku_veri = v_veri;
    assign dis_a_oku_veri = a_veri;

    // ---- Dizi motoru ----
    reg               m_is_basla = 1'b0, m_basla = 1'b0;
    wire              m_bitti;
    wire [NB*128-1:0] gms;                                      // motor boşken yürütücünün okuduğu kelimeler
    dizi_motoru #(.NB(NB), .AW(AW), .LMAX(LMAX)) u_motor (
        .clk(clk), .rst(rst), .is_basla(m_is_basla), .hedef_in(k_x[2:0]), .basla(m_basla), .faz(k_faz),
        .l(k_l), .b(k_b), .k0(k_x), .k1(k_y), .z(k_z), .ilk(k_ilk), .son(k_son), .bitti(m_bitti),
        .mesgul(m_mesgul), .G_out(G_motor), .ps_tasma(ps_tasma), .ps_eksik(ps_eksik), .ps_bos(),
        .cfg_cin(cfg_cin), .cfg_cout(cfg_cout), .cfg_h(cfg_h), .cfg_w(cfg_w), .cfg_s(cfg_s), .cfg_p(cfg_p),
        .cfg_relu(cfg_relu), .taban_akt(taban_akt), .taban_hata(taban_hata), .taban_grad(taban_grad),
        .taban_agr(taban_agr), .G_akt(G_akt), .G_hata(G_hata),
        .v_oku_adr(m_v_oku_adr), .v_oku_veri(v_veri), .v_yaz_en(m_v_yaz_en), .v_yaz_adr(m_v_yaz_adr),
        .v_yaz_veri(m_v_yaz_veri), .a_oku_adr(m_a_oku_adr), .a_oku_veri(a_veri),
        .sis_G((k_op == OP_WU) ? G_grad[6*k_l +: 6] : G_akt[6*cfg_L +: 6]), .gms_flat(gms));

    // ---- Yürütücü ----
    localparam Y_BOS = 4'd0, Y_DIZI = 4'd1, Y_CLU_OKU = 4'd2, Y_CLU_AL = 4'd3, Y_CLU_BEKLE = 4'd4,
               Y_WU = 4'd5, Y_WU_YAZ = 4'd6, Y_BITTI = 4'd7, Y_BEKLE = 4'd8;
    reg [3:0] durum = Y_BOS;
    reg [3:0] wq;                                               // WU: okunan GRAD kelimesi

    wire [15:0] cin, cout;
    wire [11:0] karo_cin;
    katman_boyut #(.LMAX(LMAX)) u_kb (
        .l(k_l), .cfg_cin(cfg_cin), .cfg_cout(cfg_cout), .cfg_h(cfg_h), .cfg_w(cfg_w), .cfg_s(cfg_s), .cfg_p(cfg_p),
        .cin(cin), .cout(cout), .h(), .w(), .p(), .s2(), .ho(), .wo(), .nbp(),
        .karo_cin(karo_cin), .karo_cout(), .karo_h(), .karo_ho(), .karo_nbp());

    // ---- CLU ----
    reg         clu_basla = 1'b0;
    reg  [79:0] clu_a;
    wire        clu_bitti;
    fe_top #(.N(16), .CLU_BEKLEME(77)) u_fe (
        .clk(clk), .rst(rst), .mod(2'd0), .veri_flat(128'd0), .maske_flat(128'd0), .w_flat(128'd0), .cikis_flat(),
        .clu_basla(clu_basla), .clu_a_flat(clu_a), .clu_sa(k_x), .clu_y_onehot(10'd1 << cfg_etiket[4*k_b +: 4]),
        .clu_e_flat(y_v_yaz_veri), .clu_bitti(clu_bitti), .clu_mesgul());

    // ---- WU: çekirdek elemanı q başına 16 çıkış kanalı ----
    reg  [NB*72-1:0] wu_w;
    genvar q, j;
    generate
        for (q = 0; q < 9; q = q + 1) begin : wu
            reg  [127:0] g;
            wire [127:0] w, w_yeni;
            always @(posedge clk) if (durum == Y_WU && wq == q + 1) g <= gms[128*k_y[3:0] +: 128];
            wu_unit #(.N(16)) u_wu (.w_flat(w), .g_flat(g), .w_yeni_flat(w_yeni));
            for (j = 0; j < NB; j = j + 1) begin : kanal
                assign w[8*j +: 8]                    = wu_w[72*j + 8*q +: 8];
                assign y_a_yaz_veri[72*j + 8*q +: 8] = w_yeni[8*j +: 8];
            end
        end
        for (j = 0; j < NB; j = j + 1) begin : wu_yaz
            assign y_a_yaz_en[j] = (durum == Y_WU_YAZ) && (16*k_x + j < cout);
        end
    endgenerate

    // Adresler (D81, D82): AKT[L] ve HATA[L] 1x1 haritalı tek karodur
    assign y_v_oku_adr = (k_op == OP_WU) ? taban_grad[AW*k_l +: AW] + (k_x * karo_cin + (k_y >> 4)) * 9 + wq
                                         : taban_akt[AW*cfg_L +: AW] + k_b;
    assign y_v_yaz_adr = taban_hata[AW*cfg_L +: AW] + k_b;
    assign y_v_yaz_en  = (durum == Y_CLU_BEKLE) && clu_bitti;
    assign y_a_adr     = taban_agr[AW*k_l +: AW] + k_x * cin + k_y;

    always @(posedge clk) begin
        kom_bitti  <= 1'b0;
        m_is_basla <= 1'b0;
        m_basla    <= 1'b0;
        clu_basla  <= 1'b0;
        if (basla && !mesgul) begin G_akt <= 0; G_hata <= 0; G_grad <= 0; end
        case (durum)
            Y_BOS: if (kom_gecerli) begin
                wq <= 0;
                case (k_op)
                    OP_IS_BASLA: begin m_is_basla <= 1'b1; durum <= Y_BITTI; end
                    OP_DIZI:     begin m_basla    <= 1'b1; durum <= Y_DIZI;  end
                    OP_CLU:      durum <= Y_CLU_OKU;
                    OP_WU:       durum <= Y_WU;
                    OP_OLCEK: begin
                        case (k_faz)
                            FP:      G_akt [6*k_l     +: 6] <= G_motor;
                            BP:      G_hata[6*(k_l-1) +: 6] <= G_motor;
                            default: G_grad[6*k_l     +: 6] <= G_motor;
                        endcase
                        durum <= Y_BITTI;
                    end
                    default:     durum <= Y_BITTI;              // SA, BİTTİ
                endcase
            end
            Y_DIZI:      if (m_bitti) durum <= Y_BITTI;
            Y_CLU_OKU:   durum <= Y_CLU_AL;
            Y_CLU_AL:    begin clu_a <= gms[79:0]; clu_basla <= 1'b1; durum <= Y_CLU_BEKLE; end
            Y_CLU_BEKLE: if (clu_bitti) durum <= Y_BITTI;
            Y_WU: begin                                         // wq okunurken wq - 1 yakalanır
                if (wq == 1) wu_w <= a_veri;
                wq <= wq + 1;
                if (wq == 9) durum <= Y_WU_YAZ;
            end
            Y_WU_YAZ:    durum <= Y_BITTI;
            Y_BITTI:     begin kom_bitti <= 1'b1; durum <= Y_BEKLE; end
            default:     durum <= Y_BOS;                        // Y_BEKLE: FSM kom_gecerli'yi indiriyor
        endcase
        if (rst) begin durum <= Y_BOS; G_akt <= 0; G_hata <= 0; G_grad <= 0; end
    end

endmodule
