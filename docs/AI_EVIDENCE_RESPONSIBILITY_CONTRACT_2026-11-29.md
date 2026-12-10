# 서버 구조 검사와 모델 의미 근거의 분리 계약

2026-11-29 KST. `OFFLINE_EVIDENCE_RESPONSIBILITY_V1`은 공개 개발 자료와 합성 응답을 위한 테스트 전용 계약이다. 제품 서비스, SDK transport, 새 유료 실행 경로에는 연결하지 않았다. 기존 `EvidenceSingleQuoteProtocol`/평가 실행기/원장/정책/결과는 수정하지 않는다.

## 관찰과 설계 결정

기존 union은 `RecommendationCriteria`의 구조 조건을 검사하지만, 모델 지시는 전체 요청의 `SUPPORTED`에 텍스트 인용을 요구한다. 허용 인용 필드는 TITLE/GENRES/OVERVIEW로, 구조화된 `type`이나 시간을 직접 인용할 수 없다. 실제 D15의 12후보는 MOVIE/허용 장르/공포 제외 조건을 만족하지만 4개 지지·8개 보류가 기록됐다. 이는 계약 책임을 분리할 동기이며, 새 의미 정답이나 모델 정확도 측정이 아니다.

기존 프로토콜을 바꾸면 이미 실행한 유료 계획과 원장의 binding이 깨진다. 따라서 `src/test`에 별도 계약을 추가했다. 새 계약은 이전 context를 입력으로 받되 원문·전체 추출 조건·후보 순서/ID·공개 snapshot을 유지하고, 별도 protocol/fingerprint를 만든다. 개별 작품·질문에 대한 예외는 없다. D15 ID는 공개 재생 테스트의 관찰 확인에만 사용한다.

## 책임 표

| 조건 | 책임 | 확인 범위 |
| --- | --- | --- |
| MEDIA | 서버 | `type`과 요청 유형 일치 |
| GENRE_ANY/ALL/EXCLUDE | 서버 | 기존 canonical 장르 규칙. 제외는 빈 장르로 통과하지 않음 |
| YEAR_MIN/MAX | 서버 | 유효 공개 날짜와 포함 경계. 미상은 통과하지 않음 |
| MINUTES_MIN/MAX | 서버 | MOVIE 전체 길이, 1..1440의 등록값과 포함 경계 |
| EPISODE_MINUTES_MIN/MAX | 서버 | TV 대표 회차 길이. 전체 시리즈 길이는 보장하지 않음 |
| REFERENCE / TITLE_EXCLUDE / 신뢰된 onlyIds·excludedIds | 서버 | 서버가 해석한 공개 ID 범위와 제목 제외. 참조 누락 차단 |
| TOPIC / SETTING | 모델 | 주제·배경·주체·관계·부정·시간/공간 범위·중심성의 가시 근거 |
| MOOD / SITUATION | 모델 | 주관적 적합성 해석. 구조 검사로 자동 인증하지 않음 |
| ORDER | 순위 의도 | 기존 유효 시간 조건은 서버가 검사. 최단/최신의 전역 최적성은 인증하지 않음 |
| AVOID / UNVERIFIABLE | 차단 | 현재 allowlist에 없는 부재/안전 보장을 추측해 통과시키지 않음 |

Kind 분기는 exhaustive switch다. 새 Kind 추가 시 책임을 정해야 컴파일된다. 서버 검사는 기존 `RecommendationCriteria.matches/clarification`을 재사용하되 의미 그룹은 구조 predicate에서 제거한다. 의미 발견용 단어 일치는 관계/중심성의 증명이 아니다. RAG에서 검색은 후보를 찾는 단계이고, 의미 근거 평가는 그 후보가 요청에 맞는지 해석하는 별도 단계다.

## 요청과 결과

새 요청은 전체 원문, 원래 조건과 각각의 책임, 모델 의미 그룹, 서버 검사 영수증, 신뢰된 ID 범위, 공개 후보 snapshot, 부모 fingerprint, 별도 instruction을 담는다. 이 전체 직렬화가 새 fingerprint에 묶인다. 서버 결과는 `PASS_FOR_EXTRACTED_PREDICATES`이며 모델 응답에 구조 판정 필드를 허용하지 않는다.

1. 의미 그룹이 없으면 `SERVER_ONLY_EXTRACTED_CRITERIA`다. provider 호출이나 인용을 요구하지 않고 서버가 `semanticDecision=NOT_REQUESTED`/`modelDeclaration=null`을 기록한다. 이 모드에서 모델 응답과 모델 schema 생성은 거절한다.
2. 의미 그룹이 있으면 `MODEL_SEMANTIC_REQUIRED`다. 모델은 `semanticDecision`, `scope`, 이유, 인용, 모든 그룹별 관계·중심성을 반환해야 한다. 원문에 남은 미추출 의미도 전체 의미 scope 판단에 포함한다. 그룹이 모두 지지되어도 원문의 잔여 의미가 불명확하면 전체 의미 판정은 보류할 수 있다.
3. `SUPPORTED`에는 COMPLETE scope, 모든 그룹의 지원, 해결된 관계/중심성, TITLE 또는 OVERVIEW 인용이 필요하다. `CONTRADICTED`에도 텍스트 인용을 요구한다. GENRES만으로 의미 지원/모순을 입증하지 않는다. 부재는 반증이 아니며 주체의 존재만으로 시간·공간·부정 관계를 반증하지 않도록 지시한다.
4. UNKNOWN/INSUFFICIENT_EVIDENCE는 UNCERTAIN scope이며 무인용 보류가 가능하다. 지원·모순의 해석이 실제 인용으로부터 성립하는지는 이 결정적 validator가 인증할 수 없다.

구조 전용 모드의 `NOT_REQUESTED`는 **추출된 조건에 의미 그룹이 없다는 뜻**이다. 원 자연어의 조건 추출이 완전하다거나 그 질문의 의미를 전부 검증했다는 뜻이 아니다. 모든 결과는 `wholeRequestVerified=false`, `applicationEligible=false`, `meaningCertified=false`, `semanticQuality=UNJUDGED`다. 사람 검토는 계속 0/2다. 구조-only를 전체 자연어 합격으로 사용하려면 별도의 추출 완전성/요청 범위 수용이 필요하다.

서버는 응답 처리 직전에 조건·원문·검사 영수증 binding을 다시 만들고, 모든 후보의 공개 snapshot과 구조 predicate를 재검사한다. 후보 하나라도 삭제/변경되면 전체 응답을 거절한다. 응답에는 전 후보 ID와 전 그룹 index가 정확히 한 번씩 필요하다. 중복 JSON key, trailing JSON, 추가 필드, 잘못된 enum/정수, 위조/다중 인용을 거절한다. 인용은 배열당 최대 1개/160 UTF-16, 이유는 400, 응답/요청은 65,536, 질문은 4,096 code points, 후보는 24, 조건은 8 이내다. 서버-only에도 동일 snapshot 재검사를 적용한다.

새 JSON schema는 형식/enum/개수/인용 상한을 표현한다. 전 후보/그룹의 유일성, 정확한 substring, 조건과 snapshot, 선언 간 지원 일관성은 로컬 검증기가 추가로 검사한다. 실제 제공자의 schema 수용과 모델 행동은 이번 범위에서 검증하지 않았다.

## 오프라인 검증

새 테스트는 책임 분류, 구조-only 무인용, 유형/장르/제외/연도/시간 실패와 미상, MOVIE/TV 단위와 경계, 참조/제외, 불가 보장 차단, MOOD/SITUATION·정렬 분리, 혼합 요청, 잔여 의미 보류, schema/인용 상한, 거짓 의미 선언의 비인증, 그룹 완전성, 응답 형식, snapshot/binding/입력 상한을 검사한다.

공개 고정 계획을 재사용해 8사례/73후보/20배치를 재생한다. 빈 후보 D01은 기존 계획의 빈 사례로 유지한다. D15 12후보는 구조 검사 PASS/NOT_REQUESTED, 나머지 61후보는 합성 UNKNOWN으로 계약을 검사한다. 이는 새 모델의 실제 판정도, 기존 8/61/4를 교체한 결과도 아니다. 이전 D15 4/8은 canonical paid 결과를 읽어 관찰 수만 대조하고 원본 해시를 확인한다. Codex 사후 주석은 새 검사의 입력/정답에 사용하지 않는다. 관련 기존 union 회귀의 사후 주석 진단 집계도 의미 합격 근거로 사용하지 않는다. validation24 파일은 SHA-256만 확인하며 질문을 파싱하거나 실행하지 않는다.

실행 명령과 최종 결과·Eclipse 백업/동기화·보존 검증은 `AI_PROGRESS.md`와 `target/evidence-responsibility-contract-20261129/{offline-review,verification}.json`에 기록한다. `offline-review.json`은 양쪽에서 독립 생성한다. 유료 호출/새 예약/서비스 DB 쓰기는 0, 누적 예약 $1.701286200/실청구 UNKNOWN을 유지한다.

## 다음 단일 기능

새 계약의 SDK 요청/응답 직렬화와 구조-only 우회 경로를 **별도 무과금 메모리 transport에서** 연결·검증한다. 기존 유료 실행기는 보존한다. 실제 모델 평가, 독립 의미 검토, 제품 연결은 이 오프라인 계약 합격으로 대체되지 않으며 자동으로 시작하지 않는다.
