# V5 실제 통합 검증 — A1 사용량 계약 거부로 중단

2026-12-03 KST. `EXTERNAL_RESEARCH_FOLLOWUP_V5` / `STOPPED_A1_USAGE_CONTRACT_NO_RETRY`.

사용자가 [고정 V5 계획](AI_EXTERNAL_RESEARCH_FOLLOWUP_V5_PLAN_2026-12-02.md)과 [구현·모의 검사 결과](AI_EXTERNAL_RESEARCH_FOLLOWUP_V5_2026-12-02.md)를 검토한 뒤 읽기 갱신/유료1회를 명시 승인했다. 중단 전에는 승인 파일만 생성했고 읽기·paid claim/호출은 없었다. 원본 승인은 12월2일23:29:51 KST에 만료됐다. 12월3일의 “작업 재개”를 같은 미사용1회 범위를 계속 진행하라는 지시로 기록하고 원본 SHA를 보존한 새 실행 시각/30분 승인에 결합했다. 자동 재실행이나 이미 소비한 범위의 갱신은 아니다. 재개 기록과 원본/새 승인 파일은 `target/external-research-followup-v5-authorized-20261202`에 각각 보존한다.

청구 대시보드/API·금액/시각/별도 사용은 재확인하지 않았다. 사용자 지시 `USE_LAST_CONFIRMED_NO_RECHECK`에 따라 과거 확인 B=$0.95·기존 미정산U=$0.85·신규 할당$1.50을 유지했다. 실행 전 산술$3.30≤$5는 현재 청구액 인증이 아니다. 공식 [요금](https://developers.openai.com/api/docs/pricing.md)과 [모델 문서](https://developers.openai.com/api/docs/models/gpt-6-luna.md)는 실행 직전 실제 열람했고 고정 가격/모델 계약과 일치했다.

## 실제 결과

사전 읽기는 PASS다. 고정 TMDB4 GET·공개 SQL READ ONLY2배치에서 대상 세 작품/Content352·매핑/schema를 확인했고 초기/최종 공개 사실이 일치했다. 전용 계정16/17의 HTTP5회는 로그인200×2·없는방GET404×2·무인증GET401, 서명 JWT/계정 ID 대조를 통과했다. 이 단계의 OpenAI 호출/서비스 대화 저장은0이다. 원문 검토 준비는 허용 목적/도메인과 수동 검토 도구 준비를 뜻하며 모든 사이트 접근 성공을 인증한 것은 아니다.

실제 유료1회는 canonical 작업본의 새 registry-v3와 새 paid 슬롯을 소비한 뒤 시작했다. v1/v2·기존 부모 exact77·양쪽 새 준비/소스/bytecode·읽기/facts·계정·새 승인/owner/launch 결합을 확인했다.

| 항목 | 관측 결과 |
| --- | --- |
| A1 외부 제목 | 첫 CLASSIFY 발송 뒤 HTTP200/본문·JSON 처리 후 USAGE 단계 `USAGE_CONTRACT` 거부 |
| A3/A4/A2/A5/B1/B3/B2/B4/C1/D1 | 전부 NOT_RUN |
| 발송/계약 수신/완료 턴 | DISPATCHED1 / RECEIVED0 / TURN_FINISHED0 |
| 분류 진단v2 | 0; 분류 가드에 도달하지 않아 실제 A4 진단도 미검증 |
| 안전 토큰 투영 | 입력5,307 / 출력544 / 합계5,851, 보고 검색수0 |
| 전송 진단 | HTTP200·phase USAGE·error USAGE_CONTRACT·FAILED |
| 전송 배정/경과/잔여 | 15,779ms /6,361ms /9,418ms |
| 실행기 종료 원장 | 9행, terminal REMOTE_OUTCOME_UNKNOWN / A1 / 예약$0.02 |
| 생성/최종 저장 관측 | 계정16의 새 방 A35/B36/C37/D38, 각각 메시지0·합계0 |
| 사후 전체 권한/22메시지/Content352 최종 검사 | NOT_RUN; 사전 인증 검사와 구분 |
| 재시도/후속 발송 | 0 /0 |

HTTP200과 숫자 토큰 투영은 응답/사용량 계약 통과를 뜻하지 않는다. 전송 타임아웃이나 실제 A1 분류 실패라고 보고하지 않는다. 응답 status/error/incomplete_details/output 종류 및 요청별 출력 한도와의 정확한 첫 거부 조건은 안전 진단에 없으므로 UNKNOWN이다. 원문 응답/요청 wire를 보존하지 않았고 이를 사후 복원했다고 주장하지 않는다. frozen 원장의 REMOTE_OUTCOME_UNKNOWN을 유지하며 원격 취소/실패/미과금으로 바꾸지 않는다.

성공 저장 파일 부재만으로 메시지0을 추론하지 않았다. 승인 실행기의 finally가 **이번 신규 방만** JDBC 조회한 java-observed-storage.json에서0을 확인했다. 별도 사후 SQL 배치나 기존 개인 대화 조회·삭제는 없었다. 방4개는 남겨 두었고 사용자 백엔드/설정은 변경·재시작하지 않았다. 별도 검증 JVM과 broker는 종료됐다.

## 비용과 범위

신규 내부예약$0.02를 유지해 미정산 예약 합계는 **$0.85+$0.02=$0.87**, 과거 확인 누적과의 계산상 합계는 **$0.95+$0.87=$1.82**다. 현재 실제 청구액은 UNKNOWN이고 자동 감액/환급은 없다. 관측 토큰에 Standard 단가를 적용한 단순 proxy는$0.0008027이며 실제 청구액/완료 사용량 인증이 아니다. 남은 신규 할당을 추가 실행으로 전환하지 않았다.

새 TMDB는 사전4/제품0=4 GET, 같은 통합 흐름 기존39와 합계43이다. 프로젝트 전체 사용량 인증은 아니다. 공식 제목 GET0·수동 원문 URL0·실행기 WEB 요청0·추가 SQL 배치0이다. OTT/화제성/흥행/관람평 원문 지지는 새로 확보하지 못했고 humanReview=PENDING을 유지한다.

## 검증·보존·다음 작업

실제 Maven ExternalResearchFollowupV5Check는 tests2/errors1/skipped1/failures0이며 통합 실패다. 다른 실행 모드1개가 skip됐다. 준비 단계의 양쪽 Python81/Java17 PASS를 이번 실제 통합 PASS로 대체하지 않는다. 이번 실행/분석/문서 단계에서 모의 회귀를 다시 돌리지 않았다.

별도 오프라인 감사가 원장9행 SHA 체인·계정/신규방·registry/approval/activation/run owner·발송1/수신0/완료0·안전 진단/예약·신규방 저장0을 확인했다. paid9/registry-v3 1/읽기20의 exact 파일·SHA를 고정한다. 이전 모든 부모/준비/코드·진행 원본 백업·문서2개 선택 동기화 결과는 같은 작업 폴더의 final-verification.json에 기록한다. 기존 준비/지시/승인 파일 재봉인·claim 삭제·재개는 없다.

다음 단일 기능은 **사용량 계약의 세부 거부를 구분하는 오프라인 분석·안전 진단 설계**다. frozen B.usage/X.receive와 현재 안전 투영의 손실을 대조하고, status/error/incomplete/예상 밖 도구/출력 한도를 원문·임의값 비노출로 구분할 회귀 기준을 마련한다. 이번 유료 실행의 정확한 첫 원인은 확정하지 않고 계약 완화/응답 보정/새 유료 실행은 하지 않는다. 청구액 재확인은 요청하지 않는다.
