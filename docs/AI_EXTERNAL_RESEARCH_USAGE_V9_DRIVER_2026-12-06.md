# V9 Java driver / launcher 연결 코드

범위는 이미 연결된 exact V9 Grant/Lease/Session을 별도 Java driver에 연결하는 코드와 합성 회귀다. CLI는 인자와 무관하게 비활성이며 실제 connect/준비/승인/claim/설정 조회 기능을 제공하지 않는다. 운영 실행 승인이 아니다.

- Python launcher는 고정 Java property/class/classpath만 사용한다. 기존 실행물 권위에 새 소스와 양쪽 새 bytecode 그룹이 포함돼야 한다. 배타 `java-launch.lock`은 프로세스 시작 전 소비하며 실패·부분 파일을 재개/수정하지 않는다.
- Java는 stdin의 제한된 loopback URI/임시 인증값/출력 경로/V9 binding만 받는다. 기존 V8 승인·registry·Python subprocess gate는 호출하지 않는다. 시작 1회 handshake, 설정/앱 시작 전 full fresh gate, 기존 Session의 매 SDK 권위를 사용한다. frozen wire/usage/예외/예약 순서를 바꾸지 않는다.
- 미래 운영 호출자는 기존 연결 Session과 메모리의 정확한 Java 설정 5개(JWT/전용 두 계정 이메일·비밀번호)를 제공해야 한다. 이 모듈은 설정을 조회하지 않는다. provider 비밀은 Java 환경/argv에 전달하지 않으며 임시 인증값도 stdin만 사용한다. JVM 옵션 등 임의 환경은 상속하지 않는다. stdout/stderr/원문 예외는 폐기한다.
- 별도 Java test/main은 기존 V8 제품 검사와 같은 HTTP/JWT/history/ownership/catalog 검증을 V9 bridge 타입으로 옮겼다. frozen 원본은 그대로다. 합성 모드는 새 표시 fixture·가짜 계정·H2/create-drop·메모리 provider만 사용한다. 미래 운영 분기의 고정 로컬 MySQL/DDL none/계정16·17·설정 사용은 이번에 실행하지 않는다.
- 실패 시 child 종료·서버 정리·Grant terminal, 성공은 제품 11턴/16회 완료 후 원래 `finish_run()`으로만 종료한다. 계약 거부 뒤 후속 발송/저장은 없다. humanReview=PENDING/actualBilling=UNKNOWN이다.

검증 결과와 실행 명령은 이 세션의 `docs/AI_PROGRESS.md` 및 새 `target/external-research-usage-v9-driver-20261206`에 기록한다. 이 디렉터리의 인덱스는 오프라인 무결성 자료이며 기존 실제 준비/증거를 재봉인하지 않는다. 실제 provider/서비스DB/키 조회·읽기/유료 claim·예약·실행은 모두 제외한다. 과거 확인0.95/미정산0.89/실제 청구UNKNOWN을 유지한다.
