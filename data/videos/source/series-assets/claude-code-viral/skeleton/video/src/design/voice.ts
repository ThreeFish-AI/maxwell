/** 配音落点数据：每行的 [起句静音秒, 发声秒]，按句 id 查。由 script/voice-onsets.py 生成，不手改。
 *  还没配音时是空的，词级落点先按片长估。 */
export const VOICE: Record<'zh' | 'en', Record<string, [number, number, ...[number, number][]]>> = {zh: {}, en: {}};
