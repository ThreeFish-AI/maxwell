---
title: 安装步骤
description: 把 Maxwell 搬到自己的 Orca Bot 上所需的 12 步完整命令、依赖要求、外部技能与隔离配置。
sidebar_position: 2.5
---

# 安装步骤

整个 Bot 只在作者的一台 Mac 上跑过（macOS 27、Python 3.15；脚本测试另外在 GitHub 的 macOS 26 机器上跑）。简报、发布 Wiki、装转换环境和收视频的脚本用了 `sandbox-exec` 和 APFS 克隆，换系统要改代码。发布 Wiki（`publish_wiki.py`）是给作者自己的站点写的，用不上可以整个跳过。

装法按 Claude Code 写：技能靠它的 Skill 工具加载，隔离设置和两份角色卡在 `.claude/` 下，四个要花额度的评测脚本调 `claude -p`。换别的本地 Agent 要自己补这几样，补了也没验过。

1. 在 Orca 里新建一个 Bot，把这里的内容拷进它的家目录。`MEMORY.md` 用 Orca 给你建的那份。
2. 装好 `python3`、`uv`、`git`、`gh`、`pnpm`、Node、`lychee` 和 poppler，再跑 `gh auth login` 登录。Python 脚本用到了 3.12 才有的 `itertools.batched`，更低的不行；作者只用 3.15 跑过，别的版本没试过，macOS 命令行工具自带的 3.9 不够用。Node 要 22 以上，作者和 CI 用的是 24。poppler 需要 `pdftotext`、`pdfinfo`、`pdfdetach` 和 `pdftoppm`。代理软件要关掉假地址模式（fake-ip）：域名解析到 198.18 开头会让收网页、核引用和简报失败。要浏览器才读得出的网页用隔离的 Playwright，在 Claude Code 里登记：`claude mcp add -s user playwright -- npx @playwright/mcp@0.0.88 --isolated`。
3. `python3 -I skills/internalization/scripts/intake.py tools --install`，把 PDF 和网页转换环境照 `apps/perceives/uv.lock` 装到家目录外的 `~/.local/share/attention/perceives/`（`MAXWELL_PERCEIVES_ENV` 可换位置），约 2.6 GB，模型首次用到时下载。装依赖会执行别人的代码，所以安装关在系统沙箱里；转换时没套沙箱，只收信得过的 PDF。
4. 技能里点到的外部技能要自己装，没装的用到那一步会停。它们等于给 Bot 的指令，源头在各自的仓库，只链接、不拷贝：克隆到本机后，在 `~/.claude/skills/` 下建同名链接指过去。作者自己的技能在 GitHub 的 [ThreeFish-AI](https://github.com/ThreeFish-AI) 名下：`commit`、`pr-feature`、`preening-substrate` 在 [skills](https://github.com/ThreeFish-AI/skills) 仓库里，`review-once` 和 `rsi` 各自独立建仓、仓库名就是技能名。它们和全局规约 `agents.md` 钉的版本、在 Maxwell 里怎么改着用，都在 [external-skills.json](../../../skills/action/references/external-skills.json) 里；有毛病送回它自己的仓库改，不在这里改。`agents.md` 也会加载进会话，跟 Maxwell 冲突时以 Maxwell 为准，见 [SOUL.md](../../../SOUL.md)。第三方技能看各自仓库：[archify](https://github.com/tt-a1i/archify)、[humanizer](https://github.com/blader/humanizer)，以及 [mattpocock/skills](https://github.com/mattpocock/skills) 里的 `diagnosing-bugs`；`dataviz` 是 Claude Code 自带的。未公开的 `testing-enhance`、`tidy`、`veracity-attestation` 是作者本机命令，补测试和整理文档时用到，换成你自己的或从 [presets.md](../../../skills/action/references/presets.md) 去掉。升级前先看改了什么。

   `skills/arsenal/` 下的四个（法器）第 1 步就拷进来了，不用另外克隆，也要在 `~/.claude/skills/` 下建链接才加载得到。在家目录里跑：

   ```bash
   mkdir -p ~/.claude/skills
   for s in vibe-video vibe-tts guided-learn vibe-stock; do ln -sfn "$PWD/skills/arsenal/$s" ~/.claude/skills/$s; done
   ```

   那里已经有同名的真目录，先挪走再跑，不然链接会建到那个目录里面去。各要装什么依赖，看它们自己的 README。
5. 改掉写死的值：`SOUL.md` 里的名字、仓库和家目录；`grep -rn --exclude-dir=arsenal 'ThreeFish-AI\|feature/1.x.x\|bots/attention\|share/attention' skills` 扫出的仓库名、分支和目录（精读和踩坑记录的链接仓库在 `kb.py` 的 `WEB`）。要收自己的视频，改 `videos.py` 的 `SERIES`。改 `skills/internalization/scripts/repo.py` 的 `ME`（提交人和邮箱，邮箱前面那串数字是账号 ID，一起换，不换的话提交会记在作者名下）。改 `data/brief/config/horizon.json` 里的新闻来源，和 `data/brief/config/projects.json` 里算作它干活的 GitHub 账号、仓库对应的项目名（日报、周报照它分项目）。
6. 建 `data/private-terms.txt`，一行一个不能公开的词。没有它，扫描会停下来，不会放行。不好用词写的，写成正则放 `data/private-patterns.txt`，一行一条，可以没有。还要 `data/private-notes.md`，里面一行「公开词：项目名（公开说法）、…。」：有词表没有它，扫描同样停。
7. 建 `.claude/settings.json`（Claude Code 的设置），把不想让 Bot 碰的连接器、目录和命令挡掉，上面两个词表也别让它读。再把其中必须有的抄进 `data/settings-must.json`，写法一样，自检拿它逐条对，少一条就报。`./` 开头的路径按 Bot 的家目录算，派 worker 前 `loop.py fence` 会换成绝对路径再放过去。挡哪些、为什么，见[权限和隔离](admin.md)。最小的一份：

   ```json
   {
     "disableClaudeAiConnectors": true,
     "permissions": {"deny": ["Read(./data/private-terms.txt)", "Read(./data/private-patterns.txt)", "Read(~/.ssh/**)"]}
   }
   ```

8. `python3 -I skills/daily-brief/scripts/brief.py tools --install`，装简报用的两个第三方工具。
9. `python3 skills/perception/scripts/kb.py index` 建索引，还没收录东西也能建。
10. `python3 -I skills/_evals/run.py` 跑一遍脚本测试，不花钱，要几分钟；跑哪些、多久，见[测试说明](../../../skills/_evals/README.md)。
11. 先跑一次 `python3 skills/influence/scripts/public_check.py --history <你的 GitHub 账号>` 把以前推过的看一遍（第一次只记位置，以前的不看；仓库多要跑很久）。再跟 Bot 说一声，建三条定时：工作日早上的每日简报（交一份日报），每周一次的每周例行（交一份周报），每半小时一次的巡检；简报和每周例行各指到一段固定的对话。做法见 [action](../../../skills/action/references/lead.md#建定时) 的「建定时」，三条各照什么规矩做见[定时和巡检](skills-scheduling.md)。
12. `python3 skills/internalization/scripts/home.py snap` 存第一份留底，再跑 `python3 skills/internalization/scripts/home.py doctor` 自检。逐样打「好」或「要看」：缺哪个程序、索引建没建、`gh` 登没登录、定时开没开、法器有没有链上、外部技能和全局规约有没有链上或者版本跟清单对不对得上，都会点名。它查哪几样见[日常维护](../operations/maintenance.md)。装完说一句「跑一下自检」或「收一下这篇 `<网址>`」，该看到什么见[快速上手](quickstart.md)。
