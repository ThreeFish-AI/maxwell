import {add3, blink, Bubble, cam, into, mix, mix3, nudge, out, put, Sign, soft, spaced, travel, typed} from '../look';
import type {Act, Build, P3} from '../look';
import {bench, EYE, nods, TX, UP} from './bench';
import {carry, desk, FULL} from './carry';
import type {Trip} from './carry';
import {ask, FILE, FILES, gives, HELLO, LS, PY, says} from './common';

/** 1-A 开头：Claude 跳起来，那一整套从它脚下抽走，桌上只剩它一个。 */
const taken: Build = (c) => {
  const A = c.at('p1-01');
  const [off, only] = [c.word('p1-01', '拿掉', 'take that away'), c.word('p1-01', '光有模型', 'how the model')];
  const go = Math.max(off - 10, A + 16);
  const land = go + 46;
  /** 跳起来等托盘过去，再落到桌面上。 */
  const step = (t: number): P3 => {
    const down = into(t, land - 12, 12);
    return [0, 4.6 * soft(t, A + 2, 18) * (1 - down) - UP * down + 0.4 * nudge(t, land, 8), 0];
  };
  return bench(c, {
    tile: step,
    slide: (t) => [92 * soft(t, go, 44), 0, 0],
    joined: (t) => 1 - soft(t, A, 8),
    says: [ask(c), says(LS), gives(FILES), says(PY)].map((m) => ({b: new Bubble(m), how: 'here'})),
    runs: [{cmd: LS, rows: [FILES], type: -99, hit: -80, out: -76}, {cmd: PY, rows: [HELLO], type: -60, hit: -40, out: -36}],
    live: (t) => 1 - soft(t, A, 8),
    sign: {o: new Sign(['Harness']), a: -99},
    nod: (t) => nods(t, only + 4),
    view: (t) => travel(t, A, EYE.whole, [[land - 20, land + 26, cam({p: [TX, 5.2, -3.4], k: 50, uv: [960, 520], d: 130})]], 0.00014),
    chapter: (t) => 1 - soft(t, land - 22, 12),
    halo: () => 'mark',
  });
};

/** 1-A：你说一句，它回一条命令，停了。镜头挪到电脑那边，终端还空着。 */
const stuck: Build = (c) => {
  const A = c.at('p1-02');
  const [say, ans, stop] = [c.word('p1-02', '看看文件夹', "see what's"), c.word('p1-03', '它回你', 'It replies'), c.word('p1-03', '然后', 'then stops')];
  const [right, only, run, blind] = [c.word('p1-04', '命令没写错', 'The command'), c.word('p1-04', '可光有', 'But on its own'), c.word('p1-04', '自己跑不了', "It can't run"), c.word('p1-04', '也看不见', 'or see')];
  const {scene, panel, lap} = desk(c);
  const [U, C] = [new Bubble(ask(c)), new Bubble(says(LS))];
  const [sU, sC] = panel.slots([U, C]);
  scene.add(U.g, C.g);
  const near = cam({p: [-14.1, 8.4, 1.9], k: 49, uv: [956, 476]});
  const idle = cam({p: [16.3, 5.4, 1.6], k: 50, uv: [980, 520]});
  return {
    scene,
    shape: (f) => {
      C.type(typed(f, LS.length, ans + 8, 10), f < ans + 20 || (f > stop && blink(f - Math.round(stop))));
      lap.show(['$'], blink(f) ? [2, 0] : undefined);
    },
    pose: (t) => {
      const v = travel(t, A, near, [[run - 44, run + 6, idle]], 0.0002);
      panel.clip(v);
      ([[U, sU, say - 6], [C, sC, ans - 2]] as [Bubble, P3, number][]).forEach(([b, s, a]) => {
        const u = out(t, a, 14);
        b.g.visible = t >= a;
        put(b.g, mix3(add3(s, 0, -0.5, 3.4), s, u)).scale.setScalar(mix(0.72, 1, u) * (b === C ? 1 + 0.07 * Math.max(0, Math.sin(Math.PI * Math.min(1, Math.max(0, (t - right) / 20)))) : 1));
      });
      return v;
    },
  };
};

/** 1-B：你来回搬两趟。它看见结果里那个文件，才写得出下一条；每一个来回，计数器翻一格。 */
const errand: Build = (c) => {
  const [A, B] = [c.at('p1-05'), c.at('p1-08')];
  const go = (cmd: string, res: string, want: number[], gap = [14, 14, 11, 14, 15]): Trip => {
    const [a, copy, paste, enter, back, home] = spaced(want, gap);
    return {cmd, res, a, copy, paste, enter, back, home};
  };
  const one = go(LS, FILES, [-99, A + 26, c.word('p1-05', '去电脑', 'run it'), c.word('p1-05', '跑一遍', 'in your terminal'), c.word('p1-05', '再把结果', 'then paste'), c.word('p1-05', '贴给它', 'result back')]);
  const [sees, next] = [c.word('p1-06', '看见里面', 'see that'), c.word('p1-06', '下一条命令', 'the next command')];
  const two = go(PY, HELLO, [Math.max(next - 10, one.home + 30), c.word('p1-07', '你再跑', 'You run') - 8, 0, 0, c.word('p1-07', '再贴', 'and paste') - 6, 0], [16, 13, 11, 13, 14]);
  const you = c.word('p1-08', '中间人', 'the middleman');
  const chat = cam({p: [-10.6, 8.2, 1.9], k: 38.5, uv: [960, 418]});
  return carry(c, {
    trips: [one, two],
    come: [A - 2, [1120, -230]],
    lit: [{trip: 0, of: 'res', word: FILE, a: Math.max(sees, one.home + 22)}, {trip: 1, of: 'cmd', word: FILE, a: two.a + 12}],
    view: (t) => travel(t, A, FULL, [[one.home + 10, one.home + 50, chat], [two.copy - 26, two.copy + 12, FULL], [B - 4, B + 50, cam({p: [1.6, 0, 0], k: 36.5, uv: [960, 702]})]], 0.00014),
    count: c.t({zh: '来回', en: 'Trips'}),
    chapter: (t) => 1 - soft(t, one.home, 12) + soft(t, two.copy + 10, 12) * (1 - soft(t, you - 50, 12)),
  });
};

/** 1-A：p1-01 到 p1-04；1-B：p1-05 到 p1-08。 */
export const P1ModelAlone: Act = ({w, at}) => {
  const [from, end] = w('p1-01', 'p1-04');
  return [
    [[from, at('p1-02')], taken],
    [[at('p1-02'), end], stuck],
    [w('p1-05', 'p1-08'), errand],
  ];
};
