# V9 읽기 완료와 명시적 facts의 유료 단계 검토 경계

기본 비활성 `external_research_usage_v9_paid_review.py`는 완료된 collector Handoff와 caller가 명시적으로 전달하는 facts 원본 bytes/SHA를 결합한다. 검토 결과는 메모리 값이며 실행 승인·발급·claim·예약·발송 권한이 아니다. CLI는 인자와 관계없이 비활성이다.

기존 collector의 전체 claim/proof/readiness review를 앞뒤로 호출한다. bootstrap의 attempt/READY/CLOSED 세 파일만 허용하고 owner/claim/nonce/mode/정확한 타입을 대조한다. STOP·부분 종료·추가 파일은 거부한다. 준비/승인/claim/읽기/종료 원본을 캡처하고 재검토 뒤 전체 bytes를 비교한다. 기존 frozen proof/시간/출력/모델/예산/재시도 규칙은 바꾸지 않는다.

facts는 가격·사용액·출처 검토에 관한 **검증 입력**이다. 원래 bytes의 명시적 SHA를 먼저 검사하고 기존 `semantic.validate_facts`를 그대로 앞뒤로 실행한다. 값 보정·현재 가격 검색·청구 조회·비밀/설정/외부/DB 조회를 제공하지 않는다. 기존 정책대로 과거 확인 $0.95/미정산 $0.89, currentSpendVerified=false, 추가 사용/전체 반영 UNVERIFIED, humanReview=PENDING을 유지한다. 합성 가격과 시간은 실제 현재 가격 확인이 아니다. facts 유효 판정도 실제 청구·품질·사람 검토 인증이 아니다.

반환값에는 준비/승인/claim/읽기/collector receipt/종료 증거/facts/index SHA와 결합 SHA, 검토 시각을 포함한다. facts 원문은 반환하거나 저장하지 않는다. 반복 검토는 읽기만 수행하며 저장된 승인이나 재사용 가능한 실행 grant를 만들지 않는다. liveReady/paidExecutionApproved/operationallyApproved는 항상 false다. 후속 단계가 있다면 그 시점의 원래 권위와 입력을 다시 검사해야 한다. 파일 읽기 사이 경쟁이나 반환 이후 변경을 영구 차단하는 잠금은 아니다.

합성 회귀는 SHA/원본 bytes·중복 JSON·타입·Handoff mode·만료·원래 검증기 재호출·종료/변조/부분/STOP·proof 실패·비밀 canary 비노출·읽기 전용 반복·기본 비활성을 검사한다. 단위 검사의 authority.verify mock과 별도의 원래 full-fresh 통합 검사를 구분하며 정확한 결과는 AI_PROGRESS에 기록한다. 제품 코드/Java 변경은 없다.

양쪽 최종 Python 회귀는 각각 17 PASS다. 원래 권위를 대체하지 않는 전체 합성 검사는 준비 발급 전 `PROOF_EXACT_SET`으로 차단됐다. 원래 3940파일 증명의 Eclipse `target/test-classes`에 목록 밖 클래스가 있으며 정확한 개수/목록/SHA는 이 작업의 `original-proof-diagnostic.json`에 기록한다. 원래 목록을 갱신하거나 클래스를 삭제/이동하지 않는다. 이 실패를 신규 경계의 전체 통합 통과로 계산하지 않는다. 합성 단위 검사에서는 authority.verify만 mock이며 원래 readiness/facts parser는 실제 호출한다.

다음 단일 기능은 이 원래 동결 증명과 Eclipse 생성 클래스 집합의 불일치 조사 및 기존 증거/로컬 변경을 보존하는 복구 방안 검증이다. 이 차이가 해소되어 원래 전체 검사가 통과하기 전 유료 승인 발급 연결로 넘어가지 않는다. 실제 가격/청구/비밀/외부/DB 조회·새 실제 계획·실제 승인/claim/예약/발송은 이번에 시작하지 않는다.
