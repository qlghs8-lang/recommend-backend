# V9 고정 읽기 어댑터 연결 코드

기존 collector의 추상 경계를 실제 사용 가능한 HTTP/mysql/JWT 코드에 연결했다. 이번 실행은 합성 설정과 가짜 connection/process만 사용한다. 운영 collect 기본값은 false이며 CLI는 인자와 관계없이 비활성이다. 기존 frozen 모듈/판정/한도/과거 증거는 수정하지 않는다.

## 연결과 비밀 경계

- `collect(..., provider, port, enabled=False)`는 기존 준비/승인/claim과 새 source/dependency 인덱스를 사용한다. 기본값에서 provider/설정/I/O를 접근하지 않는다. 실제 활성 호출은 하지 않았다.
- provider는 명시적으로 전달된 메모리 설정 공급자다. 자동 환경/registry/설정 파일 탐색은 없다. 어댑터 생성은 I/O를 하지 않고, collector의 단일 슬롯·첫 SQL receipt와 원래 claim/proof 검사를 거친 뒤 최초 DB 호출 안에서 provider를 한 번 호출한다. provider가 이미 비밀을 읽었는지는 호출자가 관리해야 한다.
- 허용 설정은 SPRING_DATASOURCE_URL/USERNAME/PASSWORD, APP_TMDB_READACCESSTOKEN, JWT_SECRET, 전용 OWNER/OTHER 이메일·비밀번호 9개뿐이다. OpenAI 키/알 수 없는 설정/빈 값/CRLF/NUL/짧은 JWT secret/중복 이메일을 거부한다. 실제 값은 조회하지 않는다. 실패·마지막 요청·finally에서 어댑터의 참조/토큰을 지운다. Python 문자열의 물리적 메모리 zeroization 보장은 아니다.
- 순서와 타입은 기존 collector와 같은 DB→TMDB4→DB→인증5, 총11개다. 순서/경로/타입 오류와 첫 실패는 인스턴스를 소비하고 후속 요청을 거부한다. 내부 재시도/리다이렉트/프록시/추가 요청은 없다.
- mysql은 기존 고정 설치 경로의 mysql.exe, 127.0.0.1:3306/myproject, 고정 READ ONLY SQL만 실행한다. 사용자명은 기존 방식의 argv, 비밀번호는 MYSQL_PWD이며 OS 기본5개 외 다른 부모 설정은 자식 환경에 상속하지 않는다. stdout/stderr는 각각150000 bytes로 제한하며 stderr 내용은 버린다. SQL은 stdin으로 보내고 60초 제한, 실패/초과 시 kill/close한다. 설정 파일/덤프/임시 비밀 파일은 만들지 않는다.
- TMDB는 api.themoviedb.org:443, 기존 고정4개 경로, GET/4초다. 토큰은 이 호스트의 Authorization에만 들어간다. JSON content type/status200/strict JSON/150000 bytes를 검사한다.
- 인증은 호출자가 별도로 검증하고 소유한 검사 앱의 127.0.0.1:port에만 GET401→OWNER login200→GET404→OTHER login200→GET404를 보낸다. 포트는 정확한 int/1..65535다. 앱 부팅, MySQL/JPA read-only/DDL 방지 설정, 해당 포트가 전용 검사 앱인지 확인하는 bootstrap은 이번 기능에 포함되지 않는다. 평소 서비스에 연결하지 않았다.
- 기존 UserController/LoginResponse/JwtUtil 코드에서 확인한 token/email/nickname와 HS256 uid/ver/sub/iat/exp를 사용한다. 서명은 constant-time 비교, uid16/17·subject·정확한 int·0 이상 version·발급/만료·최대1시간·알고리즘/base64를 검사한다. 인증 GET 직전에도 재검증한다. 로그인/JWT/계정 원문은 collector에 반환하지 않고 고정 status/signature bool만 반환한다. 실제 JWT/계정/서비스 성공은 미검증이다.
- HTTP는 socket timeout과 단계별 남은 시간/최종 경과 시간을 검사하고 연결을 닫는다. DB는 제한된 병렬 pipe drain과 deadline/정리로 동작한다. 실제 DNS/TLS/프로세스 강제 종료 지연·적대적 시스템·전원 장애 시 시간 보장은 미검증이다.

## 회귀와 검증 범위

새 회귀는 가짜 socket/process와 합성 HS256 토큰으로 목적지/메서드/SQL/순서/횟수, 자식 환경/argv 분리, 비밀 projection 비노출, stdout/stderr cap, 종료 코드/timeout/예외/redirect/content type/본문 cap, 연결 종료, JWT 변조/다른 사용자/잘못된 타입/만료/미래/과도한 수명, 기본 비활성/실제 I/O fixture fallback 차단을 검사한다. 기존 collector/readiness 연결 단위 검사는 authority.verify만 mock한다.

중복 검증 시간을 줄이기 위해 새 어댑터 회귀는 양쪽에서 실행하고, 원래 proof를 대체하지 않은 전체 준비→승인→claim→새 어댑터/collector→review 검사는 작업본에서 한 번 실행한다. Eclipse 전체 체인을 다시 실행했다고 주장하지 않는다. 양쪽 바이트/기존 인덱스/백업/증거는 별도 최종 대조한다. 원래 proof6초/정책/모델/출력/예산/재시도 판정은 변경하지 않는다.

실제 설정/비밀/API/TMDB/원문/서비스DB/계정/청구 조회, 운영 승인/claim/예약/유료 실행0. 과거 확인$0.95/미정산$0.89/청구UNKNOWN, currentSpendVerified=false·추가 사용/전체 반영UNVERIFIED·humanReview=PENDING 유지. 새 실제 실행 계획은 없다.

다음 단일 기능은 메모리 설정 공급자와 전용 read-only loopback 검사 앱 bootstrap 연결 코드 및 가짜 설정/H2 검증이다. 실제 비밀 조회/서비스DB/외부 연결/사전 읽기/유료 실행은 제외한다.
