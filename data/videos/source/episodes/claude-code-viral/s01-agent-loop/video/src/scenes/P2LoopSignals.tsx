import {above, add3, bar, Bubble, Cord, paper, plug, put, socket, soft, stage, tag, text, travel} from '../look';
import type {Act, Build, Clock, Msg, P3, Pair} from '../look';
import {ASK, CALL, DONE, HAS, NONE, OUT} from './common';
import {agent, EYE, mate, nods, ring} from './ring';
import type {Plan, Say} from './ring';

const TOOL: Pair = {zh: '工具调用', en: 'Tool call'};
const done = (c: Clock): Msg => ({from: 'claude', lines: [c.t(DONE)], code: false});
/** 插头上方立小牌子的地方。 */
const LEFT: P3 = [-2.6, 3.7, 6.3];
const under = (b: Bubble) => (at: P3[], i: number): P3 => add3(at[i] ?? [0, 0, 0], -b.w / 2 + 0.15, -b.h / 2 - 2.05, 0.1);

/** 1-C 到 2-D 前半：插头一咬合，命令自己过去、结果自己回来，接成一圈，这就是 Agent；再清空窗口，从你的第一句话讲起。 */
export const first: Build = (c) => {
  const [A, B, C, D, E, F, G, H, J, K] = ['p1-09', 'p1-10', 'p2-01', 'p2-03', 'p2-04', 'p2-05', 'p2-07', 'p2-08', 'p2-10', 'p2-12'].map(c.at);
  const said = c.word('p2-04', {zh: '你和模型', en: 'you and the model'});
  const only = c.word('p1-09', {zh: '只会输出', en: 'only outputs'});
  const hit = c.word('p1-10', {zh: '程序', en: 'program'});
  const name = c.word('p2-01', {zh: 'Agent', en: 'agent'});
  const [loop, two] = [c.word('p2-02', {zh: '一个循环', en: 'one loop'}), c.word('p2-02', {zh: '两个信号', en: 'two signals'})];
  const drop = Math.max(c.word('p2-03', {zh: '进了对话', en: 'goes into'}), D + 54);
  const ask = c.word('p2-05', {zh: '带着', en: 'takes'});
  const [call, please] = [c.word('p2-06', {zh: '工具调用', en: 'a tool call'}), c.word('p2-06', {zh: '请帮我', en: 'please run'})];
  const [sees, runs, back] = [c.word('p2-07', {zh: '看到调用', en: 'sees a call'}), c.word('p2-07', {zh: '就替模型', en: 'it runs'}), c.word('p2-07', {zh: '再把结果', en: 'puts the result'})];
  const again = c.word('p2-08', {zh: '带着', en: 'asks again'});
  const [reply, none, exit] = [c.word('p2-09', {zh: '回答里', en: 'the reply'}), c.word('p2-09', {zh: '没有调用', en: 'no call'}), c.word('p2-09', {zh: '退出', en: 'exits'})];
  const [yes, no] = [c.word('p2-10', {zh: '有调用', en: 'A call'}), c.word('p2-10', {zh: '没调用', en: 'No call'})];
  const both = c.word('p2-11', {zh: '两个信号', en: 'two signals'});
  const [cmd, see, judge] = [c.word('p2-12', {zh: '跑命令', en: 'running commands'}), c.word('p2-12', {zh: '看结果', en: 'watching results'}), c.word('p2-12', {zh: '判断', en: 'Deciding'})];
  const wipe = D - 14;
  const [Q, C2] = [new Bubble(ASK), new Bubble(CALL)];
  const says: Plan['talk'] = [
    {from: 0, says: [{b: new Bubble(ASK), how: 'here', a: 0}, {b: new Bubble(CALL), how: 'mouth', a: only - 6}, {b: new Bubble(OUT), how: 'screen', a: hit + 50}]},
    {from: wipe, says: [{b: Q, how: 'hand', a: drop}, {b: C2, how: 'mouth', a: call - 34}, {b: new Bubble(OUT), how: 'screen', a: back - 8}, {b: new Bubble(done(c)), how: 'mouth', a: reply - 10}]},
  ];
  /** 整圈亮着的几段：接成环以后、说「有调用就转」的时候。 */
  const spin = (t: number, a: number, b: number) => soft(t, a, 14) * (1 - soft(t, b, 14));
  return ring(c, {
    talk: says,
    view: (t) =>
      travel(
        t,
        A,
        EYE.pair,
        [
          [B - 8, hit - 4, EYE.join],
          [hit + 12, hit + 74, EYE.wide],
          [C - 22, C + 30, EYE.rise],
          [D - 26, D + 20, EYE.chat],
          [E - 30, E + 16, EYE.talk], // 赶在这句字幕出来之前推完，不然线从字幕上压过去
          [F - 16, F + 30, EYE.pair],
          [please - 20, please + 30, EYE.near],
          [G - 20, G + 26, EYE.wide],
          [H - 10, H + 36, EYE.near],
          [J - 24, J + 18, EYE.plug],
          [K - 16, K + 30, EYE.desk],
          [judge - 28, judge + 14, EYE.tile],
        ],
        0.00014,
      ),
    joint: (t) => mate(t, hit),
    grown: (t) => [soft(t, hit + 30, 22), soft(t, hit + 70, 24)],
    live: (t) => spin(t, hit + 82, wipe) + spin(t, yes - 6, no - 6) + spin(t, cmd - 8, judge - 6),
    runs: [{type: hit + 29, hit: hit + 34, files: hit + 38}, {type: runs + 4, hit: runs + 24, files: runs + 28}, {type: cmd - 14, hit: cmd + 6, files: see - 2}],
    go: [
      ['out', hit + 3, 14, 200], ['run', hit + 17, 12, 200], ['back', hit + 30, 30, 200], ['ask', hit + 70, 30, 200],
      ['out', loop - 4, 16], ['run', loop + 10, 16], ['back', loop + 24, 16], ['ask', loop + 38, 18],
      ['ask', ask - 6, 40],
      ['out', sees - 14, 18], ['run', runs - 6, 16], ['back', back - 6, 30],
      ['ask', again - 4, 36],
      ['out', none - 12, 20],
    ],
    halt: exit,
    bump: [[Q, said]],
    nod: (t) => nods(t, only - 6, ask + 32, call - 36, again + 30, reply - 12, judge + 2),
    tags: [
      {o: tag(c.t(HAS), 1.3), p: [-7.2, 3.9, 6.3], a: two - 4, b: wipe - 6},
      {o: tag(c.t(NONE), 1.3), p: [1.6, 3.9, 6.3], a: two + 10, b: wipe - 3},
      {o: tag(c.t(TOOL)), p: (at) => under(C2)(at, 1), a: call, b: G - 10},
      {o: tag(c.t(HAS), 1.2), p: LEFT, a: sees + 2, b: back - 4},
      {o: tag(c.t(NONE), 1.2), p: LEFT, a: none + 6, b: J - 14},
      {o: tag(c.t(HAS), 1.2), p: [-6.6, 3.7, 6.3], a: yes, b: K - 12},
      {o: tag(c.t(NONE), 1.2), p: [1.2, 3.7, 6.3], a: no, b: K - 9},
    ],
    chapter: (t) => soft(t, hit + 60, 12) * (1 - soft(t, D - 26, 12)),
    named: (t) => {
      const wide = soft(t, hit + 66, 12) * (1 - soft(t, D - 28, 12)) + soft(t, G + 14, 12) * (1 - soft(t, H - 12, 10));
      return {model: wide, program: wide + soft(t, B + 18, 12) * (1 - soft(t, hit + 6, 10)), computer: wide};
    },
    card: (t) => agent(t, name, loop - 14),
  });
};
/** 图纸上的循环：agent_loop 的原句，省掉的地方写省略号，右边是一句人话。 */
const LOOP: [code: string, say?: Pair][] = [
  ['while True:', {zh: '一直转', en: 'keep going'}],
  ['    response = client.messages.create('],
  ['    …'],
  ['    if not tool_calls:', {zh: '没有调用', en: 'no call'}],
  ['        return', {zh: '就停', en: 'then stop'}],
  ['    …'],
  ['        output = run_bash(block.input["command"])', {zh: '替它执行', en: 'run it'}],
  ['    …'],
  ['    messages.append({"role": "user", "content": results})', {zh: '塞回对话', en: 'put it back'}],
];
/** 圆角方框上的一圈点，从下边中间往右走；两头各留 gap 长给插头插座。 */
const frame = (w: number, h: number, r: number, y: number, gap: number, n = 90): P3[] => {
  const [a, b, q] = [w / 2, h / 2, (Math.PI / 2) * r];
  const arc = (x: number, z: number, from: number) => (d: number): [number, number] => [x + r * Math.cos(from - d / r), z + r * Math.sin(from - d / r)];
  const seg: [number, (d: number) => [number, number]][] = [
    [a - r, (d) => [d, b]],
    [q, arc(a - r, b - r, Math.PI / 2)],
    [h - 2 * r, (d) => [a, b - r - d]],
    [q, arc(a - r, r - b, 0)],
    [w - 2 * r, (d) => [a - r - d, -b]],
    [q, arc(r - a, r - b, -Math.PI / 2)],
    [h - 2 * r, (d) => [-a, r - b + d]],
    [q, arc(r - a, b - r, Math.PI)],
    [a - r, (d) => [r - a + d, b]],
  ];
  const all = seg.reduce((s, x) => s + x[0], 0);
  return Array.from({length: n + 1}, (_, i) => {
    let d = gap + ((all - gap * 2) * i) / n;
    const at = seg.find(([l]) => d <= l + 1e-6 || ((d -= l), false)) ?? seg[seg.length - 1];
    const [x, z] = at[1](d);
    return [x, y, z];
  });
};
/** 2-D 后半：那三十来行写的就是这个循环。一张图纸，线绕着它走一圈。 */
const drawing: Build = (c) => {
  const A = c.at('p2-13');
  const scene = stage();
  const [W, H] = [36.4, 15.4];
  const page = paper(W, H, (q) => {
    for (let x = 1; x < W; x++) {
      bar(q, x - 0.012, 0, 0.024, H, 'grid');
    }
    for (let y = 1; y < H; y++) {
      bar(q, 0, y - 0.012, W, 0.024, 'grid');
    }
    LOOP.forEach(([code, say], i) => {
      const y = 1.95 + i * 1.48;
      if (!i) {
        bar(q, 1.15, y - 0.86, 5.95, 1.2, 'mark');
      }
      text(q, code, 1.4, y, 0.83, {font: 'code', color: code.trim() === '…' ? 'soft' : 'ink'});
      if (say) {
        text(q, c.t(say), W - 1.3, y, 1.02, {align: 'right'});
      }
    });
  });
  const h = 20.6;
  const cord = new Cord(0.5, '', [false, false], 1.25, 900);
  cord.shape([[3.7, 1.2, h / 2], [4.4, 1.05, h / 2], ...frame(42.4, h, 4.2, 0.55, 5.2), [-4.4, 1.05, h / 2], [-3.7, 1.2, h / 2]]);
  scene.add(page, put(plug(0.84), [-0.04, 1.2, h / 2]), put(socket(0.84), [0, 1.2, h / 2]), cord.g);
  return {
    scene,
    reach: 34,
    pose: (t) => {
      cord.flow(t * 0.2, 1);
      return travel(t, A, above({p: [0, 0, 0], k: 35.4, uv: [960, 446]}), [], 0.0002);
    },
  };
};

/** 2-E、2-F：拿一句话走两轮。第一轮有调用，接着转；第二轮只有文字，停。 */
const second: Build = (c) => {
  const [A, F, G, H, I] = ['p2-14', 'p2-20', 'p2-21', 'p2-22', 'p2-23'].map(c.at);
  const [drop, ask] = [c.word('p2-15', {zh: '进了对话', en: 'goes into'}), c.word('p2-15', {zh: '带着它', en: 'takes it'})];
  const [call, cmd] = [c.word('p2-16', {zh: '工具调用', en: 'a tool call'}), c.word('p2-16', {zh: '找文件', en: 'file-finding'})];
  const [sig, has, on] = [c.word('p2-17', {zh: '查信号', en: 'checks the signal'}), c.word('p2-17', {zh: '有调用', en: 'there is a call'}), c.word('p2-17', {zh: '接着转', en: 'goes on'})];
  const [run, find] = [c.word('p2-18', {zh: '执行', en: 'command'}), c.word('p2-18', {zh: '三个文件', en: 'three files'})];
  const [back, again] = [c.word('p2-19', {zh: '塞回对话', en: 'back into'}), c.word('p2-19', {zh: '再问一遍', en: 'asks again'})];
  const only = c.word('p2-20', {zh: '只有文字', en: 'plain text'});
  const [look, none, exit] = [c.word('p2-21', {zh: '查信号', en: 'checks the signal'}), c.word('p2-21', {zh: '没有调用', en: 'no call'}), c.word('p2-21', {zh: '退出', en: 'exits'})];
  const [one, loop] = [c.word('p2-22', {zh: '一句话', en: 'just one'}), c.word('p2-22', {zh: '来回都是', en: 'the loop runs'})];
  const how = c.word('p2-23', {zh: '怎么看出', en: 'tell whether'});
  const [U, C, R] = [new Bubble(ASK), new Bubble(CALL), new Bubble(OUT)];
  const says: Say[] = [{b: U, how: 'hand', a: drop - 2}, {b: C, how: 'mouth', a: call - 36}, {b: R, how: 'screen', a: back - 34}, {b: new Bubble(done(c)), how: 'mouth', a: only - 26}];
  return ring(c, {
    talk: [{from: 0, says}],
    view: (t) =>
      travel(
        t,
        A,
        EYE.rise,
        [
          [A + 4, A + 50, EYE.chat],
          [ask - 18, ask + 32, EYE.pair],
          [cmd - 26, cmd + 24, EYE.near],
          [sig - 26, sig + 18, EYE.plug],
          [on - 2, on + 50, EYE.desk],
          [back - 38, back + 18, EYE.wide],
          [F - 10, F + 36, EYE.pair],
          [G - 22, G + 20, EYE.plug],
          [H - 14, H + 36, EYE.wide],
          [I - 14, I + 32, EYE.plug],
        ],
        0.00014,
      ),
    runs: [{type: c.at('p2-18') + 6, hit: run + 2, files: find - 14}],
    live: (t) => 1 - soft(t, A + 6, 14) + soft(t, loop - 10, 14) * (1 - soft(t, I - 6, 14)),
    go: [
      ['ask', ask - 6, 40], ['out', sig - 2, has - sig + 1], ['run', on - 1, 32], ['back', back - 30, 28], ['ask', again - 2, 32],
      ['out', look - 2, none - look + 1],
      ['out', loop - 6, 14], ['run', loop + 8, 14], ['back', loop + 22, 14], ['ask', loop + 36, 16],
      ['out', how - 22, 20],
    ],
    halt: exit,
    back: one - 22,
    bump: [[U, one + 2], [C, loop + 4], [R, loop + 18]],
    nod: (t) => nods(t, ask + 30, call - 38, again + 28, only - 28, loop + 50),
    tags: [
      {o: tag(c.t(TOOL)), p: (at) => under(C)(at, 1), a: call, b: sig - 8},
      {o: tag(c.t(HAS), 1.2), p: LEFT, a: has, b: on + 26},
      {o: tag(c.t(NONE), 1.2), p: LEFT, a: none, b: H - 10},
      {o: tag('?', 1.7), p: [-1.6, 3.7, 6.3], a: how - 2, b: Infinity},
    ],
    chapter: (t) => soft(t, back + 14, 12) * (1 - soft(t, F - 10, 12)) + soft(t, H + 30, 12) * (1 - soft(t, I - 14, 10)),
    named: (t) => {
      const wide = soft(t, back + 14, 12) * (1 - soft(t, F - 12, 10)) + soft(t, H + 30, 12) * (1 - soft(t, I - 14, 10));
      return {model: wide, program: wide, computer: wide};
    },
  });
};

/** 2-A 到 2-D 前半和 1-C 是同一镜；2-D 后半是图纸；2-E、2-F 是另一镜。 */
export const P2LoopSignals: Act = ({w, at}) => {
  const [a, b, c, d] = [w('p2-01', 'p2-02'), w('p2-03', 'p2-05'), w('p2-06', 'p2-09'), w('p2-10', 'p2-13')];
  const [e, f] = [w('p2-14', 'p2-19'), w('p2-20', 'p2-23')];
  return [
    ...[a, b, c].map((x): [typeof x, Build] => [x, first]),
    [[d[0], at('p2-13')], first],
    [[at('p2-13'), d[1]], drawing],
    [e, second],
    [f, second],
  ];
};
