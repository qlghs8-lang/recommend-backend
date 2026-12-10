# V9 운영 준비물 발급 코드 — 기본 비활성, 실제 발급 미실행

미래 운영 API issue/review와 같은 코어를 쓰는 issue_fixture/review_fixture를 별도 모듈로
추가한다. 모두 정확한 enabled=True를 요구한다. CLI는 어떤 인자에도 비활성이며 실제 발급을
활성 호출하지 않는다. 승인/읽기/claim 발급·예약/launch/비밀 loader/네트워크 기능이 없다.

운영 쓰기는 작업 checkout/cwd의 고정 canonical 경로만 허용한다. Eclipse 및 foreign cwd를
거부한다. 고정 준비 directory를 원자적 mkdir로 소비한 뒤 시도 기록/준비물/receipt만 xb로
쓴다. 기존 directory·부분 실패는 삭제/복구/덮어쓰기/재개하지 않는다. 새 V9 registry/paid/
readiness/승인과 v5가 이미 있으면 발급을 거부한다. 기존 소비 v1/v2/v3/v4/v6는 변경하지 않는다.
향후 운영 호출의 실행 허가는 이 문서가 제공하지 않는다.

marker가 있는 UUID fixture는 별도 경로 정책으로만 허용한다. mode와 marker SHA를 시도
기록에 결합하고 mode/owner/시도SHA/index digest/준비SHA를 receipt에 결합한다. Handoff는
immutable 두 SHA와 정확한 synthetic bool이다. 실제/가짜 receipt를 서로 바꾸어 읽지 않는다.
준비 payload는 기존 독립 생성기의 원래 bytes이며 PREPARED_NOT_APPROVED/liveReady=false/
paidExecutionApproved=false다. 수용·거부 판정 권위와 schema는 frozen을 그대로 사용한다.

원래 full-fresh 준비/실제186 부모/index 검증을 매회 수행하고 새 코드/검사/문서의 양쪽
coverage를 요구한다. writer는 flush/fsync와 file identity/내용 재읽기, review는 전달 SHA와
정확한 schema/전체 fresh proof 후 전체 재읽기를 수행한다. 원문/임의 키·값/예외 메시지를
출력하지 않으며 실패는 고정 단계 코드다. file fsync가 directory fsync나 전원 장애·적대적
namespace 경쟁까지 보장하지는 않는다. 운영 파일시스템·실제 전원 차단은 미검증이다.

회귀는 가짜 UUID에서만 파일을 발급한다. 실제 모드의 필드/경로 정책은 순수 함수 검사로
확인하고 활성 운영 함수는 호출하지 않는다. 단위 authority mock과 원래 증거를 대체하지
않는 full-fresh 검사를 구분한다. 기존 제품/Java/준비/frozen 파일·모델/출력/시간/예산/재시도는
바꾸지 않는다. 전체 Java 인수는 직전 작업의 결과이며 이번 writer 검사로 대체하지 않는다.

실제 준비 봉인/승인/읽기/claim 발급·연결/유료 실행과 OpenAI/TMDB/원문/서비스DB/계정/
비밀/청구 조회는 없다. 과거 확인0.95/미정산0.89/청구UNKNOWN·currentSpendVerified=false·
추가 사용/전체 반영UNVERIFIED·humanReview=PENDING을 유지한다.
실행 명령·결과·미검증 항목은 최신 AI_PROGRESS와 별도 target metadata에 기록한다.
