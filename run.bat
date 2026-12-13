@echo off
chcp 65001 >nul
cd /d "%~dp0"
title ParkPath 서버

set "PY="
where py >nul 2>nul && set "PY=py -3"
if not defined PY where python >nul 2>nul && set "PY=python"
if not defined PY goto nopython

%PY% -c "import sys; sys.exit(0 if sys.version_info >= (3,8) else 1)" >nul 2>nul
if errorlevel 1 goto nopython

%PY% -c "import flask" >nul 2>nul
if errorlevel 1 (
  echo 필요한 패키지를 설치하는 중... ^(처음 한 번만^)
  %PY% -m pip install -r requirements.txt
  if errorlevel 1 goto pipfail
)

set OPEN_BROWSER=1
%PY% app.py
echo.
echo 서버가 종료됐어요. 위에 오류 메시지가 있으면 그 내용을 확인해 주세요.
pause
exit /b

:nopython
echo.
echo Python 3.8 이상이 설치돼 있지 않아요.
echo https://www.python.org/downloads/ 에서 설치할 때 "Add python.exe to PATH" 를 꼭 체크한 뒤 다시 실행해 주세요.
pause
exit /b 1

:pipfail
echo.
echo 패키지 설치에 실패했어요. 인터넷 연결을 확인하고 다시 실행해 주세요.
pause
exit /b 1
