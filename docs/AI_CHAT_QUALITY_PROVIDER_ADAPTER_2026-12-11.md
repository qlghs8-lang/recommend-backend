# 제공자 평가 어댑터와 영속 증거 — 2026-12-11

격리 평가용 구현이다. 제품 Java/설정/프런트와 이전 준비 패킷/모의 결과를 변경하지 않는다. 실제 OpenAiClient/ChatRouter/카탈로그/JPA/H2와 SDK 직렬화를 연결한 가짜 loopback HTTP로 검증한다. 기본 CLI는 비활성이다. 실제 제공자 호출·계정/키 열람·신규 실제 예약은 이번에 하지 않는다.

QualityProviderSession은 고정 모델/default tier·store=false·count/생성 payload·입력/출력/시간/도구/비용 한도와 경로를 검사한다. 실제 제공자 factory는 고정 https://api.openai.com/v1만 사용하며, 별도 계획·clearance·승인의 외부 고정 SHA와 작업본/유효기간/현재 소스 검증·공통 배타 잠금 이후에만 key supplier를 평가하고 SDK를 생성한다. 비밀값/헤더/예외 원문은 증거에 넣지 않는다. 승인 JSON의 문구 자체가 사용자 승인을 인증하는 것은 아니며, 신뢰한 실행자가 이번 사용자의 실제 명시적 승인에서 얻은 digest를 공급해야 한다. fake 승인/예전 승인·모의 origin을 실제 권한으로 승격하지 않는다.

공통 approval digest 잠금은 실행 UUID 외부에 CREATE_NEW로 보존한다. 계획 변경·새 UUID/프로세스/재시작으로 같은 승인을 다시 사용할 수 없다. Eclipse는 실제 제공자 실행을 거부한다. crash/timeout/usage 불명에도 잠금과 예약을 제거하지 않고 재전송하지 않는다.

영속 journal은 단계별 별도 파일이다. RESERVED→COUNT_ATTEMPTED→COUNT_RECORDED→GENERATION_ATTEMPTED→RESPONSE_RECORDED→PRODUCT_VALIDATED와 실패/결과불명·턴 상태를 구분한다. 각 파일을 완전히 기록하고 FileChannel.force(true)로 flush한 뒤 다음 외부 동작을 수행한다. 순번/이전 SHA/현재 SHA로 체인을 연결한다. Windows 디렉터리 메타데이터의 전원 장애 영속성이나 호스트 무결성/적대적 ABA까지 인증하지 않는다.

검증기는 완성된 실행과 중간에 종료된 prefix를 구분한다. 전송 시도 뒤 결과가 없으면 OUTCOME_UNKNOWN으로 복원하며 예약을 유지한다. 깨진/누락/추가/변조 기록은 정상 실행으로 승인하지 않는다. 복구는 읽기 전용이며 새 호출/예약 해제/자동 재개를 하지 않는다. 선택4턴·미선택17턴과 NOT_RUN을 분리하고 실제 분류·도구·후속 참조·최종 답변을 보존한다. 계약 통과는 의미 품질 판정이 아니며 semanticQuality UNJUDGED·humanReview PENDING을 유지한다.

이번 범위의 준비도 함께 생성한다. 고정 소스/fixture/준비 패킷·dry-run 증거·실행 계획/프로그램 digest와 현재 단가/호출/중단 조건을 연결한다. 계정 접근/입력 count 과금 확인과 새 사용자 실행 승인은 외부 조건으로 남는다. 실제 실행 자료의 종류와 명령/결과는 AI_PROGRESS 첫 기록 및 target/chat-quality-provider-adapter-20261211을 따른다. 준비 자료를 더 나누기 위한 별도 세션을 요구하지 않는다.

`python -B target/chat-quality-provider-adapter-20261211/run_checks.py`는 명시적 무키 dry-run/회귀 검사와 준비 생성을 함께 수행한다. 각 새 ready-UUID에는 execution-plan.json, 동일 binding.json, 공개 fixture, clearance-template.json, approval-template.json과 준비 manifest를 만든다. template은 UNVERIFIED/NOT_REQUESTED라서 유효 승인이 아니며 clearance.json/approval.json을 자동 생성하지 않는다. [양쪽 준비 요약](evaluation/chat-quality-provider-ready-v1.json)에 실제 경로/digest/외부 조건을 연결한다.

나중의 `execute_provider(readyRelativePath, planSha256, clearanceSha256, approvalSha256, enabled=True)`는 작업본에서만 동작한다. 승인/계정·과금·단가 확인의 외부 핀과24시간 이내 시각/현재 source/class/기존 release 검증을 통과한 뒤에만 server 환경의 OPENAI_API_KEY를 자식 JVM에 전달한다. 이 경로는 이번에 호출하지 않는다. provider.args/공통 잠금은 배타 생성하고 실패 후 자동으로 지우지 않는다. stdout/stderr를 폐기하고 실제 journal의 결과불명 상태/예약을 보존한다. 키를 문서/명령 인수/증거에 쓰거나 채팅에 붙이지 않는다.

검사는 정상4턴과19종 오류, 승인 없음/모의 계획 승격 거부·현재 source drift, 새 프로세스2회 중복 거부와5개 journal 경계의 별도 JVM 강제 종료·5회 재실행 거부를 다룬다. crash probe는 MOCK_SDK의 합성 단계 기록이며 실제 provider 호출을 뜻하지 않는다. 원래 준비/계약/계획/SDK 모의 검사도 연결한다. source 대조는 매 count/생성 직전에 다시 수행하며 한 번의 대조 안에서만 이미 확인한 부모 경로를 공유한다.

Q01/Q03/Q07의3사례/4턴, 생성9/count9, 입력2만/생성·출력800/턴·분류544, 턴20초/count3초/전체150초, 도구3·동시성1·반복1·재시도0과 제안$0.20을 유지한다. 실제 청구/계정 잔액은 미확인이며 보수 예약도 청구 보장이 아니다. 과거 TV 보류·사람61쌍·청구 UNKNOWN·기존 권위 차단/예약을 보존한다.

2026-12-11 06:52:49 KST에 공식 모델/Standard 요금을 다시 열람했다. 입력$0.10/출력$0.50(1M)을 확인했고 보수 입력$0.25·1.10완충을 유지한다. 명목 생성 한도$0.021088·보수$0.05289680이며 실제 청구는 UNKNOWN이다. [공식 가격표](https://developers.openai.com/api/docs/pricing.md), [공식 모델](https://developers.openai.com/api/docs/models/gpt-6-luna). 계정/count 과금/새 승인 확인만 남기는 것이 목표이며 추가 준비 구현을 다음 작업으로 남기지 않는다. 공개 단가가 바뀌거나24시간이 지나면 새 실제 호출 전에 가격 확인과 계획/승인 pin을 갱신해야 한다.

공식 [count 문서](https://developers.openai.com/api/docs/guides/token-counting.md)와 [Responses/tier 계약](https://developers.openai.com/api/reference/resources/responses/methods/create)을 OpenAI Docs로 확인했다. 도구/응답 스키마를 포함한 최종 입력을 count하며 응답 tier/usage도 검사한다. 입력 count API의 계정 접근성과 별도 과금은 실제로 확인하지 않았다.
