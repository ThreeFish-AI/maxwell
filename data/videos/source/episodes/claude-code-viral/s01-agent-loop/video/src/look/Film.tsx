/** 放映：按时间轴挑镜头、搭布景、打灯、叠上画面那层字。集里只管 scenes/，这里不用动。 */
import React, {useEffect, useLayoutEffect, useMemo, useRef, useState} from 'react';
import {AbsoluteFill, continueRender, delayRender, useCurrentFrame} from 'remotion';
import type * as THREE from 'three';
import {useLang} from '../i18n';
import {computeTimeline} from '../timing';
import type {ManifestItem} from '../types';
import type {Cam} from './camera';
import {loadIcon} from './cast';
import {makeClock} from './clock';
import type {Clock} from './clock';
import {loadFonts} from './fonts';
import {soft} from './move';
import {Cards, Chapter, Names, Subtitle} from './overlay';
import type {Card, Name} from './overlay';
import {plain, tell, tick} from './prints';
import {fickle, overlay, probe, tracks} from './probe';
import {strike, Studio} from './studio';
import {look} from './tokens';
import type {Ink, P3} from './tokens';

/** 一套布景和它的走位。时刻都从这一镜的头一帧算起，都要写成它的纯函数。 */
export type Show = {
  scene: THREE.Scene;
  /** 一帧一次：改线的形状、终端里的字，这些贵。 */
  shape?: (f: number) => void;
  /** 每一遍灯都调一次，一帧一百多次：摆位置、返回机位。 */
  pose: (t: number) => Cam;
  names?: (t: number) => Name[];
  card?: (t: number) => Card;
  /** 章节点的浓淡，不写就不出现。 */
  chapter?: (t: number) => number;
  /** 字幕底下是什么颜色，字边上的柔光就用什么颜色；不写就是桌面。 */
  halo?: (t: number) => Ink;
  /** 影子要盖住多大一块，和它的中心。 */
  reach?: number;
  focus?: P3;
  /** 快门开几帧，不写就用 look.json 的；字飞着也要认得出时调短。 */
  shutter?: number;
  /** 布景里自己切镜头的那几帧，体检时不当成突变；也从这一镜的头一帧算起。 */
  cuts?: number[];
};
export type Build = (c: Clock) => Show;
/** 一幕的镜头表：[起止帧, 布景]，帧从片头算起。相邻两行用同一套布景就是一镜到底，换了布景就是切。 */
export type Act = (c: Clock) => [span: [number, number], build: Build][];
export type Acts = Record<string, Act>;
/** 一镜：头一帧是片头算起的第几帧，用哪套布景，和这一镜自己的时钟。 */
export type Shot = {zero: number; build: Build; clock: Clock};
export type FilmProps = {
  /** 灯数、清晰度，快看时调低。 */
  lamps?: number;
  res?: number;
  /** 体检：不打灯，每这么多帧把字、图标和走位报到控制台一次。 */
  report?: number;
  /** 算指纹：不打灯，全片分成这么多份，第几帧就算第几份，报到控制台。 */
  prints?: number;
  /** 只要声音：画面什么都不画。 */
  sound?: boolean;
};

export const Film: React.FC<{manifest: ManifestItem[]; acts: Acts} & FilmProps> = ({manifest, acts, lamps = look.shoot.lamps, res = 1, report = 0, prints = 0, sound = false}) => {
  const f = useCurrentFrame();
  const lang = useLang();
  const root = useRef<HTMLDivElement>(null);
  const canvas = useRef<HTMLCanvasElement>(null);
  const studio = useRef<Studio | null>(null);
  const set = useRef<{zero: number; build: Build; show: Show} | null>(null);
  const markup = useRef<(x: React.ReactNode) => string>(() => '');
  const [ready, setReady] = useState(false);
  const [boot] = useState(() => delayRender('装字体和图标', {timeoutInMilliseconds: 120000}));
  useEffect(() => {
    const page = prints ? import('react-dom/server').then((x) => (markup.current = x.renderToStaticMarkup)) : null;
    void Promise.all(sound ? [] : [loadFonts(), loadIcon(), page]).then(() => setReady(true));
  }, [prints, sound]);
  const {timed, scenes, total, shots} = useMemo(() => {
    const {timed, scenes, totalDurationInFrames: total} = computeTimeline(manifest);
    const whole = makeClock(timed, total, lang);
    const rows = scenes.flatMap((s) => {
      if (!acts[s.scene]) {
        throw new Error(`scenes/index.ts 里没有 ${s.scene} 这一幕`);
      }
      return acts[s.scene](whole);
    });
    // 每一镜有自己的时钟，头一帧是 0：前面的句子变长变短，后面没改的镜头每一帧都不变，能直接用旧的
    const shots = rows
      .filter(([, build], i) => build !== rows[i - 1]?.[1])
      .map(([[a], build]): Shot => {
        const zero = Math.ceil(a);
        return {zero, build, clock: makeClock(timed.map((s) => ({...s, from: s.from - zero})), total - zero, lang, prints ? tick : undefined)};
      });
    return {timed, scenes, total, shots};
  }, [manifest, acts, lang, prints]);

  const shotAt = (f: number) => shots.filter((x) => f >= x.zero).pop() ?? shots[0];
  /** 这一帧是哪一镜；换了就搭新的布景，旧的拆掉。 */
  const stageFor = (): {zero: number; show: Show | null} => {
    if (!ready || !shots.length || prints || sound) {
      return {zero: 0, show: null};
    }
    const {zero, build, clock} = shotAt(f);
    if (set.current?.build !== build || set.current.zero !== zero) {
      const old = set.current?.show.scene;
      set.current = {zero, build, show: build(clock)};
      old && strike(old);
    }
    return set.current;
  };
  const {zero, show} = stageFor();
  const t = f - zero + 0.25;
  show?.shape?.(f - zero);
  const eye = show?.pose(t);

  /** 三维上面盖的那一层：章节、名字、大字、字幕，片尾淡到底色。f 从片头算起，zero 是这一镜的头一帧。 */
  const over = (show: Show | null, eye: Cam | undefined, f: number, zero: number) => {
    const t = f - zero + 0.25;
    return (
      <>
        {show && eye ? (
          <>
            <Chapter scenes={scenes} f={f} o={show.chapter?.(t) ?? 0} />
            <Names names={show.names?.(t) ?? []} eye={eye} />
            {show.card ? <Cards card={show.card(t)} /> : null}
            <Subtitle timed={timed} f={f} halo={show.halo?.(t)} />
          </>
        ) : null}
        <AbsoluteFill style={{background: look.ground, opacity: soft(f, total - 24, 18)}} />
      </>
    );
  };

  useLayoutEffect(() => {
    if (prints && ready && shots.length) {
      plain();
      tell({total, lang, timed, scenes, lamps, shotAt, over, markup: markup.current}, f, prints);
      return;
    }
    if (!show) {
      return;
    }
    if (report) {
      const {words, icons} = probe(show.scene, show.pose, t);
      // 报出去的帧号都从片头算起，走位照这一镜自己的时刻算
      const cuts = shots.slice(1).map((x) => x.zero);
      // 走位只在这一镜里算，前后各多看一帧，好跟前一步、后一步比
      const from = Math.max(zero, f - 1);
      const end = cuts.find((x) => x > f) ?? total;
      const to = Math.min(end, f + report + 2);
      const moves = tracks(show.scene, show.pose, from - zero, to - zero);
      // 去这一镜里五处转一圈再回来，每次去的地方错开一点，绕得全
      const detour = [0, 1, 2, 3, 4].map((i) => Math.floor(((i + (f % 7) / 7) / 5) * (end - zero)));
      const unsure = fickle(show.scene, (x) => (show.shape?.(x), show.pose(x + 0.25)), f - zero, detour);
      console.log(`LOOK ${JSON.stringify({f, lang, total, cuts: [...cuts, ...(show.cuts ?? []).map((x) => Math.ceil(x) + zero)], words: [...words, ...overlay(root.current!)], icons, from, moves, unsure})}`);
      return;
    }
    studio.current ??= new Studio(canvas.current!, lamps, res);
    studio.current.film({scene: show.scene, reach: show.reach ?? 32, focus: show.focus ?? [0, 0, 0], pose: show.pose}, t, show.shutter);
  });
  useEffect(() => {
    if (ready) {
      continueRender(boot);
    }
  }, [ready, boot]);

  return (
    <AbsoluteFill ref={root} style={{background: look.ground}}>
      <canvas ref={canvas} style={{width: look.size[0], height: look.size[1]}} />
      {over(show, eye, f, zero)}
    </AbsoluteFill>
  );
};
