(* black_box *)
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
endmodule
