"""python3 tests/test_wb.py            全部
python3 tests/test_wb.py Check Data   快的
python3 tests/test_wb.py Flow Setup Public   会建临时仓库，慢一点
"""
import csv, json, os, re, subprocess, sys, tempfile, shutil, unittest
from pathlib import Path
ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / 'scripts')); sys.dont_write_bytecode = True
import wb, build_site as site
SKIP = shutil.ignore_patterns('.git', '_private', '_local', '__pycache__', 'node_modules')

class Check(unittest.TestCase):
    """口头禅和人名用固定的一份，换成自己的 config.json 以后照样能跑。"""
    def setUp(self):
        old = wb.CONF; wb.CONF = dict(old, speech_per_30s=[130, 150], catchphrases={'绝了': {'小满': 3, '阿梨': 0}}, not_this_person={'阿梨': ['阿树']}); self.addCleanup(setattr, wb, 'CONF', old)
    def errs(self, t, who='', s=0): return ' '.join(wb.check_text(t, who, s)[0])
    def test_catchphrase(self):
        self.assertIn('不说“绝了”', self.errs('阿梨：绝了', '阿梨'))
        self.assertEqual('', self.errs('小满：绝了，绝了', '小满'))
        self.assertIn('最多 3 处', self.errs('小满：绝了绝了绝了绝了', '小满'))
    def test_wrong_person(self):
        self.assertIn('阿树', self.errs('画面：阿树路过\n阿梨：来', '阿梨'))
        self.assertEqual('', self.errs('小满：阿树，过来', '小满'))
    def test_ai_tone_only_in_speech(self):
        self.assertIn('AI 腔', self.errs('阿梨：这不是面膜，而是仪式'))
        self.assertEqual('', self.errs('画面：不是近景而是全景\n阿梨：来'))
    def test_brackets(self): self.assertIn('【画面】', self.errs('【画面：近景】阿梨：来'))
    def test_length(self):
        self.assertIn('30 秒', self.errs('阿梨：' + '好' * 200, '阿梨', 30))
        self.assertEqual('', self.errs('阿梨：' + '好' * 140, '阿梨', 30))
    def test_name_only_on_first_line(self):
        t = '标题\n\n画面：手拿杯子\n阿梨：第一句\n第二句（插入素材）\n花字：不算\n\n画面：近景\n一边走一边\n阿梨：第三句'
        self.assertEqual('第一句\n第二句\n第三句', wb.spoken(t))
        self.assertIn('不说“绝了”', self.errs('阿梨：来\n绝了', '阿梨'))
    def test_banned(self): self.assertTrue(any('排毒' in w for w in wb.check_text('阿梨：我在排毒')[1]))

@unittest.skipUnless(site.CONF['demo'], '换成自己的数据后，这几项不适用')
class Data(unittest.TestCase):
    def test_brand_names(self):
        self.assertEqual([['雾屿'], ['雾屿'], ['第三杯水'], [], []], [site.brand_names(x) for x in ('雾屿清透防晒', 'fogisle预热', '补水面膜机制', '生日vlog', 'xcup3')])
    def test_brand_beats_product(self):
        self.assertEqual(['豆绿时刻'], site.brand_names('豆绿时刻补水面膜联名'))   # 写了品牌名，就不再按产品名猜
    def test_every_video_brand_is_known(self):
        self.assertEqual([], [v['title'] for v in site.rows('ops/videos.csv') if v['brand'] and site.brand_names(v['brand']) != [v['brand']]])
        self.assertTrue(all(bool(v['brand']) == bool(v['brand_by']) for v in site.rows('ops/videos.csv')))
    def test_outline_matches_data(self):
        o = site.outline(); self.assertEqual((5, 5), (len(o['says']), len(o['miss']))); vs = site.rows('ops/videos.csv')
        self.assertIn(f'{len(vs)} 条视频里有 {sum(int(v["hidden"]) for v in vs)} 条已经隐藏', ' '.join(x['e'] for x in o['says']))
        self.assertIn(f'至少 {sum(site.year().values())} 条', o['says'][0]['e'])
    def test_demo_scripts_pass_own_check(self):
        for w in site.works(): self.assertEqual([], wb.check_text(w['x'], w['t'])[0], w['n'])

@unittest.skipUnless(site.CONF['demo'], '换成自己的数据后，这几项不适用')
class Public(unittest.TestCase):
    """演示要能放心公开：真数据混进来，要么读不到，要么发不出去。"""
    def setUp(self):
        self.t = Path(tempfile.mkdtemp()); self.addCleanup(shutil.rmtree, self.t, True); self.c = self.t / 'c'; shutil.copytree(ROOT, self.c, ignore=SKIP); subprocess.run(['git', 'init', '-q', str(self.c)], check=True)
    def run_(self, name): p = subprocess.run([sys.executable, str(self.c / 'scripts' / name)], capture_output=True, text=True, encoding='utf-8'); return p.returncode, p.stdout + p.stderr
    def pages(self): return ''.join((self.c / '_local/site' / n).read_text(encoding='utf-8') for n in ('index.html', 'cockpit.html'))
    def test_private_figures_never_reach_demo_pages(self):
        b = json.loads((self.c / 'demo/business.json').read_text(encoding='utf-8')); b['talents'][0].update(gmv=98765, p0='真报价'); p = self.c / '_private/bi/business.json'; p.parent.mkdir(parents=True); p.write_text(json.dumps(b, ensure_ascii=False), encoding='utf-8')
        code, out = self.run_('build_site.py'); self.assertEqual(0, code, out); self.assertIn('没有读 _private', out); self.assertNotIn('98765', self.pages()); self.assertNotIn('真报价', self.pages()); self.assertEqual(0, self.run_('check_demo.py')[0], self.run_('check_demo.py')[1])
    def test_gate_stops_foreign_content(self):
        self.run_('build_site.py'); self.assertEqual(0, self.run_('check_demo.py')[0])
        def tamper(f, change, want, rebuild=True):
            p = self.c / f; old = p.read_bytes(); p.write_bytes(change(old.decode('utf-8')).encode('utf-8'))
            if rebuild: self.run_('build_site.py')
            code, out = self.run_('check_demo.py'); self.assertEqual(1, code, f); self.assertIn(want, out); p.write_bytes(old); self.run_('build_site.py')
        tamper('ops/calendar.csv', lambda s: s + '2026-12-28,阿梨,真任务,群里\n', '和重新生成的不一样')
        tamper('demo/business.json', lambda s: s.replace('3120', '3121'), '和重新生成的不一样')
        tamper('_local/site/cockpit.html', lambda s: s.replace('3120', '98765'), '业绩不是演示数据', False)
        tamper('_local/site/index.html', lambda s: s.replace('</body>', '138' + '00138000</body>'), '疑似手机号', False)
        tamper('config.json', lambda s: s.replace('"demo": true', '"demo": false'), '不是 true', False)
        (self.c / '_private').mkdir(exist_ok=True); (self.c / '_private/denylist.txt').write_text('# 说明\n雾屿\n', encoding='utf-8'); code, out = self.run_('check_demo.py'); self.assertEqual(1, code); self.assertIn('不能外传的词', out); self.assertNotIn('雾屿：', out)
    def test_same_input_same_bytes(self):
        out = set()
        for seed in '123': subprocess.run([sys.executable, str(self.c / 'scripts/build_site.py')], check=True, capture_output=True, env=dict(os.environ, PYTHONHASHSEED=seed)); out.add(self.pages())
        self.assertEqual(1, len(out))
    def test_images_only_in_docs(self):
        (self.c / 'ops/shot.png').write_bytes(b'x'); p = subprocess.run([sys.executable, str(self.c / 'scripts/wb.py'), 'validate'], capture_output=True, text=True, encoding='utf-8'); self.assertIn('图片里的字查不了', p.stdout)

@unittest.skipUnless(site.CONF['demo'], '已经换过了')
class Setup(unittest.TestCase):
    """拿到仓库的人换成自己的数据：从清空到看见第一张图。"""
    def test_from_template_to_first_page(self):
        with tempfile.TemporaryDirectory() as t:
            c = Path(t) / 'c'; shutil.copytree(ROOT, c, ignore=SKIP); g = lambda *a: subprocess.run(['git', '-C', str(c), *a], check=True, capture_output=True, text=True, encoding='utf-8').stdout
            g('init', '-q', '-b', 'main'); g('config', 'user.name', 't'); g('config', 'user.email', 't@t'); g('add', '.'); g('commit', '-qm', 'x')
            run = lambda *a: subprocess.run([sys.executable, str(c / 'scripts' / a[0]), *a[1:]], capture_output=True, text=True, encoding='utf-8')
            (c / 'x.md').write_text('没提交的'); p = run('setup.py', '--new', '--talents', '甲,乙'); self.assertNotEqual(0, p.returncode); self.assertIn('没提交', p.stderr); (c / 'x.md').unlink()
            p = run('setup.py', '--new', '--title', '我的台', '--owner', '老王', '--agent', '机器', '--talents', '甲,乙'); self.assertEqual(0, p.returncode, p.stdout + p.stderr)
            self.assertEqual([], [f.name for d in ('ops', 'knowledge', 'yearend') for f in (c / d).rglob('*') if f.is_file() and b'\r' in f.read_bytes()] + ['config.json'] * (b'\r' in (c / 'config.json').read_bytes()))      # Windows 上也不能写成 \r\n
            self.assertIn('还差 2 步', (c / '_local/site/cockpit.html').read_text(encoding='utf-8'))
            left = ''.join(f.read_text(encoding='utf-8') for d in ('ops', 'works', 'knowledge', 'yearend') for f in (c / d).rglob('*') if f.is_file()) + (c / 'config.json').read_text(encoding='utf-8')
            for w in ('阿梨', '南枝', '小满', '青芒', '雾屿', '阿编', '绝了', '家人们'): self.assertNotIn(w, left)
            self.assertNotIn('_private', g('status', '--porcelain', '-uall')); g('add', '.'); g('commit', '-qm', '换成自己的')      # 提交前检查要放行
            with open(c / 'ops/calendar.csv', 'a', encoding='utf-8') as f: f.write('2026-01-05,甲,第一件任务,群里\n')
            with open(c / 'ops/videos.csv', 'a', encoding='utf-8') as f: f.write('2026-01-08,甲,第一条视频,40,1200,0,,,生活记录\n')
            p = run('build_site.py'); self.assertEqual(0, p.returncode, p.stderr); h = (c / '_local/site/cockpit.html').read_text(encoding='utf-8')
            self.assertIn('第一条视频', h); self.assertIn('复制给机器', h); self.assertNotIn('虚构', h)
            self.assertNotEqual(0, run('setup.py', '--new', '--talents', '丙').returncode)      # 换过一次就不再清空
            self.assertNotEqual(0, run('make_demo.py').returncode)
            (c / 'knowledge/leak.md').write_text('ghp_' + 'a1B2' * 6); g('add', '.')
            self.assertNotEqual(0, subprocess.run(['git', '-C', str(c), 'commit', '-qm', 'x'], capture_output=True).returncode)

class Flow(unittest.TestCase):
    """两台电脑、一个远端：候选 → 编导确认 → 另一台开工时能看到。"""
    def setUp(self):
        self.t = Path(tempfile.mkdtemp()); r = self.t / 'r.git'
        self.sh('git', 'init', '-q', '--bare', '-b', 'main', r)
        a = self.t / 'a'; shutil.copytree(ROOT, a, ignore=SKIP)
        f = a / 'knowledge/rules.json'; f.write_text(json.dumps([r for r in json.loads(f.read_text(encoding='utf-8')) if r['id'][0] not in 'LH'], ensure_ascii=False), encoding='utf-8')   # 编号从 1 起，不受真实规则影响
        self.sh('git', 'init', '-q', '-b', 'main', a); self.cfg(a)
        self.sh('git', '-C', a, 'add', '.'); self.sh('git', '-C', a, 'commit', '-qm', 'x')
        self.sh('git', '-C', a, 'remote', 'add', 'origin', r); self.sh('git', '-C', a, 'push', '-qu', 'origin', 'main')
        self.sh('git', 'clone', '-q', r, self.t / 'b'); self.cfg(self.t / 'b')
    def tearDown(self): shutil.rmtree(self.t, ignore_errors=True)
    def cfg(self, d):
        for k, v in (('user.name', 't'), ('user.email', 't@t')): self.sh('git', '-C', d, 'config', k, v)
    def sh(self, *a): return subprocess.run([str(x) for x in a], check=True, capture_output=True, text=True, encoding='utf-8').stdout
    def wb(self, d, *a, code=0):
        p = subprocess.run([sys.executable, str(self.t / d / 'scripts/wb.py'), *a], capture_output=True, text=True, encoding='utf-8')
        self.assertEqual(code, p.returncode, p.stdout + p.stderr); return p.stdout + p.stderr
    def test_learn_loop(self):
        out = self.wb('a', 'propose', '测试规则甲乙丙', '--scope', '阿梨', '--why', '旧→新'); self.assertIn('L01', out)
        b = self.wb('b', 'brief', '阿梨'); self.assertIn('还没确认', b); self.assertNotIn('L01', b.split('还没确认')[0])
        self.wb('b', 'confirm', 'L01')
        self.assertIn('- L01 测试规则甲乙丙', self.wb('a', 'brief', '阿梨').split('## 旧稿')[0])
        self.assertNotIn('L01', self.wb('a', 'brief', '南枝'))
    def test_hypothesis_needs_samples(self):
        self.assertIn('H01', self.wb('a', 'hypo', '周末发的比平日好', '--test', '各攒两条', '--need', '2', '--why', '复盘'))
        self.assertIn('样本还不够', self.wb('b', 'confirm', 'H01', code=1))
        self.wb('b', 'evidence', 'H01', '看到一条线索'); self.assertIn('0/2', self.wb('b', 'evidence', 'H01', '又一条线索'))
        self.wb('b', 'evidence', 'H01', '样本一', '--count'); self.assertIn('够了', self.wb('a', 'evidence', 'H01', '样本二', '--count'))
        self.wb('a', 'confirm', 'H01')
        self.assertIn('要写原因', self.wb('a', 'reject', 'H01', code=1)); self.wb('a', 'reject', 'H01', '--why', '后来又不成立')
        x = [r for r in json.loads((self.t / 'a/knowledge/rules.json').read_text(encoding='utf-8')) if r['id'] == 'H01'][0]
        self.assertEqual(('作废', '后来又不成立', 4), (x['status'], x['overturned']['reason'], len(x['evidence'])))
    def test_two_machines_same_time(self):
        self.wb('a', 'propose', '甲机学到的一条', '--why', 'x')
        f = self.t / 's.txt'; f.write_text('南枝：定稿', encoding='utf-8')
        self.assertIn('并推送', self.wb('b', 'save', str(f), '--talent', '南枝', '--brand', '雾屿', '--type', '预热'))
    def test_two_machines_both_learn(self):
        self.wb('a', 'propose', '甲机学到的一条', '--why', 'x')
        self.assertIn('L02', self.wb('b', 'propose', '乙机完全另外说法', '--why', 'y'))
    def test_conflict_is_loud_and_clean(self):
        for d in 'ab':
            v = self.t / d / 'knowledge/vocabulary.md'; v.write_text(f'整篇改成{d}\n', encoding='utf-8')
        self.wb('a', 'push', 'a')
        self.assertIn('没推送成功', self.wb('b', 'push', 'b', code=1))
        self.assertNotIn('rebase', self.sh('git', '-C', self.t / 'b', 'status'))
    def test_private_blocked(self):
        (self.t / 'a/knowledge/x.md').write_text('ou_' + '0123456789abcdef' * 2, encoding='utf-8')
        self.assertIn('没有提交', self.wb('a', 'push', 'x', code=1))
    def test_email_blocked_but_git_address_allowed(self):
        f = self.t / 'a/knowledge/x.md'; f.write_text('git' + '@github.com:a/b.git', encoding='utf-8'); self.assertIn('并推送', self.wb('a', 'push', 'x'))
        for m in ('someone' + '@example.com', 'mygit' + '@example.com'): f.write_text(m, encoding='utf-8'); self.assertIn('疑似邮箱', self.wb('a', 'push', 'x', code=1))
    def test_push_failure_is_loud(self):
        self.sh('git', '-C', self.t / 'a', 'remote', 'set-url', 'origin', self.t / 'nowhere.git'); self.assertNotIn('已存好', self.wb('a', 'propose', '推不出去', '--why', 'x', code=1))

if __name__ == '__main__': unittest.main()
