"""HFO rates over a whole interictal recording, per contact and per electrode group.

What a reader cannot do by eye: count ripples (80-250 Hz) and fast ripples
(250-500 Hz), each a few tens of milliseconds long, over hours of recording on
every contact. This reads the file in chunks (one chunk in memory at a time),
runs the same detectors as the review window, and writes:

    <out>/rates_<band>.csv     one row per channel: events, rate per minute, 95% interval
    <out>/groups_<band>.csv    the same, summed per electrode group
    <out>/summary.md           the top channels and groups, in words

Runs entirely on the machine it is started on; nothing is sent anywhere.

    python scripts/interictal_rates.py RECORDING.edf --out results/ \
        [--groups 'A3-A10=Occipital;A11-A20=Other' | --groups groups.csv] \
        [--montage bipolar|av|sd|shaft] [--from 0 --to 3600] [--segment 1]
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

import pandas as pd


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("recording", type=Path)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--groups", default=None)
    parser.add_argument("--montage", default="bipolar")
    parser.add_argument("--from", dest="t_start", type=float, default=0.0)
    parser.add_argument("--to", dest="t_stop", type=float, default=None)
    parser.add_argument("--segment", type=int, default=None,
                        help="for an EDF+D file: which recorded stretch (default: all)")
    parser.add_argument("--line-freq", type=float, default=50.0)
    parser.add_argument("--bands", default="ripple,fast_ripple")
    args = parser.parse_args(argv)

    import dataclasses

    from onset_hfo import edfplus
    from onset_hfo.config import BANDS, PipelineConfig, PreprocessConfig
    from onset_hfo.groups import find_groups_file, group_of, parse_ranges, read_groups_file
    from onset_hfo.io import (channel_overview, clean_contact_names, open_recording,
                              recording_info, service_channel)
    from onset_hfo.longrun import analyse_span
    from onset_hfo.metrics import channel_rates

    files = [args.recording]
    if edfplus.is_discontinuous(args.recording):
        parts = edfplus.split_for_reading(args.recording)
        files = [parts[args.segment - 1]] if args.segment else parts

    overview = channel_overview(files[0])
    raw_names = [str(n) for n in overview["name"]]
    cleaned = clean_contact_names(raw_names)
    names = [cleaned.get(n, n) for n in raw_names]
    types = {n: ("misc" if service_channel(n) else "seeg") for n in raw_names}
    if args.groups:
        groups = (read_groups_file(args.groups, names) if Path(args.groups).is_file()
                  else parse_ranges(args.groups, names))
    else:
        found = find_groups_file(args.recording)
        groups = read_groups_file(found, names) if found else {}
    montage = {"av": "average", "sd": "laplacian"}.get(args.montage, args.montage)

    args.out.mkdir(parents=True, exist_ok=True)
    lines = [f"# Interictal HFO rates: {args.recording.name}", "",
             f"Montage: {montage}. Electrode groups: "
             + (", ".join(sorted(set(groups.values()))) if groups else
                "none given (read from the names)") + ".", ""]

    for band_name in [b.strip() for b in args.bands.split(",") if b.strip()]:
        band = getattr(BANDS, band_name)
        cfg = PipelineConfig()
        cfg.preprocess = PreprocessConfig(
            reference=montage if montage in ("median", "shaft", "laplacian") else None,
            bipolar=montage == "bipolar", average_reference=montage == "average",
            line_freq=args.line_freq, groups=tuple(sorted(groups.items())))
        cfg.rms = dataclasses.replace(cfg.rms, band=band)
        cfg.line_length = dataclasses.replace(cfg.line_length, band=band)
        frames, seconds = [], 0.0
        for path in files:
            info = recording_info(path)
            if not BANDS.usable(float(info["sfreq"]), band):
                print(f"{path.name}: {info['sfreq']:g} Hz is too slow for {band_name}",
                      file=sys.stderr)
                continue
            stop = min(float(args.t_stop or info["duration"]), float(info["duration"]))
            start = min(args.t_start, stop)
            if stop - start < 10:
                continue

            def source(a, b, path=path):
                return open_recording(path, t_start=a, t_stop=b, line_freq=args.line_freq,
                                      channel_types=types)

            def say(fraction, message, path=path):
                print(f"\r{band_name} {path.name}: {fraction:5.1%}", end="", file=sys.stderr)

            span = analyse_span(source, start, stop, config=cfg, detectors=("rms", "line_length"),
                                with_spikes=band_name == "ripple", progress=say)
            print(file=sys.stderr)
            for detector in ("rms", "line_length"):
                found = [e for e in span.events if e.detector == detector]
                rates = channel_rates(found, span.duration, channels=span.ch_names)
                rates["detector"], rates["file"] = detector, path.name
                frames.append(rates)
            seconds += span.duration
        if not frames:
            continue
        table = pd.concat(frames, ignore_index=True)
        merged = (table.groupby(["detector", "channel"], as_index=False)
                  .agg(n_events=("n_events", "sum"), seconds=("duration_s", "sum")))
        merged["rate_per_min"] = merged["n_events"] / merged["seconds"] * 60.0
        merged["group"] = [group_of(ch, groups) for ch in merged["channel"]]
        merged.sort_values(["detector", "rate_per_min"], ascending=[True, False]).to_csv(
            args.out / f"rates_{band_name}.csv", index=False)
        by_group = (merged.groupby(["detector", "group"], as_index=False)
                    .agg(channels=("channel", "count"), n_events=("n_events", "sum"),
                         seconds=("seconds", "sum")))
        by_group["rate_per_channel_per_min"] = (by_group["n_events"] / by_group["seconds"] * 60.0)
        by_group.sort_values(["detector", "rate_per_channel_per_min"],
                             ascending=[True, False]).to_csv(args.out / f"groups_{band_name}.csv",
                                                             index=False)
        lines += [f"## {band_name.replace('_', ' ')} ({band[0]:g}-{band[1]:g} Hz), "
                  f"{seconds / 60:.1f} min analysed", ""]
        for detector in ("rms", "line_length"):
            top = merged[merged["detector"] == detector].nlargest(8, "rate_per_min")
            lines.append(f"- {detector}: " + ", ".join(
                f"{r.channel}{f' ({r.group})' if r.group else ''} {r.rate_per_min:.1f}/min"
                for r in top.itertuples()))
        both = set(merged[merged.detector == "rms"].nlargest(8, "rate_per_min").channel) & \
            set(merged[merged.detector == "line_length"].nlargest(8, "rate_per_min").channel)
        lines += [f"- In the top 8 of both detectors: {', '.join(sorted(both)) or 'none'}", ""]
    (args.out / "summary.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("\n".join(lines))
    return 0


if __name__ == "__main__":
    sys.exit(main())
