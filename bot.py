"""Use the trained SozSheber Bi-LSTM neural network (.keras) to check Latin text."""

from collections import defaultdict
from dataclasses import dataclass
from pathlib import Path
import pickle
import re
import unicodedata

import numpy as np
import tensorflow as tf
from tensorflow.keras.preprocessing.sequence import pad_sequences

# Skip URLs, emails, Telegram mentions, and hashtags when scanning for words.
LETTER = r"[^\W\d_]"
TEXT_PARTS = re.compile(
    rf"https?://\S+|www\.\S+|[\w.+-]+@[\w.-]+\.\w+|[@#][\w]+"
    rf"|(?P<word>{LETTER}+(?:[-’ʻʼ‘']{LETTER}+)*)",
    re.IGNORECASE,
)
ASCII_FORM = str.maketrans("áǵńóúı", "agnoui")
LOWERCASE = str.maketrans({"I": "ı", "İ": "i"})
UPPERCASE = str.maketrans({"ı": "I", "i": "İ"})


def normalize(word: str) -> str:
    return unicodedata.normalize("NFC", word).translate(LOWERCASE).lower()


def match_case(word: str, original: str) -> str:
    if original.isupper():
        return word.translate(UPPERCASE).upper()
    if original[0].isupper():
        return word[0].translate(UPPERCASE).upper() + word[1:]
    return word


@dataclass(frozen=True)
class Finding:
    word: str
    suggestions: tuple[str, ...]


class SpellChecker:
    def __init__(self, model_path: Path = Path("sozsheber_model.keras")):
        base_dir = Path(model_path).parent if model_path else Path(".")
        keras_path = Path(model_path) if str(model_path).endswith(".keras") else base_dir / "sozsheber_model.keras"
        vocab_path = base_dir / "vocab_data.pkl"

        if not keras_path.exists():
            raise FileNotFoundError(f"Model faylı tabılmadı: {keras_path}")
        if not vocab_path.exists():
            raise FileNotFoundError(f"Sózlik faylı tabılmadı: {vocab_path}")

        # 1. Google Colabta oqıtılǵan Bi-LSTM neyron tarmaǵın júklew
        self.model = tf.keras.models.load_model(str(keras_path))

        # 2. Sózlik hám tokenizator maǵlıwmatların júklew
        with open(vocab_path, "rb") as f:
            vocab = pickle.load(f)

        self.char2idx = vocab["char2idx"]
        self.word2idx = vocab["word2idx"]
        self.idx2word = vocab["idx2word"]
        self.max_len = vocab.get("max_len", 64)
        self.dictionary = set(self.word2idx.keys())

        # Qaraqalpaqsha belgili háriplerdi tez tabıw ushın indeks
        self.accented_forms = defaultdict(list)
        for word in self.dictionary:
            folded = word.translate(ASCII_FORM)
            if folded != word:
                self.accented_forms[folded].append(word)

    def suggest(self, normalized: str) -> tuple[str, ...]:
        if len(normalized) > self.max_len:
            return ()

        # Sózdi sanlı vektorǵa aylandırıw hám MAX_LEN=64 ke teńlestiriw
        seq = [[self.char2idx.get(c, 0) for c in normalized]]
        padded = pad_sequences(seq, maxlen=self.max_len, padding="post")

        # Neyron tarmaq arqalı itimallıqlardı esaplaw (Softmax)
        preds = self.model.predict(padded, verbose=0)[0]

        # Eń joqarı itimallıqqa iye top-5 varianttı alıw
        top_indices = np.argsort(preds)[::-1][:5]
        candidates = []
        for idx in top_indices:
            if idx in self.idx2word and preds[idx] >= 0.03:
                candidates.append(self.idx2word[idx])

        # Eger tek á/ǵ/ń/ó/ú/ı háripleri túsip qalǵan bolsa, sol variantlardı birinshi qatarǵa qosıw
        plain_word = normalized.translate(ASCII_FORM)
        for accented in self.accented_forms.get(plain_word, ()):
            if accented not in candidates:
                candidates.insert(0, accented)

        return tuple(candidates[:3])

    def check(self, text: str) -> tuple[list[Finding], int]:
        findings = []
        seen = set()
        checked = 0
        for match in TEXT_PARTS.finditer(unicodedata.normalize("NFC", text)):
            original = match["word"]
            if not original:
                continue
            letters = [char for char in original if char.isalpha()]
            if not letters or any("LATIN" not in unicodedata.name(char, "") for char in letters):
                continue
            checked += 1
            if original in seen:
                continue
            seen.add(original)
            normalized = normalize(original)
            if normalized in self.dictionary or original.lower() in self.dictionary:
                continue
            suggestions = tuple(match_case(word, original) for word in self.suggest(normalized))
            findings.append(Finding(original, suggestions))
        return findings, checked
