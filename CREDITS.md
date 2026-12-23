# Credits

**Red car** – "Tokii Abyss GT.7 V12" by Glas'kavin, CC BY 4.0, as adapted by Konstantinos Chatzistavrou for [Open-Grid](https://github.com/Konstantinos-Chatzistavrou/Open-Grid), CC BY-NC 4.0. Changes here: badges removed, new paint and lettering, new materials. **Non-commercial use only.**

**Black car** – "CarConcept", Khronos Group glTF sample assets, by Eric Chadwick and Darmstadt Graphics Group, from a model by Unity Fan (CC0); CC BY 4.0. Changes here: logos removed, new paint, light bar, exhausts and plate, finer panels so that they can crumple.

**Cliffs, rocks, grass, shrubs, poles, barriers, drums, tyres, generator, flood lights, asphalt, ground and sky** – Poly Haven, CC0.

**Guard rail** – Innerscene, CC0.

**Programs** – Embree (Apache 2.0), Intel Open Image Denoise (Apache 2.0), oneTBB (Apache 2.0), ISPC (BSD 3-Clause), Inter typeface (SIL OFL 1.1).

The names on the cars (TALVOR, QUILLON OIL, HALCYN, ORBYTE, NORVEK TYRES) are invented.

## Sound

Both engines are simulated: every cylinder's combustion and the pressure waves in every pipe (`sound/engine.c`). Their tone was measured against real recordings.

Attribution required:

- **Texture in the black car's engine** – single engine cycles from "McLaren 765LT" by Hungarian Supercar Spotters, "McLaren 600LT with Fi Exhaust system" by FiExhaust and "McLaren 720S with Novitec exhaust" by Supercars67, engine and exhaust recordings on Wikimedia Commons, CC BY 3.0, as cut by the project [supercar-engine-sound](https://github.com/justinagaudelli-eng/supercar-engine-sound); here in a new order, resampled, filtered and mixed under the simulation.
- **One layer of the crash** – "metal crash 4 heavy" by Halleck, freesound.org/s/121658, CC BY 4.0, cut, slowed and mixed.

Only measured, not heard in the film: "Lamborghini Aventador" by Super Cars for you, "Lamborghini Aventador SV" by Erwin Lindsen, "Lamborghini Aventador SVJ" by ePic eXhaust and "Lamborghini Aventador SV" by Chester Ng (all Wikimedia Commons, CC BY 3.0).

Public domain (CC0), with thanks:

- Layers of the crashes, each used once: squareal (freesound 237375), magnuswaker (592388), PauliusI (346299), softwalls (449062), RichieMcMullen (386798), qubodup (151624, 332056, 332058), NeoSpica (512246), Nightflame (397596), harrisonlace (798843), BMacZero (OpenGameArt), glass by unfa (221528), kyles (452667), LukaCafuka (758207), Joseph Sardin (BigSoundBank). Gravel: OBXJohn (251662).
- Explosion: one layer by craigsmith (486063, 438579), one by Kenney. Sea: chris_dagorne (426074), Joseph Sardin (BigSoundBank), and single waves by monotraum (208810), Carlvus (182613), vhlam (133863), Ryding (125966) and jareilly (204618), as cut for the dataset [ESC-50](https://github.com/karolpiczak/ESC-50).
- Traffic cones and one landing: six knocks from "Impact Sounds" by Kenney, slowed, under cracks and shells made by `sound/kit.py`.
- Scraped metal (the guard rail, sparks, the wreck sliding, and, four times slower, the frame giving way): kyles (452587) and deleted_user_7146007 (383808).
- Orchestra and drums: VSCO 2 Community Edition and Versilian Community Sample Library (VCSL), Versilian Studios.

Tyres, the wet road, wind, everything that rushes past the camera, skids, drums, falling stone, glass, fire, most of every crash and most of the explosion are made by the programs in `sound`. The score, the crash simulation, the fluid simulation, the renderer and the mix were made for this film.
