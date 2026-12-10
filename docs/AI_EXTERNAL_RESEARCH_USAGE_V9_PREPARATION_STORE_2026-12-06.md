# V9 준비물 배타 저장과 해시 전달 — 가짜 기록 전용

메모리 생성기 다음 단계로 `issue_fixture`와 `review_fixture`를 추가한다.
둘 다 기본 비활성이고 정확한 `enabled=True`만 허용한다. CLI는 인자와 무관하게 비활성이다.
기존 semantic fixture marker가 있는 새 UUID 경계만 허용하며 canonical 운영 root는 거부한다.
실제 준비 봉인/승인/읽기/claim/예약/실행 경로는 추가하지 않는다.

발급은 marker만 있는 fixture에서 원자적 mkdir로 시도 슬롯을 선점한 뒤 시도 기록을 쓴다.
기존 독립 생성기의 원래 full-fresh 권위를 그대로 호출하고 payload/receipt를 xb로 쓰고
flush/fsync 및 파일 identity/내용 재읽기를 확인한다. 실패 슬롯과 부분 파일은 보존하며
재개/복구/덮어쓰기/자동 재시도하지 않는다. 경쟁 발급은 한 번만 성공할 수 있다.
반환 Handoff는 고정된 두 SHA뿐인 immutable 값이며 임의 저장 경로를 전달하지 않는다.

검토는 전달받은 두 SHA, 정확한 schema/owner/attempt hash/index digest/false 승인 플래그를
확인한 뒤 원래 EvidenceAuthority.verify를 매번 호출한다. 전체 fresh proof 뒤 모든 기록을
재읽고 같을 때만 synthetic review 결과를 반환한다. 이 결과는 실행 권한이 아니다.
인덱스는 양쪽 새 코드/회귀/문서 및 생성기 coverage를 요구하며 caller 변경과 분리한다.
기존 frozen 파일/판정/6초 deadline/모델/출력/예산/재시도는 변경하지 않는다.

경로 alias·symlink/reparse·불완전/예상 밖 파일·순회 한도 초과·기록 변조·다른 index·SHA
불일치는 거부한다. 오류는 고정 단계 코드만 노출하며 원문/임의 키·값/예외 메시지는 출력하지
않는다. 디렉터리 손상 후 복구나 적대적 파일시스템의 모든 동시 namespace 변경 및 전원 장애
상황을 보장하지 않는다. file fsync는 수행하지만 디렉터리 fsync/실제 전원 차단 검사는 범위 밖이다.

회귀의 mock 단위 관측과 원래 권위를 대체하지 않은 full-fresh 검사를 구분한다.
실제 API/TMDB/원문/서비스DB/계정/비밀/청구 조회는 없다. 과거 확인0.95/미정산0.89/
실제 청구UNKNOWN·currentSpendVerified=false·추가 사용/전체 반영UNVERIFIED·humanReview=PENDING 유지.
검사 결과와 미검증 항목은 AI_PROGRESS와 별도 target metadata에 기록한다.
