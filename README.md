# Claude Account Switcher — GUI for `cswap`

A small, good-looking desktop GUI on top of [`cswap` / `claude-swap`](https://pypi.org/project/claude-swap/) — the CLI tool for switching between multiple Claude Code accounts.

If you constantly juggle several Claude accounts and are tired of doing it from the terminal, this gives you a one-click window instead: see every account, its 5h / 7d usage, and switch globally (or open an isolated terminal per account) with a single button.

Built with [eel](https://github.com/python-eel/Eel): a Python backend that drives `cswap`, and an HTML/CSS/JS frontend that opens as its own app window (Chrome/Edge app mode — no address bar).

> **This is only a GUI.** All the real work — managing accounts, tokens, and switching — is done by `cswap`. You must have it installed and working first.

<!-- Add a screenshot: drop an image at docs/screenshot.png and it will show here -->
<!-- ![screenshot](docs/screenshot.png) -->

---

## Features

- **Account list** with organization name and active / inactive status
- **5h / 7d usage gauges** — segmented fuel-gauge bars that shift colour (teal → yellow → red) as you approach the limit, plus the reset countdown
- **"Switch" button** → `cswap --switch-to <email>`: changes the active account globally (VS Code + all terminals)
- **"Terminal" button** → opens a separate window running `cswap run <email>` without touching your other sessions — handy for working with two accounts in parallel
- **Running instances** — a list of active VS Code / Claude Code sessions at the bottom
- **Auto-refresh** every 20 s, plus a manual refresh button
- Reads account & usage data from `cswap --list --json` (structured, version-stable) rather than scraping human-readable text

## Requirements

- **`cswap` installed and working** — verify with:
  ```bash
  cswap --status
  ```
  Install it via [`claude-swap`](https://pypi.org/project/claude-swap/) (e.g. `uv tool install claude-swap` or `pipx install claude-swap`).
- **Python 3.9+**
- **Chrome or Edge** for the borderless app window (without them, eel falls back to your default browser — still works, just with an address bar).

## Install

```bash
pip install eel
```

Or just run `start_cswap_eel.bat` on Windows — it installs the dependency automatically if it's missing.

## Run

**Windows:** double-click `start_cswap_eel.bat`.

**Any platform / manually:**

```bash
python app.py
```

The app tries to open as a standalone window in Chrome, then Edge, then falls back to the default browser.

## Project structure

```
cswap_eel/
  app.py                backend: calls cswap, parses --list --json, exposes it to the frontend
  web/
    index.html
    style.css           dark terminal theme, "fuel gauge" usage indicators
    app.js              renders account cards, polls the backend every 20 s
    assets/             mascot images
  requirements.txt
  start_cswap_eel.bat
```

## How it works

`app.py` runs `cswap --list --json`, maps the structured usage data (`fiveHour` / `sevenDay` → `pct`, `resetsAt`, countdown) into the shape the frontend expects, and exposes it to the JS via eel. The frontend renders account cards and the usage gauges.

On Windows, every `cswap` call is launched with a hidden-but-valid console (`CREATE_NO_WINDOW`) and `NO_COLOR` / UTF-8 env vars. This works around a crash where a GUI launched via `pythonw.exe` (no console at all) made the child `cswap` process fail with an `invalid handle` error when it probed the terminal size / colour support.

## Troubleshooting

- **All limits show 0% / "usage unavailable":** this comes straight from `cswap` — it means Claude's usage API returned an error (commonly **HTTP 429, rate-limited** if it's polled too often). It's temporary; wait a few minutes and it recovers. Check with `cswap --list --json` in a terminal.
- **Window won't open:** make sure Chrome or Edge is installed. Without them eel opens your default browser (works fine, just with an address bar).
- **`cswap` not found:** confirm `cswap --status` works in a plain terminal and that `cswap` is on your `PATH`.
- **Error inside the GUI (red box):** it shows the full `cswap` output — usually enough to see the cause.

## Credits

- [`cswap` / `claude-swap`](https://pypi.org/project/claude-swap/) — the underlying account switcher (all the heavy lifting)
- This project — just a friendly GUI wrapper around it

---

## 🇷🇺 По-русски

У кого постоянная проблема с переключением аккаунтов Claude — давно уже есть инструмент `cswap` (`claude-swap`), который это делает из терминала.

Я просто написал под него прикольный **GUI**: отдельное окно, где видно все аккаунты, их лимиты 5h / 7d, и можно в один клик переключиться или открыть отдельный терминал под конкретный аккаунт.

Попробуйте — жду комментарии 🙂

### Что это

Красивая обёртка-GUI поверх `cswap` на **eel**: Python-бэкенд вызывает `cswap`, фронтенд (HTML/CSS/JS) открывается как отдельное окно (app-режим Chrome/Edge, без адресной строки).

> **Это только GUI.** Всю реальную работу делает `cswap` — его нужно установить и настроить отдельно.

### Возможности

- Список аккаунтов с организацией и статусом active / не активен
- Индикаторы лимитов **5h / 7d** — сегментированные шкалы, цвет меняется (бирюзовый → жёлтый → красный по мере приближения к лимиту) + таймер сброса
- Кнопка **«переключиться»** → `cswap --switch-to <email>`, меняет активный аккаунт глобально (VS Code + все терминалы)
- Кнопка **«терминал»** → отдельное окно с `cswap run <email>`, не трогая остальные сессии — удобно работать с двумя аккаунтами параллельно
- Список запущенных VS Code / Claude Code сессий внизу
- Автообновление раз в 20 сек + кнопка обновления вручную

### Установка и запуск

Нужен установленный и работающий `cswap` (проверьте: `cswap --status`), Python 3.9+ и Chrome/Edge.

```bash
pip install eel
python app.py
```

Или на Windows — двойной клик по `start_cswap_eel.bat` (сам поставит зависимость).

### Если лимиты показывают 0%

Это идёт напрямую от `cswap`: значит usage-API Claude вернул ошибку (чаще всего **HTTP 429**, если опрашивать слишком часто). Временно — подождите пару минут, вернётся само. Проверить: `cswap --list --json`.
