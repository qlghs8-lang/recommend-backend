# 목적별 외부 작품 연구 분류 지침 수정

2026-12-02 KST. 제품 분류 지침과 목적별 검색 출처 활성 조건을 수정했다. 실제 모델 품질이나 과거 A3 실패 원인의 해결을 인증하지 않는다. 유료 호출은 하지 않았다.

## 변경 내용

`OpenAiClient.classifyIntent`가 서버의 기존 `ResearchSources.domains` 정책으로 OTT_KR, REVIEW_KEYWORDS_KR, TREND_KR 사용 가능 여부를 각각 계산한다. 웹 기능이 켜지고 해당 목적의 허용 출처가 있을 때만 그 목적의 DETAIL 예외를 안내한다. 관람평·흥행 안내가 OTT 출처에 종속되던 조건을 제거했다. 기본 웹 비활성 설정·빈 출처·비지원 출처에는 연구 예외를 추가하지 않는다.

| 허용 출처만 설정한 경우 | OTT | 관람평 | 흥행/화제성 |
| --- | --- | --- | --- |
| pedia.watcha.com | 꺼짐 | 켜짐 | 꺼짐 |
| kobis.or.kr / kofic.or.kr | 꺼짐 | 꺼짐 | 켜짐 |
| tv.apple.com | 켜짐 | 꺼짐 | 꺼짐 |
| namu.wiki | 켜짐 | 켜짐 | 꺼짐 |
| netflix.com | 켜짐 | 꺼짐 | 켜짐 |

표는 웹 기능이 켜진 경우다. 공통 안내는 카탈로그 및 TMDB_EXTERNAL의 확정 가능한 한 작품을 명시한다. 외부 참조의 메타데이터와 활성화된 공개 연구를 안내하되, 카탈로그 ID 생성·개인 반응·추천 이유 조회는 허용하지 않는다. 모든 assistant 메시지를 세는 turn/position 규칙, 복수 작품 모호성, locator 없는 경우 CLARIFY, 지역·기간·출처 검증, 재생/요금/전체 순위 확정 금지는 유지한다.

분류 프롬프트는 모델에 허용 작업을 설명한다. schema와 서버 파서는 실행 가능한 구조와 참조를 검증한다. 이번 수정은 안내와 활성 조건만 바꾸며 schema·파서·라우터·검색 증거 정책·모델·SDK·토큰/시간/호출/비용 한도는 바꾸지 않는다. JSON schema로 표현하지 않은 업무 규칙을 서버에서 계속 검증하는 것은 [공식 Structured Outputs 지침](https://developers.openai.com/api/docs/guides/structured-outputs?api-mode=responses)의 경계와 일치한다. 프롬프트 변경의 실효성은 별도 평가가 필요하다. [공식 프롬프트 지침](https://developers.openai.com/api/docs/guides/prompt-engineering?api-mode=responses)을 함께 검토했다.

## 검사

새 `ResearchClassifierInstructionsTest`는 실제 OpenAI Java SDK를 소유한 loopback HTTP 서버에 연결하고 고정 합성 응답만 사용한다. 외부 제공자 연결이나 환경 키 조회는 없다.

- 출처 8조합 × 웹 켜짐/꺼짐 × 카탈로그/외부 서버 참조 = 32개 실제 전송 요청을 8개 parameterized 검사로 확인한다.
- 기본 비활성·빈 출처에서 사용자 텍스트가 서버 참조/연구 안내를 만들지 않는 경우를 1개 추가 검사로 확인한다.
- 합성 DETAIL/ANY/referenceTurn=1/referencePosition=0 파싱, 외부 서버 참조 라우팅, 개인 반응/카탈로그 조회 미호출, strict schema/store=false/도구 미설정·기존 800 출력 한도·사용량 집계를 확인한다. 합성 응답의 성공은 실제 모델이 올바른 route를 선택한다는 뜻이 아니다.
- 기존 OpenAiClient 41, ClassifierPlan 6, ExternalFollowupRouter 4, ExternalResearchEnrichment 10, ExternalFollowupAcceptance 1개를 함께 실행한다. 마지막 검사는 실제 HTTP/JWT/히스토리와 독립 H2를 사용하며 AI·TMDB·웹 결과는 합성이다. 서비스 MySQL은 사용하지 않는다.

```powershell
.\mvnw.cmd -o -q '-Dtest=ResearchClassifierInstructionsTest,OpenAiClientTest,ClassifierPlanTest,ExternalFollowupRouterTest,ExternalResearchEnrichmentTest,ExternalFollowupAcceptanceTest' test
```

작업본/Eclipse 각각 Java 71개(신규9+기존62) PASS, 실패/오류/skip0. Python/프런트는 변경하지 않아 이전 검사를 반복하지 않았다. 선택 동기화·백업·보존 확인은 최신 AI_PROGRESS 및 `target/research-classifier-scope-fix-20261202/final-verification.json`에 기록한다. 이전 감사 보고서는 수정 전 관측으로 보존하며 해당 감사 생성물에 새 결과를 덮어쓰지 않는다. 로그의 제공자 오류/타임아웃 WARN은 기존 합성 실패 검사의 기대 동작이다.

## 과거 실행 준비와 실제 검증의 경계

제품 소스 변경 후 구 driver 및 diagnostic driver의 `check`는 `PREPARATION_DRIFT_NO_AUTOMATIC_REPIN`으로 차단된다. 이는 현재 제품을 과거 준비 핀으로 실행하지 못하게 하는 정상적인 차단이다. 과거 manifest·승인·유료 13파일·run.lock은 보존하며 다시 핀하지 않는다. frozen driver 자체 8소스와 226개 중 224개 bytecode는 그대로이고, OpenAiClient 및 그 컴파일러 생성 $1 class의 2개 bytecode만 변경된다. schema·frozen classifier 기대값을 완화하지 않았다.

과거 실제 A3 분류 JSON/불일치 필드는 없으므로 이번 정적 수정이 그 실패를 해결했다고 단정할 수 없다. 실제 미실행 8사례·원문 지지·전체 11턴 성공은 여전히 미확인이다. 기존 1회 승인은 소비됐고 미확정 예약 $0.29/실청구 UNKNOWN을 유지한다. 추가 승인·예약·재개·재시도·유료 실행은 없다.

다음 단일 작업은 수정된 제품의 고정 11턴을 위한 별도 오프라인 통합 회귀 연결과 현재 소스에 맞는 준비 범위 정리다. 과거 준비/승인 재사용이나 새 유료 실행은 포함하지 않는다.

## 사용자 작업

Eclipse에서 프로젝트 F5로 새로고침한다. 변경 적용 후 앱을 확인하려면 RecommendApplication을 실행한다. 이미 실행 중이면 중지 후 다시 실행해야 한다. Eclipse 자체 재시작이나 계정/키 재설정은 필요 없다. 이번 오프라인 작업 동안 사용자의 백엔드는 꺼 두어도 된다.
