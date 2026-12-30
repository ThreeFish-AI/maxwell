import { spawnSync } from "node:child_process";
import { existsSync, mkdirSync, mkdtempSync, readFileSync, realpathSync, rmSync, writeFileSync } from "node:fs";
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
    for (const page of ["", "maxwell/readme", "maxwell/concepts/framework"]) {
      put(path.join(out, page, "index.html"), `real ${page}`);
    }
  });
  afterEach(() => {
    rmSync(tmp, { recursive: true, force: true });
  });

  it("给每个旧网址写一页：自动跳、canonical、能点的链接、不让收录，#段落原样带上", async () => {
    const rows = await table({
      "/maxwell/old/a": "/maxwell/concepts/framework",
      "/maxwell/old/b": "/maxwell/readme#去哪找什么",
    });

    expect(await writeRedirects(rows, out)).toBe(2);

    const a = readFileSync(path.join(out, "maxwell/old/a/index.html"), "utf8");
    expect(a).toContain('<meta http-equiv="refresh" content="0; url=/maxwell/concepts/framework/">');
    expect(a).toContain('<link rel="canonical" href="/maxwell/concepts/framework/">');
    expect(a).toContain('<a href="/maxwell/concepts/framework/">');
    expect(a).toContain('<meta name="robots" content="noindex">');
    const b = readFileSync(path.join(out, "maxwell/old/b/index.html"), "utf8");
    expect(b).toContain("url=/maxwell/readme/#去哪找什么");
    expect(b).toContain('<a href="/maxwell/readme/#去哪找什么">');
    expect(b).toContain('<link rel="canonical" href="/maxwell/readme/">');
  });

  it("要去的页不存在：点名那个网址，一页都不写", async () => {
    const rows = await table({
      "/maxwell/old/a": "/maxwell/concepts/framework",
      "/maxwell/old/b": "/maxwell/zz-nowhere",
    });

    await expect(writeRedirects(rows, out)).rejects.toThrow("要去的页不存在：/maxwell/zz-nowhere");
    expect(existsSync(path.join(out, "maxwell/old/a"))).toBe(false);
  });

  it("键是一个真页面的网址：点名并停下，真页面原样不动", async () => {
    const rows = await table({ "/maxwell/concepts/framework": "/maxwell/readme" });

    await expect(writeRedirects(rows, out)).rejects.toThrow(
      "键是一个真页面的网址，跳转页会盖掉它：/maxwell/concepts/framework",
    );
    expect(readFileSync(path.join(out, "maxwell/concepts/framework/index.html"), "utf8")).toBe(
      "real maxwell/concepts/framework",
    );
  });

  it.each([
    [{ "/a/../b": "/maxwell/readme" }],
    [{ "a": "/maxwell/readme" }],
    [{ "/a": "https://example.com/" }],
    [{ "/a": "//example.com/" }],
    [{ "/a": '/x"><script>' }],
    [{ "/a": "/maxwell/readme", "/a/": "/maxwell/readme" }],
  ])("写法不对的表读不进来：%j", async (rows) => {
    await expect(table(rows)).rejects.toThrow("跳转表写错了");
  });

  it("同一个旧网址原样写两遍：点名", async () => {
    put(
      path.join(tmp, "redirects.json"),
      '{\n  "/maxwell/old/a": "/maxwell/readme",\n  "/maxwell/old/a": "/maxwell/concepts/framework"\n}\n',
    );

    await expect(loadRedirects(path.join(tmp, "redirects.json"))).rejects.toThrow(
      "同一个旧网址写了两次：/maxwell/old/a",
    );
  });

  it("仓库里的表读得进来；空表也行，一页都不写", async () => {
    await expect(loadRedirects(path.join(wikiRoot, "redirects.json"))).resolves.toBeInstanceOf(Array);
    expect(await writeRedirects(await table({}), out)).toBe(0);
  });

  it("构建前那一步缺一个目标页就以退出码 1 停下", () => {
    // 脚本只认自己上一层的 redirects.json，所以连脚本一起抄进临时目录：仓库里那张表空着也测得到。
    // 临时目录要写真实路径，隔着软链接（macOS 的 /var）脚本认不出自己是被直接跑的。
    const root = path.join(realpathSync(tmp), "wiki");
    for (const name of ["redirects.mjs", "sync-assets.mjs"]) {
      put(path.join(root, "scripts", name), readFileSync(path.join(wikiRoot, "scripts", name), "utf8"));
    }
    put(
      path.join(root, "redirects.json"),
      JSON.stringify({ "/maxwell/old/a": "/maxwell/concepts/framework#x", "/maxwell/old/b": "/maxwell/readme/" }),
    );
    const check = (...slugs: string[]) => {
      const entry_slug_to_id = Object.fromEntries(slugs.map((slug) => [slug, "x"]));
      put(path.join(root, "content/index.json"), JSON.stringify({ pubs: { maxwell: { entry_slug_to_id } } }));
      return spawnSync(process.execPath, [path.join(root, "scripts/redirects.mjs"), "check"], {
        env: { ...process.env, WIKI_CONTENT_DIR: path.join(root, "content") },
        encoding: "utf8",
      });
    };

    const full = check("readme", "concepts/framework");
    expect(full.status).toBe(0);
    expect(full.stdout).toContain("跳转表 2 条查过了");
    const missing = check("readme");
    expect(missing.status).toBe(1);
    expect(missing.stderr).toContain("要去的页不存在：/maxwell/concepts/framework");
  }, 30_000);

  it("package.json 的两个钩子：构建前查表，搜索索引建完再写跳转页", () => {
    const { scripts } = JSON.parse(readFileSync(path.join(wikiRoot, "package.json"), "utf8"));

    expect(scripts.prebuild).toContain("node scripts/redirects.mjs check");
    expect(scripts.postbuild).toContain("pagefind --site out && node scripts/redirects.mjs write");
  });

  it("构建前按内容包查：首页、publication 根、图谱页、文章和目录都算真页面", async () => {
    put(
      path.join(tmp, "content/index.json"),
      JSON.stringify({ pubs: { maxwell: { entry_slug_to_id: { concepts: "1", "concepts/framework": "2" } } } }),
    );
    const pages = await packPages(path.join(tmp, "content"));

    expect([...pages].sort()).toEqual([
      "/",
      "/maxwell",
      "/maxwell/concepts",
      "/maxwell/concepts/framework",
      "/maxwell/graph",
    ]);
    const rows = await table({ "/maxwell/old": "/maxwell/concepts/framework#x" });
    expect(problems(rows, pages)).toEqual([]);
  });
});
