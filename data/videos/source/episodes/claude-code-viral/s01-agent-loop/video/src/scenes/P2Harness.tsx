import {Bubble, cam, Cord, glide, mix, plug, pointer, proj, put, Sign, socket, soft, into, stage, tag, travel, unproj} from '../look';
import type {Act, Build, P3} from '../look';
import {bench, CX, DX, EYE, fall, hop, LX, nods, onTray, TX, UP, YES} from './bench';
import {ask, FILES, gives, HELLO, LS, PRINTED, PY, says, YOU} from './common';

/** 2-A 开头：两截线之间站着你；你让开，插头插座合上，程序接过这一趟。线皮上印的是代码。 */
const swap: Build = (c) => {
  const A = c.at('p2-01');
  const [mid, prog] = [c.word('p2-01', '中间人', 'the middleman'), c.word('p2-01', '程序', 'a program')];
  const [leave, hit] = [c.lang === 'zh' ? mid - 4 : A + 8, Math.max(prog + 6, A + 44)];
  const scene = stage();
  const [P, S] = [plug(1.5), socket(1.5)];
  const [l, r] = [new Cord(0.62, PRINTED, [false, false], 1), new Cord(0.62, PRINTED, [false, false], 1)];
  const me = pointer(c.t(YOU), 1.05);
  scene.add(P, S, l.g, r.g, me);
  const Y = 2.15;
  /** 离合上还差多远。 */
  const gap = (t: number) => 5.4 * (1 - 0.55 * soft(t, hit - 34, 24) - 0.45 * into(t, hit - 8, 8));
  return {
    scene,
    shape: (f) => {
      const g = gap(f + 0.25);
      l.shape([[-40, 0.62, 9], [-26, 0.62, 5], [-15 - g * 0.6, 1.2, 7.4], [-8.4 - g, Y, 6.3], [-6.4 - g, Y, 6.3]]);
      r.shape([[6.4 + g, Y, 6.3], [8.4 + g, Y, 6.3], [15 + g * 0.6, 1.2, 5.2], [26, 0.62, 7.6], [40, 0.62, 3]]);
    },
    pose: (t) => {
      const g = gap(t);
      put(P, [-g, Y, 6.3]);
      put(S, [g, Y, 6.3]);
      const v = travel(t, A, cam({p: [0, Y, 6.3], k: 47, uv: [960, 560], ap: 0.3}), [], 0.0005);
      const go = 0.14 * Math.max(0, t - hit);
      l.flow(go, 1);
      r.flow(go, 1);
      const at = proj(v, [-1.2, Y + 2.4, 6.3]);
      me.visible = t < leave + 40;
      put(me, unproj(v, glide(t, [[leave, at], [leave + 34, [1240, -330]]]), 12)).scale.setScalar(1.05);
      return v;
    },
  };
};

/** 2-A 到 2-C 一镜到底：Claude 落在正中，四件事挨个推近，拉开挂上牌子，再推回 Claude。 */
const four: Build = (c) => {
  const [A2, A3, A4, A5, A6, A7, A8, A9, A10, A11] = [2, 3, 4, 5, 6, 7, 8, 9, 10, 11].map((n) => c.at(`p2-${String(n).padStart(2, '0')}`));
  const [seat, think, pick] = [c.word('p2-02', '放在正中', 'in the center'), c.word('p2-02', '只管想', 'reason'), c.word('p2-02', '只管拿', 'decide')];
  const kinds = c.word('p2-03', '四件事', 'four things');
  const [said, got] = [c.word('p2-04', '你说过', 'your messages'), c.word('p2-04', '跑出来', 'the results')];
  const [file, term] = [c.word('p2-05', '你的文件', 'your files'), c.word('p2-05', '你的终端', 'your terminal')];
  const [free, wait] = [c.word('p2-06', '哪些事能', 'what it can do'), c.word('p2-06', '哪些得', 'what needs')];
  const [on, off] = [c.word('p2-07', '接着干', 'keep going'), c.word('p2-07', '什么时候停', 'when to stop')];
  const name = c.word('p2-08', 'Harness', 'harness');
  const [brand, inside] = [c.word('p2-09', '就是', 'is a harness'), c.word('p2-09', 'Claude 是', 'Claude is the model')];
  const [both, agent] = [c.word('p2-10', '合在一起', 'takes both'), c.word('p2-10', 'Agent', 'agent')];
  const [see, act, held] = [c.word('p2-11', '看得见', 'it can see'), c.word('p2-11', '动得了', 'it can act'), c.word('p2-11', '管得住', 'kept in check')];
  const land = Math.max(seat + 6, A2 + 26);
  const allow = Math.max(wait + 34, A6 + 96);
  const [U, L, R] = [new Bubble(ask(c)), new Bubble(says(LS)), new Bubble(gives(FILES))];
  const step = Math.min(10, (A4 - kinds) / 5);
  const no = (n: number, p: P3 | ((t: number) => P3), b: number) => ({o: tag(String(n), 1.9), p, a: kinds - 12 + n * step, b});
  /** 批准卡抬起来放行，再落下来拦住。 */
  const lift = (t: number) => 1.9 * soft(t, free - 12, 18) * (1 - into(t, wait - 10, 12)) + hop(t, wait + 2, 0.5, 10) + hop(t, held, 1.1, 20);
  return bench(c, {
    says: [{b: U, how: 'here'}, {b: L, how: 'here'}, {b: R, how: 'here'}, {b: new Bubble(says(PY)), how: 'log', a: term - 4}],
    runs: [{cmd: LS, rows: [FILES], type: -99, hit: -80, out: -76}, {cmd: PY, rows: [HELLO], type: term + 2, hit: allow + 22, out: allow + 28}],
    lit: (f) => (f >= file && f < term - 6 ? FILES : ''),
    tile: (t) => [0, t < A3 ? fall(t, land, 24, 16) : 1.7 * soft(t, both - 22, 18) * (1 - into(t, both + 4, 10)) + hop(t, both + 14, 0.4, 8), 0],
    joined: (t) => soft(t, land + 4, 14),
    nod: (t) => nods(t, think, pick, inside + 4),
    gate: lift,
    allow: [allow],
    you: {keys: [[wait + 2, [2060, 740]], [allow - 4, YES], [allow + 8, YES], [allow + 44, [2060, 740]]], size: () => 0.46, hits: [allow]},
    go: [
      {leg: 'run', a: free - 2, d: 30},
      {leg: 'run', a: wait - 22, d: 34, hold: [0.3, allow + 6]},
      {leg: 'ask', a: see - 6, d: 26, stay: 200}, {leg: 'run', a: act - 6, d: 26, stay: 200},
    ],
    live: (t) => 0.9 * soft(t, on - 16, 14) * (1 - soft(t, A8 - 4, 12)) + soft(t, both + 10, 14) * (1 - soft(t, A11 - 4, 14)),
    halt: [off, both + 10],
    view: (t) =>
      travel(
        t,
        A2,
        EYE.tile,
        [
          [A3 - 16, A3 + 26, EYE.whole],
          [A4 - 14, A4 + 26, EYE.talk],
          [A5 - 24, A5 + 16, EYE.desk],
          [A6 - 14, A6 + 20, EYE.gate],
          [A7 - 12, A7 + 26, EYE.over],
          [A8 - 14, A8 + 26, EYE.whole],
          [inside - 16, inside + 24, EYE.named],
          [A10 - 12, A10 + 24, EYE.whole],
          [A11 - 12, A11 + 30, EYE.named],
        ],
        0.00014,
      ),
    tags: [no(1, [CX + 5.6, UP + 16.6, -4.4], A5 - 10), no(2, [LX - 7.4, UP + 9.6, -5], A6 - 10), no(3, (t) => [DX - 5.8, UP + 6.1 + lift(t), 0.5], A7 - 8), no(4, [-10.2, UP + 1.4, 8.4], A8 - 6)],
    bump: [[U, said], [R, got]],
    sign: {o: new Sign(['Harness', 'Claude Code']), a: name + 6, turn: brand + 2},
    chapter: (t) => soft(t, A3 + 6, 12) * (1 - soft(t, A4 - 14, 10)) + soft(t, A8 + 20, 12) * (1 - soft(t, inside - 18, 10)) + soft(t, A10 + 18, 12) * (1 - soft(t, A11 - 14, 10)),
    halo: onTray([A2, A3 - 2], [A4, A7 - 2]),
  });
};

/** 2-A 开头是插头；后面到 2-C 是同一镜。 */
export const P2Harness: Act = ({w, at}) => {
  const [from, end] = w('p2-01', 'p2-03');
  return [
    [[from, at('p2-02')], swap],
    [[at('p2-02'), end], four],
    [w('p2-04', 'p2-07'), four],
    [w('p2-08', 'p2-11'), four],
  ];
};
