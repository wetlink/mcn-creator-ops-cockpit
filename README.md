# mcn-creator-ops-cockpit

给 MCN 内容编导用的工作台：她照旧在群里说话，机器人把她改稿的习惯记成规则、存进 Git 仓库，网页把排期、稿子、视频、点赞和规则连成一张图。

> A Git-backed workbench for script writers at MCNs (multi-channel networks, i.e. creator agencies). An AI agent learns from the writer's edits and stores confirmed rules in the repo; two zero-dependency, single-file pages turn the same files into an ops cockpit and a report. UI is in Chinese. [Live demo](https://wetlink.github.io/mcn-creator-ops-cockpit/cockpit.html) · [English summary](#english)

**仓库里的人名、品牌、数字和稿子全部是虚构的**，由 [`scripts/make_demo.py`](scripts/make_demo.py) 生成。如有雷同，纯属巧合。

**[打开在线演示](https://wetlink.github.io/mcn-creator-ops-cockpit/cockpit.html)**，另有[汇报版](https://wetlink.github.io/mcn-creator-ops-cockpit/)。

![总览：每条视频一根线，从品牌流到达人、内容、点赞结果](docs/overview.png)

## 先跑起来

需要 Python 3.9 以上和 git，不用装别的。

```bash
git clone https://github.com/wetlink/mcn-creator-ops-cockpit.git
cd mcn-creator-ops-cockpit
python3 scripts/setup.py
```

跑完会给出一个文件地址，用浏览器打开就能看。Windows 上把 `python3` 换成 `python`。

换成自己的数据：

```bash
python3 scripts/setup.py --new --title 我的工作台 --owner 编导名字 --agent 机器人名字 --talents 甲,乙,丙
```

演示内容会清掉，留下空表、通用规则和一份只在本机的业绩模板。接机器人、多台电脑、上线这几步见 [docs/SETUP.md](docs/SETUP.md)。

## 网页里有什么

| 页面 | 回答什么 |
|---|---|
| 总览 | 发出去的结果怎么样。点任何一处，整屏跟着筛；点到一条视频，能查回品牌、排期、稿子和规则 |
| 开工 | 写这条要用什么。怎么说话、品牌要点、写过的稿、发过的成绩凑在一起，一键复制给机器人 |
| 品牌 | 和这个品牌打过什么交道，哪些老品牌还没有资料 |
| 试排 | 下一轮这样排，够不够得到目标。拿上一轮的点赞抽样 2,000 次 |
| 年终 | 全年还差多少，总结能讲哪几句，各有什么证据 |
| 汇报版 | 给别人看的：总览、日历、规则 |

数字键 1 到 5 切页，`/` 查找，能搜到旧稿正文。

| 开工 | 试排 |
|---|---|
| ![开工](docs/work.png) | ![试排](docs/plan.png) |

## 规则怎么长出来

```
编导改稿 → 机器人对比 → 登记“候选” → 问一句“以后都这样吗？” → 她回“记” → 有效
看数据   → 登记“待验证”（怎么验、要几个样本） → 样本攒够 → 她同意 → 有效
推翻     → 必须写原因，不删除
```

样本不够时，命令会拒绝把判断变成规则。数据对上了，规则会自己出现在“现在该看的”里。细节见 [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md)。

## 目录

| 位置 | 内容 |
|---|---|
| `config.json` | 名称、达人、爆款线、目标、内容分类、口头禅上限。换团队主要改这里 |
| `AGENTS.md` | 机器人的工作说明 |
| `knowledge/` | 达人卡、品牌资料、规则、改稿习惯、词汇、禁词 |
| `ops/` | 排期、逐条视频、品牌叫法 |
| `works/` | 定稿 |
| `yearend/` | 年终底账和提纲 |
| `scripts/` | `setup.py` 安装，`wb.py` 机器人用的命令，`build_site.py` 生成网页，`make_demo.py` 演示数据，`check_demo.py` 公开前检查 |
| `web/` | 网页源码，没有框架，没有打包步骤 |
| `_private/` | 业绩、brief 原件、聊天记录。不进 Git |

## 做不到什么

- 网页是静态的，数据变了要重新生成，不会自己更新。
- 点赞要人或机器人抄进 `ops/videos.csv`，没有接平台接口。
- 试排假设下一轮表现和上一轮差不多。它不能证明换内容就会涨。
- 检查器能查禁词、时长、格式和口头禅，查不出好不好笑、像不像本人。
- 网页自己没有登录。放真实数据就不要公开部署。
- 检查器只认格式和你列的词，看不懂图片里的字，也判断不了一个数字是不是真实业绩。

## 测试

```bash
python3 tests/test_wb.py            # 单元测试、双机同步、从模板换成自己的数据
node tests/browser.cjs chromium     # 真浏览器走一遍，另有 webkit。装法见文件开头
```

## English

**What it is.** A script writer keeps chatting with an AI agent as usual. When she sends back an edited draft, the agent diffs it, proposes one reusable rule, and stores it only after she confirms. Everything lives as Markdown, CSV and JSON in Git, so any agent on any machine can pick up where the last one stopped.

**What you see.** `build_site.py` inlines those files into two self-contained HTML pages: a five-scene cockpit (flow map, job prep, brand history, next-round simulation, year-end) and a report. No framework, no bundler, no network requests.

**Run it.** `python3 scripts/setup.py` for the demo, `python3 scripts/setup.py --new --talents A,B` to start your own. Python 3.9+ standard library only.

**Privacy.** Business figures, original briefs and chat logs stay in `_private/`, which Git ignores. A pre-commit hook scans for phone numbers, emails, local paths and keys. All demo data is fictional.

## 许可

代码 MIT。内置的 Geist 字体按 SIL OFL 1.1，见 [`web/fonts/OFL.txt`](web/fonts/OFL.txt)。
