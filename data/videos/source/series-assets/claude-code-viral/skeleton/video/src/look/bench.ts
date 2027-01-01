/** 托盘这张桌子：对话记录、Claude、批准卡、笔记本都摆在托盘里，一圈线串着，你在边外。
 *  一集里大半的镜头都在这里拍，每一镜只写时刻表。从第一集的 scenes/bench.ts、P4Closing.tsx 搬来，画出来一样。 */
import * as THREE from 'three';
import {cam, proj, unproj} from './camera';
import type {Cam} from './camera';
import {Ask, Chat, claude, Cord, Laptop, pointer, TRAY, tray} from './cast';
import type {Bubble, Sign} from './cast';
import type {Clock} from './clock';
import type {Show} from './Film';
import {bar, box, extrude, plate, put, sheet, stage, text, wide} from './kit';
import {add3, bez, blink, clamp, glide, into, mix, mix3, nudge, out, press, soft, typed} from './move';
import type {P3, Pair, UV} from './tokens';

export const YOU: Pair = {zh: '你', en: 'You'};
export const LOG: Pair = {zh: '对话记录', en: 'Conversation'};
export const TOOLS: Pair = {zh: '能用的工具', en: 'Tools'};
/** 批准卡：问一句，两个按钮。 */
export const ALLOW: [Pair, Pair, Pair] = [{zh: '允许运行吗？', en: 'Allow this?'}, {zh: '拒绝', en: 'Deny'}, {zh: '允许', en: 'Allow'}];
/** 第 1 章只有一个工具，第 2 章加到五个。 */
export const KIT = ['bash', 'read_file', 'write_file', 'edit_file', 'glob'];

/** agent_loop 的几句，去掉缩进连成一行，印在线皮上。 */
export const PRINTED = ['while True:', 'response = client.messages.create(', 'messages.append({"role": "assistant", "content": response.content})', 'if not tool_calls:', 'return', 'output = run_bash(block.input["command"])', 'messages.append({"role": "user", "content": results})'].join('   ') + '   ';

/** 对话记录、Claude、批准卡、笔记本各在横向哪里；托盘中心的深度；盘底高度；前沿的深度。 */
export const [CX, TX, DX, LX] = [-19.4, -0.9, 8.75, 20.2];
const MZ = 1.4;
export const UP = TRAY.floor;
export const RIM = MZ + TRAY.d / 2;
/** Claude 正中间的座位。 */
export const SEAT: P3 = [TX, UP, -3.4];
/** 气泡从牌子顶上冒出来。 */
const MOUTH: P3 = [TX + 1, UP + 9.6, -4.4];

const far = (c: Parameters<typeof cam>[0]) => cam({d: 130, ...c});
/** 机位。黑线在托盘前沿绕着走，推近了容易从字幕底下穿过去，所以每个机位都按「线和牌子的下沿不低于 880」解出来：
 *  整只托盘、对话记录、Claude、Claude 连同前沿的牌子、笔记本、批准卡、递卡、电脑和 Claude、俯看一圈、贴着前面那段线。 */
export const EYE = {
  whole: far({p: [0, 0, 8], k: 28.4, uv: [960, 790]}),
  talk: far({p: [CX, UP + 9.6, -5.1], k: 36, uv: [960, 393], e: 0.2}),
  tile: far({p: [TX, UP + 5.2, -3.4], k: 48.5, uv: [960, 348]}),
  named: far({p: [TX, UP + 5.2, -3.4], k: 43, uv: [960, 322], e: 0.3}),
  desk: far({p: [LX, UP + 5, -1.6], k: 50, uv: [960, 520]}),
  gate: far({p: [DX - 0.5, UP + 3.4, -0.6], k: 65, uv: [960, 527], e: 0.2}),
  read: far({p: [-6.4, 0, 3], k: 38, uv: [960, 845], e: 0.3}),
  work: far({p: [7.6, 0, 1], k: 44, uv: [960, 812], e: 0.3}),
  over: far({p: [0, 0, 1.6], k: 28.6, uv: [960, 486], e: 0.82}),
  code: far({p: [-1, 0.97, 7.4], k: 50.5, uv: [960, 716], e: 0.3}),
};
/** 推到批准卡上时，「允许」按钮在画面哪里。 */
export const YES: UV = [1126, 650];
/** 托盘里另外三样摆哪：工具单子立在批准卡后面、抬这么高五行才都露得出来（CLEAR），记忆盒，「自动｜先问我」的拨片。 */
export const BOARD: P3 = [DX, UP, -7.4];
export const CLEAR = 3.8;
export const MEMO: P3 = [19.6, UP, 9.4];
export const DIAL: P3 = [18.2, UP, 5.6];
/** 拨片和批准卡放在一个画面里的机位。 */
export const BOTH = far({p: [DX + 1.2, UP + 3.4, -0.6], k: 54, uv: [960, 470], e: 0.2});

/** 窗口里的一句话。怎么来的：一开始就在、你递进来、从 Claude 那飞过来、从电脑贴着线飞过来、镜头不在时已经记上；a 是出发的帧（你递进来的是放手的帧，d 是从画面外递到窗口上走几帧）。 */
export type Say = {b: Bubble; how: 'here' | 'hand' | 'claude' | 'pc' | 'log'; a?: number; d?: number};
const FLY = {here: 0, hand: 0, claude: 32, pc: 40, log: 0};
export type Run = {cmd: string; rows: string[]; type: number; hit: number; out: number};
/** 三段线：对话记录到 Claude、Claude 到电脑、电脑到对话记录。 */
export type Leg = 'ask' | 'run' | 'back';
export type Plan = {
  view: (t: number) => Cam;
  says: Say[];
  runs?: Run[];
  /** 终端里垫亮哪几个字。 */
  lit?: (f: number) => string;
  /** 终端的字贴着下沿排，推到键盘上时才看得见。 */
  low?: boolean;
  /** 托盘和里面的东西一起挪到哪；tile 是 Claude 离开正中多远，它可以单独走。 */
  slide?: (t: number) => P3;
  tile?: (t: number) => P3;
  /** 线跟 Claude 接上几成。 */
  joined?: (t: number) => number;
  nod?: (t: number) => number;
  /** 批准卡抬起多高，单位跟场景一样；不写就是一直立在线上。 */
  gate?: (t: number) => number;
  /** 几时按「允许」。 */
  allow?: number[];
  /** 在线上走的包：哪一段、几时出发、走几帧、过后还亮多久；停在 hold 那里就是走到几成停住、几时再走。 */
  go?: {leg: Leg; a: number; d: number; stay?: number; hold?: [at: number, until: number]}[];
  /** 整圈的箭头亮几成。 */
  live?: (t: number) => number;
  /** 箭头停下，又几时接着走。 */
  halt?: [stop: number, again?: number];
  /** 下一镜几时从同一个画面接着拍。它的箭头从 0 起步，这一镜最后一秒半就悄悄走到整格上，切过去看不出来。 */
  next?: number;
  /** 前面那段线印代码的时候；印什么，不写就是 agent_loop 那几句。 */
  code?: (t: number) => boolean;
  printed?: string;
  /** 挂在托盘前沿的牌子：几时挂好，几时翻面，几时收走。 */
  sign?: {o: Sign; a: number; turn?: number; off?: number};
  /** 你：指针几时在画面哪里，离镜头多近，几时按一下；bare 的时候不落影子，免得影子单独掉在画面底边，像一团脏。 */
  you?: {keys: [number, UV][]; z?: number; size?: (t: number) => number; hits?: number[]; bare?: (t: number) => boolean};
  /** 弹出来的小牌子。 */
  tags?: {o: THREE.Object3D; p: P3 | ((t: number) => P3); a: number; b: number}[];
  /** 念到哪句话，那条气泡鼓一下。 */
  bump?: [b: Bubble, a: number][];
  /** 这一镜自己添的东西。 */
  more?: {o: THREE.Object3D; at: (t: number, v: Cam) => void}[];
} & Pick<Show, 'chapter' | 'card' | 'halo' | 'reach' | 'focus' | 'shutter'>;

/** 从上面落下来，落地一瞬轻轻弹一下。返回离落点多高。 */
export const fall = (t: number, a: number, from = 26, d = 14) => {
  const u = clamp((t - (a - d)) / d);
  return from * (1 - u ** 2.4) + 0.4 * nudge(t, a, 8);
};
/** 从桌上收走，往上飞出画面。返回离原处多高。 */
export const rise = (t: number, a: number) => 34 * into(t, a, 16);
/** 原地跳一下。 */
export const hop = (t: number, a: number, h = 1, d = 16) => h * nudge(t, a, d);
/** 小牌子弹出来，再收回去。 */
export const pop = (o: THREE.Object3D, p: P3, t: number, a: number, b = Infinity) => {
  const u = out(t, a, 9) * (1 - soft(t, b, 8));
  o.visible = u > 0.01;
  put(o, add3(p, 0, -0.4 * (1 - u), 0)).scale.setScalar(Math.max(0.01, u));
};
/** 点几次头，每次从哪一帧起。 */
export const nods = (t: number, ...at: number[]) => at.reduce((s, a) => s + nudge(t, a, 18), 0);
/** 工具单子：白卡，一行一个工具名，能一行行长出来。原点在底边中心，tools 是写哪几样。 */
export const roster = (c: Clock, rows = 1, w = 8.2, tools = KIT) => {
  const [head, step, fs] = [2.7, 1.42, 1.06];
  const h = head + rows * step + 0.7;
  const g = new THREE.Group();
  const b = extrude(plate(w, h, 0.9), 0.5, 0.14, 'white', 0.6);
  const s = sheet(w, h, 128);
  b.position.y = h / 2;
  s.m.position.set(0, h / 2, 0.012);
  g.add(b, s.m);
  const show = (n: number) =>
    s.draw(`${n}`, (q) => {
      text(q, c.t(TOOLS), w / 2, 1.62, 1.14, {align: 'center'});
      bar(q, 0.7, 2.24, w - 1.4, 0.06, 'line');
      tools.slice(0, n).forEach((x, i) => text(q, x, 1.1, head + (i + 0.72) * step, fs, {font: 'code'}));
    });
  show(rows);
  return {g, show, h};
};

export const bench = (c: Clock, plan: Plan): Show => {
  const {view, says, runs = [], low = false, slide = () => [0, 0, 0], tile: off = () => [0, 0, 0], joined = () => 1, nod = () => 0, gate: lift = () => 0, allow = [], go = [], live = () => 0, halt: [stop, again = Infinity] = [Infinity], next = Infinity, code, sign, you, tags = [], bump = [], more = []} = plan;
  const scene = stage();
  /** 托盘和里面不自己动的东西，一起挪；会自己动的直接放在桌上，体检才看得见它们怎么走。 */
  const kit = new THREE.Group();
  const panel = new Chat(c.t(LOG), 15.4, 16.6);
  put(panel.g, [CX, UP + 1.25, -5.6]);
  const tile = claude(10.4);
  const lap = new Laptop(0.92);
  put(lap.g, [LX, UP, -1.6]);
  const [q1, no, yes] = ALLOW.map((x) => c.t(x));
  const gate = new Ask(q1, no, yes);
  const cord = {ask: new Cord(0.42, '', [true, true], 1.2), run: new Cord(0.42, '', [true, true], 1.2, 260, 1.32), back: new Cord(0.42, '', [true, true], 1, 260, 1.32)};
  const coded = code ? new Cord(0.5, plan.printed ?? PRINTED, [true, true], 1, 420, 1.2) : null;
  const me = pointer(c.t(YOU), 1);
  const shades: THREE.Object3D[] = [];
  me.traverse((o) => o.castShadow && shades.push(o));
  kit.add(put(tray(), [0, 0, MZ]), box(14.2, 1.5, 3.9, 0.5, 'body', CX, UP + 0.75, -5.9, 0.45, 6), panel.g, lap.g, ...Object.values(cord).map((x) => x.g), ...(coded ? [coded.g] : []));
  scene.add(kit, tile, gate.g, me, ...says.map((x) => x.b.g), ...(sign ? [sign.o.g] : []), ...tags.map((x) => x.o), ...more.map((x) => x.o));
  const seen = lap.spot(8, 2, 0.5);
  const list = says.map((x) => ({b: x.b, a: x.how === 'here' ? -99 : x.a! + FLY[x.how] - 4}));

  /** 这一段线上的包走到几成，不在路上就是 -1。 */
  const lump = (leg: Leg, t: number) => {
    for (const {leg: g, a, d, hold} of go) {
      if (g !== leg || t < a) {
        continue;
      }
      const [at, until] = hold ?? [2, 0];
      const run = (t - a) / d;
      const u = run < at ? run : t < until ? at - 0.02 * Math.exp((a + at * d - t) / 5) : at + (t - until) / d;
      if (u <= 1.02) {
        return mix(-0.02, 1.02, clamp(u));
      }
    }
    return -1;
  };
  /** 走到 next 那一刻，离最近的整格还差多少。 */
  const even = (len: number) => (next < Infinity ? (Math.round((0.2 * next) / len) - (0.2 * next) / len) * len : 0);
  const glow = (leg: Leg, t: number) => go.reduce((s, {leg: g, a, d, stay = 0, hold}) => (g === leg ? s + soft(t, a - 4, 6) * (1 - soft(t, a + d + stay + (hold ? hold[1] - a - hold[0] * d : 0), 14)) : s), 0);

  return {
    scene,
    chapter: plan.chapter,
    card: plan.card,
    halo: plan.halo,
    reach: plan.reach ?? 40,
    focus: plan.focus ?? [0, 0, 2],
    shutter: plan.shutter,
    shape: (f) => {
      const t = f + 0.25;
      const rows: string[] = [];
      let caret: [number, number] | undefined;
      for (const r of runs) {
        if (f < r.type) {
          break;
        }
        const n = typed(f, r.cmd.length, r.type, Math.min(16, r.cmd.length * 2.2));
        rows.push(`$ ${r.cmd.slice(0, n)}`);
        if (f < r.hit + 3) {
          caret = [2 + n, 0];
          break;
        }
        rows.push(...r.rows.slice(0, f < r.out ? 0 : 1 + Math.floor((f - r.out) / 5)));
      }
      if (!rows.length) {
        rows.push('$');
        caret = blink(f) ? [2, 0] : undefined;
      }
      const all = low ? [...Array(5).fill(''), ...rows].slice(-5) : rows.slice(-5);
      lap.show(all, caret && [caret[0], all.length - 1], plan.lit?.(f));
      const [y, j] = [UP + 0.42, joined(t)];
      cord.ask.shape([[CX + 7, y + 0.3, -5.2], [CX + 8.4, y + 0.15, -4.7], [CX + 10.4, y, -3.4], mix3([TX - 7.6, y, -1.6], [TX - 7, y + 0.7, -3.5], j), mix3([TX - 6.2, y + 0.14, -0.6], [TX - 5.15, y + 1.9, -4.3], j)], 1, lump('ask', f));
      cord.run.shape([mix3([TX + 5.4, y + 0.14, 0.4], [TX + 5.15, y + 1.9, -4.3], j), mix3([TX + 6.6, y, -0.4], [TX + 6.3, y + 1, -3.4], j), [TX + 7.6, y, -1.8], [DX, y, -1.4], [DX + 3, y + 0.14, -1.4], [LX - 7.3, y + 0.14, -1.4]], 1, lump('run', f));
      const front: P3[] = [[LX - 7.3, y + 0.14, 1.5], [LX - 9, y + 0.12, 1.6], [LX - 10.7, y, 3.6], [LX - 13, y, 6.2], [4, y, 7.3], [-8, y, 7.4], [-15.4, y, 6.2], [CX + 0.2, y, 2.6], [CX, y + 0.2, -3.95]];
      cord.back.shape(front, 1, lump('back', f));
      // 字要从左往右读，所以印字的线从左边起头；字照旧往左走
      coded?.shape([...front].reverse().map((p) => add3(p, 0, 0.08, 0)));
    },
    pose: (t) => {
      const v = view(t);
      const s = slide(t);
      const on = (p: P3) => add3(p, ...s);
      put(kit, s);
      // 托盘挪开的时候，窗口也跟着挪，标题照原来的位置算会晃，就一直亮着
      if (s[0] || s[1]) {
        panel.title(1);
      } else {
        panel.clip(v);
      }
      put(tile, add3(SEAT, ...off(t))).rotation.x = nod(t) * 0.07;
      put(gate.g, on([DX, UP + lift(t), -0.6]));
      gate.g.visible = lift(t) < 40;
      gate.press(allow.reduce((q, a) => q + press(t, a), 0));
      lap.press(runs.reduce((q, r) => q + press(t, r.hit), 0));

      // 每一帧先摆回原样，下面哪一支只改自己要改的；只在某一支里写，这一帧长什么样就看上一帧渲的是谁
      me.visible = false;
      shades.forEach((o) => (o.castShadow = true));
      const at = panel.feed(list, t);
      says.forEach(({b, how, a = 0, d = 56}, i) => {
        const g = b.g;
        g.visible = t >= (how === 'here' ? -Infinity : how === 'hand' ? a - d : a) && at[i].s > 0.01;
        if (!g.visible) {
          return;
        }
        const {s: size} = at[i];
        const seat = on(at[i].p);
        let k = size;
        put(g, seat);
        if (how === 'claude') {
          const u = soft(t, a, FLY.claude);
          put(g, bez(MOUTH, add3(MOUTH, -5, 4.4, 3), add3(seat, 5, 2, 7), seat, u));
          k *= mix(0.55, 1, clamp(u * 1.7));
        } else if (how === 'pc') {
          // 贴着前面那段线走，从 Claude 底下过去，不挡图标
          const u = soft(t, a, FLY.pc);
          put(g, bez(seen, [LX - 7, 0.8, 11], [CX + 11, 0.4, 11], seat, u));
          k *= mix(0.86, 1, clamp(u * 2));
        } else if (how === 'hand') {
          const grab: P3 = [b.w / 2 - 0.55, -0.5, 0];
          const spot = proj(v, add3(seat, ...grab));
          const tip = glide(t, [[a - d, [-260, spot[1] + 150]], [a - 14, [spot[0] - 60, spot[1] + 70]], [a - 10, [spot[0] - 60, spot[1] + 70]], [a, spot], [a + 7, spot], [a + 7 + d / 2, [-300, spot[1] + 120]]]);
          me.visible = t < a + 7 + d / 2;
          put(me, unproj(v, tip, 4)).scale.setScalar(0.86);
          put(g, mix3(seat, add3(unproj(v, tip, 3), -grab[0], -grab[1], 0), 1 - soft(t, a, 9)));
        }
        k *= 1 + 0.07 * bump.reduce((q, [x, w]) => q + (x === b ? nudge(t, w, 20) : 0), 0);
        g.scale.setScalar(Math.max(0.001, k));
      });
      // 指针正拿着话往窗口里递的时候，别又把它摆到别处
      const busy = says.some(({how, a = 0, d = 56}) => how === 'hand' && t >= a - d && t < a + 7 + d / 2);
      if (you && !busy && t > you.keys[0][0] && t < you.keys[you.keys.length - 1][0]) {
        const z = you.z ?? 20;
        const tip = glide(t, you.keys);
        // 走到画面外面就收起来，从另一边再进来时不算跳
        me.visible = tip[0] > -250 && tip[0] < 2050;
        shades.forEach((o) => (o.castShadow = !you.bare?.(t)));
        put(me, unproj(v, tip, z)).scale.setScalar((you.size?.(t) ?? 1) * (1 - 0.09 * (you.hits ?? []).reduce((q, a) => q + press(t, a), 0)));
      }
      if (sign) {
        const off = sign.off ?? Infinity;
        sign.o.g.visible = t > sign.a - 18 && t < off + 16;
        // 来去都顺着前沿从右边滑，不从图标前面过
        put(sign.o.g, on([46 * (1 - out(t, sign.a - 18, 22)) + 1.5 * rise(t, off), 1.63, RIM + 0.42]));
        sign.o.turn(sign.turn === undefined ? 0 : soft(t, sign.turn - 6, 16));
      }
      tags.forEach(({o, p, a, b}) => pop(o, typeof p === 'function' ? p(t) : p, t, a, b));
      more.forEach((x) => x.at(t, v));

      const still = t > stop && t < again;
      const dist = 0.2 * (t <= stop ? t : still ? stop + 10 * (1 - Math.exp((stop - t) / 10)) : stop + 10 + t - again);
      const all = live(t) * (1 - 0.72 * soft(t, stop + 6, 22) * (1 - soft(t, again, 8)));
      (Object.keys(cord) as Leg[]).forEach((x) => cord[x].flow(dist + even(cord[x].len) * soft(t, next - 45, 45), clamp(all + glow(x, t))));
      if (coded) {
        const now = code!(t);
        coded.g.visible = now;
        cord.back.g.visible = !now;
        coded.flow(-t * 0.11, 1);
      }
      return v;
    },
  };
};
/** 字幕什么时候压在托盘或者笔记本上：那几段的柔光用它们的米色，别的时候用桌面的绿。 */
export const onTray = (...spans: [number, number][]) => (t: number) => (spans.some(([a, b]) => t >= a && t < b) ? 'you' as const : 'mark' as const);
/** 推到回车键上的机位，跟桌上那台笔记本的位置对死。 */
export const KEY = cam({p: [21.6, 3.4, -2.8], k: 82, uv: [1040, 500], e: 0.56, ap: 0.3, fz: -2.8, d: 92});
/** 名字放得下就用大一点的字。 */
export const fit = (s: string, max: number, size: number) => Math.min(size, max / wide(s, 1));
