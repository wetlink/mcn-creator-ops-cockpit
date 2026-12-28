#!/usr/bin/env python3
"""第一次使用跑这个。

python3 scripts/setup.py                 先看演示：检查环境，生成网页
python3 scripts/setup.py --new \\
    --title 我的工作台 --owner 编导名字 --agent 机器人名字 \\
    --talents 甲,乙,丙                    换成自己的：清掉演示内容，写好空表

--new 会删掉演示用的排期、视频、稿子、品牌和达人卡。仓库里有没提交的改动时不肯跑，所以随时能用 git 找回来。
"""
import argparse, csv, json, re, shutil, subprocess, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parent.parent
git = lambda *a: subprocess.run(['git', '-C', str(ROOT), *a], capture_output=True, text=True, encoding='utf-8')
HOOK = '#!/bin/sh\n# 提交前查一遍：编号、手机号、邮箱、本机路径、密钥，和规则格式\nPY=python3; command -v python3 >/dev/null 2>&1 || PY=python\nexec "$PY" scripts/wb.py validate\n'
for s in (sys.stdout, sys.stderr):
    try: s.reconfigure(encoding='utf-8')
    except Exception: pass

def hook():
    if git('rev-parse', '--git-dir').returncode: print('！这里还不是 git 仓库，跳过提交前检查'); return
    p = ROOT / git('rev-parse', '--git-path', 'hooks/pre-commit').stdout.strip()
    if p.exists() and p.read_text(encoding='utf-8') != HOOK: print(f'！已有别的提交前检查，没有动它：{p}'); return
    p.parent.mkdir(parents=True, exist_ok=True); p.write_bytes(HOOK.encode()); p.chmod(0o755); print('✓ 提交前会自动检查')

def fresh(a):
    names = [x.strip() for x in re.split('[,，]', a.talents) if x.strip()]
    if not names: sys.exit('--talents 至少写一位，用逗号隔开')
    for x in (a.title, a.owner, a.agent, *names):
        if re.search(r'[<>"\'`$\\{}/:：*?|]', x): sys.exit(f'名字里不能有这类符号：{x}')
    conf = json.loads((ROOT / 'config.json').read_text(encoding='utf-8'))
    if not conf['demo']: sys.exit('config.json 里 demo 已经是 false，说明换过了。不再清空，免得删掉你的数据。')
    st = git('status', '--porcelain')
    if st.returncode: sys.exit('先用 git clone 拿到仓库再跑，这样清掉的东西找得回来。')
    if st.stdout.strip(): sys.exit('还有没提交的改动，先提交或收起来再跑。')
    conf.update(title=a.title, owner=a.owner, agent=a.agent, demo=False, today='', suggest=[], catchphrases={}, not_this_person={},
                talents=[dict(name=n, standard=[1000, 5000], target=dict(avg=1000, small=5, big=1)) for n in names])
    for d in ('works', 'knowledge/talents', 'knowledge/brands', 'demo'): shutil.rmtree(ROOT / d, ignore_errors=True); (ROOT / d).mkdir(parents=True)
    (ROOT / 'demo').rmdir(); (ROOT / 'works/.gitkeep').touch(); (ROOT / 'knowledge/brands/.gitkeep').touch()
    for n in names: (ROOT / f'knowledge/talents/{n}.md').write_bytes((f'# {n}\n\n**说话**：\n\n**坑**\n').encode('utf-8'))
    for p in ('ops/calendar.csv', 'ops/videos.csv', 'ops/brands.csv', 'yearend/2026/scripts-index.csv'):
        f = ROOT / p; f.write_bytes((f.read_text(encoding='utf-8').splitlines()[0] + '\n').encode('utf-8'))
    keep = []
    for r in json.loads((ROOT / 'knowledge/rules.json').read_text(encoding='utf-8')):       # 通用规则和运营判断留作起点，样本清零；冲着演示人物写的去掉
        if r['scope'] not in ('全部', '复盘', '运营') or r['status'] == '作废': continue
        r['source'] = '模板自带'; [r.pop(k, None) for k in ('evidence', 'due', 'due_title')]
        if r.get('need'): r.update(have=0, evidence=[])
        keep.append(r)
    (ROOT / 'knowledge/rules.json').write_bytes(('[\n' + ',\n'.join(json.dumps(r, ensure_ascii=False) for r in keep) + '\n]\n').encode('utf-8'))
    (ROOT / 'knowledge/habits.md').write_bytes(('# 编导怎么改稿\n\n还没攒够例子。每次她改完稿，用 `wb.py diff` 对比，规律写在这里。\n').encode('utf-8'))
    (ROOT / 'knowledge/vocabulary.md').write_bytes(('# 词汇库\n').encode('utf-8'))
    (ROOT / 'yearend/2026/outline.md').write_bytes(('# 年终总结｜提纲\n').encode('utf-8')); (ROOT / 'yearend/2026/facts.md').write_bytes(('# 年终总结｜事实底账\n\n## 还缺\n').encode('utf-8'))
    (ROOT / 'config.json').write_bytes((json.dumps(conf, ensure_ascii=False, indent=2) + '\n').encode('utf-8'))
    biz = ROOT / '_private/bi/business.json'
    if not biz.exists():
        biz.parent.mkdir(parents=True, exist_ok=True)
        biz.write_bytes((json.dumps(dict(note='单位万。只留本机', through='6 月底', talents=[dict(n=n, kind='直播', gmv=0, gmvT=0, gmvY=0, ad=0, adT=0, adY=0, scripts=0, videos=0, big=0, small=0, fans=0, p0='', p1='') for n in names]), ensure_ascii=False, indent=1) + '\n').encode('utf-8'))
    print(f'✓ 换成了 {a.title}，{len(names)} 位达人。爆款线和目标先填的是占位数，去 config.json 里改')

def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument('--new', action='store_true'); p.add_argument('--title', default='我的工作台'); p.add_argument('--owner', default='编导'); p.add_argument('--agent', default='机器人'); p.add_argument('--talents', default='')
    a = p.parse_args()
    if sys.version_info < (3, 9): sys.exit('需要 Python 3.9 或更新')
    if not shutil.which('git'): sys.exit('没找到 git')
    print('✓ Python 和 git 都在')
    if a.new: fresh(a)
    hook()
    if subprocess.run([sys.executable, str(ROOT / 'scripts/build_site.py')]).returncode: sys.exit(1)
    print(f'\n打开这个文件看：{(ROOT / "_local/site/cockpit.html").as_uri()}')
if __name__ == '__main__': main()
