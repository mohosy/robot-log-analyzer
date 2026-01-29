# Robot Log Analyzer & Failure Triage

Automated analysis, anomaly detection, failure classification, and root cause analysis for robot log data. Built for V&V workflows in autonomous robotics.

## Features

- **Multi-format parsing**: Text and JSON log formats with auto-detection
- **Anomaly detection**: Sensor spikes, timing jitter, state machine violations, safety alerts
- **Failure classification**: Rule-based classification into 10 failure categories
- **Root cause analysis**: Causal graph tracing with cascade chain detection
- **Automated triage**: End-to-end pipeline from raw logs to actionable reports
- **Report generation**: Plain text and Markdown output formats

## Architecture

```
rla/
├── core/           # Types, config, log storage
├── parsers/        # Text, JSON, auto-detect parsers
├── detectors/      # Sensor, timing, state machine, safety anomaly detectors
├── classifiers/    # Failure classification, root cause analysis
├── reporting/      # Report generation and formatting
├── triage/         # End-to-end analysis pipeline
└── utils/          # Synthetic log generator
```

## Quick Start

```python
from rla.triage.pipeline import TriagePipeline
from rla.reporting.report_generator import format_text_report

pipeline = TriagePipeline()
report = pipeline.analyze_file("robot.log")
print(format_text_report(report))
```

## Anomaly Detection

| Detector | Anomalies |
|----------|-----------|
| Sensor | IMU spikes, LiDAR dropout, odometry spikes, staleness |
| Timing | Rate violations, jitter, out-of-order timestamps |
| State Machine | Forbidden transitions, stuck states, rapid cycling |
| Safety | Collision proximity, body tilt, localization loss, error bursts |

## Failure Categories

- Sensor degradation / failure
- Localization drift / loss
- Planning failure
- Control instability
- Collision
- Software error

## Root Cause Analysis

Uses a causal subsystem graph to trace failure chains:

```
IMU → Localization → Planning → Control → Safety
LiDAR → Localization, Planning, Safety
Odometry → Localization
```

## Running Tests

```bash
cd robot-log-analyzer
PYTHONPATH=. python -m pytest tests/ -v
```

## Examples

```bash
PYTHONPATH=. python examples/basic_analysis.py
PYTHONPATH=. python examples/sensor_failure_demo.py
PYTHONPATH=. python examples/collision_demo.py
```

## Sample Logs

Pre-generated sample logs are in `sample_logs/`:
- `normal_run.log` — Clean 30s run
- `sensor_failure.log` — LiDAR failure at t=30s
- `collision.log` — Collision event at t=45s
- `normal_run.jsonl` — JSON-lines format

## License

MIT
