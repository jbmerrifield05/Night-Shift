@echo off
REM Windows Task Scheduler: create two daily (Mon-Fri) tasks running this file,
REM one at 9:05 AM and one at 3:30 PM Eastern. The bot picks open/close by the clock.
cd /d "%~dp0\.."
python bot\live_bot.py >> logs\bot_console.log 2>&1
