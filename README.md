# Carrel · 把论文读成研究脉络

**English** — Carrel turns a folder of papers into citation & research-motivation graphs: a paper-relationship view (who cites whom, which works are similar) and a research-lineage view (what prior work left open, which follow-ups addressed it). Local-first, Python 3.11+, Chinese translation with page-level PDF cross-referencing. [English summary → llms.txt](llms.txt)

导入一组论文，Carrel 会自动生成两张图。**论文关系图**展示谁引用了谁、哪些工作相似。沿着**研究动机脉络图**，你能看到前作留下了什么问题，以及后续论文为解决它提出了哪些改进。

![同样五篇示例论文的两种视图：关系图显示引用与相似连线，动机脉络图从段落检索分出上下文窗口和页码定位两条路径；点击节点可看递进依据。](docs/images/paper-graphs.gif)

[News](#news) · [安装并启动](#安装并启动) · [导入论文并生成图谱](#导入论文并生成图谱) · [单篇阅读](#单篇阅读) · [Roadmap](#roadmap)

## News

| 日期 | 版本 | 更新 |
| --- | --- | --- |
| 2026-11-24 | [v0.1.0](https://github.com/AltmanD/carrel/commit/e233a0753919438296a5d12ba1cad3f54a2d762d) | Carrel 首次发布。 |

## 安装并启动

准备 **Python 3.11+** 和 **Git**。先下载项目，再选择你的系统。

```sh
git clone https://github.com/AltmanD/carrel.git
cd carrel
```

<details open>
<summary><strong>Windows · PowerShell</strong></summary>

```powershell
py -3 -m venv .venv
./.venv/Scripts/python.exe -m pip install -e .
if (!(Test-Path config/local.toml)) { Copy-Item config/example.toml config/local.toml }
./.venv/Scripts/carrel.exe --config config/local.toml --data-dir data serve --port 18765 --open
```

</details>

<details>
<summary><strong>macOS / Linux · 终端</strong></summary>

```sh
python3 -m venv .venv
./.venv/bin/python -m pip install -e .
test -f config/local.toml || cp config/example.toml config/local.toml
./.venv/bin/carrel --config config/local.toml --data-dir data serve --port 18765 --open
```

</details>

浏览器会打开 [本地阅读台](http://127.0.0.1:18765)。论文和笔记保存在 `data/`，下次只需在仓库目录运行最后一行。

## 导入论文并生成图谱

**第一次试用，选几篇讨论同一问题的论文，再选「速览」。** 这个档位已经包含分类、关系检索和研究动机分析。首次分析前，在 `config/local.toml` 填好 MinerU Token 和模型 API 配置并重启服务。引用与被引记录来自 OpenAlex，相似论文检索可选配 Sciverse。[配置示例与密钥获取](docs/USAGE.md#首次配置)

![批量导入操作：粘贴多篇论文的链接或路径，选择速览，核对条目并确认，处理结束后打开侧栏的论文关系。](docs/images/first-import.gif)

1. **导入一组论文。** 在「导入论文」中每行粘贴一个 arXiv、Hugging Face Papers、PDF 直链或本机 PDF 路径。选「速览」，点「开始导入」，核对后点「确认导入」。
2. **找相关工作。** 批次处理结束后，打开侧栏「论文关系」→「关系图」。选研究方向，点一篇论文查看引用与被引；在「图谱选项」打开引用或相似连线，可以同时比较多篇论文。
3. **看研究怎么发展。** 在同一页切换到「脉络图」。Carrel 根据论文引言与总结提取研究动机，为有依据的论文选出主要前驱。点节点，在「动机递进关系」看模型判断的理由，再回原文核对。

资料库保存在本机。PDF 解析使用 MinerU 云服务，分析与翻译使用你配置的模型服务。[图谱筛选、定位与导出](docs/USAGE.md#图谱)

## 单篇阅读

从图中点「打开论文」回到阅读台。先看中文速览和章节要点，决定精读时再升级到「全文」。读译文时，点击段落旁的页码就能核对 PDF 原文，也可以添加批注和自己的笔记。

![阅读台演示：左右对照原文与中文译文，点击译文页码定位 PDF，返回总结查看笔记。](docs/images/reading-desk.gif)

| 导入深度 | 适合什么时候用 |
| --- | --- |
| **收录** | 先存条目，保留来源，以后再处理 |
| **速览** | 想看研究关系、动机脉络，也想快速判断要不要精读 |
| **笔记** | 在速览基础上，进一步梳理方法、实验等核心章节 |
| **全文** | 需要正文中文译文，与 PDF 对照阅读 |

[本地目录同步与论文管理](docs/USAGE.md#导入与阅读) · [模型配置、用量与备份](docs/USAGE.md#配置与维护) · [开发与测试](docs/DEVELOPMENT.md) · [MIT 许可证](LICENSE)

## Roadmap
