import React from 'react';
import {AbsoluteFill, Sequence, useCurrentFrame} from 'remotion';
import {toShot, useAnchors} from '../components/anchors';
import type {Anchors} from '../components/anchors';
import {
  along,
  AnswerCard,
  Arrow,
  Canvas,
  CARD1,
  CARD1_C,
  CMD,
  CodePanel,
  Conv,
  Diamond,
  diaDown,
  diaRight,
  diaTop,
  Dot,
  dotOn,
  e,
  Edge,
  EDGE,
  Exec,
  Exit,
  FILES,
  HANDOFF,
  layer,
  LOOP,
  lx,
  MSG,
  Model,
  Node,
  Packet,
  Plaque,
  rrect,
  SIG,
  Signals,
  Tag,
  Win,
  type Box,
  type Msg,
} from '../components/stage';
import {ChapterRule} from '../components/ChapterRule';
import {SubtitleRule} from '../components/SubtitleRule';
import {theme} from '../design/theme';
import {L, useL} from '../i18n';
import {
  DUR,
  useBreathe,
  useDim,
  useDraw,
  useEnter,
  useFlowDash,
  useImpulse,
  useProgress,
  usePushIn,
  useSpring,
  useStagger,
} from '../motion';
import {beatWindow} from '../timing';
import type {SceneRange} from '../types';

/** 循环括号、模型括号和代码卡的位置（只在 P2 用）。 */
const LOOP_BR = {x: 290, y: 700, w: 900, h: 190};
const MODEL_BR = {x: 740, y: 180, w: 440, h: 250};
const CODE_BOX: Box = {x: 1250, y: 170, w: 630, h: 368};
/** 教学循环的节选：每一行都是归档源码 code.py L85 起的原行（整体左移 4 格），省略处用「…」占位。 */
const CODE = [
  'while True:',
  '    response = client.messages.create(',
  '        …',
  '    )',
  '    …',
  '    if response.stop_reason != "tool_use":',
  '        return',
  '    …',
];

/** P2 循环与信号：环展开成回路图（全景），下钻到对话（近景），回全景把图搭完并走一遍，菱形近景讲两个信号，再全景走两轮，最后推到菱形上。 */
export const P2LoopSignals: React.FC<{scene: SceneRange}> = ({scene}) => {
  const w = (fromId: string, toId?: string) => beatWindow(scene.sentences, scene.from, fromId, toId);
  const A = useAnchors(scene);
  return (
    <AbsoluteFill>
      <SubtitleRule />
      <ChapterRule scene={scene} />
      <Sequence {...w('p2-01', 'p2-02')} name="2-A">
        <Shot2A a={toShot(A, w('p2-01', 'p2-02').from)} />
      </Sequence>
      <Sequence {...w('p2-03', 'p2-05')} name="2-B">
        <Shot2B a={toShot(A, w('p2-03', 'p2-05').from)} />
      </Sequence>
      <Sequence {...w('p2-06', 'p2-09')} name="2-C">
        <Shot2C a={toShot(A, w('p2-06', 'p2-09').from)} />
      </Sequence>
      <Sequence {...w('p2-10', 'p2-13')} name="2-D">
        <Shot2D a={toShot(A, w('p2-10', 'p2-13').from)} />
      </Sequence>
      <Sequence {...w('p2-14', 'p2-19')} name="2-E">
        <Shot2E a={toShot(A, w('p2-14', 'p2-19').from)} />
      </Sequence>
      <Sequence {...w('p2-20', 'p2-23')} name="2-F">
        <Shot2F a={toShot(A, w('p2-20', 'p2-23').from)} />
      </Sequence>
    </AbsoluteFill>
  );
};

const Shot2A: React.FC<{a: Anchors}> = ({a}) => {
  const tAgent = a.word('p2-01', {zh: '这就是', en: 'That is what'});
  const tLoop = a.word('p2-02', {zh: '一个循环', en: 'one loop'});
  const tSig = a.word('p2-02', {zh: '加两个信号', en: 'plus two signals'});
  const tTwo = a.word('p2-02', {zh: '两个信号', en: 'two signals'});

  // 环从 P1 的位置展开成回路图的外框，模型框滑到顶上，终端退场
  const morph = useProgress(0, 34, 'decelerate');
  const termOut = useProgress(0, 18);
  const convIn = useEnter('rise', {at: 14, springPreset: 'settle', dist: 40});
  const line = useDraw(26, DUR.f5);
  const agentTag = useEnter('pop', {at: tAgent, springPreset: 'snap'});
  const loopGlow = useImpulse({at: tLoop, dur: DUR.f6});
  const sigIn = useStagger(2, {at: tSig - 10, dur: DUR.f4, stride: 8});
  const sigFall = useEnter('fall', {at: tSig - 10, springPreset: 'settle', dist: 60});
  const sigFall2 = useEnter('fall', {at: tSig - 2, springPreset: 'settle', dist: 60});
  const sigGlow = useImpulse({at: tTwo, dur: DUR.f6});
  const whileIn = useEnter('fade', {at: tSig, dur: DUR.f4});

  const ring = {
    x: lx(HANDOFF.ring.x, LOOP.frame.x, morph),
    y: lx(HANDOFF.ring.y, LOOP.frame.y, morph),
    w: lx(HANDOFF.ring.w, LOOP.frame.w, morph),
    h: lx(HANDOFF.ring.h, LOOP.frame.h, morph),
  };
  const mb = {
    x: lx(HANDOFF.model.x, LOOP.model.x, morph),
    y: lx(HANDOFF.model.y, LOOP.model.y, morph),
    w: lx(HANDOFF.model.w, LOOP.model.w, morph),
    h: lx(HANDOFF.model.h, LOOP.model.h, morph),
  };
  return (
    <AbsoluteFill>
      <div style={layer({opacity: 1 - termOut})}>
        <Win b={HANDOFF.term} title="terminal" fontSize={26}>
          <div>
            <span style={{color: theme.result}}>$ </span>
            {CMD}
          </div>
          {FILES.map((f) => (
            <div key={f}>{f}</div>
          ))}
        </Win>
      </div>
      <Canvas>
        <Edge d={rrect(ring, 80)} glow={loopGlow} width={8} />
        <Edge d={EDGE.convModel} draw={line} />
        <Arrow x={776} y={315} rot={0} opacity={line.strokeDashoffset < 0.05 ? 1 : 0} />
      </Canvas>
      <div style={{position: 'absolute', left: mb.x, top: mb.y, width: mb.w, height: mb.h}}>
        <Node b={{x: 0, y: 0, w: mb.w, h: mb.h}} accent={theme.model} tag="LLM">
          <L zh="模型" en="Model" />
        </Node>
      </div>
      <Conv rows={[]} label={1} enter={convIn} />
      <div style={layer(agentTag)}>
        <Tag x={1180} y={176} anchor="right" framed color={theme.loop} sans size={30}>
          Agent
        </Tag>
      </div>
      <div style={layer(whileIn)}>
        <Tag x={1166} y={858} anchor="right" size={24}>
          while True
        </Tag>
      </div>
      <Signals
        styles={[
          {opacity: sigIn[0], transform: sigFall.transform},
          {opacity: sigIn[1], transform: sigFall2.transform},
        ]}
        glows={[sigGlow * 0.5, sigGlow]}
      />
    </AbsoluteFill>
  );
};

const Shot2B: React.FC<{a: Anchors}> = ({a}) => {
  const tIn = a.word('p2-03', {zh: '进了对话', en: 'goes into the conversation'});
  const tAll = a.word('p2-04', {zh: '全部内容', en: 'everything'});
  const tTake = a.word('p2-05', {zh: '带着这段对话', en: 'takes that conversation'});
  const tAsk = a.word('p2-05', {zh: '去问模型', en: 'to the model'});

  const rowIn = useEnter('fall', {at: tIn - 16, springPreset: 'settle', dist: 90});
  const row2 = useEnter('fade', {at: tAll - 10, dur: DUR.f5});
  const convGlow = useImpulse({at: tTake, dur: DUR.f6});
  const go = useProgress(tAsk - 24, 44, 'decelerate');
  const dp = along(EDGE.convModel, go);
  return (
    <AbsoluteFill>
      {/* 下钻到对话：把回路图左上角放大 1.6 倍挪到画面中间 */}
      <div style={{position: 'absolute', inset: 0, transform: 'translate(120px, -110px) scale(1.6)', transformOrigin: '0 0'}}>
        <Model />
        <Canvas>
          <Edge d={EDGE.convModel} />
          <Arrow x={776} y={315} rot={0} />
        </Canvas>
        <Conv rows={[MSG.user, MSG.cmd]} ops={[1, row2.opacity]} glow={convGlow} rowEnter={[{index: 0, style: rowIn}]} />
        {go > 0 && go < 1 ? <Dot x={dp.x} y={dp.y} /> : null}
      </div>
    </AbsoluteFill>
  );
};

const Shot2C: React.FC<{a: Anchors}> = ({a}) => {
  const frame = useCurrentFrame();
  const t = useL();
  const tCall = a.word('p2-06', {zh: '带着工具调用', en: 'carries a tool call'});
  const tPlease = a.word('p2-06', {zh: '请帮我运行', en: 'please run'});
  const tSee = a.word('p2-07', {zh: '看到调用', en: 'sees a call'});
  const tRun = a.word('p2-07', {zh: '替模型执行', en: 'runs the command'});
  const tBack = a.word('p2-07', {zh: '塞回对话', en: 'puts the result back'});
  const tAgain = a.word('p2-08', {zh: '再问一遍', en: 'asks again'});
  const tNoCall = a.word('p2-09', {zh: '没有调用', en: 'no call'});
  const tExit = a.word('p2-09', {zh: '退出', en: 'exits'});

  const cardA = useEnter('rise', {at: tCall - 12, springPreset: 'settle', dist: 70});
  const modelGlow = useImpulse({at: tCall, dur: DUR.f6});
  const blockGlow = useImpulse({at: tPlease, dur: DUR.f6});
  // 图接着长：菱形上面那段、菱形、往下那段、执行框、往右那段、出口
  const grow = useStagger(6, {at: tPlease - 8, dur: DUR.f4, stride: 6});
  const leg1 = useProgress(tSee - 14, 22, 'decelerate');
  const yesGlow = useImpulse({at: tSee + 4, dur: DUR.f6});
  const leg2 = useProgress(tRun - 14, 22, 'decelerate');
  const execGlow = useImpulse({at: tRun + 6, dur: DUR.f6});
  const files = useStagger(FILES.length, {at: tRun + 10, dur: DUR.f3, stride: 6});
  const back = useProgress(tBack - 24, 34, 'decelerate');
  const dash = useFlowDash({dash: 12, gap: 14, period: 36});
  const rowIn = useEnter('slideL', {at: tBack + 8, dur: DUR.f4, dist: 40});
  const longerGlow = useImpulse({at: tAgain, dur: DUR.f6});
  const leg3 = useProgress(tAgain + 6, 40, 'decelerate');
  const cardB = useEnter('rise', {at: tNoCall - 22, springPreset: 'settle', dist: 70});
  const leg4 = useProgress(tNoCall + 6, 22, 'decelerate');
  const noGlow = useImpulse({at: tNoCall + 16, dur: DUR.f6});
  const leg5 = useProgress(Math.max(tExit - 20, tNoCall + 19), 24, 'decelerate');
  const exitGlow = useImpulse({at: tExit, dur: DUR.f6});

  const {p: dp, on} = dotOn([
    [leg1, EDGE.modelDia],
    [leg2, EDGE.diaExec],
    [back, EDGE.execConv],
    [leg3, EDGE.convModel],
    [leg4, EDGE.modelDia],
    [leg5, EDGE.diaExit],
  ]);
  const yes = frame >= tSee + 4;
  const none = frame >= tNoCall + 16;
  const diaColor = none ? theme.ok : yes ? theme.result : theme.loop;
  const bp = along(EDGE.execConv, back);
  return (
    <AbsoluteFill>
      <Canvas>
        <Edge d={rrect(LOOP.frame, 60)} width={8} opacity={0.9} />
        <Edge d={EDGE.convModel} />
        <Arrow x={776} y={315} rot={0} />
        <Edge d={EDGE.modelDia} opacity={grow[0]} />
        <Arrow x={960} y={518} rot={90} opacity={grow[0]} />
        <Edge d={EDGE.diaExec} opacity={grow[2]} color={yes ? theme.result : theme.loop} glow={execGlow * 0.6} />
        <Arrow x={960} y={736} rot={90} opacity={grow[2]} color={yes ? theme.result : theme.loop} />
        <Edge
          d={EDGE.execConv}
          opacity={grow[2] * 0.9}
          color={theme.result}
          dash="12 14"
          dashOffset={back > 0 && back < 1 ? dash.strokeDashoffset : 0}
          glow={back > 0 && back < 1 ? 0.5 : 0}
        />
        <Arrow x={330} y={514} rot={-90} opacity={grow[2]} color={theme.result} />
        <Edge d={EDGE.diaExit} opacity={grow[4]} color={none ? theme.ok : theme.loop} glow={exitGlow * 0.6} />
        <Arrow x={1436} y={600} rot={0} opacity={grow[4]} color={none ? theme.ok : theme.loop} />
      </Canvas>
      <Exec opacity={grow[3]} glow={execGlow} files={files} />
      <Exit opacity={grow[5]} glow={exitGlow} />
      <Conv rows={[MSG.user, MSG.cmd, MSG.result]} ops={[1, 1, rowIn.opacity]} glow={longerGlow} rowEnter={[{index: 2, style: rowIn}]} />
      <Model glow={modelGlow} />
      <Diamond stroke={diaColor} opacity={grow[1]} glow={Math.max(yesGlow, noGlow)}>
        {none ? t({zh: '没有调用', en: 'no call'}) : yes ? t({zh: '有调用', en: 'call'}) : '?'}
      </Diamond>
      {back > 0 && back < 1 ? <Packet x={bp.x} y={bp.y} scale={0.8} /> : null}
      {on && dp && !(back > 0 && back < 1) ? <Dot x={dp.x} y={dp.y} /> : null}
      <div style={layer(cardA)}>
        <AnswerCard b={CARD1} kind="tool" blockGlow={blockGlow} />
      </div>
      <div style={layer(cardB)}>
        <AnswerCard b={CARD1} kind="plain" marker="end_turn" />
      </div>
      <div style={layer({opacity: e(frame, tPlease, DUR.f4) * (1 - cardB.opacity)})}>
        <Tag x={1276} y={432} framed color={theme.result} sans size={26}>
          <L zh="帮我运行" en="run it for me" />
        </Tag>
      </div>
      <Signals styles={[{}, {}]} glows={[yesGlow, noGlow]} />
    </AbsoluteFill>
  );
};

const Shot2D: React.FC<{a: Anchors}> = ({a}) => {
  const frame = useCurrentFrame();
  const t = useL();
  const tYes = a.word('p2-10', {zh: '有调用', en: 'A call keeps'});
  const tNo = a.word('p2-10', {zh: '没调用', en: 'No call means'});
  const tSig = a.at('p2-11');
  const tLoopOnly = a.at('p2-12');
  const tDecide = a.word('p2-12', {zh: '判断还是模型的', en: 'Deciding still'});
  const tLines = a.word('p2-13', {zh: '三十来行', en: 'thirty-odd lines'});

  const zoom = useSpring('settle', {at: 4, dur: 30});
  const dim = useDim({at: 4, to: 0.6, dur: DUR.f5});
  const yesGlow = useImpulse({at: tYes, dur: DUR.f6});
  const noGlow = useImpulse({at: tNo, dur: DUR.f6});
  const breathe = useBreathe({period: 60, amp: 0.5, base: 0.5});
  const loopBr = useDraw(tLoopOnly + 6, 30);
  const modelBr = useDraw(tDecide - 6, 24);
  const loopTag = useEnter('fade', {at: tLoopOnly + 22, dur: DUR.f4});
  const modelTag = useEnter('fade', {at: tDecide + 8, dur: DUR.f4});
  const codeIn = useEnter('slideR', {at: tLines - 12, dist: 140});
  const codeLines = useStagger(CODE.length, {dur: DUR.f2, fit: {total: Math.max(12, a.at('p2-14') - tLines - 10)}});

  const s = 1 + 0.45 * zoom;
  const none = frame >= tNo;
  const sigWin = e(frame, tSig - 4, 8) * (1 - e(frame, tLoopOnly - 6, 8));
  return (
    <AbsoluteFill>
      <Canvas>
        <Edge d={rrect(LOOP.frame, 60)} width={8} opacity={0.5} />
        <Edge d={EDGE.convModel} opacity={dim} />
        <Edge d={diaTop(s)} opacity={dim} />
        <Edge d={diaDown(s)} color={theme.result} glow={yesGlow} />
        <Arrow x={960} y={736} rot={90} color={theme.result} />
        <Edge d={EDGE.execConv} color={theme.result} dash="12 14" opacity={dim} />
        <Edge d={diaRight(s)} color={theme.ok} glow={noGlow} />
        <Arrow x={1436} y={600} rot={0} color={theme.ok} />
        <Edge d={rrect(LOOP_BR, 24)} draw={loopBr} width={5} />
        <Edge d={rrect(MODEL_BR, 24)} draw={modelBr} width={5} color={theme.model} />
      </Canvas>
      <Conv rows={[MSG.user, MSG.cmd, MSG.result]} opacity={dim} />
      <Model opacity={dim} />
      <Exec opacity={dim} files={[1, 1, 1]} />
      <Exit opacity={dim} />
      <Diamond stroke={none ? theme.ok : theme.result} scale={s} glow={Math.max(yesGlow, noGlow)} fontSize={30}>
        {none ? t({zh: '没有调用', en: 'no call'}) : t({zh: '有调用', en: 'call'})}
      </Diamond>
      <Signals styles={[{}, {}]} glows={[breathe * sigWin, breathe * sigWin]} />
      <div style={layer(loopTag)}>
        <Tag x={306} y={672} framed color={theme.loop} sans size={26}>
          <L zh="循环：跑命令、看结果" en="loop: runs · watches" />
        </Tag>
      </div>
      <div style={layer(modelTag)}>
        <Tag x={960} y={146} anchor="center" framed color={theme.model} sans size={26}>
          <L zh="模型：判断" en="model: decides" />
        </Tag>
      </div>
      <div style={layer(codeIn)}>
        <CodePanel
          b={CODE_BOX}
          lines={CODE}
          shown={codeLines}
          hot={0}
          title={<L zh="code.py L85–L113 · 约 30 行" en="code.py L85–L113 · ~30 lines" />}
        />
      </div>
    </AbsoluteFill>
  );
};

const Shot2E: React.FC<{a: Anchors}> = ({a}) => {
  const frame = useCurrentFrame();
  const tWalk = a.at('p2-14');
  const tIn = a.word('p2-15', {zh: '进了对话', en: 'goes into the conversation'});
  const tAsk = a.word('p2-15', {zh: '去问模型', en: 'to the model'});
  const tHas = a.word('p2-16', {zh: '带着一条工具调用', en: 'carries a tool call'});
  const tCmd = a.word('p2-16', {zh: '找文件的命令', en: 'file-finding command'});
  const tCheck = a.word('p2-17', {zh: '查信号', en: 'checks the signal'});
  const tGo = a.word('p2-17', {zh: '接着转', en: 'goes on'});
  const tFind = a.word('p2-18', {zh: '找出三个文件', en: 'finds three files'});
  const tPut = a.word('p2-19', {zh: '塞回对话', en: 'puts the three'});
  const tReAsk = a.word('p2-19', {zh: '再问一遍', en: 'asks again'});

  const rowIn = useEnter('fall', {at: tIn - 16, springPreset: 'settle', dist: 90});
  const walkGlow = useImpulse({at: tWalk, dur: DUR.f6});
  const leg1 = useProgress(tAsk - 20, 40, 'decelerate');
  const cardA = useEnter('rise', {at: tHas - 10, springPreset: 'settle', dist: 70});
  const blockGlow = useImpulse({at: tHas, dur: DUR.f6});
  const cmdGlow = useImpulse({at: tCmd, dur: DUR.f6});
  const sig1 = useImpulse({at: tCheck, dur: DUR.f6});
  const leg2 = useProgress(tCheck - 12, 22, 'decelerate');
  const leg3 = useProgress(tCheck + 12, Math.max(14, tGo - tCheck - 6), 'decelerate');
  const yesGlow = useImpulse({at: tCheck + 10, dur: DUR.f6});
  const execGlow = useImpulse({at: tGo + 6, dur: DUR.f6});
  const files = useStagger(FILES.length, {at: tFind, dur: DUR.f3, stride: 6});
  const back = useProgress(tPut - 26, 34, 'decelerate');
  const dash = useFlowDash({dash: 12, gap: 14, period: 36});
  const row2 = useEnter('slideL', {at: tCmd + 14, dur: DUR.f4, dist: 40});
  const row3 = useEnter('slideL', {at: tPut + 8, dur: DUR.f4, dist: 40});
  const leg4 = useProgress(tReAsk - 6, 44, 'decelerate');
  const shrink = useProgress(tReAsk - 30, 36, 'decelerate');

  const {p: dp, on} = dotOn([
    [leg1, EDGE.convModel],
    [leg2, EDGE.modelDia],
    [leg3, EDGE.diaExec],
    [back, EDGE.execConv],
    [leg4, EDGE.convModel],
  ]);
  const yes = frame >= tCheck + 10;
  const bp = along(EDGE.execConv, back);
  return (
    <AbsoluteFill>
      <Canvas>
        <Edge d={rrect(LOOP.frame, 60)} width={8} opacity={0.9} />
        <Edge d={EDGE.convModel} />
        <Arrow x={776} y={315} rot={0} />
        <Edge d={EDGE.modelDia} />
        <Arrow x={960} y={518} rot={90} />
        <Edge d={EDGE.diaExec} color={yes ? theme.result : theme.loop} glow={execGlow * 0.6} />
        <Arrow x={960} y={736} rot={90} color={yes ? theme.result : theme.loop} />
        <Edge d={EDGE.execConv} color={theme.result} dash="12 14" dashOffset={back > 0 && back < 1 ? dash.strokeDashoffset : 0} glow={back > 0 && back < 1 ? 0.5 : 0} />
        <Arrow x={330} y={514} rot={-90} color={theme.result} />
        <Edge d={EDGE.diaExit} />
        <Arrow x={1436} y={600} rot={0} />
      </Canvas>
      <Exec glow={execGlow} files={files} />
      <Exit />
      <Conv
        rows={[MSG.user, MSG.cmd, MSG.result]}
        ops={[1, row2.opacity, row3.opacity]}
        glow={walkGlow}
        rowEnter={[
          {index: 0, style: rowIn},
          {index: 1, style: row2},
          {index: 2, style: row3},
        ]}
      />
      <Model glow={Math.max(blockGlow, cmdGlow)} />
      <Diamond stroke={yes ? theme.result : theme.loop} glow={yesGlow}>
        {yes ? <L zh="有调用" en="call" /> : '?'}
      </Diamond>
      {back > 0 && back < 1 ? <Packet x={bp.x} y={bp.y} scale={0.8} /> : null}
      {on && dp && !(back > 0 && back < 1) ? <Dot x={dp.x} y={dp.y} /> : null}
      {/* 第一张回答卡：升起来，走完第一轮缩到画边右上留着 */}
      <div style={layer({transform: `translate(${160 * shrink}px, ${-100 * shrink}px) scale(${1 - 0.5 * shrink})`, transformOrigin: `${CARD1_C.x}px ${CARD1_C.y}px`})}>
        <div style={layer(cardA)}>
          <AnswerCard b={CARD1} kind="tool" blockGlow={Math.max(blockGlow, cmdGlow)} marker="tool_use" markerOpacity={shrink} />
        </div>
      </div>
      <Signals styles={[{}, {}]} glows={[Math.max(sig1, yesGlow), 0]} />
    </AbsoluteFill>
  );
};

const Shot2F: React.FC<{a: Anchors}> = ({a}) => {
  const frame = useCurrentFrame();
  const t = useL();
  const tPlain = a.word('p2-20', {zh: '只有文字', en: 'plain text'});
  const tNone = a.word('p2-20', {zh: '没有调用', en: 'no call'});
  const tCheck = a.word('p2-21', {zh: '查信号', en: 'checks the signal'});
  const tNo = a.word('p2-21', {zh: '没有调用', en: 'no call'});
  const tExit = a.word('p2-21', {zh: '退出', en: 'exits'});
  const tOne = a.word('p2-22', {zh: '你只说一句话', en: 'just one sentence'});
  const tHow = a.at('p2-23');

  const cardB = useEnter('rise', {at: a.at('p2-20') + 6, springPreset: 'settle', dist: 70});
  const cardAOut = e(frame, a.at('p2-20') + 4, 12);
  const typed = useProgress(tPlain - 34, 36);
  const noneGlow = useImpulse({at: tNone, dur: DUR.f6});
  const row4 = useEnter('slideL', {at: a.at('p2-21') - 10, dur: DUR.f4, dist: 40});
  const sig2 = useImpulse({at: tCheck, dur: DUR.f6});
  const leg1 = useProgress(tCheck - 10, 24, 'decelerate');
  const noGlow = useImpulse({at: tNo, dur: DUR.f6});
  const leg2 = useProgress(tExit - 22, 24, 'decelerate');
  const exitGlow = useImpulse({at: tExit, dur: DUR.f6});
  const row1Glow = useImpulse({at: tOne, dur: DUR.f6});
  const ringGlow = useImpulse({at: tOne + 10, dur: 60});
  const lap = useProgress(tOne + 10, 66);
  const zoom = usePushIn(tHow + 4, {scale: 0.5, dur: 40});
  const dim = useDim({at: tHow + 4, to: 0.3, dur: 30});

  const {p: dp, on} = dotOn([
    [leg1, EDGE.modelDia],
    [leg2, EDGE.diaExit],
  ]);
  const none = frame >= tNo;
  const rp = along(rrect(LOOP.frame, 60), lap);
  const plain: Msg = {role: 'assistant', text: t({zh: '找到 3 个 Python 文件', en: 'Found 3 Python files'}), color: theme.model};
  return (
    <AbsoluteFill>
      <div style={layer({transform: zoom, transformOrigin: '960px 600px'})}>
        <Canvas>
          <Edge d={rrect(LOOP.frame, 60)} width={8} glow={ringGlow} />
          <Edge d={EDGE.convModel} opacity={dim} />
          <Arrow x={776} y={315} rot={0} opacity={dim} />
          <Edge d={EDGE.modelDia} opacity={dim} />
          <Edge d={EDGE.diaExec} opacity={dim} />
          <Edge d={EDGE.execConv} color={theme.result} dash="12 14" opacity={dim} />
          <Edge d={EDGE.diaExit} color={theme.ok} glow={exitGlow * 0.6} />
          <Arrow x={1436} y={600} rot={0} color={theme.ok} />
        </Canvas>
        <Exec opacity={dim} files={[1, 1, 1]} />
        <Exit glow={exitGlow} opacity={0.5 + 0.5 * e(frame, tExit - 8, 10)} />
        <Conv rows={[MSG.user, MSG.cmd, MSG.result, plain]} glows={[row1Glow, 0, 0, 0]} rowEnter={[{index: 3, style: row4}]} opacity={1 - (1 - dim) * 0.6} />
        <Model opacity={dim} />
        <Diamond stroke={none ? theme.ok : theme.loop} glow={Math.max(noGlow, row1Glow * 0.4)} opacity={1}>
          {frame >= tHow + 20 ? '?' : none ? t({zh: '没有调用', en: 'no call'}) : '?'}
        </Diamond>
        {on && dp ? <Dot x={dp.x} y={dp.y} /> : null}
        {lap > 0 && lap < 1 ? <Dot x={rp.x} y={rp.y} /> : null}
        {/* 第一轮的回答卡退到角上留个念想，第二轮的回答卡一进来就让位 */}
        <div style={layer({transform: 'translate(160px, -100px) scale(0.5)', transformOrigin: `${CARD1_C.x}px ${CARD1_C.y}px`, opacity: 1 - cardAOut})}>
          <AnswerCard b={CARD1} kind="tool" marker="tool_use" />
        </div>
        <div style={layer(cardB)}>
          <AnswerCard b={CARD1} kind="plain" typed={typed} opacity={0.45 + 0.55 * ((dim - 0.3) / 0.7)} marker={frame >= tNone ? 'end_turn' : null} markerGlow={noneGlow} />
        </div>
      </div>
      <div style={{position: 'absolute', inset: 0, opacity: dim}}>
        <Signals styles={[{}, {}]} glows={[0, Math.max(sig2, noGlow)]} />
        {/* 第二轮的名牌骑在第二张回答卡的上沿、「没有调用」信号牌的右边 */}
        <div style={{position: 'absolute', left: CARD1.x + 140, top: CARD1.y - 20, opacity: cardB.opacity}}>
          <Tag x={0} y={0} framed color={theme.model} sans size={24}>
            <L zh="第二轮" en="turn 2" />
          </Tag>
        </div>
      </div>
    </AbsoluteFill>
  );
};
