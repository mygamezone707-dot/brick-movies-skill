"""Example Short: vertical, about 12 seconds, and the last line leads back into the first one, so it loops."""
from brickkit import *
TITLE = "Never Pull The Red Brick"
SIZE, FPS, MUSIC = (1080, 1920), 12, "sneaky"
HOOK, HOOK_TIME, LOOP = "Do NOT pull\nthe red brick", 1.9, True
CAST = {"NARR": dict(voice="bm_george", speed=1.12),
        "Pip": dict(voice="am_puck", speed=1.15, pitch=1.12, caption="#ffd84a"),
        "Nova": dict(voice="af_heart", speed=1.12, pitch=1.06, caption="#7fe3ff")}
RED = (1.5, -.75, 3.0)                          # where the red brick sits, just in front of the wall

def yard():
    light("day"); ground(44, 44); cloudbank(3); tree((-10, 8, 0)); pine((10, 9, 0))
    home = house((0, 4, 0), w=10, d=6, rows=5, color="teal", roof="navy", accent="sky", door="yellow")
    red = Build(); red.brick(-1, -.5, -1.5, 2, 1, 3, "red")
    pip = Person("Pip", (0, -3, 0), shirt="orange", pants="navy", hair="spiky", hair_color="brown", print="star", print_color="yellow")
    nova = Person("Nova", (9, -3, 0), skin="skin3", shirt="purple", pants="grey", hair="bun", hair_color="black", print="overalls")
    return scene_ns(home=home, red=red, pip=pip, nova=nova, dust=make_puff(["white", "teal", "red"], 28, size=.35))

def s_never(S, cam, t, T):                      # frame 1 already has the face, the red brick and the danger
    S.nova.hide(); S.red.place(RED); S.pip.at(-1.1, -3.2, face=38).feel("sly").eyes_to(1, 0)
    S.pip.look(20 * math.sin(t * 2.5), 0)
    cam.move(t / T.dur, ((.3, -18, 4.4), (.2, -2, 3.7), 42), ((.3, -16.2, 4.1), (.2, -2, 3.6), 42), focus=(-1, -3.4, 4))

def s_pull(S, cam, t, T):
    S.nova.hide(); go = T.word(1, "not"); p = ramp(t, go, .25, back)
    S.pip.at(-.6, -2.9, face=70).feel("grin").look(-38, 0)
    at = lerp(RED, (1.4, -3.5, 3.5), p); S.red.place(at, rot=20 * p); S.pip.reach("R", (at[0] - .9, at[1] - .5, at[2]))
    S.dust(t, go, (1.5, -1, 3), power=2.5, dur=.5)
    cam.move(t / T.dur, ((1.6, -17, 4.2), (.6, -2, 3.5), 40), ((1.4, -15.5, 4.0), (.7, -2, 3.5), 40), focus=(1.4, -2.4, 3.6)).shake(t, go, .3, .1)

def s_fall(S, cam, t, T):                       # house first, then the joke: Pip was built the same way
    S.nova.hide(); S.red.place((2.6, -4.6, .6), rot=20); S.home.shatter(t, .15, 5, spread=.3)
    S.pip.at(-.2, -4, face=8).feel("shocked" if t < T.start(1) else "unsure").look(0 if t > .9 else 60, 0)
    S.pip.fall_apart(t, T.end(1) + .2, 3)
    S.dust(t, T.end(1) + .2, (-.2, -4, 3), power=4, dur=.6)
    cam.move(t / T.dur, ((0, -20, 5), (0, -2, 3.6), 42), ((0, -18, 4.2), (0, -3, 2.8), 42), blur=.08).shake(t, .2, .6, .22).shake(t, T.end(1) + .2, .3, .1)

def s_fix(S, cam, t, T):                        # shatter and fall_apart run backwards = everything clicks together
    S.home.shatter(1.5 - 1.9 * t, 0, 5); S.pip.at(-1.9, -4, face=0).fall_apart(1.1 - 1.6 * t, 0, 3)
    S.nova.at(1.9, -4, face=-15).feel("proud").arm("LR", 125 * ramp(t, .3, .3, back), 20)
    S.red.place(RED if t > .8 else (2.6, -4.6, .6))
    if t > .72:
        S.pip.feel("shocked").look(180)         # the head went on the wrong way round
        if t > T.start(2): S.pip.arm("LR", 100 + 22 * math.sin(t * 14), 30)
    cam.move(t / T.dur, ((.3, -20, 4.6), (0, -3, 3.8), 42), ((0, -17.5, 4.4), (0, -3.5, 3.5), 42), blur=.08)

def s_again(S, cam, t, T):                      # her last words lead straight into the first line
    S.red.place(RED); S.pip.at(-2.6, -1.6, face=25).feel("scared").look(-3, 0).shake(t)
    S.nova.at(-.5, -2.9, face=62).feel("sly").look(-20, 0); up = ramp(t, T.word(1, "red"), .4)
    S.nova.reach("R", lerp((.7, -4, 2.2), (.75, -1.35, 3.0), up))
    cam.move(t / T.dur, ((.2, -20.5, 4.6), (-.4, -2, 3.6), 42), ((.3, -18.5, 4.4), (-.2, -2, 3.7), 42), focus=(0, -3, 3.8))

SHOTS = [
    Shot("never", yard, s_never, [("NARR", "Never pull the red brick.")], pre=.05, post=.1, sfx=[(0, "thud", .8)]),
    Shot("pull", yard, s_pull, [("Pip", "Why not?")], pre=.15, post=.7, sfx=[("1:not", "snap", 1.4)]),
    Shot("fall", yard, s_fall, [("Pip", "Oh. That's why.")], pre=1.3, post=1.1, sfx=[(.15, "crash", 1.3), (("1:end", .2), "pop"), (("1:end", .4), "pour", .7)]),
    Shot("fix", yard, s_fix, [("Nova", "There. All fixed!"), ("Pip", "My head is backwards!")], pre=.75, gap=.2, post=.4, sfx=[(0, "build", .9), (.7, "snap"), ("2:start", "boing", .6)]),
    Shot("again", yard, s_again, [("Nova", "Ooh. What does this red brick do?")], pre=.15, post=.15, sfx=[("1:red", "riser", .5)]),
]
