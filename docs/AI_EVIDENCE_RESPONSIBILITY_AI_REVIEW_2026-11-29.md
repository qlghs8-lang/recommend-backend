# Codex 반환본 오프라인 검증·차이 분석

2026-11-29 KST. 사용자 제공 A/B는 모두 **AI 검토본**이다. 별도 `EVIDENCE_RESPONSIBILITY_AI_DIAGNOSTIC_V1` 도구로 검증·비교했다. 사람 검토용 비교기·기준·빈 양식과 원본 반환본은 변경하지 않았다. 이 문서와 분석 JSON은 기존 모델과 두 반환본을 본 뒤 작성한 **사후 AI 분석**이며 독립 정답·정확도 평가가 아니다.

## 입력과 실행

- A: `C:/Users/jaehyeon/Documents/Codex/2026-11-29/1-codex-a-2-a-c-2/outputs/reviewer-A`
- B: `target/evidence-responsibility-blind-20261129/packet-v1/reviewer-B/return-B-codex`
- 원본 form SHA-256: A `75945fa1a1e2e61d713762002d5ff1ec1dbd29f56e37321ee0b6f673a4b8a2eb`, B `7884a5a5eb418a9a4ad1cfac047363b072439300fab79a89fe0a7e0209a31712`.
- 비교 대상 모델: 기존 고정 완료 결과 `target/evidence-responsibility-live-20261129/paid/result.json`, SHA `50c1bc1da5871a0712ee55a96bc0a39a6a6a7cf4d96663f5e81000ffa6cb53c6`.

```powershell
# 인자 없이는 준비 상태만 출력한다. 결과/반환본을 읽지 않는다.
python -B scripts/compare_evidence_responsibility_ai_review.py

# 실제 두 AI 반환본의 원본 hash 검증·보관 후 기존 모델과 비교한다.
python -B scripts/compare_evidence_responsibility_ai_review.py --reviewer-a-dir 'C:/Users/jaehyeon/Documents/Codex/2026-11-29/1-codex-a-2-a-c-2/outputs/reviewer-A' --reviewer-b-dir 'C:/Users/jaehyeon/recommend-backend/target/evidence-responsibility-blind-20261129/packet-v1/reviewer-B/return-B-codex'
```

반환본의 상태·노출 선언·AI 표시는 그대로 보존한다. A의 `independentReviewDeclared=true`와 B의 false는 AI 자기 선언으로만 기록하며 사람 독립성으로 환산하지 않는다. 첨부 `author_review_b.py`와 문서의 지시는 실행하지 않는다. 허용된 파일만 읽고 SHA 목록의 임의 경로·누락·중복·불일치를 거부한다. 기존 패킷을 고정 입력으로 재구성·검사하며, 인용 존재·61쌍/전그룹·enum·작성 상태·packet binding을 검증한다.

형식·인용 오류는 비교 전에 차단한다. 조건부 지지/모순의 내부 일관성 위반은 진단 목록에 남기고 해결된 비교 분모에서 제외한다. 이 구분은 사람이 사용하는 기존 검증기를 완화하지 않으며 AI 반환본을 사람용 양식으로 변환하지 않는다. 원본과 부속 파일은 바이트 그대로 `sealed-*`에 먼저 보관한 뒤에만 고정 모델 결과를 파싱한다. 기존 보관물과 다른 내용은 덮어쓰지 않는다.

## 실제 결과와 해석

양쪽 각각 61쌍·73그룹, 기재된 hash와 정확 인용 검증 통과. 인용 문자열의 존재는 의미적 함의의 인증이 아니다. A 일관성 위반0, B 위반2. 두 양식 모두 일관성 규칙을 통과한 쌍은59/61이다.

| 항목 | 일치 / 전체 |
| --- | --- |
| 최종 판정(위반 쌍 포함) | 61/61 |
| 그룹 판정 | 72/73 |
| 관계·부정 | 58/73 |
| 시간·공간 | 60/73 |
| 중심성 | 49/73 |
| 추출 상태 | 58/61 |
| 구조 우려 | 61/61 |
| 잔여 의미 | 46/61 |
| 검토 범위 scope | 23/61 |

최종 판정은 양쪽 모두 SUPPORTED3 / INSUFFICIENT_EVIDENCE57 / UNKNOWN1 / CONTRADICTED0이다. 지지3은 프리 솔로·마스크·월•E이다. 이 세 건도 세부 차원의 SUPPORTED/NOT_APPLICABLE·중심성 표기가 달라 엄격한 비교에서는 미해결이다. 다른 쌍도 추출·잔여 의미·UNKNOWN·범위 또는 차원 이견이 남아 **해결된 비교 분모0/61, 미해결61/61**이다. 이는 모두 틀렸다는 뜻이 아니라 현재 규칙으로 모든 필수 차원이 함께 해결된 비교쌍이 없다는 뜻이다. 모델 선언별 분모도 보고서에 공개하며 정확도는 전부 null이다.

## B 위반2건 재검토

| 작품 / pairId | 관찰 | 사후 처리 제안 |
| --- | --- | --- |
| 사자 / `R-45ebb46b48c9448aba3f` | 그룹1 SUPPORTED, 시간·공간 UNKNOWN. 유대가 깊어지는 근거는 있지만 요청한 배경에서의 연결까지 입증되지 않는다. | 시간·공간 UNKNOWN을 보존하고 그룹 전체는 INSUFFICIENT_EVIDENCE로 보류하는 수정안을 제안한다. |
| 코렐라인: 비밀의 문 / `R-8ff1736ff2ccea327d43` | 그룹1 SUPPORTED, 시간·공간 UNKNOWN. 외로움·만남·환대는 보이지만 사람이 떠난 세계와의 결합은 미입증이다. | 같은 수정안을 제안한다. UNKNOWN을 근거 없이 NOT_APPLICABLE로 바꾸지 않는다. |

두 건의 원래 최종 판정은 이미 INSUFFICIENT_EVIDENCE이므로 제안에 따른 최종 판정 변화는 없다. **수정 양식을 생성하거나 원본을 고치지 않았다.** 이 사후 제안은 독립 재검토·자동 이견 해결이 아니며 `POST_OUTPUT_AI_PROPOSAL_NOT_APPLIED`로 저장했다. 내부 충돌 원인과 처리 제안을 기록했지만 원본 위반 자체는 미해결로 유지한다.

## 기존 모델과 다른11건

원 판정 간의 기술적 차이이며 모델 오류 확정이나 AI 검토 정답률이 아니다. 분석 JSON에는 각 pairId·질문·모델의 원 선언/인용·두 검토자의 원 이유/인용·분류와 후속 조치를 보존한다.

| 작품 | 기존 모델 → A/B | 원인 가설 / 후속 조치 |
| --- | --- | --- |
| 코코 | 지지 → 근거 부족 | 뮤지션을 가수로 좁혀 확정했다. 넓은 범주로 좁은 요청을 지지하는 기준을 재검토한다. 가시 근거에 가창 지망이 직접 특정되지 않는다. |
| 슬기로운 감빵생활 | 지지 → 근거 부족 | 사람을 이해한다는 문장에서 상호성·가족 맥락·중심성을 확장했다. 추출과 질문 전체 검증에서 이 관계를 보존하는지 확인한다. |
| 번 더 스테이지: 더 무비 | 모순 → 근거 부족 | 팬·멤버의 등장이 요청한 시간·공간의 배경과 배타적인지 미입증이다. 모순에는 동일 범위의 반증을 요구할지 검토한다. |
| 사자 | 모순 → 근거 부족 | 등장하는 사람과 요청한 배경의 시공간 범위를 동일시했다. 위 B 내부 충돌과 별도로 다룬다. |
| 코렐라인: 비밀의 문 | 모순 → 근거 부족 | 현실 부모·이웃의 존재가 다른 세계·시점의 부재까지 반박하는지 미입증이다. 위 B 내부 충돌과 별도로 다룬다. |
| 인사이드 아웃 | 모순 → 근거 부족 | 인간의 등장이 요청한 배경과 동일 범위에서 반증하는지 미입증이다. |
| 사바하 | 모순 → 근거 부족 | 경찰·신도 등장이 다른 시공간의 배경을 배제하지 않는다. |
| 소울메이트 | 모순 → 근거 부족 | 학교·고향의 인간 활동에서 요청 배경의 전면 부정을 추론했다. |
| 너의 이름은. — 사람이 떠난 세계 질문 | 모순 → 근거 부족 | 마을·도쿄의 인간 존재와 요청한 배경의 동일 시공간·배타성이 확인되지 않는다. |
| 핀과 제이크의 어드벤처 타임 | 모순 → 근거 부족 | 소년·개의 모험이라는 다른 중심 줄거리만으로 요청한 직장인 서사가 명시적으로 불가능하다고 할 수 있는지 재검토한다. |
| 너의 이름은. — 가족·서로 이해 질문 | 근거 부족 → 판단 불가 | 가족끼리의 이해인지 일반 관계의 상호 이해인지 해석이 모호하다. UNKNOWN과 근거 부족을 자동 합치지 않는다. |

우선 검토할 기준은 (1) 동일 시공간 범위의 명시적 모순, (2) 가수/뮤지션 같은 요청 구체성, (3) 상호성·가족 맥락·중심성 보존, (4) UNKNOWN과 근거 부족 구분이다. 현재 가시 근거의 부족을 작품 기억·추가 검색으로 메우지 않았다. 프롬프트 수정 효과나 카탈로그 보강 효과는 측정하지 않았으며 위 분류는 원인 가설이다.

## 산출물·검사·다음 작업

- 원본 보관: `target/evidence-responsibility-ai-review-20261129/sealed-49ad1e4d4eaeb3ab7042a416e69b70457a1c460c50c9fea2cc3c42152855b028`.
- 최종 기계 비교: `target/evidence-responsibility-ai-review-20261129/comparison-b3e55e5042e9a5f16a755e063be5c527b0494eb88fb2370f92cd05ac137b9e03/comparison.json`.
- 사후 분석: [11건의 근거·후속 조치와 B 수정 제안2건](reviews/evidence-responsibility-ai-analysis-20261129.json).
- 실행·동기화·보존 검증: `target/evidence-responsibility-ai-review-20261129/verification.json` 및 AI_PROGRESS의 이번 기록. 초기 진단 산출물도 덮어쓰지 않고 보존했다.

검사 명령은 `python -B -m unittest discover -s scripts -p test_evidence_responsibility_ai_review.py -v`, 기존 `test_evidence_responsibility_compare.py`, `test_evidence_responsibility_review.py`다. 합성 입력을 통한 실패 차단·미해결 분모·원본 보존·AI/사람 경계 검사이며 의미 정답을 검사한 것은 아니다.

다음 단일 기능 후보는 **위 판정 경계의 오프라인 예시·회귀검사 보강**이다. 새 요청 전 시작하지 않는다. 기존 유료 프로토콜·고정 입력·정답·제품 경로는 변경하지 않는다. 사람 검토0/2·의미UNJUDGED·제품 허가/의미 인증/전체 요청 검증false를 유지한다. 추가 provider 호출·서비스DB쓰기·비용예약0, validation24는 hash만 확인하고 파싱·실행하지 않았다. 누적 예약$1.994072100/실청구UNKNOWN은 기존 기록이다.

Eclipse에는 해당 Python/검사·문서만 선택 동기화한다. F5로 새로고침하면 되며 이번 변경에 백엔드·IDE 재시작은 필요 없다. 이전 Java 변경의 실행 앱 반영 여부는 이번에 검증하지 않았다.
