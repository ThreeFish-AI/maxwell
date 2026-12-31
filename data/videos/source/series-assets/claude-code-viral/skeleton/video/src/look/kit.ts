/** 造东西的工具：材质、形体、贴字。颜色只收 look.json 里的名字，集里要添新道具就用这几样。 */
import * as THREE from 'three';
import {RoundedBoxGeometry} from 'three/examples/jsm/geometries/RoundedBoxGeometry.js';
import {toCreasedNormals} from 'three/examples/jsm/utils/BufferGeometryUtils.js';
import {face} from './fonts';
import type {Face} from './fonts';
import {hex, look} from './tokens';
import type {Ink, P3} from './tokens';

// ── 材质和形体 ───────────────────────────────────────────────────────

const mats = new Map<string, THREE.MeshStandardMaterial>();
/** 哑光材质，同色共用一份。rough 越小越亮，金属件用 0.3 上下。 */
export const mat = (c: Ink, rough = 0.62) => {
  const k = c + rough;
  if (!mats.has(k)) {
    mats.set(k, new THREE.MeshStandardMaterial({color: hex(c), roughness: rough, metalness: 0}));
  }
  return mats.get(k)!;
};
export const mesh = (g: THREE.BufferGeometry, c: Ink, x = 0, y = 0, z = 0, rough?: number) => {
  const m = new THREE.Mesh(g, mat(c, rough));
  m.position.set(x, y, z);
  m.castShadow = m.receiveShadow = true;
  return m;
};
/** 倒了圆角的方块。r 是圆角，n 是圆角分几段。 */
export const box = (w: number, h: number, d: number, r: number, c: Ink, x = 0, y = 0, z = 0, rough?: number, n = 4) => mesh(new RoundedBoxGeometry(w, h, d, n, r), c, x, y, z, rough);
/** 车床件：半径随高度变，转角自动倒圆。pts 是 [半径, 高度, 圆角]。 */
export const lathe = (pts: P3[], c: Ink, seg = 72, rough?: number) => {
  const v: THREE.Vector2[] = [];
  pts.forEach(([x, y, r], i) => {
    if (!r || i === 0 || i === pts.length - 1) {
      v.push(new THREE.Vector2(x, y));
      return;
    }
    const [ax, ay] = pts[i - 1];
    const [bx, by] = pts[i + 1];
    const la = Math.hypot(ax - x, ay - y);
    const lb = Math.hypot(bx - x, by - y);
    const p0 = new THREE.Vector2(x + ((ax - x) / la) * r, y + ((ay - y) / la) * r);
    const p1 = new THREE.Vector2(x + ((bx - x) / lb) * r, y + ((by - y) / lb) * r);
    v.push(...new THREE.QuadraticBezierCurve(p0, new THREE.Vector2(x, y), p1).getPoints(6));
  });
  return mesh(toCreasedNormals(new THREE.LatheGeometry(v, seg), 0.5), c, 0, 0, 0, rough);
};
/** 平面图形拉出厚度：前脸在 z = 0，往后长，边上倒圆。 */
export const extrude = (s: THREE.Shape, d: number, bevel: number, c: Ink, rough?: number) => {
  const g = new THREE.ExtrudeGeometry(s, {depth: d - bevel * 2, bevelEnabled: true, bevelThickness: bevel, bevelSize: bevel, bevelOffset: -bevel, bevelSegments: 8, curveSegments: 28});
  g.translate(0, 0, bevel - d);
  return mesh(toCreasedNormals(g, 0.5), c, 0, 0, 0, rough);
};
/** 圆角矩形，四个角可以不一样大：左上、右上、右下、左下。 */
export const plate = (w: number, h: number, r: number | [number, number, number, number]) => {
  const [a, b, c, d] = typeof r === 'number' ? [r, r, r, r] : r;
  const s = new THREE.Shape();
  const [x, y] = [w / 2, h / 2];
  s.moveTo(-x + a, y);
  s.lineTo(x - b, y);
  s.absarc(x - b, y - b, b, Math.PI / 2, 0, true);
  s.lineTo(x, -y + c);
  s.absarc(x - c, -y + c, c, 0, -Math.PI / 2, true);
  s.lineTo(-x + d, -y);
  s.absarc(-x + d, -y + d, d, -Math.PI / 2, -Math.PI, true);
  s.lineTo(-x, y - a);
  s.absarc(-x + a, y - a, a, Math.PI, Math.PI / 2, true);
  return s;
};
/** 一根细绳或铁丝。 */
export const rope = (pts: P3[], r = 0.07, c: Ink = 'cord', rough = 0.7) => mesh(new THREE.TubeGeometry(new THREE.CatmullRomCurve3(pts.map((p) => new THREE.Vector3(...p)), false, 'centripetal'), 80, r, 12), c, 0, 0, 0, rough);
export const put = <T extends THREE.Object3D>(o: T, p: P3) => {
  o.position.set(...p);
  return o;
};
/** 一张空桌子：底色铺满，别的往上放。 */
export const stage = () => {
  const s = new THREE.Scene();
  const g = new THREE.Mesh(new THREE.PlaneGeometry(1600, 1600), new THREE.MeshStandardMaterial({color: look.ground, roughness: 1}));
  g.rotation.x = -Math.PI / 2;
  g.receiveShadow = true;
  s.add(g);
  return s;
};

// ── 贴字 ─────────────────────────────────────────────────────────────

/** 每块字记一笔：检查字号和对比度时要知道它有多大、在哪。 */
export type Word = {s: string; x: number; y: number; size: number; w: number; font: Face; color: Ink; align: CanvasTextAlign};
/** 一张贴纸上的字，at 把贴纸上的一点换成物件自己的坐标。 */
export type Page = {words: Word[]; at: (x: number, y: number) => P3};
let pen: Word[] | null = null;
/** 小字号会被字体换成宽身字形，所以一律按 100 像素画，再缩到要的大小。 */
const EM = 100;
const ruler = document.createElement('canvas').getContext('2d')!;
export const wide = (s: string, size: number, font: Face = 'text') => {
  ruler.font = face(font, EM);
  return (ruler.measureText(s).width * size) / EM;
};
export type Pen = CanvasRenderingContext2D;
type Set = {font?: Face; color?: Ink; align?: CanvasTextAlign};
export const text = (q: Pen, s: string, x: number, y: number, size: number, {font = 'text', color = 'ink', align = 'left'}: Set = {}) => {
  q.save();
  q.translate(x, y);
  q.scale(size / EM, size / EM);
  q.font = face(font, EM);
  q.fillStyle = hex(color);
  q.textAlign = align;
  q.textBaseline = 'alphabetic';
  q.fillText(s, 0, 0);
  q.restore();
  pen?.push({s, x, y, size, w: wide(s, size, font), font, color, align});
};
/** 一条色块：分隔线、光标、纸上的示意行。 */
export const bar = (q: Pen, x: number, y: number, w: number, h: number, c: Ink) => {
  q.fillStyle = hex(c);
  q.fillRect(x, y, w, h);
};
/** 回车符号，中心在 (x, y)，高约 s，线粗是 s 的几成。 */
export const hook = (q: Pen, x: number, y: number, s: number, bold = 0.13, c: Ink = 'light') => {
  q.strokeStyle = hex(c);
  q.lineWidth = s * bold;
  q.lineCap = q.lineJoin = 'round';
  q.beginPath();
  q.moveTo(x + s * 0.72, y - s * 0.5);
  q.lineTo(x + s * 0.72, y + s * 0.12);
  q.lineTo(x - s * 0.72, y + s * 0.12);
  q.moveTo(x - s * 0.32, y - s * 0.26);
  q.lineTo(x - s * 0.72, y + s * 0.12);
  q.lineTo(x - s * 0.32, y + s * 0.5);
  q.stroke();
};
/** 画布变成贴图。 */
export const texture = (c: HTMLCanvasElement) => {
  const t = new THREE.CanvasTexture(c);
  t.colorSpace = THREE.SRGBColorSpace;
  t.anisotropy = 16;
  return t;
};
/** 一张可以重画的贴纸，w × h 是三维里的尺寸，画的时候用同一套单位，(0, 0) 在左上角。 */
export const sheet = (w: number, h: number, px = 96) => {
  const c = document.createElement('canvas');
  c.width = Math.round(w * px);
  c.height = Math.round(h * px);
  const q = c.getContext('2d')!;
  const map = texture(c);
  const m = new THREE.Mesh(new THREE.PlaneGeometry(w, h), new THREE.MeshStandardMaterial({map, transparent: true, roughness: 0.75, polygonOffset: true, polygonOffsetFactor: -2, polygonOffsetUnits: -2}));
  m.receiveShadow = true;
  const page: Page = {words: [], at: (x, y) => [x - w / 2, h / 2 - y, 0]};
  m.userData.page = page;
  let key = '';
  /** 内容没变就不重画。 */
  const draw = (k: string, f: (q: Pen) => void) => {
    if (k === key) {
      return;
    }
    key = k;
    q.setTransform(px, 0, 0, px, 0, 0);
    q.clearRect(0, 0, w, h);
    pen = page.words = [];
    f(q);
    pen = null;
    map.needsUpdate = true;
  };
  return {m, draw, map, page};
};
export type Sheet = ReturnType<typeof sheet>;
/** 画一次就不改的贴纸。 */
export const print = (w: number, h: number, f: (q: Pen) => void, px = 96) => {
  const s = sheet(w, h, px);
  s.draw('once', f);
  return s.m;
};
