// =============================================================================
//  master_controller_dizi.v — Ana denetleyici (Shao Fig. 8, Master Controller; D85, D92)
// -----------------------------------------------------------------------------
//  Bir eğitim adımının komutlarını sırayla üretir:
//    İLERİ  katman 1..L : İŞ_BAŞLA, DİZİ geçişleri, ÖLÇEK, SA
//    CLU    örnek 0..B-1
//    GERİ   katman L..1 : (l > 1 ise BP) İŞ_BAŞLA, DİZİ, ÖLÇEK; sonra (WG) İŞ_BAŞLA, DİZİ, ÖLÇEK, WU'lar
//    BİTTİ
//  Geçiş döngüleri, dıştan içe (D94: FP / BP'de toplanan kanal en içte ki Psum FIFO'da tek geçiş beklesin):
//    FP: o-karo, b, satır karosu, c     BP: c-karo, b, geçiş karosu, o     WG: c-karo, o-karo, b, satır
//    WU: o-karo, c
//  Komut (kom), alan başına AW bit:
//    0 op | 1 faz | 2 katman | 3 b | 4 x | 5 y | 6 z | 7 a1 | 8 a2 | 9 boş
//    İŞ_BAŞLA x = hedef;  DİZİ x = k0, y = k1, z = k3, a1 = ilk, a2 = son;  SA, CLU x = s_a;  WU x = o-karo, y = c
//  El sıkışma: kom_gecerli, kom_bitti gelene kadar 1 kalır. maks_G, ÖLÇEK biterken örneklenir.
//  Golden: dizi_sistem_golden.py, komut_sablonu()
//  Yazan: Claude, 04.11.2026, 24.12.2026
// =============================================================================
`timescale 1ns/1ps

module master_controller_dizi #(
    parameter AW        = 16,
    parameter LMAX      = 15,
    parameter CW        = 16,
    parameter HEDEF_AKT = 7
) (
    input  wire               clk,
    input  wire               rst,
    input  wire               basla,
    input  wire [3:0]         cfg_L,
    input  wire [15:0]        cfg_batch,
    input  wire [3:0]         cfg_m_u,
    input  wire signed [7:0]  cfg_s_a0,
    input  wire [LMAX*16-1:0] cfg_cin, cfg_cout,
    input  wire [LMAX*8-1:0]  cfg_h, cfg_w, cfg_s, cfg_p, cfg_sw,
    input  wire [5:0]         maks_G,
    input  wire               kom_bitti,
    output reg                kom_gecerli = 1'b0,
    output reg  [10*AW-1:0]   kom,
    output wire               mesgul,
    output reg                bitti = 1'b0
);

    localparam OP_DIZI = 1, OP_OLCEK = 2, OP_SA = 4, OP_CLU = 5, OP_WU = 6, OP_BITTI = 7, OP_IS_BASLA = 8;
    localparam FP = 2'd0, BP = 2'd1, WG = 2'd2;
    localparam D_BOS = 3'd0, D_IS_BASLA = 3'd1, D_DIZI = 3'd2, D_OLCEK = 3'd3,
               D_SA = 3'd4, D_WU = 3'd5, D_CLU = 3'd6, D_BITTI = 3'd7;

    reg [2:0]           durum = D_BOS;
    reg [1:0]           faz;
    reg [3:0]           katman;
    reg [CW-1:0]        k0, k1, k2, k3;               // k2: örnek, k3: satır ya da karosu
    reg signed [AW-1:0] s_a;
    reg [5:0]           maks_G_r;

    assign mesgul = (durum != D_BOS);

    // ---- Döngü sınırları ----
    wire [15:0] cin, cout;
    wire [7:0]  ho;
    wire [11:0] karo_cin, karo_cout, karo_ho, karo_nbp;
    katman_boyut #(.LMAX(LMAX)) u_kb (
        .l(katman), .cfg_cin(cfg_cin), .cfg_cout(cfg_cout), .cfg_h(cfg_h), .cfg_w(cfg_w), .cfg_s(cfg_s), .cfg_p(cfg_p),
        .cin(cin), .cout(cout), .h(), .w(), .p(), .s2(), .ho(ho), .wo(), .nbp(),
        .karo_cin(karo_cin), .karo_cout(karo_cout), .karo_h(), .karo_ho(karo_ho), .karo_nbp(karo_nbp));

    reg [CW-1:0] n0, n1, n2, n3;
    always @* begin
        n0 = 1; n1 = 1; n2 = 1; n3 = 1;
        case (durum)
            D_DIZI: begin
                n2 = cfg_batch;
                case (faz)
                    FP:      begin n0 = karo_cout; n1 = cin;       n3 = karo_ho;  end
                    BP:      begin n0 = karo_cin;  n1 = cout;      n3 = karo_nbp; end
                    default: begin n0 = karo_cin;  n1 = karo_cout; n3 = ho;       end
                endcase
            end
            D_WU:    begin n0 = karo_cout; n1 = cin; end
            D_CLU:   n2 = cfg_batch;
            default: ;
        endcase
    end

    // ---- Sayaçlar: FP / BP'de sıra k0, k2, k3, k1; diğerlerinde k0, k1, k2, k3 (en içteki sonda) ----
    wire son_k0 = (k0 + 1 == n0), son_k1 = (k1 + 1 == n1), son_k2 = (k2 + 1 == n2), son_k3 = (k3 + 1 == n3);
    wire k1_icte   = (durum == D_DIZI) && (faz != WG);
    wire ilerle_k3 = !k1_icte || son_k1;
    wire ilerle_k2 = ilerle_k3 && son_k3;
    wire ilerle_k1 = k1_icte || (ilerle_k2 && son_k2);
    wire ilerle_k0 = son_k1 && son_k2 && son_k3;
    wire dongu_son = ilerle_k0 && son_k0;

    // ---- Komut ----
    wire ilk = (faz == WG) ? (k2 == 0 && k3 == 0) : (k1 == 0);          // toplama: WG'de (b, satır), diğerinde kanal
    wire son = (faz == WG) ? (son_k2 && son_k3)   : son_k1;

    wire [AW-1:0]        hedef    = (faz == WG) ? cfg_m_u : HEDEF_AKT;
    wire signed [7:0]    sw       = cfg_sw[8*(katman-1) +: 8];
    wire signed [AW-1:0] s_a_yeni = s_a + sw + $signed({1'b0, maks_G_r});      // D32

    reg [AW-1:0] f_op, f_faz, f_kat, f_b, f_x, f_y, f_z, f_a1, f_a2;
    always @* begin
        f_op = 0; f_faz = faz; f_kat = katman; f_b = 0; f_x = 0; f_y = 0; f_z = 0; f_a1 = 0; f_a2 = 0;
        case (durum)
            D_IS_BASLA: begin f_op = OP_IS_BASLA; f_x = hedef; end
            D_DIZI:     begin f_op = OP_DIZI; f_b = k2; f_x = k0; f_y = k1; f_z = k3; f_a1 = ilk; f_a2 = son; end
            D_OLCEK:    f_op = OP_OLCEK;
            D_SA:       begin f_op = OP_SA; f_x = s_a_yeni; end
            D_WU:       begin f_op = OP_WU; f_x = k0; f_y = k1; end
            D_CLU:      begin f_op = OP_CLU; f_b = k2; f_x = s_a; end
            default:    begin f_op = OP_BITTI; f_kat = 0; f_faz = 0; end
        endcase
    end

    always @(posedge clk) begin
        if (durum == D_BOS) begin
            if (basla) begin
                durum <= D_IS_BASLA; faz <= FP; katman <= 1; s_a <= cfg_s_a0; bitti <= 1'b0;
                k0 <= 0; k1 <= 0; k2 <= 0; k3 <= 0;
            end
        end else if (!kom_gecerli) begin
            kom_gecerli <= 1'b1;
            kom         <= {{AW{1'b0}}, f_a2, f_a1, f_z, f_y, f_x, f_b, f_kat, f_faz, f_op};
        end else if (kom_bitti) begin
            kom_gecerli <= 1'b0;
            if (ilerle_k0) k0 <= son_k0 ? 0 : k0 + 1;
            if (ilerle_k1) k1 <= son_k1 ? 0 : k1 + 1;
            if (ilerle_k2) k2 <= son_k2 ? 0 : k2 + 1;
            if (ilerle_k3) k3 <= son_k3 ? 0 : k3 + 1;
            case (durum)
                D_IS_BASLA: durum <= D_DIZI;
                D_DIZI:     if (dongu_son) durum <= D_OLCEK;
                D_OLCEK: begin
                    maks_G_r <= maks_G;
                    durum    <= (faz == FP) ? D_SA : (faz == BP) ? D_IS_BASLA : D_WU;
                    if (faz == BP) faz <= WG;                           // aynı katmanın WG'si
                end
                D_SA: begin
                    s_a <= s_a_yeni;
                    if (katman == cfg_L) durum <= D_CLU;
                    else begin katman <= katman + 1; durum <= D_IS_BASLA; end
                end
                D_CLU: if (dongu_son) begin
                    faz   <= (katman > 1) ? BP : WG;                    // 1. katmanda BP yok
                    durum <= D_IS_BASLA;
                end
                D_WU: if (dongu_son) begin
                    katman <= katman - 1;
                    faz    <= (katman > 2) ? BP : WG;
                    durum  <= (katman == 1) ? D_BITTI : D_IS_BASLA;
                end
                D_BITTI: begin durum <= D_BOS; bitti <= 1'b1; end
                default: ;
            endcase
        end
        if (rst) begin durum <= D_BOS; kom_gecerli <= 1'b0; bitti <= 1'b0; end
    end

endmodule
