---
sidebar_position: 1
title: "Wiki 知识图谱"
---
# Wiki 知识图谱

图谱页 `/<pubSlug>/graph/` 显示一组内容里的实体和关系。数据是文章目录里的 `graph.json`，一份事先切好的快照，站点不现算。

## 数据流

![Wiki 知识图谱：文章目录里的 graph.json 在生成内容包时原样复制进内容包，缺了就停；构建时由 content-source.ts 读取，传给 WikiGraphRenderer 在浏览器里渲染（默认 d3-force，另有 4 种可换），点节点跳到对应文章；status 是 no_kg 时页面显示没有图谱。](../../../assets/architecture/wiki/kg--build-pipeline-dark.png)

> 图源（可 diff 文本）：[`kg--build-pipeline.mmd`](../../../assets/mermaid/wiki/kg--build-pipeline.mmd) · 交互版（下载到本地打开）：[`kg--build-pipeline.html`](../../../assets/architecture/wiki/kg--build-pipeline.html)

[`export_wiki_files.py`](../../../../apps/wiki/exporter/export_wiki_files.py) 把 `graph.json` 原样复制到 `content/publications/<slug>/graph.json`，文章目录里没有它会停。`docs/` 那一组没有图谱。顶栏的 Knowledge Graph 指向文章目录那一组。

## `graph.json` 的格式

类型定义是 [`wiki-graph-types.ts`](../../../../apps/wiki/src/lib/wiki-graph-types.ts) 的 `WikiGraphResponse`。

```json
{
  "publication_id": "uuid",
  "version": 3,
  "status": "ok",
  "nodes": [
    {
      "id": "ent-1",
      "label": "Agent",
      "type": "CONCEPT",
      "importance": 0.85,
      "community_id": 2,
      "entry_slugs": ["paper/loop"],
      "mention_count_in_pub": 12,
      "metadata": {}
    }
  ],
  "edges": [
    { "source": "ent-1", "target": "ent-2", "label": "related_to", "type": "RELATED_TO", "weight": 1, "metadata": {} }
  ],
  "truncated": false,
  "total_entities": 256,
  "corpus_ids": []
}
```

| 字段 | 页面怎么用 |
| --- | --- |
| `status` | `ok`、`no_kg` 或 `empty`，决定显示图还是提示 |
| `nodes[].importance` | 节点大小，按 0 到 1 取值 |
| `nodes[].community_id` | 节点颜色；为 `null` 时按 `type` 取色 |
| `nodes[].entry_slugs` | 点节点跳到第一篇；空数组不跳 |
| `edges[].source` / `target` | 节点的 `id`；指不到节点的边不画 |
| `truncated`、`total_entities` | `truncated` 为 `true` 时左上角提示只显示了前多少个 |

导出时不检查这个文件的内容。没有图谱时写 `{"status": "no_kg"}`；空对象 `{}` 会让图谱页构建出错。

## 怎么渲染

[`graph/page.tsx`](../../../../apps/wiki/src/app/[pubSlug]/graph/page.tsx) 在构建期读数据，交给 [`WikiGraphRenderer`](../../../../apps/wiki/src/components/WikiGraphRenderer.tsx) 在浏览器里画。默认用 d3-force，读者可换成 3D、Sigma、Force Graph 或 Cytoscape；每种引擎切到时才下载。

## 节点多了怎么办

页面不按节点数自动换引擎，也不自己丢节点：`graph.json` 里有多少画多少。节点多到卡时，读者手动换引擎（Force Graph 用 Canvas 2D，Sigma 用 WebGL）。要少画，就在准备 `graph.json` 时裁掉节点，并写 `truncated: true` 和裁剪前的 `total_entities`。

## 没有图谱时

| 情况 | 页面显示 |
| --- | --- |
| `status` 是 `no_kg`，或内容包里没有 `graph.json` | 这一组没有图谱 |
| `status` 是 `empty`，或 `nodes` 为空数组 | 这一组的图谱是空的 |
| 读取或解析失败 | 图谱数据暂时不可用，附错误信息和返回链接 |
