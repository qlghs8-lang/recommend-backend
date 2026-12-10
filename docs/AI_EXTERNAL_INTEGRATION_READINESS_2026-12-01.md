# 외부 통합 검증의 실제 사전 점검과 승인 진입점

2026-12-01 KST. 사용자의 다음 작업 요청으로 실제 공개 식별/서비스 DB 준비 상태를 좁게 읽고 승인 진입점·전역 실행 소유권을 준비했다. **실제 사전 점검 결과는 BLOCKED_PRECONDITION이다.** 고정 영화가 이미 카탈로그에 있어 기존 11턴 계획을 그대로 외부 경로 검증으로 실행할 수 없다. 작품·질문·예산을 자동 교체하지 않았다.

## 실제 관측: 2026-12-01 20:07 KST

| 대상 | 실제 확인 결과 | 판정 |
|---|---|---|
| 어메이징 디지털 서커스 | 제품 TMDB 제목 검색·원제 대조에서 TV 261145 / 공개일 2023-10-13. 이번 좁은 카탈로그 제목·TMDB 매핑 조회에 일치 레코드 없음 | 고정 TV 식별/카탈로그 부재 조건 충족 |
| 대도시의 사랑법 영화 | TMDB MOVIE 1154154 / 공개일 2024-10-01. **카탈로그 Content 352와 같은 매체·제목·공개일 및 TMDB ID로 매핑돼 있음** | 외부 영화 사전 조건 실패 |
| 대도시의 사랑법 TV | TMDB TV 236956 / 공개일 2024-10-21. 제품의 상위 2후보 대조 범위에 영화와 함께 존재 | TMDB 동명 후보 확인. 제품 채팅에서의 외부 선택 흐름 성공을 뜻하지 않음 |
| 채팅 스키마 | chat_messages.external_references = VARCHAR(2000), NULL 허용. 필요한 방/메시지 열과 관련 InnoDB 테이블 확인 | 이번 읽기 전용 스키마 검사 READY |
| 실제 계정/방·실행 JVM·원문·예산 | 개인 계정/대화 읽기, 계정/방 생성, 앱 재시작, OTT/흥행/관람평 검색, 요금·잔여예산 인증을 하지 않음 | 미확인 유지 |

공개 식별 링크: [TV 261145](https://www.themoviedb.org/tv/261145), [영화 1154154](https://www.themoviedb.org/movie/1154154), [동명 TV 236956](https://www.themoviedb.org/tv/236956). 수집 당시 API 결과와 로컬 보고서를 기준으로 하며 실제 재생/흥행/관람평을 확인한 링크가 아니다.

제품은 카탈로그 조회를 우선하므로 B1~B5는 외부 영화 경로가 될 수 없다. D1도 카탈로그의 영화 1개를 먼저 찾으므로 TMDB 영화/TV 2후보 선택을 검증하는 질문으로 쓸 수 없다. 두 TMDB 후보가 존재한다는 조건과 실제 제품이 그 경로로 진입한다는 조건을 구분한다. B/D 사례는 NOT_RUN으로 남기며 카탈로그의 작품을 지우거나 기존 기대 결과를 실제 외부 통과로 바꾸지 않는다.

TMDB 요청은 **실제 6 GET / 준비 상한 6 소진 / 재시도 0**이다. 서비스 MySQL은 **읽기 전용 배치 2회**(고정 공개 제목/채팅 스키마·엔진, 확인된 공개 TMDB ID의 기존 매핑)를 실행했다. SELECT마다 시간/행 수를 제한하고 READ ONLY transaction 후 ROLLBACK했다. 사용자 계정·개인 대화·반응 원문을 읽거나 DB DDL/DML을 실행하지 않았다. **OpenAI 요청 0, 신규 유료 예약 0, 실행 중 앱 재시작 0**이다. TMDB 토큰/DB 연결 정보는 기존 서버 설정을 내부적으로만 사용했으며 출력·산출물에 넣지 않았다.

## 구현한 준비 장치

- `external_integration_readiness.py`: 기본 실행은 외부 접근 없이 DISABLED. `--prepare`로 이번 새 7파일과 이전 prepared-v2 해시를 불변 고정한다. 기존 준비 v1/v2와 과거 유료/실패 산출물을 덮어쓰거나 다시 고정하지 않는다. 변경 시 source drift로 차단한다.
- `--inspect-local`: 고정 제목 4개 별칭과 필요한 열/테이블 엔진만 읽는다. `--inspect-bindings`: 실제 확인한 매체·TMDB 정수 ID만 숫자 범위/매체 allowlist로 검증해 기존 매핑을 읽는다. optional 매핑 테이블이 없으면 그 사실을 구분하고 추정해서 만들지 않는다.
- `ExternalIdentityReadinessCheck`: 일반 *Test 실행 대상이 아닌 명시적 수동 검사. 고정 2제목에 제품 `TmdbCatalogTool.findTitle`/`TmdbTitleQuery`를 사용하고 원격 최대 6회/상위 후보 2개·턴당 3회·기존 마감을 유지한다. Spring/서비스 DB/OpenAI 없이 실행하고 카탈로그 매핑 저장소가 호출되지 않는지도 확인한다. 첫 원격 오류 뒤 다음 제목으로 계속 진행하지 않는다.
- 단계별 launcher/run lock과 보고서는 1회 생성이며 연결 오류·지연도 실행 흔적을 소비한다. 자동 재시도나 같은 보고서 덮어쓰기는 없다. 사전 점검은 작업본에서만 허용한다. Eclipse는 검사/스크립트 소스를 받되 실제 점검을 중복 발송하지 않는다.
- PowerShell wrapper는 TMDB 점검 때만 기존 사용자/프로세스 토큰을 비공개 전달하고 원래 환경·폴더를 복구한다. 토큰이 인자/로그로 나가지 않는지 합성 토큰으로 검사했다. 처음 wrapper 검사는 자식 PowerShell 실행 정책 때문에 실패해 해당 검사 프로세스에만 `-ExecutionPolicy Bypass`를 적용했다. 시스템 실행 정책은 변경하지 않았다.

## 승인 진입점과 전역 예약

`external_integration_gate.py`는 별도 유료 실행 파일을 만들거나 키를 읽지 않는다. 기본은 DISABLED다. 승인 진입점은 다음 순서를 강제한다.

1. 실제 working checkout인지 검사. Eclipse/다른 checkout은 승인 파일 읽기 전에 거부한다.
2. 소스/이전 증거 해시와 실제 사전 점검 보고서 확인. PUBLIC_PREFLIGHT_READY가 아니면 키 읽기/잠금/예약 전에 차단한다. **이번 실제 실행 결과 PUBLIC_PREFLIGHT_BLOCKED_NO_KEY_READ를 확인했다.** 승인 파일을 생성하지 않았으며 실제 전역 실행 잠금도 만들지 않았다.
3. 이후 사용자가 명시적으로 유료 실행을 요청한 경우에만, 그 요청으로 별도로 준비될 승인 증거의 정확한 필드·scope·소스/준비 보고서 해시·30분 이하 만료·현재 $5 한도 안의 확인 지출+미확정 예약+$1.50 할당을 검사한다. 약 $0.9 과거 보고를 현재 잔액으로 대체하지 않는다. 실제 요금/계정/실행 산출물/원문 준비도 미확인이면 거부한다.
4. 실제 SDK/MySQL 드라이버가 별도 소스로 구현·핀에 포함돼야 다음 단계로 갈 수 있다. 현재는 해당 드라이버가 없어 모든 사전 조건을 만족시켜도 LIVE_DRIVER_NOT_CONNECTED_NO_KEY_READ다. 이 단계가 유료 통합 실행기 전체를 완성했다고 보고하지 않는다.

재사용할 `CanonicalLease`는 향후 승인 진입점에서 **working checkout의 고정 target/external-integration-authorized-v1 한 곳**만 쓰도록 연결했다. 실행 ID나 결과 폴더 인자로 새 잠금을 열 수 없다. 두 프로세스가 같은 위치를 동시에 claim하면 1개만 성공하며 marker는 실패 후에도 남는다. 이 동시성 검사는 임시 합성 폴더에서 수행했다. 아직 실제 승인 실행 소유권을 소비하지 않았다.

요청마다 내부 permit을 예약하고 fsync → DISPATCHED fsync → callback → 사용량 검증 순서를 따른다. 재사용/다른 소유자 permit·예상 밖 요청·16회/분류11·웹5/예약$1.50 초과·분당6·15분 초과·800 공유 출력·사용량 누락·incomplete·복수 과금은 중단한다. timeout/오류는 원격 결과 UNKNOWN으로 남기고 예약을 반환하지 않는다. 웹 응답 후 출처 검토 없이 다음 턴으로 넘어가지 않으며 Codex 검토를 독립 사람 판정으로 바꾸지 않는다. 임의 callback을 CLI로 받지 않고 실제 드라이버의 소스 위치·핀 포함을 요구한다.

이 장치의 검사에서 사용한 $1.37은 임시 합성 예약이며 실제 제공자 예약/청구가 아니다. 실제 SDK의 요청 종류·공개 필드·요청 크기 검사는 이전 Java guard가 담당한다. 새 전역 ledger와 실제 SDK/TMDB/공식 페이지 한도를 하나의 승인 드라이버에 연결하는 일은 아직 남아 있다. 내부 예약 한도를 제공자 청구의 절대 상한으로 주장하지 않는다.

## 명령과 증거

아래 실제 읽기 전용 점검은 이번에 각각 한 번 실행했고 잠금이 남아 있다. 같은 명령을 다시 실행하지 않는다.

```powershell
python scripts/external_integration_readiness.py --prepare
python scripts/external_integration_readiness.py --inspect-local
powershell -NoProfile -ExecutionPolicy Bypass -File scripts/check_external_integration_readiness.ps1 -InspectTmdb
python scripts/external_integration_readiness.py --inspect-bindings
python scripts/external_integration_readiness.py --summary
```

점검 증거는 `target/external-integration-readiness-20261201/`의 `source-v1.json`, `{local,tmdb,bindings}-v1/report.json`, `readiness-v1.json`이다. TMDB 원문은 공개 식별 필드만 저장했다. 검사·동기화·이전 자료 보존 요약은 `target/external-readiness-work-20261201/final-verification.json`과 AI_PROGRESS 최신 항목에 기록한다.

검사 명령:

```powershell
python -m unittest discover -s scripts -p 'test_external_integration*.py'
.\mvnw.cmd -o -q '-Dtest=ExternalIdentityReadinessTest,ExternalIntegrationGuardTest,ExternalIntegrationOfflineTest' test
```

Java는 공개 식별 helper 2개와 이전 모의 통합/가드 12개이며 실제 자연어 모델/원문 품질 인증이 아니다. Python은 새 readiness/gate 26개와 이전 준비 8개다. source/copy의 결과와 선택 동기화 수는 AI_PROGRESS에 남긴다. 제품 main·설정·키는 수정하지 않았다. Eclipse에서 새 검사 파일 확인에는 F5를 사용하며 이 단계 때문에 백엔드를 재시작할 필요는 없다.

## 다음 단일 작업

**고정 시나리오 v2를 검토한다.** 등록 영화 352를 내부 경로 대조군으로 남길지, 별도 고정 외부 영화를 새 읽기 전용 한도에서 선정할지 정하고 질문/기대 경로/예산·원문 대조 기준을 다시 고정한다. 기존 실패/잠금/작품·실제 6 GET 기록은 보존한다. 이번 세션에서 대체 작품 선정·추가 TMDB 조회·새 유료 실행·서비스 DB 쓰기는 시작하지 않았다.
