# 외부 작품 관람평 후속 질문: 오프라인 계약 점검

2026-12-02 KST. `PASS_CONTRACT_AUDIT_WITH_GAPS`. 실제 제공자 응답의 정확도나 기존 A3 실패 해결을 인증하지 않는다. 제품 main·기존 schema·분류 지침·frozen guard·승인·잠금은 변경하지 않았다.

## 범위와 재현

`ExternalReviewContractAuditTest`는 실제 OpenAI Java SDK를 소유한 loopback HTTP 서버에 연결한다. 고정된 합성 응답 14개로 전송 지침/schema → 실제 `OpenAiClient.classify`/`ClassifierPlan.parseProvider` → `ChatRouter`의 외부 상세 호출 여부를 검사한다. 마지막 외부 상세 서비스는 mock이다. 실제 검색·저장·원문 지지 검증은 이 감사의 범위 밖이다. 별도 4개 도메인 설정도 실제 SDK 요청에서 지침을 관찰한다. 키는 고정 합성 문자열이며 사용자 환경 설정을 조회하지 않는다.

Python 3개 검사는 Java가 보낸 실제 schema를 기존 로컬 Ajv 6.12.6으로 검증하고, 동일 합성 응답을 변경하지 않은 `bridge.classifier`/안전 진단에 대조한다. Ajv는 일반 JSON Schema 검사이며 제공자 schema 부분집합 수용 인증이 아니다. 중단된 유료 13파일은 본문을 파싱하지 않고 해시로 보존 확인한다. Eclipse에서도 유료 증거 확인은 원래 작업본의 단일 canonical 경로를 읽는다.

```powershell
.\mvnw.cmd -o -q '-Dtest=ExternalReviewContractAuditTest,ClassifierPlanTest,ExternalFollowupRouterTest,ExternalResearchEnrichmentTest,OpenAiClientTest' test
python -m unittest discover -s scripts -p test_external_review_contract_audit.py -v
```

Python은 위 Java 생성물이 선행되어야 한다. Node와 `C:/Users/jaehyeon/recommend-front/node_modules/ajv`의 기존 설치를 사용하며 다운로드/설치하지 않는다. 산출물은 각 checkout의 `target/external-review-contract-audit-20261202/{java-matrix,instruction-observations,contract-comparison}.json`이다. 새 테스트는 일반 애플리케이션 실행 경로나 유료 진입점에 연결되지 않는다.

## 확인된 차이

| 경계 | 확인 결과 | 의미 |
| --- | --- | --- |
| 분류 지침 ↔ 외부 연구 | 활성 예외는 흥행/관람평 대상을 `ONE identifiable catalog work`로 표현하고, TMDB_EXTERNAL 안내는 `follow-up metadata`를 명시한다. 제품은 `supplementExternal`을 통해 외부 연구도 지원한다. | 정적 지원 범위 문구 불일치다. 실제 모델이 이 문구 때문에 실패했는지는 미확인이다. |
| 도메인 설정 ↔ 분류 예외 | `pedia.watcha.com`만 설정하면 REVIEW 도메인이 있고 `kobis.or.kr`만 설정하면 TREND 도메인이 있지만, 분류 예외 블록은 `KoreanOttSources.domains`가 비지 않을 때만 추가된다. `namu.wiki`는 예외가 추가된다. | 관람평·흥행 전용 출처 설정에서 제품 기능과 분류 안내가 어긋난다. 기존 실제 실행의 도메인 설정에서 이 문제가 발생했다고 주장하지 않는다. |
| schema ↔ 파서 | 참조와 `media=TV`의 조합, title과 reference의 동시 지정은 schema상 허용되지만 `ChatIntent`의 교차 필드 검증에서 거부된다. boolean referenceTurn은 schema·파서 모두 거부한다. | Structured Outputs는 허용 구조를 제한한다. 서버의 의미·교차 필드 검증도 계속 필요하다. |
| 제품 ↔ 고정 가드 | 단일 외부 작품의 `(turn=1, position=0)`과 명시적 `(1,1)`은 같은 서버 참조로 라우팅된다. A3 frozen 가드는 `(1,0)`만 허용한다. | 합법적인 제품 표현이 고정 기대값과 다를 수 있다. 기존 가드는 완화하지 않았다. |
| 대화 문맥 ↔ 고정 가드 | 합성 문맥에 중간 assistant가 있으면 `(2,0)`도 제품이 올바른 외부 작품으로 해석한다. A3 가드는 turn=1만 허용한다. 실제 A3 문맥을 재현한 사례가 아니다. | turn 숫자의 의미는 assistant 메시지 순서에 따른다. 합성 turn=2를 실제 실패 원인으로 단정할 수 없다. |
| 가드 ↔ 서버 참조 보안 | 복수 후보/텍스트뿐인 합성 문맥의 `(1,0)`은 JSON 가드를 통과하지만 제품은 상세를 호출하지 않는다. 없는 turn·범위 밖 position·외부 RATIONALE도 호출하지 않는다. | 고정 가드는 정해진 시나리오 문맥을 전제한다. 실제 서버 metadata·모호성 검증을 대체하지 않는다. |

14개 중 schema 수용 13/거부 1, 제품 파싱 수용 11/거부 3, 외부 상세 호출 4/미호출 10이다. frozen 가드 통과 4/거부 10이다. 숫자는 서로 다른 계약의 합성 관측이며 모델 성공률·제품 정확도가 아니다. A4의 canonical DETAIL은 흥행 질문을 유지해 외부 상세로 전달된다. 연구 목적 선택/출처·동일성·비공개 정보 제외는 기존 `ExternalResearchEnrichmentTest` 10개로 별도 회귀 확인한다.

## 검증 및 보존

작업본/Eclipse 각각 Java 63개(신규 2 + 관련 회귀 61), Python 58개(신규 3 + 기존 55) PASS, failure/error/skip 0. 독립 생성한 지침 관측·계약 대조 JSON은 객체 비교에서 동일하다. SDK 합성 응답의 JSON 문자열 내부 키 순서는 JVM마다 다를 수 있어 matrix 전체는 바이트 동일성을 주장하지 않으며, 해당 합성 JSON을 파싱한 구조 비교로 동일함을 확인했다. 외부 API 사용량·실청구와 무관한 검사다.

작업본/Eclipse 결과와 동기화·보존 확인은 `final-verification.json` 및 최신 `AI_PROGRESS.md`에 기록한다. 최초 제한 환경 실행은 loopback 권한으로 실패하여 로컬 테스트 권한으로 재실행했다. 새 도메인 fixture의 빈 목록은 기존 `allowedDomains` 계약에 맞지 않아 비지원 `example.invalid`로 수정했다. Java 생성 전 Python 1회는 선행 산출물 부재로 실패했으며 생성 후 재실행했다. Eclipse에서 Ajv를 잘못된 sibling 경로로 찾던 문제도 기존 canonical 프런트 설치 경로를 사용하도록 수정했다. 이 오류들을 제품 실패로 집계하지 않는다.

추가 OpenAI/TMDB/서비스 MySQL 호출·새 승인·예약·유료 재시도·기존 원장 재개는 없다. 기존 1회 승인은 소비됐고 $0.29 예약/실청구 UNKNOWN 상태를 유지한다. 전체 11턴 실제 통합은 여전히 미완료다. 과거 실제 A3의 원본 분류 JSON/불일치 필드는 보존되지 않아 원인을 복원할 수 없다.

## 다음 단일 작업

새 요청에서 분류 지침의 외부 작품 연구 범위와 목적별 도메인 활성 조건을 제품 지원 범위에 맞추는 작은 수정 및 오프라인 회귀를 진행한다. 보안·불확실성 안내·참조 규칙·요청/비용 한도를 유지하고 frozen guard는 그대로 둔다. 제품 소스가 변경되면 기존 immutable 실행 준비 핀은 더 이상 현재 제품을 인증하지 않으므로 이를 명시하고 과거 핀을 덮어쓰지 않는다. 유료 재실행 준비/승인은 별도 범위이며 자동 진행하지 않는다.

이번에는 Eclipse F5만 필요하고 백엔드는 꺼도 된다.
