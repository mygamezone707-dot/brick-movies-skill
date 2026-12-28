# brickkit API

Contents: movie file, coordinates, Build, animation, Person, cast, camera, light, models, hand props, effects, sounds, voices

## Movie file
```python
from brickkit import *
TITLE = "My Movie"; SIZE = (1080, 1920)   # or (1920, 1080)
FPS = 12; MUSIC = "happy"                 # happy sneaky sad epic calm | "file.mp3" | None
# Shorts: HOOK = "Do NOT pull\nthe red brick" (big top text), HOOK_TIME = 2.2, LOOP = True (no fade at the end)
# optional: MUSIC_VOLUME = .5, EXPOSURE = .35, CAPTION_FONT = "..."
CAST = {"NARR": dict(voice="bm_george"), "Pip": dict(voice="am_puck", speed=1.1, pitch=1.1, caption="#ffd84a")}

def park():                               # a scene: build once, return what you want to move
    light("day"); ground(48, 48)
    return scene_ns(pip=Person("Pip", (0, 0, 0), shirt="teal"), home=house((0, 8, 0)))

def s_hello(S, cam, t, T):                # an act: pose everything for time t (seconds in the shot)
    S.pip.feel("grin").wave(t)
    cam.move(t / T.dur, ((0, -14, 4.5), (0, 0, 3.4), 40), ((0, -12, 4.3), (0, 0, 3.5), 40))

SHOTS = [Shot("hello", park, s_hello, [("Pip", "Hi! I am made of plastic.")], sfx=[("1:start", "pop")])]
```
- The person's `name` must match the CAST key: then the mouth moves by itself. Blinks are automatic too.
- **The scene is reset before every frame.** Compute from `t`; never add to last frame's value or store state.
- `Shot(id, scene, act, lines, pre=.15, gap=.18, post=.3, dur=0, sfx=[], tags=True)`. No lines: set `dur`.
- `T.dur`, `T.start(i)`, `T.end(i)`, `T.word(i, "word")`: lines count from 1. Word times are estimates, good to about 0.15 s.
- sfx time: seconds, `"1:word"`, `"1:start"`, `"2:end"`, or `("2:end", .15)` for an offset. Optional third value is volume.
- Shots that share a scene function should follow each other; changing scene rebuilds the set.

## Coordinates
1 unit = 1 stud. X right, Y away from the camera, Z up. Person about 4.9 tall. The camera usually sits at negative Y. Top of the ground is z = 0; studs reach .2, so floor tiles need `h=.7` or more.

## Build (a group of bricks)
`b = Build(at=(x,y,z), rot=0, scale=1)`. Inside it, x,y is the front-left corner in studs and **z is in plates** (brick = 3 plates = 1.2 units).
- `brick(x,y,z, w,d,h, color, studs=True, kind="plastic", rot=(0,0,0))`, `tile(x,y,z, w,d, color, h=1)`, `slope(x,y,z, w,d,h, color, face="front")`
- `round(x,y,z, size,h,color, top=1)` (top < 1 is a cone), `ball(x,y,z, r, color)`
- `wall(x,y,z, length, rows, color, along="x", holes=[(start,row,width,rows)], accent=None)`
- `text("HI", x,y,z, size, color)`: flat letters facing the camera
- kinds: plastic rubber metal glass glow print. Colours: red darkred orange yellow lime green darkgreen teal sky blue navy purple pink magenta white lightgrey grey darkgrey black brown tan sand gold skin1..skin5 toy glass water, or "#rrggbb"

Animation (in act): `place(at, rot, scale, tilt=(pitch, roll))`, `show(True/False)`,
`build_in(t, start, dur, drop=5, order="up"|"random"|"left")`, `shatter(t, start, power, floor=0, spread=0)` (2 = collapses, 10 = explodes; lands on z = `floor`). For a rebuild, call `shatter` with a decreasing time: `b.shatter(2 - t, 0, 6)`.

## Person
`Person(name, at, face, skin, shirt, pants, hands=None, shoes=None, hair, hair_color, hat, hat_color, print, print_color, scale, glasses, beard, cape, mask, eyes, tag)`
- hair: none short spiky long bun curly. hat: cap beanie helmet crown tophat chef horns hood (don't combine big hair and a hat)
- print: plain stripes buttons star heart jacket overalls tie armor number name
- cape/mask = colour, eyes = glow colour (robots, villains; also colours the armor light). `tag=True` floats the name above the head.

Every call is absolute for this frame and can be chained:
- `at(x, y, z, face)`: face 0 = to camera, 90 = screen right, -90 = screen left, 180 = away
- `feel(mood)`: happy calm grin sad angry scared shocked sly sleepy unsure laugh proud
- `arm("L"|"R"|"LR", lift, out, wrist)`: lift 0 down, 90 forward, 180 up. L is the person's own left = **screen right** when facing the camera
- `reach("L", (x,y,z))`: point the clip at a world point. Arms are stiff and about 1.7 long, so place people close enough
- `hold(build, "R", tilt, turn)`: call after posing the arm. `grip("R")`: hand position in the world
- `leg(side, swing)`, `lean(fwd, side)`, `look(turn, tilt, roll)`, `eyes_to(x, z)`, `sit()`, `lie(back=True)`, `hide()`
- `walk(t, start, dur, (x,y), (x,y), turn_to=0)`, `wave(t, side)`, `jump(t, start, height)`, `shake(t)`, `fly(t, height)`, `flap(t)`, `fall_apart(t, start, power)`
- Call `at`/`walk` first, then body, then arms, then `reach`/`hold`.

## Whole team
`people = cast(["Ana", "Leo", ...], looks={"Ana": dict(hair="long", shirt="pink")}, tag=False)` returns a dict name: Person, names on shirts, all different. Automatic looks are placeholders: fill `looks` with what people really look like.
`rows(people, per=7, gap=2.6, depth=2.8, at=(0,0), step=1.6)` in act, with `risers(len(people), 7, 2.6, 2.8, (0,0))` in the scene for class-photo steps.
More than about 12 people in one scene slows building and drawing. Make separate scenes for small groups.

## Camera and light
`cam.shot(pos, look, fov=36, blur=.12, focus=None, roll=0)`, `cam.move(p, (pos,look,fov), (pos,look,fov), **same)`, `cam.shake(t, start, dur, amt)`.
`light(mood, power=1, center=(0,0,0))`: day studio sunset night spooky indoor space. `point((x,y,z), color, power)` adds a lamp.

## Models (each returns a Build; `at` is the bottom centre)
ground road tree pine flower house car dog cloud cloudbank lamp sign table fence tower skyline throne portal robot coin. Check the arguments with `grep -n "^def " scripts/brickkit.py`.
- `portal(at, r, color)`: in act `S.gate.spin(t, open=0..1)`
- `throne(at)`: sit someone with `p.at(x, y - .3, z + 1.55).sit()`
- Anything else: build it from bricks in a function that returns a Build. 20 to 60 parts is plenty; big simple shapes and two or three colours read best.

## Hand props
hammer() sword() mug() wand() flag(color, text) held_brick(). Make your own with `b = Build(); _bar(b, "brown")` (import it by name: `from brickkit import _bar`), origin at the grip, Z along the bar.

## Effects
- `S.dust = make_puff(["white","tan"], 26, size=1, kind="plastic")`, in act `S.dust(t, start, (x,y,z), power=5, dur=.8)`. Size .3 in close-ups. kind="glow" for sparks.
- `S.zap = beam("sky")`, in act `S.zap(t, start, end, a, b)`
- helpers: `ramp(t, start, dur, fn)`, `ease back bounce lerp clamp rnd(key...)`

## Sounds
click snap step steps build crash pour thud pop whoosh ding boing sad squeak magic engine boom riser zap

## Voices
US women: af_heart af_bella af_nicole af_sarah af_sky af_nova af_jessica af_river af_kore af_aoede af_alloy. US men: am_puck am_michael am_fenrir am_adam am_echo am_eric am_liam am_onyx am_santa.
UK women: bf_emma bf_isabella bf_alice bf_lily. UK men: bm_george bm_fable bm_daniel bm_lewis.
Kid-like: af_sky or am_puck with pitch 1.12 to 1.18. Deep villain: am_onyx with pitch .88, speed .92.
