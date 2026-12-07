# 使用说明

第一次使用可跟着 [README 的导入动图](../README.md#导入论文并生成图谱) 导入一组论文，查看它们的引用关系和研究动机脉络。

[首次配置](#首次配置) · [启动与停止](#启动与停止) · [导入与阅读](#导入与阅读) · [图谱](#图谱) · [配置与维护](#配置与维护)

## 首次配置

安装时将 [config/example.toml](../config/example.toml) 复制为 `config/local.toml`。先配置 PDF 解析和模型服务，再导入需要分析的论文；仅启动网页、收录条目或浏览已有资料库不需要模型 Key。

| 服务 | 用途 | 配置项 | 获取方式 |
| --- | --- | --- | --- |
| MinerU | PDF 解析；分析 PDF 时需要 | `[mineru] token` | 登录 [MinerU API 管理](https://mineru.net/apiManage)，创建 Token。 |
| 模型服务 | 总结、翻译、分类、阅读评估和动机分析 | `[model] api_key` | 在所用服务商或兼容网关创建 API Key，如 [OpenAI](https://platform.openai.com/api-keys) 或 [Claude](https://platform.claude.com/settings/keys)。 |
| OpenAlex | 引用与被引关系，建议配置 | `[openalex] api_key` | 注册并验证邮箱后，在 [Settings → API](https://openalex.org/settings/api) 获取 Key。 |
| Sciverse | 相似论文检索，可选 | `[sciverse] token` | 登录 [Sciverse Console → Tokens](https://sciverse.space/tokens)，创建 Token。 |

最小配置如下，将占位值替换为自己的服务信息：

```toml
[mineru]
token = "你的 MinerU Token"

[model]
protocol = "chat-completions"
base_url = "https://你的模型服务地址/v1"
api_key = "你的模型 API Key"
name = "你的模型 ID"
thinking = "disabled"
```

`protocol` 支持 `messages`、`chat-completions`、`responses`，须与服务商提供的接口一致。`base_url` 是否包含 `/v1` 以服务商说明为准；`name` 填写该账号可调用的模型 ID。也可启动后在「设置」页添加提供方、选择默认模型并分配任务；MinerU Token 在配置文件中填写，修改后重启服务。

资料库保存在本地；PDF 解析使用 MinerU 云端 API，分析与翻译使用配置的模型服务。连接验证和论文处理可能消耗服务商额度，普通浏览不调用模型。`config/local.toml`、资料库和提供方密钥文件已加入 `.gitignore`。

## 启动与停止

在运行服务的终端按 `Ctrl+C` 停止。再次使用时，在仓库目录执行 README 中的启动命令即可，无需重新安装。

- Windows 没有 `py` 命令时，可用 `python` 替换 `py -3`，确认版本至少为 3.11。README 命令无需激活虚拟环境或修改 PowerShell 执行策略。
- Linux 提示缺少 venv 时，安装与 Python 版本对应的 `python3-venv` 包。macOS 可从 [python.org](https://www.python.org/downloads/macos/) 或 Homebrew 安装 Python。
- 端口被占用时，将启动命令改为 `--port 18766`，浏览器访问对应端口。
- 没有桌面环境时省略 `--open`。远程运行可用 `ssh -L 18765:127.0.0.1:18765 user@host` 转发，再从本机浏览器访问。
- 使用已有资料库时，将 `--data-dir data` 换成其实际路径。备份与恢复见下方「配置与维护」。

## 导入与阅读

### 从网页导入

1. 打开「导入论文」，粘贴 arXiv、Hugging Face Papers、PDF 直链，或输入运行 Carrel 的电脑上已有的 PDF 路径。可以一次粘贴多条链接，也可以粘贴含链接的文本。
2. 想先存条目选「收录」，想快速判断是否值得读选「速览」，需要方法与实验的章节要点选「笔记」，需要正文中文翻译选「全文」。在「调整处理内容」中可以纳入附录，或单独调整翻译、分类、评估、动机与关系。
3. 点「开始导入」，核对标题和来源，勾选要保留的论文，再点「确认导入」。点击结果链接打开论文，也可去「处理任务」查看进度。

| 论文页签 | 常用操作 |
| --- | --- |
| 总结 | 看论文速览、核心贡献和章节笔记。在「我的笔记」旁点加号记录自己的判断。 |
| 阅读 | 查看已处理的 PDF，使用画笔或荧光笔批注。有译文时可左右对照，点击译文旁的页码跳回原文。 |
| 关系 | 在当前论文的局部图中查看引用、相似论文和关键词。 |

### 批量导入与本地目录

以下 `carrel` 指虚拟环境中的命令。未激活环境时，Windows 用 `./.venv/Scripts/carrel.exe`，macOS / Linux 用 `./.venv/bin/carrel`。CLI 与网页共用资料库时，先停止网页服务。

    carrel --config config/local.toml --data-dir data import https://arxiv.org/abs/1706.03762 --depth skim
    carrel --config config/local.toml --data-dir data import /path/to/paper.pdf --depth full
    carrel --config config/local.toml --data-dir data batch /path/to/papers --workers 6

批次可使用终端输出的批次 ID 继续：

    carrel --config config/local.toml --data-dir data batch --resume batch-xxxxxxxxxxxx

本地目录同步保留集合和人工笔记，第一步只收录、不调用解析或模型：

    carrel --data-dir data sync /path/to/papers --dry-run
    carrel --data-dir data sync /path/to/papers

Windows 路径可写成 `D:/papers`。在命令行里，含空格的路径要加引号。

### 在论文库中查找

论文库顶部显示总篇数、研究方向和关键词数量。左侧通过阅读集合／研究方向／关键词切换筛选列表，选择一级方向后展开二级主题；清除筛选会保留当前入口，回到全览会清除全部筛选并返回默认总览。排序与列表／网格切换在论文列表顶部。分类管理默认折叠研究方向，点击标题或箭头展开具体主题；点击篇数查看该方向的论文，编辑按钮用于修改分类名称。引用量排序优先使用关系服务保存的总引用数，旧条目缺少总数时采用已收录的被引记录；无记录显示暂无数据。

## 图谱

要看多篇论文如何关联，从侧栏打开「论文关系」。使用默认的「速览」「笔记」或「全文」导入后，批次结束时 Carrel 会整理库内关系，并依据已完成的研究动机分析更新脉络。只选「收录」会先建条目，之后可以在论文页升级处理深度。

- **关系图**回答「谁引用了谁，还有哪些工作相似」。选择方向后可以点选论文，或在「图谱选项」中显示更多连线。单篇论文的「关系」页签也可查看它的局部图。
- **脉络图**回答「后续研究为什么沿这个方向走」。模型从引言与总结提取问题和动机，结合库内论文判断哪些工作有递进关系。点选论文，在详情的「动机递进关系」核对前驱、后继与判断依据。

| 想做什么 | 在「论文关系」中操作 |
| --- | --- |
| 按方向浏览 | 默认打开论文最多的研究方向，最多展开 24 篇。切换一级方向后可选二级方向，点「展开更多」继续，点「收起」恢复默认范围。总览里的方向节点也可以点开。 |
| 找一篇论文 | 输入方法名或完整标题，可容忍轻微拼写差异。定位会居中显示已展开的论文。若论文在图外，会打开最多 5 篇邻居的局部图，之后可返回原图。 |
| 核对关联 | 在图谱选项中开启引用或相似连线。点选论文查看详情及其引用连线，最多补入 5 篇图外论文。点击画板空白处收起本次展开，关闭详情按钮则保留展开结果。 |
| 调整视图 | 拖动画板平移。全览视角显示已展开的内容，阅读视角恢复可读字号。也可以用阅读集合限定范围。 |

### 研究动机与前驱脉络

动机脉络基于已保存的分析证据，每篇保留一个主要前驱，默认打开论文最多的主线，最多展开 12 篇。方向切换显示对应主线的聚合图，点击主线继续展开。没有可靠关系的论文暂不进入图；处理情况与语义判断说明收纳在页面底部的提示框。领域以文字和颜色表达，完整标题与补充关系在详情查看。方法名和主线名称支持人工修改，浏览不调用模型。SVG/PNG 导出只包含当前视口或已展开内容。

## 配置与维护

设置页可以添加模型提供方、选择 API 协议、分配任务并验证连接；处理任务页查看进度、失败原因与重试。API 连接测试及处理会使用服务商额度，普通浏览不调用模型。

    carrel --config config/local.toml --data-dir data health
    carrel --config config/local.toml --data-dir data usage
    carrel --data-dir data titles

`health` 会探测模型连接，`usage` 查看用量与费用。`titles` 默认只读检查中文标题，显式加上 `--repair` 才会备份并调用模型修复。标题生成和显示会校验模型自我修正、翻译指令等异常内容；不合格时暂时显示原标题，可在论文页修改中文标题或重新生成。图中优先展示原标题或贡献证据明确的方法名，完整中文标题在论文页和详情中保留。

备份时先停止服务，复制整个 `data/` 目录，保留数据库、已处理的 PDF、笔记和集合。同时保存 `config/local.toml` 和通过路径收录的源 PDF。仅删除可重建图谱缓存 .graph-projection-v2.json 不会丢失论文；下次启动会重建。不要删除 source.pdf、app.db、笔记或分类文件来解决页面缓存问题。

将旧版分类迁移为两级分类时，先生成差异预览，再按已审阅清单执行：

    python scripts/migrate_taxonomy_v2.py dry-run --data-dir data --manifest migration.json
    python scripts/migrate_taxonomy_v2.py apply --data-dir data --manifest migration.json

执行前必须停止服务。工具提供 resume/rollback、输入冲突检查和备份；未知旧术语不会自动猜测为关键词。迁移清单含工件原值，应与资料库一起妥善保存，不提交到 Git。
