import React from 'react';
import {AbsoluteFill, Sequence, useCurrentFrame} from 'remotion';
import {toShot, useAnchors} from '../components/anchors';
import type {Anchors} from '../components/anchors';
import {
  Arrow,
  Canvas,
  Conv,
  Diamond,
  e,
  Edge,
  EDGE,
  Exec,
  Exit,
  Figure,
  layer,
  LOOP,
  Model,
  MSG,
  OPEN,
  Opening,
  PROMPT,
  ReviewCard,
  rrect,
  Tag,
  Win,
  type Box,
  type Msg,
} from '../components/stage';
import {ChapterRule} from '../components/ChapterRule';
import {SubtitleRule} from '../components/SubtitleRule';
import {theme} from '../design/theme';
import {L, useL} from '../i18n';
import {DUR, useBreathe, useDraw, useEnter, useFadeOut, useImpulse, useProgress, useStagger} from '../motion';
import {beatWindow} from '../timing';
import type {SceneRange} from '../types';

/** P4 收束：回到开场点名两个部分，回路图定格讲三条边界，片尾署源卡接渐黑。 */
export const P4Closing: React.FC<{scene: SceneRange}> = ({scene}) => {
  const w = (fromId: string, toId?: string) => beatWindow(scene.sentences, scene.from, fromId, toId);
  const A = useAnchors(scene);
  return (
    <AbsoluteFill>
      <SubtitleRule />
      <ChapterRule scene={scene} />
      <Sequence {...w('p4-01', 'p4-02')} name="4-A">
        <Shot4A a={toShot(A, w('p4-01', 'p4-02').from)} />
      </Sequence>
      <Sequence {...w('p4-03', 'p4-05')} name="4-B">
        <Shot4B a={toShot(A, w('p4-03', 'p4-05').from)} />
      </Sequence>
      <Sequence {...w('p4-06')} name="4-C">
        <Shot4C a={toShot(A, w('p4-06').from)} len={w('p4-06').durationInFrames} />
      </Sequence>
    </AbsoluteFill>
  );
};

// ── 回路图定格（P2 搭完的样子）──────────────────────────────────────────

const FinalGraph: React.FC<{opacity?: number}> = ({opacity = 1}) => {
  const t = useL();
  const plain: Msg = {role: 'assistant', text: t({zh: '找到 3 个 Python 文件', en: 'Found 3 Python files'}), color: theme.model};
  return (
    <>
      <Canvas>
        <Edge d={rrect(LOOP.frame, 60)} width={8} glow={0.4 * opacity} />
        <Edge d={EDGE.convModel} />
        <Arrow x={776} y={315} rot={0} />
        <Edge d={EDGE.modelDia} />
        <Edge d={EDGE.diaExec} />
        <Edge d={EDGE.execConv} color={theme.result} dash="12 14" />
        <Edge d={EDGE.diaExit} color={theme.ok} />
        <Arrow x={1436} y={600} rot={0} color={theme.ok} />
      </Canvas>
      <Conv rows={[MSG.user, MSG.cmd, MSG.result, plain]} opacity={opacity} />
      <Model opacity={opacity} />
      <Diamond stroke={theme.ok} opacity={opacity}>
        <L zh="没有调用" en="no call" />
      </Diamond>
      <Exec opacity={opacity} files={[1, 0, 0]} />
      <Exit glow={0.5 * opacity} opacity={opacity} />
    </>
  );
};

// ── 4-A 回到开场 ────────────────────────────────────────────────────────

/** 一对方括号：左边的从上往下画，右边的也从上往下画，两边同时合拢。 */
const brackets = (b: Box, arm: number) => ({
  left: `M${b.x + arm} ${b.y}H${b.x}V${b.y + b.h}H${b.x + arm}`,
  right: `M${b.x + b.w - arm} ${b.y}H${b.x + b.w}V${b.y + b.h}H${b.x + b.w - arm}`,
});
/** 紫蓝括号圈聊天窗口（会想的模型），金色括号圈终端、回车键和人形（动手的那一段）。 */
const BR_MODEL: Box = {x: 96, y: 126, w: 728, h: 608};
const BR_LOOP: Box = {x: 880, y: 126, w: 944, h: 752};
const FIG_Y = 856;

const Shot4A: React.FC<{a: Anchors}> = ({a}) => {
  const tEnter = a.word('p4-01', {zh: '回车', en: 'Enter'});
  const tModel = a.word('p4-02', {zh: '模型', en: 'model'});
  const tLoop = a.word('p4-02', {zh: '循环', en: 'loop'});
  const tAll = a.word('p4-02', {zh: '合起来', en: 'together'});

  const pull = useProgress(0, 40, 'decelerate');
  const keyGlow = useImpulse({at: tEnter, dur: DUR.f6, peak: 0.7});
  const brModel = useDraw(tModel - 6, DUR.f5);
  const brLoop = useDraw(tLoop - 6, DUR.f5);
  const mGlow = useImpulse({at: tModel, dur: DUR.f6});
  const lGlow = useImpulse({at: tLoop, dur: DUR.f6});
  const allGlow = useImpulse({at: tAll + 4, dur: 60});
  const agent = useEnter('pop', {at: tAll + 8, springPreset: 'settle'});
  const ringBreathe = useBreathe({period: 120, amp: 0.15, base: 0.3});
  const bm = brackets(BR_MODEL, 44);
  const bl = brackets(BR_LOOP, 44);

  return (
    <AbsoluteFill>
      <div style={layer({transform: `scale(${1.06 - 0.06 * pull})`})}>
        {/* 回车键还是没人按：暗着，只在提到它时亮一下 */}
        <Opening prompt={PROMPT} termCaret files={[1, 1, 1]} keyOpacity={0.5} keyGlow={keyGlow} ringOpacity={1} ringGlow={Math.max(ringBreathe, allGlow)} />
        <Canvas>
          <Figure x={OPEN.fig.x} y={FIG_Y} opacity={0.9} />
          <Edge d={bm.left} draw={brModel} color={theme.model} width={6} glow={mGlow * 0.7} />
          <Edge d={bm.right} draw={brModel} color={theme.model} width={6} glow={mGlow * 0.7} />
          <Edge d={bl.left} draw={brLoop} color={theme.loop} width={6} glow={lGlow * 0.7} />
          <Edge d={bl.right} draw={brLoop} color={theme.loop} width={6} glow={lGlow * 0.7} />
        </Canvas>
        <div style={{position: 'absolute', left: BR_MODEL.x + 60, top: 90, opacity: brModel.strokeDashoffset < 1 ? 1 : 0}}>
          <Tag x={0} y={0} framed sans size={26} color={theme.model}>
            <L zh="模型" en="model" />
          </Tag>
        </div>
        <div style={{position: 'absolute', left: BR_LOOP.x + 60, top: 90, opacity: brLoop.strokeDashoffset < 1 ? 1 : 0}}>
          <Tag x={0} y={0} framed sans size={26} color={theme.loop}>
            <L zh="循环" en="loop" />
          </Tag>
        </div>
        <div style={{position: 'absolute', left: 1740, top: 100, opacity: agent.opacity, transform: agent.transform, transformOrigin: '100% 50%'}}>
          <Tag x={0} y={0} anchor="right" framed sans size={30} color={theme.text}>
            Agent
          </Tag>
        </div>
      </div>
    </AbsoluteFill>
  );
};

// ── 4-B 三条边界 ────────────────────────────────────────────────────────

/** 回路图整体缩到 84%，外圈留出一圈保护环的位置，右侧留给核查卡和目录卡。 */
const GRAPH = {transform: 'scale(0.84)', transformOrigin: '640px 550px'};
/** 保护环：贴着回路外框再往外一圈。 */
const PROTECT: Box = {x: 64, y: 164, w: 1152, h: 772};
const DIR: Box = {x: 1290, y: 680, w: 590, h: 196};

const Shot4B: React.FC<{a: Anchors}> = ({a}) => {
  const frame = useCurrentFrame();
  const openOut = 1 - e(frame, 0, 16);
  const graphIn = e(frame, 4, 18);
  const tTeach = a.at('p4-03') + 8;
  const tTool = a.word('p4-03', {zh: '一个工具', en: 'one tool'});
  const tNoPerm = a.word('p4-03', {zh: '没有真正的权限系统', en: 'no real permission system'});
  const tReview = a.at('p4-04');
  const tProtect = a.word('p4-04', {zh: '保护机制', en: 'protection'});
  const tDir = a.word('p4-05', {zh: '临时目录', en: 'temporary directory'}) - 6;

  const tagTeach = useEnter('fade', {at: tTeach, dur: DUR.f4});
  const tagTool = useEnter('fade', {at: tTool - 6, dur: DUR.f4});
  const tagNoPerm = useEnter('fade', {at: tNoPerm - 2, dur: DUR.f4});
  // 核查卡闪现：p4-04 起句进，说到保护机制之前退。
  const review = Math.min(e(frame, tReview + 4, 8), 1 - e(frame, tProtect - 16, 12));
  const reviewGlow = useImpulse({at: tReview + 10, dur: DUR.f6});
  const protect = useDraw(tProtect - 4, DUR.f6);
  const pGlow = useImpulse({at: tProtect + 10, dur: 60});
  const protectTag = useEnter('fade', {at: tProtect + 12, dur: DUR.f4});
  const dir = useEnter('slideL', {at: tDir, springPreset: 'settle', dist: 60});

  return (
    <AbsoluteFill>
      {/* 开场的画面在头半秒退掉，回路图叠上来 */}
      <div style={{position: 'absolute', inset: 0, opacity: openOut}}>
        <Opening prompt={PROMPT} termCaret files={[1, 1, 1]} keyOpacity={0.5} ringOpacity={1} ringGlow={0.3} />
        <Canvas>
          <Figure x={OPEN.fig.x} y={FIG_Y} opacity={0.9} />
        </Canvas>
      </div>
      <div style={layer({...GRAPH, opacity: graphIn})}>
        <Canvas>
          <Edge d={rrect(PROTECT, 48)} draw={protect} color={theme.ok} width={6} glow={pGlow * 0.7} />
        </Canvas>
        <FinalGraph />
        <div style={{position: 'absolute', left: 100, top: 146, opacity: tagTeach.opacity}}>
          <Tag x={0} y={0} framed sans size={26} color={theme.loop}>
            <L zh="教学版" en="teaching version" />
          </Tag>
        </div>
        <div style={{position: 'absolute', left: 122, top: 760, opacity: tagTool.opacity}}>
          <Tag x={0} y={0} framed sans size={26} color={theme.result}>
            <L zh="一个工具" en="one tool" />
          </Tag>
        </div>
        <div style={{position: 'absolute', left: 122, top: 820, opacity: tagNoPerm.opacity}}>
          <Tag x={0} y={0} framed sans size={26} color={theme.result}>
            <L zh="没有权限系统" en="no permission system" />
          </Tag>
        </div>
        <div style={{position: 'absolute', left: 1180, top: 176, opacity: graphIn}}>
          <Tag x={0} y={0} anchor="right" framed sans size={30} color={theme.text}>
            Agent
          </Tag>
        </div>
        <div style={{position: 'absolute', left: 1216, top: 322, opacity: protectTag.opacity}}>
          <Tag x={0} y={0} framed sans size={26} color={theme.ok}>
            <L zh="保护机制" en="protection" />
          </Tag>
        </div>
      </div>
      <div style={layer({opacity: review, transform: 'translate(955px, 71px) scale(0.5)', transformOrigin: '0 0'})}>
        <ReviewCard glow={reviewGlow} />
      </div>
      <div style={layer(dir)}>
        <Win b={DIR} title="folder" fontSize={36}>
          <div style={{display: 'flex', alignItems: 'center', gap: 18}}>
            <svg width={58} height={46} viewBox="0 0 29 23">
              <path d="M1.5 5a2 2 0 0 1 2-2h8l3 3.5h11a2 2 0 0 1 2 2v11a2 2 0 0 1-2 2h-22a2 2 0 0 1-2-2z" fill="none" stroke={theme.loop} strokeWidth={2} strokeLinejoin="round" />
            </svg>
            <div style={{fontFamily: theme.mono, fontSize: 36, color: theme.text}}>/tmp/playground</div>
          </div>
          <div style={{fontFamily: theme.mono, fontSize: 22, color: theme.dim, marginTop: 12}}>
            <L zh="新建一个专门用来练手的目录" en="a fresh directory, just for practice" />
          </div>
        </Win>
        <div style={{position: 'absolute', left: DIR.x + DIR.w - 18, top: DIR.y - 18}}>
          <Tag x={0} y={0} anchor="right" framed sans size={26} color={theme.loop}>
            <L zh="临时目录" en="temporary directory" />
          </Tag>
        </div>
      </div>
    </AbsoluteFill>
  );
};

// ── 4-C 片尾署源卡 ──────────────────────────────────────────────────────

const SRC: Box = {x: 360, y: 270, w: 1200, h: 500};
// 署源卡的主行就是口播片尾点的那门课的名字：主人点名口播与卡面同名。它在口播句里占不到七成，画面文字复述门不拦。
const SOURCE_NAME = 'Learn Claude Code';

const Shot4C: React.FC<{a: Anchors; len: number}> = ({len}) => {
  const t = useL();
  const card = useEnter('rise', {at: 0, springPreset: 'settle', dist: 40});
  const rows = useStagger(3, {at: 10, dur: DUR.f5, stride: 7});
  // 片尾渐黑从本镜总时长推导（运动层红线四）。末幕的 Sequence 不含 timing.json 的片尾留白，署源卡只能在本镜里多停：
  // 渐黑收到 0.8 秒（24 帧），仓库地址整卡停足约 3.3 秒再压到片底色，后面接片尾留白。
  const fade = useFadeOut(len, {frames: 24});

  return (
    <AbsoluteFill>
      <div style={layer({opacity: 0.14 * fade})}>
        <FinalGraph />
      </div>
      <div style={layer({opacity: fade})}>
        <div style={layer(card)}>
          <div
            style={{
              position: 'absolute',
              left: SRC.x,
              top: SRC.y,
              width: SRC.w,
              height: SRC.h,
              borderRadius: 22,
              background: theme.panel,
              border: `2px solid ${theme.panelBorder}`,
            }}
          >
            <div style={{position: 'absolute', left: 0, right: 0, top: 62, textAlign: 'center', fontFamily: theme.mono, fontSize: 24, color: theme.dim, opacity: rows[0]}}>
              <L zh="信源" en="source" />
            </div>
            <div style={{position: 'absolute', left: 0, right: 0, top: 104, textAlign: 'center', fontFamily: theme.serif, fontSize: 84, fontWeight: 700, lineHeight: 1.2, color: theme.text, opacity: rows[1]}}>{SOURCE_NAME}</div>
            <div style={{position: 'absolute', left: 0, right: 0, top: 246, textAlign: 'center', fontFamily: theme.mono, fontSize: 34, color: theme.result, opacity: rows[2]}}>github.com/shareAI-lab/learn-claude-code</div>
            <div style={{position: 'absolute', left: 0, right: 0, top: 392, textAlign: 'center', fontFamily: theme.mono, fontSize: 26, color: theme.dim, opacity: rows[2]}}>Copyright (c) 2024 shareAI Lab</div>
            <div style={{position: 'absolute', right: 40, top: 36, opacity: rows[2]}}>
              <Tag x={0} y={0} framed size={24} color={theme.dim}>
                MIT
              </Tag>
            </div>
          </div>
        </div>
      </div>
    </AbsoluteFill>
  );
};
