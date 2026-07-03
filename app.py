"""
Claude Account Switcher — GUI на eel (Python backend + HTML/CSS/JS фронтенд).

Требования:
    pip install eel

Запуск:
    python app.py
или дважды кликнуть start_cswap_eel.bat (Windows).

Важно про баг с pythonw:
    Когда родительский Python-процесс запущен БЕЗ консоли (pythonw.exe),
    дочерние консольные процессы (в т.ч. cswap) иногда падают при попытке
    определить размер терминала / доступность цвета (GetConsoleMode
    возвращает "invalid handle"). Чтобы это исправить, мы явно создаём
    скрытую собственную консоль для каждого вызова cswap через
    CREATE_NO_WINDOW — тогда у процесса есть валидный (хоть и невидимый)
    консольный хендл, и он не падает.
"""

import json
import platform
import re
import subprocess

import eel

CSWAP_CMD = "cswap"
IS_WINDOWS = platform.system().lower().startswith("win")

# На Windows — скрытая, но валидная консоль для дочернего процесса.
# Это и есть исправление бага "invalid handle" / краша при pythonw.
_CREATIONFLAGS = subprocess.CREATE_NO_WINDOW if IS_WINDOWS else 0

# Отключаем цветной/богатый вывод у cswap, чтобы не ловить лишние
# escape-последовательности и проблемы с шириной терминала.
#
# PYTHONUTF8 / PYTHONIOENCODING — критично для Windows с системной
# кодировкой не-UTF8 (например cp1251, русская локаль). Без этого
# дочерний Python-процесс cswap, видя, что stdout — это пайп, а не
# консоль, переключается на locale.getpreferredencoding() (cp1251)
# и падает с UnicodeEncodeError на символах вроде "├ └ ●".
_ENV_NO_COLOR = {
    "NO_COLOR": "1",
    "FORCE_COLOR": "0",
    "TERM": "dumb",
    "PYTHONUTF8": "1",
    "PYTHONIOENCODING": "utf-8",
}


# ---------------------------------------------------------------------------
# Запуск cswap
# ---------------------------------------------------------------------------

def run_cswap(args):
    """Выполняет cswap, возвращает (ok: bool, output: str)."""
    import os

    env = os.environ.copy()
    env.update(_ENV_NO_COLOR)

    try:
        result = subprocess.run(
            [CSWAP_CMD, *args],
            capture_output=True,
            encoding="utf-8",
            errors="replace",
            timeout=20,
            creationflags=_CREATIONFLAGS,
            env=env,
        )
        output = (result.stdout or "") + (result.stderr or "")
        return result.returncode == 0, output
    except FileNotFoundError:
        return False, "Команда 'cswap' не найдена. Проверьте, что она установлена и есть в PATH."
    except subprocess.TimeoutExpired:
        return False, "cswap не ответил вовремя (timeout)."
    except Exception as e:  # noqa: BLE001
        return False, f"Ошибка запуска cswap: {e}"


# ---------------------------------------------------------------------------
# Парсинг данных cswap
#
# Аккаунты и лимиты (usage) берём из СТРУКТУРНОГО вывода `cswap --list --json`,
# а не из человекочитаемого текста. Текстовый формат уже менялся между версиями
# cswap (раньше строки вида "├ 5h: 27% resets 19:39 in 4h 2m", позже —
# "usage unavailable"), и регэксп-парсер молча ломался, показывая везде 0%.
# JSON-схема стабильна (schemaVersion) и явно различает "лимит есть" и
# "лимит недоступен" (usageStatus).
#
# Список запущенных инстансов (Running instances) в JSON не выводится, поэтому
# его по-прежнему достаём регэкспом из текстового вывода.
# ---------------------------------------------------------------------------

INSTANCE_RE = re.compile(r"^\s*●\s+(.+?)\s{2,}(.+?)\s+\((.+?)\)\s*$")


def _window_from_json(win):
    """Одно окно usage (fiveHour/sevenDay) из JSON → форма для фронтенда.

    JSON-поля cswap: {"pct": int, "resetsAt": str, "countdown": str, "clock": str}.
    Фронтенд ждёт: {"pct", "resetsAt", "in"} (где "in" — это countdown).
    """
    if not isinstance(win, dict):
        return None
    return {
        "pct": win.get("pct", 0),
        "resetsAt": win.get("resetsAt", ""),
        "in": win.get("countdown", ""),
    }


def parse_accounts_json(text):
    """Разбирает `cswap --list --json`. Возвращает (accounts, error|None)."""
    try:
        data = json.loads(text)
    except (json.JSONDecodeError, TypeError):
        return [], "cswap вернул нераспознаваемый JSON."

    accounts = []
    for acc in data.get("accounts", []):
        usage = {}
        raw_usage = acc.get("usage")
        if isinstance(raw_usage, dict):
            five = _window_from_json(raw_usage.get("fiveHour"))
            seven = _window_from_json(raw_usage.get("sevenDay"))
            if five:
                usage["fiveHour"] = five
            if seven:
                usage["sevenDay"] = seven

        accounts.append({
            "number": str(acc.get("number", "")),
            "email": acc.get("email", ""),
            "org": acc.get("organizationName", ""),
            "active": bool(acc.get("active")),
            # "ok" | "unavailable" | "token_expired" | "api_key" | ...
            "usageStatus": acc.get("usageStatus", "unavailable"),
            "usage": usage,
        })

    return accounts, None


def parse_instances(text):
    """Достаёт блок 'Running instances' из ТЕКСТОВОГО вывода `cswap --list`."""
    instances = []
    in_instances = False
    for raw_line in text.splitlines():
        line = raw_line.rstrip()
        if line.strip().startswith("Running instances"):
            in_instances = True
            continue
        if not in_instances:
            continue
        m = INSTANCE_RE.match(line)
        if m:
            instances.append({"app": m.group(1), "path": m.group(2), "info": m.group(3)})
    return instances


# ---------------------------------------------------------------------------
# Функции, доступные из JS (eel.expose)
# ---------------------------------------------------------------------------

@eel.expose
def get_accounts():
    # Аккаунты + лимиты — из JSON (надёжно).
    ok, output = run_cswap(["--list", "--json"])
    if not ok:
        return {"ok": False, "error": output.strip(), "accounts": [], "instances": []}

    accounts, err = parse_accounts_json(output)
    if err:
        return {"ok": False, "error": err, "accounts": [], "instances": []}

    # Инстансы — из текстового вывода (в JSON их нет). Некритично: при сбое
    # просто отдаём пустой список, аккаунты и лимиты уже получены.
    instances = []
    ok_txt, txt = run_cswap(["--list"])
    if ok_txt:
        instances = parse_instances(txt)

    return {"ok": True, "error": None, "accounts": accounts, "instances": instances}


@eel.expose
def switch_account(email):
    ok, output = run_cswap(["--switch-to", email])
    return {"ok": ok, "message": output.strip()}


@eel.expose
def run_in_terminal(email):
    """Открывает НОВОЕ окно терминала с активным конкретным аккаунтом
    (не трогает VS Code и остальные терминалы)."""
    try:
        if IS_WINDOWS:
            subprocess.Popen(
                f'start "cswap: {email}" cmd /k "{CSWAP_CMD} run {email}"',
                shell=True,
            )
        else:
            subprocess.Popen(["x-terminal-emulator", "-e", f"{CSWAP_CMD} run {email}"])
        return {"ok": True}
    except Exception as e:  # noqa: BLE001
        return {"ok": False, "error": str(e)}


# ---------------------------------------------------------------------------
# Запуск eel-приложения
# ---------------------------------------------------------------------------

def main():
    eel.init("web")

    # Пробуем открыть как отдельное "app"-окно (Chrome/Edge в app-режиме),
    # если не найдено — падаем в обычный браузер.
    for mode in ("chrome", "edge", "default"):
        try:
            eel.start(
                "index.html",
                mode=mode,
                size=(460, 720),
                port=0,
                close_callback=lambda *a: None,
            )
            return
        except EnvironmentError:
            continue

    print("Не удалось найти Chrome/Edge для app-режима. Установите один из них,")
    print("или запустите вручную: eel.start('index.html', mode='default')")


if __name__ == "__main__":
    main()
