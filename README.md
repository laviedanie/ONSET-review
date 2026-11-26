# Onset Review — clinician build (NU)

**Скачать программу / Бағдарламаны жүктеу / Download:** страница
[**Releases**](../../releases/latest) — `Onset-Review-windows.zip` (Windows,
`Onset Review.exe`) и `Onset-Review-macos.zip` (Mac M1–M4, `Onset Review.app`).
Python не нужен. Как открыть без цифровой подписи — в
[README для исследователей](onset-hfo/packaging/desktop/README-researchers.md).

This repository is a derivative of [berdakh/onset-hfo](https://github.com/berdakh/onset-hfo)
by Berdakh Abibullaev (MIT licence, see [LICENSE](LICENSE)), shared within his
group at Nazarbayev University. It adds, on top of the upstream code:

- a clinician interface in Russian, Kazakh and English, with a clinician view
  that hides research tools (nothing is removed; View → Clinician view);
- Nihon Kohden EDF+D files with recording gaps, split into continuous segments
  with correct clock times;
- the time of every finding and of each seizure mark as clock time and seconds
  from the start of the file;
- an Excel table for comparing results between readers (Export report → Table
  for comparing with colleagues);
- an offline three-language guide (the Guide button);
- standalone builds for Windows and macOS (`.github/workflows/desktop.yml`).

Research software, not a medical device; the clinician decides. No patient data
are stored in this repository: the bundled demo recordings are public
(OpenNeuro ds003498, CC0).

---

# Onset-HFO

**Onset-HFO: detecting high-frequency oscillations and interictal epileptiform
discharges in public intracranial EEG, with an evidence-only agent on an
open-weight model. Research prototype — not a medical device.**

Everything lives in [`onset-hfo/`](onset-hfo/). Start there:
[**onset-hfo/README.md**](onset-hfo/README.md).

| | Notebook (runs in Colab, no setup) | What it shows |
|---|---|---|
| 1 | [HFO detection quickstart](https://colab.research.google.com/github/berdakh/onset-hfo/blob/master/onset-hfo/notebooks/01_hfo_detection_quickstart.ipynb) | real public iEEG → detections → figures → a cited report |
| 2 | [Agentic analysis](https://colab.research.google.com/github/berdakh/onset-hfo/blob/master/onset-hfo/notebooks/02_agentic_analysis.ipynb) | an open-weight model answering questions about those results, with citations, refusals and guards |
| 3 | [Validation and benchmark](https://colab.research.google.com/github/berdakh/onset-hfo/blob/master/onset-hfo/notebooks/03_validation_and_benchmark.ipynb) | precision/recall against known truth, threshold curves, what each check buys |

```bash
git clone https://github.com/berdakh/onset-hfo.git
cd onset-hfo/onset-hfo
pip install -e ".[dev]"

python -m onset_hfo.cli run --synthetic --figures   # offline, ~10 seconds
python -m onset_hfo.cli run --subject sub-pt01 --start 50 --stop 110
python -m onset_agent.cli --results artifacts/results/sub-pt01_ictal_run-01 --demo
pytest -q                                           # 1,744 tests, offline
```

Part of the [Onset](https://berdakh.github.io/onset/) project —
Brain–Machine Interfaces Lab, Nazarbayev University. MIT licence.
Full documentation in [`onset-hfo/docs/`](onset-hfo/docs/), including
[what this must not be used for](onset-hfo/docs/LIMITATIONS.md).
