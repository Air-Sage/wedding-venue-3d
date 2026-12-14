// Draw labels and dimension lines over the rendered floor plan, and turn the ceiling plan the right way up.
// usage: node tools/annotate_plan.cjs [renders dir]     (default renders; reads plan_floor.png, plan_ceiling.png if there, summary.json)
const path = require('path'), fs = require('fs');
const sharp = require(path.join(__dirname, 'node_modules', 'sharp'));
const root = path.join(__dirname, '..'), RD = path.join(root, process.argv[2] || 'renders');
const S = JSON.parse(fs.readFileSync(path.join(RD, 'summary.json'), 'utf8'));
const [W, H] = S.plan_view.res, K = Math.max(W, H) / S.plan_view.ortho_scale_m, [CX, CY] = S.plan_view.centre;
const X = (x) => W / 2 + (x - CX) * K, Y = (y) => H / 2 - (y - CY) * K;
const hw = S.hall.width_m / 2, L = S.hall.length_m, [fx0, fx1, ax1] = S.foyer.x, [fyn, ayn, fys] = S.foyer.y;
const INK = '#16324f', RED = '#b3263a', FONT = 'PingFang SC, Heiti SC, Helvetica';
let g = '';
const text = (x, y, s, size = 30, fill = INK, anchor = 'middle', rot = 0) =>
  g += `<text x="${X(x)}" y="${Y(y)}" font-size="${size}" font-family="${FONT}" fill="${fill}" text-anchor="${anchor}" ${rot ? `transform="rotate(${rot} ${X(x)} ${Y(y)})"` : ''} stroke="#ffffff" stroke-width="5" paint-order="stroke" font-weight="600">${s}</text>`;
const dim = (x0, y0, x1, y1, label, off = 0) => {          // dimension line with end ticks
  const ax = X(x0), ay = Y(y0), bx = X(x1), by = Y(y1), horiz = Math.abs(by - ay) < 1;
  g += `<line x1="${ax}" y1="${ay}" x2="${bx}" y2="${by}" stroke="${INK}" stroke-width="3"/>`;
  for (const [px, py] of [[ax, ay], [bx, by]]) g += horiz ? `<line x1="${px}" y1="${py - 14}" x2="${px}" y2="${py + 14}" stroke="${INK}" stroke-width="3"/>` : `<line x1="${px - 14}" y1="${py}" x2="${px + 14}" y2="${py}" stroke="${INK}" stroke-width="3"/>`;
  if (horiz) text((x0 + x1) / 2, y0 + off, label, 30); else text(x0 + off, (y0 + y1) / 2, label, 30, INK, 'middle', -90);
};
// room names
const T = S.wedding.tables;                      // set in the wedding version: the room labels move out of the way of the tables
if (!T) { text(-3.9, -L + 3.2, '宴会厅', 46); text(-3.9, -L + 1.9, `${S.hall.width_m} × ${L} m · 净高约 ${S.hall.ceiling_m} m`, 26); }
else {
  text(-0.5, -L - 3.7, `宴会厅 ${S.hall.width_m} × ${L} m`, 30);
  text(-0.5, -L - 4.8, T.layout === 'airy' ? `圆桌 ${T.count} 桌（两侧各两列错落排布，每桌 ${T.seats} 人）` : `圆桌 ${T.count} 桌（${T.columns} 列 × ${T.rows} 排，每桌 ${T.seats} 人）`, 26);
  text(-0.5, -L - 5.8, `共 ${T.count * T.seats} 位 · 配色：${S.wedding.theme}`, 26);
  text(2.6, -23.3, '花门', 24, RED); text(fx0 + 2.3, -19.5, '签到区', 24, RED, 'middle', -90); }
text(0, -1.0, `舞台 ${S.hall.stage_m[0]} × ${S.hall.stage_m[1]} m`, 24);
text(0, 0.95, `LED 大屏 ${S.hall.led_m[0]} × ${S.hall.led_m[1]} m`, 24);
text(0, -7.0, `T台 ${S.wedding.t_stage_m[0]} × ${S.wedding.t_stage_m[1]} m`, 28, RED, 'middle', -90);
text((fx0 + fx1) / 2, -21.5, '前厅走廊', 40); text((fx0 + fx1) / 2, -22.7, `宽 ${S.foyer.width_m} m`, 26);
text(fx1 - 1.5, S.wedding.photo_y, `留影区 ${S.wedding.photo_area_m[0]} × ${S.wedding.photo_area_m[1]} m`, 26, RED, 'middle', -90);
text((fx0 + ax1) / 2, (ayn + fys) / 2 + 0.3, '前厅加宽区', 34);
text(12.7, 5.6, '电梯厅', 26);
text(-hw - 1.0, -L / 2 + 5.5, '窗墙（每跨两扇窗）', 24, INK, 'middle', -90);
if (!T) text(hw - 0.9, -L / 2 - 6.5, '镜面墙 + 四樘双开门', 24, INK, 'middle', -90);
text(0, -L - 0.75, '后墙（照片未拍到，按推理）', 22);
// dimensions
dim(-hw, -L - 1.9, hw, -L - 1.9, `${S.hall.width_m} m`, -0.95);
dim(-hw - 1.9, 0, -hw - 1.9, -L, `${L} m`, -0.35);
dim(fx0, fyn + 6.2, fx1, fyn + 6.2, `${S.foyer.width_m} m`, 0.35);
dim(ax1 + 1.0, fyn, ax1 + 1.0, fys, `${S.foyer.length_m} m`, 0.9);
// north arrow and scale bar
const nx = X(-hw + 1.2), ny = Y(6.4);
g += `<path d="M ${nx} ${ny - 70} L ${nx - 26} ${ny + 10} L ${nx} ${ny - 8} L ${nx + 26} ${ny + 10} Z" fill="${INK}"/><text x="${nx}" y="${ny + 48}" font-size="30" font-family="${FONT}" fill="${INK}" text-anchor="middle" font-weight="600">北（舞台方向）</text>`;
const sx = X(-hw + 0.5), sy = Y(fys + 0.6);
g += `<rect x="${sx}" y="${sy}" width="${5 * K}" height="12" fill="${INK}"/><rect x="${sx + 5 * K}" y="${sy}" width="${5 * K}" height="12" fill="#fff" stroke="${INK}" stroke-width="2"/>`;
g += `<text x="${sx}" y="${sy + 46}" font-size="26" font-family="${FONT}" fill="${INK}">0</text><text x="${sx + 5 * K}" y="${sy + 46}" font-size="26" font-family="${FONT}" fill="${INK}" text-anchor="middle">5</text><text x="${sx + 10 * K}" y="${sy + 46}" font-size="26" font-family="${FONT}" fill="${INK}" text-anchor="middle">10 m</text>`;
g += `<text x="${sx}" y="${sy - 26}" font-size="24" font-family="${FONT}" fill="${INK}">尺寸由现场照片推算，施工前请现场复核</text>`;
const svg = `<svg xmlns="http://www.w3.org/2000/svg" width="${W}" height="${H}">${g}</svg>`;
(async () => {
  await sharp(path.join(RD, 'plan_floor.png')).composite([{ input: Buffer.from(svg), left: 0, top: 0 }]).png().toFile(path.join(RD, 'plan_floor_labeled.png'));
  if (!fs.existsSync(path.join(RD, 'plan_ceiling.png'))) { console.log('wrote plan_floor_labeled.png'); return; }
  // the ceiling is rendered looking up with south at the top: flip it so it reads like the floor plan
  let c = '';
  const ct = (x, y, s, size = 30) => c += `<text x="${X(x)}" y="${Y(y)}" font-size="${size}" font-family="${FONT}" fill="${INK}" text-anchor="middle" stroke="#ffffff" stroke-width="5" paint-order="stroke" font-weight="600">${s}</text>`;
  ct(0, 1.3, '宴会厅天花：2 列 × 4 排藻井 + 水晶吊灯', 28); ct((fx0 + fx1) / 2 + 2.5, fyn + 6.4, '前厅天花：圆形吊灯成对', 26);
  const svg2 = `<svg xmlns="http://www.w3.org/2000/svg" width="${W}" height="${H}">${c}</svg>`;
  const flipped = await sharp(path.join(RD, 'plan_ceiling.png')).flip().png().toBuffer();
  await sharp(flipped).composite([{ input: Buffer.from(svg2), left: 0, top: 0 }]).png().toFile(path.join(RD, 'plan_ceiling_labeled.png'));
  console.log('wrote plan_floor_labeled.png, plan_ceiling_labeled.png');
})();
