# 🍅 토마토 트레이드 | Tomato Trade

**과거 시세로 경험하는 주식·코인 모의투자**

동양미래대학교 오픈소스소프트웨어 팀 프로젝트 · 멋쟁이 토마토

[웹사이트 실행](https://cooltomato-oss-demo.onrender.com) · [사용 설명서](docs/USER-GUIDE.md) · [Issues](../../issues) · [Pull Requests](../../pulls) · [Actions](../../actions)

## 프로젝트 소개

실제 돈을 사용하지 않고 과거 시장 가격으로 투자 의사결정을 연습하는 웹 애플리케이션입니다. 미래 가격을 미리 볼 수 없는 상태에서 매수·매도하고 시간을 진행하며 투자 결과를 확인합니다.

## 주요 기능

| 기능 | 설명 |
| --- | --- |
| 투자 시작 | 대학생 100만 원, 사회초년생 500만 원, 직장인 1,000만 원, 자유 설정 |
| 종목 탐색 | BTC, ETH, XRP, AAPL, MSFT, TSLA의 과거 가격 및 차트 |
| 모의 주문 | 매수·매도, 예상 주문 금액, 잔액 및 보유량 검증 |
| 시간 진행 | +1일 / +7일 / +30일, 미래 가격 제한 |
| 자산 분석 | 총자산, 수익률, 거래 내역, 규칙 기반 투자 코치 |
| 계좌 관리 | JSON 백업·복원, 초기화, 공개 서버 브라우저별 계좌 분리 |

## 사용 방법

1. [공개 사이트](https://cooltomato-oss-demo.onrender.com)에서 투자 시작을 선택합니다.
2. 초기 투자금과 시작 날짜를 설정합니다.
3. 종목 탐색에서 가격과 출처를 확인하고 매수합니다.
4. 내 자산에서 시간을 진행하고 자산 변화를 확인합니다.
5. 매도 후 거래 내역과 투자 종료 결과를 확인합니다.
6. 필요한 경우 계좌를 JSON으로 백업합니다.

> 무료 Render 서버는 첫 접속이 느릴 수 있으며 재시작 시 기록이 사라질 수 있습니다. 미리 백업하세요. 주식 데이터 조회 실패 시 데모 가격을 명확히 표시합니다.

## 개발 환경

| 구분 | 기술 |
| --- | --- |
| Frontend | HTML, CSS, JavaScript, Chart.js |
| Backend | Python, Flask |
| Database | SQLite |
| 데이터 | Upbit, Yahoo Finance 역사 시세 및 환율 |
| 협업 및 배포 | Git, GitHub Actions, Render |

## 로컬 실행 (Windows)

Python 3.13과 Git을 설치하고 PowerShell에서 실행합니다. GitHub Actions도 Python 3.13으로 실행됩니다.

```powershell
git clone https://github.com/InHyeok-Hwang/CoolTomato_Oss.git
cd CoolTomato_Oss
py -3.13 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe app.py
```

브라우저에서 http://127.0.0.1:5000 을 엽니다. 종료는 Ctrl+C입니다.

## 프로젝트 구조

| 경로 | 역할 |
| --- | --- |
| app.py, templates/, static/ | 웹 요청, 화면, 차트 |
| market.py | 과거 시세, 환율, 거래 가능 날짜 |
| trading.py, db.py | 주문 검증, 거래 및 저장 |
| simulation.py | 시간 진행과 투자 결과 |
| backup.py | JSON 계좌 백업·복원 검증 |
| serve.py, render.yaml | Waitress 서버 실행과 Render 무료 배포 설정 |
| coach.py | 규칙 기반 투자 분석 |
| tests/ | 자동 테스트 |
| docs/ | 사용법, 개발 및 검증 기록 |

## 팀 협업 및 개선 과정

최초 ChatGPT 생성 버전을 보존하고 기능별 Issue → Branch → Commit → Pull Request → 통합 방식으로 개선했습니다.

| 버전 | 주요 변경 | 근거 |
| --- | --- | --- |
| V1 | 최초 모의투자, 과거 시세 재생 | [원본 브랜치](../../tree/v1/chatgpt-initial) |
| V2 | 소개 중심 시작 화면 | [#10](../../issues/10), [PR #13](../../pull/13) |
| V2 | 투자 설정 안내 | [#7](../../issues/7), [PR #12](../../pull/12) |
| V2 | 계좌 백업·복원 | [#6](../../issues/6), [PR #15](../../pull/15) |
| V2 | 예상 주문 금액 | [PR #16](../../pull/16) |
| 최종 통합 | main 병합 및 공개 배포 | [PR #17](../../pull/17), [PR #18](../../pull/18) |

| GitHub 계정 | 확인 가능한 기여 |
| --- | --- |
| @InHyeok-Hwang | 초기 AI 보조 개발, UI 및 최종 통합 |
| @yeongsangim91-afk | [투자 설정 안내](../../pull/12) |
| @missouri7689 | [백업·복원](../../pull/15), [README 제안](../../pull/14) |
| @unitsice-a | [예상 주문 금액](../../pull/16) |

PR 제출 계정 기준이며, AI 보조 작업과 사람의 직접 검증은 각 PR의 기록을 따릅니다.

## 테스트

```powershell
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
```

최종 기능 통합 PR의 Windows 및 Ubuntu Python 3.13 자동 테스트 통과. [검증 기록](../../actions)에서 실행 결과를 확인할 수 있습니다. 최종 `main`을 복제해 Python 3.12에서 테스트 33개를 다시 통과했습니다. Render의 브라우저 검증 범위는 [발표 및 검증 체크리스트](docs/DEMO-CHECKLIST.md#공개-사이트-브라우저-검증)에 기록했습니다.

## 문서 및 참고 자료

- [사용 설명서](docs/USER-GUIDE.md)
- [기술 및 운영 가이드](docs/TECHNICAL-GUIDE.md)
- [발표 및 검증 체크리스트](docs/DEMO-CHECKLIST.md)
- [AI 사용 및 원본 기록](docs/AI-PROVENANCE.md)
- [협업 가이드](CONTRIBUTING.md)
- [교과목 평가 기준](https://github.com/InHyeok-Hwang/OSS)
- [Upbit API](https://docs.upbit.com/kr/reference/list-candles-days) · [Render 무료 서비스](https://render.com/docs/free)

## 프로젝트 한계

교육용 시뮬레이션으로 실제 투자 주문이나 투자 자문을 제공하지 않습니다. 수수료·세금은 반영하지 않으며 코치는 생성형 AI가 아닌 Python 규칙으로 동작합니다. 외부 시세 제공 상황에 따라 데모 가격을 사용할 수 있습니다. 영구 저장 및 로그인은 제공하지 않습니다. 별도 오픈소스 라이선스는 팀 합의 전까지 부여하지 않습니다.
