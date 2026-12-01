@echo off
rem Double-click to push the ice13 folder to https://github.com/kjasinsk/mis3060-bi-ai
cd /d "%~dp0"
set GIT=git
where git >nul 2>&1 || set GIT="C:\Program Files\Git\cmd\git.exe"
set LOG=%~dp0ice13_github_log.txt
echo ===== %date% %time% ===== > "%LOG%"
%GIT% add ice13 >> "%LOG%" 2>&1
%GIT% commit -m "ICE 13: Wildcat KPI Streamlit app" >> "%LOG%" 2>&1
echo --- push --- >> "%LOG%"
%GIT% push origin main >> "%LOG%" 2>&1
%GIT% log --oneline -2 >> "%LOG%" 2>&1
echo FINISHED >> "%LOG%"
start "" notepad "%LOG%"
