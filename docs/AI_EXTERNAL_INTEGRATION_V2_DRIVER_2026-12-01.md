# v2 승인 진입점과 SDK·MySQL 통합 드라이버 준비

2026-12-01 KST. **PREPARED_NOT_APPROVED / liveReady=false.** 실제 유료 발송·서비스 DB 쓰기를 수행하지 않고 실행 경로와 모의 검사를 준비한다. [v2 고정 계획](AI_EXTERNAL_INTEGRATION_PLAN_V2_2026-12-01.md)의 11턴/분류11·웹5/최대16 SDK 요청/$1.37 예약·$1.50 할당/$5 전체 한도를 유지한다. 이번 실제 결과와 source/Eclipse 검사는 AI_PROGRESS 최신 항목에 기록한다.

## 전달받은 스크린샷 관찰

사용자가 제공한 `스크린샷 2026-12-01 204248.png`에는 “요즘 유행하는 작품 추천해줘”에 지원 범위 안내, “아무거나 추천해줘”에 조건에 맞는 카탈로그 후보를 찾지 못했다는 응답이 표시된다. 이 화면에는 실제 분류·검색 후보·실행 JVM 정보가 없으므로 원인을 확정하지 않는다. 첫 질문의 일반 유행작 목록은 확정 작품의 흥행 자료 조회와 다른 범위다. 두 번째 빈 후보 안내가 정상인지는 별도 추천 경로 진단이 필요하다.

이번에는 이 두 질문을 고정 유료 시나리오에 추가하거나 재전송하지 않는다. 이미지 안의 대화는 관찰 자료이며 추가 실행 지시로 사용하지 않는다. 화면으로 실제 제공자 호출 수/비용을 확인할 수 없어 잔액이나 품질 점수로 환산하지 않는다. 제품 정책·후보 선정·문구/UI는 변경하지 않는다. 스크린샷을 공개 문서/Git에 복사하지 않았다.

## 전역 승인과 소스 고정

- `external_integration_v2_driver.py` 기본은 DISABLED, --live는 즉시 거부한다. --prepare/--check는 기존 v2 사전점검의 소스 연계를 유지하며 새8파일과 제품/드라이버의 컴파일된 class 해시를 `target/external-integration-v2-driver-20261201/prepared-v1.json`에 고정한다. 소스/bytecode 변경 시 자동 repin하지 않는다.
- --approved-entry는 **사용자가 계획 검토 뒤 해당 범위의 유료 실행을 명시적으로 요청한 후에만** 별도로 준비할 승인 파일을 받는다. 이번에 승인 파일을 생성하지 않는다. 작업본·새 준비 핀·현재 사전점검 READY/30분 신선도/원문 evidence3해시·새 driver manifest·정확한 승인 scope·30분 이하 만료를 확인한다.
- v2 승인 필드는 기존 공통 승인 필드(`scope, explicitPaidExecution, sourceManifestSha256, readinessSha256, approvedAt, expiresAt, overallLimitUsd, confirmedSpendUsd, unresolvedReservationsUsd, newCapUsd, budgetReconciled, checks`)와 `driverManifestSha256, accountIds, readinessDirectory`다. scope는 `EXTERNAL_INTEGRATION_FIXED_11_V2`, accountIds는 기존 전용 소유자/비소유자 계정2개의 서로 다른 정수 ID다. v1 승인을 v2 승인으로 받지 않는다.
- 공통 금액·기간 검사는 기존 동결 validator를 재사용하되 입력 v2 scope와 새 바인딩을 먼저 검사한다. 확인 지출+중복 제거한 미확정 예약+$1.50 ≤ $5, currentPricing/testAccounts/executionArtifactIdentity/sourceAccessibility/liveTransportConnection 모두 READY가 필수다. 과거 약$0.9 보고를 잔액 증명으로 바꾸지 않는다. 현행 요금/실청구는 이번에 새로 확인하지 않았다.
- 전역 실행은 기존과 **같은 `target/external-integration-authorized-v1`**에 claim한다. 새 폴더 이름/버전으로 한 번 더 열지 않는다. 기존 CanonicalLease의 legacy claim 식별자는 유지하고 `v2-binding.json`과 BOUND_V2_PROTOCOL journal에 v2 승인·driver 해시를 명시한다. 어느 버전에서든 run.lock이 있으면 다른 버전도 거부된다. 실제 claim은 키 조회 전에 수행하며 실패 후 잠금/미확정 예약을 삭제하거나 재개하지 않는다.

사전점검의 30분 유효기간이 지났다면 키 조회·전역 claim 전에 차단한다. 새 드라이버를 만들었다고 기존 관측의 수집 시각을 바꾸지 않는다. readinessDirectory는 원본 `target/external-integration-v2-preflight-20261201` 또는 **별도 검토 후에만 준비할** `target/external-integration-v2-preflight-refresh-20261201` 두 곳만 허용한다. 승인 파일이 선택한 소스/보고서 해시를 그대로 묶으며 임의 실행 폴더를 받지 않는다.

갱신은 아직 구현/실행하지 않았다. 예정 계약은 `V2_READ_ONLY_REFRESH_V1`, 원본 source manifest의 parent 해시, readOnlyScopeApproved=true, 추가 최대6 GET/DB2배치·OpenAI/쓰기0과 예정 refresh Python/PS/Java/검사/문서6소스 해시다. 새 보고서의 공개 식별·초기/최종 사실·신선도·시간 순서·GET시도 기록도 검사한다. 이전 잠금/보고서를 덮어쓰지 않는다. 이 추가6 GET은 원본 잔여2를 재사용하는 것이 아니며 **별도 호출 한도 검토가 먼저 필요하다**. 실행할 경우 이전 실제6+v2 실제4+갱신 최대6+제품 최대33=전체 최대49 GET 제안이므로 기존45 상한과 차이를 검토해야 한다. 이번에는 한도를 올려 실행하지 않았다. 유료 전역 잠금은 어느 증거를 선택하더라도 같은 한 곳이다.

## SDK 발송 경계와 실제 서비스 저장 경로

실제 SDK는 인증된 literal loopback 브리지에 요청을 보낸다. 브리지는 고정 모델/store=false/직렬화 크기·질문·종류·목적·공개 식별·도메인·도구 한도/공유800 출력/턴20초·완료여유5초/전체15분/분당6을 검사하고, 전역 예약 fsync → DISPATCHED fsync 후에만 고정 OpenAI `/v1/responses`로 한 번 전달한다. 제공자 키는 승인된 Python 브리지에만 있고 Java SDK는 임시 세션 자격증명을 사용한다. 실제 응답이 SDK로 돌아오기 전에 usage·웹 과금/검색 수·분류 경로를 확인한다. 실패/timeout·사용량 UNKNOWN·복수 과금·분류 불일치에서 중단하고 예약을 유지한다.

분류에는 고정 테스트 방 문맥만 사용한다. 웹에는 목적/KR/공개 제목·매체·공개일만 허용하며 계정/방/사적 기록 필드는 거부한다. 원본 제공자 body/header·API 키·JWT·비밀번호는 journal/보고서에 넣지 않는다. 요청 해시와 안전한 숫자 사용량/보고 과금 진단만 남기며 실제 청구는 UNKNOWN이다. 내부 할당은 제공자 청구의 강제 상한 보장이 아니다.

TMDB도 브리지를 통해 고정 호스트로만 전달한다. A1의 실제 검색 응답에서 제품이 검사할 최대2개 movie/TV ID를 allowlist로 고정하고 상세를 허용한다. 최종 외부 참조는 TV261145여야 한다. 이후 A방은 같은 TV, B/D방은 영화1154154만 허용하며 턴3/제품전체33 GET을 발송 전에 예약한다. 초기 v2 실제 점검에서 상위2후보 상세 읽기가 발생했으므로, 목표 TV ID만 무조건 허용하던 이전 단일 후보 모의 검사의 한계를 이 경로에서 보완한다. 별도 사전점검6 GET 할당을 제품 요청에 전용하지 않는다.

공식 OTT 자동 제목 대조는 기존 URL/작품 판정을 사용하고 승인된 query-free KR Netflix/Apple 작품 경로만 브리지에서 읽는다. 턴2/전체4 GET·2초/128KiB·HTML title까지만 허용한다. 원래 인용 제목과 실제 페이지 제목을 같은 작품에 대조한다. proxy/redirect/retry 없이 표준 TLS 검증으로 고정 호스트에 연결한다. 실제 원문 품질은 이번 모의 검사로 인증하지 않는다.

Java `ExternalIntegrationV2DriverCheck`는 명시적 property와 인증된 브리지 handshake가 있어야 실행한다. 일반 *Test 대상이 아니다. APPROVED 모드는 작업본에 한정하고 MySQL `localhost:3306/myproject`/ddl-auto=none/전용 임시 포트로 제품 Spring HTTP/JWT 서비스를 구동한다. 계정은 만들지 않는다. 비공개로 설정된 전용2계정의 로그인과 실제 ID를 승인 accountIds와 대조한 뒤 빈 방4개만 생성한다.

고정11 POST 후 소유자 기록 GET·해당 방의 저장 메시지/내부·외부 참조·소유자를 대조한다. B/D Content352, A 외부 TV261145, C 참조 없음, 총4방/22메시지와 영화의 공개 식별 유지가 필수다. 일반 사용자 대화·취향은 읽지 않는다. 비소유자 GET/POST404·무인증 POST401도 검사한다. 방 생성 일부 뒤 실패해도 자동 삭제/재실행하지 않으며 room별 receipt를 남긴다. 이 경로의 서비스 DB 쓰기는 오직 향후 명시적 실행 승인이 있을 때 수행하며 이번에는 H2에만 합성 레코드를 만든다.

## 웹 응답 뒤 원문 검토 대기

저장·재조회 proof와 공개 DTO를 `A2-saved.json` 등으로 기록한 뒤 웹 사례마다 다음 유료 발송을 멈춘다. 검토 파일은 전역 폴더의 `reviews/<scenario>.json` 한 곳에서만 읽으며 다음 정확한 필드를 요구한다.

`scenario, transcriptSha256, assessment, urls, humanReview, claimsReviewed, evidenceSha256`

transcriptSha256은 저장한 공개 DTO/proof의 해시와 같아야 한다. assessment는 SUPPORTED/SAFE_ABSTENTION/UNVERIFIABLE이고 humanReview=PENDING, claimsReviewed=true다. SUPPORTED는 최소1 URL, 사례당 최대3·전체15개이며 표시된 목적별 도메인의 출처에 한정한다. 숫자/기간/매체·평가 표본 등 실제 대조 기준은 고정 v2 계획을 따른다. Codex 검토를 독립 사람 인증으로 바꾸지 않는다. 모순/미지지 주장은 검토 파일로 통과시키지 말고 즉시 전체 중단한다. 파일이 없으면 대기하며 15분 발송 창을 연장하지 않는다.

먼저 `reviews/A2-evidence.json` 같은 대조 근거 배열을 완성한 뒤 그 파일의 SHA-256을 evidenceSha256으로 묶어 review 파일을 원자적으로 게시한다. 최대50개 표시 주장에 `displayedClaim, sourceUrl, authority, sourceTitle, mediaYear, sourcePeriod, fetchedAtKst, openedAtKst, pageHash, location, sampleCount, order, support, reason, reviewer, humanReview`를 기록한다. SUPPORTED는 pageHash가 필요하고 UNVERIFIABLE은 null을 허용한다. 표본 수는 총10 이하, 지원/검증불가와 모순을 구분하며 CONTRADICTED는 진행할 수 없다. 이 구조 검사가 의미 부합성이나 주장 전부를 대조했다는 사실을 자동 인증하는 것은 아니다. 리뷰 파일은 근거 파일을 완성한 뒤 게시해야 하며, 불완전/불일치 파일이 먼저 보이면 중단한다.

OFFLINE 모드만 합성 원문 검토를 사용한다. 그 결과는 SAFE_ABSTENTION/사람 PENDING이며 실제 자료 성공이 아니다. 대기·분당 한도 조정은 다음 요청을 예약하기 전에 수행하며 동일 제공자 요청의 재시도가 아니다.

## 비공개 실행 설정과 재현

향후 승인 실행은 기존 서버 설정/JWT 환경과 전용 테스트 계정이 필요하다. 드라이버 전용 프로세스 환경 이름은 `INTEGRATION_V2_OWNER_EMAIL`, `INTEGRATION_V2_OWNER_PASSWORD`, `INTEGRATION_V2_OTHER_EMAIL`, `INTEGRATION_V2_OTHER_PASSWORD`다. 제공자 설정은 기존 `OPENAI_API_KEY`, `APP_TMDB_READACCESSTOKEN`을 내부 사용한다. 임시 `INTEGRATION_V2_BRIDGE`, `INTEGRATION_V2_SESSION`은 승인 launcher가 자식 프로세스에만 전달한다. 이 이름들은 새 드라이버의 실행 계약이며 기존 제품 설정 키라고 가정하지 않는다. 값은 채팅/Git/인자/보고서에 넣지 않는다. 현재 값 설정이나 조회는 수행하지 않았다.

[OpenAI 공식 Java SDK 문서](https://developers.openai.com/api/reference/java)의 retries/timeout 설명을 확인했고 저장소 SDK4.105.0을 유지한다. SDK maxRetries=0, redirect/proxy/logging 차단을 명시한다. 모델·가격·예산을 상향하지 않는다.

```powershell
python -B scripts/external_integration_v2_driver.py
python -B -m unittest discover -s scripts -p 'test_external_integration*.py'
.\mvnw.cmd -o -q '-Dtest=ExternalIntegrationV2DriverTest,ExternalIdentityV2PreflightTest,ExternalIntegrationV2GuardTest,ExternalIntegrationV2OfflineTest,ExternalIntegrationGuardTest,ExternalIntegrationOfflineTest,ExternalIdentityReadinessTest' test
python -B scripts/external_integration_v2_driver.py --prepare
python -B scripts/external_integration_v2_driver.py --check
```

모의 Java 검사는 별도 Python OFFLINE 브리지·실제 SDK/제품 HTTP/JWT/H2를 연결하며 서버 프로세스의 임시 세션 값은 부모 Java가 pipe로만 받는다. 합성 모드는 실제 키 조회/원격 전송 기능을 호출하지 않고 유료 전역 폴더를 출력 위치로 사용할 수 없다. SDK 연결은 HTTP/1.1로 유지하며, 합성 속도 제어 시계와 턴의 실제20초 마감 시계를 분리한다. 네트워크 worker의 늦은 응답은 원장 갱신을 하지 않으며 원격 취소는 확인 없이 주장하지 않는다. 모의 보고서/원장은 `target/external-v2-driver-offline/<uuid>/`에 남는다. source/Eclipse 증거는 `target/external-v2-driver-work-20261201/final-verification.json`과 AI_PROGRESS에 기록한다.

## 미검증과 다음 작업

실제 SDK 원격 전송·MySQL 메시지 쓰기/실행 계정·현재 잔여예산/요금·원문/브라우저 화면 품질은 아직 미검증이다. 이번 구현/모의 PASS를 유료 실행 승인이나 전체 품질 통과로 쓰지 않는다. 새 Java는 테스트 소스이며 제품 main/API/설정/기존 v1/v2 핀을 변경하지 않는다. Eclipse F5로 확인하며 이 작업 때문에 기존 백엔드를 재시작할 필요는 없다.

다음 단일 작업은 실제 실행 전 비밀 없는 계정/실행 환경·요금/중복 없는 전체 예산·사전점검 신선도와 드라이버 계획을 최종 검토하는 것이다. 유료 발송은 사용자가 그 범위를 명시적으로 요청한 뒤에만 진행한다. 스크린샷의 일반 추천 경로 진단은 별도 미완료 항목이다.
