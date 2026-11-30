# Issue #6: 계좌 JSON 백업·복원

기준: integration/dec02-final의 b0273627e453694aaa4969f530facf28d6d87a10.
AI 보조 구현이며 팀원의 직접 실행·리뷰를 대신한 것으로 기록하지 않습니다.
별도 기존 백업 문서는 검색에서 확인되지 않아 Issue #6과 현재 SQLite 스키마를 기준으로 구현했습니다.

## 사용 방법

1. 내 자산 → 계좌 백업·복원 → 현재 계좌 JSON 다운로드.
2. 새 브라우저에서는 시작 화면 → 기존 JSON 백업으로 계좌 복원하기.
3. 파일을 선택하고 계좌 교체 확인란을 체크한 뒤 계좌 복원.
4. 기존 계좌가 있다면 먼저 다운로드하세요. 복원은 병합이 아닌 교체입니다.
5. 잘못된 파일은 거절하고 기존 계좌를 유지합니다. 다른 브라우저의 계좌는 변경하지 않습니다.

## 수정 파일과 역할

- backup.py: JSON 내보내기, 엄격한 스키마 검증, 거래 재계산, 트랜잭션 복원.
- app.py: /backup, /backup/download 경로, 해당 업로드 요청에만 크기 제한 확대.
- templates/backup.html: 다운로드, 업로드, 계좌 교체 확인 화면.
- templates/setup.html 및 dashboard.html: 백업·복원 진입 링크.
- tests/test_backup.py: 왕복 복원, 거래 재개, 불량 파일, 롤백, 오래된 계좌 차단.
- tests/test_backup_web.py: multipart 업로드, CSRF, 새 브라우저 복원, 계좌 격리, 크기 제한.

## VS Code / PowerShell 순서

처음 받는 경우:

```powershell
git clone --branch feature/issue-6-backup https://github.com/InHyeok-Hwang/CoolTomato_Oss.git CoolTomato-issue6
cd CoolTomato-issue6
code .
```

이미 저장소가 있다면 미커밋 변경을 먼저 보존한 뒤:

```powershell
git status
git fetch origin
git switch --track origin/feature/issue-6-backup
```

로컬에 같은 브랜치가 이미 있으면 git switch feature/issue-6-backup을 사용합니다.
Python 3.11 이상이 필요합니다. py가 오래된 Python을 선택한다면
python --version으로 확인하고 python -m venv .venv를 사용하세요.

```powershell
py -3.11 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
.\.venv\Scripts\python.exe app.py
```

http://127.0.0.1:5000 에서 테스트합니다. 이 브랜치에는 코드가 이미 반영돼 있으므로
같은 코드를 다시 복사해 넣을 필요가 없습니다. VS Code에서 위 수정 파일을 순서대로 확인하세요.

추가 수정 후 제출:

```powershell
git diff
git add backup.py app.py templates/backup.html templates/setup.html templates/dashboard.html tests/test_backup.py tests/test_backup_web.py docs/ISSUE-6-BACKUP.md
git commit -m "fix: refine account backup validation"
git push origin feature/issue-6-backup
```

기존 PR에 자동 반영됩니다. 새 PR을 중복 생성하거나 main에 병합하지 않습니다.
처음부터 재현하는 별도 연습용 저장소에서는
git switch -c feature/issue-6-backup origin/integration/dec02-final로 브랜치를 만들고
PR의 Files changed에 있는 8개 파일 변경을 적용하면 됩니다.

## 형식과 보호

format=cooltomato-account, version=1. account, positions, trades, checkpoints를 저장합니다.
현금·원가·체결 금액은 원 단위 정수, 코인 units는 기존 1억 배 정수 단위를 그대로 사용합니다.
계좌 ID, 쿠키, CSRF, SECRET_KEY는 내보내지 않습니다.
복원은 계좌 ID와 거래 request_id를 새로 만들고 CSRF를 교체해 이전 탭의 주문을 차단합니다.
유효하지 않은 UTF-8/JSON, 중복 키, 알 수 없는 필드·종목·출처·버전, 잘못된 날짜·금액·수량,
거래 내역과 현금·보유량의 불일치를 거절합니다.
SQLite 스키마는 변경하지 않습니다. 검증이 끝난 후 기존 방문자 DB의 트랜잭션 하나로 교체하며
저장 실패 시 삭제와 삽입을 모두 롤백합니다.

## 한계

- 무료 수동 백업입니다. 다운로드하지 않은 상태에서 서버 파일이 사라지면 복구할 수 없습니다.
- 한도: UTF-8 JSON 2MiB, 거래 5,000건. 한도를 넘는 계좌는 다운로드도 명시적으로 거절합니다.
- 가격 데이터 자체는 저장하지 않습니다. 복원 후 외부 공급자/데모 출처 변화로 평가액이 달라질 수 있습니다.
- 개인 모의투자 복원용이며 서명된 성적 증명이 아닙니다. 일관되게 편집한 JSON의 진위나
  평가 기록의 시장가격 정확성까지 보증하지 않습니다.
- JSON은 민감한 모의 거래 내역이므로 Git에 올리지 않습니다.
- 코드/HTTP 자동 검증과 실제 브라우저 파일 선택·모바일 시각 검증은 구분합니다.
  공개 사이트에는 이 PR을 병합·배포하기 전까지 기능이 나타나지 않습니다.
