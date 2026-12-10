# Native 시간 출처와 검색 활성화·회수 호환 검증

2026-11-27 KST. 품질 고도화 3단계의 단일 기능 기록이다. **호환 경로 구현과 격리 MySQL 검증을 완료했다. 서비스 DB의 시간·검색 상태는 변경하지 않았다.**

## 문제와 변경

기존 `metadata_search_activation.current()`는 이전 공개 스냅샷의 NULL 시간을 고정한다. 검증된 native 시간 20개를 채운 뒤에도 이 스냅샷과 달라져 검색 활성화·회수를 차단한다. 기존 컴파일러/입력/릴리스 해시를 바꾸면 저장된 검토 이력의 근거가 달라지므로, 별도 `scripts/metadata_search_runtime_compat.py`를 추가했다.

- 기존 시간 NULL 상태(`PENDING`)와 정확한 native 출처 20개가 모두 일치하는 상태(`ALREADY_APPLIED`)만 허용한다. 출처가 없는 채움·부분 19개·값/JSON 숫자 타입 변조·약화된 스키마는 거부한다. 유효한 빈 native 테이블도 PENDING으로 취급한다.
- 기존 시간 기준으로 정규화하는 것은 원래 스냅샷 검증에만 사용한다. 검색 계획에는 실제 시간·전체 출처·시각을 고정한다. 준비 후 정상 시간 적용이 발생해도 이전 검색 계획은 폐기하고 새 계획을 만들어야 한다.
- 기존 v1 검색 이벤트 형식·연결 이력·키워드26/공식·원제55의 81관계 resource를 그대로 사용한다. 검색자료의 시간 항목은 0이다. CODEX 선언은 인증된 운영자나 독립적인 사람 검토가 아니다.
- 서비스 DB용 CLI는 읽기 전용 `prepare`만 제공한다. 실행 API `apply_owned()`는 정확한 `OwnedScratch` 타입과 새 UUID 소유 스키마를 조회 전에 확인한다. 기존 검색 스키마가 필요하며 영구 DDL·시간/출처 쓰기는 없다. 격리 실행은 검색 이벤트만 추가한다.

## 고정·실행·복구 경계

대상 DB 식별자, 기존 코드/새 모듈, 원래 입력6개, resource, 실제 전체 상태, 출처 packet, 새 이벤트와 SQL을 해시로 고정한다. 기존 공유 advisory lock과 제한을 유지한다. 공개 작품/매핑·원문6테이블·검토3테이블·검색이력·기존21출처·native 출처를 첫 consistent read 전에 잠그고, 스키마와 전체 자료를 다시 검사한 후 이벤트를 추가한다. JSON은 같은 MySQL 서버의 직렬화를 HEX 비교하여 숫자 INTEGER/DOUBLE 및 문자열 바이트 차이를 보존한다.

실행 전 좁은 범위의 상태 백업/읽기 검증과 STARTED 영수증을 남긴다. ACK 유실이나 사후검증 실패는 불확실 상태로 기록하고 자동 재시도하지 않는다. 동일 계획의 명시적 재실행은 이벤트·시각을 바꾸지 않는 0행이며, 이후 이력이 생긴 오래된 계획은 거부한다. 이 백업은 전체 DB 백업이 아니다. 검색 이벤트는 최대100개, 관련 기존 bounded SQL/시간 제한도 유지한다.

## 실제 실행한 검사

| 위치 | 오프라인 | 소유 임시 MySQL | 합계 |
|---|---:|---:|---:|
| 작업본 | 신규12 + 기존시간11 + 기존검색5 = 28 | 신규5 | 33 PASS |
| Eclipse 실행본 | 동일28 | 핵심3 | 31 PASS |

오프라인 명령은 `python -X utf8 -m unittest test_metadata_search_runtime_compat test_metadata_runtime_dry_run test_metadata_search_activation -v`이며 `PYTHONPATH=scripts`로 실행했다. MySQL은 `METADATA_STAGE_MYSQL_TEST=true`로 `test_metadata_search_runtime_compat_mysql`을 실행했다. Eclipse는 아래 첫3개만 선택 실행했으며 나머지2개까지 재실행했다고 집계하지 않는다.

1. 고정20개/총41시간 상태에서 회수→활성화→회수, 재실행0, 오래된 계획 차단. 기존21+native20 출처와 시각·원문1,048·검토1,537·공개자료 보존, `view_count=77` 보존.
2. 이벤트 삽입 롤백, ACK 유실·사후검증 실패 영수증과 명시적 재실행0.
3. NULL/native 부재 상태 회수 시 native 테이블 미생성, 시간 적용 전 계획 거부와 적용 후 새 계획 허용.
4. 계획 SQL/입력/상태/코드 변조와 부분 출처 거부, 출처 복원 후 CHECK 제거 거부.
5. 사전검증 직후 native 출처 숫자 타입·공개 장르·기존 출처 시각·검색 이벤트 시각 변경을 SQL 내부에서 차단, 이벤트 추가0.

작업본 전체5개 통과 후 4번에 CHECK 제거 검사를 추가해 해당1개를 다시 통과했다. 반복은 합계에 더하지 않았다. 초기 오프라인1건은 테스트 fixture가 공유 후보 객체를 바꾼 오류였다. 깊은 복사로 고쳤으며 제품 검증을 완화하지 않았다. 같은 JSON 숫자 값의 타입 변경은 MySQL이 갱신을 생략할 수 있어 임시 fixture에서 중간 소수를 거쳐 실제 DOUBLE 저장을 확인했다.

증거는 양쪽 `target/metadata-search-runtime-compat-20261127`의 `source-offline-final.log`, `source-mysql.log`, `source-native-schema.log` 및 Eclipse `eclipse-offline.log`, `eclipse-mysql.log`에 있다. 각 임시 스키마는 소유한 UUID만 삭제하고 부재를 확인했다. 최종 집계·보존 확인은 작업본 `verification.json`에 기록했다.

## 읽기 전용 실제 계획과 서비스 상태

양쪽에서 같은 선언 시각으로 독립 생성한 `live-plan`의 11파일이 바이트 일치했다. 계획 SHA는 `029ce676fc7d086b10adc3b21663df0d3d3e4fa470f98f095513082e3507bea7`이다. `enabled=0`은 준비한 회수 이벤트이며 **실제 실행하지 않았다**. 모드는 `DRY_RUN_NO_APPLICATION_APPLY`, 현재 상태는 PENDING이다. 원래 runtime 계획 `0a66f65827409876a30be22acaa9852f16612daf40c5f44f3fad6fa10605ebce`와 검토 계획 `19ceccd10f74029f18dbfd9afad7da1bc8eb8c058fe5d7292d145030595ff10e`도 재구성 검증을 통과했다.

최종 읽기 비교에서 실제 서비스 DB는 작품/매핑 각468, 시간21/미등록447, 원문1,048/검토1,537, 검색 이벤트1행/enabled1, native 출처 테이블 부재를 유지했다. 실제 공개정보·매핑·원문·검토·이벤트·기존 시간 출처와 시각·스키마가 준비 시점과 일치한다. 서비스 DB 쓰기/새 TMDB·LLM 호출은 0이다.

읽기 전용 계획 재생 명령 형식:

```powershell
python -X utf8 scripts/metadata_search_runtime_compat.py prepare --action disable --reason "검토 가능한 회수 계획" --output target/NEW_UNIQUE_DIRECTORY
```

이 명령은 검색 상태를 바꾸지 않는다. 현재 도구에는 서비스 DB 적용 명령이 없다.

## 동기화와 남은 범위

신규 Python3개·이 보고서·기존 진행/로드맵/품질 계획3개, 총7파일을 Eclipse 실행본에 선택 동기화하고 해시를 확인했다. 기존 문서3개 원본은 실행본 `target/metadata-search-runtime-compat-sync-20261127/before/docs`에 백업했다. 대상 사전 inventory의 나머지 파일과 로컬 설정은 보존했다. **Eclipse F5만 필요**하며 이번 Python/문서 변경 때문에 백엔드나 IDE를 재시작할 필요는 없다. 앱을 재시작하지 않았고, 이전 Java 변경이 실행 중 앱에 로드됐는지는 별도 미확인이다.

자동 승인 검토는 최초 제안의 서비스 DB 쓰기 API가 이번 읽기 전용·격리 검증 범위를 넘는다는 이유로 거부했다. 해당 패치는 적용되지 않았으며, 실행을 새 소유 임시 DB로 제한한 대안을 구현·검증했다. 서비스 적용 API/CLI는 추가하지 않았다.

이번 결과는 관리 도구의 기술 검증이다. Java/React/HTTP/브라우저/실제 모델 응답, 외부 시간 사실 대조나 추천 품질 개선을 검증한 것은 아니다. 기존 사람0/2·의미UNJUDGED·별도검증24턴 미열람/미실행·과거 오류3/36·승인총$3/누적예약$1.1838605/실청구UNKNOWN과 Phase7 후속 범위를 유지한다.

**다음 단일 기능:** native 시간20개와 호환 검색 관리의 서비스 DB 적용 경로 구현·검증 및 새 고정 계획에 따른 통제된 시간20개 반영. 현재 dry-run 계획을 서비스 적용 승인/영수증으로 재사용하지 않는다. 새 요청에서 현재 상태·백업·사후검증·명시적 재실행 요건을 확인하고 진행한다. 추천정책·평가정답·작품 추가는 별도다.
