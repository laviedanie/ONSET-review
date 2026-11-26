"""One Excel workbook per reviewed recording, for comparing between readers.

The report says what was found; this says it as rows a colleague can line up
against their own: the seizure marks, every channel's rate and first event,
every event with its time, each with the reader's verdict, and on the first
sheet the settings and versions that produced them -- two workbooks are only
comparable when that sheet agrees. Times are given both ways, as the clinical
viewer's clock and as seconds from the start of the file.

Column headers are in the window's language; the values are not translated,
so workbooks from readers working in different languages still line up.
"""
from __future__ import annotations

import re
from pathlib import Path

__all__ = ["write_comparison"]


def _settings_rows(session, reviewer) -> list[tuple[str, str]]:
    """The report's own "What was reviewed" table, as key/value pairs."""
    from onset_review import report

    rows = []
    for line in report._header(session, reviewer):
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        if len(cells) == 2 and cells[0] and not set(cells[0]) <= set("-: "):
            if cells[0].lower() in {"field", "what", ""}:
                continue
            rows.append((cells[0], re.sub(r"[`*]", "", cells[1])))
    return rows


def write_comparison(session, path, reviewer: str | None = None) -> Path:
    from openpyxl import Workbook
    from openpyxl.styles import Alignment, Font, PatternFill
    from openpyxl.utils import get_column_letter

    from onset_hfo.edfplus import clock
    from onset_review.i18n import tr
    from onset_review.trends import event_table, first_events, start_clock

    path = Path(path)
    start = start_clock(session)
    read = getattr(session, "read", None)

    def at(t):
        return clock(start + float(t)) if (start is not None and t is not None) else ""

    def verdict_event(key):
        return (read.verdict_of(key) if read is not None else "") or ""

    def verdict_channel(channel):
        return (read.channel_verdict(channel) if read is not None else "") or ""

    book = Workbook()
    bold = Font(bold=True)
    head_fill = PatternFill("solid", fgColor="E8EEF6")

    def sheet(title, header, rows, first=False):
        ws = book.active if first else book.create_sheet()
        ws.title = tr(title)[:31]
        ws.append([tr(h) for h in header])
        for cell in ws[1]:
            cell.font, cell.fill = bold, head_fill
            cell.alignment = Alignment(wrap_text=True, vertical="top")
        for row in rows:
            ws.append(list(row))
        ws.freeze_panes = "A2"
        for i, column in enumerate(ws.columns, 1):
            width = max((len(str(c.value)) for c in column if c.value is not None), default=8)
            ws.column_dimensions[get_column_letter(i)].width = min(max(10, width + 2), 70)
        return ws

    # 1. What produced the numbers
    sheet("Recording", ["Field", "Value"], _settings_rows(session, reviewer), first=True)

    # 2. The seizure marks the file carries
    marks = list(getattr(getattr(session, "recording", None), "seizure_marks", ()) or ())
    sheet("Seizures",
          ["#", "Mark in the file", "Start (clock)", "Start (s in file)",
           "End (clock)", "End (s in file)", "Duration (s)"],
          [(i, m.get("label", ""), at(m["onset"]), round(float(m["onset"]), 3),
            at(m.get("offset")) if m.get("offset") is not None else "",
            round(float(m["offset"]), 3) if m.get("offset") is not None else "",
            round(float(m["offset"]) - float(m["onset"]), 3)
            if m.get("offset") is not None else "")
           for i, m in enumerate(marks, 1)])

    # 3. Channels, ranked
    findings = session.findings
    first = first_events(session)
    tied = set(getattr(session, "candidates", None) or [])
    channel_rows = []
    if findings is not None and not findings.empty:
        for _, row in findings.sort_values("rank").iterrows():
            channel = str(row["channel"])
            t0 = first.get(channel)
            channel_rows.append((
                int(row["rank"]), channel, int(row.get("n_events", 0) or 0),
                round(float(row.get("rate_per_min", float("nan"))), 3),
                round(float(row["rate_ci_low"]), 3) if "rate_ci_low" in row else "",
                round(float(row["rate_ci_high"]), 3) if "rate_ci_high" in row else "",
                at(t0), round(float(t0), 3) if t0 is not None else "",
                tr("yes") if channel in tied else "",
                verdict_channel(channel)))
    sheet("Channels",
          ["Rank", "Channel", "Events", "Rate /min", "95% CI low", "95% CI high",
           "First event (clock)", "First event (s in file)", "Tied with the busiest",
           "My read"], channel_rows)

    # 4. Every accepted event
    events = event_table(session)
    sheet("Events",
          ["Start (clock)", "Start (s in file)", "Channel", "Kind", "Detector",
           "Duration (ms)", "Peak frequency (Hz)", "Amplitude (µV)", "Verdict"],
          [(at(r.t_file), float(r.t_file), r.channel, r.kind, r.detector,
            float(r.duration_ms), float(r.frequency_hz), float(r.amplitude_uv),
            verdict_event(r.key))
           for r in events.itertuples(index=False)])

    book.save(path)
    return path
