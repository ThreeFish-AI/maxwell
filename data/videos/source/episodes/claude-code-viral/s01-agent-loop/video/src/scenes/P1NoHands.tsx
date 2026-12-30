import React from 'react';
import {AbsoluteFill, Sequence, useCurrentFrame} from 'remotion';
import {toShot, useAnchors} from '../components/anchors';
import type {Anchors} from '../components/anchors';
import {
  along,
  Canvas,
  Caret,
  CMD,
  CmdCard,
  e,
  Edge,
  FILES,
  Dot,
  Figure,
  HANDOFF,
  lerp,
  lx,
  Node,
  Opening,
  Packet,
  PROMPT,
  pulse,
  rrect,
  rrectBottom,
  rrectTop,
  Tag,
  Win,
} from '../components/stage';
import {ChapterRule} from '../components/ChapterRule';
import {SubtitleRule} from '../components/SubtitleRule';
import {theme} from '../design/theme';
import {L, useL} from '../i18n';
import {DUR, useCount, useDim, useDraw, useEnter, useImpulse, useProgress, usePushIn, useSpring, useStagger} from '../motion';
import {beatWindow} from '../timing';
import type {SceneRange} from '../types';

type Pt = {x: number; y: number};
const pt = (x: number, y: number): Pt => ({x, y});

// ── 1-A 近景 ──
const MODEL_A = {x: 520, y: 300, w: 560, h: 250};
const TERM_A = {x: 1440, y: 320, w: 380, h: 280};
const CARD_A = pt(800, 520);
const CARD_B = pt(1160, 600);

// ── 1-B 中景：模型在左，终端在右，人形在中间来回 ──
const MODEL_B = HANDOFF.model;
const TERM_B = HANDOFF.term;
const XL = 790;
const XR = 1140;
const FY = 850;
const MODEL_OUT = pt(600, 470);
const TERM_IN = pt(1340, 470);
const HAND_Y = 680;

// ── 1-C 近景 ──
/** 模型框吐出来的三行文字：一句回复、一个工具调用、一条命令。 */
const CHIPS = ["I'll list the files", 'tool_use', CMD];
const BIG = {x: 560, y: 250, w: 800, h: 330};
const RING_B = HANDOFF.ring;

type Trip = {
  /** 从框里出来的帧 */
  emit: number;
  /** 上车起走的帧 */
  go: number;
  /** 放进框的帧 */
  drop: number;
  from: Pt;
  to: Pt;
  /** 1 往终端去，-1 往模型去 */
  dir: 1 | -1;
  kind: 'cmd' | 'result';
};

const handAt = (x: number, dir: number): Pt => ({x: x + 70 * dir, y: HAND_Y});
/** 手里东西的中心：从手往外伸，不挡住人形的头。 */
const holdAt = (x: number, dir: number, reach: number): Pt => ({x: x + (70 + reach) * dir, y: HAND_Y});

/** 被搬运的东西在这一帧的位置：框 → 手 → 跟着人形走 → 框。 */
const carried = (f: number, tr: Trip, fx: number): Pt => {
  const reach = tr.kind === 'cmd' ? 180 : 150;
  let p = lerp(tr.from, holdAt(tr.dir === 1 ? XL : XR, tr.dir, reach), e(f, tr.emit, Math.max(2, tr.go - tr.emit - 6)));
  if (f >= tr.go) {
    p = holdAt(fx, tr.dir, reach);
  }
  if (f >= tr.drop) {
    p = lerp(holdAt(tr.dir === 1 ? XR : XL, tr.dir, reach), tr.to, e(f, tr.drop, 6));
  }
  return p;
};

/** P1 模型没有手：放下开头的回路，摆出「模型会自己动手」的直觉再纠正；没人接手时人形当中间人来回搬运；最后两条路合拢成一个环。 */
export const P1NoHands: React.FC<{scene: SceneRange}> = ({scene}) => {
  const w = (fromId: string, toId?: string) => beatWindow(scene.sentences, scene.from, fromId, toId);
  const A = useAnchors(scene);
  return (
    <AbsoluteFill>
      <SubtitleRule />
      <ChapterRule scene={scene} />
      <Sequence {...w('p1-01', 'p1-03')} name="1-A">
        <Shot1A a={toShot(A, w('p1-01', 'p1-03').from)} />
      </Sequence>
      <Sequence {...w('p1-04', 'p1-08')} name="1-B">
        <Shot1B a={toShot(A, w('p1-04', 'p1-08').from)} />
      </Sequence>
      <Sequence {...w('p1-09', 'p1-10')} name="1-C">
        <Shot1C a={toShot(A, w('p1-09', 'p1-10').from)} len={w('p1-09', 'p1-10').durationInFrames} />
      </Sequence>
    </AbsoluteFill>
  );
};

const Shot1A: React.FC<{a: Anchors}> = ({a}) => {
  const frame = useCurrentFrame();
  const tAssume = a.word('p1-01', {zh: '你可能会觉得', en: 'You might assume'});
  const tAct = a.word('p1-01', {zh: '会自己动手', en: 'acts on its own'});
  const tRight = a.word('p1-02', {zh: '一条正确的命令', en: 'a correct command'});
  const tText = a.word('p1-03', {zh: '只是文字', en: 'only text'});
  const tStops = a.word('p1-03', {zh: '写完就停了', en: 'writes it and stops'});
  const tNever = a.word('p1-03', {zh: '不会自己跑', en: 'never runs it'});

  // 开场的回路「先放一放」：拉远、淡出
  const retreat = usePushIn(8, {scale: -0.14, dur: 30});
  const retreatOut = useProgress(8, 30);
  const modelIn = useEnter('pop', {at: tAssume - 12, springPreset: 'snap'});
  const termIn = useEnter('slideR', {at: tAssume - 4, dist: 70});
  // 直觉：一条虚线箭头从模型直指终端
  const dashes = useStagger(6, {dur: DUR.f3, fit: {total: Math.max(8, tAct - tAssume - 6)}});
  const cardIn = useEnter('rise', {at: tRight - 16, springPreset: 'snap', dist: 60});
  const cardGlow = useImpulse({at: tRight, dur: DUR.f6});
  const drift = useProgress(tStops - 18, 34, 'decelerate');
  const arrowOut = useDim({at: tText, to: 0, dur: DUR.f4});
  const modelDim = useDim({at: tText, to: 0.5, dur: DUR.f4});
  const neverIn = useEnter('pop', {at: tNever, springPreset: 'snap'});

  const card = lerp(CARD_A, CARD_B, drift);
  const cardIsText = frame >= tText;
  return (
    <AbsoluteFill>
      {frame < 44 ? (
        <div style={{position: 'absolute', inset: 0, transform: retreat, transformOrigin: '960px 480px', opacity: 1 - retreatOut}}>
          <Opening prompt={PROMPT} ringOpacity={1} tagOpacity={1} />
        </div>
      ) : null}
      <Node b={MODEL_A} accent={theme.model} tag="LLM" opacity={modelDim} enter={modelIn} fontSize={44}>
        <L zh="模型" en="Model" />
      </Node>
      <Win b={TERM_A} title="terminal" enter={termIn}>
        <div style={{color: theme.dim}}>
          $ <Caret />
        </div>
      </Win>
      <div style={{position: 'absolute', inset: 0, opacity: arrowOut}}>
        {[0, 1, 2, 3, 4, 5].map((i) => (
          <div
            key={i}
            style={{position: 'absolute', left: 1090 + i * 56, top: 427, width: 30, height: 6, borderRadius: 3, background: theme.dim, opacity: dashes[Math.min(i, 4)]}}
          />
        ))}
        <div style={{position: 'absolute', left: 1402, top: 412, opacity: dashes[5], color: theme.dim}}>
          <svg width={40} height={36} viewBox="0 0 40 36">
            <polygon points="4,4 36,18 4,32" fill={theme.dim} />
          </svg>
        </div>
        <div
          style={{
            position: 'absolute',
            left: 1265,
            top: 318,
            transform: 'translateX(-50%)',
            fontFamily: theme.serif,
            fontSize: 120,
            lineHeight: 1,
            color: theme.dim,
            opacity: dashes[3],
          }}
        >
          ?
        </div>
      </div>
      <div style={{position: 'absolute', left: card.x, top: card.y, width: 0, height: 0, ...cardIn}}>
        <CmdCard
          x={0}
          y={0}
          glow={cardGlow}
          accent={cardIsText ? theme.panelBorder : theme.result}
          label={<L zh={cardIsText ? '只是文字' : '一条正确的命令'} en={cardIsText ? 'only text' : 'a correct command'} />}
        />
      </div>
      {/* 「不会自己跑」：卡片和终端之间打一个叉 */}
      <div style={{position: 'absolute', left: 1424, top: 600, opacity: neverIn.opacity, transform: neverIn.transform}}>
        <svg width={80} height={80} viewBox="-40 -40 80 80" style={{position: 'absolute', left: -40, top: -40, overflow: 'visible'}}>
          <path d="M-22 -22L22 22M22 -22L-22 22" stroke={theme.danger} strokeWidth={9} strokeLinecap="round" />
        </svg>
      </div>
    </AbsoluteFill>
  );
};

const Shot1B: React.FC<{a: Anchors}> = ({a}) => {
  const frame = useCurrentFrame();
  const tYou = a.word('p1-04', {zh: '跑命令的是你', en: 'you are the one'});
  const tRun = a.word('p1-05', {zh: '你得自己跑', en: 'run that command'});
  const tSee = a.word('p1-05', {zh: '看结果', en: 'watch the result'});
  const tPaste = a.word('p1-05', {zh: '贴回去', en: 'paste it back'});
  const tNext = a.word('p1-05', {zh: '再跑下一条', en: 'then run the next'});
  const tMid = a.at('p1-06');
  const tJudge = a.at('p1-07');
  const tAll = a.at('p1-08');
  const tEnd = a.at('p1-09');
  const tMid2 = Math.round((tMid + tJudge) / 2);

  const modelIn = useEnter('pop', {at: 2, springPreset: 'snap'});
  const termIn = useEnter('slideR', {at: 4, dist: 60});
  const figIn = useEnter('rise', {at: tYou - 14, dist: 60});
  const figPop = useSpring('settle', {at: tYou - 14});
  const files = useStagger(FILES.length, {at: tSee, dur: DUR.f3, stride: 6});
  const tripCount = useCount({from: 1, to: 3, at: tMid, dur: tJudge - tMid});
  const counterIn = useEnter('fade', {at: tMid - 4, dur: DUR.f4});
  const modelFocus = useImpulse({at: tJudge, dur: Math.max(12, tAll - tJudge)});
  const youFocus = useImpulse({at: tAll, dur: Math.max(21, tEnd - tAll - 6)});
  const figDim = useDim({at: tJudge, to: 0.45, dur: DUR.f4});
  const modelDim = useDim({at: tAll, to: 0.45, dur: DUR.f4});
  const midTag = useEnter('fade', {at: tMid - 4, dur: DUR.f4});
  const allTag = useEnter('fade', {at: tAll - 4, dur: DUR.f4});
  const judgeTag = useEnter('fade', {at: a.word('p1-07', {zh: '判断', en: 'decides'}), dur: DUR.f4});

  const trips: Trip[] = [
    {emit: tRun - 44, go: tRun - 34, drop: tRun, from: MODEL_OUT, to: TERM_IN, dir: 1, kind: 'cmd'},
    {emit: tPaste - 40, go: tPaste - 32, drop: tPaste, from: TERM_IN, to: MODEL_OUT, dir: -1, kind: 'result'},
    {emit: tNext - 36, go: tNext - 26, drop: tNext + 10, from: MODEL_OUT, to: TERM_IN, dir: 1, kind: 'cmd'},
    {emit: tMid - 2, go: tMid + 6, drop: tMid2, from: TERM_IN, to: MODEL_OUT, dir: -1, kind: 'result'},
    {emit: tMid2 + 8, go: tMid2 + 18, drop: tJudge + 2, from: MODEL_OUT, to: TERM_IN, dir: 1, kind: 'cmd'},
  ];
  // 人形的横坐标：先到左边等第一条命令，之后在两个框之间来回
  const figX = (f: number) => {
    let x = 960;
    x = lx(x, XL, e(f, tRun - 64, 20));
    x = lx(x, XR, e(f, tRun - 34, 30));
    x = lx(x, XL, e(f, tPaste - 32, 28));
    x = lx(x, XR, e(f, tNext - 26, 30));
    x = lx(x, XL, e(f, tMid + 6, Math.max(6, tMid2 - tMid - 6)));
    x = lx(x, XR, e(f, tMid2 + 18, Math.max(8, tJudge - tMid2 - 16)));
    return x;
  };
  const facing = (f: number) => (f >= tPaste - 32 && f < tNext - 26 ? -1 : f >= tMid + 6 && f < tMid2 + 18 ? -1 : 1);
  const fx = figX(frame);
  // p1-07 压暗人形，p1-08 再亮回来（useDim 只会往下压，回亮接一个缓动）
  const figOp = (1 - (1 - figDim) * (1 - e(frame, tAll, DUR.f4))) * figIn.opacity;
  const modelOp = 1 - (1 - modelDim) * (1 - e(frame, tEnd, DUR.f4));
  const termGlow = Math.max(pulse(frame, tRun, DUR.f6), pulse(frame, tNext + 10, DUR.f6), pulse(frame, tJudge + 2, DUR.f6));
  const modelGlow = Math.max(modelFocus, pulse(frame, tPaste + 6, DUR.f6), pulse(frame, tNext - 36, DUR.f6), pulse(frame, tMid2, DUR.f6));

  return (
    <AbsoluteFill>
      <Node b={MODEL_B} accent={theme.model} tag="LLM" opacity={modelOp} enter={modelIn} glow={modelGlow}>
        <L zh="模型" en="Model" />
      </Node>
      <div style={{position: 'absolute', left: 360, top: 298, opacity: judgeTag.opacity}}>
        <Tag x={0} y={0} anchor="center" framed color={theme.model} sans size={28}>
          <L zh="只管判断" en="only decides" />
        </Tag>
      </div>
      <Win b={TERM_B} title="terminal" fontSize={26} accent={termGlow > 0.2 ? theme.loop : theme.panelBorder} glow={termGlow * 0.4} enter={termIn}>
        <div style={{opacity: e(frame, tRun + 6, DUR.f2)}}>
          <span style={{color: theme.result}}>$ </span>
          {CMD}
        </div>
        {FILES.map((f, i) => (
          <div key={f} style={{opacity: files[i]}}>
            {f}
          </div>
        ))}
      </Win>
      {trips.map((tr, i) => {
        if (frame < tr.emit || frame > tr.drop + 6) {
          return null;
        }
        const p = carried(frame, tr, fx);
        return tr.kind === 'cmd' ? (
          <div key={i} style={{position: 'absolute', left: p.x, top: p.y, width: 0, height: 0, transform: 'scale(0.72)'}}>
            <CmdCard x={0} y={0} />
          </div>
        ) : (
          <Packet key={i} x={p.x} y={p.y} scale={0.9} />
        );
      })}
      <Canvas>
        <Figure x={fx} y={FY} scale={0.5 + 0.4 * figPop} opacity={figOp} color={youFocus > 0.05 ? theme.loop : theme.text} hand={handAt(fx, facing(frame))} arm={e(frame, tRun - 72, 10)} glow={youFocus} />
      </Canvas>
      {/* 人形头顶的名牌：你 → 中间人 → 跑命令 · 看结果 */}
      <div style={{position: 'absolute', left: fx, top: 578, opacity: e(frame, tYou - 6, 8) * (1 - midTag.opacity)}}>
        <Tag x={0} y={0} anchor="center" sans color={theme.text} size={32}>
          <L zh="你" en="you" />
        </Tag>
      </div>
      <div style={{position: 'absolute', left: fx, top: 578, opacity: midTag.opacity * (1 - allTag.opacity)}}>
        <Tag x={0} y={0} anchor="center" sans color={theme.text} size={32}>
          <L zh="中间人" en="the middleman" />
        </Tag>
      </div>
      <div style={{position: 'absolute', left: fx, top: 578, opacity: allTag.opacity}}>
        <Tag x={0} y={0} anchor="center" framed color={theme.loop} sans size={30}>
          <L zh="跑命令 · 看结果" en="runs · watches" />
        </Tag>
      </div>
      <div style={{position: 'absolute', left: fx, top: 508, opacity: counterIn.opacity * (1 - e(frame, tJudge - 4, DUR.f4))}}>
        <Tag x={0} y={0} anchor="center" framed color={theme.loop} size={28}>
          <L zh="来回" en="trips" /> ×{Math.round(tripCount)}
        </Tag>
      </div>
    </AbsoluteFill>
  );
};

const Shot1C: React.FC<{a: Anchors; len: number}> = ({a, len}) => {
  const frame = useCurrentFrame();
  const tNo = a.word('p1-09', {zh: '没有手', en: 'has no hands'});
  const tText = a.word('p1-09', {zh: '只会输出文字', en: 'It only outputs text'});
  const tLoop = a.at('p1-10');
  const tHand = a.word('p1-10', {zh: '交给程序', en: 'a program took over'});
  const tRepeat = a.word('p1-10', {zh: '循环着做', en: 'kept repeating'});

  const sleeveIn = useEnter('pop', {at: tNo - 6, springPreset: 'snap'});
  const chips = useStagger(CHIPS.length, {at: tText - 8, dur: DUR.f4, stride: 14});
  const back = useProgress(tLoop, DUR.f5);
  const handFade = useProgress(tHand, 20);
  // 两条路：顶上模型 → 终端，底下终端 → 模型，合起来是一个环
  const top = useDraw(tHand, 40);
  const bottom = useDraw(tHand + 36, 40);
  const lap = useProgress(tRepeat - 4, Math.max(20, len - tRepeat - 24));
  const progIn = useEnter('fade', {at: tHand, dur: DUR.f4});

  const dp = along(rrect(RING_B, 80), lap);
  return (
    <AbsoluteFill>
      {/* 近景：模型框下半是两截空袖口，框口只往外吐文字 */}
      <div style={{position: 'absolute', inset: 0, opacity: 1 - back}}>
        <Node b={BIG} accent={theme.model} tag="LLM" fontSize={64} justify="start">
          <L zh="模型" en="Model" />
        </Node>
        {[690, 1152].map((x, i) => (
          <div
            key={x}
            style={{
              position: 'absolute',
              left: x,
              top: 566,
              width: 80,
              height: 164,
              borderRadius: 40,
              background: theme.model,
              transform: `rotate(${i === 0 ? 16 : -16}deg)`,
              transformOrigin: '50% 14px',
              opacity: sleeveIn.opacity,
            }}
          >
            <div style={{position: 'absolute', left: 10, bottom: 5, width: 60, height: 30, borderRadius: '50%', background: theme.bg}} />
          </div>
        ))}
        <div style={{position: 'absolute', left: 1326, top: 524, opacity: e(frame, tNo - 2, 8)}}>
          <Tag x={0} y={0} anchor="right" framed color={theme.model} sans size={30}>
            <L zh="没有手" en="no hands" />
          </Tag>
        </div>
        {/* 框口吐出的三行文字竖着排，一行接一行 */}
        {CHIPS.map((c, i) => (
          <div
            key={c}
            style={{
              position: 'absolute',
              left: 960,
              top: 598 + i * 46,
              transform: `translateX(-50%) translateY(${12 * (1 - chips[i])}px)`,
              opacity: chips[i],
              padding: '2px 16px',
              borderRadius: 10,
              background: theme.panel,
              color: theme.model,
              fontFamily: theme.mono,
              fontSize: 26,
              lineHeight: 1.3,
              whiteSpace: 'nowrap',
            }}
          >
            {c}
          </div>
        ))}
      </div>
      {/* 回到中景：两条路合拢成一个环，人形退场，一枚数据点绕环一圈 */}
      <div style={{position: 'absolute', inset: 0, opacity: back}}>
        <Node b={MODEL_B} accent={theme.model} tag="LLM">
          <L zh="模型" en="Model" />
        </Node>
        <Win b={TERM_B} title="terminal" fontSize={26}>
          <div>
            <span style={{color: theme.result}}>$ </span>
            {CMD}
          </div>
          {FILES.map((f) => (
            <div key={f}>{f}</div>
          ))}
        </Win>
        <div style={{position: 'absolute', inset: 0, opacity: 1 - handFade}}>
          <svg width={1920} height={1080} viewBox="0 0 1920 1080" style={{position: 'absolute', left: 0, top: 0, overflow: 'visible'}}>
            <Figure x={960} y={FY} scale={0.9} />
          </svg>
        </div>
        <Canvas>
          <Edge d={rrectTop(RING_B, 80)} draw={top} width={8} />
          <Edge d={rrectBottom(RING_B, 80)} draw={bottom} width={8} />
        </Canvas>
        <div style={{position: 'absolute', left: 960, top: 262, opacity: progIn.opacity}}>
          <Tag x={0} y={0} anchor="center" framed color={theme.loop} sans size={30}>
            <L zh="程序" en="program" />
          </Tag>
        </div>
        {lap > 0 && lap < 1 ? <Dot x={dp.x} y={dp.y} /> : null}
      </div>
    </AbsoluteFill>
  );
};
