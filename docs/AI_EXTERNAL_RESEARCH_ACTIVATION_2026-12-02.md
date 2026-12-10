# V3 최신 증거·승인·유료 드라이버 연결

2026-12-02 KST. activationScope=`EXTERNAL_RESEARCH_ACTIVATION_V1`, 실행 scope=`EXTERNAL_RESEARCH_RECHECK_V3`.
기본 비활성·실제 승인 없음·liveReady=false. 이전 V3 준비·소스와 paid13 증거를 덮어쓰지 않는다.

## 연결과 검토 경계

새 모듈은 [V3 계약](AI_EXTERNAL_RESEARCH_RECHECK_V3_2026-12-02.md)의 순서·분류·서버 참조·Lease를 재사용한다. 새 Session은 OFFLINE/APPROVED 양쪽에서 같은 클래스이며, APPROVED만 기존 수동 원문 검토 대기를 적용한다. 새 Java 실행기는 명시 system property와 canonical 작업본 조건을 통과해야 MySQL 모드에 진입한다. 보통 테스트는 독립 H2/합성 SDK만 사용한다. 앱/프런트/기존 Eclipse8080은 변경하지 않는다.

검사→새 전역 successor.lock 배타 생성/fsync→새 run.lock/승인 바인딩→비밀 설정 조회→별도 loopback Spring JVM 순서다. canonical 고정 경로 외 실행·이미 소비된 claim·과거 승인·실패 재개·대체 paid 폴더를 허용하지 않는다. 최초 요청 전에 실패해도 claim을 지우지 않는다. Maven 컴파일 후 hello와 SDK 발송 전에 소스/준비·승인·최신 증거/청구·claim 소유권을 다시 대조한다. 타임아웃/늦은 응답/사용량·분류 실패의 V3 중단 규칙을 유지한다.

## 최신 읽기 증거 계약

`--collect-readonly`는 별도 새 READONLY 승인(scope=`EXTERNAL_RESEARCH_RECHECK_V3_READONLY_V1`)에만 반응한다. 승인 필드는 explicitReadOnly=true, sourceManifestSha256, planSha256, parentPaidSetSha256, approvedAt/expiresAt(최대30분), maxTmdbGets=4, maxDatabaseBatches=2, maxAccountHttpRequests=5다. 단순 다음 작업이나 과거 승인을 이 승인으로 만들지 않는다.

고정 TMDB 순서는 SEARCH/TV261145/MOVIE1154154/동명TV236956이다. 모두 요청 전 receipt를 fsync하고 GET4·timeout4초·redirect/retry0·기존 RemoteTransport 크기 제한을 적용한다. 작품/매체/일자가 바뀌거나 첫2검색 후보에서 TV261145가 사라지면 중단한다. 공개 식별/schema SQL은 기존 READ ONLY 고정문으로 초기/최종2배치만 실행한다. 별도 계정 JVM은 AI/TMDB 비활성·DDL none·localhost MySQL 고정, 신규 방/메시지를 만들지 않고 GET401·로그인200/200·없는방GET404/404의5HTTP를 검사한다. 계정16/17은 서버 저장 계정 및 서명 검증 JWT uid로 대조하며 이메일·비밀번호·JWT를 기록하지 않는다. 로그인 내부 일반 DB 조회는 공개 SQL2배치와 별개다.

갱신 폴더는 `target/external-research-activation-readonly-v1`로 고정된다. run.lock·읽기 승인·DB2/TMDB4/계정5 receipt 총13개와 보고서4개를 readiness 해시에 묶는다. 승인 바인딩의 approvalSha256는 정렬된 compact JSON의 canonical SHA이며 원본 파일 바이트 해시와 구분한다. 증거 파일의 SHA는 실제 파일 바이트 기준이다. 실패/중간 종료/만료 시 같은 폴더에서 재실행하지 않는다. 다른 경로로 자동 재갱신하지 않는다. 모든 증거는 최초 발송 직전30분 이내여야 한다. 이번 작업에서는 갱신을 실행하지 않는다.

## 운영자 확인과 새 유료 승인

갱신 뒤 `operator-facts.json`을 같은 폴더에 원자적으로 준비한다. pricing/billing/sourceReview 세 항목만 받는다. pricing에는 공식 확인 시각, gpt-6-luna/Standard/비지역처리/추가 유료옵션 없음, short입력0.10/출력0.50·long입력0.20/출력0.75 per1M·웹0.01/회·context1050000·공식 pricing URL을 기록한다. billing에는 사용자 확인 시각·confirmedSpendUsd·unresolvedReservationsUsd·userConfirmed=true·allPendingIncluded=true를 기록한다. sourceReview에는 확인 시각·목적별 기존 허용 도메인·reviewReady=true·humanReview=PENDING을 기록한다. 실제 수치/확인 시각이 없으면 생성하지 않는다.

공식 [요금표](https://developers.openai.com/api/docs/pricing)와 [모델 문서](https://developers.openai.com/api/docs/models/gpt-6-luna)를 이번 작업에서 재열람했다. 위 단가는 공식 값이며 실행 직전 새로 확인해야 한다. 내부 최대 예약$1.37/신규 할당$1.50은 제공자 강제 청구 상한이 아니다. 실제 미정산$0.29는 계속 U에 포함한다. 현재 확인 지출B+미정산U+새할당1.50≤5를 승인 검증에 적용한다. 과거$0.94는 현재 청구 확인이 아니며 현재 누적을 임의 추정하지 않는다.

새 유료 승인서는 V3 기본 승인 필드(scope/explicitPaidExecution/소스·readiness·부모paid13·계획 해시/시간·예산·checks)에 activationScope, accountIds, operatorFactsSha256, readinessDirectory를 추가한다. 새 소스 준비와 갱신·운영자 사실에 정확히 묶고 B/U도 일치해야 한다. checks.liveTransportConnection=READY는 고정 TLS transport/SDK의 로컬 연결 검사와 운영자 실행 준비를 뜻하며 실제 제공자 접근/모델 권한 성공 증명이 아니다. 사전 유료 ping은 추가하지 않고 첫 승인 요청이 실제 연결을 관측한다.

`run_external_research_activation.ps1` 기본 실행은 비활성이다. -ReadOnlyApprovalPath 또는 -ApprovalPath 하나를 명시해야 공개 검증 뒤 Python으로 넘긴다. Python은 고정 claim을 fsync한 뒤 Windows 사용자 환경의 allowlist 설정을 읽고 없으면 프로세스 환경을 사용한다. 읽기 갱신은 OpenAI 키를 조회하지 않는다. 기존 JWT가 없으면 핀으로 보호된 기존 helper의 JWT 조회 함수만 읽어 실행하며, 출력은 비공개 자식 파이프로 메모리에만 받는다. 키를 인수/로그/파일에 쓰지 않는다. 자식 JVM에는 실제 OpenAI/TMDB 키를 제거하고 필요한 계정/JWT와 합성 bridge credential만 전달한다. 부모 환경/기존 설정은 수정하지 않는다. 비밀값을 채팅에 붙여넣거나 기존 계정을 재설정할 필요는 없다.

## 모의 검사 및 다음 실제 절차

Python 검사는 승인/증거의 필드·소유권·freshness·예산/해시·쓰기/키 조회 순서·재사용/중단을 검사한다. Java 모의 정상11턴/SDK16/4방22메시지와 A3 부정1턴/SDK2의 사용량→진단→중단 및 HTTP/JWT 소유권을 검사한다. 실제 MySQL/제공자 접근과 출처 지지는 이 검사로 인증하지 않는다.

최종 검사 범위는 복사본별 Python112(신규26+기존86), Java12(신규3+목적별9)다. 신규 Java3에는 실제 읽기 계정 helper의 합성 H2/HTTP5회/서명 검증·방/메시지 쓰기0이 포함된다. 최초 합성 계정 nickname 중복 fixture는 실제 unique 제약에 맞춰 각각 구분했다. 정상 $1.37/부정 $0.04는 모의 예약이며 실청구가 아니다.

재현: `python -B -m unittest discover -s scripts -p test_external_research_activation.py`, `mvnw.cmd -o -q -Dtest=ExternalResearchActivationTest,ResearchClassifierInstructionsTest test`.

`--prepare`/`--check`는 새 activation 준비를 고정/검사하며 유료 claim을 만들지 않는다. 양쪽 복사본을 별도로 고정하고 실제 실행은 canonical만 허용한다. 진행/해시/검사·Eclipse 선택 동기화 증거는 `target/external-research-activation-work-20261202`에 기록한다.

다음 실제 절차는 사용자에게 고정11턴/최대16 SDK·새할당$1.50·TMDB4 GET/공개 SQL2·계정5HTTP·영구승계1회 범위를 제시하고 신규 승인 및 현재 누적/집계 시각·추가 사용을 확인하는 것이다. 승인 후 읽기 갱신→사실 기록→새 유료 승인 해시 결합→1회 실행을 순서대로 진행한다. 실패하면 재시도하지 않는다. 이번 실제 API/DB/키조회·유료 claim/예약0, 사용자 서버는 꺼 두어도 된다. Eclipse F5만 필요하다.
