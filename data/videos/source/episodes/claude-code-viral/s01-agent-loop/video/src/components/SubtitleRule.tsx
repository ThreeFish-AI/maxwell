import React from 'react';
import {useLang} from '../i18n';

const SEL = 'div[style*="max-width: 1600px"]';

/** 集内补丁：把字幕盒的折行恢复成骨架 Subtitle.tsx 注释里声明的行为（zh 恒单行；en 单行档不折，两行档照常折）。
 *
 *  骨架在 whiteSpace 之后写了 textWrap: undefined，React 会把它落成 style.textWrap = ''；无头 Chrome 149 里
 *  text-wrap 是简写，清空它会把前一句的 nowrap 一起抹掉。2026-12-30 实测：中文 57 句里 p0-01 折成两行，
 *  英文有 8 句本该单行的折成两行。骨架文件冻结，这里不改它，只在各幕场景里挂一条样式。
 *  上游修掉 Subtitle.tsx 以后，删掉本文件和五个场景里的引用。 */
export const SubtitleRule: React.FC = () => {
  const lang = useLang();
  // en 两行档的字号恒为 30px（Subtitle.tsx 的 EN_TWO_LINE_SIZE），那一档要保留折行
  const css =
    lang === 'zh'
      ? `${SEL} { white-space: nowrap !important; }`
      : `${SEL}:not([style*="font-size: 30px"]) { white-space: nowrap !important; }`;
  return <style>{css}</style>;
};
