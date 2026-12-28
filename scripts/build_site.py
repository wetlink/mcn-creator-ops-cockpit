#!/usr/bin/env python3
"""把仓库里的文字和表格灌进两个单文件网页，输出到 _local/site/（不入库）。

cockpit.html  驾驶舱：总览、开工、品牌、试排、年终
index.html    汇报版：总览、日历、规则

只用标准库。页面不联网，双击就能打开。
"""
import base64, csv, datetime, html as H, json, re
from pathlib import Path
ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / '_local/site'
PRIVATE = ROOT / '_private/bi/business.json'     # 真实业绩只在本机；演示模式绝不读它，否则真数字会顶着“全部虚构”的标签流出去
DEMO = ROOT / 'demo/business.json'
rd = lambda p: Path(p).read_text(encoding='utf-8-sig')
rows = lambda p: list(csv.DictReader(rd(ROOT / p).splitlines()))
CONF = json.loads(rd(ROOT / 'config.json'))
TRACKED = [t['name'] for t in CONF['talents'] if t.get('standard')]   # 有爆款线的，才逐条看点赞
MINE = [t['name'] for t in CONF['talents']]
BRANDS = rows('ops/brands.csv')

def cite(s):
    """给人看的页面不带出处括号，比如“（阿编 12-03）”。"""
    return re.sub(rf'（{re.escape(CONF["owner"])} [\d\-、至 ]+(?:纠正)?）', '', s)

def works():
    out = []
    for p in sorted((ROOT / 'works').rglob('*.md')):
        head, body = rd(p).split('---\n', 2)[1:]
        m = dict(re.findall(r'(\w+): ?(.*)', head))
        out.append(dict(t=m['talent'], b=m['brand'], k=m['type'], s=m['status'], d=m['shared'], n=p.stem.replace('_', ' '), x=body.strip()))
    return sorted(out, key=lambda w: w['d'], reverse=True)

def talents():
    out = {}
    for p in sorted((ROOT / 'knowledge/talents').glob('*.md')):
        t = rd(p); say = re.search(r'\*\*说话\*\*：(.+)', t)
        out[p.stem] = dict(say=cite(say[1]) if say else '', traps=[cite(x) for x in re.findall(r'^- (.+)$', t.split('**坑**')[1], re.M)] if '**坑**' in t else [])
    return out

def cards():
    return [dict(n=p.stem, p=[cite(re.sub(r'[*`]', '', x)) for x in re.findall(r'^- (.+)$', rd(p), re.M)][:6]) for p in sorted((ROOT / 'knowledge/brands').glob('*.md'))]

def brand_names(text):
    """一段文字里说的是哪个品牌。写了品牌名就只认品牌名，没写才看产品名（两个品牌可能有同名产品）。"""
    low = text.lower()
    def has(w):
        w = w.lower()
        return bool(w) and (bool(re.search(rf'(?<![a-z0-9]){re.escape(w)}(?![a-z])', low)) if w.isascii() else w in low)
    return [r['brand'] for r in BRANDS if any(map(has, [r['brand'], *r['aliases'].split('|')]))] or [r['brand'] for r in BRANDS if any(map(has, r['products'].split('|')))]

def year():
    c = {}
    for r in rows('yearend/2026/scripts-index.csv'): c[r['达人']] = c.get(r['达人'], 0) + int(r['折算条数'])
    return c

def outline():
    """年终提纲的每句判断和证据，以及还缺什么。"""
    o = re.findall(r'^\d\. \*\*(.+?)\*\*\n\s+证据：(.+)$', rd(ROOT / 'yearend/2026/outline.md'), re.M)
    return dict(says=[dict(t=t, e=e) for t, e in o], miss=re.findall(r'^\d\. (.+)$', rd(ROOT / 'yearend/2026/facts.md').split('## 还缺')[1], re.M))

def likes(videos):
    """这一轮每位达人的点赞小结，从逐条数据现算，不另存一份。"""
    now, std, target = {}, {}, {}; lo, hi = CONF['period_range']
    for t in CONF['talents']:
        if not t.get('standard'): continue
        n, (s, b) = t['name'], t['standard']; vs = [v for v in videos if v['talent'] == n and lo <= v['date'] <= hi]; l = [v['likes'] for v in vs]; top = max(vs, key=lambda v: v['likes'], default=None)
        std[n], target[n] = t['standard'], t['target']
        now[n] = dict(n=len(l), avg=round(sum(l) / len(l)) if l else 0, big=sum(x >= b for x in l), small=sum(s <= x < b for x in l), hidden=sum(v['hidden'] for v in vs),
                      top=max(l, default=0), max=f'{top["likes"]:,} ' if top else '0 ', best=top['title'] if top else '还没有视频')
    return dict(now=now, standard=std, target=target, rule=f'{CONF["period"]}发的视频，只算 30 秒以上的')

def fires(rs, biz, L, videos, today):
    """数据对上了，规则就冒出来。规则用 trigger 字段认领现象；没有规则认领时，只说现象。"""
    alive = [r for r in rs if r['status'] != '作废']; out = []; pct = lambda a, b: round(a / b * 100) if b else 0
    def hit(title, detail, trigger='', do='', **pick):   # pick 是驾驶舱里点它时用的筛选
        r = next((r for r in alive if trigger and r.get('trigger') == trigger), {})
        out.append(dict(title=title, detail=detail, rule=r.get('id', ''), pick=pick, do=do or r.get('do', '')))
    pre, all_ = [v for v in videos if v['form'] == CONF['filler']], sum(v['likes'] for v in videos)
    if pre and pct(len(pre), len(videos)) - pct(sum(v['likes'] for v in pre), all_) >= 20: hit(f'{pct(len(pre), len(videos))}% 的视频是{CONF["filler"]}，只拿到 {pct(sum(v["likes"] for v in pre), all_)}% 的赞', '条数多，赞少', 'filler_share', form=CONF['filler'])
    live = [t for t in biz['talents'] if t['gmvT']]; low = min(live, key=lambda t: t['gmv'] / t['gmvT'], default=None)
    if low and low['gmv'] / low['gmvT'] < .5: hit(f'{low["n"]}的直播 GMV 只完成 {pct(low["gmv"], low["gmvT"])}%', f'广告完成了 {pct(low["ad"], low["adT"])}%，差的是直播这一头', talent=low['n'])
    if live and all(t['fans'] < 0 for t in live): hit(f'{len(live)} 位直播达人都在掉粉', f'上半年一共掉了 {round(-sum(t["fans"] for t in live))} 万', 'fans_down')
    for n, p in L['now'].items():
        if p['n'] and not p['big']: hit(f'{n} {CONF["period"]}没有大爆款', f'{p["n"]} 条里最高 {p["top"]:,} 赞，过 {L["standard"][n][1]:,} 才算', 'no_big', talent=n)
    a = sum(v['hidden'] for v in videos)
    if videos and a / len(videos) > .3: hit(f'{len(videos)} 条视频里有 {a} 条已经隐藏', '后面很难再查数据', 'hidden', hidden=True)
    for r in alive:
        if r.get('due') and today > r['due']: out.append(dict(title=r.get('due_title', r['rule']), detail=f'{r["due"]} 到期', rule=r['id'], pick={}, do=r.get('do', '')))
    return out

def linked(videos, cal, rs, ws, cs):
    """每条视频往回找：品牌资料、排期、稿子、规则。只连同达人同品牌、发布前 30 天内的，找不到就空着。"""
    day = datetime.date.fromisoformat; out = []
    for v in videos:
        d, b = day(v['date']), v['brand']; gap = lambda x: (d - day(x)).days
        near = lambda it, key: sorted((x for x in it if 0 <= gap(x[key]) <= 30), key=lambda x: gap(x[key]))
        v['tasks'] = [dict(i=c['i'], date=c['date'], task=c['task'], gap=gap(c['date'])) for c in near((c for c in cal if b and c['talent'] == v['talent'] and (b in c['brands'] or b in c['task'])), 'date')[:2]]
        v['scripts'] = [dict(i=w['i'], gap=gap(w['d'])) for w in near((w for w in ws if b and w['t'] == v['talent'] and b in w['brands']), 'd')[:4]]
        v['card'] = next((c['n'] for c in cs if b in c['brands']), '')
        v['rules'] = [r['id'] for r in rs if r['status'] == '有效' and r['stage'] in ('写稿', '交稿前') and (r['scope'] == v['talent'] or any(w in v['title'] + b for w in r.get('when', [])))]
        out.append(v)
    return out

def fill(name, data, demo):
    page = rd(ROOT / 'web' / name)
    for f in ('scenes.css', 'scenes.js'): page = page.replace(f'/*{f}*/', rd(ROOT / 'web' / f))
    page = page.replace('{{badge}}', '<span class="demo">演示数据，全部虚构</span>' if demo else '')
    for k in ('title', 'owner', 'agent', 'period', 'next', 'filler', 'swap'):
        if re.search(r'[<>"\'`$\\{}]', CONF[k]): raise SystemExit(f'config.json 的 {k} 不能带引号、尖括号这类符号：{CONF[k]}')
        page = page.replace('{{' + k + '}}', H.escape(CONF[k]))
    left = re.findall(r'\{\{\w+\}\}', page)
    if left: raise SystemExit(f'{name} 里有没填上的占位：{left}')
    page = page.replace('/*DATA*/null', json.dumps(data, ensure_ascii=False).replace('</', '<\\/'))
    page = page.replace('__GEIST__', base64.b64encode((ROOT / 'web/fonts/geist.woff2').read_bytes()).decode())
    save(name, page)

def save(name, page):
    OUT.mkdir(parents=True, exist_ok=True); (OUT / name).write_bytes(page.encode('utf-8')); print(OUT / name, f'{len(page) // 1024} KB')

def main():
    cal, videos, rs = rows('ops/calendar.csv'), rows('ops/videos.csv'), json.loads(rd(ROOT / 'knowledge/rules.json'))
    lack = [t for ok, t in ((cal, '在 ops/calendar.csv 里加第一条排期'), (videos, '在 ops/videos.csv 里加第一条视频'), (PRIVATE.exists() or CONF['demo'], '填好 _private/bi/business.json')) if not ok]
    if CONF['demo'] and PRIVATE.exists(): print('现在是演示模式，没有读 _private 里的业绩。要用自己的数据，先跑 setup.py --new')
    if lack:
        page = f'<!DOCTYPE html><html lang="zh-CN"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>{H.escape(CONF["title"])}</title><body style="font:18px/1.8 system-ui;max-width:640px;margin:18vh auto;padding:0 24px"><h1 style="font-size:32px">还差 {len(lack)} 步就能看</h1><ol style="padding-left:1.2em">' + ''.join(f'<li>{x}</li>' for x in lack) + '</ol><p>补完重新跑 python3 scripts/build_site.py</p></body></html>'
        for n in ('index.html', 'cockpit.html'): save(n, page)
        return
    biz = json.loads(rd(DEMO if CONF['demo'] else PRIVATE)); now = CONF['today']; today = now or datetime.date.today().isoformat()
    ws, cs, people = works(), cards(), talents()
    for i, w in enumerate(ws): w.update(i=i, brands=brand_names(w['b'] + ' ' + w['n']))
    for c in cs: c['brands'] = brand_names(c['n'])
    cal.sort(key=lambda c: c['date']); videos.sort(key=lambda v: v['date'])
    for v in videos: v.update(likes=int(v['likes']), seconds=int(v['seconds']), hidden=v['hidden'] == '1')
    applies = lambda r, c: r['scope'] in (c['who'], c['talent']) or any(w in c['task'] for w in r.get('when', []))
    for i, c in enumerate(cal):
        c.update(i=i, brands=brand_names(c['task']), who=c['talent'] if c['talent'] != '其他' else next((n for n in people if c['task'].startswith(n)), '其他'))
        c['need'] = [r['id'] for r in rs if r['status'] == '有效' and r['stage'] in ('接需求', '写稿', '交稿前') and applies(r, c)]
        c['rules'] = c['need'] if c['date'] >= today else []
    vs = linked(videos, cal, rs, ws, cs); L = likes(vs)
    base = dict(biz=biz, likes=L, cal=cal, now=now, today=today, mine=MINE, updated=max(c['date'] for c in cal if c['date'] <= today or c is cal[0]), rules=rs, fires=fires(rs, biz, L, vs, today))
    fill('index.html', dict(base, cards=people), CONF['demo'])
    fill('cockpit.html', dict(base, tracked=TRACKED, forms=CONF['forms'], suggest=CONF['suggest'], videos=vs, scripts=ws, cards={c['n']: c['p'] for c in cs}, cardsOf={b: [c['n'] for c in cs if b in c['brands']] for b in sorted({b for c in cs for b in c['brands']})},
         brands=[b['brand'] for b in BRANDS], aliases=BRANDS, talents=people, year=year(), outline=outline()), CONF['demo'])
if __name__ == '__main__': main()
