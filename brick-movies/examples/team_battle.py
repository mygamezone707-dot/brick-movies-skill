"""Example movie: about 20 seconds, widescreen. A team made from a list of names against an original villain."""
from brickkit import *
TITLE = "The Unbuilder"
SIZE, MUSIC = (1920, 1080), "epic"
NAMES = ["Ana", "Leo", "Mia", "Sam", "Zoe", "Max", "Ivy"]
CAST = {"NARR": dict(voice="bm_george"), "Unbuilder": dict(voice="am_onyx", pitch=.88, speed=.92, caption="#ff8adf"),
        "Leo": dict(voice="am_puck", pitch=1.1, caption="#ffd84a"), "Mia": dict(voice="af_heart", pitch=1.06, caption="#7fe3ff")}

def city():
    light("sunset"); ground(64, 48, "darkgrey"); skyline(6, 17)
    team = cast(NAMES, looks={"Leo": dict(hair="spiky", shirt="teal"), "Mia": dict(hair="long", shirt="purple")})
    boss = Person("Unbuilder", (0, 5, 0), shirt="black", pants="black", hands="black", hat="horns", hat_color="purple", cape="purple", mask="lightgrey", eyes="magenta", print="armor", print_color="darkgrey", scale=1.6)
    return scene_ns(team=team, boss=boss, gate=portal((0, 9, 0), 6, "magenta"), zap=beam("magenta"), shop=tower((-9, 5, 0), 6, 6, 5, "teal"), sparks=make_puff(["magenta", "white"], 30, kind="glow"))

def s_arrive(S, cam, t, T):
    for p in S.team.values(): p.hide()
    S.gate.spin(t, ramp(t, 0, .9, back)); p = ramp(t, .8, 1.2)
    S.boss.at(0, lerp(9.5, 1, p)).fly(t, 1.5).arm("LR", 70 * p, 35 * p)
    if p == 0: S.boss.hide()
    cam.move(t / T.dur, ((0, -22, 2), (0, 5, 6), 40), ((0, -17, 1.6), (0, 3, 6.2), 40)).shake(t, .8, .6)

def s_zap(S, cam, t, T):
    for p in S.team.values(): p.hide()
    S.gate.spin(t); hit = T.word(1, "apart"); S.boss.at(3, 0, 0, -40).arm("R", 100, 20).flap(t)
    S.zap(t, hit, hit + .9, S.boss.grip("R"), (-7, 3, 5)); S.shop.shatter(t, hit + .25, 7); S.sparks(t, hit + .2, (-8, 1.5, 4), 8)
    cam.move(t / T.dur, ((1, -25, 6), (-2.5, 2, 5), 38), ((0, -28, 6), (-3, 2, 4.6), 38)).shake(t, hit + .2, .6)

def s_team(S, cam, t, T):
    S.boss.hide(); S.gate.spin(t, 0); S.shop.shatter(9, 0, 7)      # still in pieces from the last shot
    for i, (n, p) in enumerate(S.team.items()):
        x = (i - 3) * 2.7; a = .12 * i; p.walk(t, a, .9, (x * 1.6, 4), (x, -4 + .4 * abs(i - 3)), turn_to=0).feel("angry" if i % 2 else "proud")
        if t > T.word(1, "together"): p.arm("R", 135 * ramp(t, T.word(1, "together"), .25, back), 22)
    cam.move(t / T.dur, ((0, -28, 2.6), (0, -3, 3.4), 30), ((0, -24, 3), (0, -3, 3.4), 30))

SHOTS = [
    Shot("arrive", city, s_arrive, dur=2.6, sfx=[(0, "magic"), (.8, "thud", 1.4), (.9, "whoosh")]),
    Shot("zap", city, s_zap, [("Unbuilder", "I will take everything apart.")], pre=.3, post=1.6, sfx=[("1:apart", "whoosh"), (("1:apart", .25), "crash", 1.3)]),
    Shot("team", city, s_team, [("Mia", "Then we build it back. Together!")], pre=1.1, post=1.0, sfx=[(.1, "steps"), (1.0, "snap"), ("1:together", "ding", .6)]),
]
