# V6 실제 사전 읽기 결과와 유료 단계 검토

2026-12-03 KST. **READ_ONLY_READY_PAID_APPROVAL_REQUIRED / paidExecutionApproved=false / humanReview=PENDING**.

사용자는 목적지·전송 데이터·비밀 사용·영구 읽기 소비를 명시한 질문에 **“위 범위의 실제 사전 읽기 1회 승인”**으로 답했다. 앞선 자동 승인 거부는 프로세스 시작 전이었고, 이 답변 후 동일한 고정 실행기를 한 번만 실행했다. 거부 기록은 덮어쓰지 않았다.

## 실제로 확인한 결과

| 항목 | 실제 결과 |
| --- | --- |
| 공개 로컬 SQL | READ ONLY2배치 완료. 최초/최종 스키마·고정 공개 작품/매핑 사실 불변 |
| TMDB | 고정 GET4회 완료. TV261145/영화1154154/동명TV236956 식별 통과 |
| 전용 계정 | ID16/17, 로그인200/200, JWT 서명·uid 검사 통과 |
| HTTP 권한 | 무인증401, 인증된 missing-room404/404. 총5회 |
| 읽기 상태 | READ_ONLY_READY_PAID_APPROVAL_REQUIRED, stopped 없음. 별도 검사 JVM 정상 종료 |
| 유료/쓰기 | OpenAI0, 유료 claim/예약0, 새 방/메시지0, 애플리케이션 쓰기 endpoint0, DDL/DML0 |

사전 SQL2배치 외에 계정 검사 앱이 전용 계정을 조회했다. 위 SQL2를 전체 서비스DB query 횟수라고 표현하지 않는다. 실제 비밀은 승인된 기존 loader/설정에서 메모리로 사용했고 값·원문 응답·개인 대화를 채팅에 출력하거나 Eclipse에 복사하지 않았다. 사용자의 기존 백엔드/JVM을 중지·재시작하지 않았다.

읽기 승인 유효 기간은 **2026-12-03 18:00:24.544360~18:30:24.544360 KST**이며 readiness 관측은18:03:07 KST다. 읽기 scope와 승인 bytes/owner·양쪽 준비/부모107/정책·receipt13·공개 evidence4 SHA를 다시 검증했다. 이 시간을 연장하거나 읽기 claim을 삭제·재개하지 않는다. 만료 후 “계속”을 자동 갱신 승인으로 해석하지 않는다.

## 유료 단계의 공개 전제 확인

OpenAI Docs 스킬을 사용해 실제로 연 [공식 Standard 요금](https://developers.openai.com/api/docs/pricing.md)의 gpt-6-luna는 1M 토큰당 단문맥 입력$0.10/출력$0.50, 장문맥 입력$0.20/출력$0.75로 고정 계약과 일치했다. [공식 도구 요금](https://developers.openai.com/api/docs/pricing)은 웹 검색1천회당$10와 검색 내용 토큰의 별도 모델 요금을 명시한다. [공식 모델 문서](https://developers.openai.com/api/docs/models/gpt-6-luna)는 문맥1,050,000 및 Responses/웹 검색 지원을 명시한다. 이는 이 계정의 접근권·실제 호출 성공을 인증하지 않는다.

고정 pricing 필드와 역사 청구 정책을 `operator-facts.json`으로 결합해 검증했다. 현재 청구액/시각/추가 사용 여부는 조회·재질문하지 않았다. 과거 확인$0.95·미정산$0.87·실제 청구UNKNOWN/currentSpendVerified=false·추가사용/전체반영UNVERIFIED를 유지한다. sourceReview는 고정 allowlist와 수동 대조 절차의 준비를 뜻하며 모든 사이트 접근·주장 지지의 인증이 아니다. 실제 원문 열람은 이 사전 읽기에서0이고 humanReview=PENDING이다.

## 아직 승인하지 않은 실제 유료 1회 범위

아래 내용은 검토 범위이며 실행 가능한 paid 승인 파일이나 v4 claim은 만들지 않았다. [기존 V6 계약](AI_EXTERNAL_RESEARCH_USAGE_V6_CONTRACT_2026-12-03.md)의 모델/출력/예산/재시도·질문/순서를 유지한다.

- **OpenAI:** `https://api.openai.com:443/v1/responses`에 기존 OpenAI 키를 Bearer 인증으로 메모리에서만 사용한다. 전송 데이터는 봉인된 공개 테스트 질문11개, 분류/출처 규칙, 공개 작품·카탈로그 정보, 이번 새 테스트 방의 한정된 대화 이력이다. 이메일·비밀번호·JWT·DB 인증·과거 개인 대화는 전송하지 않는다. `gpt-6-luna` Standard, `store=false`, CLASSIFY11+WEB5=최대16회, 재시도/사전 유료 인증/토큰계수 호출0이다.
- **시간/출력:** A1/A3/A4/A2/A5/B1/B3/B2/B4/C1/D1 순서, 턴 공유 출력800/시간20초·WEB여유5초, 전체900초, SDK6회/60초를 유지한다. 분류 배분544는 그대로이며 응답 보정·한도 소진 가설을 확정하지 않는다. pin 검사/기록 비용도 같은 마감에 포함되므로 실제 성공은 아직 미검증이다.
- **로컬 쓰기/권한:** 별도 loopback 검사 앱과 로컬 MySQL `127.0.0.1:3306/myproject`에서 기존 전용 계정16/17을 사용한다. 새 방4개/메시지최대22개만 만들며, 이번 방의 저장·history·JDBC·다른 소유자404/무인증401을 대조한다. DDL·계정 변경·기존 대화 조회/삭제0이다.
- **공개 보강/원문:** TMDB에 고정 공개 검색/작품 ID·언어/credits와 TMDB 토큰을 보내 제품 GET최대33회(완료된 사전4회와 별도), 공식 제목 GET최대4회, 수동 고유 URL최대15/사례3을 허용하는 범위다. 목적별 도메인은 OTT={netflix.com,tv.apple.com,namu.wiki}, 화제성/흥행={kobis.or.kr,kofic.or.kr,netflix.com}, 관람평={pedia.watcha.com,namu.wiki}다. 공식/수동 페이지에는 제공자 키·계정·DB 비밀을 보내지 않는다. 모델이 웹 검색 도구를 사용할 때 공개 검색 내용이 OpenAI 검색 처리에 사용된다. 로그인/차단 우회·별도 검색·추가 페이지·작성자ID/전체 저작물 저장은 하지 않는다.
- **수동 대조:** 웹5사례의 저장 뒤 다음 발송을 멈춰 표시 주장과 원문을 대조한다. 작품/매체/연도/KR/기간·지표·표본·정렬을 확인한다. SUPPORTED 또는 긍정 주장 없는 정확한 SAFE_ABSTENTION만 진행 가능하고, 미검증/모순/어느 계약 실패도 전체 중단한다. 검색 스니펫만으로 지지를 인증하거나 빈 evidence를 자동 게시하지 않는다.
- **단일 소비/비용:** 소비된 registry-v1/v2/v3를 보존하고 단 하나의 새 v4와 새 paid/run.lock·owner/launch를 생성한다. 첫 발송 전 실패·부분 기록도 소비되고 삭제·재시도·재개하지 않는다. 새 할당$1.50, 내부 예약 최대11×$0.02+5×$0.23=$1.37, 역사 전체 한도$5를 유지한다. $0.95+$0.87+$1.50=$3.32는 역사 정책 산술이며 현재 잔액/실제 청구 상한 인증이 아니다. 남은 금액을 추가 호출에 쓰지 않는다.

현재 유료 승인·v4·paid 폴더는 미생성이고 OpenAI 키도 조회하지 않았다. 이 구체적 유료 범위에 대한 별도 명시 승인 후, 아직 유효한 읽기/요금/출처 사실과 SHA에 결합한 새30분 paid 승인만 만들 수 있다. 만료/입력 변경이면 실행하지 않으며 자동 repin·새 경로 선택으로 우회하지 않는다.

증거는 `target/external-research-usage-v6-live-review-20261203/read-execution-result.json`, `readiness-review.json`, 실제 읽기 폴더의 고정 보고서/receipt다. 기존 증거107/10폴더·준비/bytecode/설정은 보존했고 실제 읽기 증거는 Eclipse에 복사하지 않는다. 문서/진행 기록만 선택 동기화한다.
