# 기존 후보 보존 합집합·의미 판정 계약의 오프라인 prototype — 2026-11-27

**테스트 전용 구현·고정 자료 재생 완료**. 기존 후보를 보존하는 합집합과 질문 전체/그룹별 근거 응답 계약을 만들었다. 서비스 검색·프롬프트·API·DB는 변경하지 않았으며 실제 모델 의미 판정이나 품질 수용을 완료한 것은 아니다.

## 문제와 변경 범위

[앞선 잠정 비교](AI_PHRASE_SEMANTIC_REVIEW_2026-11-27.md)에서 ANY는 월•E/마스크/프리 솔로를 찾았으나, 공통 순위로 기존 후보를 교체하면서 코코가 빠졌다. 또한 원문 인용이 정확해도 관계·부정·중심 소재 해석이 틀릴 수 있었다.

신규 `EvidenceUnionPrototype.java`와 `EvidenceUnionPrototypeTest.java`는 `src/test`에만 있다. 기존 `RecommendationCriteria`, `CatalogCandidate`, `CatalogRationale`와 앞선 prototype의 구조 조건 분리를 재사용했다. 신규 `evidence-union-prototype-v1.json`은 기존 자료/코드 해시와 상한을 고정한다. 기존 prototype·평가 정답·사람 양식·Codex 판정은 수정하지 않았다.

## 후보 합집합 계약

서버가 읽은 공개 snapshot map과 기존/확장 후보 ID 목록을 입력받는다. 모델이 작품 사실이나 임의 ID를 만드는 경로는 없다.

1. 기존 목록 최대12/확장 목록 최대12/공개 map 최대5,000/조건 최대8. 알 수 없는 ID, 목록 내부 중복, map key와 작품 ID 불일치, 잘못된 길이/유형/시간 snapshot은 거부한다.
2. 누락된 참조·모순·확인 불가/AVOID 조건이면 명확화 상태로 멈춘다. 기존 후보는 원래 조건을 만족해야 하며 잘못된 기존 후보를 조용히 유지/삭제하지 않는다.
3. 확장 후보는 TOPIC/SETTING만 검색 진단에서 분리하고 나머지 유형·연도·영화/대표 회당 시간·장르·제외·신뢰된 참조 범위를 실제 서버 조건으로 다시 검사한다. 위반 확장 ID는 별도로 기록한다.
4. 기존 목록의 순서와 전부를 먼저 보존하고, 새 확장 ID를 확장 순서대로 붙인다. 두 목록 공통 ID는 한 번만 넣고 BOTH/양쪽 순위를 기록한다. 재순위나 기존 후보 교체 없이 **최대24개**다.
5. `DIAGNOSTIC_UNION`, 빈 후보, 명확화 상태를 구분한다. 결과는 항상 `applicationEligible=false`, `meaningCertified=false`다. 보존은 진단 후보 단계의 보존이며 최종 추천 확정/모델 보류 이후에도 전부 추천한다는 뜻은 아니다.

원래 검색 SQL이나 최단시간 최종 좁힘·개인화·도구·대화 상태를 새로 재생하지 않았다. 합집합 상한24는 제품의 기존 후보12 상한을 변경하지 않는다.

## 질문 전체·그룹별 응답 계약

`prepare`는 유지된 **원 요청 전체**, 모든 추출 조건, 필수 TOPIC/SETTING 그룹의 index/kind/source/value/검색 단어, 공개 후보만 담은 JSON을 만든다. 필수 그룹의 source가 원 요청에 없으면 거부한다. 짧은 후속 질문만 넘겨 원 조건을 잃는 경로는 허용하지 않으며, 향후 연결 시 서버가 원 요청을 복구해야 한다. 그룹 추출 자체의 완전성은 이 문자열 검사로 증명되지 않는다.

질문 최대4,096 code points, 요청/응답 각각65,536 UTF-16 단위다. 제목200/장르200/줄거리400 code points는 실제 `CatalogCandidate.from`과 일치한다. 인용·설명 길이는 실제 `CatalogRationale`의 UTF-16 검사를 사용한다. 조건·참조/제외 ID·후보/기원/순위·질문·지시문·응답 형식을 SHA-256 fingerprint에 묶는다. 응답은 그 fingerprint에 정확히 연결돼야 한다. 후보 metadata의 점수·개인 반응·프로필은 요청에 없다.

요청에는 질문/카탈로그를 내장 지시가 아닌 데이터로 취급하고, 검색 단어를 의미 증거로 대체하지 않으며, 화면 밖 사실/외부 지식 없이 판정하라는 지시와 응답 형식 설명을 넣었다. 이것은 provider API 설정이나 prompt injection 내성 실증이 아니다.

응답 root는 `fingerprint`, `judgments`만 허용한다. 모든 후보 ID가 정확히 한 번 있어야 하고 각 후보는 다음을 포함한다.

- 질문 전체 `decision`: SUPPORTED / CONTRADICTED / INSUFFICIENT_EVIDENCE / UNKNOWN, `scope`: COMPLETE / UNCERTAIN, 설명, 인용, 모든 필수 그룹 판정.
- 각 그룹의 index, 동일 decision, 관계/부정 판정, 중심성, 설명, 인용. 그룹 생략/중복·범위 밖 index·미해결 그룹이 남은 질문 전체 SUPPORTED는 거부한다.
- 인용은 TITLE/GENRES/OVERVIEW의 **정확한 가시 부분 문자열**. 배열당 최대2개/서로 다른 필드, 인용160/설명400 UTF-16 단위. 의미 그룹 SUPPORTED에는 제목/줄거리 인용과 해결된 관계·중심성 선언이 필요하다. 장르만으로 필수 의미를 지지하지 않는다.
- SUPPORTED는 COMPLETE와 질문 전체 근거가 필요하다. 의미 그룹이 없는 장르/MOOD 요청도 빈 그룹만으로 자동 지지할 수 없고 질문 전체 판정·근거가 필요하다. UNKNOWN/근거 부족은 설명과 그룹을 유지하며 보류할 수 있다. CONTRADICTED에는 인용이 필요하다.

중복 JSON key·추가 필드·잘린 JSON·trailing JSON·ID 실수/오버플로/미등록·enum/길이 위반을 거부한다. 검사 직전 서버가 재조회한 공개 snapshot 중 하나라도 변경/삭제됐으면 부분 결과를 돌려주지 않고 응답 전체를 거부한다. 검증이 끝난 결과도 후보 입력 순서로 정렬해 모델의 응답 순서를 새 추천 순위로 쓰지 않는다.

**형식/인용 검사 ≠ 의미의 참 인증**이다. 합성 원문 “해양 탐험을 거부한다”를 모델이 SUPPORTED라고 잘못 선언하는 테스트는 정확한 인용/형식을 통과할 수 있음을 의도적으로 보인다. 검사 결과의 `declaredSupportedIds`는 선언일 뿐이며 `CONTRACT_CHECKED_NOT_ENTAILED`, 의미 인증/서비스 허가 false를 유지한다. 관계·부정·중심성 및 원 요청 해석은 실제 모델/독립 검토로 별도 평가해야 한다. 도구/모델/DB 호출은 prototype에 없다.

## 고정54행 재생

고정 공개468행/18계획×3대안의 **이미 기록된 후보 목록**을 합쳤다. 검색 SQL을 다시 실행하거나 새 후보를 생성한 실험은 아니다. 나머지6개 사례는 이전 제외 사유를 유지한다. 비어 있는 D01/D16/D20은 모델 요청을 만들지 않는다. 모든 비어 있지 않은 합집합에는 합성 UNKNOWN 응답을 넣어 전체 ID/그룹 범위와 보류를 검사했다. 공개 map 입력 역순에서도 요청/fingerprint가 같았다.

|대안|18질문 합집합 출현|의미15질문 출현|기존116 보존|추가 출현|기존 탈락|기존 잠정 지지 주석 보존*|
|---|---:|---:|---:|---:|---:|---:|
|정규화 구절|134|98|116|18|0|4|
|TOKEN_ANY|176|140|116|60|0|7|
|TOKEN_ALL|138|102|116|22|0|4|

\* 마지막 열은 **합집합/합성 UNKNOWN 검사 후에만** 기존 Codex 주석을 연결한 진단이다. 주석은 후보 선택/순위/응답 판정의 입력이 아니며 새 의미 판정·실제 모델 성공·독립 정답이 아니다. MOOD/장르 비교군36출현을 의미 성과에 합산하지 않았다. ANY는 앞서 지지한 의미7쌍을 남기며 코코를 보존하지만, 근거 부족 후보를 제거하거나 정확도가 개선됐음을 보여주는 실험은 아니다.

## 검사와 Eclipse 동기화

```powershell
.\mvnw.cmd -q '-Dtest=EvidenceUnionPrototypeTest,PhraseDiscoveryPrototypeTest,RecommendationCriteriaTest,CatalogRationaleTest' test
```

작업본은 단계별 **32 PASS/1 SKIP**, Eclipse는 위 명령으로 **32 PASS/1 SKIP**. 신규16+관련16 통과이며 기존 구절 재생의 opt-in1개는 미활성화했다. 작업본 최초15검사와 최종 신규16 집중 재검증은 중복 집계하지 않았다. 이번 실패0. 관련 기존 구절 검사는 격리 H2에서 실행했고 신규16개는 Spring/DB 없이 실행했다.

검사 범위는24상한·기존 순서/중복·유형/시간/연도/장르/참조/제외·명확화·잘못된 ID/원문 길이·원 요청/fingerprint·후보/그룹 누락·미해결 지지·인용 위조/정규화/화면 밖 근거·JSON 위반·응답 길이·Unicode 비BMP·snapshot 변경/삭제·혼합/모순 응답·거짓 의미 선언의 비인증·54행 재생이다. 서비스DB·provider 호출0, 별도 validation24 질문은 해시만 확인하고 파싱/실행하지 않았다. 실제 모델·HTTP·브라우저·React·전체 회귀 검사는 하지 않았다.

양쪽 `observations.json` 527,383바이트 SHA `1e227c72adf9fc5e18da17f294d9670203da0b3266130dcededb3326c01279f0`, `summary.json` 902바이트 SHA `1b54de7b1a7e0b5a127279fb65087ecc5364ac39013b4e470ff790ebe403cf7a`가 일치한다. evidence 경로는 `target/evidence-union-prototype-20261127/`다. 원래 자료/코드30해시, 제품/resource9핀과 CatalogRationale를 보존한다.

Eclipse 대상·상위/하위 지침 유무와 초기 차이를 확인했다. 신규 Java2/manifest1/보고서1·기존 문서3 총7개를 선택 동기화했고 기존 문서3은 실행본 `target/evidence-union-prototype-sync-20261127/before/docs`에 백업했다. 선택파일 해시 일치·무관419파일/로컬 설정 보존을 확인했고 `verification.json`에 최종 해시·재생 결과를 기록한다. **Eclipse F5만 필요**하며 실행 앱/백엔드/IDE는 재시작하지 않았다.

## 다음 단일 기능

**합집합/의미 판정 계약을 사용하는 소규모 평가 실행기·평가 프로토콜 구현**. 실제 모델 연결 전에 요청/응답·실패/비용/타임아웃/보류 집계를 고정하고 기본 비활성인 opt-in 경로와 합성 리허설을 준비한다. 개발 자료와 별도 validation24를 분리하고 기존 Codex 주석을 독립 정답으로 사용하지 않는다. 이번 작업에서 제품 연결·새 유료 호출은 시작하지 않았다.

독립 사람0/2·의미UNJUDGED·서비스 채택 보류·과거오류3/36·승인총$3/누적예약$1.1838605/실청구UNKNOWN·원래Phase7/실환경종합수용·이전Java앱로드 미확인은 유지한다.
