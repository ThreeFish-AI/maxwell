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
/** 句子里第 i 个字开口的那一帧。量过配音就按量的算，没量过按片长估。 */
export const spoken = (s: TimedSentence, lang: Lang, i: number) => {
  const [lead, len] = VOICE[lang][s.id] ?? [0, s.durationSec];
  return s.from + (lead + (i / s.text.length) * len) * FPS;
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
