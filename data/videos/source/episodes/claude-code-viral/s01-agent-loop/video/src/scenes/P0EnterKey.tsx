import {add3, blink, Bubble, cam, Chat, Cord, glide, Laptop, mix, mix3, out, pointer, press, proj, put, soft, spaced, stage, travel, typed, unproj} from '../look';
import type {Act, Build} from '../look';
import {carry, FULL} from './carry';
import {ASK, CALL, CHAT, CMD, OUT, PRINTED, YOU} from './common';

/** 你搬一个来回：复制、粘贴、回车、贴回去，念到哪个词做到哪一步。 */
const once: Build = (c) => {
  const [copy, paste, enter, back, home] = spaced(
    [c.word('p0-01', {zh: '复制', en: 'copy'}) - (c.lang === 'en' ? 8 : 0), c.word('p0-01', {zh: '粘贴', en: 'paste'}), c.word('p0-01', {zh: '回车', en: 'press Enter'}) + 3, c.word('p0-01', {zh: '再把结果', en: 'then paste'}), c.word('p0-01', {zh: '贴回去', en: 'the output back'})],
    [15, 13, 14, 17],
  );
  return {...carry(c, {ask: ASK, trips: [{cmd: CMD, res: OUT, a: 10, copy, paste, enter, back, home}], come: [26, [1120, -230]], view: (t) => travel(t, 0, FULL)}), chapter: () => 1};
};

/** 推近聊天窗口：你问一句，它回一条命令，光标停在那。 */
const stuck: Build = (c) => {
  const A = c.at('p0-02');
  const [ask, ans, stop] = [c.word('p0-02', {zh: '列出目录', en: 'list the Python'}), c.word('p0-02', {zh: '它回你', en: 'it hands you'}), c.word('p0-02', {zh: '然后停', en: 'and stops'})];
  const scene = stage();
  const panel = new Chat(c.t(CHAT));
  put(panel.g, [-12.8, 0, 1.4]);
  const [U, C] = [new Bubble(ASK), new Bubble(CALL)];
  const [sU, sC] = panel.slots([U, C]);
  const me = pointer(c.t(YOU));
  scene.add(panel.g, U.g, C.g, me);
  const eye = cam({p: [-12.8, 8.4, 1.9], k: 48, uv: [960, 500]});
  const grab = [C.w / 2 - 1 + 1.9, -0.35 - 1.5, 0] as const;
  return {
    scene,
    chapter: () => 1,
    shape: (f) => C.type(typed(f, CMD.length, ans + 6, 26), f < ans + 34 || blink(f - Math.round(ans))),
    pose: (t) => {
      const v = travel(t, A, eye, [], 0.0002);
      [[U, sU, ask - 4], [C, sC, ans - 2]].forEach((x) => {
        const [b, s, a] = x as [Bubble, typeof sU, number];
        const u = out(t, a, 14);
        b.g.visible = t >= a;
        put(b.g, mix3(add3(s, 0, -0.5, 3.4), s, u)).scale.setScalar(mix(0.72, 1, u));
      });
      const tip = glide(t, [[stop + 4, [2080, 560]], [stop + 40, proj(v, add3(sC, ...grab))]]);
      me.visible = t > stop + 4;
      put(me, unproj(v, tip, 8)).scale.setScalar(0.8);
      return v;
    },
  };
};

/** 回车键自己按了下去；镜头让开，键后面连着一根线，线皮上印的是代码。 */
const self: Build = (c) => {
  const A = c.at('p0-03');
  const [hit, show] = [c.word('p0-03', {zh: '回车', en: 'Enter'}) + 2, c.word('p0-03', {zh: '是它外面', en: 'is thirty-odd'})];
  const scene = stage();
  const lap = new Laptop(1.08);
  put(lap.g, [15.5, 0, 1.6]);
  const cord = new Cord(0.52, PRINTED, [false, true]);
  cord.shape([[-15, 0.52, 7.4], [-8, 0.52, 6], [-2.6, 0.52, 8], [2.6, 0.52, 7], [5.2, 0.66, 4.6], [6, 0.72, 3.5], [7.25, 0.72, 3.3]]);
  scene.add(lap.g, cord.g);
  const near = cam({p: lap.enter(), k: 210, uv: [1250, 334], e: 0.8, d: 62, ap: 0.42});
  const wide = cam({p: [8, 0, 5], k: 49, uv: [960, 806], e: 0.5, d: 80});
  return {
    scene,
    shape: (f) => {
      const n = f < hit + 3 ? 0 : 1 + Math.min(2, Math.floor((f - hit - 3) / 5));
      lap.show([`$ ${CMD}`, ...OUT.lines!.slice(0, n)], !n && blink(f) ? [2 + CMD.length, 0] : undefined);
    },
    pose: (t) => {
      lap.press(press(t, hit));
      cord.flow(t * 0.11, 1);
      return travel(t, A, near, [[show - 8, show + 62, wide]], 0.0003);
    },
  };
};

/** 0-A：口播 p0-01 到 p0-03。 */
export const P0EnterKey: Act = ({w, at}) => {
  const [a, b] = w('p0-01', 'p0-03');
  return [
    [[a, at('p0-02')], once],
    [[at('p0-02'), at('p0-03')], stuck],
    [[at('p0-03'), b], self],
  ];
};
