// Find the camera pose (x, y, z, yaw, pitch) that best reprojects known model points onto photo pixels.
// The four corners of the LED wall are used: their real positions come from the model sizes.
// usage: node tools/fitcam.cjs      (prints one line per photo, to paste into build_venue.py)
const LED = { W: 8.0, Z0: 0.55, H: 2.9 };
const P = { TL: [-LED.W / 2, 0, LED.Z0 + LED.H], TR: [LED.W / 2, 0, LED.Z0 + LED.H], BL: [-LED.W / 2, 0, LED.Z0], BR: [LED.W / 2, 0, LED.Z0] };
const jobs = [
  { name: 'match_hall_a', w: 2000, h: 1500, f: 1390, z: 1.40, start: [2.3, -17.8, -4, 5.3],
    px: { TL: [626, 724], TR: [1243, 721], BL: [625, 943], BR: [1243, 947] } },
  { name: 'match_hall_b', w: 2000, h: 1500, f: 1390, z: 1.45, start: [4.5, -17.8, -29.5, 8.8],
    px: { TL: [1100.7, 819.6], TR: [1660.6, 817.6], BL: [1100.7, 1023], BR: [1660.6, 1041.6] } },
  { name: 'match_hall_c', w: 1280, h: 1706, f: 1186, z: 1.40, start: [0.5, -12.7, -2, -3.3],
    px: { TL: [229, 612.5], TR: [975, 575.4], BL: [229, 866], BR: [975, 862] } },
];
function project(c, f, w, h, z, p) {
  const [x, y, yawD, pitD] = c, yw = yawD * Math.PI / 180, pt = pitD * Math.PI / 180;
  const fw = [Math.sin(yw) * Math.cos(pt), Math.cos(yw) * Math.cos(pt), Math.sin(pt)];
  const rt = [Math.cos(yw), -Math.sin(yw), 0];
  const up = [rt[1] * fw[2] - rt[2] * fw[1], rt[2] * fw[0] - rt[0] * fw[2], rt[0] * fw[1] - rt[1] * fw[0]];
  const d = [p[0] - x, p[1] - y, p[2] - z];
  const zc = d[0] * fw[0] + d[1] * fw[1] + d[2] * fw[2];
  const xc = d[0] * rt[0] + d[1] * rt[1] + d[2] * rt[2], yc = d[0] * up[0] + d[1] * up[1] + d[2] * up[2];
  return [w / 2 + f * xc / zc, h / 2 - f * yc / zc];
}
for (const j of jobs) {
  const err = (c) => Object.keys(P).reduce((s, k) => { const q = project(c, j.f, j.w, j.h, j.z, P[k]); return s + (q[0] - j.px[k][0]) ** 2 + (q[1] - j.px[k][1]) ** 2; }, 0);
  let c = j.start.slice(), e = err(c), step = [1, 1, 3, 2];
  for (let it = 0; it < 4000; it++) {               // plain coordinate search with shrinking steps
    let better = false;
    for (let i = 0; i < 4; i++) for (const s of [1, -1]) {
      const t = c.slice(); t[i] += s * step[i]; const te = err(t);
      if (te < e) { c = t; e = te; better = true; }
    }
    if (!better) { step = step.map(v => v * 0.6); if (step[0] < 1e-4) break; }
  }
  console.log(`${j.name}: pos (${c[0].toFixed(2)}, ${c[1].toFixed(2)}, ${j.z}), yaw ${c[2].toFixed(2)}, pitch ${c[3].toFixed(2)}, rms ${Math.sqrt(e / 8).toFixed(1)} px`);
}
