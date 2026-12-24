// =============================================================================
//  psum_bellek.v — 256 PE'nin Psum FIFO'ları, BRAM'da (D111)
// -----------------------------------------------------------------------------
//  Bütün PE'ler aynı kontrolü aldığı için tek işaretçi seti yeter; her dizi satırı bir bellek, PE (r, c)'nin
//  kaydı r. belleğin [128c +: 128] dilimi.
//
//  Okuma saatlidir: bas_flat, işaretçi değiştikten bir çevrim sonra yeni baştır. Bypass yok, bu yüzden boş
//  FIFO'ya yazılan kayıt en erken iki kenar sonra kullanılabilir; erken kullanılırsa `gecersiz` kalkar.
//  shortcut: `gecersiz` yalnız oku / sec ile kullanımı görür. Motorun BP s2 boşaltması bas_flat'i doğrudan
//  okur; orada erken okuma için geçişin tek kayıt yazması gerekir, motorda olmuyor (T >= 3).
//
//  rst işaretçileri ve bayrakları sıfırlar, aynı kenardaki yazmayı yok sayar. tasma: doluyken yazma,
//  eksik: boşken okuma. Üç bayrak da yapışkandır ve hep 0 kalmalıdır.
//  Yazan: Claude, 17.12.2026, 24.12.2026
// =============================================================================
`timescale 1ns/1ps

module psum_bellek #(
    parameter R        = 16,
    parameter C        = 16,
    parameter DERINLIK = 64,
    parameter AW       = 6
) (
    input  wire                 clk,
    input  wire                 rst,
    input  wire                 yaz,
    input  wire                 oku,
    input  wire                 sec,
    input  wire [R*C*128-1:0]   yaz_flat,
    output wire [R*C*128-1:0]   bas_flat,
    output wire                 bos,
    output reg                  tasma    = 1'b0,
    output reg                  eksik    = 1'b0,
    output reg                  gecersiz = 1'b0
);

    reg [AW-1:0] yaz_ptr = 0, oku_ptr = 0;
    reg [AW:0]   doluluk = 0;
    reg          bas_eski = 1'b0;           // son kenarda yazılan kayıt baş oldu, bas_flat henüz eski

    wire dolu = (doluluk == DERINLIK);
    assign bos = (doluluk == 0);

    wire          gercek_yaz = yaz && !dolu && !rst;
    wire          gercek_oku = oku && !bos;
    wire [AW-1:0] oku_adr    = rst ? {AW{1'b0}} : oku_ptr + gercek_oku;

    always @(posedge clk) begin
        oku_ptr <= oku_adr;
        if (rst) begin
            yaz_ptr <= 0; doluluk <= 0; bas_eski <= 1'b0;
            tasma <= 1'b0; eksik <= 1'b0; gecersiz <= 1'b0;
        end else begin
            yaz_ptr  <= yaz_ptr + gercek_yaz;
            doluluk  <= doluluk + gercek_yaz - gercek_oku;
            bas_eski <= gercek_yaz && (oku_adr == yaz_ptr);
            if (yaz && dolu)                       tasma    <= 1'b1;
            if (oku && bos)                        eksik    <= 1'b1;
            if (bas_eski && (oku || sec) && !bos)  gecersiz <= 1'b1;
        end
    end

    genvar r;
    generate
        for (r = 0; r < R; r = r + 1) begin : satir
            (* ram_style = "block" *) reg [C*128-1:0] mem [0:DERINLIK-1];
            reg [C*128-1:0] bas_r;
            always @(posedge clk) begin
                if (gercek_yaz) mem[yaz_ptr] <= yaz_flat[C*128*r +: C*128];
                bas_r <= mem[oku_adr];
            end
            assign bas_flat[C*128*r +: C*128] = bas_r;
        end
    endgenerate

endmodule
