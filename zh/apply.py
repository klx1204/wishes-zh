#!/usr/bin/env python3
"""Apply existing Chinese translations from rh-hideout-chinese/pokeemerald-expansion.

Only text whose English source is byte-identical to pret/pokeemerald is reused,
so Wishes-specific rewrites are never replaced with stale dialogue.
"""
import argparse
import os
import re

HANZI = re.compile(r'[\u4e00-\u9fff]')
LABEL = re.compile(r'^(\w+)::')
STRING = re.compile(r'^(\s*)\.string\s+"(.*)"\s*$')

PUNCT = {
    '，': ',', '。': '.', '！': '!', '？': '?', '；': ';', '：': ':',
    '、': ',', '“': "'", '”': "'", '‘': "'", '’': "'", '（': '(',
    '）': ')', '《': '<', '》': '>', '……': '...', '—': '-', '～': '~',
    '「': "'", '」': "'", '『': "'", '』': "'", '・': '·',
    '　': ' ',
}

ZENKAKU = str.maketrans('０１２３４５６７８９', '0123456789')
ACCENTS = str.maketrans('àèìòùâêîôûçñäëïöüáíóúãõåø', 'aeiouaeioucnaeiouaiouaoao')


def to_ascii_punct(s):
    s = s.translate(ZENKAKU).translate(ACCENTS).replace('æ', 'ae').replace('ß', 'ss')
    for k, v in PUNCT.items():
        s = s.replace(k, v)
    s = s.replace('\\"', "'")
    return s


def parse_inc(path):
    lines = open(path, encoding='utf-8', errors='ignore').read().splitlines()
    blocks, cur = [], None
    for i, line in enumerate(lines):
        m = LABEL.match(line)
        if m:
            if cur:
                cur['end'] = i
                blocks.append(cur)
            cur = {'label': m.group(1), 'start': i, 'end': len(lines), 'lines': [line]}
        elif cur:
            cur['lines'].append(line)
    if cur:
        cur['end'] = len(lines)
        blocks.append(cur)
    return blocks


def string_lines(block):
    return [m.group(2) for line in block['lines'][1:] if (m := STRING.match(line))]


def string_indexes(lines, block):
    return [i for i in range(block['start'], block['end']) if STRING.match(lines[i])]


def collect(base, sub):
    out = {}
    for root, _, files in os.walk(os.path.join(base, sub)):
        for f in files:
            if f.endswith('.inc'):
                p = os.path.join(root, f)
                for b in parse_inc(p):
                    out.setdefault(b['label'], []).append((p, b))
    return out


def apply_data(base, pret, zh, sub, dry):
    w = collect(base, sub)
    z = collect(zh, sub)
    p = collect(pret, sub)
    edits = {}
    labels = covered = 0
    for label, entries in w.items():
        if label not in z or label not in p:
            continue
        wp, wb = entries[0]
        zs = string_lines(z[label][0][1])
        ws = string_lines(wb)
        ps = string_lines(p[label][0][1])
        if not zs or not any(HANZI.search(s) for s in zs):
            continue
        if ws != ps:
            continue
        lines = open(wp, encoding='utf-8', errors='ignore').read().splitlines()
        idx = string_indexes(lines, wb)
        if not idx:
            continue
        indent = STRING.match(lines[idx[0]]).group(1)
        new = ['%s.string "%s"' % (indent, to_ascii_punct(s)) for s in zs]
        edits.setdefault(wp, []).append((idx[0], idx[1:], new))
        labels += 1
        covered += len(idx)
    for wp, file_edits in edits.items():
        lines = open(wp, encoding='utf-8', errors='ignore').read().splitlines()
        for first, rest, new in sorted(file_edits, key=lambda e: e[0], reverse=True):
            for i in sorted(rest, reverse=True):
                del lines[i]
            lines[first:first + 1] = new
        if not dry:
            open(wp, 'w', encoding='utf-8').write('\n'.join(lines) + '\n')
    return labels, covered


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--base', default='.')
    ap.add_argument('--pret', required=True)
    ap.add_argument('--zh', required=True)
    ap.add_argument('--dry-run', action='store_true')
    args = ap.parse_args()
    for sub in ('data/text', 'data/maps'):
        labels, covered = apply_data(args.base, args.pret, args.zh, sub, args.dry_run)
        print(f'{sub}: {labels} labels, {covered} original strings covered')


if __name__ == '__main__':
    main()
