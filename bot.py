"""Run the SozSheber spell checker in Telegram or test it locally."""

import argparse
import getpass
import json
import os
from pathlib import Path
import re
import sys
import time
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

from spellcheck import SpellChecker

MODEL_PATH = Path(__file__).with_name("sozsheber_model.pkl")
HELP = (
    "Sálem! Men SozSheber imla botıman.\n"
    "Qaraqalpaq tilinde latın jazıwında tekst jiberiń. "
    "Men gúmanlı sózlerdi tawıp, dúzetiw variantların usınaman.\n\n"
    "Mısal ushın: Men jaqsi kitap oqiwdi jaqsı kóremen."
)


class TelegramError(Exception):
    def __init__(self, code: int, description: str, retry_after: int = 0):
        super().__init__(description)
        self.code = code
        self.retry_after = retry_after


class Telegram:
    def __init__(self, token: str):
        self._base = f"https://api.telegram.org/bot{token}/"

    def call(self, method: str, **payload):
        request = Request(
            self._base + method,
            json.dumps(payload, ensure_ascii=False).encode("utf-8"),
            {"Content-Type": "application/json"},
        )
        try:
            with urlopen(request, timeout=45) as response:
                body = json.load(response)
        except HTTPError as error:
            with error:
                try:
                    body = json.load(error)
                except (ValueError, OSError):
                    raise TelegramError(error.code, "Telegram HTTP sorawı orınlanbadı.") from None
        except (URLError, OSError, ValueError):
            raise TelegramError(503, "Telegram menen baylanıs úzildi.") from None
        if not body["ok"]:
            raise TelegramError(
                body.get("error_code", 500),
                body.get("description", "Telegram API qátesi"),
                body.get("parameters", {}).get("retry_after", 0),
            )
        return body["result"]


def replies(checker: SpellChecker, text: str) -> list[str]:
    findings, checked = checker.check(text)
    if not checked:
        return ["Qaraqalpaq tilinde latın jazıwında tekst jiberiń."]
    if not findings:
        return ["Model gúmanlı imla qátesin tappadı. ✅"]

    lines = [f"Tekseriw kerek bolǵan sózler ({len(findings)})"]
    for finding in findings:
        word = finding.word
        if len(word) > 90:
            word = word[:87] + "…"
        suggestions = ", ".join(finding.suggestions) or "Usınıs tabılmadı"
        lines.append(f"• {word} → {suggestions}")
    chunks = []
    current = ""
    for line in lines:
        combined = f"{current}\n{line}" if current else line
        if len(combined.encode("utf-16-le")) > 7000:
            chunks.append(current)
            current = line
        else:
            current = combined
    return chunks + [current]


def handle_update(telegram: Telegram, checker: SpellChecker, update: dict):
    message = update.get("message", {})
    chat = message.get("chat", {})
    if chat.get("type") != "private":
        return
    text = message.get("text", "")
    command = text.split(maxsplit=1)[0].split("@")[0] if text.strip() else ""
    messages = [HELP] if not text or command.startswith("/") else replies(checker, text)
    for answer in messages:
        try:
            telegram.call("sendMessage", chat_id=chat["id"], text=answer)
        except TelegramError as error:
            if error.code not in (400, 403):
                raise
            print(f"Juwap jiberilmedi (Telegram {error.code}).", file=sys.stderr)
            break


def poll(telegram: Telegram, checker: SpellChecker):
    identity = telegram.call("getMe")
    print(f"@{identity['username']} iske tústi. Toqtatıw ushın Ctrl+C.", flush=True)
    offset = 0
    while True:
        try:
            updates = telegram.call(
                "getUpdates", offset=offset, timeout=30, allowed_updates=["message"]
            )
            for update in updates:
                handle_update(telegram, checker, update)
                offset = update["update_id"] + 1
        except TelegramError as error:
            if error.code != 429 and error.code < 500:
                raise
            delay = error.retry_after or 3
            print(f"Telegram {error.code}. {delay} sekundtan keyin qayta urınıs.", file=sys.stderr)
            time.sleep(delay)


def main() -> int:
    parser = argparse.ArgumentParser(description="SozSheber Telegram botı")
    parser.add_argument("--model", type=Path, default=MODEL_PATH, help="Model faylınıń jolı")
    parser.add_argument("--check", metavar="TEKST", help="Telegramsız tekstti tekseriw")
    args = parser.parse_args()

    try:
        checker = SpellChecker(args.model)
    except (OSError, ValueError, KeyError, ImportError) as error:
        print(f"Model júklenbedi: {error}", file=sys.stderr)
        return 1

    if args.check is not None:
        print("\n\n".join(replies(checker, args.check)))
        return 0

    try:
        token = os.environ.get("TELEGRAM_BOT_TOKEN") or getpass.getpass("BotFather tokeni: ")
        token = token.strip()
        if not re.fullmatch(r"[0-9]+:[A-Za-z0-9_-]+", token):
            print("BotFather tokeniniń formatı nadurıs.", file=sys.stderr)
            return 1
        poll(Telegram(token), checker)
    except TelegramError as error:
        if error.code == 409:
            print("Bul bot basqa jerde islep tur yamasa webhook qosılǵan (Telegram 409).", file=sys.stderr)
        else:
            print(f"Telegram API qátesi ({error.code}): {error}", file=sys.stderr)
        return 1
    except EOFError:
        print("TELEGRAM_BOT_TOKEN mánisin kiritiń.", file=sys.stderr)
        return 1
    except KeyboardInterrupt:
        print("\nBot toqtadı.")
    return 0


if __name__ == "__main__":
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    if hasattr(sys.stderr, "reconfigure"):
        sys.stderr.reconfigure(encoding="utf-8", errors="replace")
    sys.exit(main())
