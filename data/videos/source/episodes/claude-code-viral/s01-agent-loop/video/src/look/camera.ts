/** 移轴镜头：竖着的面不歪，画面上某一点钉在哪、那里一单位多少像素，直接写。 */
import {mix, mix3, soft} from './move';
import {look} from './tokens';
import type {P3, UV} from './tokens';

const [W, H] = look.size;
/** p 落在画面 uv 处，那里每单位 k 像素；e、a 是俯角和偏角的斜率，d 是机位离 p 多远；ap 是光圈，fz 是对焦的深度。 */
export type Cam = {p: P3; k: number; uv: UV; e: number; a: number; d: number; ap: number; fz: number};
export const cam = (c: Partial<Cam> & Pick<Cam, 'p' | 'k'>): Cam => ({uv: [W / 2, H / 2], e: 0.435, a: 0, d: 92, ap: 0, fz: c.p[2], ...c});
/** 平铺在桌上的东西从上往下拍，字不会歪。 */
export const above = (c: Partial<Cam> & Pick<Cam, 'p' | 'k'>): Cam => cam({e: 1, d: 300, ...c});
export const mixCam = (x: Cam, y: Cam, t: number): Cam => ({
  p: mix3(x.p, y.p, t),
  k: Math.exp(mix(Math.log(x.k), Math.log(y.k), t)),
  uv: [mix(x.uv[0], y.uv[0], t), mix(x.uv[1], y.uv[1], t)],
  e: mix(x.e, y.e, t),
  a: mix(x.a, y.a, t),
  d: mix(x.d, y.d, t),
  ap: mix(x.ap, y.ap, t),
  fz: mix(x.fz, y.fz, t),
});
export type Move = [from: number, to: number, c: Cam];
/** 一镜的机位：从 first 起，一段段挪过去；slow 是每帧极慢的推近，每到一个新机位重新算，不会越积越多。 */
export const travel = (t: number, t0: number, first: Cam, moves: Move[] = [], slow = 0.00016): Cam => {
  const drift = (c: Cam, a: number): Cam => ({...c, k: c.k * (1 + slow * Math.max(0, t - a))});
  let c = drift(first, t0);
  for (const [a, b, m] of moves) {
    c = mixCam(c, drift(m, a), soft(t, a, b - a));
  }
  return c;
};
/** 机位、焦距、画面平移量。 */
export const solve = (c: Cam) => {
  const f = c.k * c.d;
  return {f, x: c.p[0] + c.a * c.d, y: c.p[1] + c.e * c.d, z: c.p[2] + c.d, s: [W / 2 - c.a * f - c.uv[0], H / 2 + c.e * f - c.uv[1]] as UV};
};
/** 三维里一点落在画面哪里。 */
export const proj = (c: Cam, q: P3): UV => {
  const {f, x, y, z, s} = solve(c);
  return [W / 2 - s[0] + ((q[0] - x) * f) / (z - q[2]), H / 2 - s[1] - ((q[1] - y) * f) / (z - q[2])];
};
/** 画面上一点，放回深度 z 的那个平面。 */
export const unproj = (c: Cam, uv: UV, qz: number): P3 => {
  const {f, x, y, z, s} = solve(c);
  return [x + ((uv[0] - W / 2 + s[0]) * (z - qz)) / f, y - ((uv[1] - H / 2 + s[1]) * (z - qz)) / f, qz];
};
