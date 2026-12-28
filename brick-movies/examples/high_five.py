"""Example movie: about 20 seconds, vertical. Two friends, one high five, clip hands."""
from brickkit import *
TITLE = "The High Five"
SIZE, FPS, MUSIC = (1080, 1920), 12, "happy"
CAST = {"NARR": dict(voice="bm_george", speed=1.05),
        "Pip": dict(voice="am_puck", speed=1.1, pitch=1.1, caption="#ffd84a"),
        "Nova": dict(voice="af_heart", speed=1.05, pitch=1.06, caption="#7fe3ff")}

def garden():
    light("day"); ground(64, 64, "green"); cloudbank(4)
    home = house((0, 7, 0), color="red", roof="navy", accent="orange")
    path = Build(); [path.tile(-3 + rnd(i) * .3, -6 + i * 2, 0, 2, 2, "tan", h=.7) for i in range(5)]
    tree((-9, 9, 0)); tree((10, 12, 0), 5, "lime"); pine((8.5, 5, 0)); pine((-13, 14, 0))
    for i in range(9): flower((-8 + 2 * i + (rnd(i) > .5), -1 + 3 * rnd("y", i) if abs(i - 4) > 2 else 2.4, 0), ["pink", "yellow", "white", "orange"][i % 4])
    pip = Person("Pip", (0, -3, 0), skin="toy", shirt="teal", pants="navy", hair="spiky", hair_color="brown", print="star", print_color="yellow")
    nova = Person("Nova", (9, -3, 0), skin="skin3", shirt="purple", pants="grey", hair="bun", hair_color="black", print="overalls")
    return scene_ns(home=home, pip=pip, nova=nova, hammer=hammer(), dust=make_puff(["white", "yellow", "sky"], 26, size=.3))

def s_build(S, cam, t, T):
    S.nova.at(30); S.home.build_in(t, 0, T.dur - 1.1)
    done = t > T.dur - 1.0
    S.pip.at(-1.6, -4, face=12 if done else 160).feel("proud" if done else "happy")
    if done: S.pip.arm("L", 60, 30).arm("R", 150, 14)
    else: S.pip.arm("R", 95 + 35 * math.sin(t * 16)).look(0, 14)
    S.pip.hold(S.hammer, "R")
    cam.move(t / T.dur, ((8, -30, 8), (0, 3, 5), 44), ((3.5, -25, 5.5), (0, 2, 4.6), 44), focus=(-1, 0, 3))

def s_ask(S, cam, t, T):
    S.hammer.show(False)
    S.nova.walk(t, 0, 1.0, (7, -3), (2.1, -3), turn_to=-40).feel("happy")
    S.pip.at(-1.7, -3, face=35).feel("grin")
    up = ramp(t, T.word(1, "high"), .3, back); S.pip.arm("L", 125 * up, 10)
    if t > T.end(1): S.nova.feel("grin").arm("R", 125 * ramp(t, T.end(1), .3, back), 10)
    cam.move(t / T.dur, ((.6, -20, 4.8), (.2, -3, 3.4), 42), ((.3, -17, 4.6), (.2, -3, 3.4), 42))

def clasp(S, p=1.):
    "both hands reach for one point in the middle"
    S.hammer.show(False); S.pip.at(-1.75, -3, face=80); S.nova.at(1.75, -3, face=-80); S.meet = m = (0, -3.5, 3.2)
    S.pip.reach("L", lerp((-1.1, -4.2, 3.0), (-.17, m[1], m[2]), p)); S.nova.reach("R", lerp((1.1, -4.2, 3.0), (.17, m[1], m[2]), p))

def s_click(S, cam, t, T):
    hit = T.word(1, "problem"); clasp(S, ramp(t, hit - .35, .35, lambda p: p * p))
    S.dust(t, hit, S.meet, power=2.6, dur=.5)
    cam.move(t / T.dur, ((1.4, -13, 4.6), (0, -3.6, 3.3), 30), ((.5, -10.5, 4.0), (0, -3.8, 3.35), 28), focus=S.meet).shake(t, hit, .3, .08)

def s_stuck(S, cam, t, T):
    pull = math.sin(t * 11) if t > .3 else 0
    S.pip.feel("shocked" if t < T.end(1) else "unsure").lean(-5 * pull).look(-40, 0); S.nova.feel("scared").lean(5 * pull).look(45, 0)
    if t > T.start(2): S.pip.look(-55, 4).lean(0); S.nova.lean(0).look(20, 6)
    fall = T.end(2) + .15; S.home.shatter(t, fall, 5, spread=.25)
    if t > fall + .2: S.pip.feel("shocked").look(-70); S.nova.feel("shocked").look(70)
    clasp(S)
    cam.move(t / T.dur, ((0, -18, 4.8), (0, -3, 3.6), 42), ((0, -21, 5.8), (0, -2, 4), 43), blur=.08).shake(t, fall, .7, .25)

SHOTS = [
    Shot("build", garden, s_build, [("NARR", "Pip just built the best house in Brick Town.")], post=.9, sfx=[(.1, "build", .8), (("1:end", .1), "ding", .5)]),
    Shot("ask", garden, s_ask, [("Pip", "Nova! High five!")], pre=.9, post=.6, sfx=[(0, "steps", .8), ("1:high", "whoosh", .5), ("1:end", "whoosh", .5)]),
    Shot("click", garden, s_click, [("NARR", "There is one small problem with clip hands.")], post=.2, sfx=[("1:problem", "snap", 1.4)]),
    Shot("stuck", garden, s_stuck, [("Nova", "Um... are we stuck?"), ("Pip", "We live like this now.")], pre=.7, gap=.35, post=2.1, sfx=[(.3, "squeak"), (.75, "squeak", .7), (("2:end", .15), "crash", 1.3)]),
]
