# 한국 OTT 웹 재검증 — 2026-12-01 KST

## 실제 결과

**STOPPED_REVIEW_REQUIRED.** 정규화 이후 같은 공개 영화·TV를 각각 1회 조회했다. 영화의 출처 후보는 통과했지만 TV의 응답 구조는 제품 계약을 통과하지 못했다. 총 2요청 후 종료했고 추가 호출·자동 재시도·앱 웹 활성화는 하지 않았다.

| 작품 | 관측 | 결과 |
| --- | --- | --- |
| ID33 인사이드 아웃 / MOVIE | 응답 completed, 검색 도구 출력 1개(completed), sources13 / citation1 / ACCEPTED1 | Apple TV 공식 KR 작품 페이지 후보 표시, 연도·판본·현재 재생/제공 형태는 미확인 |
| ID36 바이킹스 / TV | 응답 completed, 검색 도구 출력 2개(completed + searching), 비검색 동작 항목도 있음, sources12 / citation1 | 제품 응답 구조 검사에서 차단, 기존 카탈로그 상세 + 현재 시청 미확인 안내로 복귀 |

TV 인용의 **독립적인 후보 진단**은 `QUERY_NOT_ALLOWED=1`이다. 그러나 제품은 후보 선택 전의 SDK/응답 계약 경로에서 미확인 안내로 복귀했다. `WebSearchEvidence.from`이 요구하는 검색 도구 항목 1개/완료 상태/search 동작과 이번 출력은 맞지 않는다. **미허용 쿼리 하나만이 TV 실패 원인이라고 해석하면 안 된다.** 원본 sources/인용 URL·쿼리 이름/값·모델 설명문과 정확한 최초 거부 위치는 저장하지 않았으므로 앞선 URL/출처 검사 등에서 먼저 거부됐을 가능성과 특정 파라미터·비검색 동작의 정확한 종류는 복원할 수 없다.

요청은 동일 gpt-6-luna·max_tool_calls=1·parallel_tool_calls=false·store=false이며 실제 SDK 직전 검사도 통과했다. 출력 항목이 2개라는 사실을 과금 가능한 검색 2회로 단정하지 않는다. [공식 웹 검색 문서](https://developers.openai.com/api/docs/guides/tools-web-search?api-mode=responses)는 search/open_page/find_in_page를 구분하고, [Responses API](https://developers.openai.com/api/reference/java/resources/responses/methods/create)는 도구 호출 한도를 설명한다. 이번 저장 진단만으로 공급자 내부 실행/청구를 확정할 수 없다. 현재 제품의 보수적 차단을 완화하지 않았다.

영화의 수집 시각은 2026-12-01 00:07:52 KST다. 이전과 같은 작품·동일 요청 해시에서 출처 후보 통과를 관측했지만 이전 유료 인용 원문이 없고 공급자 출력도 달라질 수 있으므로 정규화 변경의 독립적인 인과 효과나 전체 정확도 상승을 측정한 것은 아니다. 실제 한국 재생 권한·구독/대여/구매·전체 채팅/의미 품질은 여전히 미검증이다.

## 사용량과 예약

| 요청 | 입력 / 출력 토큰 | 기록된 1도구 가정 환산 | 모든 웹 출력 항목을 각각 1회분으로 잡은 별도 환산 |
| --- | --- | --- | --- |
| 영화 | 8,953 / 344 | $0.01620795 | $0.01620795 |
| TV | 13,411 / 479 | $0.018771225 | $0.029771225 |
| 합계 | 22,364 / 823 | $0.034979175 | **$0.045979175** |

기록된 진단 환산은 요청당 도구 1회분을 가정한다. TV에 여러 웹 출력 항목이 관측되어 별도 검토에서는 각 항목에 $0.011을 잡은 넉넉한 계산도 제시했다. 두 계산 모두 **청구액이 아니며 실제 청구는 UNKNOWN**이다. 비검색/미완료 출력은 과금 검색 횟수와 같지 않으므로 오른쪽 계산이 실제 결제라는 의미도 아니다. 기존 기록의 환산 숫자는 덮어쓰지 않았다.

[당일 공식 가격표](https://developers.openai.com/api/docs/pricing.md)에서 gpt-6-luna Standard의 단가·긴 문맥/캐시 쓰기·지역 할증·웹 검색 가격을 확인했다. 기존 보수 계수(입력 $0.55/1M, 출력 $0.825/1M, 도구 $0.011)를 유지했다. 모델은 [웹 검색 지원 모델](https://developers.openai.com/api/docs/models/gpt-6-luna) 그대로이며 자동 변경하지 않았다.

새 내부 예약은 요청당 $0.10 × 2 = **$0.20**, 새 한도 $0.25 아래다. 이전 웹 예약 $0.10은 그대로 남아 두 웹 실행의 합계 예약은 $0.30이다. 내부 예약은 실제 결제액/공급자 과금 상한 보장이 아니다. 사용자 최근 전체 한도 $5·누적 약 $0.9는 11월 30일 보고값이며 당일 청구 API 확인값이 아니다. 과거 평가 승인 $3·예약 $2.165221650·청구 UNKNOWN은 별도 역사 기록으로 보존하고 실제 지출로 합산하지 않았다.

## 실행 경계와 변경 파일

- `ott_live_readiness.py` / `check_ott_live.ps1`: 기존 11월 30일 경로·동작은 유지하고 명시적 `-Recheck` 경로를 추가했다. 기본은 준비만 하며 `-Recheck -Run`이 실제 재검증이다. 과거 자료 해시 확인→같은 공개 ID의 현재 DB 스냅샷 일치→새 계획/소스 고정→독립 단일 실행 잠금 순서다. 키는 Run 때만 기존 서버 사용자 환경에서 자식 프로세스로 비공개 전달하고 복원한다.
- 새 `OttLiveRecheckCheck`: 일반 테스트 이름에서 제외된 환경 마커 전용 검사. 작업본 절대 경로·계획/소스/과거 자료 해시·계획에 연결된 잠금을 확인하고 별도 CREATE_NEW SDK 잠금도 남겨 수동 Java 반복 실행을 차단한다. 실제 제품 SDK/OTT 보강은 공개 메모리 스냅샷으로 실행한다. Java 서비스 DB·실제 채팅/JWT/분류/대화 저장을 거치지 않는다.
- 새 Python 검사 9개: 키 없는 준비/반복 일치/held-out hash-only, 과거 자료·공개 스냅샷·소스·예산·프로토콜 변동 차단, 독립 잠금과 재실행 거부, 실패/timeout 보존, 실행 복사본 유료 발송 차단을 검증한다.

최대 2요청/요청당 출력 800토큰·20초/전체 실행 150초/자동 재시도0/기존 최종 확인 예약5초를 유지한다. 공개 Content와 importer 매핑 두 작품은 실행 전후 읽기만 수행했고 일치했다. DB 쓰기0/TMDB0/기존 평가 호출0/새 제품 코드·HTTP 계약·프런트·환경 설정 변경0이다. 앱 웹은 기본 비활성이며 서버를 자동 재시작하지 않았다.

## 검증과 보존

작업본/Eclipse 각각 Python **17 PASS**(기존8+신규9), Java **35 PASS**, PowerShell 구문 오류0. 양쪽 HTTP/JWT/OSIV/독립 H2/가짜 SDK **16시나리오/모의 웹12회 PASS**는 이 35개에 포함된다. 별도 실제 수동 JUnit 1개는 두 실제 요청 결과를 판정한 뒤 위 TV 실패로 **FAIL을 보존**했다. 모의 검사 통과와 실제 품질 통과를 구분한다.

변경/신규 7파일만 Eclipse에 동기화하고 기존 4파일은 `target/ott-recheck-sync-20261201/before`에 백업했다. 최종 7쌍 해시 일치/무관 Java286개 보존. 실행본에서는 실제 호출을 반복하지 않았다. 고정 입력85는 양쪽 일치, 과거 유료19는 작업본에서 보존/실행본에 원래 없어 복사하지 않음. 이전/이번 실행 자료14개와 새 계획의 소스15/과거 자료113핀도 유지했다. 최종 결과는 양쪽 `target/ott-recheck…/final-verification.json`에 기록한다.

이번 변경은 실행기/테스트/문서이므로 Eclipse **F5 갱신**이면 충분하며 이 변경 때문에 백엔드를 재시작할 필요는 없다. 이전 정규화 제품 코드를 아직 로드하지 않았다면 별도로 백엔드 중지·재실행이 필요하다. 서버를 자동 재시작하지 않았다.

새 계획은 `target/ott-recheck-20261201/prepared-v1/plan.json`, SHA256 **5fc62b77c2f410ef099478fc8e3ab137a98b2a7272454708c05f101dfc5a7695**, 21,108바이트다. 현재 소스15개/과거 자료113개를 고정했다. 고정 평가 입력85·기존 유료19와 이전 실행 자료·정규화 검토 manifest 등을 해시로만 확인했다. held-out 질문은 파싱하지 않았다.

`target/ott-recheck-20261201/run.lock`, `run-v1/sdk.lock`, `run-v1/{attempts,report,verification}.json`, `run-v1/maven.log`를 보존한다. 새 실행의 사용량/실패 결과를 고치거나 재실행하려고 잠금을 지우면 안 된다. 이전 `target/ott-live-20261130` 계획·잠금·실패·예약과 관측형 평가 준비계획도 그대로 유지했다. 과거 준비계획을 재고정하지 않았다. 별도 비용/출력 구조 검토는 `target/ott-recheck-work-20261201/result-review.json`에 기록했다.

오프라인 확인 명령:

```powershell
python -B -m unittest discover -s scripts -p 'test_ott_live_*.py'
.\mvnw.cmd -o -q '-Dtest=OttLiveProbeTest,OttWebSearchClientTest,KoreanOttSourcesTest,OttDetailEnrichmentTest,OttDetailRouterTest,OttDetailAcceptanceTest' test
```

실제 실행 명령은 이 기록의 재현 설명이며 재실행 지시가 아니다: `powershell -NoProfile -ExecutionPolicy Bypass -File scripts/check_ott_live.ps1 -Recheck -Run`. 이미 완료된 계획은 잠금으로 차단된다. Eclipse에서는 실제 호출을 반복하지 않는다.

## 다음 단일 기능

**추가 유료 호출 없이 웹 응답의 검색/비검색·미완료 항목 계약과 비용 진단 보강**이다. 이번 저장 메타데이터와 모의 SDK로 한도·실패 정책·안전한 사유·비용 집계를 검토한다. 미완료/미승인 자료를 채택하거나 원인을 모르는 쿼리를 일괄 허용하지 않는다. 이번 요청에서 새 제품 계약 수정·세 번째 호출·활성화는 시작하지 않는다.
