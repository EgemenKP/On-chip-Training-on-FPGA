#!/bin/bash
# =============================================================================
#  gece_kuyrugu.sh — 23/24.11 gece işleri; Claude'suz ve internetsiz çalışır (veri ve kod yerel).
#  - Her adım bitince results/gece/<adim>.bitti yazar; betik yeniden çalıştırılırsa bitenleri atlar.
#  - Bir adım hata verirse kuyruk durmaz, sıradakine geçer (kuyruk.log'da rc görünür).
#  - Shao ağı koşusu (l_shao_ag) yarıda kalmışsa (log 25 dk güncellenmemişse) --devam ile sürdürür.
#  - Sonda results/gece/OZET.txt ve results/gece/BITTI.
#  Elle çalıştırma: "C:\Program Files\Git\usr\bin\bash.exe" gece_kuyrugu.sh   (training/tools/ içinden ya da herhangi bir yerden)
# =============================================================================
cd "$(dirname "$0")/.."   # training/
PY=/c/Python314/python
O=results/gece
mkdir -p "$O"
L=$O/kuyruk.log
log() { echo "$(date '+%F %T') $*" >> "$L"; }
epoch_say() { if [ -f "$1/egri.csv" ]; then echo $(( $(wc -l < "$1/egri.csv") - 1 )); else echo 0; fi; }
adim() {
    local ad=$1; shift
    if [ -f "$O/$ad.bitti" ]; then log "$ad atlandı (daha önce bitti)"; return; fi
    log "$ad başladı"
    "$@" > "$O/$ad.txt" 2>&1
    local rc=$?
    log "$ad bitti rc=$rc"
    [ $rc -eq 0 ] && touch "$O/$ad.bitti"
}

log "kuyruk başladı (pid $$)"
rm -f "$O/BITTI"

# 0) Shao'nun birebir ağı (zaten koşuyor; bitmesini bekle, durmuşsa sürdür)
while [ "$(epoch_say results/l_shao_ag)" -lt 10 ]; do
    son=$(stat -c %Y results/l_shao_ag.log 2>/dev/null || echo 0)
    if [ $(( $(date +%s) - son )) -gt 1500 ]; then
        log "l_shao_ag durmuş görünüyor ($(epoch_say results/l_shao_ag) epoch), --devam ile sürdürülüyor"
        $PY egit.py --ag vgg16like_shao --mod int --mu 2 --epoch 200 --dur 10 --cikti results/l_shao_ag \
            --log results/l_shao_ag.log --devam >> "$L" 2>&1
        log "l_shao_ag sürdürme bitti rc=$?"
    fi
    sleep 60
done
log "l_shao_ag tamam ($(epoch_say results/l_shao_ag) epoch)"

# 1) WG int32 taşma ölçümü (aday 3; eğitim yok)
adim b_wg_tasma $PY diagnostics/olc_wg_tasma.py
# 2) karma testleri (bağımsız geri geçiş + görüntü başına G dahil)
adim test_karma $PY kontrol_karma.py
# 3) Görüntü başına G (aday 2): T1 ayarı + --goruntu_G, 10 epoch
adim kosu_goruntu_G $PY egit.py --mod karma --goruntu_G --epoch 30 --dur 10 --cikti results/l_goruntu_G --log results/l_goruntu_G.log
# 4) Tek yuvarlama (aday 4): T1 ayarı + --grup 0 (LMS grubu = bütün tensör → l = G, yuvarlama bir kez), 10 epoch
adim kosu_tek_yuvarlama $PY egit.py --mod karma --grup 0 --epoch 30 --dur 10 --cikti results/l_tek_yuvarlama --log results/l_tek_yuvarlama.log
# 5) VGG ölçeğinde bit bit, gerçek 32x32 giriş (8x8 hâli 23.11'de PASS); en çok 90 dk
adim c_vgg_olcek32 timeout 5400 $PY kontrol_vgg_olcek.py --h0 32

# Özet
{
    echo "GECE ÖZETİ — $(date '+%F %T')"
    echo "Eşik: 10. epoch test >= %41 (taban: tam int %26,17, T1 %28,24, float %48,50)"
    echo
    for k in l_shao_ag l_goruntu_G l_tek_yuvarlama; do
        if [ -f "results/$k/egri.csv" ]; then
            echo "$k: $(tail -1 results/$k/egri.csv | cut -d, -f1,3 | sed 's/,/. epoch test %/')"
            echo "   eğri: $(cut -d, -f3 results/$k/egri.csv | tail -n +2 | tr '\n' ' ')"
        else
            echo "$k: SONUÇ YOK"
        fi
    done
    echo
    echo "--- WG int32 taşma (b_wg_tasma.txt) ---"; cat "$O/b_wg_tasma.txt" 2>/dev/null | tail -35
    echo
    echo "--- kontrol_karma ---"; grep -E "PASS|FAIL|OZET|Error" "$O/test_karma.txt" 2>/dev/null
    echo
    echo "--- VGG ölçek 32x32 ---"; tail -3 "$O/c_vgg_olcek32.txt" 2>/dev/null
    echo
    echo "--- kuyruk.log ---"; cat "$L"
} > "$O/OZET.txt"
touch "$O/BITTI"
log "kuyruk bitti"
