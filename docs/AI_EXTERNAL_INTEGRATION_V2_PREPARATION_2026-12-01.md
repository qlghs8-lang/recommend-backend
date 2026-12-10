# v2 통합 검증의 유료 발송 없는 준비

2026-12-01 KST. **OFFLINE_PREPARED_LIVE_BLOCKED / paidExecutionApproved=false / liveReady=false.**

[고정 v2 계획](AI_EXTERNAL_INTEGRATION_PLAN_V2_2026-12-01.md)의 11턴을 별도 가드와 실제 SDK·제품 HTTP/JWT·격리 H2·가짜 TMDB로 연결했다. 실제 모델/서비스 MySQL/공개 TMDB/원문을 호출하는 실행기는 없다. 이 단계의 PASS는 실제 통합·원문 의미 품질 인증이나 유료 승인으로 쓰지 않는다.

## 범위와 저장 경로

- A1~A5: 미등록 TV261145 외부 제목 → 서버 external_references 저장 → OTT/관람평/한국 플랫폼 순위 → 복합 목적 선택 안내. Content 카드/내부 참조 없음.
- B1~B4: **격리 H2에만** Content352/영화1154154/2024-10-01과 importer 매핑을 합성 삽입한다. 내부 참조를 저장·복구하며 영화 OTT/극장 흥행/출연진을 보강한다. 외부 참조로 변환하지 않는다.
- C1: 빈 방의 참조 확인 요청. D1: 동명 제목의 카탈로그 우선 동작, 외부 후보 선택 아님.
- 4방/22메시지의 POST와 소유자 기록 GET을 통해 저장된 전체 본문·카드 ID를 대조한다. 외부 메타데이터는 공개 DTO에 노출하지 않으며 후속 턴에서 서버 저장 참조로만 복구한다. Content/매핑/반응의 합성 기준값 보존을 확인한다.
- 비소유자 GET/POST 404, 무인증 POST 401, 소유자 기록 GET에서 SDK/TMDB 증가 0을 확인한다. OSIV=true이고 SDK 요청이 DB transaction 안에서 실행되지 않는지도 검사한다.

모의 HTTP 응답은 합성 출연진·리뷰·흥행 지표·출처를 포함한다. 고정 공개 식별값을 쓴다고 해당 웹 원문을 실제 확인한 것은 아니다. 실제 원문 검토/브라우저 화면/현재 OTT 재생/실제 MySQL 원자성은 이번 검사 범위가 아니다. UI 코드는 변경하지 않는다.

## v2 전용 가드

기존 v1 소스·고정 JSON·준비 receipt가 불변 핀에 묶여 있어 새 테스트 클래스로 분리했다. v1을 수정하거나 v2 통과로 v1의 BLOCKED_PRECONDITION을 바꾸지 않는다. 이 중복은 테스트 전용이며 제품 bean/실행 설정에 추가하지 않는다.

`ExternalIntegrationV2Guard`는 SDK `responses().create` 경계에서 다음을 검사한다.

1. 고정 시나리오 순서·현재 질문·모델·store=false·생성 종류·50,000바이트 분류 한도. 분류11/웹5/HTTP16, 내부 모의 예약 최대$1.37/상한$1.50, 최대6요청/60초·15분 발송 창·출력800 공유 한도를 유지한다. 예약 journal fsync 성공 전에 SDK를 호출하지 않는다.
2. 웹 요청은 검토된 TV/영화의 제목·매체·공개일과 목적/KR만 사용한다. 도메인은 목적별 정책과 교집합이 일치해야 하며 도구1개/maxToolCalls=1·parallel=false·required를 검사한다. 자유 질문/방 기록/사적 필드가 웹 입력에 들어가면 중단한다.
3. 분류 응답은 제품 `ClassifierPlan.parseProvider`로 파싱한 후 단일 요청/매체/제목·연도/서버 참조 범위를 검사한다. B1 MOVIE, D1 ANY를 구분하고 A2 첫 번째·그 외 후속 참조 위치를 고정한다. C1은 일반 확인 요청 또는 빈 방의 두 번째 참조만 허용한다. 예상 밖 결과는 CLASSIFICATION_MISMATCH로 중단하며 제품 처리로 반환하지 않는다. 모델 출력을 고쳐 통과시키지 않는다.
4. usage 누락/불일치·incomplete·refusal·복수 과금/계약 위반·추가 생성·중복 요청·journal 실패를 중단한다. 오류/timeout은 UNKNOWN과 모의 예약을 유지하고 다음 호출을 차단한다. 원격 취소·환불을 주장하지 않는다.

`ExternalIntegrationV2TmdbClient`는 HTTP 발송 전에 같은 가드에 시도 종류를 전달한다. A1의 제목 검색/TV261145, A방의 같은 TV 상세, B/D의 영화1154154만 허용한다. C방 조회·등록 영화 제목 검색·다른 ID·유효 분류 전 조회는 차단한다. 턴당 최대3/제품 전체33 GET이며 제품의 캐시/동일 스냅샷 재검증도 그대로 사용한다. 이번 모의 전체 성공 경로는 검색1+TV상세1+영화상세1=3 GET이다. 실제 v2 사전점검용 별도6 GET은 아직 구현·소비하지 않았다.

SDK factory는 literal `http://127.0.0.1:<port>/v1`과 합성 키만 허용한다. TMDB factory도 literal loopback `/3/`와 합성 토큰만 허용한다. proxy/redirect/retry를 끄며 환경의 실제 키를 조회하지 않는다. 공식 페이지 자동 대조기는 mock이므로 실제 자동 원문 GET/4회 집행을 검증한 것으로 세지 않는다.

현재 [OpenAI 공식 Java 문서](https://developers.openai.com/api/reference/java)는 SDK 재시도/timeout을 별도로 설정할 수 있다고 설명한다. 저장소에 설치된 SDK 4.105.0을 유지하고 로컬 503/timeout/redirect 검사로 실제 사용 경로의 재시도0·리다이렉트 차단을 확인한다. 모델/요금은 바꾸거나 새로 인증하지 않았다.

## 불변 준비와 명령

`scripts/external_integration_v2.py` 기본 실행은 DISABLED이며 키/DB/네트워크/예약에 접근하지 않는다. --live는 준비 검사 전에 거부하며 실제 승인·드라이버를 연결하는 코드가 없다.

```powershell
python -B scripts/external_integration_v2.py
python -B scripts/external_integration_v2.py --prepare
python -B scripts/external_integration_v2.py --check
python -B -m unittest discover -s scripts -p 'test_external_integration*.py'
.\mvnw.cmd -o -q '-Dtest=ExternalIntegrationV2GuardTest,ExternalIntegrationV2OfflineTest,ExternalIntegrationGuardTest,ExternalIntegrationOfflineTest,ExternalIdentityReadinessTest' test
```

--prepare/--check는 작업본에 있는 기존 v2 review receipt·v1 준비/관측 및 과거 보존 해시를 먼저 대조한다. 새7파일+기존 v2검토4파일의 해시를 `target/external-integration-v2-preparation-20261201/prepared-v1.json`에 생성하고, 이후 변경은 자동 repin 없이 차단한다. 미래의 제품 소스 추가 변경도 이전 준비139핀 대조를 통해 차단한다. config는 내용 공개 없이 hash-only다.

--offline는 준비가 일치할 때만 위의 고정 Maven 테스트 선택자를 오프라인 모드로 실행한다. 로그는 새 UUID 하위 폴더에만 생성하고 이전 보고서를 덮어쓰지 않는다. Eclipse에는 필요한 소스/문서만 선택 동기화한다. 작업본의 실제 관측/준비 receipt를 Eclipse에 복사하거나 새 관측으로 발급하지 않는다. Eclipse 검사들은 임시 합성 projection을 사용하므로 실제 관측 파일에 의존하지 않는다.

테스트용 run.lock/모의 예약 journal은 paid 전역 lease가 아니다. 기존 `target/external-integration-authorized-v1`의 전역 소유권/미확정 예약을 새 버전으로 우회하거나 소비하지 않는다. 실제 승인 경로·전역 비용 원장·서비스 MySQL·원문 검토 대기를 하나로 연결하는 일은 아직 남아 있다.

모의 수용 보고서는 `target/external-integration-v2-offline/<uuid>/report.json`에 시나리오별 경로·SDK/TMDB 요청 수·외부 참조/내부 카드 수를 남긴다. sourceReview=NOT_PERFORMED_SYNTHETIC, humanReview=NOT_PERFORMED, liveReady=false다. 합성 키/JWT/비밀번호와 제공자 body를 예약 journal에 저장하지 않는다. 실제 검사/동기화 결과는 AI_PROGRESS 최신 항목과 `target/external-v2-work-20261201/final-verification.json`에 기록한다.

## 남은 작업

새 v2 읽기 전용 사전점검의 불변 핀·1회 잠금·6 GET 한도와 내부 영화 매핑/외부 TV 부재·스키마 대조가 다음 단일 작업이다. 현재 관측을 새 준비 인증으로 재사용하지 않는다. 그 뒤에도 실제 SDK/MySQL 승인 드라이버·현행 요금/중복 없는 $5 전체 잔여 예산·전용 계정/실행 JVM·원문 접근성·사람 검토가 필요하다. 사용자가 계획 검토 뒤 이 범위의 유료 실행을 명시적으로 요청하기 전에는 발송하지 않는다.

이번 변경은 테스트/준비 문서에 한정한다. Eclipse F5로 새 파일을 확인할 수 있으며 백엔드 재시작은 필요하지 않다.
