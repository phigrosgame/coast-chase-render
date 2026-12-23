# Where the work stands (23 December 2026, 16:55)

Done: scene, renderer, all 17 shots (1270 frames, 24 fps), crash, explosion, final fire, draft film without sound, render test on two helper machines (11 and 16 s a frame; one frame differs by 0.5 levels between machines).

Still to do:
1. Look at a few full-size frames with the full fire (`FIREQ=2`), then render everything at 1920x804: `bash go.sh S01 0 110`, about 2 hours on three machines. S15, S16 and S17 first compute their fire (4 to 8 minutes) before the first picture.
2. Sound. `sound/lib.py` has loading, filters, room and an orchestra sampler (tested). `sound/geo.py` writes positions and impact times. Missing: engines (V10 red car, V8 black car, loops by rpm, Doppler from the positions), tyres on wet road, wind, rail scrape, cones, crash, explosion, fire, sea, and the music.
3. Join the parts, add grain (`finish.grain`), a credit card at the end, encode, check, deliver.

Timing: 144 beats a minute, 10 frames a beat. Shots start at frames 0 110 170 250 290 340 390 450 530 590 660 720 750 860 950 1050 1140. Crash at frame 760, ground hits at 886, 906 and 938, explosion at 970, ram at 420, doors at 480 and 510.

Music plan: D minor, starts at frame 110, last hit at 750, one silent beat, crash at 760, low strings during the slow motion, full orchestra on the explosion, quiet resolution over the last two shots.

Sources for the sound (CC0 unless noted): engine loops from the `drivelikeg` repository (V8 Ears68; V10 asTUBE and Marc De Mesel, CC BY 3.0), crashes, glass, tyres and sea from freesound, BigSoundBank and Kenney, orchestra from VSCO 2 CE and VCSL. Avoid non-commercial and share-alike recordings.
