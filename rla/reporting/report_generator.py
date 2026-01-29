"""Generate triage reports from analysis results."""

from dataclasses import dataclass
from typing import List, Dict, Optional
from rla.core.types import Anomaly, FailureEvent, TriageReport, Severity, Subsystem
from rla.classifiers.root_cause import RootCause


@dataclass
class ReportSection:
    title: str
    content: str
    priority: int = 0


class ReportGenerator:
    """Generate structured triage reports."""

    def generate(self, anomalies: List[Anomaly],
                 failures: List[FailureEvent],
                 root_causes: List[RootCause],
                 subsystem_health: Optional[Dict[str, float]] = None,
                 duration: float = 0.0) -> TriageReport:
        summary = self._build_summary(anomalies, failures, root_causes, duration)
        recommendations = []
        for rc in root_causes:
            recommendations.extend(rc.recommended_actions)
        recommendations = list(dict.fromkeys(recommendations))  # dedupe preserving order

        severity_order = [Severity.LOW, Severity.MEDIUM, Severity.HIGH, Severity.CRITICAL]
        severity = Severity.LOW
        if failures:
            severity = max((f.severity for f in failures),
                           key=lambda s: severity_order.index(s))

        return TriageReport(
            session_id="",
            summary=summary,
            anomalies=anomalies,
            failures=failures,
            subsystem_health=subsystem_health or {},
        )

    def _build_summary(self, anomalies, failures, root_causes, duration) -> str:
        lines = []
        lines.append(f"Analysis of {duration:.1f}s of log data")
        lines.append(f"Found {len(anomalies)} anomalies, {len(failures)} failures, "
                      f"{len(root_causes)} root causes")

        if not failures:
            lines.append("No significant failures detected.")
        else:
            sev_counts = {}
            for f in failures:
                sev_counts[f.severity.value] = sev_counts.get(f.severity.value, 0) + 1
            lines.append("Failure severity breakdown: " +
                          ", ".join(f"{k}: {v}" for k, v in sorted(sev_counts.items())))

        if root_causes:
            lines.append("Root causes:")
            for i, rc in enumerate(root_causes, 1):
                lines.append(f"  {i}. {rc.description} (confidence: {rc.confidence:.0%})")

        return "\n".join(lines)


def format_text_report(report: TriageReport) -> str:
    """Format a triage report as plain text."""
    lines = []
    lines.append("=" * 60)
    lines.append("ROBOT LOG TRIAGE REPORT")
    lines.append("=" * 60)
    lines.append("")
    lines.append("SUMMARY")
    lines.append("-" * 40)
    lines.append(report.summary)
    lines.append("")

    if report.anomalies:
        lines.append(f"ANOMALIES ({len(report.anomalies)})")
        lines.append("-" * 40)
        for a in report.anomalies:
            lines.append(f"  [{a.severity.value}] t={a.timestamp:.2f}s "
                          f"{a.subsystem.value}: {a.description}")
        lines.append("")

    if report.failures:
        lines.append(f"FAILURES ({len(report.failures)})")
        lines.append("-" * 40)
        for f in report.failures:
            lines.append(f"  [{f.severity.value}] t={f.timestamp:.2f}s "
                          f"{f.failure_type}: {f.root_cause}")
        lines.append("")

    if report.subsystem_health:
        lines.append("SUBSYSTEM HEALTH")
        lines.append("-" * 40)
        for sub, score in sorted(report.subsystem_health.items()):
            if isinstance(score, (int, float)):
                bar = "#" * int(score * 20) + "." * (20 - int(score * 20))
                lines.append(f"  {sub:15s} [{bar}] {score:.0%}")
            else:
                lines.append(f"  {sub:15s} {score}")
        lines.append("")

    lines.append("=" * 60)
    return "\n".join(lines)


def format_markdown_report(report: TriageReport) -> str:
    """Format a triage report as Markdown."""
    lines = []
    lines.append("# Robot Log Triage Report")
    lines.append("")
    lines.append("## Summary")
    lines.append(report.summary)
    lines.append("")

    if report.anomalies:
        lines.append(f"## Anomalies ({len(report.anomalies)})")
        lines.append("| Time | Severity | Subsystem | Description |")
        lines.append("|------|----------|-----------|-------------|")
        for a in report.anomalies:
            lines.append(f"| {a.timestamp:.2f}s | {a.severity.value} | "
                          f"{a.subsystem.value} | {a.description} |")
        lines.append("")

    if report.failures:
        lines.append(f"## Failures ({len(report.failures)})")
        for f in report.failures:
            lines.append(f"- **[{f.severity.value}]** {f.failure_type}: {f.root_cause} (t={f.timestamp:.2f}s)")
        lines.append("")

    return "\n".join(lines)
