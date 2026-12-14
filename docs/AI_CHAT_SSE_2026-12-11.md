# 채팅 SSE와 서버 취소 — 2026-12-11

## 구현 범위

React 채팅을 POST SSE로 연결했다. 진행 상태를 즉시 전달하고, 기존 ChatRouter의 구조화 응답·실제 Content ID 검증과 ChatHistoryStore의 트랜잭션 저장이 끝나면 완성된 Turn을 보낸다. 원시 모델 토큰이나 검증 전 JSON을 화면에 보내지 않는다. 기존 `POST /api/chat/rooms/{roomId}/messages` JSON API도 유지한다.

| 요청 | 동작 |
|---|---|
| `POST /api/chat/rooms/{roomId}/streams/{requestId}` | Bearer JWT, JSON `{ "message": "질문" }`, 응답 `text/event-stream` |
| `DELETE /api/chat/rooms/{roomId}/streams/{requestId}` | 같은 JWT/방/요청 범위의 취소. 응답 `{ "cancelled": true/false }` |

requestId는 브라우저에서 생성한 UUID다. 사용자 ID는 요청 본문에서 받지 않고 인증에서 구한다. 소유권·입력·AI 활성 상태는 스트림을 열기 전에 검사한다. 누락/타인 방과 없는 요청은 404이며, 다른 방이나 계정의 UUID로 취소할 수 없다. 응답에는 `Cache-Control: no-store`, `X-Accel-Buffering: no`를 설정한다.

## 이벤트와 저장 규칙

순서는 `started` → `progress`(generating) → 필요시 `heartbeat` → `progress`(saving) → `completed`다. 성공의 completed 데이터는 기존 Turn DTO다. 실패는 안전한 status/code만 담은 `error`, 취소는 `cancelled`로 끝난다. 단말 이벤트를 중복 전송하지 않는다.

- `ChatTurnControl`은 취소 플래그·작업 스레드 interrupt·스레드별 취소 확인을 함께 사용한다. 제공자 코드가 interrupt를 지워도 다음 예산 검사/카탈로그 도구/저장 전에 취소를 확인한다.
- 저장 시작 전에 취소가 이기면 질문과 답변 모두 저장하지 않는다. 저장은 기존 소유권 재검사·스냅샷 충돌 검사·한 트랜잭션을 그대로 사용한다.
- 저장 트랜잭션이 먼저 시작하면 취소는 커밋/롤백을 기다린다. 커밋이 이기면 cancelled=false이며 완료된 두 메시지를 유지한다. 이미 정리된 요청은 404이므로 프런트는 중단 후 기록을 다시 불러온다. 초안은 유지한다.
- 부분 답변 저장, 모델 토큰 delta 공개, 자동 재전송/재접속, Last-Event-ID 재생은 제공하지 않는다. UUID는 활성 요청을 가리키며 완료 이후의 영구 멱등 키가 아니다.

## 제한과 경계

단일 서버 인스턴스의 활성 요청 레지스트리와 대기열 없는 고정 상한 스레드 풀을 사용한다. 상한은 기존 maxConcurrent이며, 같은 방의 SSE는 한 번에 하나다. JSON과 SSE 모두 기존 공통 요청 제한기를 사용한다. 취소 후 제공자 작업이 끝나기 전까지 활성 슬롯을 유지해 취소 반복으로 동시 호출 상한을 우회하지 못하게 한다.

1초 간격 heartbeat로 끊긴 연결을 감지하며 기존 AI timeoutSeconds에서 서버 취소를 요청한다. SseEmitter 자체 제한은 그보다 5초 길다. 브라우저 제한은 65초, 취소 HTTP 제한은 5초다. SSE 파서는 UTF-8/CRLF 분할을 처리하고 전체 1MiB/이벤트 512KiB 상한을 둔다. 프런트는 요청 당시 JWT를 취소에 사용하고, 이전 계정의 늦은 401로 새 계정을 로그아웃시키지 않는다.

서버 취소는 후속 처리와 저장을 차단하고 스레드를 interrupt한다. 현재 동기 SDK 호출의 원격 생성 종료나 과금 취소를 보장하지 않는다. 이미 전송된 외부 요청은 기존 제공자 시간 제한까지 남을 수 있다. 네트워크 단절 감지는 다음 쓰기/컨테이너 통지 시점이며, POST 접수보다 DELETE가 먼저 도착한 경우에는 404와 단절/시간 제한 처리가 가능하다. 취소 확인 전에 이미 커밋된 결과는 기록에서 확인해야 한다. 여러 인스턴스 배포에는 별도 라우팅/분산 취소 설계가 필요하다.

## 검증과 실행

`python -B scripts/check_chat_streams.py`는 고정 캐시 의존성을 대조하고 전체 제품 Java를 별도 target 경로에 컴파일한다. 선택한 8개 회귀 클래스만 실행해 live/evaluation 테스트를 발견하지 않는다. 임시 H2·합성 JWT·가짜 AI·loopback HTTP만 사용하며 앱 설정/운영 DB/제공자 키를 로드하지 않는다. 공유 IDE target/classes는 사용하지 않는다. 결과와 로그는 매번 고유한 `target/chat-sse-20261211/runs/{uuid}`에 남긴다.

작업본과 Eclipse 각각 제품128소스 컴파일, JUnit133 PASS/0실패/0skip, SSE HTTP26요청/60 assertion PASS, 외부 API0. 작업본 결과는 `target/chat-sse-20261211/runs/dcf9a10dc25249e89f8b0fc4c685585d/result.json`, Eclipse는 같은 상대 경로의 `runs/891ceeb63c104e14b6ec68b0e114851e/result.json`이다. 새 HTTP 검사는 진행/완료·heartbeat·소유권/인증·ID 주입·중복 방 요청·기존 JSON API·잘못된 실제 ID 거부·제공자 오류·명시적 취소·interrupt 무시·자동 시간초과·연결 단절·미저장과 저장/취소 경합을 확인한다. 프런트 전체13 suites/106 PASS와 production build PASS다.

최초 로컬 HTTP 시도는 sandbox의 loopback 연결 제한으로 서버 시작 전에 실패했다. 허용된 로컬 테스트 실행에서 재검증했다. 첫 새 파서 테스트는 jsdom crypto 누락으로 실패해 테스트 환경을 보완했다. 통합 실행기의 누락된 테스트 보조 클래스와 실패 호출까지 포함해야 하는 카운터 기준도 수정했다. 최초 로그는 보존한다.

실제 제공자/MySQL/배포 프록시/CORS 통합이나 사람이 판단하는 품질·청구 검사는 이번에 실행하지 않았다. 과거 실제 평가와 봉인 릴리스는 역사적 증거로 보존하며 새 코드의 통과 근거로 재사용하지 않는다. 이전 current-input 고정 검사/유료 계획은 이 소스 변경으로 갱신되지 않는다. 사람의 의미/스타일/스포일러·청구/count 과금·수동 인수는 사용자 담당이며 다음 개발의 선행 조건이 아니다.

Spring의 [MVC 비동기/SSE 문서](https://docs.spring.io/spring-framework/reference/7.0/web/webmvc/mvc-ann-async.html)를 참고했다. Eclipse에는 관련 소스/테스트/실행기/문서만 선택 동기화한다. F5로 새로고침 후 백엔드를 중지하고 다시 실행해야 새 코드가 적용된다. Eclipse 자체 재시작은 필요 없다.
