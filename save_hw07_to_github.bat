@echo off
rem Double-click to push the hw07 folder to https://github.com/kjasinsk/mis3060-bi-ai
rem Only hw07 and .gitignore are added (Data/ and other folders are left alone).
cd /d "%~dp0"
set GIT=git
where git >nul 2>&1 || set GIT="C:\Program Files\Git\cmd\git.exe"
set LOG=%~dp0hw07_github_log.txt
echo ===== %date% %time% ===== > "%LOG%"
%GIT% add .gitignore hw07 >> "%LOG%" 2>&1
%GIT% commit -m "HW7: hide leftover Measures page; screenshots show Filters pane and drill-through state" >> "%LOG%" 2>&1
echo --- push --- >> "%LOG%"
%GIT% push origin main >> "%LOG%" 2>&1
echo --- hw07 files now on GitHub --- >> "%LOG%"
%GIT% fetch origin >> "%LOG%" 2>&1
%GIT% ls-tree -r --name-only origin/main hw07 >> "%LOG%" 2>&1
echo FINISHED >> "%LOG%"
start "" notepad "%LOG%"
