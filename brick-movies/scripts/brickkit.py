"""brickkit - toy-brick stop-motion kit on top of Blender (bpy, Cycles CPU).

Units: 1 unit = 1 stud. A brick is 1.2 tall, a plate 0.4. Z is up. People face -Y (toward
the default camera) when face=0. Everything in a frame must be a function of t: the renderer
restores the built scene before every frame, then calls the shot's act().
"""
import math, random, warnings, hashlib
from types import SimpleNamespace
warnings.filterwarnings("ignore", category=DeprecationWarning)
import bpy, bmesh
from mathutils import Matrix, Vector, Euler

PLATE, BRICK = 0.4, 1.2
COLORS = dict(
    red="#c4161c", darkred="#6e0f14", orange="#f07a13", yellow="#f6c10f", lime="#8fc31f",
    green="#1f8a3b", darkgreen="#134a2a", teal="#0e9a94", sky="#5fb4e6", blue="#1557b0",
    navy="#16284d", purple="#6b3fa0", pink="#ee86b4", magenta="#c2257d", white="#f1f0ea",
    lightgrey="#a5a9ad", grey="#6a6e72", darkgrey="#34373a", black="#111214",
    brown="#5b3219", tan="#d9bd8b", sand="#b89a66", gold="#d59a1c",
    skin1="#f7d3b0", skin2="#e0a877", skin3="#b87545", skin4="#7d4a2a", skin5="#4d2c1b",
    toy="#f8c62c", glass="#9fd8ee", water="#2f9fe0")

# ------------------------------------------------------------------ helpers
def clamp(x, a=0., b=1.): return max(a, min(b, x))
def lerp(a, b, p):
    if isinstance(a, (int, float)): return a + (b - a) * p
    return tuple(x + (y - x) * p for x, y in zip(a, b))
def ease(p): p = clamp(p); return p * p * (3 - 2 * p)
def ramp(t, start, dur, fn=ease): "0 before start, 1 after start+dur"; return fn(clamp((t - start) / max(dur, 1e-6)))
def back(p): "overshoot ease-out"; p = clamp(p) - 1; return 1 + 2.7 * p ** 3 + 1.7 * p ** 2
def bounce(p):
    p = clamp(p)
    if p < .5: return (p / .5) ** 2
    if p < .8: return 1 - .18 * (1 - ((p - .65) / .15) ** 2)
    return 1 - .04 * (1 - ((p - .9) / .1) ** 2)
def rnd(*k): "stable pseudo-random 0..1 from any key"; return int(hashlib.md5(repr(k).encode()).hexdigest()[:8], 16) / 0xffffffff
def rgb(c):
    c = COLORS.get(c, c).lstrip("#")
    return tuple(((v / 12.92) if v <= .04045 else ((v + .055) / 1.055) ** 2.4) for v in (int(c[i:i+2], 16) / 255 for i in (0, 2, 4)))

_mats, _meshes = {}, {}
def new_scene():
    _mats.clear(); _meshes.clear()
    bpy.ops.wm.read_factory_settings(use_empty=True)

def material(color, kind="plastic"):
    """kind: plastic | rubber | metal | glass | glow | print"""
    if color == "glass": kind = "glass"
    k = (color, kind)
    if k in _mats: return _mats[k]
    m = bpy.data.materials.new(f"{color}-{kind}"); m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]; i = b.inputs
    i["Base Color"].default_value = (*rgb(color), 1)
    i["Roughness"].default_value = dict(plastic=.24, rubber=.6, metal=.25, glass=.05, glow=.4, print=.35)[kind]
    if kind == "metal": i["Metallic"].default_value = 1
    if kind == "glass": i["Alpha"].default_value = .35
    if kind == "glow":
        i["Emission Color"].default_value = (*rgb(color), 1); i["Emission Strength"].default_value = 1.8
    if kind == "plastic":   # each part gets a slightly different shade, like a real toy box
        nt = m.node_tree; o = nt.nodes.new("ShaderNodeObjectInfo"); r = nt.nodes.new("ShaderNodeMapRange")
        h = nt.nodes.new("ShaderNodeHueSaturation"); r.inputs[3].default_value = .9; r.inputs[4].default_value = 1.08
        h.inputs["Color"].default_value = (*rgb(color), 1)
        nt.links.new(o.outputs["Random"], r.inputs[0]); nt.links.new(r.outputs[0], h.inputs["Value"])
        nt.links.new(h.outputs[0], i["Base Color"])
    _mats[k] = m; return m

def _finish(bm, name, mat, angle=35):
    me = bpy.data.meshes.new(name); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.to_mesh(me); bm.free()
    me.shade_smooth(); me.set_sharp_from_angle(angle=math.radians(angle)); me.materials.append(mat); return me

def _cached(key, fn):
    if key not in _meshes: _meshes[key] = fn()
    return _meshes[key]

def _box(bm, w, d, h, at=(0, 0, 0), bevel=.04, seg=2):
    "box whose bottom centre is at `at`"
    g = bmesh.ops.create_cube(bm, size=1)["verts"]
    bmesh.ops.scale(bm, vec=(w, d, h), verts=g)
    bmesh.ops.translate(bm, vec=(at[0], at[1], at[2] + h / 2), verts=g)
    if bevel: bmesh.ops.bevel(bm, geom=list({e for v in g for e in v.link_edges}), offset=bevel, segments=seg, affect="EDGES", profile=.5)

def _lathe(bm, prof, seg=20, at=(0, 0, 0)):
    "surface of revolution about Z from [(r,z),...] bottom to top; r=0 closes it"
    rings = []
    for r, z in prof:
        if r < 1e-6: rings.append([bm.verts.new((at[0], at[1], at[2] + z))])
        else: rings.append([bm.verts.new((at[0] + r * math.cos(a), at[1] + r * math.sin(a), at[2] + z)) for a in (2 * math.pi * i / seg for i in range(seg))])
    for A, B in zip(rings, rings[1:]):
        for i in range(seg):
            j = (i + 1) % seg
            q = [A[i % len(A)], A[j % len(A)], B[j % len(B)], B[i % len(B)]]
            q = list(dict.fromkeys(q))
            if len(q) > 2: bm.faces.new(q)

STUD = [(.3, -.02), (.3, .16), (.265, .2), (0, .2)]
def _studs(bm, w, d, z, seg=20):
    for i in range(int(w)):
        for j in range(int(d)): _lathe(bm, STUD, seg, (i - w / 2 + .5, j - d / 2 + .5, z))

def _obj(me, parent=None, at=(0, 0, 0), rot=(0, 0, 0), name="part"):
    o = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(o)
    o.parent = parent; o.location = at; o.rotation_euler = [math.radians(a) for a in rot]; return o

def _poly(pts, thick=.012):
    "flat print in the XZ plane, facing -Y"
    bm = bmesh.new()
    a = [bm.verts.new((x, 0, z)) for x, z in pts]; b = [bm.verts.new((x, -thick, z)) for x, z in pts]
    bm.faces.new(a); bm.faces.new(b)
    for i in range(len(pts)): j = (i + 1) % len(pts); bm.faces.new((a[i], a[j], b[j], b[i]))
    bmesh.ops.triangulate(bm, faces=[f for f in bm.faces if len(f.verts) > 4]); return bm
def _ellipse(rx, rz, cx=0, cz=0, n=28): return [(cx + rx * math.cos(2 * math.pi * i / n), cz + rz * math.sin(2 * math.pi * i / n)) for i in range(n)]
def _stroke(pts, w):
    "thick line through points -> polygon"
    L, R = [], []
    for i, (x, z) in enumerate(pts):
        x0, z0 = pts[max(i - 1, 0)]; x1, z1 = pts[min(i + 1, len(pts) - 1)]
        n = math.hypot(x1 - x0, z1 - z0) or 1; nx, nz = -(z1 - z0) / n * w / 2, (x1 - x0) / n * w / 2
        L.append((x + nx, z + nz)); R.append((x - nx, z - nz))
    return L + R[::-1]
def print_shape(pts, color, parent, at, rot=(0, 0, 0)):
    "glue a flat 2D polygon (x,z points) on a surface facing -Y"
    return _obj(_finish(_poly(pts), "print", material(color, "print")), parent, at, rot, "print")

# ------------------------------------------------------------------ Build: a group of bricks
class Build:
    """A model made of bricks. Coordinates inside it: x,y = stud of the brick's front-left corner,
    z = height in PLATES (a brick is 3 plates). Move the whole thing with place()."""
    def __init__(self, at=(0, 0, 0), rot=0, parent=None, scale=1):
        self.root = _obj(None, parent, at, (0, 0, rot), "build"); self.root.scale = (scale,) * 3; self.parts = []
    def _add(self, me, x, y, z, w, d, rot=(0, 0, 0)):
        s = len(self.parts)
        o = _obj(me, self.root, (x + w / 2, y + d / 2, z * PLATE), rot)
        o.rotation_euler.z += (rnd("jr", s, x, y, z) - .5) * .012    # nothing is perfectly straight
        self.parts.append(o); return o
    def brick(self, x, y, z, w=2, d=2, h=3, color="red", studs=True, kind="plastic", rot=(0, 0, 0)):
        "w x d studs, h plates high (3 = brick, 1 = plate). studs=False gives a smooth tile."
        def mk():
            bm = bmesh.new(); _box(bm, w - .02, d - .02, h * PLATE - .01, bevel=.035)
            if studs: _studs(bm, w, d, h * PLATE - .01, 20 if w * d < 200 else 14)
            return _finish(bm, "brick", material(color, kind))
        return self._add(_cached(("b", w, d, h, color, studs, kind), mk), x, y, z, w, d, rot)
    def tile(self, x, y, z, w=2, d=2, color="grey", h=1, **k): return self.brick(x, y, z, w, d, h, color, studs=False, **k)
    def slope(self, x, y, z, w=2, d=2, h=3, color="red", face="front"):
        "roof piece; low edge toward front|back|left|right"
        def mk():
            bm = bmesh.new(); H = h * PLATE - .01; W, D = (w, d) if face in ("front", "back") else (d, w)
            W -= .02; D -= .02
            pr = [(-D / 2, 0), (D / 2, 0), (D / 2, H), (D / 2 - min(1, D) + .02, H), (-D / 2, .18)]
            a = [bm.verts.new((-W / 2, y_, z_)) for y_, z_ in pr]; b = [bm.verts.new((W / 2, y_, z_)) for y_, z_ in pr]
            bm.faces.new(a); bm.faces.new(b)
            for i in range(5): bm.faces.new((a[i], a[(i + 1) % 5], b[(i + 1) % 5], b[i]))
            bmesh.ops.bevel(bm, geom=bm.edges[:], offset=.03, segments=2, affect="EDGES")
            for i in range(int(round(W))): _lathe(bm, STUD, 20, (i - W / 2 + .49, D / 2 - .49, H))
            r = dict(front=0, right=90, back=180, left=-90)[face]
            bmesh.ops.rotate(bm, verts=bm.verts[:], matrix=Matrix.Rotation(math.radians(r), 3, "Z")); return _finish(bm, "slope", material(color))
        return self._add(_cached(("s", w, d, h, color, face), mk), x, y, z, w, d)
    def round(self, x, y, z, size=1, h=3, color="red", studs=True, kind="plastic", top=1.0):
        "round brick; top<1 tapers it into a cone"
        def mk():
            bm = bmesh.new(); R = size / 2 - .01; H = h * PLATE - .01; T = R * top
            _lathe(bm, [(0, 0), (R - .03, 0), (R, .03), (T, H - .04), (max(T - .04, .01), H), (0, H)], 32 if size > 1 else 22)
            if studs and top == 1:
                if size == 1: _lathe(bm, STUD, 20, (0, 0, H))
                else:
                    for i in range(size):
                        for j in range(size):
                            a, b = i - size / 2 + .5, j - size / 2 + .5
                            if math.hypot(a, b) + .3 < R + .02: _lathe(bm, STUD, 20, (a, b, H))
            return _finish(bm, "round", material(color, kind))
        return self._add(_cached(("r", size, h, color, studs, kind, top), mk), x, y, z, size, size)
    def ball(self, x, y, z, r=.5, color="red", kind="plastic"):
        "sphere centred on stud (x,y), resting at plate height z"
        def mk():
            bm = bmesh.new(); bmesh.ops.create_uvsphere(bm, u_segments=28, v_segments=16, radius=r)
            bmesh.ops.translate(bm, vec=(0, 0, r), verts=bm.verts[:]); return _finish(bm, "ball", material(color, kind), 60)
        return self._add(_cached(("ball", r, color, kind), mk), x, y, z, 1, 1)
    def wall(self, x, y, z, length, rows, color="red", along="x", holes=(), accent=None):
        """running-bond wall of 1-deep bricks. holes = [(start, row, width, rows_high)] in studs/rows.
        accent = second colour sprinkled in."""
        for r in range(rows):
            i = 0; first = 1 if r % 2 else 2
            while i < length:
                if any(a <= i < a + w and b <= r < b + hh for a, b, w, hh in holes): i += 1; continue
                n = min(first if i == 0 else 2, length - i); first = 2
                for a, b, w, hh in holes:
                    if b <= r < b + hh and i < a < i + n: n = a - i
                c = accent if accent and rnd("ac", x, y, r, i) < .14 else color
                if along == "x": self.brick(x + i, y, z + r * 3, n, 1, 3, c)
                else: self.brick(x, y + i, z + r * 3, 1, n, 3, c)
                i += n
        return self
    def text(self, s, x, y, z, size=1, color="white", kind="print", align="CENTER"):
        "raised printed text standing up, facing -Y; x,y,z in studs/studs/plates (centre of the text)"
        cu = bpy.data.curves.new("txt", "FONT"); cu.body = s; cu.size = size; cu.extrude = .015; cu.align_x = align; cu.align_y = "CENTER"
        cu.offset = .015 * size; cu.materials.append(material(color, kind))
        o = _obj(cu, self.root, (x, y, z * PLATE), (90, 0, 0), "text"); self.parts.append(o); return o
    # --- animation (call inside act)
    def place(self, at=None, rot=None, scale=None, tilt=(0, 0)):
        "at in world studs (z in units, not plates); rot = turn in degrees; tilt = (pitch, roll)"
        if at is not None: self.root.location = at
        if rot is not None or tilt != (0, 0):
            self.root.rotation_euler = (math.radians(tilt[0]), math.radians(tilt[1]), math.radians(rot) if rot is not None else self.root.rotation_euler.z)
        if scale is not None: self.root.scale = (max(scale, 1e-4),) * 3
        return self
    def show(self, on=True):
        for o in self.parts: o.hide_render = not on
        return self
    def build_in(self, t, start=0, dur=2, drop=5, order="up"):
        """signature brick-film move: parts fall in and click on, one after another. order: up | random | left"""
        ps = self.parts; n = len(ps); each = max(.18, dur * .18)
        key = dict(up=lambda o: (round(o.location.z, 2), rnd(o.name)), random=lambda o: rnd(o.name), left=lambda o: (o.location.x, o.location.z))[order]
        for i, o in enumerate(sorted(ps, key=key)):
            p = clamp((t - start - (dur - each) * i / max(n - 1, 1)) / each)
            o.hide_render = p <= 0
            if p < 1: o.location.z += drop * (1 - p * p); o.rotation_euler.z += (1 - p) * (rnd("bi", i) - .5) * 1.6
        return self
    def shatter(self, t, start=0, power=6, center=None, floor=0., spin=9, spread=.0):
        "blow or fall apart into bricks, which bounce and settle on the floor. power ~2 = collapses, ~10 = explodes"
        s = t - start
        if s <= 0: return self
        c = Vector(center or (0, 0, 0))
        if center is None:
            for o in self.parts: c += o.location / len(self.parts)
            c.z = 0
        fl = floor - self.root.location.z
        for i, o in enumerate(self.parts):
            q = max(0, s - spread * rnd("dl", i)); d = o.location - c; d.z = 0; d = d.normalized() if d.length > .01 else Vector((1, 0, 0))
            a = (rnd("a", i) - .5) * 1.6; d = Matrix.Rotation(a, 3, "Z") @ d
            v = power * (.35 + .65 * rnd("v", i)); vz = power * (.2 + .8 * rnd("vz", i)); g = 28.; z = o.location.z - fl; x = 0.; T = q; spun = 0.
            for hop in range(4):                                   # closed-form bounces, so any frame can be drawn on its own
                tf = (vz + math.sqrt(vz * vz + 2 * g * max(z, 0))) / g
                if T <= tf: x += v * T; z = z + vz * T - g * T * T / 2; spun += T; break
                x += v * tf; spun += tf; T -= tf; vz = (g * tf - vz) * .32; v *= .45; z = 0.
            else: z = 0.
            o.location.x += d.x * x; o.location.y += d.y * x; o.location.z = fl + max(z, 0) + .02 * rnd("z", i)
            settle = 1 if T > 0 and z == 0 else 0
            rx, ry = (rnd("rx", i) - .5) * spin * spun, (rnd("ry", i) - .5) * spin * spun
            if settle: q90 = math.pi / 2; rx, ry = round(rx / q90) * q90, round(ry / q90) * q90; o.location.z += .5 * (rx != 0 or ry != 0)
            o.rotation_euler = (rx, ry, o.rotation_euler.z + (rnd("rz", i) - .5) * spin * spun)
        return self

def make_puff(colors=("white",), n=26, size=1, kind="plastic", key=0):
    """burst of loose studs (dust, splash, sparks, confetti). Make it in the scene, S.dust = make_puff(...), then in act:
    S.dust(t, start, (x, y, z), power=5, dur=.8, up=1). size .3 for close-ups"""
    b = Build(); colors = [colors] if isinstance(colors, str) else list(colors)
    for i in range(n): b.round(0, 0, 0, 1, 1, colors[i % len(colors)], kind=kind)
    b.show(False)
    def go(t, start, at, power=5, dur=.8, up=1.):
        s = t - start; b.show(0 <= s < dur)
        if not 0 <= s < dur: return
        for i, o in enumerate(b.parts):
            a = 2 * math.pi * rnd(key, "a", i); r = power * (.3 + .7 * rnd(key, "r", i)) * s * (1 - .35 * s / dur); u = power * up * (.3 + .9 * rnd(key, "u", i))
            o.location = (at[0] + math.cos(a) * r, at[1] + math.sin(a) * r, max(at[2] - .4, at[2] + u * s - 9 * s * s))
            o.rotation_euler = (s * 9 * rnd("x", i), s * 9 * rnd("y", i), 0); k = size * (.5 + .4 * rnd("s", i)) * (1 - ease((s / dur - .6) / .4)); o.scale = (max(k, .01),) * 3
    return go

# ------------------------------------------------------------------ people
FACES = dict(  # brow height, brow tilt (+ = angry, - = worried), mouth, eye scale
    happy=(.0, 0, "smile", 1), calm=(0, 0, "small", 1), grin=(.05, 0, "grin", 1), sad=(.02, -18, "frown", 1),
    angry=(-.08, 22, "frown", .85), scared=(.09, -14, "wobble", 1.2), shocked=(.13, 0, "o", 1.25), sly=(-.03, 12, "smirk", .8),
    sleepy=(-.02, -6, "small", .3), unsure=(.05, -10, "flat", 1), laugh=(.08, 0, "open", .25), proud=(.05, 0, "smile", .7))
def _arc(w, h, n=14): return [(-w / 2 + w * i / n, h * (2 * i / n - 1) ** 2) for i in range(n + 1)]
MOUTHS = dict(
    smile=[("black", _stroke(_arc(.46, .14), .055))], small=[("black", _stroke(_arc(.26, .05), .05))], frown=[("black", _stroke(_arc(.38, -.12), .055))],
    flat=[("black", _stroke([(-.17, 0), (.17, 0)], .05))], smirk=[("black", _stroke([(-.16, 0), (-.03, -.03), (.1, 0), (.2, .09)], .055))],
    wobble=[("black", [(-.21, .08), (.21, .08), (.23, 0), (.21, -.08), (-.21, -.08), (-.23, 0)]), ("white", [(-.185, .055), (.185, .055), (.2, .01), (-.2, .01)]), ("white", [(-.2, -.01), (.2, -.01), (.185, -.055), (-.185, -.055)])],
    o=[("black", _ellipse(.12, .15))], talk=[("black", _ellipse(.15, .075)), ("magenta", _ellipse(.09, .03, 0, -.035))],
    open=[("black", [(-.22, .09), (.22, .09)] + [(.22 * math.cos(a), .09 - .25 * math.sin(a)) for a in (math.pi * i / 14 for i in range(1, 14))]),
          ("white", [(-.18, .088), (.18, .088), (.165, .03), (-.165, .03)]), ("magenta", _ellipse(.11, .045, 0, -.095))],
    grin=[("black", [(-.25, .1), (.25, .1), (.2, -.03), (.1, -.09), (-.1, -.09), (-.2, -.03)]), ("white", [(-.215, .08), (.215, .08), (.175, -.02), (.09, -.065), (-.09, -.065), (-.175, -.02)])])

LEG, HIP, TORSO, HEAD = 1.55, .3, 1.55, 1.3
class Person:
    """Original brick person with swinging arms, clip hands, hinged legs and a printed face.
    hair: none short spiky long bun curly | hat: cap beanie helmet crown tophat chef horns hood
    print: plain stripes buttons star heart jacket overalls tie number armor name
    cape / mask = colour, eyes = glow colour (villains, robots). tag=True floats the name above the head"""
    def __init__(self, name="", at=(0, 0, 0), face=0, skin="toy", shirt="red", pants="blue", hands=None, shoes=None,
                 hair="none", hair_color="brown", hat=None, hat_color="red", print="plain", print_color="white", scale=1, glasses=False, beard=None, cape=None, mask=None, eyes=None, tag=False):
        self.name = name; self.scale = scale; self.power = eyes or "sky"; self.hat = hat
        R = self.root = _obj(None, None, at, (0, 0, face), "person"); R.scale = (scale,) * 3
        self.body = _obj(None, R, (0, 0, 0))
        def part(fn, col, parent, at=(0, 0, 0), rot=(0, 0, 0), kind="plastic"):
            bm = bmesh.new(); fn(bm); return _obj(_finish(bm, "p", material(col, kind)), parent, at, rot)
        # legs pivot at the hip
        self.legs = {}
        for s, x in (("L", .42), ("R", -.42)):
            pv = self.legs[s] = _obj(None, self.body, (x, 0, LEG))
            part(lambda bm: _box(bm, .8, .85, LEG - .28, (0, .05, -LEG + .3), .07), pants, pv)
            part(lambda bm: _box(bm, .82, 1.2, .34, (0, -.12, -LEG), .07), shoes or pants, pv)
        part(lambda bm: _box(bm, 1.66, .8, HIP, (0, 0, LEG), .05), pants, self.body)
        T = self.torso = _obj(None, self.body, (0, 0, LEG + HIP))
        part(lambda bm: _box(bm, 1.7, 1, TORSO, bevel=.12, seg=3), shirt, T)
        part(lambda bm: _lathe(bm, [(.36, 0), (.36, .2)], 20, (0, 0, TORSO - .02)), skin, T)
        self._print(print, print_color, T, pants)
        # arms pivot at the shoulder; hand socket centre = grip
        self.arms, self.grips, self.wrists = {}, {}, {}
        for s, sx in (("L", 1), ("R", -1)):
            pv = self.arms[s] = _obj(None, T, (sx * .98, 0, TORSO - .38)); pv.rotation_mode = "YXZ"    # spread first, then lift
            cap = lambda r, l: [(0, r * 1.0)] + [(r * math.cos(a), r * math.sin(a)) for a in (math.pi / 2 * (1 - i / 5) for i in range(1, 6))] + [(r * .92, -l)] + [(r * .92 * math.cos(a), -l - r * .92 * math.sin(a)) for a in (math.pi / 2 * i / 5 for i in range(1, 5))] + [(0, -l - r * .92)]
            part(lambda bm: _lathe(bm, cap(.33, .55)[::-1], 20), shirt, pv, (0, 0, 0), (0, -sx * 7, 0))
            el = _obj(None, pv, (sx * .08, 0, -.58), (-28, 0, 0))
            part(lambda bm: _lathe(bm, cap(.3, .42)[::-1], 20), shirt, el)
            w = self.wrists[s] = _obj(None, el, (0, 0, -.66))
            hc = hands or skin
            part(lambda bm: _lathe(bm, [(0, -.2), (.16, -.2), (.16, .1), (0, .1)], 16), hc, w)
            g = self.grips[s] = _obj(None, w, (0, 0, -.46))
            part(self._clip, hc, g)
        # head
        H = self.head = _obj(None, T, (0, 0, TORSO + .14))
        part(lambda bm: _box(bm, 1.5, 1.32, HEAD, bevel=.27, seg=5), skin, H)
        part(lambda bm: _lathe(bm, STUD, 20, (0, 0, HEAD)), skin, H)
        F = self.face = _obj(None, H, (0, -.663, .66)); self.eyes, self.brows, self.mouths = [], [], {}
        dark = skin in ("skin4", "skin5")
        for sx in (-1, 1):
            e = _obj(None, F, (sx * .27, 0, .09))
            if dark: print_shape(_ellipse(.14, .165), "white", e, (0, .006, 0))
            print_shape(_ellipse(.105, .13), "black", e, (0, 0, 0)); print_shape(_ellipse(.035, .04), "white", e, (.04, -.012, .05)); self.eyes.append(e)
            self.brows.append(print_shape(_stroke([(-.13, -.015), (0, .02), (.13, -.015)], .055), hair_color if hair != "none" and not dark else "black", F, (sx * .28, 0, .33)))
        for k, sh in MOUTHS.items():
            self.mouths[k] = [print_shape(p, c, F, (0, -.006 * i, -.26)) for i, (c, p) in enumerate(sh)]
        if glasses:
            for sx in (-1, 1):
                o = _ellipse(.2, .2, n=32); ring = _obj(None, F, (sx * .27, -.05, .09))
                part(lambda bm: _lathe(bm, [(.19, 0), (.23, 0), (.23, .05), (.19, .05), (.19, 0)], 28), "black", ring, rot=(90, 0, 0))
            print_shape([(-.06, .11), (.06, .11), (.06, .07), (-.06, .07)], "black", F, (0, -.08, 0))
        if beard: part(lambda bm: _box(bm, 1.56, .6, .42, (0, -.42, -.05), .16, 3), beard, H)
        self._hair(hair, hair_color, H, part); self._hat(hat, hat_color, H, part)
        if mask:     # smooth plate with eye slots instead of a printed face
            part(lambda bm: _box(bm, 1.3, .16, 1.0, (0, -.68, .16), .07, 3), mask, H, kind="metal"); part(lambda bm: _box(bm, .16, .12, .5, (0, -.79, .2), .04, 2), mask, H, kind="metal")
            for sx in (-1, 1):
                pts = [(-.2, .05), (.2, .05 - sx * .0), (.17, -.06), (-.17, -.06)]; print_shape(pts, "black" if not eyes else eyes, H, (sx * .32, -.765, .78), (0, -sx * -12, 0)).data.materials[0] = material(eyes or "black", "glow" if eyes else "print")
            self.face.scale = (.001,) * 3; self.face.location.y = 0
        elif eyes:
            for e in self.eyes:
                for o in e.children: o.data.materials[0] = material(eyes, "glow")
        self.cape = None
        if cape:
            cp = self.cape = _obj(None, T, (0, .56, TORSO - .05))
            part(lambda bm: _sheet(bm), cape, cp, kind="rubber"); part(lambda bm: _box(bm, 1.9, 1.24, .16, (0, 0, TORSO - .1), .07, 3), cape, T)
        self.tagged = None
        if tag:
            g = self.tagged = Build(); n = max(1.4, .4 * len(name) + .5); g.tile(-n / 2, -.1, 0, n, .2, "black", h=2); g.text(name, 0, -.13, 1, .66, "white")
        self.feel("happy")
        PEOPLE.append(self)
    @staticmethod
    def _clip(bm, R=.31, r=.185, w=.46, gap=88, n=22):
        "C-shaped clip hand, ring axis along Y, opening away from the wrist"
        a0 = -90 + gap / 2; ang = [math.radians(a0 + (360 - gap) * i / n) for i in range(n + 1)]
        loops = [[bm.verts.new((q * math.cos(a), y, q * math.sin(a))) for a in ang] for q, y in ((R, -w / 2), (R, w / 2), (r, w / 2), (r, -w / 2))]
        for k in range(4):
            P, Q = loops[k], loops[(k + 1) % 4]
            for i in range(n): bm.faces.new((P[i], P[i + 1], Q[i + 1], Q[i]))
        for i in (0, n): bm.faces.new([l[i] for l in loops])
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
        es = [e for e in bm.edges if len(e.link_faces) == 2 and e.calc_face_angle(0) > .8]
        bmesh.ops.bevel(bm, geom=es, offset=.03, segments=2, affect="EDGES")
    def _print(self, kind, c, T, pants):
        y = -.503
        P = lambda pts, col=c, dy=0: print_shape(pts, col, T, (0, y - dy, 0))
        box = lambda x0, z0, x1, z1: [(x0, z0), (x1, z0), (x1, z1), (x0, z1)]
        if kind == "stripes": [P(box(-.72, z, .72, z + .16)) for z in (.3, .68, 1.06)]
        elif kind == "buttons": [P(_ellipse(.07, .07, 0, z)) for z in (.35, .7, 1.05)]
        elif kind == "star": P([(.42 * (1 if i % 2 == 0 else .42) * math.sin(math.pi * i / 5), .8 + .42 * (1 if i % 2 == 0 else .42) * math.cos(math.pi * i / 5)) for i in range(10)])
        elif kind == "heart": P([(.025 * 16 * math.sin(a) ** 3, .8 + .025 * (13 * math.cos(a) - 5 * math.cos(2 * a) - 2 * math.cos(3 * a) - math.cos(4 * a))) for a in (2 * math.pi * i / 40 for i in range(40))])
        elif kind == "jacket": P([(-.25, 1.42), (.25, 1.42), (.08, .15), (-.08, .15)]); P(box(-.62, .35, -.3, .42), "black"); P(box(.3, .35, .62, .42), "black")
        elif kind == "overalls": P(box(-.45, .12, .45, .85), pants); P(box(-.45, .8, -.28, 1.42), pants); P(box(.28, .8, .45, 1.42), pants); [P(_ellipse(.06, .06, x, .76), "gold", .01) for x in (-.36, .36)]
        elif kind == "tie": P([(-.09, 1.4), (.09, 1.4), (.06, 1.24), (.15, .4), (0, .22), (-.15, .4), (-.06, 1.24)])
        elif kind == "armor":
            P([(-.7, 1.3), (.7, 1.3), (.45, .6), (-.45, .6)]); [P(box(-.42, z, .42, z + .12)) for z in (.12, .32)]; print_shape(_ellipse(.17, .17), "lime", T, (0, y - .015, .98)).data.materials[0] = material(self.power, "glow")
        elif kind == "name":
            cu = bpy.data.curves.new("nm", "FONT"); cu.body = self.name; cu.size = min(.62, 2.35 / max(len(self.name), 1)); cu.extrude = .01; cu.offset = .012; cu.align_x = cu.align_y = "CENTER"; cu.materials.append(material(c, "print")); _obj(cu, T, (0, y, .85), (90, 0, 0), "name")
        elif kind == "number": P(box(-.3, .5, -.1, 1.1)); P(box(.05, .5, .35, .66)); P(box(.05, .72, .35, .88)); P(box(.05, .94, .35, 1.1)); P(box(.2, .5, .35, 1.1))
    def _hair(self, k, c, H, part):
        if k in ("short", "long", "bun", "spiky", "curly"):
            def shell(bm):
                _box(bm, 1.62, 1.34, .4, (0, .13, HEAD - .2), .14, 3); _box(bm, 1.62, .55, .95 if k != "long" else 1.75, (0, .47, .35 if k != "long" else -.45), .14, 3)
                for sx in (-1, 1): _box(bm, .2, .75, .62, (sx * .75, .15, .6), .08, 2)
            if k != "curly": part(shell, c, H)
        if k == "short": part(lambda bm: _box(bm, 1.25, .3, .24, (-.12, -.62, HEAD - .2), .1, 3), c, H, (0, 0, 0), (0, -6, 0))
        if k == "spiky":
            for i in range(9):
                x, y = (i % 3 - 1) * .5, (i // 3 - 1) * .42
                part(lambda bm: _lathe(bm, [(0, 0), (.3, 0), (.16, .32), (.03, .55), (0, .56)], 12), c, H, (x, y, HEAD + .08), (y * -30 - 14, x * 34, 0))
        if k == "bun": part(lambda bm: bmesh.ops.create_uvsphere(bm, u_segments=24, v_segments=14, radius=.42), c, H, (0, .35, HEAD + .42))
        if k == "curly":
            for i in range(26):
                a, b = 2 * math.pi * i * .618, 1 - i / 25 * 1.15; r = math.sqrt(max(0, 1 - b * b)); y = .78 * r * math.sin(a)
                if b < .55 and y < -.15: continue
                part(lambda bm: bmesh.ops.create_uvsphere(bm, u_segments=16, v_segments=10, radius=.33), c, H, (.82 * r * math.cos(a), y + .08, .95 + .55 * b))
    def _hat(self, k, c, H, part):
        z = HEAD - .16
        if k == "cap": part(lambda bm: (_box(bm, 1.66, 1.5, .5, (0, .03, z), .2, 4), _box(bm, 1.3, .8, .1, (0, -1.0, z), .045, 2)), c, H)
        if k == "beanie": part(lambda bm: (_box(bm, 1.68, 1.52, .3, (0, .02, z - .06), .12, 3), _box(bm, 1.56, 1.4, .66, (0, .02, z + .1), .3, 5)), c, H); part(lambda bm: bmesh.ops.create_uvsphere(bm, u_segments=20, v_segments=12, radius=.24), "white", H, (0, 0, z + .9))
        if k == "helmet":
            def h(bm): _box(bm, 1.8, 1.62, .62, (0, .05, z - .06), .28, 5); _box(bm, 1.8, .7, 1.0, (0, .5, .28), .2, 3); _box(bm, .5, 1.5, .12, (0, .05, z + .52), .05); _box(bm, 1.9, 1.95, .09, (0, -.06, z - .08), .04)
            part(h, c, H)
        if k == "crown":
            part(lambda bm: _lathe(bm, [(.66, 0), (.74, 0), (.78, .36), (.7, .36), (.66, 0)], 28), c, H, (0, 0, HEAD), kind="metal")
            for i in range(7): a = 2 * math.pi * i / 7; part(lambda bm: _lathe(bm, [(0, 0), (.17, 0), (.02, .42), (0, .42)], 4), c, H, (.74 * math.cos(a), .74 * math.sin(a), HEAD + .32), kind="metal")
        if k == "tophat": part(lambda bm: _lathe(bm, [(0, 0), (1.08, 0), (1.08, .1), (.7, .12), (.76, 1.2), (.7, 1.25), (0, 1.25)], 32), c, H, (0, 0, z)); part(lambda bm: _lathe(bm, [(.73, .14), (.745, .38)], 32), "red", H, (0, 0, z))
        if k == "horns":
            part(lambda bm: (_box(bm, 1.7, 1.5, .5, (0, .04, z - .02), .2, 4), _box(bm, 1.7, .6, 1.1, (0, .5, .1), .18, 3)), c, H)
            for sx in (-1, 1): part(lambda bm: _lathe(bm, [(0, 0), (.24, 0), (.19, .4), (.09, .85), (0, 1.05)], 16), "white", H, (sx * .72, 0, z + .28), (0, sx * 28, 0))
        if k == "hood": part(lambda bm: (_box(bm, 1.86, 1.5, .5, (0, .1, HEAD - .1), .2, 4), _box(bm, 1.86, .5, 1.7, (0, .62, -.25), .16, 3), _box(bm, .22, 1.2, 1.3, (.86, .12, -.02), .08, 3), _box(bm, .22, 1.2, 1.3, (-.86, .12, -.02), .08, 3)), c, H)
        if k == "chef": part(lambda bm: _lathe(bm, [(0, 0), (.78, 0), (.76, .5), (.98, .66), (1.02, .95), (.8, 1.2), (0, 1.25)], 32), "white", H, (0, 0, z))
    # --- acting (call inside act; every value is absolute, not relative)
    def at(self, x=None, y=None, z=None, face=None):
        "position, and which way they face: 0 = camera (-Y), 90 = screen right (+X), -90 = screen left, 180 = away"
        l = self.root.location; self.root.location = (l.x if x is None else x, l.y if y is None else y, l.z if z is None else z)
        if face is not None: self.root.rotation_euler.z = math.radians(face)
        return self
    def hide(self): self.root.scale = (.001,) * 3; return self
    def feel(self, mood):
        h, tilt, m, eye = FACES[mood]; self.mood = mood; self._eye = eye
        for i, b in enumerate(self.brows): b.location.z = .33 + h; b.rotation_euler.y = math.radians(tilt) * (1 if i == 0 else -1)
        self._mouth(m)
        for e in self.eyes: e.scale = (1 if eye > .5 else 1.15, 1, eye)
        return self
    def _mouth(self, m):
        for k, os in self.mouths.items():
            for o in os: o.hide_render = k != m
    def talk(self, level):
        "0..1 loudness; the renderer does this by itself for spoken lines"
        if level > .5: self._mouth("open")
        elif level > .16: self._mouth("talk")
        return self
    def blink(self): [setattr(e, "scale", (1.15, 1, .1)) for e in self.eyes]; return self
    def look(self, turn=0, tilt=0, roll=0):
        "head: turn + = toward screen right, tilt + = up"
        self.head.rotation_euler = (math.radians(-tilt), math.radians(roll), math.radians(turn)); return self
    def eyes_to(self, x=0, z=0):
        "slide pupils, about -1..1"
        for i, e in enumerate(self.eyes): e.location.x = (-.27 if i == 0 else .27) + .06 * x; e.location.z = .09 + .05 * z
        return self
    def arm(self, side, lift=0, out=0, wrist=0):
        """side = "L", "R" (the person's own) or "LR". lift: 0 hangs, 90 straight ahead, 180 up. out: sideways spread. wrist: twist"""
        for s in side:
            self.arms[s].rotation_euler = Euler((math.radians(-lift), math.radians((-1 if s == "L" else 1) * out), 0), "YXZ")
            self.wrists[s].rotation_euler.z = math.radians(wrist)
        return self
    def leg(self, side, swing=0):
        "swing + = forward"
        for s in side: self.legs[s].rotation_euler.x = math.radians(-swing)
        return self
    def lean(self, fwd=0, side=0): self.body.rotation_euler = (math.radians(fwd), math.radians(side), 0); return self
    def sit(self): self.leg("LR", 90); self.body.location.z = -LEG + .42; return self
    def lie(self, back=True): self.body.rotation_euler.x = math.radians(-90 if back else 90); self.body.location.z = .5; return self
    def jump(self, t, start, height=1.6, dur=.55):
        p = (t - start) / dur
        if 0 < p < 1: self.body.location.z += height * 4 * p * (1 - p); self.arm("LR", 125 * math.sin(math.pi * p), 15); self.leg("L", 18); self.leg("R", -12)
        return self
    def walk(self, t, start, dur, a, b, steps=None, turn_to=None):
        "stiff toy walk from a to b (x,y); faces where it goes; stands still before and after"
        p = clamp((t - start) / dur); d = Vector((b[0] - a[0], b[1] - a[1])); x, y = lerp(a, b, p); f = math.degrees(math.atan2(d.x, -d.y))
        moving = 0 < p < 1; n = steps or max(2, round(d.length / 1.5))
        if moving:
            s = math.sin(math.pi * n * p); self.leg("L", 30 * s); self.leg("R", -30 * s); self.arm("L", -26 * s); self.arm("R", 26 * s)
            self.body.location.z = .1 * abs(math.cos(math.pi * n * p)); self.body.rotation_euler.y = math.radians(3.5 * s)
        return self.at(x, y, face=f if p < 1 or turn_to is None else turn_to)
    def wave(self, t, side="R"): return self.arm(side, 140, 26 + 16 * math.sin(t * 13))
    def shake(self, t, amt=2.5): "tremble"; self.body.rotation_euler.y += math.radians(amt * math.sin(t * 60)); return self
    def reach(self, side, point):
        "aim the arm so the clip hand goes to a world point (or as near as a stiff arm gets). Use for high fives, buttons, holding hands"
        bpy.context.view_layer.update(); s = side; g0 = self.arms[s].matrix_world.inverted() @ self.grips[s].matrix_world.translation
        L = self.torso.matrix_world.inverted() @ Vector(point) - self.arms[s].location; best = None; c = (90, 0); step = 24
        while step > .4:
            for i in range(-4, 5):
                for j in range(-3, 4):
                    a, o = c[0] + i * step, c[1] + j * step
                    if not (-60 <= a <= 200 and -45 <= o <= 100): continue
                    e = (Euler((math.radians(-a), math.radians((-1 if s == "L" else 1) * o), 0), "YXZ").to_matrix() @ g0 - L).length
                    if best is None or e < best[0]: best = (e, a, o)
            c = best[1:]; step *= .5
        return self.arm(s, *c)
    def fall_apart(self, t, start, power=4):
        "head, arms and legs pop off and drop (harmless toy comedy). Play it backwards by passing a decreasing time"
        q = t - start
        if q <= 0: return self
        self.feel("shocked"); fl = {}
        for i, o in enumerate([self.head, self.arms["L"], self.arms["R"], self.legs["L"], self.legs["R"], self.torso]):
            a = [-1.6, 0, math.pi, .5, 2.6, 1.6][i] + (rnd(self.name, i) - .5); v = power * (.3 + .3 * rnd(self.name, "v", i)); up = power * (1.3 if i == 0 else .5)
            base = o.location.z + (LEG + HIP if i < 3 else 0); rest = [.1, .35, .35, .9, .9, .1][i]; tf = (up + math.sqrt(up * up + 40 * max(base - rest, .01))) / 20; T = min(q, tf); k = T / tf
            dz = max(up * T - 10 * T * T, rest - base); o.location.z += dz; o.location.x += v * T * math.cos(a); o.location.y += v * T * math.sin(a)
            if i == 0: o.rotation_euler = (0, 0, 2 * math.pi * k)
            elif i < 5: o.rotation_euler = (math.pi / 2 * k, 0, 3 * rnd(i) * k)
        l = self.torso.location      # head and arms hang on the torso: undo its own drop for them
        dx, dy, dz = l.x, l.y, l.z - LEG - HIP
        for o in (self.head, *self.arms.values()): o.location.x -= dx; o.location.y -= dy; o.location.z -= dz
        return self
    def fly(self, t, height=4): "hero hover with a slow bob"; self.body.location.z += height + .25 * math.sin(t * 2.4); self.leg("L", -14).leg("R", 10); self.flap(t, 26); return self
    def flap(self, t, base=12, amt=6):
        if self.cape: self.cape.rotation_euler.x = math.radians(base + amt * math.sin(t * 5))
        return self
    def grip(self, side="R"): "world position of the clip hand"; bpy.context.view_layer.update(); return self.grips[side].matrix_world.translation.copy()
    def hold(self, build, side="R", tilt=0, turn=0, shift=(0, 0, 0)):
        "snap a Build into the clip; its local origin sits in the hand and its up-axis runs through the ring. Call after posing the arm"
        bpy.context.view_layer.update(); s = build.root.scale.copy()
        build.root.matrix_world = self.grips[side].matrix_world @ Matrix.Rotation(math.radians(90 + tilt), 4, "X") @ Matrix.Rotation(math.radians(turn), 4, "Z") @ Matrix.Translation(shift)
        build.root.scale = s; return self
PEOPLE = []
def _sheet(bm):
    "wavy cape hanging from the origin"
    n, m = 14, 8; g = [[[bm.verts.new(((i / n - .5) * lerp(1.5, 2.5, j / m), .1 * math.sin(i / n * math.pi * 5) * (j / m) + .3 * (j / m) + k, -2.7 * j / m)) for j in range(m + 1)] for i in range(n + 1)] for k in (0, .07)]
    for i in range(n):
        for j in range(m):
            for a in g: bm.faces.new((a[i][j], a[i + 1][j], a[i + 1][j + 1], a[i][j + 1]))
    for j in range(m):
        for i in (0, n): bm.faces.new((g[0][i][j], g[0][i][j + 1], g[1][i][j + 1], g[1][i][j]))
    for i in range(n):
        for j in (0, m): bm.faces.new((g[0][i][j], g[0][i + 1][j], g[1][i + 1][j], g[1][i][j]))
def cast(names, looks=None, tag=False, **common):
    """one person per name, all different and the same every time -> dict name: Person.
    looks = {"Name": dict(hair=..., shirt=...)} overrides the automatic look; use what the person really looks like"""
    H, C, S, P = ["short", "spiky", "curly", "short", "long", "bun"], ["black", "brown", "darkgrey", "black"], ["red", "teal", "purple", "orange", "blue", "lime", "pink", "yellow", "white", "magenta", "sky", "green"], ["navy", "darkgrey", "blue", "brown", "black", "grey"]
    out = {}
    for i, n in enumerate(names):
        sh = S[i % len(S)]; k = dict(hair=H[i % 6], hair_color=C[int(rnd(n, 1) * 4)], shirt=sh, pants=P[(i * 5 + i // 6) % 6], skin=["skin2", "skin3", "skin1", "skin3", "skin4"][i % 5], print="name", print_color="black" if sh in ("white", "yellow", "lime", "pink", "sky", "orange") else "white", tag=tag)
        k.update(common); k.update((looks or {}).get(n, {})); out[n] = Person(n, **k)
    return out
def rows(people, per=5, gap=2.6, depth=2.8, at=(0, 0), step=0, face=0):
    "stand a group in rows, front row first; call in act (or once in the scene). step = how much higher each row stands (1.6 shows every face; build the steps with risers())"
    P = list(people.values()) if isinstance(people, dict) else list(people)
    for i, p in enumerate(P):
        r = i // per; n = min(per, len(P) - r * per); x = (i % per - (n - 1) / 2) * gap
        p.at(at[0] + x, at[1] + r * depth, r * step, face)

# ------------------------------------------------------------------ camera and light
class Camera:
    def __init__(self):
        d = bpy.data.cameras.new("cam"); self.o = _obj(d); bpy.context.scene.camera = self.o; d.clip_end = 400; d.sensor_fit = "VERTICAL"; d.sensor_height = 24
    def shot(self, pos, look, fov=36, blur=.12, focus=None, roll=0):
        "pos and look in world units, fov = vertical degrees, blur = lens radius (0 sharp, .12 toy look, .3 macro), focus = point to keep sharp"
        pos, look = Vector(pos), Vector(look); self.pos, self.target = pos, look; d = self.o.data
        self.o.location = pos; self.o.rotation_euler = ((look - pos).to_track_quat("-Z", "Y") @ Euler((0, 0, math.radians(roll))).to_quaternion()).to_euler()
        d.lens = 12 / math.tan(math.radians(fov / 2)); d.dof.use_dof = blur > 0
        d.dof.focus_distance = max(.1, (Vector(focus or look) - pos).length); d.dof.aperture_fstop = d.lens / 1000 / (2 * max(blur, 1e-4)); return self
    def move(self, p, a, b, **k):
        "glide between two (pos, look, fov) setups; p = 0..1"
        p = ease(p); return self.shot(lerp(a[0], b[0], p), lerp(a[1], b[1], p), lerp(a[2], b[2], p), **k)
    def shake(self, t, start, dur=.5, amt=.25):
        s = (t - start) / dur
        if 0 <= s < 1:
            for i in range(3): self.o.location[i] += amt * (1 - s) ** 2 * (rnd("sh", i, round(t * 12)) * 2 - 1)
        return self

MOODS = dict(  # sky low, sky high, ambient, key colour, key power, key position, size, fill colour, fill power
    day=("#9ad6f7", "#1f7fd6", .85, "#fff3df", 1.45, (9, -15, 14), 5, "#bcd8ff", .25), studio=("#e9e6df", "#cfd3d8", .7, "#fff6ea", 1.0, (8, -12, 15), 8, "#dbe6ff", .35),
    sunset=("#ffb877", "#7a6cc0", .95, "#ffae66", 1.7, (12, -14, 9), 4, "#a99bff", .7), night=("#2a4484", "#0b1230", 1.5, "#b4ccff", 1.5, (-8, -15, 11), 4, "#5a78e0", .8),
    spooky=("#35604f", "#0f201c", 1.5, "#c8ffd6", 1.5, (-8, -14, 10), 4, "#9a6df0", .9), indoor=("#d8cbb8", "#a79b8c", .5, "#ffe2b8", .9, (6, -11, 13), 6, "#cfe0ff", .3),
    space=("#0a0d1f", "#03040a", .6, "#ffffff", 1.3, (13, -10, 10), 1.5, "#4466ff", .3))
def light(mood="day", power=1, center=(0, 0, 0), warm_spot=None):
    "call once per scene. warm_spot=(x,y,z) adds a small practical light (lamp, fire)"
    lo, hi, amb, kc, kp, pos, size, fc, fp = MOODS[mood]
    w = bpy.data.worlds.new("w"); bpy.context.scene.world = w; w.use_nodes = True; nt = w.node_tree; bg = nt.nodes["Background"]; bg.inputs[1].default_value = amb * power
    tc = nt.nodes.new("ShaderNodeTexCoord"); sp = nt.nodes.new("ShaderNodeSeparateXYZ"); r = nt.nodes.new("ShaderNodeValToRGB")
    r.color_ramp.elements[0].color = (*rgb(lo), 1); r.color_ramp.elements[1].color = (*rgb(hi), 1); r.color_ramp.elements[1].position = .55
    nt.links.new(tc.outputs["Generated"], sp.inputs[0]); nt.links.new(sp.outputs[2], r.inputs[0]); nt.links.new(r.outputs[0], bg.inputs[0])
    def area(p, c, e, s):
        l = bpy.data.lights.new("l", "AREA"); l.color = rgb(c); l.size = s; l.energy = e; o = _obj(l, None, Vector(p) + Vector(center)); o.rotation_euler = (-Vector(p)).to_track_quat("-Z", "Y").to_euler(); return o
    d2 = Vector(pos).length_squared
    LIGHTS[:] = [area(pos, kc, 15 * d2 * kp * power, size), area((-pos[0], pos[1] * .8, 8), fc, 12 * 260 * fp * power, 10), area((-pos[0] * .7, 13, 12), "#ffffff", 9 * 300 * .4 * kp * power, 6)]
    if warm_spot: point(warm_spot)
def point(at, color="#ffb45e", power=260, size=.4):
    l = bpy.data.lights.new("p", "POINT"); l.color = rgb(color); l.energy = power; l.shadow_soft_size = size; return _obj(l, None, at)
LIGHTS = []

# ------------------------------------------------------------------ ready-made models (all return a Build)
def ground(w=48, d=48, color="green", at=(0, 0)):
    b = Build((at[0], at[1], -PLATE)); b.brick(-w / 2, -d / 2, 0, w, d, 1, color); return b
def road(length=48, width=8, at=(0, 0), along="x"):
    b = Build((at[0], at[1], 0), 0 if along == "x" else 90)
    for i in range(int(length // 8)):
        x = -length / 2 + i * 8; b.tile(x, -width / 2, 0, 8, width, "darkgrey"); b.tile(x + 2, -.25, 1, 4, .5, "white", h=.08)
    return b
def tree(at=(0, 0, 0), h=4, color="green", rot=0):
    b = Build(at, rot)
    for i in range(h): b.round(-.5, -.5, i * 3, 1, 3, "brown")
    z = h * 3
    for s, hh in ((6, 2), (6, 3), (4, 3), (2, 3)):
        b.brick(-s / 2, -s / 2, z, s, s, hh, color); z += hh
    b.brick(-2, -4, h * 3, 4, 8, 3, color); return b
def pine(at=(0, 0, 0), color="darkgreen", tiers=4):
    b = Build(at); b.round(-.5, -.5, 0, 1, 3, "brown")
    for i in range(tiers): s = (tiers - i) + 1; b.round(-s / 2, -s / 2, 3 + i * 3, s, 3, color, top=.55, studs=False)
    b.round(-.5, -.5, 3 + tiers * 3, 1, 3, color, top=.15); return b
def flower(at=(0, 0, 0), color="pink"):
    b = Build(at); b.round(-.5, -.5, 0, 1, 2.4, "lime", studs=False, top=.35)
    for dx, dy in ((.42, 0), (-.42, 0), (0, .42), (0, -.42)): b.round(-.5 + dx, -.5 + dy, 2.4, 1, .6, color)
    b.round(-.5, -.5, 2.9, 1, .7, "yellow"); return b
def house(at=(0, 0, 0), w=10, d=8, rows=5, color="red", roof="navy", trim="white", door="orange", rot=0, accent=None):
    "front (door side) faces -Y; origin = centre of the footprint"
    b = Build(at, rot); x, y = -w / 2, -d / 2; dx = 2; wx = w - 4
    b.wall(x, y, 0, w, rows, color, holes=[(dx, 0, 2, 4), (wx, 1, 2, 2)], accent=accent); b.wall(x, y + d - 1, 0, w, rows, color, accent=accent)
    b.wall(x, y + 1, 0, d - 2, rows, color, "y", accent=accent); b.wall(x + w - 1, y + 1, 0, d - 2, rows, color, "y", accent=accent)
    b.brick(x + dx, y + .3, 0, 2, .5, 12, door, studs=False); b.ball(x + dx + 1.1, y - .32, 5, .14, "gold", "metal")
    b.brick(x + wx, y + .4, 3, 2, .3, 6, "glass", studs=False); b.tile(x + wx - .15, y - .15, 2.6, 2.3, .6, trim, h=.5); b.tile(x + wx + .92, y + .2, 3, .16, .3, trim, h=6)
    z = rows * 3; b.brick(x - 1, y - 1, z, w + 2, d + 2, 1, trim); z += 1; i = 0
    while d + 2 - 2 * i > 2:
        for s in range(-1, w + 1, 2):
            b.slope(x + s, y - 1 + i, z, 2, 2, 3, roof, "front"); b.slope(x + s, y + d - 1 - i, z, 2, 2, 3, roof, "back")
        if d + 2 - 2 * i > 4: b.brick(x, y + 1 + i, z, w, d - 2 - 2 * i, 3, color, studs=False)
        z += 3; i += 1
    for s in range(-1, w + 1, 2): b.brick(x + s, y - 1 + i, z, 2, 2, 1, roof)
    b.brick(x + w - 3, y + d / 2, z - 3, 1, 1, 7, "darkgrey"); return b
def car(at=(0, 0, 0), color="red", rot=0):
    "drives toward +X when rot=0; about 8 long"
    b = Build(at, rot); b.brick(-4, -2, 1.2, 8, 4, 1, "darkgrey"); b.brick(-4, -2, 2.2, 8, 4, 3, color)
    b.brick(-3, -1.8, 5.2, 4.4, 3.6, 3, "glass", studs=False); b.brick(-3, -2, 8.2, 4, 4, 1, color)
    for y in (-1.6, .6): b.round(3.55, y, 3, 1, .9, "yellow", kind="glow", studs=False)
    for x in (-2.6, 2.4):
        for y in (-2.25, 2.25):
            b._add(_cached("tyre", lambda: _finish(_lb([(0, -.35), (.55, -.35), (.95, -.3), (.95, .3), (.55, .35), (0, .35)]), "tyre", material("black", "rubber"))), x - .5, y - .5, 2.4, 1, 1, (90, 0, 0))
            b._add(_cached("hub", lambda: _finish(_lb([(0, -.4), (.42, -.4), (.42, .4), (0, .4)]), "hub", material("lightgrey"))), x - .5, y - .5, 2.4, 1, 1, (90, 0, 0))
    return b
def _lb(prof): bm = bmesh.new(); _lathe(bm, prof, 28); return bm
def dog(at=(0, 0, 0), color="tan", rot=0):
    "faces -Y"
    b = Build(at, rot)
    for x in (-.8, .1):
        for y in (-1.1, .6): b.brick(x, y, 0, .7, .7, 2, "white", studs=False)
    b.brick(-1, -1.4, 2, 2, 3, 3, color); b.brick(-1, -2.4, 4, 2, 2, 3, color, studs=False); b.brick(-.5, -2.9, 4, 1, .6, 1.4, "white", studs=False); b.ball(-.5, -3.42, 4.7, .16, "black")
    for x in (-1.1, .6): b.brick(x, -1.4, 6.4, .5, .5, 1.5, "brown", studs=False)
    for x in (-.45, .45): b.ball(x - .5, -2.9, 5.6, .11, "black")
    b.round(-.5, 1.3, 4.5, 1, 3, color, top=.4); return b
def cloud(at=(0, 10, 14), scale=1):
    b = Build(at, scale=scale); b.brick(-4, -1, 0, 8, 2, 3, "white"); b.brick(-2, -1, 3, 5, 2, 3, "white"); b.brick(-6, -1, 0, 2, 2, 1, "white"); b.brick(4, -1, 0, 2, 2, 1, "white"); return b
def lamp(at=(0, 0, 0), h=5, lit=True):
    b = Build(at); b.round(-1, -1, 0, 2, 1, "black")
    for i in range(h): b.round(-.5, -.5, 1 + i * 3, 1, 3, "black", studs=False, top=.999)
    b.round(-1, -1, 1 + h * 3, 2, 1, "black"); b.round(-.5, -.5, 2 + h * 3, 1, 3, "yellow", kind="glow" if lit else "plastic"); b.round(-1, -1, 5 + h * 3, 2, 1, "black")
    if lit: point((at[0], at[1] - 1.4, at[2] + (3.5 + h * 3) * PLATE), power=320)
    return b
def sign(text, at=(0, 0, 0), w=6, color="blue", ink="white", rot=0, post=4):
    b = Build(at, rot); [b.round(-.5, -.5, i * 3, 1, 3, "grey") for i in range(post)]
    b.brick(-w / 2, -.5, post * 3, w, 1, 5, color); b.text(text, 0, -.52, post * 3 + 2.4, min(1.5, 1.7 * w / max(len(text), 1)), ink); return b
def table(at=(0, 0, 0), w=6, d=4, color="tan", h=5):
    b = Build(at); [b.round(x, y, 0, 1, h, "brown", studs=False, top=.999) for x in (-w / 2, w / 2 - 1) for y in (-d / 2, d / 2 - 1)]; b.tile(-w / 2, -d / 2, h, w, d, color); return b
def fence(at=(0, 0, 0), length=8, color="white", rot=0):
    b = Build(at, rot); [b.brick(-length / 2 + i, -.25, 0, .6, .5, 4, color, studs=False) for i in range(0, length)]; [b.brick(-length / 2, -.1, z, length, .3, .7, color, studs=False) for z in (1, 2.8)]; return b
def cloudbank(n=4, y=22, z=11, spread=36, key=0):
    return [cloud((spread * (i / max(n - 1, 1) - .5), y + 4 * rnd(key, i), z + 6 * rnd(key, "z", i)), .7 + .5 * rnd(key, "s", i)) for i in range(n)]
# hand props: origin is where the hand grips, up-axis = the bar in the clip
def _bar(b, color, z0=-.6, z1=.6, r=.17, kind="plastic"):
    bm = bmesh.new(); _lathe(bm, [(0, z0), (r, z0), (r, z1), (0, z1)], 18); o = _obj(_finish(bm, "bar", material(color, kind)), b.root); b.parts.append(o); return b
def mug(color="white"): b = Build(); _bar(b, color, -.35, .35, .15); b._add(_finish(_lb([(0, -.4), (.42, -.4), (.45, .45), (.37, .45), (.35, .2), (0, .2)]), "mug", material(color)), -.5, -1.05, 0, 1, 1); return b
def sword(color="lightgrey"): b = _bar(Build(), "brown", -.4, .3); b.brick(-.5, -.15, .8, 1, .3, .4, "gold", studs=False); b.brick(-.16, -.05, 1.2, .32, .1, 6, color, studs=False, kind="metal"); return b
def hammer(): b = _bar(Build(), "brown", -.6, 1.5, .13); b.brick(-.75, -.3, 3.7, 1.5, .6, 1.6, "grey", studs=False); return b
def wand(color="yellow"): b = _bar(Build(), "black", -.4, 1.5, .1); b.ball(-.5, -.5, 3.6, .22, color, "glow"); return b
def flag(color="red", text=""):
    b = _bar(Build(), "grey", -.6, 3.4, .1); b.brick(0, -.06, 5, 2.4, .12, 3.4, color, studs=False)
    if text: b.text(text, 1.2, -.08, 6.7, 1.1)
    return b
def held_brick(color="red", w=2, d=1): b = _bar(Build(), color, -.2, .5, .15); b.brick(-w / 2, -d / 2, 1.2, w, d, 3, color); return b
# --- big-battle and sci-fi pieces
def tower(at=(0, 0, 0), w=6, d=6, floors=8, color="grey", glass="sky", lit=False):
    "skyscraper; build_in / shatter work on it"
    b = Build(at)
    for f in range(floors):
        b.brick(-w / 2, -d / 2, f * 4, w, d, 3, glass, studs=False, kind="glow" if lit and rnd(at, f) > .55 else "plastic"); b.brick(-w / 2 - .1, -d / 2 - .1, f * 4 + 3, w + .2, d + .2, 1, color, studs=False)
        for i in range(0, w + 1, 2): b.brick(-w / 2 + i - .2, -d / 2 - .12, f * 4, .4, .2, 3, color, studs=False)
    b.brick(-w / 2 + 1, -d / 2 + 1, floors * 4, w - 2, d - 2, 2, color); b.round(-.5, -.5, floors * 4 + 2, 1, 6, "red", top=.2); return b
def skyline(n=7, y=20, spread=54, key=0, lit=False):
    cs = ["grey", "tan", "darkgrey", "teal", "lightgrey", "navy", "sand"]
    return [tower((round(spread * (i / (n - 1) - .5)), y + round(6 * rnd(key, i)), 0), 6, 6, 5 + int(8 * rnd(key, "h", i)), cs[i % 7], ["sky", "navy", "blue"][i % 3], lit) for i in range(n)]
def throne(at=(0, 0, 0), color="darkgrey", glow="purple"):
    "seat top is 2.0 high: sit someone with p.at(x, y - .3, z + 1.55).sit()"
    b = Build(at); b.brick(-4, -3, 0, 8, 7, 1, color); b.brick(-3, -2, 1, 6, 6, 1, color); b.brick(-1.5, -1, 2, 3, 3, 3, color, studs=False); b.brick(-2.5, -1, 2, 1, 3, 5, color); b.brick(1.5, -1, 2, 1, 3, 5, color); b.brick(-2, 2, 2, 4, 1, 15, color)
    for i, x in enumerate((-3, -2, 1, 2)): b.round(x, 2, 2, 1, 14 + 6 * (i in (1, 2)), color, top=.25)
    for z in (9, 12, 15): b.tile(-.5, 1.9, z, 1, .2, glow, h=1.4, kind="glow")
    return b
def portal(at=(0, 0, 0), r=4, color="orange", n=26):
    "upright ring of glowing bricks facing the camera. In act: S.gate.spin(t, open=0..1)"
    b = Build((at[0], at[1], at[2])); q = []
    for i in range(n * 2): q.append(b.brick(0, 0, 0, 1, .6, 1.6 if i % 2 else 1, color if i % 3 else "yellow", studs=False, kind="glow"))
    disc = b._add(_finish(_poly(_ellipse(r * .97, r * .97, n=48), .05), "disc", material(COLORS["navy"], "glow")), 0, .3, 0, 0, 0)
    def spin(t, open=1.):
        for i, o in enumerate(q):
            a = 2 * math.pi * i / len(q) + t * (1.6 if i % 2 else 1.1); k = r * open * (1 + .08 * math.sin(i * 7 + t * 9)); o.location = (k * math.cos(a), .2 * (i % 3), k * math.sin(a) + r + .4); o.rotation_euler = (0, -a, 0); o.hide_render = open < .02
        disc.location = (0, .4, r + .4); disc.scale = (max(open, .001),) * 3; disc.hide_render = open < .02
    b.spin = spin; return b
def beam(color="sky", n=26):
    "energy beam of glowing studs. S.zap = beam(); in act: S.zap(t, start, end, a, b) with a, b world points (p.grip('R'))"
    b = Build(); [b.ball(-.5, -.5, 0, .3, color if i % 3 else "white", "glow") for i in range(n)]; b.show(False)
    def go(t, start, end, a, c):
        on = start <= t < end; b.show(on)
        if on:
            a, c = Vector(a), Vector(c); grow = clamp((t - start) / .2)
            for i, o in enumerate(b.parts): k = ((i / n + t * 1.7) % 1) * grow; o.location = a.lerp(c, k) + Vector([(rnd(i, x, round(t * 12)) - .5) * .28 for x in range(3)]) - Vector((0, 0, .3)); s = .6 + .8 * rnd(i, round(t * 12)); o.scale = (s, s, s)
    return go
def robot(at=(0, 0, 0), color="grey", glow="red", rot=0):
    "simple minion / drone, 4 tall, faces -Y"
    b = Build(at, rot); [b.brick(x, -.5, 0, .8, 1, 3, "black", studs=False) for x in (-1, .2)]; b.brick(-1, -1, 3, 2, 2, 3, color); b.brick(-.5, -.5, 6, 1, 1, 1, "black", studs=False); b.brick(-1, -1, 7, 2, 2, 2.4, color); b.tile(-.7, -1.08, 7.7, 1.4, .2, glow, h=.9, kind="glow")
    for x in (-1.6, 1.05): b.brick(x, -.4, 3, .5, .8, 3, "black", studs=False)
    return b
def coin(at=(0, 0, 0)): b = Build(at); b.round(-.5, -.5, 0, 1, .5, "gold", kind="metal", studs=False); return b

def risers(count, per=5, gap=2.6, depth=2.8, at=(0, 0), step=1.6, color="grey"):
    "class-photo steps that match rows() with the same numbers"
    b = Build((at[0], at[1], 0)); w = math.ceil(per * gap + 1)
    for r in range(1, math.ceil(count / per)):
        for z in range(round(r * step / PLATE)): b.brick(-w / 2, r * depth - depth / 2, z, w, depth, 1, color, studs=False)
    return b

# ------------------------------------------------------------------ movie description
class Shot:
    """id; scene = function returning a namespace; act(S, cam, t, T) poses everything at t seconds.
    lines = [("Name", "text")] ("NARR" = narrator) ; pre/gap/post = silence before/between/after, or dur = minimum length
    sfx = [(when, "name"[, volume])] ; when = seconds, "2:word" (line 2 at that word), "1:start", "1:end", or ("1:end", +0.2)"""
    def __init__(self, id, scene, act, lines=(), pre=.15, gap=.18, post=.3, dur=0, sfx=(), tags=True):
        self.id, self.scene, self.act, self.lines, self.pre, self.gap, self.post, self.dur, self.sfx = id, scene, act, list(lines), pre, gap, post, dur, list(sfx)
        self.tags = tags    # False hides floating name tags in this shot
def scene_ns(**k): return SimpleNamespace(**k)
