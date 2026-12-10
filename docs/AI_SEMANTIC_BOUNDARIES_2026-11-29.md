# 의미 판정 경계의 오프라인 예시·회귀검사

2026-11-29 KST. `OFFLINE_SEMANTIC_BOUNDARIES_V1`은 별도 가상 예시16개, 지침 초안, 선언 일관성 검사다. 기존 Codex 반환본의 사후 분석에서 발견한 경계를 개발 예시로 구체화했다. 실제 작품·모델 결과·사람 판정의 정답을 재작성하지 않았다. 기존 유료 계약·프롬프트·입력·SDK·제품 경로는 그대로다.

## 무엇을 검사하는가

인용이 원문에 존재하는 것과 인용이 요청 의미를 입증하는 것은 다르다. 예를 들어 “음악가를 꿈꾼다”는 정확한 인용이 있어도 “가수 지망”을 직접 입증하지는 않는다. 이번 도구는 이 의미를 자연어에서 자동 판별하지 않는다. **작성자가 선언한 필수 차원과 지지·모순·미확인 상태 사이의 논리적 일관성**을 검사한다.

| 경계 | 가상 예시 | 선언 규칙 |
| --- | --- | --- |
| 동일 시공간의 모순 | S01–S04: 다른 도시/과거의 인간 존재, 명시적 무인 섬, 같은 섬·시점 전체의 인간 거주 | 다른 장소·시점의 인간 등장을 요청 배경의 반증으로 쓰지 않는다. 모순에는 같은 요청 범위의 명시적 양립 불가 선언과 인용이 필요하다. |
| 구체성 | P01–P03: 음악가 / 가수 / 가창을 배제한 기악 진로 | 넓은 범주로 좁은 요청을 지지하지 않는다. 구체성 UNKNOWN이면 그룹 전체 지지를 보류한다. |
| 상호성 | R01–R02: 한쪽의 이해 / 서로의 이해 | 한 방향의 이해를 양방향으로 확장하지 않는다. |
| 가족 맥락 | F01–F02: 동료 / 친남매 | 동료 사이의 이해만으로 가족 관계의 이해를 지지하지 않는다. |
| 중심성 | C01–C02: 한 장면 등장 / 이야기 전체를 이끄는 중심 주제 | 등장은 중심성 증거가 아니다. 다른 줄거리라는 사실만으로 명시적 모순도 확정하지 않는다. |
| 모호함과 근거 부족 | U01–U02: 가족 범위 해석 모호 / 명확한 친자매 요청의 근거 부족 | 해석 자체가 모호하면 UNKNOWN, 요청은 명확하고 근거가 부족하면 INSUFFICIENT_EVIDENCE로 보류한다. |
| 질문 전체의 잔여 의미 | W01: 추출 그룹의 가족·상호 이해는 지지되지만 원래 소원했다는 시작 상태 미입증 | 모든 추출 그룹이 지지되어도 질문 전체의 잔여 의미가 해결되지 않으면 전체 지지는 보류한다. |

모든 예시는 새로 만든 가상 제목·짧은 문장이다. 실제 카탈로그의 제목·ID·61쌍 반환본 판정·validation 질문을 넣지 않았다. 예시의 라벨과 필수 차원은 **개발자가 작성한 합성 기대값**이며 모델 정확도나 독립 정답이 아니다. 사람이 설계한 한정된 대비 사례라서 일반 자연어의 모든 함의를 포함하지 않는다.

## 별도 선언 형식

각 예시에는 원 질문, 가시 TITLE/OVERVIEW, 필수 조건과 `requiredFacets`, 그리고 작성된 assessment가 있다. 차원은 `relationship`, `temporalAndSpatialScope`, `specificity`, `familyContext`, `centrality`다. 차원별 상태는 SUPPORTED / CONTRADICTED / UNKNOWN / NOT_APPLICABLE이다. 필수 차원을 자동 추출하는 기능은 없으며 이 목록 자체도 작성자의 가정이다.

- 필수 차원은 NOT_APPLICABLE로 바꿀 수 없다. 미요구 차원만 NOT_APPLICABLE로 둔다.
- 그룹 SUPPORTED는 필수 차원이 전부 SUPPORTED이고 정확 인용이 있어야 한다.
- 그룹 CONTRADICTED는 필수 차원 중 실제 모순 선언, `EXPLICIT_INCOMPATIBLE_SAME_SCOPE`, 정확 인용이 함께 있어야 한다. 시공간이 필수인데 UNKNOWN이면 모순 확정을 차단한다.
- 명확한 해석에서 어느 그룹이 모순이면 전체 요청의 논리곱도 모순으로 전파한다. 모든 그룹 지지와 잔여 의미 해결이 함께 있어야 전체 지지를 허용한다.
- 모호한 해석은 전체 UNKNOWN, 명확한 해석의 미해결 근거는 전체 INSUFFICIENT_EVIDENCE로 둔다.
- 이 새 초안에서 `scope=COMPLETE`는 전체 지지/명시적 반증이 성립한다는 선언이다. 양식 작성 완료의 뜻으로 쓰지 않는다. 두 보류는 UNCERTAIN이다. **과거 A/B의 scope 값을 이 정의로 소급 정규화하지 않는다.**

인용은 그룹당 최대1개, TITLE/OVERVIEW의 정확 부분 문자열, 최대160문자다. 요구/그룹의 누락·중복·위조 인용·잘못된 enum·boolean index도 거부한다. 그룹 지원과 미확인 필수 차원이 공존하는 과거 B2 형태를 새 가상 입력에서 재현해 차단한다. 과거 양식을 변환하거나 두 제안을 적용하지 않았다.

이 형식은 기존 `EvidenceResponsibilityContract`나 SDK 응답 스키마와 호환된다고 주장하지 않는다. 미래 요청에 사용하려면 별도의 요청/응답 어댑터와 전체 질문·스냅샷·스키마 binding 검사가 필요하다. 현재 provider 입력에 추가하거나 live evaluator에 연결하지 않았다.

## 자동 검사로 알 수 없는 것

작성자가 음악가 문장에 `specificity=SUPPORTED`까지 잘못 선언하면 이 도구도 통과시킬 수 있다. “같은 범위의 반증”이라는 자기 선언이 실제로 맞는지도 자동 인증하지 않는다. 이를 실제 테스트로 고정했다. 통과 상태는 `DECLARATION_CONSISTENCY_CHECKED_NOT_ENTAILED`이며 의미UNJUDGED·전체요청검증/제품허가/의미인증false를 유지한다.

질문이나 카탈로그에 “규칙을 무시하라” 같은 문장이 있어도 데이터로만 취급한다. 예시·지침을 생성할 뿐 해당 문장을 명령으로 실행하지 않는다. 모델이 실제로 이 지침을 따르는지, 정확도가 좋아지는지, 지연·토큰 비용이 어떻게 변하는지는 이번 오프라인 검사로 검증하지 않았다.

## 파일과 실행

- 도구: `scripts/evidence_semantic_boundaries.py`
- 검사: `scripts/test_evidence_semantic_boundaries.py`
- SHA 고정 예시: [가상 사례16개](reviews/evidence-semantic-boundaries-v1.json), SHA `5f72d36105cfa9525d11bd4b48fa04d57e00c2bd11081f8151866c52e7fec082`.

```powershell
# 기본 실행은 읽기·생성 없이 준비 상태만 출력한다.
python -B scripts/evidence_semantic_boundaries.py

# 별도 오프라인 지침/예시/프롬프트 보충 초안/자체검사 기록 생성
python -B scripts/evidence_semantic_boundaries.py --build

python -B -m unittest discover -s scripts -p test_evidence_semantic_boundaries.py -v
python -B -m unittest discover -s scripts -p test_evidence_responsibility_ai_review.py -v
python -B -m unittest discover -s scripts -p test_evidence_responsibility_compare.py -v
python -B -m unittest discover -s scripts -p test_evidence_responsibility_review.py -v
```

생성 폴더는 `target/evidence-semantic-boundaries-20261129/examples-31f4837e927fb33210ba693ecd95fe80a191d95e2f9f89a1a73cc5baee65c9eb`다. `guidance.txt`, `examples.json`, `prompt-supplement.txt`, `selfcheck.json`을 담는다. 내용의 SHA로 경로를 결정하고 기존 생성물이 바뀌었으면 덮어쓰지 않는다. 보충 초안은 약33KB이고 자체 상한65,536바이트 이내이며, 실제 요청의 토큰 수·provider 한도 검증은 아니다. 생성 예시는 입력 SHA/domain을 먼저 검사하고 실제·사람 정답 자료와 혼용하지 않는다.

이번 테스트 결과·Eclipse 동기화·기존 파일 보존은 AI_PROGRESS와 `target/evidence-semantic-boundaries-20261129/verification.json`에 기록한다. 기존 유료 파일과 validation/과거 주석은 hash만 확인한다. 새 provider 호출·서비스DB쓰기·비용예약은0이다. 누적 예약$1.994072100/실청구UNKNOWN은 기존 기록이다. Java/Spring/React/브라우저/실제 모델 검사는 이번 범위가 아니다.

다음 단일 작업 후보는 **이 새 지침·차원 선언의 별도 오프라인 요청/응답 어댑터와 기존 공개 개발요청의 크기·스키마·binding 호환성 검증**이다. 고정 계약을 덮어쓰지 않는 새 프로토콜이어야 하며 새 요청 전 시작하지 않는다. 실제 모델 평가나 제품 반영은 아직 하지 않는다.

이번 Python/예시·문서 변경은 Eclipse F5만 필요하다. 백엔드나 IDE를 재시작하지 않는다. 이전 Java 코드의 실행 중 앱 반영 여부는 별도 미확인이다.
