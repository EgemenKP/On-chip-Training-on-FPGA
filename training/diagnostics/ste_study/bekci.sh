#!/bin/bash
# Koşu bekçisi: anormallikte (yavaş epoch, takılma, hata, süreç ölümü) veya bitişte tek satır yazıp çıkar.
# Kullanım: bash bekci.sh <koşu klasörü> [epoch sınırı s] [takılma sınırı s]
T=$1; SINIR=${2:-300}; TAKILMA=${3:-420}
CSV=$T/egri.csv; OUT="$T.out $T.log"   # --log ile hatalar .log'a gider (26.11 kör nokta)
son_ep=$(tail -1 "$CSV" | cut -d, -f1); son_degisim=$(date +%s)
while true; do
  sleep 30
  if cat $OUT 2>/dev/null | grep -qE "Traceback|Error|out of memory"; then
    echo "HATA $(date +%H:%M): $(cat $OUT 2>/dev/null | grep -E 'Traceback|Error|out of memory' | tail -1)"; exit 1; fi
  if cat $OUT 2>/dev/null | grep -q "SAGLIK.*ALARM\|SAGLIK DUR"; then
    echo "SAGLIK $(date +%H:%M): $(cat $OUT 2>/dev/null | grep 'SAGLIK.*ALARM\|SAGLIK DUR' | tail -1)"; exit 5; fi
  satir=$(tail -1 "$CSV"); ep=$(echo "$satir" | cut -d, -f1); sure=$(echo "$satir" | cut -d, -f5)
  simdi=$(date +%s)
  if [ "$ep" != "$son_ep" ]; then
    son_ep=$ep; son_degisim=$simdi
    if [ "$ep" -ge "${BITIS:-200}" ]; then echo "BITTI $(date +%H:%M): $satir"; exit 0; fi
    if [ "$sure" -gt "$SINIR" ]; then echo "YAVAS $(date +%H:%M): epoch $ep, $sure s (sınır $SINIR)"; exit 2; fi
  fi
  if ! tasklist | grep -qi "python.exe.*[0-9]\{3,\}\.[0-9]\{3\} K"; then
    echo "SUREC YOK $(date +%H:%M): son epoch $son_ep"; exit 3; fi
  if [ $((simdi - son_degisim)) -gt "$TAKILMA" ]; then
    echo "YAVAS/TAKILDI $(date +%H:%M): epoch $son_ep'ten sonra $((simdi - son_degisim)) s yeni epoch yok"; exit 4; fi
done
