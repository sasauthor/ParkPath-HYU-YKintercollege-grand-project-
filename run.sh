#!/usr/bin/env bash
# ParkPath 서버 실행 (Linux · macOS)  —  가상환경 없이 바로 실행해요.
#   ./run.sh                      실행 (브라우저가 자동으로 열려요)
#   PORT=8080 ./run.sh            포트 바꾸기
# 오류가 나면 창이 바로 닫히지 않고, 메시지를 보여 준 뒤 엔터를 기다려요.
cd "$(dirname "$0")" || exit 1

START=$SECONDS
finish() {
  code=$?
  # 오류거나 5초도 안 돼서 끝났다면(= 시작 실패) 메시지를 읽을 수 있게 잠깐 멈춰요
  if [ "$code" -ne 130 ] && { [ "$code" -ne 0 ] || [ $((SECONDS - START)) -lt 5 ] || [ "${PAUSE:-}" = 1 ]; }; then
    echo
    echo "서버가 종료됐어요 (코드 $code). 위에 오류 메시지가 있으면 그 내용을 확인해 주세요."
    if [ -t 0 ]; then read -r -p "엔터를 누르면 창이 닫혀요..." _ || true; fi
  fi
}
trap finish EXIT

# Python 찾기 (3.8 이상)
PY=""
for c in "${PYTHON:-}" python3 python py; do
  [ -n "$c" ] || continue
  if command -v "$c" >/dev/null 2>&1 && "$c" -c 'import sys; sys.exit(0 if sys.version_info >= (3, 8) else 1)' >/dev/null 2>&1; then PY="$c"; break; fi
done
if [ -z "$PY" ]; then
  echo "Python 3.8 이상을 찾을 수 없어요. https://www.python.org/downloads/ 에서 설치한 뒤 다시 실행해 주세요."
  exit 1
fi

# 필요한 패키지가 없으면 설치
if ! "$PY" -c "import flask" >/dev/null 2>&1; then
  echo ">> 필요한 패키지를 설치하는 중... (처음 한 번만)"
  "$PY" -m pip install -q -r requirements.txt \
    || "$PY" -m pip install -q --user -r requirements.txt \
    || "$PY" -m pip install -q --break-system-packages -r requirements.txt \
    || { echo "패키지 설치에 실패했어요. 인터넷 연결을 확인하거나 'pip install -r requirements.txt' 를 직접 실행해 보세요."; exit 1; }
fi

export OPEN_BROWSER=1
"$PY" app.py
