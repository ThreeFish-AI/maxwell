import React from 'react';
import {AbsoluteFill, Sequence, useCurrentFrame} from 'remotion';
import {toShot, useAnchors} from '../components/anchors';
import type {Anchors} from '../components/anchors';
import {
  along,
  alpha,
  AnswerCard,
  Arrow,
  Canvas,
  CMD,
  Dot,
  e,
  Edge,
  layer,
  Node,
  ReviewCard,
  Tag,
  type Box,
} from '../components/stage';
import {ChapterRule} from '../components/ChapterRule';
import {SubtitleRule} from '../components/SubtitleRule';
import {theme} from '../design/theme';
import {L, useL} from '../i18n';
import {
  DUR,
  useBreathe,
  useCount,
  useDraw,
  useEnter,
  useImpulse,
  useProgress,
  usePushIn,
  useShake,
  useStagger,
} from '../motion';
import {beatWindow} from '../timing';
import type {SceneRange} from '../types';

/** P3 什么时候该停：菱形近景讲两个版本，流式特写，核查卡，左右两路对照，最后是玩具实验的两条计数道。 */
export const P3WhenToStop: React.FC<{scene: SceneRange}> = ({scene}) => {
  const w = (fromId: string, toId?: string) => beatWindow(scene.sentences, scene.from, fromId, toId);
  const A = useAnchors(scene);
  return (
    <AbsoluteFill>
      <SubtitleRule />
      <ChapterRule scene={scene} />
      <Sequence {...w('p3-01', 'p3-04')} name="3-A">
        <Shot3A a={toShot(A, w('p3-01', 'p3-04').from)} />
      </Sequence>
      <Sequence {...w('p3-05', 'p3-06')} name="3-B">
        <Shot3B a={toShot(A, w('p3-05', 'p3-06').from)} />
      </Sequence>
      <Sequence {...w('p3-07', 'p3-08')} name="3-C">
        <Shot3C a={toShot(A, w('p3-07', 'p3-08').from)} />
      </Sequence>
      <Sequence {...w('p3-09', 'p3-12')} name="3-D">
        <Shot3D a={toShot(A, w('p3-09', 'p3-12').from)} />
      </Sequence>
      <Sequence {...w('p3-13', 'p3-15')} name="3-E">
        <Shot3E a={toShot(A, w('p3-13', 'p3-15').from)} />
      </Sequence>
    </AbsoluteFill>
  );
};

// ── 3-A 菱形近景：两个版本 ───────────────────────────────────────────────

/** 比回路图里的判停菱形大得多，里面装得下两行判断。 */
const BIG = {x: 600, y: 520, rw: 330, rh: 300};
const BIG_PATH = `M${BIG.x} ${BIG.y - BIG.rh}L${BIG.x + BIG.rw} ${BIG.y}L${BIG.x} ${BIG.y + BIG.rh}L${BIG.x - BIG.rw} ${BIG.y}Z`;
/** 两张回答卡在菱形右侧上下排：上是第一轮（带工具调用），下是第二轮（只有文字）。 */
const CARD_A: Box = {x: 1130, y: 150, w: 560, h: 230};
const CARD_B: Box = {x: 1130, y: 560, w: 560, h: 230};

/** 菱形里的一行判断：版本名、判断依据、接口名。hot 大于零时文字换成强调色并发光。 */
const Rule: React.FC<{dy: number; tag: string; text: string; sub: string; hot: number; color: string; k: number}> = ({dy, tag, text, sub, hot, color, k}) => (
  <div style={{position: 'absolute', left: BIG.x, top: BIG.y + dy, transform: `translate(-50%, -50%) scale(${0.8 + 0.2 * k})`, opacity: k, textAlign: 'center', whiteSpace: 'nowrap'}}>
    <div style={{fontFamily: theme.mono, fontSize: 24, lineHeight: 1.2, color: theme.dim}}>{tag}</div>
    <div
      style={{
        fontFamily: theme.sans,
        fontSize: 48,
        fontWeight: 700,
        lineHeight: 1.3,
        color: hot > 0.5 ? color : theme.text,
        textShadow: hot > 0 ? `0 0 ${22 * hot}px ${color}` : undefined,
      }}
    >
      {text}
    </div>
    <div style={{fontFamily: theme.mono, fontSize: 26, lineHeight: 1.2, color}}>{sub}</div>
  </div>
);

/** 回答卡下面的去向标签：转还是退出。 */
const Pill: React.FC<{x: number; y: number; color: string; glow: number; k: {opacity: number; transform: string}; children: React.ReactNode}> = ({x, y, color, glow, k, children}) => (
  <div style={{position: 'absolute', left: x, top: y, opacity: k.opacity, transform: k.transform, filter: glow > 0 ? `drop-shadow(0 0 ${14 * glow}px ${color})` : undefined}}>
    <Tag x={0} y={0} framed sans size={26} color={color}>
      {children}
    </Tag>
  </div>
);

const Shot3A: React.FC<{a: Anchors}> = ({a}) => {
  const frame = useCurrentFrame();
  const t = useL();
  const tTwo = a.word('p3-01', {zh: '两个版本', en: 'two versions'});
  const tWeb = a.word('p3-02', {zh: '网站上那版', en: 'website version'});
  const tMark = a.word('p3-02', {zh: '收尾标记', en: 'stop marker'});
  const tEnd = a.word('p3-02', {zh: '附在末尾', en: 'at the end'});
  const tTool = a.word('p3-03', {zh: '要用工具', en: 'use a tool'});
  const tDone = a.word('p3-03', {zh: '就退出', en: 'makes it exit'});
  const tNew = a.word('p3-04', {zh: '新版', en: 'newer version'});
  const tCall = a.word('p3-04', {zh: '有调用', en: 'a call'});
  const tStop = a.word('p3-04', {zh: '没有就停', en: 'no call means stop'});

  const push = usePushIn(0, {scale: 0.04});
  const dia = useDraw(0, DUR.f5);
  const rules = useStagger(2, {at: tTwo - 36, dur: DUR.f4, stride: 10});
  const hotA = e(frame, tWeb, 10) * (1 - e(frame, tNew, 10));
  const hotB = e(frame, tNew, 10);
  const glowA = useImpulse({at: tWeb, dur: DUR.f6});
  const glowB = useImpulse({at: tNew, dur: DUR.f6});
  const cardB = useEnter('rise', {at: tMark - 16, springPreset: 'settle', dist: 60});
  const markB = useImpulse({at: tEnd - 6, dur: DUR.f6});
  const cardA = useEnter('fall', {at: a.at('p3-03') - 6, springPreset: 'settle', dist: 60});
  const markA = useImpulse({at: tTool, dur: DUR.f6});
  const turnA = useEnter('pop', {at: tTool + 6, springPreset: 'settle'});
  const outB = useEnter('pop', {at: tDone + 4, springPreset: 'settle'});
  const blockA = useImpulse({at: tCall, dur: DUR.f6});
  const turnA2 = useImpulse({at: tCall + 8, dur: DUR.f6});
  const stopB = useImpulse({at: tStop, dur: DUR.f6});
  // p3-04 起改看内容：两张卡上的收尾标记退到次要。
  const markerDim = 1 - 0.65 * e(frame, tNew, 10);
  const hasMarkB = frame >= tEnd - 8;

  return (
    <AbsoluteFill>
      <div style={layer({transform: push})}>
        <Canvas>
          <Edge d={BIG_PATH} draw={dia} width={6} glow={Math.max(glowA, glowB) * 0.7} />
        </Canvas>
        <Rule dy={-94} tag={t({zh: '网站版', en: 'website'})} text={t({zh: '看收尾标记', en: 'the stop marker'})} sub="stop_reason" hot={hotA} color={theme.ok} k={rules[0]} />
        <Rule dy={94} tag={t({zh: '仓库新版', en: 'repo, newer'})} text={t({zh: '看内容', en: 'the content'})} sub="tool_use" hot={hotB} color={theme.result} k={rules[1]} />
        <div style={layer(cardA)}>
          <AnswerCard b={CARD_A} kind="tool" marker="tool_use" markerGlow={Math.max(markA, blockA * 0.5)} markerOpacity={markerDim} blockGlow={blockA} />
        </div>
        <div style={layer(cardB)}>
          <AnswerCard b={CARD_B} kind="plain" marker={hasMarkB ? 'end_turn' : null} markerOpacity={markerDim} markerGlow={Math.max(markB, stopB)} />
        </div>
        <Pill x={CARD_A.x + 16} y={CARD_A.y + CARD_A.h + 16} color={theme.loop} glow={Math.max(turnA2, turnA.opacity > 0 ? 0.5 : 0)} k={turnA}>
          <L zh="转 · 接着跑" en="turn · keep going" />
        </Pill>
        <Pill x={CARD_B.x + 16} y={CARD_B.y + CARD_B.h + 16} color={theme.ok} glow={Math.max(outB.opacity > 0 ? 0.5 : 0, stopB)} k={outB}>
          {frame >= tStop - 10 ? <L zh="停" en="stop" /> : <L zh="退出" en="exit" />}
        </Pill>
      </div>
    </AbsoluteFill>
  );
};

// ── 3-B 流式特写 ────────────────────────────────────────────────────────

/** 回答卡的自然尺寸和放大倍数：放大后横跨画面中间，字够大。 */
const STREAM_BOX: Box = {x: 660, y: 330, w: 600, h: 230};
const STREAM_C = {x: 960, y: 445};
const STREAM_K = 1.6;
/** 进度条：卡片下沿正下方，跟着出字走，右端是最后才到的收尾标记。 */
const BAR = {x: 560, y: 706, w: 800, h: 12};

const Shot3B: React.FC<{a: Anchors}> = ({a}) => {
  const frame = useCurrentFrame();
  const t = useL();
  const plain = t({zh: '找到 3 个 Python 文件', en: 'Found 3 Python files'});
  const tBit = a.word('p3-06', {zh: '一个字一个字', en: 'one piece at a time'});
  const tClear = a.at('p3-06') + 2;
  const tEnd = a.land('p3-06', 0.9);
  const tType = tBit - 8;
  const typedP = useProgress(tType, Math.max(12, tEnd - tType), 'linear');
  // p3-05 整句在；p3-06 起句先快速删空，再一个字一个字传回来。
  const typed = frame < tClear ? 1 : frame < tClear + 8 ? 1 - e(frame, tClear, 8, 'linear') : typedP;
  const tMark = tEnd + 2;
  const markIn = useEnter('pop', {at: tMark, springPreset: 'settle'});
  const markGlow = useImpulse({at: tMark, dur: DUR.f6});
  const breathe = useBreathe({period: 90, amp: 0.35, base: 0.6});
  const card = useEnter('rise', {at: 0, springPreset: 'settle', dist: 50});
  const zoom = e(frame, a.at('p3-06'), 24, 'decelerate');
  const callout = 1 - e(frame, a.at('p3-06'), 8);
  const streaming = frame >= tClear;
  const markerGlow = streaming ? markGlow : breathe;

  return (
    <AbsoluteFill>
      <div style={layer({opacity: card.opacity, transform: card.transform})}>
        <div style={layer({transform: `scale(${STREAM_K + 0.1 * zoom})`, transformOrigin: `${STREAM_C.x}px ${STREAM_C.y}px`})}>
          <AnswerCard
            b={STREAM_BOX}
            kind="plain"
            typed={typed}
            stream
            marker={streaming ? (frame >= tMark ? 'end_turn' : null) : 'end_turn'}
            markerOpacity={streaming ? markIn.opacity : 1}
            markerGlow={markerGlow}
          />
        </div>
      </div>
      <div style={{position: 'absolute', left: BAR.x, top: BAR.y, width: BAR.w, height: BAR.h, borderRadius: 6, background: theme.panelBorder, opacity: card.opacity}} />
      <div
        style={{
          position: 'absolute',
          left: BAR.x,
          top: BAR.y,
          width: BAR.w * typed,
          height: BAR.h,
          borderRadius: 6,
          background: theme.model,
          opacity: card.opacity * (streaming ? 1 : 0),
        }}
      />
      <div style={{position: 'absolute', left: BAR.x + BAR.w + 20, top: BAR.y - 14, opacity: markIn.opacity}}>
        <Tag x={0} y={0} framed size={22} color={theme.ok}>
          end_turn
        </Tag>
      </div>
      {/* p3-05 的问句落在标记上：一条引线把名字指给它 */}
      <div style={{position: 'absolute', inset: 0, opacity: callout}}>
        <Canvas>
          <Edge d="M1424 582H1560" color={theme.ok} width={3} />
        </Canvas>
        <div style={{position: 'absolute', left: 1576, top: 556}}>
          <Tag x={0} y={0} framed sans size={30} color={theme.ok}>
            <L zh="收尾标记" en="stop marker" />
          </Tag>
        </div>
      </div>
    </AbsoluteFill>
  );
};

// ── 3-C 核查卡 ──────────────────────────────────────────────────────────

const Shot3C: React.FC<{a: Anchors}> = ({a}) => {
  const frame = useCurrentFrame();
  const card = useEnter('slideR', {at: 0, springPreset: 'settle', dist: 80});
  const tFound = a.word('p3-08', {zh: '结论是', en: 'found'});
  const tStream = a.word('p3-08', {zh: '流式', en: 'in a stream'});
  const tMay = a.word('p3-08', {zh: '可能', en: 'may'});
  const tLate = a.word('p3-08', {zh: '晚到', en: 'later'});
  const k1 = useProgress(a.at('p3-07') + 6, 30, 'linear');
  const k2 = useProgress(tFound, Math.max(12, tLate - tFound + 8), 'linear');
  const hot1 = useImpulse({at: tStream, dur: DUR.f6});
  const hot2 = useImpulse({at: tMay, dur: DUR.f6});
  const push = usePushIn(tFound, {scale: 0.03});

  return (
    <AbsoluteFill>
      <div style={layer({transform: push})}>
        <ReviewCard enter={card} k1={k1} k2={k2} hot1={hot1} hot2={hot2} />
      </div>
    </AbsoluteFill>
  );
};

// ── 3-D 左右两路 ────────────────────────────────────────────────────────

/** 两路的横轴中心。卡在上，两个去向在下：左「转 · 执行」，右「退出」。强调色只跟路走：左路青碧，右路警示红，另一条去向一律灰。 */
const LANE_X = [520, 1400];
const laneCard = (cx: number): Box => ({x: cx - 250, y: 170, w: 500, h: 230});
const pillGo = (cx: number): Box => ({x: cx - 300, y: 586, w: 260, h: 96});
const pillOut = (cx: number): Box => ({x: cx + 40, y: 586, w: 260, h: 96});
const toGo = (cx: number) => `M${cx} 404C${cx} 488 ${cx - 170} 498 ${cx - 170} 580`;
const toOut = (cx: number) => `M${cx} 404C${cx} 488 ${cx + 170} 498 ${cx + 170} 580`;

/** 工具调用块：回答卡里那一块的同一副样子，3-D 里它要能单独落地、抖动、掉出去。 */
const Block: React.FC<{x: number; y: number; opacity?: number; glow?: number; transform?: string}> = ({x, y, opacity = 1, glow = 0, transform}) => (
  <div
    style={{
      position: 'absolute',
      left: x,
      top: y,
      opacity,
      transform,
      transformOrigin: '50% 50%',
      border: `2px solid ${theme.result}`,
      background: `${theme.result}22`,
      borderRadius: 10,
      padding: '8px 14px',
      fontFamily: theme.mono,
      fontSize: 24,
      lineHeight: 1.35,
      color: theme.text,
      whiteSpace: 'nowrap',
      boxShadow: glow > 0 ? `0 0 ${26 * glow}px ${theme.result}` : undefined,
    }}
  >
    <div style={{color: theme.result, fontSize: 21}}>tool_use</div>
    <div>
      <span style={{color: theme.result}}>$ </span>
      {CMD}
    </div>
  </div>
);

const Shot3D: React.FC<{a: Anchors}> = ({a}) => {
  const frame = useCurrentFrame();
  const tCall = a.word('p3-09', {zh: '工具调用', en: 'the call'});
  const tMark = a.word('p3-09', {zh: '标记', en: 'marker'});
  const tOnly = a.word('p3-10', {zh: '只看标记', en: 'Watching only the marker'});
  const tExit = a.word('p3-10', {zh: '退出', en: 'exits'});
  const tDrop = a.word('p3-10', {zh: '丢掉', en: 'dropped'});
  const tSee = a.word('p3-11', {zh: '看内容', en: 'Watching the content'});
  const tFind = a.word('p3-11', {zh: '发现调用', en: 'spots the call'});
  const tRun = a.word('p3-11', {zh: '照常执行', en: 'runs it'});
  const tWeb = a.at('p3-12') + 4;

  const cards = useStagger(2, {at: 4, dur: DUR.f5, stride: 6});
  const blockIn = e(frame, tCall - 10, DUR.f4);
  const markerIn = e(frame, tMark - 6, DUR.f4);
  // 讲哪一路，哪一路亮，另一路压暗；p3-12 两路一起回到原样。
  const both = e(frame, tWeb, 10);
  const focusR = e(frame, tOnly, 10) * (1 - e(frame, tSee, 10));
  const focusL = e(frame, tSee, 10);
  const dimOf = (right: boolean) => {
    const d = right ? 1 - 0.65 * focusL : 1 - 0.65 * focusR;
    return d + (1 - d) * both;
  };
  const exitOn = e(frame, tExit - 4, 10);
  const exitGlow = useImpulse({at: tExit, dur: DUR.f6});
  const kOut = e(frame, tExit, 18, 'decelerate');
  const shake = useShake({at: tDrop, dur: 14, decay: true, amp: 9});
  const fall = e(frame, tDrop + 12, 30, 'accelerate');
  const blockOn = e(frame, tFind - 4, 10);
  const findGlow = useImpulse({at: tFind, dur: DUR.f6});
  const runOn = e(frame, tRun - 4, 10);
  const runGlow = useImpulse({at: tRun, dur: DUR.f6});
  const kGo = e(frame, tRun, 18, 'decelerate');
  const note = useEnter('rise', {at: tWeb, springPreset: 'settle', dist: 20});

  const lane = (cx: number, i: number) => {
    const right = i === 1;
    const card = laneCard(cx);
    const accent = right ? theme.danger : theme.result;
    const k = right ? kOut : kGo;
    const p = k > 0 && k < 1 ? along(right ? toOut(cx) : toGo(cx), k) : null;
    const dropped = right && frame >= tDrop;
    const fallOut = e(frame, tDrop + 32, 10);
    return (
      <div key={cx} style={{position: 'absolute', inset: 0, opacity: dimOf(right)}}>
        <div style={{position: 'absolute', left: cx, top: 84, transform: 'translateX(-50%)'}}>
          <Tag x={0} y={0} framed sans size={30} color={accent}>
            {right ? <L zh="只看标记" en="marker only" /> : <L zh="看内容" en="content only" />}
          </Tag>
        </div>
        <div style={layer({opacity: cards[i], transform: `translateY(${-40 * (1 - cards[i])}px)`})}>
          <AnswerCard b={card} kind="tool" block={false} marker={markerIn > 0.5 ? 'end_turn' : null} markerOpacity={markerIn} markerGlow={right ? exitGlow * 0.6 : 0} />
        </div>
        {dropped ? (
          <Block x={card.x + 20 + shake} y={card.y + 48} opacity={1 - fallOut} transform={`translateY(${520 * fall}px) rotate(${14 * fall}deg)`} />
        ) : (
          <Block x={card.x + 20} y={card.y + 48} opacity={blockIn * cards[i]} glow={right ? 0 : findGlow} transform={`scale(${0.7 + 0.3 * blockIn + (right ? 0 : 0.06 * blockOn)})`} />
        )}
        <Canvas>
          <Edge d={toGo(cx)} color={right ? theme.dim : theme.result} opacity={right ? 0.4 : 0.5 + 0.5 * runOn} glow={right ? 0 : runGlow * 0.6} />
          <Arrow x={cx - 170} y={584} rot={90} color={right ? theme.dim : theme.result} opacity={right ? 0.4 : 0.5 + 0.5 * runOn} />
          <Edge d={toOut(cx)} color={right ? theme.danger : theme.dim} opacity={right ? 0.5 + 0.5 * exitOn : 0.4} glow={right ? exitGlow * 0.6 : 0} />
          <Arrow x={cx + 170} y={584} rot={90} color={right ? theme.danger : theme.dim} opacity={right ? 0.5 + 0.5 * exitOn : 0.4} />
        </Canvas>
        <Node b={pillGo(cx)} accent={right ? theme.panelBorder : theme.result} glow={right ? 0 : runGlow} opacity={right ? 0.7 : 0.7 + 0.3 * runOn} fontSize={28}>
          <L zh="转 · 执行" en="turn · run it" />
        </Node>
        <Node b={pillOut(cx)} accent={right ? theme.danger : theme.panelBorder} glow={right ? exitGlow : 0} opacity={right ? 0.55 + 0.45 * exitOn : 0.7} fontSize={28}>
          <L zh="退出" en="exit" />
        </Node>
        {p ? <Dot x={p.x} y={p.y} color={right ? theme.danger : theme.result} /> : null}
      </div>
    );
  };

  return (
    <AbsoluteFill>
      {LANE_X.map(lane)}
      <div style={{position: 'absolute', left: 960, top: 812, opacity: note.opacity, transform: `translateX(-50%) translateY(${20 * (1 - note.opacity)}px)`}}>
        <Tag x={0} y={0} framed sans size={26} color={theme.dim}>
          <L zh="网站版：不是流式的" en="website code: not streamed" />
        </Tag>
      </div>
    </AbsoluteFill>
  );
};

// ── 3-E 两条计数道 ──────────────────────────────────────────────────────

/** 十格一轮：从左往右是剧本的第 1 到第 10 轮，右端是计数。 */
const CELL0 = 470;
const PITCH = 104;
const CELL_W = 96;
const TRACK_Y = [232, 500];
const RUN_Y = [322, 590];
const NUM_X = 1590;

const Cell: React.FC<{x: number; y: number; h: number; color: string; fill: number; lost?: number; glow?: number; cross?: boolean; base?: number}> = ({x, y, h, color, fill, lost = 0, glow = 0, cross = false, base = 0.35}) => (
  <div
    style={{
      position: 'absolute',
      left: x,
      top: y,
      width: CELL_W,
      height: h,
      borderRadius: 10,
      border: `2px solid ${color}`,
      opacity: base + (1 - base) * fill - 0.55 * lost,
      background: alpha(color, 0.24 * fill * (1 - lost)),
      boxShadow: glow > 0 ? `0 0 ${22 * glow}px ${color}` : undefined,
      display: 'flex',
      alignItems: 'center',
      justifyContent: 'center',
      fontFamily: theme.mono,
      fontSize: 24,
      lineHeight: 1,
      color,
    }}
  >
    {cross ? '✕' : null}
  </div>
);

const Num: React.FC<{x: number; y: number; color: string; glow?: number; children: React.ReactNode}> = ({x, y, color, glow = 0, children}) => (
  <div style={{position: 'absolute', left: x, top: y, fontFamily: theme.mono, fontSize: 64, fontWeight: 700, lineHeight: 1, color, textShadow: glow > 0 ? `0 0 ${26 * glow}px ${color}` : undefined}}>{children}</div>
);

const Shot3E: React.FC<{a: Anchors}> = ({a}) => {
  const frame = useCurrentFrame();
  const tTry = a.word('p3-13', {zh: '都试了', en: 'tried both'});
  const tScript = a.word('p3-13', {zh: '剧本', en: 'script'});
  const tStop = a.word('p3-14', {zh: '第八轮', en: 'eight turns'});
  const tStopped = a.word('p3-14', {zh: '停了', en: 'stopped'});
  const tTwo = a.word('p3-15', {zh: '两次', en: 'Two'});
  const tNever = a.word('p3-15', {zh: '没执行', en: 'never happened'});

  const cells = useStagger(10, {at: tTry - 6, dur: DUR.f4, stride: 3});
  const lost = e(frame, tStop, 10);
  const stopGlow = useImpulse({at: tStopped, dur: DUR.f6});
  const stopTag = useEnter('pop', {at: tStopped - 4, springPreset: 'settle'});
  const script = useEnter('fade', {at: tScript - 8, dur: DUR.f4});
  const ruler = e(frame, tTry - 14, 18, 'decelerate');
  const runsIn = e(frame, a.at('p3-15') + 2, 10);
  const missGlow = useImpulse({at: tNever, dur: DUR.f6});
  const cTop = useCount({to: 10, at: tTry - 6, dur: 42});
  const cBot = useCount({to: 10, at: tTry - 6, dur: 42});
  const cBack = useCount({from: 10, to: 8, at: tStop + 4, dur: 10});
  const rTop = useCount({to: 7, at: a.at('p3-15') + 4, dur: 30});
  const rBot = useCount({to: 5, at: a.at('p3-15') + 4, dur: 24});
  const botNow = frame < tStop + 4 ? cBot : cBack;
  // 该执行而没执行的两次：只看标记那一道停在第 8 轮，第 6、7 次没轮到。
  const missed = e(frame, tTwo, 10);

  const track = (i: number) => {
    const color = i === 0 ? theme.result : theme.danger;
    const y = TRACK_Y[i];
    return (
      <div key={i}>
        <div style={{position: 'absolute', left: 120, top: y + 12, fontFamily: theme.sans, fontSize: 36, fontWeight: 700, lineHeight: 1.1, color, whiteSpace: 'nowrap'}}>
          {i === 0 ? <L zh="只看内容" en="content only" /> : <L zh="只看标记" en="marker only" />}
        </div>
        {cells.map((k, n) => (
          <Cell
            key={n}
            x={CELL0 + n * PITCH}
            y={y}
            h={64}
            color={color}
            fill={k}
            lost={i === 1 && n >= 8 ? lost : 0}
            glow={i === 1 && n === 7 ? stopGlow : 0}
          />
        ))}
        <Num x={NUM_X} y={y - 4} color={color} glow={i === 1 ? stopGlow : 0}>
          {i === 0 ? Math.round(cTop) : Math.round(botNow)}
        </Num>
        <div style={{position: 'absolute', left: 120, top: RUN_Y[i] + 4, fontFamily: theme.mono, fontSize: 22, lineHeight: 1.3, color: theme.dim, opacity: runsIn}}>
          <L zh="已执行" en="executed" />
        </div>
        {Array.from({length: 10}, (_, n) => {
          const done = i === 0 ? n < 7 : n < 5;
          const gap = i === 1 && n >= 5 && n <= 6;
          return (
            <div key={n} style={{position: 'absolute', inset: 0, opacity: runsIn * (done || gap ? 1 : 0.5)}}>
              <Cell x={CELL0 + n * PITCH} y={RUN_Y[i]} h={34} color={gap ? theme.danger : color} fill={done ? 1 : 0} cross={gap} base={gap ? 0.9 : 0.35} glow={gap ? missed * 0.8 + missGlow : 0} />
            </div>
          );
        })}
        <div style={{position: 'absolute', inset: 0, opacity: runsIn}}>
          <Num x={NUM_X} y={RUN_Y[i] - 16} color={color}>
            {i === 0 ? Math.round(rTop) : Math.round(rBot)}
          </Num>
        </div>
      </div>
    );
  };

  return (
    <AbsoluteFill>
      {/* 标尺：十格就是剧本的十轮 */}
      <div style={{position: 'absolute', left: CELL0, top: 196, width: (10 * PITCH - 8) * ruler, height: 2, background: theme.panelBorder}} />
      {Array.from({length: 10}, (_, n) => (
        <div key={n} style={{position: 'absolute', left: CELL0 + n * PITCH + CELL_W / 2, top: 188, width: 2, height: 18, background: theme.panelBorder, opacity: ruler}} />
      ))}
      <div style={{position: 'absolute', left: NUM_X, top: 164, opacity: ruler}}>
        <Tag x={0} y={0} sans size={24} color={theme.dim}>
          <L zh="剧本 · 10 轮" en="script · 10 turns" />
        </Tag>
      </div>
      <div style={{position: 'absolute', left: 960, top: 84, transform: `translateX(-50%) scale(${0.85 + 0.15 * script.opacity})`, opacity: script.opacity}}>
        <Tag x={0} y={0} framed sans size={28} color={theme.loop}>
          <L zh="模型：写好的剧本" en="model: a written script" />
        </Tag>
      </div>
      {track(0)}
      {track(1)}
      <div style={{position: 'absolute', left: CELL0 + 7 * PITCH + CELL_W / 2, top: TRACK_Y[1] - 56, transform: `translateX(-50%) scale(${0.8 + 0.2 * stopTag.opacity})`, opacity: stopTag.opacity}}>
        <Tag x={0} y={0} framed sans size={26} color={theme.danger}>
          <L zh="停在第 8 轮" en="stops at turn 8" />
        </Tag>
      </div>
    </AbsoluteFill>
  );
};
