/** 画风的数值只有 look.json 一份，这里只加上类型。 */
import look from './look.json';

export {look};
/** 颜色只认名字，场景里写不进色号。 */
export type Ink = keyof typeof look.color;
export const hex = (c: Ink): string => look.color[c];
export type P3 = [number, number, number];
export type UV = [number, number];
/** 中英两版的字。 */
export type Pair = {zh: string; en: string};
