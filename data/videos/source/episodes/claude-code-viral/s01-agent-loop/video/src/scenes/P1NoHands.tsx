import {Bubble, cam, nudge, out, soft, spaced, travel} from '../look';
import type {Act, Build, Msg} from '../look';
import {carry, FULL} from './carry';
import type {Trip} from './carry';
import {ANY, ASK, CALL, CMD, OUT} from './common';
import {first} from './P2LoopSignals';
import {EYE, nods, ring} from './ring';

/** 1-A：拔掉插头，看它自己动不动手。它往电脑那边探了探，够不着；写得出命令，电脑那头还是空的。 */
const alone: Build = (c) => {
  const [A, B, C] = [c.at('p1-01'), c.at('p1-02'), c.at('p1-03')];
  const off = c.word('p1-01', {zh: '先放一放', en: 'can wait'});
  const reach = c.word('p1-01', {zh: '自己动手', en: 'acts on its own'});
  const say = c.word('p1-02', {zh: '写得出', en: 'can indeed'});
  return ring(c, {
    view: (t) => travel(t, A, {...EYE.wide, k: 37}, [[reach - 46, reach + 4, EYE.tile], [B - 14, B + 24, EYE.pair], [C - 6, C + 44, EYE.idle]], 0.00014),
    joint: (t) => 1 - 0.5 * out(t, off, 9) - 0.5 * soft(t, off + 7, 26),
    live: (t) => 1 - soft(t, off - 2, 8),
    grown: () => [0, 0],
    lean: (t) => nudge(t, reach - 10, 62),
    nod: (t) => nods(t, say - 8) * 0.7,
    talk: [{from: 0, says: [{b: new Bubble(ASK), how: 'here', a: 0}, {b: new Bubble(CALL), how: 'mouth', a: say - 8}]}],
    chapter: (t) => 1 - soft(t, reach - 52, 12),
    named: (t) => ({model: 1 - soft(t, reach - 52, 12), computer: 1 - soft(t, reach - 52, 12)}),
  });
};

/** 1-B：你来回搬了三趟，第四条命令又来了。它只管出下一条，跑命令、看结果全是你。 */
const errand: Build = (c) => {
  const [run, see, home, more] = [c.word('p1-05', {zh: '自己跑', en: 'yourself'}), c.word('p1-05', {zh: '看结果', en: 'watch'}), c.word('p1-05', {zh: '贴回去', en: 'paste it back'}), c.word('p1-05', {zh: '再跑下一条', en: 'then run'})];
  const [D, E] = [c.at('p1-07'), c.at('p1-08')];
  const next = c.word('p1-07', {zh: '下一步', en: 'what to do next'});
  const [hit, look] = [c.word('p1-08', {zh: '跑命令', en: 'Running'}), c.word('p1-08', {zh: '看结果', en: 'watching'})];
  /** 一趟里六个动作：命令到、抓起来、贴进终端、按回车、抓结果、贴回去。 */
  const go = (cmd: string, res: Msg, want: number[], gap = [14, 14, 11, 14, 15]): Trip => {
    const [a, copy, paste, enter, back, h] = spaced(want, gap);
    return {cmd, res, a, copy, paste, enter, back, home: h};
  };
  const any: Msg = {from: 'pc', bars: ANY};
  const one = go(CMD, OUT, [-99, run - 34, run - 14, run + 6, see + 4, home + 2]);
  const two = go('cat ./main.py', any, [one.home + 13, Math.max(more - 6, one.home + 26), 0, 0, 0, 0]);
  const three = go('cat ./utils.py', any, [two.home + 13, 0, 0, 0, 0, 0], [13, 13, 10, 13, 14]);
  const four = go('wc -l ./utils.py', any, [next - 6, E - 26, E - 2, hit + 8, look + 6, Infinity]);
  const chat = cam({p: [-10.6, 8.2, 1.9], k: 42.5, uv: [960, 444]});
  const desk = cam({p: [13.6, 6, 1.6], k: 44, uv: [960, 492]});
  return {
    ...carry(c, {
      ask: ASK,
      trips: [one, two, three, four],
      come: [c.at('p1-04') + 12, [1120, -230]],
      view: (t) => travel(t, c.at('p1-04'), FULL, [[D - 12, D + 34, chat], [E - 14, E + 30, desk]]),
      count: c.t({zh: '来回', en: 'Trips'}),
    }),
    chapter: (t) => 1 - soft(t, E - 16, 12),
  };
};

/** 1-A：p1-01 到 p1-03；1-B：p1-04 到 p1-08；1-C：p1-09 到 p1-10，跟第二幕开头是同一镜。 */
export const P1NoHands: Act = ({w}) => [
  [w('p1-01', 'p1-03'), alone],
  [w('p1-04', 'p1-08'), errand],
  [w('p1-09', 'p1-10'), first],
];
