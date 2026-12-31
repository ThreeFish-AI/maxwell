import type {Acts} from '../look';
import {P0EnterKey} from './P0EnterKey';
import {P1NoHands} from './P1NoHands';
import {P2LoopSignals} from './P2LoopSignals';
import {P3WhenToStop} from './P3WhenToStop';
import {P4Closing} from './P4Closing';

/** 每幕一条：幕码 → 这一幕的镜头表。 */
export const SCENES: Acts = {P0: P0EnterKey, P1: P1NoHands, P2: P2LoopSignals, P3: P3WhenToStop, P4: P4Closing};
