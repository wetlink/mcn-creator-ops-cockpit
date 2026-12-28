# 安装和接入

## 1. 看演示

```bash
python3 scripts/setup.py
```

它会检查环境，装上提交前检查，生成 `_local/site/cockpit.html` 和 `index.html`。

## 2. 换成自己的数据

先建一个自己的**私有**仓库。公开仓库不要放真实稿子。

```bash
git clone https://github.com/wetlink/mcn-creator-ops-cockpit.git my-workbench
cd my-workbench
python3 scripts/setup.py --new --title 我的工作台 --owner 编导名字 --agent 机器人名字 --talents 甲,乙,丙
git remote set-url origin git@github.com:你的账号/你的私有仓库.git
git add -A && git commit -m "换成自己的数据" && git push -u origin main
```

`--new` 会删掉演示内容。有没提交的改动时它不肯跑；换过一次以后也不会再清空。

接着填四样：

| 填什么 | 在哪 |
|---|---|
| 每位达人的爆款线和目标 | `config.json` 的 `talents`。`standard` 是小爆款和大爆款的线，不看点赞的达人删掉 `standard` 和 `target` |
| 这一轮的日期范围和叫法 | `config.json` 的 `period`、`next`、`period_range` |
| 达人怎么说话、有什么坑 | `knowledge/talents/名字.md` |
| 上半年业绩和全年目标 | `_private/bi/business.json`，单位万，只留本机 |

业绩文件的字段：`gmv`、`gmvT`、`gmvY` 是上半年直播 GMV 的完成、目标和全年目标；`ad`、`adT`、`adY` 是广告；`fans` 是粉丝变化；`p0`、`p1` 是年初和年中报价。不做直播的，GMV 三项填 0，`kind` 写“内容”。

排期和视频各有一行以后，重新跑 `python3 scripts/build_site.py`，页面就出来了。

`config.json` 里其他几项：

- `forms`：内容形式和颜色。`filler` 是量最大的那类，`swap` 是试排时拿来替换它的那类，两个都要写在 `forms` 里。
- `catchphrases`：口头禅上限，比如 `{"绝了": {"甲": 3, "乙": 0}}`。
- `not_this_person`：容易写混的名字，比如 `{"甲": ["乙家的狗"]}`。
- `today`：演示用来固定日期，自己用时留空。

想让检查器拦住具体的公司名、人名，在 `_private/denylist.txt` 里一行写一个。清单只留本机，提交前会照着查，报错时也不会把那个词打印出来。

## 3. 接机器人

任何能读文件、能跑命令的 agent 都行。让它打开这个目录，先读 `AGENTS.md`。Claude Code 会自动读 `CLAUDE.md`，Codex 会自动读 `AGENTS.md`。

机器人在另一台电脑上时，给它一把只能进这个仓库的钥匙：

```bash
ssh-keygen -t ed25519 -f ~/.ssh/workbench_deploy -N ""
gh repo deploy-key add ~/.ssh/workbench_deploy.pub --repo 你的账号/你的私有仓库 --allow-write --title workbench-bot
GIT_SSH_COMMAND="ssh -i ~/.ssh/workbench_deploy -o IdentitiesOnly=yes" git clone git@github.com:你的账号/你的私有仓库.git
cd 你的私有仓库
git config core.sshCommand "ssh -i ~/.ssh/workbench_deploy -o IdentitiesOnly=yes"
python3 scripts/setup.py
```

钥匙留在那台电脑上，不要发到群里，也不要放进仓库。那台电脑没有业绩文件，所以 `setup.py` 最后会生成一页“还差几步”，不影响机器人写稿。

如果机器人平时在别的目录工作，在它自己的说明里加一句：写稿前先去这个目录读 `AGENTS.md`。

验收时让编导真的改一条稿，看三件事：机器人只问了一条；她回“记”以后，仓库里多了一次提交；换一台电脑跑 `brief`，能看到这条规则。

## 4. 放到网上

页面里会带上稿子和业绩，**没有登录保护就不要部署**。静态托管加一层登录就够，比如 Cloudflare Pages 加 Access，只放行指定邮箱。上传 `_local/site/` 里的两个文件即可。只想公开演示的，用没换过数据的版本。

仓库自带的 `.github/workflows/pages.yml` 只在原公开仓库里发布，发布前会跑 `scripts/check_demo.py`：重新生成一遍数据做比对，再查网页本身，不一致就停。换成自己的数据以后可以直接删掉它。

## 5. 常见问题

- **没推送成功**：命令会直接报错退出，不会说“已存好”。多半是两台电脑改了同一处，手动合并后再推。
- **提交被拦下**：`wb.py validate` 查到手机号、邮箱、本机路径或密钥。去掉再提交，不要跳过检查。
- **品牌没认出来**：在 `ops/brands.csv` 补别名。别的叫法用 `|` 隔开。
- **试排都是 0**：那类内容上一轮没有视频，没有东西可抽。
