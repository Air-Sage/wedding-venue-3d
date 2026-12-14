#!/bin/sh
# Overview sheets of the textured version: photo comparison, interior views, bird's-eye + plan.
cd "$(dirname "$0")/.." || exit 1
NODE="${NODE:-$HOME/projects/VibeGame/.tools/node/bin/node}"
R=renders_textured
mkdir -p sheets
"$NODE" tools/sheet.cjs sheets/T1_材质版_照片对照.jpg 2 1100 825 \
  "现场照片 A（宴会厅）=photos/hall_a.jpg" "材质版 同机位=$R/match_hall_a.png" \
  "现场照片 B（宴会厅）=photos/hall_b.jpg" "材质版 同机位=$R/match_hall_b.png" \
  "现场照片（前厅加宽区）=photos/foyer_a.jpg" "材质版 同机位=$R/match_foyer_a.png"
"$NODE" tools/sheet.cjs sheets/T1b_材质版_照片对照_竖图.jpg 4 600 800 \
  "现场照片 C（舞台）=photos/hall_c.jpg" "材质版 同机位=$R/match_hall_c.png" \
  "现场照片（走廊）=photos/foyer_b.jpg" "材质版 同机位=$R/match_foyer_b.png"
"$NODE" tools/sheet.cjs sheets/T2_材质版_室内视角.jpg 2 1200 720 \
  "宴会厅 后场看舞台=$R/view_hall_to_stage.png" "宴会厅 舞台看后场=$R/view_hall_from_stage.png" \
  "宴会厅 窗墙一侧=$R/view_hall_windows.png" "宴会厅 门与镜面墙一侧=$R/view_hall_doors.png" \
  "前厅走廊 向北（电梯厅）=$R/view_foyer_north.png" "前厅走廊 向南=$R/view_foyer_south.png"
"$NODE" tools/sheet.cjs sheets/T3_材质版_鸟瞰.jpg 1 1650 1050 \
  "鸟瞰 宴会厅（去掉天花）：T台 2×10 m=$R/bird_hall_wedding.png" \
  "鸟瞰 东南角：宴会厅 + 前厅走廊=$R/bird_southeast.png" \
  "鸟瞰 西北角=$R/bird_northwest.png"
"$NODE" tools/sheet.cjs sheets/T4_材质版_平面.jpg 1 990 1680 "材质版平面图（1.6 m 高度剖切）=$R/plan_floor_labeled.png"
