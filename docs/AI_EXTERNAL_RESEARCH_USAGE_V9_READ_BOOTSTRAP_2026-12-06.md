# V9 메모리 설정 공급자와 전용 읽기 검사 앱

이번 범위는 기존 사전 읽기 collector/adapter에 **지연 설정 공급과 소유한 검사 앱의 부팅·종료**를 연결하는 코드다. 공개 API 기본값과 CLI는 비활성이다. 실제 설정/비밀/서비스DB/TMDB/OpenAI/청구 조회·운영 발급/claim/예약/유료 실행은 하지 않는다. 합성 값·가짜 DB/TMDB·임시 H2/loopback으로 검증한다.

## 연결 계약

- caller는 명시적인 `lookup(name)`을 제공한다. 자동 Windows registry/환경/설정 파일 탐색은 추가하지 않는다. 기존9개 설정 이름만 읽고 기존 adapter의 설정 검증을 재사용한다. 사용자가 비밀을 채팅에 붙이거나 이번에 설정할 필요가 없다.
- 첫 DB callback은 원래 collector의 claim/proof·단일 소비 슬롯·SQL receipt 이후 실행된다. 새 bootstrap 슬롯을 배타 생성하고 원래 claim을 다시 검증한 뒤 lookup9개를 한 번 읽는다. 값은 메모리와 Java stdin만 통과한다. 실패/부분/기존 슬롯은 재개하지 않는다.
- Java 실행은 고정 main/classpath와 기존 pinned classpath manifest를 사용한다. 새 클래스는 별도 classes-v3에 컴파일한다. 비밀/토큰은 argv/파일/부모 환경에 넣지 않는다. 자식 환경은 OS기본5개뿐이며 stderr는 버리고 stdout은 최대4096 bytes의 공개 READY 한 줄만 수용한다. 시작 제한120초·STOP 정상 종료10초 후 kill 정리를 적용한다.
- READY는 owner/claim SHA/nonce SHA/mode/계정16·17/readOnly/port를 정확한 타입과 schema로 비교한다. 가짜 앱/포트의 자동 대체는 없다. 준비된 앱은 종료까지 이 호출이 소유한다. 준비 후와 앱 종료 후 원래 claim 검증을 반복한다.
- Java는 기존 RecommendApplication/UserController/UserService/SecurityConfig/JwtFilter/JwtUtil/UserRepository를 사용한다. systemEnvironment/systemProperties를 제거한 Spring environment, 존재하지 않는 고정 classpath config 위치, stdin의 메모리 datasource/JWT 값만 사용한다. 기본 application.properties나 사용자 실행 설정을 로드하지 않는다.
- 127.0.0.1 임시 포트, AI/web/TMDB=false, phone=memory, SQL init=never, JPA DDL=none, 고정 dialect/자동 JDBC metadata 추론=false, Hikari readOnly=true다. 운영 URL은 기존 고정 localhost:3306/myproject만 허용한다. synthetic mode만 새 메모리 H2를 만들고 합성 계정16/17 및 빈 방 테이블을 seed한다. H2 seed는 실제 DB 작업이 아니다.
- JDBC datasource/connection/statement/resultset/metadata를 감싸 SELECT 경계를 검사하고 DDL/DML/batch/call/unwrap/쓰기 resultset/readOnly 해제를 거부한다. 만료도 각 JDBC 호출에서 확인한다. servlet REQUEST filter는 POST /login과 GET /api/chat/rooms/0/messages만 통과시키고 다른 경로·query를403으로 막는다. 오류 dispatch의 기존401/404 처리는 유지한다.
- 원래 읽기 순서/SQL2/TMDB4/인증5·JWT 검증·readiness 판정은 그대로다. bootstrap audit는 C.FRESH 밖의 별도 directory에 공개 attempt/ready/closed/stopped만 저장한다. 실패나 종료 실패는 Handoff 성공을 반환하지 않으며 기존 claim의 STOP도 시도한다. 설정 참조·토큰은 종료 시 지우지만 문자열 물리 zeroization, 적대적 namespace, 실제 DNS/TLS/kill 지연/전원 장애 보장은 아니다.

## 검증과 실패 이력

Python 회귀는 가짜 lookup/app/process/socket으로 지연 읽기·allowlist·권위/부분 슬롯/설정/준비 변조/만료/종료 실패·비밀 비노출·stdin/공개 READY·원래 collector 연결을 검사한다. 이 연결 단위 authority.verify는 mock이다.

Java5회귀는 임시 H2에서 기존 로그인/JWT 경로, 계정16/17, 401/200/404, 차단된 변경 경로와 JDBC 우회/쓰기 차단을 실제 실행한다. 별도 Python→Java component6검사는 합성 설정으로 stdin/READY/STOP·제품 로그인/JWT HTTP5회를 연결한다. component 검사의 command authority는 고정 합성 명령으로 대체하며 claim proof 검사는 별도다.

작업본의 최종 전체 검사는 원래 authority/command를 대체하지 않고 독립 가짜 준비→승인→claim→bootstrap→실제 H2 검사 앱→collector/review를 연결한다. DB/TMDB는 가짜이며 실제 서비스/원문/비밀은 사용하지 않는다. Eclipse는 동일 새 소스·클래스/인덱스 해시와 Python/Java 회귀로 확인한다. Eclipse 전체 체인을 반복했다고 주장하지 않는다. 정확한 실행 결과는 AI_PROGRESS와 이 작업 target 결과를 따른다.

초기 개발의 Java lambda 컴파일 오류·dialect 자동 추론 실패·sandbox loopback 제한, Python fixture parent/classpath list/type-filter 문제, component의 Windows Popen audit 문자열/argv 차이는 실패 기록을 보존하고 수정했다. 첫 component 실패 결과의 loopbackHttp=5는 예정 상수였고 프로세스 시작이 audit에서 차단되어 실제0회였다. v2부터 실제 관측 횟수를 기록한다. 원래 frozen 판정/6초 proof/정책은 완화하지 않았다.

확인 과거$0.95/미정산$0.89/실제 청구UNKNOWN, currentSpendVerified=false·추가 사용/전체 반영UNVERIFIED·humanReview=PENDING을 유지한다. 실제 운영 사전 읽기/서비스 인증 성공은 미검증이다.

이 범위를 마치면 중단한다. 다음 새 세션의 단일 기능은 **읽기 완료 Handoff와 명시적인 facts를 묶는 기본 비활성 유료 단계 검토 경계**다. 합성 입력으로만 검증하며 실제 가격/청구/비밀 조회, 새 실제 실행 계획·승인/claim/예약·유료 발송은 포함하지 않는다.
