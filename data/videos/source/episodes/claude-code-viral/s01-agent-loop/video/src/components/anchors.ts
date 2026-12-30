import {VOICE} from '../design/voice';
import {useLang} from '../i18n';
import {FPS} from '../timing';
import type {SceneRange} from '../types';

/** 时间锚：一律由句边界推导，场景里不写死帧数。 */
export type Anchors = {
  /** 句起点（幕内局部帧）。 */
  at: (id: string) => number;
  /** 句内落点（幕内局部帧）：ratio 是这个词在这句文本里的字符位置占比。 */
  land: (id: string, ratio: number) => number;
  /** 词级落点（幕内局部帧）：按当前语言的句子文本找 zh / en 两个写法，折算到这个词开口的那一帧。写法和 `t({zh, en})` 同形。 */
  word: (id: string, w: {zh: string; en?: string}) => number;
};

/** 幕级锚（幕内局部帧）。`at('句id')` 的字面形态是 check_script 存在性门的扫描对象，场景里只写真句 id。 */
export const useAnchors = (scene: SceneRange): Anchors => {
  const lang = useLang();
  const find = (id: string) => {
    const s = scene.sentences.find((x) => x.id === id);
    if (!s) {
      throw new Error(`useAnchors: 本幕没有句 ${id}`);
    }
    return s;
  };
  const at = (id: string) => find(id).from - scene.from;
  const land = (id: string, ratio: number) => {
    const v = VOICE[lang][id] ?? VOICE.zh[id];
    return v ? at(id) + (v[0] + ratio * v[1]) * FPS : at(id);
  };
  return {
    at,
    land,
    word: (id, {zh, en}) => {
      const text = find(id).text;
      const needle = lang === 'en' ? (en ?? zh) : zh;
      const i = text.indexOf(needle);
      return land(id, i < 0 ? 0 : i / text.length);
    },
  };
};

/** 幕级锚 → 镜级锚（镜的 Sequence 内局部帧）。 */
export const toShot = (a: Anchors, t0: number): Anchors => ({
  at: (id) => a.at(id) - t0,
  land: (id, ratio) => a.land(id, ratio) - t0,
  word: (id, w) => a.word(id, w) - t0,
});
