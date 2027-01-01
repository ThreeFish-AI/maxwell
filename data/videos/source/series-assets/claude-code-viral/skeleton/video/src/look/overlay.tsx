/** 画面这一层的字：字幕、章节点、物件的名字、大字标题。大字一律写在这里，不贴进三维，贴进去会歪。 */
import React from 'react';
import chapters from '../chapters.json';
import {useLang} from '../i18n';
import type {SceneRange, TimedSentence} from '../types';
import {proj} from './camera';
import type {Cam} from './camera';
import {spoken} from './clock';
import {MONO, SERIF} from './fonts';
import {wide} from './kit';
import {clamp} from './move';
import {screens, shown} from './subtitle';
import {hex, look} from './tokens';
import type {Ink} from './tokens';

const {type: T, margin, band, size} = look;
const line = (px: number, color: Ink = 'ink', code = false): React.CSSProperties => ({fontFamily: code ? MONO : SERIF, fontWeight: code ? 500 : 600, fontSize: px, lineHeight: 1.3, fontVariationSettings: code ? undefined : "'opsz' 60", color: hex(color), whiteSpace: 'nowrap'});
const at = (left: number, top: number, how = 'translate(-50%,-50%)'): React.CSSProperties => ({position: 'absolute', left, top, transform: how});

/** 字边上一圈底色的柔光：平时看不见，镜头推近、深色的线从字底下滑过时才显出来，字还读得清。 */
const glow = (c: Ink) => [2, 3, 5, 9, 15].map((r) => `0 0 ${r}px ${hex(c)}`).join(', ');
/** 字幕：48 像素，直接压在画面上，没有底框。halo 是柔光的颜色，字底下是桌面就用桌面的绿，是托盘就用托盘的米色。 */
export const Subtitle: React.FC<{timed: TimedSentence[]; f: number; halo?: Ink}> = ({timed, f, halo = 'mark'}) => {
  const lang = useLang();
  const s = timed.find((x) => f >= x.from && f < x.from + x.durationInFrames);
  if (!s) {
    return null;
  }
  const all = screens(shown(s.text, lang), lang, (t) => wide(t, T.subtitle) <= size[0] - margin * 2);
  const start = all.map((x) => (x.i ? Math.round(spoken(s, lang, x.i)) - 3 : s.from));
  const n = start.filter((a) => f >= a).length - 1;
  return (
    <div data-look="subtitle" style={{...at(size[0] / 2, (band.subtitle[0] + band.subtitle[1]) / 2), ...line(T.subtitle), textShadow: glow(halo), opacity: clamp((f - start[n] + 1) / 4)}}>
      {all[n].t.trim()}
    </div>
  );
};
/** 左上角五个小圆点加章节名。只在全景里露面，镜头推近就让开，浓淡由那一镜说了算。 */
export const Chapter: React.FC<{scenes: SceneRange[]; f: number; o: number}> = ({scenes, f, o}) => {
  const lang = useLang();
  const list = chapters as {scene: string; title: string; i18n?: Record<string, string>}[];
  const no = scenes.filter((s) => f >= s.from).length - 1;
  const c = list.find((x) => x.scene === scenes[Math.max(0, no)]?.scene);
  if (!c || o < 0.01) {
    return null;
  }
  return (
    <div data-look="chapter" style={{...at(margin, (band.chapter[0] + band.chapter[1]) / 2, 'translateY(-50%)'), ...line(T.chapter), display: 'flex', alignItems: 'center', gap: 12, opacity: o}}>
      {list.map((x, i) => (
        <span key={x.scene} style={{width: 14, height: 14, borderRadius: 7, background: i <= no ? hex('ink') : 'transparent', boxShadow: `inset 0 0 0 2px ${hex('ink')}`}} />
      ))}
      <span style={{marginLeft: 14}}>{c.i18n?.[lang] ?? c.title}</span>
    </div>
  );
};
/** 物件下面的名字：x、z 是物件自己的位置，o 是浓淡。 */
export type Name = {t: string; x: number; z: number; o?: number};
/** 横向按物件自己的深度对正，纵向统一落在 z = 10 那条线上，几个名字排得齐。 */
export const Names: React.FC<{names: Name[]; eye: Cam}> = ({names, eye}) => (
  <>
    {names.map(({t, x, z, o = 1}) =>
      o > 0.01 ? (
        <div key={t + x} data-look="name" style={{...at(proj(eye, [x, 0, z])[0], proj(eye, [x, 0, 10])[1]), ...line(T.name), opacity: o}}>
          {t}
        </div>
      ) : null,
    )}
  </>
);
/** 大字和它下面的几行小字。as 决定字号和字体，gap 是跟上一行空多少像素；x 写数字就是以那里为中心，y 是第一行的上沿。 */
export type Row = {t: string; as: 'title' | 'head' | 'text' | 'code' | 'note'; gap?: number};
export type Card = {rows: Row[]; x?: 'left' | 'center' | number; y: number; o?: number};
export const Cards: React.FC<{card: Card}> = ({card: {rows, x = 'left', y, o = 1}}) => {
  const px = {title: T.title, head: T.head, text: T.text, code: T.text, note: T.chapter};
  return o > 0.01 ? (
    <div style={{...(x === 'left' ? at(margin, y, 'none') : at(x === 'center' ? size[0] / 2 : x, y, 'translateX(-50%)')), textAlign: x === 'left' ? 'left' : 'center', opacity: o}}>
      {rows.map((r, i) => (
        <div key={i} data-look={r.as} style={{...line(px[r.as], r.as === 'note' ? 'soft' : 'ink', r.as === 'code'), width: 'fit-content', margin: `${r.gap ?? 0}px ${x === 'left' ? 0 : 'auto'} 0`}}>
          {r.t}
        </div>
      ))}
    </div>
  ) : null;
};
