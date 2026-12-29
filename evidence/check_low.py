"""Cross-check the supported end of the bridge against two independent engines.

Run with --normalization PATH --tbms PATH, where these paths are checkout roots
of the Phyrion1343 GitHub projects 1Y-OmegaY-Normalization-Lean and TBMS-1Y-Lean.
Requires Node with support for the upstream converter.
"""

import argparse
import json
import random
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from low import bridge as b


def sample(count, max_word, seed):
    rng = random.Random(seed)
    known = {
        (),
        (1,),
        (1, 2),
        (1, 3),
        (1, 3, 4),
        (1, 3, 4, 2, 5, 7, 11),
        (1, 3, 4, 2, 5, 8),
        b.Y_OMEGA,
    }
    for _ in range(count):
        y = b.Y_OMEGA
        for _ in range(25):
            y1 = b.y_step(y, rng.randint(0, 4))
            y = y1 if len(y1) <= max_word else b.y_step(y, 0)
            known.add(y)
            if not y:
                break
    for y in sorted(known):
        bt = b.to_BT(y)
        yield b.show_y(y), b.show_bt(bt)


JS = r"""
const C = require(process.argv[1]);
const T = require(process.argv[2]).makeConverter();
const batch = JSON.parse(require('node:fs').readFileSync(0,'utf8'));
const opts = {maxColumns:1000,maxSteps:20000,path:false};
let changed = 0;
for (let [w,b] of batch) {
  const y=C.toOne(w,opts);
  const t=T.convert('y',y).btbms;
  if(t!==b)throw Error('forward '+JSON.stringify({w,y,t,b}));
  const z=T.convert('btbms',b).y;
  const v=C.toOmega(z,opts);
  if(v!==w)throw Error('backward '+JSON.stringify({w,b,z,v}));
  if(w!==y) changed++;
}
console.log(JSON.stringify({pairs:batch.length,distinguish_1Y_and_omegaY:changed}));
"""
if __name__ == "__main__":
    c = argparse.ArgumentParser(description=__doc__)
    c.add_argument("--normalization", type=Path, required=True)
    c.add_argument("--tbms", type=Path, required=True)
    c.add_argument("--walks", type=int, default=40)
    c.add_argument("--max-word", type=int, default=15)
    c.add_argument("--seed", type=int, default=1382)
    a = c.parse_args()
    js1 = a.normalization.resolve() / "omega-y/normalization/bridge.js"
    js2 = a.tbms.resolve() / "tbms-y/lib/three-way.cjs"
    for t in (js1, js2):
        if not t.is_file():
            c.error("Missing " + str(t))
    scores = list(sample(a.walks, a.max_word, a.seed))
    subprocess.run(
        ["node", "-e", JS, str(js1), str(js2)],
        check=True,
        text=True,
        input=json.dumps(scores),
    )
