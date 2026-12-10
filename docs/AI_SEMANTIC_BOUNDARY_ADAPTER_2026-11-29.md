# 의미 판정 경계 — 별도 오프라인 요청·응답 어댑터

2026-11-29 KST. `OFFLINE_SEMANTIC_BOUNDARY_ADAPTER_V1`은 이전 경계 지침을 별도 JSON 요청에 담고 새 차원 선언 응답을 검사하는 오프라인 도구다. 기존 공개 개발17요청/61후보로 재생했다. SDK 클라이언트나 HTTP transport는 없으며 기존 계약·유료 정책·제품 코드를 수정하지 않았다.

## 현재 진행 상태

아래는 `AI_QUALITY_UPGRADE_PLAN_2026-11-25.md`의 **품질 고도화 계획** 상태다.

| 단계 | 상태 |
| --- | --- |
| 1. 데이터 조사·기준 수립 | 완료. 실제 품질 점수는 미측정. |
| 2. 현재 성능·실패 원인 구분 | 사용자 조정 범위에서 완료. 독립평가·품질 합격 요건은 남아 있다. |
| 3. 메타데이터 보강 | 제한28작품 배치 기술완료. 기존468작품 유지, 검색 키워드26·별칭55·시간20반영. 전체 커버리지·모델 품질은 미검증. |
| 4. 검색·추천 순위 개선 | **진행 중.** 실제 개발평가·Codex 반환본 비교·가상 경계 예시·이번 오프라인 JSON 어댑터 완료. 의미 정확도·새 질문 개선·제품 채택 미완료. |
| 5~8. 대화 조건·개인화/피드백·답변/화면·실환경 종합 수용 | 예정. |

이번 작업은 4단계 안의 한 기능이다. 단계4 전체 완료나 실제 모델 성능 향상을 뜻하지 않는다. 기존61쌍의 미해결과 사람0/2·의미UNJUDGED는 그대로다.

## 요청·응답에서 보존하고 검사하는 것

- 고정 계획·공개17wire와 원래 fingerprint를 검사한다. validation24/과거 주석/유료 파일은 hash만 확인하며 판정 입력으로 파싱하지 않는다.
- 원 질문·추출 조건·의미 그룹·serverChecks·후보의 전체 공개 스냅샷·mode를 그대로 보존한다. 모델명·출력토큰상한·store/background/stream=false·service tier도 원래 wire에서 보존한다.
- 새 프로토콜·부모 fingerprint·원 wire SHA·새 지침·차원 정책·응답 스키마 template SHA를 묶어 새 fingerprint를 계산한다. 응답 스키마의 fingerprint enum을 나중에 넣어 순환 해시를 피한다.
- 응답은 새 protocol/domain/fingerprint와 요청 ID·해당 작품 snapshot SHA를 그대로 반환해야 한다. 다른 후보의 유효한 snapshot hash를 끼워 넣어도 거부한다. 누락·중복·외부/boolean ID, 잘못된 그룹·인용·enum·추가필드·JSON 중복키·과대응답을 거부한다.
- 요청·지침·스키마·wire는 원 입력에서 재구성한 값과 대조한다. 호출자가 넘긴 현재 스냅샷 사전도 응답 검사 전후에 비교한다. 이것은 오프라인 사전 검사이며 실제 DB 트랜잭션/실행 앱의 최신성을 검증한 것은 아니다.

원래20계획 중 구조-only3step은 새 의미 요청으로 변환하지 않는다. 이번 어댑터는 이미 의미 요청으로 고정된17개만 검사하며 그3step의 새 우회 실행을 검증했다고 주장하지 않는다.

## 필수 차원의 출처와 한계

이전 가상 예시의 `requiredFacets`는 작성자가 지정한 값이었다. 실제 개발요청에는 그 값을 정답으로 덧붙이지 않았다. 대신 각 원래 의미 그룹의 다섯 차원마다 모델이 다음 적용 여부를 선언하는 새 응답 형식을 사용한다.

| 적용 여부 | 허용 상태·처리 |
| --- | --- |
| REQUIRED | NOT_APPLICABLE 금지. 그룹 지지는 해당 차원의 SUPPORTED가 필요하다. |
| NOT_REQUIRED | NOT_APPLICABLE만 허용한다. |
| UNCERTAIN | UNKNOWN과 전체 AMBIGUOUS 해석·UNKNOWN 보류가 필요하다. |

의미 그룹의 모든 차원을 NOT_REQUIRED로 둔 공허한 지지는 거부한다. 그룹 SUPPORTED와 필수 시공간 UNKNOWN, 같은 범위가 미확인인 CONTRADICTED, 잔여 의미 미해결인 전체 SUPPORTED도 거부한다. 모호함과 근거 부족·새scope 규칙은 기존 경계 검사를 재사용하며 과거 양식을 변환하지 않는다.

**적용 여부 자체는 모델의 자기 선언**이다. 모델이 실제 필수 차원을 잘못 NOT_REQUIRED로 두거나 잘못 SUPPORTED로 선언하면 이 검사도 놓칠 수 있다. 정확 인용·자기 선언·기술적 통과는 자연어 함의의 증명이 아니다. 거짓 지지 선언이 통과해도 `wholeRequestVerified/applicationEligible/meaningCertified=false`, 의미UNJUDGED를 유지하는 테스트가 있다.

## 실행 결과와 호환성 제약

17요청/61후보에 기계적인 합성UNKNOWN 응답을 넣어 전체 재생했다. 모델이 새로 판정한61건이 아니며 실제 반환본·모델 정답으로 사용하지 않는다. `synthetic-replay.json`은 각 batch를 `TEST_SYNTHETIC_NOT_MODEL_OUTPUT`으로 표시한다.

| 측정 | 결과 / 로컬 상한 |
| --- | --- |
| 단일 컨텍스트 최대 UTF-8 bytes | 43,314 / 65,536 |
| 단일 wire 최대 bytes | 89,223 / 262,144 |
| 전체17wire bytes | 1,489,632 / 2,097,152 |
| 합성 응답 최대 bytes | 9,175 / 65,536 |
| 전체 컨텍스트 UTF-16 길이 | **579,407** |
| 기존 SDK의 누적 컨텍스트 UTF-16 상한 | **196,608 — 초과** |

새 별도 JSON 어댑터의 로컬 상한은 통과했지만 **기존 SDK에 직접 연결할 수 없다.** 기존 SDK는 고정 계약을 재구성하므로 새 프로토콜·스키마와 직접 호환되지 않으며 누적 컨텍스트 길이도 기존 상한을 넘는다. 기존 상한을 올리거나 우회하지 않았다. 새 응답의 출력토큰상한4096은 원 wire에서 보존한 값이며 충분성은 실제 토큰화/모델 실행으로 검증하지 않았다.

기존 프런트 설치의 Ajv6.12.6을 명시적으로 지정해 JSON Schema를 독립 검사했다. 17개 schema compile/정상예시17통과, 추가필드·boolean ID·필수차원누락·다른fingerprint의 잘못된 예시68거부를 확인했다. 신규 패키지를 설치하거나 프런트 파일을 변경하지 않았다. provider의 Structured Outputs 스키마 부분집합 수용이나 Java SDK codec 수용을 검증한 것은 아니다. JSON Schema의 shape 검사와 Python의 ID·그룹 집합·스냅샷·선언 규칙 검사를 함께 사용한다.

## 파일·실행·산출물

도구 `scripts/semantic_boundary_adapter.py`, 검사 `scripts/test_semantic_boundary_adapter.py`, 독립 검사 `scripts/check_semantic_adapter_schema.cjs`를 추가했다.

```powershell
# 기본 실행은 원본/평가 데이터를 파싱하거나 산출물을 생성하지 않는다.
python -B scripts/semantic_boundary_adapter.py
python -B scripts/semantic_boundary_adapter.py --build
python -B -m unittest discover -s scripts -p test_semantic_boundary_adapter.py -v

node scripts/check_semantic_adapter_schema.cjs 'C:/Users/jaehyeon/recommend-front/node_modules/ajv' target/semantic-boundary-adapter-20261129/adapter-f308a9613b6b032ce13c51f6892f9f9972f6dbc68b87d1b3442e6f7f1f66e42c/schema-cases.json
```

위 `adapter-*` 폴더의 requests.json / synthetic-replay.json / schema-cases.json / compatibility.json은 내용 해시로 경로를 정하고 덮어쓰지 않는다. 초기 보고서도 보존했다. `target/semantic-boundary-adapter-20261129/{schema-check.json,verification.json}`에 독립 검사와 동기화·보존 영수증을 기록한다. 정확한 테스트 명령·결과는 AI_PROGRESS에 있다. Java/Maven/SDK/실제provider/Spring/React/브라우저/서비스DB 검사는 이번에 실행하지 않았다. 신규 provider/DB쓰기/예약0, 기존 누적예약$1.994072100/실청구UNKNOWN 유지다.

다음 단일 작업 후보는 **입력량을 기존 상한 안으로 제한한 별도 메모리 SDK 어댑터 검증**이다. 지침·예시 구성을 줄인 새 버전을 만들고 핵심 경계·질문·후보를 보존하는지 검사해야 한다. 이번 전체 예시 지침이나 고정 유료 프로토콜을 덮어쓰지 않으며 실제 호출/제품 반영은 자동 시작하지 않는다. 새 요청 전 다음 기능을 시작하지 않는다.

이번 Python/Node·문서 변경은 Eclipse F5만 필요하다. 백엔드/IDE를 재시작하지 않았다. 기존 Java 변경의 실행 앱 반영 여부도 이번에는 확인하지 않았다.
