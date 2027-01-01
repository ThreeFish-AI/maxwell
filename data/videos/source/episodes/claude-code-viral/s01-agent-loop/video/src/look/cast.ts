/** 固定角色，17 集都是这几样：Claude 牌子、聊天窗口、气泡、笔记本、线、插头插座、托盘、批准卡、鼠标指针、小牌子。
 *  官方图标只平印：不加厚、不改色、不改比例，四周留空。 */
import * as THREE from 'three';
import {RoundedBoxGeometry} from 'three/examples/jsm/geometries/RoundedBoxGeometry.js';
import {mergeGeometries} from 'three/examples/jsm/utils/BufferGeometryUtils.js';
import {proj} from './camera';
import type {Cam} from './camera';
import markUrl from './claude-mark.svg';
import type {Face} from './fonts';
import {bar, box, extrude, hook, lathe, mat, mesh, plate, print, sheet, text, texture, wide} from './kit';
import type {Sheet} from './kit';
import {add3, clamp, soft} from './move';
import {hex} from './tokens';
import type {Ink, P3} from './tokens';

// ── Claude ───────────────────────────────────────────────────────────

let icon: HTMLImageElement;
export const loadIcon = async () => {
  icon = new Image();
  icon.src = markUrl;
  await icon.decode();
};
/** 图标不受灯光影响，画面里量出来就是官方那个颜色。只收一个边长，拉不歪。 */
const mark = (s: number) => {
  const c = document.createElement('canvas');
  c.width = c.height = 1024;
  c.getContext('2d')!.drawImage(icon, 0, 0, 1024, 1024);
  const m = new THREE.Mesh(new THREE.PlaneGeometry(s, s), new THREE.MeshBasicMaterial({map: texture(c), transparent: true, polygonOffset: true, polygonOffsetFactor: -2, polygonOffsetUnits: -2}));
  m.userData.icon = s;
  return m;
};
/** Claude：一块 App 图标大小的白牌子，立在桌上。原点在底边中心，前脸在 z = 0。 */
export const claude = (size = 12, depth = 2.1) => {
  const s = new THREE.Shape();
  for (let i = 0; i <= 280; i++) {
    const a = (i / 280) * Math.PI * 2;
    const f = (v: number) => (size / 2) * Math.sign(v) * Math.abs(v) ** 0.4;
    i ? s.lineTo(f(Math.cos(a)), f(Math.sin(a))) : s.moveTo(f(1), 0);
  }
  const g = new THREE.Group();
  const m = mark(size * 0.62);
  m.position.z = 0.012;
  g.add(extrude(s, depth, 0.34, 'white', 0.5), m);
  g.children.forEach((c) => (c.position.y += size / 2));
  return g;
};

// ── 对话 ─────────────────────────────────────────────────────────────

/** 谁说的：你、Claude、电脑交回来的结果。code 不写就是：你说人话用宋体，另两种用等宽。
 *  bars 是几条色块的长度，内容不重要的长结果用它示意，不编字。 */
export type Msg = {from: 'you' | 'claude' | 'pc'; lines?: string[]; code?: boolean; bars?: number[]; size?: number};
/** 窗口里两条消息隔多远。 */
const GAP = 0.66;
/** 气泡：前脸在 z = 0，中心在原点。从 Claude 来的左边带一个小图标。 */
export class Bubble {
  g = new THREE.Group();
  w: number;
  h: number;
  private s: Sheet;
  private font: Face;
  private fs: number;
  private lines: string[];
  constructor(public m: Msg, private size = m.size ?? 0.97, badge = m.from === 'claude') {
    this.font = (m.code ?? m.from !== 'you') ? 'code' : 'text';
    this.fs = this.font === 'text' ? size * 1.12 : size;
    this.lines = m.lines ?? [];
    this.w = Math.max(...this.lines.map((l) => wide(l, this.fs, this.font)), ...(m.bars ?? [])) + size * 1.8;
    this.h = size * (1.42 * (this.lines.length + (m.bars?.length ?? 0)) + 0.95);
    const r = Math.min(size * 1.05, this.h / 2 - 0.02);
    const k = size * 0.28;
    this.s = sheet(this.w, this.h);
    this.s.m.position.z = 0.012;
    this.g.add(extrude(plate(this.w, this.h, m.from === 'claude' ? [k, r, r, r] : [r, k, r, r]), 0.5, 0.12, m.from), this.s.m);
    if (badge) {
      const a = mark(1.55);
      a.position.set(-this.w / 2 - 1.525, this.h / 2 - Math.min(this.h / 2, size * 1.25), -0.46);
      this.g.add(a);
    }
    this.type();
  }
  /** 打出前 n 个字，caret 是句尾的光标。 */
  type(n = 999, caret = false) {
    const {font, fs, size} = this;
    const color: Ink = this.m.from === 'pc' ? 'light' : 'ink';
    this.s.draw(`${n}|${caret}`, (q) => {
      let left = n;
      this.m.bars?.forEach((w, i) => bar(q, size * 0.9, size * (0.475 + 1.42 * (this.lines.length + i + 0.5)) - size * 0.17, w, size * 0.34, 'stem'));
      this.lines.forEach((l, i) => {
        const y = size * (0.475 + 1.42 * (i + 0.5)) + fs * 0.33;
        const part = l.slice(0, Math.max(0, left));
        if (part) {
          text(q, part, size * 0.9, y, fs, {font, color});
        }
        if (caret && left >= 0 && (left <= l.length || i === this.lines.length - 1)) {
          bar(q, size * 0.9 + wide(part, fs, font) + fs * 0.08, y - fs * 0.82, fs * 0.09, fs * 1.08, color);
        }
        left -= l.length;
      });
    });
  }
  /** 把句子里的几个字垫亮，返回那块垫子，浓淡由场景用大小来管。两处垫同一个颜色，一眼看出是同一样东西。 */
  lit(word: string) {
    const {font, fs, size, lines} = this;
    const i = lines.findIndex((l) => l.includes(word));
    if (i < 0) {
      throw new Error(`气泡里没有「${word}」`);
    }
    const [w, h] = [wide(word, fs, font), fs * 1.42];
    const g = new THREE.Group();
    const face = print(w + fs * 0.5, h, (q) => text(q, word, fs * 0.25, h / 2 + fs * 0.33, fs, {font}), 140);
    face.position.z = 0.012;
    g.add(extrude(plate(w + fs * 0.5, h, fs * 0.36), 0.16, 0.05, 'mark', 0.7), face);
    g.position.set(-this.w / 2 + size * 0.9 + wide(lines[i].slice(0, lines[i].indexOf(word)), fs, font) + w / 2, this.h / 2 - size * (0.475 + 1.42 * (i + 0.5)), 0.17);
    this.g.add(g);
    return g;
  }
}
/** 聊天窗口：白板、标题、一条细线。高度是固定的，会满。 */
export class Chat {
  g = new THREE.Group();
  private cap: THREE.Mesh;
  constructor(title: string, private w = 18.6, private h = 16.2) {
    const b = extrude(plate(w, h, 1.35), 1.1, 0.22, 'white', 0.55);
    b.position.y = h / 2;
    this.cap = print(w, 2.3, (q) => {
      text(q, title, w / 2, 1.57, 1.27, {align: 'center'});
      bar(q, 0.9, 2.24, w - 1.8, 0.06, 'line');
    });
    this.cap.position.set(0, h - 1.15, 0.012);
    this.g.add(b, this.cap);
  }
  /** 标题的浓淡，0 就是没有标题。 */
  title(v: number) {
    this.cap.visible = v > 0.01;
    (this.cap.material as THREE.MeshStandardMaterial).opacity = v;
  }
  /** 镜头推近时，标题在被画面上沿切到之前淡掉。 */
  clip(c: Cam) {
    const p = this.g.position;
    this.title(clamp((proj(c, [p.x, p.y + this.h - 1.1, p.z])[1] - 20) / 36));
  }
  /** 一条接一条往下排，给每条消息算好在世界里的位置。你和电脑靠右，Claude 靠左。 */
  slots(bs: Bubble[]): P3[] {
    const p = this.g.position;
    let y = this.h - 3.05;
    return bs.map((b) => {
      const x = b.m.from === 'claude' ? -this.w / 2 + 3.2 + b.w / 2 : this.w / 2 - 0.95 - b.w / 2;
      const at: P3 = [p.x + x, p.y + y - b.h / 2, p.z + 0.5];
      y -= b.h + GAP;
      return at;
    });
  }
  /** 窗口会满，满了就往上滚。list 是先后来的消息和各自到的帧；返回 t 这一刻每条该在哪、还剩几成大，0 就是滚出去了。
   *  还没到的也报落点，拖着它、飞着来的才知道往哪去。 */
  feed(list: {b: Bubble; a: number}[], t: number): {p: P3; s: number}[] {
    /** 第 n 条来了以后，第 i 条在哪；挤出去的没有位置。 */
    const rows = list.map((x, n) => {
      let [k, room] = [n, this.h - 3.05 - 0.25 - x.b.h];
      while (k > 0 && (room -= list[k - 1].b.h + GAP) >= 0) {
        k--;
      }
      const ps = this.slots(list.slice(k, n + 1).map((y) => y.b));
      return (i: number): P3 | undefined => ps[i - k];
    });
    return list.map((_, i) => {
      let [p, s] = [rows[i](i)!, 1];
      for (let n = i + 1; n < list.length && s === 1; n++) {
        const u = soft(t, list[n].a - 8, 16);
        const [was, now] = [rows[n - 1], rows[n]];
        // 往上让多少，拿还留在窗口里的一条来量
        const kept = list.findIndex((_, j) => j < n && was(j) && now(j));
        p = add3(p, 0, (kept < 0 ? this.h * 0.4 : now(kept)![1] - was(kept)![1]) * u, 0);
        s = now(i) ? 1 : 1 - soft(u, 0.1, 0.6);
      }
      return {p, s};
    });
  }
}

// ── 电脑 ─────────────────────────────────────────────────────────────

/** 终端的字号和行距。 */
const TERM = 0.93;
const ROW = TERM * 1.6;
const [LW, LH, BASE] = [15.4, 10, 0.86];
/** 笔记本：开着终端，黑色回车键单独一颗，能按下去。原点在底面中心。 */
export class Laptop {
  g = new THREE.Group();
  private key = new THREE.Group();
  private at = new THREE.Vector3();
  private lid = new THREE.Group();
  private scr = sheet(LW, LH, 110);
  constructor(public s = 1) {
    this.g.add(box(LW, BASE, 10, 0.36, 'body', 0, BASE / 2 + 0.06, 0, 0.42, 8), box(LW - 1.5, 0.1, 5.3, 0.05, 'well', 0, BASE + 0.07, -1.5, 0.6), box(4.8, 0.06, 2.5, 0.03, 'line', 0, BASE + 0.08, 3.05, 0.5));
    const rows = [[1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1.6], [1.5, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1.1], [1.8, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1.8], [2.3, 1, 1, 1, 1, 1, 1, 1, 1, 1, 2.3], [1.2, 1.2, 1.2, 5.4, 1.2, 1.2, 1.2, 1]];
    const span = LW - 1.9;
    const keys: THREE.BufferGeometry[] = [];
    rows.forEach((r, j) => {
      const sum = r.reduce((a, b) => a + b, 0);
      let x = -span / 2;
      r.forEach((k, i) => {
        const w = (k / sum) * span;
        const geo = new RoundedBoxGeometry(w - 0.13, 0.26, 0.88, 3, 0.09);
        const at: P3 = [x + w / 2, BASE + 0.22, -3.56 + j * 1.01];
        if (j === 2 && i === r.length - 1) {
          const cap = print(w - 0.13, 0.88, (q) => hook(q, (w - 0.13) / 2, 0.44, 0.62, 0.16), 200);
          cap.rotation.x = -Math.PI / 2;
          cap.position.y = 0.134;
          this.key.add(mesh(geo, 'cord', 0, 0, 0, 0.5), cap);
          this.at.set(...at);
          this.key.position.copy(this.at);
        } else {
          keys.push(geo.translate(...at));
        }
        x += w;
      });
    });
    this.scr.m.position.set(0, LH / 2, 0.15);
    this.lid.add(box(LW, LH, 0.4, 0.19, 'body', 0, LH / 2, -0.12, 0.42, 6), box(LW - 0.36, LH - 0.36, 0.2, 0.1, 'screen', 0, LH / 2, 0.04, 0.35, 5), this.scr.m);
    this.lid.position.set(0, BASE - 0.02, -4.72);
    this.lid.rotation.x = -0.19;
    this.g.add(mesh(mergeGeometries(keys), 'light', 0, 0, 0, 0.5), this.key, this.lid);
    this.g.scale.setScalar(s);
    this.show(['$'], [2, 0]);
  }
  /** 回车键按下几成。 */
  press(v: number) {
    this.key.position.y = this.at.y - v * 0.17;
  }
  /** 终端里现在是哪几行，caret 是光标在第几个字、第几行，lit 是要垫亮的几个字。写数字的那行画一条色块，表示一行不用读的输出。 */
  show(rows: (string | number)[], caret?: [number, number], lit = '') {
    this.scr.draw([rows.join('\n'), caret ?? '', lit].join('|'), (q) => {
      q.fillStyle = hex('mute');
      [0, 1, 2].forEach((i) => {
        q.beginPath();
        q.arc(0.98 + i * 0.56, 0.92, 0.17, 0, 7);
        q.fill();
      });
      bar(q, 0.2, 1.58, LW - 0.4, 0.04, 'slate');
      rows.forEach((r, i) => {
        const y = 2.9 + i * ROW;
        typeof r === 'number' ? bar(q, 0.9, y - TERM * 0.52, r, TERM * 0.36, 'mute') : text(q, r, 0.9, y, TERM, {font: 'code', color: 'light'});
        const at = lit && typeof r === 'string' ? r.indexOf(lit) : -1;
        if (at >= 0) {
          const x = 0.9 + wide(String(r).slice(0, at), TERM, 'code');
          bar(q, x - TERM * 0.22, y - TERM * 0.96, wide(lit, TERM, 'code') + TERM * 0.44, TERM * 1.3, 'mark');
          text(q, lit, x, y, TERM, {font: 'code'});
        }
      });
      if (caret) {
        bar(q, 0.9 + caret[0] * TERM * 0.6, 2.9 + caret[1] * ROW - TERM * 0.82, TERM * 0.55, TERM * 1.06, 'light');
      }
    });
  }
  /** 屏幕上第 row 行、第 col 个字在世界里的位置，away 是离屏幕多远。 */
  spot(col: number, row: number, away = 0.3): P3 {
    this.g.updateMatrixWorld(true);
    return new THREE.Vector3(-LW / 2 + 0.9 + col * TERM * 0.6, LH - (2.9 + row * ROW - 0.3), 0.15 + away).applyMatrix4(this.lid.matrixWorld).toArray() as P3;
  }
  /** 回车键顶面在世界里的位置。 */
  enter(): P3 {
    return this.at.clone().setY(this.at.y + 0.13).multiplyScalar(this.s).add(this.g.position).toArray() as P3;
  }
}

// ── 程序：线、插头、插座 ─────────────────────────────────────────────

/** 线上的箭头和字都朝着镜头，怎么弯都读得出往哪走。 */
const EYE = new THREE.Vector3(0, 0.38, 0.92).normalize();
const arrows = () => {
  const c = document.createElement('canvas');
  c.width = c.height = 256;
  const q = c.getContext('2d')!;
  q.strokeStyle = hex('cream');
  q.lineWidth = 34;
  for (const x of [-180, 76, 332]) {
    q.beginPath();
    for (let i = -1; i <= 5; i++) {
      q.lineTo(x + (i % 2 ? 0 : 92), i * 64);
    }
    q.stroke();
  }
  return {c, len: 1.9};
};
/** 线皮上印的真代码，像真线缆印型号那样一路印过去。 */
const printed = (s: string, r: number) => {
  const round = Math.PI * 2 * r;
  const k = 256 / round;
  const fs = 0.62;
  const len = wide(s, fs, 'code');
  const c = document.createElement('canvas');
  c.width = Math.min(8192, Math.round(len * k));
  c.height = 256;
  const q = c.getContext('2d')!;
  q.scale(c.width / len, k);
  for (const y of [0, round]) {
    text(q, s, 0, y + fs * 0.34, fs, {font: 'code', color: 'cream'});
  }
  return {c, len};
};
/** 一根线：路线、长到哪、箭头走多远、亮不亮、哪里鼓一个包，都能一帧帧改。code 有字就印代码，没有就印箭头。 */
export class Cord {
  g = new THREE.Group();
  private geo = new THREE.BufferGeometry();
  private tex: THREE.CanvasTexture;
  private skin: THREE.MeshStandardMaterial;
  /** 箭头隔多远一个，代码隔多远从头印一遍。 */
  readonly len: number;
  private ends: THREE.Mesh[] = [];
  private key = '';
  /** r 是半径，boots 是两头要不要护套，pitch 把箭头间距拉长几倍，n 是分几段，cuff 是护套比线粗几倍。 */
  constructor(private r = 0.4, code = '', boots: [boolean, boolean] = [true, true], pitch = 1, private n = 260, cuff = 1.7) {
    const p = code ? printed(code, r) : arrows();
    this.len = p.len * pitch;
    this.tex = texture(p.c);
    this.tex.wrapS = this.tex.wrapT = THREE.RepeatWrapping;
    this.tex.repeat.set(1 / this.len, 1);
    const [N, M] = [n, 28];
    for (const [k, d] of [['position', 3], ['normal', 3], ['uv', 2]] as [string, number][]) {
      this.geo.setAttribute(k, new THREE.BufferAttribute(new Float32Array((N + 1) * (M + 1) * d), d).setUsage(THREE.DynamicDrawUsage));
    }
    const idx: number[] = [];
    for (let i = 0; i < N; i++) {
      for (let j = 0; j < M; j++) {
        const k = i * (M + 1) + j;
        idx.push(k, k + 1, k + M + 1, k + 1, k + M + 2, k + M + 1);
      }
    }
    this.geo.setIndex(idx);
    const base = new THREE.Mesh(this.geo, mat('cord', 0.5));
    base.castShadow = base.receiveShadow = true;
    this.skin = new THREE.MeshStandardMaterial({map: this.tex, roughness: 0.5, transparent: true, depthWrite: false, polygonOffset: true, polygonOffsetFactor: -2, polygonOffsetUnits: -2});
    const skin = new THREE.Mesh(this.geo, this.skin);
    skin.receiveShadow = true;
    base.frustumCulled = skin.frustumCulled = false;
    this.g.add(base, skin);
    boots.forEach((b) => {
      const s = lathe([[0, -0.2, 0], [r * cuff, -0.2, 0.02], [r * cuff, 0.45, 0.12], [r * (0.4 + 0.6 * cuff), 1.15, 0.1], [r * 1.02, 1.4, 0.05], [r, 1.42, 0], [0, 1.42, 0]], 'cord', 48);
      s.visible = b;
      this.ends.push(s);
      this.g.add(s);
    });
  }
  /** 箭头走了多远，单位跟场景一样；live 是箭头的亮度。便宜，每一遍灯都能改。 */
  flow(dist: number, live: number) {
    this.tex.offset.x = -dist / this.len;
    this.skin.opacity = live;
  }
  /** 改形状，贵，一帧一次。grow 是长到几成；lump 是鼓包的位置（0 到 1），负数就没有。 */
  shape(pts: P3[], grow = 1, lump = -1, fat = 0.62) {
    this.g.visible = grow > 0.02;
    const k = `${pts.flat().map((x) => x.toFixed(4)).join()}|${grow.toFixed(4)}|${lump.toFixed(4)}`;
    if (k === this.key || !this.g.visible) {
      return;
    }
    this.key = k;
    const c = new THREE.CatmullRomCurve3(pts.map((p) => new THREE.Vector3(...p)), false, 'centripetal');
    c.arcLengthDivisions = 400;
    const L = c.getLength();
    const [P, Q, U] = ['position', 'normal', 'uv'].map((a) => this.geo.getAttribute(a) as THREE.BufferAttribute);
    const [n, b, d] = [new THREE.Vector3(), new THREE.Vector3(), new THREE.Vector3()];
    const [N, M] = [this.n, 28];
    let v = 0;
    for (let i = 0; i <= N; i++) {
      const u = (i / N) * grow;
      const o = c.getPointAt(u);
      const t = c.getTangentAt(u);
      n.copy(EYE).addScaledVector(t, -EYE.dot(t)).normalize();
      b.crossVectors(t, n);
      const s = (u - lump) * L;
      const r = this.r * (1 + (lump < 0 ? 0 : fat * Math.exp(-s * s * 1.3)));
      for (let j = 0; j <= M; j++, v++) {
        const a = (j / M) * Math.PI * 2;
        d.copy(n).multiplyScalar(Math.cos(a)).addScaledVector(b, Math.sin(a));
        Q.setXYZ(v, d.x, d.y, d.z);
        P.setXYZ(v, o.x + d.x * r, o.y + d.y * r, o.z + d.z * r);
        U.setXY(v, u * L, 1 - j / M);
      }
    }
    P.needsUpdate = Q.needsUpdate = U.needsUpdate = true;
    [0, grow].forEach((u, i) => {
      this.ends[i].position.copy(c.getPointAt(u));
      this.ends[i].quaternion.setFromUnitVectors(new THREE.Vector3(0, 1, 0), c.getTangentAt(u).multiplyScalar(i ? -1 : 1));
    });
  }
}
/** 插头和插座是一对，壳子一样：尾巴带三道防滑槽，口上一圈深色。 */
const shell = (side: 1 | -1) => {
  const g = new THREE.Group();
  g.add(lathe([[0, -4.5, 0], [0.62, -4.5, 0.08], [0.66, -4.1, 0.05], [0.56, -4.05, 0.03], [0.58, -3.85, 0.03], [0.7, -3.8, 0.05], [0.72, -3.5, 0.05], [0.62, -3.45, 0.03], [0.64, -3.25, 0.03], [0.77, -3.2, 0.05], [0.8, -2.9, 0.06], [1.1, -2.65, 0.3], [1.45, -1.9, 0.5], [1.45, 0, 0.1], [0, 0, 0]], 'white', 96), lathe([[1.4, -0.75, 0], [1.475, -0.75, 0.02], [1.475, -0.42, 0.02], [1.4, -0.42, 0]], 'cord', 96));
  g.rotation.z = (-side * Math.PI) / 2;
  return g;
};
/** 插头：两根金属脚朝 +x。原点在插头的平面上，线从 -x 那头进来，尾巴长 4.5。 */
export const plug = (s = 1) => {
  const g = new THREE.Group();
  g.add(shell(1));
  for (const y of [-0.55, 0.55]) {
    const p = lathe([[0, -0.2, 0], [0.23, -0.2, 0], [0.23, 1.75, 0.17], [0, 1.75, 0]], 'steel', 40, 0.32);
    p.rotation.z = -Math.PI / 2;
    p.position.y = y;
    g.add(p);
  }
  g.scale.setScalar(s);
  return g;
};
/** 插座：两个孔朝 -x。原点在插座的平面上。 */
export const socket = (s = 1) => {
  const g = new THREE.Group();
  g.add(shell(-1));
  for (const y of [-0.55, 0.55]) {
    const h = mesh(new THREE.CircleGeometry(0.32, 40), 'ink', -0.012, y, 0);
    h.rotation.y = -Math.PI / 2;
    g.add(h);
  }
  g.scale.setScalar(s);
  return g;
};

// ── Harness：托盘、批准卡、挂在边上的牌子 ───────────────────────────

/** 托盘有多大、盘底多高、边沿多高。东西都放在盘底那个高度上。 */
export const TRAY = {w: 59, d: 26, floor: 0.55, rim: 1.9};
/** 托盘就是整套 Harness：四边立起一圈浅边，里外由这圈边说了算。边里面除了 Claude 都算 Harness，你在边外。原点在底面中心。 */
export const tray = ({w, d, floor, rim} = TRAY) => {
  const g = new THREE.Group();
  const flat = (s: THREE.Shape, h: number, bevel: number, rough: number) => {
    const m = extrude(s, h, bevel, 'you', rough);
    m.rotation.x = -Math.PI / 2;
    m.position.y = h;
    g.add(m);
  };
  const T = 0.9;
  flat(plate(w - 0.6, d - 0.6, 2.4), floor, 0.1, 0.85);
  const edge = plate(w, d, 2.6);
  edge.holes.push(new THREE.Path(plate(w - T * 2, d - T * 2, 1.9).getPoints(28).reverse()));
  flat(edge, rim, 0.3, 0.8);
  return g;
};
/** 批准卡：手机上天天见的那种，问一句，两个按钮。它串在线上，要紧的命令走到这里先停下问你。原点在底边中心。 */
export class Ask {
  g = new THREE.Group();
  private keys: THREE.Group[] = [];
  private bw: number;
  constructor(q1: string, no: string, yes: string, public w = 8.7, public h = 6.6) {
    const b = extrude(plate(w, h, 1.1), 0.9, 0.2, 'white', 0.55);
    b.position.y = h / 2;
    const face = print(w, h, (q) => {
      const fs = Math.min(1.33, (w - 1.3) / wide(q1, 1));
      text(q, q1, w / 2 + (/[？！。]$/.test(q1) ? fs * 0.24 : 0), 2.34, fs, {align: 'center'}); // 全角标点右半边是空的，按看得见的字居中
      bar(q, 0.7, 3.58, w - 1.4, 0.06, 'line');
    }, 128);
    face.position.set(0, h / 2, 0.012);
    this.g.add(b, face);
    const bw = (this.bw = (w - 1.5) / 2);
    [no, yes].forEach((s, i) => {
      const k = new THREE.Group();
      const t = print(bw, 2.1, (q) => text(q, s, bw / 2, 1.47, 1.2, {color: i ? 'light' : 'ink', align: 'center'}), 128);
      t.position.z = 0.015;
      k.add(extrude(plate(bw, 2.1, 0.66), 0.42, 0.12, i ? 'ink' : 'line', 0.5), t);
      this.keys.push(k);
      this.g.add(k);
    });
    this.press(0);
  }
  /** 按下几成：yes 是「允许」，no 是「拒绝」。 */
  press(yes: number, no = 0) {
    [no, yes].forEach((v, i) => this.keys[i].position.set((i ? 1 : -1) * (this.bw / 2 + 0.16), 1.74, 0.36 - v * 0.3));
  }
  /** 「允许」那个按钮在卡上的位置。 */
  yes(): P3 {
    return [this.bw / 2 + 0.16, 1.74, 0.4];
  }
}
/** 挂在托盘前沿的牌子，墨底象牙字，两面都能写。原点在牌子正中，turn 是翻过去几成。 */
export class Sign {
  g = new THREE.Group();
  w: number;
  h: number;
  constructor(sides: [string] | [string, string], size = 1.75) {
    const w = (this.w = Math.max(...sides.map((s) => wide(s, size))) + size * 1.5);
    const h = (this.h = size * 1.72);
    const d = 0.8;
    const b = extrude(plate(w, h, 0.42), d, 0.14, 'ink', 0.45);
    b.position.z = d / 2;
    this.g.add(b);
    sides.forEach((s, i) => {
      const t = print(w, h, (q) => text(q, s, w / 2, h / 2 + size * 0.34, size, {color: 'light', align: 'center'}), 128);
      t.position.z = (i ? -1 : 1) * (d / 2 + 0.012);
      t.rotation.x = i ? Math.PI : 0;
      this.g.add(t);
    });
  }
  turn(v: number) {
    this.g.rotation.x = Math.PI * v;
  }
}

// ── 你、小牌子 ───────────────────────────────────────────────────────

/** 鼠标指针就是「你」，name 是名牌上的字。尖角在原点，前脸在 z = 0。 */
export const pointer = (name = '', s = 0.86) => {
  const v = ([[0, 0], [0, -4.3], [0.98, -3.34], [1.62, -4.86], [2.42, -4.52], [1.79, -3.03], [3.14, -3.03]] as [number, number][]).map(([x, y]) => new THREE.Vector2(x, y));
  /** 往外扩一圈，当白边。 */
  const grow = (o: number) =>
    new THREE.Shape(
      v.map((p, i) => {
        const side = (a: THREE.Vector2, b: THREE.Vector2) => {
          const e = b.clone().sub(a).normalize();
          return new THREE.Vector2(e.y, -e.x);
        };
        const n1 = side(v[(i + v.length - 1) % v.length], p);
        const m = n1.clone().add(side(p, v[(i + 1) % v.length])).normalize();
        return p.clone().addScaledVector(m, Math.min(o / Math.max(0.35, m.dot(n1)), o * 2));
      }),
    );
  const g = new THREE.Group();
  const back = extrude(grow(0.26), 0.5, 0.08, 'white', 0.5);
  back.position.z = -0.12;
  g.add(back, extrude(grow(0), 0.5, 0.08, 'ink', 0.45));
  if (name) {
    const w = wide(name, 1.25) + 1.3;
    const rim = extrude(plate(w + 0.44, 2.44, [0.45, 1.16, 1.16, 1.16]), 0.5, 0.08, 'white', 0.5);
    const t = extrude(plate(w, 2, [0.25, 0.95, 0.95, 0.95]), 0.5, 0.1, 'ink', 0.5);
    const d = print(w, 2, (q) => text(q, name, w / 2, 1.44, 1.25, {color: 'light', align: 'center'}));
    [rim, t, d].forEach((m, i) => m.position.set(2.5 + w / 2, -4.9, [-0.12, 0, 0.012][i]));
    g.add(rim, t, d);
  }
  g.scale.setScalar(s);
  return g;
};
/** 小牌子：墨底象牙字，左下角收小，跟指针的名牌同一个样子。原点在左下角。 */
export const tag = (s: string, size = 1.05) => {
  const w = wide(s, size) + size * 1.1;
  const h = size * 1.62;
  const g = new THREE.Group();
  const b = extrude(plate(w, h, [h * 0.46, h * 0.46, h * 0.46, h * 0.12]), 0.42, 0.1, 'ink', 0.5);
  const t = print(w, h, (q) => text(q, s, w / 2, h / 2 + size * 0.35, size, {color: 'light', align: 'center'}));
  b.position.set(w / 2, h / 2, 0);
  t.position.set(w / 2, h / 2, 0.012);
  g.add(b, t);
  return g;
};
