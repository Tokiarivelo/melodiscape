"""A figure of the cast built by several processes at once, joined, and rendered: 4 to 6 minutes instead of 10.

$PY -m morpho.parallel gen15 OUT.blend [--fine 1.0] [--split "head,eye|hair_tail|"] [--shots front,quarter,side,back] [--res 900] [--wide]     (from ai/)

--split: one list of name beginnings per process, `|` between them; an empty last list takes everything the others do not. Two lists at a time (memory). After `!`, what a list
leaves to another: "head,hair!hair_tail|hair_tail|". --at_once 4: for a character cut in
many small lists (gen18: eight). --again 2,5 builds only those lists (counted from 0) and joins them with the others as they lie there: a lock or a boot corrected in twenty seconds.
Logs: OUT.0.log, OUT.1.log ..."""
import argparse
import subprocess
import sys

HEAD = "head,eye,lash,crease,brow,mouth,beard,hair,hat"


def commands(who, out, split, fine, wide=False):
    """One command a list."""
    lists = [x.strip().partition("!")[::2] for x in split.split("|")]
    named = ",".join(only for only, _ in lists if only)
    base = [sys.executable, "-W", "ignore", "-m", "morpho.cast." + who]
    more = ["--fine", str(fine)] + (["--wide"] if wide else [])
    return [base + ["%s.%d.blend" % (out, i)] + more + (["--only", x] if x else []) + (["--skip", y if x else named] if y or not x else []) for i, (x, y) in enumerate(lists)]


def chosen(again, many):
    """The lists to build: those asked for, or all."""
    return [int(i) for i in again.split(",")] if again else list(range(many))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("who")
    ap.add_argument("out")
    ap.add_argument("--fine", type=float, default=1.0, help="0.6 to look, 1 to deliver; under 0.6 thin parts vanish")
    ap.add_argument("--split", default=HEAD + "|")
    ap.add_argument("--shots", default="")
    ap.add_argument("--res", type=int, default=900)
    ap.add_argument("--wide", action="store_true", help="gen14: arms open, as drawn, for the comparison only")
    ap.add_argument("--at_once", type=int, default=2)
    ap.add_argument("--again", default="", help="numbers of the lists to build again, the others are kept")
    a = ap.parse_args()
    todo = commands(a.who, a.out, a.split, a.fine, a.wide)
    which = chosen(a.again, len(todo))
    for k in range(0, len(which), a.at_once):
        run = [(i, subprocess.Popen(todo[i], stdout=open("%s.%d.log" % (a.out, i), "w"), stderr=subprocess.STDOUT)) for i in which[k:k + a.at_once]]
        bad = [i for i, p in run if p.wait()]
        if bad:
            sys.exit("stopped: read %s" % ", ".join("%s.%d.log" % (a.out, i) for i in bad))
    subprocess.run([sys.executable, "-W", "ignore", "-m", "morpho.join", *("%s.%d.blend" % (a.out, i) for i in range(len(todo))), a.out], check=True, stdout=subprocess.DEVNULL)
    if a.shots:
        subprocess.run([sys.executable, "-W", "ignore", "-m", "morpho.render", a.out, a.out + ".png", "--shots", a.shots, "--res", str(a.res), "--samples", "16"], check=True, stdout=subprocess.DEVNULL)
    print(a.out)


if __name__ == "__main__":
    main()
