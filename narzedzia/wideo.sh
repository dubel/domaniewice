#!/bin/sh
# Dwa programy telewizora (web/telewizor.js): pobiera z Wikimedia Commons filmy z domeny publicznej i robi z nich małe, czarno-białe klipy 4:3 w build/wideo.
# To samo dla Unity w build/wideo/unity: VP8, jedyny kodek zapewniony na Linuksie, i dźwięk osobno (Spacer/Telewizor.cs).
# Źródła i licencje: docs/CREDITS.md
set -e; cd "$(dirname "$0")/.."; K=build/wideo; B=https://upload.wikimedia.org/wikipedia/commons
klip() { # nazwa, plik na Commons, filtr obrazu, filtr dźwięku, jakość (crf)
  mkdir -p "$K/zrodla/$1"; Z=$K/zrodla/$1/oryginal.webm
  [ -s "$Z" ] || curl -sfL -A research-script/1.0 -o "$Z" "$B/$2"
  V="$3,scale=480:360,format=gray,format=yuv420p,fps=25" A="loudnorm=I=-20:TP=-2,$4"
  [ -s "$K/$1.webm" ] || ffmpeg -v error -y -i "$Z" -vf "$V" -af "$A" -map_metadata -1 -c:v libvpx-vp9 -crf $5 -b:v 0 -deadline good -cpu-used 3 -row-mt 1 -g 100 \
    -c:a libopus -ac 1 -b:a 40k -ar 48000 "$K/$1.webm"
  [ -s "$K/unity/$1.webm" ] || ffmpeg -v error -y -i "$Z" -map_metadata -1 -vf "$V" -an -c:v libvpx -crf $(($5 / 2)) -b:v 900k -deadline good -cpu-used 3 -threads 4 -g 100 "$K/unity/$1.webm"
  [ -s "$K/unity/$1.ogg" ] || ffmpeg -v error -y -i "$Z" -map_metadata -1 -vn -af "$A" -c:a libvorbis -ac 1 -q:a 3 -ar 48000 "$K/unity/$1.ogg"
}
mkdir -p $K/unity
klip program1 c/c3/Apollo_11_Moonwalk_Montage.webm "crop=ih*4/3:ih,hqdn3d=1" "afade=t=in:d=0.5,afade=t=out:st=119:d=1" 38
klip program2 c/cc/Felix_the_Cat_in_Astronomeous_%281928%29.webm "hqdn3d=4:3:8:6" "afade=t=in:d=0.3" 44
ls -l $K/*.webm $K/unity
