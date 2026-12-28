Yifei Shen 等人（LMMs-Lab、NTU、微软）研究自动改进 Agent 的 skill（给它看的操作说明）最少需要哪几步。他们的 SkillOpt-Lite 只做三件事：把每次任务的执行记录存成单独文件，让编程 Agent 翻查这些文件、找共性错误并做小改动，改后在另留的验证题上分数提高才保留。

和此前的方法 SkillOpt 相比，GPT-5.4-nano 在数学推理集 LiveMath 上高 25.4 分，电子表格任务上五个模型平均 69.7 对 57.1。同样流程用来改 Harness（调用模型的外围代码），GPT-5.4-nano 在 SpreadsheetBench 上准确率 0.7758，超过用 SkillOpt 优化的 GPT-5.5（0.7620），但仍低于用 SkillOpt-Lite 优化的 GPT-5.5（0.7972）。作者承认检索和模拟环境类任务上新旧方法差距很小；改 Harness 在多数数据集上收益也很小，所以只报告了这一个。
