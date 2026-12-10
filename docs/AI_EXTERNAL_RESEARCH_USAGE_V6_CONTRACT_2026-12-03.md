# 사용량 진단 V6 후계 실행기 연결·준비/승인 계약

2026-12-03 KST. 제안 scope `EXTERNAL_RESEARCH_USAGE_V6`.
**DESIGN_REVIEW_ONLY / implementationExists=false / paidExecutionApproved=false / liveReady=false.**

이번 산출물은 이 설계와 AI_PROGRESS.md, 별도 target의 순수 로컬 검토 증거다. 실행기·준비/승인 파일·읽기/유료 claim·registry-v4는 생성하지 않는다. “다음 작업”은 이 설계 작업의 진행 지시이며 실제 읽기/유료 실행 승인이 아니다. 기존 소비 승인/registry-v1/v2/v3·원장·준비를 재사용/삭제/재개/재봉인하지 않는다.

## 확인한 현재 상태와 설계 목적

[V5 실제 결과](AI_EXTERNAL_RESEARCH_FOLLOWUP_V5_RUN_2026-12-03.md)는 A1 CLASSIFY1발송/HTTP200/JSON 뒤 USAGE_CONTRACT, RECEIVED0/완료0/메시지0이다. 입력5307/출력544/합계5851·보고검색0은 관측됐지만 첫 거부 조건/status/원문 응답/요청 wire는 남아 있지 않다. **과거 실제 첫 원인/status는 UNKNOWN**이며 새 실행으로 과거 응답을 복원했다고 주장하지 않는다.

[순수 진단기](AI_USAGE_CONTRACT_DIAGNOSTICS_2026-12-03.md) → [메모리 전송 경계](AI_USAGE_OFFLINE_BOUNDARY_2026-12-03.md) → [별도 오프라인 Session·원장](AI_USAGE_OFFLINE_SESSION_2026-12-03.md)은 구현됐고 양쪽 Python113/Java5 PASS다. 합성 앱/SDK/JWT/HTTP/H2의 정상11턴/16수신/22메시지와 A1/A4 사용량 거부를 검증했다. 이는 운영 Session/실제 provider 성공이나 원문 지지의 인증이 아니다.

V6 목적은 이 진단을 **새 형제 실행기의 동일 처리 본체**에 연결할 준비·승인 경계를 정하는 것이다. 응답 보정/거부 조건 완화·모델/출력/예산/재시도 변경은 하지 않는다. 같은 거부가 다시 관측되면 안전 진단을 남기고 그대로 중단한다.

기존 코드에서 확인한 직접 재사용 장애는 다음과 같다.

- V5의 `billing_policy`/`validate_facts`/`prerequisites`는 과거 U=$0.85, 기존 정책 SHA와 v3 경로에 고정돼 있다. 현재 보존해야 할 U는 V5 실제 예약$0.02를 포함한 **$0.87**이다. frozen 값을 덮어쓰거나 검사를 우회하지 않는다.
- V5의 `known_runs`는 v3까지의 집합만 허용한다. v4 생성 뒤 V5의 `check`/`artifacts`를 새 실행의 현재 승인 권위로 호출하면 자신의 새 경로 때문에 거부될 수 있다. 과거 준비는 고정 SHA/파일 집합으로 검증하고 새 현재 경로 검사는 새 V6에서 구현한다.
- 현재 오프라인 Session/receive는 정확한 합성 타입만 허용한다. 그 모듈에 APPROVED 플래그를 추가하거나 factory/전역 monkeypatch로 실제 transport를 끼워 넣지 않는다.
- 기존 Java V5 Bridge/approvedGate는 V5 scope/v3에 고정돼 있다. 운영 driver를 `offline=true`로 속여 재사용하지 않는다. 새 Java driver가 V6 scope·모드·claim 결합을 직접 확인해야 한다.

## 제안 식별자와 경로 — 모두 미구현·미생성

아래 이름은 현재 존재하는 API/클래스/설정이 아니라 **다음 구현을 위한 제안**이다. 양쪽 checkout에서 충돌/부재만 확인했고 생성하지 않았다.

| 역할 | 제안 경로/식별자 |
| --- | --- |
| 실행기·검사 | `scripts/external_research_usage_v6.py`, `scripts/test_external_research_usage_v6.py` |
| 새 Java driver·검사 | `src/test/java/com/example/recommend/chat/config/ExternalResearchUsageV6Check.java`, `ExternalResearchUsageV6Test.java` |
| 읽기 scope | `EXTERNAL_RESEARCH_USAGE_V6_READONLY_V1` |
| 새 준비 | `target/external-research-usage-v6-preparation-20261203/prepared-v1.json` |
| 파생 과거 청구 정책 | `target/external-research-usage-v6-policy-20261203/historical-billing-policy.json` |
| 단일 후계 registry | `target/external-integration-paid-registry-v4/successor.lock` |
| 새 실행/읽기/합성 폴더 | `target/external-research-usage-v6-approved-v1`, `target/external-research-usage-v6-readonly-v1`, `target/external-research-usage-v6-offline-v1` |

운영 root는 `C:/Users/jaehyeon/recommend-backend`만 허용한다. Eclipse는 소스/bytecode 검증과 합성 실행만 허용하고 실제 읽기/paid claim 전에 거부한다. canonical 절대 경로·부모/하위 resolve 일치·symlink/junction/별칭/다른 run dir 거부를 유지한다. 임의 registry 번호/다음 후계 자동 선택, 타임스탬프 run dir로 우회하는 기능은 만들지 않는다.

## 보존 부모107과 새 준비의 결합

과거 실제 증거는 canonical **exact107파일/10폴더**다. 기존 부모77/7폴더에 V5 paid9 + registry-v3 1 + 읽기20을 더한다. 각 상대 경로·SHA·폴더 exact set과 v1/v2/v3의 launch/owner/승인/activation/run.lock 결합, 각 terminal/예약을 새 부모 map에 결합해야 한다. 과거 실패·REMOTE_OUTCOME_UNKNOWN·미정산을 성공/취소/미과금으로 재표시하지 않는다. Eclipse로 실제 증거를 복사하지 않는다.

새 준비의 제안 필드는 아래 의미를 모두 포함해야 한다. 현재 실행 가능한 manifest/schema가 존재한다는 뜻은 아니다.

| 결합 대상 | 필수 의미 |
| --- | --- |
| 상태 | V6 scope, PREPARED_NOT_APPROVED, paidExecutionApproved=false, liveReady=false |
| 입력 | 이 계약·공개 fixture/질문 바이트·시나리오 순서·새 소스/검사·순수 진단/경계·모든 실행 의존 소스 SHA |
| 실행물 | 양쪽 새 driver/검사와 실제 사용 app/SDK 의존 bytecode·classpath/jar 목록/해시·명시 launch 인자의 식별 |
| 역사 | 기존 준비 manifest/소스/bytecode SHA, 부모 exact107 map digest·consumed registry3개·각 terminal/owner 결합 |
| 청구 | 기존 사용자 정책 SHA/과거 확인 근거 시각·새 파생 U=$0.87 정책 SHA·currentSpendVerified=false |
| 검증 | 새 공통 처리 본체의 OFFLINE/가짜 APPROVED 동등성·수명/claim race·Java H2 결과의 식별 |

새 소스/Java를 **별도 격리 출력 폴더에 컴파일하고 검증한 뒤** 준비를 만든다. 기존 target/classes/test-classes나 준비를 새로 컴파일/재봉인하지 않는다. 실제 실행은 봉인된 새 driver/classpath를 그대로 사용하며 launch 중 Maven test/test-compile·자동 dependency download·소스 재컴파일을 하지 않는다. 준비 뒤 소스/bytecode/의존성/질문/계약 변경은 차단하며 자동 repin/덮어쓰기로 통과시키지 않는다. 새 검토 없이 별도 준비 버전으로 갈아타는 것도 승인 우회로 허용하지 않는다.

## 같은 처리 본체의 수용 계약

V6의 OFFLINE/APPROVED는 같은 Session.sdk/receive/진단·가드·저장 경로를 사용한다. 차이는 허용된 transport 생성·메모리/실제 인증·격리 H2/전용 운영 계정뿐이다. APPROVED 객체는 공개 승인/claim 검증 전에 생성할 수 없고, OFFLINE은 실제 factory/키/서비스DB를 받을 수 없다.

| 경계 | 유지할 동작 |
| --- | --- |
| 요청 | frozen wire_request 판정·원래 raw bytes·store=false·고정 모델/질문/목적·출력 한도·strict 분류/웹 옵션 유지, 예약 전 검증 |
| 예약/발송 | 기존 permit/한도/단일 발송·fsync 선행, 공유 마감 안에서 pin/승인 확인·fsync 뒤 잔여 시간 재계산 |
| 전송 | api.openai.com:443/POST /v1/responses·표준 TLS, proxy/redirect/retry/custom CA 우회0, HTTP200/JSON·4MiB cap |
| usage | 기존 안전 토큰 투영/기록 → frozen B.usage → 이번 요청 출력 한도 순서, 뒤 Lease의 합계/공유 출력/검색 한도 위치 유지 |
| usage 진단 | 권위가 거부한 같은 호출/caller만, 전송 진단 기록 확인 뒤 최대1행 → 기존 terminal. PASS0, 앞선 투영 실패0·뒤 합계 실패0 |
| 분류 | RECEIVED 뒤 기존 V3 가드/진단v2, 소유자/방/최신 단일 참조/위치 검사와 거부/STOP 유지 |
| 저장 | 성공 턴의 원래 본문/참조·API history/JDBC 대조, 신규방4/최대22메시지·다른 소유자404/무인증401·SDK 증가0 |
| 중단 | timeout/동시 stop/늦은 worker/중복/관측 실패·기록 전후/확인 실패 뒤 추가 발송·진단0, 예약 유지·재개0 |

공통 receive가 실제 transport에 넘기는 bytes와 검증한 raw bytes의 동일성을 검사해야 한다. 요청 최대값은 **이번 검증 wire의 bounded 메타데이터**에서만 가져오며, 그 provenance를 기존 허용 enum CAPTURED_WIRE로 표현하는 경우 전체 raw wire를 저장했다는 뜻과 구분한다. 임의 caller가 운영 provenance를 선택하거나 CODE_RECONSTRUCTED를 실제 wire 값으로 승격할 수 없다. 800은 턴 전체 한도이며 고정 분류 배분544와 구분한다. AT 관계는 incomplete 증명이 아니다.

새 원장 이벤트명은 제안 `USAGE_CONTRACT_DIAGNOSTIC_V1`로 고정하고 양 모드가 공유한다. 기존 합성 전용 이벤트명의 OFFLINE 표기를 운영 진단에 쓰지 않는다. 이벤트 `stage`와 내부 거부 단계 `contractStage`를 분리해 필드 충돌을 막고, diagnosticVersion=1·protocolScope=V6·syntheticOnly는 실제 모드와 결합한다. 테스트용 fake APPROVED는 운영 원장/실제 claim으로 표시할 수 없고 별도 합성 표식을 유지한다.

안전 진단은 기존 enum/형태/첫 거부·토큰 mask/검증된 bounded 정수·16..800 요청 최대/BELOW·AT·ABOVE·UNAVAILABLE와 출처 구분만 사용한다. output 최대32항목 단일 관측/초과·접근 불가·web 개수 포화2를 유지한다. 원문 응답/질문/검색어/URL/임의 키·값/ID/예외 메시지·args/traceback/헤더/비밀은 진단에 보관하지 않는다. 원문 재탐색·보정·무제한 순회/재검증은 없다. usage 진단 부재만으로 특정 첫 실패나 미발송/미과금을 단정하지 않는다.

## 고정 시나리오·한도 — 실행 승인이 아닌 설계 범위

fixture의 질문 바이트를 그대로 유지하며 순서는 **A1/A3/A4/A2/A5/B1/B3/B2/B4/C1/D1**이다. CLASSIFY11/WEB5, 방 A5턴/B4턴/C1턴/D1턴이다. 공개 작품은 기존 TV261145/영화1154154·Content352/동명 TV236956 구분을 유지한다. 실패 항목 삭제·질문 교체·원래 route를 DETAIL로 변환하지 않는다. 실제 실행이 별도 승인될 경우 새 방4개를 만들며 과거 방/성공 턴을 잇지 않는다.

| 항목 | 유지할 상한 |
| --- | --- |
| SDK | CLASSIFY11+WEB5=16, 재시도/사전 유료 인증/토큰계수 호출0 |
| 출력/도구 | 턴 공유800, 요청별 실제 배분 검증, 웹 요청당 도구1/parallel=false/required/low context/보고 검색1 |
| 시간/속도/입력 | 턴 공유20초/WEB여유5초·전체900초·6회60초, 분류50,000B/웹12,000B |
| 사전 읽기 | 고정 TMDB4 GET·공개 SQL READ ONLY2배치·계정 HTTP5회, 실패/만료 뒤 자동 갱신0 |
| 제품/원문 | TMDB 턴3/전체33(사전 포함 새37), 공식 제목 전체4/OTT턴2·2초/128KiB, 수동 고유URL15/사례3 |
| 검토 표본 | 관람평 출처당5/전체10, 보이는 정렬/집계 기간·작품/시즌·KR·지표 구분 유지 |
| 서비스 데이터 | 기존 전용 계정16/17, 새 방4/메시지 최대22, DDL/계정 변경/과거 개인 대화 조회·삭제0 |

신규방 finally 관측만으로 중단 시 실제 메시지 수를 확인하며 saved 파일 부재로 쓰기0을 추정하지 않는다. 사전 SQL2는 애플리케이션의 일반 저장/조회와 구분한다. 원문 준비 완료는 모든 사이트 접근/주장 지지의 인증이 아니며, 의미 검토 전 humanReview=PENDING을 유지한다. 기존 기록의 이 흐름 TMDB43은 역사 값이다. 제안 새37을 더한80은 이 흐름의 산술 상한일 뿐 현재 프로젝트 전체 사용량 조회가 아니다.

## 과거 청구 정책과 산술

`USE_LAST_CONFIRMED_NO_RECHECK`를 유지한다. 청구 대시보드/API·현재 청구액/확인 시각/별도 사용 여부의 재질문·조회는 하지 않는다. 과거 사용자 확인 B=$0.95, 미정산 U=$0.87, 실제 청구UNKNOWN이다. currentSpendVerified=false, additionalExternalUsage/allPendingIncluded=UNVERIFIED를 유지한다. 과거 확인 수신 시각을 현재 시각으로 바꾸지 않는다.

새 파생 정책은 기존 정책 SHA와 그 역사 U=$0.85를 보존하고, 이미 고정된 V5 실제 예약$0.02의 원장/부모 증거 SHA를 더해 **$0.85+$0.02=$0.87**로 결합한다. frozen 정책 파일을0.87로 수정하거나 오래된0.85를 새 승인에 복사하지 않는다. 새로운 정책 문서는 아직 생성하지 않으며 이후 구현에서도 실행 승인을 뜻하지 않는다.

분류0.02/웹0.23 내부 예약, 최대11×0.02+5×0.23=**$1.37**, 새 할당 제안$1.50/전체$5를 유지한다. **$0.95+$0.87+$1.50=$3.32≤$5**, 산술 여유$1.68이다. 이는 현재 잔액·추가 사용0·실제 청구 상한 인증이 아니다. timeout/미상 사용량/계약 실패의 예약을 감액/환급하지 않고 남은 할당을 후속 호출로 바꾸지 않는다.

V5에 기록된 요금/proxy는 역사 전제다. 이번에 공식 가격/모델/원문을 새로 열람하지 않았으며 현재 요금을 검증했다고 주장하지 않는다. 미래 실제 실행 전의 별도 공개 요금·모델 확인은 청구액 재확인과 구분하고, 고정 계약과 다르면 중단한다. 가격 차이를 이유로 모델/한도/예산을 자동 변경하지 않는다. 청구 근거에만 사용자 지정 시각 예외를 적용하고, 요금/읽기/계정/원문 준비/승인에는 기존30분 유효기간 검사를 유지한다.

## 승인·단일 소비 상태 전이

1. **기본/준비:** 기본 CLI는 상태만 출력한다. 공개 소스/증거/합성 검사와 새 격리 컴파일 결과를 결합해 PREPARED_NOT_APPROVED까지 준비할 수 있다. 비밀·외부/서비스DB 읽기·claim은0이다.
2. **새 읽기 승인:** 새 scope·양쪽 준비·계약 SHA·부모107 digest·파생 정책 SHA·4/2/5 상한·tz-aware approvedAt/expiresAt에 명시적으로 결합해야 한다. 읽기만 승인했으면 paid/방 생성/메시지 쓰기는 허용되지 않는다. 현재 대화에는 이 승인이 없다.
3. **읽기 claim:** canonical/미소비/핀·승인을 먼저 검증하고 새 고정 읽기 폴더를 exclusive 생성/fsync한 뒤 필요한 allowlist 비밀만 메모리로 조회한다. 시도 receipt를 읽기 전에 기록하며 정확한 수/순서/동일 공개 사실·JWT·계정16/17을 검사한다. partial/빈 폴더/키 누락/실패도 소비 상태로 보존, 삭제/재개/자동 갱신0이다.
4. **새 유료 승인:** 구체적 구현/양쪽 검사 결과와 새 readiness/facts를 검토한 별도 명시 승인이 필요하다. scope·후계 관계v1/v2/v3→v4·계약/정책/부모·양쪽 소스/bytecode·readiness/facts/계정·고정 한도·B0.95/U0.87/new1.50/overall5·새30분 승인에 정확히 결합한다. 실행 가능한 승인 예시/임의 SHA/미래 시각/true 플래그 파일은 이번 문서에서 생성하지 않는다.
5. **paid claim:** 모든 공개 검증 뒤 새 고정 v4 디렉터리+successor.lock을 exclusive 생성/fsync하고, 새 paid/run.lock·activation owner/launch/승인 SHA를 결합한다. 이후에만 OpenAI 키를 메모리로 조회한다. 같은 흐름의 미검토 paid/registry·기존/부분 v4는 거부한다. 다른 경로·scope·Eclipse·레이스의 두 번째 caller는 비밀/발송 전에 거부한다.
6. **발송/종료:** hello와 각 dispatch에서 현재 claim owner/핀·승인/읽기/facts 만료를 확인한다. fsync/확인 시간도 원래20초에 포함하고 실제 전송 직전 남은 시간을 다시 계산한다. claim 뒤 키/launch/driver/기록 실패·첫 발송 전 종료도 소비되며 자동 삭제/재시도/재개0이다. expired 승인에 “계속/다음 작업”을 새 paid 승인/자동 기한 연장으로 해석하지 않는다.

### 제안 schema v1 — 실행 가능한 승인 파일은 생성하지 않음

아래는 구현 시 검사할 **정확한 최상위 key 집합**이다. 임의 추가/누락 key를 거부한다. 이름은 제안 schema이며 기존 함수/설정이 아니다.

| 객체 | 최상위 key 집합 |
| --- | --- |
| prepared | `schemaVersion, scope, checkoutId, status, liveReady, paidExecutionApproved, scenarioOrder, sourceSha256, bytecodeSha256, classpathSha256, parentEvidenceSha256, parentRegistries, parentTerminals, historicalPolicySha256, billingPolicySha256, contractSha256, limits, offlineResultsSha256` |
| 읽기 승인 | `schemaVersion, scope, explicitReadOnly, sourceManifestSha256, executionArtifacts, contractSha256, parentEvidenceSha256, billingPolicySha256, approvedAt, expiresAt, maxTmdbGets, maxDatabaseBatches, maxAccountHttpRequests` |
| paid 승인 | `schemaVersion, scope, explicitPaidExecution, explicitSuccessorOfConsumedV1V2V3, sourceManifestSha256, executionArtifacts, contractSha256, parentEvidenceSha256, parentRegistries, parentTerminals, billingPolicySha256, readinessSha256, operatorFactsSha256, readinessDirectory, accountIds, approvedAt, expiresAt, budgetBasis, overallLimitUsd, confirmedSpendUsd, unresolvedReservationsUsd, newCapUsd, limits, checks` |
| 파생 청구 정책 | `schemaVersion, policy, historicalPolicySha256, lastConfirmedSpendUsd, lastConfirmationReceivedAt, priorUnresolvedReservationsUsd, retainedV5ReservationUsd, retainedV5EvidenceSha256, retainedUnresolvedReservationsUsd, currentSpendVerified, additionalExternalUsage, allPendingIncluded, newPaidExecutionApproved` |

`schemaVersion`은 실제 int1, scope/status/checkoutId는 고정 enum이다. prepared의 checkoutId는 WORKING/ECLIPSE이고 준비 해시 자체나 양쪽 prepared 해시는 prepared 안에 넣지 않는다(순환 해시 금지). 준비 완성 후 읽기/paid 승인의 `executionArtifacts`가 정확한 `{working,eclipse}` SHA를 결합하며 `sourceManifestSha256`는 working 값과 같아야 한다. 양쪽 경로·역사 실행물의 각 고정 식별자는 별도로 검증하고, manifest 전체 SHA가 서로 같다고 가정하지 않는다. `sourceSha256` 등의 경로는 allowlist된 repo-relative 정규 경로이고 `..`/절대 경로/임의 추가 입력을 거부한다. `classpathSha256`는 정확한 순서/목록의 digest, 그 목록의 jar/실행물 SHA도 입력에 포함한다. 진행 이력 AI_PROGRESS.md는 실행 입력으로 봉인하지 않는다.

`parentRegistries`/`parentTerminals`는 정확한 v1/v2/v3 집합과 새 준비에서 검증한 값에 일치해야 한다. 모든 SHA는 소문자64hex다. 읽기 승인 scope는 `EXTERNAL_RESEARCH_USAGE_V6_READONLY_V1`, paid는 `EXTERNAL_RESEARCH_USAGE_V6`이며 각 explicit 플래그는 사용자 명시 승인 후에만 실제 true를 허용한다. prepared/파생 정책의 paidExecutionApproved 또는 newPaidExecutionApproved는 false다. 날짜는 timezone 필수·미래 start 거부·0<TTL≤1800초·현재가 만료 전임을 검사한다. 돈은 float/강제 변환 없이 정확한 Decimal 문자열로 비교하고 `budgetBasis=USER_SELECTED_HISTORICAL_WITH_UNRESOLVED`, overall5.00/B0.95/U0.87/new1.50만 허용한다. 계정은 정확한 int `[16,17]`, readinessDirectory는 제안 고정 읽기 경로다.

`checks`는 정확히 `currentPricing, testAccounts, executionArtifactIdentity, sourceAccessibility, sharedTransportMockVerified, usageDiagnosticMockVerified`이며 모두 READY여야 한다. `limits`는 실제 V5.LIMITS의 정확한12개 key/value/실제 int를 유지한다: `openAiRequests=16, classifyRequests=11, webRequests=5, tmdbPreflightGets=4, tmdbProductGets=33, databaseBatches=2, accountHttpRequests=5, officialGets=4, sourceUrls=15, newRooms=4, messages=22, retries=0`. 위 표의 추가 시간/바이트/턴별 상한은 새 소스·실행물의 고정 검사로 함께 검증하며 임의 limits key로 바꿀 수 없다. 읽기 세 상한은4/2/5다. bool을 int로 수용하거나 unknown field·범용 skip-budget/skip-freshness/approval-reuse 플래그를 허용하지 않는다. 새 준비/승인 불일치에 과거 V5 검사를 느슨하게 바꿔 통과시키지 않는다.

## 다음 구현의 필수 회귀·종료 기준

| 묶음 | 필수 회귀 |
| --- | --- |
| 현재 진단 계약 | 원본21경로·첫 거부 우선순위·missing/null/falsy/truthy·malformed output·32/초과/포화·canary·PASS/예외 불변 |
| 같은 SDK 본체 | OFFLINE/가짜 APPROVED의 정상11턴/16요청/22메시지·동일 wire/마감·A1 incomplete1/0/0·A4 incomplete4/3/2·A4분류4/4/2·null usage/뒤 합계 구분 |
| 기록 수명 | caller만 진단1행·timeout/늦은 worker/동시 stop/duplicate/stale·기존/새 기록 전후/확인 실패·관측 실패·후속 발송/저장0 |
| 준비 | 양쪽 일치·각 소스/bytecode/jar/fixture/부모 map 변조·old manifest 보존·sealed 뒤 재컴파일/repin 거부 |
| 승인 | 새 scope/정책U0.87/후계3부모·만료/미래/naive 시각·정확한 한도/type·다른 계정/핀/readiness/facts/unknown key 거부 |
| 소비/경로 | read/paid 각각 partial/빈 폴더/동시 thread·process 경쟁/첫 claim 뒤 실패·재진입·Eclipse/별칭/링크·미검토 후계 거부 |
| 실수 방지 | 기본/--live/옛 승인·읽기 승인만·false/누락 플래그는 private/claim/transport 전에 차단, fake transport/key만으로 검사 |
| 보존 | actual107 exact·v1/v2/v3 소비 상태·기존 준비/bytecode·무관Java/설정·Eclipse 선택 동기화/백업/해시 |

다음 단일 기능은 **이 계약의 새 기본 비활성 형제 실행기·검사 구현과 양쪽 준비**다. 실제 공개 확인/읽기·유료 승인은 그 결과를 구체적으로 검토한 뒤 별도 단계다. 구현/오프라인 검사가 통과해도 실제 호출/원문 지지/청구·운영 원자성은 미검증으로 남긴다.

## 이번 설계의 검증·인계

로컬 AST/fixture와 역사 값으로 순서11·SDK16/WEB5·방4/메시지22·고정 LIMITS·예산 Decimal 산술/부모107/제안 경로 미생성·문서 링크/식별자를 확인한다. 실제 코드·Java·합성113/5 회귀는 문서만 바꾸는 이번 작업에서 재실행하지 않는다. 이전113/5는 과거 검증 결과로 명시한다.

새 검토 증거는 `target/external-research-usage-v6-contract-20261203`의 baseline/contract-proof/sync-receipt/final-verification에만 보존한다. 기존 실행/준비/분석/검증 파일은 덮어쓰지 않는다. Eclipse에는 문서2개만 선택 동기화하고 기존 진행 문서를 target 아래 백업·해시 대조한다. 사용자 계정/키/청구 확인/백엔드 재시작은 필요 없고 F5만 필요하다. 실제 A1 원인/status UNKNOWN·과거 확인$0.95/미정산$0.87/청구UNKNOWN/humanReview=PENDING을 유지한다.
