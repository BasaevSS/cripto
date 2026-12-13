# -*- coding: utf-8 -*-
"""Шифратор по таблице замены (CustomTkinter). Запуск: python main.py
Разработчик: Dasaev_SS"""
import json
import random
import sys
from pathlib import Path
from tkinter import filedialog, messagebox

import customtkinter as ctk

from cipher_core import (
    CipherEngine, AlgorithmCipher, RUSSIAN, RUSSIAN_LOWER, ENGLISH,
    ENGLISH_LOWER, DIGITS, DEFAULT_NAME,
)


def app_dir() -> Path:
    if getattr(sys, "frozen", False):
        return Path(sys.executable).resolve().parent
    return Path(__file__).resolve().parent


def default_table_path() -> Path:
    return app_dir() / DEFAULT_NAME


class KeyGeneratorDialog:
    """Окно генерации случайного ключа (применять / сохранять JSON)."""

    def __init__(self, win, app):
        self.win = win
        self.app = app
        self.pairs = []
        self.source_var = ctk.StringVar(value="rus")
        self.mode_var = ctk.StringVar(value="shuffle")
        self.pool_var = ctk.StringVar(value="!@#$%^&*+=~?ABCXYZ0123456789")
        self.min_len_var = ctk.StringVar(value="1")
        self.max_len_var = ctk.StringVar(value="2")
        self.unique_var = ctk.BooleanVar(value=True)
        self.avoid_fixed_var = ctk.BooleanVar(value=True)
        self._build()
        self._generate()

    def _build(self):
        frame = ctk.CTkFrame(self.win)
        frame.pack(fill="both", expand=True, padx=12, pady=12)
        frame.grid_columnconfigure(1, weight=1)
        frame.grid_rowconfigure(7, weight=1)

        ctk.CTkLabel(frame, text="Источник",
                     font=ctk.CTkFont(size=13, weight="bold")).grid(
                         row=0, column=0, sticky="w", padx=8, pady=(8, 2))
        sources = ctk.CTkFrame(frame, fg_color="transparent")
        sources.grid(row=0, column=1, sticky="ew", padx=8, pady=(8, 2))
        for text, value in [("Русский А–Я + 0–9", "rus"),
                            ("English A–Z + 0–9", "eng"),
                            ("Текущие исходные", "current")]:
            ctk.CTkRadioButton(sources, text=text, variable=self.source_var,
                               value=value, command=self._update_fields).pack(
                                   side="left", padx=(0, 8))

        ctk.CTkLabel(frame, text="Режим",
                     font=ctk.CTkFont(size=13, weight="bold")).grid(
                         row=1, column=0, sticky="w", padx=8, pady=2)
        modes = ctk.CTkFrame(frame, fg_color="transparent")
        modes.grid(row=1, column=1, sticky="ew", padx=8, pady=2)
        for text, value in [("Перестановка", "shuffle"),
                            ("Набор символов", "pool"),
                            ("Случайные строки", "random")]:
            ctk.CTkRadioButton(modes, text=text, variable=self.mode_var,
                               value=value, command=self._update_fields).pack(
                                   side="left", padx=(0, 8))

        ctk.CTkLabel(frame, text="Набор символов",
                     font=ctk.CTkFont(size=13, weight="bold")).grid(
                         row=2, column=0, sticky="w", padx=8, pady=2)
        self.pool_entry = ctk.CTkEntry(frame, textvariable=self.pool_var)
        self.pool_entry.grid(row=2, column=1, sticky="ew", padx=8, pady=2)
        presets = ctk.CTkFrame(frame, fg_color="transparent")
        presets.grid(row=3, column=1, sticky="ew", padx=8, pady=2)
        for text, value in [("Символы", "!@#$%^&*+=~"),
                            ("A–Z 0–9", ENGLISH + DIGITS),
                            ("А–Я 0–9", RUSSIAN + DIGITS)]:
            ctk.CTkButton(presets, text=text, width=110, height=26,
                          command=lambda v=value: self.pool_var.set(v)).pack(
                              side="left", padx=(0, 6))

        lengths = ctk.CTkFrame(frame, fg_color="transparent")
        lengths.grid(row=4, column=0, columnspan=2, sticky="ew", padx=8, pady=2)
        ctk.CTkLabel(lengths, text="Длина замены:").pack(side="left")
        self.min_entry = ctk.CTkEntry(lengths, textvariable=self.min_len_var, width=46)
        self.min_entry.pack(side="left", padx=(8, 3))
        ctk.CTkLabel(lengths, text="…").pack(side="left")
        self.max_entry = ctk.CTkEntry(lengths, textvariable=self.max_len_var, width=46)
        self.max_entry.pack(side="left", padx=3)

        options = ctk.CTkFrame(frame, fg_color="transparent")
        options.grid(row=5, column=0, columnspan=2, sticky="ew", padx=8, pady=2)
        ctk.CTkCheckBox(options, text="Уникальные значения",
                        variable=self.unique_var).pack(side="left", padx=(0, 14))
        ctk.CTkCheckBox(options, text="Без неподвижных точек",
                        variable=self.avoid_fixed_var).pack(side="left")

        ctk.CTkLabel(frame, text="Предпросмотр",
                     font=ctk.CTkFont(size=13, weight="bold")).grid(
                         row=6, column=0, sticky="w", padx=8, pady=(8, 2))
        self.preview = ctk.CTkTextbox(frame, height=190)
        self.preview.grid(row=7, column=0, columnspan=2, sticky="nsew", padx=8, pady=2)

        actions = ctk.CTkFrame(frame, fg_color="transparent")
        actions.grid(row=8, column=0, columnspan=2, sticky="ew", padx=8, pady=(4, 8))
        ctk.CTkButton(actions, text="Сгенерировать заново",
                      command=self._generate).pack(side="left", padx=(0, 6))
        ctk.CTkButton(actions, text="Применить",
                      command=self._apply).pack(side="left", padx=6)
        ctk.CTkButton(actions, text="Сохранить JSON",
                      command=self._save).pack(side="left", padx=6)
        ctk.CTkButton(actions, text="Закрыть",
                      command=self.win.destroy).pack(side="right")

    def _update_fields(self):
        mode = self.mode_var.get()
        self.pool_entry.configure(state="normal" if mode != "shuffle" else "disabled")
        self.min_entry.configure(state="normal" if mode == "random" else "disabled")
        self.max_entry.configure(state="normal" if mode == "random" else "disabled")

    def _sources(self):
        if self.source_var.get() == "eng":
            return list(ENGLISH + DIGITS)
        if self.source_var.get() == "current":
            self.app._sync_from_ui()
            return [src for src, _ in self.app.engine.pairs if src]
        return list(RUSSIAN + DIGITS)

    def _generate(self):
        try:
            min_len = int(self.min_len_var.get().strip() or "1")
            max_len = int(self.max_len_var.get().strip() or "1")
            self.pairs = CipherEngine.generate_pairs(
                self._sources(), mode=self.mode_var.get(),
                pool=self.pool_var.get(), unique=self.unique_var.get(),
                avoid_fixed=self.avoid_fixed_var.get(),
                min_len=min_len, max_len=max_len)
        except (ValueError, OverflowError) as exc:
            messagebox.showwarning("Генератор ключей", str(exc), parent=self.win)
            return
        text = "\n".join(f"{src}  →  {dst}" for src, dst in self.pairs)
        self.preview.delete("1.0", "end")
        self.preview.insert("1.0", text)

    def _apply(self):
        if not self.pairs:
            self._generate()
        if self.pairs:
            self.app._apply_generated_pairs(self.pairs)
            self.win.destroy()

    def _save(self):
        if not self.pairs:
            self._generate()
        if not self.pairs:
            return
        path = filedialog.asksaveasfilename(
            parent=self.win, title="Сохранить сгенерированный ключ",
            defaultextension=".json",
            filetypes=[("JSON-файл ключа", "*.json"), ("Все файлы", "*.*")],
            initialfile="generated_key.json")
        if not path:
            return
        try:
            CipherEngine(self.pairs).save_json(path)
        except OSError as exc:
            messagebox.showerror("Ошибка сохранения", str(exc), parent=self.win)
            return
        self.app.status_var.set(f"Сгенерированный ключ сохранён: {path}")


class SubstitutionCipherApp(ctk.CTk):

    def __init__(self):
        super().__init__()
        ctk.set_appearance_mode("dark")
        ctk.set_default_color_theme("dark-blue")
        self.title("Шифратор по таблице замены — Dasaev_SS")
        self.geometry("1180x720")
        self.minsize(900, 560)

        self.engine = CipherEngine()
        self.row_widgets = []  # [(src_entry, dst_entry), ...]
        self.last_mode = "encode"  # для live-режима

        self.case_var = ctk.BooleanVar(value=True)
        self.live_var = ctk.BooleanVar(value=False)
        self.theme_var = ctk.BooleanVar(value=False)  # False=тёмная
        self.status_var = ctk.StringVar(value="Готово")
        # --- параметры алгоритмов ---
        self.cipher_mode_var = ctk.StringVar(value="table")
        self.algo_var = ctk.StringVar(value="caesar")
        self.alphabet_var = ctk.StringVar(value="auto")
        self.caesar_shift_var = ctk.StringVar(value="3")
        self.affine_a_var = ctk.StringVar(value="5")
        self.affine_b_var = ctk.StringVar(value="8")
        self.vigenere_key_var = ctk.StringVar(value="KEY")
        self.rail_fence_var = ctk.StringVar(value="3")
        self.xor_key_var = ctk.StringVar(value="KEY")

        self._build_layout()
        self._load_default_or_russian()
        self.protocol("WM_DELETE_WINDOW", self._on_close)

    # --- построение интерфейса -----------------------------------------
    def _build_layout(self):
        self.grid_columnconfigure(1, weight=1)
        self.grid_rowconfigure(1, weight=1)

        header = ctk.CTkFrame(self)
        header.grid(row=0, column=0, columnspan=2, sticky="ew", padx=10, pady=(10, 5))
        ctk.CTkLabel(header, text="Шифратор по таблице замены",
                     font=ctk.CTkFont(size=18, weight="bold")).pack(
            side="left", padx=12, pady=8)
        ctk.CTkLabel(header, text="Разработчик: Dasaev_SS",
                     font=ctk.CTkFont(size=12)).pack(side="left", padx=4)
        ctk.CTkSwitch(header, text="Светлая тема", variable=self.theme_var,
                      command=self._toggle_theme).pack(side="right", padx=12)

        left = ctk.CTkFrame(self, width=390)
        left.grid(row=1, column=0, sticky="nsew", padx=(10, 5), pady=5)
        left.grid_propagate(False)
        self._build_editor(left)

        right = ctk.CTkFrame(self)
        right.grid(row=1, column=1, sticky="nsew", padx=(5, 10), pady=5)
        right.grid_columnconfigure(0, weight=1)
        right.grid_rowconfigure(1, weight=1)
        right.grid_rowconfigure(3, weight=1)
        self._build_workspace(right)

        ctk.CTkLabel(self, textvariable=self.status_var, anchor="w").grid(
            row=2, column=0, columnspan=2, sticky="ew", padx=12, pady=(2, 6))

    def _toggle_theme(self):
        mode = "light" if self.theme_var.get() else "dark"
        ctk.set_appearance_mode(mode)
    def _build_editor(self, parent):
        parent.grid_columnconfigure(0, weight=1)
        parent.grid_rowconfigure(2, weight=1)
        ctk.CTkLabel(parent, text="Редактор ключа",
                     font=ctk.CTkFont(size=15, weight="bold")).grid(
            row=0, column=0, sticky="w", padx=12, pady=(10, 4))

        btns = ctk.CTkFrame(parent, fg_color="transparent")
        btns.grid(row=1, column=0, sticky="ew", padx=8, pady=4)
        for i in range(3):
            btns.grid_columnconfigure(i, weight=1)
        ctk.CTkButton(btns, text="Русский А–Я + 0–9", height=30,
                      command=self._fill_russian).grid(row=0, column=0, padx=3, pady=2, sticky="ew")
        ctk.CTkButton(btns, text="English A–Z + 0–9", height=30,
                      command=self._fill_english).grid(row=0, column=1, padx=3, pady=2, sticky="ew")
        ctk.CTkButton(btns, text="Перемешать ключ", height=30,
                      command=self._shuffle).grid(row=0, column=2, padx=3, pady=2, sticky="ew")
        ctk.CTkButton(btns, text="＋ Пара", height=30,
                      command=self._add_pair).grid(row=1, column=0, padx=3, pady=2, sticky="ew")
        ctk.CTkButton(btns, text="− Строку", height=30,
                      command=self._delete_last).grid(row=1, column=1, padx=3, pady=2, sticky="ew")
        ctk.CTkButton(btns, text="Проверить дубли", height=30,
                      command=self._check_duplicates).grid(row=1, column=2, padx=3, pady=2, sticky="ew")
        ctk.CTkButton(btns, text="Сохранить JSON", height=30,
                      command=self._save_file).grid(row=2, column=0, padx=3, pady=2, sticky="ew")
        ctk.CTkButton(btns, text="Загрузить JSON", height=30,
                      command=self._load_file).grid(row=2, column=1, padx=3, pady=2, sticky="ew")
        ctk.CTkButton(btns, text="Генератор ключей", height=30,
                      command=self._open_key_generator).grid(row=2, column=2, padx=3, pady=2, sticky="ew")

        self.scroll = ctk.CTkScrollableFrame(parent)
        self.scroll.grid(row=3, column=0, sticky="nsew", padx=8, pady=(4, 8))
        self.scroll.grid_columnconfigure(0, weight=1)
        self.scroll.grid_columnconfigure(1, weight=1)
        self.scroll.grid_columnconfigure(2, weight=0)
        parent.grid_rowconfigure(3, weight=1)
        hint = ctk.CTkLabel(parent, text="Исходное → Заменяющее. Дубли подсвечиваются красным.",
                            font=ctk.CTkFont(size=11), text_color="gray")
        hint.grid(row=4, column=0, sticky="w", padx=12, pady=(0, 8))
    def _build_workspace(self, parent):
        modes = ctk.CTkFrame(parent, fg_color="transparent")
        modes.grid(row=0, column=0, sticky="ew", padx=10, pady=(8, 2))
        ctk.CTkLabel(modes, text="Режим:",
                     font=ctk.CTkFont(size=13, weight="bold")).pack(side="left")
        ctk.CTkRadioButton(modes, text="Таблица замены", variable=self.cipher_mode_var,
                           value="table", command=self._update_algo_panel).pack(side="left", padx=(10, 6))
        ctk.CTkRadioButton(modes, text="Алгоритмы", variable=self.cipher_mode_var,
                           value="algo", command=self._update_algo_panel).pack(side="left")
        ctk.CTkLabel(parent, text="Исходный текст",
                     font=ctk.CTkFont(size=14, weight="bold")).grid(
            row=1, column=0, sticky="w", padx=12, pady=(2, 2))
        self.algo_panel = ctk.CTkFrame(parent)
        self.algo_panel.grid(row=2, column=0, sticky="ew", padx=10, pady=(6, 2))
        self._build_algo_panel(self.algo_panel)
        self.input_text = ctk.CTkTextbox(parent, font=ctk.CTkFont(size=14))
        self.input_text.grid(row=3, column=0, sticky="nsew", padx=10, pady=4)
        self.input_text.bind("<KeyRelease>", lambda e: self._live_update())

        row = ctk.CTkFrame(parent, fg_color="transparent")
        row.grid(row=4, column=0, sticky="ew", padx=8, pady=6)
        for i in range(5):
            row.grid_columnconfigure(i, weight=1)
        ctk.CTkButton(row, text="Закодировать →", height=36,
                      command=self._encode).grid(row=0, column=0, padx=3, sticky="ew")
        ctk.CTkButton(row, text="← Раскодировать", height=36,
                      command=self._decode).grid(row=0, column=1, padx=3, sticky="ew")
        ctk.CTkButton(row, text="Поменять местами", height=36,
                      command=self._swap).grid(row=0, column=2, padx=3, sticky="ew")
        ctk.CTkButton(row, text="Копировать результат", height=36,
                      command=self._copy_result).grid(row=0, column=3, padx=3, sticky="ew")
        ctk.CTkButton(row, text="Очистить", height=36,
                      command=self._clear).grid(row=0, column=4, padx=3, sticky="ew")

        opts = ctk.CTkFrame(parent, fg_color="transparent")
        opts.grid(row=5, column=0, sticky="ew", padx=10, pady=(2, 8))
        ctk.CTkCheckBox(opts, text="Учитывать регистр", variable=self.case_var,
                        command=self._live_update).pack(side="left", padx=(0, 14))
        ctk.CTkCheckBox(opts, text="Автоматический перевод при вводе",
                        variable=self.live_var).pack(side="left")

        ctk.CTkLabel(parent, text="Результат",
                     font=ctk.CTkFont(size=14, weight="bold")).grid(
            row=6, column=0, sticky="w", padx=12, pady=(2, 2))
        self.output_text = ctk.CTkTextbox(parent, font=ctk.CTkFont(size=14))
        self.output_text.grid(row=7, column=0, sticky="nsew", padx=10, pady=(0, 10))

        # переопределяем веса строк рабочей области под новую сетку
        parent.grid_rowconfigure(3, weight=1)
        parent.grid_rowconfigure(7, weight=1)
        self._update_algo_panel()

    def _build_algo_panel(self, parent):
        parent.grid_columnconfigure(1, weight=1)
        ctk.CTkLabel(parent, text="Алгоритм:",
                     font=ctk.CTkFont(size=13, weight="bold")).grid(row=0, column=0, sticky="w", padx=8, pady=(6, 2))
        self.algo_menu = ctk.CTkOptionMenu(
            parent, variable=self.algo_var, width=250, command=lambda *_: self._update_algo_panel(),
            values=["caesar", "atbash", "affine", "vigenere", "railfence", "xorhex"])
        self.algo_menu.grid(row=0, column=1, sticky="w", padx=8, pady=(6, 2))
        ctk.CTkLabel(parent, text="Алфавит:").grid(row=1, column=0, sticky="w", padx=8, pady=2)
        ctk.CTkOptionMenu(
            parent, variable=self.alphabet_var, width=250,
            values=["auto", "rus", "eng"]).grid(row=1, column=1, sticky="w", padx=8, pady=2)

        self.caesar_row = ctk.CTkFrame(parent, fg_color="transparent")
        self.caesar_row.grid(row=2, column=0, columnspan=2, sticky="ew", padx=8, pady=2)
        ctk.CTkLabel(self.caesar_row, text="Сдвиг:").pack(side="left")
        ctk.CTkEntry(self.caesar_row, textvariable=self.caesar_shift_var, width=80).pack(side="left", padx=6)

        self.affine_row = ctk.CTkFrame(parent, fg_color="transparent")
        self.affine_row.grid(row=3, column=0, columnspan=2, sticky="ew", padx=8, pady=2)
        ctk.CTkLabel(self.affine_row, text="a / b:").pack(side="left")
        ctk.CTkEntry(self.affine_row, textvariable=self.affine_a_var, width=64).pack(side="left", padx=(6, 3))
        ctk.CTkEntry(self.affine_row, textvariable=self.affine_b_var, width=64).pack(side="left", padx=3)

        self.vigenere_row = ctk.CTkFrame(parent, fg_color="transparent")
        self.vigenere_row.grid(row=4, column=0, columnspan=2, sticky="ew", padx=8, pady=2)
        ctk.CTkLabel(self.vigenere_row, text="Ключ:").pack(side="left")
        ctk.CTkEntry(self.vigenere_row, textvariable=self.vigenere_key_var, width=240).pack(side="left", padx=6)

        self.railfence_row = ctk.CTkFrame(parent, fg_color="transparent")
        self.railfence_row.grid(row=5, column=0, columnspan=2, sticky="ew", padx=8, pady=2)
        ctk.CTkLabel(self.railfence_row, text="Рельсы:").pack(side="left")
        ctk.CTkEntry(self.railfence_row, textvariable=self.rail_fence_var, width=80).pack(side="left", padx=6)

        self.xor_row = ctk.CTkFrame(parent, fg_color="transparent")
        self.xor_row.grid(row=6, column=0, columnspan=2, sticky="ew", padx=8, pady=(2, 6))
        ctk.CTkLabel(self.xor_row, text="Ключ XOR:").pack(side="left")
        ctk.CTkEntry(self.xor_row, textvariable=self.xor_key_var, width=240).pack(side="left", padx=6)

    def _update_algo_panel(self):
        self.algo_panel.grid_remove() if self.cipher_mode_var.get() == "table" else self.algo_panel.grid()
        algo = self.algo_var.get()
        self.caesar_row.grid_remove() if algo != "caesar" else self.caesar_row.grid()
        self.affine_row.grid_remove() if algo != "affine" else self.affine_row.grid()
        self.vigenere_row.grid_remove() if algo != "vigenere" else self.vigenere_row.grid()
        self.railfence_row.grid_remove() if algo != "railfence" else self.railfence_row.grid()
        self.xor_row.grid_remove() if algo != "xorhex" else self.xor_row.grid()

    def _current_algo_kwargs(self):
        algo = self.algo_var.get()
        if algo == "caesar":
            return {"algo": algo, "alphabet": self.alphabet_var.get(),
                    "shift": int(self.caesar_shift_var.get().strip() or "0")}
        if algo == "affine":
            return {"algo": algo, "alphabet": self.alphabet_var.get(),
                    "a": int(self.affine_a_var.get().strip() or "1"),
                    "b": int(self.affine_b_var.get().strip() or "0")}
        if algo == "vigenere":
            key = self.vigenere_key_var.get()
            if not key.strip():
                raise ValueError("Введите ключ Виженера.")
            return {"algo": algo, "alphabet": self.alphabet_var.get(), "key": key}
        if algo == "railfence":
            return {"algo": algo,
                    "rails": int(self.rail_fence_var.get().strip() or "1")}
        if algo == "xorhex":
            key = self.xor_key_var.get()
            if not key.strip():
                raise ValueError("Введите ключ XOR.")
            return {"algo": algo, "key": key}
        return {"algo": algo, "alphabet": self.alphabet_var.get()}

    # --- редактор таблицы ------------------------------------------------
    def _refresh_table_ui(self):
        for child in self.scroll.winfo_children():
            child.destroy()
        self.row_widgets.clear()
        for i, (src, dst) in enumerate(self.engine.pairs):
            s = ctk.CTkEntry(self.scroll, width=90)
            s.insert(0, src)
            s.grid(row=i, column=0, padx=4, pady=2, sticky="ew")
            d = ctk.CTkEntry(self.scroll, width=90)
            d.insert(0, dst)
            d.grid(row=i, column=1, padx=4, pady=2, sticky="ew")
            del_btn = ctk.CTkButton(self.scroll, text="×", width=28, height=26,
                                    fg_color="transparent", text_color="gray",
                                    command=lambda idx=i: self._delete_row(idx))
            del_btn.grid(row=i, column=2, padx=2, pady=2)
            s.bind("<KeyRelease>", lambda e: (self._sync_from_ui(), self._paint_duplicates()))
            d.bind("<KeyRelease>", lambda e: (self._sync_from_ui(), self._paint_duplicates()))
            self.row_widgets.append((s, d))
        self._paint_duplicates()
    def _sync_from_ui(self):
        self.engine.pairs = [
            [s.get(), d.get()] for s, d in self.row_widgets
        ]

    def _paint_duplicates(self):
        self._sync_from_ui()
        bad_dst, bad_src = self.engine.find_duplicates()
        for s, d in self.row_widgets:
            try:
                if d.get() and d.get() in bad_dst:
                    d.configure(border_color="#D32F2F")
                else:
                    d.configure(border_color="#3B8ED0")
                if s.get() and s.get() in bad_src:
                    s.configure(border_color="#D32F2F")
                else:
                    s.configure(border_color="#3B8ED0")
            except Exception:
                pass
        if bad_dst:
            self.status_var.set(
                f"Внимание: дублирующиеся замены: {', '.join(sorted(bad_dst)[:8])} "
                f"(всего {len(bad_dst)}). Декодирование может быть неоднозначным.")
        elif bad_src:
            self.status_var.set(
                f"Внимание: повторяющиеся исходные символы: "
                f"{', '.join(sorted(bad_src)[:8])}.")
        else:
            self.status_var.set(f"Таблица готова. Пар: {len(self.engine.pairs)}")

    def _check_duplicates(self):
        bad_dst, bad_src = self.engine.find_duplicates()
        self._paint_duplicates()
        if bad_dst or bad_src:
            msg = ""
            if bad_dst:
                msg += f"Одинаковые замены: {', '.join(sorted(bad_dst))}\n"
            if bad_src:
                msg += f"Повторы исходных: {', '.join(sorted(bad_src))}\n"
            msg += "\nДекодирование с дублями неоднозначно."
            messagebox.showwarning("Найдены дубли", msg)
        else:
            messagebox.showinfo("Проверка", "Дублей нет, ключ корректен.")

    def _fill_russian(self):
        self.engine.pairs = CipherEngine.russian_pairs()
        self._refresh_table_ui()
        self._live_update()
        self.status_var.set("Загружена таблица: русский алфавит + цифры.")

    def _fill_english(self):
        self.engine.pairs = CipherEngine.english_pairs()
        self._refresh_table_ui()
        self._live_update()
        self.status_var.set("Загружена таблица: английский алфавит + цифры.")

    def _shuffle(self):
        self._sync_from_ui()
        if not self.engine.pairs:
            messagebox.showwarning("Пустая таблица",
                                   "Сначала заполните таблицу (кнопки выше).")
            return
        self.engine.shuffle_values()
        self._refresh_table_ui()
        self._live_update()
        self.status_var.set("Ключ перемешан.")

    def _open_key_generator(self):
        win = ctk.CTkToplevel(self)
        win.title("Генератор ключей")
        win.geometry("560x660")
        win.minsize(500, 600)
        win.transient(self)
        win.grab_set()
        KeyGeneratorDialog(win, self)

    def _apply_generated_pairs(self, pairs):
        self.engine.pairs = [list(map(str, p)) for p in pairs]
        self._refresh_table_ui()
        self._live_update()
        self.status_var.set(f"Сгенерирован ключ: пар {len(self.engine.pairs)}.")

    def _add_pair(self):
        self._sync_from_ui()
        self.engine.pairs.append(["", ""])
        self._refresh_table_ui()
        if self.row_widgets:
            self.row_widgets[-1][0].focus_set()

    def _delete_row(self, idx):
        self._sync_from_ui()
        if 0 <= idx < len(self.engine.pairs):
            del self.engine.pairs[idx]
        self._refresh_table_ui()
        self._live_update()

    def _delete_last(self):
        self._sync_from_ui()
        if self.engine.pairs:
            self.engine.pairs.pop()
            self._refresh_table_ui()
            self._live_update()
        else:
            self.status_var.set("Таблица пуста — удалять нечего.")
    # --- рабочая область -------------------------------------------------
    def _get_input(self):
        return self.input_text.get("1.0", "end-1c")

    def _set_output(self, text):
        self.output_text.delete("1.0", "end")
        self.output_text.insert("1.0", text)

    def _encode(self):
        self._sync_from_ui()
        self.last_mode = "encode"
        text = self._get_input()
        if not text:
            self.status_var.set("Введите исходный текст.")
            return
        try:
            result = self._transform(text, encode=True)
        except (ValueError, OverflowError) as exc:
            messagebox.showwarning("Алгоритм", str(exc))
            return
        self._set_output(result)
        self.status_var.set("Текст закодирован.")

    def _transform(self, text, encode=True):
        if self.cipher_mode_var.get() == "table":
            if encode:
                return self.engine.encode(text, self.case_var.get())
            return self.engine.decode(text, self.case_var.get())
        kwargs = self._current_algo_kwargs()
        if encode:
            return CipherEngine.algo_encrypt(text=text, **kwargs)
        return CipherEngine.algo_decrypt(text=text, **kwargs)

    def _decode(self):
        self._sync_from_ui()
        self.last_mode = "decode"
        text = self._get_input()
        if not text:
            self.status_var.set("Введите текст для раскодирования.")
            return
        try:
            result = self._transform(text, encode=False)
        except (ValueError, OverflowError) as exc:
            messagebox.showwarning("Алгоритм", str(exc))
            return
        self._set_output(result)
        self.status_var.set("Текст раскодирован.")

    def _live_update(self, *_):
        if not self.live_var.get():
            return
        self._sync_from_ui()
        text = self._get_input()
        try:
            if self.last_mode == "decode":
                result = self._transform(text, encode=False)
            else:
                result = self._transform(text, encode=True)
        except (ValueError, OverflowError):
            return
        self._set_output(result)

    def _swap(self):
        result = self.output_text.get("1.0", "end-1c")
        if not result:
            self.status_var.set("Поле результата пусто — нечего переносить.")
            return
        self.input_text.delete("1.0", "end")
        self.input_text.insert("1.0", result)
        self._set_output("")
        self.status_var.set("Результат перенесён в поле ввода.")

    def _copy_result(self):
        text = self.output_text.get("1.0", "end-1c")
        if not text:
            self.status_var.set("Результат пустой — копировать нечего.")
            return
        self.clipboard_clear()
        self.clipboard_append(text)
        self.status_var.set("Результат скопирован в буфер обмена.")

    def _clear(self):
        self.input_text.delete("1.0", "end")
        self._set_output("")
        self.status_var.set("Очищено.")
    # --- файлы -----------------------------------------------------------
    def _save_file(self):
        self._sync_from_ui()
        path = filedialog.asksaveasfilename(
            title="Сохранить таблицу замены",
            defaultextension=".json",
            filetypes=[("JSON-файл ключа", "*.json"), ("Все файлы", "*.*")],
            initialfile="my_table.json",
        )
        if not path:
            return
        try:
            self.engine.save_json(path)
            self.status_var.set(f"Таблица сохранена: {path}")
        except OSError as exc:
            messagebox.showerror("Ошибка сохранения", f"Не удалось сохранить файл:\n{exc}")

    def _load_file(self):
        path = filedialog.askopenfilename(
            title="Загрузить таблицу замены",
            filetypes=[("JSON-файл ключа", "*.json"), ("Все файлы", "*.*")],
        )
        if not path:
            return
        try:
            self.engine.load_json(path)
        except (OSError, json.JSONDecodeError, ValueError) as exc:
            messagebox.showerror(
                "Ошибка загрузки",
                f"Файл повреждён или имеет неверный формат:\n{exc}")
            return
        self._refresh_table_ui()
        self._live_update()
        self.status_var.set(f"Таблица загружена: {path} (пар: {len(self.engine.pairs)})")

    def _load_default_or_russian(self):
        path = default_table_path()
        if path.exists():
            try:
                self.engine.load_json(path)
                self.status_var.set(
                    f"Загружена последняя таблица из {DEFAULT_NAME} "
                    f"(пар: {len(self.engine.pairs)})")
            except (OSError, json.JSONDecodeError, ValueError):
                self.engine.pairs = CipherEngine.russian_pairs()
                self.status_var.set(
                    f"{DEFAULT_NAME} повреждён — загружена русская таблица по умолчанию.")
        else:
            self.engine.pairs = CipherEngine.russian_pairs()
            self.status_var.set("Загружена русская таблица по умолчанию (А–Я + 0–9).")
        self._refresh_table_ui()

    def _on_close(self):
        try:
            self._sync_from_ui()
            self.engine.save_json(default_table_path())
        except OSError:
            pass
        self.destroy()


def main():
    try:
        import customtkinter  # noqa: F401
    except ImportError:
        print("Установите customtkinter: pip install customtkinter")
        return
    app = SubstitutionCipherApp()
    app.mainloop()


if __name__ == "__main__":
    main()







