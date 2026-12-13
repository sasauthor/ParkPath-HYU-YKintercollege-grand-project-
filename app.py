"""ParkPath 서버 (Flask)

- index.html 을 서비스하고,
- 관리자가 바꾼 내용(길 막기·시설 상태·경사도 수정·GPS 보정·추가 시설)을 저장해서
- 접속한 모든 사용자 화면에 자동으로 반영되게 해 주는 작은 서버예요.

실행:  ./run.sh   (또는  ADMIN_PASSWORD="비밀번호" python app.py)
"""
import gzip
import hashlib
import hmac
import json
import math
import os
import secrets
import threading
import time

from flask import Flask, Response, jsonify, request

BASE = os.path.dirname(os.path.abspath(__file__))


def _load_dotenv():
    """같은 폴더에 .env 파일이 있으면 읽어 와요 (없어도 괜찮아요)."""
    try:
        with open(os.path.join(BASE, ".env"), "r", encoding="utf-8") as f:
            for line in f:
                line = line.strip()
                if not line or line.startswith("#") or "=" not in line:
                    continue
                k, v = line.split("=", 1)
                v = v.strip()
                if len(v) >= 2 and v[0] == v[-1] and v[0] in "\"'":
                    v = v[1:-1]
                os.environ.setdefault(k.strip(), v)
    except OSError:
        pass


_load_dotenv()

DATA_DIR = os.path.abspath(os.environ.get("DATA_DIR", os.path.join(BASE, "data")))
os.makedirs(DATA_DIR, exist_ok=True)
STATE_FILE = os.path.join(DATA_DIR, "state.json")
HTML_FILE = os.path.join(BASE, "index.html")
TOKEN_TTL = 12 * 3600          # 관리자 로그인 유지 시간(초)
MAX_BODY = 1024 * 1024         # 요청 크기 제한 1MB
TRUST_PROXY = os.environ.get("TRUST_PROXY") == "1"   # 프록시(nginx 등) 뒤에서 실행할 때 1


def _resolve_password():
    """관리자 비밀번호: 환경변수/.env → data/admin_password.txt → 없으면 자동 생성."""
    pw = os.environ.get("ADMIN_PASSWORD", "")
    if pw == "change-me-please":      # 예시 값 그대로는 쓰지 않아요
        pw = ""
    if pw:
        if len(pw) < 4:
            raise SystemExit("ADMIN_PASSWORD 는 4자 이상이어야 해요.")
        return pw
    path = os.path.join(DATA_DIR, "admin_password.txt")
    try:
        with open(path, "r", encoding="utf-8") as f:
            saved = f.read().strip()
        if len(saved) >= 4:
            return saved
    except OSError:
        pass
    pw = secrets.token_urlsafe(9)
    try:
        with open(path, "w", encoding="utf-8") as f:
            f.write(pw + "\n")
        os.chmod(path, 0o600)
    except OSError:
        pass
    print("=" * 60)
    print("ADMIN_PASSWORD 가 설정되지 않아 관리자 비밀번호를 자동으로 만들었어요:")
    print("    " + pw)
    print("(저장 위치: " + path + " · 원하는 값을 쓰려면 ADMIN_PASSWORD 를 설정하세요)")
    print("=" * 60)
    return pw


PASSWORD = _resolve_password()

app = Flask(__name__)
app.config["MAX_CONTENT_LENGTH"] = MAX_BODY

_lock = threading.Lock()


def empty_state():
    return {"fac": {}, "blocks": [], "gps": [0, 0], "slopes": {}, "custom": [], "ver": 0}


def load_state():
    st = empty_state()
    try:
        with open(STATE_FILE, "r", encoding="utf-8") as f:
            st.update(json.load(f))
    except (OSError, ValueError):
        pass  # 처음 실행이거나 파일이 없는 경우
    return st


state = load_state()


def save_state():
    tmp = STATE_FILE + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(state, f, ensure_ascii=False)
    os.replace(tmp, STATE_FILE)    # 저장 도중 꺼져도 파일이 깨지지 않게


# ---------------- 관리자 로그인 (서버가 재시작돼도 유효한 서명 토큰) ----------------
def _sign(exp):
    return hmac.new(PASSWORD.encode(), f"cgp-admin:{exp}".encode(), hashlib.sha256).hexdigest()


def make_token():
    exp = int((time.time() + TOKEN_TTL) * 1000)
    return f"{exp}.{_sign(exp)}"


def token_ok(tok):
    if not isinstance(tok, str) or "." not in tok:
        return False
    exp, sig = tok.split(".", 1)
    if not exp.isdigit() or int(exp) <= time.time() * 1000:
        return False
    return hmac.compare_digest(sig, _sign(exp))


def password_ok(pw):
    a = hashlib.sha256(str(pw).encode()).digest()
    b = hashlib.sha256(PASSWORD.encode()).digest()
    return hmac.compare_digest(a, b)


# ---------------- 로그인 시도 제한 (IP당 1분에 10번) ----------------
_tries = {}


def client_ip():
    if TRUST_PROXY:
        fwd = request.headers.get("X-Forwarded-For", "")
        if fwd:
            return fwd.split(",")[0].strip()
    return request.remote_addr or ""


def rate_limited(ip):
    now = time.time()
    with _lock:
        recent = [t for t in _tries.get(ip, []) if now - t < 60]
        recent.append(now)
        _tries[ip] = recent
        if len(_tries) > 5000:   # 메모리가 계속 커지지 않게 오래된 기록 정리
            for k in [k for k, v in _tries.items() if not any(now - t < 60 for t in v)]:
                _tries.pop(k, None)
        return len(recent) > 10


# ---------------- 저장 요청 검사 ----------------
def _num(v):
    return isinstance(v, (int, float)) and not isinstance(v, bool) and math.isfinite(v)


def clean(b):
    if not isinstance(b, dict):
        return None
    fac, slopes, blocks, custom, gps = b.get("fac"), b.get("slopes"), b.get("blocks"), b.get("custom"), b.get("gps")
    if not (isinstance(fac, dict) and isinstance(slopes, dict) and isinstance(blocks, list) and isinstance(custom, list)):
        return None
    if not (isinstance(gps, list) and len(gps) == 2 and all(_num(x) for x in gps)):
        return None
    if len(blocks) > 2000 or len(custom) > 2000 or len(fac) > 5000 or len(slopes) > 20000:
        return None
    return {"fac": fac, "blocks": blocks, "gps": gps, "slopes": slopes, "custom": custom,
            "ver": b["ver"] if _num(b.get("ver")) else 0}


# ---------------- 응답 도우미 ----------------
def api(obj, code=200):
    resp = jsonify(obj)
    resp.status_code = code
    resp.headers["Cache-Control"] = "no-store"
    return resp


@app.errorhandler(404)
def _404(e):
    return api({"error": "not found"}, 404)


@app.errorhandler(405)
def _405(e):
    return api({"error": "method not allowed"}, 405)


@app.errorhandler(413)
def _413(e):
    return api({"error": "too large"}, 413)


@app.after_request
def _headers(resp):
    resp.headers.setdefault("X-Content-Type-Options", "nosniff")
    return resp


# ---------------- API ----------------
@app.get("/api/state")
def get_state():
    with _lock:
        return api(state)


@app.post("/api/state")
def post_state():
    global state
    if not token_ok(request.headers.get("X-Admin-Token")):
        return api({"error": "unauthorized"}, 401)
    nxt = clean(request.get_json(force=True, silent=True))
    if nxt is None:
        return api({"error": "bad state"}, 400)
    with _lock:
        nxt["ver"] = max(int(state.get("ver", 0)) + 1, int(nxt["ver"]))   # 버전은 항상 앞으로만 증가
        state = nxt
        save_state()
        return api({"ok": True, "ver": state["ver"]})


@app.post("/api/login")
def login():
    if rate_limited(client_ip()):
        return api({"error": "too many attempts"}, 429)
    body = request.get_json(force=True, silent=True)
    pw = body.get("password") if isinstance(body, dict) else None
    if not isinstance(pw, str) or not password_ok(pw):
        return api({"error": "wrong password"}, 401)
    return api({"token": make_token()})


# ---------------- 화면 (index.html) ----------------
_page = {"m": None, "raw": b"", "gz": b""}


def page_bytes():
    m = os.stat(HTML_FILE).st_mtime
    with _lock:
        if _page["m"] != m:   # index.html 이 바뀌면 자동으로 다시 읽음
            with open(HTML_FILE, "rb") as f:
                raw = f.read()
            _page.update(m=m, raw=raw, gz=gzip.compress(raw, 6))
        return _page["raw"], _page["gz"]


@app.get("/")
@app.get("/index.html")
def index():
    raw, gz = page_bytes()
    headers = {"Content-Type": "text/html; charset=utf-8", "Cache-Control": "no-cache", "Vary": "Accept-Encoding"}
    if "gzip" in request.headers.get("Accept-Encoding", ""):
        headers["Content-Encoding"] = "gzip"
        return Response(gz, headers=headers)
    return Response(raw, headers=headers)


application = app   # PythonAnywhere 등 WSGI 호스팅에서 쓰는 이름


if __name__ == "__main__":
    host, port = os.environ.get("HOST", "0.0.0.0"), int(os.environ.get("PORT", "8000"))
    print(f"ParkPath 서버 실행 중: http://localhost:{port}  (데이터: {STATE_FILE})")
    print("이 창을 닫거나 Ctrl+C 를 누르면 서버가 꺼져요.")
    if os.environ.get("OPEN_BROWSER") == "1":      # run.sh / run.bat 로 실행하면 브라우저를 자동으로 열어요
        import webbrowser
        threading.Timer(1.5, lambda: webbrowser.open(f"http://localhost:{port}")).start()
    try:
        from waitress import serve      # Windows 등에서도 쓸 수 있는 운영용 서버
        serve(app, host=host, port=port, threads=8)
    except ImportError:
        app.run(host=host, port=port, threaded=True)   # waitress 가 없으면 Flask 기본 서버
