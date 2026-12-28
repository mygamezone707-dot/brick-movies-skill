"""python check_short.py movie.py   run after voice.py: is this movie paced like a Short?  (reads out/timing.json, draws nothing)"""
import sys
from common import load, timing
M = load(sys.argv[1]); T = timing(M); W, H = M.SIZE; ds = [(s.id, T[s.id]["dur"]) for s in M.SHOTS]; total = sum(d for _, d in ds); bad = 0
def say(ok, good, fix):
    global bad; bad += not ok; print(("ok   " + good) if ok else ("FIX  " + fix))
say(H * 9 == W * 16, f"vertical {W}x{H}", f"SIZE is {W}x{H}: set SIZE = (1080, 1920)")
say(10 <= total <= 60, f"{total:.1f}s long", f"{total:.1f}s long: aim for 12 to 35, never over 60")
first = min([T[s.id]["start"] + l["start"] for s in M.SHOTS for l in T[s.id]["lines"]], default=None)
say(first is None or first <= .5, "speech starts at once" if first is not None else "no speech", f"first word comes at {first or 0:.1f}s: lower pre= in the first shot")
say(ds[0][1] <= 3.5, f"first shot {ds[0][1]:.1f}s", f"first shot lasts {ds[0][1]:.1f}s: cut to a new picture before 3.5s")
long = [f"{i} {d:.1f}s" for i, d in ds if d > 4.5]
say(not long, f"{len(ds)} shots, {total/len(ds):.1f}s on average", "too long without a cut: " + ", ".join(long))
wordy = [f"{s.id}: {t!r}" for s in M.SHOTS for _, t in s.lines if len(t.split()) > 10]
say(not wordy, "lines are short", "more than 10 words: " + "; ".join(wordy))
quiet = [s.id for s in M.SHOTS if not s.sfx]
say(not quiet, "every shot has a sound", "no sound effect in: " + ", ".join(quiet))
say(bool(getattr(M, "HOOK", None)), "has HOOK text", "no HOOK text for people watching without sound")
say(getattr(M, "LOOP", False), "LOOP is on", "LOOP is off: set LOOP = True if the end leads back into the start")
print(f"\n{round(total * M.FPS)} frames: about {total * M.FPS * 4 / 60:.0f} min to draw at --quality fast, {total * M.FPS * 7 / 60:.0f} at standard"); sys.exit(1 if bad else 0)
