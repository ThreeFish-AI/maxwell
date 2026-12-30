import type { NextConfig } from "next";

/**
 * 纯静态导出配置（Independent Deployment）
 *
 * 站点完全静态化为 `out/`（HTML/CSS/JS），由任意静态托管（nginx /
 * static-web-server / CDN / GitHub Pages）提供服务，运行时不需要服务端。内容来自
 * `content/`（由 `scripts/sync-wiki-content.sh` 从文件生成，不入 git）。
 *
 * - `output: "export"`：没有 server runtime 和 API routes；搜索用 Pagefind
 *   （构建时索引、浏览器端运行）。
 * - `trailingSlash: true`：为 catch-all 路由 `[...entrySlug]` 产出目录式 HTML
 *   （`/pub/entry/`），对静态托管更友好（避免刷新 404）。
 * - `images.unoptimized: true`：静态导出用不了 next/image optimization，图片直链。
 *   内容根的 `assets/` 由 prebuild/predev 钩子 `scripts/sync-assets.mjs` 镜像到
 *   `public/assets/`，next build 再复制进 `out/assets/`。
 */
/**
 * 稳定 buildId：默认 Next 每次构建生成随机 buildId（注入 __next.*.txt / 404 等），
 * 致「内容未变也产生差异」，破坏 Pages 发布的幂等（每次 publish 都 noise commit）。
 * 这里把 buildId 绑定到内容包各 publication 的 (slug,id,version) —— 仅当真实内容
 * 重新发布（version 递增）时变化；纯重跑导出/构建保持幂等（不取 generated_at 时间戳）。
 * content 缺失（fixture 兜底）时用固定回退值。
 */
function stableBuildId(): string {
  try {
    const fs = require("node:fs");
    const path = require("node:path");
    const crypto = require("node:crypto");
    const base = process.env.WIKI_CONTENT_DIR
      ? path.resolve(process.env.WIKI_CONTENT_DIR)
      : (() => {
          const real = path.join(process.cwd(), "content");
          return fs.existsSync(path.join(real, "index.json"))
            ? real
            : path.join(process.cwd(), "content.fixture");
        })();
    const idx = JSON.parse(fs.readFileSync(path.join(base, "index.json"), "utf8"));
    // 仅取内容版本标识（剔除 generated_at 等 wall-clock 字段），保证内容不变则 id 不变。
    const pubs = (idx.publications || [])
      .map((p: { slug: string; id: string; version: number }) => `${p.slug}:${p.id}:${p.version}`)
      .sort();
    const hash = crypto.createHash("sha256").update(JSON.stringify(pubs)).digest("hex");
    return `wiki-${hash.slice(0, 16)}`;
  } catch {
    return "wiki-fixture";
  }
}

// `output: "export"` 仅生产构建（next build / 静态导出）需要；dev（next dev）下保留
// 它会强制 SSG 路由严格化（generateStaticParams 须枚举所有 param），致 dev server 把
// public/ 静态文件请求（如 /assets/{doc}/{file}）误派给 catch-all 路由并 500（PDF
// Fidelity Patrol inner-loop 图片渲染即受此害）。dev 下不设 output，public/ 走 next 原生
// 静态服务即可靠；生产构建 NODE_ENV=production 不变，静态导出行为零变化。
const isStaticExport = process.env.NODE_ENV === "production";

const nextConfig: NextConfig = {
  ...(isStaticExport ? { output: "export" as const } : {}),
  trailingSlash: true,
  images: {
    unoptimized: true,
  },
  generateBuildId: stableBuildId,
  // 关掉 next 默认替 AI 助手做的两件事：agentRules 会让 next dev 往本目录写 AGENTS.md；
  // agentUpgrade 也写，还会在装着的版本有安全公告时，让 AI 助手环境里的 dev 和 build 隔次退出 1。
  agentRules: false,
  experimental: {
    agentUpgrade: false,
  },
};

export default nextConfig;
