# V9 독립 준비물 생성기 — 코드와 오프라인 검증만

`external_research_usage_v9_preparation.generate(parents_raw, authority, enabled=False)`는
정확한 `True`일 때만 제한된 공개 부모 JSON bytes를 받아 V9 준비물 bytes를 메모리로 반환한다.
CLI는 인자와 무관하게 비활성이며 저장 경로·writer·승인·읽기·claim·실행 API가 없다.
canonical 실제 준비 봉인이나 새 실행 계획을 만들지 않는다.

이전 준비물을 복사/보정하지 않고 독립 V9 schema를 구성한다. scope/경로/limits/과거 증거
SHA는 기존 계약의 고정 값이며 `PREPARED_NOT_APPROVED`, `liveReady=false`,
`paidExecutionApproved=false`를 유지한다. 부모는 정확히 v1/v2/v3/v4/v6이다.
이는 비용 확인이나 새로운 승인이 아니다. 과거 확인 $0.95 / 미정산 $0.89 /
실제 청구 UNKNOWN과 currentSpendVerified=false, 추가 사용/전체 반영 UNVERIFIED,
humanReview=PENDING을 유지한다.

입력은 기존 bounded JSON decoder와 `validate_prepared`로 검증한다. 공급된 exact
EvidenceAuthority의 index/digest를 분리 복사하고 새 생성기/테스트/이 문서의 양쪽 hash
coverage를 요구한다. 원래 EvidenceAuthority.verify를 매번 호출하여 frozen 준비 proof,
canonical 실제186 부모 증거, 부모 identity, fresh 새 index/bytecode 및 두 checkout 실행물
hash를 검증한다. hash cache·proof 대체·deadline/clock/판정/모델/예산 변경은 없다.
원래 proof가 거부하면 생성도 거부한다. 반복 생성은 동일 입력에서 결정적이며 승인이나
소비가 아니므로 잠금을 만들지 않는다. 향후 파일 발급기의 배타 쓰기/재개 금지는 별도 기능이다.

실패는 고정 단계 코드만 노출하고 입력 값/키·예외 메시지·URL·검색어·비밀을 출력하지
않는다. 정상 bytes에는 계약이 허용한 필드만 들어간다. 반환 bytes의 SHA는 검토용 identity이며
operational approval이 아니다. caller가 검증 코드를 monkeypatch하는 경우를 방어하는 API는 아니다.

회귀는 가짜 부모/authority 관측을 명시적으로 mock한 단위 검사와, 원래 권위들을 대체하지
않은 별도 full-fresh 검사로 구분한다. 실제 준비/승인/사전 읽기/claim 발급/서비스DB/API/계정/
비밀 조회/예약은 하지 않는다. 전체 Maven과 실제 운영 경로는 이번 검증 범위 밖이다.
검사 수·명령·증거 위치는 최신 AI_PROGRESS 및 이 작업 target 결과에 기록한다.
