# TG Casino Bot

## Установка

```
pip install -r requirements.txt
```

## Запуск

Просто запусти `start.bat` — откроются 3 окна автоматически.

Или вручную (3 терминала):

**Терминал 1 — Бот:**
```
python bot.py
```

**Терминал 2 — Сервер:**
```
python -m uvicorn server:app --host 0.0.0.0 --port 8000 --reload
```

**Терминал 3 — Cloudflare Tunnel:**
```
cloudflared tunnel --url http://localhost:8000
```

## Установка Cloudflare Tunnel

```
winget install Cloudflare.cloudflared
```

## Настройка Mini App в BotFather

1. Скопируй ссылку вида `https://xxx.trycloudflare.com` из окна Cloudflare
2. Открой @BotFather в Telegram
3. /mybots → твой бот → Bot Settings → Menu Button → Edit Menu Button URL
4. Вставь: `https://xxx.trycloudflare.com/app`

## Проверка что всё работает

Открой в браузере:
```
http://localhost:8000/health
```
Должно вернуть: `{"status": "ok", ...}`

## Структура файлов

```
tgcasino/
├── bot.py          # Telegram бот
├── server.py       # FastAPI сервер
├── database.py     # База данных SQLite
├── auth.py         # JWT + Telegram initData
├── frontend/
│   └── index.html  # Mini App (HTML+CSS+JS)
├── start.bat       # Запуск всего одной командой
├── .env            # Токены и настройки
└── requirements.txt
```
