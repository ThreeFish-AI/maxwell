import type {Acts} from '../look';
import {P0EnterKey} from './P0EnterKey';
import {P1ModelAlone} from './P1ModelAlone';
import {P2Harness} from './P2Harness';
import {P3Loop} from './P3Loop';
import {P4Closing} from './P4Closing';

/** 每幕一条：幕码 → 这一幕的镜头表。 */
export const SCENES: Acts = {P0: P0EnterKey, P1: P1ModelAlone, P2: P2Harness, P3: P3Loop, P4: P4Closing};
