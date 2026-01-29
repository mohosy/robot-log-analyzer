#!/usr/bin/env python3
"""Demonstrate sensor failure detection and triage."""
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from rla.utils.log_generator import LogGenerator
from rla.triage.pipeline import TriagePipeline
from rla.reporting.report_generator import format_text_report

def main():
    print("=== Robot Log Analyzer - Sensor Failure Demo ===\n")

    gen = LogGenerator(seed=42)
    entries = gen.generate_sensor_failure_run(duration=60.0, failure_time=30.0)
    print(f"Generated {len(entries)} entries with sensor failure at t=30s\n")

    pipeline = TriagePipeline()
    report = pipeline.analyze_entries(entries)

    print(format_text_report(report))

    print("\n--- Detailed Failure Analysis ---")
    for i, f in enumerate(report.failures, 1):
        print(f"\nFailure {i}: {f.failure_type}")
        print(f"  Severity: {f.severity.value}")
        print(f"  Time: {f.timestamp:.2f}s")
        print(f"  Root cause: {f.root_cause}")
        print(f"  Anomalies: {len(f.anomalies)}")

if __name__ == "__main__":
    main()
