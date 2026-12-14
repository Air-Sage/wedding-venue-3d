#!/bin/sh
# Overview sheets of the wedding version (champagne scheme). Pictures come from renders_wedding/final (finished with tools/polish.cjs).
cd "$(dirname "$0")/.." || exit 1
NODE="${NODE:-$HOME/projects/VibeGame/.tools/node/bin/node}"
R=renders_wedding/final
mkdir -p sheets
# W0: the planner's references, the model render of the same spot, and the AI-finished picture made from that render
X=fx/final
if [ -s "$X/wed_photo.jpg" ] && [ -s "$X/wed_stage.jpg" ] && [ -s "$X/wed_signin.jpg" ]; then
  "$NODE" tools/sheet.cjs sheets/W0_香槟色_对照参考图.jpg 3 1000 640 \
    "参考图 · 留影区=refs/ref_photo_area.jpg" "模型渲染 · 留影区（走廊东墙，3 × 5 m）=$R/wed_photo.jpg" "精修效果图 · 留影区=$X/wed_photo.jpg" \
    "参考图 · 舞台与T台=refs/ref_stage.jpg" "模型渲染 · 舞台与T台（T台 2 × 10 m）=$R/wed_stage.jpg" "精修效果图 · 舞台与T台=$X/wed_stage.jpg" \
    "参考图 · 签到区=refs/ref_signin.jpg" "模型渲染 · 签到区=$R/wed_signin.jpg" "精修效果图 · 签到区=$X/wed_signin.jpg"
else
  "$NODE" tools/sheet.cjs sheets/W0_香槟色_对照参考图.jpg 2 1200 720 \
    "参考图 · 留影区=refs/ref_photo_area.jpg" "模型渲染 · 留影区（走廊东墙，3 × 5 m）=$R/wed_photo.jpg" \
    "参考图 · 舞台与T台=refs/ref_stage.jpg" "模型渲染 · 舞台与T台（T台 2 × 10 m）=$R/wed_stage.jpg" \
    "参考图 · 签到区=refs/ref_signin.jpg" "模型渲染 · 签到区=$R/wed_signin.jpg"
fi
"$NODE" tools/sheet.cjs sheets/W1_香槟色_宴会厅.jpg 2 1200 720 \
  "T台尽头看舞台=$R/wed_stage.jpg" "花门入场（新人第一眼）=$R/wed_aisle.jpg" \
  "后场高处总览=$R/wed_overview.jpg" "宾客席侧看T台与舞台=$R/wed_stage_side.jpg" \
  "宾客席间=$R/wed_tables.jpg" "桌面细节=$R/wed_table_close.jpg" \
  "舞台回望全场=$R/view_hall_from_stage.jpg" "鸟瞰（去掉天花）=$R/bird_hall_wedding.jpg"
"$NODE" tools/sheet.cjs sheets/W2_香槟色_前厅.jpg 2 1200 720 \
  "留影区 正面=$R/wed_photo.jpg" "留影区 侧看=$R/wed_photo_side.jpg" \
  "留影区 中心花艺近景=$R/wed_photo_close.jpg" "签到区 正面=$R/wed_signin.jpg" \
  "签到区 侧看=$R/wed_signin_side.jpg" "前厅走廊 向北：左签到区，右留影区=$R/view_foyer_north.jpg"
"$NODE" tools/sheet.cjs sheets/W3_香槟色_总览.jpg 1 1650 1050 "鸟瞰 东南角：宴会厅 + 前厅=$R/bird_southeast.jpg"
"$NODE" tools/sheet.cjs sheets/W4_香槟色_平面.jpg 1 990 1680 "婚礼布置平面图（1.6 m 高度剖切）=$R/plan_floor_labeled.jpg"
# W5: the three lighting presets of lighting.json, same two viewpoints
if [ -s "$R/wed_overview_bright.jpg" ] && [ -s "$R/wed_overview_ceremony.jpg" ]; then
  "$NODE" tools/sheet.cjs sheets/W5_香槟色_灯光对比.jpg 3 1000 600 \
    "喜宴暖金（默认）：主灯留一成、灯槽暖光、星光烛光全开=$R/wed_overview.jpg" "仪式追光：主灯压暗，只留追光和星光=$R/wed_overview_ceremony.jpg" "全场亮灯：看布局=$R/wed_overview_bright.jpg" \
    "喜宴暖金=$R/wed_stage.jpg" "仪式追光=$R/wed_stage_ceremony.jpg" "全场亮灯=$R/wed_stage_bright.jpg"
fi
# W7: before and after the change from mostly-white to champagne gold in several depths (the earlier pictures are kept in archive/)
OLD="archive/香槟色_第二版（暖金，白色偏多）/renders_final"
if [ -s "$OLD/wed_stage.jpg" ]; then
  "$NODE" tools/sheet.cjs sheets/W7_香槟色_改色前后对比.jpg 2 1200 720 \
    "改色前：白色偏多=$OLD/wed_stage.jpg" "改色后：香槟金，不留白色=$R/wed_stage.jpg" \
    "改色前=$OLD/wed_photo.jpg" "改色后=$R/wed_photo.jpg" \
    "改色前=$OLD/wed_signin.jpg" "改色后=$R/wed_signin.jpg" \
    "改色前=$OLD/wed_table_close.jpg" "改色后=$R/wed_table_close.jpg"
fi
# W8: the red-and-gold alternative (build with --accent=red), kept for comparison
if [ -s "$R/wed_stage_red.jpg" ] && [ -s "$R/wed_photo_red.jpg" ]; then
  "$NODE" tools/sheet.cjs sheets/W8_备选_红金方案对比.jpg 2 1200 720 \
    "现方案：香槟金=$R/wed_stage.jpg" "备选：红金=$R/wed_stage_red.jpg" \
    "现方案=$R/wed_aisle.jpg" "备选=$R/wed_aisle_red.jpg" \
    "现方案=$R/wed_photo.jpg" "备选=$R/wed_photo_red.jpg" \
    "现方案=$R/wed_table_close.jpg" "备选=$R/wed_table_close_red.jpg"
fi
# AI-finished pictures (Codex redraws of the renders; lettering added locally), where they exist
set --
for p in "留影区=wed_photo" "舞台与T台=wed_stage" "签到区=wed_signin" "花门入场=wed_aisle" "全场总览=wed_overview" "宾客席间=wed_tables" "桌面细节=wed_table_close"; do
  n="${p#*=}"; [ -s "$X/$n.jpg" ] && set -- "$@" "精修效果图 · ${p%%=*}=$X/$n.jpg"
done
[ $# -gt 0 ] && "$NODE" tools/sheet.cjs sheets/W6_香槟色_精修效果图.jpg 2 1200 800 "$@"
exit 0
