#!/usr/bin/env node
/**
 * redirects.mjs：旧网址的跳转页。
 *
 * 表在 `apps/wiki/redirects.json`，键是旧网址，值是要去的站内路径，都带前导斜杠，值可以带 `#段落`。
 *
 *   node scripts/redirects.mjs check   构建前查表（prebuild）：要去的页不存在、键是一个真页面的网址，停下来点名。
 *   node scripts/redirects.mjs write   构建和搜索索引之后写跳转页（postbuild）：pagefind 索引里没有它们。
 *
 * 只有内容包是生成出来的才查表和写页；仓库里的样例内容没有这些页，直接跳过。
 */
import { existsSync, readdirSync } from "node:fs";
import { mkdir, readFile, writeFile } from "node:fs/promises";
import path from "node:path";
import process from "node:process";
import { fileURLToPath, pathToFileURL } from "node:url";

import { resolveContentDir } from "./sync-assets.mjs";

const __filename = fileURLToPath(import.meta.url);
const wikiRoot = path.resolve(path.dirname(__filename), "..");

/** `/a/b/` 归一成 `/a/b`，根是 `/`。 */
const trimSlash = (url) => url.replace(/(?<=.)\/+$/, "");

/** 段里不许有空段、`.`、`..`、反斜杠、空白和引号尖括号：键会变成磁盘路径，值会写进 HTML。 */
const badPath = (url) =>
  !url.startsWith("/") ||
  url.startsWith("//") ||
  /[\s"'<>\\?#\0]/.test(url) ||
  (url !== "/" && url.slice(1).split("/").some((seg) => ["", ".", ".."].includes(seg)));

const splitTarget = (value) => {
  const at = value.indexOf("#");
  return at < 0 ? [trimSlash(value), ""] : [trimSlash(value.slice(0, at)), value.slice(at + 1)];
};

/** 读表：一个对象，键和值都是站内绝对路径。写错的地方一次列全。 */
export async function loadRedirects(file) {
  let table;
  let text;
  try {
    text = await readFile(file, "utf8");
    table = JSON.parse(text);
  } catch (err) {
    throw new Error(`跳转表读不出来：${file}（${err.message}）`);
  }
  if (!table || typeof table !== "object" || Array.isArray(table)) {
    throw new Error(`跳转表要写成一个对象，键是旧网址：${file}`);
  }
  const seen = new Set();
  const wrong = [];
  const rows = [];
  // JSON.parse 对原样写两遍的键只留最后一个，要从原文里数。后面带冒号的字符串只有键。
  const written = new Set();
  for (const [, from] of text.matchAll(/"((?:[^"\\]|\\.)*)"\s*:/g)) {
    if (written.has(from)) wrong.push(`同一个旧网址写了两次：${from}`);
    written.add(from);
  }
  for (const [from, to] of Object.entries(table)) {
    const key = trimSlash(from);
    if (typeof to !== "string" || badPath(key) || key === "/") {
      wrong.push(`写法不对：${from}`);
      continue;
    }
    const [goal, frag] = splitTarget(to);
    if (badPath(goal) || /[\s"'<>\\]/.test(frag)) wrong.push(`要去的地址写法不对：${from} → ${to}`);
    else if (seen.has(key)) wrong.push(`同一个旧网址写了两次：${key}`);
    seen.add(key);
    rows.push({ key, goal, frag });
  }
  if (wrong.length) throw new Error(`跳转表写错了：\n${wrong.join("\n")}`);
  return rows;
}

/** 内容包里会生成页面的网址：首页、各 publication 的根和图谱页、每一条文章和目录。 */
export async function packPages(contentDir) {
  const index = JSON.parse(await readFile(path.join(contentDir, "index.json"), "utf8"));
  const pages = new Set(["/"]);
  for (const [slug, pub] of Object.entries(index.pubs)) {
    pages.add(`/${slug}`).add(`/${slug}/graph`);
    for (const entry of Object.keys(pub.entry_slug_to_id)) pages.add(`/${slug}/${entry}`);
  }
  return pages;
}

/** `out/` 里已经有的网址。 */
export function builtPages(outDir) {
  const dirs = readdirSync(outDir, { recursive: true })
    .filter((name) => path.basename(name) === "index.html")
    .map((name) => path.dirname(name));
  return new Set(dirs.map((dir) => (dir === "." ? "/" : `/${dir.split(path.sep).join("/")}`)));
}

/** 表跟现有页面对不上的地方，一行一处。 */
export function problems(rows, pages) {
  return rows.flatMap(({ key, goal }) => [
    ...(pages.has(key) ? [`键是一个真页面的网址，跳转页会盖掉它：${key}`] : []),
    ...(pages.has(goal) ? [] : [`要去的页不存在：${goal}（旧网址 ${key}）`]),
  ]);
}

const escapeHtml = (text) =>
  text.replace(/[&<>"']/g, (c) => `&#${c.charCodeAt(0)};`);

/** 一张跳转页。浏览器不自动跳时，正文里的链接还能点。 */
export function redirectHtml(goal, frag) {
  const page = escapeHtml(`${goal}/`.replace(/\/\/$/, "/"));
  const url = frag ? `${page}#${escapeHtml(frag)}` : page;
  return `<!doctype html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="color-scheme" content="light dark">
<meta name="robots" content="noindex">
<meta http-equiv="refresh" content="0; url=${url}">
<link rel="canonical" href="${page}">
<title>这一页搬走了</title>
</head>
<body>
<p>这一页搬走了。浏览器没有自动跳转的话，<a href="${url}">点这里去新页面</a>。</p>
</body>
</html>
`;
}

/** 查过一遍再写：任何一条对不上，一页都不写。返回写了几页。 */
export async function writeRedirects(rows, outDir) {
  const wrong = problems(rows, builtPages(outDir));
  if (wrong.length) throw new Error(`跳转表写错了：\n${wrong.join("\n")}`);
  for (const { key, goal, frag } of rows) {
    const dir = path.join(outDir, ...key.slice(1).split("/"));
    await mkdir(dir, { recursive: true });
    await writeFile(path.join(dir, "index.html"), redirectHtml(goal, frag), { flag: "wx" });
  }
  return rows.length;
}

async function main(mode) {
  if (mode !== "check" && mode !== "write") throw new Error("用法：node scripts/redirects.mjs check|write");
  const contentDir = resolveContentDir();
  if (path.resolve(contentDir) === path.join(wikiRoot, "content.fixture") || !existsSync(contentDir)) {
    console.log("[redirects] 用的是仓库里的样例内容，跳过跳转页。");
    return;
  }
  const rows = await loadRedirects(path.join(wikiRoot, "redirects.json"));
  if (mode === "check") {
    const wrong = problems(rows, await packPages(contentDir));
    if (wrong.length) throw new Error(`跳转表写错了：\n${wrong.join("\n")}`);
    console.log(`[redirects] 跳转表 ${rows.length} 条查过了。`);
  } else {
    console.log(`[redirects] 写了 ${await writeRedirects(rows, path.join(wikiRoot, "out"))} 个跳转页 → out/`);
  }
}

// 仅直接运行时执行 main（单测 import 时不执行）。
const invokedDirectly =
  process.argv[1] && pathToFileURL(path.resolve(process.argv[1])).href === pathToFileURL(__filename).href;
if (invokedDirectly) {
  main(process.argv[2]).catch((err) => {
    console.error(`[redirects] ERROR: ${err.message}`);
    process.exit(1);
  });
}
