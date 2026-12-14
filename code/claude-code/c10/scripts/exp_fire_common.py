import os
import subprocess, sys
from pathlib import Path
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '../../lab'))
import c10_plugins as L


def tests_pass(wd):
    p = subprocess.run([str(L.cc_run.VENV / "bin/python"), "-m", "pytest", "-q", "-p", "no:cacheprovider", "tests"],
                       cwd=wd, capture_output=True, text=True)
    return p.returncode == 0, (p.stdout.strip().splitlines() or [""])[-1]


def plant_parse_bug(wd):
    p = Path(wd) / "app" / "money.py"
    s = p.read_text()
    assert 'frac.ljust(2, "0")' in s
    p.write_text(s.replace('frac.ljust(2, "0")', 'frac.rjust(2, "0")'))


ISSUE = ("Money.parse('12.5') returns 12.05 instead of 12.50: a single fractional digit is read as "
         "hundredths. '12.50' and '12' parse correctly.")
