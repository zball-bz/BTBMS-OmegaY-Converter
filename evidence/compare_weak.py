"""用上游独立实现复核 weak_y.py。无需把上游代码复制到本项目。"""

import argparse
import json
import random
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from full import weak_y as wy

CROSS = r"""
const mod=require(process.argv[1]);
const data=JSON.parse(require('node:fs').readFileSync(0,'utf8'));
function check(s,n) {
 const Y=mod.create({maxNodes:2000000, maxColumns:2000});
 const t=Y.tables,A=t.encode(mod.parse(s));
 const a=A.map(c=>c.map(h=>t.pairs(h).map(([q,d])=>[q,Number(d)])));
 const b=t.decode(t.unfold(A,n)).map(v=>String(v));
 return [!t.locate(A),a,b];
}
process.stdout.write(JSON.stringify(data.map(([s,n])=>check(s,n))));
"""


def cases(count=2000, seed=138):
    rng = random.Random(seed)
    yield (), 0
    for v in range(1, 13):
        for n in range(4):
            yield (1, v), n
    for _ in range(count):
        if rng.random() < 0.5:
            y = (1,) + tuple(rng.randint(1, 15) for _ in range(rng.randrange(10)))
        else:
            y = (1, rng.randint(2, 8))
            for j in range(rng.randint(1, 7)):
                z = wy.step(y, rng.randint(1, 3))
                if len(z) < 2:
                    y = z
                    break
                y = z[: rng.randint(2, min(12, len(z)))]
                if len(y) > 2 and rng.random() < 0.3:
                    y = y[:-1] + (rng.randint(1, y[-1]),)
        yield y, rng.randrange(4)


def run(path, count, seed):
    batch = list(cases(count, seed))
    valid = 0
    for j in range(0, len(batch), 100):
        sub = batch[j : j + 100]
        data = [(list(map(str, y)), n) for y, n in sub]
        out = subprocess.run(
            ["node", "-e", CROSS, str(path.resolve())],
            input=json.dumps(data),
            text=True,
            capture_output=True,
        )
        if out.returncode:
            raise RuntimeError(out.stderr)
        refs = json.loads(out.stdout)
        assert len(sub) == len(refs)
        for (y, n), (ok, table, branch) in zip(sub, refs):
            ours = wy.encode(y, check=False)
            assert ok == wy.standard(y), ("standard", y, ok)
            assert table == [
                [[list(p) for p in wy.pairs(h)] for h in c] for c in ours
            ], ("address", y)
            assert y == wy.decode(ours), ("roundtrip", y)
            computed = wy.step(y, n, check=False)
            assert computed == tuple(map(int, branch)), (
                "branch",
                y,
                n,
                computed,
                branch,
            )
            valid += ok
    print(
        json.dumps(
            dict(checked=len(batch), standard=valid, seed=seed), ensure_ascii=False
        )
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("normal_js", type=Path)
    parser.add_argument("--count", type=int, default=2000)
    parser.add_argument("--seed", type=int, default=138)
    args = parser.parse_args()
    run(args.normal_js, args.count, args.seed)
