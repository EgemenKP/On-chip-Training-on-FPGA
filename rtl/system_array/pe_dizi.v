// =============================================================================
//  pe_dizi.v — Shao Fig. 8'in 16x16 PE dizisi (Adım 5a)
// -----------------------------------------------------------------------------
//  Kaynak: Shao ISVLSI 2021, III-D (s. 258): "The PEs are arranged in a two-dimensional
//  array manner with a size of 16x16, where each row shares the same input and each
//  column shares the same weight." Fig. 8: giriş (mavi) satır boyunca yatay, ağırlık
//  (kırmızı) sütun boyunca dikey yayılıyor; her satırın çıkışları (yeşil) satır sonundaki
//  SRU'ya gidiyor (D30).
//
//  - Her hücre bir pe_birlesik (D69, 9 MAC; MAC'ler DSP'de, D75).
//  - Satır r'deki 16 PE aynı akis1/2/3'ü, sütun c'deki 16 PE aynı 9 ağırlığı alır (D72).
//  - WG'de (D73: satır = giriş kanalı, sütun = çıkış kanalı) port 1 hatayı taşır (Fig. 2:
//    "Weights/Errors"); hata, ağırlıkla aynı sütun hattından gelir: sütun c'nin hattının alt 24
//    biti (3 iç satır x 8). pe_birlesik'te WG s1 hatayı akis2'den, WG s2 akis3'ten okuduğu için
//    bu modlarda o giriş satır yerine sütun hattından sürülür (04.11, 5b).
//  - Psum FIFO mantıkta her PE'nin içinde (III-A, Fig. 2; D74). Kayıt = PE'nin 128 bitlik çıkışı
//    (4 şerit; FP/BP s1'de yalnızca şerit 0 dolu). D111 (17.12.2026): fiziksel olarak 256 FIFO tek
//    psum_bellek'te (BRAM, satır başına bir bellek, ortak işaretçi); baş kayıt saatli okunur. Okumada BP s2'nin B şeritleri (1, 3) bir
//    çevrim gecikmeli verilir: pe_motoru'nda psB(t) = psum[t-1], psA(t) = psum[t] (D66).
//  - Bütün PE'ler aynı kontrolle, aynı çevrimde çalışır (kontrol sinyalleri dizi geneli).
//  - Grubun SRU'ya kurulması (moda göre hangi şerit/akümülatör) ve dizi kontrolü 5b'nin işi;
//    bu modül çıkışları ham verir. D112 (17.12.2026): kaynak SEÇİMİ (a_sec/a_ds/a_wq → a_flat) burada,
//    PE'nin yanında; motor yalnızca satır/sütun geçerliliğini uygular (sıkışıklık: 114.688 → 8.192 tel).
//
//  Portlar:
//    clk, rst       : saat; rst yalnızca WG'de PE akümülatörlerini sıfırlar (pe_birlesik)
//    mod [2:0]      : pe_birlesik'teki gibi (0 FP s1 .. 5 WG s2, 6/7 boşta)
//    satir_akis1/2/3_flat [R*24] : satır r'nin akisN'i [24r +: 24]
//    sutun_w_flat   [C*72] : sütun c'nin 9 ağırlığı [72c +: 72]; WG'de alt 24 bit hata akışı
//    ps_temizle     : bütün Psum FIFO'larını boşaltır (İŞ_BAŞLA'da)
//    ps_yaz         : her PE kendi cikis_flat'ını kendi FIFO'suna yazar
//    ps_oku         : her PE kendi FIFO'sunun baştaki kaydını çıkarır
//    ps_sec         : 1 ise A şeritlerine (0, 2) baştaki kayıt, 0 ise 0 verilir
//    cikis_flat [R*C*128], g_flat [R*C*288] : PE (r,c)'nin çıkışları, indis r*C + c
//    ps_tasma, ps_eksik : FIFO bayrakları (testte 0 kalmalı); ps_tasma'ya D111'in `gecersiz`i de VEYA'lanır
//    ps_bos         : bütün FIFO'lar boş (5b-3c'de eklendi; işin sonunda 1 olmalı)
//    ps_bas_flat [R*C*128] : her PE'nin FIFO'sunun baştaki kaydı (D98: BP s2'nin son geçişinde 4 kısmi
//                     toplam FIFO'da bekler, motor buradan boşaltır; III-A "receives four partial sums in parallel")
//    a_sec, a_ds, a_wq, a_flat [R*C*32] : D112, motorun A_grup kaynağı (bkz. yukarı)
//  Yazan: Claude, 04.11.2026 (final/, Adım 5a)
// =============================================================================
`timescale 1ns/1ps

module pe_dizi #(
    parameter R           = 16,
    parameter C           = 16,
    parameter PS_DERINLIK = 64,      // D74: açık (D12), test ağı için yeterli
    parameter PS_AW       = 6
) (
    input  wire                 clk,
    input  wire                 rst,
    input  wire [2:0]           mod,
    input  wire [R*24-1:0]      satir_akis1_flat,
    input  wire [R*24-1:0]      satir_akis2_flat,
    input  wire [R*24-1:0]      satir_akis3_flat,
    input  wire [C*72-1:0]      sutun_w_flat,
    input  wire                 ps_temizle,
    input  wire                 ps_yaz,
    input  wire                 ps_oku,
    input  wire                 ps_sec,
    output wire [R*C*128-1:0]   cikis_flat,
    output wire [R*C*288-1:0]   g_flat,
    output wire                 ps_tasma,
    output wire                 ps_eksik,
    output wire                 ps_bos,         // bütün Psum FIFO'lar boş (iş sonunda 1 olmalı)
    output wire [R*C*128-1:0]   ps_bas_flat,    // D98: FIFO başları (BP s2 son geçiş boşaltması)
    // D112: motorun A_grup kaynağı her PE'nin yanında seçilir (0: cikis şerit 0, 1: FIFO başının a_ds kelimesi,
    // 2: akümülatör a_wq (>= 8 → 8), 3: 0 gibi). PE başına 32 bit; motora 448 yerine 32 tel gider.
    input  wire [1:0]           a_sec,
    input  wire [1:0]           a_ds,
    input  wire [3:0]           a_wq,
    output wire [R*C*32-1:0]    a_flat
);

    localparam BP_S2 = 3'd3, WG_S1 = 3'd4, WG_S2 = 3'd5;

    // ---- Psum FIFO'ları (D74 mantığı, D111 fiziği) ----
    wire bos, dolu, tasma, gecersiz;
    psum_bellek #(.R(R), .C(C), .DERINLIK(PS_DERINLIK), .AW(PS_AW)) u_ps (
        .clk(clk), .rst(ps_temizle), .yaz(ps_yaz), .oku(ps_oku), .sec(ps_sec),
        .yaz_flat(cikis_flat), .bas_flat(ps_bas_flat), .bos(bos), .dolu(dolu),
        .tasma(tasma), .eksik(ps_eksik), .gecersiz(gecersiz)
    );
    assign ps_bos   = bos;
    assign ps_tasma = tasma | gecersiz;

    genvar r, c;
    generate
        for (r = 0; r < R; r = r + 1) begin : satir
            for (c = 0; c < C; c = c + 1) begin : sutun
                localparam I = r*C + c;

                wire [127:0] cikis;
                wire [127:0] bas = ps_bas_flat[128*I +: 128];   // bu PE'nin FIFO başı (psum_bellek)

                // BP s2'nin B şeritleri: bir önceki çevrimde çıkarılan kayıt
                reg [127:0] b_gec;
                initial b_gec = 128'd0;
                always @(posedge clk)
                    b_gec <= (ps_oku && !bos && !ps_temizle) ? bas : 128'd0;

                wire [127:0] a_ps = ps_sec ? bas : 128'd0;
                // D104 (Faz 3): üst şeritler (1-3) yalnızca BP s2'de MAC'e girer (pe_birlesik'te port 3'ü yalnızca
                // BP s2'nin zincir başları seçer); diğer modlarda 0'a çekilmeleri gereksizdi (96 bitlik mux kalktı).
                wire [127:0] ps   = {b_gec[96 +: 32], a_ps[64 +: 32], b_gec[32 +: 32], a_ps[0 +: 32]};

                // WG'de hata sütun hattından (D73)
                wire [23:0] sutun_e = sutun_w_flat[72*c +: 24];
                wire [23:0] akis2   = (mod == WG_S1) ? sutun_e : satir_akis2_flat[24*r +: 24];
                wire [23:0] akis3   = (mod == WG_S2) ? sutun_e : satir_akis3_flat[24*r +: 24];

                pe_birlesik u_pe (
                    .clk(clk), .rst(rst), .mod(mod),
                    .w_flat(sutun_w_flat[72*c +: 72]),
                    .akis1(satir_akis1_flat[24*r +: 24]),
                    .akis2(akis2),
                    .akis3(akis3),
                    .ps_flat(ps),
                    .cikis_flat(cikis),
                    .g_flat(g_flat[288*I +: 288])
                );

                assign cikis_flat[128*I +: 128] = cikis;

                // D112: motorun 3'e 1 seçimi (önceden dizi_motoru.v'de, 256 x 448 tel) PE'nin yanında
                wire [287:0] gv = g_flat[288*I +: 288];
                wire [31:0]  g_k = (a_wq < 4'd8) ? gv[32*a_wq[2:0] +: 32] : gv[256 +: 32];
                assign a_flat[32*I +: 32] = (a_sec == 2'd1) ? bas[32*a_ds +: 32] :
                                            (a_sec == 2'd2) ? g_k : cikis[31:0];
            end
        end
    endgenerate

endmodule
