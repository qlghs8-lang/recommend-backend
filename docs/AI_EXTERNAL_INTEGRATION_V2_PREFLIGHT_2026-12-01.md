# v2 읽기 전용 공개 식별·카탈로그·스키마 사전점검

2026-12-01 KST. [v2 모의 통합 준비](AI_EXTERNAL_INTEGRATION_V2_PREPARATION_2026-12-01.md)에 이어 새 불변 소스 고정과 1회 실행 점검을 추가한다. **유료 승인/실제 채팅 실행기가 아니다.** 결과가 READY여도 paidExecutionApproved=false/liveReady=false를 유지한다. 실제 수행 결과·검사·동기화는 AI_PROGRESS 최신 항목에 기록한다.

## 고정 범위와 한도

| 단계 | 접근 범위 | 한도/실패 동작 |
|---|---|---|
| 초기 DB | Content352 또는 고정 제목 4별칭에 맞는 공개 작품, 고정 영화/TV 매핑, 채팅 열/테이블 엔진 metadata | READ ONLY transaction 1배치, SELECT별 MAX_EXECUTION_TIME=3000/행 수 제한 후 ROLLBACK |
| 공개 TMDB | 제품 제목 검색 `amazing digital circus`의 상위2 상세 대조 + 고정 MOVIE1154154 상세/credits | 새 최대6 GET. 예상3~4 GET, 남은 횟수 재배정0. 먼저 실패한 응답 뒤 후속 읽기 중단, retry0 |
| 최종 DB | 초기와 동일한 고정 SQL/공개 projection | READ ONLY 1배치. 총2배치, 처음과 같은 사실/스키마인지 확인 |
| 요약 | 위3개 보고서/새 소스 manifest 해시·수집 시각 | 덮어쓰기 없이 1회. 30분 내 관측/시간 순서·동일성 검사 |

이전 v1의 실제6 GET·잠금·BLOCKED_PRECONDITION은 보존한다. 새6 GET은 v2 계획의 별도 사전점검 할당이다. 예산을 다 쓰지 않아도 반복/다른 후보/원문 검색에 사용하지 않는다. 제품 실행33 GET·공식 OTT 자동4 GET·원문15 URL은 이번에 소비하지 않는다. OpenAI 요청/과금 예약0, 서비스DB DDL/DML0, 계정/기존 대화/취향 읽기0이다.

영화는 **Content352/MOVIE/대도시의 사랑법/2024-10-01/매핑1154154가 정확히 한 개**여야 한다. 같은 제목·연도의 다른 등록 영화나 중복/잘못된 매핑이 있으면 차단한다. TV는 **TV261145/어메이징 디지털 서커스/The Amazing Digital Circus/2023-10-13**을 제품 제목 대조에서 단독 확인하고, 고정 별칭과 TV261145 매핑에서 등록 흔적이 없어야 한다. 다른 별칭의 매핑·고아 매핑도 외부 부재의 통과 근거로 숨기지 않는다. 이는 좁은 제목/ID 조회이며 전체 카탈로그의 모든 오탈자·별칭 부재를 증명하지 않는다.

채팅 스키마는 기존 필요한 열과 `external_references VARCHAR(2000) NULL`, 관련 테이블 및 importer 매핑 테이블 InnoDB를 검사한다. 설정/스키마가 다르면 수정하지 않고 차단한다. DB 쿼리는 개인 레코드를 읽지 않으며 정보 스키마의 열/엔진만 읽는다. 초기/최종 공개 작품·매핑·열·엔진 projection이 달라져도 차단한다.

## 실행 장치

- 새 `external_integration_v2_preflight.py`: 기본 DISABLED, --live는 즉시 거부. --prepare로 이번6파일과 이전 v2 준비 receipt 해시를 새 `source-v1.json`에 고정한다. 기존 v1/v2 검토/준비11파일·이전139소스/133증거 검사를 이어받으며 자동 repin은 없다.
- 작업본에서만 실제 단계 실행 가능. Eclipse/다른 checkout에서는 DB 객체 생성/HTTP/잠금 전에 거부한다. 초기/최종 `run.lock`, TMDB `launcher.lock`/Java `run.lock`은 create-new이고 실패 뒤에도 유지한다. 보고서 역시 create-new이며 기존 파일을 덮어쓰지 않는다.
- 새 Java 수동 검사 `ExternalIdentityV2PreflightCheck`는 일반 *Test가 아니다. 명시된 시스템 property가 있어야 실행하며, 정규 작업본·핀/초기 준비를 Python으로 재검사한 다음에만 기존 TMDB 토큰을 내부 사용한다. Spring/서비스DB/OpenAI 없이 제품 TMDB 파서/제목 검색·대조를 사용한다. 원문 전체 대신 매체/ID/제목·원제/공개일/고정 출처 URL/수집 시각만 기록한다.
- 매 GET의 `attempt-N.lock`을 fsync 후 실제 transport를 호출한다. 최대6/순번/시각과 보고서의 시도 수를 요약 전에 대조한다. 네트워크 실패 시 원격 수신 여부는 미확정일 수 있으며, 이 시도 기록을 환불하거나 재사용하지 않는다. 자동 재시도·대체 제목0.
- PowerShell wrapper는 TMDB 단계에서 초기 DB/소스 준비 통과 후에만 기존 프로세스/사용자 토큰을 비공개 전달한다. 인자/로그/산출물에 토큰을 넣지 않고 원래 환경 존재 여부·값·폴더를 finally에서 복구한다. 다른 단계에서는 토큰을 조회하지 않는다. 실제 키를 채팅에 요청하지 않는다.
- 기존 `LocalCatalog`가 로컬 MySQL 연결 설정을 내부 사용하며 비밀번호는 명령 인자가 아닌 자식 프로세스 환경으로만 전달한다. 오류 원문은 출력하지 않는다. 기존 설정/키/launch/JVM은 변경하지 않는다.

## 명령과 결과 위치

아래 실제 단계는 **각1회**만 허용한다. 실패 시 중단하고 잠금을 지우거나 같은 명령을 재실행하지 않는다. Windows 실행 정책 우회는 이 wrapper 자식 프로세스에만 적용하며 시스템 정책은 바꾸지 않는다.

```powershell
python -B scripts/external_integration_v2_preflight.py
python -B scripts/external_integration_v2_preflight.py --prepare
python -B scripts/external_integration_v2_preflight.py --inspect-local
powershell -NoProfile -ExecutionPolicy Bypass -File scripts/check_external_integration_v2_preflight.ps1 -InspectTmdb
python -B scripts/external_integration_v2_preflight.py --inspect-final
python -B scripts/external_integration_v2_preflight.py --summary
```

증거 위치는 `target/external-integration-v2-preflight-20261201/{source-v1.json,local-initial/report.json,tmdb/report.json,local-final/report.json,readiness-v1.json}`이다. 잠금/시도 기록과 Maven log는 같은 폴더 안에 남긴다. READY 상태 이름은 `V2_PUBLIC_PREFLIGHT_READY_LIVE_BLOCKED`이며 이전 유료 gate가 읽는 v1 경로나 승인 scope를 교체하지 않는다.

회귀 명령:

```powershell
python -B -m unittest discover -s scripts -p 'test_external_integration*.py'
.\mvnw.cmd -o -q '-Dtest=ExternalIdentityV2PreflightTest,ExternalIntegrationV2GuardTest,ExternalIntegrationV2OfflineTest,ExternalIntegrationGuardTest,ExternalIntegrationOfflineTest,ExternalIdentityReadinessTest' test
```

검사는 합성 임시 DB projection/가짜 subprocess·로컬 HTTP/H2만 사용한다. Java 수동 Check를 위 정규 검사 선택자에 추가하지 않는다. Eclipse에는 이번 소스/검사/문서만 선택 동기화하고 실제 관측 보고서나 잠금을 복사하지 않는다. 실행본에서도 합성 검사만 수행한다. source/copy 검사·동기화·이전 증거 보존 결과는 `target/external-v2-preflight-work-20261201/final-verification.json`과 AI_PROGRESS에 남긴다.

## 미완료 범위

이 점검은 분류 모델/유료 웹/실제 채팅/MySQL 메시지 저장·계정 소유권/원문 의미 품질·UI를 실제 확인하지 않는다. 그 연결과 현재 요금·중복 없는 전체$5 잔여예산·테스트계정/실행JVM·원문 접근성·독립 사람 검토가 여전히 필요하다. 이전 통과 모의 검사를 실제 관측으로 바꾸지 않는다.

다음 단일 작업은 v2 승인 진입점과 실제 SDK/MySQL 통합 드라이버를 **발송 없이** 준비하는 것이다. 기존 paid 전역 소유권·미확정 예약을 새 버전으로 우회하지 않는다. 유료 발송은 사용자의 계획 검토 뒤 별도 명시 요청이 필요하다. 이번 변경은 테스트/스크립트/문서이므로 Eclipse F5로 새 파일을 확인하며 백엔드 재시작은 필요하지 않다.
