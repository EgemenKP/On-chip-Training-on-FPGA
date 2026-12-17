// =============================================================================
//  psum_bellek.v — 16x16 dizinin bütün Psum FIFO'ları, BRAM'da (D111)
// -----------------------------------------------------------------------------
//  D74'te her PE'nin kendi FIFO'su vardı (psum_fifo, 128 bit x 64, LUTRAM: 44.032 LUT). 256 FIFO
//  aynı yaz/oku/temizle kontrolünü aldığı için işaretçileri hep aynıydı. Burada:
//  - tek işaretçi seti (yaz_ptr, oku_ptr, doluluk) bütün dizi için;
//  - satır başına bir bellek: C PE x 128 bit genişlik, DERINLIK derinlik (ram_style = block);
//  - mantıkta yine PE başına bir FIFO: PE (r,c)'nin kaydı satır r belleğinin [128c +: 128] dilimi.
//  Okuma saatli (BRAM): bas_r <= mem[oku_adr], oku_adr = bir sonraki baş (oku_ptr + gercek_oku), yani
//  FWFT: baş kayıt işaretçi değiştikten bir çevrim sonra çıkışta. Yönlendirme (bypass) yok: bir kenarda
//  yazılan kayıt o kenarda baş olduysa (boş FIFO'ya yazma ya da baş adrese yazma), çıkış bir çevrim
//  eskidir; kayıt en erken iki kenar sonra kullanılabilir. Motorun zamanlaması buna uyuyor (spike,
//  17.12: BRAM davranışlı modelle tb_dizi_motoru, tb_fsm_dizi, tb_sistem_dizi PASS).
//  Koruma: o eski çevrimde baş kullanılırsa (oku ya da sec, FIFO boş değilken) yapışkan `gecersiz`
//  bayrağı kalkar; pe_dizi onu ps_tasma'ya VEYA'lar (testlerde 0 kalmalı). Sınır: bayrak yalnız oku/sec ile kullanımı
//  görür; motorun BP s2 boşaltması (dizi_motoru A_grup) bas_flat'ı oku/sec olmadan okur ve kapsanmaz. Bu yolda eski
//  baş için boşaltmadan önceki son yazmanın boş FIFO'ya olması, yani son geçişin tek kayıt yazması gerekir
//  (og_T = 2); bu olmuyor [Çıkarım, gözden geçirme 17.12; simülasyonla değil]. Motorun zamanlaması değişirse yeniden bak.
//  tasma/eksik: psum_fifo ile aynı anlam (dolu FIFO'ya yazma / boş FIFO'dan okuma, yapışkan).
//  rst (= ps_temizle) eşzamanlı; işaretçileri, bayrakları sıfırlar, o kenardaki yazmayı yok sayar.
//  Yazan: Claude, 17.12.2026 (D111)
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
    output wire                 dolu,
    output reg                  tasma,
    output reg                  eksik,
    output reg                  gecersiz
);

    reg [AW-1:0] yaz_ptr, oku_ptr;
    reg [AW:0]   doluluk;
    reg          carpisma;      // önceki kenarda yazılan kayıt baş oldu: bas_flat bu çevrim eski

    assign bos  = (doluluk == {(AW+1){1'b0}});
    assign dolu = (doluluk == DERINLIK);

    wire          gercek_yaz = yaz && !dolu;
    wire          gercek_oku = oku && !bos;
    wire [AW-1:0] oku_adr    = rst ? {AW{1'b0}} : oku_ptr + (gercek_oku ? 1'b1 : 1'b0);

    initial begin
        yaz_ptr = 0; oku_ptr = 0; doluluk = 0; carpisma = 1'b0;
        tasma = 1'b0; eksik = 1'b0; gecersiz = 1'b0;
    end

    always @(posedge clk) begin
        if (rst) begin
            yaz_ptr <= 0; oku_ptr <= 0; doluluk <= 0; carpisma <= 1'b0;
            tasma <= 1'b0; eksik <= 1'b0; gecersiz <= 1'b0;
        end else begin
            if (gercek_yaz) yaz_ptr <= yaz_ptr + 1'b1;
            if (gercek_oku) oku_ptr <= oku_ptr + 1'b1;
            if (gercek_yaz && !gercek_oku)      doluluk <= doluluk + 1'b1;
            else if (gercek_oku && !gercek_yaz) doluluk <= doluluk - 1'b1;
            carpisma <= gercek_yaz && (oku_adr == yaz_ptr);
            if (yaz && dolu) tasma <= 1'b1;
            if (oku && bos)  eksik <= 1'b1;
            if (carpisma && (oku || sec) && !bos) gecersiz <= 1'b1;
        end
    end

    genvar r;
    generate
        for (r = 0; r < R; r = r + 1) begin : satir
            (* ram_style = "block" *) reg [C*128-1:0] mem [0:DERINLIK-1];
            reg [C*128-1:0] bas_r;
            always @(posedge clk) begin
                if (gercek_yaz && !rst) mem[yaz_ptr] <= yaz_flat[C*128*r +: C*128];
                bas_r <= mem[oku_adr];
            end
            assign bas_flat[C*128*r +: C*128] = bas_r;
        end
    endgenerate

endmodule
