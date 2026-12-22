#!/usr/bin/env python3
"""텔레그램 전송 도우미 (표준 라이브러리만 사용).

사용법:
  py send_telegram.py --message summary.html [--document report.md]
  py send_telegram.py --get-chat-id        # 봇에게 메시지를 보낸 뒤 chat_id 확인
  py send_telegram.py --test               # 연결 테스트 메시지 전송

자격 증명은 환경변수 TELEGRAM_BOT_TOKEN / TELEGRAM_CHAT_ID 를 먼저 보고,
없으면 스킬 폴더의 telegram.env 파일(KEY=VALUE 형식)을 읽는다.
"""
import argparse
import json
import os
import sys
import uuid
import urllib.error
import urllib.request
from pathlib import Path

SKILL_DIR = Path(__file__).resolve().parent.parent
ENV_FILE = SKILL_DIR / "telegram.env"
API = "https://api.telegram.org/bot{token}/{method}"
LIMIT = 4000  # 텔레그램 메시지 한도는 4096자, 여유를 둔다


def load_config():
    cfg = {}
    if ENV_FILE.exists():
        for line in ENV_FILE.read_text(encoding="utf-8").splitlines():
            line = line.strip()
            if line and not line.startswith("#") and "=" in line:
                k, v = line.split("=", 1)
                cfg[k.strip()] = v.strip().strip('"').strip("'")
    token = os.environ.get("TELEGRAM_BOT_TOKEN") or cfg.get("TELEGRAM_BOT_TOKEN", "")
    chat_id = os.environ.get("TELEGRAM_CHAT_ID") or cfg.get("TELEGRAM_CHAT_ID", "")
    return token, chat_id


def call(token, method, data=None, files=None):
    url = API.format(token=token, method=method)
    if files:
        boundary = uuid.uuid4().hex
        body = bytearray()
        for k, v in (data or {}).items():
            body += f"--{boundary}\r\nContent-Disposition: form-data; name=\"{k}\"\r\n\r\n{v}\r\n".encode()
        for k, path in files.items():
            p = Path(path)
            body += (f"--{boundary}\r\nContent-Disposition: form-data; name=\"{k}\"; "
                     f"filename=\"{p.name}\"\r\nContent-Type: application/octet-stream\r\n\r\n").encode()
            body += p.read_bytes() + b"\r\n"
        body += f"--{boundary}--\r\n".encode()
        req = urllib.request.Request(url, data=bytes(body),
                                     headers={"Content-Type": f"multipart/form-data; boundary={boundary}"})
    elif data is not None:
        req = urllib.request.Request(url, data=json.dumps(data).encode(),
                                     headers={"Content-Type": "application/json"})
    else:
        req = urllib.request.Request(url)
    try:
        with urllib.request.urlopen(req, timeout=60) as r:
            return json.loads(r.read().decode())
    except urllib.error.HTTPError as e:
        return json.loads(e.read().decode() or "{}") or {"ok": False, "description": str(e)}


def split_text(text):
    """줄 단위로 LIMIT 이하 조각으로 나눈다 (HTML 태그가 줄을 넘지 않는다는 전제)."""
    chunks, cur = [], ""
    for line in text.splitlines(keepends=True):
        while len(line) > LIMIT:
            if cur:
                chunks.append(cur)
                cur = ""
            chunks.append(line[:LIMIT])
            line = line[LIMIT:]
        if len(cur) + len(line) > LIMIT:
            chunks.append(cur)
            cur = ""
        cur += line
    if cur.strip():
        chunks.append(cur)
    return chunks


def send_message(token, chat_id, text):
    for chunk in split_text(text):
        res = call(token, "sendMessage", {"chat_id": chat_id, "text": chunk,
                                          "parse_mode": "HTML", "disable_web_page_preview": True})
        if not res.get("ok"):
            # HTML 파싱 오류 등 → 서식 없이 재시도
            print(f"HTML 전송 실패({res.get('description')}), 일반 텍스트로 재시도", file=sys.stderr)
            res = call(token, "sendMessage", {"chat_id": chat_id, "text": chunk,
                                              "disable_web_page_preview": True})
        if not res.get("ok"):
            sys.exit(f"메시지 전송 실패: {res.get('description')}")
    print("메시지 전송 완료")


def send_document(token, chat_id, path, caption=""):
    res = call(token, "sendDocument", {"chat_id": chat_id, "caption": caption[:1000]}, {"document": path})
    if not res.get("ok"):
        sys.exit(f"파일 전송 실패: {res.get('description')}")
    print("파일 전송 완료")


def get_chat_id(token):
    res = call(token, "getUpdates")
    if not res.get("ok"):
        sys.exit(f"getUpdates 실패: {res.get('description')}")
    seen = {}
    for u in res.get("result", []):
        msg = u.get("message") or u.get("channel_post") or {}
        chat = msg.get("chat")
        if chat:
            seen[chat["id"]] = chat.get("username") or chat.get("title") or chat.get("first_name", "")
    if not seen:
        sys.exit("업데이트가 없습니다. 텔레그램에서 봇에게 아무 메시지(예: /start)를 보낸 뒤 다시 실행하세요.")
    for cid, name in seen.items():
        print(f"chat_id={cid}  ({name})")


def main():
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
        sys.stderr.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser()
    ap.add_argument("--message", help="보낼 메시지 파일(UTF-8, 텔레그램 HTML 서식)")
    ap.add_argument("--document", help="첨부할 파일 경로")
    ap.add_argument("--caption", default="", help="첨부 파일 캡션")
    ap.add_argument("--get-chat-id", action="store_true")
    ap.add_argument("--test", action="store_true")
    a = ap.parse_args()

    token, chat_id = load_config()
    if not token:
        sys.exit(f"TELEGRAM_BOT_TOKEN이 없습니다. 환경변수 또는 {ENV_FILE} 에 설정하세요.")
    if a.get_chat_id:
        return get_chat_id(token)
    if not chat_id:
        sys.exit(f"TELEGRAM_CHAT_ID가 없습니다. --get-chat-id 로 확인 후 {ENV_FILE} 에 넣으세요.")
    if a.test:
        return send_message(token, chat_id, "✅ IT 뉴스 봇 연결 테스트 성공")
    if a.message:
        send_message(token, chat_id, Path(a.message).read_text(encoding="utf-8"))
    if a.document:
        send_document(token, chat_id, a.document, a.caption)
    if not (a.message or a.document):
        ap.print_help()


if __name__ == "__main__":
    main()
