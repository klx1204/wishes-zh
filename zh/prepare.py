#!/usr/bin/env python3
"""Prepare an upstream Wishes-Game tree with the Chinese framework and reused text."""
import argparse
import os
import re
import shutil
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import apply as data_apply
import apply_c as c_apply

ACCENTS = str.maketrans('àèìòùâêîôûçñäëïöüáíóúãõåø', 'aeiouaeioucnaeiouaiouaoao')


def merge_charmap(src, hanzi_file):
    path = os.path.join(src, 'charmap.txt')
    lines = open(path, encoding='utf-8').read().splitlines()
    out = []
    for line in lines:
        m = re.match(r"'(.)'\s*=\s*([0-9A-Fa-f]{2})\s*$", line)
        if m and 0x01 <= int(m.group(2), 16) <= 0x1E and ord(m.group(1)) < 0x300 and int(m.group(2), 16) != 0x1B:
            continue
        out.append(line)
    out.append('')
    out.append('@ --- Chinese hanzi (from rh-hideout-chinese) ---')
    out.extend(open(hanzi_file, encoding='utf-8').read().splitlines())
    open(path, 'w', encoding='utf-8').write('\n'.join(out) + '\n')


def patch_text_c(src):
    path = os.path.join(src, 'src/text.c')
    t = open(path, encoding='utf-8').read()
    if 'chinese_text.h' in t:
        return
    t = t.replace('#include "blit.h"\n', '#include "blit.h"\n#include "chinese_text.h"\n', 1)
    marker = '        switch (textPrinter->fontId)\n        {\n        case FONT_SMALL:'
    if marker not in t:
        raise SystemExit('text.c: font switch marker not found')
    t = t.replace(marker, '''        if (IsChineseChar(currChar, *textPrinter->printerTemplate.currentChar, textPrinter->fontId, textPrinter->japanese))
        {
            currChar = (currChar << 8) | *textPrinter->printerTemplate.currentChar;
            textPrinter->printerTemplate.currentChar++;
            DecompressGlyph_Chinese(currChar, textPrinter->fontId);
        }
        else
        {
''' + marker, 1)
    marker2 = '        case FONT_BRAILLE:\n            break;\n        }\n'
    if marker2 not in t:
        raise SystemExit('text.c: switch end marker not found')
    t = t.replace(marker2, '        case FONT_BRAILLE:\n            break;\n        }\n        }\n', 1)
    marker3 = '        default:\n            glyphWidth = func(*str, isJapanese);\n'
    if marker3 not in t:
        raise SystemExit('text.c: width default marker not found')
    t = t.replace(marker3, '''        default:
            if (IsChineseChar(*str, str[1], fontId, isJapanese))
            {
                glyphWidth = GetChineseFontWidthFunc(((*str << 8) | str[1]), fontId);
                ++str;
            }
            else if (IsChinesePunctuation(*str, fontId, isJapanese))
                glyphWidth = GetChineseFontWidthFunc(*str, fontId);
            else
                glyphWidth = func(*str, isJapanese);
''', 1)
    open(path, 'w', encoding='utf-8').write(t)


def clean_accents(src):
    for root, _, files in os.walk(src):
        if '/.git' in root or '/build' in root:
            continue
        for f in files:
            if not f.endswith(('.inc', '.c', '.h')):
                continue
            p = os.path.join(root, f)
            t = open(p, encoding='utf-8', errors='ignore').read()
            n = t.translate(ACCENTS)
            if n != t:
                open(p, 'w', encoding='utf-8').write(n)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--source', required=True)
    ap.add_argument('--pret', required=True)
    ap.add_argument('--zh', required=True)
    ap.add_argument('--here', default=os.path.dirname(os.path.abspath(__file__)))
    a = ap.parse_args()
    for sub in ('src/chinese_text.c', 'include/chinese_text.h',
                'graphics/fonts/chinese_normal.png', 'graphics/fonts/chinese_small.png'):
        shutil.copy(os.path.join(a.here, 'files', sub), os.path.join(a.source, sub))
    merge_charmap(a.source, os.path.join(a.here, 'charmap_hanzi.txt'))
    patch_text_c(a.source)
    data_apply.apply_data(a.source, a.pret, a.zh, 'data/text', False)
    data_apply.apply_data(a.source, a.pret, a.zh, 'data/maps', False)
    c_apply.apply_var_text(a.source, a.zh, False)
    c_apply.apply_battle(a.source, a.zh, False)
    c_apply.apply_table(a.source, a.zh, 'src/data/pokemon/species_info',
                        r'\s*\[(SPECIES_\w+)\]\s*=', r'\.speciesName\s*=\s*_\(', False)
    c_apply.apply_table(a.source, a.zh, 'src/data/moves_info.h',
                        r'\s*\[(MOVE_\w+)\]\s*=', r'\.name\s*=\s*', False)
    c_apply.apply_table(a.source, a.zh, 'src/data/items.h',
                        r'\s*\[(ITEM_\w+)\]\s*=', r'\.name\s*=\s*', False)
    c_apply.apply_table(a.source, a.zh, 'src/data/abilities.h',
                        r'\s*\[(ABILITY_\w+)\]\s*=', r'\.name\s*=\s*_\(', False)
    clean_accents(a.source)


if __name__ == '__main__':
    main()
