# 새 V9 준비물 → Java 제품 경로 오프라인 인수

목적은 실제 독립 생성기/배타 저장기가 만든 준비 bytes와 Handoff를 기존 Grant/Session/
Java SDK/HTTP/JWT/H2 제품 경로에 연결하여 검증하는 것이다. 실제 운영 경로는 추가하지 않는다.

새 attach_fixture는 기본 비활성·marked UUID fixture 전용이다. 기존 저장기 review의 원래
full-fresh proof를 호출한 뒤 배타 attachment 슬롯을 소비한다. 고정된 기존 가짜 읽기/승인/
claim 입력만 xb/fsync로 복사한다. template의 준비물은 의미만 비교하고 복사하지 않는다.
독립 생성기가 발급한 원래 bytes/전달 SHA/receipt/marker/attempt는 그대로 보존한다.
부분 실패/중복은 삭제·복구·재개하지 않으며 오류는 고정 단계 코드만 노출한다.
template과 destination을 재읽어 내용 변화를 거부한다. 복사한 가짜 기록의 의미와 실행 권한
판정은 기존 Grant/Session의 원래 schema/시간/예산/부모/fresh 권위가 수행한다.

새 worker는 처음에 생성/저장/검토를 수행하고 SHA만 부모 프로세스에 전달한다. 부모가 기존
test fixture factory로 가짜 기록을 구성한 뒤 worker가 고정 입력만 연결한다. template의 JSON
직렬화 차이는 template 자체의 특성이며 발급 bytes를 재직렬화/보정하지 않는다.
제품 실행은 기존 driver/Java bytecode/메모리 provider와 H2만 사용한다.

정상16발송/16수신/11턴/22메시지·소유권, incomplete 첫1발송/수신0/턴0/저장0 및 원래
STATUS/544 진단 순서, 입력 변조 시 발송0/저장0, 준비·receipt·claim 보존과 재진입 차단을
검사한다. 원래 full-fresh proof를 대체하거나 캐시하지 않으며 6초/턴20초/WEB5초/전체900초,
SDK6/60초·재시도0·예산/모델/출력 정책을 유지한다. fixture scheduling은 기존 worker만
사용하고 원래 Windows 우선순위 복구를 확인한다. 실패 fixture와 로그는 별도로 보존한다.

실제 준비 봉인/사전 읽기/승인/claim 발급/예약/유료 실행 및 OpenAI/TMDB/원문/서비스DB/
계정/비밀/청구 조회는 없다. 과거 확인0.95/미정산0.89/청구UNKNOWN·currentSpendVerified=false·
추가 사용/전체 반영UNVERIFIED·humanReview=PENDING을 유지한다. 전체 Maven·운영 Java 분기·
전원 장애/적대적 파일 namespace/cold·부하 보장은 검증 범위 밖이다.
실제로 실행한 검사와 결과는 최신 AI_PROGRESS 및 새 target metadata에서 구분한다.
