---
name: brick-movies
description: Make 3D toy-brick stop-motion movies (LEGO-type brickfilms) as finished MP4s, with studs, clip-hand brick people, sets that build themselves brick by brick, human-sounding voices, music, sound effects and captions. Use this whenever the user asks for a "lego movie", "lego type video", "brick movie", "brickfilm", "block movie with lego hands", a lego-style trailer, battle or story, or wants themselves, friends or a whole class turned into brick characters. Has a Shorts mode for quick vertical YouTube Shorts, Reels and TikToks (10 to 60 seconds, instant hook, big hook text, endings that loop, several in a batch) as well as widescreen and longer films. Also use it for "lego short", "lego type short" or "brick reel".
---

# Brick movies

You write one Python file that describes the movie. Bundled scripts speak the lines, ray-trace every frame with Blender (no GPU needed), and add sound and captions. The style comes from real brickfilms: glossy plastic, shallow focus, 12 pictures a second, tiny hand-moved wobbles.

## Short or long? Pick first
- **Short** (10 to 60 s, vertical): use this when the user says short, reel or TikTok, or gives a quick joke or idea without a length. Read `references/shorts.md` and start from `examples/short_loop.py`.
- **Long film** (over a minute, chapters, big cast, widescreen): use when they say movie, film, trailer or episode, or give a long story. Follow the steps below as written.
- Turning a long film into Shorts: see the end of `references/shorts.md`.
If it is still unclear, ask one question: "A Short or a longer film?"

## The look is ours
The characters are original brick people: boxy head, printed face, C-shaped clip hands. Don't put the LEGO logo or name on anything in the picture, and don't recreate licensed characters, film heroes or villains, or an official set. If the user wants "a brick version of <film>", keep the kind of story (a huge villain is coming, everyone teams up) and invent the villain, powers, costumes and title. In the reply it's fine to say "LEGO-type".
With real people (a class, a team): first names only, only people who agreed, kind jokes, and nobody is singled out as the loser. Ask what each person looks like or wears; don't guess skin or hair from a name.

## Steps
1. **Setup** once per session: `bash scripts/setup.sh` (about 2 minutes).
2. **Story.** Agree on it before building unless the user said to just go. Read "Story" below.
3. **Write `movie.py`** in a new work folder. Start from the closest example: `examples/short_loop.py` (looping Short with hook text), `examples/high_five.py` (two friends, vertical, comedy) or `examples/team_battle.py` (cast from a list of names, villain, portal, widescreen). `references/api.md` lists every part, person option, face, move, model, light and sound: read it before writing.
4. **Voice:** `python3 scripts/voice.py movie.py`. It prints how long each shot is. The voice sets the clock; `--silent` makes a movie without speech. For a Short, then run `python3 scripts/check_short.py movie.py` and fix each line marked FIX before drawing anything.
5. **Look before you render:** `python3 scripts/render.py movie.py --stills`, then open `out/stills.jpg` (start, middle and end of each shot). Fix everything you see, then check single moments with `--at shot@50%,shot@1.2`. A still takes 2 to 10 seconds and a full render takes many minutes, so problems must be found here.
6. **Render:** `python3 scripts/render.py movie.py --budget 560`. It pauses itself before a 10-minute tool limit; run the same command again until it prints `DONE drawing`. After changing a shot, redraw just that one with `--shots id --redo`. If a line changed, run voice.py again, then redo that shot.
7. **Finish:** `python3 scripts/finish.py movie.py`. Makes the MP4 in `out/`. Pull 4 or 5 frames out of the MP4 and look at them, then send it.

8. **Movie VFX and 4K (optional):** `python3 scripts/vfx.py movie.py --quality fast` after finish.py. Adds glow, shockwaves, sparks, embers, lens streaks and cinema colours, and exports 4K. Set `VFX`, `EMBERS`, `BARS = 1080` and `SIZE = (1920, 804)` in movie.py (format at the top of vfx.py). Check hits first with `--test shot@1.2,...`. The 4K is upscaled, so say so. Keep flashes soft and under three a second, because strong ones can harm people with photosensitive epilepsy.

## Time: tell the user early
Drawing takes about 4 seconds per frame at `fast` (540p) and 7 or more at `standard` (720p) on a 2-core machine, so one minute of film (720 frames) is about 45 minutes at `fast` or 1.5 hours at `standard`. Big sets and crowds are slower. `--quality draft` is much quicker and good for approving timing. For anything over about 90 seconds: say the time first, suggest a tighter cut or chapters, and render shot by shot. Work stops when a reply ends, so a long film is made over several messages; finished frames are kept while the workspace lasts.
Cheaper frames: smaller ground, fewer trees and towers, fewer people in shot, `blur=0` doesn't help much.

## Story
- **First second:** a big readable face or something impossible happening. No slow intro.
- **Shape for 15 to 60 s:** want, problem, worse, twist. For a team film: normal day, threat arrives, first try fails, everyone brings their one thing, win, joke.
- **Use the bricks.** The best jokes only work with toys: clip hands get stuck, heads pop off and get put back on wrong, a wall is fixed by clicking in one brick, the villain wants to take everything apart. Let sets `build_in` and `shatter`.
- Short lines, 3 to 9 words. One speaker at a time. A new shot every 2 to 4 seconds.
- **Large casts:** give each person one clear moment (a line, a prop or a move), put 2 or 3 in most shots, and save the whole group for the arrival and the ending. Keep names on shirts (`cast()` does it).

## Making shots look good
- **Vertical is narrow.** At 9:16 with fov 42, the picture is about 0.43 x the camera distance wide. Two people side by side need about 17 to 20 units of distance, one person 11 to 13, a close-up 7 to 8.
- Camera height near the faces (z 4 to 5) makes toys feel alive; low (z 1.5) makes a villain huge; high makes everyone small.
- Move every camera a little with `cam.move`. Use `cam.shake` on hits only.
- Turn people 20 to 40 degrees toward the camera even when they talk to each other. Use `look()` for the rest.
- `blur` .1 to .15 for normal shots, .2 or more only for close-ups, and always set `focus` to what matters when it isn't the look point.
- Start each action just before the word it belongs to: `T.word(1, "problem")`.
- Hold a face for at least half a second. `feel()` defaults to happy in every frame, so set it in every shot.
- Every hit gets three things: a sound, a puff or shake, and a changed face.

## Checklist for the stills
Heads and hands inside the frame; nobody sunk into or floating over the floor; hands touch what they reach for (`reach`); faces not hidden by hair, props or captions (captions sit at 70% height in vertical, 88% in widescreen); names readable; the background isn't empty; the villain isn't cropped by accident.

## Voices and music
Voices are local Kokoro voices (list in the API file). Give each person a different voice and small `pitch` changes of .92 to 1.15. Real recordings are better for a class movie: save them as `recordings/<shot>-<line>.wav` beside movie.py and they replace the voice, with the mouth moving to match. `MUSIC` is a mood name or the user's own audio file next to movie.py.

## If something breaks
- `bpy` won't install: it needs a Python version with a matching wheel. Say so instead of switching to a flat 2D look without telling the user.
- Voice download blocked: use `--silent` plus captions, or the user's recordings, and say which.
- A word error from `T.word`: the word must be spelled as in the line.
- All black or one flat colour: the camera is inside a brick. Move it back.
