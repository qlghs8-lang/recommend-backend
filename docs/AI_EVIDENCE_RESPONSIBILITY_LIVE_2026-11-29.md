# 분리 계약의 기본 비활성 실제 개발평가 경로

## 2026-11-29 실제 평가 종료·읽기 전용 검토

사용자가 전용 키를 비공개 launcher에 입력해 **고정 평가를 한 번 실행했고 `EVALUATION_COMPLETE_CONTRACT_ONLY`로 완료**했다. 실제 opt-in acceptance는 **1 PASS/169.675초**다. 에이전트 환경에는 전용 키가 없었으며 에이전트는 기본 준비와 종료 후 읽기 전용 검토만 수행했다. 새 호출/자동 재시도는 추가하지 않았다. 아래 준비 기록은 이 실제 실행 이전의 이력이다.

전체 20step/73후보를 검사했다. 의미17호출/61후보와 구조3우회/12후보이며 실패0/미시도0다. D01 빈 후보 control은 유지한다.

| 사례 | 후보 | SUPPORTED | INSUFFICIENT_EVIDENCE | CONTRADICTED | NOT_REQUESTED |
| --- | ---: | ---: | ---: | ---: | ---: |
| D01 | 0 | 0 | 0 | 0 | 0 |
| D03 | 19 | 1 | 18 | 0 | 0 |
| D06 | 12 | 1 | 4 | 7 | 0 |
| D07 | 12 | 1 | 10 | 1 | 0 |
| D08 | 1 | 1 | 0 | 0 | 0 |
| D09 | 16 | 1 | 15 | 0 | 0 |
| D15 | 12 | 0 | 0 | 0 | 12 |
| D17 | 1 | 0 | 1 | 0 | 0 |
| 합계 | 73 | 5 | 48 | 8 | 12 |

D15는 서버가 구조 조건을 재검사한 뒤 무인용 NOT_REQUESTED로 기록했다. 따라서 이번 실행에서 모델에 영화 유형을 인용으로 다시 입증하도록 요구하지 않았다. 이 결과는 전체 자연어 조건 추출이나 의미 품질 합격을 뜻하지 않는다.

지원5건은 모델 선언으로 코코41/월•E49/마스크117/프리 솔로47/슬기로운 감빵생활397이다. 이전 평가의 비교 가능한 의미61쌍에서는 지원4/부족53/모순4였고, 이번에는 지원5/부족48/모순8이다. 기존 지원4는 유지됐고 부족1이 지원으로, 이전 모순4는 부족으로, 부족8은 모순으로 바뀌었다. 원문·후보는 같지만 계약과 지시문이 달라졌으므로 이를 정확도·품질 향상·동일 조건 반복 안정성 점수로 사용하지 않는다.

사후 잠정 관찰에서 D06의 모순7건은 사람/가족/학교/거주 등의 서술로 설정과의 불일치를 주장한다. 시간·공간·관계 범위에 대해 인용이 모순을 충분히 입증하는지는 독립 검토가 필요하다. D07의 다른 주인공/이야기를 이유로 한 모순1건과 새 D09 지원도 같은 검토 대상이다. 이 설명은 결과에 적힌 이유를 정리한 것이며 정답 라벨이나 의미 합격 판정이 아니다. 선언·전이 자료는 작업본 `target/evidence-responsibility-run-review-20261129/{declaration-review-not-gold,declaration-transitions-not-gold}.json`에 보존했다.

사용량은 **입력33,128/캐시0/출력25,266/추론12,480(출력의 부분집합)**, 확인17/미상0이다. 신규 예약 **$0.292785900**, 누적 **$1.994072100**, 승인총$3/실청구UNKNOWN이다. 실제 출력이 허용량보다 적어도 예약을 차감하지 않았다. 기존 실패 예약과 세 이전 paid 원장·결과도 유지한다.

작업본 canonical `target/evidence-responsibility-live-20261129/paid/{journal.jsonl,result.json}`은 40항목 hash chain/START·END/17예약·17결과·3우회와 header의 정책·계획·과거 이력 연결을 확인했다. 원장SHA256=`c06f798e1484323c88cffc7c6f6f97fbb7bdc63df52cf735b390ef99565cfef0`, 결과SHA256=`50c1bc1da5871a0712ee55a96bc0a39a6a6a7cf4d96663f5e81000ffa6cb53c6`이다. Eclipse는 같은 canonical 경로를 공유하며 paid 파일을 별도 복사하지 않는다.

작업본 target의 읽기 전용 `SplitLiveReview.java`는 현재 고정 계획을 역사적 가격 시각으로 재구성하고, 원장 replay/snapshot을 대조한 뒤 저장된 구조화 선언을 응답 형태로 재구성해 분리 계약 validator로 73후보를 다시 검사했다. provider factory/run/키 조회는 호출하지 않는다. 성공 원시 응답 본문은 저장하지 않았으므로 성공 본문의 SHA를 독립 재계산할 수는 없으며, 원장에 기록된 response hash를 보존하고 구조화된 선언의 인용·그룹·ID·snapshot 계약을 재검사한 것이다. 의미적 함의는 인증하지 않는다. 영수증은 같은 target의 `live-review.json`이다.

이 실제 평가 종료 검토에서 코드는 바꾸지 않았다. 준비 때 작업본/Eclipse 각각65 Java/4 Python PASS는 이전 이력이며 이번에 재실행하지 않았다. 이번 source 기본 준비 acceptance1과 실제 opt-in acceptance1을 구분하고 모델 호출17에 합산하지 않는다. 기존 고정52/유료이력10·75입력pin은 양쪽 일치, 기존paid9/관련target22와 새paid3파일을 보존한다. validation24는 hash만 확인하고 질문은 읽거나 실행하지 않았다. 문서3개 선택 동기화/기존3백업·hash 대조를 수행했다. 최종 증거는 작업본 `target/evidence-responsibility-run-review-20261129/verification.json`이다.

의미품질UNJUDGED/독립사람0/2/wholeRequestVerified=false/applicationEligible=false/meaningCertified=false를 유지한다. 제품 연결·4단계 전체 완료는 아니다. **다음 단일 기능은 실제 의미61쌍의 독립 검토를 위한 블라인드 패킷·빈 양식·수용 기준 준비**다. 모델 선언과 Codex 사후 주석을 독립 정답으로 노출/사용하지 않고 새 요청 전 시작하지 않는다. 완료 START 원장을 삭제·초기화·재개하거나 추가 유료 호출을 자동 시작하지 않는다. 이번 문서 변경은 Eclipse F5만 필요하다.

## 이전 준비 기록

2026-11-29 KST. `EVIDENCE_RESPONSIBILITY_LIVE_V1`은 테스트 전용 새 실행기·별도 영속 원장·정책·launcher다. 이번 작업은 준비와 무과금 검증이며 실제 provider 호출/새 paid 예약/서비스 DB 쓰기/제품 연결은 없다. 기존 세 유료 실행기의 코드·정책·원장·결과와 분리 계약/메모리 SDK 어댑터는 보존했다.

## 고정 계획과 책임

기존 공개 개발 8사례/73후보/20배치(빈 D01 포함)의 후보·조건·원문을 유지한다. 의미 그룹이 없는 3배치/12후보는 `SERVER_ONLY`/`NOT_REQUESTED`로 기록하며, 비용 예약/SDK 요청/사용량이 없다. 의미 17배치/61후보만 새 분리 계약의 SDK wire를 생성하고 예약한다. 질문/작품 예외는 없다. 전체 입력 196,608 UTF-16/모의 예약 2,000,000단위, 배치당 후보 최대4/출력4,096/요청20초/전체 loop420초/재시도0 상한을 적용한다. 서버 전용 snapshot 조회도 worker deadline으로 제한한다.

새 header는 정책 hash, 계획 hash, 과거 이력 hash, 기존 누적 예약과 세션 상한, 20개의 순서 있는 step을 담는다. step은 분리 계약 fingerprint와 서버 전용 여부, 의미 wire의 hash/바이트/proxy/출력 허용량/예약을 묶는다. 원문·조건·후보 snapshot·instruction은 계약 fingerprint에 이미 묶이며 context JSON hash도 계획 hash에 포함한다. TEST/LIVE와 transport 종류를 일치시켜 loopback이 LIVE 영수증을 만들거나 provider가 TEST gate를 이용하지 못하게 한다.

실제 경로는 새 계약의 parameters를 사용하고 동결된 이전 `EvidenceSingleQuoteEvaluation.decode`의 순수 SDK 응답 검사만 재사용한다. 모델/tier/사용량/상태/메시지/거절·크기 검사 후 현재 snapshot과 새 계약의 인용/그룹/ID 범위를 다시 검사한다. 구조 조건은 서버가 검사하고 의미 지원·모순은 모델 선언으로 남긴다. 실패 본문은 고정 공개 개발 평가의 로컬 계약 위반일 때만 최대65,536 UTF-16로 남긴다. provider 오류 본문/원래 exception cause/키는 결과에 남기지 않는다. 응답을 자동 수정하거나 재시도하지 않는다.

## 현재 가격과 누적 예산

2026-11-29 08:24:51 UTC(17:24:51 KST)에 [공식 Standard 가격표](https://developers.openai.com/api/docs/pricing.md)를 재검토했다. gpt-6-luna의 백만 토큰당 단기 입력 $0.10/출력 $0.50, 장기 최대12h cache-write $0.50/출력 $0.75와 지역10% 가산을 반영해 보수 예약 입력 $0.55/출력 $0.825를 유지한다. 검토는 **2026-11-30 17:24:51 KST까지** 유효하다. 새 정책만 이 시각을 사용하며 이전 정책의 날짜는 바꾸지 않는다.

proxy는 의미 요청별 `wireBytes+16384` 입력과 출력4,096에 위 단가를 적용한다. 새 고정17호출의 전체 예약 proxy는 **$0.292785900**, 기존 누적 **$1.701286200**에 전부 더하면 **$1.994072100**이다. 세션상한 $0.50/기존 승인총 $3를 유지하며 `CHAT_EVAL_MAX_USD`가 더 작으면 그 값을 따른다. 큰 값으로 기존 한도를 높이지 않는다. 이 바이트 proxy는 실제 token count나 청구 상한 인증이 아니며 실청구는 UNKNOWN이다. 이번 loopback의 TEST 예약을 실제 비용에 합산하지 않는다.

새 preflight는 양쪽 정책/75개 입력 pin, 새 가격의 미래/만료/24시간 경계, 기존 고정 계획과 이력을 검증한다. 이전 단일근거 계획은 당시 유효 시각으로 HTTP 없이 재구성하고, 완료 paid의 journal/result hash·계획 연결·hash chain·START/END·20예약/원장 snapshot과 누적 $1.701286200을 대조한다. 과거 실패 예약도 유지한다. 현재 LIVE는 START 및 각 step 예약 전에 실제 현재 시각으로 이 검사를 다시 수행한다. 과거 시각은 새 호출의 가격 검사에 사용하지 않는다.

## 영속 원장과 실행 제어

양쪽 checkout은 작업본의 단일 canonical 경로 `target/evidence-responsibility-live-20261129/paid`를 공유한다. 기본 준비는 이 디렉터리에 원장/잠금을 만들지 않는다. LIVE 실행은 이 경로만 허용하며 파일 lock으로 동시 소유자를 차단한다. TEST/loopback 원장은 각 checkout `target/split-journal-test-*` 아래에만 별도로 만든다.

원장은 HEADER → START → (RESERVE/RESULT 또는 BYPASS) → END 순서다. sequence/previous/hash chain을 검사하며 매 기록 후 `force(true)`로 확정한다. 예약의 force 확인이 끝나기 전에 HTTP dispatch하지 않는다. BYPASS는 0비용/0토큰만 허용한다. 잘못된 순서·중복 예약·부분 기록·중복 JSON key·변조·header drift·과도한 예약은 차단한다. 완료 END에는 전 step 처리가 필요하다. payload/키는 원장에 저장하지 않고 응답 hash·상태·확인된 사용량·취소 상태만 기록한다.

START 이후에는 성공/실패/중단과 관계없이 재개할 수 없다. 예약 후 crash나 timeout은 미상 사용량으로 남기며 차감하지 않는다. 실패하면 다음 호출을 중단한다. HTTP timeout 시 취소를 요청하고 로컬 종료를 최대750ms 확인해 기록한다. 종료 여부가 불명확하면 그대로 unknown이며, 늦은 worker는 원장·결과·사용량을 갱신할 수 없다. provider retry/connection retry/redirect/proxy를 비활성화했고 raw body는262,144바이트로 제한한다.

## 기본 준비와 명시적 실행 경계

```powershell
.\scripts\run_evidence_responsibility.ps1
```

기본 launcher는 `-DevidenceResponsibilityV1=false`로 현재 가격/이력/checkout/계획/한도를 준비하고 `readiness.json`을 남긴다. 키를 읽거나 새 paid 원장을 만들지 않는다. 가격/한도/기존 원장이 차단하면 키 입력 전에 중단한다.

별도 명시적 `-Run` 분기는 준비 통과 후에만 전용 키를 숨김 입력하고, 전용 JVM opt-in/launch marker를 함께 요구한다. key를 채팅/명령행 인자/파일에 저장하지 않는다. 임시 키/marker와 현재 디렉터리는 종료 시 복구한다. 이번 세션에서는 이 분기를 실행하지 않았다. 새 실제 실행은 별도 사용자 요청에서 진행한다. 실패한 START 원장을 삭제/초기화/재개하거나 원래 paid에 이어 쓰지 않는다.

## 검증과 제한

무과금 검사는 실제 SDK/127.0.0.1 loopback과 합성 공개 응답을 사용한다. 20step/17호출/3우회, 예약·usage·전체 후보 범위, 원장 force/재생/다른 JVM lock, crash·손상·순서·완료 gate, 현재 가격·checkout drift·낮은 상한, provider 오류/사용량 오류/위조 인용/timeout·늦은 결과/서버 조회 timeout/transport mode gate를 검사한다. launcher는 WinPS/pwsh의 synthetic Maven stub으로 기본 경로·숨김 합성키·만료 차단·실패 후 무재시도/정리를 검사한다. 초기 sandbox의 loopback 소켓 권한 오류는 허용된 로컬 실행으로 재검증한다.

최종 검사·동기화 결과와 보존 증거는 `AI_PROGRESS.md`와 `target/evidence-responsibility-live-20261129/{prepared-plan,loopback-evaluation,readiness,verification}.json`에 기록한다. validation24는 hash만 확인하며 질문을 읽거나 실행하지 않는다. Codex 사후 주석을 정답으로 쓰지 않는다.

실제 provider의 새 schema 수용/모델 행동·청구·원격 취소 완료는 미검증이다. 의미품질 UNJUDGED/독립 사람0/2/wholeRequestVerified=false/applicationEligible=false/meaningCertified=false를 유지한다. loopback 성공이나 구조 PASS는 전체 원문 추출 완전성·의미 함의를 인증하지 않는다.

## 다음 단일 작업

새 요청에서 유효한 현재 가격/한도/공동 원장 gate를 재확인한 뒤, 고정17의미배치의 실제 개발 평가를 한 번 실행하고 원장/결과·계약·사용량·예약을 검토한다. 실제 키는 비공개 터미널만 사용한다. 독립 의미 품질 수용/제품 연결과 구분하며 자동 재시도는 하지 않는다.
