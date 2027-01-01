import React from 'react';
import {NarrationAudio} from './components/NarrationAudio';
import {LangProvider} from './i18n';
import type {Lang} from './i18n';
import {Film} from './look';
import type {FilmProps} from './look';
import {SCENES} from './scenes';
import {computeTimeline} from './timing';
import type {ManifestItem} from './types';

export type MainProps = {manifest: ManifestItem[]; lang?: Lang} & FilmProps;

/** 整片三维一块画布到底，字幕、章节点、上屏的字都由 look 管；幕登记在 scenes/index.ts。 */
export const Main: React.FC<MainProps> = ({manifest, lang, ...film}) => (
  <LangProvider lang={lang}>
    <Film manifest={manifest} acts={SCENES} {...film} />
    <NarrationAudio timed={computeTimeline(manifest).timed} />
  </LangProvider>
);
