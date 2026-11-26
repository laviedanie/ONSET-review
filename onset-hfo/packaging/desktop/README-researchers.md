# Onset Review — standalone build

Research software for intracranial EEG: high-frequency oscillations (ripples
80–250 Hz, fast ripples 250–500 Hz), interictal discharges and seizure onset.
**Not a medical device. Not validated for clinical use; the clinician decides.**

Based on onset-hfo by Berdakh Abibullaev (MIT licence, see LICENSE), shared
within his group, with a clinician interface (Russian / Kazakh / English), EDF+D support and clock times
added at Nazarbayev University.

## English

**Windows.** Unzip `Onset-Review-windows.zip`, open the folder, run
`Onset Review.exe`. The build is not code-signed, so the first start shows
"Windows protected your PC": choose *More info → Run anyway*.

**macOS (Apple silicon).** Unzip `Onset-Review-macos.zip`, move `Onset Review.app`
to Applications, then right-click it → *Open* → *Open* (the first time only:
the app is not notarised). On macOS 15 and later, if it still refuses: *System
Settings → Privacy & Security → Open Anyway*. Intel Macs are not supported by
this build.

Your results, verdicts and the demo recordings live in `~/Onset Review`
(`C:\Users\<you>\Onset Review` on Windows). A log of each session is written
there as `onset-review.log`: send it with any bug report.

**Comparing results between groups.** Use the same build (the version is in
*Help → About* and in every exported report), the same detector settings
(they are written into the report), and for each recording export
*Table for comparing with colleagues (.xlsx)* from *Export report*: one
workbook with the settings and versions, the file's seizure marks (clock time
and seconds from the file's start), every channel's rate and first event, and
every event with its time and your verdict.
The assistant's local model (Ollama) is not included; *No model (rules)* works
without it.

## Русский

**Windows.** Распакуйте `Onset-Review-windows.zip`, откройте папку, запустите
`Onset Review.exe`. Программа не подписана, поэтому при первом запуске
Windows покажет «Windows защитила ваш компьютер»: нажмите *Подробнее →
Выполнить в любом случае*.

**macOS (Apple M1–M4).** Распакуйте `Onset-Review-macos.zip`, перенесите
`Onset Review.app` в «Программы», затем правый клик → *Открыть* → *Открыть*
(только в первый раз). Если macOS 15+ всё равно не открывает: *Системные
настройки → Конфиденциальность и безопасность → Всё равно открыть*. Mac на
процессорах Intel эта сборка не поддерживает.

Результаты, оценки и демо-записи хранятся в папке `~/Onset Review`. Там же
журнал `onset-review.log` — приложите его, если что-то не работает. Язык
меняется справа вверху (Русский / Қазақша / English); кнопка «Инструкция»
открывает памятку.

**Для сравнения результатов** используйте одну и ту же сборку (версия — в
отчёте), одинаковые настройки детекторов (они записываются в отчёт) и
по каждой записи сохраняйте *Сохранить отчёт → Таблица для сравнения с
коллегами (.xlsx)*: в ней настройки и версии, отметки приступа (время по часам
и секунды от начала файла), частоты и первое событие по каналам и все события
с временем и вашей оценкой.

## Қазақша

**Windows.** `Onset-Review-windows.zip` архивін ашып, `Onset Review.exe`
іске қосыңыз. Бағдарламаға қол қойылмаған, сондықтан алғашқы іске қосуда
*Толығырақ → Бәрібір іске қосу* таңдаңыз.

**macOS (Apple M1–M4).** `Onset-Review-macos.zip` ашып, `Onset Review.app`
бағдарламасын «Бағдарламалар» қалтасына жылжытыңыз, содан кейін тінтуірдің
оң жақ батырмасы → *Ашу* → *Ашу* (тек бірінші рет). macOS 15+ ашпаса:
*Жүйе баптаулары → Құпиялылық және қауіпсіздік → Бәрібір ашу*.

Нәтижелер мен демо-жазбалар `~/Onset Review` қалтасында сақталады. Тіл жоғарғы
оң жақта ауыстырылады; «Нұсқаулық» батырмасы жаднаманы ашады.
