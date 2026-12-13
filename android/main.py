import os

os.environ.setdefault("KIVY_NO_CONSOLELOG", "1")
os.environ.setdefault("KIVY_NO_FILELOG", "1")

from cipher_core import (  # noqa: E402
    AlgorithmCipher, CipherEngine, DIGITS, ENGLISH, RUSSIAN, DEFAULT_NAME,
)

from kivy.app import App  # noqa: E402
from kivy.clock import Clock  # noqa: E402
from kivy.core.clipboard import Clipboard  # noqa: E402
from kivy.properties import StringProperty  # noqa: E402
from kivy.uix.boxlayout import BoxLayout  # noqa: E402
from kivy.uix.button import Button  # noqa: E402
from kivy.uix.checkbox import CheckBox  # noqa: E402
from kivy.uix.label import Label  # noqa: E402
from kivy.uix.popup import Popup  # noqa: E402
from kivy.uix.scrollview import ScrollView  # noqa: E402
from kivy.uix.spinner import Spinner  # noqa: E402
from kivy.uix.stacklayout import StackLayout  # noqa: E402
from kivy.uix.textinput import TextInput  # noqa: E402
from kivy.utils import platform  # noqa: E402

ALGO_VALUES = ["caesar", "atbash", "affine", "vigenere", "railfence", "xorhex"]
ALGO_TITLES = {
    "caesar": "Цезарь", "atbash": "Атбаш", "affine": "Аффинный",
    "vigenere": "Виженер", "railfence": "Rail fence", "xorhex": "XOR-hex",
}
MODE_VALUES = ["table", "algo"]
MODE_TITLES = {"table": "Таблица", "algo": "Алгоритмы"}
SOURCE_VALUES = ["rus", "eng", "current"]
SOURCE_TITLES = {"rus": "Русский А–Я+0–9", "eng": "English A–Z+0–9", "current": "Текущие"}
GENMODE_VALUES = ["shuffle", "pool", "random"]
GENMODE_TITLES = {"shuffle": "Перестановка", "pool": "Набор символов", "random": "Случайные строки"}
ALPHABET_VALUES = ["auto", "rus", "eng"]


def _app_data_dir():
    try:
        from kivy.utils import platform
        if platform == "android":
            from android.storage import app_storage_path
            return app_storage_path()
    except Exception:
        pass
    return os.path.dirname(os.path.abspath(__file__))


def _load_pairs_text():
    path = os.path.join(_app_data_dir(), DEFAULT_NAME)
    if os.path.exists(path):
        try:
            engine = CipherEngine()
            engine.load_json(path)
            return "\n".join(f"{a}\t{b}" for a, b in engine.pairs)
        except Exception:
            pass
    return "\n".join(f"{ch}\t{ch}" for ch in (RUSSIAN + DIGITS))


class PairRow(BoxLayout):
    src = StringProperty("")
    dst = StringProperty("")

    def __init__(self, src="", dst="", on_delete=None, on_change=None, **kw):
        super().__init__(orientation="horizontal", size_hint_y=None, height=48, spacing=6, **kw)
        self.src_input = TextInput(text=src, multiline=False, size_hint_x=0.32, font_size=18)
        self.dst_input = TextInput(text=dst, multiline=False, size_hint_x=0.48, font_size=18)
        del_btn = Button(text="×", size_hint_x=0.20)
        del_btn.bind(on_press=lambda *_: on_delete(self) if on_delete else None)
        changed = lambda *_: on_change() if on_change else None
        self.src_input.bind(text=changed)
        self.dst_input.bind(text=changed)
        self.add_widget(self.src_input)
        self.add_widget(self.dst_input)
        self.add_widget(del_btn)


class CipherApp(App):
    last_mode = "encode"

    def build(self):
        self.title = "Шифратор по таблице замены — Dasaev_SS"
        self.engine = CipherEngine(CipherEngine.russian_pairs())
        self.pair_rows = []
        self._load_default_table()
        root = BoxLayout(orientation="vertical", padding=10, spacing=8)
        root.add_widget(Label(text="Шифратор по таблице замены", size_hint_y=None, height=34, font_size=20))
        root.add_widget(Label(text="Разработчик: Dasaev_SS", size_hint_y=None, height=22, font_size=14))
        tabs = BoxLayout(orientation="horizontal", size_hint_y=None, height=54, spacing=6)
        self.tab_btns = {}
        for value in MODE_VALUES:
            btn = Button(text=MODE_TITLES[value])
            btn.bind(on_press=lambda *_ , v=value: self._switch_tab(v))
            self.tab_btns[value] = btn
            tabs.add_widget(btn)
        root.add_widget(tabs)

        self.page_box = BoxLayout(orientation="vertical")
        self.cipher_page = self._build_cipher_page()
        self.table_page = self._build_table_page()
        self.page_box.add_widget(self.table_page)
        root.add_widget(self.page_box)
        self._switch_tab("table")
        self.status_label = Label(text="Готово", size_hint_y=None, height=26, font_size=14)
        root.add_widget(self.status_label)
        Clock.schedule_once(lambda *_: self._refresh_table_ui(), 0)
        return root

    def _switch_tab(self, value):
        self.mode = value
        for key, btn in self.tab_btns.items():
            btn.background_color = (0.25, 0.55, 0.9, 1) if key == value else (0.22, 0.22, 0.22, 1)
        # Страницы лежат в одном контейнере: показываем только активную.
        if value == "algo":
            if self.cipher_page.parent is None:
                self.page_box.add_widget(self.cipher_page)
            if self.table_page.parent is not None:
                self.page_box.remove_widget(self.table_page)
        else:
            if self.cipher_page.parent is not None:
                self.page_box.remove_widget(self.cipher_page)
            if self.table_page.parent is None:
                self.page_box.add_widget(self.table_page)

    def _build_cipher_page(self):
        page = BoxLayout(orientation="vertical", spacing=6)
        page.add_widget(Label(text="Исходный текст", size_hint_y=None, height=28, font_size=17))
        self.input_text = TextInput(multiline=True, font_size=17)
        self.input_text.bind(text=lambda *_: self._live_update())
        page.add_widget(self.input_text)

        algo_row = BoxLayout(orientation="horizontal", size_hint_y=None, height=52, spacing=6)
        self.algo_spinner = Spinner(text=ALGO_TITLES["caesar"], values=[ALGO_TITLES[v] for v in ALGO_VALUES], size_hint=(0.5, 1))
        self.algo_spinner.bind(text=lambda *_: self._update_algo_fields())
        alpha_spinner = Spinner(text="auto", values=ALPHABET_VALUES, size_hint=(0.5, 1))
        self.alphabet_spinner = alpha_spinner
        algo_row.add_widget(self.algo_spinner)
        algo_row.add_widget(alpha_spinner)
        page.add_widget(algo_row)

        self.param_rows = {}
        for key, label, default in [
            ("shift", "Сдвиг", "3"), ("a", "a (аффинный)", "5"), ("b", "b", "8"),
            ("vkey", "Ключ Виженера", "KEY"), ("rails", "Рельсы", "3"), ("xorkey", "Ключ XOR", "KEY"),
        ]:
            row = BoxLayout(orientation="horizontal", size_hint_y=None, height=48, spacing=6)
            row.add_widget(Label(text=label, size_hint_x=0.38, font_size=15))
            inp = TextInput(text=default, multiline=False, font_size=16)
            row.add_widget(inp)
            self.param_rows[key] = (row, inp)
            page.add_widget(row)

        act = BoxLayout(orientation="horizontal", size_hint_y=None, height=54, spacing=6)
        for text, cmd in [("Закодировать →", self._encode), ("← Раскодировать", self._decode)]:
            btn = Button(text=text)
            btn.bind(on_press=lambda *_ , c=cmd: c())
            act.add_widget(btn)
        other = BoxLayout(orientation="horizontal", size_hint_y=None, height=54, spacing=6)
        for text, cmd in [("Поменять местами", self._swap), ("Копировать результат", self._copy_result), ("Очистить", self._clear)]:
            btn = Button(text=text)
            btn.bind(on_press=lambda *_ , c=cmd: c())
            other.add_widget(btn)
        opts = BoxLayout(orientation="horizontal", size_hint_y=None, height=44, spacing=6)
        self.case_cb = CheckBox(active=True, size_hint=(None, None), size=(48, 48))
        self.case_cb.bind(active=lambda *_: self._live_update())
        opts.add_widget(self.case_cb)
        opts.add_widget(Label(text="Учитывать регистр", size_hint_x=0.4))
        self.live_cb = CheckBox(active=False, size_hint=(None, None), size=(48, 48))
        opts.add_widget(self.live_cb)
        opts.add_widget(Label(text="Автоперевод при вводе", size_hint_x=0.5))
        page.add_widget(act)
        page.add_widget(other)
        page.add_widget(opts)
        page.add_widget(Label(text="Результат", size_hint_y=None, height=28, font_size=17))
        self.output_text = TextInput(multiline=True, font_size=17, readonly=True)
        page.add_widget(self.output_text)
        self._update_algo_fields()
        return page

    def _build_table_page(self):
        page = BoxLayout(orientation="vertical", spacing=6)
        page.add_widget(Label(text="Редактор ключа", size_hint_y=None, height=30, font_size=19))
        btns = BoxLayout(orientation="horizontal", size_hint_y=None, height=52, spacing=5)
        for text, cmd in [("Русский", self._fill_russian), ("English", self._fill_english), ("Перемешать", self._shuffle)]:
            btn = Button(text=text)
            btn.bind(on_press=lambda *_ , c=cmd: c())
            btns.add_widget(btn)
        page.add_widget(btns)
        btns2 = BoxLayout(orientation="horizontal", size_hint_y=None, height=52, spacing=5)
        for text, cmd in [("＋ Пара", self._add_pair), ("− Строка", self._delete_last), ("Дубли", self._check_duplicates)]:
            btn = Button(text=text)
            btn.bind(on_press=lambda *_ , c=cmd: c())
            btns2.add_widget(btn)
        page.add_widget(btns2)
        btns3 = BoxLayout(orientation="horizontal", size_hint_y=None, height=52, spacing=5)
        for text, cmd in [("Генератор ключей", self._open_generator), ("JSON: экспорт/импорт", self._open_json_popup)]:
            btn = Button(text=text)
            btn.bind(on_press=lambda *_ , c=cmd: c())
            btns3.add_widget(btn)
        page.add_widget(btns3)
        page.add_widget(Label(text="Исходное → Заменяющее", size_hint_y=None, height=24))
        self.table_box = BoxLayout(orientation="vertical", spacing=4, size_hint_y=None)
        scroll = ScrollView()
        scroll.add_widget(self.table_box)
        page.add_widget(scroll)
        self.hint_label = Label(text="", size_hint_y=None, height=44, font_size=13)
        page.add_widget(self.hint_label)
        return page

    # --- общий статус/ошибки ---
    def _set_status(self, text):
        self.status_label.text = text

    def _show_error(self, title, text):
        content = BoxLayout(orientation="vertical", padding=10, spacing=8)
        content.add_widget(Label(text=text))
        close = Button(text="Закрыть", size_hint_y=None, height=48)
        popup = Popup(title=title, content=content, size_hint=(0.9, 0.6))
        close.bind(on_press=lambda *_: popup.dismiss())
        content.add_widget(close)
        popup.open()

    def _current_algo(self):
        text = self.algo_spinner.text
        for value, title in ALGO_TITLES.items():
            if title == text:
                return value
        return ALGO_VALUES[0]

    def _update_algo_fields(self):
        algo = self._current_algo()
        visible = {"caesar": {"shift"}, "affine": {"a", "b"},
                   "vigenere": {"vkey"}, "railfence": {"rails"}, "xorhex": {"xorkey"}}.get(algo, set())
        for key, (row, _inp) in self.param_rows.items():
            row.opacity = 1 if key in visible else 0
            row.disabled = key not in visible

    def _int_param(self, key, default):
        value = self.param_rows[key][1].text.strip()
        return int(value) if value else default

    def _algo_kwargs(self):
        algo = self._current_algo()
        if algo == "caesar":
            return {"algo": algo, "alphabet": self.alphabet_spinner.text,
                    "shift": self._int_param("shift", 0)}
        if algo == "affine":
            return {"algo": algo, "alphabet": self.alphabet_spinner.text,
                    "a": self._int_param("a", 1), "b": self._int_param("b", 0)}
        if algo == "vigenere":
            key = self.param_rows["vkey"][1].text
            if not key.strip():
                raise ValueError("Введите ключ Виженера.")
            return {"algo": algo, "alphabet": self.alphabet_spinner.text, "key": key}
        if algo == "railfence":
            return {"algo": algo, "rails": self._int_param("rails", 1)}
        if algo == "xorhex":
            key = self.param_rows["xorkey"][1].text
            if not key.strip():
                raise ValueError("Введите ключ XOR.")
            return {"algo": algo, "key": key}
        return {"algo": algo, "alphabet": self.alphabet_spinner.text}

    def _transform_text(self, text, encode=True):
        if getattr(self, "mode", "table") == "table":
            return self.engine.encode(text, self.case_cb.active) if encode else self.engine.decode(text, self.case_cb.active)
        kwargs = self._algo_kwargs()
        return CipherEngine.algo_encrypt(text=text, **kwargs) if encode else CipherEngine.algo_decrypt(text=text, **kwargs)

    def _do_transform(self, encode=True):
        self.last_mode = "encode" if encode else "decode"
        text = self.input_text.text
        if not text:
            self._set_status("Введите исходный текст.")
            return
        try:
            self.output_text.text = self._transform_text(text, encode)
        except (ValueError, OverflowError) as exc:
            self._show_error("Ошибка", str(exc))
            return
        self._set_status("Текст закодирован." if encode else "Текст раскодирован.")

    def _encode(self):
        self._sync_from_ui()
        self._do_transform(True)

    def _decode(self):
        self._sync_from_ui()
        self._do_transform(False)

    def _live_update(self):
        if not self.live_cb.active:
            return
        self._sync_from_ui()
        try:
            result = self._transform_text(self.input_text.text, self.last_mode != "decode")
        except Exception:
            return
        self.output_text.text = result

    def _swap(self):
        result = self.output_text.text
        if not result:
            self._set_status("Поле результата пусто — нечего переносить.")
            return
        self.input_text.text = result
        self.output_text.text = ""
        self._set_status("Результат перенесён в поле ввода.")

    def _copy_result(self):
        text = self.output_text.text
        if not text:
            self._set_status("Результат пустой — копировать нечего.")
            return
        Clipboard.copy(text)
        self._set_status("Результат скопирован в буфер обмена.")

    def _clear(self):
        self.input_text.text = ""
        self.output_text.text = ""
        self._set_status("Очищено.")

    # --- редактор таблицы ---
    def _load_default_table(self):
        path = os.path.join(_app_data_dir(), DEFAULT_NAME)
        if os.path.exists(path):
            try:
                self.engine.load_json(path)
                return
            except Exception:
                pass
        self.engine.pairs = CipherEngine.russian_pairs()

    def _save_default_table(self):
        try:
            self.engine.save_json(os.path.join(_app_data_dir(), DEFAULT_NAME))
        except Exception:
            pass

    def _sync_from_ui(self):
        self.engine.pairs = [[row.src_input.text, row.dst_input.text] for row in self.pair_rows]

    def _paint_duplicates(self):
        self._sync_from_ui()
        bad_dst, bad_src = self.engine.find_duplicates()
        for row in self.pair_rows:
            for inp, bad in ((row.dst_input, bad_dst), (row.src_input, bad_src)):
                inp.background_color = (1, 0.45, 0.45, 1) if inp.text in bad else (1, 1, 1, 1)
        if bad_dst:
            self.hint_label.text = ("Дубли замен: " + ", ".join(sorted(bad_dst)[:8])
                                    + f" (всего {len(bad_dst)}). Декодирование может быть неоднозначным.")
        elif bad_src:
            self.hint_label.text = "Повторы исходных: " + ", ".join(sorted(bad_src)[:8])
        else:
            self.hint_label.text = f"Таблица готова. Пар: {len(self.engine.pairs)}"

    def _refresh_table_ui(self):
        self.table_box.clear_widgets()
        self.pair_rows = []
        for src, dst in self.engine.pairs:
            row = PairRow(src, dst, on_delete=lambda r: self._delete_row(r), on_change=self._paint_duplicates)
            self.pair_rows.append(row)
            self.table_box.add_widget(row)
        self.table_box.height = max(48 * len(self.pair_rows), 48)
        self._paint_duplicates()

    def _delete_row(self, row):
        self._sync_from_ui()
        if row in self.pair_rows:
            idx = self.pair_rows.index(row)
            if 0 <= idx < len(self.engine.pairs):
                del self.engine.pairs[idx]
        self._refresh_table_ui()
        self._live_update()

    def _fill_russian(self):
        self.engine.pairs = CipherEngine.russian_pairs()
        self._refresh_table_ui()
        self._set_status("Загружена таблица: русский алфавит + цифры.")

    def _fill_english(self):
        self.engine.pairs = CipherEngine.english_pairs()
        self._refresh_table_ui()
        self._set_status("Загружена таблица: английский алфавит + цифры.")

    def _shuffle(self):
        self._sync_from_ui()
        if not self.engine.pairs:
            self._show_error("Пустая таблица", "Сначала заполните таблицу.")
            return
        self.engine.shuffle_values()
        self._refresh_table_ui()
        self._set_status("Ключ перемешан.")

    def _add_pair(self):
        self._sync_from_ui()
        self.engine.pairs.append(["", ""])
        self._refresh_table_ui()

    def _delete_last(self):
        self._sync_from_ui()
        if self.engine.pairs:
            self.engine.pairs.pop()
            self._refresh_table_ui()
        else:
            self._set_status("Таблица пуста — удалять нечего.")

    def _check_duplicates(self):
        self._paint_duplicates()
        bad_dst, bad_src = self.engine.find_duplicates()
        if bad_dst or bad_src:
            msg = ""
            if bad_dst:
                msg += "Одинаковые замены: " + ", ".join(sorted(bad_dst)) + "\n"
            if bad_src:
                msg += "Повторы исходных: " + ", ".join(sorted(bad_src)) + "\n"
            msg += "\nДекодирование с дублями неоднозначно."
            self._show_error("Найдены дубли", msg)
        else:
            self._show_error("Проверка", "Дублей нет, ключ корректен.")

    # --- генератор ключей ---
    def _open_generator(self):
        content = BoxLayout(orientation="vertical", padding=10, spacing=8)
        source_sp = Spinner(text=SOURCE_TITLES["rus"], values=[SOURCE_TITLES[v] for v in SOURCE_VALUES], size_hint_y=None, height=52)
        mode_sp = Spinner(text=GENMODE_TITLES["shuffle"], values=[GENMODE_TITLES[v] for v in GENMODE_VALUES], size_hint_y=None, height=52)
        pool_inp = TextInput(text="!@#$%^&*+=~?ABCXYZ0123456789", multiline=False, size_hint_y=None, height=48)
        min_inp = TextInput(text="1", multiline=False, size_hint_y=None, height=48)
        max_inp = TextInput(text="2", multiline=False, size_hint_y=None, height=48)
        unique_cb = CheckBox(active=True, size_hint=(None, None), size=(48, 48))
        avoid_cb = CheckBox(active=True, size_hint=(None, None), size=(48, 48))
        preview = TextInput(multiline=True, readonly=True, font_size=15)
        holder = {"pairs": []}

        def rev(mapping, text):
            for key, title in mapping.items():
                if title == text:
                    return key
            return list(mapping)[0]

        def generate(*_):
            try:
                source = rev(SOURCE_TITLES, source_sp.text)
                if source == "eng":
                    sources = list(ENGLISH + DIGITS)
                elif source == "current":
                    self._sync_from_ui()
                    sources = [s for s, _ in self.engine.pairs if s]
                else:
                    sources = list(RUSSIAN + DIGITS)
                holder["pairs"] = CipherEngine.generate_pairs(
                    sources, mode=rev(GENMODE_TITLES, mode_sp.text),
                    pool=pool_inp.text, unique=unique_cb.active,
                    avoid_fixed=avoid_cb.active,
                    min_len=int(min_inp.text.strip() or "1"),
                    max_len=int(max_inp.text.strip() or "1"))
            except (ValueError, OverflowError) as exc:
                self._show_error("Генератор ключей", str(exc))
                return
            preview.text = "\n".join(f"{s}  →  {d}" for s, d in holder["pairs"])

        def apply(*_):
            if not holder["pairs"]:
                generate()
            if holder["pairs"]:
                self.engine.pairs = [list(map(str, p)) for p in holder["pairs"]]
                self._refresh_table_ui()
                self._set_status(f"Сгенерирован ключ: пар {len(self.engine.pairs)}.")
                popup.dismiss()

        for label, widget in [("Источник", source_sp), ("Режим", mode_sp), ("Набор символов", pool_inp),
                              ("Мин. длина", min_inp), ("Макс. длина", max_inp)]:
            row = BoxLayout(orientation="horizontal", size_hint_y=None, height=52, spacing=6)
            row.add_widget(Label(text=label, size_hint_x=0.35))
            widget.size_hint_x = 0.65
            row.add_widget(widget)
            content.add_widget(row)
        for label, cb in [("Уникальные значения", unique_cb), ("Без неподвижных точек", avoid_cb)]:
            row = BoxLayout(orientation="horizontal", size_hint_y=None, height=48, spacing=6)
            row.add_widget(cb)
            row.add_widget(Label(text=label))
            content.add_widget(row)
        content.add_widget(Label(text="Предпросмотр", size_hint_y=None, height=28))
        content.add_widget(preview)
        actions = BoxLayout(orientation="horizontal", size_hint_y=None, height=54, spacing=6)
        for text, cmd in [("Сгенерировать заново", generate), ("Применить", apply)]:
            btn = Button(text=text)
            btn.bind(on_press=lambda *_ , c=cmd: c())
            actions.add_widget(btn)
        close_btn = Button(text="Закрыть")
        popup = Popup(title="Генератор ключей", content=content, size_hint=(0.95, 0.9))
        close_btn.bind(on_press=lambda *_: popup.dismiss())
        actions.add_widget(close_btn)
        content.add_widget(actions)
        generate()
        popup.open()

    # --- JSON через текстовый буфер (без файловых диалогов Android) ---
    def _open_json_popup(self):
        content = BoxLayout(orientation="vertical", padding=10, spacing=8)
        text_inp = TextInput(text=_load_pairs_text(), multiline=True, font_size=15)
        hints = Label(text="Формат: строка «исходное<TAB>заменяющее». "
                           "Экспорт кладёт таблицу в буфер обмена.", size_hint_y=None, height=52)
        content.add_widget(hints)
        content.add_widget(text_inp)

        def do_export(*_):
            self._sync_from_ui()
            Clipboard.copy("\n".join(f"{a}\t{b}" for a, b in self.engine.pairs))
            self._set_status("Таблица сохранена в буфер обмена (и в default_table.json).")
            self._save_default_table()

        def do_import(*_):
            try:
                pairs = []
                for line in text_inp.text.splitlines():
                    line = line.strip()
                    if not line:
                        continue
                    parts = line.split("\t") if "\t" in line else line.split(None, 1)
                    if len(parts) < 2:
                        raise ValueError(f"Неверная строка: {line!r}")
                    pairs.append([parts[0], parts[1].strip()])
                self.engine.pairs = pairs
            except ValueError as exc:
                self._show_error("Ошибка загрузки", str(exc))
                return
            self._refresh_table_ui()
            self._set_status(f"Таблица загружена (пар: {len(self.engine.pairs)})")
            popup.dismiss()

        actions = BoxLayout(orientation="horizontal", size_hint_y=None, height=54, spacing=6)
        for text, cmd in [("Экспорт", do_export), ("Импорт из текста", do_import)]:
            btn = Button(text=text)
            btn.bind(on_press=lambda *_ , c=cmd: c())
            actions.add_widget(btn)
        close_btn = Button(text="Закрыть")
        popup = Popup(title="Ключ (текст/буфер обмена)", content=content, size_hint=(0.95, 0.85))
        close_btn.bind(on_press=lambda *_: popup.dismiss())
        actions.add_widget(close_btn)
        content.add_widget(actions)
        popup.open()

    def on_stop(self):
        try:
            self._sync_from_ui()
            self._save_default_table()
        except Exception:
            pass


if __name__ == "__main__":
    CipherApp().run()






