"""Fail a scheduled check when upstream has commits needing review; never merge automatically."""
import json
from pathlib import Path
import subprocess

upstream = json.loads((Path(__file__).resolve().parents[1] / 'upstream.json').read_text())
result = subprocess.run(['git', 'ls-remote', upstream['repository'], 'refs/heads/' + upstream['branch']],
                        check=True, capture_output=True, text=True, timeout=30)
head = result.stdout.split()[0]
if head != upstream['commit']:
    raise SystemExit(f'Upstream needs review: {upstream["commit"]} -> {head}. Merge/review changes, run tests, then update upstream.json.')
print(f'Upstream unchanged: {head}')
