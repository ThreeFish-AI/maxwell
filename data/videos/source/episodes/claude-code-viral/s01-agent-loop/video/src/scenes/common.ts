/** 第一集反复用到的字。命令和文件名是本集举的例子；代码和工具名是课程第 1、2 章里的原句。 */
import type {Clock, Msg, Pair} from '../look';

export const [FILE, FILES, HELLO] = ['hello.py', 'hello.py  notes.txt', 'Hello, World!'];
export const [LS, PY] = ['ls', `python ${FILE}`];
/** 你说的那一句，全片只有这一句任务。 */
export const ask = (c: Clock): Msg => ({from: 'you', size: {zh: 0.97, en: 1.1}[c.lang], lines: {zh: ['看看文件夹里有什么，', '再把里面的程序跑一遍'], en: ["See what's in this", 'folder, then run', 'the program inside']}[c.lang]});
export const says = (cmd: string): Msg => ({from: 'claude', lines: [cmd]});
export const gives = (out: string): Msg => ({from: 'pc', lines: [out]});
/** 最后回你的那句话，是人话，不是命令。 */
export const done = (c: Clock): Msg => ({from: 'claude', lines: [c.t({zh: '跑通了', en: 'It works'})], code: false});

export const YOU: Pair = {zh: '你', en: 'You'};
export const CHAT: Pair = {zh: '对话', en: 'Chat'};
export const LOG: Pair = {zh: '对话记录', en: 'Conversation'};
export const CALL: Pair = {zh: '工具调用', en: 'Tool call'};
export const TOOLS: Pair = {zh: '能用的工具', en: 'Tools'};
/** 批准卡：问一句，两个按钮。 */
export const ALLOW: [Pair, Pair, Pair] = [{zh: '允许运行吗？', en: 'Allow this?'}, {zh: '拒绝', en: 'Deny'}, {zh: '允许', en: 'Allow'}];
/** 第 1 章只有一个工具，第 2 章加到五个。 */
export const KIT = ['bash', 'read_file', 'write_file', 'edit_file', 'glob'];

/** agent_loop 的几句，去掉缩进连成一行，印在线皮上。 */
export const PRINTED = ['while True:', 'response = client.messages.create(', 'messages.append({"role": "assistant", "content": response.content})', 'if not tool_calls:', 'return', 'output = run_bash(block.input["command"])', 'messages.append({"role": "user", "content": results})'].join('   ') + '   ';
