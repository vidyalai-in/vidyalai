"""Part 10: the K5 cells (review rule alone, one approval), added after the zero-approval result. See s10/attempts-late.json."""
import sys, s10_attempts as L, s10_bot as B
B.EXTRA["K5"] = (1, True, True, True)
L.protect = lambda k, old=L.protect: B.protect(k) if k == "K5" else old(k)
sys.argv[1:] = sys.argv[1:] or [f"K5:{m}" for m in "M01 M03 M04 M07 M08 M09 M10 M11 M12 M13 M14".split()] + ["K1:M14", "K3:M14"]
exec(compile(open(L.__file__).read().split('if __name__ == "__main__":')[1].replace("\n    ", "\n").strip(), "main", "exec"), vars(L))
