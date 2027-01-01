/** 网页那一层算指纹之前先过一遍：标签里的小数（位置、透明度）取整，差在浮点尾数上不算变；标签中间的字是给人看的，一个字符都不动。
 *  单独一个文件，不引别的，测试不装依赖就能直接跑它。 */
export const steady = (html: string): string => html.replace(/<[^>]*>/g, (tag) => tag.replace(/-?\d+\.\d+(?:e[-+]?\d+)?/g, (x) => String(Math.round(Number(x) * 1024))));
