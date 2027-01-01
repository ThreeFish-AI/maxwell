/** 逐帧指纹：不打灯，把决定这一帧像素的东西算成短码。短码一样的那一段不用再渲，直接用上次渲好的（vibe-video 的 render_reuse.py 管着）。
 *  算的是摆好以后的样子，不是代码：每盏灯那一刻的机位，每样东西在哪、什么形状、什么材质、贴图上画了什么，再加画面那一层的字。所以整段往后挪几秒，短码不变。
 *  认不出来的东西一律当成变了。灯光、颜色表、版本、渲染参数管的是全片，不在这里算，由 render_reuse.py 按文件和版本号算。 */
import React from 'react';
import * as THREE from 'three';
import {LangProvider} from '../i18n';
import type {Lang} from '../i18n';
import type {SceneRange, TimedSentence} from '../types';
import type {Cam} from './camera';
import type {Shot, Show} from './Film';
import {beat, strike} from './studio';
import {look} from './tokens';

/** 小数取整的格子：一格是 1/16384，离镜头最近的时候也不到百分之一个像素。用 2 的幂，常见的小数才不会正好落在两格中间。 */
const GRID = 16384;
/** 时刻取整到 1/1024 帧：句子里的落点带小数，不取整的话整段一挪，减出来的数就差在最后几位。 */
export const TICK = 1024;
export const tick = (x: number) => Math.round(x * TICK) / TICK;

/** 64 位短码：两路 murmur3，种子不同。 */
class Mix {
  private a = 0x9747b28c | 0;
  private b = 0x3c6ef372 | 0;
  int(v: number) {
    let k = Math.imul(v, 0xcc9e2d51);
    k = Math.imul((k << 15) | (k >>> 17), 0x1b873593);
    const a = this.a ^ k;
    this.a = (Math.imul((a << 13) | (a >>> 19), 5) + 0xe6546b64) | 0;
    k = Math.imul(v, 0x239b961b);
    k = Math.imul((k << 16) | (k >>> 16), 0xab0e9789 | 0);
    const b = this.b ^ k;
    this.b = (Math.imul((b << 15) | (b >>> 17), 5) + 0x561ccd1b) | 0;
  }
  num(x: number, grid = GRID) {
    const v = Math.round(x * grid);
    if (v >= -2147483648 && v <= 2147483647) {
      this.int(v);
    } else {
      this.str(Number.isFinite(v) ? v.toPrecision(12) : String(x));
    }
  }
  str(s: string) {
    this.int(s.length);
    for (let i = 0; i < s.length; i++) {
      this.int(s.charCodeAt(i));
    }
  }
  mix(x: Code) {
    this.int(x[0]);
    this.int(x[1]);
  }
  get code(): Code {
    const end = (h: number) => {
      h = Math.imul(h ^ (h >>> 16), 0x85ebca6b);
      h = Math.imul(h ^ (h >>> 13), 0xc2b2ae35);
      return h ^ (h >>> 16);
    };
    return [end(this.a ^ (this.b >>> 3)), end(this.b)];
  }
}
type Code = [number, number];
const hex = (c: Code) => c.map((x) => (x >>> 0).toString(16).padStart(8, '0')).join('');

/** 认不出来的东西：给一个谁也对不上的短码，这一帧就当成变了。同一种只喊一次。 */
const strange = new Set<string>();
const unknown = (what: string): string => {
  if (!strange.has(what)) {
    strange.add(what);
    console.log(`PRINT ${JSON.stringify({strange: what})}`);
  }
  return `${what} ${Math.random()}`;
};

/** 一帧的大概样子，压成一个数：差一丝一毫，数也只差一丝；少一件东西、开关一个影子，差得就大。 */
class Gist {
  private k = 0;
  sum = 0;
  add(x: number) {
    this.sum += x * (1 + ((++this.k * 0.6180339887) % 1));
  }
}

// ── 形状、贴图、材质：内容没动过就用上次算的 ─────────────────────────

const shapes = new WeakMap<THREE.BufferGeometry, {at: string; code: Code; gist: number}>();
const shapeOf = (g: THREE.BufferGeometry): {code: Code; gist: number} => {
  const parts = Object.entries(g.attributes).sort(([a], [b]) => (a < b ? -1 : 1));
  const at = [...parts.map(([, x]) => (x as THREE.BufferAttribute).version), g.index?.version, g.drawRange.start, g.drawRange.count].join();
  const old = shapes.get(g);
  if (old?.at === at) {
    return old;
  }
  const [m, rough] = [new Mix(), new Gist()];
  m.str(at.split(',').slice(-2).join());
  for (const [name, x] of parts) {
    if (!(x instanceof THREE.BufferAttribute)) {
      m.str(unknown(`形状里的 ${name} 不是普通的一排数`));
      continue;
    }
    m.str(`${name} ${x.itemSize} ${x.normalized} ${x.count}`);
    const a = x.array;
    for (let i = 0; i < a.length; i++) {
      m.num(a[i]);
      rough.add(a[i] / x.count);
    }
  }
  const idx = g.index?.array ?? [];
  for (let i = 0; i < idx.length; i++) {
    m.int(idx[i]);
  }
  m.str(JSON.stringify(g.groups));
  if (Object.keys(g.morphAttributes).length) {
    m.str(unknown('会变形的形状'));
  }
  const now = {at, code: m.code, gist: rough.sum};
  shapes.set(g, now);
  return now;
};
const pictures = new WeakMap<object, {at: number; code: Code}>();
/** 贴图上画了什么，按像素算。 */
const pictureOf = (t: THREE.Texture): Code => {
  const old = pictures.get(t.source);
  if (old?.at === t.version) {
    return old.code;
  }
  const m = new Mix();
  const c = t.image as unknown;
  if (c instanceof HTMLCanvasElement && c.width && c.height) {
    m.str(`${c.width}x${c.height}`);
    const px = new Uint32Array(c.getContext('2d')!.getImageData(0, 0, c.width, c.height).data.buffer);
    for (let i = 0; i < px.length; i++) {
      m.int(px[i]);
    }
  } else {
    m.str(unknown('不是画布的贴图'));
  }
  const code = m.code;
  pictures.set(t.source, {at: t.version, code});
  return code;
};
const SKIP = new Set(['uuid', 'id', '_listeners', 'name', 'version', 'userData', 'needsUpdate', 'image', 'source', 'mipmaps']);
/** 一份材质、一张贴图的全部参数，一个不挑。 */
const params = (m: Mix, x: object) => {
  for (const [k, v] of Object.entries(x)) {
    if (SKIP.has(k) || v === undefined) {
      continue;
    }
    m.str(k);
    if (typeof v === 'number') {
      m.num(v, 1 << 20);
    } else if (v === null || typeof v === 'string' || typeof v === 'boolean') {
      m.str(String(v));
    } else if (v instanceof THREE.Texture) {
      m.mix(pictureOf(v));
      params(m, v);
    } else if (v instanceof THREE.Color || v instanceof THREE.Vector2 || v instanceof THREE.Vector3 || v instanceof THREE.Euler || v instanceof THREE.Matrix3) {
      for (const n of (v as {toArray: () => (number | string | undefined)[]}).toArray()) {
        typeof n === 'number' ? m.num(n, 1 << 20) : m.str(String(n));
      }
    } else if (JSON.stringify(v) === '{}' || JSON.stringify(v) === '[]' || (k === 'defines' && Object.values(v).every((d) => typeof d === 'string'))) {
      m.str(JSON.stringify(v));
    } else {
      m.str(unknown(`${x.constructor.name} 的 ${k}`));
    }
  }
};

// ── 一帧 ─────────────────────────────────────────────────────────────

/** 这一帧的三个短码：机位和快门、桌上的东西、画面那一层的字。 */
export type Print = [cam: string, things: string, words: string];
const CAM = ['k', 'e', 'a', 'd', 'ap', 'fz'] as const;
const PLAIN = new Set(['Object3D', 'Group', 'Scene']);

/** → 机位、桌上的东西，和头一盏灯时桌上大概的样子。 */
const shoot = (show: Show, f: number, lamps: number): [Code, Code, number] => {
  const {scene, pose, reach = 32, focus = [0, 0, 0], shutter = look.shoot.shutter} = show;
  const [eye, all] = [new Mix(), new Mix()];
  let [rough, solo]: [Gist | null, number] = [new Gist(), 0];
  [reach, shutter, lamps, ...focus].forEach((x) => eye.num(x));
  for (const k of ['background', 'environment', 'fog', 'overrideMaterial'] as const) {
    scene[k] && all.str(unknown(`布景自己的 ${k}`));
  }
  /** 材质和形状一帧算一次，位置、浓淡、露不露面每盏灯都算。 */
  const still = new Map<THREE.Mesh, Code>();
  const fixed = (o: THREE.Mesh): Code => {
    let c = still.get(o);
    if (!c) {
      const m = new Mix();
      // 成批画的、自己改着色器的、影子另用一份材质的，光看位置和材质看不全
      if (o.constructor !== THREE.Mesh || o.customDepthMaterial || o.onBeforeRender !== THREE.Object3D.prototype.onBeforeRender) {
        m.str(unknown(`桌上的 ${o.constructor.name}`));
      }
      m.mix(shapeOf(o.geometry).code);
      if (Array.isArray(o.material)) {
        m.str(unknown('一件东西用了几份材质'));
      } else {
        m.str(o.material.type);
        params(m, o.material);
      }
      m.num(o.renderOrder);
      m.int(o.layers.mask);
      still.set(o, (c = m.code));
    }
    return c;
  };
  const walk = (o: THREE.Object3D) => {
    if (!o.visible) {
      return;
    }
    if (o.type === 'Mesh') {
      const m = (o as THREE.Mesh).material as THREE.MeshStandardMaterial;
      // 全透明、不挡光、不落影子的，画了也等于没画
      if (!(m.transparent && m.opacity === 0 && !m.depthWrite && !o.castShadow)) {
        all.mix(fixed(o as THREE.Mesh));
        all.int((o.castShadow ? 1 : 0) | (o.receiveShadow ? 2 : 0));
        const e = o.matrixWorld.elements;
        for (const i of [0, 1, 2, 4, 5, 6, 8, 9, 10, 12, 13, 14]) {
          all.num(e[i]);
        }
        all.num(m.opacity, 1 << 16);
        if (m.map) {
          all.num(m.map.offset.x, 1 << 20);
          all.num(m.map.offset.y, 1 << 20);
        }
        if (rough) {
          [1, o.castShadow ? 3 : 0, m.opacity, ...e, shapeOf((o as THREE.Mesh).geometry).gist, m.map ? pictureOf(m.map)[0] / 2 ** 28 : 0].forEach((x) => rough!.add(x));
        }
      }
    } else if (!PLAIN.has(o.type)) {
      all.str(unknown(`桌上的 ${o.type}`));
    }
    for (const c of o.children) {
      walk(c);
    }
  };
  for (let i = 0; i < lamps; i++) {
    const c: Cam = pose(f + 0.25 + tick(beat(i) * shutter));
    CAM.forEach((k) => eye.num(c[k], 1 << 20));
    [...c.p, ...c.uv].forEach((x) => eye.num(x));
    scene.updateMatrixWorld();
    walk(scene);
    all.int(0x5eed);
    solo = rough?.sum ?? solo;
    rough = null;
  }
  return [eye.code, all.code, solo];
};
/** 网页那一层按排好的代码算，里面的小数取整。 */
const words = (html: string): Code => {
  const m = new Mix();
  m.str(html.replace(/-?\d+\.\d+(?:e[-+]?\d+)?/g, (x) => String(Math.round(Number(x) * 1024))));
  return m.code;
};

/** 画布放在内存里画，读得快，两次画出来也一样。只有算指纹时才这样，要在搭布景之前叫。 */
export const plain = () => {
  const get = HTMLCanvasElement.prototype.getContext as (this: HTMLCanvasElement, kind: string, how?: object) => unknown;
  HTMLCanvasElement.prototype.getContext = function (this: HTMLCanvasElement, kind: string, how?: object) {
    return get.call(this, kind, kind === '2d' ? {...how, willReadFrequently: true} : how);
  } as typeof HTMLCanvasElement.prototype.getContext;
};
/** 帧号都从片头算起，布景收的时刻从这一镜的头一帧 zero 算起。 */
type Film = {total: number; lang: Lang; timed: TimedSentence[]; scenes: SceneRange[]; lamps: number; shotAt: (f: number) => Shot; over: (show: Show, eye: Cam, f: number, zero: number) => React.ReactNode; markup: (x: React.ReactNode) => string};
/** 几个页面轮着渲一整片：算指纹时也照这个次序走一遍。 */
const TURNS = 3;
/** 分几份一起算，第 part 份在这一页算，算完报到控制台。两样活：
 *  一段（句子和镜头切开的）一份指纹，布景新搭、从段头一帧挨着算到尾，跟单独渲这一段时走的一样；
 *  一镜再分三趟，每隔三帧算一次，跟三个页面轮着渲整片时走的一样，只看头一盏灯，快。两边对不上的那几帧，就是画成什么样要看上一帧渲的是谁。 */
export const tell = ({total, lang, timed, lamps, shotAt, over, markup}: Film, part: number, parts: number) => {
  const cuts = Array.from({length: total}, (_, f) => f).filter((f) => !f || shotAt(f) !== shotAt(f - 1));
  const last = timed[timed.length - 1];
  const marks = [...new Set([...cuts, ...timed.map((s) => s.from), last ? last.from + last.durationInFrames : 0])].filter((f) => f < total).sort((a, b) => a - b);
  const spans = (at: number[]) => at.map((a, i): [number, number] => [a, at[i + 1] ?? total]);
  const segment = ([a, b]: [number, number]) => {
    const {zero, build, clock} = shotAt(a);
    const show = build(clock);
    const [rows, solo]: [Print[], number[]] = [[], []];
    for (let f = a; f < b; f++) {
      show.shape?.(f - zero);
      const eye = show.pose(f - zero + 0.25);
      const html = markup(<LangProvider lang={lang}>{over(show, eye, f, zero)}</LangProvider>);
      const [cam, things, rough] = shoot(show, f - zero, lamps);
      rows.push([cam, things, words(html)].map(hex) as Print);
      solo.push(rough);
    }
    // 当中那一帧单独再算一次：跟挨着算的一样，才能拿它单独重渲来比
    const mid = (a + b) >> 1;
    const fresh = build(clock);
    fresh.shape?.(mid - zero);
    const [cam, things] = shoot(fresh, mid - zero, lamps);
    const alone = [cam, things].map(hex).join();
    console.log(`PRINT ${JSON.stringify({from: a, rows, solo, firm: alone === rows[mid - a].slice(0, 2).join()})}`);
    [show, fresh].forEach((x) => strike(x.scene));
  };
  const turn = ([a, b]: [number, number], k: number) => {
    const {zero, build, clock} = shotAt(a);
    const show = build(clock);
    const solo: number[] = [];
    for (let f = a + k; f < b; f += TURNS) {
      show.shape?.(f - zero);
      solo.push(shoot(show, f - zero, 1)[2]);
    }
    console.log(`PRINT ${JSON.stringify({turn: a + k, step: TURNS, solo})}`);
    strike(show.scene);
  };
  const jobs = [
    ...spans(marks).map((x) => ({cost: x[1] - x[0], go: () => segment(x)})),
    ...spans(cuts).flatMap((x) => Array.from({length: TURNS}, (_, k) => ({cost: (x[1] - x[0]) / 30, go: () => turn(x, k)}))),
  ].sort((x, y) => y.cost - x.cost);
  const load = Array<number>(parts).fill(0);
  for (const {cost, go} of jobs) {
    const k = load.indexOf(Math.min(...load));
    load[k] += cost;
    k === part && go();
  }
  if (!part) {
    console.log(`PRINT ${JSON.stringify({total, cuts, lines: timed.map((s) => [s.id, s.from, s.durationInFrames])})}`);
  }
};
