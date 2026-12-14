#!/bin/sh
# Rebuild the model, render every view and remake the overview sheets.
#   sh build.sh            white-box version  -> venue_whitebox.*, renders/, sheets/01..04
#   sh build.sh textured   textured version   -> venue_textured.*, renders_textured/, sheets/T1..T4
#   sh build.sh wedding    wedding set-up     -> venue_wedding.*, renders_wedding/ (+ final/), sheets/W0..W7
#                          (champagne scheme; lighting from lighting.json, two views also in the other lighting presets)
#   sh build.sh web        web model of the wedding set-up -> web/model/, and the single-file local page
# Needs Blender in /Applications and the portable Node used by the other projects.
cd "$(dirname "$0")" || exit 1
BLENDER="${BLENDER:-/Applications/Blender.app/Contents/MacOS/Blender}"
NODE="${NODE:-$HOME/projects/VibeGame/.tools/node/bin/node}"
S="${SAMPLES:-80}"
mkdir -p renders renders_textured renders_wedding sheets logs
run() { log="$1"; shift; "$BLENDER" -b --factory-startup -P scripts/build_venue.py -- "$@" > "$log" 2>&1 || { tail -20 "$log"; exit 1; }; }
case "$1" in
textured)
  "$NODE" tools/prep_tex.cjs || exit 1
  run logs/build_tex.log --textured --render --samples="$S"
  "$NODE" tools/annotate_plan.cjs renders_textured || exit 1
  sh tools/make_sheets_textured.sh;;
wedding)
  "$NODE" tools/prep_tex.cjs || exit 1
  W="${SAMPLES:-64}"
  run logs/build_wed.log --wedding --render --samples="$W"                                   # the default lighting preset of lighting.json
  run logs/build_wed_bright.log --wedding --light=bright --render --samples="$W" --only=wed_overview,wed_stage,plan_floor
  run logs/build_wed_ceremony.log --wedding --light=ceremony --render --samples="$W" --only=wed_overview,wed_stage
  run logs/build_wed_red.log --wedding --accent=red --render --samples="$W" --only=wed_stage,wed_aisle,wed_photo,wed_table_close   # the red-and-gold alternative, for comparison only
  run logs/build_wed_notext.log --wedding --notext --render --samples="$W" --only=wed_photo,wed_signin          # for tools/gen_fx.sh: no names leave this Mac
  cp renders_wedding/plan_floor_bright.png renders_wedding/plan_floor.png          # the plan reads better with the house lights on
  "$NODE" tools/annotate_plan.cjs renders_wedding || exit 1
  "$NODE" tools/polish.cjs renders_wedding renders_wedding/final || exit 1
  sh tools/make_sheets_wedding.sh;;
web)
  run logs/build_wed_web.log --wedding --web
  "$NODE" tools/make_local.mjs;;
*)
  run logs/build.log --render --samples="${SAMPLES:-72}"
  "$NODE" tools/annotate_plan.cjs renders || exit 1
  sh tools/make_sheets.sh;;
esac
