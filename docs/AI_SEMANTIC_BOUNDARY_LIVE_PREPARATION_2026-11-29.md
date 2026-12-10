# Compact 실제 개발평가 실행기 준비 — 2026-11-29

기본 비활성 별도 `SEMANTIC_BOUNDARY_LIVE_V1` 경로를 준비했다. 이번에는 실제 provider 호출·키 조회·서비스 DB 쓰기·신규 실제 예약을 하지 않았다. 품질 고도화 4단계 진행 중이며 사람 0/2, 의미 UNJUDGED, 제품 채택/의미 인증/전체 질문 검증 false를 유지한다.

## 범위와 방식

- 고정 공개 개발요청 17개/61후보만 대상이다. 구조-only D15의 3step은 제외하며 이번에 우회 실행을 새로 검증했다고 주장하지 않는다.
- 기존 compact wire/protocol/지침/스키마/예시/4,096 출력 상한을 보존한다. 기존 full 어댑터, Java 메모리 SDK, 이전 유료 프로토콜/원장/제품은 수정하지 않는다.
- 새 전송은 **Python stdlib HTTPS**다. 이전 openai-java 메모리 검사는 요청 JSON의 근거이며 새 전송의 SDK 실환경 인증은 아니다. endpoint는 api.openai.com:443의 /v1/responses POST로 고정한다. TLS 검증, 직접 연결, redirect/proxy/재시도 없음. 외부 네트워크 실험은 하지 않았다.
- 원문 질문/후보는 데이터로 취급한다. 모델 응답의 protocol/domain/fingerprint/ID/snapshot과 모든 차원 적용/지원 선언, 그룹/인용/범위/잔여 의미를 기존 Python 검사로 확인한다. 자기선언의 자연어 함의나 진실을 인증하지 않는다.

## 공식 문서 확인과 예산

2026-11-29 11:51:07 UTC 기준 공식 [가격 표](https://developers.openai.com/api/docs/pricing.md), [GPT-6 Luna](https://developers.openai.com/api/docs/models/gpt-6-luna), [Structured Outputs](https://developers.openai.com/api/docs/guides/structured-outputs), [Responses 생성](https://developers.openai.com/api/reference/resources/responses/methods/create)을 확인했다.

Standard gpt-6-luna의 1M 토큰당 짧은 입력/출력은 $0.10/$0.50이다. 긴 입력의 최대 cache-write $0.50와 출력 $0.75에 지역 10%를 포함한 **예약 단가 $0.55/$0.825**를 보수적으로 유지한다. Batch/Flex 할인으로 예약액을 낮추지 않는다. 가격 확인 유효기간은 24시간, **2026-11-30 11:51:07 UTC (KST 20:51:07)**까지다. 미래 시각/만료/변조는 실패 처리한다. 이 값은 자동 가격 조회나 실제 청구액이 아니다.

| 항목 | 값 |
|---|---:|
| 이전 고정 유료 누적 예약 | $1.994072100 |
| 새 전체 실행 계산상 최대 예약 | $0.480800650 |
| 실행한다면 계산상 누적 최대 예약 | $2.474872750 |
| 이번 경로 세션 상한 / 기존 누적 승인 상한 | $0.50 / $3 |
| 이번 실제 신규 예약 / provider 호출 | $0 / 0 |

입력 proxy는 요청 UTF-8 bytes+16,384이며 총769,735, 출력 allowance 총69,632, proxy+2×output=908,999≤2,000,000이다. 이는 보수적 계획 proxy이며 정확한 토큰 측정/청구 보장이 아니다. 사용량이 반환되면 input/cached/output/reasoning/total의 정수·상호관계·상한을 확인한다. reasoning을 output에 다시 더해 이중 청구 계산하지 않는다. 실청구는 UNKNOWN이다.

공식 subset에 대한 로컬 감사는 17schema 모두 통과했다. 배열도 깊이로 세는 보수적 계산의 최대 깊이9≤10, 속성36≤5,000, enum66≤1,000, 문자열1,280≤120,000이다. 추가속성 금지/전 필드 required/허용 keyword도 검사한다. 이는 실제 provider의 스키마 수용을 증명하지 않는다. 합성 응답 최대5,082bytes도 토큰 수가 아니다. 4,096에는 보이는 출력과 reasoning이 모두 포함되므로 실제 충분성은 미검증이다. 잘린 응답/거절은 중단하고 상한 자동 증가·재시도하지 않는다.

## 보호 장치와 기록

- 새 정책은 기존 입력 등82파일과 source의 과거 유료12파일을 SHA-256으로 묶는다. heldout24/과거 주석/유료 본문은 파싱하거나 정답으로 사용하지 않는다. 양쪽 checkout의 정책·기존 compact6산출물·새 runner/launcher hash를 검사한다.
- 실행 전 불변 `target/semantic-boundary-live-20261129/prepared-v1/plan.json`을 양쪽에 준비한다. 매 호출 전·응답 후 가격/입력/계획을 다시 검증한다.
- 실제 원장은 항상 작업본의 `target/semantic-boundary-live-20261129/paid` 하나다. Eclipse에서 실행해도 동일하다. 디렉터리 배타적 생성으로 재진입을 차단하며 시작/중단/빈 디렉터리/충돌 이후 자동 재개하지 않는다.
- HEADER/START/RESERVE/RESULT/END를 hash-chain과 flush+fsync로 기록한다. **RESERVE 강제 기록 후 전송**하며 오류·시간초과의 예약은 반환하지 않는다. fsync 결과 불명/부분 기록은 보존하고 수리/재개하지 않는다.
- 최대17회, 요청20초, 전체420초. timeout은 취소 후 이후 호출을 막고 늦은 결과를 수용하지 않는다. DNS/connect가 늦게 끝나도 취소를 재검사하고 implicit reconnect를 막는다. 원격 처리가 종료됐다는 보장은 없으며 해당 usage/청구는 UNKNOWN으로 남긴다.
- 429/500/redirect, 잘못된 model/tier/usage, 과대/다중 출력, 응답 잘림/거절/선언 오류와 drift에서 중단한다. provider 오류 본문/키를 출력하지 않는다. 공개 응답은 canonical 새 원장 아래 보존하며 제품 DB/제품 응답에는 연결하지 않는다.

## 실행과 검증

기본 명령 `python -B scripts/semantic_boundary_live.py`는 입력/키/네트워크를 읽지 않는다. `python -B scripts/semantic_boundary_live.py --prepare` 및 `powershell -NoProfile -File scripts/run_semantic_boundary_live.ps1`은 가격/해시/예산 준비만 한다. 보호된 Eclipse 경로에 산출물을 쓰므로 Codex sandbox에서는 기존 동기화 권한 절차가 적용된다.

**유료 실행은 이번에 수행하지 않았다.** 이후 명시적 실행 요청에서만 전용 키를 개인 터미널에 설정하거나 launcher의 숨김 입력을 사용한다. launcher의 `-Run`과 별도 marker가 모두 있어야 `--run` 경로가 열린다. 채팅에 키를 붙이지 않는다. 기본 테스트/기본 launcher는 이 경로를 시작하지 않는다. CHAT_EVAL_MAX_USD는 세션 상한을 낮출 때만 쓰며 전체 계획 예산보다 작으면 호출 전에 거부한다. 가격 만료 시 새 검토/버전 계획이 필요하고 기존 불변 계획을 덮어쓰지 않는다.

작업본/Eclipse 각각 **Python118 PASS**(새20+이전98), 실패/오류/skip0이다. 새 `test_semantic_boundary_live`와 기존 `test_semantic_boundary_compact`, `test_semantic_boundary_adapter`, `test_evidence_semantic_boundaries`, `test_evidence_responsibility_ai_review`, `test_evidence_responsibility_compare`, `test_evidence_responsibility_review`를 함께 실행했다. 기본CLI/양쪽prepare/기본launcher가 keyRead=false/providerCalls=0으로 통과했고 PowerShell AST/공백검사도 통과했다. Eclipse 첫 검사에서 과거 유료 원장을 Eclipse 아래 찾던 테스트 경로를 canonical 작업본 참조로 수정하고 양쪽118개를 다시 통과했다.

준비 계획은 양쪽 **11,428bytes/SHA e71064dc226f9910abca6149aa2ae023170b11039dbfb2e76e21ea582e4ac83e**로 일치한다. 선택7파일을 동기화하고 기존문서2개를 Eclipse `target/semantic-boundary-live-sync-20261129/before`에 백업했다. 사전기록영역의 무관 작업본352/Eclipse349파일, 이전 유료12파일, 이전 메모리SDK10산출물씩을 hash로 보존 확인했다. 영수증은 `target/semantic-boundary-live-20261129/verification.json`이다. 새20개 검사는 합성 HTTP 응답/소유 임시 원장을 사용하며 실제 비용이나 모델 성과가 아니다. Java 변경이 없어 Maven은 이번에 재실행하지 않았다. 제품/Spring/React/브라우저/서비스 DB/실제 provider 검사는 범위 밖이다.

다음 단일 작업은 신선한 가격·기존 누적 원장·고정 계획을 재확인한 후 명시적으로 요청된 공개 개발평가를 통제 실행하고 반환 선언/사용량/미해결 항목을 분석하는 것이다. heldout 실행/제품 채택/사람 검토 대체는 자동으로 시작하지 않는다. Eclipse F5만 필요하며 앱/백엔드/IDE를 재시작하지 않았다.
