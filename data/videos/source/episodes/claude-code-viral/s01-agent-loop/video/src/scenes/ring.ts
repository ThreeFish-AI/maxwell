/** 「线圈桌子」：Claude 牌子、聊天窗口、笔记本摆成一圈，前面一对插头插座。插上，程序就替你来回搬。
 *  1-A、1-C 到 2-F、4-A 都在这张桌子上拍，每一镜只写时刻表。 */
import type * as THREE from 'three';
import {add3, bez, blink, Bubble, cam, Chat, clamp, claude, Cord, glide, into, Laptop, mix, mix3, nudge, out, plug, pointer, press, proj, put, socket, soft, stage, typed, unproj} from '../look';
import type {Cam, Card, Clock, P3, Show} from '../look';
import {CHAT, CMD, COMPUTER, FILES, MODEL, PROGRAM, YOU} from './common';

const DEG = Math.PI / 180;
/** Claude 牌子的位置和大小，插头的大小和离桌高度。 */
const [TX, TZ, TS] = [-17.6, 3.4, 12];
const [K, Y] = [1.02, 1.45];
const SIDE = TX + TS / 2 - 0.05;
const PORT: P3 = [9.1, 0.62, 3.2];
/** 气泡从牌子的这里冒出来。 */
const MOUTH: P3 = [TX + 1.5, 7.4, TZ - 5];
export const [AT_MODEL, AT_PLUG, AT_COMPUTER] = [TX, -0.9, 16.8];

/** 机位：全景、只看牌子、牌子和窗口、再带上插头、笔记本（空着和在跑）、插头合上、插头特写、窗口和牌子、只看窗口、俯看一整圈。 */
export const EYE = {
  wide: cam({p: [0, 0, 8], k: 36, uv: [960, 828]}),
  tile: cam({p: [-13.4, 0, 3.4], k: 47, uv: [900, 818]}),
  pair: cam({p: [-9, 0, 0], k: 44.3, uv: [960, 735]}),
  near: cam({p: [-6, 0, 0], k: 45.2, uv: [960, 750]}),
  idle: cam({p: [9.6, 0, 2], k: 45, uv: [960, 770]}),
  desk: cam({p: [9.8, 0, 0], k: 44, uv: [960, 732]}),
  join: cam({p: [-0.9, 1.4, 6.3], k: 54, uv: [960, 668], ap: 0.35}),
  plug: cam({p: [-1.2, 1.4, 6.3], k: 57, uv: [960, 706], ap: 0.35}),
  chat: cam({p: [-2.4, 0, 0], k: 40.5, uv: [960, 780]}),
  talk: cam({p: [-1, 8.1, -9], k: 68, uv: [985, 662]}),
  rise: cam({p: [0, 0, 10], k: 28.8, uv: [960, 868], e: 0.8}),
};

/** 窗口里的一句话。怎么来的：一开始就在、你递进来、从 Claude 嘴边冒出来、从电脑屏幕飞过来；a 是出发的帧（你递进来的是放手的帧）。 */
export type Say = {b: Bubble; how: 'here' | 'hand' | 'mouth' | 'screen'; a: number};
const FLY = {here: 0, hand: 0, mouth: 32, screen: 30};
/** 四段线：牌子到插头、插座到电脑、电脑到窗口、窗口到牌子。 */
export type Leg = 'out' | 'run' | 'back' | 'ask';
export type Plan = {
  view: (t: number) => Cam;
  /** 插头和插座：0 散在桌上，0.5 对准了，1 咬合。 */
  joint?: (t: number) => number;
  /** 窗口里先后来的话；换一批，就先把上一批清掉。 */
  talk: {from: number; says: Say[]}[];
  /** 终端里先后跑几次命令：开始打字、按回车、出结果的帧。 */
  runs?: {type: number; hit: number; files: number}[];
  /** 在线上走的包：哪一段、几时出发、走几帧、过后还亮多久。 */
  go?: [leg: Leg, a: number, d: number, stay?: number][];
  /** 整圈的箭头亮几成。 */
  live?: (t: number) => number;
  /** 后面两段线长到几成，没插上之前是没有的。 */
  grown?: (t: number) => [back: number, ask: number];
  /** 循环停下：箭头滑两步，停住，灭掉。 */
  halt?: number;
  /** 牌子往前探、点头，各几成。 */
  lean?: (t: number) => number;
  nod?: (t: number) => number;
  /** 弹出来的小牌子；at 给出窗口里每条话现在在哪。 */
  tags?: {o: THREE.Object3D; p: P3 | ((at: P3[]) => P3); a: number; b: number}[];
  /** 翻回去看窗口里说过的话：几时翻。 */
  back?: number;
  /** 念到哪句话，那条气泡鼓一下。 */
  bump?: [b: Bubble, a: number][];
  /** 三样东西的名字几时露面。 */
  named?: (t: number) => {model?: number; program?: number; computer?: number};
} & Pick<Show, 'chapter' | 'card'>;

type Pose = {x: number; y: number; z: number; r: number};
const mixP = (u: Pose, v: Pose, s: number): Pose => ({x: mix(u.x, v.x, s), y: mix(u.y, v.y, s), z: mix(u.z, v.z, s), r: mix(u.r, v.r, s)});
/** 插头和插座：散着、对准、咬合时各在哪。 */
const LIE: [Pose, Pose] = [{x: -2.5, y: Y, z: 5.6, r: -10}, {x: 2.6, y: Y, z: 5.6, r: 30}];
const AIM: [Pose, Pose] = [{x: -2.35, y: Y + 0.55, z: 6.3, r: 0}, {x: 0.6, y: Y + 0.55, z: 6.3, r: 0}];
const SET: [Pose, Pose] = [{x: -0.9, y: Y, z: 6.3, r: 0}, {x: -0.85, y: Y, z: 6.3, r: 0}];
const pair = (m: number) => [0, 1].map((i) => (m < 0.5 ? mixP(LIE[i], AIM[i], m * 2) : mixP(AIM[i], SET[i], m * 2 - 1))) as [Pose, Pose];
/** 线从插头尾巴后面 d 处进来。 */
const tail = (p: Pose, dir: 1 | -1, d: number): P3 => [p.x + dir * d * K * Math.cos(p.r * DEG), p.y, p.z - dir * d * K * Math.sin(p.r * DEG)];
/** 小牌子弹出来，再收回去。 */
export const pop = (o: THREE.Object3D, p: P3, t: number, a: number, b: number) => {
  const u = out(t, a, 9) * (1 - soft(t, b, 8));
  o.visible = u > 0.01;
  put(o, add3(p, 0, -0.4 * (1 - u), 0)).scale.setScalar(Math.max(0.01, u));
};

export const ring = (c: Clock, plan: Plan): Show => {
  const {view, talk, joint = () => 1, runs = [], go = [], live = () => 0, grown = () => [1, 1], halt = Infinity, lean = () => 0, nod = () => 0, tags = [], back = Infinity, bump = []} = plan;
  const scene = stage();
  const tile = claude(TS);
  const panel = new Chat(c.t(CHAT));
  put(panel.g, [-1, 0, -9]);
  const lap = new Laptop();
  put(lap.g, [AT_COMPUTER, 0, 1.2]);
  const [P, S] = [plug(K), socket(K)];
  // 后面两根往纵深走，看着短，箭头拉长才像箭头
  const cord = {out: new Cord(0.4, '', [true, false]), run: new Cord(0.4, '', [false, true]), back: new Cord(0.4, '', [true, true], 1.4), ask: new Cord(0.4, '', [true, true], 2)};
  const me = pointer(c.t(YOU));
  const says = talk.flatMap((x) => x.says);
  scene.add(tile, panel.g, lap.g, P, S, ...Object.values(cord).map((x) => x.g), me, ...says.map((x) => x.b.g), ...tags.map((x) => x.o));
  const screen = lap.spot(9.4, 2, 0.5);

  /** 牌子上的一点，跟着它往前探。 */
  const onTile = (t: number, x: number, y: number, z: number): P3 => {
    const l = lean(t);
    const [cs, sn] = [Math.cos(-l * 0.12), Math.sin(-l * 0.12)];
    return [TX + l * 1.5 + x * cs - y * sn, l * 0.1 + x * sn + y * cs, TZ + z];
  };
  /** 这一段线上的包走到几成，不在路上就是 -1。 */
  const lump = (leg: Leg, t: number) => go.filter(([g, a, d]) => g === leg && t >= a && t <= a + d).map(([, a, d]) => mix(-0.02, 1.02, (t - a) / d))[0] ?? -1;
  const lit = (leg: Leg, t: number) => go.reduce((s, [g, a, d, stay = 0]) => (g === leg ? s + soft(t, a - 4, 6) * (1 - soft(t, a + d + stay, 14)) : s), 0);

  /** 第 k 批话在 t 这一刻各在哪、多大。 */
  const place = (k: number, t: number) => {
    const list = talk[k].says.map((x) => ({b: x.b, a: x.how === 'here' ? -99 : x.a + FLY[x.how] - 4}));
    const at = panel.feed(list, t);
    if (t < back) {
      return at;
    }
    // 翻回去看：退到最后一条来之前的样子，最后一条滑出下沿
    const n = list.length - 1;
    const old = panel.feed(list.slice(0, n), t);
    const u = soft(t, back, 26);
    const down = old[n - 1].p[1] - at[n - 1].p[1];
    return at.map((x, i) => (i === n ? {p: add3(x.p, 0, down * u, 0), s: 1 - soft(u, 0.2, 0.5)} : {p: x.s > 0 ? mix3(x.p, old[i].p, u) : add3(old[i].p, 0, -down * (1 - u), 0), s: Math.max(x.s, soft(u, 0.3, 0.6))}));
  };

  return {
    scene,
    chapter: plan.chapter,
    card: plan.card,
    names: (t) => {
      const o = plan.named?.(t) ?? {};
      return [{t: c.t(MODEL), x: TX, z: TZ, o: o.model ?? 0}, {t: c.t(PROGRAM), x: AT_PLUG, z: 6.3, o: o.program ?? 0}, {t: c.t(COMPUTER), x: AT_COMPUTER, z: 6, o: o.computer ?? 0}];
    },
    shape: (f) => {
      const t = f + 0.25;
      const wiped = talk.filter((x) => t >= x.from).pop()?.from ?? 0;
      const r = runs.filter((x) => f >= x.type && x.type >= wiped).pop();
      if (!r) {
        lap.show(['$'], blink(f) ? [2, 0] : undefined);
      } else {
        const n = typed(f, CMD.length, r.type, 16);
        const rows = f < r.files ? 0 : 1 + Math.min(2, Math.floor((f - r.files) / 5));
        lap.show([`$ ${CMD.slice(0, n)}`, ...FILES.slice(0, rows)], f < r.hit + 3 ? [2 + n, 0] : undefined);
      }
      const m = joint(t);
      const [p, s] = pair(m);
      const [p1, p2, s1, s2] = [tail(p, -1, 4.4), tail(p, -1, 5.5), tail(s, 1, 4.4), tail(s, 1, 5.5)];
      const half = TS / 2 - 0.05;
      const [gb, ga] = grown(t);
      cord.out.shape([onTile(t, half, 2.9, -0.7), onTile(t, half + 1.6, 2.55, -0.5), [SIDE + 2.6, mix(1.35, 1.1, m), TZ + mix(0.7, 1.4, m)], [p2[0] - 0.8, 1.15 + (p.y - Y) * 0.6, p2[2] - 0.5], p2, p1], 1, lump('out', f));
      cord.run.shape([s1, s2, [mix(7.6, s2[0] + 1.2, m), mix(1.1, 1, m) + (s.y - Y) * 0.6, mix(2.9, 5.8, m)], [mix(8.3, 7.7, m), 0.72, mix(3, 5, m)], PORT], 1, lump('run', f));
      cord.back.shape([[9.1, 0.62, -1], [7.6, 0.5, -1.9], [5.6, 0.42, -4], [4.9, 0.85, -7.7]], gb, lump('back', f));
      cord.ask.shape([[-6.6, 0.85, -7.7], [-7.2, 0.42, -4.8], [-8.6, 1.3, -0.9], onTile(t, half + 1.5, 4.5, -1.4), onTile(t, half, 5.2, -1.2)], ga, lump('ask', f));
    },
    pose: (t) => {
      const v = view(t);
      panel.clip(v);
      const l = lean(t);
      put(tile, [TX + l * 1.5, l * 0.1, TZ]).rotation.set(nod(t) * 0.07, 0, -l * 0.12);
      const [p, s] = pair(joint(t));
      put(P, [p.x, p.y, p.z]).rotation.y = p.r * DEG;
      put(S, [s.x, s.y, s.z]).rotation.y = s.r * DEG;
      lap.press(runs.reduce((q, r) => q + press(t, r.hit), 0));

      me.visible = false;
      let seats: P3[] = [];
      talk.forEach(({from, says: xs}, k) => {
        const next = talk[k + 1]?.from ?? Infinity;
        const on = (k === 0 || t >= from) && t < next + 24;
        const at = on ? place(k, t) : [];
        if (on && t < next) {
          seats = at.map((x) => x.p);
        }
        xs.forEach(({b, how, a}, i) => {
          const g = b.g;
          const born = how === 'here' ? -Infinity : how === 'hand' ? a - 56 : a;
          g.visible = on && t >= born && at[i].s > 0.01;
          if (!g.visible) {
            return;
          }
          const {p: seat, s: size} = at[i];
          let k0 = size * (1 - soft(t, next + (xs.length - 1 - i) * 3, 9));
          if (how === 'mouth' || how === 'screen') {
            const u = soft(t, a, FLY[how]);
            const [via, over]: [P3, P3] = how === 'mouth' ? [add3(MOUTH, 6, 2.6, 0), add3(seat, -2.4, 1.4, 6)] : [add3(screen, -1, 2, 5), add3(seat, 2, 1.4, 7)];
            put(g, bez(how === 'mouth' ? MOUTH : screen, via, over, seat, u));
            k0 *= mix(how === 'mouth' ? 0.55 : 0.82, 1, clamp(u * 1.7));
          } else if (how === 'hand') {
            // 你把它递进来：在窗口边上停一下，放手就走
            const grab: P3 = [b.w / 2 - 0.55, -0.5, 0];
            const spot = proj(v, add3(seat, ...grab));
            const tip = glide(t, [[a - 56, [2180, 640]], [a - 18, [spot[0] + 118, spot[1] + 150]], [a - 12, [spot[0] + 118, spot[1] + 150]], [a, spot], [a + 12, spot], [a + 40, [2180, 620]]]);
            me.visible = t < a + 40;
            put(me, unproj(v, tip, 4.2));
            put(g, mix3(seat, add3(unproj(v, tip, 3.2), -grab[0], -grab[1], 0), 1 - soft(t, a, 9)));
          } else {
            put(g, seat);
          }
          k0 *= 1 + 0.07 * bump.reduce((q, [x, at0]) => q + (x === b ? nudge(t, at0, 20) : 0), 0);
          g.scale.setScalar(Math.max(0.001, k0));
        });
      });
      tags.forEach(({o, p: q, a, b}) => pop(o, typeof q === 'function' ? q(seats) : q, t, a, b));

      const dist = 0.2 * (t > halt && t < halt + 60 ? halt + 10 * (1 - Math.exp((halt - t) / 10)) : t);
      const all = live(t);
      const off = 1 - soft(t, halt + 6, 22) * (1 - soft(t, halt + 40, 1));
      (Object.keys(cord) as Leg[]).forEach((x) => cord[x].flow(dist, clamp(all + lit(x, t)) * off));
      return v;
    },
  };
};
/** 插头合上：对准，再一下咬进去。 */
export const mate = (t: number, hit: number) => 0.5 * soft(t, hit - 30, 22) + 0.5 * into(t, hit - 8, 8);
/** 念到「Agent」：大字落在这一圈正中那块空桌面上，a 露面，b 收走。只配俯看的机位。 */
export const agent = (t: number, a: number, b = Infinity): Card => {
  const [x, y] = proj(EYE.rise, [AT_PLUG, 0, -4.6]);
  return {rows: [{t: 'Agent', as: 'head'}], x, y: y - 70, o: soft(t, a - 8, 20) * (1 - soft(t, b, 12))};
};
/** 点几次头，每次从哪一帧起。 */
export const nods = (t: number, ...at: number[]) => at.reduce((s, a) => s + nudge(t, a, 18), 0);
