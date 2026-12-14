#!/bin/sh
# Overview sheets from the renders: photo comparison, interior views, bird's-eye + plans.
cd "$(dirname "$0")/.." || exit 1
NODE="${NODE:-$HOME/projects/VibeGame/.tools/node/bin/node}"
mkdir -p sheets
"$NODE" tools/sheet.cjs sheets/01_照片对照.jpg 2 1100 825 \
  "现场照片 A（宴会厅）=photos/hall_a.jpg" "白模 同机位=renders/match_hall_a.png" \
  "现场照片 B（宴会厅）=photos/hall_b.jpg" "白模 同机位=renders/match_hall_b.png" \
  "现场照片（前厅加宽区）=photos/foyer_a.jpg" "白模 同机位=renders/match_foyer_a.png"
"$NODE" tools/sheet.cjs sheets/01b_照片对照_竖图.jpg 4 600 800 \
  "现场照片 C（舞台）=photos/hall_c.jpg" "白模 同机位=renders/match_hall_c.png" \
  "现场照片（走廊）=photos/foyer_b.jpg" "白模 同机位=renders/match_foyer_b.png"
"$NODE" tools/sheet.cjs sheets/02_白模室内视角.jpg 2 1200 720 \
  "宴会厅 后场看舞台=renders/view_hall_to_stage.png" "宴会厅 舞台看后场=renders/view_hall_from_stage.png" \
  "宴会厅 窗墙一侧=renders/view_hall_windows.png" "宴会厅 门与镜面墙一侧=renders/view_hall_doors.png" \
  "前厅走廊 向北（电梯厅）=renders/view_foyer_north.png" "前厅走廊 向南=renders/view_foyer_south.png"
"$NODE" tools/sheet.cjs sheets/03_鸟瞰.jpg 1 1650 1050 \
  "鸟瞰 宴会厅（去掉天花）：T台 2×10 m=renders/bird_hall_wedding.png" \
  "鸟瞰 东南角：宴会厅 + 前厅走廊=renders/bird_southeast.png" \
  "鸟瞰 西北角=renders/bird_northwest.png"
"$NODE" tools/sheet.cjs sheets/04_平面.jpg 2 900 1680 \
  "平面图（1.6 m 高度剖切）=renders/plan_floor_labeled.png" "天花平面（镜像，与平面图同向）=renders/plan_ceiling_labeled.png"
