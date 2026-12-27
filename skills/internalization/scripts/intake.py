"""收录：把 PDF 或网页变成语料库里的一个文件夹，核对过才入库，入库后要真的搜得到才算成。

  intake.py pdf <本地路径或网址> --slug 名字 [--title 标题] [--url 出处] [--engine mineru]
  intake.py web <网址> --slug 名字 [--title 标题] [--html 浏览器存下来的网页]
  intake.py redo 名字 --pages 11-16 [--engine docling]
  intake.py add 名字 --ask "中文问法" "english terms" [--replace]
  intake.py tools [--install]        转换环境装没装好；--install 照 apps/perceives/uv.lock 装

pdf、web、redo 只写进暂存区 data/staging/<名字>/ 并打印核对结果；add 才搬进 corpus/。
redo 只重跑几页、接回原位：挨个试引擎取最好的，伤到别的页就不换；已入库的先抄一份到暂存区再改。
PDF 每 40 页转一段，排队跑：一段一到几分钟，内存峰值约 3.6 GB。只转可信来源的 PDF。
转换程序跑家目录 apps/perceives/src 的代码，它要的包装在家目录外（默认 ~/.local/share/attention/perceives/，MAXWELL_PERCEIVES_ENV 换地方）。
"""
import argparse, contextlib, datetime as dt, fcntl, hashlib, html.parser, json, os, pathlib, re, shutil, signal, subprocess, sys, tempfile

HERE = pathlib.Path(__file__).resolve()
sys.path[:0] = [str(HERE.parent), str(HERE.parents[2] / "perception/scripts")]
sys.dont_write_bytecode = True
import kb, pdfcheck, sandbox, web

STAGING = kb.DATA / "staging"
PERCEIVES = kb.HOME / "apps/perceives"
ENV = pathlib.Path(os.environ.get("MAXWELL_PERCEIVES_ENV") or "~/.local/share/attention/perceives").expanduser()  # 里面是 .venv、python 和 lock.sha256
INSTALL = "python3 skills/internalization/scripts/intake.py tools --install"
PARTS = ("lock.sha256", ".venv", "python")  # 一份装好的环境，按换目录时挪开的顺序
MARK = b"maxwell perceives env\n"  # 写进 ENV/.lock：这个目录归本脚本管
CLI = "import sys; sys.path.insert(0, sys.argv.pop(1)); from negentropy.perceives.cli.app import app; sys.argv[0] = 'perceives'; app()"
KEEP = ("PATH", "HOME", "TMPDIR", "LANG", "HF_HOME")
PROXIES = ("HTTPS_PROXY", "HTTP_PROXY", "NO_PROXY")  # 大小写两种写法都认、都给
STEP = 40
SLOW = 15  # mineru 一页约 30 秒，转换器给它一段 600 秒，超时就是空的
CUT = "import sys, fitz; src, out, a, b = sys.argv[1:]; d = fitz.open(); d.insert_pdf(fitz.open(src), from_page=int(a), to_page=int(b) - 1); d.save(out)"
ENGINES = ("docling", "auto", "pymupdf")  # 只重跑几页时按这个顺序试；整篇一律 auto
METHODS = (*ENGINES, "mineru", "pypdf")
PICTURES = ((".png", rb"\x89PNG\r\n\x1a\n"), (".jpg", rb"\xff\xd8\xff"), (".gif", rb"GIF8[79]a"), (".webp", rb"RIFF.{4}WEBP"), (".avif", rb".{4}ftypavi[fs]"),
            (".svg", rb"(?:\xef\xbb\xbf)?\s*(?:<\?xml[^>]*>\s*)?(?:<!--.*?-->\s*|<!DOCTYPE\s+svg[^>]*>\s*)*<svg[\s>]"))


def fetch(url, limit):
    """只取公网上的，见 web.py。"""
    try: return web.get(url, 60, limit)
    except OSError as e: raise SystemExit(f"没下载 {url}：{e}")


def picture(data):
    """看内容认图片，回扩展名；不是图片回 None。网址写着 .png，回来的可能是个网页。"""
    return next((ext for ext, head in PICTURES if re.match(head, data, re.S | re.I)), None)


def env_problem(home=None):
    """转换环境缺什么，装好了回 None。home 换个家目录查（自检用）。"""
    lock = (home or kb.HOME) / "apps/perceives/uv.lock"
    if not lock.is_file(): return f"没有 {lock}，转换程序的代码不在家目录里"
    stamp = ENV / "lock.sha256"
    if not ((ENV / ".venv/bin/python").exists() and stamp.is_file()): return f"PDF 转换器的环境没装好（{ENV}），跑：{INSTALL}"
    if stamp.read_text().strip() != hashlib.sha256(lock.read_bytes()).hexdigest(): return f"PDF 转换器的环境跟 apps/perceives/uv.lock 对不上，跑：{INSTALL}"


def relink(new, root):
    """venv 里指向解释器的软链和 pyvenv.cfg 写的是临时文件夹 new，挪到 root 以后改过来。"""
    old = f"{new}/"
    for top in (root / ".venv", root / "python"):
        for f in top.rglob("*"):
            if f.is_symlink() and (to := os.readlink(f)).startswith(old):
                f.unlink(); f.symlink_to(f"{root}/{to.removeprefix(old)}")
    cfg = root / ".venv/pyvenv.cfg"
    cfg.write_text(cfg.read_text().replace(old, f"{root}/"))


def sealed(d):
    """d 里有没有写全了的记号。"""
    f = d / "lock.sha256"
    return not f.is_symlink() and f.is_file() and re.fullmatch(r"[0-9a-f]{64}\n?", f.read_text(errors="replace")) is not None


def installed(d, root):
    """d 里放着本脚本装好的环境：记号写全了，venv 用的解释器在 root/python 里。"""
    cfg = d / ".venv/pyvenv.cfg"
    if not sealed(d) or (d / ".venv").is_symlink() or not cfg.is_file(): return False
    home = re.search(r"(?m)^home *= *(.+)$", cfg.read_text(errors="replace"))
    return bool(home) and home[1].startswith(f"{root}/python/")


def ours(root):
    """这个目录能不能动：空的，本脚本装过的，或是装到一半的。"""
    mark = (root / ".lock").read_bytes() if (root / ".lock").is_file() else None
    if mark == MARK or {p.name for p in root.iterdir()} <= {".DS_Store", *([".lock"] if mark == b"" else [])}: return True
    return any(installed(d, root) for d in (root, *root.glob(".old-*")) if not d.is_symlink())


def put_back(old, root):
    """old 里原来那份挪回 root，记号最后放。哪样的位置被占着就停在那里：记号不能盖在半套环境上。"""
    for name in PARTS[::-1]:
        if os.path.lexists(old / name):
            if os.path.lexists(root / name): return
            (old / name).rename(root / name)


def recover(root):
    """上次换目录中途断了：原来那份连记号还在 .old-*，正式位置没记上。先放回去。"""
    if sealed(root): return
    for old in sorted(root.glob(".old-*")):
        if old.is_symlink() or not sealed(old): continue
        for name in PARTS:
            if os.path.lexists(old / name) and os.path.lexists(at := root / name):  # 正式位置上现在的是半成品
                shutil.rmtree(at) if at.is_dir() and not at.is_symlink() else at.unlink()
        return put_back(old, root)


@contextlib.contextmanager
def alone(root):
    """同一时间只许一个在装：锁住 root/.lock，拿不到就退出。"""
    with open(os.open(root / ".lock", os.O_RDWR | os.O_CREAT | os.O_NOFOLLOW, 0o600), "r+b") as f:
        try: fcntl.flock(f, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError: sys.exit(f"另一个进程正在往 {root} 装，等它装完再试")
        yield f


@contextlib.contextmanager
def stoppable(*signals):
    """这一段里收到这些信号就当退出处理，停子进程和清理都跑得到；出了这一段换回原来的处理。"""
    def stop(number, frame):
        for s in signals: signal.signal(s, signal.SIG_IGN)  # 清理的时候别再打断
        sys.exit(f"收到 {signal.Signals(number).name}，停下了，半成品删掉了")
    before = {s: signal.signal(s, stop) for s in signals if signal.getsignal(s) != signal.SIG_IGN}  # nohup 忽略掉的不接
    try: yield
    finally:
        for s, handler in before.items(): signal.signal(s, handler)


def install():
    """照 apps/perceives/uv.lock 装转换环境。装依赖会执行别人的代码（有几个包要现场编译），所以跟简报工具一样关在系统沙箱里。
    只动空目录和本脚本装过的目录，同一时间只许一个在装。沙箱只写得到 ENV/.new-*：装全了先挪到正式位置，在外面改路径、记 lock.sha256。
    半路失败、被停、断电，原来那份要么原样留着，要么下次开头放回去。"""
    uv = pathlib.Path(shutil.which("uv") or sys.exit("先装好 uv")).resolve()
    digest = hashlib.sha256((PERCEIVES / "uv.lock").read_bytes()).hexdigest()
    if ENV.is_symlink() or ENV.exists() and not ENV.is_dir(): sys.exit(f"{ENV} 是软链接或不是文件夹，不往里装。用 MAXWELL_PERCEIVES_ENV 指到实在的文件夹")
    ENV.mkdir(parents=True, exist_ok=True)
    root = ENV.resolve()

    def plain(name):  # 锁和记号只认普通文件
        if (f := root / name).is_symlink() or f.exists() and not f.is_file(): sys.exit(f"{f} 是软链接或不是普通文件，停下了。删掉它再装")

    def mine():
        if not ours(root): sys.exit(f"{root} 里有别的东西，不像本脚本装过的环境目录，一个文件都没动。用 MAXWELL_PERCEIVES_ENV 指到空文件夹")

    plain(".lock"); plain("lock.sha256"); mine()  # 不是自己的目录，连锁文件都不建
    with stoppable(signal.SIGTERM, signal.SIGHUP), alone(root) as held:
        mine()  # 拿到锁以后再看一次
        held.write(MARK); held.truncate(); held.flush()
        recover(root)
        for stale in (*root.glob(".new-*"), *root.glob(".old-*")): shutil.rmtree(stale, ignore_errors=True)  # 上次被掐断留下的
        build(uv, root, digest, lambda: plain("lock.sha256"))


def build(uv, root, digest, check_stamp):
    """在 root/.new-* 里装全，再换上去。"""
    new, old = (pathlib.Path(tempfile.mkdtemp(prefix=p, dir=root)) for p in (".new-", ".old-"))  # old 放原来那份，沙箱写不到
    env = {"HOME": str(new / "home"), "TMPDIR": str(new / "tmp"), "PATH": f"{uv.parent}:/usr/bin:/bin:/usr/sbin:/sbin", "LANG": "en_US.UTF-8", "UV_NO_CONFIG": "1",
           "UV_PYTHON_INSTALL_DIR": str(new / "python"), "UV_PYTHON_PREFERENCE": "only-managed", "UV_CACHE_DIR": str(new / "cache"), "UV_PROJECT_ENVIRONMENT": str(new / ".venv")}
    steps = ([uv, "venv", "--relocatable", "--python", "3.13", new / ".venv"],
             [uv, "sync", "--project", PERCEIVES, "--frozen", "--no-dev", "--no-install-project", "--compile-bytecode", "--python", "3.13"])
    done = False
    try:
        for d in ("home", "tmp"): (new / d).mkdir()
        for cmd in steps:
            r = sandbox.run(cmd, 3600, env, new, new / "home", read=(new, uv.parent, PERCEIVES))
            if r.returncode: sys.exit(f"没装成，半成品删掉了，原来那份照用：{r.stderr.strip()[-600:]}")
        odd = [x for x in (new, new / ".venv", new / "python", new / ".venv/pyvenv.cfg") if x.is_symlink() or not x.exists()]  # 装进来的代码能在 new 里放软链接
        if odd: sys.exit(f"装出来的 {odd[0].relative_to(root)} 是软链接或根本没有，半成品删掉了，原来那份照用")
        check_stamp()
        moved, stamped = [], False
        try:
            for name in PARTS:  # 原来那份整套挪开，记号先走：换到一半断了，算没装
                if os.path.lexists(root / name): (root / name).rename(old / name)
            for name in (".venv", "python"):
                (new / name).rename(root / name); moved.append(name)
            relink(new, root)
            try:
                with open(root / "lock.sha256", "x") as f:
                    stamped = True
                    f.write(digest + "\n")
            except FileExistsError:
                check_stamp(); raise
            for s in (signal.SIGTERM, signal.SIGHUP): signal.signal(s, signal.SIG_IGN)  # 装好了，只剩清理：别再打断
            done = True
        except BaseException:
            if stamped: (root / "lock.sha256").unlink(missing_ok=True)  # 这次新建的，写没写全都不算数
            for name in moved: shutil.rmtree(root / name, ignore_errors=True)
            put_back(old, root)
            raise
    finally:
        shutil.rmtree(new, ignore_errors=True)
        if done or not any(os.path.lexists(old / name) for name in (".venv", "python")): shutil.rmtree(old, ignore_errors=True)  # 没放回去的留给下次


def tools(a):
    if a.install: install()
    why = env_problem()
    print(why or f"PDF 转换器的环境装好了：{ENV}")
    return 1 if why else 0


def engine(tool, *args, timeout):
    """用装好的环境跑：tool 是 python，或 perceives（它没装进环境，从 apps/perceives/src 跑）。不写 .pyc。
    它会在当前目录留一个 output 文件夹，所以放到临时目录里跑。环境变量只给用得上的几个，key 不带；代理地址里有密码的也不带。跑的时候没有套沙箱。"""
    if why := env_problem(): raise SystemExit(why)
    venv = ENV / ".venv"
    env = {k: v for k, v in os.environ.items() if k in KEEP}
    for k in PROXIES:
        if (v := os.environ.get(k) or os.environ.get(k.lower())) and "@" not in v: env[k] = env[k.lower()] = v
    env |= {"PATH": f"{venv}/bin:{env.get('PATH') or os.defpath}", "VIRTUAL_ENV": str(venv), "PYTHONDONTWRITEBYTECODE": "1"}  # 它按名字找 mineru 命令
    boot = ["-I", "-B", "-c", CLI, str(PERCEIVES / "src")] if tool == "perceives" else ["-B"]
    with tempfile.TemporaryDirectory() as cwd:
        return subprocess.run([str(venv / "bin/python"), *boot, *args], capture_output=True, text=True, timeout=timeout, cwd=cwd, env=env)


def open_stage(slug):
    if not re.fullmatch(r"[a-z0-9][a-z0-9-]{2,60}", slug):
        raise SystemExit("名字只用小写字母、数字和短横线，3 到 61 个字符")
    if (kb.CORPUS / slug).exists():
        raise SystemExit(f"语料库里已经有 {slug}")
    d = STAGING / slug
    shutil.rmtree(d, ignore_errors=True)
    (d / "assets").mkdir(parents=True)
    return d


def convert(pdf, start, end, assets, method="auto"):
    """转第 start + 1 到 end 页，返回正文，图放进 assets。没转出来就回空的，把转换器说的原因打出来。"""
    with tempfile.TemporaryDirectory(dir=STAGING) as tmp:
        out, src, lo, hi = pathlib.Path(tmp) / "doc.md", pdf, start, end
        if method == "mineru":  # MinerU 的结束页算在内，转换器没减一，会多转一页：先把这几页切成单独的 PDF
            src, lo, hi = pathlib.Path(tmp) / "cut.pdf", 0, end - start
            engine("python", "-I", "-c", CUT, str(pdf), str(src), str(start), str(end), timeout=60)
        try: r = engine("perceives", "parse-pdf", str(src), "--page-start", str(lo), "--page-end", str(hi), "-m", method, "-o", str(out), timeout=1500); why = (r.stderr or r.stdout).strip()[-300:] or f"退出码 {r.returncode}"
        except subprocess.TimeoutExpired: why = "超过 25 分钟"
        if not out.exists():
            print(f"第 {start + 1} 到 {end} 页转换器没交出来：{why}"); return ""
        name = lambda s: re.sub(r"img_p(\d+)_(?=\d)", lambda m: f"fig_p{int(m[1]) + 1 + start - lo}_{method[0]}", s)  # docling 的图从第 0 页数起，统一成 fig_p<页码>_
        for f in (out.parent / "images").glob("*"):
            shutil.move(f, assets / name(f.name))
        md = re.sub(r"(?:\./)?images/(\S+?\.\w{3,4})", lambda m: "assets/" + name(m[1]), out.read_text()).replace("alt=\"img_p", "alt=\"原图 p")
        # 转换器没把图交出来的（mineru 必丢），别留死链；缺的图后面会补整页
        return re.sub(r'!\[[^\]\n]*\]\(assets/([^)\s]+)\)|<img[^>\n]*src="assets/([^"]+)"[^>\n]*>', lambda m: m[0] if (assets / (m[1] or m[2])).exists() else "", md).strip()


def finish(d, meta, md):
    (d / "doc.md").write_text(md.strip() + "\n")
    if not any((d / "assets").iterdir()):
        (d / "assets").rmdir()
    src = next(d.glob("source.[ph]*"))
    meta |= {"slug": d.name, "added": dt.date.today().isoformat(), "chars": len(md), "sha256": {"source": hashlib.sha256(src.read_bytes()).hexdigest()}}
    (d / "meta.json").write_text(json.dumps(meta, ensure_ascii=False, indent=1) + "\n")


def from_pdf(a):
    data = fetch(a.src, 200_000_000) if a.src.startswith("http") else pathlib.Path(a.src).expanduser().read_bytes()
    if not data.startswith(b"%PDF"):
        raise SystemExit("这不是 PDF")
    with tempfile.TemporaryDirectory() as t:
        (probe := pathlib.Path(t) / "source.pdf").write_bytes(data)
        if not a.engine and pdfcheck.scanned(kb.pdf_pages(probe)):
            raise SystemExit("扫描版，没有文字层，照常转只剩图，先不转。怎么收看 references/fidelity.md 第 3 节")
    d = open_stage(a.slug)
    pdf = d / "source.pdf"
    pdf.write_bytes(data)
    pages, method = len(kb.pdf_pages(pdf)), a.engine or "auto"
    parts, blank, step = [], [], SLOW if method == "mineru" else STEP
    for start in range(0, pages, step):
        end = min(start + step, pages)
        parts.append(convert(pdf, start, end, d / "assets", method))
        if not parts[-1]: blank.append(f"{start + 1}-{end}")
        print(f"第 {start + 1} 到 {end} 页" + ("转出来是空的" if not parts[-1] else "转完了") + f"，共 {pages} 页", flush=True)
    text = subprocess.run(["pdftotext", "-l", "2", str(pdf), "-"], capture_output=True, text=True).stdout
    m = re.search(r"arXiv:(\d{4}\.\d{4,5})(v\d+)?", text)
    url = a.url or (a.src if a.src.startswith("http") else None) or (f"https://arxiv.org/abs/{m.group(1)}{m.group(2) or ''}" if m else None)
    h1 = re.search(r"^#\s+(.+)", parts[0], re.M)
    finish(d, {"title": a.title or (h1.group(1).strip() if h1 else a.slug), "kind": "paper", "source_url": url, "pages": pages, **({"blank": blank} if blank else {}), "converted_by": "negentropy-perceives" + (f" {method}" if method != "auto" else "")}, "\n\n".join(parts))
    rows = pdfcheck.check(d)
    gone, part, pics = *pdfcheck.patch(d, rows), pdfcheck.photo(d, rows)
    if gone or part or pics:
        print(f"整页补了 {len(gone)} 页：{gone}；补段落的有 {len(part)} 页：{part}；存成整页图片的图表 {len(pics)} 张")
        rows = pdfcheck.check(d)
    pdfcheck.record(d, rows)
    pdfcheck.report(d, rows)


def twin(d, name):
    """抄一份来改：正文和说明是真抄，原件和图用硬链接，不占地方。"""
    work = STAGING / f".{d.name}-{name}"
    shutil.rmtree(work, ignore_errors=True)
    return shutil.copytree(d, work, copy_function=lambda s, t: shutil.copy2(s, t) if s.endswith((".md", ".json")) else os.link(s, t))


def redo(a):
    first, last = (int(n) for n in (a.pages.split("-") * 2)[:2]) if re.fullmatch(r"\d+(-\d+)?", a.pages) else (0, 0)
    d, live = STAGING / a.slug, kb.CORPUS / a.slug
    if not d.exists() and not (live / "source.pdf").exists():
        raise SystemExit(f"暂存区和语料库里都没有 {a.slug} 的 PDF")
    STAGING.mkdir(exist_ok=True)
    if not d.exists():
        shutil.copytree(live, d); print("从语料库抄了一份到暂存区，语料库里的没动")
    pages = kb.pdf_pages(d / "source.pdf")
    if not 1 <= first <= last <= len(pages) or last - first >= STEP:
        raise SystemExit(f"--pages 写成 11-16 或 8，在 1 到 {len(pages)} 之间，一次最多 {STEP} 页")
    if pdfcheck.scanned(pages): raise SystemExit("扫描版没有原文可比，挑不出哪个引擎好。整篇重转：pdf <文件> --slug <新名字> --engine mineru")
    before, best = pdfcheck.check(d, patched=False), None
    body, mark, tail = (d / "doc.md").read_text().partition(pdfcheck.PATCH)
    lines = body.rstrip().split("\n"); i, j = pdfcheck.seam(lines, pages, first, last)
    good = lambda rows: sum(r[3] not in ("缺页", "要看") and not r[4] and not r[5] for r in rows[first - 1:last])
    mean = lambda rows: sum(r[1] for r in rows[first - 1:last]) / (last - first + 1)
    try:
        for method in [a.engine] if a.engine else ENGINES:
            work = twin(d, method); (work / "assets").mkdir(exist_ok=True)
            new = convert(d / "source.pdf", first - 1, last, work / "assets", method)
            if not new: print(f"  {method}：没转出来"); continue
            rest = pdfcheck.unpatch(tail, first, last)
            (work / "doc.md").write_text("\n".join([*lines[:i], "", new, "", *lines[j:]]).strip() + "\n" + (f"\n{mark}{rest}" if rest else ""))
            text = (work / "doc.md").read_text()
            for f in (work / "assets").glob("fig_p*"):  # 换掉的那几页留下的旧图，正文不再用就扔掉，免得被当成图还在
                if first <= int(re.match(r"fig_p(\d+)", f.name)[1]) <= last and f.name not in text: f.unlink()
            rows = pdfcheck.check(work, patched=False)
            slack = lambda n: max(0.03, 20 / (len(kb.tokens(pages[n - 1])) + 1))  # 换掉一行页眉，隔壁页会少十几个 8 词片段，不算伤
            hurt = [r[0] for o, r in zip(before, rows) if not first <= r[0] <= last and (r[1] < o[1] - slack(r[0]) or r[2] < o[2] - 0.02 or len(r[4]) > len(o[4]) or len(r[5]) > len(o[5]))]
            tidy = pdfcheck.order("\n".join(pages[first - 1:last]), pdfcheck.squeeze(new)); rank = (not hurt, good(rows), mean(rows) + tidy)
            print(f"  {method}：{good(rows)}/{last - first + 1} 页没问题，命中率 {mean(rows):.2f}，顺序 {tidy:.2f}{f'，会伤到第 {hurt} 页' if hurt else ''}", flush=True)
            if best is None or rank > best[0]: best = (rank, method, work, rows)
            if not hurt and good(rows) == last - first + 1 and tidy > 0.9: break  # 够好就不再试，一个引擎要二十到六十秒
        if best is None or not best[0][0] or (good(best[3]), mean(best[3])) <= (good(before), mean(before)):
            print(f"没有比现在好的，正文没动（现在 {good(before)}/{last - first + 1} 页没问题，命中率 {mean(before):.2f}）"); return 1
        _, method, work, rows = best
        meta = json.loads((work / "meta.json").read_text()); c = meta.setdefault("check", {})
        for k in ("patched", "patched_parts"): c[k] = [n for n in c.get(k) or [] if not first <= n <= last]
        meta["chars"] = len((work / "doc.md").read_text())
        meta.setdefault("redo", []).append({"date": dt.date.today().isoformat(), "pages": [first, last], "engine": method, "hit": [round(mean(before), 2), round(mean(rows), 2)]})
        (work / "meta.json").write_text(json.dumps(meta, ensure_ascii=False, indent=1) + "\n")
        for f in (work / "assets").glob("page_p*.jpg"): shutil.copy2(f, t := f.with_suffix(".tmp")); os.replace(t, f)  # 断开硬链接再让 photo 重画
        pdfcheck.patch(work, pdfcheck.check(work)); pdfcheck.photo(work, pdfcheck.check(work))
        rows = pdfcheck.check(work); pdfcheck.record(work, rows)
        shutil.rmtree(d); work.rename(d)
        print(f"第 {first} 到 {last} 页换成 {method} 转的：命中率 {mean(before):.2f} → {mean(best[3]):.2f}，没问题的页 {good(before)} → {good(best[3])}")
        pdfcheck.report(d, rows)
        if live.exists(): print(f"看过没问题，就 add {a.slug} --replace 换掉语料库里那份")
    finally:
        for f in STAGING.glob(f".{a.slug}-*"): shutil.rmtree(f, ignore_errors=True)


class Blocks(html.parser.HTMLParser):
    """网页里看得见的段落，拿来跟转出来的正文对。优先只看 article 或 main。"""
    KEEP, SKIP = {"p", "li", "h1", "h2", "h3", "h4", "pre", "blockquote", "td"}, {"script", "style", "nav", "footer", "header", "aside", "form", "svg", "noscript"}

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.skip, self.inside, self.buf, self.all, self.main = 0, 0, None, [], []

    def handle_starttag(self, tag, attrs):
        self.skip += tag in self.SKIP
        self.inside += tag in ("article", "main")
        if tag in self.KEEP:
            self.flush()
            self.buf = []

    def handle_endtag(self, tag):
        if tag in self.KEEP:
            self.flush()
        self.skip = max(0, self.skip - (tag in self.SKIP))
        self.inside = max(0, self.inside - (tag in ("article", "main")))

    def handle_data(self, data):
        if self.buf is not None and not self.skip:
            self.buf.append(data)

    def flush(self):
        text = re.sub(r"\s+", " ", "".join(self.buf or [])).strip()
        self.buf = None
        if len(text) > 40:
            self.all.append(text)
            if self.inside:
                self.main.append(text)


EXTRACT = """import json,sys,trafilatura
h=open(sys.argv[1],encoding='utf-8',errors='replace').read()
md=trafilatura.extract(h,url=sys.argv[2],output_format='markdown',include_links=True,include_images=True,include_tables=True,include_formatting=True,include_comments=False,favor_recall=True) or ''
m=trafilatura.extract_metadata(h)
print(json.dumps({'md':md,'title':m and m.title,'author':m and m.author,'date':m and m.date}))"""


def from_web(a):
    d = open_stage(a.slug)
    raw = pathlib.Path(a.html).expanduser().read_bytes() if a.html else fetch(a.src, 20_000_000)
    if raw[:1] == b'"': raw = json.loads(raw).encode()  # Playwright 有时把网页存成一个 JSON 字符串
    (d / "source.html").write_bytes(raw)
    r = engine("python", "-I", "-c", EXTRACT, str(d / "source.html"), a.src, timeout=120)
    if r.returncode:
        raise SystemExit(f"正文没抽出来：{r.stderr.strip()[-300:]}")
    got = json.loads(r.stdout.strip().splitlines()[-1])
    md = got["md"]
    if len(md) < 600:
        shutil.rmtree(d)
        raise SystemExit(f"只抽到 {len(md)} 个字符，多半要浏览器才能读，或者要登录。没有入库。怎么救见 references/fidelity.md「网页」。")
    for i, url in enumerate(dict.fromkeys(re.findall(r"!\[[^\]]*\]\((https?://[^)\s]+)", md)), 1):
        if i > 40:
            break
        try:
            data = fetch(url, 8_000_000)
        except SystemExit:
            continue
        if not (ext := picture(data)): continue
        name = f"img_{i}{ext}"
        (d / "assets" / name).write_bytes(data)
        md = md.replace(url, f"assets/{name}")
    title = a.title or got["title"] or a.slug
    if not re.search(r"^# ", md, re.M):
        md = f"# {title}\n\n{md}"
    b = Blocks()
    b.feed(raw.decode("utf-8", "replace"))
    want = b.main if len(b.main) >= 5 else b.all
    flat = pdfcheck.squeeze(re.sub(r"\]\([^)\s]*\)", "]", md))
    lost = [t for t in want if pdfcheck.squeeze(t)[:60] not in flat]
    rate = 1 - len(lost) / len(want) if want else 0
    finish(d, {"title": title, "kind": "web", "source_url": a.src, "published_at": got["date"], "author": got["author"], "converted_by": "trafilatura",
               "check": {"date": dt.date.today().isoformat(), "blocks": len(want), "kept": round(rate, 2), "lost": [t[:80] for t in lost[:12]]}}, md)
    print(f"{title}：{len(md)} 个字符，页面上 {len(want)} 段正文留下 {rate:.0%}")
    for t in lost[:8]:
        print(f"  没留下：{t[:90]}")


def failed(meta):
    """能不能入库看转换器自己丢了多少，不看补完以后：缺的已经自动补在文末，补完再看永远是好的。"""
    check, pages = meta.get("check", {}), meta.get("pages") or 0
    if meta.get("blank"):
        return f"第 {'、'.join(meta['blank'])} 页转出来是空的。多半是超时，重跑一次；真是空白页再放行"
    if check.get("scanned") and meta.get("chars", 0) < pages * 300:
        return "PDF 是扫描版，没有文字层，正文几乎是空的"
    if check.get("glued", 0) > 0.03:
        return f"机器认出来的英文单词粘成了一串（长词占 {check['glued']:.0%}），搜不到。把空格补回来，再跑一次 pdfcheck.py"
    if check.get("gone"):
        return f"有 {len(check['gone'])} 页补不上：{check['gone']}"
    if len(lost := check.get("patched") or []) > pages * 0.1:
        return f"{pages} 页里有 {len(lost)} 页整页没转出来：{lost}。字已用 PDF 原文补在文末，读起来顺序是断的"
    if check.get("kept", 1) < 0.7:
        return f"网页正文只留下 {check['kept']:.0%}"


def add(a):
    d = STAGING / a.slug
    if not (d / "meta.json").exists():
        raise SystemExit(f"暂存区没有 {a.slug}，先跑 pdf 或 web")
    meta = json.loads((d / "meta.json").read_text())
    live = kb.CORPUS / a.slug
    if a.replace and not live.exists(): raise SystemExit(f"语料库里没有 {a.slug}，不用 --replace")
    for f in kb.CORPUS.glob("*/meta.json"):
        if a.replace and f.parent == live: continue
        m = json.loads(f.read_text())
        if m["sha256"].get("source") == meta["sha256"]["source"] or (m.get("source_url") and m["source_url"].rstrip("/") == (meta.get("source_url") or "").rstrip("/")):
            raise SystemExit(f"已经收过：{m['slug']}《{m['title']}》，没有重复入库")
    if (why := failed(meta)) and not a.force:
        raise SystemExit(f"核对没过，没有入库：{why}。告诉主人，他能接受再加 --force 说明原因。")
    if a.force:
        meta["forced"] = a.force
        (d / "meta.json").write_text(json.dumps(meta, ensure_ascii=False, indent=1) + "\n")
    if a.replace:
        old = kb.DATA / "archive/replaced" / f"{a.slug}-{dt.datetime.now():%Y%m%d-%H%M%S}"
        old.parent.mkdir(parents=True, exist_ok=True); shutil.move(live, old); print(f"旧版挪到 {old.relative_to(kb.DATA.parent)}")
    shutil.move(d, live)
    kb.index()
    order = [doc for _, (_, doc), _ in kb.search(a.ask, 5)]
    if a.slug not in order:
        print(f"已经入库，但用这个问法前 5 篇里没有它：{order}。换个更像平时会问的说法再搜；还搜不到，就检查标题和正文。")
        return 1
    print(f"入库了，用这个问法排第 {order.index(a.slug) + 1}")


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    s = p.add_subparsers(dest="cmd", required=True)
    for name in ("pdf", "web"):
        q = s.add_parser(name); q.add_argument("src"); q.add_argument("--slug", required=True); q.add_argument("--title")
        if name == "pdf": q.add_argument("--url"); q.add_argument("--engine", choices=METHODS)
        else: q.add_argument("--html")
    q = s.add_parser("redo"); q.add_argument("slug"); q.add_argument("--pages", required=True); q.add_argument("--engine", choices=METHODS)
    q = s.add_parser("add"); q.add_argument("slug"); q.add_argument("--ask", nargs="+", required=True); q.add_argument("--force", metavar="原因"); q.add_argument("--replace", action="store_true")
    q = s.add_parser("tools"); q.add_argument("--install", action="store_true")
    a = p.parse_args()
    sys.exit({"pdf": from_pdf, "web": from_web, "redo": redo, "add": add, "tools": tools}[a.cmd](a) or 0)
