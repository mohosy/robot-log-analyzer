#!/usr/bin/env python3
"""Basic log analysis example."""
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from rla.utils.log_generator import LogGenerator
from rla.triage.pipeline import TriagePipeline
from rla.reporting.report_generator import format_text_report

def main():
    print("=== Robot Log Analyzer - Basic Analysis ===\n")

    # Generate synthetic logs
    gen = LogGenerator(seed=42)
    entries = gen.generate_normal_run(duration=60.0)
    print(f"Generated {len(entries)} log entries for a 60s normal run\n")

    # Analyze
    pipeline = TriagePipeline()
    report = pipeline.analyze_entries(entries)

    # Print report
    print(format_text_report(report))

if __name__ == "__main__":
    main()
