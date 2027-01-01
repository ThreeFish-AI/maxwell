/** 快片：几分钟出一版，给主人先看内容、节奏、字幕和声音。走位和时间跟正片一样，只是灯少、尺寸小。灯数、尺寸和角上那句话写在 quick.json，命令是 pipeline.py render --quick。 */
import React from 'react';
import {useLang} from '../i18n';
import {SERIF} from './fonts';
import quick from './quick.json';
import {hex, look} from './tokens';

export const QUICK = {lamps: quick.lamps, res: quick.res};
/** 右上角一直挂着的那句话，免得跟正片弄混。 */
export const QuickMark: React.FC = () => (
  <div style={{position: 'absolute', top: 36, right: look.margin / 2, padding: '8px 22px', borderRadius: 12, background: hex('ink'), color: hex('light'), fontFamily: SERIF, fontWeight: 600, fontSize: look.type.min.read, lineHeight: 1.3, whiteSpace: 'nowrap'}}>{quick.mark[useLang()]}</div>
);
