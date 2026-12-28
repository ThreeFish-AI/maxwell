import { spawnSync } from "node:child_process";
import { existsSync, mkdirSync, mkdtempSync, readFileSync, rmSync, writeFileSync } from "node:fs";
import os from "node:os";
import path from "node:path";
import { fileURLToPath } from "node:url";

import { afterEach, beforeEach, describe, expect, it } from "vitest";

import { loadRedirects, packPages, problems, writeRedirects } from "../../../scripts/redirects.mjs";

const wikiRoot = path.resolve(path.dirname(fileURLToPath(import.meta.url)), "../../..");

describe("redirects", () => {
  let tmp: string;
  let out: string;

  const put = (file: string, text: string) => {
    mkdirSync(path.dirname(file), { recursive: true });
    writeFileSync(file, text);
  };
  const table = async (rows: Record<string, string>) => {
    put(path.join(tmp, "redirects.json"), JSON.stringify(rows));
    return loadRedirects(path.join(tmp, "redirects.json"));
  };

  beforeEach(() => {
    tmp = mkdtempSync(path.join(os.tmpdir(), "redirects-"));
    out = path.join(tmp, "out");
    for (const page of ["", "negentropy/readme", "negentropy/concepts/framework"]) {
      put(path.join(out, page, "index.html"), `real ${page}`);
    }
  });
  afterEach(() => {
    rmSync(tmp, { recursive: true, force: true });
  });

  it("给每个旧网址写一页：自动跳、canonical、能点的链接、不让收录，#段落原样带上", async () => {
    const rows = await table({
      "/negentropy/old/a": "/negentropy/concepts/framework",
      "/negentropy/old/b": "/negentropy/readme#去哪找什么",
    });

    expect(await writeRedirects(rows, out)).toBe(2);

    const a = readFileSync(path.join(out, "negentropy/old/a/index.html"), "utf8");
    expect(a).toContain('<meta http-equiv="refresh" content="0; url=/negentropy/concepts/framework/">');
    expect(a).toContain('<link rel="canonical" href="/negentropy/concepts/framework/">');
    expect(a).toContain('<a href="/negentropy/concepts/framework/">');
    expect(a).toContain('<meta name="robots" content="noindex">');
    const b = readFileSync(path.join(out, "negentropy/old/b/index.html"), "utf8");
    expect(b).toContain("url=/negentropy/readme/#去哪找什么");
    expect(b).toContain('<a href="/negentropy/readme/#去哪找什么">');
    expect(b).toContain('<link rel="canonical" href="/negentropy/readme/">');
  });

  it("要去的页不存在：点名那个网址，一页都不写", async () => {
    const rows = await table({
      "/negentropy/old/a": "/negentropy/concepts/framework",
      "/negentropy/old/b": "/negentropy/zz-nowhere",
    });

    await expect(writeRedirects(rows, out)).rejects.toThrow("要去的页不存在：/negentropy/zz-nowhere");
    expect(existsSync(path.join(out, "negentropy/old/a"))).toBe(false);
  });

  it("键是一个真页面的网址：点名并停下，真页面原样不动", async () => {
    const rows = await table({ "/negentropy/concepts/framework": "/negentropy/readme" });

    await expect(writeRedirects(rows, out)).rejects.toThrow(
      "键是一个真页面的网址，跳转页会盖掉它：/negentropy/concepts/framework",
    );
    expect(readFileSync(path.join(out, "negentropy/concepts/framework/index.html"), "utf8")).toBe(
      "real negentropy/concepts/framework",
    );
  });

  it.each([
    [{ "/a/../b": "/negentropy/readme" }],
    [{ "a": "/negentropy/readme" }],
    [{ "/a": "https://example.com/" }],
    [{ "/a": "//example.com/" }],
    [{ "/a": '/x"><script>' }],
    [{ "/a": "/negentropy/readme", "/a/": "/negentropy/readme" }],
  ])("写法不对的表读不进来：%j", async (rows) => {
    await expect(table(rows)).rejects.toThrow("跳转表写错了");
  });

  it("同一个旧网址原样写两遍：点名", async () => {
    put(
      path.join(tmp, "redirects.json"),
      '{\n  "/negentropy/old/a": "/negentropy/readme",\n  "/negentropy/old/a": "/negentropy/concepts/framework"\n}\n',
    );

    await expect(loadRedirects(path.join(tmp, "redirects.json"))).rejects.toThrow(
      "同一个旧网址写了两次：/negentropy/old/a",
    );
  });

  it("构建前那一步缺一个目标页就以退出码 1 停下", () => {
    const table: Record<string, string> = JSON.parse(readFileSync(path.join(wikiRoot, "redirects.json"), "utf8"));
    // 表里的写法脚本会归一（段落、尾斜杠），这里照着归一。
    const goals = [...new Set(Object.values(table).map((to) => to.split("#")[0].replace(/(?<=.)\/+$/, "")))];
    // 首页和 publication 根不管内容包里有没有都算真页面，缺页那次要挑一个带子路径的。
    const dropped = goals.find((url) => url.split("/").length > 2)!;
    const check = (present: string[]) => {
      const pubs: Record<string, { entry_slug_to_id: Record<string, string> }> = {};
      for (const [pub, ...slug] of present.map((url) => url.slice(1).split("/"))) {
        (pubs[pub] ??= { entry_slug_to_id: {} }).entry_slug_to_id[slug.join("/")] = "x";
      }
      put(path.join(tmp, "content/index.json"), JSON.stringify({ pubs }));
      return spawnSync(process.execPath, [path.join(wikiRoot, "scripts/redirects.mjs"), "check"], {
        env: { ...process.env, WIKI_CONTENT_DIR: path.join(tmp, "content") },
        encoding: "utf8",
      });
    };

    expect(check(goals).status).toBe(0);
    const missing = check(goals.filter((url) => url !== dropped));
    expect(missing.status).toBe(1);
    expect(missing.stderr).toContain(`要去的页不存在：${dropped}`);
  }, 30_000);

  it("package.json 的两个钩子：构建前查表，搜索索引建完再写跳转页", () => {
    const { scripts } = JSON.parse(readFileSync(path.join(wikiRoot, "package.json"), "utf8"));

    expect(scripts.prebuild).toContain("node scripts/redirects.mjs check");
    expect(scripts.postbuild).toContain("pagefind --site out && node scripts/redirects.mjs write");
  });

  it("构建前按内容包查：首页、publication 根、图谱页、文章和目录都算真页面", async () => {
    put(
      path.join(tmp, "content/index.json"),
      JSON.stringify({ pubs: { negentropy: { entry_slug_to_id: { concepts: "1", "concepts/framework": "2" } } } }),
    );
    const pages = await packPages(path.join(tmp, "content"));

    expect([...pages].sort()).toEqual([
      "/",
      "/negentropy",
      "/negentropy/concepts",
      "/negentropy/concepts/framework",
      "/negentropy/graph",
    ]);
    const rows = await table({ "/negentropy/old": "/negentropy/concepts/framework#x" });
    expect(problems(rows, pages)).toEqual([]);
  });
});
