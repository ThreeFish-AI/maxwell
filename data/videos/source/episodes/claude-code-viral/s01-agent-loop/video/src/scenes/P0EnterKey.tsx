import React from 'react';
import {AbsoluteFill, Sequence, useCurrentFrame} from 'remotion';
import {toShot, useAnchors} from '../components/anchors';
import type {Anchors} from '../components/anchors';
import {along, alpha, CmdCard, e, FILES, Figure, lerp, OPEN, Opening, PROMPT, Tag} from '../components/stage';
import {ChapterRule} from '../components/ChapterRule';
import {SubtitleRule} from '../components/SubtitleRule';
import {theme} from '../design/theme';
import {useL} from '../i18n';
import {DUR, useDim, useDraw, useEnter, useImpulse, useProgress, usePushIn, useReveal, useStagger} from '../motion';
import {beatWindow} from '../timing';
import type {SceneRange} from '../types';

/** 手的四个落点：命令卡的右下角、终端左下方的起点、回车键的上沿（手指从上面按，胳膊从终端和键帽之间过去，不压键帽上的字）、终端里三行结果的下方。口播里这几个动作挨得很快（复制到回车不到 1.3 秒），所以只有两段：伸向命令卡，然后从回车键到结果。 */
const CARD_HAND = {x: OPEN.card.x + 196, y: OPEN.card.y + 44};
const KEY_STAGE = {x: 1355, y: 723};
const KEY_HAND = {x: 1690, y: 636};
const RESULT_HAND = {x: 1500, y: 470};
/** 命令卡去程和结果回程的弧线（卡片中心走的路）。 */
const FLY_OUT = 'M372 400Q850 150 1330 268';
const FLY_BACK = 'M1430 340Q900 720 372 520';

/** P0 回车键（特写）：聊天窗口里给出一条命令，人形伸手把它搬进终端、按下回车、把结果搬回来；p0-03 金色回路从画外亮起。 */
export const P0EnterKey: React.FC<{scene: SceneRange}> = ({scene}) => {
  const w = (fromId: string, toId?: string) => beatWindow(scene.sentences, scene.from, fromId, toId);
  const A = useAnchors(scene);
  return (
    <AbsoluteFill>
      <ChapterRule scene={scene} />
      <Sequence {...w('p0-01', 'p0-03')} name="0-A">
        <Shot0A a={toShot(A, w('p0-01', 'p0-03').from)} />
      </Sequence>
    </AbsoluteFill>
  );
};

const Shot0A: React.FC<{a: Anchors}> = ({a}) => {
  const frame = useCurrentFrame();
  const t = useL();
  // ── 落点 ──
  const tPrompt = 12;
  const tGive = a.word('p0-01', {zh: '它给命令', en: 'it hands you'});
  const tCopy = a.word('p0-01', {zh: '你复制', en: 'you copy'});
  const tPaste = a.word('p0-01', {zh: '粘贴', en: 'paste'});
  const tEnter = a.word('p0-01', {zh: '回车', en: 'press Enter'});
  const tBack = a.word('p0-01', {zh: '再把结果', en: 'then paste'});
  const tBackEnd = a.word('p0-01', {zh: '贴回去', en: 'output back'});
  const tAsk = a.word('p0-02', {zh: '你让它', en: 'You ask it'});
  const tReply = a.word('p0-02', {zh: '它回你一条命令', en: 'it hands you a command'});
  const tStop = a.word('p0-02', {zh: '然后停了', en: 'and stops'});
  const t3 = a.at('p0-03');
  const tLines = a.word('p0-03', {zh: '三十来行', en: 'thirty-odd lines'});

  // ── 动效 ──
  const groupIn = useEnter('rise', {dur: DUR.f5, dist: 44});
  const typed = useReveal(PROMPT, {at: tPrompt, cps: 45});
  const cardIn = useEnter('rise', {at: tGive - DUR.f6, springPreset: 'snap', dist: 46});
  const giveGlow = useImpulse({at: tGive, dur: DUR.f6});
  const fly = useProgress(tCopy + 4, tPaste - tCopy - 2);
  const keyGlow = useImpulse({at: tEnter, dur: DUR.f6});
  const files = useStagger(FILES.length, {at: tEnter + 8, dur: DUR.f3, stride: 7});
  const back = useProgress(tBack + 6, tBackEnd - tBack - 6);
  const askGlow = useImpulse({at: tAsk, dur: DUR.f6});
  const replyGlow = useImpulse({at: tReply, dur: DUR.f6});
  const zoom = usePushIn(a.at('p0-02'), {scale: 0.08, dur: 36});
  const dimSide = useDim({at: a.at('p0-02'), to: 0.26, dur: DUR.f6});
  const ring = useDraw(t3, 54);
  const keyGlow3 = useImpulse({at: t3, dur: DUR.f6});
  const tagIn = useEnter('pop', {at: tLines, springPreset: 'snap'});
  const stopIn = useEnter('fade', {at: tStop, dur: DUR.f4});

  // ── 派生 ──
  const fp = along(FLY_OUT, fly);
  const bp = along(FLY_BACK, back);
  const press = e(frame, tEnter, 4) * (1 - e(frame, tEnter + 7, 9));
  const blink = (from: number) => frame >= tStop || Math.floor(Math.max(0, frame - from) / 15) % 2 === 0;
  const dots = frame >= tPrompt + 46 && frame < tGive - DUR.f6;
  const t2 = a.at('p0-02');
  // 手只在这三下露出来：伸向命令卡、按回车、去接结果。命令卡和结果在路上飞的时候手是收着的，
  // 胳膊不过聊天窗口和终端；两下之间手在看不见的时候挪到下一个起点
  const hold = (from: number, to: number) => e(frame, from, 8) * (1 - e(frame, to, 8));
  const arm = Math.max(hold(tCopy - 34, tCopy + 3), hold(tPaste - 6, tBack + 9)) * (1 - e(frame, t2, DUR.f5));
  const cardAway = frame >= tCopy + 4 && frame < tPaste + 2;
  const hand = (f: number) => {
    let p: {x: number; y: number} = OPEN.fig;
    p = lerp(p, CARD_HAND, e(f, tCopy - 34, 22));
    p = lerp(p, KEY_STAGE, e(f, tCopy + 10, 2));
    p = lerp(p, KEY_HAND, e(f, tPaste - 5, 10));
    p = lerp(p, RESULT_HAND, e(f, tEnter + 8, Math.max(1, tBack - tEnter - 8)));
    return p;
  };

  return (
    <AbsoluteFill style={{transform: zoom, transformOrigin: '460px 430px'}}>
      <SubtitleRule />
      <div style={{position: 'absolute', inset: 0, ...groupIn}}>
        <Opening
          prompt={typed}
          bubbleGlow={askGlow}
          assistantOpacity={e(frame, tGive - DUR.f6, DUR.f4)}
          cardOpacity={cardAway ? 0.35 : 1}
          cardGlow={Math.max(giveGlow, replyGlow)}
          caret={blink(tGive + 10)}
          cardIn={cardIn}
          termOpacity={dimSide * e(frame, 4, DUR.f3)}
          termLine0={e(frame, tPaste + 2, DUR.f2)}
          files={files}
          termCaret={blink(tEnter + 40)}
          resultOpacity={e(frame, tBackEnd + 2, DUR.f3)}
          keyOpacity={e(frame, 8, DUR.f3)}
          keyPress={press}
          keyGlow={Math.max(keyGlow, keyGlow3)}
          ringOpacity={e(frame, t3, DUR.f2)}
          ringDraw={ring}
          tagOpacity={tagIn.opacity}
        />
        {/* 模型「正在输入」的三点：命令到之前一直跳，开场头一秒就有动的东西 */}
        {dots ? (
          <div style={{position: 'absolute', left: 158, top: 384, display: 'flex', gap: 10}}>
            {[0, 1, 2].map((i) => (
              <span
                key={i}
                style={{
                  width: 14,
                  height: 14,
                  borderRadius: '50%',
                  background: theme.model,
                  opacity: Math.floor(frame / 6) % 3 === i ? 1 : 0.25,
                }}
              />
            ))}
          </div>
        ) : null}
        {/* 「然后停了」：光标定住，旁边落一枚 stopped */}
        <div style={{position: 'absolute', left: 640, top: 384, ...stopIn}}>
          <Tag x={0} y={0} color={theme.dim} size={22}>
            stopped
          </Tag>
        </div>
        {/* 命令卡的去程 */}
        {fly > 0 && fly < 1 ? (
          <div
            style={{
              position: 'absolute',
              left: fp.x,
              top: fp.y,
              transform: `translate(-50%, -50%) scale(${1 - fly * 0.2})`,
              opacity: Math.min(1, fly * 12, (1 - fly) * 12),
            }}
          >
            <CmdCard x={0} y={0} prompt={false} />
          </div>
        ) : null}
        {/* 三行结果的回程 */}
        {back > 0 && back < 1 ? (
          <div
            style={{
              position: 'absolute',
              left: bp.x,
              top: bp.y,
              transform: 'translate(-50%, -50%)',
              opacity: Math.min(1, back * 12, (1 - back) * 12),
              background: theme.panel,
              border: `2px solid ${theme.result}`,
              borderRadius: 12,
              padding: '8px 16px',
              fontFamily: theme.mono,
              fontSize: 22,
              lineHeight: 1.4,
              color: theme.result,
            }}
          >
            {FILES.map((f) => (
              <div key={f}>{f}</div>
            ))}
          </div>
        ) : null}
      </div>
      {/* 人形：站在两扇窗口中间，手跟着命令走 */}
      <div style={{position: 'absolute', inset: 0, opacity: dimSide}}>
        <svg width={1920} height={1080} viewBox="0 0 1920 1080" style={{position: 'absolute', left: 0, top: 0, overflow: 'visible'}}>
          <Figure x={OPEN.fig.x} y={OPEN.fig.y} hand={hand(frame)} arm={arm} />
        </svg>
        {/* 「你」的名牌：结果贴回窗口以后才出 */}
        <div style={{position: 'absolute', left: OPEN.fig.x, top: 588, opacity: e(frame, tBackEnd + 10, 10)}}>
          <Tag x={0} y={0} anchor="center" sans color={alpha(theme.text, 0.9)} size={30}>
            {t({zh: '你', en: 'you'})}
          </Tag>
        </div>
      </div>
    </AbsoluteFill>
  );
};
