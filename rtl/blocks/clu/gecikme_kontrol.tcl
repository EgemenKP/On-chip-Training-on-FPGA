# =============================================================================
#  gecikme_kontrol.tcl — bölücü IP'sinin gecikmesi CLU'nun varsaydığıyla aynı mı (DEVIATIONS D114)
# -----------------------------------------------------------------------------
#  CLU bölücü sonucunu tvalid'e bakmadan sabit DIV_LATENCY çevrimlik etiket hattıyla okur (clu_top.v). IP'nin
#  gecikmesi "Automatic" yapılandırmalı: IP yeniden üretilince, Vivado sürümü ya da cihaz değişince başka bir sayı
#  olabilir; o zaman CLU hata vermeden yanlış kanala yazar. Bu dosya üç (IP açıksa dört) sayıyı karşılaştırır,
#  biri farklıysa error verir:
#    clu_top.v DIV_LATENCY, sim_model/div_gen_0Z_davranissal.v GECIKME, ip/div_gen_0Z.xci C_LATENCY,
#    ve verilirse açık projedeki IP'nin CONFIG.latency'si (upgrade_ip sonrası gerçek değer).
#  Kullanım (betiklerin içinden):  source $repo/rtl/blocks/clu/gecikme_kontrol.tcl
#                                  bolucu_gecikme_kontrol $repo                ;# dosyalar, saniyeler
#                                  bolucu_gecikme_kontrol $repo div_gen_0Z     ;# + upgrade_ip sonrası IP
#  Tek başına:  Vivado Tcl Console'da  source <repo>/rtl/blocks/clu/gecikme_kontrol.tcl  (dosyaları denetler)
# =============================================================================

proc bolucu_gecikme_kontrol {repo {ip ""}} {
    set kaynaklar [list \
        clu_top.v      "$repo/rtl/blocks/clu/clu_top.v"                       {localparam\s+DIV_LATENCY\s*=\s*(\d+)} \
        model          "$repo/rtl/blocks/clu/sim_model/div_gen_0Z_davranissal.v" {localparam\s+GECIKME\s*=\s*(\d+)} \
        div_gen_0Z.xci "$repo/rtl/blocks/clu/ip/div_gen_0Z.xci"               {"C_LATENCY":\s*\[\s*\{\s*"value":\s*"(\d+)"}]
    set degerler {}
    foreach {ad yol desen} $kaynaklar {
        set k [open $yol r] ; set metin [read $k] ; close $k
        if {![regexp $desen $metin - d]} { error "BOLUCU GECIKMESI: $ad icinde gecikme bulunamadi ($yol)" }
        lappend degerler $ad $d
    }
    if {$ip ne ""} { lappend degerler "IP $ip" [get_property CONFIG.latency [get_ips $ip]] }
    set ilk [lindex $degerler 1]
    foreach {ad d} $degerler {
        if {$d != $ilk} { error "BOLUCU GECIKMESI UYUSMUYOR: $degerler (CLU sabit gecikmeyle okuyor, D114)" }
    }
    puts "BOLUCU GECIKMESI: $ilk cevrim, hepsi esit ([join [dict keys $degerler] {, }])"
    return $ilk
}

# Tek başına source edildiyse (başka betik repo'yu tanımlamadıysa) dosyaları denetle
if {![info exists repo]} {
    bolucu_gecikme_kontrol [file normalize [file join [file dirname [info script]] .. .. ..]]
}
