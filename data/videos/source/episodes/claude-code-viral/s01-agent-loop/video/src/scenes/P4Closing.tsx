import * as THREE from 'three';
import {above, add3, box, Bubble, cam, Cord, extrude, into, keycap, mix, out, plate, plug, print, proj, put, Sign, soft, stage, text, travel, wide} from '../look';
import type {Act, Build, Clock, P3} from '../look';
import {bench, DX, EYE, fall, hop, nods, onTray, rise, roster, UP} from './bench';
import {ask, FILES, gives, HELLO, LS, PY, says} from './common';

/** 记忆：一只敞口的卡片盒，插着几张卡，正面写着名字。原点在底面中心。 */
const memory = (c: Clock) => {
  const [w, h, d] = [8.4, 4, 5];
  const g = new THREE.Group();
  const wall = (bw: number, bh: number, bd: number, x: number, y: number, z: number) => box(bw, bh, bd, 0.16, 'knob', x, y, z, 0.6, 4);
  g.add(wall(w, 0.4, d, 0, 0.2, 0), wall(w, h, 0.4, 0, h / 2, d / 2 - 0.2), wall(w, h + 0.6, 0.4, 0, h / 2 + 0.3, 0.2 - d / 2), wall(0.4, h, d, 0.2 - w / 2, h / 2, 0), wall(0.4, h, d, w / 2 - 0.2, h / 2, 0));
  [0, 1, 2, 3].forEach((i) => g.add(box(w - 1.1, h + 0.5, 0.12, 0.05, i % 2 ? 'white' : 'claude', (i % 2 ? 0.12 : -0.12), h / 2 + 0.9 + i * 0.28, 1.3 - i * 0.78, 0.8, 2)));
  g.add(put(print(w, h, (q) => text(q, c.t({zh: '记忆', en: 'Memory'}), w / 2, h / 2 + 0.55, 1.6, {align: 'center'}), 128), [0, h / 2, d / 2 + 0.012]));
  return g;
};

/** 前沿那块牌子的背面。 */
const CRAFT = {zh: 'Harness 工程', en: 'Harness engineering'};
/** 记忆盒在托盘里哪里。 */
const MEMO: P3 = [19.6, UP, 9.4];
/** 批准卡立在工具单子前面，单子要抬这么高，五行才都露得出来，下沿也还藏在卡后面。 */
const CLEAR = 3.8;
/** 4-A：线一直不变，只往托盘里添东西：工具多几样，批准卡落回来，再落下一盒记忆；牌子翻成 Harness 工程。 */
const grow: Build = (c) => {
  const [A1, A2, A3] = [1, 2, 3].map((n) => c.at(`p4-0${n}`));
  const loop = c.word('p4-01', '这个循环', 'Leave the loop');
  const [tools, gates, mind] = [c.word('p4-02', '多几样', 'more tools'), c.word('p4-02', '多几道', 'a few more permission'), c.word('p4-02', '一份记忆', 'some memory')];
  const craft = c.word('p4-03', 'Harness', 'harness');
  const [train, most, outer] = [c.word('p4-04', '训练', 'Only a few'), c.word('p4-04', '大多数人', 'When most'), c.word('p4-04', '造的', 'what they build')];
  const board = roster(c, 5);
  const box1 = memory(c);
  const seat = gates + 6;
  const drop = Math.max(mind + 6, seat + 20);
  /** 推近时看得平一些，卡挡得多一点，单子再抬半截。 */
  const near = (t: number) => 1 - soft(t, A3 - 12, 42) + soft(t, train - 14, 40) * (1 - soft(t, most - 10, 44));
  return bench(c, {
    says: [ask(c), says(LS), gives(FILES), says(PY)].map((m) => ({b: new Bubble(m), how: 'here'})),
    // 第二条命令停在那里等你点头，4-B 接着用
    runs: [{cmd: LS, rows: [FILES], type: -99, hit: -80, out: -76}, {cmd: PY, rows: [HELLO], type: -60, hit: 1e6, out: 1e6}],
    live: (t) => 0.45 + 0.55 * soft(t, loop - 8, 12),
    next: c.at('p4-05'),
    gate: (t) => (t < seat - 14 ? 50 : fall(t, seat, 26)),
    nod: (t) => nods(t, train + 20),
    view: (t) => travel(t, A1, EYE.whole, [[A2 - 12, A2 + 30, {...EYE.work, p: [8.2, 0, 1], k: 39, uv: [960, 705]}], [A3 - 12, A3 + 30, EYE.whole], [train - 14, train + 26, {...EYE.named, k: 41, uv: [960, 352]}], [most - 10, most + 34, EYE.whole]], 0.00014),
    sign: {o: new Sign(['Harness', c.t(CRAFT)]), a: A1 + 8, turn: craft + 4},
    more: [
      {o: board.g, at: (t) => { board.show(t < tools ? 1 : Math.min(5, 2 + Math.floor((t - tools) / 6))); put(board.g, [DX, UP + hop(t, tools, 0.8, 18) + (CLEAR + 0.5 * near(t)) * soft(t, seat - 10, 22), -7.4]); }},
      {o: box1, at: (t) => { box1.visible = t > drop - 14; put(box1, add3(MEMO, 0, fall(t, drop, 26), 0)); }},
    ],
    tile: (t) => [0, hop(t, outer, 0, 1), 0],
    chapter: (t) => (1 - soft(t, A2 - 14, 10)) + soft(t, A3 + 24, 12) * (1 - soft(t, train - 16, 10)) + soft(t, most + 28, 12),
  });
};

/** 「要紧的事」怎么办：一条拨片，左边自动，右边先问我。原点在底边中心，set 是拨过去几成。 */
const dial = (c: Clock) => {
  const [w, h, tw, th, ty] = [9.4, 4.5, 8.1, 1.9, 1.45];
  const half = tw / 2;
  const words = [c.t({zh: '自动', en: 'Auto'}), c.t({zh: '先问我', en: 'Ask first'})];
  const fs = Math.min(1.1, ...words.map((s) => (half - 0.8) / wide(s, 1)));
  const g = new THREE.Group();
  g.add(
    put(extrude(plate(w, h, 0.95), 1.2, 0.2, 'white', 0.55), [0, h / 2, 0]),
    put(print(w, h, (q) => text(q, c.t({zh: '要紧的事', en: 'What matters'}), w / 2, 1.62, 1.25, {align: 'center'}), 128), [0, h / 2, 0.012]),
    put(extrude(plate(tw, th, 0.6), 0.14, 0.05, 'you', 0.8), [0, ty, 0.1]),
    put(print(tw, th, (q) => words.forEach((s, i) => text(q, s, half * (i + 0.5), th / 2 + fs * 0.35, fs, {align: 'center'})), 128), [0, ty, 0.112]),
  );
  /** 拨片是墨底的，停在谁那边，就写谁的字。 */
  const knob = new THREE.Group();
  const faces = words.map((s) => put(print(half, th, (q) => text(q, s, half / 2, th / 2 + fs * 0.35, fs, {color: 'light', align: 'center'}), 128), [0, 0, 0.015]));
  knob.add(extrude(plate(half - 0.14, th - 0.24, 0.5), 0.42, 0.12, 'ink', 0.5), ...faces);
  g.add(knob);
  const set = (u: number) => {
    put(knob, [mix(-half / 2, half / 2, u), ty, 0.5]);
    faces.forEach((m, i) => (m.visible = i === (u < 0.5 ? 0 : 1)));
  };
  set(0);
  /** 右半边的中间，指针按这里。 */
  return {g, set, ask: [half / 2 + 1.2, ty, 0.5] as P3};
};
/** 拨片立在笔记本前面的哪里。 */
const DIAL: P3 = [18.2, UP, 5.6];
/** 拨片和批准卡放在一个画面里：卡抬着就是直接放行，落下来就是先问。 */
const BOTH = cam({p: [DX + 1.2, UP + 3.4, -0.6], k: 54, uv: [960, 470], e: 0.2, d: 130});

/** 4-B 一镜到底：你在托盘外面，看着、走开、回来插一句；然后手边两样，批准卡和 Esc，一样一个画面。 */
const yours: Build = (c) => {
  const [A5, A6, A7] = [5, 6, 7].map((n) => c.at(`p4-0${n}`));
  const [watch, leave, cut] = [c.word('p4-05', '看着', 'can watch'), c.word('p4-05', '走开', 'step away'), c.word('p4-05', '插一句', 'jump in')];
  const [nod, grave, set] = [c.word('p4-06', '点头', 'your approval'), c.word('p4-06', '要紧的事', 'for anything'), c.word('p4-06', '设成', 'set it')];
  const [esc, hit, turn] = [c.word('p4-07', 'Esc', 'Escape'), c.word('p4-07', '按一下', 'press once'), c.word('p4-07', '换个方向', 'then steer')];
  /** 先拨到「先问我」，卡才落下来；落稳了你再点「允许」。 */
  const flip = Math.min(set - 4, A7 - 72);
  const down1 = flip + 18;
  const allow = flip + 38;
  const drop = Math.max(cut + 6, leave + 50);
  const k = keycap('Esc', 9.4, 4.4);
  k.rotation.x = 0.3;
  const down = hit + 6;
  /** 键帽离镜头近，按下去要走 23 个像素：分 4 帧走，3 帧走会有一帧跳过去。 */
  const sunk = (t: number) => 0.55 * soft(t, down - 4, 4) * (1 - soft(t, down + 2, 6));
  /** 键帽等镜头快停稳了才从右上方滑进来，早了会压住字幕。 */
  const slide = Math.max(esc - 10, A7 + 22);
  const aside = cam({p: [-4.4, 0, 8], k: 25.6, uv: [960, 730], d: 130});
  const [board, box1, sw] = [roster(c, 5), memory(c), dial(c)];
  const steer = new Bubble({from: 'you', lines: [c.t({zh: '先别动 notes.txt', en: 'Leave notes.txt alone'})]});
  return bench(c, {
    says: [...[ask(c), says(LS), gives(FILES), says(PY)].map((m) => ({b: new Bubble(m), how: 'here' as const})), {b: steer, how: 'hand', a: drop, d: 32}],
    runs: [{cmd: LS, rows: [FILES], type: -99, hit: -80, out: -76}, {cmd: PY, rows: [HELLO], type: -60, hit: allow + 14, out: allow + 20}],
    live: () => 1,
    go: [{leg: 'run', a: down1 - 12, d: 34, hold: [0.3, allow + 6]}],
    halt: [down + 2, turn + 14],
    // 卡先抬着，线从底下过；拨完才落下来。下一样登场之前收走
    gate: (t) => 2.2 * soft(t, A5 + 6, 18) * (1 - into(t, down1 - 12, 12)) + hop(t, nod, 0.7, 16) + hop(t, down1, 0.5, 10) + rise(t, A7 - 2),
    allow: [allow],
    you: t0(sw.ask, {watch, leave, flip, allow, down, turn, A5, A6, A7}),
    // 上一镜添的东西先收走，桌上只留这一镜要用的
    sign: {o: new Sign(['Harness', c.t(CRAFT)]), a: -99, turn: -99, off: A5 + 4},
    view: (t) => travel(t, A5, EYE.whole, [[A5 - 2, A5 + 36, aside], [drop - 36, drop - 6, {...EYE.read, p: [-9.4, 0, 3]}], [Math.max(A6 - 6, drop + 24), Math.max(A6 + 38, drop + 60), BOTH], [A7 - 10, A7 + 34, cam({p: [1.6, 0, 21], k: 40, uv: [960, 752], ap: 0.62, fz: 24, e: 0.46})]], 0.00014),
    more: [{o: board.g, at: (t) => { board.g.visible = t < A5 + 26; put(board.g, [DX, UP + CLEAR + rise(t, A5 + 8), -7.4]); }}, {o: box1, at: (t) => { box1.visible = t < A5 + 26; put(box1, add3(MEMO, 0, rise(t, A5 + 6), 0)); }}, {o: sw.g, at: (t) => { sw.g.visible = t > grave - 16 && t < A7 + 14; sw.set(soft(t, flip, 9)); put(sw.g, add3(DIAL, 0, fall(t, grave - 2, 26) + rise(t, A7 - 2), 0)); }}, {o: k, at: (t) => { const u = 1 - out(t, slide, 26); k.visible = t > slide - 1; put(k, [0.6 + 34 * u, 0.5 + 6 * u - sunk(t), 22.4]); }}],
    halo: onTray([drop - 14, A6]),
    chapter: (t) => 1 - soft(t, drop - 42, 10),
  });
};
/** 按 Esc 时指针尖在画面哪里：键帽顶上靠右，不盖住字。 */
const ESC: [number, number] = [1010, 668];
/** 指针的路：先在边外看着，走开；拨到「先问我」，按「允许」；按 Esc。插话那一下由递气泡的手势管。 */
const t0 = (ask: P3, {watch, leave, flip, allow, down, turn, A5, A6, A7}: Record<'watch' | 'leave' | 'flip' | 'allow' | 'down' | 'turn' | 'A5' | 'A6' | 'A7', number>) => {
  const [dialed, yes] = [proj(BOTH, add3(DIAL, ...ask)), proj(BOTH, add3([DX, UP, -0.6], 2, 1.3, 0.4))];
  const gone = Math.max(A7 - 20, allow + 14);
  return {
    z: 28,
    bare: (t: number) => t > leave + 17 && t < gone + 26,
    /** 推近了就把指针收小，不然比按钮还大。 */
    size: (t: number) => (t < A6 ? 0.92 : t < gone + 26 ? 0.44 : 0.8),
    hits: [flip, allow, down],
    keys: [
      [A5 - 1, [-200, 700]], [A5 + 34, [120, 560]], [watch, [120, 560]], [watch + 14, [150, 520]], [leave - 4, [150, 520]], [leave + 17, [-260, 640]], [leave + 17, [2060, 740]],
      [flip - 30, [2060, 760]], [flip - 3, dialed], [flip + 8, dialed], [allow - 4, yes], [allow + 8, yes], [gone, [yes[0] + 30, yes[1] + 24]], [gone + 26, [2060, 760]],
      [down - 30, [1330, 656]], [down - 4, ESC], [down + 10, ESC], [turn + 20, [1180, 690]], [turn + 400, [1190, 694]],
    ] as [number, [number, number]][],
  };
};

/** 4-C：信源和版权。字都在画面这一层，桌上只留一个拔下来的插头。 */
const credit: Build = (c) => {
  const A = c.at('p4-08');
  const scene = stage();
  const cord = new Cord(0.44, '', [false, false]);
  cord.shape([[-34, 0.45, 6.4], [-22, 0.45, 10.4], [-10, 0.45, 8.6], [0.9, 1.28, 10], [2.6, 1.3, 9.74]]);
  const p = put(plug(0.9), [6.4, 1.3, 9.2]);
  p.rotation.y = 0.14;
  scene.add(p, cord.g);
  return {
    scene,
    reach: 34,
    card: (t) => ({
      rows: [
        {t: c.t({zh: '信源', en: 'Source'}), as: 'note'},
        {t: 'Learn Claude Code', as: 'title', gap: 6},
        {t: 'github.com/shareAI-lab/learn-claude-code', as: 'code', gap: 22},
        {t: 'MIT · Copyright (c) 2024 shareAI Lab', as: 'note', gap: 34},
      ],
      x: 'center',
      y: 196,
      o: soft(t, A + 2, 14),
    }),
    pose: (t) => {
      cord.flow(0, 0);
      return travel(t, A, above({p: [0, 0, 0], k: 40, uv: [960, 436]}), [], 0.0002);
    },
  };
};

/** 4-A：p4-01 到 p4-04；4-B：p4-05 到 p4-07；4-C：p4-08。 */
export const P4Closing: Act = ({w}) => [
  [w('p4-01', 'p4-04'), grow],
  [w('p4-05', 'p4-07'), yours],
  [w('p4-08'), credit],
];
