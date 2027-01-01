/** 动法：缓动、按下、点头、走弧线。都是时刻的纯函数，同一帧怎么渲都一样。 */
import type {P3, UV} from './tokens';

export const clamp = (x: number) => Math.min(1, Math.max(0, x));
export const mix = (a: number, b: number, t: number) => a + (b - a) * t;
export const mix3 = (a: P3, b: P3, t: number): P3 => [mix(a[0], b[0], t), mix(a[1], b[1], t), mix(a[2], b[2], t)];
export const add3 = (a: P3, x: number, y: number, z: number): P3 => [a[0] + x, a[1] + y, a[2] + z];
/** 起步和落定都柔，不过冲。 */
export const soft = (t: number, a: number, d: number) => {
  const x = clamp((t - a) / d);
  return x * x * x * (x * (6 * x - 15) + 10);
};
/** 快出慢停。 */
export const out = (t: number, a: number, d: number) => 1 - (1 - clamp((t - a) / d)) ** 3;
/** 慢起快到，用在插头咬合。 */
export const into = (t: number, a: number, d: number) => clamp((t - a) / d) ** 2.4;
/** 从 a 露面、到 b 退场，两头各 d 帧。 */
export const during = (t: number, a: number, b: number, d = 10) => soft(t, a, d) * (1 - soft(t, b - d, d));
/** 按下再弹起：hit 是到底的那一刻。 */
export const press = (t: number, hit: number) => soft(t, hit - 3, 3) * (1 - soft(t, hit + 2, 6));
/** 起一下又回来：点头、探身。 */
export const nudge = (t: number, a: number, d: number) => Math.sin(Math.PI * clamp((t - a) / d)) ** 2;
/** 几个动作一个接一个：想在 want 的时刻做，但跟前一个至少隔 gap 帧，挤了就往后让。英文念得快，词跟词挨得近时靠它。 */
export const spaced = (want: number[], gap: number[]) => want.reduce<number[]>((s, w, i) => [...s, i ? Math.max(w, s[i - 1] + gap[i - 1]) : w], []);
/** 光标半秒一闪。 */
export const blink = (f: number) => Math.floor(f / 15) % 2 === 0;
/** 打字打到第几个。 */
export const typed = (f: number, n: number, a: number, d: number) => Math.round(n * clamp((f - a) / d));
/** 一串路点：[到达的帧, 画面坐标]；两点之间走一道微微拱起的弧。 */
export const glide = (t: number, keys: [number, UV][], arc = 26): UV => {
  let i = 0;
  while (i < keys.length - 1 && t >= keys[i + 1][0]) {
    i++;
  }
  if (t <= keys[0][0] || i === keys.length - 1) {
    return keys[t <= keys[0][0] ? 0 : i][1];
  }
  const [[a, p], [b, q]] = [keys[i], keys[i + 1]];
  const s = soft(t, a, b - a);
  const far = Math.min(1, Math.hypot(q[0] - p[0], q[1] - p[1]) / 500);
  return [mix(p[0], q[0], s), mix(p[1], q[1], s) - Math.sin(Math.PI * s) * arc * far];
};
/** 三维里的一道弧，a、b 是中间两个拉手。 */
export const bez = (p: P3, a: P3, b: P3, q: P3, s: number): P3 => {
  const [u, v, w] = [mix3(p, a, s), mix3(a, b, s), mix3(b, q, s)];
  return mix3(mix3(u, v, s), mix3(v, w, s), s);
};
