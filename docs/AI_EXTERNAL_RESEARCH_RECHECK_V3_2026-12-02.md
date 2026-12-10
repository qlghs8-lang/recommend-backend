# V3 새 순서·서버 참조·승계 가드 오프라인 구현

2026-12-02 KST. `EXTERNAL_RESEARCH_RECHECK_V3`, 기본 비활성.
`liveActivationImplemented=false / paidExecutionApproved=false / liveReady=false`.

## 구현 범위

[검토 계획](AI_EXTERNAL_RESEARCH_RECHECK_PLAN_2026-12-02.md)의 A1,A3,A4,A2,A5,B1,B3,B2,B4,C1,D1 순서를 새 모듈에서 고정한다. 원래 질문·제품·frozen fixture/가드/오프라인 모듈은 변경하지 않는다. 새 Java 드라이버는 loopback SDK/HTTP/JWT와 독립 H2만 연결하며 유료 모드와 비밀 설정 조회를 거부한다.

V3 분류 가드는 응답 바이트를 보정하지 않는다. 참조 DETAIL은 ANY/null 필드·정수 turn1, position0/1을 요구한다. A2는 명시한 첫 번째(position1)만 허용한다. 저장 뒤 DB와 소유자 API 재조회를 대조하고, 후속 요청 직전 JDBC로 다시 읽은 소유자·방·직전 assistant ID/순번·단일 작품 식별이 앞서 저장한 서버 메타데이터와 일치해야 한다. 모델 출력/사용자 본문은 이 증명의 출처가 아니다. 복수·누락·다른 작품/매체·다른 소유자/방·오래된 슬롯·bool·RATIONALE을 거부한다. 이 메타데이터 채널은 비공개 bridge credential을 가진 테스트 드라이버 전용이다.

새 Lease는 기존 fsync 예약/permit·15분·6요청/분·출력800·분류11/웹5·$1.50 한도를 유지하고 별도 scope를 기록한다. V3 dispatch는 타임아웃 또는 동시 중단 뒤 늦은 응답에 대해 사용량/추가 중단 이벤트도 쓰지 않는다. 사용량 기록 후 분류 실패의 고정 필드/타입/enum 진단만 남긴다. UNVERIFIABLE 출처는 이후 진행을 차단한다.

승계 잠금의 배타적 파일 생성·fsync·재사용 거부는 격리된 임시 폴더에서 검사한다. 한 프로세스만 성공하며 부분 쓰기 실패도 소비된 잠금으로 남는다. V3 승인은 새 scope/계획/소스/준비/부모13파일 해시와 $0.29 미정산 예약을 묶어야 한다. 과거 승인이나 새 폴더만으로 새 실행 권한을 만들지 않는다.

## 활성화 경계와 남은 작업

실제 진입 옵션 `--live`/`--approved-entry`는 파일·키 조회나 claim 전에 차단한다. `claim_successor`도 canonical 체크·V3 준비/승인 검증 뒤 **LIVE_ACTIVATION_NOT_IMPLEMENTED**에서 멈춘다. `_claim`은 잠금 primitive이며 유료 전송에 연결되지 않았다. 따라서 이번 준비를 실제 실행 가능 상태로 해석하지 않는다. canonical 레지스트리/새 paid 폴더는 생성하지 않는다.

다음 단일 기능은 최신 읽기 증거/계정·요금·청구 확인 프로토콜 및 유료 드라이버를 새 승계 가드에 연결하는 별도 기본 비활성 활성화 준비다. 현재 구현에 계정별 fresh readiness 증명·실제 transport/Java 유료 런처·실행 직전 재검사 연결은 없다. 그 결과까지 검토 가능해진 뒤 신규 1회 유료 승인을 요청한다. 과거 1회 승인을 재사용하지 않는다.

## 검사와 재현

새 Python 단위검사: 순서/질문·소유권/단일참조·동시 프로세스·부분잠금 실패·승인 재사용/예산/만료·예약 fsync/타임아웃·출처 중단. 새 Java 통합검사: position1/position0 각각 새 순서11턴·16 합성 SDK·4방22메시지·비소유자404/무인증401, A3 잘못된 turn 부정 사례.

양쪽 최종 검사 범위는 Python86(신규22+기존64), Java12(신규3+목적별9)다. 정상 경로 각각11턴/16합성요청/$1.37, 새 순서의 A3 부정은 A1 뒤 즉시 중단해1턴/2합성요청/$0.04다. 이전 순서의 부정2턴/4요청/$0.29와 구분한다. 이 수치는 합성 원장이고 실제 청구가 아니다.

`python -B -m unittest discover -s scripts -p test_external_research_recheck_v3.py`

`mvnw.cmd -o -q -Dtest=ExternalResearchRecheckV3Test,ResearchClassifierInstructionsTest test`

`python -B scripts/external_research_recheck_v3.py --prepare` 및 `--check`는 각각 복사본의 부모 prepared-v2·소스/컴파일·계획/가드/테스트/문서·paid13 해시를 묶는다. 준비는 불변이고 drift 시 자동 repin하지 않는다. AI_PROGRESS는 가변 기록이므로 핀에서 제외한다.

실행 결과·선택 동기화/기존 파일 백업·무관 Java/로컬설정 보존 증거는 `target/external-research-recheck-v3-work-20261202`에 기록한다. 실제 OpenAI/TMDB/서비스DB 호출·키 조회·새 유료 예약은 0이다. 실청구 UNKNOWN/$0.29 미정산 유지. Eclipse F5만 필요하며 백엔드는 꺼 두어도 된다.
