declare module '*.svg' {
  const url: string;
  export default url;
}
declare module '@fontsource-variable/noto-serif-sc/wght.css';
declare module '@fontsource-variable/source-serif-4/opsz.css';
declare module '@fontsource/ibm-plex-mono/500.css';
declare module 'react-dom/server' {
  export const renderToStaticMarkup: (x: unknown) => string;
}
