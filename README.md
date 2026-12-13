# ParkPath · 서울어린이대공원 길찾기 지도 (온라인 서버판)

<img width="1901" height="911" alt="스크린샷 2026-12-13 145729" src="https://github.com/user-attachments/assets/3b581adc-0092-41b6-ab58-476389cd23e9" />

`index.html` 지도를 서버에서 서비스하고, **관리자가 바꾼 내용이 접속한 모든 사용자 화면에 자동으로 반영**되게 해 주는 Flask 서버예요.
(예: 관리자가 길을 막으면, 핸드폰으로 보던 사용자 화면에도 새로고침 없이 15초 안에 막힌 길이 나타나요.)

## 구성

| 파일 | 설명 |
|---|---|
| `index.html` | 지도 화면 (서버가 그대로 내려줘요),다른 인덱스 파일들은 구버전입니다. |
| `app.py` | Flask 서버: 화면 제공 + 관리자 로그인 + 지도 상태 저장/조회 |
| `requirements.txt` | 필요한 패키지 (Flask, waitress) |
| `run.bat` / `start.command` / `run.sh` | 더블클릭 실행 도우미 (Windows / macOS / Linux). 그냥 `python app.py` 만 써도 돼요 |
| `.env.example` | 비밀번호 등 설정 예시 (선택) |
| `data/state.json` | (실행하면 생김) 관리자가 바꾼 내용이 저장되는 파일 |

## 실행 (가상환경 필요 없어요)

더블클릭으로 바로 실행할 수 있어요. 처음에는 필요한 패키지를 자동으로 설치하고, 서버가 켜지면 **브라우저가 자동으로 열려요.**

| 환경 | 방법 |
|---|---|
| **Windows** | `run.bat` 더블클릭 (Python 이 없으면 설치 안내가 나와요) |
| **macOS** | `start.command` 더블클릭 (처음 한 번은 우클릭 → 열기. 안 열리면 터미널에서 `chmod +x start.command run.sh`) |
| **Linux** | 터미널에서 `./run.sh` |
| **직접 실행** | `pip install -r requirements.txt` 후 `python app.py` → 브라우저에서 `http://localhost:8000` |

- 서버가 켜져 있는 동안 검은 창(터미널)이 열려 있어야 해요. **창을 닫으면 서버도 꺼져요.**
- 오류가 나면 창이 바로 닫히지 않고 오류 메시지를 보여 준 뒤 엔터를 기다려요.
- Python 3.8 이상이 필요해요 (https://www.python.org/downloads/ — Windows 는 설치할 때 "Add python.exe to PATH" 체크).

## 관리자 비밀번호

- **설정 안 해도 돼요**: 처음 실행할 때 서버가 비밀번호를 만들어서 터미널에 보여 주고 `data/admin_password.txt` 에 저장해요.
- **직접 정하려면** 아래 중 하나를 쓰세요.
  - 실행할 때: `ADMIN_PASSWORD="원하는비밀번호" python app.py` (Windows: `set ADMIN_PASSWORD=원하는비밀번호`)
  - `.env.example` 을 `.env` 로 복사해서 `ADMIN_PASSWORD` 수정 (자동으로 읽어 와요)
  - 호스팅 서비스의 환경변수(Environment Variables) 설정 화면에 `ADMIN_PASSWORD` 추가

## 설정 (환경변수 또는 `.env`)

| 이름 | 기본값 | 설명 |
|---|---|---|
| `ADMIN_PASSWORD` | 자동 생성 | 관리자 로그인 비밀번호 (4자 이상) |
| `PORT` | `8000` | 접속 포트 (Render 등은 자동으로 넣어 줘요) |
| `HOST` | `0.0.0.0` | `127.0.0.1` 로 하면 이 컴퓨터에서만 접속 가능 |
| `DATA_DIR` | `./data` | 관리자 변경 내용을 저장할 폴더 |
| `TRUST_PROXY` | (꺼짐) | nginx 같은 프록시 뒤에서 실행할 때만 `1` |

## 사용법

- **사용자**: 주소로 접속하면 바로 지도를 볼 수 있어요. 관리자가 지도 정보를 바꾸면 약 15초 안에 자동으로 갱신되고 "관리자가 지도 정보를 업데이트했어요" 안내가 떠요.
- **관리자**: PC 화면 위쪽의 `🔑 관리자 로그인`에서 로그인해요. 길 막기, 시설 운영·예약 상태/안내 문구, 경사도 수정, GPS 보정, 시설 추가를 할 수 있어요. 로그인은 12시간 유지돼요.
  - 핸드폰 화면에서는 관리자 로그인 버튼이 보이지 않아요. 관리는 PC에서 해 주세요.

## 호스팅 서비스에 올릴 때

- **시작 명령어**: `python app.py` (또는 `gunicorn app:app`, WSGI 방식이면 `app.py` 의 `application`)
- **빌드/설치 명령어**: `pip install -r requirements.txt`
- **HTTPS**: 핸드폰 GPS(내 위치)는 HTTPS 주소에서만 동작해요. 대부분의 호스팅 서비스는 기본으로 HTTPS 를 줘요.
- **저장 공간 유지**: 관리자 변경 내용과 자동 생성 비밀번호는 `DATA_DIR` 에 저장돼요. 재배포/재시작 때 디스크가 초기화되는 서비스(무료 요금제 등)에서는 변경 내용이 사라지니, 영구 디스크(볼륨)를 연결하고 `DATA_DIR` 을 그쪽으로 지정하세요. 그런 환경에서는 `ADMIN_PASSWORD` 를 환경변수로 꼭 설정하세요.
- **프로세스는 1개로**: 지도 상태를 서버 메모리에서 하나로 관리해요. gunicorn 을 쓴다면 `-w 1 --threads 8` 로 실행하세요.
- 프록시 뒤라면 `TRUST_PROXY=1` 로 설정해야 로그인 시도 제한(IP당 1분 10회)이 사용자별로 동작해요.

## 백업 · 초기화

- 백업: `data/state.json` 파일을 복사해 두세요.
- 관리자 변경 전부 되돌리기: 서버를 멈추고 `data/state.json` 을 지운 뒤 다시 시작하세요.

## 동작 방식 (참고)

- `GET /api/state` — 현재 지도 상태 조회 (누구나)
- `POST /api/login` — 비밀번호 확인 후 12시간짜리 토큰 발급
- `POST /api/state` — 지도 상태 저장 (관리자 토큰 필요)
- 사용자 화면은 약 15초마다, 그리고 앱으로 돌아올 때마다 `GET /api/state` 로 확인해서 바뀐 게 있으면 지도에 반영해요.
- 두 관리자가 동시에 수정하면 나중에 저장한 쪽이 반영돼요.

## 문제 해결

- **관리자 변경이 다른 기기에 안 보여요** → `index.html` 을 파일로 직접 열지 말고(`file://`) 서버 주소로 접속했는지 확인하세요. 파일로 열면 그 브라우저에만 저장돼요.
- **창이 잠깐 떴다가 사라져요** → 최신 실행 파일은 오류가 나도 창이 유지돼요. 그래도 사라지면 `run.sh` 가 아니라 Windows 는 `run.bat`, macOS 는 `start.command` 를 실행하고 있는지 확인하세요.
- **`pip install` 이 "externally-managed-environment" 오류를 내요** → `pip install --user -r requirements.txt` 또는 `pip install --break-system-packages -r requirements.txt` (`run.sh` 는 자동으로 시도해요).
- **포트가 이미 사용 중이에요** → `PORT=8080 python app.py`
- **관리자 비밀번호를 잊었어요** → 자동 생성한 경우 `data/admin_password.txt` 를 보세요. 직접 정한 경우 환경변수/`.env` 를 확인하세요.
