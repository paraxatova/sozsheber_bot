"""Use the trained SozSheber dictionary and TF-IDF model to check Latin text."""

from collections import defaultdict
from dataclasses import dataclass
from heapq import nsmallest
from pathlib import Path
import re
import unicodedata

import joblib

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


def edit_distance(left: str, right: str) -> int:
    """Count insertions, deletions, replacements, and adjacent swaps."""
    previous = list(range(len(right) + 1))
    before_previous = previous
    for i, first in enumerate(left, 1):
        current = [i]
        for j, second in enumerate(right, 1):
            cost = min(current[-1] + 1, previous[j] + 1,
                       previous[j - 1] + (first != second))
            if i > 1 and j > 1 and first == right[j - 2] and left[i - 2] == second:
                cost = min(cost, before_previous[j - 2] + 1)
            current.append(cost)
        before_previous, previous = previous, current
    return previous[-1]


@dataclass(frozen=True)
class Finding:
    word: str
    suggestions: tuple[str, ...]


class SpellChecker:
    def __init__(self, model_path: Path):
        model = joblib.load(model_path)
        self.words = model["words"]
        self.dictionary = model["words_set"]
        self.vectorizer = model["vectorizer"]
        matrix = model["tfidf_matrix"]
        if matrix.shape != (len(self.words), len(self.vectorizer.vocabulary_)):
            raise ValueError("Modeldegi sózler hám TF-IDF matricası sáykes kelmedi.")
        # Both the dictionary and query rows are L2-normalized, so the
        # sparse dot product gives cosine similarities.
        self.word_vectors = matrix.transpose().tocsr()
        self.accented_forms = defaultdict(list)
        for word in self.words:
            folded = word.translate(ASCII_FORM)
            if folded != word:
                self.accented_forms[folded].append(word)

    def suggest(self, normalized: str) -> tuple[str, ...]:
        if len(normalized) > 40:
            return ()
        vector = self.vectorizer.transform([normalized])
        scores = (vector @ self.word_vectors).tocsr()
        close_matches = nsmallest(
            50,
            zip(scores.indices, scores.data),
            key=lambda pair: (-pair[1], pair[0]),
        )
        candidates = {
            self.words[index]: score
            for index, score in close_matches
            if score >= 0.12
        }
        plain_word = normalized.translate(ASCII_FORM)
        for word in self.accented_forms.get(plain_word, ()):
            candidates.setdefault(word, 0.0)

        ranked = []
        max_distance = 1 if len(normalized) < 5 else 2 if len(normalized) < 10 else 3
        for word, score in candidates.items():
            if abs(len(word) - len(normalized)) > max_distance:
                continue
            folded = word.translate(ASCII_FORM)
            distance = edit_distance(plain_word, folded)
            if distance <= max_distance:
                ranked.append((distance, distance / len(word), -score, word))

        return tuple(word for _, _, _, word in sorted(ranked)[:3])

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
