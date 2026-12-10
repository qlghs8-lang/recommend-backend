# OTT 출처 정규화와 안전 진단 — 2026-11-30

## 결과와 범위

공식 작품 페이지의 제한된 표시 변형을 처리하고 출처 탈락 사유를 코드·건수로 기록한다. **오프라인 검증 완료, 실제 웹 재검증·활성화 미실행**이다. 이전 실제 파일럿의 인용 원문은 보관되지 않았으므로 그 실패 원인을 이번에 확정하거나 성공으로 바꾸지는 않는다.

작업본 Java 35 / Python 8 PASS. 실제 로컬 HTTP/JWT/OSIV/독립 H2/모의 SDK 통합 16시나리오 PASS, 모의 웹 요청 12회다. 실제 OpenAI/TMDB/서비스 DB 접근·쓰기·새 유료 예약은 0이다. 전체 사용자 한도 $5·누적 약 $0.9라는 최근 보고와 과거 평가 장부는 수정하지 않았다.

## 허용하는 보정

| 입력 변형 | 처리와 유지 조건 |
| --- | --- |
| 제목 양끝 LRM U+200E / RLM U+200F | NFKC·공백 정리 후 양끝의 두 문자만 제거. 내부 문자·그 밖의 제어문자는 거부 |
| Apple 사이트명 NBSP | 기존 NFKC 처리를 유지하여 `Apple TV` 접미사와 비교 |
| 공식 Netflix/Apple 작품 URL의 `utm_source`, `utm_medium`, `utm_campaign`, `utm_term`, `utm_content` | 명시 키만 허용하고 최종 링크에서는 제거. 값은 ASCII 영숫자·`.`·`_`·`~`·`-` 1..128자, 중복 키 금지 |
| Apple 작품 URL의 `action=play` | 정확한 키/값만 허용 후 제거. 다른 action 값·Netflix의 action은 거부 |
| 한국 Apple TV 시리즈 `/kr/show/…/umc.cmc.…` | TV 작품에만 허용. 기존 `/tv-show/` 호환 유지, 영화/에피소드/시즌 경로와 구분 |
| 공식 작품 URL의 끝 `/` | 제거하여 같은 URL의 추적/표시 변형을 중복 제거 |

쿼리는 전체 512자/최대 6쌍이며 알 수 없는 키, 빈 값, 중복, percent 인코딩 값, 리디렉션·토큰 인자는 거부한다. 모든 쿼리를 임의로 버리고 신뢰하는 방식은 아니다. 나무위키의 쿼리는 계속 거부한다. fragment·사용자 정보·명시 포트·비 HTTPS·경로 정규화 변화도 계속 거부하며 percent 인코딩된 구분자/점/재인코딩 경로는 추가로 차단한다. 호스트·한국 지역·매체·제목·표시된 연도 검사를 모두 통과해야 후보가 된다.

제품은 검색 제목과 URL을 대조한 **출처 후보**만 표시한다. 동명/판본 식별, 현재 한국 재생 권한, 구독·대여·구매·가격은 여전히 미확인이다. 나무위키는 사용자 승인 편집형 보조자료이며 공식 제공 근거가 아니다. 모델의 검색 설명문은 렌더링하지 않는다. 기존 실제 Content ID·카드·전체 DB/TMDB 재검사·소유권·검색 실패 복귀·호출 한도를 유지했다.

## 공개 사례의 근거

별도 공개 웹 확인에서 [Apple 한국 영화 페이지](https://tv.apple.com/kr/movie/%E1%84%8B%E1%85%B5%E1%86%AB%E1%84%89%E1%85%A1%E1%84%8B%E1%85%B5%E1%84%83%E1%85%B3-%E1%84%8B%E1%85%A1%E1%84%8B%E1%85%AE%E1%86%BA/umc.cmc.e8rnwzv7klnnt9d5gq9m45nv?action=play)의 제목 앞 LRM·사이트명 NBSP와 `action=play` 변형, [한국 시리즈 페이지](https://tv.apple.com/kr/show/%E1%84%89%E1%85%A5%E1%86%B7%E1%84%87%E1%85%A1%E1%84%8B%E1%85%B5%E1%84%8F%E1%85%B5%E1%86%BC/umc.cmc.4qjnfdeutzqj3wys8bxneokhm)의 `/show/` 경로를 확인했다. 이 공개 사례는 로컬 검사 fixture의 표기 근거이며 이전 유료 응답을 재현한 것이 아니다. 해당 페이지를 한국 구독 재생 가능성의 증거로 해석하지 않는다. `utm_*` 제거는 제한된 서버 정책이며 Apple이 모든 조합을 공식 보장한다는 주장은 아니다.

## 탈락 사유 기록

`KoreanOttSources.assess`는 후보와 고정 `Reason`을 함께 반환하고 기존 `candidate` API는 그대로 위임한다. 순서상 첫 실패만 보고하므로 하나의 인용에 여러 문제가 있어도 모든 문제 목록을 뜻하지 않는다.

`INVALID_CITATION`, `UNSAFE_TITLE`, `INVALID_URL`, `UNSAFE_URL`, `DOMAIN_NOT_ALLOWED`, `UNSAFE_PATH`, `REGION_MISMATCH`, `PAGE_OR_MEDIA_MISMATCH`, `ARTICLE_TITLE_MISMATCH`, `QUERY_NOT_ALLOWED`, `YEAR_MISMATCH`, `TITLE_MISMATCH`, `ACCEPTED`를 구분한다.

제품 `OttDetailEnrichment`는 검색당 `OTT_SOURCE_CHECK decisions={QUERY_NOT_ALLOWED=1}`처럼 **코드와 건수만** 기록한다. URL·쿼리 값·제목·사용자 ID·질문·모델 설명문은 기록하지 않는다. `ACCEPTED` 수는 중복 제거 전 인용 수이며 표시 링크 수와 다를 수 있다. 검색 전 단계 실패나 SDK/응답 계약 실패는 이 후보 판정 로그까지 도달하지 않을 수 있다.

테스트용 `OttLiveProbe`도 같은 정책을 사용하여 `citationDecisions` 집계를 기록한다. 이전의 URL/제목 `citationMetadata` 투영을 새 진단에서는 없애서, 제외된 인용도 원문 없이 사유를 남길 수 있게 했다. 요청의 공개 작품 정보는 관측 시에만 메모리로 대조하고 새 진단 집계에는 저장하지 않는다. 원본 응답·헤더·키·비공개 대화는 보존하지 않는다. 이전 실행 JSON의 필드나 내용을 변경하지 않았다.

## 검증·동기화

- 새 검사 10개: 공개 Apple 표기, 허용 추적 쿼리·중복 제거, TV 경로·매체 불일치, 위험/인코딩/중복/초과 쿼리, 내부 제어문자·후속작/연도 불일치, 경로 공격·이유 코드, 렌더링 중복 제거, 로그 원문 비노출, SDK 거부 인용 진단, SDK 정규화와 진단 일치.
- 관련 Java 25개를 포함해 총 35 PASS. 기존 HTTP 시나리오에 Apple 영화/TV 정상 변형·알 수 없는 쿼리 실패 복귀를 추가해 16시나리오/모의 웹 12회 PASS. 원본 추적 인자가 응답/대화 기록에 남지 않고 Content ID/미확인 안내가 유지됨을 확인했다.
- Python 실행 안전장치 8 PASS. 처음 샌드박스 실행은 로컬 모의 서버 소켓이 차단되어 중단했고, 이번 Maven/Surefire 프로세스만 식별·정리한 뒤 제한 밖에서 동일 검사를 통과했다. 초기 로그는 보존했다.
- Eclipse 실행본도 Java 35 / Python 8 PASS, HTTP 16시나리오/모의 웹 12회 PASS. 선택 파일 10개를 동기화하고 기존 9개는 `target/ott-source-normalization-sync-20261130/before`에 백업했다. 최종 10쌍 해시 일치/무관 Java 279개 보존. 실행본 테스트가 한 차례 자동 승인 검토의 사용량 오류로 미실행되었으나 사용자 재개 후 같은 검사를 통과했다. 실제 공급자 호출은 반복하거나 새로 수행하지 않았다.
- 고정 평가 입력 85개·과거 유료 산출물 19개와 기존 실행 자료 7개의 작업본 해시를 확인했다. 실행본 고정 입력 85개도 일치하며 과거 유료 산출물 19개는 원래 없어 복사/재생성하지 않았다. 마감 검증은 양쪽 `target/ott-source-normalization…/final-verification.json`에 기록한다.
- 제품 main 2개가 바뀌므로 반영 시 **Eclipse F5 → 백엔드 중지·재실행**이 필요하다. 서버는 자동 재시작하지 않는다. Eclipse 자체 재시작은 필요하지 않으며 웹 기본 비활성 상태는 그대로다.

```powershell
.\mvnw.cmd -o -q '-Dtest=KoreanOttSourcesTest,OttDetailEnrichmentTest,OttLiveProbeTest,OttWebSearchClientTest,OttDetailRouterTest,OttDetailAcceptanceTest' test
python -B -m unittest discover -s scripts -p test_ott_live_readiness.py
```

근거는 `target/ott-source-normalization-20261130/`에 초기/최종 로그·소스 백업·HTTP/해시 검증으로 보관한다. 이전 `target/ott-live-20261130`의 계획·단일 실행 잠금·실패/예약/사용량 기록과 과거 관측형 준비계획을 보존했다. 기존 계획에 고정된 소스 중 KoreanOttSources/OttDetailEnrichment/OttLiveProbe 3개는 이번에 의도적으로 바뀌었으므로 이전 계획의 소스 검사 차단이 정상이다. **기존 계획을 재고정·수정하거나 잠금을 삭제하지 않았다.** 고정 평가 입력 85개·과거 유료 산출물 19개도 변경하지 않는다.

## 다음 단일 기능

별도 새 계획·기존 예약/실패 기록 보존·추가 호출 한도를 갖춘 **소수 실제 웹 재검증**이다. 이번 변경의 실제 출처 채택률·전체 의미 품질은 미확인이다. 다음 요청 전에는 새 유료 실행·자동 재시도·웹 활성화를 시작하지 않는다. 서비스 구조는 변하지 않아 기존 아키텍처 그림은 그대로 유지한다.
