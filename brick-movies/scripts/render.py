"""python render.py movie.py [--quality draft|fast|standard|high] [--shots a,b] [--stills] [--at shot@1.2,shot@50%] [--redo] [--budget 560]
--stills  one small picture from the start, middle and end of each shot, on out/stills.jpg
--budget  stop cleanly after this many seconds; run the same command again to carry on"""
import sys, os, time, argparse, random, math
ap = argparse.ArgumentParser(); ap.add_argument("movie"); ap.add_argument("--quality", default="standard"); ap.add_argument("--shots"); ap.add_argument("--stills", action="store_true"); ap.add_argument("--at"); ap.add_argument("--redo", action="store_true"); ap.add_argument("--budget", type=float, default=1e9)
A = ap.parse_args()
from common import load, timing, Times
import brickkit as bk, bpy
M = load(A.movie); T = timing(M); T0 = time.time()
Q = dict(sheet=(270, 6), draft=(360, 3), fast=(540, 3), standard=(720, 4), high=(1080, 8))
q = "sheet" if A.stills else ("draft" if A.at and "--quality" not in sys.argv else A.quality); short, spp = Q[q]
k = short / min(M.SIZE); W, H = (int(round(v * k / 2)) * 2 for v in M.SIZE)
def setup():
    s = bpy.context.scene; r = s.render; r.engine = "CYCLES"; c = s.cycles; c.device = "CPU"; c.samples = spp; c.use_adaptive_sampling = False
    c.max_bounces = 4; c.diffuse_bounces = 2; c.glossy_bounces = 2; c.transmission_bounces = 2; c.transparent_max_bounces = 6; c.caustics_reflective = c.caustics_refractive = False; c.sample_clamp_indirect = 4
    if q != "high":      # cheap bounce light: about half the time, same look
        c.use_light_tree = False; c.use_fast_gi = True; c.ao_bounces_render = 1; w = s.world.light_settings; w.ao_factor = .5; w.distance = 6
    c.use_denoising = True; c.denoiser = "OPENIMAGEDENOISE"; c.denoising_input_passes = "RGB_ALBEDO_NORMAL"; c.denoising_prefilter = "FAST"
    try: c.denoising_quality = "BALANCED"
    except Exception: pass
    r.use_persistent_data = True; r.resolution_x, r.resolution_y = W, H; r.image_settings.file_format = "JPEG"; r.image_settings.quality = 94
    s.view_settings.view_transform = "AgX"; s.view_settings.look = "AgX - Punchy"; s.view_settings.exposure = getattr(M, "EXPOSURE", .35)
class Stage:
    fn = None
    def use(self, fn):
        if self.fn is fn: return
        bk.new_scene(); bk.PEOPLE.clear(); self.cam = bk.Camera(); bk.LIGHTS.clear(); self.S = fn(); self.fn = fn
        if not bk.LIGHTS: bk.light("day")
        setup(); bpy.context.view_layer.update(); self.people = list(bk.PEOPLE)
        self.rest = [(o, o.matrix_basis.copy(), o.hide_render, o.data.energy if o.type == "LIGHT" else None) for o in bpy.data.objects]
    def pose(self, shot, t, n):
        for o, m, h, e in self.rest:
            o.matrix_basis = m
            if o.hide_render != h: o.hide_render = h
            if e is not None: o.data.energy = e
        for p in self.people: p.feel("happy")
        tm = Times(T[shot.id]); shot.act(self.S, self.cam, t, tm); f = round(t * M.FPS)
        for p in self.people:
            if (f + int(97 * bk.rnd(p.name))) % 41 in (0, 1) and p._eye > .5: p.blink()
            for l in tm.lines:
                if l["who"] == p.name and l["start"] <= t < l["end"]:
                    i = int((t - l["start"]) * M.FPS); p.talk(l["env"][min(i, len(l["env"]) - 1)])
            for ax in range(3): p.body.rotation_euler[ax] += math.radians((bk.rnd(p.name, n, ax) - .5) * .7)     # hand-moved wobble
        for p in self.people:
            if p.tagged:
                hid = p.root.scale.x < .01; p.tagged.show(not hid and getattr(shot, "tags", True)); l = p.root.location; q = p.body.location; c = self.cam.o.location
                p.tagged.place((l.x + q.x, l.y + q.y, l.z + (q.z + 6.1 + (.5 if p.hat else 0)) * p.scale), math.degrees(math.atan2(c.x - l.x, -(c.y - l.y))))
        for i, l in enumerate(bk.LIGHTS): l.data.energy *= 1 + (bk.rnd("fl", i, n) - .5) * .025                    # stop-motion light flicker
        bpy.context.scene.cycles.seed = n % 7
st = Stage()
def shoot(shot, t, path):
    st.use(shot.scene); st.pose(shot, t, round((T[shot.id]["start"] + t) * M.FPS)); bpy.context.scene.render.filepath = path; bpy.ops.render.render(write_still=True)
class Quiet:   # Blender prints every save from C
    def __enter__(s): sys.stdout.flush(); s.f = os.dup(1); d = os.open(os.devnull, os.O_WRONLY); os.dup2(d, 1); os.close(d)
    def __exit__(s, *a): sys.stdout.flush(); os.dup2(s.f, 1); os.close(s.f)
shots = [s for s in M.SHOTS if not A.shots or s.id in A.shots.split(",")]
if A.stills or A.at:
    from PIL import Image, ImageDraw
    jobs = []
    if A.at:
        by = {s.id: s for s in M.SHOTS}
        for a in A.at.split(","): i, w = a.split("@"); jobs.append((by[i], T[i]["dur"] * float(w[:-1]) / 100 if w.endswith("%") else float(w)))
    else: jobs = [(s, T[s.id]["dur"] * p) for s in shots for p in (.06, .5, .94)]
    ims = []
    for i, (s, t) in enumerate(jobs):
        t = math.floor(t * M.FPS) / M.FPS; p = f"{M.OUT}/_still{i}.jpg"
        with Quiet(): shoot(s, t, p)
        im = Image.open(p).convert("RGB"); ImageDraw.Draw(im).text((6, 5), f"{s.id} {t:.2f}s", fill="white", stroke_width=2, stroke_fill="black"); ims.append(im)
    n = min(6 if H > W else 3, len(ims)); S = Image.new("RGB", (n * W, -(-len(ims) // n) * H))
    for i, im in enumerate(ims): S.paste(im, (i % n * W, i // n * H))
    S.save(f"{M.OUT}/stills.jpg", quality=90); print(f"{M.OUT}/stills.jpg  {len(ims)} pictures in {time.time()-T0:.0f}s"); sys.exit()
D = f"{M.OUT}/frames_{q}"; os.makedirs(D, exist_ok=True); todo = []
for s in shots:
    a = round(T[s.id]["start"] * M.FPS)
    for i in range(round(T[s.id]["dur"] * M.FPS)):
        p = f"{D}/{s.id}_{i:04d}.jpg"
        if A.redo or not os.path.exists(p): todo.append((s, i / M.FPS, p))
print(f"{len(todo)} frames to draw at {W}x{H}", flush=True); n = 0; t1 = time.time()
for s, t, p in todo:
    if time.time() - T0 > A.budget: print(f"PAUSED: {len(todo)-n} frames left. Run the same command again (without --redo)."); sys.exit(3)
    with Quiet(): shoot(s, t, p[:-4] + ".tmp.jpg"); os.replace(p[:-4] + ".tmp.jpg", p)
    n += 1
    if n % 20 == 0: e = (time.time() - t1) / n; print(f"{n}/{len(todo)}  {e:.1f}s each, about {e*(len(todo)-n)/60:.0f} min left", flush=True)
print("DONE drawing")
