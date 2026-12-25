import csv
import json
import os
import re
from collections import Counter

from pathlib import Path

ROOT = str(Path(__file__).resolve().parents[2])
CSV_PATH = str(Path(__file__).resolve().parent / 'all_game_text_hk_tw.csv')
OUT_JSON = os.path.join(ROOT, 'assets/resources/Localization/zh_tc_map.json')

# Load user-edited CSV
with open(CSV_PATH, 'r', encoding='utf-8-sig', newline='') as f:
    reader = list(csv.reader(f))
hdr = reader[0]
i_sc = hdr.index('Simplified')
i_tc = hdr.index('Traditional')

def unescape_cell(s: str) -> str:
    return (
        s.replace('\\n', '\n')
         .replace('\\f', '\f')
         .replace('\\t', '\t')
         .replace('\\r', '\r')
    )

exact = {}
sublines_map = {}
char_votes = Counter()
char_variants = {}

for r in reader[1:]:
    if len(r) <= max(i_sc, i_tc):
        continue
    sc = unescape_cell(r[i_sc])
    tc = unescape_cell(r[i_tc])
    if sc != tc:
        exact[sc] = tc
    # Also collect unambiguous sublines split on \f and \n (for line-by-line rendering)
    sc_pages = sc.split('\f')
    tc_pages = tc.split('\f')
    if len(sc_pages) == len(tc_pages):
        for sp, tp in zip(sc_pages, tc_pages):
            if sp and sp != tp:
                sublines_map.setdefault(sp, set()).add(tp)
            sc_lines = sp.split('\n')
            tc_lines = tp.split('\n')
            if len(sc_lines) == len(tc_lines):
                for sl, tl in zip(sc_lines, tc_lines):
                    if sl and sl != tl:
                        sublines_map.setdefault(sl, set()).add(tl)
    # Character-level mapping votes (from same-length pairs only, excluding quotes)
    if len(sc) == len(tc):
        for a, b in zip(sc, tc):
            if '\u4e00' <= a <= '\u9fff':
                char_votes[(a, b)] += 1
                char_variants.setdefault(a, set()).add(b)

# Add unambiguous sublines into exact map
for k, vals in sublines_map.items():
    if len(vals) == 1 and k not in exact:
        exact[k] = next(iter(vals))

# Add UI settings strings for our new toggle itself
extra_exact = {
    '繁简中文': '繁簡中文',
    '简体': '簡體',
    '繁体': '繁體',
    '字体风格': '字體風格',
    '黑体': '黑體',
    '繁简、字体、大小、头像、比例': '繁簡、字體、大小、頭像、比例',
    '繁简、字体、大小、头像、比例、全屏': '繁簡、字體、大小、頭像、比例、全屏',
    '菜单大小': '菜單大小',
    '对话大小': '對話大小',
}
for k, v in extra_exact.items():
    exact[k] = v

# Build single-character fallback map (most frequent TC mapping per SC char)
chars = {}
for a, variants in char_variants.items():
    best_b = max(variants, key=lambda b: char_votes[(a, b)])
    if best_b != a:
        chars[a] = best_b

# Also add OpenCC s2tw single-char fallback for any rare SC chars not in CSV (e.g. Title attract-mode glyphs!)
from opencc import OpenCC
cc = OpenCC('s2tw')
with open(os.path.join(ROOT, 'assets/resources/Localization/reference_zh.json'), encoding='utf-8') as f:
    rz = json.load(f)
for g in rz.get('glyphs', []):
    ch = chr(g['unicode'])
    if '\u4e00' <= ch <= '\u9fff' and ch not in chars and ch not in char_variants:
        t = cc.convert(ch)
        if t != ch and len(t) == 1:
            chars[ch] = t

# Build ordered phrase rules (for dynamic %d/%s / concatenated strings fallback)
# Include all HK/TW localized terms + all ambiguous-char disambiguation phrases
phrases_dict = {
    # User HK/TW localized phrasing rules
    '个百分点': '%',
    '掉率': '掉寶率',
    '屏幕': '螢幕',
    '咱们': '我們',
    '大伙儿': '大家',
    '这儿': '這裏',
    '那儿': '那裏',
    '哪儿': '哪裏',
    '从今往后': '從今日後',
    '往后': '日後',
    '搁哪儿': '放到哪裏',
    '磨蹭': '拖拖拉拉',
    '糊弄': '敷衍',
    '瞧见': '看見',
    '老家': '故鄉',
    '歇一夜': '留宿一晚',
    '丢掉': '丟棄',
    '提防着点儿': '提防著一點',
    # Three Kingdoms & ambiguous 1-to-many disambiguation rules
    '凌统': '凌統',
    '对冲方阵': '對衝方陣',
    '冲成了一条大河': '沖成了一條大河',
    '皇天后土': '皇天后土',
    '皇太后': '皇太后',
    '皇后': '皇后',
    '太后': '太后',
    '干将剑': '干將劍',
    '干将': '干將',
    '孙乾': '孫乾',
    '蒋干': '蔣幹',
    '水干了': '水乾了',
    '干脆': '乾脆',
    '干净': '乾淨',
    '干燥': '乾燥',
    '干得好': '幹得好',
    '不干了': '不幹了',
    '干什么': '幹什麼',
    '于禁': '于禁',
    '于吉': '于吉',
    '单于': '單于',
    '布服': '布服',
    '布衣': '布衣',
    '布甲': '布甲',
    '吕布': '呂布',
    '布阵': '佈陣',
    '布下': '佈下',
    '布设': '佈設',
    '布置': '佈置',
    '冲方阵': '衝方陣',
    '冲锋': '衝鋒',
    '冲击': '衝擊',
    '冲破': '衝破',
    '征兵': '徵兵',
    '出征': '出征',
    '征战': '征戰',
    '远征': '遠征',
    '能征善战': '能征善戰',
    '复仇': '復仇',
    '恢复': '恢復',
    '复活': '復活',
    '完复计': '完復計',
    '智复计': '智復計',
    '智复丹': '智復丹',
    '复制': '複製',
    '重复': '重複',
    '反复': '反覆',
    '全军覆没': '全軍覆沒',
    '覆没': '覆沒',
    '制作': '製作',
    '制造': '製造',
    '制敌': '制敵',
    '控制': '控制',
    '占领': '佔領',
    '占据': '佔據',
    '占了': '佔了',
    '占卜': '占卜',
    '一只': '一隻',
    '这只': '這隻',
    '只有': '只有',
    '只要': '只要',
    '只能': '只能',
    '只是': '只是',
    '只管': '只管',
    '只盼': '只盼',
    '只得': '只得',
    '只见': '只見',
    '回廊': '迴廊',
    '绕回': '繞回',
    '返回': '返回',
    '祭台': '祭臺',
    '松懈': '鬆懈',
    '松开': '鬆開',
    '松口气': '鬆口氣',
    '松林': '松林',
    '张松': '張松',
    '一伙': '一夥',
    '家伙': '傢伙',
    '尽早': '儘早',
    '尽快': '儘快',
    '尽量': '儘量',
    '竭尽': '竭盡',
    '用尽': '用盡',
    '尽头': '盡頭',
    '并肩': '並肩',
    '并且': '並且',
    '合并': '合併',
    '吞并': '吞併',
    '托付': '託付',
    '念出声': '唸出聲',
    '念十遍': '唸十遍',
    '须知': '須知',
    '必须': '必須',
    '何须': '何須',
    '胡须': '鬍鬚',
    '里边': '裡邊',
    '里面': '裡面',
    '这里': '這裡',
    '那里': '那裡',
    '哪里': '哪裡',
    '宫里': '宮裡',
    '城里': '城裡',
    '府里': '府裡',
    '手里': '手裡',
    '夜里': '夜裡',
    '眼里': '眼裡',
    '心里': '心裡',
    '屋里': '屋裡',
    '洞里': '洞裡',
    '水里': '水裡',
    '梦里': '夢裡',
    '千里': '千里',
    '百里': '百里',
    '十里': '十里',
    '万里': '萬里',
    '志向': '志向',
    '斗志': '鬥志',
    '斗士': '鬥士',
    '战斗': '戰鬥',
    '争斗': '爭鬥',
    '卷轴': '卷軸',
    '席卷': '席捲',
    '卷土重来': '捲土重來',
    '左杆': '左杆',
    '右杆': '右杆',
    '摇杆': '搖桿',
    '繁简': '繁簡',
    '简体': '簡體',
    '繁体': '繁體',
    '字体风格': '字體風格',
    '黑体': '黑體',
}

# Sort phrases longest-first so longer context matches before shorter ones
phrases = [[k, v] for k, v in sorted(phrases_dict.items(), key=lambda kv: (-len(kv[0]), kv[0]))]

# Helper matching exact GDScript algorithm (phrase matches protected via PUA markers)
def gd_translate_fallback(text: str) -> str:
    res = text
    tokens = []
    for sc_p, tc_p in phrases:
        if sc_p in res:
            marker = chr(0xE000 + len(tokens))
            res = res.replace(sc_p, marker)
            tokens.append((marker, tc_p))
    out = []
    for ch in res:
        out.append(chars.get(ch, ch))
    joined = ''.join(out)
    for marker, tc_p in tokens:
        joined = joined.replace(marker, tc_p)
    return joined

# Ensure ANY CSV row (even SC == TC) whose fallback would differ is stored in exact!
for r in reader[1:]:
    if len(r) <= max(i_sc, i_tc):
        continue
    sc = unescape_cell(r[i_sc])
    tc = unescape_cell(r[i_tc])
    if sc not in exact and gd_translate_fallback(sc) != tc:
        exact[sc] = tc

data = {
    'version': 1,
    'exact': exact,
    'phrases': phrases,
    'chars': chars,
}

with open(OUT_JSON, 'w', encoding='utf-8') as f:
    json.dump(data, f, ensure_ascii=False, separators=(',', ':'))

print(f'Wrote {OUT_JSON} ({os.path.getsize(OUT_JSON)/1024:.1f} KB)')
print(f'  exact entries: {len(exact)}')
print(f'  phrase rules: {len(phrases)}')
print(f'  single-char rules: {len(chars)}')

# Verify 100% accuracy on all 2,782 CSV rows using the exact GDScript algorithm!
def gd_translate(text: str) -> str:
    if text in exact:
        return exact[text]
    return gd_translate_fallback(text)

mismatches = 0
for r in reader[1:]:
    sc = unescape_cell(r[i_sc])
    tc = unescape_cell(r[i_tc])
    got = gd_translate(sc)
    if got != tc:
        mismatches += 1
        print(f'  MISMATCH {r[0]}: got={repr(got)} want={repr(tc)}')
print(f'Exact CSV verification: {len(reader)-1 - mismatches}/{len(reader)-1} matched (mismatches={mismatches})')

# Also test dynamic %d substitution on all rows containing %d or %s!
dyn_tests = 0
dyn_issues = []
for r in reader[1:]:
    sc = unescape_cell(r[i_sc])
    tc = unescape_cell(r[i_tc])
    if '%d' in sc or '%s' in sc:
        dyn_tests += 1
        sc_dyn = sc.replace('%d', '123').replace('%s', '刘备')
        tc_want = tc.replace('%d', '123').replace('%s', '劉備')
        got_dyn = gd_translate(sc_dyn)
        if got_dyn != tc_want:
            dyn_issues.append((r[0], sc_dyn, got_dyn, tc_want))
print(f'Dynamic %d/%s simulation: {dyn_tests - len(dyn_issues)}/{dyn_tests} matched')
for x in dyn_issues:
    print('  DYN DIFF:', x)
