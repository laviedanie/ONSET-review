"""Review › Whole recording: every minute of the file, and where it changes.

The page the clinician opens to see the night before the minute: a heat map of
every contact over the whole file (how far each is from its own usual, in
robust SD), the recording's index under it with the threshold, and a strip at
the foot that holds the whole file and drags the view along it. The doctor's
own seizure marks are red lines; each episode the scan finds is shaded, with
an orange line where it first crossed the threshold and a dark red one at its
peak. A row of the episode table zooms to it; "Analyse this minute" opens that
minute on the Recording page, with HFOs and the trace.

The numbers come from `onset_hfo.overview`; nothing here is a seizure
detection, and the page says so.
"""

from __future__ import annotations

import os
import re
from pathlib import Path

import numpy as np
from qtpy.QtCore import Qt, QThread, Signal
from qtpy.QtGui import QFont
from qtpy.QtWidgets import (
    QAbstractItemView,
    QCheckBox,
    QComboBox,
    QDoubleSpinBox,
    QHBoxLayout,
    QHeaderView,
    QLabel,
    QProgressBar,
    QPushButton,
    QSplitter,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
    QWidget,
)

from onset_review import theme

__all__ = ["OverviewPanel"]

def _colours() -> dict:
    """The page's colours from the theme: the doctor's mark in the colour every
    seizure mark has in this program, the first signs in the warning colour,
    the peak in a darker red than the mark so the two are never confused."""
    from qtpy.QtGui import QColor

    tokens = theme.current()
    warn = QColor(tokens.warn)
    # The light theme's warning ink is a dark amber for text; a line on a dark
    # heat map needs the bright end of the same hue to read as orange.
    first = warn if warn.lightness() > 140 else QColor.fromHsl(warn.hslHue(), 230, 140)
    return {"doctor": tokens.bad, "first": first.name(),
            "peak": QColor(tokens.bad).darker(170).name(),
            "ink": tokens.text, "muted": tokens.text_muted,
            "faint": QColor(tokens.text_muted).lighter(140).name()}


HOW_TO_READ = (
    "Each row is a contact, each column a few seconds of the whole file. The "
    "colour is how far that contact is from its own usual signal (line length, "
    "fast/slow energy ratio and ripple-band energy, in robust SD): dark is "
    "ordinary, bright is changed. The curve below is the recording's index, the "
    "mean of the most changed contacts, with the threshold dashed.")
LINES = (
    "Red line: a seizure mark in the file (the doctor's). Shaded: a stretch where "
    "the index stayed above the threshold. Orange: where it first crossed (first "
    "signs). Dark red: its peak (most pronounced).")
NOT_A_DETECTOR = (
    "Not a seizure detector and not validated as one: movement, chewing and "
    "electrode artefacts raise these measures too. An episode is a place to "
    "look; the doctor decides what it is.")
NAVIGATE = (
    "Drag the shaded band in the strip at the bottom, or scroll and drag on the "
    "plots, to move along the recording. Click an episode in the table to zoom "
    "to it.")


#: Text this page builds at run time, in English, Russian and Kazakh. The fixed
#: labels go through `onset_review.i18n` like every other page's.
TEXTS = {
    "s": ("{v} s", "{v} с", "{v} с"),
    "sd": ("{v} SD", "{v} СО", "{v} СА"),
    "before": ("{v} s before first signs", "за {v} с до первых признаков",
               "алғашқы белгілерден {v} с бұрын"),
    "after": ("{v} s after first signs", "через {v} с после первых признаков",
              "алғашқы белгілерден {v} с кейін"),
    "none": ("No stretch of the {m} min recording stays above {thr} SD.",
             "Ни один участок записи ({m} мин) не держится выше {thr} СО.",
             "Жазбаның ({m} мин) ешбір бөлігі {thr} СА-дан жоғары тұрмайды."),
    "head": ("{n} episode(s) in {m} min.", "Эпизодов: {n} за {m} мин.",
             "{m} минутта {n} эпизод."),
    "strongest": ("The strongest: first signs at {first} on {ch}; most pronounced at "
                  "{peak} ({v} SD).",
                  "Самый сильный: первые признаки в {first} на {ch}; максимально выражен "
                  "в {peak} ({v} СО).",
                  "Ең күштісі: алғашқы белгілер {first}, {ch} арналарында; ең айқын кезі "
                  "{peak} ({v} СА)."),
    "marks": ("The file carries {n} seizure mark(s) of its own, drawn in red.",
              "В файле есть отметки приступов: {n}; они показаны красным.",
              "Файлда {n} ұстама белгісі бар; олар қызылмен көрсетілген."),
    "no_marks": ("The file carries no seizure mark of its own.",
                 "Отметок приступов в файле нет.",
                 "Файлда ұстама белгісі жоқ."),
    "reading": ("Reading the whole recording: {v}", "Читаю всю запись: {v}",
                "Бүкіл жазбаны оқып жатырмын: {v}"),
    "read_min": ("{a} of {b} min read", "прочитано {a} из {b} мин",
                 "{b} минуттың {a} минуты оқылды"),
    "stopped": ("The scan stopped: {v}", "Просмотр остановлен: {v}",
                "Қарау тоқтатылды: {v}"),
    "index": ("index {v} SD", "индекс {v} СО", "индекс {v} СА"),
    "no_data": ("no data", "нет данных", "дерек жоқ"),
    "contacts": ("Contacts", "Контакты", "Контактілер"),
    "index_axis": ("Index (SD)", "Индекс (СО)", "Индекс (СА)"),
    "time_axis": ("Time from the start of the recording", "Время от начала записи",
                  "Жазба басынан бастап уақыт"),
    "robust_sd": ("robust SD", "робастные СО", "робаст СА"),
    "onset_doctor": ("Onset (doctor)", "Начало (врач)", "Басталуы (дәрігер)"),
    "summary": ("{n} contacts, {w} windows of {s} s, {f} Hz; measured: line length, "
                "fast/slow energy ratio, ripple-band energy.",
                "Контактов: {n}, окон по {s} с: {w}, {f} Гц; измерено: длина линии, "
                "отношение быстрой энергии к медленной, энергия в полосе рипплов.",
                "{n} контакт, {s} с бойынша {w} терезе, {f} Гц; өлшенді: сызық "
                "ұзындығы, жылдам/баяу энергия қатынасы, риппл жолағының энергиясы."),
}


def _t(key: str, **values) -> str:
    from onset_review import i18n

    index = {"ru": 1, "kk": 2}.get(i18n.language(), 0)
    return TEXTS[key][index].format(**values)


def _fmt_time(t: float, clock: float | None) -> str:
    from onset_hfo.edfplus import clock as as_clock

    text = _t("s", v=f"{t:.0f}")
    return f"{as_clock(clock, 0)} · {text}" if clock is not None else text


def cache_path(path: Path, window_s: float, all_segments: bool) -> Path | None:
    from onset_hfo.io import file_fingerprint

    fingerprint = file_fingerprint(path)
    if not fingerprint:
        return None
    home = Path(os.environ.get("ONSET_HFO_HOME", Path.home() / ".onset-hfo"))
    name = fingerprint.replace(":", "_") + f"_w{window_s:g}" + ("_all" if all_segments else "")
    return home / "overview" / f"{name}.npz"


class _ScanJob(QThread):
    progressed = Signal(float, str)

    def __init__(self, spans, kwargs, parent=None):
        super().__init__(parent)
        self.spans = spans
        self.kwargs = kwargs
        self.result = None
        self.error = None
        self._stop = False

    def stop(self) -> None:
        self._stop = True

    def run(self) -> None:
        from onset_hfo.overview import scan

        try:
            self.result = scan(self.spans, progress=self.progressed.emit,
                               should_stop=lambda: self._stop, **self.kwargs)
        except Exception as error:      # noqa: BLE001 - shown, not raised
            self.error = error


class OverviewPanel(QWidget):
    """The Whole recording page's body."""

    #: (t0, t1) in the *opened file's* seconds: analyse that stretch.
    analyseRequested = Signal(float, float)
    #: t in the opened file's seconds: move the trace there.
    goRequested = Signal(float)

    def __init__(self, session=None, parent=None):
        super().__init__(parent)
        import pyqtgraph as pg

        self._pg = pg
        self.session = session
        self.overview = None
        self._job = None
        self._started = False
        request = getattr(session, "request", None)
        self.path = Path(request.path) if request is not None and request.path else None
        from onset_hfo.overview import file_spans

        self._spans_all = file_spans(self.path, True) if self.path else []
        self._own_offset = (file_spans(self.path, False)[0].offset_s if self.path else 0.0)

        # -- controls ---------------------------------------------------------------
        self.run_button = QPushButton("Analyse the whole recording")
        self.run_button.setObjectName("onset_overview_run")
        self.run_button.clicked.connect(self.start)
        self.stop_button = QPushButton("Stop")
        self.stop_button.clicked.connect(self.stop)
        self.stop_button.setEnabled(False)
        self.window_s = QComboBox()
        for seconds in (1.0, 2.0, 5.0):
            self.window_s.addItem(f"{seconds:g} s windows", seconds)
        self.window_s.setCurrentIndex(1)
        self.threshold = QDoubleSpinBox()
        self.threshold.setRange(1.0, 10.0)
        self.threshold.setSingleStep(0.5)
        self.threshold.setValue(3.0)
        self.threshold.setSuffix(" SD")
        self.threshold.setToolTip("How far above its usual the index must stay to "
                                  "count as an episode")
        self.threshold.valueChanged.connect(self._rethreshold)
        self.all_segments = QCheckBox("All segments of this file")
        self.all_segments.setToolTip("The file was split from an EDF+D recording with "
                                     "gaps: scan every segment, on one time axis")
        self.all_segments.setChecked(len(self._spans_all) > 1)
        self.all_segments.setVisible(len(self._spans_all) > 1)
        self.progress = QProgressBar()
        self.progress.setRange(0, 1000)
        self.progress.setTextVisible(False)
        self.progress.setMaximumHeight(8)
        self.progress.setVisible(False)
        self.status = QLabel("")
        self.status.setWordWrap(True)
        self.status.setObjectName("onset_overview_status")

        bar = theme.flow_layout()
        for widget in (self.run_button, self.stop_button, self.window_s,
                       QLabel("Threshold"), self.threshold, self.all_segments):
            bar.addWidget(widget)

        # -- the headline -------------------------------------------------------------
        self.headline = QLabel("")
        self.headline.setObjectName("onset_overview_headline")
        self.headline.setWordWrap(True)
        self.headline.setTextFormat(Qt.RichText)
        self.headline.setStyleSheet(f"font-size:{theme.pt(12)}pt;")

        # -- the plots ------------------------------------------------------------------
        pg.setConfigOptions(antialias=True)
        self.graphs = pg.GraphicsLayoutWidget()
        self.graphs.setBackground("w")
        self.heat = self.graphs.addPlot(row=0, col=0)
        self.heat.invertY(True)
        self.heat.setMouseEnabled(x=True, y=False)
        self.heat.setLabel("left", _t("contacts"))
        self.image = pg.ImageItem()
        self.heat.addItem(self.image)
        self.colorbar = pg.ColorBarItem(colorMap=pg.colormap.get("inferno"),
                                        values=(0.0, 6.0), label=_t("robust_sd"),
                                        interactive=False)
        self.colorbar.setImageItem(self.image)
        # In its own column, so the three plots share one width and one time axis.
        self.graphs.addItem(self.colorbar, row=0, col=1)
        self.curve_plot = self.graphs.addPlot(row=1, col=0)
        self.curve_plot.setXLink(self.heat)
        self.curve_plot.setMouseEnabled(x=True, y=False)
        self.curve_plot.setLabel("left", _t("index_axis"))
        self.curve_plot.setLabel("bottom", _t("time_axis"), units=_t("s", v="").strip())
        colours = _colours()
        self.curve = self.curve_plot.plot(pen=pg.mkPen(colours["ink"], width=1.4))
        self.threshold_line = pg.InfiniteLine(angle=0, pen=pg.mkPen(colours["muted"], style=Qt.DashLine))
        self.curve_plot.addItem(self.threshold_line)
        self.nav = self.graphs.addPlot(row=2, col=0)
        self.nav.setMaximumHeight(70)
        self.nav.setMouseEnabled(x=False, y=False)
        self.nav.getAxis("left").setStyle(showValues=False)
        self.nav.getAxis("left").setPen(pg.mkPen(None))
        for plot in (self.heat, self.curve_plot, self.nav):
            plot.getAxis("left").setWidth(int(64 * theme.TEXT_SCALE))
        self.nav_curve = self.nav.plot(pen=pg.mkPen(colours["faint"], width=1))
        band = pg.mkColor(theme.current().accent)
        band.setAlpha(50)
        self.region = pg.LinearRegionItem(brush=pg.mkBrush(band))
        self.region.setZValue(10)
        self.nav.addItem(self.region)
        self.region.sigRegionChanged.connect(self._region_moved)
        self.heat.sigXRangeChanged.connect(self._view_moved)
        self.graphs.ci.layout.setRowStretchFactor(0, 5)
        self.graphs.ci.layout.setRowStretchFactor(1, 2)
        self.graphs.ci.layout.setRowStretchFactor(2, 1)
        self._markers = []
        self.hover = QLabel(" ")
        self.hover.setObjectName("onset_overview_hover")
        self.graphs.scene().sigMouseMoved.connect(self._mouse_moved)

        # -- the episodes ---------------------------------------------------------------
        self.table = QTableWidget(0, 5)
        self.table.setObjectName("onset_overview_episodes")
        self.table.setHorizontalHeaderLabels(["First signs", "Most pronounced", "Lasts",
                                              "Contacts first", "Doctor's mark"])
        self.table.verticalHeader().setVisible(False)
        self.table.setSelectionBehavior(QAbstractItemView.SelectRows)
        self.table.setSelectionMode(QAbstractItemView.SingleSelection)
        self.table.setEditTriggers(QAbstractItemView.NoEditTriggers)
        self.table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeToContents)
        self.table.horizontalHeader().setStretchLastSection(True)
        self.table.horizontalHeader().setSectionResizeMode(4, QHeaderView.Stretch)
        self.table.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        self.table.setWordWrap(True)
        self.table.itemSelectionChanged.connect(self._episode_chosen)
        self.analyse_button = QPushButton("Analyse this minute")
        self.analyse_button.setToolTip("Open the minute around the selected episode's first "
                                       "signs on the Recording page: HFOs, ranking and trace")
        self.analyse_button.setEnabled(False)
        self.analyse_button.clicked.connect(self._analyse_selected)
        self.whole_button = QPushButton("Show the whole recording")
        self.whole_button.clicked.connect(self.show_all)

        side = QWidget()
        side_box = QVBoxLayout(side)
        side_box.setContentsMargins(0, 0, 0, 0)
        side_box.addWidget(theme.section_label("Episodes"))
        side_box.addWidget(self.table, 1)
        side_box.addLayout(theme.flow_layout())
        buttons = QHBoxLayout()
        buttons.addWidget(self.analyse_button)
        buttons.addWidget(self.whole_button)
        buttons.addStretch(1)
        side_box.addLayout(buttons)
        side_box.addWidget(theme.section_label("How to read it"))
        for text in (HOW_TO_READ, LINES, NAVIGATE):
            side_box.addWidget(theme.muted(text))
        caution = QLabel(NOT_A_DETECTOR)
        caution.setWordWrap(True)
        tokens = theme.current()
        caution.setStyleSheet(f"background:{tokens.warn_surface};padding:4px 8px;"
                              f"border-left:4px solid {tokens.warn};")
        side_box.addWidget(caution)

        split = QSplitter(Qt.Horizontal)
        split.setChildrenCollapsible(False)
        plots = QWidget()
        plot_box = QVBoxLayout(plots)
        plot_box.setContentsMargins(0, 0, 0, 0)
        plot_box.addWidget(self.graphs, 1)
        plot_box.addWidget(self.hover)
        split.addWidget(plots)
        split.addWidget(side)
        split.setStretchFactor(0, 3)
        split.setStretchFactor(1, 1)
        split.setSizes([800, 540])

        box = QVBoxLayout(self)
        box.setContentsMargins(6, 6, 6, 6)
        box.setSpacing(6)
        box.addWidget(theme.flow_widget(bar))
        box.addWidget(self.progress)
        box.addWidget(self.status)
        box.addWidget(self.headline)
        box.addWidget(split, 1)

        if self.path is None:
            self.run_button.setEnabled(False)
            self.status.setText("Available for a recording opened from a file.")
        else:
            self._load_cached()

    # -- running ------------------------------------------------------------------------
    def _spans(self):
        from onset_hfo.overview import file_spans

        return file_spans(self.path, bool(self.all_segments.isChecked()))

    def _cache(self) -> Path | None:
        return cache_path(self.path, float(self.window_s.currentData()),
                          bool(self.all_segments.isChecked()))

    def _load_cached(self) -> bool:
        from onset_hfo.overview import Overview

        where = self._cache()
        if where is None or not where.exists():
            return False
        try:
            self.set_overview(Overview.from_npz(where))
        except Exception:                # noqa: BLE001 - a stale cache is rescanned
            return False
        self.status.setText("From the last scan of this file.")
        self.status.setToolTip(self._summary(self.overview))
        self._started = True
        return True

    def start_once(self) -> None:
        """Scan when the page is first shown, unless a scan is cached."""
        if not self._started and self.path is not None:
            self._started = True
            if not self._load_cached():
                self.start()

    def start(self) -> None:
        if self.path is None or (self._job is not None and self._job.isRunning()):
            return
        request = self.session.request
        kwargs = {"channel_types": dict(request.channel_types) or None,
                  "window_s": float(self.window_s.currentData()),
                  "line_freq": float(request.line_freq or 50.0),
                  "threshold": float(self.threshold.value())}
        self._job = _ScanJob(self._spans(), kwargs, self)
        self._job.progressed.connect(self._progressed)
        self._job.finished.connect(self._finished)
        self.run_button.setEnabled(False)
        self.stop_button.setEnabled(True)
        self.progress.setVisible(True)
        self.progress.setValue(0)
        self.status.setText("Reading the whole recording…")
        self._job.start()

    def stop(self) -> None:
        if self._job is not None:
            self._job.stop()

    def _progressed(self, fraction: float, message: str) -> None:
        self.progress.setValue(int(1000 * fraction))
        match = re.match(r"^(\d+) of (\d+) min read$", message)
        if match:
            message = _t("read_min", a=match[1], b=match[2])
        self.status.setText(_t("reading", v=message))

    def _finished(self) -> None:
        job, self._job = self._job, None
        self.run_button.setEnabled(True)
        self.stop_button.setEnabled(False)
        self.progress.setVisible(False)
        if job is None:
            return
        if job.error is not None:
            self.status.setText(_t("stopped", v=job.error))
            return
        self.set_overview(job.result)
        where = self._cache()
        if where is not None:
            try:
                where.parent.mkdir(parents=True, exist_ok=True)
                job.result.to_npz(where)
            except OSError:
                pass
        self.status.setText(self._summary(job.result))

    @staticmethod
    def _summary(overview) -> str:
        """The scan in one line, in the reader's language; anything unusual
        the scan noted (a segment left out, a band out of reach) after it."""
        line = _t("summary", n=len(overview.channels), w=len(overview.times),
                  s=f"{overview.window_s:g}", f=f"{overview.sfreq:g}")
        return " ".join([line] + list(overview.notes[1:]))

    # -- drawing --------------------------------------------------------------------------
    def set_overview(self, overview) -> None:
        self.overview = overview
        self.threshold.blockSignals(True)
        self.threshold.setValue(float(overview.threshold))
        self.threshold.blockSignals(False)
        times = overview.times
        if not len(times):
            return
        t0, t1 = float(times[0]), float(times[-1] + overview.window_s)
        matrix = np.nan_to_num(overview.score, nan=0.0)
        self.image.setImage(matrix.T, autoLevels=False)
        self.image.setRect(t0, 0.0, t1 - t0, matrix.shape[0])
        self.colorbar.setLevels((0.0, 6.0))
        axis = self.heat.getAxis("left")
        step = max(1, int(np.ceil(len(overview.channels) / 24)))
        axis.setTicks([[(i + 0.5, name) for i, name in enumerate(overview.channels)
                        if i % step == 0]])
        ticks = QFont(self.font())
        ticks.setPointSize(max(6, ticks.pointSize() - 2))
        axis.setStyle(tickFont=ticks)
        self.heat.setYRange(-0.5, matrix.shape[0] + 0.5, padding=0.0)
        centres = times + overview.window_s / 2.0
        index = np.nan_to_num(overview.index, nan=0.0)
        self.curve.setData(centres, index)
        self.nav_curve.setData(centres, index)
        self.nav.setXRange(t0, t1, padding=0.0)
        self._draw_markers()
        self._fill_table()
        self._say_headline()
        best = overview.strongest()
        if best is not None:
            self.zoom_to(best.start - 60.0, best.stop + 60.0)
        else:
            self.show_all()

    def _rethreshold(self) -> None:
        from onset_hfo.overview import find_episodes

        if self.overview is None:
            return
        o = self.overview
        o.threshold = float(self.threshold.value())
        o.episodes = find_episodes(o.index, o.score, o.times, o.window_s,
                                   o.channels, o.threshold)
        self._draw_markers()
        self._fill_table()
        self._say_headline()

    def _draw_markers(self) -> None:
        pg = self._pg
        for plot, item in self._markers:
            plot.removeItem(item)
        self._markers = []
        o = self.overview
        self.threshold_line.setValue(o.threshold)
        colours = _colours()
        first_c, peak_c, doctor_c = colours["first"], colours["peak"], colours["doctor"]
        warn = pg.mkColor(first_c)
        warn.setAlpha(45)

        def add(plot, item):
            plot.addItem(item)
            self._markers.append((plot, item))

        for episode in o.episodes:
            add(self.curve_plot, pg.LinearRegionItem(
                (episode.start, episode.stop), movable=False,
                brush=pg.mkBrush(warn), pen=pg.mkPen(None)))
            for plot in (self.heat, self.curve_plot):
                add(plot, pg.InfiniteLine(episode.start, angle=90,
                                          pen=pg.mkPen(first_c, width=2)))
                add(plot, pg.InfiniteLine(episode.peak, angle=90,
                                          pen=pg.mkPen(peak_c, width=2)))
            add(self.nav, pg.InfiniteLine(episode.peak, angle=90,
                                          pen=pg.mkPen(peak_c, width=1)))
        for mark in o.marks:
            for plot in (self.heat, self.curve_plot, self.nav):
                add(plot, pg.InfiniteLine(
                    mark["onset"], angle=90,
                    pen=pg.mkPen(doctor_c, width=2, style=Qt.DashLine),
                    label=_t("onset_doctor") if plot is self.curve_plot else None,
                    labelOpts={"position": 0.92, "color": doctor_c}))

    def _nearest_mark(self, episode) -> str:
        o = self.overview
        best = None
        for mark in o.marks:
            gap = mark["onset"] - episode.start
            if -120.0 <= gap <= max(120.0, episode.duration) and \
                    (best is None or abs(gap) < abs(best[0])):
                best = (gap, mark)
        if best is None:
            return "—"
        gap, mark = best
        return _t("before" if gap < 0 else "after", v=f"{abs(gap):.0f}")

    def _fill_table(self) -> None:
        o = self.overview
        self.table.setRowCount(len(o.episodes))
        for row, episode in enumerate(o.episodes):
            cells = [_fmt_time(episode.start, o.clock_at(episode.start)),
                     _fmt_time(episode.peak, o.clock_at(episode.peak))
                     + f" ({_t('sd', v=f'{episode.peak_index:.1f}')})",
                     _t("s", v=f"{episode.duration:.0f}"),
                     self._named(episode.first_channels),
                     self._nearest_mark(episode)]
            for col, text in enumerate(cells):
                item = QTableWidgetItem(text)
                item.setData(Qt.UserRole, row)
                self.table.setItem(row, col, item)
        self.table.resizeRowsToContents()
        self.analyse_button.setEnabled(False)

    def _named(self, channels) -> str:
        """Contacts with their electrode group, when groups were given:
        "A5, A6 (Occipital), A12 (Temporal)"."""
        session = self.session
        groups = getattr(session, "groups", None) if session is not None else None
        if not groups:
            return ", ".join(channels)
        runs: list[tuple[str, list[str]]] = []
        for ch in channels:
            group = session.group_of(ch)
            if runs and runs[-1][0] == group:
                runs[-1][1].append(ch)
            else:
                runs.append((group, [ch]))
        return ", ".join(", ".join(names) + (f" ({group})" if group else "")
                         for group, names in runs)

    def _say_headline(self) -> None:
        o = self.overview
        best = o.strongest()
        marks = " " + (_t("marks", n=len(o.marks)) if o.marks else _t("no_marks"))
        minutes = f"{o.duration / 60:.0f}"
        if best is None:
            self.headline.setText(
                f"<b>{_t('none', m=minutes, thr=f'{o.threshold:g}')}</b>" + marks)
            return
        first = _fmt_time(best.start, o.clock_at(best.start))
        peak = _fmt_time(best.peak, o.clock_at(best.peak))
        self.headline.setText(
            f"<b>{_t('head', n=len(o.episodes), m=minutes)}</b> "
            + _t("strongest", first=f"<b>{first}</b>",
                 ch=self._named(best.first_channels[:3]), peak=f"<b>{peak}</b>",
                 v=f"{best.peak_index:.1f}") + marks)

    # -- moving -----------------------------------------------------------------------------
    def zoom_to(self, t0: float, t1: float) -> None:
        if self.overview is None:
            return
        lo = float(self.overview.times[0])
        hi = float(self.overview.times[-1] + self.overview.window_s)
        t0, t1 = max(lo, t0), min(hi, t1)
        if t1 <= t0:
            t0, t1 = lo, hi
        self.heat.setXRange(t0, t1, padding=0.0)

    def show_all(self) -> None:
        if self.overview is not None:
            self.zoom_to(float(self.overview.times[0]),
                         float(self.overview.times[-1] + self.overview.window_s))

    def _view_moved(self, _view, rng) -> None:
        self.region.blockSignals(True)
        self.region.setRegion(rng)
        self.region.blockSignals(False)

    def _region_moved(self) -> None:
        t0, t1 = self.region.getRegion()
        self.heat.blockSignals(True)
        self.heat.setXRange(t0, t1, padding=0.0)
        self.heat.blockSignals(False)
        self.curve_plot.setXRange(t0, t1, padding=0.0)

    def _mouse_moved(self, pos) -> None:
        o = self.overview
        if o is None:
            return
        for plot in (self.heat, self.curve_plot):
            if plot.sceneBoundingRect().contains(pos):
                point = plot.vb.mapSceneToView(pos)
                t = float(point.x())
                text = _fmt_time(t, o.clock_at(t))
                i = int(np.clip(np.searchsorted(o.times, t, side="right") - 1,
                                0, len(o.times) - 1))
                if plot is self.heat:
                    row = int(np.floor(point.y()))
                    if 0 <= row < len(o.channels):
                        value = o.score[row, i]
                        text += (f" · {o.channels[row]}: "
                                 + (_t("sd", v=f"{value:.1f}") if np.isfinite(value)
                                    else _t("no_data")))
                else:
                    value = o.index[i]
                    text += (" · " + _t("index", v=f"{value:.1f}")) if np.isfinite(value) else ""
                self.hover.setText(text)
                return

    def _selected(self):
        rows = self.table.selectionModel().selectedRows() if self.table.selectionModel() else []
        if not rows or self.overview is None:
            return None
        row = rows[0].row()
        return self.overview.episodes[row] if row < len(self.overview.episodes) else None

    def _episode_chosen(self) -> None:
        episode = self._selected()
        self.analyse_button.setEnabled(episode is not None)
        if episode is not None:
            pad = max(30.0, 0.5 * episode.duration)
            self.zoom_to(episode.start - pad, episode.stop + pad)

    def _analyse_selected(self) -> None:
        episode = self._selected()
        if episode is None:
            return
        # The opened file runs from its own offset to the next segment's.
        later = [s.offset_s for s in self._spans_all if s.offset_s > self._own_offset]
        end = min(later) if later else float("inf")
        if not self._own_offset <= episode.start < end:
            self.status.setText("This episode is in another segment of the file: open "
                                "that segment to analyse it.")
            return
        t0 = max(0.0, episode.start - self._own_offset - 20.0)
        self.analyseRequested.emit(t0, t0 + 60.0)

    # -- sizing -----------------------------------------------------------------------------
    def sizeHint(self):
        hint = super().sizeHint()
        return hint.expandedTo(hint.__class__(900, 600))

    def minimumSizeHint(self):
        return self.run_button.sizeHint()

