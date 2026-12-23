# How the film was finished (23 December 2026)

The film is done: 1920x804, 24 fps, 17 shots (1270 frames) and a credit card, 58.9 seconds, with sound and music.

## The whole way again

1. Pictures: `bash go.sh S01 0 110` and so on, one call for each part (`src/film.py` lists the shots). S15 to S17 compute their fire first (1 to 8 minutes). S16 and S17 use the coarser fire grid (`FIREQ=1`, set by `src/run.py`); on the fine grid the long simulation runs away.
2. Sound: compile `sound/engine.c` and `sound/kit.c` (the command is in their first lines), then `geo.py` (positions and impact times, taken from the film), `story.py red red2 black black2` (both engines, about 4 minutes), `fx.py` (everything that is not an engine), `env.py` (surf, gusts, and each pole, sign and boulder at the moment it passes the camera), `music.py`, `final.py` (the mix; it calls `engcont.py`, which makes both engines as two unbroken sounds that only follow distance and side and run on across the picture cuts, and `ground.py`, which makes the wet road under both cars and the echo off the rock face). `check.py film.mp4` measures what two independent judges found wrong in an earlier mix: how the approach grows, which event is the loudest, the step at every cut, left and right on the guard rail, how much of the engines is clear tone, and what a sound recogniser hears; `loud.py` and `hear.py` measure how loud one sound is to the ear next to another; `cuts.py` measures whether the ear can find the picture cuts, `repeat.py` looks for sounds that play twice, `haze.py` compares the engines' roughness with real ones. `tone.py` compares how much of the engine sits in pure lines, and how much its level moves, with real cars. The revs in `story.py` follow the road speed: both cars hold about 187 km/h through the chase, so the notes stay where the gear puts them and only move with the throttle, a few gear changes and the blows. The recordings named in [CREDITS.md](CREDITS.md) are not in this repository.
3. `film/enc.py S01 S02 ...` adds the grain and encodes one file for each shot, `film/card.py` draws the credit card, `film/final.sh` joins everything and adds the sound.

The paths inside `sound/` and `film/` belong to the computer they were written on.

## Timing

144 beats a minute, 10 frames a beat. Shots start at frames 0 110 170 250 290 340 390 450 530 590 660 720 750 860 950 1050 1140, the credit card at 1270. The black car rams the red one at 420, the doors touch at 480 and 510, crash at 760, ground hits at 886, 906 and 938, explosion at 970.

The music is in D minor. It starts at frame 110 and has its last hit at 750; one silent beat, then the crash; low strings during the slow motion, the full orchestra on the explosion, a quiet end over the last two shots.

## Machines

The pictures came from four computers: x86-64 with AVX-512 (2 to 8 threads, 8 to 35 seconds a frame) and one 64-bit ARM machine (2 cores, about 46 seconds a frame). One frame rendered on two of them differed by 0.5 levels of 255 on average.
