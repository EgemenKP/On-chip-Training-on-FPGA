// =============================================================================
//  tb_sr_referans.sv — yuvarlayıcı (sr_cekirdek) ve GMS, Alg. 1'in doğrudan yazılmış haline karşı
// -----------------------------------------------------------------------------
//  Referans, bitleri kaydırıcıyla değil bölme / kalan ile ayırır; devreyle ortak bir satırı yoktur.
//    1) stochastic_round W = 32: 500.000 rastgele ve uç q32, bp 0..31, rtn 0 / 1, ALT_NITI 0 / 1
//    2) gms_group16: bütün girdi uzayı, v = -128..127, G - l = 0..31, ALT_NITI 0 / 1
//  Sonuç: "SONUC tb_sr_referans: PASS n/n"
// =============================================================================
`timescale 1ns/1ps

module tb_sr_referans;

    reg signed [31:0] q32;
    reg        [4:0]  bp;
    reg               rtn;
    wire signed [7:0] q0, q1;
    wire              t0, t1;
    stochastic_round #(.ALT_NITI(0)) u_shao (.q32(q32), .bp(bp), .rtn(rtn), .q_out(q0), .tasma(t0));
    stochastic_round #(.ALT_NITI(1)) u_niti (.q32(q32), .bp(bp), .rtn(rtn), .q_out(q1), .tasma(t1));

    reg  [127:0] grup;
    reg  [5:0]   G;
    wire [127:0] c0, c1;
    wire [15:0]  s0, s1;
    gms_group16 #(.ALT_NITI(0)) u_gms0 (.lms_in_flat(grup), .l_in(6'd3), .G(G), .group_out_flat(c0), .tasma_flat(s0));
    gms_group16 #(.ALT_NITI(1)) u_gms1 (.lms_in_flat(grup), .l_in(6'd3), .G(G), .group_out_flat(c1), .tasma_flat(s1));

    // {tasma, q}
    function automatic [8:0] referans(input longint x, input integer kay, input bit yakin, input bit niti);
        longint mag, q, kalan, h, ust, alt;
        bit     arti, tasma;
        mag   = (x < 0) ? -x : x;
        q     = mag / (64'd1 << kay);
        kalan = mag % (64'd1 << kay);
        h     = kay / 2;
        if (yakin)
            arti = 2*kalan >= (64'd1 << kay);
        else begin
            if (kay % 2) kalan = kalan / 2;
            ust  = kalan / (64'd1 << h);
            alt  = kalan % (64'd1 << (niti ? h : h + 1));
            arti = ust > alt;
        end
        q     = (q % 256) + arti;
        tasma = q > 127;
        if (yakin && tasma) q = 127;
        referans = {tasma, 8'((x < 0) ? -q : q)};
    endfunction

    integer n = 0, hata = 0, i, d, v;
    task automatic karsilastir(input [8:0] olan, input [8:0] beklenen, input string ne);
        n = n + 1;
        if (olan !== beklenen) begin
            hata = hata + 1;
            if (hata <= 10) $display("HATA %s q32=%0d bp=%0d rtn=%0d G=%0d: %h, beklenen %h", ne, q32, bp, rtn, G, olan, beklenen);
        end
    endtask

    initial begin
        for (i = 0; i < 500000; i = i + 1) begin
            q32 = $signed($urandom) >>> ($urandom % 32);
            if (i % 16 == 0) q32 = (32'd1 << ($urandom % 32)) - ($urandom % 2);
            if (i % 1000 == 0) q32 = 32'h8000_0000;
            bp = $urandom; rtn = $urandom;
            #1;
            karsilastir({t0, q0}, referans(q32, bp, rtn, 0), "Shao");
            karsilastir({t1, q1}, referans(q32, bp, rtn, 1), "NITI");
        end
        for (v = -128; v < 128; v = v + 16)
            for (d = 0; d < 32; d = d + 1) begin
                G = 3 + d;
                for (i = 0; i < 16; i = i + 1) grup[8*i +: 8] = v + i;
                #1;
                for (i = 0; i < 16; i = i + 1) begin
                    karsilastir({s0[i], c0[8*i +: 8]}, referans(v + i, d, 0, 0), "GMS Shao");
                    karsilastir({s1[i], c1[8*i +: 8]}, referans(v + i, d, 0, 1), "GMS NITI");
                end
            end
        if (hata) $display("SONUC tb_sr_referans: FAIL %0d hata / %0d", hata, n);
        else      $display("SONUC tb_sr_referans: PASS %0d/%0d", n, n);
        $finish;
    end

endmodule
