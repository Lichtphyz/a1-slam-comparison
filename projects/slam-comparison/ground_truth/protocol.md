# Recording protocol

How the final drives and navigation trials were recorded.

## Recording checklist
Lessons from the 2026-11-30 dry run. Same bag for every config, so these conditions are fair
to all of them; state them in Methods.
- [ ] **Flat, even floor only.** Bumps make the robot pitch and roll, which the 2D lidar reads as
      scan errors and which upsets visual odometry. Cross unavoidable threshold strips slowly and
      note them in `run_log.md`.
- [ ] **Slow cornering** (C loses tracking in fast turns).
- [ ] Start mark and surveyed waypoint marks taped and measured before recording; stop briefly on each waypoint.
- [ ] Re-park on the start mark at the end.
- [ ] Camera pose fixed on the robot before recording (see decisions 2026-11-26).
- [ ] Robot on the fixed EKF (wheel-speed gate removed, `/odom` 30 Hz, decisions 2026-12-01); robot clock set (not 1969).
- [ ] The recorder is the only camera subscriber: no image views in RViz/Lichtblick while recording (DDS multicast throttle, run_log 12-01).
- [ ] Log each bag in `run_log.md`: route, run number, speed, lighting, floor notes, commit.

## Course and protocol: room + hallway (R-A, R-B)
Drafted 2026-12-03. Ground truth goes in this folder (CSV, read by the
metric step). The eval pipeline's `stops.csv` turns every stop of ≥ 1 s into a row, so **a
stop is how a waypoint gets logged**.

```
   ┌──────────────────┬──────────────────────────────────┐
   │ ←──── W1 ─────── ┤ ─→─────── H1 ─────────→ H2 ⟲     │  hallway ~1 × 3 m (R-B only)
   │ ↓  ┌─────┐    ↑  ├──────────────────────────────────┘
   │ ↓  │     │    ↑  │                3-point turn at H2
   │ W2 │ obs │    S  │   S: right lane, facing north
   │ ↓  │     │    ↑  │
   │ ↓  └─────┘    ↑  │   room ~2 × 4 m (not to scale)
   │ └──── W3 ───→─┘  │
   └──────────────────┘
```

**Routes** (loop counter-clockwise = left turns only; one lap; 3 takes each):
- **R-A:** S → W1 → W2 → W3 → S.
- **R-B:** S → north, right turn into the hallway at the mouth (gentle; full right lock stalls
  the A1; no stop on the way out) → H1 → H2 → 3-point turn → H1 → back into the room heading
  west → W1 → W2 → W3 → S. The room marks are visited after the hallway drift, in the same
  direction as in R-A, which is where the loop closure has to correct it.

**Course setup**
- [ ] **Loop obstacle:** ~1.5 × 0.3 m, **taller than 17 cm** (lidar plane), some texture for C;
      centred on the room's long axis; lanes ≥ 0.6 m everywhere (check cabinet projections);
      position taped so it is identical for every take.
- [ ] **Robot reference point:** pointer under the front-bumper centre. Measure its distance
      ahead of `base_footprint` (mid-wheelbase) once → `setup.csv` (measured: 0.133 m).
      The metric step moves each config's pose out to the pointer, so heading error counts.
- [ ] **Start mark S:** tape cross under the pointer + a line along the left tyres (heading).
- [ ] **Waypoints W1–W3, H1, H2 (and S):** printed 8 × 8 cm paper targets
      (`ground_truth/make_targets.py`; print at 100%, check the 10 cm bar), all four edges
      taped flat, +x arrow along S's heading, so the parking offset is read off the grid
      instead of parked perfectly. 8 cm keeps the paper clear of the wheels (V04 paper-marker
      slip). Place them on the pointer's path from an unrecorded test lap.

**Survey** → `ground_truth/marks.csv`, `features.csv`
- [ ] Each mark: x/y from two walls (hallway and room walls share axes), twice each; one tie
      distance across the corner; converted to S's frame (x = S heading, y = left).
- [ ] One extra check distance (e.g. S–H2 diagonal or S–W3): its residual is the
      ground-truth accuracy quoted in Methods.
- [ ] Features (4–6), **measured at ~17 cm height** (lidar plane, clear of baseboards):
      hallway width, room length and width, obstacle length and width, one cabinet–wall distance.

**Pre-flight** (in addition to the list above)
- [ ] Battery ≥ 11.8 V; free disk on the robot for 6 takes (~4–6 GB each with camera).
- [ ] Robot on current `main` (rsync); joystick in low gear.

**Per take**
1. Pointer on S, start recording, **still 5 s**.
2. Drive slowly; **stop 2–3 s on each mark**, pointer over the cross; note the ring it is inside
   (1/2/3 cm). Only outside 2 cm: read dx/dy (or creep onto the mark). Avoid other pauses
   ≥ 1 s (3-point-turn cusps: keep them quick); write down any that happen.
3. Re-park on S, **still 5 s**, stop recording. Read the pin's dx/dy precisely and the front and
   rear tyre gaps to the tyre-line tape (one side, mm; + gap, − over the tape) for the return
   heading.
4. Stop sheet → `ground_truth/stops.csv` (one file, a row per stop, `bag` column).
5. Copy to the PC, back up to USB with md5, `run_log.md` row.

**Tower bag** (same room, loop obstacle moved out): tower positions as marks T1–T6 in
`marks.csv`; nav goal marks later as G1… in the same file and frame.

## Navigation trials (2026-12-04)
Configs B1 and D, two runs each, in the order D, B1, D, B1. Route S → H1 (pass-through) → H2 → W3 → S with the
tower row in place, and fresh live SLAM for every run. Per goal: success (no intervention), contacts, time, and the
pointer's offset from the mark by tape. Nav2's goal tolerance is 15 cm, so the stop distance alone does not separate
the configs. Sheet: `nav_sheet.pdf` (`make_nav_sheet.py`); commands: [docs/navigation.md](../../../docs/navigation.md).
