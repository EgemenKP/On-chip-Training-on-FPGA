# Birleşik place & route (DEVIATIONS D113): iki parçalı sentezin checkpoint'leri tek netliste, satır bantlı pblock'larla
# yerleşim ve route. RTL'e dokunmaz.
#
# Önce sentez.tcl iki parçayı üretmiş olmalı (sentez_cikti/dizi_sentez.dcp, sistem_sentez.dcp). Vivado Tcl Console veya
#   vivado -mode batch -source yerlesim.tcl -tclargs <adim> [saat_ns]
#   adim = kuru : link + opt_design -> sentez_cikti/birlesik_opt.dcp (~10 dk, tepe ~6 GB)
#   adim = kat  : birlesik_opt.dcp -> pblock -> place -> route -> phys_opt -> raporlar (20 ns: ~1 sa 45 dk, 5 ns: ~9 sa + phys_opt;
#                 tepe ~10,8 GB)
#   saat_ns     : saat periyodu, varsayılan 20 (50 MHz, D115). 5 ns kapanmaz ama route eder (D113).
# Tcl Console'dan: set adim kat ; set saat_ns 20 ; source <repo>/rtl/system_array/yerlesim.tcl
#
# Kat planı: PE satırı r + o satırın Psum belleği + P_grup[r] (k / 512 = r) + LMS[r] -> yatay bant r. 16 bant, cihaz
# yüksekliği 5 SLICE satırlık birimlerle (= 1 RAMB36 = 2 DSP48) bölünür: 100 birim = 12 x 6 + 4 x 7. Bant başına ~18 bin
# hücre; LUT ~%41, DSP %57-67, BRAM %27-34 dolu. Geri kalan bütün mantık (FSM, ön-getirme, tamponlar, CLU, WU) serbest.
# Direktifler D112 koşusuyla aynı (AltSpreadLogic_high / AlternateCLBRouting); tek değişken pblock + saat.
if {[llength $argv] >= 1} { set adim [lindex $argv 0] }
if {[llength $argv] >= 2} { set saat_ns [lindex $argv 1] }
if {![info exists adim]} { set adim kuru }
if {![info exists saat_ns]} { set saat_ns 20 }
set c [file normalize [file join [file dirname [info script]] sentez_cikti]]
set parca xc7vx690tffg1761-2
set ek [expr {$saat_ns == 5 ? "kat" : "kat$saat_ns"}]   ;# 5 ns: *_birlesik_kat_*, 20 ns: *_birlesik_kat20_*
set_param general.maxThreads 4

if {$adim eq "kuru"} {
    create_project -in_memory -part $parca
    add_files "$c/sistem_sentez.dcp"
    add_files "$c/dizi_sentez.dcp"
    set_property SCOPED_TO_CELLS {u_motor/u_dizi} [get_files "$c/dizi_sentez.dcp"]
    link_design -top sistem_dizi -part $parca -mode out_of_context
    puts "KARA KUTU KALDI: [llength [get_cells -hier -quiet -filter {IS_BLACKBOX}]]"
    opt_design
    write_checkpoint -force "$c/birlesik_opt.dcp"
    report_utilization -file "$c/kaynak_birlesik_opt.txt"
    puts "KURU BITTI"
    return
}

open_checkpoint "$c/birlesik_opt.dcp"
create_clock -period $saat_ns -name clk [get_ports clk]
# Bağlamsız (out-of-context) akışta saatin kaynağı belirtilmezse Vivado saat ağını gecikmesiz sayar; setup/hold iyimser çıkar (D116).
set_property HD.CLK_SRC BUFGCTRL_X0Y0 [get_ports clk]
puts "SAAT $saat_ns ns"

proc maks {desen eksen} {
    set m 0
    foreach s [get_sites $desen] {
        regexp {_X(\d+)Y(\d+)$} $s - x y
        if {$eksen eq "X"} { if {$x > $m} { set m $x } } else { if {$y > $m} { set m $y } }
    }
    return $m
}
set sx [maks SLICE_X*Y0 X]  ; set sy [maks SLICE_X0Y* Y]
set dx [maks DSP48_X*Y0 X]
set bx [maks RAMB36_X*Y0 X]
set birim [expr {($sy + 1) / 5}]

for {set b 0} {$b < 16} {incr b} { set liste($b) {} }
set u 0
for {set b 0} {$b < 16} {incr b} {
    set n [expr {$birim / 16 + ($b < $birim % 16 ? 1 : 0)}]
    set u0 $u ; set u1 [expr {$u + $n - 1}] ; set u [expr {$u + $n}]
    set pb [create_pblock "pb_satir$b"]
    resize_pblock $pb -add "SLICE_X0Y[expr {5*$u0}]:SLICE_X${sx}Y[expr {5*$u1+4}]"
    resize_pblock $pb -add "DSP48_X0Y[expr {2*$u0}]:DSP48_X${dx}Y[expr {2*$u1+1}]"
    resize_pblock $pb -add "RAMB36_X0Y$u0:RAMB36_X${bx}Y$u1"
    resize_pblock $pb -add "RAMB18_X0Y[expr {2*$u0}]:RAMB18_X${bx}Y[expr {2*$u1+1}]"
}
foreach h [get_cells -hier -filter {IS_PRIMITIVE && NAME =~ u_motor/u_dizi/*}] {
    if {[regexp {^u_motor/u_dizi/(?:u_ps/)?satir\[(\d+)\]} $h - r]} { lappend liste($r) $h }
}
foreach h [get_cells -hier -filter {IS_PRIMITIVE && NAME =~ u_motor/P_grup_reg*}] {
    if {[regexp {P_grup_reg\[(\d+)\]} $h - k]} { lappend liste([expr {$k / 512}]) $h }
}
foreach h [get_cells -hier -filter {IS_PRIMITIVE && NAME =~ u_motor/lms*}] {
    if {[regexp {^u_motor/lms\[(\d+)\]} $h - r]} { lappend liste($r) $h }
}
for {set b 0} {$b < 16} {incr b} {
    add_cells_to_pblock [get_pblocks pb_satir$b] $liste($b)
    puts "BANT $b: [llength $liste($b)] hucre"
}
write_xdc -force -exclude_timing "$c/pblok_birlesik_$ek.xdc"
puts "PBLOK HAZIR"

place_design -directive AltSpreadLogic_high
write_checkpoint -force "$c/birlesik_${ek}_place.dcp"
report_timing_summary -max_paths 10 -file "$c/zamanlama_birlesik_${ek}_place.txt"
report_design_analysis -congestion -file "$c/sikisiklik_birlesik_${ek}_place.txt"
puts "PLACE BITTI"
route_design -directive AlternateCLBRouting
phys_opt_design -directive AggressiveExplore   ;# route sonrası; 20 ns'te setup'ı kapatan adım (D116)
write_checkpoint -force "$c/birlesik_${ek}_route.dcp"
report_utilization -file "$c/kaynak_birlesik_${ek}_route.txt"
report_timing_summary -max_paths 10 -file "$c/zamanlama_birlesik_${ek}_route.txt"
report_route_status -file "$c/route_durum_birlesik_${ek}.txt"
report_power -file "$c/guc_birlesik_${ek}_route.txt"
puts "ROUTE BITTI"
