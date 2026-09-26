@echo off
title Instagram Audio Identifier Bot
echo ====================================================
echo Starting Instagram Audio Identifier Bot...
echo ====================================================

if not exist ".env" (
    echo [ERROR] .env file not found! Please make sure your credentials are in .env
    pause
    exit /b
)

.\venv\Scripts\python.exe ig_bot.py
pause
