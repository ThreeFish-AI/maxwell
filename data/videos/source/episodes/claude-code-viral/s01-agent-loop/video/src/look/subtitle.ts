/** 字幕怎么断：一句放得下就一屏，放不下在标点处断开，前后两屏接起来跟原句一个字不差。 */
import type {Lang} from '../i18n';

/** 上屏的字：中文去掉句末的「。」，英文去掉句末那一个句点，别的不动。 */
export const shown = (s: string, lang: Lang) => (lang === 'zh' ? s.replace(/。+$/, '') : s.replace(/(?<!\.)\.$/, ''));

/** 断句的地方，前面的优先：句末，冒号分号，逗号顿号，英文的连词前，最后是任意空格。 */
const BREAKS: Record<Lang, RegExp[]> = {
  zh: [/[。？！]/g, /[：；]/g, /[，、]/g],
  en: [/[.?!] /g, /[:;] /g, /, /g, / (?=(?:and|but|then|so|when|that|which|because|with|to|for) )/g, / /g],
};
export type Screen = {t: string; i: number};
/** 分几屏，i 是这一屏从第几个字开始。fits 量一段字放不放得下。 */
export const screens = (s: string, lang: Lang, fits: (t: string) => boolean, i = 0): Screen[] => {
  if (fits(s)) {
    return [{t: s, i}];
  }
  for (const re of BREAKS[lang]) {
    const cuts = [...s.matchAll(re)].map((m) => m.index + m[0].length).filter((c) => c < s.length);
    // 两边都放得下的里面挑最匀的；都放不下就先从最匀的那处断开，两边再各自往下分
    const even = (c: number) => Math.abs(c - s.length / 2);
    const best = cuts.sort((a, b) => Number(fits(s.slice(b)) && fits(s.slice(0, b))) - Number(fits(s.slice(a)) && fits(s.slice(0, a))) || even(a) - even(b))[0];
    if (best && Math.min(best, s.length - best) > s.length * 0.2) {
      return [...screens(s.slice(0, best), lang, fits, i), ...screens(s.slice(best), lang, fits, i + best)];
    }
  }
  throw new Error(`字幕放不下，也没有地方断：${s}`);
};
