# How a train actually works — episode notes

Vertical short, 1080×1920, 30 fps, 61.5 s. Everything here is code: the picture is
drawn by `engine/scenes.py`, the voice is ten narration takes in `audio/`, the
effects are synthesised in `engine/audio.py`.

## The story

| # | Shot | Spoken | Beat |
|---|------|--------|------|
| s01 | Hook — locomotive in cutaway | "On a diesel locomotive, the engine never turns the wheels. Something else does." | The surprise: the biggest, loudest part of the machine is not connected to the wheels. |
| s02 | Engine → generator | "The engine spins a generator, and the generator makes electricity." | It is a power station on wheels. |
| s03 | Bogie, traction motor, gears | "Cables carry that current down to the bogies… Beside every axle hangs a traction motor. Its gears turn the axle, and the axle turns the wheels." | The mechanism, given the most time. |
| s04 | Wheel on rail | "But the real trick is steel on steel. A steel wheel loses about a tenth of the energy a rubber tire loses. The contact patch is smaller than a coin, carrying six tonnes." | Why steel, with the numbers that make it believable. |
| s05 | Coned tread, curve | "The treads are cone-shaped. On a curve, the outer wheel rides a bigger circle and steers the axle round. The flange isn't steering. It's the seatbelt." | The elegant part; the closing line of the beat kills the popular myth that the flange steers. |
| s06 | Air brake | "Brakes run the opposite way. Air pressure holds them off, and losing that pressure clamps every wheel." | Fail-safe, in one idea. |
| s07 | Dusk, the whole train | "Steel, current and air, agreeing on one speed. That's how one engine moves a hundred wagons." | Payoff line. |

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

## What is simplified (the badge on screen)

Every frame carries a small `SCHEMATIC` mark. It is there because:

- The taper in s05 is drawn at roughly 1:8, not the real 1:20 — at true scale it
  is invisible on a phone.
- The wheel sizes, gear sizes and motor positions are diagrammatic; real traction
  motors sit outboard of the axle with the pinion on the commutator end.
- The curve in the plan view is a circle; real transitions are clothoids.
- The brake diagram shows one cylinder and one wheel. A train has a brake pipe
  running the length of it, with a triple valve and reservoir on every vehicle.
- Motion in s01–s03 is slowed down. At line speed the spokes are a blur.

## Sound

No music. Narration plus synthesised effects, all under the voice:

- a rail-joint bed (two clicks per joint) under the running shots,
- a low rumble and a 46 Hz sub under s01 and s07,
- a 60/120 Hz hum for the generator and the motors,
- air hiss when the brake pipe vents, a thump when the shoes land,
- a blip on the two diagram reveals.

The mix is mastered to −14 LUFS integrated, −1 dBTP, and the finished file is
measured again (`videos/how-a-train-works.checks.json`).
