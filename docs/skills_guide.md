# 模板与 Skill 管理说明

本文说明如何在项目中维护“Template -> 主/辅 Skill”映射。

## 文件位置

- 映射配置：`skills/skill_mapping.json`
- Skill 文件目录：`skills/*.md`

## 当前机制

1. UI 中选择模板（如“前端工程师”）。
2. 程序读取 `skills/skill_mapping.json`。
3. 加载 `primary`（主 skill）和 `secondary`（最多2个辅助 skill）。
4. 提取关键段落（目标/约束/输出/验收/流程）注入生成流程。
5. 若模板映射缺失或文件不存在，自动回退 `default_skill`（通常是 `general.md`）。
6. 程序根据 skill 内容计算 `skill_hash`，作为缓存键的一部分。  
   这意味着：修改 skill 文件后，缓存会自动失效并重新生成。

## 新增一个模板

示例：新增“数据工程师”。

1. 在 `skills/` 下创建 skill 文件，例如 `data_engineer.md`。
2. 编辑 `skills/skill_mapping.json`，在 `templates` 中新增条目：

```json
"数据工程师": {
  "primary": "data_engineer.md",
  "secondary": ["backend.md", "architecture.md"]
}
```

3. 在 UI 的模板下拉中增加该模板名称（与 JSON 的 key 完全一致）。
4. 重启应用并选择该模板测试。

## Skill 编写建议

每个 skill 文件建议使用二级标题组织关键段：

- `## 目标`
- `## 约束`
- `## 输出`
- `## 验收`
- `## 流程`

程序会优先提取这些段落；若未命中，会回退提取文件前部文本。

## 常见问题

1. 选择模板后没有变化  
原因：模板名与 JSON key 不一致，或映射文件编码有问题。  
建议：确认 key 完全一致，`skill_mapping.json` 用 UTF-8 保存。

2. 总是走通用模板  
原因：`primary` 文件不存在或路径写错。  
建议：检查 `skills/` 下文件名是否正确。

3. 修改 skill 后结果没变化  
原因：仍命中旧缓存（通常不会）。  
建议：确认修改的是被映射到的主/辅 skill 文件，必要时删除 `.prompter_cache.json` 后重试。
