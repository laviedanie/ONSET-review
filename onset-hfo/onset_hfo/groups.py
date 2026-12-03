"""Electrode groups: which contacts belong together, when the names do not say.

A montage needs to know which contacts are neighbours on one electrode. Most
exports say so in the names -- `LA1 … LA8` is one shaft, `RH1 … RH10` another
-- and that is what this software has always read. A Nihon Kohden export
often does not: every input is `A1 … A64`, and nothing in the file tells the
eighth contact of one electrode from the first of the next. Paired by number,
`A8-A9` would subtract two places in the brain that have nothing to do with
each other, and a per-electrode average would be an average of everything.

So the groups can be *given*: a channel -> group table, written by whoever
knows the implantation, typed as ranges in the import dialog
(``A3-A10 = Occipital``), or kept beside the recording as a small CSV. Within
a group, contacts are still ordered by their own number; across groups,
nothing is ever paired or averaged together.

Without a table, the group is the name's leading letters, exactly as before.
"""

from __future__ import annotations

import csv
import re
from pathlib import Path

__all__ = ["lead_of", "group_of", "parse_ranges", "format_ranges", "read_groups_file",
           "write_groups_file", "find_groups_file", "GROUP_FILE_NAMES"]

#: Letters, then a contact number: `LA1`, `A12`, `B'3`.
_CONTACT = re.compile(r"^([A-Za-z]+[A-Za-z']*?)(\d{1,3})$")
#: The trailing number of any name, for a contact whose group was given.
_NUMBER = re.compile(r"(\d{1,3})$")
#: One range: `A3-A10`, `A3–A10`, `A3..A10`, or a single contact `A5`.
_RANGE = re.compile(r"^\s*([A-Za-z]+[A-Za-z']*?)(\d{1,3})\s*(?:(?:-|–|—|\.\.)\s*"
                    r"(?:([A-Za-z]+[A-Za-z']*?))?(\d{1,3}))?\s*$")

#: Files looked for beside a recording, most specific first. ``{stem}`` is the
#: recording's own name without its extension.
GROUP_FILE_NAMES = ("{stem}_groups.csv", "{stem}.groups.csv", "{stem}_groups.tsv",
                    "electrode_groups.csv", "groups.csv")


def lead_of(name: str, groups: dict[str, str] | None = None) -> tuple[str, int] | None:
    """The electrode a contact is on, and its number along it.

    From `groups` when the contact is named there (its number is the name's
    trailing number); otherwise from the name's leading letters. ``None`` for
    a name that is not a contact.
    """
    if groups:
        given = groups.get(name) or groups.get(str(name).upper())
        if given:
            m = _NUMBER.search(str(name))
            if m:
                return str(given), int(m.group(1))
    m = _CONTACT.match(str(name))
    return (m.group(1), int(m.group(2))) if m else None


def group_of(channel: str, groups: dict[str, str] | None = None) -> str:
    """The group of a contact or of a bipolar channel (`A3-A4` -> A3's group).

    The given group when there is one, else the name's leading letters, else
    the empty string.
    """
    first = str(channel).split("-")[0].strip()
    if groups:
        given = groups.get(first) or groups.get(first.upper())
        if given:
            return str(given)
    found = lead_of(first)
    return found[0] if found else ""


def parse_ranges(text: str, names: list[str] | None = None) -> dict[str, str]:
    """``"A3-A10 = Occipital; A11-A20 = Temporal"`` -> {contact: group}.

    One assignment per line or per `;`. The left side is a comma-separated
    list of ranges (`A3-A10`, `A12`, `B1..B8`); the right side is the group's
    name. With `names`, only contacts the recording has are returned, so a
    range written for a 64-contact montage does not invent contacts. A line
    that cannot be read raises `ValueError` naming it.
    """
    out: dict[str, str] = {}
    have = {n.upper(): n for n in names} if names is not None else None
    for line in re.split(r"[;\n]+", text or ""):
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        if "=" not in line and ":" not in line:
            raise ValueError(f"'{line}': write it as  A3-A10 = group name")
        left, right = re.split(r"[=:]", line, maxsplit=1)
        group = right.strip()
        if not group:
            raise ValueError(f"'{line}': the group has no name")
        for part in left.split(","):
            if not part.strip():
                continue
            m = _RANGE.match(part)
            if not m:
                raise ValueError(f"'{part.strip()}' is not a contact or a range like A3-A10")
            lead, first, lead2, last = m.group(1), int(m.group(2)), m.group(3), m.group(4)
            if lead2 and lead2.upper() != lead.upper():
                raise ValueError(f"'{part.strip()}': a range stays on one name ({lead}…)")
            last = int(last) if last else first
            if last < first:
                first, last = last, first
            for k in range(first, last + 1):
                contact = f"{lead}{k}"
                if have is not None:
                    contact = have.get(contact.upper())
                    if contact is None:
                        continue
                out[contact] = group
    return out


def format_ranges(groups: dict[str, str]) -> str:
    """The inverse of `parse_ranges`, compact: consecutive contacts as ranges."""
    by_group: dict[str, list[tuple[str, int, str]]] = {}
    for name, group in groups.items():
        found = lead_of(name)
        if found:
            by_group.setdefault(group, []).append((found[0], found[1], name))
    lines = []
    for group, members in by_group.items():
        members.sort(key=lambda m: (m[0].upper(), m[1]))
        parts, start, prev = [], None, None
        for lead, number, name in members:
            if prev and prev[0] == lead and prev[1] + 1 == number:
                prev = (lead, number, name)
                continue
            if start:
                parts.append(start[2] if start == prev else f"{start[2]}-{prev[2]}")
            start = prev = (lead, number, name)
        if start:
            parts.append(start[2] if start == prev else f"{start[2]}-{prev[2]}")
        lines.append(f"{', '.join(parts)} = {group}")
    return "\n".join(lines)


def read_groups_file(path: str | Path, names: list[str] | None = None) -> dict[str, str]:
    """A groups table: CSV or TSV with a channel column and a group column.

    Column names are matched loosely (`channel`/`name`/`contact`, and
    `group`/`electrode`/`lead`/`shaft`/`region`). The channel cell may also be
    a range (`A3-A10`). A file with neither column raises `ValueError`.
    """
    path = Path(path)
    text = path.read_text(encoding="utf-8-sig")
    dialect = csv.excel_tab if path.suffix.lower() == ".tsv" or "\t" in text.splitlines()[0] \
        else csv.excel
    rows = list(csv.DictReader(text.splitlines(), dialect=dialect))
    if not rows:
        return {}
    keys = {k.strip().lower(): k for k in rows[0] if k}
    name_key = next((keys[k] for k in ("channel", "name", "contact", "input", "канал")
                     if k in keys), None)
    group_key = next((keys[k] for k in ("group", "electrode", "lead", "shaft", "region",
                                        "группа", "электрод") if k in keys), None)
    if name_key is None or group_key is None:
        raise ValueError(f"{path.name}: needs a 'channel' column and a 'group' column")
    lines = [f"{row[name_key]} = {row[group_key]}" for row in rows
             if (row.get(name_key) or "").strip() and (row.get(group_key) or "").strip()]
    return parse_ranges("\n".join(lines), names)


def write_groups_file(path: str | Path, groups: dict[str, str]) -> Path:
    """Save a groups table as CSV (`channel,group`), one contact per row."""
    path = Path(path)
    def order(name):
        found = lead_of(name)
        return (found[0].upper(), found[1]) if found else (str(name), 0)
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.writer(handle)
        writer.writerow(["channel", "group"])
        for name in sorted(groups, key=order):
            writer.writerow([name, groups[name]])
    return path


_SEGMENT = re.compile(r"^(?P<stem>.+)_seg\d+_from_[0-9.]+s$")


def find_groups_file(recording: str | Path) -> Path | None:
    """A groups table kept beside the recording, if there is one.

    A stretch split out of an EDF+D file (`patient1_seg2_from_2651.0s.edf` in
    `patient1_segments/`) also finds the table kept beside the original file.
    """
    recording = Path(recording)
    places = [(recording.parent, recording.stem)]
    m = _SEGMENT.match(recording.stem)
    if m:
        places.insert(0, (recording.parent, m.group("stem")))
        places.append((recording.parent.parent, m.group("stem")))
    for folder, stem in places:
        for pattern in GROUP_FILE_NAMES:
            candidate = folder / pattern.format(stem=stem)
            if candidate.is_file():
                return candidate
    return None
