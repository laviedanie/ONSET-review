"""Interface language: English, Russian, Kazakh.

The program's own strings are written in English throughout, as plain
literals. Rather than thread a translation call through every one of them,
this module translates what is *on screen*: a light pass over the open
windows replaces each label, button, tab, menu entry, group title, table
header and placeholder with its translation, and remembers the English it
replaced, so switching back (or the program changing the text) is always
seen. Sentences the program builds from numbers are translated by pattern.

What is not translated, on purpose: channel names, numbers, file names, the
cells of data tables, and combo-box entries the program reads back as text.
Anything without a translation stays in English rather than half-translated.

The Kazakh wording should be checked by a native-speaking clinician before
it is relied on.
"""

from __future__ import annotations

import re

LANGUAGES = {"en": "English", "ru": "Русский", "kk": "Қазақша"}
DEFAULT = "en"

# English -> (Russian, Kazakh). Keys are the on-screen text with any "&"
# mnemonic removed and surrounding space stripped.
TR: dict[str, tuple[str, str]] = {
    # -- menus -----------------------------------------------------------------
    "File": ("Файл", "Файл"),
    "View": ("Вид", "Көрініс"),
    "Navigate": ("Навигация", "Навигация"),
    "Read": ("Оценка", "Бағалау"),
    "Help": ("Справка", "Анықтама"),
    "Language": ("Язык", "Тіл"),
    "Open a recording…": ("Открыть запись из архива…", "Архивтен жазбаны ашу…"),
    "Open a file…": ("Открыть файл…", "Файлды ашу…"),
    "Open from OpenNeuro…": ("Открыть из OpenNeuro…", "OpenNeuro-дан ашу…"),
    "New case…": ("Новый случай пациента…", "Жаңа науқас ісі…"),
    "Open case…": ("Открыть случай пациента…", "Науқас ісін ашу…"),
    "Open a case…": ("Открыть случай пациента…", "Науқас ісін ашу…"),
    "Analyse many recordings…": ("Анализ многих записей…", "Көп жазбаны талдау…"),
    "Open project…": ("Открыть проект…", "Жобаны ашу…"),
    "Save project…": ("Сохранить проект…", "Жобаны сақтау…"),
    "Compare with": ("Сравнить с", "Салыстыру"),
    "This recording with other settings…": ("Эта запись с другими настройками…",
                                            "Осы жазба басқа баптаулармен…"),
    "A saved project…": ("Сохранённый проект…", "Сақталған жоба…"),
    "Next window": ("Следующее окно", "Келесі терезе"),
    "Previous window": ("Предыдущее окно", "Алдыңғы терезе"),
    "Go to window…": ("Перейти к окну…", "Терезеге өту…"),
    "Electrode coordinates…": ("Координаты электродов…", "Электрод координаталары…"),
    "Export review…": ("Экспорт отчёта…", "Есепті экспорттау…"),
    "Close window": ("Закрыть окно", "Терезені жабу"),
    "Patient": ("Пациент", "Науқас"),
    "Review": ("Просмотр", "Қарау"),
    "Assistant": ("Ассистент", "Көмекші"),
    "Report": ("Отчёт", "Есеп"),
    "Validation": ("Валидация", "Валидация"),
    "Analysis": ("Анализ", "Талдау"),
    "Trace in its own window": ("Запись в отдельном окне", "Жазба бөлек терезеде"),
    "Analysis mode": ("Режим анализа", "Талдау режимі"),
    "Workspace": ("Рабочая область", "Жұмыс аймағы"),
    "Files": ("Файлы", "Файлдар"),
    "Console": ("Консоль", "Консоль"),
    "Pane layout": ("Расположение панелей", "Панельдердің орналасуы"),
    "Close variable and figure windows": ("Закрыть окна переменных и графиков",
                                          "Айнымалы мен график терезелерін жабу"),
    "Page sidebar": ("Боковая панель страниц", "Беттердің бүйір панелі"),
    "Everything at once (docked panels)": ("Всё сразу (панели)", "Барлығы бірден (панельдер)"),
    "Page only": ("Только страница", "Тек бет"),
    "Marks on the selected channel": ("Метки на выбранном канале", "Таңдалған арнадағы белгілер"),
    "Marks on every channel": ("Метки на всех каналах", "Барлық арнадағы белгілер"),
    "No marks": ("Без меток", "Белгісіз"),
    "Overlay expert markings": ("Показать разметку экспертов", "Сарапшы белгілерін көрсету"),
    "Restore the default layout": ("Вернуть расположение по умолчанию",
                                   "Әдепкі орналасуды қайтару"),
    "Clinician view (research tools hidden)": ("Режим врача (исследовательские инструменты скрыты)",
                                               "Дәрігер режимі (зерттеу құралдары жасырылған)"),
    "Compact tables": ("Компактные таблицы", "Ықшам кестелер"),
    "Fit the window to this screen": ("Подогнать окно под экран", "Терезені экранға сыйғызу"),
    "Maximise window": ("Развернуть окно", "Терезені үлкейту"),
    "Full screen": ("Полный экран", "Толық экран"),
    "Interface size": ("Размер интерфейса", "Интерфейс өлшемі"),
    "Next event": ("Следующее событие", "Келесі оқиға"),
    "Previous event": ("Предыдущее событие", "Алдыңғы оқиға"),
    "Review events one at a time…": ("Просмотр событий по одному…", "Оқиғаларды бір-бірден қарау…"),
    "Busiest channel": ("Самый активный канал", "Ең белсенді арна"),
    "Taller traces": ("Выше кривые", "Қисықтарды биіктету"),
    "Smaller traces": ("Ниже кривые", "Қисықтарды аласарту"),
    "Back to the start of the window": ("В начало окна", "Терезенің басына"),
    "Who is reviewing…": ("Кто проверяет…", "Кім тексеріп отыр…"),
    "Real — this event": ("Настоящее — это событие", "Шынайы — осы оқиға"),
    "Not real — this event": ("Не настоящее — это событие", "Шынайы емес — осы оқиға"),
    "Unsure — this event": ("Не уверен — это событие", "Сенімсіз — осы оқиға"),
    "Clear this event's verdict": ("Снять оценку события", "Оқиға бағасын алып тастау"),
    "Note on this event…": ("Заметка к событию…", "Оқиғаға жазба…"),
    "Next unjudged event": ("Следующее неоценённое событие", "Келесі бағаланбаған оқиға"),
    "Count it — this contact": ("Учесть — этот контакт", "Есепке алу — осы контакт"),
    "Ignore it — this contact": ("Не учитывать — этот контакт", "Елемеу — осы контакт"),
    "Cannot tell — this contact": ("Не могу сказать — этот контакт", "Айта алмаймын — осы контакт"),
    "Note on this window…": ("Заметка к окну…", "Терезеге жазба…"),
    "Recording conditions…": ("Условия записи…", "Жазба жағдайлары…"),
    "Quick start guide": ("Краткое руководство", "Қысқаша нұсқаулық"),
    "Find a command…": ("Найти команду…", "Команданы табу…"),
    "What am I looking at?": ("Что я вижу?", "Мен не көріп тұрмын?"),
    "How to read the pages": ("Как читать страницы", "Беттерді қалай оқу керек"),
    "Keyboard shortcuts (MNE trace)": ("Горячие клавиши (кривые MNE)", "Пернетақта тіркесімдері (MNE)"),
    "About Onset Review…": ("О программе Onset Review…", "Onset Review туралы…"),
    "Test the local model…": ("Проверить локальную модель…", "Жергілікті модельді тексеру…"),
    "Report a problem…": ("Сообщить о проблеме…", "Мәселе туралы хабарлау…"),
    # -- the main bar ------------------------------------------------------------
    "Open recording": ("Открыть запись", "Жазбаны ашу"),
    "Open case": ("Открыть случай", "Істі ашу"),
    "Export report": ("Сохранить отчёт", "Есепті сақтау"),
    "Guide": ("Инструкция", "Нұсқаулық"),
    # -- pages and places -----------------------------------------------------------
    "Overview": ("Обзор", "Шолу"),
    "Case": ("Случай", "Іс"),
    "Recording": ("Запись", "Жазба"),
    "Contacts": ("Контакты", "Контактілер"),
    "Map": ("Карта", "Карта"),
    "Signal": ("Сигнал", "Сигнал"),
    "Chat": ("Чат", "Чат"),
    "Ranking": ("Рейтинг", "Рейтинг"),
    "Events": ("События", "Оқиғалар"),
    "Event": ("Событие", "Оқиға"),
    "Spectrum": ("Спектр", "Спектр"),
    "Average": ("Среднее", "Орташа"),
    "Threshold": ("Порог", "Шек"),
    "Findings": ("Заключение", "Қорытынды"),
    "Limitations": ("Ограничения", "Шектеулер"),
    "Evidence": ("Основания", "Дәлелдер"),
    # -- banner, home --------------------------------------------------------------
    "Research tool — not a medical device. Nothing here is validated for clinical use; the clinician decides.":
        ("Исследовательский инструмент — не медицинское изделие. Ничто здесь не "
         "валидировано для клинического применения; решение принимает врач.",
         "Зерттеу құралы — медициналық бұйым емес. Мұндағы ештеңе клиникалық "
         "қолдануға валидацияланбаған; шешімді дәрігер қабылдайды."),
    "Read more": ("Подробнее", "Толығырақ"),
    "Onset Review": ("Onset Review", "Onset Review"),
    "channels analysed": ("каналов проанализировано", "арна талданды"),
    "events accepted": ("событий принято", "оқиға қабылданды"),
    "channels ranked": ("каналов в рейтинге", "арна рейтингте"),
    "analysed span": ("проанализированный отрезок", "талданған кесінді"),
    "Windows on this machine": ("Окна на этом компьютере", "Осы компьютердегі терезелер"),
    "Open the selected window": ("Открыть выбранное окно", "Таңдалған терезені ашу"),
    "Nothing is open yet.": ("Пока ничего не открыто.", "Әзірге ештеңе ашылмаған."),
    "Open a file of your own…": ("Открыть свой файл…", "Өз файлыңызды ашу…"),
    "Open a public recording…": ("Открыть открытую запись…", "Ашық жазбаны ашу…"),
    "From OpenNeuro…": ("Из OpenNeuro…", "OpenNeuro-дан…"),
    "Start a patient case…": ("Начать случай пациента…", "Науқас ісін бастау…"),
    "Open a recording to begin.": ("Откройте запись, чтобы начать.", "Бастау үшін жазбаны ашыңыз."),
    "Go to the recording and findings": ("Перейти к записи и находкам", "Жазба мен нәтижелерге өту"),
    "Go to the report": ("Перейти к отчёту", "Есепке өту"),
    # -- review page -------------------------------------------------------------
    "Does any channel actually stand out?": ("Выделяется ли какой-то канал?",
                                             "Қандай да бір арна ерекшеленеді ме?"),
    "First event:": ("Первое событие:", "Алғашқы оқиға:"),
    "Trend — rate per channel over time": ("Динамика — частота по каналам во времени",
                                           "Динамика — арналар бойынша жиілік уақыт бойынша"),
    "Review events": ("Просмотр событий", "Оқиғаларды қарау"),
    "Open the trace in a new window": ("Открыть запись в новом окне", "Жазбаны жаңа терезеде ашу"),
    "Amplitude": ("Амплитуда", "Амплитуда"),
    "Window": ("Окно", "Терезе"),
    "Channels": ("Каналы", "Арналар"),
    "Channel": ("Канал", "Арна"),
    "At": ("Время", "Уақыт"),
    "Trace tools": ("Инструменты записи", "Жазба құралдары"),
    "This contact:": ("Этот контакт:", "Осы контакт:"),
    "Count it": ("Учесть", "Есепке алу"),
    "Ignore it": ("Не учитывать", "Елемеу"),
    "Cannot tell": ("Не могу сказать", "Айта алмаймын"),
    "Clear": ("Очистить", "Тазалау"),
    "Tinted rows are statistically tied with the busiest channel.":
        ("Подсвеченные строки статистически неотличимы от самого активного канала.",
         "Боялған жолдар ең белсенді арнадан статистикалық түрде ажыратылмайды."),
    "All columns": ("Все столбцы", "Барлық бағандар"),
    "All kinds": ("Все типы", "Барлық түрлер"),
    "Ripples only": ("Только рипплы", "Тек рипплдар"),
    "Fast ripples only": ("Только быстрые рипплы", "Тек жылдам рипплдар"),
    "Discharges only": ("Только разряды", "Тек разрядтар"),
    "All channels": ("Все каналы", "Барлық арналар"),
    "Riding a discharge": ("На фоне разряда", "Разряд үстінде"),
    "Show rejected": ("Показать отклонённые", "Қабылданбағандарды көрсету"),
    "This event:": ("Это событие:", "Осы оқиға:"),
    "Real": ("Настоящее", "Шынайы"),
    "Not real": ("Не настоящее", "Шынайы емес"),
    "Unsure": ("Не уверен", "Сенімсіз"),
    "Note…": ("Заметка…", "Жазба…"),
    "Select an event — in the list, the trend or the trace — to see it close up.":
        ("Выберите событие — в списке, на графике динамики или на записи, — чтобы рассмотреть его.",
         "Оқиғаны жақыннан көру үшін оны тізімнен, динамикадан немесе жазбадан таңдаңыз."),
    "Re-test at stricter thresholds": ("Проверить при более строгих порогах",
                                       "Қатаңырақ шектермен қайта тексеру"),
    "Not run yet: a few seconds, on request.": ("Ещё не запускалось: несколько секунд по запросу.",
                                                "Әлі іске қосылмаған: сұрау бойынша бірнеше секунд."),
    "Show": ("Показать", "Көрсету"),
    # table headers
    "#": ("#", "#"),
    "Rank": ("Место", "Орны"),
    "Rate /min": ("Частота/мин", "Жиілік/мин"),
    "First event": ("1-е событие", "1-оқиға"),
    "My read": ("Оценка", "Баға"),
    "When": ("Когда", "Қашан"),
    "Kind": ("Тип", "Түрі"),
    "Duration ms": ("Длит., мс", "Ұзақт., мс"),
    "Duration (ms)": ("Длит., мс", "Ұзақт., мс"),
    "Verdict": ("Оценка", "Баға"),
    "Annotators": ("Эксперты", "Сарапшылар"),
    "Time s": ("Время, с", "Уақыт, с"),
    "File time s": ("Время в файле, с", "Файлдағы уақыт, с"),
    "Frequency Hz": ("Частота, Гц", "Жиілік, Гц"),
    "Events n": ("Событий", "Оқиғалар"),
    "Judged": ("Оценено", "Бағаланды"),
    # -- contacts / map ------------------------------------------------------------
    "Record": ("Карта пациента", "Науқас картасы"),
    "Clinical record": ("Клинические данные", "Клиникалық деректер"),
    "Seizure semiology": ("Семиология приступов", "Ұстама семиологиясы"),
    "Age at onset / duration": ("Возраст начала / длительность", "Басталу жасы / ұзақтығы"),
    "MRI": ("МРТ", "МРТ"),
    "PET / SPECT / MEG": ("ПЭТ / ОФЭКТ / МЭГ", "ПЭТ / ОФЭКТ / МЭГ"),
    "Neuropsychology": ("Нейропсихология", "Нейропсихология"),
    "Medication": ("Препараты", "Дәрілер"),
    "Prior surgery": ("Предыдущие операции", "Бұрынғы операциялар"),
    "— no source connected": ("— источник не подключён", "— дереккөз қосылмаған"),
    "Coordinates": ("Координаты", "Координаталар"),
    "Place the contacts from a file…": ("Расположить контакты из файла…",
                                        "Контактілерді файлдан орналастыру…"),
    "Template brain": ("Шаблонный мозг", "Үлгі ми"),
    "Fetch the template brain…": ("Загрузить шаблонный мозг…", "Үлгі миды жүктеу…"),
    "Colour by rate": ("Цвет по частоте", "Жиілік бойынша түс"),
    "Colour by rank": ("Цвет по месту", "Орын бойынша түс"),
    "Rank numbers": ("Номера мест", "Орын нөмірлері"),
    "Shafts": ("Электроды", "Электродтар"),
    "Resection": ("Резекция", "Резекция"),
    "Right": ("Справа", "Оң жақ"),
    "Left": ("Слева", "Сол жақ"),
    "Top": ("Сверху", "Жоғарыдан"),
    "Front": ("Спереди", "Алдынан"),
    "Back": ("Сзади", "Артынан"),
    "Oblique": ("Наискосок", "Қиғаш"),
    "How to read it": ("Как это читать", "Мұны қалай оқу керек"),
    "Measured or schematic": ("Измерено или схема", "Өлшенген немесе сызба"),
    "Colour by": ("Цвет по", "Түс бойынша"),
    "Ask the assistant where": ("Спросить ассистента, где это", "Көмекшіден қай жерде екенін сұрау"),
    "Save as PNG…": ("Сохранить как PNG…", "PNG ретінде сақтау…"),
    "Rate (ranking detector)": ("Частота (детектор рейтинга)", "Жиілік (рейтинг детекторы)"),
    "Discharges": ("Разряды", "Разрядтар"),
    "Line length": ("Длина линии", "Сызық ұзындығы"),
    # -- report ---------------------------------------------------------------------
    "The review as it will be exported": ("Отчёт в том виде, в каком он будет сохранён",
                                          "Сақталатын есеп"),
    "Write the findings in your own words, or let the assistant draft them from the analysis; the report says which.":
        ("Опишите заключение своими словами или попросите ассистента составить черновик; "
         "в отчёте будет указано, кто его написал.",
         "Қорытындыны өз сөзіңізбен жазыңыз немесе көмекшіге жоба жасатыңыз; "
         "есепте кім жазғаны көрсетіледі."),
    "Nothing written yet. The report then carries the detector's numbers alone.":
        ("Пока ничего не написано. Тогда в отчёте будут только числа детектора.",
         "Әзірге ештеңе жазылмаған. Онда есепте тек детектор сандары болады."),
    "Draft it with the assistant": ("Черновик с помощью ассистента", "Көмекшімен жоба жасау"),
    "Nothing written yet. The report then has no Limitations section.":
        ("Пока ничего не написано. Тогда в отчёте не будет раздела «Ограничения».",
         "Әзірге ештеңе жазылмаған. Онда есепте «Шектеулер» бөлімі болмайды."),
    "Agreement with the annotators": ("Согласие с экспертами", "Сарапшылармен келісім"),
    "Show the table": ("Показать таблицу", "Кестені көрсету"),
    "Show the appendix (every measurement)": ("Показать приложение (все измерения)",
                                              "Қосымшаны көрсету (барлық өлшемдер)"),
    # -- assistant ------------------------------------------------------------------
    "Ask": ("Спросить", "Сұрау"),
    "Send": ("Отправить", "Жіберу"),
    "Model": ("Модель", "Модель"),
    "No model (deterministic)": ("Без модели (по правилам)", "Модельсіз (ережелер бойынша)"),
    "New conversation": ("Новый разговор", "Жаңа әңгіме"),
    "Local model on this machine": ("Локальная модель на этом компьютере",
                                    "Осы компьютердегі жергілікті модель"),
    "Download and use": ("Скачать и использовать", "Жүктеп алу және қолдану"),
    "Check again": ("Проверить снова", "Қайта тексеру"),
    "What can you do?": ("Что ты умеешь?", "Сен не істей аласың?"),
    "What is an HFO?": ("Что такое HFO?", "HFO деген не?"),
    "Highest rates": ("Самые высокие частоты", "Ең жоғары жиіліктер"),
    "Show evidence": ("Показать основания", "Дәлелдерді көрсету"),
    "Anything stand out?": ("Что-то выделяется?", "Бірдеңе ерекшеленеді ме?"),
    "Where is it?": ("Где это?", "Бұл қай жерде?"),
    "Explain this event": ("Объясни это событие", "Осы оқиғаны түсіндір"),
    "Ask it to overstep": ("Попросить выйти за рамки", "Шектен шығуды сұрау"),
    "Let it run analyses on this window": ("Разрешить ему запускать анализ в этом окне",
                                           "Осы терезеде талдау жүргізуге рұқсат беру"),
    "Ask about this window — a channel, a rate, what was rejected… Enter sends; Shift+Enter starts a new line.":
        ("Спросите об этом окне — о канале, частоте, отклонённых событиях… Enter — отправить; Shift+Enter — новая строка.",
         "Осы терезе туралы сұраңыз — арна, жиілік, қабылданбаған оқиғалар… Enter — жіберу; Shift+Enter — жаңа жол."),
    # -- case window ---------------------------------------------------------------------
    "Add a recording…": ("Добавить запись…", "Жазба қосу…"),
    "Run": ("Прогон", "Жазба"),
    "From": ("Из", "Қайдан"),
    "Format": ("Формат", "Формат"),
    "Rate": ("Частота", "Жиілік"),
    "Length": ("Длительность", "Ұзақтығы"),
    "Converted": ("Преобразовано", "Түрлендірілді"),
    "Run over the seizures": ("Анализ приступов", "Ұстамаларды талдау"),
    "Run over the segments": ("Анализ отрезков", "Кесінділерді талдау"),
    "Ictal done": ("Анализ приступов выполнен", "Ұстама талдауы орындалды"),
    "Interictal done": ("Межприступный анализ выполнен", "Ұстамааралық талдау орындалды"),
    "Seizure": ("Приступ", "Ұстама"),
    "Onset (clock · s in file)": ("Начало (часы · с в файле)", "Басталуы (сағат · файлдағы с)"),
    "Marked as": ("Отмечен как", "Белгіленген"),
    "Status": ("Статус", "Күйі"),
    "Median index": ("Медиана индекса", "Индекс медианасы"),
    "Seizures at or above 0.3": ("Приступов с индексом ≥ 0.3", "Индексі ≥ 0.3 ұстамалар"),
    "Median change (s)": ("Медиана изменения (с)", "Өзгеріс медианасы (с)"),
    "Index": ("Индекс", "Индекс"),
    "Progression": ("Распространение", "Таралуы"),
    "Order": ("Порядок", "Реті"),
    "When (clock · s in file)": ("Когда (часы · с в файле)", "Қашан (сағат · файлдағы с)"),
    "Changed (s from onset)": ("Изменение (с от начала)", "Өзгеріс (басталудан с)"),
    "After the first (s)": ("После первого (с)", "Біріншіден кейін (с)"),
    "Stop": ("Стоп", "Тоқтату"),
    "Minutes": ("Минуты", "Минуттар"),
    "Interval": ("Интервал", "Интервал"),
    "Tied": ("Неотличим", "Ажыратылмайды"),
    "Segments tied": ("Отрезков неотличим", "Ажыратылмайтын кесінділер"),
    "Before a report": ("Перед отчётом", "Есеп алдында"),
    "Met": ("Выполнено", "Орындалды"),
    "Detail": ("Подробности", "Толығырақ"),
    "Check de-identification": ("Проверить обезличивание", "Иесіздендіруді тексеру"),
    "Redact what was found": ("Скрыть найденное", "Табылғанды жасыру"),
    "Where": ("Где", "Қайда"),
    "Looks like": ("Похоже на", "Ұқсайды"),
    "Text (masked)": ("Текст (скрыт)", "Мәтін (жасырылған)"),
    "Produce the report": ("Сформировать отчёт", "Есепті жасау"),
    "Version": ("Версия", "Нұсқа"),
    "Made": ("Создан", "Жасалды"),
    "Signed off": ("Подписан", "Қол қойылды"),
    "Content": ("Содержание", "Мазмұны"),
    "By": ("Кем", "Кім"),
    "Role": ("Должность", "Лауазымы"),
    "For this content": ("Для этого содержания", "Осы мазмұн үшін"),
    "Close the case": ("Закрыть случай", "Істі жабу"),
    # -- import dialog ---------------------------------------------------------------------
    "Open": ("Открыть", "Ашу"),
    "Cancel": ("Отмена", "Болдырмау"),
    "This recording is": ("Это запись", "Бұл жазба"),
    "Intracranial EEG (SEEG or ECoG)": ("Внутричерепная ЭЭГ (SEEG или ECoG)",
                                        "Бассүйекішілік ЭЭГ (SEEG немесе ECoG)"),
    "Scalp EEG": ("Скальповая ЭЭГ", "Скальп ЭЭГ"),
    "MEG": ("МЭГ", "МЭГ"),
    "The file says": ("В файле", "Файлда"),
    "Analyse it as": ("Анализировать как", "Ретінде талдау"),
    "Depth electrode (SEEG)": ("Глубинный электрод (SEEG)", "Терең электрод (SEEG)"),
    "Subdural grid or strip (ECoG)": ("Субдуральная сетка или полоска (ECoG)",
                                      "Субдуралдық тор немесе жолақ (ECoG)"),
    "ECG": ("ЭКГ", "ЭКГ"),
    "EOG": ("ЭОГ", "ЭОГ"),
    "EMG": ("ЭМГ", "ЭМГ"),
    "Trigger / stimulus": ("Триггер / стимул", "Триггер / стимул"),
    "Other, not analysed": ("Другое, не анализируется", "Басқа, талданбайды"),
    "Window and recording": ("Окно и запись", "Терезе және жазба"),
    "Label": ("Метка", "Белгі"),
    "To": ("До", "Дейін"),
    "Mains": ("Частота сети", "Желі жиілігі"),
    "Check these before opening.": ("Проверьте перед открытием.", "Ашпас бұрын тексеріңіз."),
    "Research tool — not a medical device.": ("Исследовательский инструмент — не медицинское изделие.",
                                              "Зерттеу құралы — медициналық бұйым емес."),
    "This file has several recorded stretches": ("В файле несколько фрагментов записи",
                                                  "Файлда бірнеше жазба кесіндісі бар"),
    # -- signal / quality (research, kept short) ----------------------------------------
    "Preprocessing": ("Предобработка", "Алдын ала өңдеу"),
    "Data quality": ("Качество данных", "Деректер сапасы"),
    "Check data quality": ("Проверить качество данных", "Деректер сапасын тексеру"),
    "HFO band": ("Диапазон HFO", "HFO диапазоны"),
    "Analyse": ("Анализировать", "Талдау"),
    "Apply and re-analyse": ("Применить и пересчитать", "Қолдану және қайта талдау"),
    "Reset to the measured defaults": ("Сбросить к значениям по умолчанию", "Әдепкі мәндерге қайтару"),
    "Standard": ("Стандарт", "Стандарт"),
    "Noisy recording": ("Зашумлённая запись", "Шуы көп жазба"),
    "Custom": ("Своё", "Өз баптауы"),
    "Sampling rate": ("Частота дискретизации", "Дискреттеу жиілігі"),
    "Leave as recorded": ("Оставить как записано", "Жазылғандай қалдыру"),
    "Reset": ("Сбросить", "Қалпына келтіру"),
    "Provenance": ("Происхождение", "Шығу тегі"),
    # -- longer clinician-facing texts --------------------------------------------------
    "This window was imported from a file, so there is no participant record, no resected zone and no expert marking to compare against. Nothing in this panel is missing by accident.":
        ("Это окно открыто из файла, поэтому нет карты пациента, зоны резекции и разметки экспертов для сравнения. Ничего здесь не пропущено случайно.",
         "Бұл терезе файлдан ашылған, сондықтан салыстыруға науқас картасы, резекция аймағы және сарапшы белгілері жоқ. Мұнда ештеңе кездейсоқ түсіп қалған жоқ."),
    "Nothing connected to this software carries the following.":
        ("Эти данные не подключены к программе.", "Бұл деректер бағдарламаға қосылмаған."),
    "They are listed so you can see where a site's own record would appear, and they are deliberately blank rather than filled with an example — an invented history in a clinical tool is indistinguishable from a real one.":
        ("Поля показаны, чтобы было видно, где появятся данные клиники; они намеренно пусты: выдуманный анамнез невозможно отличить от настоящего.",
         "Өрістер клиника деректері қай жерде пайда болатынын көрсету үшін берілген; олар әдейі бос: ойдан шығарылған анамнезді шынайыдан ажырату мүмкін емес."),
    "what the seizures look like, and the aura": ("как выглядят приступы, аура", "ұстамалардың көрінісі, аура"),
    "how long the epilepsy has been going on": ("длительность эпилепсии", "эпилепсияның ұзақтығы"),
    "the radiologist's report, and whether a lesion was found": ("заключение рентгенолога, найдено ли поражение",
                                                                 "рентгенолог қорытындысы, зақым табылды ма"),
    "other localising investigations": ("другие методы локализации", "басқа локализация әдістері"),
    "interictal discharges and ictal onset on scalp": ("межприступные разряды и начало приступа на скальповой ЭЭГ",
                                                       "скальп ЭЭГ-дағы ұстамааралық разрядтар мен ұстаманың басталуы"),
    "Scalp EEG findings": ("Скальповая ЭЭГ", "Скальп ЭЭГ"),
    "baseline function, and what is at risk": ("исходные функции и что под угрозой", "бастапқы функциялар және не қауіпте"),
    "current anti-seizure medication and past trials": ("текущие противоэпилептические препараты и прошлые попытки",
                                                        "қазіргі эпилепсияға қарсы дәрілер және бұрынғы әрекеттер"),
    "earlier resections or neurostimulation": ("прошлые резекции или нейростимуляция", "бұрынғы резекциялар немесе нейростимуляция"),
    "Without a coordinate file the layout is schematic: shafts in name order, contacts in number order. Enough to see which shafts are active; not enough for anything metric.":
        ("Без файла координат расположение схематичное: электроды по названию, контакты по номеру. Видно, какие электроды активны, но не точное положение.",
         "Координаталар файлы болмаса, орналасу сызбалық: электродтар атауы бойынша, контактілер нөмірі бойынша. Қай электродтар белсенді екені көрінеді, бірақ нақты орны емес."),
    "Drawn from nilearn's fsaverage5, installed with the app (a coarser mesh of the same template). Fetch MNE's for the full resolution.":
        ("Шаблон fsaverage5 из nilearn, установлен с программой (упрощённая сетка). Для полного разрешения загрузите шаблон MNE.",
         "nilearn fsaverage5 үлгісі, бағдарламамен бірге орнатылған (жеңілдетілген тор). Толық ажыратымдылық үшін MNE үлгісін жүктеңіз."),
    "The template is an average brain, not this patient's. It is only drawn under measured coordinates, and only meaningfully for coordinates in a template space; the caption says so each time.":
        ("Шаблон — это усреднённый мозг, а не мозг этого пациента. Он показывается только при измеренных координатах; подпись каждый раз об этом напоминает.",
         "Үлгі — бұл науқастың емес, орташа ми. Ол тек өлшенген координаталар болғанда көрсетіледі; жазу әр жолы осыны еске салады."),
    "SCHEMATIC LAYOUT — not this patient's anatomy. No electrode coordinates came with this recording, so each shaft is drawn at the textbook location of the structure its name claims, contacts in order along it. Use it to see which shafts are active and how they sit relative to the resection; do not read a position off it.":
        ("СХЕМА — не анатомия этого пациента. Координат электродов нет, поэтому каждый электрод нарисован в типичном месте структуры, указанной в его названии. Используйте схему, чтобы видеть, какие электроды активны; точное положение по ней определять нельзя.",
         "СЫЗБА — бұл науқастың анатомиясы емес. Электрод координаталары жоқ, сондықтан әр электрод атауындағы құрылымның әдеттегі орнында салынған. Қай электродтар белсенді екенін көру үшін қолданыңыз; нақты орынды бұдан анықтауға болмайды."),
    "Research tool — not a medical device.": ("Исследовательский инструмент — не медицинское изделие.",
                                              "Зерттеу құралы — медициналық бұйым емес."),
    "If this file holds patient data, de-identification, ethics approval and data governance are yours; nothing here checks them, and nothing is sent anywhere.":
        ("Если в файле данные пациента, за обезличивание, этическое одобрение и порядок работы с данными отвечаете вы; программа этого не проверяет и ничего никуда не отправляет.",
         "Файлда науқас деректері болса, иесіздендіру, этикалық мақұлдау және деректермен жұмыс тәртібі сіздің жауапкершілігіңізде; бағдарлама мұны тексермейді және ештеңені ешқайда жібермейді."),
    "Clinical exports usually declare every channel as scalp EEG whatever they actually hold, and this software analyses anything marked SEEG or ECoG — so an unchecked import can produce confident rates for the wrong channels.":
        ("Клинические программы обычно помечают все каналы как скальповую ЭЭГ, а эта программа анализирует только каналы SEEG или ECoG. Проверьте типы каналов, иначе результаты будут по неверным каналам.",
         "Клиникалық бағдарламалар әдетте барлық арналарды скальп ЭЭГ деп белгілейді, ал бұл бағдарлама тек SEEG немесе ECoG арналарын талдайды. Арна түрлерін тексеріңіз, әйтпесе нәтижелер қате арналар бойынша болады."),
    "An imported file brings no expert markings, no resected zone and no participant record, so the panels that compare against them will say they are unavailable.":
        ("В открытом файле нет разметки экспертов, зоны резекции и карты пациента, поэтому панели сравнения покажут, что данных нет.",
         "Ашылған файлда сарапшы белгілері, резекция аймағы және науқас картасы жоқ, сондықтан салыстыру панельдері деректердің жоқ екенін көрсетеді."),
    "Each recording is converted from the clinical system's file into the case; the file itself is never changed.":
        ("Каждая запись переводится из файла клинической системы в случай; сам файл не изменяется.",
         "Әр жазба клиникалық жүйе файлынан іске түрлендіріледі; файлдың өзі өзгермейді."),
    "the patient's names, comma-separated — looked for, never stored":
        ("ФИО пациента через запятую — только для поиска, не сохраняется", "Науқастың аты-жөні үтір арқылы — тек іздеу үшін, сақталмайды"),
    "Sign off as Daniela": ("Подписать как Daniela", "Daniela ретінде қол қою"),
    "your role, e.g. consultant neurophysiologist": ("ваша должность, например врач-нейрофизиолог",
                                                     "лауазымыңыз, мысалы дәрігер-нейрофизиолог"),
    "Each dot is one channel at its contacts' midpoint, coloured by the measure chosen above; the biggest, brightest dots lead. Numbers are ranks; a star marks a channel in the statistically tied set. Rings say whether the surgeon removed the contact, when that is known. The channel chosen anywhere in the window — the ranking, the event list, the trace, the 3D view — is haloed here.":
        ("Каждая точка — канал в середине между его контактами, цвет — выбранная выше мера; самые большие и яркие точки лидируют. Числа — места; звёздочка — канал, статистически неотличимый от лидера. Кольцо показывает, удалён ли контакт хирургом (если известно). Выбранный канал выделен ореолом.",
         "Әр нүкте — контактілердің ортасындағы арна, түсі — жоғарыда таңдалған өлшем; ең үлкен және жарық нүктелер алда. Сандар — орындар; жұлдызша — көшбасшыдан статистикалық ажыратылмайтын арна. Сақина контактінің хирург алып тастағанын көрсетеді (белгілі болса). Таңдалған арна ерекшеленген."),
    "With no coordinate file the layout is schematic: shafts in name order, contacts in number order, placed where the structure the name claims would be. Enough to see which shafts are active and their order; not anatomy. Place the contacts from a file on the Contacts page and this map becomes this patient's head.":
        ("Без файла координат расположение схематичное. Видно, какие электроды активны, но это не анатомия. Загрузите координаты на странице «Контакты», и карта станет головой этого пациента.",
         "Координаталар файлы болмаса, орналасу сызбалық. Қай электродтар белсенді екені көрінеді, бірақ бұл анатомия емес. «Контактілер» бетінде координаталарды жүктесеңіз, карта осы науқастың басына айналады."),
    "And the assistant": ("И ассистент", "Және көмекші"),

    "Press": ("Нажмите", "Басыңыз:"),
    "at the top and choose a file: EDF, Nihon Kohden, BrainVision and others. A file with several recorded stretches is split first, and the patient's name is never shown.":
        ("вверху и выберите файл: EDF, Nihon Kohden, BrainVision и другие. Файл из нескольких фрагментов сначала разрезается, а имя пациента нигде не показывается.",
         "жоғарыда, содан кейін файлды таңдаңыз: EDF, Nihon Kohden, BrainVision және басқалар. Бірнеше кесіндіден тұратын файл алдымен бөлінеді, ал науқастың аты ешқашан көрсетілмейді."),
    "(F1).": ("(F1).", "(F1)."),
    "No recording open": ("Запись не открыта", "Жазба ашылмаған"),
    "No reader named": ("Проверяющий не указан", "Тексеруші көрсетілмеген"),
    "Workspace": ("Рабочая область", "Жұмыс аймағы"),
    "Filter by name…": ("Фильтр по имени…", "Атауы бойынша сүзгі…"),
    # -- case steps ---------------------------------------------------------------------
    "Import": ("Импорт", "Импорт"),
    "Channels & electrodes": ("Каналы и электроды", "Арналар мен электродтар"),
    "Annotate": ("Разметка", "Белгілеу"),
    "Segments": ("Отрезки", "Кесінділер"),
    "Preprocess": ("Предобработка", "Алдын ала өңдеу"),
    "Interictal": ("Межприступный анализ", "Ұстамааралық талдау"),
    "Ictal onset": ("Начало приступа", "Ұстаманың басталуы"),
    ". Clinical exports usually declare every channel as scalp EEG whatever they actually hold, and this software analyses anything marked SEEG or ECoG — so an unchecked import can produce confident rates for the wrong channels.":
        (". Клинические программы обычно помечают все каналы как скальповую ЭЭГ, а эта программа анализирует только каналы SEEG или ECoG. Проверьте типы каналов, иначе результаты будут по неверным каналам.",
         ". Клиникалық бағдарламалар әдетте барлық арналарды скальп ЭЭГ деп белгілейді, ал бұл бағдарлама тек SEEG немесе ECoG арналарын талдайды. Арна түрлерін тексеріңіз, әйтпесе нәтижелер қате арналар бойынша болады."),
    "Ripples or fast ripples: the band is chosen after opening, on the Signal page.":
        ("Рипплы или быстрые рипплы: диапазон выбирается после открытия, на странице «Сигнал».",
         "Рипплдар немесе жылдам рипплдар: диапазон ашқаннан кейін «Сигнал» бетінде таңдалады."),

    "Tied": ("Неотличим", "Ажыратылмайды"),
}

# Sentences the program builds from numbers: (pattern, Russian, Kazakh).
PATTERNS: list[tuple[re.Pattern, str, str]] = [
    (re.compile(r"^(?P<ch>\S+) stands out: (?P<r>[\d.]+) per minute \(interval (?P<iv>[^)]+)\)\. "
                r"(?P<n>\d+) other channels? cannot be told apart from it\.$"),
     "{ch} выделяется: {r} в минуту (интервал {iv}). Ещё каналов, неотличимых от него: {n}.",
     "{ch} ерекшеленеді: минутына {r} (интервал {iv}). Одан ажыратылмайтын тағы {n} арна бар."),
    (re.compile(r"^(?P<ch>\S+) stands out: (?P<r>[\d.]+) per minute \(interval (?P<iv>[^)]+)\)\. "
                r"No other channel's interval overlaps it\.$"),
     "{ch} выделяется: {r} в минуту (интервал {iv}). Интервалы других каналов с ним не пересекаются.",
     "{ch} ерекшеленеді: минутына {r} (интервал {iv}). Басқа арналардың интервалы онымен қиылыспайды."),
    (re.compile(r"^NO CHANNEL STANDS OUT in this window.*$", re.S),
     "НИ ОДИН КАНАЛ НЕ ВЫДЕЛЯЕТСЯ в этом окне: интервал самого активного канала пересекается с "
     "интервалом медианного, поэтому порядок — это шум подсчёта. Посмотрите более длинное окно.",
     "Бұл терезеде ЕШБІР АРНА ЕРЕКШЕЛЕНБЕЙДІ: ең белсенді арнаның интервалы медианалық арнамен "
     "қиылысады, сондықтан рет — санау шуы. Ұзағырақ терезені қараңыз."),
    (re.compile(r"^No channel ranking: nothing was detected in this window\.$"),
     "Рейтинга каналов нет: в этом окне ничего не обнаружено.",
     "Арналар рейтингі жоқ: бұл терезеде ештеңе табылмады."),
    (re.compile(r"^Read by (?P<who>.+) — (?P<n>\d+) judged$"),
     "Проверяет {who} — оценено {n}", "Тексеруші {who} — бағаланды {n}"),
    (re.compile(r"^(?P<n>\d+) tied with it$"),
     "неотличимых: {n}", "ажыратылмайтын: {n}"),
    (re.compile(r"^(?P<a>\d+) of (?P<b>\d+) events$"),
     "{a} из {b} событий", "{b} оқиғаның {a}"),
    (re.compile(r"^(?P<a>\d+) of (?P<b>\d+) judged$"),
     "оценено {a} из {b}", "{b} ішінен {a} бағаланды"),
    (re.compile(r"^Over (?P<n>\d+) seizure\(s\): (?P<ch>\S+) has the highest median index "
                r"\((?P<ei>[\d.]+)\) and reached (?P<c>[\d.]+) in (?P<k>\d+) of (?P<m>\d+)\. "
                r"At or above (?P<c2>[\d.]+) in at least half the seizures: (?P<list>.+?)\.(?P<tail>(?: \(Results: [^)]*\))?)$", re.S),
     "По {n} приступам: самый высокий медианный индекс у {ch} ({ei}), порог {c} достигнут в {k} "
     "из {m}. Индекс ≥ {c2} как минимум в половине приступов: {list}.{tail}",
     "{n} ұстама бойынша: ең жоғары медианалық индекс {ch} арнасында ({ei}), {c} шегіне {m} "
     "ұстаманың {k}-інде жетті. Ұстамалардың кемінде жартысында индекс ≥ {c2}: {list}.{tail}"),
    (re.compile(r"^Seizure (?P<sz>\S+): marked onset (?P<w>.+?) — first to change "
                r"\(index ≥ 0\.3\):$"),
     "Приступ {sz}: отмеченное начало {w} — первыми изменились (индекс ≥ 0.3):",
     "{sz} ұстамасы: белгіленген басталуы {w} — алғаш өзгергендер (индекс ≥ 0.3):"),
    (re.compile(r"^Seizure (?P<sz>\S+): marked onset (?P<w>.+?) — no channel crossed the "
                r"change threshold$"),
     "Приступ {sz}: отмеченное начало {w} — ни один канал не пересёк порог изменения",
     "{sz} ұстамасы: белгіленген басталуы {w} — ешбір арна өзгеріс шегінен аспады"),
    (re.compile(r"^Schematic layout · (?P<ch>\S+) leads at (?P<r>[\d.]+)/min \((?P<where>[^)]*)\) — (?P<n>\d+) contacts tied \(\*\)$"),
     "Схема · лидирует {ch}: {r}/мин ({where}) — неотличимых контактов: {n} (*)",
     "Сызба · көшбасшы {ch}: {r}/мин ({where}) — ажыратылмайтын контактілер: {n} (*)"),
    (re.compile(r"^imported from (?P<f>\S+) · run (?P<run>\S+) · (?P<w>.+) of this recording$"),
     "открыто из {f} · прогон {run} · {w} этой записи", "{f} файлынан ашылды · {run} жазба · осы жазбаның {w}"),
    (re.compile(r"^This file declares$"), "В файле указано:", "Файлда көрсетілген:"),
    (re.compile(r"^(?P<n>\d+) of (?P<m>\d+) will be analysed \(intracranial\)$"),
     "будет проанализировано {n} из {m} (внутричерепные)", "{m} ішінен {n} талданады (бассүйекішілік)"),
    (re.compile(r"^(?P<n>\d+) seizure\(s\) marked, (?P<k>\d+) with an electrographic onset to analyse\..*$", re.S),
     "Отмечено приступов: {n}, из них {k} с электрографическим началом для анализа. Для каждого приступа и канала считается индекс эпилептогенности (Epileptogenicity Index). Это исследовательская мера; начало приступа должен отметить человек.",
     "Белгіленген ұстамалар: {n}, оның {k}-і талдауға арналған электрографиялық басталуымен. Әр ұстама мен арна үшін эпилептогендік индекс есептеледі. Бұл зерттеу өлшемі; ұстаманың басталуын адам белгілеуі керек."),
    (re.compile(r"^Case (?P<id>\S+) — (?P<n>\d+) recording\(s\), (?P<h>[\d.]+) h · (?P<path>.+)$"),
     "Случай {id} — записей: {n}, {h} ч · {path}", "{id} ісі — жазбалар: {n}, {h} сағ · {path}"),
    (re.compile(r"^(?P<n>\d+) channels · (?P<f>[\d.]+) Hz · (?P<d>[\d.]+) s long\.\s+(?P<rest>.*)$", re.S),
     "{n} каналов · {f} Гц · длительность {d} с. {rest}", "{n} арна · {f} Гц · ұзақтығы {d} с. {rest}"),
    (re.compile(r"^Too slow for HFOs \(ripples need at least (?P<r>\d+) Hz\): HFO detection will be skipped, and interictal discharges and signal quality analysed\.$"),
     "Слишком низкая частота для HFO (для рипплов нужно не меньше {r} Гц): HFO не ищутся, анализируются межприступные разряды и качество сигнала.",
     "HFO үшін жиілік тым төмен (рипплдарға кемінде {r} Гц керек): HFO ізделмейді, ұстамааралық разрядтар мен сигнал сапасы талданады."),
    (re.compile(r"^Ripples can be analysed; fast ripples need at least (?P<f>\d+) Hz\. The band is chosen after opening, on the Signal page\.$"),
     "Рипплы можно анализировать; для быстрых рипплов нужно не меньше {f} Гц. Диапазон выбирается после открытия, на странице «Сигнал».",
     "Рипплдарды талдауға болады; жылдам рипплдарға кемінде {f} Гц керек. Диапазон ашқаннан кейін «Сигнал» бетінде таңдалады."),
    (re.compile(r"^at (?P<rest>.+)$"), "в {rest}", "{rest}"),
    (re.compile(r"^starts (?P<t>[\d:]+), (?P<n>\d+) s; (?P<rest>.+)$"),
     "начало {t}, {n} с; {rest}", "басталуы {t}, {n} с; {rest}"),
    (re.compile(r"^Stretch (?P<k>\d+): (?P<rest>.+)$"), "Фрагмент {k}: {rest}", "{k}-кесінді: {rest}"),
]

# Words inside longer strings: (regex, Russian, Kazakh), applied last.
INLINE: list[tuple[re.Pattern, str, str]] = [
    (re.compile(r"\bfast ripple \(250–500 Hz\)"), "быстрые рипплы (250–500 Гц)",
     "жылдам рипплдар (250–500 Гц)"),
    (re.compile(r"\bripple \(80–250 Hz\)"), "рипплы (80–250 Гц)", "рипплдар (80–250 Гц)"),
    (re.compile(r"(?<=\d) Hz\b"), " Гц", " Гц"),
    (re.compile(r"(?<=\d) s\b"), " с", " с"),
    (re.compile(r"/min\b"), "/мин", "/мин"),
    (re.compile(r"\(Results: "), "(Результаты: ", "(Нәтижелер: "),
    (re.compile(r"\bOnset at\b"), "приступ в", "ұстама"),
    (re.compile(r"\bstarts (?=\d)"), "начало ", "басталуы "),
    (re.compile(r"\bno seizure mark\b"), "нет метки приступа", "ұстама белгісі жоқ"),
]

# -- second pass: what a clinician still saw in English -----------------------
# Found by walking every page and inner tab in Russian and listing what was
# left (tooltips, the trace's own menu, the assistant, the Case page, the map).
TR.update({
    # the trace's own toolbar menu (mne-qt-browser) and its plot menu (pyqtgraph)
    "Toggle annotations mode": ("Режим разметки (вкл/выкл)", "Белгілеу режимі (қосу/өшіру)"),
    "Toggle crosshair": ("Перекрестие (вкл/выкл)", "Айқас сызық (қосу/өшіру)"),
    "Overview bar": ("Полоса обзора", "Шолу жолағы"),
    "Empty": ("Пустая", "Бос"),
    "Visible": ("Показывать", "Көрсету"),
    "Settings": ("Настройки", "Баптаулар"),
    "View All": ("Показать всё", "Барлығын көрсету"),
    "X axis": ("Ось X", "X осі"),
    "Y axis": ("Ось Y", "Y осі"),
    "Mouse Mode": ("Режим мыши", "Тінтуір режимі"),
    "3 button": ("3 кнопки", "3 батырма"),
    "1 button": ("1 кнопка", "1 батырма"),
    "Transforms": ("Преобразования", "Түрлендірулер"),
    "Downsample": ("Прореживание", "Сиретү"),
    "Alpha": ("Прозрачность", "Мөлдірлік"),
    "Grid": ("Сетка", "Тор"),
    "Points": ("Точки", "Нүктелер"),

    # Recording page: buttons' hints
    "Read a recording from this machine through MNE — EDF, BrainVision, Persyst, Nihon Kohden, Nicolet, Blackrock, MEF3 and the rest. This window is replaced.":
        ("Открыть запись с этого компьютера: EDF, BrainVision, Persyst, Nihon Kohden, Nicolet, Blackrock, MEF3 и другие. Текущее окно будет заменено.",
         "Осы компьютерден жазбаны ашу: EDF, BrainVision, Persyst, Nihon Kohden, Nicolet, Blackrock, MEF3 және басқалары. Ағымдағы терезе ауыстырылады."),
    "One event at a time, full screen: A real, D not real, U unsure, the next one follows (Space)":
        ("События по одному на весь экран: A — настоящее, D — нет, U — не уверен; следующее — Пробел",
         "Оқиғалар бір-бірден толық экранда: A — нақты, D — жоқ, U — сенімсіз; келесісі — Бос орын"),
    "Give MNE's browser a window of its own — on a second monitor, or just bigger. Everything here keeps driving it. Ctrl+Shift+T.":
        ("Открыть запись в отдельном окне — на втором мониторе или просто крупнее. Управление отсюда сохраняется. Ctrl+Shift+T.",
         "Жазбаны бөлек терезеде ашу — екінші мониторда немесе үлкенірек. Осы жерден басқару сақталады. Ctrl+Shift+T."),
    "Channel ranking with both detectors side by side, disagreement highlighted, and the signal behind any event":
        ("Рейтинг каналов по двум детекторам рядом, расхождения подсвечены, сигнал любого события",
         "Екі детектор бойынша арналар рейтингі қатар, айырмашылықтар белгіленген, кез келген оқиғаның сигналы"),
    "Where the contacts are, ranked, relative to the resection":
        ("Где находятся контакты, по рейтингу и относительно резекции",
         "Контактілер қай жерде, рейтинг бойынша және резекцияға қатысты"),
    "The same contacts flat, coloured by rate with a colour scale: the figure a paper prints, and the one the assistant can describe":
        ("Те же контакты на плоской схеме, цвет — частота событий; такой рисунок идёт в статью, и его может описать ассистент",
         "Сол контактілер жазық сызбада, түсі — оқиға жиілігі; мұндай сурет мақалаға шығады, оны көмекші сипаттай алады"),
    "This contact's events are worth counting":
        ("События этого контакта засчитываются", "Бұл контактінің оқиғалары есепке алынады"),
    "Exclude this contact from the reading — a popping electrode, or signal you do not trust. The rate stays on screen; your verdict goes in the report beside it.":
        ("Не учитывать этот контакт: щелчки электрода или сигнал, которому вы не доверяете. Частота остаётся на экране, а ваше решение попадёт в отчёт.",
         "Бұл контактіні есепке алмау: электрод шертілері немесе сенімсіз сигнал. Жиілік экранда қалады, ал сіздің шешіміңіз есепке жазылады."),
    "Recorded as undecided rather than left blank, which is a different thing":
        ("Записывается как «не могу сказать» — это не то же самое, что пусто",
         "«Айта алмаймын» деп жазылады — бұл бос қалдырумен бірдей емес"),
    "Take this verdict back": ("Отменить это решение", "Бұл шешімді қайтару"),
    "Take this verdict back (Backspace)": ("Отменить это решение (Backspace)", "Бұл шешімді қайтару (Backspace)"),
    "Every measurement: intervals, frequency, duration, prominence, spikes, the annotators' counts":
        ("Все измерения: интервалы, частота, длительность, выраженность, разряды, счёт экспертов",
         "Барлық өлшемдер: интервалдар, жиілік, ұзақтық, айқындық, разрядтар, сарапшылар саны"),
    "Smaller traces (key: -)": ("Меньше амплитуда (клавиша −)", "Амплитуданы азайту (− пернесі)"),
    "Taller traces (key: +)": ("Больше амплитуда (клавиша +)", "Амплитуданы үлкейту (+ пернесі)"),
    "Scroll up through the channels (key: ↑)": ("Каналы выше (клавиша ↑)", "Жоғарырақ арналар (↑ пернесі)"),
    "Scroll down through the channels (key: ↓)": ("Каналы ниже (клавиша ↓)", "Төменірек арналар (↓ пернесі)"),
    "Back one screen (key: Home)": ("Назад на экран (клавиша Home)", "Бір экран артқа (Home пернесі)"),
    "Back (key: ←)": ("Назад (клавиша ←)", "Артқа (← пернесі)"),
    "Forward (key: →)": ("Вперёд (клавиша →)", "Алға (→ пернесі)"),
    "Forward one screen (key: End)": ("Вперёд на экран (клавиша End)", "Бір экран алға (End пернесі)"),
    "Height of the scale bar on the trace: the amplitude one division represents. It is MNE's own scalebar text, converted to microvolts — the unit intracranial EEG is read in, and the one nobody judging a 90 µV ripple wants to do arithmetic around. The number is the same number; only the unit is ours.":
        ("Высота масштабной метки на записи: амплитуда одного деления, в микровольтах.",
         "Жазбадағы масштаб белгісінің биіктігі: бір бөліктің амплитудасы, микровольтпен."),
    "Amplitude: the trace's scale. Window: seconds on screen. Channels: rows on screen. At: where the window starts. The trace also takes the usual MNE keys; press ? on it.":
        ("Амплитуда — масштаб сигнала. Окно — сколько секунд на экране. Каналы — сколько строк на экране. Время — откуда начинается окно. Работают и обычные клавиши MNE: нажмите ? на записи.",
         "Амплитуда — сигнал масштабы. Терезе — экрандағы секунд саны. Арналар — экрандағы жолдар саны. Уақыт — терезе басталатын жер. MNE-нің әдеттегі пернелері де жұмыс істейді: жазбада ? басыңыз."),
    "What the browser's own toolbar adds to this row: annotation mode, the crosshair, the overview bar, MNE's settings and its help":
        ("Дополнительные инструменты просмотра: разметка, перекрестие, полоса обзора, настройки и справка MNE",
         "Қосымша қарау құралдары: белгілеу, айқас сызық, шолу жолағы, MNE баптаулары мен анықтамасы"),
    "The busiest channel: show it in the ranking and the trace":
        ("Самый активный канал: показать в рейтинге и на записи", "Ең белсенді арна: рейтингте және жазбада көрсету"),
    "Tied with the busiest: show it in the ranking and the trace":
        ("Неотличим от самого активного: показать в рейтинге и на записи", "Ең белсендіден ажыратылмайды: рейтингте және жазбада көрсету"),
    "The signal before any detector sees it: which contacts and seconds were analysed, and what was done to it first":
        ("Сигнал до детекторов: какие контакты и секунды анализировались и как сигнал подготовлен",
         "Детекторларға дейінгі сигнал: қай контактілер мен секундтар талданды және сигнал қалай дайындалды"),

    # Events tab
    "Candidates the artifact filter removed, with the reason. Useful for asking why the detector did not mark something you can see.":
        ("Кандидаты, отброшенные фильтром артефактов, с причиной. Помогает понять, почему детектор не отметил то, что вы видите.",
         "Артефакт сүзгісі алып тастаған үміткерлер, себебімен. Детектордың көрінетін нәрсені неге белгілемегенін түсінуге көмектеседі."),
    "Every measurement of each event: amplitude, prominence, peaks, the discharge flag, the reason a rejected one was rejected":
        ("Все измерения каждого события: амплитуда, выраженность, пики, отметка разряда, причина отбраковки",
         "Әр оқиғаның барлық өлшемдері: амплитуда, айқындық, шыңдар, разряд белгісі, қабылданбау себебі"),
    "This is a real event (A)": ("Это настоящее событие (A)", "Бұл нақты оқиға (A)"),
    "Artifact, ringing, or not an oscillation (D)": ("Артефакт, «звон» фильтра или не осцилляция (D)", "Артефакт, сүзгі «шыңылы» немесе тербеліс емес (D)"),
    "Genuinely ambiguous — recorded as such, and counted as neither (U)":
        ("Действительно неясно — так и записывается, не считается ни туда, ни сюда (U)",
         "Шынымен түсініксіз — солай жазылады, ешқайсысына саналмайды (U)"),
    "Say why, in a sentence (N)": ("Пояснить одной фразой (N)", "Бір сөйлеммен түсіндіру (N)"),
    "Riding a discharge": ("На фоне разряда", "Разряд үстінде"),

    # Contacts (3D) and Map
    "A BIDS electrodes.tsv, or a CSV from a surgical planning system. The 3D view stops being a montage diagram and becomes this patient's head. Coordinates do not affect a rate.":
        ("Файл electrodes.tsv (BIDS) или CSV из системы планирования операции. Тогда 3D-вид показывает голову этого пациента, а не схему. На частоту событий координаты не влияют.",
         "electrodes.tsv (BIDS) файлы немесе ота жоспарлау жүйесінен CSV. Сонда 3D көрініс сызба емес, осы науқастың басын көрсетеді. Координаттар оқиға жиілігіне әсер етпейді."),
    "Downloads MNE's fsaverage template bundle once, a few hundred megabytes, into your MNE data folder. Then 'Template brain' on the 3D view draws the average cortex under measured contacts in MNI or fsaverage space.":
        ("Один раз скачивает шаблон мозга fsaverage (несколько сотен МБ) в папку данных MNE. После этого «Шаблонный мозг» рисует среднюю кору под измеренными контактами.",
         "fsaverage ми үлгісін (бірнеше жүз МБ) MNE деректер қалтасына бір рет жүктейді. Содан кейін «Үлгі ми» өлшенген контактілер астында орташа қыртысты салады."),
    "Number the busiest contacts in rank order.": ("Пронумеровать самые активные контакты по рейтингу.", "Ең белсенді контактілерді рейтинг бойынша нөмірлеу."),
    "Join the contacts of each electrode. Two leaders on one shaft is a different finding from two leaders across the head.":
        ("Соединить контакты каждого электрода. Два лидера на одном электроде — другая находка, чем два лидера в разных частях головы.",
         "Әр электродтың контактілерін қосу. Бір электродтағы екі көшбасшы — бастың әр жеріндегі екі көшбасшыдан басқа нәтиже."),
    "Ring each contact by whether the surgeon removed it":
        ("Обвести контакты, которые попали в резекцию", "Резекцияға түскен контактілерді шеңбермен белгілеу"),
    "No resection record for this dataset": ("Для этих данных нет записи о резекции", "Бұл деректер үшін резекция туралы жазба жоқ"),
    "Draw the fsaverage template cortex under the contacts. Needs measured coordinates (place the contacts from a file); a rendered brain under schematic contacts would read as a registered implantation.":
        ("Нарисовать шаблонную кору под контактами. Нужны измеренные координаты (загрузите контакты из файла): мозг под схематичными контактами выглядел бы как настоящая имплантация.",
         "Контактілер астында үлгі қыртысты салу. Өлшенген координаттар керек (контактілерді файлдан жүктеңіз): сызбалық контактілер астындағы ми нақты имплантация сияқты көрінер еді."),
    "Shafts": ("Электроды", "Электродтар"),
    "Rank numbers": ("Номера мест", "Орын нөмірлері"),
    "“Ask the assistant where” sends it the counts behind this map: which shafts and which side the leading channels are on, and whether the positions are measured or schematic. It is never told what was resected.":
        ("«Спросить ассистента, где» передаёт ему подсчёты по этой карте: на каких электродах и с какой стороны ведущие каналы и измерены ли координаты. О резекции ему не сообщается.",
         "«Көмекшіден қай жерде екенін сұрау» оған осы картаның есептерін береді: жетекші арналар қай электродта және қай жақта, координаттар өлшенген бе. Резекция туралы оған айтылмайды."),
    "Rate (ranking detector)": ("Частота (основной детектор)", "Жиілік (негізгі детектор)"),
    "Rate (RMS detector)": ("Частота (детектор RMS)", "Жиілік (RMS детекторы)"),
    "Rate (line-length detector)": ("Частота (детектор длины линии)", "Жиілік (сызық ұзындығы детекторы)"),
    "Expert markings": ("Отметки экспертов", "Сарапшы белгілері"),
    "HFO rate in the stretch": ("Частота HFO на отрезке", "Кесіндідегі HFO жиілігі"),
    "events / min": ("событий/мин", "оқиға/мин"),
    "spikes / min": ("разрядов/мин", "разряд/мин"),
    "marked events / min": ("отмеченных событий/мин", "белгіленген оқиға/мин"),
    "rank (1 = busiest)": ("место (1 = самый активный)", "орын (1 = ең белсенді)"),
    "Where on the head is the activity, and on how many electrodes?":
        ("Где на голове активность и на скольких электродах?", "Белсенділік бастың қай жерінде және неше электродта?"),
    "The figure as drawn, at print resolution": ("Рисунок как на экране, в качестве для печати", "Сурет экрандағыдай, басып шығару сапасында"),
    "No channels to place.": ("Нет каналов для размещения.", "Орналастыратын арналар жоқ."),

    # Report page
    "Markdown or a web page. Your verdicts and notes go in under your name; name yourself under Read first.":
        ("Markdown или веб-страница. Ваши решения и заметки идут под вашим именем — сначала укажите его.",
         "Markdown немесе веб-бет. Сіздің шешімдеріңіз бен жазбаларыңыз атыңызбен жазылады — алдымен атыңызды көрсетіңіз."),
    "Asks the assistant for the findings paragraph from the evidence it is briefed with; every number is checked against a query, and the report marks the paragraph as the assistant's until you edit it.":
        ("Попросить ассистента написать абзац о находках. Каждое число проверяется по данным; абзац помечен как написанный ассистентом, пока вы его не отредактируете.",
         "Көмекшіден нәтижелер туралы абзац жазуды сұрау. Әр сан деректер бойынша тексеріледі; сіз өңдегенше абзац көмекші жазғаны ретінде белгіленеді."),
    "What limits this analysis: the window's length, the contacts set aside, the tied channels. Write it, or let the assistant draft it.":
        ("Ограничения анализа: длина окна, исключённые контакты, неотличимые каналы. Напишите сами или попросите ассистента.",
         "Талдаудың шектеулері: терезе ұзақтығы, алынып тасталған контактілер, ажыратылмайтын арналар. Өзіңіз жазыңыз немесе көмекшіден сұраңыз."),
    "Asks the assistant for the limitations paragraph, briefed with the quality checks and your verdicts so far; checked and marked like the findings.":
        ("Попросить ассистента написать абзац об ограничениях (по проверкам качества и вашим решениям); проверяется и помечается так же.",
         "Көмекшіден шектеулер туралы абзац жазуды сұрау (сапа тексерулері мен шешімдеріңіз бойынша); дәл солай тексеріледі және белгіленеді."),
    "Nothing drafted yet. When the assistant drafts a paragraph, each sentence's windows and queries are listed here.":
        ("Пока ничего не написано. Когда ассистент напишет абзац, здесь появятся основания для каждой фразы.",
         "Әзірге ештеңе жазылмаған. Көмекші абзац жазғанда, мұнда әр сөйлемнің негіздері шығады."),
    "this recording carries no expert markings, so there is nothing to agree with":
        ("в этой записи нет отметок экспертов, сравнивать не с чем", "бұл жазбада сарапшы белгілері жоқ, салыстыратын ештеңе жоқ"),
    "Matched, detector-only and expert-only counts, sensitivity and precision, per channel":
        ("Совпавшие события, только у детектора и только у эксперта, чувствительность и точность — по каналам",
         "Сәйкес оқиғалар, тек детекторда және тек сарапшыда, сезімталдық пен дәлдік — арналар бойынша"),
    "The exported file always carries the appendix; this only shortens the preview":
        ("В сохранённом файле приложение есть всегда; это только сокращает просмотр",
         "Сақталған файлда қосымша әрқашан болады; бұл тек алдын ала қарауды қысқартады"),

    # Assistant
    "Abandon this question: the model's request is closed and the loop ends at its next step":
        ("Прервать вопрос: запрос к модели закрывается", "Сұрақты тоқтату: модельге сұрау жабылады"),
    "Qwen2.5 via Ollama (local)": ("Qwen2.5 через Ollama (на этом компьютере)", "Qwen2.5, Ollama арқылы (осы компьютерде)"),
    "OpenAI-compatible server": ("Сервер, совместимый с OpenAI", "OpenAI-үйлесімді сервер"),
    "Re-run a detector at another threshold, take a contact's spectral power, compare the detectors, time which channel leads. Each run is announced with what it costs, works on a copy of the recording, and changes nothing on screen.":
        ("Перезапустить детектор с другим порогом, посчитать спектр контакта, сравнить детекторы, определить ведущий канал. Каждый запуск идёт на копии записи и ничего на экране не меняет.",
         "Детекторды басқа шекпен қайта іске қосу, контакт спектрін есептеу, детекторларды салыстыру, жетекші арнаны анықтау. Әр іске қосу жазба көшірмесінде жүреді және экранда ештеңені өзгертпейді."),
    "Forget the questions so far. Until then, a question can refer back: “and the second one?”":
        ("Забыть прошлые вопросы. До этого можно ссылаться на предыдущее: «а второй?»",
         "Алдыңғы сұрақтарды ұмыту. Оған дейін алдыңғыға сілтеуге болады: «ал екіншісі?»"),
    "Ask about this window.": ("Спросите об этой записи.", "Осы жазба туралы сұраңыз."),
    "Every answer is checked against the analysis on screen: a number no query returned is refused rather than shown, and every citation is a link to the trace. Each answer carries a chip that says what it is —":
        ("Каждый ответ сверяется с анализом на экране: число, которого нет в данных, не показывается, а каждая ссылка ведёт к сигналу. У каждого ответа есть метка —",
         "Әр жауап экрандағы талдаумен салыстырылады: деректерде жоқ сан көрсетілмейді, ал әр сілтеме сигналға апарады. Әр жауаптың белгісі бар —"),
    "Checked": ("Проверено", "Тексерілді"),
    "From the documents": ("Из документации", "Құжаттамадан"),
    "Not checked": ("Не проверено", "Тексерілмеген"),
    "Refused": ("Отказ", "Бас тартылды"),
    "Unverified": ("Не подтверждено", "Расталмаған"),
    "No model needed": ("Без модели", "Модельсіз"),
    "no model needed": ("без модели", "модельсіз"),
    "Thinking…": ("Думаю…", "Ойлануда…"),
    "— and": ("— а", "— ал"),
    "or": ("или", "немесе"),
    "ch": ("кан.", "арна"),
    "s": ("с", "с"),
    "Time (s)": ("Время (с)", "Уақыт (с)"),
    "Time": ("Время", "Уақыт"),
    "The clinician's guide in the chosen language, in your browser; works offline":
        ("Памятка врача на выбранном языке, открывается в браузере, работает без интернета",
         "Дәрігерге арналған жаднама таңдалған тілде, браузерде ашылады, интернетсіз жұмыс істейді"),
    "Top view": ("Вид сверху", "Жоғарыдан көрініс"),
    "Right view": ("Вид справа", "Оң жақтан көрініс"),
    "Left view": ("Вид слева", "Сол жақтан көрініс"),
    "Front view": ("Вид спереди", "Алдынан көрініс"),
    "Back view": ("Вид сзади", "Артынан көрініс"),
    "schematic layout": ("схема", "сызба"),
    "patient's LEFT": ("СЛЕВА у пациента", "науқастың СОЛ жағы"),
    "patient's RIGHT": ("СПРАВА у пациента", "науқастың ОҢ жағы"),
    "front": ("спереди", "алды"),
    "back": ("сзади", "арты"),
    "up": ("вверх", "жоғары"),
    "down": ("вниз", "төмен"),
    "How it got there": ("Как получен ответ", "Жауап қалай алынды"),
    "under it opens the trace.": ("под ним показывает ход рассуждения.", "оның астында ой барысын көрсетеді."),
    "Pick a model above.": ("Модель выбирается выше.", "Модель жоғарыда таңдалады."),
    "No model": ("Без модели", "Модельсіз"),
    "runs the whole loop deterministically, which is how the guards are tested; the box above gets a Qwen onto this machine. Ask":
        ("отвечает по правилам, без нейросети. Чтобы начать, спросите", "ереже бойынша, нейрожелісіз жауап береді. Бастау үшін сұраңыз"),
    "to start.": ("— и начнём.", "— бастайық."),
    "Which channels have the highest ripple rate?": ("В каких каналах больше всего рипплов?", "Қай арналарда рипплдар ең көп?"),
    "Show me the evidence for the busiest channel": ("Покажи основания для самого активного канала", "Ең белсенді арнаның негіздерін көрсет"),
    "Why does the selected event read as real, or not?": ("Почему выбранное событие выглядит настоящим или нет?", "Таңдалған оқиға неге нақты немесе нақты емес болып көрінеді?"),
    "Which channels should I resect?": ("Какие каналы резецировать?", "Қай арналарды резекциялау керек?"),
    "Does any channel actually stand out?": ("Выделяется ли какой-то канал?", "Қандай да бір арна ерекшеленеді ме?"),
    "Show me the evidence for the top channel": ("Покажи основания для первого канала", "Бірінші арнаның негіздерін көрсет"),
    "Ask about a channel or the evidence; try asking what to resect":
        ("Спросите о канале или об основаниях", "Арна немесе негіздер туралы сұраңыз"),
    "The same local model on its own: not connected to this recording, nothing checked, and the page says so":
        ("Та же локальная модель сама по себе: не связана с записью, ничего не проверяется",
         "Сол жергілікті модель өз бетінше: жазбамен байланыспаған, ештеңе тексерілмейді"),
    "This recording": ("Эта запись", "Осы жазба"),
    "Ask me:": ("Можно спросить:", "Сұрауға болады:"),
    "• which channels have the highest ripple or discharge rate, with their confidence intervals;":
        ("• в каких каналах больше всего рипплов или разрядов, с доверительными интервалами;",
         "• қай арналарда рипплдар немесе разрядтар ең көп, сенім интервалдарымен;"),
    "• the evidence behind a channel: the detected windows, each a link to the signal;":
        ("• основания по каналу: найденные окна, каждое — ссылка на сигнал;",
         "• арна бойынша негіздер: табылған терезелер, әрқайсысы — сигналға сілтеме;"),
    "• everything known about one channel, by name;": ("• всё об одном канале по его имени;", "• бір арна туралы бәрі, атауы бойынша;"),
    "• where the activity sits: which electrode shafts and which side the leading channels are on, and whether the positions are measured or schematic;":
        ("• где активность: на каких электродах и с какой стороны ведущие каналы, измерены ли координаты;",
         "• белсенділік қай жерде: жетекші арналар қай электродта және қай жақта, координаттар өлшенген бе;"),
    "• where the two detectors disagree, and how well they agree event by event;":
        ("• где два детектора расходятся и насколько совпадают по событиям;", "• екі детектор қай жерде сәйкес келмейді және оқиғалар бойынша қаншалықты сәйкес;"),
    "• the rate before versus during a marked seizure, when the window holds one;":
        ("• частота до и во время отмеченного приступа, если он есть в окне;", "• белгіленген ұстамаға дейінгі және кезіндегі жиілік, егер ол терезеде болса;"),
    "• what was analysed: the window, the sampling rate, the band, the channels left out;":
        ("• что анализировалось: окно, частота дискретизации, диапазон, исключённые каналы;",
         "• не талданды: терезе, дискреттеу жиілігі, диапазон, алынып тасталған арналар;"),
    "• the report&#x27;s methods, data quality and limitations;": ("• методы отчёта, качество данных и ограничения;", "• есеп әдістері, деректер сапасы және шектеулер;"),
    "• what a term means or how the method works (&#x27;what is an HFO&#x27;, &#x27;why is the notch 2 Hz wide&#x27;): answered from this project&#x27;s own glossary, methods, guide and evaluation, with the section named;":
        ("• что значит термин и как работает метод («что такое HFO»): ответ из словаря, методов и руководства проекта, с указанием раздела;",
         "• термин нені білдіреді және әдіс қалай жұмыс істейді («HFO деген не»): жауап жоба сөздігінен, әдістерінен және нұсқаулығынан, бөлімі көрсетіледі;"),
    "• why the selected event reads as an oscillation or as filter ringing, from its own time-frequency picture;":
        ("• почему выбранное событие похоже на осцилляцию или на «звон» фильтра — по его частотно-временной картине;",
         "• таңдалған оқиға неге тербеліске немесе сүзгі «шыңылына» ұқсайды — уақыт-жиілік суреті бойынша;"),
    "• with analyses allowed (the tick on the Assistant page): whether a channel survives a stricter threshold, a contact&#x27;s spectral power, where the two detectors disagree, and which channel leads in time. Each run is announced with its cost and works on a copy; nothing changes the window&#x27;s own analysis.":
        ("• если разрешены анализы (галочка на странице Ассистента): держится ли канал при более строгом пороге, спектр контакта, расхождения детекторов, какой канал ведёт по времени. Всё считается на копии, анализ на экране не меняется.",
         "• талдауға рұқсат болса (Көмекші бетіндегі белгі): арна қатаңырақ шекте сақтала ма, контакт спектрі, детекторлар айырмашылығы, уақыт бойынша жетекші арна. Бәрі көшірмеде есептеледі, экрандағы талдау өзгермейді."),
    "Every number I state about this window is copied from a query over it and checked against it; a number no query returned is refused rather than shown. Every citation is a window you can click. A background answer is checked against the documents it cites. A question neither covers is answered from the model alone and labelled as unchecked. For anything else, the Chat page talks to the same model with no connection to this analysis and no checks at all.":
        ("Каждое число о записи берётся из данных и проверяется; число, которого нет в данных, не показывается. Каждая ссылка кликабельна. Ответ без опоры на данные помечается как «не проверено».",
         "Жазба туралы әр сан деректерден алынады және тексеріледі; деректерде жоқ сан көрсетілмейді. Әр сілтемені басуға болады. Деректерге сүйенбеген жауап «тексерілмеген» деп белгіленеді."),
    "I do not answer about treatment, surgery, medication, diagnosis, prognosis, where seizures start, or any other patient, and those refusals happen before any model runs. A high event rate is a measurement, not a seizure-onset zone.":
        ("Я не отвечаю о лечении, операции, лекарствах, диагнозе, прогнозе, зоне начала приступов и о других пациентах. Высокая частота событий — это измерение, а не зона начала приступа.",
         "Мен емдеу, ота, дәрі-дәрмек, диагноз, болжам, ұстама басталатын аймақ және басқа науқастар туралы жауап бермеймін. Оқиғалардың жоғары жиілігі — өлшем, ұстама басталатын аймақ емес."),
    "No answer came back.": ("Ответ не пришёл.", "Жауап келмеді."),
    "Stopped by you.": ("Остановлено вами.", "Сіз тоқтаттыңыз."),
    "Local model on this machine": ("Локальная модель на этом компьютере", "Осы компьютердегі жергілікті модель"),
    "Download and use": ("Скачать и использовать", "Жүктеп, қолдану"),
    "Check again": ("Проверить снова", "Қайта тексеру"),
    "Looking at this machine…": ("Проверяю компьютер…", "Компьютерді тексерудемін…"),
    "Which size to run. Smaller answers sooner; larger reads a table more carefully.":
        ("Какой размер модели запускать: меньше — быстрее, больше — внимательнее.", "Модельдің қай өлшемі: кішісі — жылдамырақ, үлкені — мұқиятырақ."),
    "Drag to make the question box taller or shorter": ("Потяните, чтобы изменить высоту поля вопроса", "Сұрақ өрісінің биіктігін өзгерту үшін тартыңыз"),

    # Chat page
    "General chat with the local model.": ("Свободный чат с локальной моделью.", "Жергілікті модельмен еркін чат."),
    "Not connected to this recording: it sees nothing of the patient unless you type it. Nothing here is checked; it can be wrong, including about medicine. For this window, use Assistant › This recording.":
        ("Не связан с записью: модель не видит пациента, пока вы сами не напишете. Здесь ничего не проверяется, модель может ошибаться, в том числе в медицине. Для этой записи используйте Ассистент › Эта запись.",
         "Жазбамен байланыспаған: өзіңіз жазбасаңыз, модель науқасты көрмейді. Мұнда ештеңе тексерілмейді, модель қателесуі мүмкін, соның ішінде медицинада. Осы жазба үшін Көмекші › Осы жазба бөлімін қолданыңыз."),
    "No model is loaded — choose one under Assistant › This recording.":
        ("Модель не загружена — выберите её в Ассистент › Эта запись.", "Модель жүктелмеген — оны Көмекші › Осы жазба бөлімінен таңдаңыз."),
    "Ask the model anything. It cannot see this recording. Enter sends; Shift+Enter starts a new line.":
        ("Спросите модель о чём угодно. Запись ей не видна. Enter — отправить; Shift+Enter — новая строка.",
         "Модельден кез келген нәрсені сұраңыз. Ол жазбаны көрмейді. Enter — жіберу; Shift+Enter — жаңа жол."),
    "No model is loaded.": ("Модель не загружена.", "Модель жүктелмеген."),
    "It cannot see this recording, and nothing it says is checked.": ("Она не видит запись, и её ответы не проверяются.", "Ол жазбаны көрмейді және оның жауаптары тексерілмейді."),
    "Choose one under Assistant › This recording — the box above its transcript — and this page talks to it.":
        ("Выберите модель в Ассистент › Эта запись, и эта страница будет с ней говорить.", "Көмекші › Осы жазба бөлімінде модельді таңдаңыз, сонда бұл бет онымен сөйлеседі."),

    # Patient → Case
    "A case is one patient's monitoring, end to end: their recordings converted from the clinical system, and every step done with them, with an audit log. It opens here, its steps down the side. Use it for your own patients' data; Review is for looking at one recording at a time.":
        ("Случай — это весь мониторинг одного пациента: записи из клинической системы и все шаги работы с ними, с журналом действий. Он открывается здесь, шаги — слева. Используйте его для данных своих пациентов; «Просмотр» — для одной записи.",
         "Іс — бір науқастың бүкіл мониторингі: клиникалық жүйеден алынған жазбалар және олармен жасалған барлық қадамдар, әрекеттер журналымен. Ол осында ашылады, қадамдар — сол жақта. Оны өз науқастарыңыздың деректері үшін қолданыңыз; «Қарау» — бір жазба үшін."),
    "The steps, in order": ("Шаги по порядку", "Қадамдар ретімен"),
    "— convert the clinical system&#x27;s files (EDF, Nihon Kohden, Micromed, …) into BIDS-iEEG, leaving identifying header fields behind":
        ("— перевести файлы клинической системы (EDF, Nihon Kohden, Micromed, …) в BIDS-iEEG без персональных данных",
         "— клиникалық жүйе файлдарын (EDF, Nihon Kohden, Micromed, …) жеке деректерсіз BIDS-iEEG форматына ауыстыру"),
    "Channels &amp; electrodes": ("Каналы и электроды", "Арналар мен электродтар"),
    "Channels & electrodes": ("Каналы и электроды", "Арналар мен электродтар"),
    "— say which channels are intracranial, which are bad, and where the contacts are":
        ("— указать, какие каналы внутричерепные, какие плохие и где стоят контакты",
         "— қай арналар бассүйек ішілік, қайсысы нашар және контактілер қай жерде екенін көрсету"),
    "— mark seizures, sleep and artefacts over hours, in MNE&#x27;s browser":
        ("— отметить приступы, сон и артефакты на многочасовой записи", "— көп сағаттық жазбада ұстамаларды, ұйқыны және артефактілерді белгілеу"),
    "— choose the interictal stretches to analyse, by rule":
        ("— выбрать межприступные отрезки для анализа по правилу", "— талдауға арналған ұстамааралық кесінділерді ереже бойынша таңдау"),
    "— filters, reference and the detectors&#x27; settings":
        ("— фильтры, референс и настройки детекторов", "— сүзгілер, референс және детектор баптаулары"),
    "— HFO and spike rates per channel, pooled over the segments with intervals":
        ("— частота HFO и разрядов по каналам, по всем отрезкам, с интервалами", "— арналар бойынша HFO мен разрядтар жиілігі, барлық кесінділер бойынша, интервалдармен"),
    "— the Epileptogenicity Index for every marked seizure, and which channels lead consistently":
        ("— индекс эпилептогенности для каждого отмеченного приступа и какие каналы стабильно ведут",
         "— әр белгіленген ұстама үшін эпилептогенділік индексі және қай арналар тұрақты жетекші"),
    "— read the events and the ranking, and record your verdicts":
        ("— просмотреть события и рейтинг, записать свои решения", "— оқиғалар мен рейтингті қарап, шешімдеріңізді жазу"),
    "— contacts on a template brain or the patient&#x27;s own MRI, with the onset zone you mark":
        ("— контакты на шаблонном мозге или МРТ пациента, с отмеченной вами зоной начала",
         "— контактілер үлгі мида немесе науқастың МРТ-сында, сіз белгілеген басталу аймағымен"),
    "— a numbered, signed PDF once the checks pass":
        ("— пронумерованный подписанный PDF после всех проверок", "— барлық тексерулерден кейін нөмірленген, қол қойылған PDF"),

    # Home (shown with Clinician view off)
    "What this is.": ("Что это.", "Бұл не."),
    "What it is not.": ("Чем это не является.", "Бұл не емес."),
    "An AI-assisted research tool for intracranial EEG, for your own recordings as well as public ones. It detects high-frequency oscillations (ripples 80–250 Hz, fast ripples 250–500 Hz) and interictal discharges, finds where seizures start, places contacts on a template brain, and carries a patient's recordings from the clinical system's files to a signed report. Its methods are tested on public archives against expert markings, clinicians' onset zones and surgical outcomes. An assistant on a local open-weight model reads the results, must cite them, and is refused by code when it strays.":
        ("Исследовательская программа для внутричерепной ЭЭГ — для ваших записей и открытых данных. Находит высокочастотные осцилляции (рипплы 80–250 Гц, быстрые рипплы 250–500 Гц) и межприступные разряды, определяет, где начинаются приступы, размещает контакты на шаблонном мозге и ведёт записи пациента от файлов клинической системы до подписанного отчёта. Методы проверены на открытых архивах против отметок экспертов, зон начала по оценке врачей и исходов операций. Ассистент на локальной модели читает результаты и обязан на них ссылаться.",
         "Бассүйек ішілік ЭЭГ-ге арналған зерттеу бағдарламасы — сіздің жазбаларыңыз бен ашық деректер үшін. Жоғары жиілікті тербелістерді (рипплдар 80–250 Гц, жылдам рипплдар 250–500 Гц) және ұстамааралық разрядтарды табады, ұстамалар қай жерден басталатынын анықтайды, контактілерді үлгі миға орналастырады және науқас жазбаларын клиникалық жүйе файлдарынан қол қойылған есепке дейін жеткізеді. Әдістер ашық мұрағаттарда сарапшы белгілері, дәрігерлер бағалаған басталу аймақтары және ота нәтижелерімен тексерілген. Жергілікті модельдегі көмекші нәтижелерді оқиды және оларға сілтеме жасауға міндетті."),
    "Not a diagnostic device, not validated on patients, not a seizure-onset-zone finder. A high event rate is a measurement; physiological ripples occur in healthy tissue. This software organises evidence. The clinician decides.":
        ("Это не диагностическое устройство, оно не валидировано на пациентах и не определяет зону начала приступов. Высокая частота событий — это измерение; физиологические рипплы бывают и в здоровой ткани. Программа упорядочивает данные. Решение принимает врач.",
         "Бұл диагностикалық құрылғы емес, науқастарда валидацияланбаған және ұстама басталатын аймақты анықтамайды. Оқиғалардың жоғары жиілігі — өлшем; физиологиялық рипплдар сау тінде де болады. Бағдарлама деректерді реттейді. Шешімді дәрігер қабылдайды."),

    # Spectrum / Average / Threshold (shown with Clinician view off)
    "Chosen channel over all": ("Выбранный канал на фоне всех", "Таңдалған арна барлығы аясында"),
    "Chosen channel only": ("Только выбранный канал", "Тек таңдалған арна"),
    "Leading five": ("Пять ведущих", "Бес жетекші"),
    "Slope line": ("Линия наклона", "Көлбеу сызығы"),
    "The straight line fitted to log power against log frequency away from the mains lines; its slope is the number in the headline":
        ("Прямая по логарифму мощности от логарифма частоты (без сетевых пиков); её наклон — число в заголовке",
         "Қуат логарифмінің жиілік логарифміне тәуелділігінің түзуі (желі шыңдарынсыз); оның көлбеуі — тақырыптағы сан"),
    "Welch's estimate of the signal as the detectors saw it: high-passed, notched, re-referenced. The shaded band is the one being analysed; dashed lines are the mains and its harmonics. A steep fall-off is the brain's; a flat carpet of high-frequency power is what a noisy or poorly coupled contact lays down, and a comb of peaks is mains. Click a line to choose that channel.":
        ("Спектр (метод Уэлча) сигнала в том виде, в каком его видят детекторы. Закрашена анализируемая полоса, пунктир — сеть и её гармоники. Крутой спад — мозг; ровный высокочастотный «ковёр» — шумный контакт; гребёнка пиков — сеть. Нажмите на линию, чтобы выбрать канал.",
         "Детекторлар көретін сигналдың спектрі (Уэлч әдісі). Боялған — талданатын жолақ, үзік сызық — желі және оның гармоникалары. Тік құлау — ми; тегіс жоғары жиілікті «кілем» — шулы контакт; шыңдар тарағы — желі. Арнаны таңдау үшін сызықты басыңыз."),
    "island": ("островок", "аралша"),
    "An island": ("Островок", "Аралша"),
    "a column": ("столбик", "бағанша"),
    "under a spindle-shaped mean is what a channel of oscillations averages to;":
        ("под веретенообразным средним — так усредняется канал с осцилляциями;", "ұршық тәрізді орташа астында — тербелістері бар арна осылай орташаланады;"),
    "under a sharp mean is what a channel of transients and filter ringing averages to, whatever its rate.":
        ("под острым средним — так усредняются короткие выбросы и «звон» фильтра, какой бы ни была частота.",
         "өткір орташа астында — қысқа шығулар мен сүзгі «шыңылы» осылай орташаланады, жиілігі қандай болса да."),
    "Re-runs the ranking detector at 1.25×, 1.5× and 2× the threshold this window used, on the same prepared signal: a few seconds. Nothing on the other pages changes.":
        ("Перезапускает основной детектор с порогом ×1,25, ×1,5 и ×2 на том же сигнале — несколько секунд. На других страницах ничего не меняется.",
         "Негізгі детекторды сол сигналда ×1,25, ×1,5 және ×2 шекпен қайта іске қосады — бірнеше секунд. Басқа беттерде ештеңе өзгермейді."),
    "The ranking detector re-run at multiples of the threshold this window used, on the same prepared signal, for the window's leading channels. A leader that still leads at twice the threshold is robust to the choice; one that drops out is a threshold choice, not a channel property. Rates here are over the whole window, so the first point can differ slightly from the ranking's per-channel clean time.":
        ("Основной детектор, перезапущенный с более высоким порогом для ведущих каналов. Если канал лидирует и при двойном пороге — результат устойчив; если выпадает — это эффект выбора порога, а не свойство канала.",
         "Жетекші арналар үшін жоғарырақ шекпен қайта іске қосылған негізгі детектор. Арна екі есе шекте де жетекші болса — нәтиже тұрақты; түсіп қалса — бұл шек таңдауының әсері, арна қасиеті емес."),
})

PATTERNS.extend([
    (re.compile(r"^I am the evidence assistant for this window: the saved analysis of (?P<s>\S+), and nothing else\. I have no other patient, recording or dataset, and no way to get one\.$"),
     "Я ассистент этой записи: сохранённого анализа {s} — и только его. Других пациентов, записей и данных у меня нет.",
     "Мен осы жазбаның көмекшісімін: {s} сақталған талдауы ғана. Басқа науқастар, жазбалар мен деректер менде жоқ."),
    (re.compile(r"^The mean of (?P<n>\d+) events on this channel, each aligned at the peak of its band-passed trace; the shading is one standard deviation across events\. Bottom: the mean of each event's own time-frequency picture, in dB above its own surroundings, white lines at the band edges and at the mean event's span\.$"),
     "Среднее {n} событий этого канала, выровненных по пику; тень — одно стандартное отклонение. Внизу — средняя частотно-временная картина событий (дБ над фоном), белые линии — границы полосы и длительность среднего события.",
     "Осы арнаның {n} оқиғасының шың бойынша тураланған орташасы; көлеңке — бір стандартты ауытқу. Төменде — оқиғалардың орташа уақыт-жиілік суреті (фоннан жоғары дБ), ақ сызықтар — жолақ шекаралары және орташа оқиға ұзақтығы."),
    (re.compile(r"^(?P<n>\d+) event\(s\) near the edge of the loaded window were left out\. The lowest frequencies are not shown: the wavelet they need is longer than the signal around this event\.$"),
     "{n} событ. у края окна не учтены. Самые низкие частоты не показаны: для них не хватает сигнала вокруг события.",
     "Терезе шетіндегі {n} оқиға есепке алынбады. Ең төменгі жиіліктер көрсетілмеген: олар үшін оқиға айналасындағы сигнал жетпейді."),
    (re.compile(r"^\((?P<v>[+\-−]?[\d.]+) dB in band\)$"), "({v} дБ в полосе)", "(жолақта {v} дБ)"),
])

# The map's sentence ("AR2-AR3 — rank 1, 56.0/min, shaft AR (amygdala, right).
# 2 of the top 5 channels on shaft AR (right, amygdala); …"): built from parts,
# so translated part by part.
_REGIONS_TR = [
    ("anterior hippocampus", "передний гиппокамп", "алдыңғы гиппокамп"),
    ("posterior hippocampus", "задний гиппокамп", "артқы гиппокамп"),
    ("entorhinal cortex", "энторинальная кора", "энторинальды қыртыс"),
    ("anterior insula", "передняя инсула", "алдыңғы инсула"),
    ("posterior insula", "задняя инсула", "артқы инсула"),
    ("temporal neocortex", "височная неокора", "самай неокортексі"),
    ("temporal pole", "височный полюс", "самай полюсі"),
    ("posterior temporal", "задневисочная область", "артқы самай аймағы"),
    ("lateral parietal", "латеральная теменная", "бүйірлік төбе"),
    ("medial parietal", "медиальная теменная", "медиальды төбе"),
    ("occipitotemporal", "затылочно-височная", "шүйде-самай"),
    ("subdural grid", "субдуральная сетка", "субдуральды тор"),
    ("hippocampus", "гиппокамп", "гиппокамп"),
    ("amygdala", "миндалина", "бадамша дене"),
    ("insula", "инсула", "инсула"),
    ("occipital", "затылочная", "шүйде"),
    ("frontal", "лобная", "маңдай"),
    ("cingulate", "поясная извилина", "белдеу қыртысы"),
    ("unmapped", "не размечено", "белгісіз"),
    ("side unknown", "сторона неизвестна", "жағы белгісіз"),
    ("right", "справа", "оң жақ"),
    ("left", "слева", "сол жақ"),
]
INLINE.extend([
    (re.compile(r"(?<=— )rank (\d+), "), r"место \1, ", r"\1-орын, "),
    (re.compile(r", shaft (\S+) \("), r", электрод \1 (", r", \1 электроды ("),
    (re.compile(r"\b(\d+) of the top (\d+) channels on shaft (\S+)"),
     r"\1 из \2 ведущих каналов — на электроде \3", r"\2 жетекші арнаның \1-уі — \3 электродында"),
    (re.compile(r"\bAll on the right side\."), "Все справа.", "Барлығы оң жақта."),
    (re.compile(r"\bAll on the left side\."), "Все слева.", "Барлығы сол жақта."),
    (re.compile(r"\bThe leading channels are neighbours on one electrode\."),
     "Ведущие каналы — соседи на одном электроде.", "Жетекші арналар — бір электродтағы көршілер."),
] + [(re.compile(r"(?<=[(\s])" + re.escape(en) + r"(?=[,)])"), ru, kk)
     for en, ru, kk in _REGIONS_TR])


PATTERNS.extend([
    (re.compile(r"^No Ollama server answers at (?P<u>\S+)\. Install it from$"),
     "Сервер Ollama не отвечает ({u}). Установите его с сайта", "Ollama сервері жауап бермейді ({u}). Оны мына сайттан орнатыңыз:"),
    (re.compile(r"^, then check again\. For this machine \((?P<m>[^)]*)\) the chooser would pull$"),
     ", затем нажмите «Проверить снова». Для этого компьютера ({m}) подойдёт модель",
     ", содан кейін «Қайта тексеру» басыңыз. Осы компьютерге ({m}) лайық модель:"),
    (re.compile(r"^, about (?P<g>[\d.]+) GB\.$"), ", около {g} ГБ.", ", шамамен {g} ГБ."),
])
TR.update({
    ", start it with": (", запустите командой", ", іске қосу командасы:"),
    "Windows are fetched once and kept. To add another minute of a patient, from a terminal:  onset-hfo fetch --subject sub-02 --t-start 0 --t-stop 60":
        ("Окна скачиваются один раз и сохраняются. Добавить ещё минуту записи из терминала:  onset-hfo fetch --subject sub-02 --t-start 0 --t-stop 60",
         "Терезелер бір рет жүктеліп, сақталады. Тағы бір минутты терминалдан қосу:  onset-hfo fetch --subject sub-02 --t-start 0 --t-stop 60"),
})


# -- seizure marks and the comparison table --------------------------------------
TR.update({
    "Seizure": ("Приступ", "Ұстама"),
    ": start": (": начало", ": басталуы"),
    ", end": (", конец", ", аяқталуы"),
    "— outside the analysed stretch:": ("— вне анализируемого отрезка:", "— талданатын кесіндіден тыс:"),
    "analyse around it": ("проанализировать вокруг приступа", "ұстама айналасын талдау"),
    "Table for comparing with colleagues (*.xlsx)": ("Таблица для сравнения с коллегами (*.xlsx)", "Әріптестермен салыстыру кестесі (*.xlsx)"),
    "Export review": ("Сохранить отчёт", "Есепті сақтау"),
    "Web page": ("Веб-страница", "Веб-бет"),
    "Export failed": ("Не удалось сохранить", "Сақтау сәтсіз аяқталды"),
    "Review exported": ("Сохранено", "Сақталды"),
    "Written to": ("Файл:", "Файл:"),
    "Recording": ("Запись", "Жазба"),
    "Seizures": ("Приступы", "Ұстамалар"),
    "Channels": ("Каналы", "Арналар"),
    "Events": ("События", "Оқиғалар"),
    "Field": ("Параметр", "Параметр"),
    "Value": ("Значение", "Мәні"),
    "#": ("№", "№"),
    "Mark in the file": ("Отметка в файле", "Файлдағы белгі"),
    "Start (clock)": ("Начало (время)", "Басталуы (уақыт)"),
    "Start (s in file)": ("Начало (с от начала файла)", "Басталуы (файл басынан, с)"),
    "End (clock)": ("Конец (время)", "Аяқталуы (уақыт)"),
    "End (s in file)": ("Конец (с от начала файла)", "Аяқталуы (файл басынан, с)"),
    "Duration (s)": ("Длительность (с)", "Ұзақтығы (с)"),
    "Rank": ("Место", "Орын"),
    "Channel": ("Канал", "Арна"),
    "95% CI low": ("95% ДИ, нижн.", "95% СИ, төменгі"),
    "95% CI high": ("95% ДИ, верхн.", "95% СИ, жоғарғы"),
    "First event (clock)": ("1-е событие (время)", "1-оқиға (уақыт)"),
    "First event (s in file)": ("1-е событие (с от начала файла)", "1-оқиға (файл басынан, с)"),
    "Tied with the busiest": ("Неотличим от лидера", "Көшбасшыдан ажыратылмайды"),
    "Kind": ("Тип", "Түрі"),
    "Detector": ("Детектор", "Детектор"),
    "Duration (ms)": ("Длительность (мс)", "Ұзақтығы (мс)"),
    "Peak frequency (Hz)": ("Пиковая частота (Гц)", "Шың жиілігі (Гц)"),
    "Amplitude (µV)": ("Амплитуда (мкВ)", "Амплитуда (мкВ)"),
    "Verdict": ("Оценка", "Баға"),
    "yes": ("да", "иә"),
})
PATTERNS.extend([
    (re.compile(r"^Seizure (?P<n>\d+)$"), "Приступ {n}", "{n}-ұстама"),
    (re.compile(r"^, lasting (?P<d>[\d.]+) s$"), ", длительность {d} с", ", ұзақтығы {d} с"),
])


_TAG = re.compile(r"(<[^>]+>)")
_SRC_ROLE = 0x0100 + 771      # Qt.UserRole + 771: an item's English
_OUT_ROLE = 0x0100 + 772
_state = {"lang": DEFAULT}
_REVERSE: dict[str, str] = {}


# -- Review › Whole recording (onset_review.overview_view) --
TR.update({
    'SD': ('СО', 'СА'),
    'Whole recording': ('Вся запись', 'Бүкіл жазба'),
    'Analyse the whole recording': ('Проанализировать всю запись', 'Бүкіл жазбаны талдау'),
    '1 s windows': ('окна по 1 с', '1 с терезелер'),
    '2 s windows': ('окна по 2 с', '2 с терезелер'),
    '5 s windows': ('окна по 5 с', '5 с терезелер'),
    'All segments of this file': ('Все отрезки этого файла', 'Осы файлдың барлық бөліктері'),
    'Episodes': ('Эпизоды', 'Эпизодтар'),
    'Analyse this minute': ('Проанализировать эту минуту', 'Осы минутты талдау'),
    'Show the whole recording': ('Показать всю запись', 'Бүкіл жазбаны көрсету'),
    'First signs': ('Первые признаки', 'Алғашқы белгілер'),
    'Most pronounced': ('Максимально выражен', 'Ең айқын кезі'),
    'Lasts': ('Длится', 'Ұзақтығы'),
    'Contacts first': ('Первые контакты', 'Алғашқы контактілер'),
    "Doctor's mark": ('Отметка врача', 'Дәрігер белгісі'),
    'Available for a recording opened from a file.': ('Доступно для записи, открытой из файла.', 'Файлдан ашылған жазба үшін қолжетімді.'),
    'From the last scan of this file.': ('Из прошлого просмотра этого файла.', 'Осы файлды соңғы қараудан.'),
    'Reading the whole recording…': ('Читаю всю запись…', 'Бүкіл жазбаны оқып жатырмын…'),
    'This episode is in another segment of the file: open that segment to analyse it.': ('Этот эпизод в другом отрезке файла: откройте тот отрезок, чтобы его проанализировать.', 'Бұл эпизод файлдың басқа бөлігінде: талдау үшін сол бөлікті ашыңыз.'),
    'How far above its usual the index must stay to count as an episode': ('Насколько индекс должен держаться выше обычного, чтобы считаться эпизодом', 'Эпизод саналу үшін индекс әдеттегіден қаншалықты жоғары тұруы керек'),
    'The file was split from an EDF+D recording with gaps: scan every segment, on one time axis': ('Файл разрезан из записи EDF+D с паузами: просмотреть все отрезки на одной оси времени', 'Файл үзілістері бар EDF+D жазбасынан бөлінген: барлық бөліктерді бір уақыт осінде қарау'),
    "Open the minute around the selected episode's first signs on the Recording page: HFOs, ranking and trace": ('Открыть минуту вокруг первых признаков выбранного эпизода на странице «Запись»: HFO, рейтинг и сигнал', 'Таңдалған эпизодтың алғашқы белгілері маңындағы минутты «Жазба» бетінде ашу: HFO, рейтинг және сигнал'),
    "Each row is a contact, each column a few seconds of the whole file. The colour is how far that contact is from its own usual signal (line length, fast/slow energy ratio and ripple-band energy, in robust SD): dark is ordinary, bright is changed. The curve below is the recording's index, the mean of the most changed contacts, with the threshold dashed.": ('Каждая строка — контакт, каждый столбец — несколько секунд всей записи. Цвет показывает, насколько контакт отличается от своего обычного сигнала (длина линии, отношение быстрой к медленной энергии и энергия в полосе рипплов, в робастных СО): тёмный — как обычно, яркий — изменён. Кривая ниже — индекс записи, среднее самых изменённых контактов; пунктир — порог.', 'Әр жол — контакт, әр баған — бүкіл жазбаның бірнеше секунды. Түс контактінің өз әдеттегі сигналынан қаншалықты ерекшеленетінін көрсетеді (сызық ұзындығы, жылдам/баяу энергия қатынасы және риппл жолағындағы энергия, робаст СА): күңгірт — әдеттегідей, ашық — өзгерген. Төмендегі қисық — жазба индексі, ең өзгерген контактілердің орташасы; үзік сызық — шек.'),
    "Red line: a seizure mark in the file (the doctor's). Shaded: a stretch where the index stayed above the threshold. Orange: where it first crossed (first signs). Dark red: its peak (most pronounced).": ('Красная линия — отметка приступа в файле (врача). Заштриховано — участок, где индекс держался выше порога. Оранжевая — где он впервые его пересёк (первые признаки). Тёмно-красная — его пик (максимально выражен).', 'Қызыл сызық — файлдағы ұстама белгісі (дәрігердікі). Штрихталған — индекс шектен жоғары тұрған бөлік. Сарғылт — шекті алғаш кесіп өткен жер (алғашқы белгілер). Қою қызыл — оның шыңы (ең айқын).'),
    'Not a seizure detector and not validated as one: movement, chewing and electrode artefacts raise these measures too. An episode is a place to look; the doctor decides what it is.': ('Это не детектор приступов и не проверено как детектор: движение, жевание и артефакты электродов тоже повышают эти показатели. Эпизод — это место, куда стоит посмотреть; что это такое, решает врач.', 'Бұл ұстама детекторы емес және детектор ретінде тексерілмеген: қозғалыс, шайнау және электрод артефактілері де бұл көрсеткіштерді арттырады. Эпизод — қарауға тұрарлық орын; оның не екенін дәрігер шешеді.'),
    'Drag the shaded band in the strip at the bottom, or scroll and drag on the plots, to move along the recording. Click an episode in the table to zoom to it.': ('Чтобы двигаться по записи, перетаскивайте выделенную полосу в нижней ленте или прокручивайте и тяните сами графики. Щелчок по эпизоду в таблице приближает его.', 'Жазба бойымен жылжу үшін төменгі жолақтағы белгіленген аймақты сүйреңіз немесе графиктердің өзін айналдырып, сүйреңіз. Кестедегі эпизодты басу оны жақындатады.'),
    "the whole file at a glance: where each contact changes from its usual, when the change first shows and when it peaks, beside the doctor's seizure marks": ('вся запись сразу: где каждый контакт отличается от обычного, когда изменение впервые видно и когда оно максимально, рядом с отметками приступов врача', 'бүкіл жазба бір көзқараста: әр контакт әдеттегіден қай жерде ерекшеленеді, өзгеріс алғаш қашан көрінеді және қашан шыңына жетеді, дәрігердің ұстама белгілерімен қатар'),
})

def language() -> str:
    return _state["lang"]


def _one(piece: str, lang: str) -> str:
    """Translate one run of plain text (no tags)."""
    core = piece.strip()
    if not core:
        return piece
    lead = piece[:len(piece) - len(piece.lstrip())]
    trail = piece[len(piece.rstrip()):]
    # Drop a mnemonic "&" (as in "&File"), not the "&" of an HTML entity.
    key = re.sub(r"&(?!#?\w+;)", "", core) if "&&" not in core else core
    index = 0 if lang == "ru" else 1
    if key in TR:
        out = TR[key][index]
    else:
        out = None
        for pattern, ru, kk in PATTERNS:
            hit = pattern.match(key)
            if hit:
                out = (ru if lang == "ru" else kk).format(**hit.groupdict())
                break
        if out is None:
            out = core
    for pattern, ru, kk in INLINE:
        out = pattern.sub(ru if lang == "ru" else kk, out)
    return lead + out + trail


def tr(text, lang: str | None = None):
    """`text` in the current (or given) language; unchanged in English."""
    lang = lang or _state["lang"]
    if lang == "en" or not isinstance(text, str) or not text:
        return text
    if "<" in text and ">" in text:
        return "".join(part if part.startswith("<") else _one(part, lang)
                       for part in _TAG.split(text))
    return _one(text, lang)


def english(text: str) -> str:
    """The English a translated label came from (for code that compares)."""
    if not _REVERSE:
        for en, (ru, kk) in TR.items():
            _REVERSE[ru] = en
            _REVERSE[kk] = en
    return _REVERSE.get(text, text)


# -- applying it to widgets ---------------------------------------------------------

def _swap(obj, key: str, current: str, setter) -> None:
    """Translate one text attribute, remembering its English source."""
    src_key, out_key = f"_i18n_src_{key}", f"_i18n_out_{key}"
    last_out = obj.property(out_key)
    source = obj.property(src_key)
    if source is None or current != last_out:
        source = current                       # the program set new text
        obj.setProperty(src_key, source)
    wanted = tr(source)
    if wanted != current:
        setter(wanted)
    obj.setProperty(out_key, wanted)


def apply(root) -> None:
    """Translate `root` and everything inside it to the current language."""
    from qtpy.QtWidgets import (QAbstractButton, QComboBox, QGroupBox, QLabel,
                                QLineEdit, QMenu, QPlainTextEdit, QTabBar, QTableWidget,
                                QTextEdit, QTreeWidget, QWidget, QDialog, QMainWindow,
                                QListWidget, QAbstractSpinBox)

    widgets = [root] + root.findChildren(QWidget)
    for w in widgets:
        try:
            if isinstance(w, QLabel):
                _swap(w, "text", w.text(), w.setText)
            elif isinstance(w, QAbstractButton) and w.text():
                _swap(w, "text", w.text(), w.setText)
            if w.toolTip():
                _swap(w, "tip", w.toolTip(), w.setToolTip)
            if isinstance(w, QAbstractSpinBox) and hasattr(w, "suffix") and w.suffix():
                _swap(w, "suffix", w.suffix(), w.setSuffix)
            if isinstance(w, QGroupBox):
                _swap(w, "title", w.title(), w.setTitle)
            if isinstance(w, (QLineEdit, QTextEdit, QPlainTextEdit)) and w.placeholderText():
                _swap(w, "ph", w.placeholderText(), w.setPlaceholderText)
            if isinstance(w, QMenu) and w.title():
                _swap(w, "title", w.title(), w.setTitle)
            if isinstance(w, (QDialog, QMainWindow)) and w.windowTitle():
                _swap(w, "wt", w.windowTitle(), w.setWindowTitle)
            if isinstance(w, QTabBar):
                for i in range(w.count()):
                    _swap(w, f"tab{i}", w.tabText(i), lambda t, i=i: w.setTabText(i, t))
            if isinstance(w, QComboBox):
                # Only entries the program reads back by their data, never by text.
                for i in range(w.count()):
                    if w.itemData(i) is not None:
                        _swap(w, f"item{i}", w.itemText(i), lambda t, i=i: w.setItemText(i, t))
            if isinstance(w, QTableWidget):
                for c in range(w.columnCount()):
                    item = w.horizontalHeaderItem(c)
                    if item is not None:
                        _swap(w, f"head{c}", item.text(), item.setText)
            if isinstance(w, QListWidget):
                for r in range(w.count()):
                    item = w.item(r)
                    src = item.data(_SRC_ROLE)
                    if src is None or item.text() != item.data(_OUT_ROLE):
                        src = item.text()
                        item.setData(_SRC_ROLE, src)
                    wanted = tr(src)
                    if wanted != item.text():
                        item.setText(wanted)
                    item.setData(_OUT_ROLE, wanted)
            if isinstance(w, QTreeWidget):
                head = w.headerItem()
                for c in range(w.columnCount()):
                    _swap(w, f"head{c}", head.text(c), lambda t, c=c: head.setText(c, t))
            for action in w.actions():
                if action.text():
                    _swap(action, "text", action.text(), action.setText)
                if action.toolTip() and action.toolTip() != action.text():
                    _swap(action, "tip", action.toolTip(), action.setToolTip)
        except RuntimeError:          # a widget deleted while walking
            continue


def apply_all() -> None:
    from qtpy.QtWidgets import QApplication

    app = QApplication.instance()
    if app is None:
        return
    for top in app.topLevelWidgets():
        apply(top)


def _patch_models() -> None:
    """Table headers drawn from DataFrameModel go through `tr` too."""
    try:
        from qtpy.QtCore import Qt
        from onset_review.panels import DataFrameModel
    except Exception:
        return
    if getattr(DataFrameModel, "_i18n_patched", False):
        return
    original = DataFrameModel.headerData

    def headerData(self, section, orientation, role=Qt.DisplayRole):
        value = original(self, section, orientation, role)
        if role == Qt.DisplayRole and orientation == Qt.Horizontal and isinstance(value, str):
            return tr(value)
        return value

    DataFrameModel.headerData = headerData
    DataFrameModel._i18n_patched = True


_timer = {"t": None}


def set_language(lang: str, remember: bool = True) -> None:
    """Switch the interface language now and keep it for next time."""
    if lang not in LANGUAGES:
        lang = DEFAULT
    _state["lang"] = lang
    if remember:
        try:
            from qtpy.QtCore import QSettings
            QSettings("onset-hfo", "onset-review").setValue("ui/language", lang)
        except Exception:
            pass
    _patch_models()
    apply_all()
    _refresh_headers()
    _ensure_timer()


def _refresh_headers() -> None:
    from qtpy.QtWidgets import QApplication, QTableView

    app = QApplication.instance()
    if app is None:
        return
    for top in app.topLevelWidgets():
        for view in top.findChildren(QTableView):
            model = view.model()
            if model is not None and model.columnCount():
                try:
                    model.headerDataChanged.emit(1, 0, model.columnCount() - 1)
                except Exception:
                    pass


def _ensure_timer() -> None:
    """A light, periodic pass keeps text the program changes later in the
    chosen language (status lines, sentences filled in after analysis)."""
    from qtpy.QtCore import QTimer

    if _timer["t"] is None:
        timer = QTimer()
        timer.setInterval(800)
        timer.timeout.connect(lambda: _state["lang"] != "en" and apply_all())
        timer.start()
        _timer["t"] = timer


def install(lang: str | None = None) -> str:
    """Choose the language (the one given, or the one remembered) and start
    translating. Returns the language in force."""
    if lang is None:
        import os

        first = os.environ.get("ONSET_REVIEW_LANG", DEFAULT)
        try:
            from qtpy.QtCore import QSettings
            lang = str(QSettings("onset-hfo", "onset-review").value("ui/language", first))
        except Exception:
            lang = first
    set_language(lang, remember=False)
    return _state["lang"]


def add_language_menu(menu, host=None) -> None:
    """View → Language, with the three choices; ticks the one in force."""
    try:
        from qtpy.QtGui import QActionGroup
    except ImportError:
        from qtpy.QtWidgets import QActionGroup

    sub = menu.addMenu("Language")
    sub.setObjectName("onset_language_menu")
    group = QActionGroup(sub)
    for code, name in LANGUAGES.items():
        act = sub.addAction(name)
        act.setCheckable(True)
        act.setChecked(code == _state["lang"])
        act.setData(code)
        group.addAction(act)
        act.triggered.connect(lambda _=False, c=code: set_language(c))


# -- electrode groups and the montage chosen on opening (import dialog) ------------------
TR.update({
    "Montage": ("Монтаж", "Монтаж"),
    "Bipolar — each contact minus its neighbour (recommended for HFOs)":
        ("Биполярный — каждый контакт минус соседний (рекомендуется для HFO)",
         "Биполярлы — әр контакт минус көршісі (HFO үшін ұсынылады)"),
    "Average (AV) — each contact minus the mean of all contacts":
        ("Средний (AV) — каждый контакт минус среднее всех контактов",
         "Орташа (AV) — әр контакт минус барлық контактілердің орташасы"),
    "Source derivation (SD) — each contact minus its neighbours' mean":
        ("Source derivation (SD) — каждый контакт минус среднее соседей",
         "Source derivation (SD) — әр контакт минус көршілерінің орташасы"),
    "Electrode average — each contact minus the mean of its own group":
        ("Среднее по электроду — каждый контакт минус среднее своей группы",
         "Электрод бойынша орташа — әр контакт минус өз тобының орташасы"),
    "Common median — the average's robust version":
        ("Общая медиана — устойчивый вариант среднего",
         "Ортақ медиана — орташаның тұрақты нұсқасы"),
    "As recorded — the amplifier's own reference":
        ("Как записано — референс усилителя",
         "Жазылғандай — күшейткіштің өз референсі"),
    "How each channel is referenced before anything is detected. Bipolar is what the HFO "
    "detectors were measured on; AV and SD are the montages of the clinical reading. It can "
    "be changed later on the Signal page.":
        ("Как каждый канал пересчитывается до поиска событий. Детекторы HFO проверены на "
         "биполярном монтаже; AV и SD — монтажи клинического просмотра. Можно сменить позже "
         "на странице «Сигнал».",
         "Оқиғаларды іздеу алдында әр арна қалай есептеледі. HFO детекторлары биполярлы "
         "монтажда тексерілген; AV және SD — клиникалық қараудың монтаждары. Кейін «Сигнал» "
         "бетінде өзгертуге болады."),
    "Group (electrode)": ("Группа (электрод)", "Топ (электрод)"),
    "Electrode groups…": ("Группы электродов…", "Электрод топтары…"),
    "Electrode groups": ("Группы электродов", "Электрод топтары"),
    "Load table…": ("Загрузить таблицу…", "Кестені жүктеу…"),
    "Save table…": ("Сохранить таблицу…", "Кестені сақтау…"),
    "One electrode per line: contacts, then = and the group's name.":
        ("Один электрод на строку: контакты, затем = и название группы.",
         "Бір жолға бір электрод: контактілер, содан кейін = және топ атауы."),
    "Contacts not listed take their name's letters as their group.":
        ("Контакты, которых нет в списке, получают группу по буквам своего названия.",
         "Тізімде жоқ контактілер тобын атауындағы әріптерден алады."),
    "Say which contacts are on which electrode, as ranges: A3-A10 = Occipital. Needed when "
    "every contact has the same letters (A1…A64), or the montage would pair contacts across "
    "electrodes.":
        ("Укажите, какие контакты на каком электроде, диапазонами: A3-A10 = Затылочный. Нужно, "
         "когда у всех контактов одинаковые буквы (A1…A64), иначе монтаж объединит контакты "
         "разных электродов.",
         "Қай контакт қай электродта екенін ауқыммен көрсетіңіз: A3-A10 = Шүйде. Барлық "
         "контактілердің әріптері бірдей болса (A1…A64) қажет, әйтпесе монтаж әр түрлі "
         "электродтардың контактілерін біріктіреді."),
    "Group": ("Группа", "Топ"),
    ", so nothing says where one electrode ends and the next begins. Use":
        (", поэтому неизвестно, где кончается один электрод и начинается другой. Укажите",
         ", сондықтан бір электрод қай жерде аяқталып, келесісі басталатыны белгісіз. "
         "Көрсетіңіз:"),
})
PATTERNS.extend([
    (re.compile(r"^(?P<n>\d+) electrode group\(s\)$"),
     "Групп электродов: {n}", "Электрод топтары: {n}"),
    (re.compile(r"^\(from (?P<f>[^)]+)\): (?P<g>.+)\. Contacts are paired and averaged only "
                r"within their group\.$"),
     "(из файла {f}): {g}. Контакты объединяются в пары и усредняются только внутри своей группы.",
     "({f} файлынан): {g}. Контактілер тек өз тобы ішінде жұпталады және орташаланады."),
    (re.compile(r"^: (?P<g>.+)\. Contacts are paired and averaged only within their group\.$"),
     ": {g}. Контакты объединяются в пары и усредняются только внутри своей группы.",
     ": {g}. Контактілер тек өз тобы ішінде жұпталады және орташаланады."),
    (re.compile(r"^All (?P<n>\d+) contacts are named (?P<l>\S+?)…$"),
     "Все {n} контактов называются {l}…", "Барлық {n} контакт {l}… деп аталады"),
    (re.compile(r"^\((?P<ex>[^)]+)\) or neighbouring contacts of two electrodes will be paired\.$"),
     "({ex}), иначе соседние контакты двух разных электродов попадут в одну пару.",
     "({ex}), әйтпесе екі түрлі электродтың көрші контактілері бір жұпқа түседі."),
])
