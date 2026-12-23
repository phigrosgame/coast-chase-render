# coast-chase-render

A short film of a car chase on a coast road, rendered on ordinary processors: a small path tracer (ISPC + Embree), its scene, and the programs that move the cars, the cameras and the wreck.

## Rendering a part of the film

```bash
git clone --depth 1 https://github.com/phigrosgame/coast-chase-render
cd coast-chase-render
bash go.sh S03 40 46        # shot S03, frames 40 to 45
```

The result is one file, for example `out/S03_0040_0046.mkv` (10-bit video). It needs Linux with glibc 2.38 or newer, a processor with AVX-512, about 4 GB of free memory and 3 GB of disk. The first run unpacks the scene (about 10 seconds). Every frame prints a line, so the command is never silent for long. A finished part is skipped when the command is run again.

## What is in here

| Folder | Content |
|---|---|
| `src/chase.py`, `src/film.py` | shots, cars, cameras, crash |
| `src/ct2.ispc`, `src/ct2.cpp` | the path tracer |
| `src/air.ispc`, `src/fx.c`, `src/finish.py` | spray, sparks, dust, lens and film response |
| `bin`, `lib` | the same programs, compiled (Skylake AVX-512), with Embree, Open Image Denoise and TBB |
| `data` | the scene: geometry, textures, sky |

See [CREDITS.md](CREDITS.md) for the models and textures. The red car may not be used commercially, so neither may the film.
