# Brick Shorts

A Short is one idea, told fast. It is not a small film: no intro, no title card, no slow walk to the action, no goodbye.

## The plan
| Time | What happens |
|---|---|
| 0 to 2 s | **Hook.** The first frame already shows a big face and the problem. Speech starts within half a second. |
| 2 to 6 s | They do the thing they shouldn't. First brick gag. |
| 6 s to near the end | It gets worse, or the fix goes wrong. A new picture every 1.5 to 3 seconds. |
| last 2 to 4 s | Twist, then stop straight away. |

Best length is 12 to 35 seconds. One or two sets, two or three people, 5 to 10 shots, lines of 2 to 8 words. If the idea needs explaining, choose a simpler idea.

## Settings in movie.py
```python
SIZE, FPS, MUSIC = (1080, 1920), 12, "sneaky"
HOOK = "Do NOT pull\nthe red brick"   # big words near the top; 1 or 2 lines, 2 to 4 words each
HOOK_TIME = 1.9                       # seconds the words stay; end it with the first shot
LOOP = True                           # sound does not fade, so the restart has no gap
```
First shot: `pre=.05`. Last shot: `post=.15`.

## Hooks that suit bricks
- A rule: "Never pull the red brick."
- Something impossible: someone is carrying their own head.
- A question with a face: "Who built the door upside down?"
- Mid-disaster: the house is already falling.
- A countdown or a dare: "One brick left. Don't sneeze."
Write three, pick the one that makes sense with the sound off.

## Endings that loop
The last line should lead into the first: "What does this red brick do?" -> "Never pull the red brick." Finish the last shot near the first shot's camera position, on the same set, with things back in place. When the story can't loop, end on the joke and leave LOOP out. Don't force it.

## Framing for phones
- The app covers the bottom fifth and the right edge with buttons. Keep faces and hands between 20% and 65% of the height and out of the right 15% when you can. Captions already sit at 70%, and hook text at 19%: leave sky, wall or roof behind it, not a face.
- Two people: 17 to 20 units from the camera. One face: 8 to 12. Cut in close for reactions.
- For someone using a thing on a wall, turn the body 60 to 70 degrees and `look()` back toward the camera, or the face disappears.

## Steps
Same as SKILL.md, with one more check:
1. Script and `movie.py`, then `voice.py`, then `check_short.py`.
2. `render.py --stills`, look, fix.
3. `render.py --quality fast --budget 560`, then `finish.py --quality fast`. A 12 second Short is about 10 minutes of drawing and a 30 second one about 25, on 2 cores. Use `--quality standard` when they want it sharper.
4. Look at frames from the MP4, including one inside the first second (hook text) and the last one.

Send it with a title under 60 characters and three hashtags. Don't promise views.

## Several Shorts at once
Agree on the list of ideas first, one line each. Give every Short its own folder and movie.py; reuse the characters and set by copying the scene function, but change the hook, the gag and the ending. Finish and send one before starting the next, so the user can steer. Give the total drawing time before starting.

## Shorts from a long film
Don't crop the widescreen video: people get cut off. Copy movie.py to a new folder and keep the scenes and the 4 to 8 best shots (one full joke or one fight). Set `SIZE = (1080, 1920)`, move the cameras back or cut to singles, drop `BARS`, write a new HOOK and a first line that makes sense to someone who never saw the film, then draw it again.
