# Brick Movies: a skill for Claude

Make 3D toy-brick stop-motion videos by asking Claude for one. It writes the story, gives the characters voices, draws every frame in Blender, and adds music, sound effects and captions. You get an MP4.

<p align="center"><img src="demo.gif" width="300" alt="A brick character pulls the red brick and everything falls apart"></p>

*This is the example in `examples/short_loop.py`.*

## What it can make

- **Shorts:** vertical, 10 to 60 seconds, with big hook text and endings that can loop
- **Longer films:** widescreen, with big casts, villains, portals and optional movie effects
- Sets that build themselves brick by brick, or fall to pieces
- Characters with clip hands, printed faces and moving mouths
- Your own voice recordings in place of the computer voices

## Install

**Claude Code**, one command (needs Node.js):

```bash
npx skills add mygamezone707-dot/brick-movies-skill
```

Or copy the `brick-movies` folder to `~/.claude/skills/brick-movies`.

**Claude app:**

1. Press the green **Code** button on this page, choose **Download ZIP**, and unzip it.
2. Zip just the `brick-movies` folder from inside it.
3. In Claude, open the Skills settings and upload that zip.

## Use it

Just ask:

> Make a lego type short about a brick guy who sneezes his own head off

> Make a brick movie where my team fights a villain who takes everything apart

## Run it without Claude

You need Python (3.13 works best with the newest Blender package) and ffmpeg.

```bash
bash brick-movies/scripts/setup.sh
mkdir my-movie && cp brick-movies/examples/short_loop.py my-movie/movie.py
python3 brick-movies/scripts/voice.py my-movie/movie.py
python3 brick-movies/scripts/check_short.py my-movie/movie.py
python3 brick-movies/scripts/render.py my-movie/movie.py --stills
python3 brick-movies/scripts/render.py my-movie/movie.py --quality fast
python3 brick-movies/scripts/finish.py my-movie/movie.py --quality fast
```

The first run downloads the voice files. No graphics card is needed, but drawing is slow: at `fast`, a 12 second Short takes about 10 minutes on a 2-core computer.

## Folders

| Path | What's in it |
|---|---|
| `brick-movies/SKILL.md` | The instructions Claude follows |
| `brick-movies/references/` | The Shorts guide and the list of every brick, move and sound |
| `brick-movies/examples/` | Three example movies |
| `brick-movies/scripts/` | Voices, drawing, sound, captions and effects |

## Built with

[Blender](https://www.blender.org/) (`bpy`), [Kokoro](https://github.com/thewh1teagle/kokoro-onnx) voices and [FFmpeg](https://ffmpeg.org/). They are installed separately and have their own licenses.

## Not official

This is a fan-made project. LEGO® is a trademark of the LEGO Group, which does not sponsor, authorize or endorse it. The characters and sets here are original.

## License

[MIT](LICENSE). Use it, change it and share it, and keep the copyright line.

## Show what you made

Made a brick movie with this? Open an issue with a link to it. The best ones can go on this page.
