#!/usr/bin/env python3
"""工作台命令，给 agent 用。只用标准库；Windows、Mac、Linux 通用。

brief 达人 [品牌]            开工：同步仓库，列出要读的东西
check 稿件 --talent 阿梨      交稿前检查（--seconds 30 顺带看时长）
diff 旧稿 新稿 --talent 阿梨  看编导改了什么
propose "规则" --scope 阿梨   登记候选规则
confirm 编号 / reject 编号 --why 原因   编导回“记”/“不对”；推翻要留原因
hypo "判断" --test 怎么验 --need 3   登记待验证的运营判断
evidence 编号 "看到了什么" [--count]  给规则加一条证据；--count 表示算一个合格样本
save 稿件 --talent --brand --type   存定稿
push "说明"                  提交并推送知识文件
"""
import argparse, csv, datetime, difflib, json, os, re, subprocess, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
RULES = ROOT / 'knowledge' / 'rules.json'
ALLOWED = ['knowledge', 'works', 'yearend', 'ops']   # 日常只提交这几处
STAGES = ('接需求', '写稿', '交稿前', '发布', '复盘')
STATUS = ('有效', '候选', '待验证', '作废')
NOT_SPEAKER = {'画面', '花字', '字幕', '主题', '产品', '镜头', '机制', '场景', '时长', '引入', '切入', '备注', '音效', 'BGM', 'Bgm', 'bgm', '标题', '发布语', '发布时间', '合作方式', '预估时长', '档期', '色号', '标签', '战力', '名言'}
CONF = json.loads((ROOT / 'config.json').read_text(encoding='utf-8-sig')); OWNER = CONF['owner']
for s in (sys.stdout, sys.stderr):
    try: s.reconfigure(encoding='utf-8')
    except Exception: pass


def today(): return datetime.date.today().isoformat()
def read(p): return Path(p).read_text(encoding='utf-8-sig')
def write(p, t):
    with open(p, 'w', encoding='utf-8', newline='\n') as f: f.write(t)
def rules(): return json.loads(read(RULES))
def write_rules(rs):
    write(RULES, '[\n' + ',\n'.join(json.dumps(r, ensure_ascii=False) for r in rs) + '\n]\n')
def git(*a, ok=False):
    p = subprocess.run(['git', '-C', str(ROOT), *a], capture_output=True, text=True, encoding='utf-8', errors='replace')
    if p.returncode and not ok: sys.exit(f'git {a[0]} 失败：{(p.stderr or p.stdout).strip()}')
    return p
def has_remote(): return bool(git('remote', ok=True).stdout.strip())
def sync():
    if not has_remote(): print('（还没有远端，跳过同步）'); return
    p = git('pull', '--rebase', '--autostash', ok=True)
    print('已同步到最新。' if p.returncode == 0 else f'!! 没同步成功，下面可能不是最新：{p.stderr.strip()[-200:]}')


def push(msg):
    git('add', '--', *[d for d in ALLOWED if (ROOT / d).exists()])
    if not git('diff', '--cached', '--name-only').stdout.strip(): print('没有要提交的改动。'); return
    errs = validate()
    if errs: git('reset', '-q'); sys.exit('没有提交，先修这些：\n' + '\n'.join(errs))
    git('commit', '-m', msg)
    if not has_remote(): print('已提交到本机；还没有远端，没推送。'); return
    for _ in range(2):
        if git('push', ok=True).returncode == 0:
            print('已存好并推送：' + git('rev-parse', '--short', 'HEAD').stdout.strip()); return
        if git('pull', '--rebase', ok=True).returncode:
            git('rebase', '--abort', ok=True); break
    sys.exit(f'!! 已提交到本机，但没推送成功。不要告诉{OWNER}“记住了”。')


def spoken(text):
    """取口播/配音。人名只写在第一行时，后面不带名字的行也算同一个人说的；括号里的拍摄提示不算。"""
    labeled = re.search(r'(?m)^\s*(?:【[^】]*】)?\s*\**[^：:【】\n]{1,8}\**[：:]', text)
    out, on = [], not labeled
    for line in text.replace('】', '】\n').splitlines():
        if not line.strip(): continue
        m = re.match(r'\s*\**([^：:【】\n]{1,8}?)\**[：:]\**\s*(.*)', line)
        if '|' in line or re.match(r'\s*【', line): on = False if labeled else on; continue
        if m:
            name = m.group(1).strip(); on = re.sub('口播|配音', '', name) not in NOT_SPEAKER and name not in NOT_SPEAKER
            line = m.group(2)
        if on: out.append(re.sub(r'（[^）]*）|\([^)]*\)', '', line).strip())
    return '\n'.join(x for x in out if x)


def check_text(text, talent='', seconds=0):
    err, warn, s = [], [], spoken(text)
    n = len(re.findall(r'[\u4e00-\u9fffA-Za-z0-9]', s)); k = max(n, 1) / 1000
    if '【画面' in text: err.append('用了【画面】括号，改成“画面：……”')
    for w, caps in CONF['catchphrases'].items():                 # 每个人的口头禅各有上限，0 就是不说
        c, cap = s.count(w), caps.get(talent)
        if cap is not None and c > cap: err.append(f'“{w}”出现 {c} 处，{talent}一条最多 {cap} 处' if cap else f'{talent}不说“{w}”，出现 {c} 处')
    for w in CONF['not_this_person'].get(talent, ()):
        if w in text: err.append(f'出现“{w}”，这个名字是别人那边的，别写混')
    for m in re.finditer(r'不是[^。！？\n]{1,25}而是', s): err.append(f'AI 腔句式：{m.group(0)}')
    q = len(re.findall(r'[？?]', s))
    if q >= 3 and q / k > 6: warn.append(f'问句 {q} 个，偏多')
    if s.count('——') >= 2: warn.append('破折号偏多')
    with open(ROOT / 'knowledge' / 'banned-words.csv', encoding='utf-8') as f:
        for r in csv.DictReader(f):
            if r['word'] and r['word'] in s:
                warn.append(f'禁词“{r["word"]}”（{r["category"]}）' + (f'，可换：{r["replacement"]}' if r['replacement'] else ''))
    if seconds:
        lo, hi = (round(seconds * x / 30) for x in CONF['speech_per_30s'])
        (warn if n <= hi * 1.15 else err).append(f'口播 {n} 字；{seconds} 秒（1.2 倍速）约 {lo}—{hi} 字') if not lo <= n <= hi else None
    return err, warn, n


BAD = {'飞书编号': r'\b(?:om|ou|oc|cli)_[0-9a-z]{16,}', '手机号': r'(?<!\d)1[3-9]\d{9}(?!\d)', '邮箱': r'\b(?!git@)[\w.+-]{3,}@[\w-]{2,}\.[A-Za-z]{2,}',
       '本机路径': r'(?:[A-Z]:[\\/]Users|/Users/)[\\/]?\w+', '密钥': r'(?:ghp_|github_pat_|sk-|AKIA)[A-Za-z0-9_-]{12,}|PRIVATE\sKEY'}


def private_words():
    """不能外传的公司名、人名，一行一个。清单本身只放本机，检查器里不写真名。"""
    p = ROOT / '_private/denylist.txt'
    return [w.strip() for w in read(p).splitlines() if w.strip() and not w.startswith('#')] if p.exists() else []


def leaks(t):
    out = [f'疑似{n}' for n, pat in BAD.items() if re.search(pat, t)]
    return out + ['出现了本机清单里不能外传的词'] * any(w.lower() in t.lower() for w in private_words())


def validate():
    e, ids = [], set()
    try: rs = rules()
    except Exception as x: return [f'rules.json 读不了：{x}']
    for r in rs:
        if r.get('id') in ids: e.append(f'规则编号重复 {r["id"]}')
        ids.add(r.get('id'))
        if r.get('status') not in STATUS: e.append(f'{r.get("id")} 状态不对')
        if r.get('stage') not in STAGES: e.append(f'{r.get("id")} 环节不对')
        if r.get('status') == '待验证' and not (r.get('test') and r.get('need')): e.append(f'{r.get("id")} 没写怎么验')
        if not all(r.get(f) for f in ('rule', 'scope', 'source', 'updated')): e.append(f'{r.get("id")} 缺字段')
    for f in git('ls-files', '-co', '--exclude-standard', '-z', ok=True).stdout.split('\0'):
        p = ROOT / f
        if not f or not p.is_file(): continue
        if f.startswith(('_private/', '_local/')): e.append(f'{f}：只能留在本机'); continue
        if p.suffix.lower() not in ('.md', '.json', '.csv', '.py', '.txt', '.yml', '.html', '.css', '.js', '.cjs', '.woff2', '.png', ''): e.append(f'{f}：这种文件不进仓库'); continue
        if p.suffix == '.png' and not f.startswith('docs/'): e.append(f'{f}：图片里的字查不了，只有 docs/ 下的说明图能进仓库'); continue
        if p.suffix in ('.woff2', '.png'): continue
        t = p.read_text(encoding='utf-8', errors='replace')
        e += [f'{f}：{x}' for x in leaks(t)]
    return e


def cmd_brief(a):
    sync(); card = ROOT / 'knowledge' / 'talents' / f'{a.talent}.md'
    print('\n' + (read(card) if card.exists() else f'没有“{a.talent}”的卡片，先问{OWNER}这位怎么说话、有什么忌讳。'))
    rs = rules()
    print('## 有效规则'); [print(f'- {r["id"]} {r["rule"]}') for r in rs if r['status'] == '有效' and r['scope'] in ('全部', a.talent)]
    pend = [r for r in rs if r['status'] == '候选']
    if pend: print('\n## 还没确认的候选（不当规则用）'); [print(f'- {r["id"]}（{r["scope"]}）{r["rule"]}') for r in pend]
    if a.brand:
        key = a.brand.lower(); hit = [p for p in (ROOT / 'knowledge/brands').glob('*.md') if key in p.stem.lower() or key in read(p).lower()]
        print('\n## 品牌资料'); print('\n'.join(f'- {p.relative_to(ROOT).as_posix()}' for p in hit) or '- 没有旧资料')
    d = ROOT / 'works' / a.talent; ws = sorted(d.glob('*.md'), key=lambda p: (re.search(r'shared: (\S+)', read(p)) or [0, ''])[1]) if d.exists() else []
    if a.brand: ws = [p for p in ws if a.brand.lower() in (p.stem + read(p)[:300]).lower()]
    print(f'\n## 旧稿 {len(ws)} 篇（写前看，避免重复）'); print('\n'.join(f'- {p.relative_to(ROOT).as_posix()}' for p in ws[-12:]))
    print('\n必读：knowledge/habits.md')


def cmd_check(a):
    e, w, n = check_text(read(a.file), a.talent, a.seconds)
    print(f'口播 {n} 字'); [print('必须改：' + x) for x in e]; [print('看一眼：' + x) for x in w]
    if not e and not w: print('没查出问题。检查器看不出好不好笑、像不像本人，这些你自己判断。')
    sys.exit(1 if e else 0)


def cmd_diff(a):
    old, new = read(a.old), read(a.new); A, B = [re.findall(r'[^。！？!?\n]+[。！？!?]?', x) for x in (old, new)]
    for op, i1, i2, j1, j2 in difflib.SequenceMatcher(None, A, B, autojunk=False).get_opcodes():
        if op == 'equal': continue
        x, y = ''.join(A[i1:i2]).strip(), ''.join(B[j1:j2]).strip()
        if x: print('- ' + x)
        if y: print('+ ' + y)
        print()
    (e0, _, n0), (e1, _, n1) = check_text(old, a.talent), check_text(new, a.talent)
    print(f'口播字数 {n0} → {n1}{"".join(f"；“{w}” {spoken(old).count(w)} → {spoken(new).count(w)}" for w in CONF["catchphrases"])}；问句 {len(re.findall("[？?]", spoken(old)))} → {len(re.findall("[？?]", spoken(new)))}')
    print('想一想：哪一处下次换个产品也用得上？有就 propose，没有就不用问。')


def cmd_propose(a):
    sync()
    rs = rules()
    same = next((r for r in rs if r['status'] != '作废' and r['scope'] == a.scope and difflib.SequenceMatcher(None, r['rule'], a.rule).ratio() > .75), None)
    if same: print(f'已有相近的 {same["id"]}（{same["status"]}）：{same["rule"]}'); return
    nid = 'L%02d' % (max([int(r['id'][1:]) for r in rs if re.fullmatch(r'L\d+', r['id'])] or [0]) + 1)
    rs.append(dict(id=nid, rule=a.rule, scope=a.scope, status='候选', source=f'{OWNER} {today()[5:]} 改稿：{a.why}', updated=today(), stage=a.stage))
    write_rules(rs); push(f'候选 {nid}：{a.rule[:30]}'); print(f'候选编号 {nid}')


def cmd_set(a, status):
    sync()
    rs = rules(); r = next((r for r in rs if r['id'] == a.id), None)
    if not r: sys.exit(f'没有 {a.id}')
    if status == '作废' and r['status'] in ('有效', '待验证') and not a.why: sys.exit('推翻一条规则要写原因：reject 编号 --why "…"')
    if status == '有效' and r['status'] == '待验证' and r.get('have', 0) < r['need']: sys.exit(f'样本还不够：{r.get("have", 0)}/{r["need"]}。先用 evidence 编号 "…" --count 攒。')
    if status == '有效': r['source'] += f'；{today()[5:]} ' + ('样本够了，成立' if r['status'] == '待验证' else '编导确认')
    if status == '作废': r['overturned'] = dict(date=today(), reason=getattr(a, 'why', '') or '编导说不对')
    r['status'], r['updated'] = status, today()
    write_rules(rs); push(f'{"学会" if status == "有效" else "作废"} {a.id}：{r["rule"][:30]}')


def cmd_hypo(a):
    sync(); rs = rules()
    same = next((r for r in rs if r['status'] != '作废' and difflib.SequenceMatcher(None, r['rule'], a.rule).ratio() > .75), None)
    if same: print(f'已有相近的 {same["id"]}（{same["status"]}）：{same["rule"]}'); return
    nid = 'H%02d' % (max([int(r['id'][1:]) for r in rs if re.fullmatch(r'H\d+', r['id'])] or [0]) + 1)
    rs.append(dict(id=nid, rule=a.rule, scope='复盘', status='待验证', source=a.why, updated=today(), stage='复盘', test=a.test, need=a.need, have=0, evidence=[]))
    write_rules(rs); push(f'待验证 {nid}：{a.rule[:30]}'); print(f'编号 {nid}')


def cmd_evidence(a):
    sync(); rs = rules(); r = next((r for r in rs if r['id'] == a.id), None)
    if not r: sys.exit(f'没有 {a.id}')
    r.setdefault('evidence', []).append(dict(date=today(), text=a.text)); r['updated'] = today()
    if a.count: r['have'] = r.get('have', 0) + 1
    write_rules(rs); push(f'证据 {a.id}：{a.text[:30]}')
    if r.get('need'): print(f'{a.id} 样本 {r.get("have", 0)}/{r["need"]}' + ('，够了，可以问' + OWNER + '要不要定下来' if r.get('have', 0) >= r['need'] else ''))


def cmd_save(a):
    sync()
    body = read(a.file).strip(); name = re.sub(r'[\\/:*?"<>|\s]+', '_', f'{today()}-{a.brand}-{a.type}')
    d = ROOT / 'works' / a.talent; d.mkdir(parents=True, exist_ok=True); p = d / f'{name}.md'; i = 2
    while p.exists(): p = d / f'{name}-{i}.md'; i += 1
    write(p, f'---\ntalent: {a.talent}\nbrand: {a.brand}\ntype: {a.type}\nstatus: 定稿\nshared: {today()}\n---\n\n{body}\n')
    push(f'定稿：{a.talent} {a.brand} {a.type}')


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter); sp = ap.add_subparsers(dest='c', required=True)
    p = sp.add_parser('brief'); p.add_argument('talent'); p.add_argument('brand', nargs='?', default=''); p.set_defaults(f=cmd_brief)
    p = sp.add_parser('check'); p.add_argument('file'); p.add_argument('--talent', default=''); p.add_argument('--seconds', type=int, default=0); p.set_defaults(f=cmd_check)
    p = sp.add_parser('diff'); p.add_argument('old'); p.add_argument('new'); p.add_argument('--talent', default=''); p.set_defaults(f=cmd_diff)
    p = sp.add_parser('propose'); p.add_argument('rule'); p.add_argument('--scope', default='全部'); p.add_argument('--why', required=True); p.add_argument('--stage', default='写稿', choices=STAGES); p.set_defaults(f=cmd_propose)
    p = sp.add_parser('hypo'); p.add_argument('rule'); p.add_argument('--test', required=True); p.add_argument('--need', type=int, required=True); p.add_argument('--why', required=True); p.set_defaults(f=cmd_hypo)
    p = sp.add_parser('evidence'); p.add_argument('id'); p.add_argument('text'); p.add_argument('--count', action='store_true'); p.set_defaults(f=cmd_evidence)
    p = sp.add_parser('confirm'); p.add_argument('id'); p.set_defaults(f=lambda a: cmd_set(a, '有效'))
    p = sp.add_parser('reject'); p.add_argument('id'); p.add_argument('--why', default=''); p.set_defaults(f=lambda a: cmd_set(a, '作废'))
    p = sp.add_parser('save'); p.add_argument('file'); [p.add_argument(f'--{x}', required=True) for x in ('talent', 'brand', 'type')]; p.set_defaults(f=cmd_save)
    p = sp.add_parser('push'); p.add_argument('message'); p.set_defaults(f=lambda a: push(a.message))
    p = sp.add_parser('validate'); p.set_defaults(f=lambda a: (lambda e: (print('\n'.join(e) or '检查通过'), sys.exit(bool(e))))(validate()))
    a = ap.parse_args(argv); a.f(a)


if __name__ == '__main__': main()
