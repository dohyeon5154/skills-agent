#!/usr/bin/env python3
"""HTML 보고서를 PDF로 변환 (Edge/Chrome 헤드리스 인쇄, 표준 라이브러리만 사용).

사용법:
  py html_to_pdf.py reports/2026-12-22-it-news.html [reports/2026-12-22-it-news.pdf]

출력 경로를 생략하면 입력 파일과 같은 이름의 .pdf로 저장한다.
"""
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

CANDIDATES = [
    r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
    r"C:\Program Files\Microsoft\Edge\Application\msedge.exe",
    r"C:\Program Files\Google\Chrome\Application\chrome.exe",
    r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe",
    os.path.expandvars(r"%LOCALAPPDATA%\Google\Chrome\Application\chrome.exe"),
    "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
    "/Applications/Microsoft Edge.app/Contents/MacOS/Microsoft Edge",
]
NAMES = ["msedge", "google-chrome", "google-chrome-stable", "chromium", "chromium-browser", "chrome"]


def find_browser():
    for p in CANDIDATES:
        if Path(p).is_file():
            return p
    for n in NAMES:
        p = shutil.which(n)
        if p:
            return p
    return None


def main():
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
        sys.stderr.reconfigure(encoding="utf-8")
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    src = Path(sys.argv[1]).resolve()
    if not src.is_file():
        sys.exit(f"입력 파일이 없습니다: {src}")
    out = Path(sys.argv[2]).resolve() if len(sys.argv) > 2 else src.with_suffix(".pdf")
    out.parent.mkdir(parents=True, exist_ok=True)

    browser = find_browser()
    if not browser:
        sys.exit("Edge 또는 Chrome을 찾지 못했습니다. 둘 중 하나를 설치하세요.")

    # 실행 중인 사용자 브라우저와 충돌하지 않도록 임시 프로필 사용
    with tempfile.TemporaryDirectory() as profile:
        cmd = [browser, "--headless=new", "--disable-gpu", "--no-first-run",
               "--no-pdf-header-footer", f"--user-data-dir={profile}",
               f"--print-to-pdf={out}", src.as_uri()]
        if out.exists():
            out.unlink()
        r = subprocess.run(cmd, capture_output=True, text=True,
                           encoding="utf-8", errors="replace", timeout=120)

    if not out.exists() or out.stat().st_size == 0:
        sys.exit(f"PDF 생성 실패 (exit {r.returncode}):\n{r.stderr[-2000:]}")
    print(f"PDF 저장 완료: {out} ({out.stat().st_size // 1024} KB)")


if __name__ == "__main__":
    main()
