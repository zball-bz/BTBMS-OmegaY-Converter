"""定位降维所修改的引用点。只读源码，不运行 Lean，也不据此宣布证明正确。"""
from __future__ import annotations

from pathlib import Path
import argparse
import hashlib
import json
import re


def declarations(path):
    owner = ""
    head = re.compile(r"^(?:(?:noncomputable|private|protected|local)\s+)*(?:theorem|lemma|structure|abbrev|def)\s+([A-Za-z0-9_.']+)")
    for i, line in enumerate(path.read_text().splitlines(), 1):
        if (match := head.match(line)):
            owner = match[1]
        if line.startswith(("#", "/-", "--")):
            continue
        yield i, owner, line


def imports(src):
    return re.findall(r"^import\s+([A-Za-z0-9_.]+)", src.read_text(), flags=re.M)


def audit(btbms, pto):
    btbms, pto = Path(btbms), Path(pto)
    bfiles = {'.'.join(p.relative_to(btbms / 'Proof').with_suffix('').parts): p
              for p in (btbms / 'Proof').rglob('*.lean')}
    lock = json.loads((btbms / 'scripts' / 'upstream-lock.json').read_text())['modules']
    roots = ('R5WReselectReviewBody', 'R5WReselectSend', 'R5WCodeCofinal')
    stack, seen = list(roots), set()
    while stack:
        name = stack.pop()
        if name in seen:
            continue
        seen.add(name)
        if name in bfiles:
            stack.extend(imports(bfiles[name]))
        elif name in lock:
            stack.extend(lock[name]['imports'])
    for name, item in lock.items():
        if not name.startswith('OneYTruth.Gap.'):
            continue
        rel = Path(*name.split('.')).with_suffix('.lean')
        file = pto / rel
        if not file.is_file() or hashlib.sha256(file.read_bytes()).hexdigest() != item['sha256']:
            raise ValueError(f"上游文件缺失或与固定版本不同。请核对 {file}")
    print("B 侧三个入口的导入闭包涵盖", len(seen & set(bfiles)), "个证明文件。")
    for n in ('PacketTail', 'PacketExtract', 'GOneGridTail', 'GOneGrid', 'GOneTables'):
        print(f"  {n} 在导入闭包内" if 'OneYTruth.Gap.' + n in seen else f"  {n} 在导入闭包外")
    specs = [
        ('包的取得', r'\bPacketTower\.(?:all|covered)\b|\bM\.read A\.zero'),
        ('测试扩展', r'\b(?:TestExtension\.)?preserved M\b|\bEliminate\.expanded|\bexpanded M\b'),
        ('发行顺序', r'\b(?:issue_schedule|gridIssue|issue_strict|mother_prior|issue_lt|prepare_lt)\b'),
        ('时刻单射', r'\bstamp_(?:inj|iff)\b|\batSite_strict\b'),
        ('共同前缀', r'\b(?:R5WChart\.)?(?:same_middle|shared)\b.*(?:groups|archive|slots|S₀)|\bCommon (?:X\.pre|T R|R T|R S)'),
        ('补录', r'\b(?:\.run_unique|Covers\.execute_eq|refill|execute_eq)\b.*\b(?:table|W|d|r|T|w)\b')
    ]
    for title, pattern in specs:
        print('\n' + title)
        for name, fp in sorted(bfiles.items()):
            if name not in seen:
                continue
            for i, owner, line in declarations(fp):
                if re.search(pattern, line):
                    print(f'  {name}:{i} {owner}')
    print('\n上游的包取得与一维使用')
    for fp in sorted((pto / 'OneYTruth' / 'Gap').glob('*.lean')):
        for i, owner, line in declarations(fp):
            if re.search(r'\b(?:PacketTower\.)?(?:all M N|covered M s)\b|\bM\.(?:allN\b|cover rfl|read N\b)', line):
                print(f'  {fp.stem}:{i} {owner}')
    print('\n上游名字计分的首位移动')
    for fp in sorted((pto / 'OneYTruth' / 'Gap').glob('Name*.lean')):
        found = {}
        for i, owner, line in declarations(fp):
            if re.search(r'\b(?:moveUp|gate H|raise H|widen H|offset H|M\.finite_multiple|M\.finite_op)\b', line):
                found.setdefault(owner, i)
        for owner, i in found.items():
            print(f'  {fp.stem}:{i} {owner}')


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("btbms", help="Weak-Omega-Y-BTBMS-3211 源码根目录")
    parser.add_argument("pto", help="WO-PTO-Lean 源码根目录")
    args = parser.parse_args()
    audit(args.btbms, args.pto)
