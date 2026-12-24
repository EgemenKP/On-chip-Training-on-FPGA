// =============================================================================
//  global_max_reducer16.v — Fig. 6 "Max Regs.": isin butun gruplarinin en buyuk B'si ve G
// -----------------------------------------------------------------------------
//  16 SRU kanali ayni cevrimde B verebilir; push[i] = 0 olan kanal hesaba katilmaz. B monoton oldugu
//  icin 32 bitlik maksimum yerine 6 bitlik B saklanir (D36). rst yeni iste B_max'i sifirlar.
//  hedef: 7 (a, e) ya da m_u (g); is boyunca sabit (D40, D61).
//  Yazan: Egemen; yeniden yazim: Claude, 24.12.2026
// =============================================================================
`timescale 1ns/1ps

module global_max_reducer16 (
    input  wire            clk,
    input  wire            rst,
    input  wire [15:0]     push,
    input  wire [16*6-1:0] B_flat,
    input  wire [2:0]      hedef,
    output reg  [5:0]      B_max,
    output wire [5:0]      G
);

    wire [16*7-1:0] gecerli_B;                   // max_tree isaretli: basa 0
    genvar i;
    generate
        for (i = 0; i < 16; i = i + 1) begin : maske
            assign gecerli_B[7*i +: 7] = push[i] ? {1'b0, B_flat[6*i +: 6]} : 7'd0;
        end
    endgenerate

    wire [6:0] maks;
    max_tree #(.N(16), .W(7)) u_max (.data_flat(gecerli_B), .max_val(maks));

    always @(posedge clk) begin
        if (rst)                    B_max <= 6'd0;
        else if (maks[5:0] > B_max) B_max <= maks[5:0];
    end

    assign G = (B_max > hedef) ? B_max - hedef : 6'd0;

endmodule
