/** 画风的唯一出口。集里的代码只从这里引，不直接进 look/ 里面的文件。 */
export {above, cam, proj, travel, unproj} from './camera';
export type {Cam, Move} from './camera';
export {Ask, Bubble, Chat, claude, Cord, Laptop, plug, pointer, Sign, socket, tag, TRAY, tray} from './cast';
export type {Msg} from './cast';
export type {Clock} from './clock';
export {Film} from './Film';
export type {Act, Acts, Build, FilmProps, Show} from './Film';
export {bar, box, extrude, hook, lathe, mesh, plate, print, put, rope, sheet, stage, text, wide} from './kit';
export type {Pen} from './kit';
export {add3, bez, blink, clamp, during, glide, into, mix, mix3, nudge, out, press, soft, spaced, typed} from './move';
export type {Card, Name, Row} from './overlay';
export {basket, breaker, carton, enter, Flip, guard, hang, hung, keycap, loupe, paper, script} from './props';
export type {Line} from './props';
export {QUICK, QuickMark} from './quick';
export type {Ink, P3, Pair, UV} from './tokens';
