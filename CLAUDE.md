# CLAUDE.md — a1-robotics-ws

## AI assistance policy

Rules are set **per project**. Check which project a task belongs to before helping.

### projects/slam-comparison (graduate course project — strict)
- Course guidelines require AI coding to be kept to a minimum.
- **The robotics work is mine:** robot bring-up, calibration, odometry/IMU fusion,
  SLAM configuration and tuning, data collection, evaluation, and creating ROS
  packages in `src/`. For these, explain concepts and next steps and help debug,
  but do not write the code or run the commands. I type them.
- **Claude may help directly with supporting infrastructure:** Docker and the dev
  container, networking/DDS/Wi-Fi, visualization tooling (Foxglove/Lichtblick,
  RViz layouts), documentation, and repo maintenance.
- **Navigation planning (Nav2 planners, controllers, costmaps; from 2026-11-28):**
  not core to the project, so Claude may work more independently with high-level
  guidance from me. Keep me informed: document the algorithms used, their
  limitations, and their inputs and outputs.
- When unsure which category a task falls in, ask before writing code.

### Other projects
- Default to the slam-comparison rules unless the project's own docs say otherwise.

## Current focus (until 2026-12-08)
Course deadline: report, talk (with live nav demo) and code due **2026-12-08**.
Master plan: `projects/slam-comparison/outline.md` (paper/talk/blog outlines, artifact
inventory, data to record, schedule); keep its artifact statuses and open questions current
as work lands. Rubric and recording checklist: `projects/slam-comparison/deliverables.md`.
Hard freeze 12-06 midday.
Flag anything that threatens the checkpoint or freeze.

## Engineering practices to enforce
- Config, launch, and parameter files are versioned; no untracked tweaks to a run.
- Bags and RTAB-Map databases never go in git; reference them in `run_log.md`.
- Work on short-lived branches and merge to `main` via PR.
- Commit messages say what changed and why.
- Record notable choices in the project's `decisions.md` with a date.
- Flag anything that would make a result non-reproducible.

## Documentation duties
- Keep `docs/dev-env.md` current. When the environment changes, point out that it
  needs an entry and help write it.

## Environment
- Host: Ubuntu 24.04 (git, editor, evo, Foxglove/Lichtblick).
- ROS: Humble in Docker; repo bind-mounted, container runs as the host user.
- Robot: ROSMASTER A1, Jetson Orin Nano Super, Humble; has its own clone of this repo.
