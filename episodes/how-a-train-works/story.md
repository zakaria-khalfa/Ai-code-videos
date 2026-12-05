# How a train actually works — episode notes

Vertical short, 1080×1920, 30 fps, 61.6 s. Everything here is code: the train is a
3D scene graph (`engine/models.py`) that is both rendered by a software rasteriser
(`engine/raster.py`) and exported as `models/train.glb`; the voice is ten narration
takes in `audio/`; the effects are synthesised in `engine/audio.py`.

## The story

| # | Shot | Spoken | Beat |
|---|------|--------|------|
| s01 | Hook — the train, then a cut to its running gear | "One engine. A hundred wagons. And the engine never touches a wheel." | The surprise, stated as a promise in the first frame: the biggest, loudest part of the machine is not connected to the wheels. |
| s02 | Engine → generator | "The engine spins a generator, and the generator makes electricity." | It is a power station on wheels. |
| s03 | Bogie, traction motor, gears | "Cables carry that current down to the bogies… Beside every axle hangs a traction motor. Its gears turn the axle, and the axle turns the wheels." | The mechanism, given the most time. |
| s04 | Wheel on rail | "But the real trick is steel on steel. A steel wheel loses about a tenth of the energy a rubber tire loses. The contact patch is smaller than a coin, carrying six tonnes." | Why steel, with the numbers that make it believable. |
| s05 | Coned tread, curve | "The treads are cone-shaped. On a curve, the outer wheel rides a bigger circle and steers the axle round. The flange isn't steering. It's the seatbelt." | The elegant part; the closing line of the beat kills the popular myth that the flange steers. |
| s06 | Air brake | "Brakes run the opposite way. Air pressure holds them off, and losing that pressure clamps every wheel." | Fail-safe, in one idea. |
| s07 | Dusk, the whole train | "Steel, current and air, agreeing on one speed. That's how one engine moves a hundred wagons." | Payoff line. |

## Shot grammar

Each shot has a named move rather than a generic dolly, and the seven moves are
chosen so no two shots end the same way (`video-motion-craft` shot vocabulary,
`video-shotcraft` camera cards). The spine is one path of force — engine → shaft
→ generator → cable → motor → axle → rail — and every shot is a step along it.

| # | Move | What it does | Ends on |
|---|------|--------------|---------|
| s01 | Establishing wide → hard cut to a low three-quarter close | states the promise over the whole machine, then cuts to the running gear on the word "never" | a hard cut, no zoom |
| s02 | High three-quarter push **with the hood dissolved** | x-ray reveal: the shell dithers away and the engine/generator pair is left in the frame | a settle |
| s03 | Lateral track along the bogie, then a cut down to the axle | "graze-face tour" of the running gear: the camera travels with the machine and pins label the parts as they pass | a stop and a pin |
| s04 | Two-stage push-in on the wheel/rail contact | the camera closes on the contact patch, then closes again as the inset opens | a hold |
| s05 | Lateral follow on the tread | the axle shifts across the gauge under the camera, which is the taper doing the steering | a settle |
| s06 | Locked close on the shoe, then the air goes | stillness, because the beat is a release, not a move | a hard stop |
| s07 | Pull-back reveal | the widest frame in the film, held for the payoff line | a slow settle |

`stage.dolly(..., settle=0.86)` is what makes the right-hand column true: the
camera finishes its travel in the first 86 % of a shot and then holds, so a
label can be read and the cut lands on a still frame. Without it every shot ends
in an asymptote and the only thing in the film that ever rests is the cut.

## Facts, and where they come from

| id | Claim as used | Source |
|----|---------------|--------|
| f-diesel-electric | In a diesel-electric locomotive the engine drives only a generator; traction motors geared to the axles turn the wheels | <https://en.wikipedia.org/wiki/Diesel%E2%80%93electric_locomotive> |
| f-roll | Rolling resistance of a steel wheel on steel rail is about 0.1–0.2 % of the load, against roughly 1 % for a rubber tire | <https://www.sciencedirect.com/topics/engineering/effective-rolling-radius> |
| f-roll2 | For a given load, a steel wheel on steel rail typically has a tenth of the rolling resistance of an inflated rubber tire | <https://www.railengineer.co.uk/why-is-rail-so-efficient/> |
| f-contact | A passenger rail wheel carries about six tonnes, on a contact patch the size of a 20p coin | <https://www.railengineer.co.uk/why-is-rail-so-efficient/> |
| f-taper | Rail wheel treads are tapered about 1:20 to 1:40 so the wheelset self-centres; the flange is a safety backstop, not the steering | <https://railwaynews.net/wiki/the-foundation-of-movement-railway-wheelsets-explained> |
| f-air | Westinghouse air brakes are fail-safe: brake-pipe pressure holds them released, and any loss of that pressure applies them | <https://en.wikipedia.org/wiki/Railway_air_brake> |

Not used, on purpose:

- "The flange is what keeps a train on the rails." Widely repeated, and wrong in
  the ordinary case: the coned tread does the steering, the flange intervenes on
  tight curves and irregularities. The film says so out loud.
- "Steel wheels are 24× more efficient than trucks." That number comes from
  stacking rolling resistance with grade, curve and aerodynamic losses in one
  figure. The film says "about a tenth", which is what the rolling-resistance
  measurements support.

## What is simplified

The corner label names the part on screen rather than claiming the frame is a
photograph. Where a proportion is drawn out of scale it is marked, and the film
says so in its own voice:

- The taper in s05 is drawn at roughly 1:8 in the inset, labelled `1:20` in text,
  because at true scale it is invisible on a phone. The wheel itself is modelled
  at the real 1:20, which is why it reads as a cylinder in 3D.
- The wheel sizes, gear sizes and motor positions are diagrammatic; real traction
  motors sit outboard of the axle with the pinion on the commutator end.
- The curve in s05 is implied by the wheelset shifting across the gauge, not by
  laid-out curved track; real transitions are clothoids.
- The brake diagram shows one cylinder and one wheel. A train has a brake pipe
  running the length of it, with a triple valve and reservoir on every vehicle.
- Motion in s01–s03 runs at about 9 m/s, which is 32 km/h, not line speed; the
  sleeper spacing is scrolled rather than the train travelled, so the camera can
  stay still and the machine still reads as moving.

## Sound

No music. Narration plus synthesised effects, all under the voice:

- a rail-joint bed (two clicks per joint) under the running shots,
- a low rumble and a 46 Hz sub under s01 and s07,
- a 60/120 Hz hum for the generator and the motors,
- air hiss when the brake pipe vents, a thump when the shoes land,
- a blip on the two diagram reveals.

Sound design is two buses, not one: the voice owns the room. The beds and the
effects are side-chained to the narration (30 ms attack, 380 ms release, ducked
to 0.22 × under a line), and a gentle downward expander pulls the gaps 36 dB
down so the mix breathes between sentences instead of running a wall of rumble
under every word.

The mix is mastered in three measured passes — loudnorm, then a 2.5:1 compressor
to control the crest, then makeup gain with a 15 kHz lowpass and a −4.4 dBFS
limiter. That last ceiling exists because the previous cut measured **+3.5 dBTP**
on the encoded file with 639 clipped samples: sample peaks at 0 dBFS are not a
delivery, they are distortion on a phone speaker. The new master measures
−14.5 LUFS / −1.4 dBTP / 0 clipped samples, on the encoded file, not on the mix.

## The cut, and why it changed

The first version of this episode was all 2D schematics. This cut moves the
machine into 3D, keeping the 2D layer for type, insets and callouts, and re-times
the opening against the Instagram reel rules:

- **Hook on screen at frame 1.** The old cut opened on a 0.45 s fade from black
  and the first card landed at 0.34 s. The fade is gone and `ONE ENGINE.` is at
  full strength on the very first frame.
- **The hook line was scored, not guessed.** "One engine. A hundred wagons. And
  the engine never touches a wheel." scores 61.2 against the reel hook formulas,
  where the old opening line scored 40.8 — under the 50 that means "no hook".
  Only `vo01.wav` was re-recorded; the other nine takes are untouched.
- **≤6 words a card, one idea a beat.** `ONE ENGINE.` / `A HUNDRED WAGONS.` /
  `NEVER TOUCHES A WHEEL` — three cards, 2, 3 and 3 words, landing on the words
  that carry them.
- **A frame change on every beat.** The hook cuts from the whole train to the
  running gear on "never"; s03 opens on the whole machine and cuts down to the
  bogie on "traction motor"; s04 cuts to the railhead on "contact patch".
- **The safe zone is respected.** Nothing above y=230 or below y=1440, the right
  230 px kept clear: the shot label sits at y=268, captions at y=1360 with a
  700 px measure, and the hook cards live between y=430 and y=530.
- **Muted viewers get the whole story.** Every spoken line is also a caption,
  except in the hook, where the big cards are the captions.

61.6 s is longer than the 15–45 s the reel rules prefer. That is deliberate: this
is an explainer with five mechanisms to land, and the retention structure (a
promise in the first second, a frame change every beat, the payoff line echoing
the hook) is what the rules are for. The next episode should be built to 40 s.
