/** 本集的公共画面件：回路图的边和节点、窗口、卡片、人形、标签。
 *  只收数值 prop、自己不动效：动效在各幕场景里用运动层 hook 算好再传进来。 */
import React from 'react';
import {getLength, getPointAtLength} from '@remotion/paths';
import {theme} from '../design/theme';
import {easeF} from '../motion';
import {progress} from '../motion';
import {L, useL} from '../i18n';

export type Box = {x: number; y: number; w: number; h: number};
export const box = (x: number, y: number, w: number, h: number): Box => ({x, y, w, h});

/** 走查用的构造（研究笔记附录 B.4）：提示词是源页的英文原句，命令和输出是本集构造。 */
export const CMD = 'find . -name "*.py"';
export const PROMPT = 'List all Python files in this directory';
export const FILES = ['./utils.py', './main.py', './tests/test_main.py'];

/** 回路图坐标（1920×1080，字幕带 y≥920 之上）。全片同形：P2 搭图，P3 只动菱形，P4 定格。 */
export const LOOP = {
  conv: box(150, 240, 360, 270),
  model: box(780, 240, 360, 150),
  diamond: {x: 960, y: 600, r: 78},
  exec: box(780, 740, 360, 136),
  exit: box(1440, 540, 300, 120),
  frame: box(100, 200, 1080, 700),
} as const;

/** 回路图的五条边（SVG path）：对话→模型→菱形→执行→（虚线）回对话，菱形往右是出口。 */
export const EDGE = {
  convModel: 'M510 315H780',
  modelDia: 'M960 390V522',
  diaExec: 'M960 678V740',
  diaExit: 'M1038 600H1440',
  execConv: 'M780 808H330V510',
} as const;

const DIA = '100,3 197,100 100,197 3,100';

/** 开场的三个主体和人形的站位：P0 在这里做一个来回，P1 开头退场，P4 拉回来。 */
export const OPEN = {
  chat: box(120, 150, 680, 560),
  term: box(1120, 150, 680, 470),
  key: {x: 1550, y: 650},
  fig: {x: 960, y: 880},
  card: {x: 372, y: 400},
} as const;

/** 圆角矩形的 SVG path：回路母题〔M-001〕全片都是这一个形状，只换位置和大小。 */
export const rrect = (b: Box, r: number) =>
  `M${b.x + r} ${b.y}H${b.x + b.w - r}A${r} ${r} 0 0 1 ${b.x + b.w} ${b.y + r}V${b.y + b.h - r}A${r} ${r} 0 0 1 ${b.x + b.w - r} ${b.y + b.h}H${b.x + r}A${r} ${r} 0 0 1 ${b.x} ${b.y + b.h - r}V${b.y + r}A${r} ${r} 0 0 1 ${b.x + r} ${b.y}Z`;

/** P1 中景的三个位置：P2 开场从这个状态接着变（模型框滑到回路图顶上，终端退场，环展开成回路图外框）。 */
export const HANDOFF = {model: box(170, 380, 380, 190), term: box(1370, 340, 400, 300), ring: box(130, 300, 1660, 590)} as const;

/** 圆角矩形的上半（左中起，过顶，到右中）和下半（右中起，过底，到左中）：两条路合起来是一个环。 */
export const rrectTop = (b: Box, r: number) =>
  `M${b.x} ${b.y + r}A${r} ${r} 0 0 1 ${b.x + r} ${b.y}H${b.x + b.w - r}A${r} ${r} 0 0 1 ${b.x + b.w} ${b.y + r}V${b.y + b.h / 2}`;
export const rrectBottom = (b: Box, r: number) =>
  `M${b.x + b.w} ${b.y + b.h / 2}V${b.y + b.h - r}A${r} ${r} 0 0 1 ${b.x + b.w - r} ${b.y + b.h}H${b.x + r}A${r} ${r} 0 0 1 ${b.x} ${b.y + b.h - r}V${b.y + r}`;

/** 一次性脉冲（和 useImpulse 同一条包络，纯函数版：给一镜里第二、三个次要强调用）。 */
export const pulse = (f: number, at: number, dur: number) => Math.sin(Math.PI * progress(f, at, dur));
/** 两个数之间的线性插值。 */
export const lx = (x0: number, x1: number, t: number) => x0 + (x1 - x0) * t;

/** 金色回路母题〔M-001〕：P0 p0-03 绕着两扇窗口亮起，P1 收拢成人形的来回，P2 展开成回路图的外框（LOOP.frame）。 */
export const RING_BOX = box(70, 96, 1780, 700);
export const RING = rrect(RING_BOX, 90);

export const abs = (b: Box, style: React.CSSProperties = {}): React.CSSProperties => ({
  position: 'absolute',
  left: b.x,
  top: b.y,
  width: b.w,
  height: b.h,
  ...style,
});

export const Canvas: React.FC<{children: React.ReactNode; style?: React.CSSProperties}> = ({children, style}) => (
  <svg
    width={1920}
    height={1080}
    viewBox="0 0 1920 1080"
    style={{position: 'absolute', left: 0, top: 0, overflow: 'visible', ...style}}
  >
    {children}
  </svg>
);

export const Edge: React.FC<{
  d: string;
  color?: string;
  opacity?: number;
  glow?: number;
  width?: number;
  dash?: string;
  dashOffset?: number;
  /** 描线（useDraw 的产物）。和虚线行进是两个正交特性，不放在同一条线上。 */
  draw?: {strokeDasharray: number | string; strokeDashoffset: number};
}> = ({d, color = theme.loop, opacity = 1, glow = 0, width = 6, dash, dashOffset = 0, draw}) => {
  const common: React.SVGProps<SVGPathElement> = {d, fill: 'none', strokeLinecap: 'round', strokeLinejoin: 'round'};
  return (
    <>
      {glow > 0 ? (
        <path {...common} stroke={color} strokeWidth={width + 16} opacity={opacity * glow * 0.3} />
      ) : null}
      <path
        {...common}
        stroke={color}
        strokeWidth={width}
        opacity={opacity}
        strokeDasharray={draw ? draw.strokeDasharray : dash}
        strokeDashoffset={draw ? draw.strokeDashoffset : dashOffset}
        pathLength={draw ? 1 : undefined}
      />
    </>
  );
};

/** 箭头：尖端在 (x, y)，rot 是指向（0 向右，90 向下，-90 向上）。 */
export const Arrow: React.FC<{x: number; y: number; rot: number; color?: string; opacity?: number}> = ({
  x,
  y,
  rot,
  color = theme.loop,
  opacity = 1,
}) => (
  <polygon points="0,-11 20,0 0,11" fill={color} opacity={opacity} transform={`translate(${x} ${y}) rotate(${rot})`} />
);

export const Dot: React.FC<{x: number; y: number; opacity?: number; color?: string; r?: number}> = ({
  x,
  y,
  opacity = 1,
  color = theme.loop,
  r = 13,
}) => (
  <div
    style={{
      position: 'absolute',
      left: x - r,
      top: y - r,
      width: 2 * r,
      height: 2 * r,
      borderRadius: '50%',
      background: color,
      opacity,
      boxShadow: `0 0 ${r * 1.8}px ${color}`,
    }}
  />
);

export const Node: React.FC<{
  b: Box;
  accent: string;
  opacity?: number;
  glow?: number;
  tag?: React.ReactNode;
  /** 标签在框的哪一角 */
  tagAt?: 'tl' | 'tr' | 'bl';
  justify?: 'center' | 'start';
  fontSize?: number;
  /** 入场样式（useEnter 的产物），以中心为原点 */
  enter?: {opacity?: number; transform?: string};
  children?: React.ReactNode;
}> = ({b, accent, opacity = 1, glow = 0, tag, tagAt = 'tl', justify = 'center', fontSize = 32, enter, children}) => (
  <div style={abs(b, {opacity, ...enter, transformOrigin: '50% 50%'})}>
    <div
      style={{
        position: 'absolute',
        inset: 0,
        borderRadius: 18,
        background: theme.panel,
        border: `3px solid ${accent}`,
        boxShadow: glow > 0 ? `0 0 ${34 * glow}px ${accent}` : undefined,
      }}
    />
    {tag ? (
      <div
        style={{
          position: 'absolute',
          top: tagAt === 'bl' ? undefined : -17,
          bottom: tagAt === 'bl' ? -17 : undefined,
          left: tagAt === 'tr' ? undefined : 16,
          right: tagAt === 'tr' ? 16 : undefined,
          padding: '1px 10px',
          borderRadius: 8,
          background: theme.bg,
          fontFamily: theme.mono,
          fontSize: 22,
          lineHeight: 1.3,
          color: accent,
          border: `2px solid ${accent}`,
          whiteSpace: 'nowrap',
        }}
      >
        {tag}
      </div>
    ) : null}
    <div
      style={{
        position: 'absolute',
        inset: 0,
        display: 'flex',
        flexDirection: 'column',
        alignItems: 'center',
        justifyContent: justify === 'center' ? 'center' : 'flex-start',
        textAlign: 'center',
        fontFamily: theme.sans,
        fontSize,
        fontWeight: 600,
        color: theme.text,
        padding: 16,
      }}
    >
      {children}
    </div>
  </div>
);

/** 判停菱形：中心和小大固定在 LOOP.diamond，scale 只给近景用（中心不动）。 */
export const Diamond: React.FC<{
  stroke?: string;
  opacity?: number;
  fillOpacity?: number;
  glow?: number;
  scale?: number;
  fontSize?: number;
  children?: React.ReactNode;
}> = ({stroke = theme.loop, opacity = 1, fillOpacity = 0.12, glow = 0, scale = 1, fontSize = 28, children}) => {
  const {x, y, r} = LOOP.diamond;
  return (
    <div style={{position: 'absolute', left: x - r, top: y - r, width: 2 * r, height: 2 * r, opacity, transform: `scale(${scale})`}}>
      <svg viewBox="0 0 200 200" width="100%" height="100%" style={{position: 'absolute', left: 0, top: 0, overflow: 'visible'}}>
        {glow > 0 ? <polygon points={DIA} fill="none" stroke={stroke} strokeWidth={22} opacity={glow * 0.4} strokeLinejoin="round" /> : null}
        <polygon points={DIA} fill={stroke} fillOpacity={fillOpacity} stroke={stroke} strokeWidth={5} strokeLinejoin="round" />
      </svg>
      <div
        style={{
          position: 'absolute',
          inset: 0,
          display: 'flex',
          alignItems: 'center',
          justifyContent: 'center',
          textAlign: 'center',
          fontFamily: theme.sans,
          fontSize,
          fontWeight: 700,
          color: stroke,
          lineHeight: 1.15,
          padding: '4px 0',
          whiteSpace: 'nowrap',
        }}
      >
        {children}
      </div>
    </div>
  );
};

/** 标签胶囊：anchor 指定 (x, y) 是左沿、中心还是右沿。framed 为真时带边框。 */
export const Tag: React.FC<{
  x: number;
  y: number;
  color?: string;
  opacity?: number;
  size?: number;
  anchor?: 'left' | 'center' | 'right';
  framed?: boolean;
  /** sans 为假用等宽体（角标），为真用正文体（画面标签） */
  sans?: boolean;
  children: React.ReactNode;
}> = ({x, y, color = theme.dim, opacity = 1, size = 24, anchor = 'left', framed = false, sans = false, children}) => (
  <div
    style={{
      position: 'absolute',
      left: x,
      top: y,
      opacity,
      transform: anchor === 'center' ? 'translateX(-50%)' : anchor === 'right' ? 'translateX(-100%)' : undefined,
      whiteSpace: 'nowrap',
      fontFamily: sans ? theme.sans : theme.mono,
      fontWeight: sans ? 600 : 400,
      fontSize: size,
      lineHeight: 1.25,
      color,
      padding: framed ? '6px 16px' : 0,
      borderRadius: 10,
      background: framed ? theme.bg : 'transparent',
      border: framed ? `2px solid ${color}` : 'none',
    }}
  >
    {children}
  </div>
);

/** 信号牌：一行中文标签加一行等宽的接口名。 */
export const Plaque: React.FC<{
  x: number;
  y: number;
  color: string;
  opacity?: number;
  glow?: number;
  label: React.ReactNode;
  sub: string;
}> = ({x, y, color, opacity = 1, glow = 0, label, sub}) => (
  <div
    style={{
      position: 'absolute',
      left: x,
      top: y,
      opacity,
      transform: 'translateX(-50%)',
      padding: '12px 28px',
      borderRadius: 16,
      background: theme.panel,
      border: `3px solid ${color}`,
      textAlign: 'center',
      boxShadow: glow > 0 ? `0 0 ${40 * glow}px ${color}` : undefined,
    }}
  >
    <div style={{fontFamily: theme.sans, fontSize: 32, fontWeight: 600, color: theme.text, whiteSpace: 'nowrap'}}>{label}</div>
    <div style={{fontFamily: theme.mono, fontSize: 22, color, marginTop: 2}}>{sub}</div>
  </div>
);

/** 窗口外壳：三个圆点加标题，正文从 title 栏下面起。 */
export const Win: React.FC<{
  b: Box;
  accent?: string;
  opacity?: number;
  glow?: number;
  title?: React.ReactNode;
  pad?: number;
  fontSize?: number;
  /** 入场样式（useEnter 的产物），以中心为原点 */
  enter?: {opacity?: number; transform?: string};
  children?: React.ReactNode;
}> = ({b, accent = theme.panelBorder, opacity = 1, glow = 0, title, pad = 22, fontSize = 30, enter, children}) => (
  <div
    style={abs(b, {
      opacity,
      ...enter,
      transformOrigin: '50% 50%',
      borderRadius: 18,
      background: theme.panel,
      border: `3px solid ${accent}`,
      boxShadow: glow > 0 ? `0 0 ${40 * glow}px ${accent}` : undefined,
      overflow: 'hidden',
    })}
  >
    <div style={{height: 54, display: 'flex', alignItems: 'center', gap: 10, padding: '0 20px', borderBottom: `2px solid ${theme.panelBorder}`}}>
      {[0, 1, 2].map((i) => (
        <span key={i} style={{width: 14, height: 14, borderRadius: '50%', background: theme.panelBorder}} />
      ))}
      <span style={{marginLeft: 12, fontFamily: theme.mono, fontSize: 22, color: theme.dim}}>{title}</span>
    </div>
    <div style={{position: 'absolute', left: 0, right: 0, top: 56, bottom: 0, padding: pad, fontFamily: theme.mono, fontSize, lineHeight: 1.45, color: theme.text}}>
      {children}
    </div>
  </div>
);

/** 对话里的一条消息：角色名加正文。 */
export const Row: React.FC<{role: string; color: string; opacity?: number; size?: number; children?: React.ReactNode}> = ({
  role,
  color,
  opacity = 1,
  size = 28,
  children,
}) => (
  <div style={{opacity, marginBottom: 16, borderLeft: `4px solid ${color}`, paddingLeft: 12}}>
    <div style={{fontFamily: theme.mono, fontSize: size - 7, color, lineHeight: 1.2}}>{role}</div>
    <div style={{fontFamily: theme.sans, fontSize: size, lineHeight: 1.35, color: theme.text, whiteSpace: 'pre-wrap', wordBreak: 'break-word'}}>{children}</div>
  </div>
);

export type Msg = {role: string; text: string; color: string};

/** 回路图里对话框的消息列表（单行截断）。 */
export const ConvList: React.FC<{
  items: {msg: Msg; opacity: number; glow?: number}[];
  size?: number;
  /** 新进来的行自带的入场样式（useEnter 的产物），按行号认领 */
  rowEnter?: {index: number; style: {opacity?: number; transform?: string}}[];
}> = ({items, size = 20, rowEnter}) => (
  <div style={{display: 'flex', flexDirection: 'column', gap: 8, alignItems: 'stretch'}}>
    {items.map(({msg, opacity, glow = 0}, i) => (
      <div key={i} style={{opacity: opacity * (rowEnter?.find((r) => r.index === i)?.style.opacity ?? 1), transform: rowEnter?.find((r) => r.index === i)?.style.transform, borderLeft: `4px solid ${msg.color}`, paddingLeft: 10, borderRadius: 6, background: glow > 0 ? `${msg.color}${Math.round(glow * 51).toString(16).padStart(2, '0')}` : 'transparent', textAlign: 'left'}}>
        <div style={{fontFamily: theme.mono, fontSize: size - 5, color: msg.color, lineHeight: 1.2}}>{msg.role}</div>
        <div style={{fontFamily: theme.sans, fontSize: size, color: theme.text, lineHeight: 1.3, overflow: 'hidden', textOverflow: 'ellipsis', whiteSpace: 'nowrap'}}>
          {msg.text}
        </div>
      </div>
    ))}
  </div>
);

export const MSG = {
  user: {role: 'user', text: PROMPT, color: theme.text},
  cmd: {role: 'assistant', text: CMD, color: theme.model},
  result: {role: 'user', text: `${FILES[0]} +2`, color: theme.result},
} as const;

/** 命令卡：(x, y) 是卡片中心。 */
export const CmdCard: React.FC<{
  x: number;
  y: number;
  opacity?: number;
  scale?: number;
  accent?: string;
  glow?: number;
  prompt?: boolean;
  caret?: boolean;
  select?: number;
  label?: React.ReactNode;
}> = ({x, y, opacity = 1, scale = 1, accent = theme.result, glow = 0, prompt = true, caret = false, select = 0, label}) => (
  <div
    style={{
      position: 'absolute',
      left: x,
      top: y,
      opacity,
      transform: `translate(-50%, -50%) scale(${scale})`,
      background: theme.panel,
      border: `3px solid ${accent}`,
      borderRadius: 14,
      padding: '14px 22px',
      boxShadow: `0 10px 30px rgba(0,0,0,0.45)${glow > 0 ? `, 0 0 ${30 * glow}px ${accent}` : ''}`,
      whiteSpace: 'nowrap',
    }}
  >
    {label ? <div style={{fontFamily: theme.mono, fontSize: 20, color: accent, marginBottom: 4}}>{label}</div> : null}
    <div style={{position: 'relative', fontFamily: theme.mono, fontSize: 30, color: theme.text}}>
      {select > 0 ? <span style={{position: 'absolute', left: 0, top: 2, height: 36, width: `${select * 100}%`, background: `${theme.loop}66`, borderRadius: 4}} /> : null}
      <span style={{position: 'relative'}}>
        {prompt ? <span style={{color: accent}}>$ </span> : null}
        {CMD}
      </span>
      {caret ? <span style={{position: 'relative', display: 'inline-block', width: 4, height: 34, marginLeft: 6, verticalAlign: -6, background: theme.text}} /> : null}
    </div>
  </div>
);

/** 模型的回答卡：kind 为 tool 时带一块工具调用，为 plain 时只有一段文字。marker 是末尾的收尾标记。 */
export const AnswerCard: React.FC<{
  b: Box;
  opacity?: number;
  kind: 'tool' | 'plain';
  typed?: number;
  marker?: 'tool_use' | 'end_turn' | null;
  markerOpacity?: number;
  markerGlow?: number;
  blockGlow?: number;
  scale?: number;
  /** 回答卡里是否出现工具调用块（3-D 里块会掉出去） */
  block?: boolean;
  stream?: boolean;
}> = ({b, opacity = 1, kind, typed = 1, marker = null, markerOpacity = 1, markerGlow = 0, blockGlow = 0, scale = 1, block = true, stream = false}) => {
  const t = useL();
  const mc = marker === 'end_turn' ? theme.ok : theme.result;
  const plain = t({zh: '找到 3 个 Python 文件', en: 'Found 3 Python files'});
  return (
    <div style={abs(b, {opacity, transform: `scale(${scale})`, borderRadius: 16, background: theme.panel, border: `2px solid ${theme.model}`})}>
      <div style={{position: 'absolute', left: 20, top: 12, fontFamily: theme.mono, fontSize: 20, color: theme.dim}}>assistant</div>
      {stream ? (
        <div style={{position: 'absolute', right: 16, top: 12, padding: '1px 10px', borderRadius: 8, border: `2px solid ${theme.model}`, color: theme.model, fontFamily: theme.mono, fontSize: 20}}>
          <L zh="流式" en="streaming" />
        </div>
      ) : null}
      <div style={{position: 'absolute', left: 20, right: 20, top: 48, fontFamily: theme.mono, fontSize: 24, lineHeight: 1.35, color: theme.text}}>
        {kind === 'tool' ? (
          block ? (
            <div style={{border: `2px solid ${theme.result}`, background: `${theme.result}22`, borderRadius: 10, padding: '8px 14px', boxShadow: blockGlow > 0 ? `0 0 ${26 * blockGlow}px ${theme.result}` : undefined}}>
              <div style={{color: theme.result, fontSize: 21}}>tool_use</div>
              <div style={{whiteSpace: 'pre-wrap', wordBreak: 'break-all'}}>
                <span style={{color: theme.result}}>$ </span>
                {CMD}
              </div>
            </div>
          ) : null
        ) : (
          <div style={{fontFamily: theme.sans, fontSize: 27, whiteSpace: 'pre-wrap', wordBreak: 'break-word', minHeight: 38}}>
            {plain.slice(0, Math.round(typed * plain.length))}
            {typed < 1 ? <span style={{display: 'inline-block', width: 3, height: 28, marginLeft: 3, verticalAlign: -4, background: theme.model}} /> : null}
          </div>
        )}
      </div>
      {marker ? (
        <div
          style={{
            position: 'absolute',
            right: 16,
            bottom: 12,
            padding: '2px 10px',
            borderRadius: 8,
            border: `2px solid ${mc}`,
            color: mc,
            fontFamily: theme.mono,
            fontSize: 20,
            opacity: markerOpacity,
            background: theme.panel,
            boxShadow: markerGlow > 0 ? `0 0 ${20 * markerGlow}px ${mc}` : undefined,
          }}
        >
          stop_reason: {marker}
        </div>
      ) : null}
    </div>
  );
};

/** 人形：(x, y) 是脚底。hand 给出时画一条手臂伸到那个点。 */
export const Figure: React.FC<{
  x: number;
  y: number;
  opacity?: number;
  color?: string;
  hand?: {x: number; y: number};
  arm?: number;
  scale?: number;
  glow?: number;
}> = ({x, y, opacity = 1, color = theme.text, hand, arm = 0, scale = 1, glow = 0}) => {
  const sy = y - 150 * scale;
  const hx = hand ? x + (hand.x - x) * arm : 0;
  const hy = hand ? sy + (hand.y - sy) * arm : 0;
  return (
    <g opacity={opacity}>
      {hand ? (
        <g opacity={Math.min(1, arm * 3)}>
          <line x1={x} y1={sy} x2={hx} y2={hy} stroke={color} strokeWidth={16 * scale} strokeLinecap="round" />
          <circle cx={hx} cy={hy} r={17 * scale} fill={color} />
        </g>
      ) : null}
      <g transform={`translate(${x} ${y}) scale(${scale})`}>
        <circle cx={0} cy={-214} r={34} fill={color} style={{filter: glow > 0 ? `drop-shadow(0 0 ${16 * glow}px ${color})` : undefined}} />
        <rect x={-56} y={-168} width={112} height={168} rx={52} fill={color} />
      </g>
    </g>
  );
};

/** 回车键帽：(x, y) 是左上角。press 是按下的深度 0..1。 */
export const KeyCap: React.FC<{x: number; y: number; w?: number; press?: number; glow?: number; opacity?: number; color?: string}> = ({
  x,
  y,
  w = 250,
  press = 0,
  glow = 0,
  opacity = 1,
  color = theme.loop,
}) => (
  <div
    style={{
      position: 'absolute',
      left: x,
      top: y + press * 12,
      width: w,
      height: 88,
      opacity,
      borderRadius: 16,
      background: theme.panel,
      border: `3px solid ${color}`,
      boxShadow: `0 ${10 - press * 9}px 0 ${theme.panelBorder}, 0 0 ${46 * glow}px ${color}`,
    }}
  >
    <div style={{position: 'absolute', inset: 0, display: 'flex', alignItems: 'center', justifyContent: 'center', gap: 14}}>
      <span style={{fontFamily: theme.mono, fontSize: 30, color}}>Enter</span>
      <svg width={34} height={26} viewBox="0 0 34 26">
        <path d="M30 3V15H10" fill="none" stroke={color} strokeWidth={4} strokeLinecap="round" strokeLinejoin="round" />
        <polygon points="12,7 2,15 12,23" fill={color} />
      </svg>
    </div>
  </div>
);

/** 代码卡：逐行显隐由 shown 给，hot 是高亮行。 */
export const CodePanel: React.FC<{
  b: Box;
  lines: string[];
  shown: number[];
  hot: number;
  accent?: string;
  title?: React.ReactNode;
  opacity?: number;
}> = ({b, lines, shown, hot, accent = theme.loop, title, opacity = 1}) => (
  <div style={abs(b, {opacity, borderRadius: 16, background: theme.panel, border: `2px solid ${theme.panelBorder}`, padding: '18px 24px', boxSizing: 'border-box'})}>
    {title ? <div style={{fontFamily: theme.mono, fontSize: 20, color: accent, marginBottom: 10}}>{title}</div> : null}
    {lines.map((ln, i) => (
      <div
        key={i}
        style={{
          display: 'flex',
          fontFamily: theme.mono,
          fontSize: 23,
          lineHeight: 1.62,
          opacity: shown[i] ?? 1,
          color: theme.text,
          background: i === hot ? `${accent}26` : 'transparent',
          borderRadius: 6,
          borderLeft: i === hot ? `4px solid ${accent}` : '4px solid transparent',
          paddingLeft: 8,
          whiteSpace: 'pre',
        }}
      >
        {ln}
      </div>
    ))}
  </div>
);

/** 重点色文字。 */
export const Hi: React.FC<{color: string; children: React.ReactNode}> = ({color, children}) => (
  <span style={{color, fontWeight: 700}}>{children}</span>
);

/** 缓动后的窗口进度（纯函数，可在 map 和条件里用；默认 standard 缓动）。 */
export const e = (f: number, at: number, dur: number, tok: 'standard' | 'decelerate' | 'accelerate' | 'linear' = 'standard') =>
  easeF(tok)(progress(f, at, dur));

/** 路径上 p（0..1）处的点：卡片和数据点沿弧线、沿边走的唯一取点口。 */
export const along = (d: string, p: number): {x: number; y: number} => {
  const pt = getPointAtLength(d, getLength(d) * Math.max(0, Math.min(1, p)));
  if (!pt) {
    throw new Error(`along: 路径取点失败 ${d}`);
  }
  return pt;
};

/** 光标竖条。 */
export const Caret: React.FC<{color?: string; h?: number}> = ({color = theme.text, h = 30}) => (
  <span style={{display: 'inline-block', width: 3, height: h, marginLeft: 5, verticalAlign: -5, background: color}} />
);

/** 主题色加透明度（主题色都是 #RRGGBB）。 */
export const alpha = (c: string, a: number): string =>
  `${c}${Math.round(Math.max(0, Math.min(1, a)) * 255).toString(16).padStart(2, '0')}`;

export const lerp = (p: {x: number; y: number}, q: {x: number; y: number}, t: number) => ({
  x: p.x + (q.x - p.x) * t,
  y: p.y + (q.y - p.y) * t,
});

/** 开场画面：聊天窗口、终端、回车键、金色回路，全部是数值 prop（P0 传动画值，P1、P4 传定格值）。人形和手由场景自己画。 */
export const Opening: React.FC<{
  prompt: string;
  bubbleGlow?: number;
  assistantOpacity?: number;
  cardOpacity?: number;
  cardGlow?: number;
  caret?: boolean;
  termOpacity?: number;
  termLine0?: number;
  files?: number[];
  termCaret?: boolean;
  resultOpacity?: number;
  keyOpacity?: number;
  keyPress?: number;
  keyGlow?: number;
  ringOpacity?: number;
  ringDraw?: {strokeDasharray: number | string; strokeDashoffset: number};
  ringGlow?: number;
  tagOpacity?: number;
  /** 命令卡外层的入场样式（useEnter 的产物），卡片自己的居中缩放在里层 */
  cardIn?: {opacity?: number; transform?: string};
}> = ({
  prompt,
  bubbleGlow = 0,
  assistantOpacity = 1,
  cardOpacity = 1,
  cardGlow = 0,
  caret = false,
  termOpacity = 1,
  termLine0 = 1,
  files = [1, 1, 1],
  termCaret = false,
  resultOpacity = 1,
  keyOpacity = 1,
  keyPress = 0,
  keyGlow = 0,
  ringOpacity = 0,
  ringDraw,
  ringGlow = 0,
  tagOpacity = 0,
  cardIn = {},
}) => {
  const t = useL();
  const bubbleOn = bubbleGlow > 0.05;
  return (
    <>
      <Win b={OPEN.chat} accent={bubbleOn ? theme.loop : theme.panelBorder} title={t({zh: 'AI 助手', en: 'AI assistant'})}>
        <div style={{fontFamily: theme.mono, fontSize: 21, color: theme.text, marginBottom: 6}}>user</div>
        <div
          style={{
            display: 'inline-block',
            fontFamily: theme.sans,
            fontSize: 29,
            lineHeight: 1.35,
            color: theme.text,
            background: bubbleOn ? alpha(theme.loop, 0.26 * bubbleGlow) : `${theme.panelBorder}55`,
            borderRadius: 12,
            padding: '8px 14px',
            marginLeft: -14,
            whiteSpace: 'pre-wrap',
          }}
        >
          {prompt}
        </div>
        <div style={{fontFamily: theme.mono, fontSize: 21, color: theme.model, marginTop: 12, opacity: assistantOpacity}}>assistant</div>
      </Win>
      <div style={{position: 'absolute', left: OPEN.card.x, top: OPEN.card.y, width: 0, height: 0, ...cardIn}}>
        <CmdCard x={0} y={0} opacity={cardOpacity} glow={cardGlow} caret={caret} />
      </div>
      <div
        style={{
          position: 'absolute',
          left: 158,
          top: 478,
          fontFamily: theme.mono,
          fontSize: 24,
          lineHeight: 1.45,
          color: theme.result,
          opacity: resultOpacity,
          borderLeft: `4px solid ${theme.result}`,
          paddingLeft: 12,
        }}
      >
        <div style={{fontSize: 18, marginBottom: 2}}>user</div>
        {FILES.map((f) => (
          <div key={f}>{f}</div>
        ))}
      </div>
      <div style={{position: 'absolute', inset: 0, opacity: termOpacity}}>
        <Win b={OPEN.term} accent={keyGlow > 0.15 ? theme.loop : theme.panelBorder} glow={keyGlow * 0.5} title="terminal">
          <div style={{opacity: termLine0}}>
            <span style={{color: theme.result}}>$ </span>
            {CMD}
          </div>
          {FILES.map((f, i) => (
            <div key={f} style={{opacity: files[i] ?? 0}}>
              {f}
            </div>
          ))}
          <div style={{opacity: termCaret ? 1 : 0}}>
            <span style={{color: theme.result}}>$ </span>
            <Caret h={30} />
          </div>
        </Win>
        <KeyCap x={OPEN.key.x} y={OPEN.key.y} opacity={keyOpacity} press={keyPress} glow={keyGlow} />
      </div>
      {ringOpacity > 0 ? (
        <Canvas>
          <Edge d={RING} draw={ringDraw} opacity={ringOpacity} glow={ringGlow} width={8} />
        </Canvas>
      ) : null}
      <div style={{position: 'absolute', left: 1740, top: 104, opacity: tagOpacity}}>
        <Tag x={0} y={0} anchor="right" framed color={theme.loop} size={26}>
          ≈ 30 <L zh="行" en="lines" />
        </Tag>
      </div>
    </>
  );
};

/** 工具结果包：三行文件名，沿回路回对话时用。 */
export const Packet: React.FC<{x: number; y: number; opacity?: number; scale?: number}> = ({x, y, opacity = 1, scale = 1}) => (
  <div
    style={{
      position: 'absolute',
      left: x,
      top: y,
      opacity,
      transform: `translate(-50%, -50%) scale(${scale})`,
      background: theme.panel,
      border: `2px solid ${theme.result}`,
      borderRadius: 12,
      padding: '8px 16px',
      fontFamily: theme.mono,
      fontSize: 22,
      lineHeight: 1.4,
      color: theme.result,
      whiteSpace: 'nowrap',
    }}
  >
    {FILES.map((f) => (
      <div key={f}>{f}</div>
    ))}
  </div>
);

/** ── 回路图的节点与信号牌（P2 搭图，P3 的回答卡、P4 的定格复用）── */
export type Style = {opacity?: number; transform?: string};

/** 铺满一帧的定位层：入场样式以中心为原点。 */
export const layer = (s: React.CSSProperties = {}): React.CSSProperties => ({position: 'absolute', inset: 0, transformOrigin: '50% 50%', ...s});

/** 两块信号牌的位置：顶上并排，P2 全幕不动。 */
export const SIG = [
  {x: 640, y: 76},
  {x: 1280, y: 76},
];
/** 模型回答卡的位置：回路图右上，出口框上方。 */
export const CARD1: Box = {x: 1260, y: 196, w: 560, h: 230};
export const CARD1_C = {x: 1540, y: 311};

/** 菱形放大到 s 倍时三条边的起止点（边跟着菱形的顶点走）。 */
export const diaTop = (s: number) => `M960 390V${Math.round(LOOP.diamond.y - LOOP.diamond.r * s)}`;
export const diaDown = (s: number) => `M960 ${Math.round(LOOP.diamond.y + LOOP.diamond.r * s)}V740`;
export const diaRight = (s: number) => `M${Math.round(LOOP.diamond.x + LOOP.diamond.r * s)} 600H1440`;

/** 数据点这一帧在哪条边上：按先后顺序取最后一条已经起步的边。 */
export const dotOn = (legs: [number, string][]) => {
  let p: {x: number; y: number} | null = null;
  let on = false;
  for (const [k, d] of legs) {
    if (k > 0) {
      p = along(d, k);
      on = k < 1;
    }
  }
  return {p, on};
};

export const Signals: React.FC<{styles: Style[]; glows: number[]}> = ({styles, glows}) => (
  <>
    <div style={layer(styles[0])}>
      <Plaque x={SIG[0].x} y={SIG[0].y} color={theme.result} glow={glows[0]} label={<L zh="工具调用" en="tool call" />} sub="tool_use" />
    </div>
    <div style={layer(styles[1])}>
      <Plaque x={SIG[1].x} y={SIG[1].y} color={theme.ok} glow={glows[1]} label={<L zh="没有调用" en="no call" />} sub="end_turn" />
    </div>
  </>
);

export const Conv: React.FC<{
  rows: Msg[];
  ops?: number[];
  glows?: number[];
  glow?: number;
  opacity?: number;
  enter?: Style;
  rowEnter?: {index: number; style: Style}[];
  /** 空对话时居中的名字（0 到 1） */
  label?: number;
}> = ({rows, ops, glows, glow = 0, opacity = 1, enter, rowEnter, label = 0}) => (
  <Node b={LOOP.conv} accent={theme.text} tag="messages" opacity={opacity} glow={glow} justify="start" enter={enter} fontSize={30}>
    <div style={{height: label > 0 ? 0 : 22}} />
    {label > 0 ? (
      <div style={{opacity: label, marginTop: 48}}>
        <L zh="对话" en="Conversation" />
      </div>
    ) : null}
    <ConvList
      items={rows.map((msg, i) => ({msg, opacity: ops?.[i] ?? 1, glow: glows?.[i] ?? 0}))}
      size={19}
      rowEnter={rowEnter}
    />
  </Node>
);

export const Model: React.FC<{opacity?: number; glow?: number}> = ({opacity = 1, glow = 0}) => (
  <Node b={LOOP.model} accent={theme.model} tag="LLM" opacity={opacity} glow={glow}>
    <L zh="模型" en="Model" />
  </Node>
);

export const Exec: React.FC<{opacity?: number; glow?: number; files?: number[]}> = ({opacity = 1, glow = 0, files = [0, 0, 0]}) => (
  <Node b={LOOP.exec} accent={theme.result} opacity={opacity} glow={glow} fontSize={26} justify="start">
    <div>
      <L zh="执行工具" en="Run tool" />
    </div>
    <div style={{fontFamily: theme.mono, fontSize: 18, lineHeight: 1.25, color: theme.result, fontWeight: 400}}>
      {FILES.map((f, i) => (
        <div key={f} style={{opacity: files[i] ?? 0}}>
          {f}
        </div>
      ))}
    </div>
  </Node>
);

export const Exit: React.FC<{opacity?: number; glow?: number}> = ({opacity = 1, glow = 0}) => (
  <Node b={LOOP.exit} accent={theme.ok} opacity={opacity} glow={glow}>
    <L zh="返回结果" en="Return result" />
  </Node>
);

/** 核查卡的位置（P3 全尺寸出卡，P4 缩成一半闪一下）。 */
export const REVIEW: Box = {x: 310, y: 280, w: 1300, h: 420};

/** 核查卡：第三方对真实产品代码的核查，标题、对象、结论三段。k1、k2 是两行正文的出字进度，hot1、hot2 是结论里两个限定词的辉光。 */
export const ReviewCard: React.FC<{
  opacity?: number;
  enter?: Style;
  glow?: number;
  k1?: number;
  k2?: number;
  hot1?: number;
  hot2?: number;
}> = ({opacity = 1, enter = {}, glow = 0, k1 = 1, k2 = 1, hot1 = 0, hot2 = 0}) => {
  const t = useL();
  const head = t({zh: '有人核查过 Claude Code 的代码', en: 'A review of the code of Claude Code'});
  // 结论按「前半｜限定词一｜中段｜限定词二｜结尾」切开，限定词用重点色。
  const parts = t({
    zh: '|流式回答里|，收尾标记|可能|比工具调用晚到',
    en: '|In a streamed reply|, the stop marker |may| arrive after the tool call',
  }).split('|');
  const total = parts.reduce((n, p) => n + p.length, 0);
  let left = Math.round(k2 * total);
  const take = (s: string) => {
    const out = s.slice(0, Math.max(0, left));
    left -= s.length;
    return out;
  };
  const hot = (h: number) => (h > 0 ? {textShadow: `0 0 ${22 * h}px ${theme.loop}`} : undefined);
  return (
    <div
      style={abs(REVIEW, {
        opacity: opacity * (enter.opacity ?? 1),
        transform: enter.transform,
        transformOrigin: '50% 50%',
        borderRadius: 22,
        background: theme.panel,
        border: `2px solid ${theme.panelBorder}`,
        boxShadow: glow > 0 ? `0 0 ${40 * glow}px ${theme.loop}` : undefined,
      })}
    >
      <div style={{position: 'absolute', left: 56, top: 36, fontFamily: theme.serif, fontSize: 64, fontWeight: 700, lineHeight: 1.2, color: theme.text}}>
        <L zh="核查" en="Review" />
      </div>
      <div style={{position: 'absolute', right: 40, top: 58}}>
        <Tag x={0} y={0} framed size={24} color={theme.dim}>
          <L zh="第三方分析" en="third-party analysis" />
        </Tag>
      </div>
      <div style={{position: 'absolute', left: 56, right: 56, top: 150, height: 2, background: theme.panelBorder}} />
      <div style={{position: 'absolute', left: 56, right: 56, top: 178, fontFamily: theme.sans, fontSize: 38, lineHeight: 1.35, color: theme.text, whiteSpace: 'nowrap'}}>
        {head.slice(0, Math.round(k1 * head.length))}
        {k1 < 1 ? <Caret h={38} /> : null}
      </div>
      <div style={{position: 'absolute', left: 56, right: 56, top: 256, fontFamily: theme.sans, fontSize: 46, fontWeight: 700, lineHeight: 1.35, color: theme.text}}>
        {take(parts[0])}
        <span style={{color: theme.loop, ...hot(hot1)}}>{take(parts[1])}</span>
        {take(parts[2])}
        <span style={{color: theme.loop, ...hot(hot2)}}>{take(parts[3])}</span>
        {take(parts[4])}
      </div>
    </div>
  );
};
