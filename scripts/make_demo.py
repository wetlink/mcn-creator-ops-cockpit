#!/usr/bin/env python3
"""生成演示数据。人名、品牌、数字、稿子全部是编的，种子固定，跑几次结果都一样。

会覆盖 ops/、works/、yearend/、demo/ 下的演示文件，只在 config.json 里 demo 为 true 时才肯跑。
"""
import csv, datetime, json, math, random, shutil, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parent.parent
CONF = json.loads((ROOT / 'config.json').read_text(encoding='utf-8'))
R = random.Random(20261218); D = datetime.date; day = datetime.timedelta
T1, T2, T3, T4 = '阿梨', '南枝', '小满', '青芒'; LIVE, LIFE, HOWTO, TRACE = CONF['forms']

# 品牌、别的叫法、产品、一句卖点、怎么演示、往来多不多
B = [('雾屿', 'FOGISLE', '清透防晒', '抹开不发白，补涂也不搓泥', '挤一泵在手背上推开', 9), ('柚子气象', '', '柚子沐浴油', '遇水变成细泡，冲完不假滑', '手心搓出泡沫', 8), ('第三杯水', 'CUP3', '补水面膜', '膜布薄，敷着能走来走去', '对着灯看膜布的厚度', 8), ('小行星梳妆台', '', '九色眼影盘', '颜色都是日常能出门的', '手指蘸一下抹在手臂上', 7),
     ('云朵制造所', '', '云朵枕', '侧睡肩膀不顶', '侧躺下去看肩膀的位置', 6), ('晴天备忘', '', '折叠伞', '单手就能收', '单手收伞', 5), ('木棉信号', '', '针织开衫', '不起球，空调房刚好', '拉一下袖口看回弹', 6), ('青团日和', '', '杂粮脆', '一袋的量正好垫肚子', '掰一片听声音', 5),
     ('苔原来信', 'TUNDRA', '润手霜', '涂完马上能打字', '涂完直接敲键盘', 6), ('七分糖研究所', '', '低糖酸奶碗', '料是料，奶是奶', '一勺挖到底', 5), ('月台咖啡', '', '冻干咖啡', '冷水也能化开', '丢进冰水里晃两下', 6), ('纸飞机文具', '', '手账本', '钢笔写不透', '翻到背面看有没有透', 3),
     ('海盐邮局', '', '海盐洗发水', '蓬得起来，第二天还在', '拨一下发根', 5), ('薄荷频道', '', '薄荷牙膏', '凉得刚好，不辣嘴', '挤在牙刷上', 4), ('北纬三度', '', '保温杯', '杯盖一拧就开', '单手拧开杯盖', 3), ('豆绿时刻', '', '丝绒口红', '喝完水还在', '喝一口水看杯沿', 6),
     ('琥珀街', '', '香薰蜡烛', '点着和没点是两种味道', '凑近闻一下', 3), ('松果电台', '', '坚果棒', '不粘牙', '咬一口给镜头看断面', 3), ('白噪音家居', '', '四件套', '洗完不用熨', '抖开铺平', 4), ('橙子汽水局', '', '气泡水', '气足，不甜', '拧开听那一声', 4),
     ('旧书店香氛', '', '木质香水', '像刚翻开的书', '喷在手腕上', 3), ('风铃草手作', '', '发带', '跑步也不掉', '甩两下头', 2), ('蓝莓星期五', '', '蓝莓干', '酸在前面', '倒一把在手心', 2), ('棉花糖实验', '', '洁面慕斯', '一按就是泡', '按一泵倒过来不掉', 4),
     ('夜航灯', '', '真丝眼罩', '不勒耳朵', '戴上转一圈', 2), ('圆规收纳', '', '收纳盒', '叠起来不倒', '叠三层推一下', 2), ('小铜锣厨具', '', '不粘锅', '煎蛋自己会滑', '晃一下锅', 3), ('月光邮差', '', '棉睡衣', '领口不卡脖子', '拉一下领口', 3),
     ('拾光机', '', '拍立得相册', '装得下一整年', '从头翻到尾', 1), ('林间小路', '', '徒步鞋', '下坡脚趾不顶', '踩石头', 2), ('热可可计划', '', '热可可', '不结块', '倒热水搅两圈', 1), ('银杏巷', '', '羊毛围巾', '不扎', '绕两圈', 2), ('雨后操场', '', '运动袜', '不往下滑', '原地跳几下', 2), ('盐焗月亮', '', '海苔卷', '不掉渣', '咬一口给镜头看', 1)]
CARDS = ['雾屿', '柚子气象', '第三杯水', '小行星梳妆台', '木棉信号', '苔原来信', '月台咖啡', '豆绿时刻']   # 故意只给一部分品牌备资料

LIFES = {T1: ['搬家第一天，纸箱当饭桌', '去露营，锅忘带了', '陪我妈逛了一天菜市场', '下雨天在家做了一桌菜', '第一次自己修好水龙头', '给阿树过生日，蛋糕塌了', '换季大扫除，翻出十年前的日记', '坐夜车去看海', '早市五点半开门', '我家猫第一次出远门', '学了三天游泳', '一个人把沙发扛上六楼', '回老家摘柿子'],
         T2: ['二十四小时不看手机', '一个人去看了场老电影', '骑车绕湖一圈', '旧毛衣改成了抱枕', '在图书馆坐了一整天', '跟外婆学包粽子', '给阳台换了新花', '凌晨四点的面包店'],
         T3: ['第一次摆摊，卖出去三件', '爬山爬到一半想回家', '帮朋友搬花店', '停电的晚上']}
PRE = ['今晚见，先看{p}', '{b}的机制，我算给你听', '{p}别急着下单，先听我说完', '明晚七点，{b}回来了', '{p}要囤几件，看你家几口人', '{b}预热，我把话说短点', '开播前先回答三个{p}的问题', '今晚这场，{p}排第一个', '{b}这次给得挺大方', '还剩一天，{p}的账我算好了', '{p}开播前最后一条', '问最多的还是{b}']
HOW = ['{p}这样用，三步就够', '手残也能学会的{p}用法', '{p}用错半年，今天改过来', '{b}{p}，一分钟讲明白', '早上七分钟，{p}放在第几步', '{p}适合谁，不适合谁']
TRC = ['去{b}的工厂看了一天', '{p}是怎么做出来的', '跟着{b}的师傅上了一天班']

def likes(who, form, big=0):
    base = {T1: {LIVE: 1500, LIFE: 9800, HOWTO: 3300, TRACE: 4200}, T2: {LIVE: 460, LIFE: 3400, HOWTO: 980, TRACE: 1500}, T3: {LIVE: 760, LIFE: 4200, HOWTO: 1750, TRACE: 2300}}[who][form]
    v = base * math.exp(R.gauss(0, .68)); return int(round(v, -2) if v >= 10000 else round(v))

def write(p, head, rs):
    with open(ROOT / p, 'w', encoding='utf-8', newline='') as f: w = csv.writer(f, lineterminator='\n'); w.writerow(head); w.writerows(rs)

def script(who, b, form):
    """几种开头轮着用，格式和真实交稿一致：一行一个动作，不带【】。"""
    n, _, p, pt, show, _ = b; small = R.choice(['早上赶着出门', '刚洗完澡', '收拾到一半', '等外卖的时候', '朋友来家里', '睡前躺着刷手机'])
    L = {LIVE: [f'画面：{small}，顺手拿起{p}', f'{who}：先别走，说两句{n}', f'这次的机制我自己算过一遍', f'画面：{show}', f'{who}：{pt}', '花字：机制以直播间为准', f'{who}：想要的今晚早点来，我先把它放第一个', '画面：把产品放回桌上', f'{who}：好了，我去换衣服'],
         HOWTO: [f'画面：近景，{show}', f'{who}：{p}我以前都用错了', '第一步，量别多，一点就够', '第二步，等它自己待一会儿', f'第三步你看，{pt}', f'画面：{small}，对镜头展示', f'{who}：就三步，学会了吗'],
         TRACE: [f'画面：清早，{n}的门口', f'{who}：今天来看{p}怎么做的', '画面：跟着师傅走进车间', f'{who}：师傅说这一步最费时间', f'画面：{show}', f'{who}：怪不得，{pt}', '花字：师傅做了十几年', f'{who}：中午还蹭了顿食堂'],
         LIFE: [f'画面：{small}', f'{who}：今天没什么正事', '画面：慢悠悠收拾东西', f'{who}：顺便用一下{p}', f'画面：{show}', f'{who}：{pt}', '画面：关灯', f'{who}：行，明天再说']}[form]
    if who == T1 and form in (LIVE, LIFE): L[1] = L[1].replace('：', '：嘿嘿，', 1)
    return '\n'.join(L)

def main():
    if not CONF.get('demo'): sys.exit('config.json 里 demo 不是 true，不覆盖你的数据。')
    pickb = lambda: R.choices(B, [b[5] ** 1.5 for b in B])[0]
    videos, cal, works = [], [], []; used = set()
    plan = {T1: {LIVE: 21, LIFE: 13, HOWTO: 8, TRACE: 3}, T2: {LIVE: 23, LIFE: 8, HOWTO: 7, TRACE: 2}, T3: {LIVE: 17, LIFE: 4, HOWTO: 9, TRACE: 2}}
    for who, m in plan.items():
        for form, n in m.items():
            for k in range(n):
                b = pickb() if form != LIFE else None; tp = {LIVE: PRE, HOWTO: HOW, TRACE: TRC}.get(form)
                for _ in range(60):
                    title = LIFES[who][k] if form == LIFE else R.choice(tp).format(b=b[0], p=b[2])
                    if title not in used: break
                    b = pickb() if b else None
                used.add(title); d = D(2026, 9, 1) + day(R.randrange(61)); by = ''
                if b: by = '标题' if b[0] in title else R.choice(['排期', '排期', '稿件', '同系列', ''])
                v = [d, who, title, R.randrange(34, 75) if form != LIFE else R.randrange(90, 260), likes(who, form), int(form == LIVE and R.random() < .72), b[0] if by else '', by, form]; videos.append(v)
                if b and (by in ('排期', '稿件') or R.random() < .62): cal.append([d - day(R.randrange(5, 15)), who, f'{b[0]}{b[2]}{R.choice({LIVE: ["直播预热", "机制2条", "预热1条", "机制1条、卖点1条"], HOWTO: ["用法1条", "卖点2条"], TRACE: ["溯源脚本"]}[form])}', '群里'])
                if b and (by == '稿件' or R.random() < .36): works.append([d - day(R.randrange(1, 5)), who, b, form])
    # 9–10 月以外的排期，和给其他人写的活
    for _ in range(96):
        d = D(2026, 7, 6) + day(R.randrange(176))
        if D(2026, 9, 1) <= d <= D(2026, 10, 25): d += day(58)
        if d > D(2026, 12, 16): continue
        b = pickb(); who = R.choices([T1, T2, T3, T4, '其他'], [30, 25, 24, 12, 9])[0]; t = f'{b[0]}{b[2]}{R.choice(["直播预热", "卖点2条", "机制2条", "用法1条", "种草vlog"])}'
        cal.append([d, who, ('云雀' if who == '其他' else '') + t, R.choice(['群里', '群里', '日历表'])])
        if who != '其他' and R.random() < .24: works.append([d + day(1), who, b, R.choice([LIVE, HOWTO, LIFE])])
    cal += [[D(2026, 11, 6), '其他', '九月十月复盘会', '日历表'], [D(2026, 8, 20), '其他', '新人培训', '日历表']]
    F = {b[0]: b for b in B}
    for d, who, n, t in ((D(2026, 12, 19), T2, '雾屿', '清透防晒升级款，机制2条'), (D(2026, 12, 20), T1, '第三杯水', '补水面膜直播预热'), (D(2026, 12, 22), T3, '月台咖啡', '冻干咖啡用法1条'), (D(2026, 12, 24), T4, '木棉信号', '针织开衫种草vlog'), (D(2026, 12, 27), T1, '小铜锣厨具', '不粘锅溯源脚本')): cal.append([d, who, n + t, '群里'])
    cal.sort(key=lambda c: (c[0], c[1], c[2])); videos.sort(key=lambda v: (v[0], v[1], v[2])); works = [w for w in works if w[0] <= D(2026, 12, 17)]
    write('ops/calendar.csv', ['date', 'talent', 'task', 'source'], cal); write('ops/videos.csv', ['date', 'talent', 'title', 'seconds', 'likes', 'hidden', 'brand', 'brand_by', 'form'], videos)
    write('ops/brands.csv', ['brand', 'aliases', 'products'], [[b[0], b[1], b[2]] for b in B])
    shutil.rmtree(ROOT / 'works', ignore_errors=True); seen = {}
    for d, who, b, form in sorted(works, key=lambda w: (w[0], w[1], w[2][0])):
        name = f'{who}{b[0]}{b[2]}{form}'; seen[name] = k = seen.get(name, 0) + 1; p = ROOT / 'works' / who / f'{name}{f" 第{k}稿" if k > 1 else ""}.md'.replace(' ', '_'); p.parent.mkdir(parents=True, exist_ok=True)
        p.write_bytes((f'---\ntalent: {who}\nbrand: {b[0]}\ntype: {form}\nstatus: 定稿\nshared: {d}\n---\n\n{script(who, b, form)}\n').encode('utf-8'))
    shutil.rmtree(ROOT / 'knowledge/brands', ignore_errors=True); (ROOT / 'knowledge/brands').mkdir(parents=True)
    for n in CARDS:
        _, _, p, pt, show, _ = F[n]; (ROOT / f'knowledge/brands/{n}{p}.md').write_bytes((f'# {n}{p}\n\n以当次 brief 为准，这里只记反复用得上的。\n\n- 先讲这一点：{pt}\n- 演示：{show}，近景一次拍完\n- 不说“最”“第一”，不和别家比\n- 价格和赠品每场都变，写之前先问\n').encode('utf-8'))
    done = [c for c in cal if c[0] <= D(2026, 12, 17) and not any(w in c[2] for w in ('复盘', '培训'))]
    idx = [[c[1] if c[1] != '其他' else '云雀', next((f for f, w in ((LIVE, '预热'), (LIVE, '机制'), (TRACE, '溯源'), (LIFE, 'vlog')) if w in c[2]), HOWTO), c[2], R.choice([1, 1, 2, 2, 3]), c[0]] for c in done]
    write('yearend/2026/scripts-index.csv', ['达人', '类型', '稿件', '折算条数', '日期'], idx)
    # 编出来的业绩，单位万；真实项目里这份文件只在 _private/，不进仓库
    biz = [(T1, '直播', 3120, 5000, 9600, 212, 300, 640, 118, 6, 21, -3.4, '4.5 万', '5 万'), (T2, '直播', 1460, 3600, 6800, 148, 180, 400, 131, 3, 12, -1.9, '3 万', '3 万'), (T3, '直播', 1980, 3200, 6000, 96, 160, 360, 97, 2, 14, -.8, '2.8 万', '3.2 万'), (T4, '直播', 2650, 3000, 5200, 84, 120, 260, 40, 1, 9, 2.6, '3.5 万', '3.5 万'),
           ('石榴', '内容', 0, 0, 0, 176, 160, 330, 36, 5, 8, 4.6, '2.2 万', '3 万'), ('白榆', '内容', 0, 0, 0, 58, 110, 220, 28, 1, 6, -.7, '1.8 万', '1.8 万'), ('阿橘', '内容', 0, 0, 0, 91, 90, 200, 31, 2, 7, 2.7, '1.5 万', '2 万')]
    keys = 'n kind gmv gmvT gmvY ad adT adY scripts big small fans p0 p1'.split(); (ROOT / 'demo').mkdir(exist_ok=True)
    (ROOT / 'demo/business.json').write_bytes((json.dumps(dict(note='虚构数据，单位万。真实业绩放 _private/bi/business.json，不进仓库', through='6 月底', talents=[dict(zip(keys, b)) for b in biz]), ensure_ascii=False, indent=1) + '\n').encode('utf-8'))
    # 年终提纲：句子是人写的，数字从上面现算，保证和页面对得上
    n = lambda f: [v for v in videos if v[8] == f]; tot = sum(v[4] for v in videos); share = lambda f: round(sum(v[4] for v in n(f)) / tot * 100); units = sum(i[3] for i in idx); top = max(videos, key=lambda v: v[4]); no_big = [t['name'] for t in CONF['talents'] if t.get('standard') and not any(v[1] == t['name'] and v[4] >= t['standard'][1] for v in videos)]
    hid = sum(v[5] for v in videos); per = lambda b: len({c[0].month for c in cal if b in c[2]}); again = sum(per(b[0]) > 1 for b in B)
    says = [('活比去年多了，但不再是一条一条地赶。', f'能数出来的脚本至少 {units} 条，分给 {len(CONF["talents"])} 位固定达人和几位临时的。'), (f'{LIVE}写得最多，被记住的却是{LIFE}。', f'{CONF["period"]} {len(videos)} 条视频里，{LIVE}占 {round(len(n(LIVE)) / len(videos) * 100)}% 的条数、{share(LIVE)}% 的赞；{LIFE}占 {round(len(n(LIFE)) / len(videos) * 100)}% 的条数、{share(LIFE)}% 的赞。最高的一条是《{top[2]}》。'),
            ('三个人的稿子，遮住名字也认得出是谁的。', f'{T1}可以得意一点，{T2}要安静，{T3}不演。三个人的卡片都写进了仓库。'), ('数据丢得太多，复盘常常没有依据。', f'{len(videos)} 条视频里有 {hid} 条已经隐藏，后面查不到了。'), ('明年先补两样：老品牌的资料，和下架前的后台截图。', f'{again} 个品牌来过不止一个月，有资料的品牌一共只有 {len(CARDS)} 个。')]
    y = ROOT / 'yearend/2026'; (y / 'outline.md').write_bytes(('# 年终总结｜提纲\n\n先把这几句定下来，再展开写。\n\n' + '\n'.join(f'{i}. **{t}**\n   证据：{e}' for i, (t, e) in enumerate(says, 1)) + '\n').encode('utf-8'))
    (y / 'facts.md').write_bytes((f'# 年终总结｜事实底账\n\n每个数都要能指到一份文件。\n\n| 数 | 是什么 | 来源 | 能不能用 |\n|---|---|---|---|\n| {units} 条 | 脚本，按“机制 2 条”这类说法折算 | `scripts-index.csv` | 只能说“至少” |\n| {len(videos)} 条 | {CONF["period"]}有点赞记录的视频 | `ops/videos.csv` | 能用 |\n\n## 还缺\n\n1. 下半年每位达人的直播 GMV 和广告收入。\n2. {CONF["next"]}每条视频的点赞。\n3. 公司对总结的格式和页数要求。\n4. 想放进总结的截图和花絮。\n5. 和隔壁组合作的部分怎么算。\n').encode('utf-8'))
    print(f'排期 {len(cal)}，视频 {len(videos)}，稿子 {len(works)}，品牌 {len(B)}；没有大爆款的：{no_big or "没有"}')
if __name__ == '__main__': main()
