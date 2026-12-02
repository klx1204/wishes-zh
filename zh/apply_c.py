#!/usr/bin/env python3
"""Reuse Chinese text from rh-hideout-chinese for C sources and name tables."""
import argparse
import os
import re
import sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from apply import to_ascii_punct

HANZI = re.compile(r'[\u4e00-\u9fff]')


def read(p):
    return open(p, encoding='utf-8', errors='ignore').read()


def write(p, s):
    open(p, 'w', encoding='utf-8').write(s)


def apply_var_text(base, zh, dry):
    changed = files = 0
    for root, _, fs in os.walk(os.path.join(base, 'src')):
        for f in fs:
            if not f.endswith('.c'):
                continue
            p = os.path.join(root, f)
            zp = os.path.join(zh, os.path.relpath(p, base))
            if not os.path.exists(zp):
                continue
            t, zt = read(p), read(zp)
            zmap = {m.group(1): to_ascii_punct(m.group(2)) for m in re.finditer(
                r'(\w+)\s*\[\s*\]\s*=\s*_(\(.*?\));', zt, re.S) if HANZI.search(m.group(2))}
            if not zmap:
                continue
            out, pos, n = [], 0, 0
            for m in re.finditer(r'(\w+)\s*\[\s*\]\s*=\s*_(\(.*?\));', t, re.S):
                name = m.group(1)
                if name in zmap and not HANZI.search(m.group(2)):
                    out.append(t[pos:m.start(2)])
                    out.append(zmap[name])
                    pos = m.end(2)
                    n += 1
            if n:
                out.append(t[pos:])
                changed += n
                files += 1
                if not dry:
                    write(p, ''.join(out))
    return files, changed


def apply_battle(base, zh, dry):
    p = os.path.join(base, 'src/battle_message.c')
    zp = os.path.join(zh, 'src/battle_message.c')
    t, zt = read(p), read(zp)
    pat = r'\[(STRINGID_\w+)\]\s*=\s*COMPOUND_STRING\((.*?)\),[ \t]*(?://[^\n]*)?\n'
    zmap = {m.group(1): to_ascii_punct(m.group(2)) for m in re.finditer(pat, zt, re.S) if HANZI.search(m.group(2))}
    out, pos, n = [], 0, 0
    for m in re.finditer(pat, t, re.S):
        if m.group(1) in zmap and not HANZI.search(m.group(2)):
            out.append(t[pos:m.start(2)])
            out.append(zmap[m.group(1)])
            pos = m.end(2)
            n += 1
    if n:
        out.append(t[pos:])
        if not dry:
            write(p, ''.join(out))
    return n


def apply_table(base, zh, path, entry_re, field_re, dry):
    p = os.path.join(base, path)
    if os.path.isdir(p):
        total = 0
        for root, _, fs in os.walk(p):
            for f in fs:
                if f.endswith('.h'):
                    rel = os.path.relpath(os.path.join(root, f), base)
                    total += apply_table(base, zh, rel, entry_re, field_re, dry)
        return total
    zp = os.path.join(zh, path)
    if not (os.path.exists(p) and os.path.exists(zp)):
        return 0
    t, zt = read(p), read(zp)
    def entries(s):
        out = {}
        cur = None
        for line in s.splitlines(True):
            m = re.match(entry_re, line)
            if m:
                cur = m.group(1)
                continue
            if cur:
                f = re.search(field_re, line)
                if f:
                    out[cur] = line
        return out
    ze = entries(zt)
    out, n = [], 0
    cur = None
    for line in t.splitlines(True):
        m = re.match(entry_re, line)
        if m:
            cur = m.group(1)
        elif cur and cur in ze and HANZI.search(ze[cur]) and not HANZI.search(line):
            f = re.search(field_re, line)
            if f:
                zm = re.search(r'"((?:[^"\\]|\\.)*)"', ze[cur])
                wm = re.search(r'"((?:[^"\\]|\\.)*)"', line)
                if zm and wm:
                    line = line[:wm.start(1)] + to_ascii_punct(zm.group(1)) + line[wm.end(1):]
                    n += 1
        out.append(line)
    if n and not dry:
        write(p, ''.join(out))
    return n


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--base', default='.')
    ap.add_argument('--zh', required=True)
    ap.add_argument('--dry-run', action='store_true')
    a = ap.parse_args()
    files, n = apply_var_text(a.base, a.zh, a.dry_run)
    print(f'C text vars: {n} values in {files} files')
    print('battle messages:', apply_battle(a.base, a.zh, a.dry_run))
    print('species names:', apply_table(a.base, a.zh, 'src/data/pokemon/species_info',
                                         r'\s*\[(SPECIES_\w+)\]\s*=', r'\.speciesName\s*=\s*_\(', a.dry_run))
    print('move names:', apply_table(a.base, a.zh, 'src/data/moves_info.h',
                                      r'\s*\[(MOVE_\w+)\]\s*=', r'\.name\s*=\s*', a.dry_run))
    print('item names:', apply_table(a.base, a.zh, 'src/data/items.h',
                                      r'\s*\[(ITEM_\w+)\]\s*=', r'\.name\s*=\s*', a.dry_run))
    print('ability names:', apply_table(a.base, a.zh, 'src/data/abilities.h',
                                         r'\s*\[(ABILITY_\w+)\]\s*=', r'\.name\s*=\s*_\(', a.dry_run))


if __name__ == '__main__':
    main()
