/** 体检：这一帧每块字多大、在哪、停稳没有、看不看得见，图标在哪、有没有被拉歪，接下来几帧每样东西怎么走，同一帧渲两次一不一样。不打灯，跑得快；判断在 frames.py。 */
import * as THREE from 'three';
import {proj, solve} from './camera';
import type {Cam} from './camera';
import type {Page, Word} from './kit';
import {look} from './tokens';
import type {P3, UV} from './tokens';

type Box = [number, number, number, number];
/** ok：停稳了、在焦点上、没在淡入淡出、前面没东西挡着、整块都在画面里。 */
type Seen = {box: Box; px: number; ok: boolean};
export type Report = {f: number; words: (Seen & {s: string; kind: string})[]; icons: (Seen & {ratio: number})[]};

const hull = (ps: UV[]): Box => [Math.min(...ps.map((p) => p[0])), Math.min(...ps.map((p) => p[1])), Math.max(...ps.map((p) => p[0])), Math.max(...ps.map((p) => p[1]))];
const span = (a: UV, b: UV) => Math.hypot(a[0] - b[0], a[1] - b[1]);
const round = (b: Box) => b.map((x) => Math.round(x)) as Box;

/** 看得见的网格。射线不认 visible，得先挑出来。 */
const visible = (scene: THREE.Scene) => {
  const all: THREE.Mesh[] = [];
  scene.updateMatrixWorld(true);
  scene.traverseVisible((o) => o instanceof THREE.Mesh && all.push(o));
  return all;
};
type Item = {key: string; m: THREE.Mesh; box: Box; px: number; mid: P3[]; word?: Word; ratio: number; full: boolean};
const measure = (all: THREE.Mesh[], c: Cam) => {
  const items: Item[] = [];
  for (const m of all) {
    const world = (p: P3) => new THREE.Vector3(...p).applyMatrix4(m.matrixWorld).toArray() as P3;
    const page = m.userData.page as Page | undefined;
    const {opacity} = m.material as THREE.Material;
    if (page && opacity > 0.5) {
      page.words.forEach((w, i) => {
        const x = w.align === 'center' ? w.x - w.w / 2 : w.align === 'right' ? w.x - w.w : w.x;
        const P = (u: number, v: number) => proj(c, world(page.at(x + w.w * u, w.y - w.size * v)));
        const px = Math.min(span(P(0.5, 0), P(0.5, 1)), (span(P(0, 0), P(1, 0)) / w.w) * w.size);
        items.push({key: `${m.uuid}${i}`, m, px, box: hull([P(0, -0.2), P(1, -0.2), P(0, 0.85), P(1, 0.85)]), mid: [0.1, 0.5, 0.9].map((u) => world(page.at(x + w.w * u, w.y - w.size * 0.35))), word: w, ratio: 1, full: opacity > 0.99});
      });
    }
    const s = m.userData.icon as number | undefined;
    if (s) {
      const e = m.matrixWorld.elements;
      const ps = ([[-1, -1], [1, -1], [-1, 1], [1, 1]] as UV[]).map(([u, v]) => proj(c, world([(u * s) / 2, (v * s) / 2, 0])));
      items.push({key: m.uuid, m, px: span(ps[0], ps[2]), box: hull(ps), mid: [world([0, 0, 0])], ratio: Math.hypot(e[0], e[1], e[2]) / Math.hypot(e[4], e[5], e[6]), full: true});
    }
  }
  return items;
};
const ray = new THREE.Raycaster();
export const probe = (scene: THREE.Scene, pose: (t: number) => Cam, f: number): Report => {
  const c1 = pose(f + 3);
  const later = new Map(measure(visible(scene), c1).map((x) => [x.key, x]));
  const c = pose(f);
  const all = visible(scene);
  const v = solve(c);
  const eye = new THREE.Vector3(v.x, v.y, v.z);
  const report: Report = {f, words: [], icons: []};
  for (const {key, m, box, px, mid, word, ratio, full} of measure(all, c)) {
    const [W, H] = look.size;
    if (px < 1 || box[2] < 0 || box[3] < 0 || box[0] > W || box[1] > H) {
      continue;
    }
    const n = later.get(key);
    const still = n !== undefined && Math.abs(n.px - px) < px * 0.01 && Math.abs(n.box[0] - box[0]) + Math.abs(n.box[1] - box[1]) < 3;
    const sharp = mid.every((p) => c.ap * v.f * Math.abs(1 / (v.z - p[2]) - 1 / (v.z - c.fz)) < 1.5);
    const inside = box[0] >= 0 && box[1] >= 0 && box[2] <= W && box[3] <= H;
    const clear = () =>
      mid.every((p) => {
        ray.set(eye, new THREE.Vector3(...p).sub(eye).normalize());
        return ray.intersectObjects(all, false).find((h) => (h.object as THREE.Mesh<THREE.BufferGeometry, THREE.Material>).material.opacity > 0.5)?.object === m;
      });
    const seen = {box: round(box), px: Math.round(px * 10) / 10, ok: full && still && sharp && inside && clear()};
    if (word) {
      report.words.push({...seen, s: word.s, kind: word.font === 'code' ? 'code' : 'read'});
    } else {
      report.icons.push({...seen, ratio: Math.round(ratio * 1000) / 1000});
    }
  }
  return report;
};
/** 看得见的每个网格现在什么样：在哪、落不落影子、多浓、什么颜色、贴图走到哪、上面写着什么。 */
const state = (scene: THREE.Scene) =>
  visible(scene).map((m): [THREE.Mesh, string] => {
    const s = m.material as THREE.MeshStandardMaterial;
    const words = (m.userData.page as Page | undefined)?.words.map((w) => w.s);
    return [m, JSON.stringify([m.matrixWorld.elements.map((x) => Math.round(x * 1e4)), m.castShadow, Math.round(s.opacity * 1e3), s.color?.getHex(), s.map && Math.round(s.map.offset.x * 1e4), words])];
  });
/** 桌上这件东西叫什么：上面头一行字，没有字就看有没有图标。 */
const nameOf = (o: THREE.Object3D) => {
  const words: string[] = [];
  o.traverse((x) => words.push(...((x.userData.page as Page | undefined)?.words.map((w) => w.s) ?? []), ...(x.userData.icon ? ['图标'] : [])));
  return words[0] ?? '没有字的一件';
};
/** 先去这一镜别的时刻转一圈再回到第 f 帧，哪几件变了样。有变的，就是有个状态只在某些帧里写过：几个页面轮着渲，
 *  它会一帧有一帧没有地闪，改哪里只渲哪里也会认错。show 收帧号，把那一帧摆好。 */
export const fickle = (scene: THREE.Scene, show: (f: number) => void, f: number, detour: number[]): string[] => {
  const look = () => (show(f), new Map(state(scene)));
  const was = look();
  const bad = new Set<string>();
  for (const x of detour) {
    show(x);
    const now = look();
    for (const m of new Set([...was.keys(), ...now.keys()])) {
      if (was.get(m) !== now.get(m)) {
        let top: THREE.Object3D = m;
        while (top.parent && top.parent !== scene) {
          top = top.parent;
        }
        bad.add(nameOf(top));
      }
    }
  }
  return [...bad];
};
/** 桌上每样东西从第 a 帧到第 b 帧各在画面哪里，看不见的那几帧是 null。走位是时刻的函数，不用真放一遍。 */
export type Track = [name: string, at: (UV | null)[]];
export const tracks = (scene: THREE.Scene, pose: (t: number) => Cam, a: number, b: number): Track[] => {
  const all = scene.children.map((o): [THREE.Object3D, Track] => [o, [nameOf(o), []]]);
  for (let f = a; f < b; f++) {
    const c = pose(f + 0.25);
    all.forEach(([o, [, at]]) => at.push(o.visible && o.scale.x > 0.02 ? (proj(c, o.position.toArray() as P3).map(Math.round) as UV) : null));
  }
  return all.map((x) => x[1]);
};
/** 画面那一层的字：字幕、章节、名字、大字。 */
export const overlay = (root: HTMLElement): Report['words'] =>
  [...root.querySelectorAll<HTMLElement>('[data-look]')].map((e) => {
    const r = e.getBoundingClientRect();
    const k = look.size[0] / root.getBoundingClientRect().width;
    const o = [e, e.parentElement!].reduce((s, x) => s * Number(getComputedStyle(x).opacity), 1);
    const kind = e.dataset.look!;
    return {s: e.innerText, kind: kind === 'subtitle' || kind === 'code' ? kind : 'read', px: parseFloat(getComputedStyle(e).fontSize), box: round([r.left * k, r.top * k, r.right * k, r.bottom * k]), ok: o > 0.99};
  });
