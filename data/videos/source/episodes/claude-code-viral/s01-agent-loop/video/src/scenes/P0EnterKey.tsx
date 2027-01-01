import {blink, cam, glide, pointer, press, proj, put, Sign, soft, spaced, tag, travel, unproj, Bubble} from '../look';
import type {Act, Build, P3} from '../look';
import {bench, EYE, nods, onTray, TX, UP} from './bench';
import {carry, desk, FULL, PAST} from './carry';
import {ask, FILES, gives, HELLO, LS, PY, says, YOU} from './common';

/** 回车键特写：命令已经打好，你的指针按下去，结果才出来。 */
const tap: Build = (c) => {
  const hit = c.word('p0-01', '最烦', 'most tedious') + 4;
  const {scene, panel, lap} = desk(c);
  panel.g.visible = false;
  const me = pointer(c.t(YOU), 0.6);
  scene.add(me);
  const [x, y, z] = lap.enter();
  const eye = cam({p: [x - 5.2, 3.6, z], k: 71, uv: [1040, 500], e: 0.56, ap: 0.3, fz: z});
  return {
    scene,
    halo: () => 'you',
    shape: (f) => lap.show(['', '', '', `$ ${LS}`, ...(f < hit + 4 ? [] : [FILES])].slice(-5), f < hit + 4 && blink(f) ? [2 + LS.length, 3] : undefined),
    pose: (t) => {
      const v = travel(t, 0, eye, [], 0.0005);
      const tip = proj(v, [x + 0.1, y, z]);
      lap.press(press(t, hit));
      put(me, unproj(v, glide(t, [[-1, [1640, 860]], [hit - 26, [tip[0] + 60, tip[1] + 70]], [hit - 12, [tip[0] + 60, tip[1] + 70]], [hit - 3, tip], [hit + 6, tip], [hit + 24, [tip[0] + 60, tip[1] + 70]]]), z + 6.6)).scale.setScalar(0.6 * (1 - 0.09 * press(t, hit)));
      return v;
    },
  };
};

/** 刚搬完一趟，下一条命令又来了：复制、粘贴、回车、贴回去，念到哪个词做到哪一步。 */
const once: Build = (c) => {
  const [a, copy, paste, enter, back, home] = spaced([c.word('p0-01', '它给命令', 'it hands you') - 2, c.word('p0-01', '复制', 'copy') - (c.lang === 'en' ? 8 : 0), c.word('p0-01', '粘贴', 'paste'), c.word('p0-01', '回车', 'press Enter') + 3, c.word('p0-01', '再把结果', 'then paste'), c.word('p0-01', '贴回去', 'the output back')], [16, 15, 13, 14, 17]);
  return carry(c, {trips: [{cmd: LS, res: FILES, ...PAST}, {cmd: PY, res: HELLO, a, copy, paste, enter, back, home}], come: [a - 8, [1120, -230]], view: (t) => travel(t, a, FULL)});
};

/** 一只托盘端进来，活全归它：你说一句话，剩下的自己转。然后看里面那个 Claude，还是聊天窗口里的那个；差别是外面这一整套，牌子写着 Harness。 */
const carried: Build = (c) => {
  const [A, B, D] = [c.at('p0-02'), c.at('p0-03'), c.at('p0-04')];
  const [say, self] = [c.word('p0-02', '你说一句话', 'you say one'), c.word('p0-02', '来回搬', 'all that back')];
  const [same, why] = [c.word('p0-03', '那个 Claude', 'the Claude'), c.word('p0-03', '为什么', 'So why')];
  const [rest, name] = [c.word('p0-04', '外面', 'everything around'), c.word('p0-04', 'Harness', 'harness')];
  const drop = Math.max(say + 6, A + 58);
  const [go1, go2] = spaced([Math.max(self - 6, drop + 12), 0], [40]);
  const [L, R, N] = [new Bubble(says(LS)), new Bubble(gives(FILES)), new Bubble(says(PY))];
  const quick = 14;
  const lift = (t: number): P3 => [0, 2.6 * soft(t, rest - 14, 24) * (1 - soft(t, name + 26, 22)), 0];
  return bench(c, {
    slide: (t) => [76 * (1 - soft(t, A - 26, 60)), 0, 0],
    tile: (t) => [76 * (1 - soft(t, A - 26, 60)), lift(t)[1], 0],
    says: [{b: new Bubble(ask(c)), how: 'hand', a: drop}, {b: L, how: 'log', a: go1}, {b: R, how: 'log', a: go1 + quick * 2}, {b: N, how: 'log', a: go2 + 6}],
    runs: [{cmd: LS, rows: [FILES], type: go1 + 2, hit: go1 + 12, out: go1 + 18}, {cmd: PY, rows: [HELLO], type: go2 + 12, hit: go2 + 30, out: go2 + 36}],
    live: (t) => soft(t, go1 - 10, 12),
    next: c.at('p1-01'),
    nod: (t) => nods(t, go1 - 14, go2 - 6, same + 10),
    view: (t) => travel(t, A - 14, EYE.whole, [[same - 10, same + 34, EYE.tile], [D - 10, D + 34, EYE.whole]], 0.00014),
    sign: {o: new Sign(['Harness']), a: name + 4},
    tags: [{o: tag('?', 2.4), p: [TX + 5.9, UP + 6.7, 0], a: why, b: D - 10}],
    // 聊天窗口里带橙标的那条，就是同一个 Claude
    bump: [[L, B + 6]],
    halo: onTray([same + 8, D + 6]),
    chapter: (t) => soft(t, A + 40, 12) * (1 - soft(t, same - 12, 12)) + soft(t, D + 30, 12),
  });
};

/** 0-A：p0-01 到 p0-04。 */
export const P0EnterKey: Act = ({w, at, word}) => {
  const cut = word('p0-01', {zh: '它给命令', en: 'it hands you'}) - 8;
  const [, end] = w('p0-01', 'p0-04');
  return [
    [[0, cut], tap],
    [[cut, at('p0-02')], once],
    [[at('p0-02'), end], carried],
  ];
};
