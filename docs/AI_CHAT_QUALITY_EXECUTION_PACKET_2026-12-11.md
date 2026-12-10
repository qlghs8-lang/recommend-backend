# 소규모 모델 평가 실행 준비 패킷 — 2026-12-11

**준비 완료 / PREPARED_NOT_EXECUTABLE.** 실제 제공자용 실행기는 아직 없다. 이 문서와 [JSON 패킷](evaluation/chat-quality-execution-packet-v1.json)은 구현·검토 범위를 고정하는 자료다. 승인 NOT_REQUESTED, executionAuthority NONE, approvalReady/liveReady/paidExecutionApproved false다. 이번 요청의 “준비”를 실제 호출 승인으로 해석하지 않는다.

## 실행 범위 제안

공개 합성 개발 fixture의 **Q01/Q03/Q07, 3사례/4턴, 1회 실행**만 대상으로 한다. 정답 응답을 실행기에 넣거나 잘못된 분류를 교정하지 않는다. 허용한 경로와 다르면 그 응답을 보존하고 다음 호출 전에 중단한다. 모의 서버가 분류·답을 고정해 반환한 이전 결과는 실제 모델의 품질 점수가 아니다.

| 사례/턴 | 질문 | 허용 경로와 생성 상한 |
|---|---|---|
| Q01/1 | 100분 이하 영화 중 요리가 중심인 작품을 한 편 추천해 줘. | 단일 RECOMMEND → 분류1+도구 선택 루프 최대4 |
| Q03/1 | 짧은 시리즈를 추천해 줘. | 단일 CLARIFY/TV_DURATION_UNIT와 원문 근거 → 분류1 |
| Q07/1 | 두 번째 작품의 줄거리를 짧게 알려 줘. | 신뢰 참조 [101,102]의102 DETAIL → 분류1+로컬 상세 |
| Q07/2 | 그 작품이 왜 아까 질문에 맞는지도 알려 줘. |102와 당시 '우주 배경' 요청/provenance의 RATIONALE → 분류1+이유1 |

운영 main·서비스 MySQL/Redis·실제 계정/개인 반응 대신 명시적 격리 H2(create-drop)와 합성 Content 101~104를 사용한다. 서버 provenance 키는 **context 메시지 인덱스**이며 assistant 순번과 혼동하지 않는다. 본문 ID999999를 참조로 사용하지 않는다. 나머지13사례/17턴은 NOT_SELECTED_BY_PLAN, 중단 뒤 미시도 선택 턴은 NOT_RUN이다. 이번 범위를 전체 카탈로그/16사례 품질 인증으로 확대하지 않는다.

## 모델·호출·비용 제안

- 모델 gpt-6-luna, service_tier=default, store=false, reasoning effort는 제품처럼 생략. 제품 설정은 바꾸지 않는다. 반환된 모델/tier가 다르면 안전하게 중단하고 실제 보고값을 기록한다. 별도 스냅샷 ID를 지어내거나 모델을 대체하지 않는다. [공식 모델](https://developers.openai.com/api/docs/models/gpt-6-luna), [요청/tier 계약](https://developers.openai.com/api/reference/resources/responses/methods/create).
- 생성 최대9회, 입력 count 최대9회, 합계 HTTP18회. 입력2만/생성, 출력800/턴을 공유하며 분류544, 유효 턴 출력 합계3200, 보수적인 개별 요청 출력 예약 합계6176이다. 도구는 search_catalog/get_content 합계3회만 허용하고 get_my_interactions 실행을 막는다. 웹/TMDB/재시도/병렬 요청/추가 가용성 probe/청구 조회는0이다.
- 턴20초, count3초는 같은 턴 기한에 포함, 전체150초, 턴 사이1초, 동시성1, 반복1(재실행0)이다. count 직전에 최종 payload를 고정하고 도구 정의·스키마를 포함해 확인한다. count 후 남은 기한을 다시 계산한다. [공식 입력 토큰 확인](https://developers.openai.com/api/docs/guides/token-counting).
- 2026-12-11 06:24 KST 열람한 Standard short-context 요금은 100만 토큰당 입력$0.10/출력$0.50이다. 입력$0.25와1.10완충을 쓰는 기존 보수 계산은$0.05289680, 명목 생성 한도 계산은$0.021088이다. 새 제안 예산은 **$0.20**이고 현재 실제 신규 예약은$0.00이다. 모의에서 기록한$0.05283630은 실제 과금이 아니다. [공식 Standard 가격표](https://developers.openai.com/api/docs/pricing.md).

공식 페이지에서 공개 단가만 확인했다. 계정별 모델 접근·프로젝트 사용량/요율·입력 count의 별도 과금·실제 청구는 미확인이다. 열람한 count/가격 페이지로 무료임을 확정하지 않았다. $0.20은 실행기의 내부 예약 한도 제안이며 청구서 총액 보장이 아니다. 단가 확인 후24시간 경과 또는 조건 변경 시 다시 확인한다. 과거$5/사용 추정·다른 유료 평가의 승인/예약은 승계하지 않는다.

## 확인된 증거와 남은 구현

기존 [실행계획](AI_CHAT_QUALITY_PILOT_PLAN_2026-12-11.md)과 [SDK 모의 검증](AI_CHAT_QUALITY_SDK_MOCK_2026-12-11.md)은 당시 바이트를 보존한다. JSON에는 양쪽 고정 mock result SHA, 준비/draft/release 핀, 현재 읽기 전용 재검토 결과를 연결한다. 각73파일 mock artifact를 다시 확인하고 현재 제품126소스/219클래스/165JAR/JDK492파일을 고정 릴리스와 대조한다. 이전55개 검사·16모의 시나리오/14정책 검사는 이전 세션의 결과이며 이번에는 SDK 시나리오를 재실행하지 않았다.

| 항목 | 현재 상태 | 실제 실행 전 완료 조건 |
|---|---|---|
| 공개 fixture·계획·모의 증거/현재 릴리스 연결 | 읽기 전용 재검토 | 코드 변경 시 새 증거와 패킷 생성 |
| 실제 제공자 전송 경계 | 미구현 | 고정 Responses/count endpoint, 가짜 전송과 명확히 구분, 운영 bootstrap 미사용 |
| 중복 실행 방지 | 모의는 새 UUID 내부 잠금만 확인 | 작업본에 계획/승인 digest로 묶인 공통 배타 잠금·영속 사용 기록. 새 UUID/프로세스/재시작으로 재실행 불가. Eclipse 유료 실행 금지 |
| 요청별 영속 증거 | 모의는 scenario 종료 후 기록 | count 전 예약→count 시도/결과→생성 시도/결과→파싱/렌더링을 단계마다 기록. crash/timeout/부분 기록의 예약을 반환하지 않고 UNKNOWN으로 보존 |
| PROVIDER 증거 계약 | 아래 명세만 작성 | 구현·무키 fake 전송 검사. 기존 MOCK/SDK_MOCK origin을 실제 제공자로 바꾸지 않음 |
| 계정/요금·새 승인 | 미확인/미요청 | 비밀값 노출 없이 계정 접근/요율/count 과금 확인, 실제 실행기 digest/범위/한도/유효기간이 정해진 후 새 명시적 승인 |

모의 통과가 위 미구현 항목을 통과시킨 것은 아니다. 특히 디렉터리마다 run.lock을 만드는 것만으로 여러 UUID 간 중복 실행을 막을 수 없다. 중간 결과를 메모리에만 두었다가 마지막에 쓰는 방식으로 실제 호출의 불확실한 결과를 복원할 수 있다고 가정하지 않는다. 이번에 모의 코드를 실제 URL로 바꿔 실행하지 않는다.

## PROVIDER 증거 계약 명세 — 구현 전

새 버전은 **CHAT_QUALITY_PROVIDER_EVIDENCE_V1**으로 제안한다. JSON의 providerEvidenceContract는 요구 필드·상태·검증 규칙의 명세이며 현재 응답 수집기/파서가 아니다.

- envelope: origin=PROVIDER, plan/approval/adapter/fixture/source digest, 실행 작업본·시작/종료 시각, 제한/사용량/예약·중단 코드, 실제 요청 수. approval은 별도 유효 승인 기록의 digest와 연결하며 단순 문자열 APPROVED로 만들지 않는다. 계정 식별자/키/헤더/사적 대화는 넣지 않는다.
- request: 순번·사례/턴·단계, 직전 기록 digest, count/생성 공개 payload SHA와 허용 필드로 만든 bounded 증거, count/생성 시도 상태, 최대 입력/출력/금액의 호출 전 예약, count 결과·기한/latency, 실제 응답 모델/tier/status/usage와 그 근거 SHA, 안전한 실패 코드. count와 generation의 입력 관련 필드가 같아야 한다.
- turn: 원 질문/가시 context·후보·서버 참조/provenance SHA, 실제 분류·실행 도구·파싱 결과/선정ID·서버 최종 답변, 이전 턴 digest. 선택4턴+미선택17턴을 빠짐없이 기록한다. FAILED/NOT_RUN/NOT_SELECTED_BY_PLAN을 RECORDED로 승격하지 않는다.
- 상태: 요청은 RESERVED→COUNT_ATTEMPTED→COUNT_RECORDED→GENERATION_ATTEMPTED→RESPONSE_RECORDED→PRODUCT_VALIDATED를 구분한다. 종료 실패는 FAILED, 전송 뒤 결과 불명은 OUTCOME_UNKNOWN이며 서버가 늦게 완료했을 가능성을 지우지 않는다. usage 누락/불일치도 예약을 유지한다. 요청 시도0과 응답 없는 시도를 혼동하지 않는다.
- 판정: ID/근거 인용/스키마/조건/참조는 서버가 검사한다. 자동 계약 통과는 의미 품질 통과가 아니다. 실제 수집 뒤 A/B 검토자가 각자 가시 근거를 인용하고 UNKNOWN/이견을 보존한다. 사람 양식을 대필하거나 이전61쌍의 결과를 신규 판정으로 재사용하지 않는다.

첫 guard/count/provider/usage/schema/grounding/route/tool 오류에서 추가 요청을 중단한다. 응답·오류·예약·미실행 행을 보존하고 수동 검토 후 새 계획/승인 없이는 재시도하지 않는다. 실제 실행 뒤 사용량 기반 비용 추정과 청구 확인 UNKNOWN을 나란히 기록하고 기존 TV 보류·권위 차단을 그대로 둔다.

## 다음 단일 작업

**실제 제공자 어댑터·공통 실행 잠금·영속 요청 journal·PROVIDER 검증기의 무키 dry-run 구현**이다. 새 프로세스/UUID 중복, crash/timeout/usage 불명, 중간 턴 실패 후 NOT_RUN, payload drift와 승인 없는 전송0을 fake 전송으로 검증한다. 구현 결과와 정확한 digest가 나온 뒤 계정/요금 확인·새 승인에 연결한다. 지금은 아직 실행 승인 질문을 할 단계가 아니다.

진입 파일은 이 문서/JSON, AGENTS.md, 최신 AI_PROGRESS, 기존 chat_quality_sdk_mock.py·ChatQualitySdkMock.java, OpenAiClient/AiConfig/TurnBudget/ChatRouter/RecommendationProvenance다. 이번 준비에서는 제품 Java/설정·프런트·기존 평가 결과를 바꾸지 않는다. Eclipse F5만 필요하며 backend/IDE 재시작은 필요 없다.
