import React from 'react';
import {useCurrentFrame} from 'remotion';
import {theme} from '../design/theme';
import type {SceneRange} from '../types';

/** 浏览器把内联的十六进制色值序列化成 rgb()，属性选择器要按这个形态找。 */
const rgb = (hex: string) => {
  const n = parseInt(hex.slice(1), 16);
  return `rgb(${(n >> 16) & 255}, ${(n >> 8) & 255}, ${n & 255})`;
};

/** 顶栏整带（骨架 ChapterProgress.tsx 的外层 div，宽 1920 减两侧 MARGIN_X），它的直接子节点是各幕的段。 */
const SEGMENT = 'div[style*="width: 1912px"] > div';
/** 当前幕那一段：骨架只给当前幕轨道侧的章节名上 theme.text，播过和没播的幕是 theme.dim。 */
const CURRENT = `${SEGMENT}:has(> div[style*="color: ${rgb(theme.text)}"])`;
/** 当前幕的已填区裁切层，是段里最后一个子节点。 */
const FILL = `${CURRENT} > div:last-child`;

const LINE_H = 3; // 细线高
const BAR_H = 28; // 骨架的 BAR_H
/** 幕尾细线长回整块用的帧数：长满以后骨架接手，播过的幕照旧是整段亮块。 */
const SWELL_FRAMES = 16;

/** 集内补丁：顶栏当前幕的亮填充不扫过章节名，改成段底一条细线随进度变长，幕尾再长成整块。
 *
 *  骨架 ChapterProgress.tsx 的进度条是双色裁切：亮填充从段左缘往右扫，扫过的字翻成深色。幕头填充只有一
 *  小块，正好压在首字上，英文那格的首字母一半深一半浅。骨架文件冻结，这里不改它，只在各幕场景里挂一条样式。
 *  上游改掉 ChapterProgress.tsx 以后，删掉本文件和五个场景里的引用。 */
export const ChapterRule: React.FC<{scene: SceneRange}> = ({scene}) => {
  const frame = useCurrentFrame();
  const left = Math.max(0, scene.durationInFrames - frame);
  const k = 1 - Math.min(1, left / SWELL_FRAMES);
  const swell = k * k * (3 - 2 * k);
  const h = LINE_H + (BAR_H - LINE_H) * swell;
  const css = [
    `${FILL} { top: auto !important; bottom: 0 !important; height: ${h}px !important; }`,
    // 裁切层里的深色章节名：细线盖不到字的时候藏起来，免得露出字母的下伸部分
    `${FILL} > div:last-child { top: auto !important; bottom: 0 !important; color: ${h > LINE_H ? theme.bg : 'transparent'} !important; }`,
  ].join('\n');
  return <style>{css}</style>;
};
