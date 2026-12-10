# v2 읽기전용 사전점검 갱신 도구 준비

2026-12-01 KST. **PREPARED_NOT_APPROVED / liveReady=false.** [실행 전 검토](AI_EXTERNAL_INTEGRATION_V2_EXECUTION_REVIEW_2026-12-01.md)의 다음 단계인 갱신 실행기를 구현하고 합성 자료로 검사한다. 이번 실제 OpenAI/TMDB/서비스 DB 접근·키 조회·신규 유료 예약·앱 재시작은 0이다. 제품 main/프런트/설정과 기존 원본 관측·소스 핀·유료 잠금은 변경하지 않는다.

## 고정 범위와 준비/승인 구분

새 Python/PS/Java/검사/이 문서6소스를 별도 `target/external-integration-v2-refresh-preparation-20261201/prepared-v1.json`에 고정한다. 기존 driver8소스/226class와 이전 사전점검 source manifest의 부모 해시도 확인한다. --prepare/--check는 실제 갱신 폴더를 만들거나 조회를 승인하지 않는다. 변경된 소스를 자동 repin하지 않는다.

기본 명령은 DISABLED, --live는 거부한다. 별도 명시적 읽기전용 범위 검토 뒤 --approve-readonly를 실행해야만 driver가 이미 허용하는 `target/external-integration-v2-preflight-refresh-20261201/source-v1.json`에 `V2_READ_ONLY_REFRESH_V1`/readOnlyScopeApproved=true/GET6/DB2/OpenAI0/쓰기0 계약을 한 번 기록한다. 이 승인 단계 자체에는 키 조회/DB/TMDB 호출이 없다. **이번 세션에는 이 승인을 실행하지 않는다.** 새 source-v1/실제 관측/paid 승인/paid lease를 만들지 않는다.

초기 DB → 공개 TMDB 식별 → 최종 DB → 종합의 순서를 지킨다. 실제 단계는 작업본에 한정하고 Eclipse 실행본은 오프라인 검사만 가능하다. 같은 기존 paid lease가 이미 있으면 읽기전용 단계도 차단한다. 단계별 CREATE_NEW 잠금과 fsync receipt를 보존하고 실패/timeout/만료 시 재시도·폴더 교체·자동 갱신·기존 잠금 삭제를 하지 않는다.

## 실제 실행 때 적용할 한도

| 대상 | 허용 범위 | 한도 |
| --- | --- | --- |
| DB | 기존 고정 READ ONLY SQL 그대로: 공개 Content352/MOVIE1154154 매핑·TV261145 부재·필요 스키마, 초기/최종 사실 대조 | 최대2배치, 각1회; DDL/DML0; 사적 사용자/대화 행 조회0 |
| TMDB | 고정 `amazing digital circus` 검색1회, 실제 상위2후보 상세만, 영화1154154 대조군 상세 | 예상3~4 GET, 절대최대6; 같은 경로 반복0 |
| 공개 식별 | TV261145/2023-10-13/원제·현지제목, 영화1154154/2024-10-01/현지제목 | 잘못된 ID/연도/유형·동명 다중매치/가용성 실패 시 중단 |
| 원격 전달 | 기존 TmdbHttpClient의 고정 HTTPS 호스트·ko-KR·목록/credits 경로, TLS·무proxy/redirect/retry·응답512KiB·기존4초 및 턴예산 | Java 수동검사만; Python 자식120초 마감 |
| 증거 | 초기·원격·최종 원문3해시, 매 GET 전 내구성 시도파일, 타임스탬프/식별·사실 대조 | 관측30분 신선도·시간순서 필수 |
| 제외 | OpenAI/공식OTT/원문브라우징/테스트계정 생성/채팅쓰기/자료보정 | 모두0 |

Java 수동 *Check는 명시적 property와 Python 준비/읽기전용 승인·초기상태 재검사를 먼저 통과한 뒤에만 TMDB 토큰을 내부 사용한다. PS wrapper도 같은 사전조건을 키조회 전에 검사하고 토큰·위치를 finally에서 복원한다. 임의 검색/ID·상위2 밖의 상세·반복 조회를 전송 전에 차단한다. 공유6회 counter의 receipt 작성이 실패하면 네트워크로 넘어가지 않는다.

Python은 기존 SQL/공개 식별 검사 함수를 재사용한다. 원격 JSON의 정확한 필드/카운터/원제·출처 URL·수집시각과 시도파일의 개수/순서/중복을 검사한다. 종합 READY는 기존 유료 driver.validate_readiness로 다시 검증한다. READY 결과도 paidExecutionApproved/liveReady=false이며 별도 유료 요청을 대신하지 않는다. 일치하지 않는 최종 DB 사실은 BLOCKED_PRECONDITION이다.

갱신을 나중에 실행하면 통합 검증 흐름의 TMDB 상한은 이전 실제6+4+새갱신최대6+향후제품최대33=**49 GET 제안**이다. 기존45와 차이는 별도 범위 검토 대상이며 이번에 한도를 올려 조회하지 않았다. 남은 횟수를 다른 작품/검색에 배정하지 않는다. 사용자 확인 누적 지출$0.94/잔여$4.06, 향후$1.50할당후$2.56 기준은 보존한다. 실제 유료발송 전에는 이 기준 이후 변동만 재확인한다.

## 이번 실행 가능한 비조회 명령

```powershell
python -B scripts/external_integration_v2_refresh.py
python -B scripts/external_integration_v2_refresh.py --prepare
python -B scripts/external_integration_v2_refresh.py --check
python -B -m unittest discover -s scripts -p 'test_external_integration*.py'
.\mvnw.cmd -o -q '-Dtest=ExternalIdentityV2RefreshTest,ExternalIdentityV2PreflightTest,ExternalIntegrationV2DriverTest,ExternalIntegrationV2GuardTest,ExternalIntegrationV2OfflineTest,ExternalIntegrationGuardTest,ExternalIntegrationOfflineTest,ExternalIdentityReadinessTest' test
```

이번 오프라인 검사는 합성 DB/remote 보고서·임시폴더/가짜 자식프로세스와 기존 로컬 SDK/HTTP/H2를 사용한다. 실제 승인 폴더·서비스 DB·공개 TMDB에 접근하지 않는다. 검사 명령/결과와 Eclipse 선택 동기화·원본 백업·해시 보존은 AI_PROGRESS 최신 항목 및 `target/external-v2-refresh-work-20261201/final-verification.json`에 기록한다. 일반 *Test는 수동 *Check를 실행하지 않는다.

향후 범위 검토 뒤 실제 읽기전용1회가 요청되면 --approve-readonly, wrapper의 -InspectLocal/-InspectTmdb/-InspectFinal/-Summary를 각각 한 번 사용한다. 준비만으로 이 단계를 자동 연쇄 실행하지 않는다. 모든 나머지 유료조건과 원문 검토 환경이 준비되기 전에 신선도만 반복 갱신하지 않는다. 키/비밀번호는 채팅/인자/보고서에 넣지 않는다.

Eclipse에는 새6파일과 진행 기록을 선택 동기화하고 관련 검사를 실행한다. F5로 확인하며 이 테스트 도구 때문에 기존 백엔드 재시작은 필요 없다. 다음 단일 작업은 갱신49GET 범위 검토와 실제 읽기전용 사전점검1회이며, 유료 OpenAI 발송은 별도 요청과 실행조건 충족 후 진행한다. 일반 추천의 빈 후보 원인은 별도 미완료 진단으로 유지한다.
