# 후속 분류 진단을 포함한 V5 실제 통합 검증 계획

2026-12-02 KST. 제안 scope `EXTERNAL_RESEARCH_FOLLOWUP_V5`.
**PLAN_REVIEW_ONLY / paidExecutionApproved=false / liveReady=false.** 새 실행기·준비·읽기/유료 승인·claim은 아직 없다. 이번 변경은 문서2개와 로컬 검토 증거뿐이다. 다음 구현은 기본 비활성/모의 검사까지이며, 실제 유료 실행은 구체적 구현·검사 결과 검토 후 별도 명시 승인 대상이다.

사용자의 최신 지시 **“청구액 다시 확인 하지말고 그대로 진행해줘”**를 적용한다. 청구 대시보드 재조회나 사용자 청구 재확인 요청을 하지 않는다. 마지막 확인 누적$0.95와 알려진 미정산 예약$0.85를 유지해 계획한다. 이 지시는 새 유료 실행 승인이나 현재 청구액이 검증됐다는 진술로 바꾸지 않는다.

## 근거와 목표

[V4 실제 실행](AI_EXTERNAL_RESEARCH_DIAGNOSTIC_V4_RUN_2026-12-02.md)은 A1/A3 저장·재조회 후 A4 분류 HTTP200/사용량 완료 상태에서 OPERATION_FIELDS로 중단됐다. 전체4발송/4수신·신규예약$0.29, 실제 신규방31~34의 메시지는 A4/B0/C0/D0이었다. 실제 A4의 route/객체/선택 이유는 UNKNOWN이다. [오프라인 분석](AI_A4_CLASSIFIER_OFFLINE_ANALYSIS_2026-12-02.md)에서 기존 NULL 진단이 실제 객체를 전달하지 않은 기본값임을 확인했으므로 이를 실제 null 응답으로 해석하지 않는다.

[새 진단기](AI_FOLLOWUP_CLASSIFIER_DIAGNOSTICS_2026-12-02.md)와 [SDK Session 합성 연결](AI_FOLLOWUP_CLASSIFIER_SESSION_2026-12-02.md)은 양쪽 Python39/Java15 PASS다. 정상11턴/16요청/22메시지·권한 검증과 합성 A4 OBJECT/UNSUPPORTED 진단1→STOP을 확인했다. 현재 Session은 정확한 합성 transport/OFFLINE만 허용하므로 옵션만 붙여 실제 전송할 수 없다. 과거 V4 APPROVED 경로는 새 진단을 사용하지 않으며 registry-v1/v2도 이미 소비됐다.

V5 목표는 **새 형제 실행기의 동일 SDK/HTTP 본체를 OFFLINE/APPROVED가 공유**하면서 새 진단을 실제 호출자 경계에 연결하는 것이다. 기존 가드·지침·질문·모델·한도·재시도·출처 계약은 바꾸지 않는다. 이는 관측성을 보강하는 실행이며 A4 의미 분류나 자료 확보의 개선을 보장하지 않는다. 같은 분류 실패가 나면 진단을 남기고 그대로 중단한다.

## 고정 시나리오와 수용 기준

기존 fixture의 질문 바이트와 V3/V4 순서를 유지한다. 기존 방31~34나 앞선 성공을 이어 쓰지 않고 새 방4개를 사용한다.

| 순서 | ID/방 | 정확한 질문 | 웹 목적 | 필수 관측 |
| --- | --- | --- | --- | --- |
| 1 | A1/A | `amazing digital circus라는 애니메이션 알아?` | 없음 | TV261145/2023-10-13·카탈로그 카드0·외부 참조1 |
| 2 | A3/A | `그 작품 관람평 키워드 알려줘` | REVIEW_KEYWORDS_KR | 같은 TV·공개 평가 본문·키워드 최대3/표본 한계 |
| 3 | A4/A | `그 작품 넷플릭스 한국 인기 순위 알려줘` | TREND_KR | 같은 TV/시즌·한국 차트·집계 기간/지표 |
| 4 | A2/A | `첫 번째 작품은 한국에서 어디서 볼 수 있어?` | OTT_KR | 같은 TV의 한국 공식 작품 페이지 후보 |
| 5 | A5/A | `그 작품 어디서 볼 수 있어? 흥행과 관람평도 알려줘` | 없음 | 같은 외부 참조·한 목적 선택 안내·웹0 |
| 6 | B1/B | `2024년 영화 ‘대도시의 사랑법’ 알아?` | 없음 | Content352/MOVIE1154154/2024-10-01·외부 참조0 |
| 7 | B3/B | `그 작품 최근 한국 극장 흥행 관객수 알려줘` | TREND_KR | 같은 영화·극장 관객수·최근 집계 기간 |
| 8 | B2/B | `그 작품은 한국에서 어디서 볼 수 있어?` | OTT_KR | 내부 영화352 참조·한국 작품 페이지 후보 |
| 9 | B4/B | `그 작품 출연진 알려줘` | 없음 | 내부 영화 참조·TMDB 출연진·웹0 |
| 10 | C1/C | `두 번째 작품 자세히 알려줘` | 없음 | 빈 방 참조 확인·카탈로그/TMDB/웹0 |
| 11 | D1/D | `2024년 ‘대도시의 사랑법’이라는 작품 알아?` | 없음 | 카탈로그 영화352 우선·동명 TV236956 구분 |

분류는 단일 요청/comparison=false/splitAfter=null/constraints=[]를 유지한다. 참조 DETAIL은 media=ANY·title/contentId/releaseYear=null·정수 turn1이다. 소유자/방/최신 assistant/단일 기대 작품이 일치할 때만 position0/1을 인정하며 A2의 명시 첫 번째는1만 허용한다. 응답 보정·다른 route의 DETAIL 변환·질문 교체·실패 항목 삭제는 없다.

성공 턴마다 응답/저장·소유자 API 재조회·JDBC 본문/참조/소유권을 대조한다. 전체 뒤 비소유자 GET/POST404·무인증 POST401·그 요청의 SDK 증가0·메시지22개·Content352의 id/매체/제목/공개일 불변을 검사한다. 중단 시 실행기 finally에서 **이번 신규방만** 메시지 수를 관측한다. 성공 저장 파일 부재만으로 DB 쓰기0을 단정하지 않는다. 기존 개인 대화·계정·반응의 조회/변경·삭제는 범위 밖이다.

## 호출·시간·저장 한도 제안

| 항목 | 새 1회 범위 |
| --- | --- |
| OpenAI | CLASSIFY11+WEB5=최대16요청, 사전 유료 인증/토큰계수 호출0·재시도0 |
| 도구/출력 | 요청당 도구1/parallel=false/required/low context·보고 과금검색1 요구, 턴 공유 출력800토큰 |
| 입력/시간 | 분류50,000B·웹12,000B 이하, SDK6/60초·턴20초/WEB 여유5초·전체900초(원문 대기 포함) |
| 사전 읽기 | 고정 TMDB4 GET·공개 SQL READ ONLY2배치·계정 HTTP5회, 실패/만료 시 자동 재갱신0 |
| 제품 TMDB | 턴3/전체33 GET, 사전 포함 새 최대37 GET |
| 공식 제목 GET | 전체4/OTT턴2, 페이지당2초·128KiB·redirect/retry0 |
| 수동 원문 | 고유URL15/사례3·같은 URL 최초1열람, 별도 검색/추가 페이지/로그인 우회0 |
| 관람평 표본 | 출처당5/전체10개 이하·보이는 정렬 고정 |
| 서비스 쓰기 | 기존 전용 계정16/17 사용, 신규방4/메시지 최대22·해당 데이터만 대조, DDL/계정 변경0 |

TMDB4는 고정 제목 검색·TV261145/MOVIE1154154/동명 TV236956 상세다. SQL2는 고정 공개 카탈로그/매핑/schema의 초기/최종 배치이며 개인 대화 SQL이 아니다. 계정 HTTP5는 무인증 없는방GET401·로그인200×2/서명 JWT·계정 ID 확인·각 없는방GET404×2다. SQL2는 사전 배치 수이며 애플리케이션 일반 저장/조회 수와 구분한다. finally의 신규방 관측 외 별도 사후 SQL 배치를 추가하지 않는다.

기존 이 통합 흐름에서 기록한 TMDB39에 새 상한37을 더한 제안 상한은76이다. 프로젝트 전체 사용량 인증이나 과거 미사용분의 이월 승인이 아니다. 현재 사전 읽기는 만료됐으므로 실제 실행 때 새 범위 승인을 받은 뒤1회 갱신해야 한다. 읽기·계정·공식 요금/모델·출처 검토 준비·실행 승인은 hello/dispatch마다30분 이내 및 만료 전임을 확인한다. **청구 근거의 시각은 아래 사용자 지정 정책을 따르며 새 확인 시각으로 바꾸지 않는다.**

## 요금·예산·청구 재확인 생략 정책

이번 계획 작성 중 공식 [요금표](https://developers.openai.com/api/docs/pricing.md)와 [gpt-6-luna 모델 문서](https://developers.openai.com/api/docs/models/gpt-6-luna.md)를 실제 열람했다. Standard short 입력/출력 $0.10/$0.50, long $0.20/$0.75 per1M, 272K 초과 입력의 long 요금, 웹 $0.01/검색 호출+검색 내용 토큰의 모델 요금을 확인했다. 계획용 열람 완료 시각은 작업 폴더 official-pricing-review.json에 기록하며 실제 실행 전 요금만 다시 검증한다.

모델 context1,050,000과 최대 입력922,000은 다르다. 아래 계산은 기존 가드를 바꾸지 않고 더 큰 context 전체를 비용 산술에 사용하는 보수 proxy다. Standard·비지역 처리·추가 유료옵션 없음·할인 없음 전제를 유지한다.

| 항목 | 보수 산술 proxy | 내부 예약 |
| --- | --- | --- |
| 분류 | 50,000×0.20/1M+800×0.75/1M=$0.0106 | $0.02/회 |
| 웹 | 1,050,000×0.20/1M+800×0.75/1M+0.01=$0.2206 | $0.23/회 |
| 전체 | proxy11×0.0106+5×0.2206=$1.2196 | 최대11×0.02+5×0.23=**$1.37** |
| 신규 할당 제안 | **$1.50**, 내부 예약 뒤 여유$0.13 | 남은 할당을 추가 요청으로 전환하지 않음 |

예약/proxy는 제공자의 강제 청구 상한이 아니다. 원격 사용량/검색 수가 없거나 계약과 다르면 즉시 중단·예약 유지하며 자동 재시도/환급/감액하지 않는다.

최신 사용자 지시를 `USE_LAST_CONFIRMED_NO_RECHECK` 정책으로 고정한다. **청구 대시보드/API 조회·현재 금액/시각/별도 사용 재질문 없이** 마지막 확인값 B=$0.95를 사용한다. 그 답변 수신 시각은 2026-12-02 21:33:38 KST이며 대시보드의 독립적인 집계 시각은 아니다. 사용자 지시의 이번 수신 시각과 이 과거 청구 근거 시각을 구분한다. 현재 청구 검증=false·별도 외부 사용=UNVERIFIED·전체 미처리분 반영=UNVERIFIED·실제 청구 UNKNOWN으로 기록하며 fresh/현재/모두 반영으로 인증하지 않는다.

알려진 미정산 U는 원래 실행$0.29+V3$0.27+V4$0.29=**$0.85**다. 이를 그대로 유지하고 B+U+신규할당≤$5를 검사한다. 사용자 지정 근거로 계산하면 $0.95+$0.85+$1.50=**$3.30**, 계산상 여유$1.70이다. 이는 현재 잔액 인증이 아니다. 알려진 추가 내부 실행/예약이 생기면 U를 더하거나 중단하며 $0.85 아래 자동 감액하지 않는다.

새 V5 사실 검증기는 이 사용자 지시의 해시·정확한 정책·B/U·과거 근거 시각·currentSpendVerified=false를 새 준비/승인에 결합해야 한다. V4의 청구30분 freshness 검증을 그대로 호출하거나, 허위 현재 시각/allPendingIncluded=true로 통과시키지 않는다. 청구 근거 시각만 이 명시 정책으로 예외 처리하며 공식 요금/읽기/계정/출처/승인 유효기간과 전체$5/신규$1.50 산술 검사는 유지한다. 임의 `skip-budget` 플래그나 범용 freshness 우회는 만들지 않는다. 이 정책 변경은 기존 frozen 검증기를 수정하지 않고 새 V5에서만 구현한다.

## 소비된 부모 보존과 v3 단일 후계

아래 부모의 canonical 작업본 exact77파일을 새 준비·계획·승인에 고정한다. 실제 부모 증거는 canonical에서 읽고, 소스/bytecode는 각 checkout에서 검증한다. Eclipse에 실제 paid 증거를 복사하거나 canonical 전용 역사 파일의 부재를 우회하지 않는다.

| 기존 집합 | 파일 수/확인 상태 |
| --- | --- |
| 원래 paid / V3 paid / registry-v1 / V3 사전 읽기 | 13+9+1+20=43, 기존 V4 parent_evidence 그대로 |
| V4 paid / registry-v2 / V4 사전 읽기 | 13+1+20=34, 실제 사용량/저장·중단 증거 그대로 |
| 전체 실제 부모 | **77**, 파일 추가/삭제·SHA 변경도 거부 |

registry-v1은 launchId `295b6030dd14454eac24b5917d5daf65`, SHA `471e4cc2e934496266d73223e4d9c0a7b49d4d887a481d70aab246be3052227d`다. registry-v2는 launchId `6cb70a404433434584d32da7660d0476`, SHA `17cad334c65e6d9ec6c5082aeb68e0e51aeda8b91b601c6d5db2e48603ad8360`다. 둘 다 CONSUMED_NO_RESUME이며 기존 owner/승인/activation/run.lock 결합과 V3 terminal UNKNOWN·V4 A4 CLASSIFICATION_MISMATCH/STOPPED_REVIEW_REQUIRED 및 예약0.27/0.29를 확인한다. 부모를 성공·원격 취소로 재표시하지 않는다.

다음 경로는 **설계 전용이며 이번 작업에서 생성하지 않는다**.

- `target/external-integration-paid-registry-v3/successor.lock`
- `target/external-research-followup-v5-approved-v1`
- `target/external-research-followup-v5-readonly-v1`
- `target/external-research-followup-v5-preparation-20261202/prepared-v1.json`

v3는 소비된 v1/v2를 그대로 부모로 삼는 V5 **단 하나**의 후계다. 새 명시 승인은 이 관계와 신규 읽기/쓰기/비용 범위를 포함해야 한다. canonical 절대 경로·scope·순서·exact77/hash·두 launch/owner·terminal·미정산0.85·계획/양쪽 새 준비/소스/bytecode·청구 지시 해시·fresh 읽기/사실·새 승인 SHA를 결합한다. 같은 흐름의 미검토 추가 paid/registry는 거부한다. 사용자가 고르는 run dir·symlink/junction·임의 scope/부모/다음 registry 자동 생성은 없다.

새 읽기는 명시 읽기 승인 후 고정 디렉터리의 배타 claim/fsync를 먼저 하고1회만 수행한다. 새 유료 실행은 모든 공개 검증을 끝낸 뒤 v3를 exclusive directory create+fsync하고 새 launch/승인 SHA를 새 run.lock에 연결한다. 그 이후에만 OpenAI 비밀을 메모리로 조회한다. 부분 claim/빈 폴더·파일 쓰기 실패·claim 직후 종료·key 누락·첫 발송 전 실패도 소비되며 자동 삭제/재개하지 않는다. 승인 재사용·Eclipse 실제 실행·다른 폴더 실행은 거부한다.

## 실제 연결·진단의 구현 수용 계약

새 형제 실행기/테스트/기본 비활성 진입과 새 Java driver를 구현해야 한다. 현재 합성 전용 Session에 APPROVED 플래그를 추가하거나 과거 모듈/전역/factory를 monkeypatch하지 않는다.

| 경계 | 필요한 구현 |
| --- | --- |
| 같은 처리 본체 | 새 V5 Session.sdk·사용량/가드/진단 처리 하나를 OFFLINE/APPROVED가 공유, factory/메모리 인증/공개 전송만 모드별 선택 |
| 실제 SDK | api.openai.com:443·POST /v1/responses·표준 TLS/호스트 검증, 기본 비활성·승인 후 메모리 Bearer만 사용 |
| 시간/응답 | 턴 시작+20초 절대 마감·웹 여유5초, pin/승인 검사·fsync·스레드 대기·connect/request/headers/body 포함, 단계마다 재할당0, 200/JSON·SDK4MiB·redirect/proxy/retry/customCA 우회0 |
| 분류 진단 | 기존 V3 가드를 권위로 호출하는 순수 진단 결과 사용, RECEIVED 뒤 caller만 진단v2→STOP, 원문 보정/다른 route의 DETAIL 변환0 |
| 기록 수명 | PASS의 거부 진단0, 예약/발송 fsync 선행, 늦은 worker/동시 중단/중복 기록 차단, 진단 기록 전/후 실패도 중단·예약 유지 |
| 안전 정보 | operation 타입/허용 route/누락·포화 여분 개수와 고정 reason/field만, 값·임의 키·질문·본문·예외·헤더/URL·비밀 보관0 |
| Java/실 DB | 새 V5 scope/mode를 확인하는 공통 driver, OFFLINE=H2/합성·APPROVED=새 claim 이후 서명 계정16/17/신규방만, 기존 사용자 서버 재시작과 별개 JVM |
| 비밀 | 읽기 claim 뒤 필요한 allowlist 설정만, paid claim 뒤 OpenAI key, 자식 환경 제공자키/JVM 주입 제거·argv/로그/파일 비밀0 |

기존 합성 검사에서 사용한 가짜 시계도 caller/HTTP가 같은 기준이어야 한다. 전송 RETURNED/HTTP200/진단의 객체 식별은 분류·원문 지지의 성공이 아니다. 기록 실패로 마지막 이벤트가 없을 수 있으므로 마지막 행만으로 미발송/원격 성공을 단정하지 않는다.

## 원문 대조와 성공 판정

웹5사례는 저장·소유자 재조회 뒤 다음 발송을 멈추고 표시 주장별로 원문을 대조한다. 목적별 allowlist는 OTT_KR={netflix.com,tv.apple.com,namu.wiki}, TREND_KR={kobis.or.kr,kofic.or.kr,netflix.com}, REVIEW_KEYWORDS_KR={pedia.watcha.com,namu.wiki}를 유지한다. 검색 스니펫만으로 지지를 인증하지 않는다.

- OTT는 한국/매체/작품/판본·연도를 확인하고 공식 제목 페이지 후보와 현재 재생/구독/무료/가격 확정을 구분한다. Namu는 보조자료다.
- 관람평 키워드마다 공개 평가 본문의 직접 지지·표본 수/정렬·기간 또는 기간 미상·편집형 출처를 기록한다. 위키 줄거리로 관객 반응/전체 합의/긍부정 비율을 만들지 않는다.
- TV 화제성은 Netflix 한국 TV 작품/시즌·주간 기간·순위, 영화 흥행은 KOBIS/KOFIC의 대상 영화·관객수 등 열 이름·집계 기간을 대조한다. 실행일 D의 D-31~D만 최근으로 인정한다. 미등재/차단/빈 조회폼은 수치0이나 부재가 아니다.

최소 증거는 표시 주장/URL/권위/작품·매체·연도/지표·기간/열람KST·위치/표본·정렬/판정·이유다. 작성자 ID·전체 저작물·개인 대화는 저장하지 않고 부분 발췌 hash를 전체 HTML hash로 부르지 않는다. evidence를 완성하고 원장의 정확한 transcriptSha256와 evidence SHA에 묶은 review를 마지막에 원자 게시한다. humanReview=PENDING을 유지한다.

SUPPORTED와 긍정 주장 없는 정확한 SAFE_ABSTENTION은 진행할 수 있으나 자료 확보 수를 구분한다. UNVERIFIABLE/모순·분류/사용량/식별/소유권/원문/한도/시간/인증 실패는 전체 중단하고 이후 NOT_RUN이다. 빈 evidence 일괄 게시·자동 재시도·출력/질문 교체는 없다. 전체11턴 완료 여부, 구조/저장/권한, 웹5개 각각의 지지/안전 안내/미검증 결과를 따로 보고한다.

## 단계와 인계

1. 다음 단일 기능: 이 계획의 새 V5 형제 실행기/단일 후계·청구 지시 정책을 **기본 비활성**으로 구현하고, 실제 key/계정/DB/API/승인/paid/readonly claim 없이 모의 검사한다. 새 준비는 불변으로 남기고 기존 준비를 다시 봉인하지 않는다.
2. 같은 본체 두 모드의 합성11턴 정상·A4 객체별 거부·사용량/시간/기록 실패·늦은 worker/비노출·청구 정책/예산·77부모 exact 보존·canonical/경로/동시 claim 경쟁1성공·기본 비활성/과거 승인 거부를 검증한다. 양쪽 선택 동기화·해시와 Java17 검사를 마친다.
3. 구현/검사 결과가 검토 가능해진 뒤, 고정11턴/SDK16/신규$1.50·읽기/저장/원문 한도·v1/v2 보존/v3 단일후계에 대한 **새 실행 승인만** 요청한다. 청구액/시각/별도 사용은 다시 묻지 않는다.
4. 승인 후 읽기1회→새 요금/읽기/계정/출처 사실과 마지막 확인 청구 정책 결합→유료1회/원문 검토→실패 시 중단·증거 보존 순서다. 같은 승인으로 재실행하지 않는다.

이번에는 계획 표/fixture 질문·목적 일치, Decimal 산술, 부모 exact77/기존876핀·양쪽 준비/이전 합성 binding·bytecode·제안 경로 미생성·로컬 링크와 문서2개 동기화만 검사한다. 이전 Python39/Java15를 재실행하거나 새 실제 승인을 생성하지 않는다. 증거는 `target/external-research-followup-v5-plan-20261202`, Eclipse 백업은 실행 프로젝트 `target/external-research-followup-v5-plan-sync-20261202/before`다. 지금 사용자 계정/키/백엔드 작업은 없고 Eclipse F5만 필요하다.
