@echo off
cd /d "%~dp0"
where py >nul 2>nul
if errorlevel 1 (
    python -B -m curiosity.newsroom --open %*
) else (
    py -3 -B -m curiosity.newsroom --open %*
)
if errorlevel 1 (
    echo Check your Python installation. Curiosity Press needs Python 3.10 or later.
    pause
)
