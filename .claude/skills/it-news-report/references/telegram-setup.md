# 텔레그램 봇 설정 가이드

사용자에게 아래 순서대로 안내한다.

## 1. 봇 만들기 (토큰 받기)
1. 텔레그램에서 **@BotFather** 검색 → 대화 시작
2. `/newbot` 입력
3. 봇 표시 이름 입력 (예: `내 IT 뉴스 봇`)
4. 봇 아이디 입력 — 반드시 `bot`으로 끝나야 함 (예: `my_itnews_2026_bot`)
5. BotFather가 주는 `123456789:ABC...` 형태의 문자열이 **봇 토큰**

## 2. 토큰 저장
`SKILL_DIR/telegram.env.example`을 `SKILL_DIR/telegram.env`로 복사하고 `TELEGRAM_BOT_TOKEN=` 뒤에 토큰을 넣는다.
(또는 환경변수 `TELEGRAM_BOT_TOKEN`으로 설정해도 된다. 환경변수가 파일보다 우선한다.)

## 3. chat_id 확인
1. 텔레그램에서 방금 만든 봇을 검색해 열고 **/start** (또는 아무 메시지) 전송
2. 실행:
   ```bash
   py "SKILL_DIR/scripts/send_telegram.py" --get-chat-id
   ```
3. 출력된 `chat_id=...` 숫자를 `telegram.env`의 `TELEGRAM_CHAT_ID=` 뒤에 넣는다.

## 4. 테스트
```bash
py "SKILL_DIR/scripts/send_telegram.py" --test
```
텔레그램에 "✅ IT 뉴스 봇 연결 테스트 성공"이 오면 완료.

## 자주 나는 오류
- `Unauthorized`: 토큰이 틀림. 앞뒤 공백/따옴표 확인.
- `chat not found`: chat_id가 틀렸거나, 사용자가 봇에게 먼저 /start를 보내지 않음.
- `업데이트가 없습니다`: 봇에게 메시지를 보낸 직후 다시 실행. 웹훅이 설정된 봇이면 getUpdates가 동작하지 않는다.

토큰은 비밀번호와 같다. 공유·커밋하지 말 것 (`.gitignore`에 `telegram.env`가 들어 있다).
