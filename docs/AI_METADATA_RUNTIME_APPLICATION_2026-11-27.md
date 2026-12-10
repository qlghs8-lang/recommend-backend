# Native 시간20개 서비스 적용과 검색 관리 경로

2026-11-27 KST. **검증된 영화11개 전체 시간·TV9개 대표 회당 시간의 서비스 반영20건과 Eclipse 재실행0건을 완료했다.** 시간 등록은21→41개, 미등록447→427개다. 검색은 기존 활성 상태를 유지한다.

## 변경과 적용 경계

`scripts/apply_metadata_runtime_release.py`를 추가했다. 기존 `metadata_runtime_dry_run.py`, `metadata_search_runtime_compat.py` 및 원래 컴파일러/원문/검토/릴리스/resource/평가정답은 수정하지 않았다. 새 도구는 매번 현재 상태를 읽어 검증 계획을 생성하고, 별도 서비스 적용 계획으로 대상/코드/검증 계획/실행 SQL을 고정한다. 예전 dry-run 계획을 서비스 `apply`에 직접 넣으면 거부한다.

- `runtime`: 현재 NULL인 고정20개만 채우고 각각 원문·검토·릴리스에 연결한 출처를 같은 트랜잭션에 저장한다. 기존21출처를 변경하지 않는다. 새 시간 출처의 `evidence.policy`는 기존 검증된 native 출처 정책을 유지한다.
- `search`: 정확한 native20개 적용 전후 상태에서 기존 v1 검색 이벤트의 활성화·회수·명시적 재실행을 지원한다. 시간이나 출처를 변경하지 않는다. 기존 검색 스키마가 필요하다.
- 어댑터는 정확한 `LocalCatalog`(고정 localhost:3306/myproject) 또는 새 UUID 소유 임시DB만 허용한다. 파일 해시 검증과 DB명 바인딩을 쿼리 전에, 전체 서버 식별자/현재 상태를 쓰기 전에 확인한다.
- 실제 시간·출처·시각을 고정하며, 원래 NULL 스냅샷 비교에만 검증된20개를 정규화한다. JSON 숫자 타입도 canonical 해시와 같은 MySQL 서버 직렬화의 HEX 비교로 구분한다. 서비스 경로의 runtime SQL은 원래 dry-run SQL의 비교를 이 방식으로 강화한다.
- 기존 공유 advisory lock과 관련 전체 데이터 잠금을 사용한다. 모든 데이터 잠금은 첫 consistent read보다 앞선다. 잠금/조회/행수/SQL 크기 제한을 유지한다. 영구 SQL은 runtime의 새 출처 테이블 생성·NULL20개 UPDATE·출처20개 INSERT이며, 검색 이벤트는 별도 search 작업에서만 추가한다.

실행 전 전체 검증 상태를 `before.json`에 저장하고 읽어 해시를 확인한다. 대상13테이블 스키마/공개8열/매핑/원문/검토/검색/기존·native 출처를 포함하는 **좁은 백업**이며 전체 DB 백업은 아니다. 공개13필드(포스터·평점·조회수 등 포함)도 별도 전후 읽기로 확인한다. STARTED/ACK/사후검증 영수증을 남기며 자동 재시도하지 않는다. ACK 유실·사후검증 실패는 `FAILED_OR_UNACKNOWLEDGED`로 기록하고 정확한 상태 확인 후 명시적으로 재실행한다. 재실행0은 출처 시각까지 동일해야 한다.

MySQL의 native 테이블 DDL은 데이터 트랜잭션 밖이다. DML 실패 시 빈 테이블이 남을 수 있으며 호환 스키마의 빈 테이블만 동일 계획으로 재실행할 수 있다. 부분출처·다른 값·스키마 약화·대상/공개정보/검토/검색 이력 변경은 자동 수리하거나 채택하지 않는다. 검색 이력이 바뀌면 runtime의 원래 계획도 폐기하고 새 계획을 준비해야 한다.

## 실행 명령 형식

```powershell
python -X utf8 scripts/apply_metadata_runtime_release.py prepare --operation runtime --output target/NEW_RUNTIME_PLAN
python -X utf8 scripts/apply_metadata_runtime_release.py apply --plan target/NEW_RUNTIME_PLAN/plan.json --plan-sha256 EXACT_SHA --output target/NEW_ATTEMPT
```

runtime 새 계획은 원래 NULL 기준에서만 준비한다. 적용 후에는 기록된 계획으로 명시적 재실행0을 확인할 수 있다. 실제로 작성된 `application.sql`과 계획을 검토하고, 해시·대상·출처가 일치할 때만 실행한다. 기존 dry-run CLI는 계속 서비스 쓰기를 거부한다.

```powershell
python -X utf8 scripts/apply_metadata_runtime_release.py prepare --operation search --action disable --reason "회수 사유" --output target/NEW_SEARCH_PLAN
python -X utf8 scripts/apply_metadata_runtime_release.py apply --plan target/NEW_SEARCH_PLAN/plan.json --plan-sha256 EXACT_SHA --output target/NEW_SEARCH_ATTEMPT
```

검색 활성화는 새 현재 상태에서 `--action enable` 계획을 준비한다. 동일 상태 중복 계획은 거부한다. 위 명령 형식은 사용법이며 이 문서의 실제 검색 상태 변경 여부는 실행 결과를 따른다. 회수는 시간20개를 되돌리는 명령이 아니다.

## 실행한 검사

| 위치 | 오프라인 | 소유 임시 MySQL | 합계 |
|---|---:|---:|---:|
| 작업본 | 신규7 + 기존호환12 + 기존시간11 + 기존검색5 = 35 | 신규5 | 40 PASS |
| Eclipse 실행본 | 동일35 | 핵심2 | 37 PASS |

오프라인은 `PYTHONPATH=scripts`로 `python -X utf8 -m unittest test_apply_metadata_runtime_release test_metadata_search_runtime_compat test_metadata_runtime_dry_run test_metadata_search_activation -v`를 실행했다. 신규 MySQL은 `METADATA_STAGE_MYSQL_TEST=true`로 `test_apply_metadata_runtime_release_mysql`을 실행했다. 최초4개 실행 후 추가한 숫자타입/사후검증1개를 집중 실행했으며, 고유5개로 집계한다. 신규 오프라인 첫7개 확인 실행은 중복 합계에 넣지 않았다. Eclipse는 같은 모듈의 적용·검색 수명주기와 runtime 롤백/ACK유실2개만 선택 실행했다. 이번 검사 실패는 없었다.

- 신규 오프라인7개: 새 서비스/원래 검증 계획 분리·재구성, 정확한20출처의 v1 검색 이벤트, SQL/입력/상태/코드 변조, 어댑터/대상 바인딩, 숫자타입·시각 보존, 전체 잠금/HEX SQL·재실행 무쓰기, CLI 출력·오류 가림/기존 산출물 보존.
- 소유 MySQL5개: runtime20 적용→재실행0→검색회수/재실행0→재활성화; DML롤백/빈DDL/ACK유실·명시적 재실행0; 준비 후 검색변경과 SQL직전 공개정보 경쟁 차단; 검색 ACK유실/재실행0/오래된 이력 거부; 같은 숫자의 출처JSON INTEGER→DOUBLE 변조 차단과 runtime 사후검증 실패/실제 커밋 후 명시적 재실행0.
- 모든 쓰기 검사는 새 UUID 소유 스키마만 사용했다. JSON 같은값의 타입 갱신이 생략되지 않도록 중간 소수를 거쳐 DOUBLE 저장을 실제 확인했고, 주입 변조는 테스트 소유 DB에서만 복구했다.

증거는 `target/metadata-runtime-application-20261127/{source-offline,source-mysql,source-numeric-postcheck}.log` 및 Eclipse의 `{eclipse-offline,eclipse-mysql}.log`다. 원래 runtime 계획0a66/검토 계획19ce 재구성 검사도 기존 회귀에 포함돼 통과했다. Java/React 변경이 없어 Maven/프런트 빌드는 반복하지 않았으며 실제 HTTP/브라우저/모델 검사를 실행하지 않았다.

## 실제 서비스 실행 결과

양쪽에서 독립 생성한 `live-plan`의13파일이 바이트 일치했다. 새 서비스 계획 SHA는 `f3f8f1f9263e012d18e7074ec5884a30617aa569714df310c64050bf20c5fa76`이다. 현재 상태가 이전 세션과 같아 내부 검증 계획은 원래 dry-run의 `0a66f65827409876a30be22acaa9852f16612daf40c5f44f3fad6fa10605ebce`와 같은 해시로 재생됐다. 새 서비스 권한/정책과 강화 SQL은 별도 계획으로 고정됐으며 기존 dry-run 계획을 직접 실행한 것이 아니다.

1. 실행 직전 DB가 PENDING/native 테이블 부재·검색event1/enabled1인지 읽기 검토했다. 공개13필드468행도 `application-public-before.json`에 별도 저장했다. 고정 SQL은8,030,314바이트, 시간UPDATE20/출처INSERT20/검색이벤트INSERT0/기존시간출처DML0이다.
2. 작업본 `application/result.json`: `RUNTIMES_APPLIED`, `updated=20`, `native_proofs=20`, `postcheck=MATCH`, `application_db_writes=true`. native 출처의 공통 반영시각은 `2026-11-27T08:04:54.648404Z`다.
3. Eclipse `eclipse-replay/result.json`: `REPLAY_UNCHANGED`, `updated=0`, `inserted=0`, `native_proofs=20`, `postcheck=MATCH`, `application_db_writes=false`. 양쪽 사후 전체 상태 파일이 바이트 일치하며 새 출처 시각도 그대로다.
4. 실제 반영 후 양쪽 `post-application-search-plan`을 같은 선언시각으로 독립 생성했다.13파일이 일치하고 SHA는 `511babb01373db5f0959c6453140489d4b7260aa58bda2774192dd737804b3bb`다. 이것은 읽기 전용 회수 계획이며 **실행하지 않았다**. 이후 검색 관리에는 새 서비스 도구의 `--operation search` 경로를 사용한다. 원래 고정 검색 CLI의 이전 시간 기준 검증은 변경하지 않았다.
5. 최종 독립 읽기 비교에서 작품/매핑468, 시간41/미등록427, native20/기존출처21, 원문1,048/검토1,537, 검색event1/enabled1을 확인했다. 공개13필드에서 대상20시간 외의 제목·줄거리·장르·출시일·포스터/배경·평점/평가수·조회수 등은 보존했다. 원문/검토/매핑/기존출처/검색과 기존 관련13테이블 스키마·시각도 보존했다. 새 native 테이블만 추가됐다.

`docs/sql/catalog_metadata_runtime_enrichments_v1.sql`의 UNAPPLIED 표시는 원래 dry-run 보관본의 이력이다. 현재 실행 근거는 이 세션의 새 서비스 계획·`application/execution.sql`·영수증·사후 상태다. 이력/평가정답/검토 근거를 현재 결과에 맞춰 고치지 않았다.

## 동기화·한계와 다음 단일 기능

신규 도구/검사3개와 이 보고서/진행/로드맵/품질계획4개, 총7파일을 Eclipse에 선택 동기화하고 해시를 확인했다. 기존 문서3개는 실행본 `target/metadata-runtime-application-sync-20261127/before/docs`에 백업했다. 사전 inventory의 나머지401파일과 로컬 설정을 보존했다. 양쪽 runtime계획13+사후 읽기전용 검색계획13파일 일치, 소유 임시 스키마 잔여0을 최종 `verification.json`에 기록했다.

이번 변경은 Python 도구와 DB 자료이므로 **Eclipse F5만 필요**하며 새 Java/React 코드는 없다. 백엔드/IDE/실행 앱을 재시작하지 않았다. 이전 Java 변경이 실행 중 앱에 로드됐는지, 실제 HTTP/브라우저·모델 응답에서 새 시간을 사용하는지는 미검증이다. 새 TMDB/LLM 호출은0이다. 이번 서비스 적용 요청은 이전 세션의 읽기 전용·격리 제한과 구분되는 새 요청이며, 이번 작업에서 자동 승인 검토 거부는 없었다.

이는 제한된28작품 배치의 기술적 메타데이터 보강 완료다. 작품 수468을 유지했으며 다른 작품 추가/전체 소재 커버리지/독립 의미 검토나 추천 품질 향상은 입증하지 않았다. 원문 미승인/비활성·검토후보 비활성·CODEX선언과 기존 사람0/2·의미UNJUDGED·별도검증24턴 미열람/미실행·과거오류3/36·승인총$3/누적예약$1.1838605/실청구UNKNOWN을 유지한다.

**다음 단일 기능:** 품질 고도화4단계의 첫 작업인 기존 검색 후보 확보·추천 순위 경로 조사와 범용 개선안/오프라인 비교 기준 수립. 개발용 자료와 코드만 먼저 살피고, 별도 검증 질문·평가정답을 읽거나 변경하지 않는다. 실제 모델 비교/유료 호출은 이번에 시작하지 않았다. 원래 Phase7와 실제 환경 종합 수용은 여전히 후속이다.

## 실제 반영 목록

영화는 전체 분량, TV는 대표 회당 값이며 회차마다 다를 수 있다. 모든 대상 필드는 반영 직전 NULL이었다. 외부 사실을 새로 조회한 결과가 아니라 고정 원문/검토 출처를 반영한 것이다.

| ID | 작품 | 범위 | NULL → 분 |
|---:|---|---|---:|
| 59 | 곡성 | 영화 전체 | 156 |
| 76 | 신 고질라 | 영화 전체 | 120 |
| 117 | 마스크 | 영화 전체 | 101 |
| 136 | 사자 | 영화 전체 | 129 |
| 156 | 헬로우 고스트 | 영화 전체 | 111 |
| 177 | 더 배트맨 | 영화 전체 | 176 |
| 188 | 86 에이티식스 | TV 대표 회당 | 24 |
| 190 | 극장판 체인소 맨:  레제편 | 영화 전체 | 100 |
| 199 | 스파이더맨 | 영화 전체 | 121 |
| 205 | 머나먼 정글 | TV 대표 회당 | 60 |
| 257 | 데이비드 애튼버러: 고릴라 이야기 | 영화 전체 | 78 |
| 258 | 케빈은 열두살 | TV 대표 회당 | 24 |
| 268 | 온슬로트 | 영화 전체 | 92 |
| 309 | 킹 오브 더 힐 | TV 대표 회당 | 22 |
| 322 | 굿보이 | TV 대표 회당 | 69 |
| 332 | 블루 플래닛 II | TV 대표 회당 | 60 |
| 359 | 드라이브 - 계약 관계 | 영화 전체 | 103 |
| 410 | 뚱이쇼 | TV 대표 회당 | 11 |
| 428 | 서른이지만 열일곱입니다 | TV 대표 회당 | 30 |
| 456 | 비스타즈 | TV 대표 회당 | 23 |
