# V8 실제 검증 범위 검토

2026-12-05 KST. **REVIEW_READY_NOT_APPROVED / 실제 조회·claim·예약0**. 이 문서는 승인이나 실제 읽기 결과가 아니다. [V8 구현 계약](AI_EXTERNAL_RESEARCH_USAGE_V8_CONNECTION_2026-12-04.md)의 봉인 입력을 변경하지 않는다.

현재 작업본/Eclipse 준비 SHA는 각각 `c005b8b8b1ed359a4503487d9f6e28e0d7d44bc7f932ef7df1daaaa4f78b13d1` / `062570bc77e4391c810c0c06ad6e77ce1936f24d5d489b8b7fb9960c43a6478b`다. 새 전체 context 검사를 통과했고 부모156과 새 실제 경로 부재를 확인했다. 기존 Python185/Java14/명령4/변조25 통과는 보존했으며 현재 같은 검사를 다시 실행한 것으로 표현하지 않는다.

## 제안하는 단 한 번의 실행

사용자의 새 구체적 승인을 받은 뒤 사전 읽기1회를 수행한다. 읽기 통과·최신 공식 모델/Standard 요금·facts 검토·동일한 준비 해시·30분 유효 범위가 모두 충족될 때만 유료1회를 이어서 진행한다. 하나의 명시적 조건부 승인으로 두 단계를 묶되 어느 조건도 생략하지 않는다. 현재 승인 파일이나 facts 예시는 만들지 않았다.

| 단계 | 목적지·데이터·최대 범위 |
| --- | --- |
| 공개 사전 TMDB | `api.themoviedb.org:443`, 기존 TMDB 토큰과 검색어 amazing digital circus·TV261145/영화1154154/TV236956, GET4회 |
| 공개 사전 DB | `127.0.0.1:3306/myproject`, 기존 DB 인증으로 공개 작품/매핑/스키마 READ ONLY SQL2배치 |
| 계정 검사 | 별도 loopback 앱에서 전용 계정16/17 조회, 기존 이메일/비밀번호/JWT로 로그인·인증 HTTP5회. 필요한 TMDB/JWT/계정/DB 설정은 기존 사용자 환경·설정에서 메모리로만 사용 |
| 조건부 OpenAI | claim 후 기존 OpenAI 키를 메모리에서 Bearer 인증으로 사용, `api.openai.com:443/v1/responses`에 고정 공개 질문/규칙/공개 작품 정보/이번 새 테스트 대화 이력만 전송. 이메일/비밀번호/JWT/DB 인증/과거 개인 대화는 보내지 않음 |
| 조건부 로컬 쓰기 | 동일 DB·loopback 앱에서 계정16/17로 새 방4개/메시지최대22개만 생성·검증. DDL/계정 변경/기존 개인 대화 조회·변경·삭제0 |
| 조건부 공개 보강 | TMDB 추가 GET33회, 공식 제목 GET4회, 수동 고유URL15개/사례3까지. netflix.com·tv.apple.com·namu.wiki·kobis.or.kr·kofic.or.kr·pedia.watcha.com의 목적별 allowlist를 유지하며 공개 페이지에 계정/DB/제공자 비밀을 보내지 않음 |

모델은 gpt-6-luna Standard/store=false, CLASSIFY11+WEB5 최대16회·SDK6회/60초·재시도0, 턴 출력800/분류544·공유20초/전체900초다. 모델/출력/예산/질문/순서를 바꾸거나 응답을 보정하지 않는다. 최신 요금이 계약과 다르거나 확인 불가이면 중단한다. 현재 청구액/시각/추가 사용 조회는 하지 않는다.

웹5사례 저장 뒤 다음 발송을 대기시키고 표시 주장·작품/매체/연도/KR·기간/지표·관람평 표본/정렬을 허용 원문과 대조한다. SUPPORTED 또는 긍정 주장 없는 정확한 SAFE_ABSTENTION만 진행한다. 미검증/모순/계약 실패는 전체 중단한다. 검색 스니펫만으로 지지를 확정하거나 빈 evidence를 자동 게시하지 않는다. humanReview=PENDING은 유지한다.

## 단일 소비·비용·보존

새 scope는 EXTERNAL_RESEARCH_USAGE_V8, registry-v6/read-v8/paid-v8의 고정 경로만 사용한다. 기존 v1~v4와 실패한 V7 읽기·부모156은 보존하고 v5도 생성/사용하지 않는다. 첫 발송 전 실패나 부분 기록도 해당 단계를 소비하며 삭제·재시도·재개하지 않는다. 실패한 승인/결과를 다른 후계에 전용하지 않는다.

새 할당 제안$1.50/내부 예약최대$1.37/전체 한도$5, 과거 확인$0.95/미정산$0.89/청구UNKNOWN을 유지한다. $0.95+$0.89+$1.50=$3.34≤$5는 역사 정책 산술이며 현재 잔액 인증이 아니다. currentSpendVerified=false·추가사용/전체반영UNVERIFIED 유지, 남은 금액으로 추가 호출하지 않는다.

모든 실제 실행은 canonical 작업본에서만 허용한다. Eclipse·사용자의 실행 JVM은 중지/재시작하지 않는다. 기존 소스/Java/준비/index/실제 증거는 재봉인하지 않는다. 비밀 값·OpenAI 원문 JSON·예외 메시지를 채팅에 출력하거나 Eclipse에 복사하지 않는다. 실제 승인/원장/읽기 증거도 실행본에 복사하지 않는다.

새 canonical 전용 `target/external-research-usage-v8-live-review-20261205/run_reviewed.py`는 기본 비활성이다. 승인 누락/잘못된 scope·준비/명시성·만료·schema 거부9사례를 실제 진입 trap/audit로 확인했다. 정상 문서 사례는 메모리 전용 합성이며 실제 승인 문서를 만들지 않았다. wrapper는 새 사용자 답변·준비/계약/부모/정책·시간·한도에 묶인 승인 receipt SHA가 없으면 진입하지 않는다. 읽기 후에는 readiness/facts 검토의 해시 결합이 추가로 필요하다.

준비/합성 통과는 계정 접근·실제 응답·전체11턴/저장/원문 지지·청구 성공을 보장하지 않는다. 현재 실제 승인/읽기/paid claim·예약0이며 사용자의 키/계정/청구 확인은 필요 없다. 이 구체적 범위에 대한 승인/보류만 확인한다.
