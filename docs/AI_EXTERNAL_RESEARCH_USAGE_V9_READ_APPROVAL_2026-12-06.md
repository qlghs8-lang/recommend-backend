# V9 사전 읽기 승인 발급 코드 — 기본 비활성

미래 issue/review와 동일 코어의 fixture API를 추가한다. CLI는 모든 인자에 비활성이며
실제 운영 issue/review 활성 호출·실제 승인 발급·읽기·claim·외부 연결은 이번 범위 밖이다.
이 코드는 새로운 사용자 승인이나 준비물만으로 생기는 자동 승인을 제공하지 않는다.

호출자는 별도로 전달받은 E.Handoff와 명시적 intent bytes를 제공해야 한다. intent는 정확히
scope/explicitReadOnly/준비SHA/준비receiptSHA/approvedAt/expiresAt/읽기 한도4·2·5만 허용한다.
시간을 자동 생성하거나 explicitReadOnly=false/falsy를 true로 바꾸지 않는다. frozen READ_KEYS와
validate_approval을 그대로 사용하며 정확한 true·timezone·최대30분·고정 범위를 검증한다.
실제 API는 현재 UTC 시각만 쓰고 시계 override 인자를 받지 않는다. fixture만 결정적 시계를 쓴다.

기존 승인 schema에는 준비SHA 필드가 없으므로 승인 bytes 형식은 그대로 둔다. 별도 attempt/
receipt가 준비SHA/준비receiptSHA/승인SHA/index digest/owner/mode/intentSHA를 결합한다.
원본 intent는 저장하지 않는다. 운영 경로/cwd는 기존 issuer의 canonical 정책을 상속하며
Eclipse 운영 발급을 거부한다. marked UUID fixture는 별도 mode로만 허용한다.

고정 새 발급 directory를 atomic mkdir로 소비하고 시도/승인/receipt를 xb·flush/fsync·file
identity/내용 재읽기로 저장한다. 실패/부분/중복은 덮어쓰기·삭제·재개하지 않는다. 기존
준비 bytes/receipt는 바꾸지 않는다. 원래 준비 proof/실제186 부모/fresh index 권위를 유지하고
양쪽 새 코드 coverage를 요구한다. proof 뒤 및 마지막 재읽기 뒤 만료/입력 변화를 재검사한다.
review도 원래 proof 뒤 전체 파일과 유효기간을 다시 검사하며 실행 권한을 반환하지 않는다.

준비물 발급/승인 발급 코드가 있어도 실제 사전 읽기 claim·collector·paid approval·paid claim·
예약·launch·비밀 loader는 없다. 정상 반환은 READ_ONLY_APPROVAL_REVIEW_ONLY/liveReady=false/
operationallyApproved=false다. 실패는 고정 단계 코드만 공개하며 임의 키/값·예외 메시지를 출력하지 않는다.
새 승인 여부를 사용자에게 묻거나 과거 소비 승인을 재사용하지 않는다.

검증은 새 UUID 가짜 기록과 최소 OS 환경 child에서 수행한다. 단위 authority mock과 원래
full-fresh 검증을 구분한다. 모델/출력/6초 proof·20초/WEB5초·예산/재시도/frozen/제품 변경0.
실제 API/TMDB/원문/서비스DB/계정/비밀/청구 조회0. 과거0.95/미정산0.89/청구UNKNOWN·
currentSpendVerified=false·추가 사용/전체 반영UNVERIFIED·humanReview=PENDING 유지.
운영 파일시스템·directory fsync/전원 장애/적대적 namespace·cold/부하와 전체 Maven/Java는 미검증이다.
실행한 명령·결과·미검증 항목은 최신 AI_PROGRESS 및 별도 target metadata에 기록한다.
