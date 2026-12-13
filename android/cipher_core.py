# -*- coding: utf-8 -*-
"""Ядро шифрования (без GUI): используется десктопным и Android-вариантами."""
import json
import random
from pathlib import Path

RUSSIAN = "АБВГДЕЁЖЗИЙКЛМНОПРСТУФХЦЧШЩЪЫЬЭЮЯ"
RUSSIAN_LOWER = "абвгдеёжзийклмнопрстуфхцчшщъыьэюя"
ENGLISH = "ABCDEFGHIJKLMNOPQRSTUVWXYZ"
ENGLISH_LOWER = "abcdefghijklmnopqrstuvwxyz"
DIGITS = "0123456789"
DEFAULT_NAME = "default_table.json"

class CipherEngine:
    """Логика шифрования. Таблица — список пар [исходный, заменяющий]."""

    def __init__(self, pairs=None):
        self.pairs = [[str(a), str(b)] for a, b in (pairs or [])]

    @staticmethod
    def make_pairs(alphabet: str):
        chars = list(alphabet) + list(DIGITS)
        return [[ch, ch] for ch in chars]

    @classmethod
    def russian_pairs(cls):
        return cls.make_pairs(RUSSIAN)

    @classmethod
    def english_pairs(cls):
        return cls.make_pairs(ENGLISH)

    @classmethod
    def generate_pairs(cls, sources, *, mode="shuffle", pool="",
                       unique=True, avoid_fixed=False,
                       min_len=1, max_len=1):
        """Генерирует случайную таблицу замен для списка исходных символов.

        mode: "shuffle" — перестановка самих исходных;
              "pool" — случайная выборка из pool (без повторов при unique=True);
              "random" — случайные строки длиной min_len..max_len из pool.
        """
        # Убираем пустые и повторяющиеся исходные, сохраняем порядок.
        srcs, seen = [], set()
        for ch in sources:
            ch = str(ch)
            if ch and ch not in seen:
                seen.add(ch)
                srcs.append(ch)
        if not srcs:
            raise ValueError("Не задан ни один исходный символ.")
        if min_len < 1:
            min_len = 1
        if max_len < min_len:
            max_len = min_len

        if mode == "shuffle":
            targets = list(srcs)
            for _ in range(200):
                random.shuffle(targets)
                if not avoid_fixed or all(t != s for s, t in zip(srcs, targets)):
                    break
            return [[s, t] for s, t in zip(srcs, targets)]

        pool_chars = list(dict.fromkeys(str(c) for c in pool if str(c)))
        if not pool_chars:
            raise ValueError("Пустой набор символов для генерации.")

        if mode == "pool":
            if unique and len(pool_chars) < len(srcs):
                raise ValueError(
                    f"В наборе только {len(pool_chars)} символов, "
                    f"а исходных {len(srcs)}. Отключите «Уникальные значения» "
                    "или выберите другой набор.")
            if unique:
                targets = random.sample(pool_chars, len(srcs))
            else:
                targets = [random.choice(pool_chars) for _ in srcs]
            if avoid_fixed:
                targets = cls._avoid_fixed(srcs, targets, pool_chars, unique)
            return [[s, t] for s, t in zip(srcs, targets)]

        if mode == "random":
            targets, used = [], set()
            for s in srcs:
                for _ in range(500):
                    length = random.randint(min_len, max_len)
                    cand = "".join(random.choice(pool_chars) for _ in range(length))
                    if avoid_fixed and cand == s:
                        continue
                    if unique and cand in used:
                        continue
                    used.add(cand)
                    targets.append(cand)
                    break
                else:
                    raise ValueError(
                        "Не удалось подобрать уникальное значение для "
                        f"«{s}»: набор символов слишком мал.")
            return [[s, t] for s, t in zip(srcs, targets)]

        raise ValueError(f"Неизвестный режим генерации: {mode}")

    @staticmethod
    def _avoid_fixed(srcs, targets, pool_chars, unique):
        """Убирает совпадения target==source заменами внутри пула."""
        targets = list(targets)
        for i, s in enumerate(srcs):
            if targets[i] != s:
                continue
            spare = next((c for c in pool_chars
                          if c not in targets and c != s), None)
            if spare is None and unique:
                # Меняемся с другой строкой, у которой нет совпадения.
                for j, other in enumerate(targets):
                    if j != i and targets[j] != srcs[j] and other != s and targets[i] != srcs[j]:
                        targets[i], targets[j] = targets[j], targets[i]
                        break
            elif spare is not None:
                targets[i] = spare
        return targets

    def shuffle_values(self):
        """Случайно переставляет значения; дубли заменяет уникальными."""
        if not self.pairs:
            return
        values = [d for _, d in self.pairs]
        random.shuffle(values)
        sources = [s for s, _ in self.pairs]
        used, result = set(), []
        for val in values:
            if val not in used:
                result.append(val)
                used.add(val)
            else:
                for cand in random.sample(sources, len(sources)):
                    if cand not in used:
                        result.append(cand)
                        used.add(cand)
                        break
                else:
                    result.append(val)
        for row, val in zip(self.pairs, result):
            row[1] = val
    def find_duplicates(self):
        """(дубли замен, дубли исходных). Пустые строки игнорируются."""
        def dups(idx):
            counts, bad = {}, set()
            for row in self.pairs:
                k = row[idx]
                if not k:
                    continue
                counts[k] = counts.get(k, 0) + 1
                if counts[k] > 1:
                    bad.add(k)
            return bad

        seen, bad_dst = {}, set()
        for src, dst in self.pairs:
            if not dst:
                continue
            if dst in seen and seen[dst] != src:
                bad_dst.add(dst)
            seen.setdefault(dst, src)
        return bad_dst, dups(0)

    @staticmethod
    def _replace_longest(text, mapping):
        if not text or not mapping:
            return text
        keys = sorted(mapping, key=len, reverse=True)
        out, i, n = [], 0, len(text)
        while i < n:
            hit = next((k for k in keys if k and text.startswith(k, i)), None)
            if hit is not None:
                out.append(mapping[hit])
                i += len(hit)
            else:
                out.append(text[i])  # нет в таблице — без изменений
                i += 1
        return "".join(out)

    def encode(self, text, case_sensitive=True):
        mapping = {}
        for src, dst in self.pairs:
            if src:
                mapping[src if case_sensitive else src.upper()] = dst
        if not case_sensitive:
            text = text.upper()
        return self._replace_longest(text, mapping)

    def decode(self, text, case_sensitive=True):
        mapping = {}
        for src, dst in self.pairs:
            if dst:
                mapping[dst if case_sensitive else dst.upper()] = src
        if not case_sensitive:
            text = text.upper()
        return self._replace_longest(text, mapping)

    def save_json(self, path):
        Path(path).write_text(
            json.dumps({"pairs": self.pairs}, ensure_ascii=False, indent=2),
            encoding="utf-8",
        )

    def load_json(self, path):
        data = json.loads(Path(path).read_text(encoding="utf-8"))
        raw = data.get("pairs", data) if isinstance(data, dict) else data
        if isinstance(raw, dict):
            pairs = [[k, v] for k, v in raw.items()]
        elif isinstance(raw, list):
            pairs = []
            for item in raw:
                if isinstance(item, (list, tuple)) and len(item) >= 2:
                    pairs.append([str(item[0]), str(item[1])])
                elif isinstance(item, dict):
                    pairs.append([
                        str(item.get("source", item.get("src", ""))),
                        str(item.get("target", item.get("dst", ""))),
                    ])
                else:
                    raise ValueError("Неверный формат записи в таблице.")
        else:
            raise ValueError("Неверный формат файла ключа.")
        self.pairs = pairs
        return self.pairs

    # --- алгоритмические шифры -------------------------------------------
    @staticmethod
    def algo_encrypt(algo, text, *, alphabet="auto", shift=3, a=1, b=0, key="", rails=3):
        return AlgorithmCipher.encrypt(algo, text, alphabet=alphabet, shift=shift, a=a, b=b, key=key, rails=rails)

    @staticmethod
    def algo_decrypt(algo, text, *, alphabet="auto", shift=3, a=1, b=0, key="", rails=3):
        return AlgorithmCipher.decrypt(algo, text, alphabet=alphabet, shift=shift, a=a, b=b, key=key, rails=rails)


class AlgorithmCipher:
    """Алгоритмические шифры."""

    @staticmethod
    def _alphabets(alphabet):
        if alphabet == "rus":
            return [(RUSSIAN_LOWER, RUSSIAN), (DIGITS, DIGITS)]
        if alphabet == "eng":
            return [(ENGLISH_LOWER, ENGLISH), (DIGITS, DIGITS)]
        return [(RUSSIAN_LOWER, RUSSIAN), (ENGLISH_LOWER, ENGLISH), (DIGITS, DIGITS)]

    @staticmethod
    def _map_chars(text, func):
        return "".join(ch if (r := func(ch)) is None else r for ch in text)

    @classmethod
    def _shift_codec(cls, text, alphabet, fn):
        def handle(ch):
            for low, up in cls._alphabets(alphabet):
                if ch in low:
                    return low[(low.index(ch) + fn(len(low))) % len(low)]
                if ch in up:
                    return up[(up.index(ch) + fn(len(up))) % len(up)]
            return None
        return cls._map_chars(text, handle)

    @staticmethod
    def _gcd(x, y):
        while y:
            x, y = y, x % y
        return x

    @staticmethod
    def _modinv(a, m):
        a %= m
        for x in range(1, m + 1):
            if (a * x) % m == 1:
                return x
        return None

    @classmethod
    def _affine(cls, text, alphabet, a, b, encrypt):
        def one(ch):
            for low, up in cls._alphabets(alphabet):
                n = len(low)
                if ch in low:
                    idx, chars = low.index(ch), low
                    break
                if ch in up:
                    idx, chars = up.index(ch), up
                    break
            else:
                return None
            if encrypt:
                if cls._gcd(a, n) != 1:
                    raise ValueError(
                        f"«a={a}» не подходит для алфавита из {n} символов: "
                        "нужен взаимно простой коэффициент (для RU/EN — "
                        "например 5 или 7, не кратный 11 и 13).")
                return chars[(a * idx + b) % n]
            inv = cls._modinv(a % n, n)
            if inv is None:
                raise ValueError("a не имеет обратного по модулю размеру алфавита.")
            return chars[(inv * (idx - b)) % n]
        return cls._map_chars(text, one)

    @classmethod
    def _vigenere(cls, text, alphabet, key, encrypt):
        key = (key or "").strip()
        if not key:
            raise ValueError("Введите ключ Виженера.")
        ki, out = 0, []
        for ch in text:
            found = None
            for low, up in cls._alphabets(alphabet):
                if ch in low:
                    found = (low, low.index(ch))
                    break
                if ch in up:
                    found = (up, up.index(ch))
                    break
            if found is None:
                out.append(ch)
                continue
            chars, idx = found
            kch = key[ki % len(key)]
            ki += 1
            kidx = None
            for low, up in cls._alphabets(alphabet):
                if kch in low:
                    kidx = low.index(kch)
                    n = len(low)
                    break
                if kch in up:
                    kidx = up.index(kch)
                    n = len(up)
                    break
            if kidx is None:
                out.append(ch)
                ki -= 1
                continue
            n = len(chars)
            res = (idx + kidx) % n if encrypt else (idx - kidx) % n
            out.append(chars[res])
        return "".join(out)

    @staticmethod
    def _railfence_encrypt(text, rails):
        rails = int(rails)
        if rails < 1:
            raise ValueError("Число рельсов должно быть не меньше 1.")
        if rails == 1 or not text:
            return text
        rows = [[] for _ in range(rails)]
        row, step = 0, 1
        for ch in text:
            rows[row].append(ch)
            if row == 0:
                step = 1
            elif row == rails - 1:
                step = -1
            row += step
        return "".join("".join(r) for r in rows)

    @staticmethod
    def _railfence_decrypt(text, rails):
        rails = int(rails)
        if rails < 1:
            raise ValueError("Число рельсов должно быть не меньше 1.")
        if rails == 1 or not text:
            return text
        pattern, row, step = [], 0, 1
        for _ in text:
            pattern.append(row)
            if row == 0:
                step = 1
            elif row == rails - 1:
                step = -1
            row += step
        counts = [pattern.count(r) for r in range(rails)]
        rows, pos = [], 0
        for c in counts:
            rows.append(list(text[pos:pos + c]))
            pos += c
        out, idxs = [], [0] * rails
        for r in pattern:
            out.append(rows[r][idxs[r]])
            idxs[r] += 1
        return "".join(out)

    @staticmethod
    def _xor(text, key, decrypt):
        key = (key or "").strip()
        if not key:
            raise ValueError("Введите ключ XOR.")
        kb = key.encode("utf-8")
        if not decrypt:
            data = text.encode("utf-8")
            return bytes(b ^ kb[i % len(kb)] for i, b in enumerate(data)).hex()
        hex_text = "".join(c for c in text if c in "0123456789abcdefABCDEF")
        if len(hex_text) % 2:
            raise ValueError("Hex-строка должна иметь чётную длину.")
        try:
            data = bytes.fromhex(hex_text)
        except ValueError as exc:
            raise ValueError("Некорректный hex-текст для XOR.") from exc
        dec = bytes(b ^ kb[i % len(kb)] for i, b in enumerate(data))
        return dec.decode("utf-8", errors="replace")

    @classmethod
    def encrypt(cls, algo, text, *, alphabet="auto", shift=3, a=1, b=0, key="", rails=3):
        if algo == "caesar":
            return cls._shift_codec(text, alphabet, lambda n: int(shift) % n)
        if algo == "atbash":
            def atbash(ch):
                for low, up in cls._alphabets(alphabet):
                    if ch in low:
                        return low[::-1][low.index(ch)]
                    if ch in up:
                        return up[::-1][up.index(ch)]
                return None
            return cls._map_chars(text, atbash)
        if algo == "affine":
            return cls._affine(text, alphabet, a, b, encrypt=True)
        if algo == "vigenere":
            return cls._vigenere(text, alphabet, key, encrypt=True)
        if algo == "railfence":
            return cls._railfence_encrypt(text, rails)
        if algo == "xorhex":
            return cls._xor(text, key, decrypt=False)
        raise ValueError(f"Неизвестный алгоритм: {algo}")

    @classmethod
    def decrypt(cls, algo, text, *, alphabet="auto", shift=3, a=1, b=0, key="", rails=3):
        if algo == "caesar":
            return cls._shift_codec(text, alphabet, lambda n: (-int(shift)) % n)
        if algo == "atbash":
            return cls.encrypt("atbash", text, alphabet=alphabet)
        if algo == "affine":
            return cls._affine(text, alphabet, a, b, encrypt=False)
        if algo == "vigenere":
            return cls._vigenere(text, alphabet, key, encrypt=False)
        if algo == "railfence":
            return cls._railfence_decrypt(text, rails)
        if algo == "xorhex":
            return cls._xor(text, key, decrypt=True)
        raise ValueError(f"Неизвестный алгоритм: {algo}")
