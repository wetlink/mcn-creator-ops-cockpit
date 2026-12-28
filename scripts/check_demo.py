#!/usr/bin/env python3
"""公开演示之前跑。任何一项不对就退出，不让发布。

1. config.json 标着演示。
2. 把演示数据重新生成一遍，和仓库里的逐字节相同，说明没有混进别的内容。
3. 直接查生成好的网页：标着虚构；里面的业绩、排期、视频、稿子都等于演示数据；没有手机号、邮箱、密钥这类东西。
"""
import json, re, shutil, subprocess, sys, tempfile
from pathlib import Path
ROOT = Path(__file__).resolve().parent.parent; sys.path.insert(0, str(ROOT / 'scripts')); sys.dont_write_bytecode = True
import build_site as site, wb
MADE = ('ops', 'works', 'yearend', 'demo', 'knowledge/brands')      # make_demo.py 负责的目录
tree = lambda r: {p.relative_to(r).as_posix(): p.read_bytes() for d in MADE for p in (r / d).rglob('*') if p.is_file() and p.name != '.DS_Store'}

def regenerated():
    with tempfile.TemporaryDirectory() as t:
        c = Path(t) / 'c'; shutil.copytree(ROOT, c, ignore=shutil.ignore_patterns('.git', '_private', '_local', '__pycache__', 'node_modules'))
        subprocess.run([sys.executable, str(c / 'scripts/make_demo.py')], check=True, capture_output=True); a, b = tree(ROOT), tree(c)
    return [f'{f}：和重新生成的不一样' for f in sorted(a.keys() | b.keys()) if a.get(f) != b.get(f)]

def page(name):
    p = site.OUT / name
    if not p.exists(): return [f'{name}：还没生成']
    t = p.read_text(encoding='utf-8'); d = json.JSONDecoder().raw_decode(t, t.index('const D=') + 8)[0]; e = []
    if '演示数据，全部虚构' not in t: e.append('没有标明是虚构数据')
    if d['biz'] != json.loads(site.rd(site.DEMO)): e.append('业绩不是演示数据')
    same = lambda got, want, keys: [[str(x[k]) for k in keys] for x in got] == [[str(x[k]) for k in keys] for x in want]
    if not same(d['cal'], sorted(site.rows('ops/calendar.csv'), key=lambda c: c['date']), ('date', 'talent', 'task')): e.append('排期不是演示数据')
    if 'videos' in d and not same(d['videos'], sorted(site.rows('ops/videos.csv'), key=lambda v: v['date']), ('date', 'talent', 'title', 'likes')): e.append('视频不是演示数据')
    if 'scripts' in d and not same(d['scripts'], site.works(), ('t', 'n', 'x')): e.append('稿子不是演示数据')
    return [f'{name}：{x}' for x in e + wb.leaks(re.sub(r'base64,[A-Za-z0-9+/=]+', '', t))]

def main():
    e = [] if site.CONF['demo'] is True else ['config.json 的 demo 不是 true']
    e = e or regenerated() + page('index.html') + page('cockpit.html') + wb.validate()
    print('\n'.join(e) or '演示可以公开：数据能重新生成，网页里没有别的内容'); sys.exit(bool(e))
if __name__ == '__main__': main()
