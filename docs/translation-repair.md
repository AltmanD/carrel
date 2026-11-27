# 全库翻译检查与修复

“全文”档位翻译摘要、引言、方法、实验、结果、背景、相关工作、讨论和局限等正文；参考文献、致谢和附录不计入正文翻译。短读档位仍只翻译其选定章节，不会因全库检查而升级。

跨页段落可能被 MinerU 合并成一个文本块。Carrel 保留其所有来源页码，逐页译文会在相关页显示同一完整段落。服务启动时会从已有解析文件补充旧论文的页码，不调用解析或模型 API，也不改变译文所绑定的原文指纹。

审计可在服务运行时执行：

```powershell
carrel --config config/local.toml --data-dir test-kb translations
```

停止服务后补齐缺失章节：

```powershell
carrel --config config/local.toml --data-dir test-kb translations --repair --workers 3
```

可重复指定 `--paper <论文 ID>` 来限制范围。修复复用原文解析、有效译文、术语表和已有段落，只翻译缺失部分，并执行术语复核。它不会重新生成论文笔记、总结、分类或模型评估。

修复前会将数据库、译文和相关记录备份到数据目录的 `_backup/translations-*`，报告记录每篇论文的结果。中断或暂时失败后可继续：

```powershell
carrel --config config/local.toml --data-dir test-kb translations --repair --resume test-kb/_backup/translations-YYYYMMDD-HHMMSS-ffffff
```

缺少原文指纹的旧译文标为 `review`，避免自动把未经核对的译文当成当前原文的结果。未补齐的正文会在阅读页显示提示；“部分完成”也可能表示缺少评估或笔记，应以报告的 `remaining` 为准。

只读审计成功时退出码为 `0`，发现缺失章节会在报告中列出。修复后仍有失败、翻译缺口、原文冲突或待人工核验项时退出码为 `2`；全部修复完成时为 `0`。

这些命令在 Windows、Linux 和 macOS 上一致；未激活虚拟环境时，Windows 使用 `.venv/Scripts/carrel.exe`，Linux/macOS 使用 `.venv/bin/carrel`。本地论文和备份应保留在数据目录，不提交到 Git。
