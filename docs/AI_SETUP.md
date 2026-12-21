# AI 채팅 실행 설정

기본 실행 방법과 MySQL 설정은 [백엔드 README](../README.md)를 참고하세요. AI 채팅은 서버에서 선택적으로 활성화합니다.

## 서버 설정

IDE 또는 서버 실행 프로세스에 다음 값을 설정합니다.

| 변수 | 용도 |
|---|---|
| `AI_ENABLED` | AI 채팅 사용 여부 |
| `OPENAI_API_KEY` | 서버에서 사용하는 제공자 키 |
| `AI_MODEL` | 사용할 모델 이름. AI 활성화 시 명시해야 합니다. |
| `AI_MAX_INPUT_CHARS` | 질문 길이 한도 |
| `AI_MAX_OUTPUT_TOKENS` | 출력 토큰 한도 |
| `AI_TIMEOUT_SECONDS` | 요청 시간 제한 |
| `AI_MAX_CONCURRENT` | 동시 요청 한도 |
| `AI_REQUESTS_PER_MINUTE` | 사용자별 분당 요청 한도 |
| `AI_GLOBAL_REQUESTS_PER_MINUTE` | 전체 분당 요청 한도 |

키는 서버 환경에만 설정하고 Git이나 프론트엔드에 넣지 마세요. AI를 활성화하면 외부 모델 호출 비용이 발생할 수 있습니다. 지원 범위는 [설정 클래스](../src/main/java/com/example/recommend/chat/config/AiProperties.java)에 정의되어 있습니다.

## 실행과 확인

서버 환경을 설정한 뒤 백엔드에서 `.\mvnw.cmd spring-boot:run`을 실행합니다. 프론트에서 로그인하고 채팅방을 만든 뒤 작품 추천이나 비교를 요청합니다.

[Compose 데모](AI_DEMO_DEPLOY_2026-12-11.md)는 기본적으로 AI를 비활성화합니다. 실제 모델을 사용하려면 데모 안내에 따라 서버 측 키 파일과 모델을 설정하세요. 자동 데모 검증은 실제 모델을 호출하지 않습니다.

[아키텍처](AI_ARCHITECTURE.md)와 [최종 QA 요약](AI_FINAL_QA.md)에서 설계와 검증 범위를 확인할 수 있습니다.
