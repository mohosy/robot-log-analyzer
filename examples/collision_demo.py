#!/usr/bin/env python3
"""Demonstrate collision event analysis."""
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from rla.utils.log_generator import LogGenerator
from rla.triage.pipeline import TriagePipeline
from rla.reporting.report_generator import format_text_report, format_markdown_report

def main():
    print("=== Robot Log Analyzer - Collision Demo ===\n")

    gen = LogGenerator(seed=42)
    entries = gen.generate_collision_run(duration=60.0, collision_time=45.0)
    print(f"Generated {len(entries)} entries with collision at t=45s\n")

    pipeline = TriagePipeline()
    report = pipeline.analyze_entries(entries)

    print(format_text_report(report))

if __name__ == "__main__":
    main()
