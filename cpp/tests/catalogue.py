"""Check the finite table from a native binary without importing the Python converter."""

import argparse
import hashlib
import lzma
import subprocess
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path
from time import monotonic

root = Path(__file__).resolve().parents[2]
evidence = root / "evidence"


def check(target, both, span):
    index, start, size = span
    with (evidence / "y4.tsv.xz").open("rb") as f:
        f.seek(start)
        data = lzma.decompress(f.read(size))
    cmd = [str(target)] + (["--both"] if both else [])
    result = subprocess.run(cmd, input=data, capture_output=True, check=False)
    if result.returncode or int(result.stdout) != data.count(b"\n"):
        raise RuntimeError(f"Block {index}: " + result.stderr.decode(errors="replace"))
    return int(result.stdout)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--binary", type=Path, default=root / "build/native/ordinal_catalogue")
    parser.add_argument("--jobs", type=int, default=2)
    parser.add_argument("--both", action="store_true")
    parser.add_argument("--resume", type=Path, help="Directory for per-block completion records")
    parser.add_argument("--start", type=int, default=0)
    parser.add_argument("--stop", type=int, default=None)
    opts = parser.parse_args()
    with lzma.open(evidence / "y4.tsv-index.xz", "rt") as f:
        blocks = [(i, *map(int, s.split("\t")[1:])) for i, s in enumerate(f)]
    tasks = blocks[opts.start : opts.stop]
    if not tasks:
        parser.error("no blocks selected")
    t = monotonic()
    target = opts.binary.resolve()
    cache = opts.resume
    if cache:
        fingerprint = hashlib.sha256()
        for path in (target, evidence / "y4.tsv.xz", evidence / "y4.tsv-index.xz", Path(__file__)):
            fingerprint.update(path.read_bytes())
        cache = cache / (fingerprint.hexdigest() + ("-both" if opts.both else "-one"))
        cache.mkdir(exist_ok=True, parents=True)
    rows = 0
    i = 0
    with ThreadPoolExecutor(opts.jobs) as pool:
        futures = {}
        for item in tasks:
            marker = cache / str(item[0]) if cache else None
            if marker and marker.exists():
                rows += int(marker.read_text())
                i += 1
            else:
                futures[pool.submit(check, target, opts.both, item)] = marker
        print(f"Resuming at {i} completed blocks", flush=True)
        for future in as_completed(futures):
            count = future.result()
            marker = futures[future]
            if marker:
                tmp = marker.with_suffix(".tmp")
                tmp.write_text(str(count))
                tmp.replace(marker)
            i += 1
            rows += count
            if i == 1 or i % 20 == 0:
                print(f"Blocks {i}/{len(tasks)}, {rows:,} pairs in {monotonic() - t:.1f}s", flush=True)
    print(f"Complete: {len(tasks)} blocks, {rows:,} pairs", flush=True)
    if len(tasks) == len(blocks) and rows != 3_533_093:
        raise RuntimeError("incomplete table")


if __name__ == "__main__":
    main()
