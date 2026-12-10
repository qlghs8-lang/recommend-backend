# 평가 SDK 가드의 격리 모의 검증 — 2026-12-11

이 도구는 실제 제품 OpenAiClient·ChatRouter·TurnBudget·카탈로그 서비스를 고정 릴리스 클래스에서 불러오되, 명시적 H2 컨텍스트와 공개 합성 fixture만 사용한다. SDK 4.105.0의 실제 직렬화와 HTTP를 loopback 가짜 서버에서 검사한다. 환경 변수·키·운영 설정을 읽지 않고 코드 안의 가짜 키만 사용한다. 외부 URL/실제 제공자 실행 옵션은 없다. 기본 CLI는 비활성이다.

원 실행계획과 준비 패킷·기존 MOCK 계약은 수정하지 않는다. 새 `CHAT_QUALITY_SDK_EVIDENCE_V1`은 MOCK_SDK만 허용하고 PROVIDER를 거부한다. 요청/토큰/경로/근거 계약의 시험 결과이며 모델 의미 품질 UNJUDGED·사람 PENDING·executionAuthority NONE이다.

## 검증 범위

- Q01/Q03/Q07의 3사례/4턴: 실제 분류 파서→경로 가드→제품 라우터→서버 참조/공개 provenance→JPA 검색·상세·추천 이유 렌더링을 연결한다. 틀린 분류를 정답으로 바꾸지 않는다.
- 고정 gpt-6-luna/default·store=false·reasoning 생략. 분류544, 턴 출력800·입력2만/생성·생성9/count9·도구3·재시도0. 실제 사용량은 비가시 토큰을 포함한 usage로 합산한다.
- 최종 생성 body의 model/input/instructions/tools/text/reasoning/tool_choice/parallel_tool_calls를 입력 확인 body에 그대로 전달한다. 직렬화된 두 wire를 비교하며 신규 필드는 거부한다. 출력 제한·저장·처리 등급·include는 생성 제어 필드로 별도 검사한다.
- count 전 입력2만과 해당 최대 출력을 Decimal 보수 단가+1.10으로 예약한다. 실패/timeout/usage 불명이어도 반환하지 않는다. 예약·SDK 요청 잠금은 CREATE_NEW로 보존한다. 가짜 단가는 청구서가 아니다.
- monotonic 턴20초/전체150초, count3초를 같은 턴 기한에 포함하고 생성 직전 남은 시간을 다시 계산한다. 순차1·턴 사이1초, 반복/동시 요청을 거부한다.
- 제품이 제시하는 private 도구 스키마는 wire에 보존하지만 get_my_interactions 실행은 가드에서 거부한다. 웹/TMDB/부가 서비스 빈은 생성하지 않는다.
- 정상 최대9회 생성+9회 count·도구3회와 입력초과/count오류·timeout/429/401/incomplete/usage누락·불일치/모델·tier변경/오분류/비공개 도구/가짜ID·인용·스키마의 오류15종을 시험한다. 별도 정책14검사로 턴/전체 기한·반복·잠금·동시 요청·생성9회/공유 출력/분류 출력/예약 상한·요청 모델/tier·저장 금지·미지 필드·예상 밖 단계를 확인한다.

## 증거와 실행 경계

새 UUID 디렉터리에 소스·준비/계획 manifest 핀, 읽기 전용 릴리스 fresh review 전후, 공개 fixture·최종 요청/count wire·가짜 응답·usage/예약/안전한 실패 코드·실제 파싱 및 렌더링 결과를 남긴다. 헤더·키·임의 예외 메시지는 기록하지 않는다. 턴 체인/요청 SHA와 원 증거 SHA를 연결한다. 미선택13사례/17턴은 NOT_SELECTED_BY_PLAN이고 중단 뒤 선택된 턴은 NOT_RUN이다. 실패 시 이전 예약/잠금/증거를 삭제하거나 재시도하지 않는다. 외부에서 고정한 result SHA로 전체 파일 집합/잠금/복사 소스/fixture/원본 및 정규화 증거를 읽기 전용 재검증하며 추가·누락·변조를 거부한다. 이 결과는 호스트/OS 무결성이나 적대적 ABA 변경의 attestation을 보장하지 않는다.

실제 제공자용 수집/승인·계정 접근·청구 확인은 미완료이며 이 모의 어댑터로 실행할 수 없다. 이전 DRAFT의 NOT_IMPLEMENTED 표시는 당시 사실로 보존한다. 이번 증거를 인용하는 별도의 실행 준비 검토와 새 승인 경계가 다음 단일 기능이다. 과거 실제 TV 보류·61쌍 사람 판정·청구 UNKNOWN·기존 권위 차단은 유지한다.

공식 [입력 토큰 확인 문서](https://developers.openai.com/api/docs/guides/token-counting)와 [count API 계약](https://developers.openai.com/api/reference/resources/responses/subresources/input_tokens/methods/count)을 2026-12-11 확인했다. 질문의 문자 수만으로 tools/schema 포함 입력량을 대신하지 않는다. 이번 모의 실행은 실제 count API의 접근성·과금·실제 토큰 정확도를 검증하지 않는다.

실행 명령과 양쪽 결과는 AI_PROGRESS 첫 기록 및 target/chat-quality-sdk-20261211의 checks/final-verification에 기록한다. 제품/설정/프런트 변경이 없어 Eclipse F5만 필요하며 실행 JVM 재시작은 필요 없다.
