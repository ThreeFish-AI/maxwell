/** 道具：吊牌、翻牌计数器、键帽、废纸篓、剧本、纸、放大镜、纸箱、记忆盒、拨片、配电箱、线上的保护装置。前脸一律在 z = 0。
 *  新一集要添道具，先看这里有没有；没有就用 kit.ts 里的工具在集里做，用到第二集再搬进来。 */
import * as THREE from 'three';
import type {Clock} from './clock';
import type {Face} from './fonts';
import {bar, box, extrude, hook, lathe, mesh, plate, print, put, rope, sheet, text, wide} from './kit';
import type {Pen, Sheet} from './kit';
import {mix} from './move';
import {hex} from './tokens';
import type {Ink, P3} from './tokens';

// ── 吊牌 ─────────────────────────────────────────────────────────────

const ring = (r: number, k: number) => mesh(new THREE.TorusGeometry(r, k, 14, 40), 'steel', 0, 0, 0.02, 0.35);
export type Line = {t: string; size: number; font?: Face; color?: Ink; gap?: number};
/** 吊牌：衣服上那种，上头切掉两个角、压一个金属孔。原点在孔心，牌子往下垂。 */
export const hang = (lines: Line[], {pad = 1, min = 0}: {pad?: number; min?: number} = {}) => {
  const w = Math.max(min, ...lines.map((l) => wide(l.t, l.size, l.font))) + pad * 2;
  const [top, head] = [0.86, 0.62];
  const h = top + head + lines.reduce((s, l) => s + l.size * 1.02 + (l.gap ?? 0.42), 0) + pad * 0.72;
  const cut = Math.min(1.25, w * 0.22);
  const r = 0.34;
  const [x, y] = [w / 2, h / 2];
  const s = new THREE.Shape();
  s.moveTo(-x + cut, y);
  s.lineTo(x - cut, y);
  s.lineTo(x, y - cut);
  s.lineTo(x, -y + r);
  s.absarc(x - r, -y + r, r, 0, -Math.PI / 2, true);
  s.lineTo(-x + r, -y);
  s.absarc(-x + r, -y + r, r, -Math.PI / 2, -Math.PI, true);
  s.lineTo(-x, y - cut);
  s.closePath();
  const g = new THREE.Group();
  const card = extrude(s, 0.2, 0.05, 'white', 0.8);
  const face = print(w, h, (q) => {
    let at = top + head;
    for (const l of lines) {
      at += (l.gap ?? 0.42) + l.size * 0.86;
      text(q, l.t, w / 2, at, l.size, {font: l.font, color: l.color, align: 'center'});
      at += l.size * 0.16;
    }
  }, 128);
  card.position.y = top - h / 2;
  face.position.set(0, top - h / 2, 0.012);
  const hole = mesh(new THREE.CircleGeometry(0.275, 32), 'ink', 0, 0, 0.015, 0.9);
  hole.castShadow = false;
  g.add(card, face, ring(0.32, 0.096), hole);
  return {g, w, h};
};
/** 挂好的吊牌：从气泡上的一个孔垂下来，len 是绳子长。原点在孔上，要摆动就转它。 */
export const hung = (lines: Line[], len = 1, opt: Parameters<typeof hang>[1] = {}) => {
  const g = new THREE.Group();
  const t = hang(lines, opt);
  t.g.position.y = -len;
  g.add(t.g, ring(0.2, 0.07), rope([[0, 0.06, -0.12], [-0.2, -len * 0.35, 0.12], [-0.13, -len + 0.25, 0.14], [0, -len - 0.12, 0.02]], 0.055), rope([[0, 0.06, -0.12], [0.2, -len * 0.4, 0.1], [0.12, -len + 0.25, 0.12], [0, -len - 0.12, -0.02]], 0.055));
  return {g, w: t.w, h: t.h + len};
};

// ── 翻牌计数器 ───────────────────────────────────────────────────────

/** 翻牌计数器：白壳，左边写数什么，右边是数。set 的小数是正翻到几成。 */
export class Flip {
  g = new THREE.Group();
  w: number;
  h = 6.2;
  private nw: number;
  private pages: {up: Sheet; low: Sheet; front: Sheet; back: Sheet};
  private flap = new THREE.Group();
  constructor(label = '', {digits = 1, unit = ''}: {digits?: number; unit?: string} = {}) {
    const [D, cy] = [4.1, this.h / 2];
    const lw = label ? wide(label, 1.7) + 1.3 : 0;
    const nw = (this.nw = 1.7 + digits * 1.75);
    const uw = unit ? wide(unit, 1.7) + 0.9 : 0;
    const gap = label ? 0.42 : 0;
    const w = (this.w = lw + nw + uw + gap + 1.9);
    const body = extrude(plate(w, this.h, 1.15), 3.4, 0.3, 'white', 0.5);
    body.position.y = cy;
    this.g.add(body);
    const well = (cw: number, x: number) => this.g.add(put(extrude(plate(cw + 0.3, D + 0.3, 0.55), 0.2, 0.04, 'ink', 0.7), [x, cy, 0.03]));
    /** 半张牌：上半张圆角朝上，下半张圆角朝下。 */
    const half = (cw: number, up: boolean) => {
      const m = extrude(plate(cw, D / 2 - 0.035, up ? [0.42, 0.42, 0.04, 0.04] : [0.04, 0.04, 0.42, 0.42]), 0.12, 0.025, 'slate', 0.55);
      m.position.y = (up ? 1 : -1) * (D / 4 + 0.018);
      return m;
    };
    if (label) {
      const x = -w / 2 + 0.95 + lw / 2;
      well(lw, x);
      const t = print(lw, D, (q) => {
        text(q, label, lw / 2, D / 2 + 0.6, 1.7, {color: 'light', align: 'center'});
        q.clearRect(0, D / 2 - 0.035, lw, 0.07);
      }, 128);
      const card = new THREE.Group();
      card.add(half(lw, true), half(lw, false), put(t, [0, 0, 0.012]));
      this.g.add(put(card, [x, cy, 0.16]));
    }
    const x = -w / 2 + 0.95 + lw + gap + nw / 2;
    well(nw, x);
    const page = (up: boolean) => {
      const s = sheet(nw, D / 2, 128);
      s.m.position.set(0, ((up ? 1 : -1) * D) / 4, 0.012);
      return s;
    };
    this.pages = {up: page(true), low: page(false), front: page(true), back: page(false)};
    const rest = new THREE.Group();
    rest.add(half(nw, true), half(nw, false), this.pages.up.m, this.pages.low.m);
    const back = new THREE.Group();
    back.add(this.pages.back.m);
    back.rotation.x = Math.PI;
    back.position.z = -0.12;
    this.flap.add(half(nw, true), this.pages.front.m, back);
    this.g.add(put(rest, [x, cy, 0.16]), put(this.flap, [x, cy, 0.3]));
    for (const s of [-1, 1]) {
      const pin = mesh(new THREE.CylinderGeometry(0.16, 0.16, 0.2, 24), 'steel', x + s * (nw / 2 + 0.02), cy, 0.24, 0.35);
      pin.rotation.z = Math.PI / 2;
      this.g.add(pin);
    }
    if (unit) {
      this.g.add(put(print(uw, D, (q) => text(q, unit, uw / 2, D / 2 + 0.6, 1.7, {align: 'center'})), [w / 2 - 0.7 - uw / 2, cy, 0.012]));
    }
    this.set(0);
  }
  set(v: number) {
    const n = Math.floor(v + 1e-6);
    const u = Math.max(0, v - n);
    const paint = (s: Sheet, k: number, up: boolean) => s.draw(`${k}`, (q) => text(q, String(k), this.nw / 2, up ? 3.21 : 1.16, 3.3, {color: 'light', align: 'center'}));
    paint(this.pages.low, n, false);
    paint(this.pages.up, u > 0 ? n + 1 : n, true);
    this.flap.visible = u > 0.002;
    if (this.flap.visible) {
      paint(this.pages.front, n, true);
      paint(this.pages.back, n + 1, false);
      this.flap.rotation.x = Math.PI * u;
    }
  }
}

// ── 键帽 ─────────────────────────────────────────────────────────────

/** 键帽的壳：四壁内收、顶面微凹。 */
const shell = (size: number, h: number) => {
  const layers: P3[] = [[0, size * 0.5, 0.9]];
  const [top, base, n] = [size * 0.4, size * 0.5, 10];
  for (let i = 0; i <= n; i++) {
    const t = i / n;
    layers.push([(h - 0.42) * t, base + (top + 0.12 - base) * t ** 0.8, 0.9 + 0.5 * t]);
  }
  for (let i = 1; i <= 8; i++) {
    const a = (i / 8) * (Math.PI / 2);
    layers.push([h - 0.42 + 0.42 * Math.sin(a), top + 0.12 - 0.42 * (1 - Math.cos(a)), 1.4]);
  }
  for (let i = 1; i <= 10; i++) {
    const t = i / 10;
    layers.push([h - 0.2 * Math.sin((t * Math.PI) / 2), (top - 0.3) * (1 - t), 1.2 * (1 - t)]);
  }
  const M = 96;
  const pos: number[] = [];
  const idx: number[] = [];
  for (const [y, half, r] of layers) {
    const hw = Math.max(half, 0.001);
    const rr = Math.min(r, hw * 0.999);
    for (let i = 0; i < M; i++) {
      const c = Math.floor(i / (M / 4));
      const a = ((i % (M / 4)) / (M / 4 - 1)) * (Math.PI / 2) + (c * Math.PI) / 2;
      pos.push([1, -1, -1, 1][c] * (hw - rr) + rr * Math.cos(a), y, [1, 1, -1, -1][c] * (hw - rr) + rr * Math.sin(a));
    }
  }
  for (let i = 0; i < layers.length - 1; i++) {
    for (let k = 0; k < M; k++) {
      const a = i * M + k;
      const b = i * M + ((k + 1) % M);
      idx.push(a, a + M, b, b, a + M, b + M);
    }
  }
  const g = new THREE.BufferGeometry();
  g.setAttribute('position', new THREE.Float32BufferAttribute(pos, 3));
  g.setIndex(idx);
  g.computeVertexNormals();
  return mesh(g, 'cord', 0, 0, 0, 0.5);
};
/** 一颗键帽，平放，顶面印什么由 draw 画，(0, 0) 在左上角，边长 5。原点在底面中心。 */
const cap = (size: number, h: number, draw: (q: Pen) => void, px: number) => {
  const g = new THREE.Group();
  const k = size / 7.2;
  const top = print(5, 5, draw, px);
  top.rotation.x = -Math.PI / 2;
  top.position.y = h / k - 0.1;
  g.add(shell(7.2, h / k), top);
  g.scale.setScalar(k);
  return g;
};
/** 回车键帽：at 是符号中心在顶面的几成，s 是符号多大。 */
export const enter = (size: number, h: number, at = 0.5, s = 0.5, px = 160) => cap(size, h, (q) => hook(q, 5 * at, 5 * at, 5 * s), px);
/** 印着字的键帽，比如 Esc：fs 是字高占顶面的几成。 */
export const keycap = (label: string, size: number, h: number, fs = 0.33, px = 180) => cap(size, h, (q) => text(q, label, 2.5, 2.5 + 5 * fs * 0.34, 5 * fs, {font: 'code', color: 'light', align: 'center'}), px);

// ── 桌上的东西 ───────────────────────────────────────────────────────

/** 铁丝网废纸篓。原点在底面中心，r0 是底，r1 是口。 */
export const basket = (h = 7.2, r0 = 2.5, r1 = 3.3) => {
  const c = document.createElement('canvas');
  c.width = c.height = 256;
  const q = c.getContext('2d')!;
  // 透明度贴图：黑的地方是洞，白的地方是铁丝
  q.fillStyle = 'black';
  q.fillRect(0, 0, 256, 256);
  q.strokeStyle = 'white';
  q.lineWidth = 30;
  for (const d of [-256, 0, 256]) {
    q.beginPath();
    q.moveTo(d, 0);
    q.lineTo(d + 256, 256);
    q.moveTo(d + 256, 0);
    q.lineTo(d, 256);
    q.stroke();
  }
  const t = new THREE.CanvasTexture(c);
  t.wrapS = t.wrapT = THREE.RepeatWrapping;
  t.repeat.set(44, 15);
  t.anisotropy = 16;
  const wall = new THREE.Mesh(new THREE.CylinderGeometry(r1, r0, h - 0.5, 96, 1, true), new THREE.MeshStandardMaterial({color: hex('cord'), roughness: 0.45, alphaMap: t, alphaTest: 0.5, side: THREE.DoubleSide}));
  wall.position.y = h / 2;
  wall.castShadow = wall.receiveShadow = true;
  const hoop = (r: number, y: number, k: number) => {
    const m = mesh(new THREE.TorusGeometry(r, k, 16, 96), 'cord', 0, y, 0, 0.4);
    m.rotation.x = Math.PI / 2;
    return m;
  };
  const g = new THREE.Group();
  g.add(wall, hoop(r1, h - 0.22, 0.2), hoop(r0, 0.3, 0.16), mesh(new THREE.CylinderGeometry(r0, r0, 0.3, 72), 'cord', 0, 0.2, 0, 0.5));
  return g;
};
/** 一沓纸，黑色长尾夹夹住上沿，立着。原点在底边中心。 */
export const script = (w: number, h: number, draw: (q: Pen) => void) => {
  const g = new THREE.Group();
  for (let i = 0; i < 5; i++) {
    g.add(box(w, h, 0.09, 0.03, i ? 'claude' : 'white', i ? (i % 2 ? 0.07 : -0.05) : 0, h / 2 - i * 0.02, -0.05 - i * 0.11, 0.85, 2));
  }
  const s = new THREE.Shape();
  s.moveTo(-1.25, 0.5);
  s.lineTo(1.25, 0.5);
  s.lineTo(1.05, -0.62);
  s.lineTo(-1.05, -0.62);
  s.closePath();
  g.add(put(print(w, h, draw, 110), [0, h / 2, 0.012]), put(extrude(s, 1, 0.09, 'ink', 0.35), [0, h - 0.05, 0.26]), put(rope([[-0.62, 0.3, 0], [-0.42, 1.35, 0.05], [0, 1.72, 0.06], [0.42, 1.35, 0.05], [0.62, 0.3, 0]], 0.075, 'steel', 0.3), [0, h + 0.1, 0.18]));
  return g;
};
/** 一张铺在桌上的纸，右下角微微翘起 curl。原点在纸中心，纸面朝上，draw 的 (0, 0) 在左上角。 */
export const paper = (w: number, h: number, draw: (q: Pen) => void, {px = 90, curl = 1.1} = {}) => {
  const s = sheet(w, h, px);
  s.draw('once', (q) => {
    bar(q, 0, 0, w, h, 'white');
    draw(q);
  });
  const g = new THREE.PlaneGeometry(w, h, 80, 50).rotateX(-Math.PI / 2);
  const p = g.getAttribute('position');
  for (let i = 0; i < p.count; i++) {
    const t = Math.max(0, (p.getX(i) / w + p.getZ(i) / h - 0.56) / 0.44);
    p.setY(i, 0.05 + curl * t * t);
  }
  g.computeVertexNormals();
  const m = new THREE.Mesh(g, new THREE.MeshStandardMaterial({map: s.map, roughness: 0.85, side: THREE.DoubleSide}));
  m.castShadow = m.receiveShadow = true;
  s.page.at = (x, y) => [x - w / 2, 0.06, y - h / 2];
  m.userData.page = s.page;
  return m;
};
/** 放大镜，平放。镜片中心在原点，柄朝右，turn 是往镜头这边偏多少弧度。see 换镜片里看见的东西：(0, 0) 是镜片外框的左上角，d 是直径；key 没变就不重画。 */
export const loupe = (r: number, {y = 1, turn = 0.75} = {}) => {
  const d = r * 2;
  const glass = sheet(d, d, 110);
  const see = (key: string, lens: (q: Pen, d: number) => void) =>
    glass.draw(key, (q) => {
      q.save();
      q.beginPath();
      q.arc(r, r, r, 0, 7);
      q.clip();
      bar(q, 0, 0, d, d, 'white');
      lens(q, d);
      // 玻璃边上那圈暗，和左上角一道反光
      const v = q.createRadialGradient(r, r, r * 0.78, r, r, r);
      v.addColorStop(0, 'transparent');
      v.addColorStop(1, `${hex('pc')}33`);
      q.fillStyle = v;
      q.fillRect(0, 0, d, d);
      q.strokeStyle = 'white';
      q.lineWidth = r * 0.045;
      q.lineCap = 'round';
      q.beginPath();
      q.arc(r, r, r * 0.86, Math.PI * 1.08, Math.PI * 1.36);
      q.stroke();
      q.restore();
    });
  see('', () => undefined);
  glass.m.rotation.x = -Math.PI / 2;
  glass.m.position.y = y;
  const rim = mesh(new THREE.TorusGeometry(r + 0.22, 0.42, 24, 120), 'steel', 0, y, 0, 0.3);
  rim.rotation.x = Math.PI / 2;
  const arm = new THREE.Group();
  const grip = lathe([[0, 0, 0], [0.62, 0, 0.1], [0.86, 1.6, 0.6], [0.78, 5.4, 0.8], [0.92, 7.6, 0.6], [0, 7.6, 0]], 'cord', 64);
  grip.position.y = 1.9;
  arm.add(lathe([[0, 0, 0], [0.42, 0, 0.05], [0.42, 1.5, 0.05], [0.62, 1.5, 0.05], [0.62, 1.9, 0.05], [0, 1.9, 0]], 'steel', 48), grip);
  arm.rotation.z = -Math.PI / 2;
  arm.position.set(r + 0.5, y, 0);
  const hold = new THREE.Group();
  hold.add(arm);
  hold.rotation.y = -turn;
  const g = new THREE.Group();
  g.add(glass.m, rim, hold);
  return {g, see};
};
/** 敞着口的纸箱，三片盖子往外翻，前面那片折进去，不挡字。原点在底面中心，draw 画箱子的正面。 */
export const carton = (w: number, h: number, d: number, draw: (q: Pen) => void) => {
  const g = new THREE.Group();
  const t = 0.26;
  const wall = (bw: number, bh: number, bd: number, x: number, y: number, z: number) => box(bw, bh, bd, 0.07, 'you', x, y, z, 0.85, 3);
  g.add(wall(w, t, d, 0, t / 2, 0), wall(w, h, t, 0, h / 2, d / 2 - t / 2), wall(w, h, t, 0, h / 2, -d / 2 + t / 2), wall(t, h, d, -w / 2 + t / 2, h / 2, 0), wall(t, h, d, w / 2 - t / 2, h / 2, 0));
  const flap = (fw: number, len: number, at: P3, turn: number, open: number) => {
    const [o, y] = [new THREE.Group(), new THREE.Group()];
    o.add(wall(fw, t * 0.8, len, 0, 0, len / 2));
    o.rotation.x = open;
    y.add(o);
    y.rotation.y = turn;
    g.add(put(y, at));
  };
  const L = d * 0.42;
  flap(w - 0.1, L, [0, h - 0.05, -d / 2 + 0.05], Math.PI, 0.5);
  flap(d - 0.5, L * 1.05, [w / 2 - 0.05, h - 0.05, 0], Math.PI / 2, 0.42);
  flap(d - 0.5, L * 1.05, [-w / 2 + 0.05, h - 0.05, 0], -Math.PI / 2, 0.42);
  g.add(put(print(w, h, draw, 90), [0, h / 2, d / 2 + 0.012]));
  return g;
};

/** 记忆：一只敞口的卡片盒，插着几张卡，正面写着名字。原点在底面中心。 */
export const memory = (c: Clock) => {
  const [w, h, d] = [8.4, 4, 5];
  const g = new THREE.Group();
  const wall = (bw: number, bh: number, bd: number, x: number, y: number, z: number) => box(bw, bh, bd, 0.16, 'knob', x, y, z, 0.6, 4);
  g.add(wall(w, 0.4, d, 0, 0.2, 0), wall(w, h, 0.4, 0, h / 2, d / 2 - 0.2), wall(w, h + 0.6, 0.4, 0, h / 2 + 0.3, 0.2 - d / 2), wall(0.4, h, d, 0.2 - w / 2, h / 2, 0), wall(0.4, h, d, w / 2 - 0.2, h / 2, 0));
  [0, 1, 2, 3].forEach((i) => g.add(box(w - 1.1, h + 0.5, 0.12, 0.05, i % 2 ? 'white' : 'claude', (i % 2 ? 0.12 : -0.12), h / 2 + 0.9 + i * 0.28, 1.3 - i * 0.78, 0.8, 2)));
  g.add(put(print(w, h, (q) => text(q, c.t({zh: '记忆', en: 'Memory'}), w / 2, h / 2 + 0.55, 1.6, {align: 'center'}), 128), [0, h / 2, d / 2 + 0.012]));
  return g;
};
/** 「要紧的事」怎么办：一条拨片，左边自动，右边先问我。原点在底边中心，set 是拨过去几成。 */
export const dial = (c: Clock) => {
  const [w, h, tw, th, ty] = [9.4, 4.5, 8.1, 1.9, 1.45];
  const half = tw / 2;
  const words = [c.t({zh: '自动', en: 'Auto'}), c.t({zh: '先问我', en: 'Ask first'})];
  const fs = Math.min(1.1, ...words.map((s) => (half - 0.8) / wide(s, 1)));
  const g = new THREE.Group();
  g.add(
    put(extrude(plate(w, h, 0.95), 1.2, 0.2, 'white', 0.55), [0, h / 2, 0]),
    put(print(w, h, (q) => text(q, c.t({zh: '要紧的事', en: 'What matters'}), w / 2, 1.62, 1.25, {align: 'center'}), 128), [0, h / 2, 0.012]),
    put(extrude(plate(tw, th, 0.6), 0.14, 0.05, 'you', 0.8), [0, ty, 0.1]),
    put(print(tw, th, (q) => words.forEach((s, i) => text(q, s, half * (i + 0.5), th / 2 + fs * 0.35, fs, {align: 'center'})), 128), [0, ty, 0.112]),
  );
  /** 拨片是墨底的，停在谁那边，就写谁的字。 */
  const knob = new THREE.Group();
  const faces = words.map((s) => put(print(half, th, (q) => text(q, s, half / 2, th / 2 + fs * 0.35, fs, {color: 'light', align: 'center'}), 128), [0, 0, 0.015]));
  knob.add(extrude(plate(half - 0.14, th - 0.24, 0.5), 0.42, 0.12, 'ink', 0.5), ...faces);
  g.add(knob);
  const set = (u: number) => {
    put(knob, [mix(-half / 2, half / 2, u), ty, 0.5]);
    faces.forEach((m, i) => (m.visible = i === (u < 0.5 ? 0 : 1)));
  };
  set(0);
  /** 右半边的中间，指针按这里。 */
  return {g, set, ask: [half / 2 + 1.2, ty, 0.5] as P3};
};

// ── 线上的装置 ───────────────────────────────────────────────────────

/** 配电箱：一格一道检查。开关推在上面是通，掉下来是断，露出来的那半截写着字。原点在底边中心，at 是每一格顶上接线的位置。 */
export const breaker = (cols: {t: string; on: boolean}[], [yes, no]: [string, string], {w = 17, h = 12.4, d = 4.4} = {}) => {
  const g = new THREE.Group();
  g.add(put(extrude(plate(w, h, 1.2), d, 0.3, 'white', 0.5), [0, h / 2, 0]));
  const step = (w - 1.6) / cols.length;
  const [sw, sh, sy] = [3.3, 7, 7.4];
  const size = Math.min(1.7, ...[yes, no].map((s) => (sw - 0.7) / wide(s, 1)));
  const at = cols.map((c, i): P3 => {
    const x = -w / 2 + 0.8 + step * (i + 0.5);
    const s = c.on ? 1 : -1;
    const word = print(sw, sh / 2, (q) => text(q, c.on ? yes : no, sw / 2, sh / 4 + size * 0.36, size, {color: c.on ? 'grip' : 'light', align: 'center'}));
    const knob = new THREE.Group();
    knob.add(extrude(plate(sw - 0.5, sh / 2 - 0.3, 0.6), 1.7, 0.24, 'knob', 0.45), ...[-0.55, 0, 0.55].map((y) => box(1.5, 0.16, 0.12, 0.05, 'grip', 0, y, 0.02, 0.5, 3)));
    g.add(put(extrude(plate(sw, sh, 0.8), 0.3, 0.06, 'pc', 0.6), [x, sy, 0.05]), put(word, [x, sy - s * (sh / 4 + 0.1), 0.075]), put(knob, [x, sy + (s * sh) / 4, 1.5]), put(print(step, 2.2, (q) => text(q, c.t, step / 2, 1.5, 1.24, {align: 'center'})), [x, 1.95, 0.012]));
    return [x, h, 0];
  });
  return {g, at};
};
/** 串在线上的保护装置：一样的白壳，脸上各是一件认得出的东西（开关、保险丝、仪表、钥匙）。线在 y 高处左右穿过，原点在底面中心。 */
export const guard = (kind: 'trip' | 'fuse' | 'dial' | 'key', y = 1.5) => {
  const [w, h, d] = [4.4, 5.4, 3.4];
  const [z, cy] = [d / 2, 3.25];
  const g = new THREE.Group();
  g.add(put(extrude(plate(w, h, 0.85), d, 0.28, 'white', 0.5), [0, h / 2, z]));
  for (const s of [-1, 1]) {
    const n = lathe([[0, 0, 0], [0.95, 0, 0.05], [0.95, 0.4, 0.08], [0.62, 0.5, 0.04], [0.56, 1, 0.08], [0, 1, 0]], 'cord', 48);
    n.rotation.z = (-s * Math.PI) / 2;
    g.add(put(n, [s * (w / 2 - 0.02), y, 0]));
  }
  const well = (ww: number, hh: number, r: number) => g.add(put(extrude(plate(ww, hh, r), 0.2, 0.05, 'pc', 0.65), [0, cy, z + 0.04]));
  if (kind === 'trip') {
    well(1.9, 3.1, 0.45);
    g.add(put(extrude(plate(1.5, 1.45, 0.34), 1, 0.16, 'knob', 0.45), [0, cy + 0.7, z + 0.95]), ...[-0.3, 0, 0.3].map((o) => box(0.9, 0.1, 0.1, 0.04, 'grip', 0, cy + 0.7 + o, z + 0.96, 0.5, 3)));
  } else if (kind === 'fuse') {
    well(3.5, 1.9, 0.5);
    const tube = new THREE.Mesh(new THREE.CylinderGeometry(0.56, 0.56, 1.9, 48, 1, true), new THREE.MeshStandardMaterial({color: hex('glass'), roughness: 0.15, transparent: true, opacity: 0.42, side: THREE.DoubleSide, depthWrite: false}));
    tube.rotation.z = Math.PI / 2;
    g.add(put(tube, [0, cy, z + 0.55]), put(rope([[-0.95, 0, 0], [-0.4, 0.12, 0], [0, -0.1, 0], [0.4, 0.12, 0], [0.95, 0, 0]], 0.055, 'light', 0.3), [0, cy, z + 0.55]));
    for (const s of [-1, 1]) {
      const c = lathe([[0, 0, 0], [0.64, 0, 0.06], [0.64, 0.62, 0.08], [0, 0.62, 0]], 'steel', 48, 0.28);
      c.rotation.z = (-s * Math.PI) / 2;
      g.add(put(c, [s * 0.82, cy, z + 0.55]));
    }
  } else if (kind === 'dial') {
    const face = print(3.2, 3.2, (q) => {
      q.translate(1.6, 1.6);
      q.fillStyle = hex('light');
      q.beginPath();
      q.arc(0, 0, 1.5, 0, 7);
      q.fill();
      q.strokeStyle = hex('ink');
      q.lineCap = 'round';
      for (let i = 0; i <= 10; i++) {
        const a = Math.PI * (0.78 + (i / 10) * 1.44);
        const r = i % 5 ? 1.02 : 0.9;
        q.lineWidth = i % 5 ? 0.06 : 0.11;
        q.beginPath();
        q.moveTo(Math.cos(a) * 1.22, Math.sin(a) * 1.22);
        q.lineTo(Math.cos(a) * r, Math.sin(a) * r);
        q.stroke();
      }
    }, 128);
    const hand = new THREE.Group();
    hand.add(box(0.13, 1.25, 0.1, 0.04, 'ink', 0, 0.42, 0, 0.5, 3));
    hand.rotation.z = 0.62;
    g.add(mesh(new THREE.TorusGeometry(1.55, 0.17, 20, 80), 'steel', 0, cy, z + 0.06, 0.3), put(face, [0, cy, z + 0.02]), put(hand, [0, cy, z + 0.16]), mesh(new THREE.SphereGeometry(0.2, 24, 16), 'ink', 0, cy, z + 0.14, 0.4));
  } else {
    const c = lathe([[0, 0, 0], [1.12, 0, 0.05], [1.12, 0.34, 0.12], [0.9, 0.42, 0.04], [0, 0.42, 0]], 'steel', 72);
    c.rotation.x = Math.PI / 2;
    const s = new THREE.Shape();
    s.absarc(0, 0, 0.92, 0, Math.PI * 2, false);
    s.holes.push(new THREE.Path().absarc(0, 0.28, 0.3, 0, Math.PI * 2, true) as THREE.Path);
    const bow = extrude(s, 0.26, 0.06, 'ink', 0.4);
    bow.rotation.x = -Math.PI / 2;
    const turn = new THREE.Group();
    turn.add(box(0.5, 0.2, 1.3, 0.06, 'steel', 0, 0, 0.55, 0.3, 3), put(bow, [0, 0.13, 1.75]));
    turn.rotation.z = Math.PI / 2.6;
    g.add(put(c, [0, cy, z]), put(turn, [0, cy, z + 0.3]));
  }
  return g;
};
