// =============================================================================
//  dizi_motoru.v — 16x16 dizinin komut yürütücüsü (D91)
// -----------------------------------------------------------------------------
//  Bir DİZİ komutu (D85): ön-getirme -> pe_dizi -> (son = 1 ise) satır başına grup -> LMS -> ReLU -> tampon.
//  Komut girişleri basla'dan bitti'ye kadar sabit kalmalı.
//
//  Akış ve Psum (D66): akışın t. çevriminde verilen girişin sonucu t + 1. çevrimde görünür. İlk v0 sonuç geçersizdir
//  (zincir dolar): BP s2'de v0 = 1, diğerlerinde 2.
//    ilk = 0 : kısmi toplamlar akışın başından itibaren Psum FIFO'dan okunur
//    son = 0 : geçerli sonuçlar Psum FIFO'ya yazılır
//    son = 1 : FP / BP s1'de her çevrim satır başına bir grup doğrudan LMS'e gider
//              BP s2'de çevrim başına 4 grup çıkar; önce FIFO'ya yazılır, sonra M_BP2'de şerit şerit boşaltılır (D98)
//              WG'de akümülatörler M_WG'de 9 çevrimde DSP zincirinden okunur (D115)
//
//  Grup boru hattı:  P (seçilen grup, maske adresi) -> LMS -> B (int8 grup, l) -> ReLU / ReLU-geri -> tampon.
//  İŞ_BAŞLA (is_basla) hedefi alır, G toplayıcıyı ve Psum FIFO'yu sıfırlar. G_out işin son komutundan sonra geçerlidir.
//  Golden: dizi_sistem_golden.py
//  Yazan: Claude, 04.11.2026, 24.12.2026
// =============================================================================
`timescale 1ns/1ps

module dizi_motoru #(
    parameter NB          = 16,
    parameter AW          = 13,
    parameter LMAX        = 15,
    parameter WMAX        = 32,
    parameter PS_DERINLIK = 64,
    parameter PS_AW       = 6
) (
    input  wire                     clk,
    input  wire                     rst,
    // komutlar
    input  wire                     is_basla,
    input  wire [2:0]               hedef_in,
    input  wire                     basla,
    input  wire [1:0]               faz,
    input  wire [3:0]               l,
    input  wire [7:0]               b, k0, z,
    input  wire [15:0]              k1,               // FP / BP: kanal, WG: o-karo
    input  wire                     ilk, son,
    output reg                      bitti,
    output wire                     mesgul,
    output wire [5:0]               G_out,
    output wire                     ps_tasma, ps_eksik, ps_bos,
    // yapılandırma
    input  wire [LMAX*16-1:0]       cfg_cin, cfg_cout,
    input  wire [LMAX*8-1:0]        cfg_h, cfg_w, cfg_s, cfg_p, cfg_relu,
    input  wire [(LMAX+1)*AW-1:0]   taban_akt, taban_hata, taban_grad, taban_agr,
    input  wire [(LMAX+1)*6-1:0]    G_akt, G_hata,
    // tamponlar
    output wire [NB*AW-1:0]         v_oku_adr,
    input  wire [NB*134-1:0]        v_oku_veri,
    output wire [NB-1:0]            v_yaz_en,
    output wire [NB*AW-1:0]         v_yaz_adr,
    output wire [NB*134-1:0]        v_yaz_veri,
    output wire [NB*AW-1:0]         a_oku_adr,
    input  wire [NB*72-1:0]         a_oku_veri,
    // motor boştayken GMS yürütücünündür (D100)
    input  wire [5:0]               sis_G,
    output wire [NB*128-1:0]        gms_flat
);

    localparam FP = 2'd0, BP = 2'd1, WG = 2'd2;
    localparam PE_BEKLE = 3'd6, PE_BOSALT = 3'd7;
    localparam M_BOS = 3'd0, M_WGRST = 3'd1, M_AKIS = 3'd2, M_YAKALA = 3'd3, M_BP2 = 3'd4, M_WG = 3'd5,
               M_BEKLE = 3'd6, M_SON = 3'd7;

    reg [2:0] durum = M_BOS;
    assign mesgul = (durum != M_BOS);
    wire   al     = basla && !mesgul;

    // ---- Komutun sabitleri ----
    wire [15:0] k_cin;
    wire [7:0]  k_h, k_w, k_p, k_wo;
    wire        k_s2;
    wire [11:0] karo_cin, karo_cout, karo_h, karo_ho;
    katman_boyut #(.LMAX(LMAX)) u_kb (
        .l(l), .cfg_cin(cfg_cin), .cfg_cout(cfg_cout), .cfg_h(cfg_h), .cfg_w(cfg_w), .cfg_s(cfg_s), .cfg_p(cfg_p),
        .cin(k_cin), .cout(), .h(k_h), .w(k_w), .p(k_p), .s2(k_s2), .ho(), .wo(k_wo), .nbp(),
        .karo_cin(karo_cin), .karo_cout(karo_cout), .karo_h(karo_h), .karo_ho(karo_ho), .karo_nbp());

    // Yazılan bölge: FP AKT[l], BP HATA[l-1], WG GRAD[l]. ReLU-geri'nin maskesi AKT[l-1], HATA[l-1] ile aynı düzende.
    wire [AW-1:0] k_geri_pay = ((b * karo_cin + k0) * karo_h + (k_s2 ? 2*z : z)) * k_w;
    wire [AW-1:0] k_yaz_adr  =
        (faz == FP) ? taban_akt [AW*l     +: AW] + ((b * karo_cout + k0) * karo_ho + z) * k_wo :
        (faz == BP) ? taban_hata[AW*(l-1) +: AW] + k_geri_pay :
                      taban_grad[AW*l     +: AW] + (k1 * karo_cin + k0) * 9;

    reg [2:0]    mod;                                  // pe_birlesik'in modu = {faz, stride 2}
    reg [7:0]    h, w, p;
    reg          relu, relu_geri;
    reg [AW-1:0] yaz_adr, maske_adr;
    always @(posedge clk) if (al) begin
        mod       <= {faz, k_s2};
        h         <= k_h;
        w         <= k_w;
        p         <= k_p;
        relu      <= (faz == FP) && (cfg_relu[8*(l-1) +: 8] != 0);
        relu_geri <= (faz == BP) && (l >= 2) && (cfg_relu[8*(l-2) +: 8] != 0);
        yaz_adr   <= k_yaz_adr;
        maske_adr <= taban_akt[AW*(l-1) +: AW] + k_geri_pay;
    end
    wire wg  = (mod[2:1] == WG);
    wire bp2 = (mod == {BP, 1'b1});

    reg [2:0] hedef;
    always @(posedge clk) if (is_basla) hedef <= hedef_in;

    // ---- Ön-getirme ----
    reg               og_basla = 1'b0;
    wire              og_akis, og_mesgul;
    wire [7:0]        t, T;
    wire [4:0]        nr, nc;
    wire [NB*AW-1:0]  og_v_adr;
    wire [NB*24-1:0]  akis1, akis2;
    wire [NB*72-1:0]  sutun_w;
    on_getirme #(.NB(NB), .AW(AW), .LMAX(LMAX), .WMAX(WMAX)) u_og (
        .clk(clk), .rst(rst), .basla(og_basla), .faz(faz), .l(l), .b(b), .k0(k0), .z(z), .k1(k1),
        .cfg_cin(cfg_cin), .cfg_cout(cfg_cout), .cfg_h(cfg_h), .cfg_w(cfg_w), .cfg_s(cfg_s), .cfg_p(cfg_p),
        .taban_akt(taban_akt), .taban_hata(taban_hata), .taban_agr(taban_agr), .G_akt(G_akt), .G_hata(G_hata),
        .v_oku_adr(og_v_adr), .v_oku_veri(v_oku_veri), .a_oku_adr(a_oku_adr), .a_oku_veri(a_oku_veri),
        .dis_G(mesgul ? G_akt[6*(l-1) +: 6] : sis_G), .gms_flat(gms_flat),
        .nr(nr), .nc(nc), .satir_akis1_flat(akis1), .satir_akis2_flat(akis2), .sutun_w_flat(sutun_w),
        .akis(og_akis), .t(t), .T(T), .mesgul(og_mesgul));

    // ---- PE dizisi ----
    wire [1:0] v0          = bp2 ? 2'd1 : 2'd2;
    wire       sonuc_gec   = !wg && ((og_akis && t > v0) || durum == M_YAKALA);
    wire       ps_oku_akis = !wg && !ilk && og_akis && (t + v0 < T);

    reg  [7:0] kayit;                                  // M_BP2: FIFO kaydı, şerit, satır yarısı
    reg  [1:0] serit;
    reg        yari;
    wire       yari_son  = yari || (nr <= 8);
    wire       kayit_son = (durum == M_BP2) && yari_son && (serit == 3);

    reg  [1:0] ki, kj;                                 // M_WG: çekirdek satırı ve sütunu
    wire       wg_kaydir = (durum == M_WG) && (ki == 2);

    wire [2:0] pe_mod = (og_akis || durum == M_YAKALA || durum == M_WGRST) ? mod :
                        wg_kaydir ? PE_BOSALT : PE_BEKLE;
    wire [2:0] a_sec  = (durum == M_BP2) ? {1'b1, serit} : (durum == M_WG) ? ki + 3'd1 : 3'd0;
    wire [NB*NB*32-1:0] sonuc;
    pe_dizi #(.R(NB), .C(NB), .PS_DERINLIK(PS_DERINLIK), .PS_AW(PS_AW)) u_dizi (
        .clk(clk), .rst(durum == M_WGRST), .mod(pe_mod),
        .satir_akis1_flat(akis1), .satir_akis2_flat(akis2), .sutun_w_flat(sutun_w),
        .ps_temizle(rst | is_basla), .ps_yaz(sonuc_gec && (!son || bp2)), .ps_oku(ps_oku_akis || kayit_son),
        .ps_sec(ps_oku_akis), .ps_tasma(ps_tasma), .ps_eksik(ps_eksik), .ps_bos(ps_bos),
        .a_sec(a_sec), .a_flat(sonuc));

    // ---- Durum makinesi ----
    reg [7:0] sutun;                                   // FP / BP s1: yazılan çıkış sütunu
    always @(posedge clk) begin
        bitti    <= 1'b0;
        og_basla <= 1'b0;
        if (sonuc_gec) sutun <= sutun + 1;
        case (durum)
            M_BOS: if (basla) begin
                sutun <= 0; kayit <= 0; serit <= 0; yari <= 0; ki <= 0; kj <= 2;
                if (faz == WG && ilk) durum <= M_WGRST;
                else begin durum <= M_AKIS; og_basla <= 1'b1; end
            end
            M_WGRST: begin durum <= M_AKIS; og_basla <= 1'b1; end
            M_AKIS:   if (og_akis && t + 1 >= T) durum <= !wg ? M_YAKALA : son ? M_WG : M_BEKLE;
            M_YAKALA: durum <= (bp2 && son) ? M_BP2 : M_BEKLE;
            M_BP2: begin
                yari <= !yari_son;
                if (yari_son)  serit <= serit + 1;
                if (kayit_son) kayit <= kayit + 1;
                if (kayit_son && kayit + 2 >= T) durum <= M_BEKLE;       // T - 1 kayıt
            end
            M_WG: begin
                ki <= wg_kaydir ? 0 : ki + 1;
                if (wg_kaydir) kj <= kj - 1;
                if (wg_kaydir && kj == 0) durum <= M_BEKLE;
            end
            M_BEKLE: durum <= M_SON;                                     // son grup P'den B'ye
            M_SON: begin durum <= M_BOS; bitti <= 1'b1; end              // son grup yazılıyor
        endcase
        if (rst) durum <= M_BOS;
    end

    // ---- Grup seçimi: PE satırı i -> tampon bankı, adres ----
    // BP s2 (D52): satır 32z + e, e = 2i + δ - p;  sütun 2 * kayıt + şerit[0] - p.  Haritanın dışına düşen atılır.
    // δ = serit[1]. i ile i + 8 aynı banka düştüğü için 8'den fazla satır iki yarıda yazılır (D83).
    wire signed [9:0] bp2_sutun = {kayit, serit[0]} - {1'b0, p};
    wire              bp2_x_gec = (bp2_sutun >= 0) && (bp2_sutun < $signed({1'b0, w}));

    reg [NB-1:0]     A_gec, P_gec = 0;
    reg [NB*AW-1:0]  A_pay, P_adr, P_madr;
    reg [NB*512-1:0] P_grup;
    always @* begin : grup_sec
        integer i;
        reg signed [6:0]  e;
        reg signed [13:0] satir;
        for (i = 0; i < NB; i = i + 1) begin
            e     = 2*i + serit[1] - p;
            satir = $signed({1'b0, z, 5'd0}) + e;
            case (durum)
                M_BP2: begin
                    A_gec[i]         = (i[3] == yari) && bp2_x_gec && (satir >= 0) && (satir < $signed({1'b0, h}));
                    A_pay[AW*i+:AW]  = (e[6] ? -w : (e[5:4] == 0) ? 0 : w) + bp2_sutun;
                end
                M_WG: begin
                    A_gec[i]         = 1'b1;
                    A_pay[AW*i+:AW]  = 3*ki + kj;
                end
                default: begin
                    A_gec[i]         = sonuc_gec && son && !bp2;
                    A_pay[AW*i+:AW]  = sutun;
                end
            endcase
            if (i >= nr) A_gec[i] = 1'b0;
        end
    end

    always @(posedge clk) begin : grup_al
        integer i, j;
        P_gec <= rst ? 0 : A_gec;
        for (i = 0; i < NB; i = i + 1) if (A_gec[i]) begin
            P_adr [AW*i +: AW] <= yaz_adr   + A_pay[AW*i +: AW];
            P_madr[AW*i +: AW] <= maske_adr + A_pay[AW*i +: AW];
            for (j = 0; j < NB; j = j + 1)
                P_grup[512*i + 32*j +: 32] <= (j < nc) ? sonuc[32*(NB*i + j) +: 32] : 32'd0;
        end
    end

    // ---- LMS ----
    wire [NB*128-1:0] lms_c;
    wire [NB*6-1:0]   lms_l, lms_B;
    genvar g, k;
    generate
        for (g = 0; g < NB; g = g + 1) begin : lms
            lms_group16 #(.D109(1)) u_lms (
                .group_in_flat(P_grup[512*g +: 512]), .hedef(hedef), .group_out_flat(lms_c[128*g +: 128]),
                .tasma_flat(), .l_out(lms_l[6*g +: 6]), .B_out(lms_B[6*g +: 6]));
        end
    endgenerate

    reg [NB-1:0]     B_gec = 0;
    reg [NB*128-1:0] B_c;
    reg [NB*6-1:0]   B_l, B_B;
    reg [NB*AW-1:0]  B_adr;
    always @(posedge clk) begin
        B_gec <= rst ? 0 : P_gec;
        B_c   <= lms_c;
        B_l   <= lms_l;
        B_B   <= lms_B;
        B_adr <= P_adr;
    end

    global_max_reducer16 u_G (.clk(clk), .rst(rst | is_basla), .push(B_gec), .B_flat(B_B), .hedef(hedef),
                              .B_max(), .G(G_out));

    // ---- Tampon yüzü: bank g'nin yazdığı kelime ve maske adresi ----
    reg  P_yari, P_ust, P_tek, B_yari, B_ust, B_tek;                // o grubun yarı ve p - δ bilgisi
    always @(posedge clk) begin
        P_yari <= yari;    P_ust <= (p > serit[1]);  P_tek <= p[0] ^ serit[1];
        B_yari <= P_yari;  B_ust <= P_ust;           B_tek <= P_tek;
    end

    localparam KW = 1 + AW + 6 + 128;                               // {geçerli, adres, l, grup}
    wire [NB*KW-1:0] B_kelime;
    wire [NB*AW-1:0] maske_oku_adr;
    generate
        for (g = 0; g < NB; g = g + 1) begin : bank
            assign B_kelime[KW*g +: KW] = {B_gec[g], B_adr[AW*g +: AW], B_l[6*g +: 6], B_c[128*g +: 128]};

            wire         gec;
            wire [127:0] c;
            bank_secici #(.W(KW), .K(g)) u_yaz (
                .satir_flat(B_kelime), .bp2(bp2), .yari(B_yari), .ust(B_ust),
                .bank({gec, v_yaz_adr[AW*g +: AW], v_yaz_veri[134*g + 128 +: 6], c}));
            assign v_yaz_en[g] = gec && (!bp2 || B_tek == g[0]);

            bank_secici #(.W(AW), .K(g)) u_maske (
                .satir_flat(P_madr), .bp2(bp2), .yari(P_yari), .ust(P_ust), .bank(maske_oku_adr[AW*g +: AW]));

            // ReLU: c < 0 ise 0.  ReLU-geri (D86): maske (GMS'li AKT[l-1]) pozitif değilse 0.
            for (k = 0; k < 16; k = k + 1) begin : kanal
                wire [7:0] m   = gms_flat[128*g + 8*k +: 8];
                wire       sil = (relu && c[8*k + 7]) || (relu_geri && (m[7] || m == 0));
                assign v_yaz_veri[134*g + 8*k +: 8] = sil ? 8'd0 : c[8*k +: 8];
            end
        end
    endgenerate

    assign v_oku_adr = (og_mesgul && !og_akis) ? og_v_adr : maske_oku_adr;

endmodule
