# ChargePilot

A smart EV charging dashboard for monitoring and controlling your electric vehicle's charge schedule, state of charge (SOC), and manual override controls — all from a single interactive web interface.

## Overview

ChargePilot simulates and visualises an electric vehicle's charging behaviour over a 24-hour window. It supports:

- **Scheduled charging** — define a daily charge window that runs automatically
- **Manual override** — start or stop charging on demand, independent of the schedule
- **Live SOC tracking** — see your current and projected state of charge in real time
- **Charge trajectory visualisation** — an interactive Plotly chart showing the planned charge curve across the day

The interface is built with Streamlit and runs entirely in Docker, requiring no local Python installation.

---

## Features

| Feature | Description |
|---|---|
| Scheduled charge window | Configurable start time and duration; SOC updates are precomputed for the 24-hour timeline |
| Manual override | Start/stop charging at any time; overrides recompute the SOC trajectory from that point forward |
| Live SOC display | Current SOC and post-schedule projected SOC shown as metrics |
| Charge trajectory chart | 30-minute interval timeline plotted with Plotly |
| Plug-in/out simulation | Toggle the plug-in state; controls are disabled and status updates accordingly |
| Demo admin sidebar | Adjust the simulated current time and plug-in state to explore different scenarios |

---

## Project Structure

```
src/
├── app.py         # Streamlit frontend — layout, controls, metrics, and chart
├── backend.py     # Car class — state management, schedule setup, override handling
├── models.py      # Dataclasses: DemoAdminState, ChargerState, CombinedState
├── utils.py       # Pure helpers: SOC computation, time indexing, charge window application
└── plotting.py    # Plotly chart for the charge trajectory
Dockerfile
docker-compose.yaml
requirements.txt
```

### Key modules

**`backend.py` — `Car` class**

Owns the 24-hour precomputed timeline of 30-minute slots. Responsibilities:
- `_setup_initial_states()` — builds the full timeline from the schedule config on startup
- `get_live_car_state(demo_state)` — returns the `ChargerState` at the current simulated time
- `get_future_states()` — returns the full timeline for plotting
- `get_car_state_after_schedule()` — returns the SOC at the end of the scheduled charge window
- `handle_start_charge(time)` / `handle_stop_charge(time)` — mutates the timeline to apply/remove an override window and recomputes SOC from that point forward

**`utils.py`**

- `compute_soc(initial_soc, charging_flags, increment)` — deterministic SOC simulation over a list of boolean charging flags
- `apply_charge_window(flags, start, slots, mode, state)` — mutates charging or override flag arrays for a given window; `mode` distinguishes schedule vs. override
- `get_start_index_and_num_slots(...)` — converts a wall-clock schedule time into a slot index relative to the anchor time
- `get_time_index(current_time, anchor)` — maps a datetime to a slot index

**`models.py`**

- `ChargerState` — SOC, charging flag, override flag for a single point in time
- `CombinedState` — pairs a `datetime` with a `ChargerState` (one entry per 30-minute slot)
- `DemoAdminState` — plug-in toggle and simulated current time from the sidebar

---

## Configuration

All charge parameters are set in `src/app.py` and passed to the `Car` constructor:

| Parameter | Default | Description |
|---|---|---|
| `initial_soc` | `0.5` | Starting state of charge (0.0 – 1.0) |
| `scheduled_charge_start_time` | `"5:00"` | Wall-clock time the scheduled charge begins (24-hour `HH:MM`) |
| `scheduled_charge_interval` | `60` | Duration of the scheduled charge window in minutes |
| `charge_increment_per_30_minutes` | `0.05` | SOC added per 30-minute charging slot (5 % per slot) |
| `override_charge_interval` | `60` | Duration of a manual override charge in minutes |

To change the default schedule, edit these values directly in `app.py` before starting the container.

---

## Running the App

You need [Docker](https://docs.docker.com/get-docker/) installed.

```bash
docker compose up
```

Then open [http://localhost:8501](http://localhost:8501) in your browser.

The app hot-reloads on file changes because `./src` is mounted as a volume into the container.

---

## Tech Stack

| Tool | Role |
|---|---|
| [Python 3.12](https://www.python.org/) | Runtime |
| [Streamlit](https://streamlit.io/) | Interactive web UI |
| [Plotly](https://plotly.com/python/) | Charge trajectory chart |
| [Docker](https://www.docker.com/) | Containerised execution |
