"""Configuration for log analysis."""

from dataclasses import dataclass, field
from typing import Dict


@dataclass
class AnalyzerConfig:
    # Timing
    max_message_gap: float = 5.0          # Max seconds between messages before "gap" anomaly
    min_sensor_rate: float = 5.0           # Min expected sensor Hz
    timing_jitter_threshold: float = 0.5   # Max acceptable timing jitter ratio

    # Sensor thresholds
    imu_accel_spike: float = 50.0          # m/s^2
    imu_gyro_spike: float = 10.0           # rad/s
    lidar_dropout_threshold: float = 0.5   # fraction of max_range readings
    odom_velocity_spike: float = 5.0       # m/s
    localization_uncertainty_max: float = 5.0

    # State machine
    max_state_duration: float = 60.0       # Max seconds in one state
    forbidden_transitions: Dict = field(default_factory=lambda: {
        "STOPPED": ["NAVIGATING"],         # Can't go directly from stopped to nav
    })

    # Safety
    collision_distance: float = 0.3
    max_body_tilt: float = 0.8             # radians

    # Analysis windows
    correlation_window: float = 2.0        # seconds to look for correlated events
    context_window: float = 5.0            # seconds of context around anomalies

    # Reporting
    max_anomalies_per_type: int = 50
    include_raw_logs: bool = True
