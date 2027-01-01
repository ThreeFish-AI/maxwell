import * as THREE from 'three';
import {add3, bar, box, Bubble, cam, carton, Cord, extrude, glide, into, mix, mix3, nudge, out, plate, pointer, press, print, proj, put, script, soft, stage, tag, text, travel, unproj} from '../look';
import type {Act, Build, Clock, Msg, P3, Pair} from '../look';
import {bench, CX, DX, EYE, fall, hop, KEY, LX, nods, onTray, pop, roster, TX, UP} from './bench';
import {ask, CALL, done, FILE, FILES, gives, HELLO, LS, PY, says, YOU} from './common';

/** 递给 Claude 的那张卡：整份对话原样抄一遍，可以夹上工具单子。原点在卡片正中。 */
const page = (c: Clock, list: Msg[], clipped: boolean) => {
  const g = new THREE.Group();
  const bs = list.map((m) => new Bubble(m, 1.16));
  const w = 17.4;
  const h = bs.reduce((s, b) => s + b.h + 0.66, 1.34);
  g.add(extrude(plate(w, h, 1), 0.5, 0.16, 'light', 0.6));
  let y = h / 2 - 1;
  bs.forEach((b) => {
    g.add(put(b.g, [b.m.from === 'claude' ? -w / 2 + 3 + b.w / 2 : w / 2 - 0.8 - b.w / 2, y - b.h / 2, 0.5]));
    y -= b.h + 0.66;
  });
  const slip = roster(c, 1).g;
  slip.rotation.z = 0.05;
  slip.scale.setScalar(1.28);
  const clip = put(slip, [w / 2 - 1.4, -h / 2 - 3.4, 0.9]);
  clip.visible = clipped;
  g.add(clip);
  g.rotation.z = -0.03;
  return {g, bs, slip, h};
};
/** 收进 Claude 的地方：牌子左下角，不从图标上过。 */
const IN: P3 = [TX - 3.6, UP + 2.4, -2.9];
/** 卡片从窗口上揭下来，先往前、再往右，递到 Claude 跟前停住，看完收进去。up 是停住时离盘底多高，对话长了就抬高，别碰着线。 */
const pass = (x: {g: THREE.Group; h: number}, t: number, a: number, b: number, size = 0.66, up = 6.9) => {
  const [u, v] = [soft(t, a, 42), soft(t, b, 20)];
  x.g.visible = t >= a && v < 0.98;
  const big = Math.min(0.8, 13.2 / x.h);
  const at: P3 = [mix(CX, CX + 9, u), UP + mix(Math.max(15 - (x.h * big) / 2, (x.h * big) / 2 + 3.6), up, u), mix(-4.4, 8.6, soft(t, a, 24))];
  put(x.g, mix3(at, IN, v)).scale.setScalar(Math.max(0.02, mix(mix(big, size, u), 0.06, v)));
};

/** 3-A 到 3-D 一镜到底：先贴着线看代码，再拿你那句话转三圈。 */
const turns: Build = (c) => {
  const [A1, A2, A3, A4, A5, A6, , , A9, A10, A11] = [1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11].map((n) => c.at(`p3-${String(n).padStart(2, '0')}`));
  const [core, same] = [c.word('p3-01', '最里面', 'the agentic loop'), c.word('p3-02', '刚才那句', 'Same request')];
  const [all1, plus] = [c.word('p3-03', '整份对话', 'the whole'), c.word('p3-03', '再附', 'plus')];
  const [call, name] = [c.word('p3-04', '先回', 'it replies'), c.word('p3-04', '工具调用', 'a tool call')];
  const [hit1, ran, back1] = [c.word('p3-05', '回车', 'Enter') + 3, c.word('p3-05', '等命令', 'waits'), c.word('p3-05', '把结果', 'adds')];
  const [longer, all2] = [c.word('p3-06', '长了一截', 'is longer'), c.word('p3-06', '整份', 'handed over')];
  const [seen, want] = [c.word('p3-07', '那个 Python', 'the Python'), c.word('p3-07', '要求', 'asks')];
  const [without, which] = [c.word('p3-08', '没把结果', 'Without'), c.word('p3-08', '哪个文件', 'which file')];
  const [hit2, hello] = [c.word('p3-09', '回车', 'Enter') + 3, c.word('p3-09', '跳出', 'appears')];
  const [plain, reply] = [c.word('p3-10', '没再要', 'asks for no'), c.word('p3-10', '只回了', 'It just')];
  const [has, none, stop] = [c.word('p3-11', '有工具', "if there's"), c.word('p3-11', '没有', 'If not'), c.word('p3-11', '就停', 'stop')];
  const [U, L, R, N, H, D] = [ask(c), says(LS), gives(FILES), says(PY), gives(HELLO), done(c)].map((m) => new Bubble(m));
  const [p1, p2, p3] = [page(c, [ask(c)], false), page(c, [ask(c), says(LS), gives(FILES)], true), page(c, [ask(c), says(LS), gives(FILES), says(PY), gives(HELLO)], true)];
  const slip = roster(c, 1).g;
  const [first, second, blank] = [new Bubble(says(LS), 1.5, false), new Bubble(says(PY), 1.5, false), new Bubble(says('python ?'), 1.5, false)];
  const [mark, twin] = [p2.bs[2].lit(FILE), second.lit(FILE)];
  const label = tag(c.t(CALL), 1.3);
  /** 命令从 Claude 头顶送到电脑屏幕上。 */
  const over: P3 = [TX + 5.6, UP + 13, 1.4];
  const send = (b: Bubble, t: number, a: number, go: number, high = over) => {
    const [u, v] = [out(t, a, 12), soft(t, go, 26)];
    b.g.visible = t >= a && v < 0.99;
    put(b.g, mix3(add3(high, 0, -1.6 * (1 - u), 0), [LX, UP + 5.4, -3], v)).scale.setScalar(Math.max(0.02, mix(0.6, 1, u) * mix(1, 0.42, v)));
  };
  const in1 = A4 + 2;
  const gone = (t: number) => soft(t, without - 4, 16) * (1 - soft(t, A9 - 22, 16));
  const in3 = Math.max(plain + 6, A10 + 62);
  const say = Math.max(reply - 4, in3 + 14);
  const HAS: Pair = {zh: '有调用，接着转', en: 'Tool call: keep going'};
  const end = c.at('p3-12') - 9;
  const NONE: Pair = {zh: '没有，就停', en: 'No tool call: stop'};
  return bench(c, {
    says: [{b: U, how: 'here'}, {b: L, how: 'log', a: hit1}, {b: R, how: 'pc', a: back1 - 4}, {b: N, how: 'log', a: hit2}, {b: H, how: 'pc', a: A10 - 16}, {b: D, how: 'claude', a: say}],
    runs: [{cmd: LS, rows: [FILES], type: hit1 - 12, hit: hit1, out: hit1 + 5}, {cmd: PY, rows: [HELLO], type: hit2 - 22, hit: hit2, out: Math.min(hello - 2, hit2 + 26)}],
    low: true,
    gate: (t) => (t > core + 40 ? 50 : 30 * into(t, core - 8, 26)),
    code: (t) => t < A3 - 20,
    live: (t) => 0.28 + 0.72 * soft(t, has - 10, 12),
    go: [
      {leg: 'ask', a: all1 + 6, d: 40, stay: 10}, {leg: 'run', a: A5 - 10, d: 26, stay: 20}, {leg: 'back', a: back1 - 4, d: 40, stay: 10},
      {leg: 'ask', a: all2 + 6, d: 40, stay: 10}, {leg: 'run', a: A9 - 8, d: 26, stay: 20}, {leg: 'back', a: A10 - 16, d: 40, stay: 10},
      {leg: 'ask', a: in3 - 34, d: 36, stay: 10},
    ],
    halt: [stop],
    nod: (t) => nods(t, in1 + 14, seen + 12, in3 + 10),
    view: (t) =>
      travel(
        t,
        A1,
        EYE.whole,
        [
          [core - 26, core + 22, EYE.code],
          [A2 - 10, A2 + 34, EYE.talk],
          [A3 - 14, A3 + 30, EYE.read],
          [call - 24, call + 14, {...EYE.read, p: [-3.6, 0, 3]}],
          [A5 - 14, hit1 - 5, KEY],
          [ran + 12, back1 + 4, EYE.whole],
          [A6 - 8, A6 + 30, {...EYE.read, p: [-9.4, 0, 3]}],
          [all2 + 4, all2 + 44, EYE.read],
          [A9 - 14, hit2 - 5, KEY],
          [A10 - 24, A10 + 14, {...EYE.read, p: [-4.6, 0, 3]}],
          [A11 - 12, A11 + 32, EYE.whole],
        ],
        0.00014,
      ),
    bump: [[U, same], [R, longer], [D, say + 40]],
    tags: [
      {o: label, p: add3(over, -first.w / 2 + 0.2, -first.h / 2 - 2.4, 0.2), a: name - 2, b: A5 - 16},
      {o: tag(c.t(HAS), 1.35), p: [-16.4, UP + 1.7, 9.4], a: has - 2, b: end},
      {o: tag(c.t(NONE), 1.35), p: [1.6, UP + 1.7, 9.4], a: none - 2, b: end},
    ],
    more: [
      {o: p1.g, at: (t) => pass(p1, t, all1 - 4, in1)},
      {o: p2.g, at: (t) => {
        // 英文那句占三行，卡更高，抬起来一点，底下夹的单子才不陷进托盘
        pass(p2, t, all2 - 4, A9 - 14, 0.66, Math.max(6.9, 0.3 + 0.66 * (p2.h / 2 + 3.4)));
        const [k, g] = [out(t, seen, 10), gone(t)];
        mark.visible = k > 0.01;
        mark.scale.setScalar(Math.max(0.01, k));
        p2.bs[2].g.visible = g < 0.99;
        p2.bs[2].g.scale.setScalar(Math.max(0.01, 1 - g));
      }},
      {o: p3.g, at: (t) => pass(p3, t, in3 - 40, in3, 0.5, 8.3)},
      // 工具单子从后面的架子上抄一份，夹到卡片上
      {o: slip, at: (t) => {
        const [u, v] = [soft(t, plus - 6, 30), soft(t, in1, 20)];
        slip.visible = t >= plus - 6 && v < 0.98;
        put(slip, mix3(mix3([DX, 26, -4], [CX + 14.6, UP + 1, 9.6], u), IN, v)).scale.setScalar(Math.max(0.02, mix(0.9, 0.06, v)));
        slip.rotation.z = 0.04;
      }},
      {o: first.g, at: (t) => send(first, t, call - 2, A5 - 14)},
      {o: second.g, at: (t) => {
        send(second, t, want - 2, A9 - 14, [TX + 6.4, UP + 12.8, 1.4]);
        const g = gone(t);
        twin.visible = second.g.visible;
        second.g.scale.multiplyScalar(Math.max(0.01, 1 - soft(g, 0.3, 0.3)));
      }},
      {o: blank.g, at: (t) => {
        const g = soft(gone(t), 0.5, 0.4);
        blank.g.visible = g > 0.01;
        put(blank.g, [TX + 6.4 - (second.w - blank.w) / 2, UP + 12.8, 1.5]).scale.setScalar(Math.max(0.01, g * (1 + 0.06 * nudge(t, which, 18))));
      }},
    ],
    chapter: (t) => (1 - soft(t, core - 28, 10)) + soft(t, A11 + 24, 12),
    halo: onTray([A2 + 8, ran + 30], [A6 + 6, A11 - 2]),
  });
};

/** 3-E：最小的一版。只有一个工具，批准卡的位置空着，危险命令只拦最明显的几条。 */
const least: Build = (c) => {
  const A = c.at('p3-12');
  const [one, free, bar1] = [c.word('p3-12', '只有一个', 'one tool'), c.word('p3-12', '不先问', 'no asking'), c.word('p3-12', '只拦几条', 'and only')];
  const board = roster(c, 5);
  board.show(1);
  /** 批准卡原来站的地方，只剩一圈虚线。 */
  const slot = print(9.1, 7, (q) => {
    for (let i = 0; i < 10; i++) {
      [0.12, 6.68].forEach((y) => bar(q, 0.3 + i * 0.88, y, 0.56, 0.2, 'soft'));
    }
    for (let i = 0; i < 8; i++) {
      [0.12, 8.78].forEach((x) => bar(q, x, 0.3 + i * 0.83, 0.2, 0.56, 'soft'));
    }
  }, 90);
  const rm = new Bubble(says('rm -rf /'), 1.35, false);
  const no = tag(c.t({zh: '拦下', en: 'Blocked'}), 1.3);
  const hit = bar1 + 34;
  return bench(c, {
    // 接着上一镜的样子：跑完了，那句「跑通了」还在
    says: [ask(c), says(LS), gives(FILES), says(PY), gives(HELLO), done(c)].map((m) => ({b: new Bubble(m), how: 'here'})),
    runs: [{cmd: LS, rows: [FILES], type: -99, hit: -80, out: -76}, {cmd: PY, rows: [HELLO], type: -60, hit: -40, out: -36}],
    low: true,
    gate: () => 50,
    live: () => 1,
    view: (t) => travel(t, A, EYE.whole, [[one - 20, one + 26, EYE.work]], 0.00014),
    chapter: (t) => 1 - soft(t, one - 22, 10),
    more: [
      {o: board.g, at: (t) => put(board.g, [DX, UP + fall(t, A + 16, 30) + hop(t, one, 1, 18), -7.4])},
      {o: slot, at: (t) => { const u = out(t, free - 8, 12); slot.visible = u > 0.01; put(slot, [DX, UP + 3.5, 0.2]).scale.setScalar(Math.max(0.01, u) * (1 + 0.1 * nudge(t, free + 2, 20))); }},
      {o: rm.g, at: (t) => {
        const [u, v, f] = [out(t, bar1 - 4, 12), soft(t, bar1 + 8, 26), soft(t, hit + 26, 14)];
        rm.g.visible = t > bar1 - 4 && f < 0.98;
        put(rm.g, add3(mix3([TX + 2, UP + 13.8 - 1.4 * (1 - u), 1.6], [DX - 0.8, UP + 13.8, 2], v), -1.5 * nudge(t, hit, 14), 0, 0)).scale.setScalar(Math.max(0.02, mix(0.6, 1, u) * (1 - f)));
      }},
    ],
    tags: [{o: no, p: [DX + 4.4, UP + 12.8, 2.4], a: hit + 2, b: c.at('p3-13') - 6}],
    halo: onTray([one, c.at('p3-13')]),
  });
};

/** 3-E：想自己跑，文件放进临时文件夹；要紧的东西在箱子外面，先备份一沓，因为线会从箱子里伸出来，外面的它也拿得动。 */
const spare: Build = (c) => {
  const A = c.at('p3-13');
  const [pick, temp] = [c.word('p3-13', '找个', 'use a'), c.word('p3-13', '临时文件夹', 'temporary folder')];
  const [stuff, arm, beyond] = [c.word('p3-13', '再把', 'and back up'), c.word('p3-13', '它也', 'because'), c.word('p3-13', '外面', 'outside')];
  const scene = stage();
  const [w, h, d] = [17, 9.4, 12];
  const name = c.t({zh: '临时文件夹', en: 'Temporary folder'});
  const crate = carton(w, h, d, (q) => {
    text(q, name, w / 2, 5.7, c.lang === 'zh' ? 1.9 : 1.6, {align: 'center'});
    bar(q, w / 2 - 1.1, 0, 2.2, 2.3, 'cream');
  });
  put(crate, [-1, 0, 0]).rotation.y = -0.16;
  const sheets = ([['hello.py', [-4.2, 9.6, -0.6], 0.09], ['notes.txt', [2.4, 9.8, -0.4], -0.1]] as [string, P3, number][]).map(([s, at, rz]) => {
    const g = new THREE.Group();
    const face = print(6.6, 7.4, (q) => {
      text(q, s, 0.6, 1.5, 0.84, {font: 'code'});
      [2.6, 3.3, 4, 4.7, 5.4].forEach((y, i) => bar(q, 0.6 + (i % 3) * 0.5, y, [3.2, 2.6, 3, 2.2, 3.4][i], 0.2, 'line'));
    });
    g.add(box(6.6, 7.4, 0.1, 0.04, 'white', 0, 0, 0, 0.85, 3), put(face, [0, 0, 0.06]));
    scene.add(g);
    return {g, at, rz};
  });
  /** 箱子外面那沓要紧的东西，和拖出来的备份。 */
  const [HERE, COPY]: P3[] = [[23, 0, 0], [31.8, 0, -0.4]];
  const [pw, ph] = [7.4, 8.8];
  const [pile, copy] = [0, 1].map(() =>
    script(pw, ph, (q) => {
      text(q, c.t({zh: '要紧的东西', en: 'Important'}), pw / 2, 3.1, 1.24, {align: 'center'});
      [4.5, 5.4, 6.3, 7.2].forEach((y, i) => bar(q, 1, y, [5.2, 4.4, 5, 3.4][i], 0.24, 'line'));
    }),
  );
  const line = new Cord(0.5, '', [false, true], 1.2, 220, 1.5);
  const saved = tag(c.t({zh: '备份', en: 'Backup'}), 1.7);
  const me = pointer(c.t(YOU));
  scene.add(crate, pile, copy, line.g, saved, me);
  const last = Math.max(temp + 6, pick + 24);
  const land = [last - 16, last];
  const grab = Math.max(stuff + 14, last + 10);
  const drop = grab + 24;
  const hit = Math.max(beyond - 4, arm + 34);
  /** 线够着以后，把那沓纸往箱子这边拽。 */
  const pull = (t: number) => soft(t, hit + 5, 26);
  const lean = (t: number) => 0.15 * pull(t) + 0.05 * nudge(t, hit, 10);
  const hold: P3 = [0.9, 4.4, 0.5];
  const near = cam({p: [0, 0, 6], k: 49, uv: [1045, 812]});
  const both = cam({p: [12.3, 0, 6], k: 33.5, uv: [960, 800]});
  return {
    scene,
    reach: 42,
    focus: [11, 0, 2],
    shape: (f) => {
      const t = f + 0.25;
      const [x, y, a] = [0.3 - pw / 2, 8, lean(t)];
      const end: P3 = [HERE[0] - 3 * pull(t) + x * Math.cos(a) - y * Math.sin(a), x * Math.sin(a) + y * Math.cos(a), 0.7];
      line.shape([[5.4, 5.6, 1.4], [6.4, 10.4, 1.6], [9.8, 13.4, 2], [14.6, 12.6, 2.2], add3(end, -2.6, 1.6, 0.9), end], soft(t, arm + 4, hit - arm - 4));
    },
    pose: (t) => {
      sheets.forEach(({g, at, rz}, i) => {
        const u = into(t, land[i] - 14, 14);
        g.visible = t > land[i] - 14;
        put(g, [at[0] + 1.6 * (1 - u), at[1] + 15 * (1 - u) + 0.45 * nudge(t, land[i], 9), at[2]]).rotation.set(-0.12, -0.16, rz + 0.5 * (1 - u) * (i % 2 ? -1 : 1));
      });
      const v = travel(t, A, near, [[grab - 34, grab + 4, both]], 0.00015);
      const on = (p: P3) => proj(v, add3(p, ...hold));
      const tip = glide(t, [[A + 4, [2100, 240]], [A + 30, [1600, 400]], [grab - 24, [1600, 400]], [grab - 3, on(HERE)], [grab + 4, on(HERE)], [drop, on(COPY)]]);
      put(me, unproj(v, tip, 8)).scale.setScalar(0.86 * (1 - 0.09 * press(t, grab)));
      put(pile, [HERE[0] - 3 * pull(t), 0, 0]).rotation.z = lean(t);
      copy.visible = t > grab;
      const held = add3(unproj(v, tip, hold[2] + 1.2), -hold[0], -hold[1], -hold[2]);
      put(copy, mix3(t < drop - 8 ? HERE : COPY, held, soft(t, grab, 6) * (1 - soft(t, drop, 8))));
      pop(saved, [COPY[0] - 2, ph + 2.2, 0.6], t, drop + 4);
      line.flow(0.2 * (t - arm), 1);
      return v;
    },
  };
};

/** 3-A 到 3-D 是同一镜；3-E 是最小的一版和临时文件夹。 */
export const P3Loop: Act = ({w, at}) => {
  const [from, end] = w('p3-12', 'p3-13');
  return [
    [w('p3-01', 'p3-02'), turns],
    [w('p3-03', 'p3-05'), turns],
    [w('p3-06', 'p3-09'), turns],
    [w('p3-10', 'p3-11'), turns],
    [[from, at('p3-13')], least],
    [[at('p3-13'), end], spare],
  ];
};
