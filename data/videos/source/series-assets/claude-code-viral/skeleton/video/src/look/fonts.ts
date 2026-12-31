/** 全片两种字：中文和标题用宋体，代码用等宽。拉丁字母走 opsz 那一版，按 60 像素以上画，才是标题用的窄身字形。 */
import '@fontsource-variable/noto-serif-sc/wght.css';
import '@fontsource-variable/source-serif-4/opsz.css';
import '@fontsource/ibm-plex-mono/500.css';

const FAMILY = ['Source Serif 4 Variable', 'Noto Serif SC Variable', 'IBM Plex Mono'];
export type Face = 'text' | 'code';
export const SERIF = "'Source Serif 4 Variable', 'Noto Serif SC Variable', serif";
export const MONO = "'IBM Plex Mono', monospace";
export const face = (f: Face, px: number) => (f === 'code' ? `500 ${px}px ${MONO}` : `600 ${px}px ${SERIF}`);

/** 画布不会等字体，全部切片先装好再动手。 */
export const loadFonts = async () => {
  const all = [...document.fonts].filter((f) => FAMILY.includes(f.family.replace(/["']/g, '')));
  if (all.length < 100) {
    throw new Error(`字体没装全，只有 ${all.length} 片`);
  }
  await Promise.all(all.map((f) => f.load()));
};
