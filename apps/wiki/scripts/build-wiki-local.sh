#!/usr/bin/env bash
# build-wiki-local.sh — 本地一键重建 Wiki 测试站点（:3092）
#
# 链路：文章目录 + docs/ → content/ → next build 重建 out/。
# wiki 纯静态化（output: export）后无运行时刷新：内容更新必须「生成 + 重建」，
# 重建后由本地 wiki（serve out -l 3092）提供新产物。
#
# 手动执行。
# 与 publish-wiki-pages.sh 共享「生成 + 重建」前两步，但**不**推送任何远端仓库
# —— 仅作用于本机 out/（测试环境），所以也不拦 docs/ 里没提交的草稿。
#
# 前置：
#   - 文章目录（WIKI_LIBRARY_DIR），格式见 docs/reference/wiki/deployment.md §3
#   - 装了 uv、pnpm，且在 apps/wiki 里跑过 pnpm install
#
# 用法：
#   WIKI_LIBRARY_DIR=<文章目录> ./apps/wiki/scripts/build-wiki-local.sh    # 在仓库根目录跑

set -euo pipefail

REPO_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]:-$0}")/../../.." && pwd)"
WIKI_DIR="$REPO_ROOT/apps/wiki"

LOG_FILE="$REPO_ROOT/.temp/wiki-local-rebuild.log"   # 全流程日志
LOCK_DIR="$REPO_ROOT/.temp/wiki-local-rebuild.lock"  # 并发锁目录（mkdir 原子操作）
mkdir -p "$(dirname "$LOG_FILE")"

# 日志落盘：在终端里跑时同时写终端和文件。
if [ -t 1 ]; then
  exec > >(tee -a "$LOG_FILE") 2>&1
fi

log() { printf '\033[34m[build-wiki-local]\033[0m %s\n' "$*"; }
err() { printf '\033[31m[build-wiki-local] ERROR:\033[0m %s\n' "$*" >&2; }

# 并发锁：两个 next build 同时跑会写坏 out/。用 mkdir 原子操作（flock 只有 Linux 有）。
# 拿不到锁就跳过这一次。
if ! mkdir "$LOCK_DIR" 2>/dev/null; then
  LOCK_PID="$(cat "$LOCK_DIR/pid" 2>/dev/null || true)"
  if [ -n "$LOCK_PID" ] && kill -0 "$LOCK_PID" 2>/dev/null; then
    err "另一本地重建进程正在运行（pid ${LOCK_PID}），跳过本次（下次 publish 会带上最新内容）。"
    exit 0
  fi
  err "检测到陈旧锁（pid ${LOCK_PID:-unknown} 已不在），清理后重试。"
  rm -rf "$LOCK_DIR"
  mkdir "$LOCK_DIR"
fi
echo "$$" > "$LOCK_DIR/pid"
trap 'rm -rf "$LOCK_DIR" 2>/dev/null || true' EXIT
log "已获取本地重建锁（pid $$）→ $LOCK_DIR"

# Step 1: 从文件生成内容包 → content/。
log "Step 1/2 文章目录 + docs/ → content/"
bash "$WIKI_DIR/scripts/sync-wiki-content.sh" || { err "内容生成失败，原因见上"; exit 1; }

# Step 2: next build → out/（content/ 在构建期烘焙进静态产物）。
log "Step 2/2 next build → out/"
(cd "$WIKI_DIR" && pnpm build) \
  || { err "wiki 构建失败"; exit 1; }

[ -f "$WIKI_DIR/out/index.html" ] \
  || { err "构建产物缺失：apps/wiki/out/index.html"; exit 1; }

log "完成：本地 wiki 已重建，http://localhost:3092 将提供新内容"
