# 기본 비활성 V9 사전 읽기 collector 연결 코드

이번 범위는 새 준비/승인/claim Handoff를 받는 읽기 순서와 안전한 공개 결과 저장이다. 실제 설정 탐색, 비밀 로더, TMDB/DB/loopback 클라이언트, 프로세스 launcher는 추가하거나 호출하지 않는다. 기존 frozen 파일/판정/한도/실제 증거는 변경하지 않는다.

## 계약

- 운영 collect/review와 fixture collect/review는 `enabled is True` 전에는 입력/파일/어댑터를 읽지 않는다. CLI는 인자에 관계없이 비활성이다. 운영 경로는 working checkout/cwd만, fixture는 현재 checkout의 marker 있는 UUID 경로만 허용한다. 운영 활성 호출은 이번 검증에서 하지 않는다.
- 연결 경계는 주입된 `database(fixed_sql) -> bytes`, `tmdb(fixed_path, 4) -> bytes`, `account(sequence, fixed_method, fixed_path) -> bytes`이다. 어댑터는 스스로 인증·실제 전송·timeout을 구현해야 하는 별도 의존성이며 이번에는 가짜 구현만 사용한다. 이 모듈이 어댑터 내부의 네트워크/SQL 동작을 격리하거나 실제 JWT를 검증한다는 뜻이 아니다.
- 최초 기존 claim review 후 별도 collector directory를 atomic mkdir로 소비한다. attempt에는 owner/mode와 준비/승인/claim 및 receipt SHA만 저장한다. 기존 출력이나 부분 슬롯은 채택하지 않는다. 디렉터리 소비 뒤 실패는 고정 STOP 기록을 시도하며, STOP 쓰기 실패에도 슬롯은 소비된 상태로 남는다. 삭제·복구·재개·재시도는 없다.
- 고정 DB 초기 읽기 → TMDB GET 4회 → 고정 DB 최종 읽기 → 인증 HTTP 5회다. 각각의 receipt를 호출 전에 배타 저장한다. 매 호출 전후 원래 K claim review 전체를 호출해 기존 부모/3940 proof와 새 인덱스, SHA, 만료, owner, mode를 다시 검사한다. 임의 호출/추가 호출/응답 보정은 없다.
- 응답은 최대150000 bytes와 기존 strict JSON depth/node 제한을 먼저 적용한다. SQL NDJSON은 최대66줄, 알려진 스키마 필드/컬럼/타입 및 고정 공개 작품/매핑만 허용한 뒤 기존 순수 local parser로 판정한다. 추가 작품/알 수 없는 스키마는 좁은 공개 projection 경계에서 거부한다. 초기/최종 facts는 같아야 한다.
- TMDB는 기존 search 조건과 public_identity 판정을 유지하고 고정 작품 정보만 저장한다. 임의 key/value, raw body, 로그인 본문, token/email/password, 예외 메시지를 저장하지 않는다. 수집 시각은 collector 시계에서 생성하는 관측 metadata이며 응답을 수정하는 처리가 아니다.
- 인증 경계는 각 요청의 고정 status와 `jwtSignatureVerified` bool만 받는다. 어댑터가 JWT를 내부 검증하고 비밀을 반환하지 않아야 한다. 실제 JWT/계정/서비스 인증은 미검증이다.
- 원래 `S.validate_readiness`가 생성된 결과/receipt/시간 순서/원본 승인 복사/claim/고정 계정을 판정한다. 별도 receipt는 모든 collector 출력과 인덱스 digest를 묶는다. Handoff와 반복 review는 수집 결과 검토용이며 `liveReady=false`, `paidExecutionApproved=false`, `operationallyApproved=false`다. 운영 승인이나 유료 claim을 생성하지 않는다.
- 양쪽 collector tree는 최대48 entries/깊이3, 정확한 파일/디렉터리 집합을 검사한다. symlink/reparse/비정규 파일과 임의 빈 디렉터리도 거부한다. xb/fsync/identity/readback은 기존 방식이며 directory fsync, 전원 장애, 적대적 namespace 경쟁 전체 보장은 아니다.

## 검증 구분

새 단위 회귀는 원래 authority.verify만 mock하고 원래 parser/readiness는 실제 호출한다. 기본/잘못된 bool, claim SHA/owner/mode, 중복/동시 단일 승자, 모든11개 호출 경계의 실패·무재시도, proof/콜백 뒤 만료, 승인 복사 변조, malformed/falsy/duplicate/bounds, 변경된 DB facts, 인증 status/signature/추가 비밀 필드, canary 비노출, readiness 실패, 결과 변조/빈 디렉터리/STOP을 검사한다.

별도 최소 OS 환경 child는 원래 authority/proof를 대체하지 않고 독립 가짜 준비→승인→claim→collector→review를 실행한다. fake adapter만 사용하며 socket/registry/subprocess 접근은 audit로 금지한다. Windows fixture 우선순위만 기존 helper로 올렸다 복구한다. 양쪽 결과·명령·측정치는 AI_PROGRESS와 이 작업 target 결과에 기록한다. 성공한 합성 검사는 실제 서비스 성공 보장이 아니다.

실제 provider/TMDB/공개 페이지/DB/계정/비밀/청구 조회, 실제 준비/승인/claim/예약/유료 실행은 0이다. 과거 확인 $0.95, 미정산 $0.89, 실제 청구 UNKNOWN 및 UNVERIFIED/PENDING 상태를 유지한다. 새 실제 실행 계획은 없다.

다음 단일 기능은 이 읽기 경계의 실제 어댑터 연결 코드를 별도로 구현하고 가짜 I/O로 검증하는 것이다. 실제 비밀 조회·연결·읽기 실행은 포함하지 않는다.
