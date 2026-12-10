# V5 후속 분류 진단 실행기

2026-12-02 KST. 기본 비활성. 구현/모의 검사 단계이며 새 유료 실행 승인은 없다.

[고정 실행 계획](AI_EXTERNAL_RESEARCH_FOLLOWUP_V5_PLAN_2026-12-02.md)의 별도 형제 실행기다. 기존 제품 코드/질문/지침/분류 가드/출처 계약과 소비된 v1/v2는 바꾸지 않는다. 분류 진단은 원응답의 안전한 형태만 관측하며 분류 실패를 보정하지 않는다.

## 공통 처리와 수명

`external_research_followup_v5.py`의 Session.sdk·HttpTransport·Lease가 OFFLINE/APPROVED의 같은 처리 본체다. 모드별 차이는 메모리 합성 factory/고정 TLS factory, 비밀 메모리 인증, 공개 TMDB/제목 전송이다. 합성 데이터는 기존 닫힌 fixture를 재사용한다. Java의 새 ExternalResearchFollowupV5Check가 새 scope/mode를 확인하며 H2/실 DB 선택 외 같은 애플리케이션/SDK/저장·재조회·소유권 검사를 수행한다.

RECEIVED 뒤 caller가 순수 diagnose를 호출한다. frozen V3 classifier가 유일한 판정 권위다. 거부 시 진단v2 한 행 뒤 기존 CLASSIFICATION_MISMATCH 중단, 통과 시 진단 행0이다. worker는 진단을 게시하지 않으며 timeout/동시 stop 뒤 늦은 결과를 무시한다. 쓰기/확인 실패도 예약을 유지하고 재개하지 않는다. 객체/route 진단은 원문 지지 성공이나 과거 실제 A4 원인의 인증이 아니다.

공유 마감20초는 검증·fsync·스레드·연결/요청/헤더/본문을 포함한다. 웹은5초를 남기고 전송한다. SDK16/CLASSIFY11/WEB5·공유출력800·6/60초·전체900초·최대예약$1.37/신규할당$1.50을 유지한다. TLS 대상은 api.openai.com:443·POST /v1/responses, redirect/retry/proxy/custom context0·JSON/200/4MiB다. [공식 Responses Java 문서](https://developers.openai.com/api/reference/java/resources/responses/methods/create)를 실제 열람해 기존 요청 경계를 대조했으며 새 wire 옵션/모델을 도입하지 않았다.

## 불변 준비와 승인

새 준비 prepared-v1.json은 양쪽 기존 V4 준비 SHA, 각 checkout의 기존/신규 source·bytecode, canonical 부모 exact77, 계획 SHA와 청구 지시 SHA를 결합한다. 기존 부모 실제 증거는 canonical에서만 읽고 복사하지 않는다. prepare는 같은 입력에만 멱등이며 다른 입력의 재봉인은 거부한다. 양쪽 준비를 hello/dispatch마다 검증한다. 기존 준비/실제 journal·잠금은 수정하지 않는다.

사용자 지시 `USE_LAST_CONFIRMED_NO_RECHECK`를 고정 SHA로 확인한다. 청구 대시보드/API·금액/시각/별도 사용 재질문 없이 B=$0.95/U=$0.85를 유지한다. billing 사실은 policy/policySha256/confirmedSpendUsd/unresolvedReservationsUsd/lastConfirmationReceivedAt/currentSpendVerified=false/additionalExternalUsage=UNVERIFIED/allPendingIncluded=UNVERIFIED의 정확한 필드다. 과거 시각을 fresh observedAt으로 바꾸지 않는다. pricing/sourceReview/읽기/계정/승인30분 freshness는 유지한다. 새 승인 budgetBasis는 USER_SELECTED_HISTORICAL_WITH_UNRESOLVED이며 현재 청구를 검증했다는 budgetReconciled 필드를 사용하지 않는다. 산술 합계$3.30/여유$1.70은 현재 잔액 인증이 아니다.

새 읽기 승인은 V5 READONLY scope·정확한4/2/5한도·계획/부모/양쪽 준비/청구 지시 해시를 결합한다. 읽기 claim 뒤 필요한 private allowlist만 메모리 조회한다. 새 paid 승인은 explicitSuccessorOfConsumedV1V2·두 부모 registry/launch·terminal·U.85·준비/읽기/facts·계정16/17·계획/지시·정확한 limits를 결합한다. checks의 sharedTransportMockVerified는 모의 전송 검사이며 실제 인증 성공을 뜻하지 않는다.

v3 디렉터리 exclusive mkdir와 successor.lock fsync 후 새 paid Lease/activation owner를 결합한다. 그 이후 OpenAI key를 메모리로 조회한다. 부분 claim·key 누락·첫 발송 전 실패도 소비되며 삭제/재시도/재개하지 않는다. 실제 실행은 canonical 작업본만 허용한다. CLI 기본/--live/과거 승인에는 비밀 조회·DB·발송이 없다. PowerShell 진입점도 기본 비활성이다.

## 검증 및 제한

이번에는 새 실행기와 공통 Java 드라이버의 모의 검사만 수행한다. 승인/읽기/paid 경로를 실제 생성하지 않고, 승인은 임시 테스트 디렉터리에서만 구성한다. 일반 JUnit은 새 H2 합성11턴과 A4 거부를 검사한다. 실제 MySQL/계정/제공자/원문 지지는 미검증이며 humanReview=PENDING·청구UNKNOWN·기존 미정산$0.85를 유지한다.

Python 검사는 신규55+진단18+V3계약8=81개, Java 검사는 신규4+문맥4+목적별9=17개다. 가짜 APPROVED 모드도 전용 모의 디렉터리/가짜 인증/factory만 사용하며 실제 registry/paid/읽기 claim은 생성하지 않는다. 합성 원문 검토 fixture는 실제 원문 인증이 아니다. 신규 테스트의 기록 실패 주입기가 evidence 목록을 처리하지 못한 초기2오류는 수정하고 증거를 보존했다.

명령은 scripts에서 `python -B -m unittest -v test_external_research_followup_v5 test_followup_classifier_diagnostics test_external_research_recheck_v3.ContractTests`, 루트에서 `mvnw.cmd -o -q -Dtest=ExternalResearchFollowupV5Test,FollowupClassifierContextTest,ResearchClassifierInstructionsTest test`다. 최종 결과와 선택 동기화·백업/보존 증거는 `target/external-research-followup-v5-work-20261202`와 최신 AI_PROGRESS.md에 기록한다. 구현/검사 완료 뒤 실제 읽기·유료1회는 별도 새 승인 대상이다. 청구 재확인은 요청하지 않는다.
