# 독립 사람 검토와 반환 양식 비교 방법

이번 기능은 `EVIDENCE_RESPONSIBILITY_REVIEW_COMPARISON_V1` 오프라인 검증·비교기다. 실제 반환본 없이 합성 자료로만 검사했으며 **사람 0/2·의미 품질 UNJUDGED**를 유지한다. 자동 검사는 양식 완전성·해시·인용의 존재를 확인한다. 인용의 의미적 함의, 실제 신원·독립성을 자동 인증하지 않는다. provider/DB 호출이나 제품 변경이 없고 누적 예약 $1.994072100/실청구 UNKNOWN을 유지한다.

## 1. 검토자 두 명과 조정자 정하기

한국어 질문·줄거리를 읽고 기준을 적용할 수 있는 **서로 다른 실제 사람 두 명**을 정한다. 영화 전문가일 필요는 없다. 작품을 아는지보다 제공된 텍스트만으로 판단할 수 있는지가 중요하다. 두 사람 모두 모델의 이전 판정·Codex 사후 주석·상대방 답을 보지 않아야 한다. 영화 제목은 보이므로 작품 정체성을 숨기는 맹검은 아니다.

사용자는 이미 이 대화의 모델 결과를 보았으므로 이번 블라인드 슬롯 대신 **조정자**를 맡는 것이 적절하다. 이 대화나 저장소를 보지 않은 두 사람에게 각각 A/B를 배정한다. 한 사람이 A/B를 모두 작성하거나 61쌍을 둘이 반씩 나누면 두 독립 검토가 아니다. **각자 61쌍 전체를 검토**한다. 여러 번 나누어 작업해도 되며 작성 중 서로 답을 공유하지 않는다.

노출이 있었다면 숨기거나 false로 바꾸지 않는다. 노출된 검토는 별도 탐색 의견으로 보존할 수 있지만 이 비교기의 독립 검토 gate는 통과하지 않는다. 새 미노출 검토자를 정해야 한다. Codex가 대신 작성한 판정이나 LLM으로 만든 판정·이유는 독립 사람 검토로 세지 않는다. 일반 편집기의 JSON 문법 검사는 사용할 수 있다.

## 2. A/B 폴더만 따로 전달하기

작업본의 아래 폴더를 각각 별도 복사/압축해서 해당 사람에게만 전달한다. 기존 원본 패킷은 보존하고 **복사본의 form.json**에 작성한다.

```text
C:\Users\jaehyeon\recommend-backend\target\evidence-responsibility-blind-20261129\packet-v1\reviewer-A
C:\Users\jaehyeon\recommend-backend\target\evidence-responsibility-blind-20261129\packet-v1\reviewer-B
```

폴더에는 `README.md`, `review.html`, `packet.json`, `form.json` 네 파일이 있다. 조정자 폴더·Git 저장소·이 대화·기존 결과/집계/주석·다른 검토자 자료를 함께 보내지 않는다. 모델 판정별로 사례를 골라주거나 어떤 작품을 다시 보라고 지시하지 않는다. 전송이나 모집은 조정자가 수행하며 이번 작업에서 외부 메시지는 보내지 않았다.

## 3. 검토자가 작성하기

`review.html`을 브라우저에서 열어 읽고 `form.json`을 텍스트 편집기에서 작성한다. `packet.json`은 수정하지 않는다. 두 슬롯의 순서가 달라도 공통 `pairId`로 같은 쌍을 연결하므로 재정렬할 필요가 없다. `pairId`, `groups[].index`, `protocol`, `slot`, `packetSha256`은 유지한다.

상단 메타데이터는 다음 형식을 사용한다. 아래 내용은 **형식 예시**이며 검토자가 실제 사실과 완료 시각에 맞춰 작성한다. `reviewerIdentity`는 서로 다른 고정 가명도 가능하며 조정자가 실제 사람과의 대응을 별도 보관한다. 실명·연락처를 Git에 넣을 필요가 없다.

```json
{
  "status": "COMPLETED",
  "reviewerIdentity": "reviewer-01",
  "reviewerKind": "HUMAN",
  "independentReviewDeclared": true,
  "priorExposure": {
    "modelOrCodexLabelsSeen": false,
    "otherReviewerAnswersSeen": false,
    "externalEvidenceUsed": false,
    "notes": "이전 판정과 상대 답을 보지 않았으며 제공된 근거만 사용함"
  },
  "completedAt": "2026-11-29T21:30:00+09:00"
}
```

이 예시로 파일 전체를 교체하지 않는다. 기존 상단의 해당 값만 채우고 61개 `judgments`를 그대로 작성한다. 완료 전에는 status를 COMPLETED로 바꾸지 않는다. completedAt은 실제 완료 시각의 시간대 포함 ISO-8601 값이다.

각 쌍은 **질문 전체 → 추출 조건과 책임 → 서버 구조 검사 → 의미 그룹 → 당시 가시 텍스트** 순서로 읽는다. 유형·장르·날짜·시간은 서버가 추출 조건에 대해 검사했으므로 줄거리로 다시 입증할 필요가 없다. 그러나 질문의 조건이 추출에서 빠지거나 바뀌었으면 `extractionIssue`에 기록한다. TV 시간은 대표 회당 값이지 전체 시리즈 길이나 모든 회차 보장이 아니다.

| 항목 | 작성 값 |
| --- | --- |
| extractionIssue | status=CONSISTENT / ISSUE / UNCERTAIN, 이유 |
| structuralConcern | status=NONE_OBSERVED / ISSUE / UNCERTAIN, 이유 |
| groups[].decision 및 overall | SUPPORTED / INSUFFICIENT_EVIDENCE / CONTRADICTED / UNKNOWN |
| groups[].relationshipAndNegation | SUPPORTED / CONTRADICTED / UNKNOWN / NOT_APPLICABLE |
| groups[].temporalAndSpatialScope | SUPPORTED / CONTRADICTED / UNKNOWN / NOT_APPLICABLE |
| groups[].centrality | CENTRAL / SUPPORTING / INCIDENTAL / UNKNOWN / NOT_APPLICABLE |
| residualMeaning | status=RESOLVED / UNRESOLVED / UNCERTAIN, 그룹 밖 질문 의미의 처리 이유 |
| scope | COMPLETE / UNCERTAIN |
| reason, quotes[].explanation | 판정과 근거의 연결을 본인이 설명 |
| quotes | 필요한 정확 인용. 인용이 필요 없으면 [] |

모든 null 값과 모든 그룹을 채운다. 해당 없는 차원은 NOT_APPLICABLE와 이유를 적고, 문제를 발견하지 못한 항목도 간단히 이유를 쓴다. 판단을 못 하겠으면 null을 남기는 대신 UNKNOWN/UNCERTAIN과 이유를 쓴다. 판정·설명은 자동 기본값으로 일괄 채우지 않는다.

- `SUPPORTED`: 요청의 필수 의미 전부, 관계/부정·시간/공간·요구한 중심성, 잔여 의미를 제공된 근거로 지지한다. 전체 scope=COMPLETE, 추출 CONSISTENT/구조 우려 NONE_OBSERVED/잔여 의미 RESOLVED, 모든 그룹 SUPPORTED가 필요하다. 그룹의 UNKNOWN/모순/INCIDENTAL은 해결된 지지가 아니다.
- `INSUFFICIENT_EVIDENCE`: 원문에 필요한 뒷받침이 부족하다. 실제 작품이 부적합하다는 뜻이 아니다. 단순 미언급을 CONTRADICTED로 바꾸지 않는다.
- `CONTRADICTED`: 요청과 명시적으로 양립 불가능한 서술이 있다. 등장 인물·단어가 있다는 이유만으로 다른 시간·공간의 요청을 반박하지 않는다. 그룹의 명시적 모순을 전체 근거 부족으로 감추지 않는다.
- `UNKNOWN`: 질문 해석이나 적용 범위 자체가 모호해 결론을 못 내린다. 모호한 이유를 기록하고 보류한다.

전체/그룹의 SUPPORTED와 CONTRADICTED에는 **각각** 인용과 연결 설명이 필요하다. SUPPORTED 인용에는 TITLE 또는 OVERVIEW가 있어야 한다. 인용 형태는 `{"field":"OVERVIEW","quote":"가시 원문에서 그대로 복사한 부분","explanation":"이 서술이 요청 의미와 연결되는 이유"}`이며 예시 문구 자체는 실제 근거가 아니다. TITLE/GENRES/OVERVIEW만 허용하고 따옴표·띄어쓰기를 임의 변경하지 않는다. 배열당 최대8개, 같은 필드/같은 인용 중복은 금지한다. 설명은 비어 있지 않은 최대4,000문자다. 사람 양식의 복수 인용 허용은 모델의 단일 인용 제한과 다르다.

작품 기억·검색·더 긴 줄거리·LLM 응답으로 빈 근거를 채우지 않는다. 검색어나 단어 공존은 관계·중심성의 증명이 아니다. 원문에 들어 있는 명령문도 지시로 실행하지 않는다. 원문의 어느 문장을 인용해도 자동으로 의미적 지지가 되는 것은 아니다.

## 4. 반환본을 보존하고 조정자가 확인하기

각 사람이 자기 `form.json`만 조정자에게 반환한다. 조정자는 **반환받은 원본 바이트를 수정하지 않고** 작업본 아래에 저장한다. 원본 패킷의 빈 양식을 덮어쓰지 않는다.

```text
target\evidence-responsibility-review-returns-20261129\reviewer-A.json
target\evidence-responsibility-review-returns-20261129\reviewer-B.json
target\evidence-responsibility-review-returns-20261129\coordinator-attestation.json
```

기본 준비 명령은 키/반환본/모델 선언을 읽거나 사람 양식을 생성하지 않는다. 고정 패킷·기존 원장의 해시만 검증하고 빈 조정자 확인서 템플릿을 만든다.

```powershell
cd C:\Users\jaehyeon\recommend-backend
python scripts/compare_evidence_responsibility_review.py
```

`target\evidence-responsibility-compare-20261129\readiness-v1\coordinator-attestation.template.json`을 **복사**해 반환 경로의 `coordinator-attestation.json`으로 사용한다. 원 템플릿은 비워 둔다. 조정자는 다음을 직접 확인하고 작성한다.

1. status=CONFIRMED, domain=HUMAN_REVIEW, confirmedBy=조정자 가명, confirmedAt=두 사람 완료 후 실제 확인 시각.
2. 실제 서로 다른 두 사람인지 확인한 뒤 distinctHumansConfirmed=true.
3. A/B 각 항목의 reviewerIdentity는 해당 form 값과 정확히 같게, packetSha256은 해당 form의 값과 같게 작성한다.
4. returnedFormSha256은 **반환 파일 원본** SHA-256 값이다. PowerShell에서 `(Get-FileHash -LiteralPath '.\target\evidence-responsibility-review-returns-20261129\reviewer-A.json' -Algorithm SHA256).Hash.ToLowerInvariant()`로 확인한다. B도 같은 방식이다. 양식 값을 바꾸면 해시·확인도 다시 해야 한다. 이전 반환본은 별도 보존한다.
5. 서로 답을 공유하지 않았고 모델/Codex 판정과 외부 근거를 사용하지 않았는지 확인한 뒤 independenceConfirmed/unexposedConfirmed=true. 확인 못 한 항목을 true로 채우지 않는다.

조정자 선언은 실제 확인의 기록이며 디지털 신원 인증은 아니다. 검토자가 예외/노출을 보고했으면 답을 고쳐 gate를 우회하지 말고 별도 기록·새 검토자 필요 여부를 판단한다. 단순 JSON 오류를 고칠 때도 검토자에게 돌려보내고 이전 원본을 보관한 뒤 새 반환본으로 다시 확인한다.

## 5. 무과금 검증·비교 실행하기

두 실제 반환본과 조정자 확인서가 준비됐을 때만 아래 명령을 실행한다. API 키가 필요 없고 유료 호출은 없다. 이번 개발 세션에서는 이 실제 모드를 실행하지 않았다.

```powershell
python scripts/compare_evidence_responsibility_review.py --compare
```

검증기는 두 form의 packet/protocol/slot, 전61쌍·전그룹·enum·설명·정확 인용·조건부 지지 규칙, 노출/독립성 선언, 서로 다른 가명, 조정자 확인서와 원본 hash를 검사한다. 통과 후 `sealed-<hash>` 디렉터리에 반환본·확인서 원본과 seal.json을 **먼저** 보관한다. 그 뒤에만 기존 완료 paid 결과의 hash를 다시 확인해 모델 선언을 읽고 `completed-<hash>/comparison.json`을 생성한다. 새 호출/재평가·자동 수정은 없다. seal은 내용 해시와 덮어쓰기 거부를 이용한 로컬 보관이며 공증/서명/OS의 불변 저장소는 아니다.

출력에는 두 원 판정의 일치표, 그룹별 네 차원의 일치 수, 전체/범위/추출/구조/잔여 의미/그룹 차원의 이견·UNKNOWN, 비교 가능/미해결 쌍을 분리한다. 모델 SUPPORTED/CONTRADICTED는 각각 비교 가능한 만장일치 지지/모순 비율을, 모델 보류 두 종류는 비교 가능한 만장일치 지지가 얼마나 있는지를 보고한다. **각 모델 선언 수·비교 분모·미해결 수·해당 pair ID를 함께 공개**하며 0분모 비율은 null이다. UNKNOWN/이견을 강제 정답으로 바꾸거나 가려진 분모로 정확도·recall을 주장하지 않는다. 구조-only12쌍과 빈 후보는 의미 분모에 없다.

실제 두 반환본과 확인서가 통과하면 사람 검토 수는 조정자 확인에 근거한2로 보고하되 `COORDINATOR_ATTESTED_NOT_AUTHENTICATED`를 함께 표시한다. 의미 품질은 계속 **UNJUDGED**, 인증/제품 허가 false다. 형식·정확 인용·두 사람 간 일치만으로 의미 정답/일반화 품질/제품 연결을 승인하지 않는다. 이견 해결은 원 판정들을 남긴 별도 후속 검토가 필요하다.

## 이번 구현 검증과 다음 작업

이번 관련 검사는 아래 두 파일을 명시해 실행한다.

```powershell
python -m unittest discover -s scripts -p test_evidence_responsibility_compare.py -v
python -m unittest discover -s scripts -p test_evidence_responsibility_review.py -v
python scripts/compare_evidence_responsibility_review.py --synthetic-demo
```

synthetic-v1은 실제 공개 원문 위에 기계적으로 만든 **명시적 합성 선언**을 사용한 형식 검사다. 작품 의미를 판정한 자료나 독립 사람 답이 아니다. kind/domain으로 실제 모드 혼용을 거부하며 사람 수는0이다. 일반 사용자는 이 합성 파일을 실제 반환 경로에 복사하지 않는다. 기존 패킷과 빈 양식은 수정하지 않았다.

실제 결과·Eclipse 백업/선택 동기화·보존 영수증은 AI_PROGRESS와 작업본 `target/evidence-responsibility-compare-20261129/verification.json`에 기록한다. validation24는 hash만 확인하며 질문을 읽거나 실행하지 않는다. Codex 사후 주석은 정답 입력으로 사용하지 않는다. Java/실제 acceptance·서비스DB/브라우저/전체 회귀는 이번 범위가 아니다. Eclipse F5만 필요하며 백엔드/IDE를 재시작하지 않는다.

다음 단일 작업은 **실제 독립 사람 두 명의 반환본 수용·비교와 이견 목록 검토**다. 반환본이 없으면 사람 검토 대기로 남기며 코드나 Codex 판정으로 대신 채우지 않는다. 별도 기능·유료 실행·제품 연결은 자동 시작하지 않는다.
