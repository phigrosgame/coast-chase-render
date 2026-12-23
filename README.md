# coast-chase-render

A short film of a car chase on a coast road (58.9 seconds, 1920x804, 24 fps, finished on 23 December 2026), rendered on ordinary processors. This repository holds the small path tracer (ISPC + Embree), the scene, the programs that move the cars, the cameras and the wreck, and the programs that made the sound and the music.

## Rendering a part of the film

```bash
git clone --depth 1 https://github.com/phigrosgame/coast-chase-render
cd coast-chase-render
bash go.sh S03 40 46        # shot S03, frames 40 to 45
```

The result is one file, for example `out/S03_0040_0046.mkv` (10-bit video). It needs Linux with glibc 2.38 or newer, a processor with AVX-512 or a 64-bit ARM processor, about 4 GB of free memory and 3 GB of disk. The first run unpacks the scene (about 10 seconds). Every frame prints a line, so the command is never silent for long. A finished part is skipped when the command is run again.

On 64-bit ARM the first run also builds the denoiser from source, which takes about 8 minutes. The compiled programs in `bin-arm64` have not been tested on a real machine yet.

## What is in here

| Folder | Content |
|---|---|
| `src/chase.py`, `src/film.py` | shots, cars, cameras, crash |
| `src/ct2.ispc`, `src/ct2.cpp` | the path tracer |
| `src/air.ispc`, `src/fx.c`, `src/finish.py` | spray, sparks, dust, lens and film response |
| `src/fire.py`, `src/fire.ispc`, `src/fire.cpp` | the fluid simulation of the explosion and the burning wreck |
| `bin`, `lib` | the same programs, compiled (Skylake AVX-512), with Embree, Open Image Denoise and TBB |
| `bin-arm64`, `lib-arm64` | the same for 64-bit ARM, without the denoiser |
| `sound` | the simulated engines, tyres, impacts, explosion, orchestra, mix (the recordings are not included, see CREDITS.md) |
| `film` | grain, encoding, credit card, joining |
| `data` | the scene: geometry, textures, sky |

See [CREDITS.md](CREDITS.md) for the models and textures. The red car may not be used commercially, so neither may the film.
