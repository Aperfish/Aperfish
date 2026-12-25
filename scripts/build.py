"""Draw the profile README graphics (assets/*.svg) from live GitHub data.

    python scripts/build.py                    fetch data, write assets/ (needs GITHUB_TOKEN)
    python scripts/build.py --data d.json      use saved data instead of fetching
    python scripts/build.py --save-data d.json also save what was fetched
    python scripts/build.py --still            no entrance animation, for screenshots
    python scripts/build.py --subset           rebuild fonts/ after adding new Chinese characters

Text is outlined to paths, so readers need no fonts. Latin text uses Bahnschrift, which ships
with Windows and is not redistributable: run this on Windows.
"""
import argparse, base64, collections, datetime, json, os, pathlib, urllib.request

from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.pens.transformPen import TransformPen
from fontTools.ttLib import TTFont

HERE = pathlib.Path(__file__).resolve().parent
USER = 'Aperfish'
WINFONTS = pathlib.Path(os.environ.get('WINDIR', 'C:/Windows')) / 'Fonts'
NOTO = HERE / 'fonts' / 'NotoSansSC-subset.ttf'

ap = argparse.ArgumentParser()
ap.add_argument('--out', type=pathlib.Path, default=HERE.parent / 'assets')
ap.add_argument('--data', type=pathlib.Path)
ap.add_argument('--save-data', type=pathlib.Path)
ap.add_argument('--still', action='store_true')
ap.add_argument('--subset', action='store_true')
args = ap.parse_args()

if args.subset:
    from fontTools import subset
    text = ''.join(sorted({c for c in pathlib.Path(__file__).read_text(encoding='utf-8') if ord(c) > 0x7f}))
    opt = subset.Options(layout_features=[], name_IDs=['*'], notdef_outline=True)
    font = subset.load_font(str(WINFONTS / 'NotoSansSC-VF.ttf'), opt)
    sub = subset.Subsetter(opt); sub.populate(text=text + ' /'); sub.subset(font)
    subset.save_font(font, str(NOTO), opt)
    raise SystemExit(f'{NOTO.name}: {len(text)} characters, {NOTO.stat().st_size // 1024} KB')

# ---------- what the page says ----------
FACTS = [('入职', 'JOINED', '2020.05.16'), ('驻地', 'BASE', 'TAIWAN'), ('编号', 'ID', '65441468')]
# stage code, repository, description (two lines), language, license, phone name lines, phone description
CARDS = [
    ('FC-1', 'facet-crystal', 'Claude 桌面端 Code 页的水晶主题，', '附 GPU 地平线辉光与手绘像素伙伴', 'TypeScript', 'GPL-3.0', ['facet-crystal'], 'Claude 水晶主题'),
    ('PR-1', 'PinnedRelicsMod', '吉星派对筹码置顶模组，', '按自定义名单横排显示持有的筹码', 'C#', 'AGPL-3.0', ['PinnedRelicsMod'], '吉星派对筹码置顶'),
    ('AM-1', 'CesiumLoader-Android-MOD', '吉星派对 Android 端', 'CesiumLoader 模组与悬浮窗', 'C#', 'MIT', ['CesiumLoader-', 'Android-MOD'], '吉星派对安卓模组'),
    ('RM-1', 'ResendMailIsle', '基于 Resend API 的', 'Windows 桌面邮件客户端', 'C#', 'MIT', ['ResendMailIsle'], 'Windows 邮件客户端'),
    ('AP-1', 'astrbot_plugin_agy_pulse', 'AstrBot 插件，追踪 Antigravity', '公共额度重置与规则预警', 'Python', 'MIT', ['astrbot_plugin_', 'agy_pulse'], 'Antigravity 额度'),
    ('IP-1', 'comment-next-ip-addon', 'Halo 评论组件的 IP 属地扩展，', '支持国内外分流与区县显示', 'Java', 'GPL-3.0', ['comment-next-', 'ip-addon'], '评论 IP 属地扩展'),
]

# ---------- data ----------
QUERY = '''query($u:String!){user(login:$u){
  contributionsCollection{contributionCalendar{weeks{contributionDays{date contributionCount contributionLevel}}}}
  repositories(first:100,ownerAffiliations:OWNER,isFork:false,privacy:PUBLIC){nodes{
    name latestRelease{tagName} languages(first:50){edges{size node{name}}}}}}}'''


def fetch():
    req = urllib.request.Request(
        'https://api.github.com/graphql',
        json.dumps({'query': QUERY, 'variables': {'u': USER}}).encode(),
        {'Authorization': 'bearer ' + os.environ['GITHUB_TOKEN'], 'User-Agent': 'profile-readme'})
    with urllib.request.urlopen(req, timeout=30) as res:
        body = json.load(res)
    if body.get('errors'):
        raise SystemExit(f"GitHub API error: {body['errors']}")
    user = body['data']['user']
    langs, versions = collections.Counter(), {}
    for repo in user['repositories']['nodes']:
        if repo['name'] == USER:  # this profile repository is not a project
            continue
        versions[repo['name']] = (repo['latestRelease'] or {}).get('tagName')
        for e in repo['languages']['edges']:
            langs[e['node']['name']] += e['size']
    return {'weeks': user['contributionsCollection']['contributionCalendar']['weeks'],
            'langs': dict(langs), 'versions': versions}


data = json.loads(args.data.read_text(encoding='utf-8')) if args.data else fetch()
# Stop before touching any file when the answer is incomplete.
missing = [c[1] for c in CARDS if c[1] not in data['versions']]
if len(data['weeks']) < 26 or not data['langs'] or missing:
    raise SystemExit(f"Incomplete data: {len(data['weeks'])} weeks, {len(data['langs'])} languages, missing repositories {missing}")
if args.save_data:
    args.save_data.write_text(json.dumps(data, ensure_ascii=False), encoding='utf-8')

# ---------- drawing ----------
LATIN, CJK = TTFont(WINFONTS / 'bahnschrift.ttf'), TTFont(NOTO)
latin_map, cjk_map = LATIN.getBestCmap(), CJK.getBestCmap()
_sets = {}


def glyphs(font, **loc):
    key = (id(font), *loc.items())
    if key not in _sets:
        _sets[key] = font.getGlyphSet(location=loc)
    return _sets[key]


def layout(s, size, w, wd, tr):
    items, adv = [], 0
    for ch in s:
        if ord(ch) < 0x2000 and ord(ch) in latin_map:
            g, n, k = glyphs(LATIN, wght=min(w, 700), wdth=wd), latin_map[ord(ch)], size / LATIN['head'].unitsPerEm
        elif ord(ch) in cjk_map:
            g, n, k = glyphs(CJK, wght=w), cjk_map[ord(ch)], size / CJK['head'].unitsPerEm
        else:
            raise SystemExit(f'No glyph for {ch!r}: run "python scripts/build.py --subset" on Windows')
        items.append((g, n, k, adv))
        adv += g[n].width * k + tr
    return items, adv - tr


def num(v):
    return f'{v:.1f}'.rstrip('0').rstrip('.')


def T(x, y, s, size, fill, w=400, wd=100, tr=0, a='start'):
    """Outlined text. w: weight, wd: width axis (75 to 100), tr: tracking in px."""
    items, adv = layout(s, size, w, wd, tr)
    x -= {'start': 0, 'middle': adv / 2, 'end': adv}[a]
    out = ''
    for g, n, k, dx in items:
        pen = SVGPathPen(g, ntos=num)
        g[n].draw(TransformPen(pen, (k, 0, 0, -k, x + dx, y)))
        out += pen.getCommands()
    return f'<path d="{out}" fill="{fill}" />'


def fit(s, size, w, room):
    """Widest width-axis value that keeps s inside room."""
    return next((wd for wd in (90, 85, 80) if layout(s, size, w, wd, 0)[1] <= room), 75)


def R(x, y, w, h, f, e=''): return f'<rect x="{x}" y="{y}" width="{w}" height="{h}" fill="{f}" {e}/>'
def P(pts, f, e=''): return f'<polygon points="{pts}" fill="{f}" {e}/>'
def L(x1, y1, x2, y2, s, w=1, e=''): return f'<path d="M{x1} {y1}L{x2} {y2}" stroke="{s}" stroke-width="{w}" fill="none" {e}/>'


CSS = '' if args.still else '''<style>
.in{animation:in .7s cubic-bezier(.16,1,.3,1) both}.up{animation:up .7s cubic-bezier(.16,1,.3,1) both}
.gx{transform-box:fill-box;transform-origin:left;animation:gx .8s cubic-bezier(.16,1,.3,1) both}
.pulse{animation:p 2s ease-in-out infinite}
.d1{animation-delay:.12s}.d2{animation-delay:.24s}.d3{animation-delay:.36s}
@keyframes in{from{opacity:0;transform:translateX(-16px)}}@keyframes up{from{opacity:0;transform:translateY(14px)}}
@keyframes gx{from{transform:scaleX(0)}}@keyframes p{50%{opacity:.25}}
@media (prefers-reduced-motion:reduce){*{animation:none!important}}</style>'''
files = {}


def add(suffix, name, w, h, title, body, defs='', ox=0, vw=None):
    files[name + suffix] = (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="{ox} 0 {vw or w} {h}" width="{vw or w}" height="{h}" role="img" aria-label="{title}">'
                   f'<title>{title}</title>{CSS}<defs>{defs}<clipPath id="v"><rect width="{w}" height="{h}"/></clipPath></defs><g clip-path="url(#v)">{body}</g></svg>')


INK, PAP, SIG = '#0b0e10', '#f4f6f6', '#18d1ff'  # near-black, paper, signal cyan
# One palette per GitHub theme. The cyan is too pale to read as text on paper, so text has its own.
# bg/fg: panel and main text; block/on_block: solid tags and what sits on them; none: an empty day
THEMES = {
    '': dict(bg=INK, fg='#fff', block=PAP, on_block=INK, body='#d5dadb', muted='#8d9396', link='#5b6367', signal=SIG, version='#c8eb21',
             grid=(SIG, 1), level=SIG, none=('#fff', .07), peak='#d9f8ff'),
    '-light': dict(bg='#f1f4f5', fg=INK, block=INK, on_block=PAP, body='#2b3337', muted='#596266', link='#a3abae', signal='#00708f', version='#55700a',
                   grid=(INK, .75), level='#009fcb', none=(INK, .07), peak='#004a61'),
}


def pattern(i, s, c, o): return f'<pattern id="{i}" width="{s}" height="{s}" patternUnits="userSpaceOnUse"><path d="M{s} 0H0V{s}" fill="none" stroke="{c}" stroke-opacity="{o}"/></pattern>'


def icon(kind, x, y, s, c):
    d = {'pen': 'M4 20l1.2-5L16.5 3.7a1.8 1.8 0 0 1 2.6 0l1.2 1.2a1.8 1.8 0 0 1 0 2.6L9 18.800 4 20zM14 6.500l3.500 3.500',
         'code': 'M8 6l-6 6 6 6M16 6l6 6-6 6M13.500 4l-3 16'}[kind]
    return f'<path transform="translate({x} {y}) scale({s / 24})" d="{d}" fill="none" stroke="{c}" stroke-width="2"/>'


def art(name, x, y, w, h):
    """The header illustration ("spring", drawn by Aperfish), already flattened with its slanted edge."""
    src = base64.b64encode((HERE / 'art' / f'{name}.webp').read_bytes()).decode()
    return f'<image href="data:image/webp;base64,{src}" x="{x}" y="{y}" width="{w}" height="{h}" class="up"/>'


NAME = '囚魚玖 / Aperfish — 插画手，业余 vibecoding'

total = sum(data['langs'].values())
top = sorted(data['langs'].items(), key=lambda kv: (-kv[1], kv[0]))[:5]
lang_title = '语言构成：' + '，'.join(f'{l} {v / total * 100:.1f}%' for l, v in top)


def count(weeks): return sum(q['contributionCount'] for w in weeks for q in w['contributionDays'])


def draw(suffix, c):
    """Draw every graphic once in the palette c."""
    bg, fg, block, on_block, body, muted, signal = (c[k] for k in ('bg', 'fg', 'block', 'on_block', 'body', 'muted', 'signal'))

    def save(*a): add(suffix, *a)
    def grid(size, opacity): return pattern('g', size, c['grid'][0], round(opacity * c['grid'][1], 3))

    # hero
    b = R(0, 0, 880, 420, bg) + R(0, 0, 880, 420, 'url(#g)') + art('hero', 386, 0, 494, 420)
    b += P('716,420 731,388 880,388 880,420', bg) + T(868, 410, 'ILLUST. APERFISH', 14, block, 600, 80, .8, 'end')
    b += R(40, 36, 34, 6, SIG, 'class="gx"') + T(84, 44, 'PERSONNEL FILE', 14, block, 500, 100, 2) + T(234, 44, '/ 人事档案', 13, muted)
    b += '<g class="in d1">' + T(36, 154, '囚魚玖', 96, fg, 900, tr=-3) + '</g><g class="in d2">' + T(40, 202, 'APERFISH', 40, muted, 700, 75, 1) + '</g><g class="up d2">'
    for x, ic, z, e, on in [(40, 'pen', '插画手', 'ILLUSTRATOR', 1), (190, 'code', '业余 VIBECODING', 'SIDE PROJECT', 0)]:
        b += R(x, 232, 44, 44, block if on else 'none', '' if on else f'stroke="{block}"') + icon(ic, x + 10, 242, 24, on_block if on else block)
        b += T(x + 54, 251, z, 16, fg, 700, 85) + T(x + 54, 270, e, 12, muted, wd=90, tr=.8)
    b += '</g><g class="up d3">' + L(40, 310, 378, 310, fg, 1, 'stroke-opacity=".22"')
    for x, (z, e, v) in zip((40, 170, 286), FACTS):
        b += T(x, 336, z, 13, muted) + T(x + 32, 336, e, 12, muted, tr=1) + T(x, 366, v, 23, fg, 600, 85, .5)
    save('hero', 880, 420, NAME, b + '</g>', grid(40, .08))

    b = R(0, 0, 440, 566, bg) + R(0, 0, 440, 566, 'url(#g)')
    b += art('hero-m', 0, 0, 440, 350)
    b += '<g class="in d1">' + T(20, 430, '囚魚玖', 78, fg, 900, tr=-2) + '</g><g class="in d2">' + T(420, 428, 'APERFISH', 34, muted, 700, 75, 1, 'end') + '</g><g class="up d2">'
    for x, ic, z, on in [(22, 'pen', '插画手', 1), (166, 'code', '业余 VIBECODING', 0)]:
        b += R(x, 450, 38, 38, block if on else 'none', '' if on else f'stroke="{block}"') + icon(ic, x + 8, 458, 22, on_block if on else block) + T(x + 50, 476, z, 20, fg, 700)
    b += '</g><g class="up d3">' + L(22, 504, 418, 504, fg, 1, 'stroke-opacity=".22"')
    for x, (z, e, v) in zip((22, 166, 290), FACTS):
        b += T(x, 526, z, 15, muted) + T(x, 552, v, 23, fg, 600, 85, .3)
    save('hero-m', 440, 566, NAME, b + '</g>', grid(40, .08))

    # section headers
    for n, no, en, zh, note in [('h1', '01', 'OPERATIONS', '作战记录', '点击关卡进入仓库'), ('h2', '02', 'ATTRIBUTES', '能力测定', '按公开仓库代码量统计'), ('h3', '03', 'ACTIVITY', '勤务日志', 'GitHub 近 26 周贡献')]:
        b = R(0, 0, 880, 64, bg) + P('0,0 74,0 58,64 0,64', SIG) + T(33, 44, no, 32, INK, 700, 75, 0, 'middle') + T(92, 43, zh, 24, fg, 900)
        b += T(204, 42, en, 20, muted, 600, 80, 2) + T(860, 41, note, 14, muted, a='end') + R(0, 62, 880, 2, SIG, 'class="gx" fill-opacity=".6"')
        save(n, 880, 64, f'{zh} {en}', b)
        b = R(0, 0, 440, 60, bg) + P('0,0 70,0 55,60 0,60', SIG) + T(31, 42, no, 32, INK, 700, 75, 0, 'middle') + T(86, 41, zh, 26, fg, 900)
        b += T(420, 40, en, 20, muted, 600, 80, 1.5, 'end') + R(0, 58, 440, 2, SIG, 'class="gx" fill-opacity=".6"')
        save(n + '-m', 440, 60, f'{zh} {en}', b)

    # stage cards
    for i, (code, repo, d1, d2, lang, lic, short_name, short) in enumerate(CARDS):
        ver, main = data['versions'][repo], i == 0
        title = f'{code} {repo}：{d1}{d2}'
        fill, on, mark = (SIG, INK, SIG) if main else (block, on_block, bg)
        b = R(0, 0, 436, 172, bg) + R(0, 0, 436, 172, 'url(#g)') + L(0, 58, 436, 58, SIG, 2, 'stroke-opacity=".45"')
        b += P('16,20 150,20 134,92 16,92', fill) + T(28, 72, code, 46, on, 700, 75)
        b += f'<rect x="-6" y="-6" width="12" height="12" transform="translate(410 58) rotate(45)" fill="{mark}" stroke="{SIG}" stroke-width="2" {"class=" + chr(34) + "pulse" + chr(34) if main else ""}/>'
        b += T(164, 45, repo, 19, fg, 600, 85) + T(164, 84, lang, 14, signal, 500, 100, .5)
        b += T(164 + {'TypeScript': 78, 'C#': 22, 'Python': 50, 'Java': 34}[lang] + 12, 84, lic, 14, muted, tr=.5)
        if ver:
            b += T(394, 84, ver[:12], 14, c['version'], 500, 100, .5, 'end')
        b += T(16, 124, d1, 15, body) + T(16, 148, d2, 15, body)
        save(f'op{i + 1}', 436, 172, title, b, grid(29, .07), -4 * (i % 2), 440)

        b = R(0, 0, 216, 196, bg) + R(0, 0, 216, 196, 'url(#g)') + L(0, 46, 216, 46, SIG, 2, 'stroke-opacity=".45"')
        b += P('14,16 126,16 112,76 14,76', fill) + T(24, 63, code, 44, on, 700, 75)
        b += f'<rect x="-6" y="-6" width="12" height="12" transform="translate(192 46) rotate(45)" fill="{mark}" stroke="{SIG}" stroke-width="2"/>'
        for k, t in enumerate(short_name):
            b += T(14, (106 if len(short_name) == 2 else 117) + k * 23, t, 22, fg, 600, 80)
        b += T(14, 156, short, 18, body, wd=85) + T(14, 182, lang, 17, signal, 500, 95)
        save(f'op{i + 1}-m', 216, 196, title, b, grid(29, .07), -4 * (i % 2), 220)

    # languages
    b, m = R(0, 0, 880, 212, bg) + R(0, 0, 880, 212, 'url(#g)'), R(0, 0, 440, 264, bg) + R(0, 0, 440, 264, 'url(#g)')
    for i, (l, v) in enumerate(top):
        y, color, cls, pct = 42 + i * 34, block if i else SIG, f'class="gx d{min(i, 3)}"', f'{v / total * 100:.1f}%'
        b += T(24, y + 6, l, 18, fg, 600, fit(l, 18, 600, 118)) + R(150, y - 5, round(560 * v / top[0][1], 1), 10, color, cls)
        b += T(790, y + 6, pct, 19, fg, 600, 85, 0, 'end') + T(856, y + 6, f'{v / 1024:.0f} KB', 14, muted, 400, 90, 0, 'end')
        y = 32 + i * 48
        m += T(20, y + 6, l, 20, fg, 600, 90) + T(420, y + 6, pct, 21, fg, 600, 85, 0, 'end') + R(20, y + 16, round(400 * v / top[0][1], 1), 8, color, cls)
    save('attributes', 880, 212, lang_title, b, grid(40, .06))
    save('attributes-m', 440, 264, lang_title, m, grid(40, .06))

    # contributions
    level = {'NONE': c['none'], 'FIRST_QUARTILE': (c['level'], .32), 'SECOND_QUARTILE': (c['level'], .55), 'THIRD_QUARTILE': (c['level'], .8), 'FOURTH_QUARTILE': (c['peak'], 1)}


    def cells(weeks, x0, y0, step, size):
        out = ''
        for i, w in enumerate(weeks):
            for q in w['contributionDays']:
                f, o = level[q['contributionLevel']]
                row = (datetime.date.fromisoformat(q['date']).weekday() + 1) % 7
                out += R(num(x0 + i * step), num(y0 + row * step), size, size, f, f'fill-opacity="{o}"')
        return out


    wk = data['weeks'][-26:]
    first = wk[0]['contributionDays'][0]['date']
    b = R(0, 0, 880, 236, bg) + T(22, 92, str(count(wk)), 76, fg, 700, 75) + T(24, 124, '次贡献', 18, fg, 700) + T(24, 148, first.replace('-', '.') + ' 起', 14, muted)
    last = first[5:7]
    for i, w in enumerate(wk):
        mon = w['contributionDays'][0]['date'][5:7]
        if mon != last:
            b += T(206 + i * 25, 30, mon, 14, muted)
        last = mon
    save('activity', 880, 236, f'近 26 周 {count(wk)} 次贡献', b + cells(wk, 206, 40, 25, 21))
    wk = data['weeks'][-16:]
    b = R(0, 0, 440, 270, bg) + T(20, 54, str(count(wk)), 50, fg, 700, 75) + T(420, 52, '近 16 周贡献', 18, muted, a='end')
    save('activity-m', 440, 270, f'近 16 周 {count(wk)} 次贡献', b + cells(wk, 20, 76, 25.2, 21.6))

    # links
    for n, z, e, on in [('link-site', '个人站点', 'ASATORINA.TOP', 1), ('link-repos', '全部仓库', 'REPOSITORIES', 0)]:
        front, back = (on_block, block) if on else (fg, bg)
        b = R(0, 0, 436, 64, back) + R(0, 0, 6, 64, SIG) + P('22,24 34,32 22,40', SIG) + T(48, 39, z, 20, front, 900) + T(144, 39, e, 16, c['link'] if on else muted, 500, 90, 1.5)
        b += L(396, 40, 412, 24, front, 2) + f'<path d="M400 24H412V36" fill="none" stroke="{front}" stroke-width="2"/>'
        save(n, 436, 64, z, b, '', 0 if on else -4, 440)
        b = R(0, 0, 216, 64, back) + R(0, 0, 5, 64, SIG) + T(20, 41, z, 24, front, 900) + f'<path d="M178 40L194 24M182 24H194V36" fill="none" stroke="{front}" stroke-width="2.5"/>'
        save(n + '-m', 216, 64, z, b, '', 0 if on else -4, 220)


for suffix, palette in THEMES.items():
    draw(suffix, palette)

# GitHub sometimes reports no contributions at all while it recounts them. Keep the last chart then.
old = args.out / 'activity.svg'
if count(data['weeks'][-26:]) == 0 and old.exists() and '近 26 周 0 次' not in old.read_text(encoding='utf-8'):
    files = {k: v for k, v in files.items() if not k.startswith('activity')}
    print('::warning::GitHub reported 0 contributions; the previous activity chart was kept')

# Everything drew without an error: write it all.
args.out.mkdir(parents=True, exist_ok=True)
for name, svg in files.items():
    (args.out / f'{name}.svg').write_text(svg, encoding='utf-8', newline='\n')
print(f"{len(files)} graphics, {count(data['weeks'][-26:])} contributions in 26 weeks, {len(data['langs'])} languages, versions {data['versions']}")
