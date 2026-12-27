"""``docs/`` 收录哪些文章、页面上指向源码的链接用哪个版本。

默认值写在这里，跑脚本时用环境变量覆盖，前缀都是 ``NE_KNOWLEDGE_WIKI_DOCS_SYNC__``，列表写成 JSON 数组。
"""

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class WikiDocsSyncSettings(BaseSettings):
    model_config = SettingsConfigDict(env_prefix="NE_KNOWLEDGE_WIKI_DOCS_SYNC__")

    enabled: bool = Field(
        default=True,
        description="True 时把 docs/ 公开子集合成为保留 Publication 放进内容包；False 关闭。",
    )
    docs_root: str | None = Field(
        default=None,
        description="docs/ 绝对路径；缺省时由 resolve_docs_root 经哨兵探测自动定位仓库 docs/。",
    )
    include_dirs: list[str] = Field(
        default_factory=lambda: ["concepts", "reference", "research"],
        description="纳入同步的 docs/ 一级子目录（公开子集）。",
    )
    include_root_readme: bool = Field(
        default=True,
        description="是否把 docs/README.md 作为保留 Publication 首页（slug=readme）。",
    )
    exclude_dirs: list[str] = Field(
        default_factory=lambda: [".agents", "i18n"],
        description="排除的 docs/ 一级子目录（内部协议/截图、国际化）。",
    )
    exclude_dir_names: list[str] = Field(
        default_factory=lambda: ["zh-CN"],
        description="任意层级按目录名排除的目录（如嵌套 locale 目录），与 i18n 排除意图一致。",
    )
    exclude_suffixes: list[str] = Field(
        default_factory=lambda: [".zh.md"],
        description="按文件名后缀排除（如 locale 变体 *.zh.md），避免重复 slug 与多语噪声。",
    )
    reserved_slug: str = Field(
        default="negentropy",
        description="保留 Publication 的 slug（站内一级目录路由前缀 /<slug>/...）。",
    )
    reserved_name: str = Field(
        default="Negentropy",
        description="保留 Publication 显示名（首页卡片 / 头部标签）。",
    )
    reserved_description: str | None = Field(
        default="Maxwell 的说明、收录和写的精读和它们的图，以及两个工具的说明",
        description="保留 Publication 描述（首页卡片副文）。",
    )
    github_owner: str = Field(
        default="ThreeFish-AI",
        description="源码/仓库链接重写目标 owner（GitHub blob URL）。",
    )
    github_repo: str = Field(
        default="maxwell",
        description="源码/仓库链接重写目标 repo（GitHub blob URL）。",
    )
    github_ref: str = Field(
        default="master",
        description="GitHub blob 链接的 ref（分支/标签/SHA）；发布脚本经环境变量覆盖为提交 SHA，得到固定链接。",
    )
    github_docs_prefix: str = Field(
        default="docs",
        description="docs/ 在仓库内的路径前缀，用于解析指向 docs 外/未纳入文档的 GitHub 兜底链接。",
    )
