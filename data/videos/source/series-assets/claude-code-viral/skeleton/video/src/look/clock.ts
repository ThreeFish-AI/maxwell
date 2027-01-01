/** 时间一律从句子编号取，场景里不写死帧号。布景拿到的时钟从这一镜的头一帧算起，镜头表拿到的从片头算起。 */
import {VOICE} from '../design/voice';
import type {Lang} from '../i18n';
import {FPS} from '../timing';
import type {TimedSentence} from '../types';
import type {Pair} from './tokens';

export type Clock = {
  lang: Lang;
  total: number;
  /** 这一句的第一帧。 */
  at: (id: string) => number;
  /** 从 a 句到 b 句的起止帧；镜头表里的句区间跟它一一对应。 */
  w: (a: string, b?: string) => [number, number];
  /** 某个词开口的那一帧。中英各写各的词，找不到就报错。写 word(句, '中文', 'English') 或 word(句, {zh, en}) 都行。 */
  word: (id: string, ...w: [Pair] | [zh: string, en: string]) => number;
  /** 按当前语言取字。 */
  t: (p: Pair) => string;
};
/** 一段字念起来有多长：汉字和标点算 1，字母、数字、空格、撇号算三分之一。跟 script/voice-onsets.py 的 stops 一样算。 */
const long = (t: string) => [...t].reduce((n, c) => n + (/[\p{L}\p{N} '’]/u.test(c) && !/[一-鿿]/.test(c) ? 1 / 3 : 1), 0);
/** 句子里第 i 个字开口的那一帧。行里停过的，在它那一段里估，停顿不算进去；没停过的整行匀着估；没量过按片长估。 */
export const spoken = (s: TimedSentence, lang: Lang, i: number) => {
  const [lead, len, ...knots]: [number, number, ...[number, number][]] = VOICE[lang][s.id] ?? [0, s.durationSec];
  const k = knots.filter(([at]) => at <= i).length - 1;
  if (k < 0) {
    return s.from + (lead + (i / s.text.length) * len) * FPS;
  }
  const [[a, t], [b, u]] = [knots[k], knots[k + 1] ?? knots[k]];
  return s.from + (t + (b > a ? long(s.text.slice(a, i)) / long(s.text.slice(a, b)) : 0) * (u - t)) * FPS;
};
/** round 把落点取整，只有算指纹时用。 */
export const makeClock = (timed: TimedSentence[], total: number, lang: Lang, round = (x: number) => x): Clock => {
  const find = (id: string) => {
    const s = timed.find((x) => x.id === id);
    if (!s) {
      throw new Error(`没有句子 ${id}`);
    }
    return s;
  };
  return {
    lang,
    total,
    at: (id) => find(id).from,
    w: (a, b = a) => [find(a).from, find(b).from + find(b).durationInFrames],
    word: (id, ...w) => {
      const s = find(id);
      const said = w.length === 1 ? w[0][lang] : w[lang === 'zh' ? 0 : 1];
      const i = s.text.indexOf(said);
      if (i < 0) {
        throw new Error(`${id} 里没有「${said}」`);
      }
      return round(spoken(s, lang, i));
    },
    t: (p) => p[lang],
  };
};
