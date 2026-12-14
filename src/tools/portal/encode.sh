#!/bin/sh
# H.264 streaming copies. Keep the source audio and frame count.
set -eu
cd "$(dirname "$0")/../.."
codec="${FFMPEG:-ffmpeg}"
out="${1:-film/web}"
mkdir -p "$out"
encode(){
  "$codec" -hide_banner -nostdin -y -threads 2 -i "$1" \
   -map 0:v:0 -map 0:a:0 -map_metadata -1 -c:v libx264 -pix_fmt yuv420p \
   -profile:v high -level:v 4.1 -crf "$2" -preset slow -threads:v 2 \
   -maxrate "$3" -bufsize "$4" -g "$5" -force_key_frames "$6" \
   -colorspace bt709 -color_trc bt709 -color_primaries bt709 -color_range tv \
   -video_track_timescale 24000 -movflags +faststart -c:a copy -metadata title="$7" \
   "$out/$8.tmp.mp4"
  mv "$out/$8.tmp.mp4" "$out/$8.mp4"
}
encode film/output/良辰_婚礼穿越_1080p.mp4 17.6 11600k 15800k 48 '0,4.5,10.5,15,36,40.5,45,51' '良辰 · 香槟色婚礼' web-1080p
encode film/output/剪辑素材/良辰_入席长镜头_21秒.mp4 17.5 10200k 14000k 36 '0,4,10,14,18.5' '良辰 · 入席长镜头' web-take
