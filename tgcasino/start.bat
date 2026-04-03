@echo off
echo Starting TG Casino...
start "Telegram Bot" cmd /k "python bot.py"
timeout /t 2 /nobreak
start "FastAPI Server" cmd /k "python -m uvicorn server:app --host 0.0.0.0 --port 8000 --reload"
timeout /t 2 /nobreak
start "Cloudflare Tunnel" cmd /k "cloudflared tunnel --url http://localhost:8000"
echo.
echo All services started!
echo.
echo 1. Copy the https://xxx.trycloudflare.com link from the Cloudflare window
echo 2. Go to BotFather - Bot Settings - Menu Button - Edit Menu Button URL
echo 3. Paste: https://xxx.trycloudflare.com/app
echo.
pause
