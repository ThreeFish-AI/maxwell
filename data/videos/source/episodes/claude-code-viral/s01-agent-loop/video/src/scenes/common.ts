/** 第一集反复用到的字：命令、文件名、代码。命令是本集举的例子；代码是课程 s01 里 code.py 的原句。 */
import type {Msg, Pair} from '../look';

export const CMD = 'find . -name "*.py"';
export const FILES = ['./utils.py', './main.py', './tests/test_main.py'];
export const ASK: Msg = {from: 'you', lines: ['List all Python files', 'in this directory']};
export const CALL: Msg = {from: 'claude', lines: [CMD]};
export const OUT: Msg = {from: 'pc', lines: FILES};
/** 不用读内容的一段结果。 */
export const ANY = [9.4, 6.8, 8.2];
export const DONE: Pair = {zh: '找到 3 个 Python 文件', en: 'Found 3 Python files'};

export const CHAT: Pair = {zh: '对话', en: 'Chat'};
export const YOU: Pair = {zh: '你', en: 'You'};
export const MODEL: Pair = {zh: '模型', en: 'Model'};
export const PROGRAM: Pair = {zh: '程序', en: 'Program'};
export const COMPUTER: Pair = {zh: '电脑', en: 'Computer'};
export const HAS: Pair = {zh: '有调用', en: 'Has a call'};
export const NONE: Pair = {zh: '没有调用', en: 'No call'};

/** agent_loop 的几句，去掉缩进连成一行，印在线皮上。 */
export const PRINTED = ['while True:', 'response = client.messages.create(', 'messages.append({"role": "assistant", "content": response.content})', 'if not tool_calls:', 'return', 'output = run_bash(block.input["command"])', 'messages.append({"role": "user", "content": results})'].join('   ') + '   ';
