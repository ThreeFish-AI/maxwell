/** 「你来回搬」那张桌子：左边聊天窗口，右边笔记本，鼠标指针在中间拖。开场和第二幕用它。 */
import {add3, blink, Bubble, cam, Chat, clamp, Flip, glide, Laptop, mix, mix3, out, pointer, press, proj, put, soft, stage, unproj} from '../look';
import type {Cam, Clock, P3, Show, UV} from '../look';
import {ask, CHAT, gives, says, YOU} from './common';

export const FULL = cam({p: [0.6, 0, 8], k: 34, uv: [960, 834]});
export const desk = (c: Clock) => {
  const scene = stage();
  const panel = new Chat(c.t(CHAT));
  put(panel.g, [-12.8, 0, 1.4]);
  const lap = new Laptop(1.08);
  put(lap.g, [15.5, 0, 1.6]);
  scene.add(panel.g, lap.g);
  return {scene, panel, lap};
};
/** 搬一趟：命令 a 帧到，copy 抓起来，paste 贴进终端，enter 按下，back 抓结果，home 贴回去。已经搬完的写 PAST。 */
export type Trip = {cmd: string; res: string; a: number; copy: number; paste: number; enter: number; back: number; home: number};
export const PAST = {a: -999, copy: -990, paste: -980, enter: -970, back: -960, home: -950};
type Plan = {
  trips: Trip[];
  /** 指针从画面哪里、第几帧进来。 */
  come: [number, UV];
  view: (t: number) => Cam;
  /** 翻牌计数器上写什么，不写就不摆。 */
  count?: string;
  /** 垫亮哪几个字：第几趟的命令或结果、哪几个字、几时亮。 */
  lit?: {trip: number; of: 'cmd' | 'res'; word: string; a: number}[];
  chapter?: Show['chapter'];
};
export const carry = (c: Clock, {trips, come, view, count, lit = [], chapter = () => 1}: Plan): Show => {
  const {scene, panel, lap} = desk(c);
  const me = pointer(c.t(YOU));
  const legs = trips.map((x) => ({...x, C: new Bubble(says(x.cmd)), copied: new Bubble(says(x.cmd), 0.97, false), R: new Bubble(gives(x.res))}));
  const U = new Bubble(ask(c));
  const list = [{b: U, a: -9999}, ...legs.flatMap((x) => [{b: x.C, a: x.a}, {b: x.R, a: x.home + 11}])];
  const spots = lit.map((x) => ({...x, g: (x.of === 'cmd' ? legs[x.trip].C : legs[x.trip].R).lit(x.word)}));
  const flip = count ? new Flip(count) : null;
  scene.add(me, U.g, ...legs.flatMap((x) => [x.C.g, x.copied.g, x.R.g]));
  if (flip) {
    scene.add(put(flip.g, [1.9, 0, -3.4]));
  }
  const key = lap.enter();
  /** 第 i 趟的命令贴在终端第几行：每趟一行命令、一行结果。 */
  const prompt = legs.map((x, i) => lap.spot(2 + x.cmd.length / 2, i * 2, 0.35));
  const rows = legs.map((x, i) => lap.spot(x.res.length / 2, i * 2 + 1, 0.35));
  const grab = legs.map((x): [P3, P3] => [[x.C.w / 2 - 0.7, -0.35, 0], [x.R.w / 2 - 0.7, -0.3, 0]]);

  return {
    scene,
    chapter,
    shape: (f) => {
      const now = legs.filter((x) => f >= x.paste + 6);
      const last = now[now.length - 1];
      const all = now.flatMap((x) => [`$ ${x.cmd}`, ...(f < x.enter + 4 ? [] : [x.res])]);
      const wait = !last ? 2 : f < last.enter + 4 ? 2 + last.cmd.length : 0;
      lap.show(all.length ? all : ['$'], wait && blink(f) ? [wait, Math.max(0, all.length - 1)] : undefined);
    },
    pose: (t) => {
      const v = view(t);
      panel.clip(v);
      lap.press(legs.reduce((s, x) => s + press(t, x.enter), 0));
      const at = panel.feed(list, t);
      const [head, ...rest] = at;
      put(U.g, head.p).scale.setScalar(Math.max(0.001, head.s));
      const seen = (p: P3, o: P3): UV => proj(v, add3(p, ...o));
      const path: [number, UV][] = [come];
      legs.forEach((x, i) => {
        if (x.a === PAST.a) {
          return;
        }
        const [sC, sR] = [rest[i * 2].p, rest[i * 2 + 1].p];
        const [gC, gR] = grab[i];
        if (path.length === 1) {
          // 停在气泡右边，不停在底下：再低，名牌就碰到字幕了
          const near = seen(sC, add3(gC, 2.2, -0.2, 0));
          path.push([Math.min(come[0] + 56, x.copy - 20), near], [x.copy - 14, near]);
        }
        path.push([x.copy - 1, seen(sC, gC)], [x.copy + 4, seen(sC, gC)], [x.paste + 1, seen(prompt[i], gC)], [x.paste + 6, seen(prompt[i], gC)], [x.enter - 1, proj(v, key)], [x.enter + 5, proj(v, key)], [x.back + 5, seen(rows[i], gR)], [x.back + 9, seen(rows[i], gR)], [x.home + 11, seen(sR, gR)], [x.home + (legs[i + 1] ? 14 : 20), seen(sR, gR)]);
        if (!legs[i + 1]) {
          path.push([x.home + 52, seen(sR, add3(gR, 3.2, -1.2, 0))]);
        }
      });
      const tip = glide(t, path);
      me.visible = t > come[0];
      put(me, unproj(v, tip, 14)).scale.setScalar(0.8 * (1 - 0.09 * legs.reduce((s, x) => s + press(t, x.copy + 1) + press(t, x.enter) + press(t, x.back + 7), 0)));
      const held = (o: P3) => add3(unproj(v, tip, 13), -o[0], -o[1], 0);
      legs.forEach((x, i) => {
        const [C, R] = [rest[i * 2], rest[i * 2 + 1]];
        const [gC, gR] = grab[i];
        // 命令从镜头这边落下来，贴到窗口上
        const u = out(t, x.a, 14);
        x.C.g.visible = t >= x.a && C.s > 0.01;
        put(x.C.g, mix3(add3(C.p, 0, -0.5, 3.4), C.p, u)).scale.setScalar(Math.max(0.001, mix(0.72, 1, u) * C.s));
        x.copied.g.visible = t >= x.copy && t < x.paste + 7;
        if (x.copied.g.visible) {
          put(x.copied.g, mix3(t < x.paste ? add3(C.p, 0, 0, 0.05) : prompt[i], held(gC), soft(t, x.copy, 6) * (1 - soft(t, x.paste + 1, 6))));
        }
        x.R.g.visible = t >= x.back + 5 && (t < x.home + 11 || R.s > 0.01);
        if (x.R.g.visible) {
          const home = t >= x.home;
          put(x.R.g, mix3(home ? R.p : rows[i], held(gR), soft(t, x.back + 5, 6) * (1 - soft(t, x.home + 11, 8))));
          x.R.g.scale.setScalar(home ? (t < x.home + 11 ? 1 : R.s) : mix(0.86, 1, soft(t, x.back + 5, 6)));
        }
      });
      spots.forEach(({g, a}) => {
        const u = out(t, a, 10);
        g.visible = u > 0.01;
        g.scale.setScalar(Math.max(0.01, u));
      });
      flip?.set(legs.reduce((s, x) => s + clamp((t - x.home - 8) / 9) ** 1.6, 0));
      return v;
    },
  };
};
