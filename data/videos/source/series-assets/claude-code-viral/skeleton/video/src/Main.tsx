import React from 'react';
import {NarrationAudio} from './components/NarrationAudio';
import {LangProvider} from './i18n';
import type {Lang} from './i18n';
import {Film, QUICK, QuickMark} from './look';
import type {FilmProps} from './look';
import {SCENES} from './scenes';
import {computeTimeline} from './timing';
import type {ManifestItem} from './types';

/** quick 是快片：灯少、尺寸小，角上挂一句话。 */
export type MainProps = {manifest: ManifestItem[]; lang?: Lang; quick?: boolean} & FilmProps;

/** 整片三维一块画布到底，字幕、章节点、上屏的字都由 look 管；幕登记在 scenes/index.ts。 */
export const Main: React.FC<MainProps> = ({manifest, lang, quick = false, ...film}) => (
  <LangProvider lang={lang}>
    <Film manifest={manifest} acts={SCENES} {...(quick ? QUICK : {})} {...film} />
    {quick ? <QuickMark /> : null}
    <NarrationAudio timed={computeTimeline(manifest).timed} />
  </LangProvider>
);
