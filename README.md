# Prompter

基于 PyQt 的提示词生成桌面工具，支持从需求文档出发，生成问题树文档并输出最终提示词。

## 功能

- 导入 `TXT / MD / DOC / DOCX`
- 配置 AI `Base URL / Model / API Key` 并测试连通（当前配置只有MiniMax正确，其他需要自行修改）
  可以在.prompter_config.json文件中配置相关内容，用于下次启动自动填充
- 生成问题树文档（可在独立窗口编辑）
- 生成最终提示词
- 导出 `MD / TXT / DOC / DOCX`
- 中英文切换

## 启动

```bash
python -m pip install -r requirements.txt
python main.py
```

默认优先使用 `PyQt6`，若当前环境 DLL 不完整会自动回退到 `PyQt5`。

## 说明

- `.doc` 为兼容模式读取，建议优先使用 `.docx`。
- 配置与缓存会保存在当前目录：
  - `.prompter_config.json`
  - `.prompter_cache.json`
- 模板与 Skill 映射维护见：
  - `docs/skills_guide.md`
