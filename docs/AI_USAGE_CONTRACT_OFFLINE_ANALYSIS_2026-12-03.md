# A1 사용량 계약 오프라인 분석·진단 설계

2026-12-03 KST. `OFFLINE_ANALYSIS_PASS_NOT_PROVIDER_REPRODUCTION`.
문서/오프라인 재현만 추가한다. 제품·frozen 검증기/실행기/준비·실제 원장·소비된 registry-v1/v2/v3는 변경하지 않는다. 청구 재확인·외부 API/TMDB/원문/서비스 DB/비밀 조회·새 실제 claim/예약은0이다. 기존 미정산$0.87·실제 청구UNKNOWN·humanReview=PENDING을 유지한다.

## 결론과 근거의 한계

[V5 실제 결과](AI_EXTERNAL_RESEARCH_FOLLOWUP_V5_RUN_2026-12-03.md)는 A1 CLASSIFY1발송, HTTP200/JSON 이후 USAGE_CONTRACT, RECEIVED0/완료0/후속0이다. 안전 투영은 입력5307/출력544/합계5851·보고검색0이며 terminal REMOTE_OUTCOME_UNKNOWN이다. **정확한 첫 거부 조건은 여전히 UNKNOWN**이다. 원문 응답/status/error/incomplete_details/output 종류·요청 wire를 복원하지 않았다.

새로 확인한 것은 **턴 전체800과 분류 요청 한도는 다르다**는 점이다. 고정 Java driver가 max-output-tokens=800을 설정하고, OpenAiClient.classifyIntent는 TurnBudget.classificationTokens를 그대로 maxOutputTokens에 넣는다. 첫 턴의 사용량0에서:

`reserved=min(256,800/3)=256`, `classification=min(1024,max(16,800-256))=544`.

Spring/SDK/DB 없이 기존 compiled AiProperties/TurnBudget를 호출한 독립 Java 실행으로 전체800/분류544/답변여유256/사전소비0을 확인했다. 이는 **PINNED_CODE_RECONSTRUCTED_NOT_CAPTURED_WIRE**이며 원격 응답에 기록된 max_output_tokens를 확인한 것은 아니다. 실제 출력544가 재구성 한도와 같으므로 한도 소진은 우선 점검할 가설이다. 실제 status=incomplete/reason=max_output_tokens/추론 토큰 수는 미보존이라 확정하지 않는다. 요청 한도가544라는 조건 아래에서는544≤544이므로 REQUEST_OUTPUT_LIMIT의 초과 조건은 거짓이다.

OpenAI Docs의 [공식 Responses Java 명세](https://developers.openai.com/api/reference/java/resources/responses/methods/create.md)는 출력 한도가 표시/추론 토큰을 포함한다고 설명한다. [공식 reasoning 안내](https://developers.openai.com/api/docs/guides/reasoning.md)는 토큰/컨텍스트 한도에 도달하면 incomplete와 사유를 반환할 수 있으며 표시 답변 전에도 비용이 생길 수 있다고 설명한다. 이는 가능한 경로의 설명이며 과거 응답의 증거가 아니다. 모델/추론 옵션/800 한도/분류 배분·재시도는 이번에 바꾸지 않는다.

## 고정 코드의 검사 순서

1. V5.sdk가 wire_request로 모델/저장/입력/출력 한도·요청 종류를 확인하고 예약/발송을 fsync한다.
2. X.receive가 고정 HTTP200/JSON 뒤 USAGE로 이동한다. 먼저 정수·비음수·상한 내 토큰3개와 보고검색수를 안전 투영하고 원장에 기록한다.
3. B.usage가 `status==completed`·error/incomplete_details의 falsy 여부를 하나의 INCOMPLETE_RESPONSE 조건으로 검사한다. 그 뒤 usage3정수/비음수, output 순회, CLASSIFY의 예상 밖 web_search_call 부재 또는 WEB의 검색 수/형태를 검사한다.
4. X.receive가 응답 출력≤**이번 요청** max_output_tokens를 검사한다. 위 묶음의 일반 예외도 USAGE_CONTRACT로 합쳐진다. 이후 Lease.dispatch가 합계/공유출력/호출 종류별 한도를 따로 검사한 뒤 RECEIVED를 쓴다.
5. RECEIVED 뒤에야 분류 진단v2/기존 가드·저장으로 진행한다. 이번 실제 실행은4의 묶음 안에서 중단돼5에 도달하지 않았다.

따라서 HTTP/JSON 오류·분류 거부·뒤쪽 Lease 사용량 거부를 같은 원인으로 부르지 않는다. 실제 토큰3개는 모두 정수/비음수이고 합계도 일치해 단순 토큰 누락/음수/불일치가 관측된 증거와 맞지 않는다. status/error/incomplete 및 output 구조·도구 종류는 남아 있지 않다. 숫자만으로 완료·원격 취소·미과금 여부를 인증하지 않는다.

## 반례 재현

실제 응답 대신 공개 숫자를 사용하는 독립 합성 응답21개를 frozen B.usage→X.receive→V5 Lease의 메모리 HTTP 경계로 실행했다. 실제 credential/factory/socket/프로세스/private lookup은 사용하지 않았고 replay 도중 socket/winreg/subprocess/os.system audit를 차단했다. 각 lease/가짜 예약은 별도 분석 폴더의 syntheticOnly=true이며 실제 실행 슬롯/예약이 아니다. 원문 payload/임의값/예외 canary는 결과 원장에 남기지 않았다.

| 합성 묶음 | 사례 수 | 기대 결과 |
| --- | ---: | --- |
| completed·출력544/요청544 또는800 | 2 | 사용량 수신 PASS; 분류/원문 성공을 의미하지 않음 |
| incomplete max-output/filter·failed/error·completed+error/incomplete·status 누락/비문자 | 7 | INCOMPLETE_RESPONSE → USAGE_CONTRACT/UNKNOWN |
| CLASSIFY의 web_search_call | 1 | UNEXPECTED_TOOL_OUTPUT → 동일 외부 실패 |
| output 누락/null/null항목/문자열 | 4 | KeyError/TypeError/AttributeError → 동일 외부 실패 |
| 출력544/가정 요청543 | 1 | REQUEST_OUTPUT_LIMIT → 동일 외부 실패; 실제 요청543 주장 아님 |
| bool 입력·usage 누락/null·음수 출력 | 4 | 거부, 토큰 투영이 실제와 다름 |
| 빈 error={}·incomplete_details={} | 1 | 기존 falsy 의미를 유지해 PASS; 신규 정책으로 거부하지 않음 |
| 합계5850 불일치 | 1 | X.receive 뒤 Lease에서 STOPPED_REVIEW_REQUIRED; 실제 UNKNOWN과 구분 |
| 전체 | **21** | **21 기대 결과 일치** |

위의 서로 다른13개 실패는 토큰5307/544/5851·보고검색0, HTTP200/USAGE/USAGE_CONTRACT/UNKNOWN이라는 **선택된 기존 진단 필드**가 실제와 같다. owner/순서/시각까지 같은 원장을 복원한 것이 아니다. 내부 거부 이유는 INCOMPLETE_RESPONSE/UNEXPECTED_TOOL_OUTPUT/KeyError/TypeError/AttributeError/REQUEST_OUTPUT_LIMIT의6종류다. 그중 요청543 반례를 제외한12개는 요청544 조건에서도 같다. 원문/요청 최대값을 버린 기존 투영의 정보 손실을 입증하며 실제 원인을 선택하지 않는다.

## 다음 구현의 안전 진단 계약

아래는 **설계이며 아직 구현·실제 연결하지 않았다**. 다음 단일 기능은 기본 비활성의 순수 오프라인 진단/회귀 검사다. frozen B.usage와 요청별 출력 검사를 유일한 판정 권위로 유지하고, 관측을 이유로 응답을 보정하거나 거부 집합/순서를 바꾸지 않는다.

| 관측 | 최소 기록/제한 |
| --- | --- |
| 판정/첫 실패 | 고정 ACCEPTED/REJECTED/UNAVAILABLE, legacy reason allowlist와 고정 단계·첫 하위 조건만. 구조 접근 예외는 고정 타입만; 예외 메시지/args0 |
| 응답 status | COMPLETED/INCOMPLETE/FAILED/OTHER/MISSING/NULL/TYPE_MISMATCH; 임의 문자열 값 저장0 |
| error/incomplete | MISSING/NULL/FALSY/TRUTHY·고정 JSON 타입. `{}`/빈목록/false/0 등 기존 truthiness를 바꾸지 않음 |
| incomplete 사유 | MAX_OUTPUT_TOKENS/CONTENT_FILTER/OTHER/MISSING/NULL/TYPE_MISMATCH만; reason 원문0 |
| 사용량 | 세 필드 유효성 mask·검증된 bounded 정수만. bool/음수/과대수는 고정 상태, 문자열 강제 변환0. 합계 관측은 기존 Lease 검사 위치를 앞당기지 않음 |
| 출력/도구 | output MISSING/NULL/LIST/TYPE_MISMATCH·최대32항목 순회/초과 표식·web_search 개수 포화2·허용 status/action enum만. 본문/검색어/URL/임의 키/ID0 |
| 이번 요청 최대값 | 16..800 정수 requestMaxOutputTokens·범위 내 관측 출력·BELOW/AT/ABOVE/UNAVAILABLE 관계. 저장된 요청값과 코드 재구성값을 구분 |
| 관측 실패 | bounded 순회 초과/형태 접근 실패는 UNAVAILABLE/고정 이유, 원문 재탐색/재시도/저장/무제한 순회0 |

caller가 권위 있는 거부를 받은 **같은 호출에서만** 안전 투영을 얻도록 설계한다. 미래 원장 연결은 별도 단계로, PASS의 거부 진단0·첫 거부 뒤 최대1행·기존 STOP 유지·타임아웃/동시 stop/늦은 worker/확인 실패 뒤 추가 발송·기록0이 수용 기준이다. 현재 유료 원장이나 소비된 V5에 진단을 덧붙이지 않는다. 순수 진단 구현 뒤에도 실제 연결·새 실행 계획/승인은 별도다.

회귀 표에는 위21경로와 다중 실패의 첫 거부 우선순위, 필드 누락/명시null/비문자/불리언, 임의 긴 문자열·키·예외 canary 비노출, output32 경계/초과·포화, 요청최대16/544/800 및 비교, PASS 입력/결과 불변, 기존 거부/예외 동일성, 관측 실패·기록 수명을 포함한다. 비용/출력 상향이나 자동 재시도는 회귀 해결책으로 넣지 않는다.

## 실행·보존·인계

작업 증거는 `target/external-usage-contract-analysis-20261203`의 replay.py/analysis.json·BudgetProof.java/budget-proof.json·baseline/final-verification.json이다. 양쪽 checkout에서21사례와 독립 Java 산술을 검증하며, 실제 provider/서비스DB/기존 JVM/전체 제품 검사는 수행하지 않는다. 실제107파일(과거 부모77+V5 paid9/registry1/읽기20)과 기존944핀·양쪽 준비/bytecode·기존 Java341을 보존한다. 수정 문서는 이 분석과 AI_PROGRESS.md 두 개뿐이며 Eclipse 진행 원본을 백업한 뒤 선택 동기화한다. 사용자 계정/키/백엔드 작업은 없고 Eclipse F5만 필요하다.
