# 격리 릴리스 H2·가짜 AI 채팅 스모크

`isolated_chat_smoke.py`는 기존 독립 릴리스와 fresh reader를 사용한다. `scripts/java/IsolatedChatSmoke.java`만 별도 target run에 컴파일하고, 릴리스의 실제 ConversationService/ChatRouter/ChatHistoryStore/검색·도구·JPA 저장소를 최소 Spring 컨텍스트로 조립한다. 제품 Java·기존 계약/작성기/reader/bootstrap·봉인 릴리스는 변경하지 않는다.

## 검사 내용

합성 계정2개와 카탈로그 작품1개를 고유한 H2 메모리 DB에만 저장한다. DataSource URL은 코드 내 `jdbc:h2:mem:isolated_chat_<UUID>`이며 외부 입력으로 바꿀 수 없다. create-drop 테스트 스키마를 사용하며 JVM 종료와 함께 메모리 DB가 사라진다. 기존 application.properties/.env/launch 설정을 읽거나 서비스 DB에 연결하지 않는다.

테스트 설정은 Spring Data가 제공하는 EntityManager와의 주입 충돌을 피하도록 자체 공유 EntityManager에 Primary를 지정한다. 서비스와 실제 트랜잭션 프록시는 사용하되 AiConfig/SDK/웹 서버/운영 Application main은 로드해 기동하지 않는다. AiProperties의 enabled는 가짜 AI에만 적용하는 테스트 객체이며 실제 키/모델을 사용하거나 런타임 설정을 활성화하지 않는다.

7개 시나리오는 다음을 확인한다.

1. 다른 사용자의 기록/질문/삭제는404이며 AI를 호출하지 않는다.
2. SQL에서 찾은 실제 합성 Content ID를 도구로 읽고, 서버가 렌더링한 추천 텍스트·카드와 사용자/답변2개를 저장한다.
3. 후속 질문에 앞선 문맥3개가 전달되고 기록4개가 보존된다.
4. 명시한 ID의 상세는 카탈로그에서 렌더링하고 추천 생성 없이 기록6개가 된다.
5. 가짜 AI가 반환한 허위 ID는502로 거부하며 기록6개를 유지한다.
6. 가짜 AI의503 실패도 부분 저장 없이 기록6개를 유지한다.
7. 소유자의 삭제 후 방은404가 되고 계정/카탈로그는 그대로다.

가짜 AI는 분류와 추천 시 트랜잭션이 열려 있지 않은지도 검사한다. 모델 텍스트를 실제 모델 품질로 판정하는 검사는 아니다. HTTP/JWT/컨트롤러/브라우저 경계는 다음 기능이다.

## 입력·실행 경계

API는 정확한 `enabled=True`와 manifest/계획/receipt/새 검사기 소스의 SHA를 요구한다. CLI는 비활성이다. 전후 reader는 각각 두 pass로 현재 소스/JAR/JDK/릴리스 bytes를 검사하며, 자식 실패에도 후행 검토를 시도한다. 새 run은 고정 target 아래 UUID로 배타 생성하고 실패 산출물도 보존한다.

classpath는 새 harness 클래스와 검증된 릴리스 classes/순서 있는 JAR뿐이다. javac source path를 빈 directory로 고정해 원본 소스 fallback을 막는다. JVM은512MiB heap, javac30초/Java60초 timeout, 환경의 JAVA_TOOL_OPTIONS/JDK_JAVA_OPTIONS/CLASSPATH/PATH 제거, stdout/stderr DEVNULL을 사용한다. 결과 JSON은4KiB 안에서 정확한 schema/타입으로 검사하며 실패 시 단계·예외 타입만 기록한다.

이번 실행은 Spring의 일반 resource scanning을 사용한다. 따라서 JDK17 src.zip의 JarIndex 파싱 동작을 확인하고, 실행 전에 모든 JAR manifest의 Class-Path/Extension-List를 거부하며 JarIndex는 자기 basename만 참조할 때 허용한다. 실제13개 index가 이 조건을 만족한다. Hibernate의 고정 manifest는162,883bytes여서 manifest 읽기는256KiB까지, index는1MiB까지 제한한다. 전후 reader의 전체 JAR SHA 검사를 유지하므로 계획 변경이나 추가 JAR 경로를 자동 수용하지 않는다.

단계별 시간 제한은 OS I/O 전체를 선점하는 hard deadline이나 OS 네트워크 sandbox는 아니다. 호스트 도구 신뢰·적대적 ABA·마지막 검사 직후 변경·서명/컴파일 출처 attestation의 이전 한계는 유지한다. 서비스 DataSource를 만들거나 실제 provider bean을 구성하는 코드 경로는 테스트 설정에 포함하지 않는다.

## 결과와 다음 작업

새 Python 회귀13개는 mock orchestration과 실제 ZIP 경계 검사다. 기존80개와 합쳐 실행한다. 별도 실제 H2 실행은 양쪽의 보존된 릴리스를 사용하며 실행 결과/시간은 AI_PROGRESS와 이번 target JSON에 기록한다. 초기 EntityManager 중복 주입 실패는 테스트 설정에서 수정했고 실패 run도 보존한다.

성공 상태는 `ISOLATED_CHAT_SMOKE_ONLY`다. executionAuthority=NONE, readAuthorized/paidExecutionApproved/liveReady=false를 유지한다. 현재 소유권·grounding·저장 경로 성공을 운영 승인·실제 모델 품질·전체 앱 성공으로 승격하지 않는다. [남은 작업과 권장 순서](AI_REMAINING_2026-12-11.md)에 별도로 정리했다.
