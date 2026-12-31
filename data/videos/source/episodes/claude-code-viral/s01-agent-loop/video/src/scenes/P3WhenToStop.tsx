import * as THREE from 'three';
import {above, add3, bar, basket, bez, blink, box, Bubble, cam, Chat, clamp, claude, Cord, enter, Flip, hung, into, Laptop, loupe, mix, mix3, nudge, out, paper, plug, press, print, put, script, socket, soft, stage, tag, text, travel, typed, wide} from '../look';
import type {Act, Build, Clock, Line, P3, Pair} from '../look';
import {CALL, CMD, DONE, FILES, HAS, MODEL, NONE} from './common';
import {pop} from './ring';

/** 回答末尾那张吊牌：上面是人话，下面是接口里的原词。 */
const USE: [Pair, string] = [{zh: '要用工具', en: 'Use a tool'}, 'tool_use'];
const END: [Pair, string] = [{zh: '做完了', en: 'Done'}, 'end_turn'];
const ticket = (c: Clock, [say, raw]: [Pair, string], k = 1): Line[] => [{t: c.t(say), size: 1.16 * k}, {t: raw, size: 0.72 * k, font: 'code', color: 'soft', gap: 0.3}];
/** 吊牌穿在气泡右下角的孔上。 */
const hole = (b: Bubble): P3 => [b.w / 2 - 0.5, -b.h / 2 + 0.42, 0.12];
/** 吊牌落下来挂住，晃几下停稳；a 是挂住的那一帧，high 是从多高落，要高过画面上沿。 */
const drop = (g: THREE.Group, at: P3, t: number, a: number, amp = 0.24, high = 9) => {
  g.visible = t > a - 11;
  put(g, add3(at, 0, high * (1 - into(t, a - 11, 11)), 0)).rotation.z = t < a ? 0 : amp * Math.exp((a - t) / 20) * Math.sin((t - a) * 0.3);
};
/** 平贴在桌面或纸面上的一张。 */
const flat = <T extends THREE.Object3D>(o: T, p: P3) => {
  put(o, p).rotation.x = -Math.PI / 2;
  return o;
};

const SITE: Pair = {zh: '网站版', en: 'Website version'};
const REPO: Pair = {zh: '仓库新版', en: 'Newer repo version'};
/** 两份 agent_loop 只差判断那一句，照原文抄；别的行两边一样，省成省略号。 */
const LINES = (test: string) => ['while True:', '    …', `    ${test}`, '        return', '    …'];
const [PW, PH] = [23.4, 12.6];
const listing = (test: string) => {
  const g = new THREE.Group();
  const y = (i: number) => 2.5 + i * 2.05;
  /** 字那一层最后画，不然它透明的地方会把划的重点挡掉。 */
  const words = print(PW, PH, (q) => LINES(test).forEach((s, i) => text(q, s, 1.2, y(i), 0.83, {font: 'code', color: s.trim() === '…' ? 'soft' : 'ink'})));
  words.renderOrder = 1;
  const w = test.length * 0.83 * 0.6 + 0.9;
  const hot = print(w, 1.5, (q) => bar(q, 0, 0, w, 1.5, 'mark'));
  const x = 1.2 + 4 * 0.83 * 0.6 - 0.45 - PW / 2;
  g.add(
    paper(PW, PH, (q) => {
      for (let i = 1; i < PW; i++) {
        bar(q, i - 0.012, 0, 0.024, PH, 'grid');
      }
      for (let i = 1; i < PH; i++) {
        bar(q, 0, i - 0.012, PW, 0.024, 'grid');
      }
    }, {curl: 0.8}),
    flat(words, [0, 0.09, 0]),
    flat(hot, [0, 0.07, 0]),
  );
  /** 判断那一行的中心，和给它划重点：v 是划到几成。 */
  const row: P3 = [x + w / 2, 0.07, y(2) - 0.3 - PH / 2];
  return {
    g,
    row,
    stroke: (v: number) => {
      hot.visible = v > 0.01;
      // 从左往右划：贴图跟着平移，露出来的那截才是划过的
      hot.position.set(row[0], 0.07, row[2]);
      const pos = hot.geometry.getAttribute('position');
      const far = -w / 2 + w * clamp(v);
      pos.setX(1, far);
      pos.setX(3, far);
      pos.needsUpdate = true;
    },
  };
};

/** 3-A 的两张纸：一叠代码分成两张；再各看一眼判断那一行。 */
const papers: Build = (c) => {
  const [A, B, D] = [c.at('p3-01'), c.at('p3-02'), c.at('p3-04')];
  const split = c.word('p3-01', {zh: '其实', en: 'actually'});
  const [see, look] = [c.word('p3-02', {zh: '收尾标记', en: 'stop marker'}), c.word('p3-04', {zh: '新版', en: 'newer'})];
  const scene = stage();
  const [L, R] = [listing('if response.stop_reason != "tool_use":'), listing('if not tool_calls:')];
  const names = [SITE, REPO].map((x) => tag(c.t(x), 1.35));
  scene.add(L.g, R.g, ...names);
  const eye = (x: number, row: P3) => above({p: [x, 0, row[2]], k: 48, uv: [960, 500]});
  return {
    scene,
    reach: 34,
    pose: (t) => {
      const u = soft(t, split - 6, 30);
      put(L.g, [-12.6 * u, 0.12 * (1 - u), 1]);
      put(R.g, [12.6 * u, 0, 1]);
      L.stroke(soft(t, see - 8, 16));
      R.stroke(soft(t, look - 2, 16));
      names.forEach((o, i) => {
        const k = out(t, split + 20 + i * 6, 9);
        o.visible = k > 0.01;
        flat(o, [(i ? 12.6 : -12.6) - PW / 2, 0.45, 1 - PH / 2 - 1]).scale.setScalar(Math.max(0.01, k));
      });
      return t < D ? travel(t, A, above({p: [0, 0, 0], k: 36, uv: [960, 470]}), [[B - 10, B + 36, eye(-12.6, L.row)]]) : travel(t, D, eye(12.6, R.row), [], 0.0003);
    },
  };
};

/** 3-A 的窗口：每条回答末尾挂着标记，看牌子决定转还是停；新版不看牌子，看气泡里有没有调用。 */
const marks: Build = (c) => {
  const [D, E] = [c.at('p3-03'), c.at('p3-04')];
  const [cut, tail] = [c.word('p3-02', {zh: '就是模型', en: 'which comes'}), c.word('p3-02', {zh: '附在末尾', en: 'at the end'})];
  const [use, go, fin, stop] = [c.word('p3-03', {zh: '要用工具', en: 'use a tool'}), c.word('p3-03', {zh: '就转', en: 'keeps the loop'}), c.word('p3-03', {zh: '做完了', en: 'done'}), c.word('p3-03', {zh: '就退出', en: 'makes it exit'})];
  const [yes, no] = [c.word('p3-04', {zh: '有调用', en: 'a call'}), c.word('p3-04', {zh: '没有就停', en: 'no call'})];
  const scene = stage();
  const panel = new Chat('', 19.6, 18.4);
  panel.title(0);
  const [C, W] = [new Bubble(CALL), new Bubble({from: 'claude', lines: [c.t(DONE)], code: false})];
  const left = (b: Bubble, y: number): P3 => [-6.6 + b.w / 2, y, 0.5];
  const [sC, sW] = [left(C, 14.6), left(W, 7.6)];
  const [T1, T2] = [hung(ticket(c, USE)), hung(ticket(c, END))];
  const first = Math.max(tail + 2, cut + 22);
  const seen = Math.max(D - 4, first + 24);
  const under = (s: P3, b: Bubble): P3 => [-6.4, s[1] - b.h / 2 - 2.75, 1];
  const [t1, t2, t3, t4] = [{zh: '接着转', en: 'Keep going'}, {zh: '退出', en: 'Exit'}, HAS, NONE].map((x) => tag(c.t(x), 1.3));
  scene.add(panel.g, C.g, W.g, T1.g, T2.g, t1, t2, t3, t4);
  return {
    scene,
    pose: (t) => {
      const lift = (b: number) => 1 - soft(t, b, 9);
      put(C.g, sC).scale.setScalar(1 + 0.05 * nudge(t, use - 4, 20) + 0.06 * nudge(t, yes, 22));
      const u = out(t, seen - 14, 14);
      W.g.visible = t > seen - 14;
      put(W.g, mix3(add3(sW, -2, -0.4, 3), sW, u)).scale.setScalar(mix(0.7, 1, u) * (1 + 0.05 * nudge(t, fin - 4, 20) + 0.06 * nudge(t, no, 22)));
      drop(T1.g, add3(sC, ...hole(C)), t, first);
      // 第二条带着牌子一起来，落定了晃几下
      T2.g.visible = W.g.visible;
      put(T2.g, add3(W.g.position.toArray() as P3, ...hole(W))).rotation.z = 0.24 * Math.exp((seen - 8 - t) / 20) * Math.sin(Math.max(0, t - seen + 8) * 0.3) * soft(t, seen - 10, 6);
      T1.g.rotation.z += 0.16 * Math.sin((t - use) * 0.28) * nudge(t, use - 4, 34);
      T2.g.rotation.z += 0.16 * Math.sin((t - fin) * 0.28) * nudge(t, fin - 4, 34);
      // 新版不看牌子：牌子收走
      [T1, T2].forEach((x, i) => {
        const k = lift(yes - 4 + i * 4);
        x.g.scale.setScalar(Math.max(0.01, k));
        x.g.visible &&= k > 0.02;
      });
      pop(t1, under(sC, C), t, go - 2, E - 6);
      pop(t2, under(sW, W), t, stop - 2, E - 4);
      pop(t3, under(sC, C), t, yes + 2, Infinity);
      pop(t4, under(sW, W), t, no + 2, Infinity);
      return travel(t, cut - 4, cam({p: [0.4, 8.6, 0.6], k: 50, uv: [960, 466], ap: 0.2}), [], 0.00012);
    },
  };
};

/** 3-B 和 p3-12 的桌子：Claude 牌子在左，窗口在右，只看一条回答怎么到。 */
const reply = (c: Clock) => {
  const scene = stage();
  const face = claude(12);
  const panel = new Chat('', 19.6, 12);
  panel.title(0);
  const C = new Bubble(CALL);
  const seat: P3 = [4.6 - 6.6 + C.w / 2, 8.9, 0.5];
  put(face, [-15.4, 0, 1.6]);
  put(panel.g, [4.6, 0, 0]);
  put(C.g, seat);
  scene.add(face, panel.g, C.g);
  return {scene, face, C, seat, both: cam({p: [-3.6, 6, 0.5], k: 45.5, uv: [960, 560]}), close: cam({p: add3(seat, C.w / 2 - 3.4, -1.6, 0), k: 88, uv: [960, 430], ap: 0.2})};
};
/** 3-B：流式回答一个字一个字飞过来，吊牌最后才到。 */
const stream: Build = (c) => {
  const [A, B] = [c.at('p3-05'), c.at('p3-06')];
  const end = c.w('p3-05', 'p3-06')[1];
  const doubt = c.word('p3-05', {zh: '靠不住', en: 'let you down'});
  const {scene, face, C, seat, both, close} = reply(c);
  const T = hung(ticket(c, USE));
  const what = tag('?', 1.7);
  scene.add(T.g, what);
  /** 每个字一块小牌，排着队从牌子右边飞过来，落进气泡就变成字。 */
  const [from, fly] = [B - 6, 26];
  const step = (end - 24 - fly - from) / CMD.length;
  const at = (i: number): P3 => [seat[0] - C.w / 2 + 0.97 * 0.9 + (i + 0.5) * 0.97 * 0.6, seat[1], seat[2] + 0.25];
  const bits = [...CMD].map((ch) => {
    const g = new THREE.Group();
    g.add(box(1.02, 1.5, 0.3, 0.14, 'claude', 0, 0, -0.16, 0.8), print(1.02, 1.5, (q) => text(q, ch, 0.51, 1.07, 0.97, {font: 'code', align: 'center'})));
    scene.add(g);
    return {g, on: ch !== ' '};
  });
  const wipe = B - 14;
  const MOUTH: P3 = [-10.6, 7.6, -0.6];
  return {
    scene,
    shutter: 0.22,
    shape: (f) => {
      const n = f < B + 8 ? Math.round(CMD.length * (1 - clamp((f - wipe) / 10))) : bits.filter((_, i) => f >= from + i * step + fly).length;
      C.type(n, f >= wipe && n < CMD.length);
    },
    pose: (t) => {
      const h = add3(seat, ...hole(C));
      if (t < B - 2) {
        const u = into(t, wipe - 4, 14);
        T.g.visible = u < 0.98;
        put(T.g, add3(h, 0, 11 * u, 0)).rotation.z = 0.05 * Math.sin(t * 0.16) + 0.3 * Math.sin((t - doubt) * 0.3) * nudge(t, doubt - 6, 44);
      } else {
        drop(T.g, h, t, end - 11, 0.24, 17);
      }
      bits.forEach(({g, on}, i) => {
        const u = (t - from - i * step) / fly;
        g.visible = on && u > 0 && u < 1;
        if (g.visible) {
          const s = mix(u, soft(u, 0, 1), 0.45);
          put(g, bez(MOUTH, add3(MOUTH, 3.4, 8.6, 4), add3(at(i), -2.4, 7.4, 5), at(i), s)).scale.setScalar(mix(0.8, 1, u) + 1.05 * Math.sin(Math.PI * clamp(u * 1.06)));
          g.rotation.z = 0.22 * Math.sin(Math.PI * s) * (i % 2 ? 1 : -1);
        }
      });
      face.rotation.x = 0.05 * nudge(t, from - 6, 20);
      pop(what, add3(h, -8.6, -4.2, 0.5), t, doubt, wipe);
      return travel(t, A, close, [[B - 22, B + 20, both]], 0.0003);
    },
  };
};
/** p3-12：网站那份不是流式的，气泡和吊牌一起到。 */
const whole: Build = (c) => {
  const A = c.at('p3-12');
  const [not, late] = [c.word('p3-12', {zh: '不是流式', en: 'not streamed'}), c.word('p3-12', {zh: '不会晚到', en: 'never arrives'})];
  const {scene, face, C, seat, both} = reply(c);
  const T = hung(ticket(c, USE));
  const name = tag(c.t(SITE), 1.35);
  scene.add(T.g, name);
  const MOUTH: P3 = [-10.4, 8.4, -1.6];
  return {
    scene,
    pose: (t) => {
      const u = soft(t, not - 8, 34);
      const at = bez(MOUTH, add3(MOUTH, 4, 5, 5), add3(seat, -3, 4.6, 6), seat, u);
      const k = mix(0.5, 1, clamp(u * 1.7));
      C.g.visible = T.g.visible = u > 0;
      put(C.g, at).scale.setScalar(k);
      const [x, y, z] = hole(C);
      put(T.g, add3(at, x * k, y * k, z)).scale.setScalar(k);
      T.g.rotation.z = -0.32 * Math.sin(Math.PI * u) + (t > not + 26 ? 0.14 * Math.exp((not + 26 - t) / 22) * Math.sin((t - not - 26) * 0.3) : 0) + 0.14 * Math.sin((t - late) * 0.28) * nudge(t, late - 4, 34);
      face.rotation.x = 0.06 * nudge(t, not - 14, 20);
      pop(name, [4.6 - 9.4, 12.5, 0.2], t, A + 8, Infinity);
      return travel(t, A, {...both, uv: [960, 590]});
    },
  };
};

/** 3-C：有人核查过 Claude Code 的代码。盖上章，放大镜滑过来，镜片里是那条结论。 */
const review: Build = (c) => {
  const [A, B] = [c.at('p3-07'), c.at('p3-08')];
  const [stamp, first, late] = [c.word('p3-07', {zh: '核查过', en: 'reviewed'}), c.word('p3-08', {zh: '流式', en: 'in a stream'}), c.word('p3-08', {zh: '可能', en: 'may arrive'})];
  const [W, H] = [30, 18.2];
  const scene = stage();
  let seed = 7;
  const rnd = () => (seed = (seed * 16807) % 2147483647) / 2147483647;
  const indent = [0, 1.3, 1.3, 2.6, 2.6, 1.3, 0, 1.3, 2.6, 3.9, 2.6, 1.3, 0];
  const rows = indent.map((x, i) => ({x: 1.8 + x, y: 4.1 + i * 1.02, w: 5 + rnd() * 11}));
  const page = new THREE.Group();
  const word = c.t({zh: '第三方核查', en: 'Third-party review'});
  const seal = print(12, 3.4, (q) => {
    const w = c.lang === 'en' ? 10.6 : 7.2;
    q.translate(6, 1.7);
    q.rotate(-0.07);
    // 章是一圈框，四条细边拼出来
    [[-w / 2, -1.2, w, 0.13], [-w / 2, 1.07, w, 0.13], [-w / 2, -1.2, 0.13, 2.4], [w / 2 - 0.13, -1.2, 0.13, 2.4]].forEach(([x, y, a, b]) => bar(q, x, y, a, b, 'mute'));
    text(q, word, 0, 0.42, 1.16, {color: 'mute', align: 'center'});
  });
  page.add(
    paper(W, H, (q) => {
      text(q, c.t({zh: 'Claude Code 的代码', en: 'The code of Claude Code'}), 1.8, 2.5, 1.2);
      rows.forEach((r) => bar(q, r.x, r.y, r.w, 0.34, 'line'));
    }),
    seal,
  );
  page.rotation.y = 0.07;
  const lens = loupe(7, {turn: 0.22});
  scene.add(page, lens.g);
  const [call, mark] = [[{zh: '工具调用', en: 'Tool call'}, {zh: '先到', en: 'first'}], [{zh: '收尾标记', en: 'Stop marker'}, {zh: '可能晚到', en: 'maybe late'}]].map((x) => x.map(c.t));
  return {
    scene,
    reach: 30,
    shape: (f) => {
      const v = Math.round(clamp((f - late) / 14) * 20) / 20;
      const s = Math.round(clamp((f - first) / 10) * 10) / 10;
      lens.see(`${v}|${s}`, (q, d) => {
        [[1.2, 1.7, 8.4], [2.6, 3.5, 7.2], [2.6, 10.3, 9.2], [3.6, 12.1, 5.4]].forEach(([x, y, w]) => bar(q, x, y, w, 0.66, 'line'));
        const m = d / 2 + (c.lang === 'en' ? 0.5 : 0);
        bar(q, m + 0.36, 7.55, 5.3 * v, 1.66, 'mark');
        const size = c.lang === 'en' ? 1.06 : 1.2;
        text(q, call[0], m - 0.3, 6.5, size, {align: 'right'});
        text(q, call[1], m + 0.6, 6.5, size);
        text(q, mark[0], m - 0.3, 8.8, size, {align: 'right'});
        text(q, mark[1], m + 0.6, 8.8, size);
      });
    },
    pose: (t) => {
      const u = into(t, stamp - 5, 6);
      seal.visible = t > stamp - 5;
      flat(seal, [W / 2 - (c.lang === 'en' ? 7 : 5.4), 0.09 + 5 * (1 - u), 2.7 - H / 2]).scale.setScalar(mix(1.35, 1, u));
      const v = soft(t, B - 12, 40);
      lens.g.visible = v > 0;
      put(lens.g, [mix(40, 0.4, v), 0, mix(5, 2.4, v)]).rotation.y = mix(-0.5, 0, v);
      return travel(t, A, above({p: [0, 0, 0], k: 37.5, uv: [960, 462], ap: 0.5}), [[B + 4, B + 60, above({p: [0.8, 0, 0], k: 41.5, uv: [960, 446], ap: 0.5})]]);
    },
  };
};

/** 两种循环的名字。 */
const [CONTENT, MARKER]: Pair[] = [{zh: '看内容', en: 'Watches content'}, {zh: '只看标记', en: 'Watches marker only'}];
/** 3-D：同一条回答，左边看内容，右边只看标记。右边拔了插头，命令掉进废纸篓；左边照常执行。
 *  看哪一边就切到哪一边，另一边和隔板都清走。 */
const fork: Build = (c) => {
  const [A, B, D] = [c.at('p3-09'), c.at('p3-10'), c.at('p3-11')];
  const [come, mark] = [c.word('p3-09', {zh: '工具调用', en: 'the call has'}), c.word('p3-09', {zh: '标记还写着', en: 'the marker still'})];
  const [only, exit, lost] = [c.word('p3-10', {zh: '标记', en: 'marker'}), c.word('p3-10', {zh: '退出', en: 'exits'}), c.word('p3-10', {zh: '悄悄丢掉', en: 'silently'})];
  const [find, run] = [c.word('p3-11', {zh: '发现调用', en: 'spots the call'}), c.word('p3-11', {zh: '照常执行', en: 'runs it'})];
  const scene = stage();
  const wall = box(0.7, 13.5, 17, 0.3, 'white', 0, 6.75, 0.5, 0.6, 6);
  scene.add(wall);
  const cuts = [B, D];
  const desks = [-1, 1].map((s) => {
    const stays = s < 0;
    const x = s * 13.8;
    const lap = new Laptop(0.84);
    put(lap.g, [x + 5.9, 0, -0.6]);
    const bin = put(basket(6.8, 2.4, 3.2), [x - 8.1, 0, 2]);
    const [C, T] = [new Bubble(CALL, 0.8, false), hung(ticket(c, END, 0.94), 0.8, {pad: 0.75})];
    const [P, S] = [plug(0.78), socket(0.78)];
    const [c1, c2] = [new Cord(0.36, '', [false, false]), new Cord(0.36, '', [false, true])];
    const what = c.t(stays ? CONTENT : MARKER);
    // 名字摆在电脑正上方
    const [desk, name, over] = [new THREE.Group(), tag(what, 1.2), x + 5.9 - (wide(what, 1.2) + 1.32) / 2];
    desk.add(lap.g, bin, C.g, T.g, P, S, c1.g, c2.g, name);
    scene.add(desk);
    return {desk, name, over, stays, x, lap, C, T, P, S, c1, c2};
  });
  const [y, z] = [1.13, 8.2];
  /** 右边的插头退到几成。 */
  const gone = (t: number) => soft(t, exit - 4, 22);
  const joint = (x: number, m: number) => ({p: x - mix(6.4, 8.7, m), s: x - mix(6.36, 5.5, m), rp: -0.16 * m, rs: 0.14 * m});
  const all = cam({p: [0, 0, 8], k: 35, uv: [960, 806]});
  const side = (x: number) => cam({p: [x + 0.5, 0, 8], k: 46, uv: [960, 838]});
  return {
    scene,
    cuts,
    shape: (f) => {
      desks.forEach(({stays, x, lap, c1, c2}) => {
        const m = stays ? 0 : gone(f + 0.25);
        const {p, s} = joint(x, m);
        c1.shape([[stays || f >= cuts[0] ? x - 24 : 0.1, 0.42, 6.2], [x - 12.6, 0.5, mix(7.4, 6.6, m)], [p - 4.6, y, z - 0.72 * m], [p - 3.4, y, z - 0.54 * m]], 1, stays && f >= find - 4 && f <= find + 10 ? (f - find + 4) / 14 : -1);
        c2.shape([[s + 3.4, y, z - 0.3 * m - 0.48 * m], [s + 4.4, y, z - 0.92 * m], [x, 0.5, 6.2], [x - 0.45, 0.6, 3.2]], 1, stays && f >= find + 10 && f <= find + 24 ? (f - find - 10) / 14 : -1);
        const n = stays ? typed(f, CMD.length, run - 22, 14) : 0;
        const rows = !stays || f < run + 2 ? 0 : 1 + Math.min(2, Math.floor((f - run - 2) / 5));
        lap.show([`$ ${CMD.slice(0, n)}`.trimEnd(), ...FILES.slice(0, rows)], !rows && blink(f) ? [2 + n, 0] : undefined);
      });
    },
    pose: (t) => {
      wall.visible = t < cuts[0];
      desks.forEach(({desk, name, over, stays, x, lap, C, T, P, S, c1, c2}) => {
        pop(name, [over, 11, -2], t, A + 8, Infinity);
        desk.visible = t < cuts[0] || stays === t >= cuts[1];
        const {p, s, rp, rs} = joint(x, stays ? 0 : gone(t));
        put(P, [p, y, z]).rotation.y = rp;
        put(S, [s, y, z - 0.3 * (stays ? 0 : gone(t))]).rotation.y = rs;
        const u = out(t, come - 6, 16);
        const hang: P3 = [x - 7.5, 13.4, 1.6];
        const f = stays ? 0 : clamp((t - lost + 2) / 13);
        const at: P3 = [mix(hang[0], x - 7.6, f), hang[1] - 6 * f * f + 0.5 * nudge(t, lost + 11, 9) * (stays ? 0 : 1), mix(hang[2], 2.2, f)];
        const r = 1.2 * f;
        C.g.visible = t > come - 6;
        put(C.g, add3(at, 0, 9 * (1 - u), 0)).rotation.z = r;
        C.g.scale.setScalar(1 + (stays ? 0.07 * nudge(t, find - 2, 22) : 0));
        const [hx, hy, hz] = [C.w / 2 - 0.5, -C.h / 2 + 0.4, 0.12];
        drop(T.g, [at[0] + hx * Math.cos(r) - hy * Math.sin(r), at[1] + hx * Math.sin(r) + hy * Math.cos(r), at[2] + hz], t, mark + 4, 0.2);
        T.g.rotation.z += stays ? 0 : 0.2 * Math.sin((t - only) * 0.3) * nudge(t, only - 6, 30) - 0.1 * f;
        lap.press(stays ? press(t, run) : 0);
        const off = stays ? 1 : 1 - soft(t, exit - 2, 14);
        const far = 0.2 * (stays ? t : Math.min(t, exit + 6));
        c1.flow(far, off);
        c2.flow(far, off);
      });
      return t < cuts[0] ? travel(t, A, all) : t < cuts[1] ? travel(t, cuts[0], side(13.8), [], 0.0002) : travel(t, cuts[1], side(-13.8), [], 0.0002);
    },
  };
};

/** 剧本一共十轮；哪一轮执行了几次工具，照玩具实验的日志：第 7、9 轮的两次，只看标记的那个循环没做。 */
const RUNS = [2, 1, 0, 1, 0, 1, 1, 0, 1, 0];
/** 3-E：玩具实验。中间是剧本，两边各数各的轮数和执行次数。 */
const score: Build = (c) => {
  const [A, B, D] = [c.at('p3-13'), c.at('p3-14'), c.at('p3-15')];
  const who = c.word('p3-13', {zh: '模型是', en: 'a model'});
  const [eight, gap] = [c.word('p3-14', {zh: '第八轮', en: 'eight turns'}), c.word('p3-15', {zh: '有两次', en: 'never'})];
  const scene = stage();
  const beat = (eight + 6 - (B - 8)) / 8;
  /** 第 n 轮翻完的帧。 */
  const turn = (n: number) => B - 8 + n * beat;
  const sides = [-1, 1].map((s) => {
    const last = s < 0 ? 10 : 8;
    const flip = new Flip('', {digits: 2, unit: c.t({zh: '轮', en: 'turns'})});
    put(flip.g, [s * 11, 0, -4.5]).scale.setScalar(c.lang === 'en' ? 1 : 1.16);
    const tray = new THREE.Group();
    tray.add(box(19.2, 0.8, 3.9, 0.36, 'white', 0, 0.4, 0, 0.5, 8));
    const caps = RUNS.flatMap((n, i) => Array.from({length: n}, (_, j) => ({at: turn(i + 1) + j * 5, on: s < 0 || i < 6}))).map((x, i) => {
      const at = (i - 3) * 2.6;
      const cap = enter(2.3, 1.05);
      tray.add(box(2.36, 0.12, 2.36, 0.05, 'slate', at, 0.79, 0, 0.8), box(0.26, 0.5, 0.9, 0.05, 'stem', at, 1, 0, 0.5, 3), box(0.9, 0.5, 0.26, 0.05, 'stem', at, 1, 0, 0.5, 3), cap);
      return {...x, cap, x: at};
    });
    put(tray, [s * 11, 1.2, 6]).rotation.x = 0.62;
    const side = new THREE.Group();
    side.add(flip.g, tray);
    scene.add(side);
    return {side, flip, last, caps};
  });
  const pages = script(5.6, 7.4, (q) => {
    text(q, c.t({zh: '剧本', en: 'Script'}), 2.8, 3.5, 1.5, {align: 'center'});
    [4.5, 5.15, 5.8].forEach((y, i) => bar(q, 1.1, y, i === 2 ? 2.1 : 3.4, 0.16, 'line'));
  });
  const [name, miss] = [tag(c.t(MODEL), 1.3), tag(c.t({zh: '没执行', en: 'Not run'}), 1.15)];
  scene.add(put(pages, [0, 0, -5]), name, miss);
  const all = cam({p: [0, 0, 6], k: 40.4, uv: [960, 768]});
  // 两边一起看、只看剧本、两边一起数、只看少做的那边：直接切，不看的清走
  const cuts = [Math.round(who) - 4, B, D];
  const shot = (t: number) => cuts.filter((x) => t >= x).length;
  const less = cam({p: [11, 2, 6], k: 54, uv: [960, 614]});
  return {
    scene,
    cuts,
    names: (t) => {
      const o = soft(t, A + 6, 12);
      return [{t: c.t(CONTENT), x: -11, z: 7, o}, {t: c.t(MARKER), x: 11, z: 7, o}].filter((_, i) => shot(t) !== 1 && (i || shot(t) < 3));
    },
    pose: (t) => {
      const now = shot(t);
      pages.visible = now < 3;
      sides.forEach(({side, flip, last, caps}, i) => {
        side.visible = now !== 1 && (i > 0 || now < 3);
        const n = clamp((t - (B - 8)) / (beat * last)) * last;
        // 每一轮的后半拍才翻
        const k = Math.floor(n);
        flip.set(k + clamp((n - k - 0.35) / 0.65) ** 1.6);
        caps.forEach(({at, on, cap, x}) => {
          const u = into(t, at - 9, 9);
          cap.visible = on && t > at - 9;
          put(cap, [x, mix(7, 0.74, u) + 0.35 * nudge(t, at, 7), 0]);
        });
      });
      pop(name, [2.2, 6.6, -4.2], t, who + 2, Infinity);
      name.visible &&= now === 1;
      pop(miss, [15.5, 4.1, 5], t, gap, Infinity);
      return now === 1 ? travel(t, cuts[0], cam({p: [0, 4.2, -5], k: 84, uv: [960, 536], ap: 0.2}), [], 0.0002) : now === 3 ? travel(t, D, less, [], 0.0003) : travel(t, A, all);
    },
  };
};

/** 3-A：p3-01 到 p3-04；3-B：p3-05、p3-06；3-C：p3-07、p3-08；3-D：p3-09 到 p3-12；3-E：p3-13 到 p3-15。 */
export const P3WhenToStop: Act = ({w, at, word}) => {
  const [[a, b], e, f, [g, h], i] = [w('p3-01', 'p3-04'), w('p3-05', 'p3-06'), w('p3-07', 'p3-08'), w('p3-09', 'p3-12'), w('p3-13', 'p3-15')];
  const mark = Math.round(word('p3-02', {zh: '就是模型', en: 'which comes'})) - 4;
  const has = Math.round(word('p3-04', {zh: '有调用', en: 'a call'})) - 8;
  return [
    [[a, mark], papers],
    [[mark, at('p3-04')], marks],
    [[at('p3-04'), has], papers],
    [[has, b], marks],
    [e, stream],
    [f, review],
    [[g, at('p3-12')], fork],
    [[at('p3-12'), h], whole],
    [i, score],
  ];
};
