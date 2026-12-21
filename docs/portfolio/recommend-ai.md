# Recommend AI | 영화·TV 추천 챗봇 아키텍처

![React에서 보낸 질문을 Spring Boot가 인증하고 분류한 뒤 MySQL과 OpenAI를 활용해 답변을 검증하고 저장하는 흐름](assets/recommend-ai.png)

[4K PNG](assets/recommend-ai.png) · [수정용 SVG](assets/recommend-ai.svg) · 16:9

## 한 페이지용 소개

사용자가 “방금 추천한 2번과 1번을 비교해 줘”라고 물으면 서버는 직전 화면의 표시 순번을 실제 작품 ID에 연결합니다. 새 추천을 요청하면 MySQL에서 조건에 맞는 후보를 검색하고 사용자 반응을 반영해 순위를 조정합니다. OpenAI가 이 후보를 바탕으로 추천 답변을 생성하면 서버가 작품 ID와 근거를 확인한 뒤 질문과 답변을 함께 저장합니다.

## 아키텍처와 설계 의도

### 1. 인증과 대화 문맥 관리

React의 ChatPage가 질문을 전송하면 Spring Security가 JWT로 사용자를 인증합니다. 서버는 대화방 소유권을 확인한 뒤 필요한 이전 대화와 추천 결과를 불러옵니다. 이를 통해 사용자가 작품명을 반복하지 않아도 같은 대화방에서 후속 질문을 이어갈 수 있습니다.

### 2. 요청 분류와 실행 계획 검증

ChatRouter는 명확한 요청을 규칙으로 처리하고, 해석이 필요한 경우 OpenAI에 구조화된 분류를 요청합니다. 서버는 분류 결과를 검증해 상세 조회, 비교, 추천 경로를 결정합니다. 작품을 순번으로 지칭하면 직전 표시 목록을 기준으로 대상을 확인하고 사용자가 지정한 순서를 유지합니다.

### 3. SQL 기반 RAG와 개인화

검색 증강 생성(RAG)은 질문에 필요한 자료를 먼저 검색하고 그 결과를 모델에 제공하는 방식입니다. Recommend AI는 MySQL에서 요청 조건에 맞는 작품을 검색한 뒤 사용자 반응을 반영해 후보 순위를 조정합니다. 이 후보 정보가 모델이 추천 이유를 작성할 때 사용하는 근거가 됩니다.

### 4. 도구 호출과 응답 검증

모델은 필요할 때 후보 작품의 좋아요·싫어요·찜 상태를 확인하는 도구 호출을 요청합니다. 서버가 허용된 읽기 전용 도구를 실행하므로 모델에 데이터베이스 접근 권한을 줄 필요가 없습니다. 서버는 생성된 답변의 작품 ID와 근거를 검색 결과에 대조합니다.

### 5. SSE 진행 상태와 대화 저장

서버는 처리 중 SSE(Server-Sent Events)로 진행 상태를 알립니다. 검증을 마친 질문과 답변을 한 쌍으로 저장한 뒤 `completed` 이벤트에 완성된 답변을 담아 보냅니다. 새로고침하면 React가 저장된 메시지를 다시 조회합니다.

## 발표와 시연에 활용할 자료

- **시연 순서** — 동명 작품 조회 → 2번과 1번 비교 → 영화 세 편 추천 → 새로고침 후 메시지 순서 확인
- **설계 포인트** — 모델은 자연어 해석과 추천 이유 생성을 담당하고, 서버는 접근 권한과 작품 식별, 검색, 검증, 저장을 담당합니다.
- **검증 범위** — [백엔드 README](../../README.md)에 기록된 모의 모델 회귀 테스트와 실제 모델 시연 결과를 구분해 인용합니다. 이 자료 작성 시점에 추천 정확도나 비용 절감률을 별도로 측정하지 않았습니다.

## 기술 스택과 구현 위치

- 화면과 통신 — React, REST API, SSE
- 서버와 인증 — Spring Boot, Spring Security, JWT
- 데이터와 AI — JPA, MySQL, OpenAI API, SQL 기반 RAG, Tool Calling
- 코드 — [ConversationService](../../src/main/java/com/example/recommend/chat/service/ConversationService.java) · [ChatRouter](../../src/main/java/com/example/recommend/chat/service/ChatRouter.java) · [ConversationStreams](../../src/main/java/com/example/recommend/chat/service/ConversationStreams.java) · [ChatHistoryStore](../../src/main/java/com/example/recommend/chat/service/ChatHistoryStore.java)
