import * as THREE from 'three';
import {above, bar, blink, box, Bubble, cam, carton, claude, Cord, guard, into, Laptop, mix, nudge, out, plug, pointer, print, put, soft, stage, tag, text, travel, unproj} from '../look';
import type {Act, Build, P3} from '../look';
import {desk, FULL} from './carry';
import {ASK, CALL, CMD, COMPUTER, FILES, MODEL, OUT, YOU} from './common';
import {agent, EYE, nods, pop, ring} from './ring';

/** 4-A：回到开头那张桌子。命令打好了，光标一直闪，没人按回车。 */
const still: Build = (c) => {
  const [A, key] = [c.at('p4-01'), c.word('p4-01', {zh: '它还是', en: 'it still'})];
  const {scene, panel, lap} = desk(c);
  const bs = [new Bubble(ASK), new Bubble(CALL)];
  panel.slots(bs).forEach((p, i) => scene.add(put(bs[i].g, p)));
  return {
    scene,
    chapter: (t) => 1 - soft(t, key - 20, 12),
    shape: (f) => lap.show([`$ ${CMD}`], blink(f) ? [2 + CMD.length, 0] : undefined),
    pose: (t) => travel(t, A, FULL, [[key - 18, key + 34, cam({p: lap.enter(), k: 63, uv: [1345, 742], e: 0.5})]], 0.0003),
  };
};
/** 4-A：会想的是模型，动手的是循环，合起来才叫 Agent。 */
const both: Build = (c) => {
  const A = c.at('p4-02');
  const [think, hand, join, name] = [c.word('p4-02', {zh: '会想', en: 'thinking'}), c.word('p4-02', {zh: '动手', en: 'the loop'}), c.word('p4-02', {zh: '合起来', en: 'together'}), c.word('p4-02', {zh: 'Agent', en: 'agent'})];
  return ring(c, {
    talk: [{from: 0, says: [ASK, CALL, OUT].map((m) => ({b: new Bubble(m), how: 'here', a: 0}))}],
    view: (t) => travel(t, A, EYE.tile, [[hand - 18, hand + 20, EYE.desk], [join - 16, join + 26, EYE.rise]]),
    nod: (t) => nods(t, think - 4),
    runs: [{type: hand - 14, hit: hand + 8, files: hand + 12}],
    go: [['run', hand - 12, 18, 200]],
    live: (t) => soft(t, join - 8, 16),
    named: (t) => {
      const o = soft(t, join + 12, 12);
      return {model: o, program: o, computer: o};
    },
    card: (t) => agent(t, Math.max(name, join + 20)),
  });
};

/** 4-B：教学版就是牌子和电脑之间一根光线；真实产品在这根线上一个个加保护。 */
const KINDS = ['trip', 'fuse', 'dial', 'key'] as const;
const bare: Build = (c) => {
  const [A, B] = [c.at('p4-03'), c.at('p4-04')];
  const [one, none] = [c.word('p4-03', {zh: '一个工具', en: 'one tool'}), c.word('p4-03', {zh: '没有真正', en: 'no real'})];
  const [more, safe] = [c.word('p4-04', {zh: '多出来', en: 'everything'}), c.word('p4-04', {zh: '保护机制', en: 'protection'})];
  const scene = stage();
  const [TX, LX, G] = [-23.4, 20.8, 1.24];
  const lap = new Laptop(0.86);
  scene.add(put(claude(10.6), [TX, 0, 1.6]), put(lap.g, [LX, 0, 0.6]));
  lap.show([`$ ${CMD}`, ...FILES]);
  /** 四个装置各在哪一帧落下，最后一个踩在「保护机制」上。 */
  const gap = Math.max(12, (safe - more + 6) / 3);
  const land = [0, 1, 2, 3].map((i) => more - 4 + i * gap);
  const xs = [-11.2, -4.4, 2.4, 9.2];
  const z = 3.6;
  const guards = KINDS.map((k) => {
    const g = guard(k);
    g.scale.setScalar(G);
    scene.add(g);
    return g;
  });
  const [side, e] = [TX + 5.25, 2.6 * G];
  const cord = new Cord(0.46, '', [true, true], 1, 420);
  const [t1, t2] = [tag(c.t({zh: '一个工具', en: 'One tool'}), 1.35), tag(c.t({zh: '没有权限系统', en: 'No permission system'}), 1.35)];
  scene.add(cord.g, t1, t2);
  /** 装置落下来，把那一段线托到它的孔那么高。 */
  const lift = (t: number, i: number) => soft(t, land[i] - 3, 4);
  const o = (t: number) => soft(t, A + 6, 12);
  return {
    scene,
    reach: 34,
    chapter: () => 1,
    names: (t) => [{t: c.t(MODEL), x: TX, z: 1.6, o: o(t)}, {t: c.t({zh: '保护机制', en: 'Protection'}), x: -1.4, z: 5, o: soft(t, safe - 4, 12)}, {t: c.t(COMPUTER), x: LX, z: 5, o: o(t)}],
    shape: (f) => {
      const t = f + 0.25;
      const mid = xs.flatMap((x, i): P3[] => {
        const y = mix(0.46, 1.5 * G, lift(t, i));
        return [[x - e, y, z], [x + e, y, z]];
      });
      cord.shape([[side, 3, 1.4], [side + 1.5, 2.5, 2.1], [side + 3.2, mix(0.8, 1.7, lift(t, 0)), 3.2], ...mid, [LX - 7.1, 0.7, 3], [LX - 6.62, 0.6, 2.8]]);
    },
    pose: (t) => {
      cord.flow(t * 0.2, 1);
      guards.forEach((g, i) => {
        const u = into(t, land[i] - 14, 14);
        g.visible = t > land[i] - 14;
        put(g, [xs[i], 27 * (1 - u) + 0.5 * nudge(t, land[i], 7), z]);
      });
      pop(t1, [-9.6, 2.4, z], t, one, B - 4);
      pop(t2, [-0.6, 2.4, z], t, none, B);
      return travel(t, A, cam({p: [-0.9, 0, 8], k: 32, uv: [960, 800]}));
    },
  };
};

/** 4-B：想自己跑，把文件放进一个丢了也不心疼的临时目录。 */
const spare: Build = (c) => {
  const A = c.at('p4-05');
  const [pick, temp] = [c.word('p4-05', {zh: '挑个', en: 'pick'}), c.word('p4-05', {zh: '临时目录', en: 'temporary'})];
  const scene = stage();
  const [w, h, d] = [17, 9.4, 12];
  const crate = carton(w, h, d, (q) => {
    text(q, '/tmp/playground', w / 2, 5.6, 1.5, {font: 'code', align: 'center'});
    bar(q, w / 2 - 1.1, 0, 2.2, 2.3, 'cream');
  });
  put(crate, [-1, 0, 0]).rotation.y = -0.16;
  const sheets = ([['utils.py', [-5.6, 9.4, -0.6], 0.09], ['main.py', [-0.6, 10.4, -1.8], -0.04], ['test_main.py', [4, 9, 0.6], -0.12]] as [string, P3, number][]).map(([name, at, rz]) => {
    const g = new THREE.Group();
    const face = print(6.2, 7, (q) => {
      text(q, name, 0.55, 1.4, 0.7, {font: 'code'});
      [2.4, 3.1, 3.8, 4.5, 5.2].forEach((y, i) => bar(q, 0.6 + (i % 3) * 0.5, y, [3.2, 2.6, 3, 2.2, 3.4][i], 0.2, 'line'));
    });
    g.add(box(6.2, 7, 0.1, 0.04, 'white', 0, 0, 0, 0.85, 3), put(face, [0, 0, 0.06]));
    scene.add(g);
    return {g, at, rz};
  });
  const me = pointer(c.t(YOU));
  scene.add(crate, me);
  const last = Math.max(temp + 6, pick + 34);
  const land = [last - 28, last - 14, last];
  return {
    scene,
    pose: (t) => {
      sheets.forEach(({g, at, rz}, i) => {
        const u = into(t, land[i] - 14, 14);
        g.visible = t > land[i] - 14;
        put(g, [at[0] + 1.6 * (1 - u), at[1] + 15 * (1 - u) + 0.45 * nudge(t, land[i], 9), at[2]]).rotation.set(-0.12, -0.16, rz + 0.5 * (1 - u) * (i % 2 ? -1 : 1));
      });
      const v = travel(t, A, cam({p: [0, 0, 6], k: 44, uv: [960, 800]}), [], 0.0003);
      const u = out(t, A + 4, 26);
      put(me, unproj(v, [mix(2100, 1452, u), mix(260, 418, u)], 8)).scale.setScalar(0.86);
      return v;
    },
  };
};

/** 4-C：信源和版权。字都在画面这一层，桌上只留一个拔下来的插头。 */
const credit: Build = (c) => {
  const A = c.at('p4-06');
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

/** 4-A：p4-01、p4-02；4-B：p4-03 到 p4-05；4-C：p4-06。 */
export const P4Closing: Act = ({w, at}) => {
  const [[a, b], [d, e], f] = [w('p4-01', 'p4-02'), w('p4-03', 'p4-05'), w('p4-06')];
  return [
    [[a, at('p4-02')], still],
    [[at('p4-02'), b], both],
    [[d, at('p4-05')], bare],
    [[at('p4-05'), e], spare],
    [f, credit],
  ];
};
