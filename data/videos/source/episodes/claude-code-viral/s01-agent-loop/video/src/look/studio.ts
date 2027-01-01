/** 柔光摄影棚：同一帧用一百多盏方向各异、都带影子的灯各拍一遍再叠起来。
 *  主光是一小团方向相近的灯（软边影子），天光是铺满半球的灯（物体贴地处自然变暗）；水平地面受光恰好等于 1，地面就是 look.json 里的颜色。
 *  每一遍顺手换一个快门时刻、换镜片上的一个点，动态模糊和景深就都是真的。灯位固定，同一帧怎么渲都一样。 */
import * as THREE from 'three';
import {solve} from './camera';
import type {Cam} from './camera';
import {look} from './tokens';
import type {P3} from './tokens';

/** three 的软影子每个像素撒一次固定的噪点，叠多少遍都在原处，贴地的地方会起颗粒；让噪点跟着每盏灯的柔度挪位，叠完就平了。 */
const NOISE = 'interleavedGradientNoise( gl_FragCoord.xy )';
const chunk = THREE.ShaderChunk.shadowmap_pars_fragment;
if (!chunk.includes(NOISE)) {
  throw new Error('three 换了影子的写法，这处要跟着改');
}
THREE.ShaderChunk.shadowmap_pars_fragment = chunk.replace(NOISE, 'interleavedGradientNoise( gl_FragCoord.xy + 5.588238 * floor( shadowRadius * 97.0 ) )');

type Rig = {dir: THREE.Vector3; w: number}[];
const GA = Math.PI * (3 - Math.sqrt(5));
/** 灯位：key 是主光方向，soft 是主光那团有多散，share 是主光占几成。 */
const makeRig = (n: number, key = new THREE.Vector3(-0.46, 1.15, 0.96), soft = 0.12, share = 0.62): Rig => {
  const rig: Rig = [];
  const k = key.clone().normalize();
  const t1 = new THREE.Vector3(0, 1, 0).cross(k).normalize();
  const t2 = k.clone().cross(t1);
  const nk = Math.round(n * 0.45);
  const ns = n - nk;
  for (let i = 0; i < nk; i++) {
    const r = soft * Math.sqrt((i + 0.5) / nk);
    rig.push({dir: k.clone().addScaledVector(t1, r * Math.cos(i * GA)).addScaledVector(t2, r * Math.sin(i * GA)).normalize(), w: share / nk / k.y});
  }
  for (let i = 0; i < ns; i++) {
    const y = Math.sqrt(1 - ((i + 0.5) / ns) * 0.94);
    const r = Math.sqrt(1 - y * y);
    const a = i * GA + 0.7;
    rig.push({dir: new THREE.Vector3(r * Math.cos(a), y, r * Math.sin(a)), w: (1 - share) / ns / y});
  }
  const sum = rig.reduce((s, l) => s + l.w * l.dir.y, 0);
  return rig.map((l) => ({dir: l.dir, w: l.w / sum}));
};

/** 第 i 盏灯在快门开着的那一段里拍哪一刻，-0.5 到 0.5。按 √2 的小数部分排：主光那几十盏、天光那几十盏各自都铺得匀，快的东西才不会拖出一道道重影。 */
export const beat = (i: number) => ((i * Math.SQRT2 + 0.5) % 1) - 0.5;

const quad = new THREE.Mesh(new THREE.PlaneGeometry(2, 2));
const flat = new THREE.OrthographicCamera(-1, 1, 1, -1, 0, 1);
const vert = 'varying vec2 u;void main(){u=uv;gl_Position=vec4(position.xy,0.,1.);}';
/** 攒几盏灯的画面再往总和里叠。总和是 32 位浮点的整屏，显卡每换一次画布就把它读一遍、存一遍，一盏叠一次，一帧要搬 128 个来回；攒 8 盏连着叠，只搬 16 个。次序没变，一个像素都不差。 */
const STACK = 8;

export type Take = {scene: THREE.Scene; reach: number; focus: P3; pose: (t: number) => Cam};
export class Studio {
  private renderer: THREE.WebGLRenderer;
  private ones: THREE.WebGLRenderTarget[];
  private sum: THREE.WebGLRenderTarget;
  private sun = new THREE.DirectionalLight('#ffffff', 1);
  /** 地面反上来的光：只照朝旁边和朝下的面，地面自己不受影响。 */
  private bounce = new THREE.HemisphereLight('#000000', '#ffffff', Math.PI * 0.66);
  private add: THREE.ShaderMaterial;
  private show: THREE.ShaderMaterial;
  private rig: Rig;
  private lens = new THREE.PerspectiveCamera(30, look.size[0] / look.size[1], 5, 900);
  constructor(canvas: HTMLCanvasElement, lamps: number, private res: number) {
    const [w, h] = look.size.map((x) => x * res);
    this.rig = makeRig(lamps);
    this.renderer = new THREE.WebGLRenderer({canvas, antialias: false, preserveDrawingBuffer: true, powerPreference: 'high-performance'});
    this.renderer.setPixelRatio(1);
    this.renderer.setSize(w, h, false);
    this.renderer.shadowMap.enabled = true;
    this.renderer.shadowMap.type = THREE.PCFShadowMap;
    this.renderer.outputColorSpace = THREE.LinearSRGBColorSpace;
    this.renderer.autoClear = false;
    const gl = this.renderer.getContext();
    gl.getExtension('EXT_color_buffer_float');
    const blend = gl.getExtension('EXT_float_blend');
    this.ones = Array.from({length: Math.min(STACK, lamps)}, () => new THREE.WebGLRenderTarget(w, h, {type: THREE.HalfFloatType}));
    this.sum = new THREE.WebGLRenderTarget(w, h, {type: blend ? THREE.FloatType : THREE.HalfFloatType, depthBuffer: false});
    this.add = new THREE.ShaderMaterial({uniforms: {t: {value: this.ones[0].texture}, k: {value: 1}}, vertexShader: vert, fragmentShader: 'uniform sampler2D t;uniform float k;varying vec2 u;void main(){gl_FragColor=vec4(texture2D(t,u).rgb*k,1.);}', depthTest: false, depthWrite: false, blending: THREE.CustomBlending, blendSrc: THREE.OneFactor, blendDst: THREE.OneFactor, transparent: true});
    this.show = new THREE.ShaderMaterial({uniforms: {t: {value: this.sum.texture}}, vertexShader: vert, fragmentShader: `uniform sampler2D t;varying vec2 u;
      vec3 o(vec3 c){return mix(c*12.92,1.055*pow(max(c,0.),vec3(1./2.4))-.055,step(.0031308,c));}
      void main(){vec3 c=texture2D(t,u).rgb;vec3 s=.9+.1*(1.-exp(-(c-.9)/.1));c=mix(c,s,step(.9,c));gl_FragColor=vec4(o(c),1.);}`, depthTest: false, depthWrite: false});
    this.bounce.groundColor.set(look.ground).lerp(new THREE.Color('#ffffff'), 0.45);
    this.sun.castShadow = true;
    this.sun.shadow.mapSize.set(2048, 2048);
    this.sun.shadow.bias = -0.0006;
    this.sun.shadow.normalBias = 0.03;
  }
  /** 拍 t 这一刻。shutter 是快门开几帧。 */
  film({scene, reach, focus, pose}: Take, t: number, shutter = look.shoot.shutter) {
    const {renderer: r, rig, res, lens, sun} = this;
    const n = rig.length;
    const [W, H] = look.size.map((x) => x * res);
    scene.add(sun, sun.target, this.bounce);
    const sc = sun.shadow.camera;
    sc.left = sc.bottom = -reach;
    sc.right = sc.top = reach;
    sc.near = 1;
    sc.far = 200;
    sc.updateProjectionMatrix();
    r.setRenderTarget(this.sum);
    r.setClearColor('#000000', 1);
    r.clear();
    sun.target.position.set(...focus);
    this.add.uniforms.k.value = 1 / n;
    for (let i = 0; i < n; i++) {
      const c = pose(t + beat(i) * shutter);
      const v = solve(c);
      const q = (i * 37 + 13) % n;
      const rad = c.ap * Math.sqrt((q + 0.5) / n);
      const [dx, dy] = [rad * Math.cos(q * GA), rad * Math.sin(q * GA)];
      const D = v.z - c.fz;
      lens.fov = (2 * Math.atan(look.size[1] / 2 / v.f) * 180) / Math.PI;
      lens.position.set(v.x + dx, v.y + dy, v.z);
      const jx = ((i * 0.754877666) % 1) - 0.5;
      const jy = ((i * 0.569840291) % 1) - 0.5;
      lens.setViewOffset(W, H, jx + (v.s[0] - (dx * v.f) / D) * res, jy + (v.s[1] + (dy * v.f) / D) * res, W, H);
      sun.position.set(...focus).addScaledVector(rig[i].dir, 90);
      sun.intensity = Math.PI * rig[i].w * n;
      // 每盏灯影子的柔度都不一样，叠起来才没有台阶
      sun.shadow.radius = look.shoot.blur * (0.3 + 1.4 * ((i * 0.6180339887) % 1));
      const at = i % STACK;
      r.setRenderTarget(this.ones[at]);
      // 让 three 画完影子图再清这张。自己先清的话，中间隔着影子图，清好的整屏要白存一遍、白读一遍
      r.autoClear = true;
      r.render(scene, lens);
      r.autoClear = false;
      if (at === STACK - 1 || i === n - 1) {
        quad.material = this.add;
        r.setRenderTarget(this.sum);
        for (const one of this.ones.slice(0, at + 1)) {
          this.add.uniforms.t.value = one.texture;
          r.render(quad, flat);
        }
      }
    }
    quad.material = this.show;
    r.setRenderTarget(null);
    r.clear();
    r.render(quad, flat);
    // 等显卡画完再放行，不然会截到上一帧
    const gl = r.getContext();
    gl.readPixels(0, 0, 1, 1, gl.RGBA, gl.UNSIGNED_BYTE, new Uint8Array(4));
  }
}
/** 一场戏拍完，把它的形体和贴图还给显卡。 */
export const strike = (s: THREE.Scene) =>
  s.traverse((o) => {
    if (o instanceof THREE.Mesh) {
      o.geometry.dispose();
      const m = o.material as THREE.MeshStandardMaterial;
      m.map?.dispose();
      m.alphaMap?.dispose();
      m.dispose();
    }
  });
