## 2026-12-17 Final Phase 4 실제 환경 통합 QA

- **Current phase / status:** [실측 및 종료 판정](AI_FINAL_ROADMAP.md#final-phase-4--2026-12-17-실제-환경-통합-qa) Phase 4 종료, 4/5 완료.
- **Completed in this session:** Edge 로그인·새 방·동명 역순 비교·영화 추천·매 턴 복원 통과. 치명 결함 관측 0건.
- **Files changed:** AI_FINAL_ROADMAP.md, AI_PROGRESS.md. 제품·테스트 변경 및 Eclipse 복사 없음. 핵심 Java 6개 해시 일치.
- **Tests run and results:** Eclipse mvnw.cmd -o spring-boot:run, npm.cmd start, node target/p4-browser.cjs. 본 실행 3/3 SSE와 GET 및 화면 일치. 이번 세션 격리 회귀 재실행 없음.
- **Decisions / assumptions verified:** 첫 본문 수집 실패와 승인된 재실행 포함 4턴, OpenAI 5/6회, 웹 검색 0. QA 계정 정리 및 임시 서버 종료.
- **Open issues / blockers:** 실행 DB 동명 최대 2편. 추가 승인 H2 실모델 2회 중 P4Check 합성 제목 단독 CLARIFY로 목록 생성 실패. P4Follow 고정 목록 후속 3→1과 SSE·GET 통과. 총 OpenAI 7회. 추가 호출 없음.
- **Next single feature:** 별도 요청 시 Phase 5. 미착수.
- **First files to inspect next session:** AGENTS.md, AI_FINAL_ROADMAP.md, AI_PROGRESS.md.

## 2026-12-17 Final Phase 3 종료

- **Current phase / status:** [최종 로드맵 및 장애 재현](AI_FINAL_ROADMAP.md#final-phase-3--2026-12-17-안정성과-일관성) 3/5 완료.
- **Completed in this session:** 완료 UUID 재전송 중복 저장 재현 및 차단. 장애 세트 중복 저장·타인 접근 성공 0건. 오류 후 재시도 및 최초 완료 SSE와 GET 일치.
- **Files changed:** ConversationStreams, IsolatedStreamChatSmoke, AI_FINAL_ROADMAP, AI_PROGRESS.
- **Tests run and results:** python -B scripts/check_chat_streams.py 양쪽 각각 Java 800/800, HTTP/SSE 39요청 98검증 PASS. 시간·출력·도구 한도 검증. 외부 호출 0.
- **Decisions / assumptions verified:** 단일 서버 최근 완료 키 4,096개. Eclipse target/final3-20261217-160546에 두 파일 백업, 원본·백업 및 동기화 SHA-256 일치.
- **Open issues / blockers:** 재시작·퇴출 후 보호 없음. 실제 모델·비용·실행 DB·브라우저 미검증. 앱 미재시작. Eclipse F5 후 백엔드 중지 및 재실행 필요.
- **Next single feature:** 별도 요청 후 Final Phase 4 실제 환경 통합 QA. 미착수.
- **First files to inspect next session:** AGENTS.md, docs/AI_FINAL_ROADMAP.md, docs/AI_PROGRESS.md, docs/AI_FINAL_QA.md.

## 2026-12-17 Final Phase 2 종료

- **Current phase / status:** [최종 로드맵 및 고정 평가](AI_FINAL_ROADMAP.md#final-phase-2--2026-12-17-사전-고정) 2/5 완료.
- **Completed in this session:** 동점 구간 최근 3턴 추가 감점. 빈 이력·동률 각각 반복 12→0/36. 우세·감점 각각 드라마 36/36 유지. 조건 위반·후보 외 ID 0.
- **Files changed:** CatalogReranker, CatalogRetrieverTest, AI_FINAL_ROADMAP, AI_PROGRESS.
- **Tests run and results:** 기준선 실행은 입력 변경으로 최종 해시 실패. 변경 후 python -B scripts/check_chat_streams.py 양쪽 각각 Java 800/800, HTTP/SSE 34요청 89검증 PASS. 외부 호출 0.
- **Decisions / assumptions verified:** Eclipse target/final2-20261217-153518 백업 및 Java 2개 SHA-256 확인. 기존 선호 구간 유지.
- **Open issues / blockers:** H2와 합성 반응 집계 기준. 실제 모델·DB·브라우저 미검증. 앱 미재시작. Eclipse F5 후 백엔드 중지 및 재실행 필요.
- **Next single feature:** 별도 요청 후 Final Phase 3 안정성과 일관성. 미착수.
- **First files to inspect next session:** AGENTS.md, docs/AI_FINAL_ROADMAP.md, docs/AI_PROGRESS.md, docs/AI_FINAL_QA.md.

## 2026-12-17 Final Phase 1 종료

- **Current phase / status:** [최종 로드맵과 상세 평가](AI_FINAL_ROADMAP.md) 1/5 완료. 아래 과거의 다음 작업 제안은 종료했다.
- **Completed in this session:** 동명 목록의 두 순번에 대한 의미 분류와 서버 참조 검증 분리. 표현별 패치 동결.
- **Files changed:** CatalogDetails, ChatRouter, OpenAiClient, GroundedConversationTest, AGENTS.md, AI_FINAL_ROADMAP, AI_ROADMAP, AI_PROGRESS, AI_DETAIL_LOOKUP_2026-12-16, AI_FINAL_QA.
- **Tests run and results:** python -B scripts/check_chat_streams.py 양쪽 각각 Java 799/799, 고정 12/12 포함, HTTP/SSE 34요청 89검증 PASS. 외부 호출 0.
- **Decisions / assumptions verified:** Eclipse target/final-phase1-20261217-152534 백업 및 Java 4개 SHA-256 일치. 기존 API와 설정 유지.
- **Open issues / blockers:** 모델 실측·실DB·브라우저 미검증. 앱 미재시작. Eclipse F5 후 백엔드 중지 및 재실행 필요.
- **Next single feature:** 별도 요청 후 Final Phase 2 추천 품질 및 개인화 최적화.
- **First files to inspect next session:** AGENTS.md, AI_FINAL_ROADMAP.md의 Phase 2 인계, AI_PROGRESS.md, AI_FINAL_QA.md.

## 2026-12-17 두 순번 설명해 줄래와 설명해줄래요

- **Current phase / status** — [두 순번 차이 질문 반복 검증](AI_DETAIL_LOOKUP_2026-12-16.md#2026-12-17-두-순번-설명해-줄래와-설명해줄래요) 완료.
- **Completed in this session** — 띄어쓰기 4종 지원. Eclipse target/detail-request-explain-20261217-151012 백업 후 두 파일 해시 일치.
- **Files changed** — CatalogDetails.java, GroundedConversationTest.java, AI_DETAIL_LOOKUP_2026-12-16.md, AI_PROGRESS.md.
- **Tests run and results** — 양쪽 python -B scripts/check_chat_streams.py 각각 Java 795/795, HTTP 34요청 89검증 통과. 실제 OpenAI 18회, 14개 방 36턴 통과.
- **Decisions / assumptions verified** — 각각 4/4, 역순·오류 번호 및 SSE·GET 일치. 첫 12개 방 후속 20턴 추가 호출 0회.
- **Open issues / blockers** — 합성 H2·TMDB 대역 사용. 운영 DB·브라우저 미검증. Eclipse F5 후 백엔드 재실행 필요.
- **Next single feature** — 알려 줄래·알려줄래요 지원 제안.
- **First files to inspect next session** — AGENTS.md, AI_PROGRESS.md, AI_DETAIL_LOOKUP_2026-12-16.md, CatalogDetails.java, GroundedConversationTest.java.

## 2026-12-17 두 순번 설명해 줘와 설명해줘요

- **Current phase / status** — [두 표현 반복 검증](AI_DETAIL_LOOKUP_2026-12-16.md#2026-12-17-두-순번-설명해-줘와-설명해줘요) 완료.
- **Completed in this session** — 띄어쓰기 4종 지원. Eclipse target/detail-short-explain-20261217-150107 백업 후 두 파일 해시 일치.
- **Files changed** — CatalogDetails.java, GroundedConversationTest.java, AI_DETAIL_LOOKUP_2026-12-16.md, AI_PROGRESS.md.
- **Tests run and results** — 양쪽 python -B scripts/check_chat_streams.py 각각 Java 795/795, HTTP 34요청 89검증 통과. 실제 OpenAI 18회, 14개 방 36턴 통과.
- **Decisions / assumptions verified** — 각 표현 4/4, 역순·오류 번호 및 SSE·GET 일치. 첫 12개 방 후속 20턴 추가 호출 0회.
- **Open issues / blockers** — 합성 H2·TMDB 대역, 브라우저 미검증. Eclipse F5 후 백엔드 재실행 필요.
- **Next single feature** — 설명해 줄래·설명해줄래요 지원 제안.
- **First files to inspect next session** — 위 검증 기록, CatalogDetails.java, GroundedConversationTest.java.

## 2026-12-17 두 순번 차이 설명 요청

- **Current phase / status** — [설명 요청 검증 기록](AI_DETAIL_LOOKUP_2026-12-16.md#2026-12-17-두-순번-차이-설명-요청) 완료.
- **Completed in this session** — 설명해 주세요·설명해주세요 지원. Eclipse target/detail-explain-20261217-145729 백업 후 두 파일 해시 일치.
- **Files changed** — CatalogDetails.java, GroundedConversationTest.java, AI_DETAIL_LOOKUP_2026-12-16.md, AI_PROGRESS.md.
- **Tests run and results** — 양쪽 python -B scripts/check_chat_streams.py 각각 Java 794/794, HTTP 34요청 89검증 PASS. 실제 OpenAI 18회, 14개 방 36턴 통과.
- **Decisions / assumptions verified** — 표현별 4/4, 오류 번호·역순 및 SSE·GET 일치. 첫 12개 방 후속 20턴 추가 호출 0회.
- **Open issues / blockers** — 합성 H2·TMDB 대역 사용, 브라우저 미검증. Eclipse F5 후 백엔드 재실행 필요.
- **Next single feature** — 설명해 줘·설명해줘요 지원 제안.
- **First files to inspect next session** — 위 검증 기록, CatalogDetails.java, GroundedConversationTest.java.

## 2026-12-17 두 순번 차이 질문 존댓말 종결

- **Current phase / status** — [존댓말 종결 검증표](AI_DETAIL_LOOKUP_2026-12-16.md#2026-12-17-두-순번-차이-질문-존댓말-종결) 완료.
- **Completed in this session** — 다른지 알려 주세요·알려주세요 지원. Eclipse target/detail-polite-20261217-144257 백업 후 두 파일 해시 일치.
- **Files changed** — CatalogDetails, GroundedConversationTest, AI_DETAIL_LOOKUP_2026-12-16.md, AI_PROGRESS.md.
- **Tests run and results** — 양쪽 python -B scripts/check_chat_streams.py 각각 Java 793/793, HTTP 34요청 89검증 PASS. 실제 OpenAI 18회, 14대화 36턴 통과.
- **Decisions / assumptions verified** — 표현별 4/4, 축소 목록 역순·오류 번호 및 SSE·GET 일치. 첫 12개 방 후속 20턴 추가 호출 0회.
- **Open issues / blockers** — 합성 H2·TMDB 대역, 브라우저 미검증. Eclipse F5 후 백엔드 중지·재실행 필요.
- **Next single feature** — ‘어떤 점이 다른지 설명해 주세요’ 지원 제안.
- **First files to inspect next session** — 위 검증표, CatalogDetails, GroundedConversationTest.

## 2026-12-17 두 순번 차이 질문의 어떤 점이와 어떤 점에서

- **Current phase / status** — [어떤 점이·어떤 점에서 검증표](AI_DETAIL_LOOKUP_2026-12-16.md#2026-12-17-두-순번-차이-질문의-어떤-점이와-어떤-점에서) 완료.
- **Completed in this session** — 두 표현 지원. Eclipse target/detail-point-20261217-143728 백업 및 Java 두 파일 해시 일치.
- **Files changed** — CatalogDetails, GroundedConversationTest, AI_DETAIL_LOOKUP_2026-12-16.md, AI_PROGRESS.md.
- **Tests run and results** — 작업본 소켓 권한 오류 해소 후 양쪽 python -B scripts/check_chat_streams.py 각각 Java 792/792, HTTP 34요청 89검증 PASS. 실제 OpenAI 18회, 14/14대화 36/36턴 통과.
- **Decisions / assumptions verified** — 표현별 4/4, 축소 목록 역순·중복·범위 밖 및 SSE·GET 일치. 혼합 제외는 자동 검사.
- **Open issues / blockers** — 합성 H2·TMDB 대역, 브라우저 미검증. Eclipse F5 후 백엔드 중지·재실행 필요.
- **Next single feature** — ‘어떤 점이 다른지 알려 주세요’ 존댓말 종결 지원 제안.
- **First files to inspect next session** — 위 검증표, CatalogDetails, GroundedConversationTest.

## 2026-12-17 두 순번 차이 질문의 면에서와 측면에서

- **Current phase / status** — [면에서·측면에서 지원 및 반복 검증](AI_DETAIL_LOOKUP_2026-12-16.md#2026-12-17-두-순번-차이-질문의-면에서와-측면에서) 완료.
- **Completed in this session** — 다섯 항목 뒤 표현 확장, Eclipse target/detail-aspect-20261217-142831 백업 및 Java 두 파일 해시 일치.
- **Files changed** — CatalogDetails, GroundedConversationTest, AI_DETAIL_LOOKUP_2026-12-16.md, AI_PROGRESS.md.
- **Tests run and results** — 양쪽 python -B scripts/check_chat_streams.py 각각 Java 791/791 및 HTTP 34요청 89검증 PASS. 실제 OpenAI 18회, 14/14대화 36/36턴 통과.
- **Decisions / assumptions verified** — 두 표현 각 4/4, 축소 목록 역순·중복·범위 밖 및 SSE·GET 일치. 혼합 제외는 자동 테스트로 확인.
- **Open issues / blockers** — 합성 H2·TMDB 대역, 브라우저 미검증. Eclipse F5 후 백엔드 중지·재실행 필요.
- **Next single feature** — 두 순번 차이 질문의 ‘어떤 점이·어떤 점에서’ 지원.
- **First files to inspect next session** — 위 검증표, CatalogDetails, GroundedConversationTest.

## 2026-12-17 두 순번 차이 질문의 조사와 수식어

- **Current phase / status** — [조사와 수식어 지원 및 반복 검증](AI_DETAIL_LOOKUP_2026-12-16.md#2026-12-17-두-순번-차이-질문의-조사와-수식어) 완료.
- **Completed in this session** — 차이 질문 규칙 확장, Eclipse target/detail-particle-20261217-142245 백업 및 Java 2개 해시 일치.
- **Files changed** — CatalogDetails, GroundedConversationTest, AI_DETAIL_LOOKUP_2026-12-16.md, AI_PROGRESS.md.
- **Tests run and results** — 양쪽 python -B scripts/check_chat_streams.py Java 790/790, HTTP 34요청 89검증 PASS. 실제 OpenAI 18회, 14/14대화 36/36턴 통과.
- **Decisions / assumptions verified** — 대표 질문 8/8, 축소 목록 역순·중복·범위 밖, 정정·추천, SSE·GET 일치. 혼합 질문 제외는 자동 테스트로 확인.
- **Open issues / blockers** — 합성 H2·TMDB 대역, 브라우저 미검증. Eclipse F5 후 백엔드 중지·재실행 필요.
- **Next single feature** — 장르 면에서·측면에서 등 항목 뒤 표현 지원.
- **First files to inspect next session** — 위 검증표, CatalogDetails, GroundedConversationTest.

## 2026-12-17 동명 목록 차이 질문

- **Current phase / status** — [두 순번 차이 질문과 반복 검증](AI_DETAIL_LOOKUP_2026-12-16.md#2026-12-17-동명-목록-차이-질문) 완료.
- **Completed in this session** — 기존 비교 경로에 차이 표현 추가. Eclipse target/detail-diff-20261217-103647 백업 및 Java 2개 해시 일치.
- **Files changed** — CatalogDetails, GroundedConversationTest, AI_DETAIL_LOOKUP_2026-12-16.md, AI_PROGRESS.md.
- **Tests run and results** — 양쪽 python -B scripts/check_chat_streams.py Java 789/789, HTTP 34요청 89검증 PASS. 실제 OpenAI 18회, 14/14대화 36/36턴 통과.
- **Decisions / assumptions verified** — 장르 원문 8/8, 축소 목록 역순·중복·범위 밖, 단일 정정, 추천, SSE·GET 일치.
- **Open issues / blockers** — 합성 H2·TMDB 대역. 브라우저 미검증. Eclipse F5 후 백엔드 중지·재실행 필요.
- **Next single feature** — ‘1번과 2번은 장르에 어떤 차이가 있어?’ 등 조사·수식어 포함 질문 지원.
- **First files to inspect next session** — 위 검증표, CatalogDetails, GroundedConversationTest.

## 2026-12-17 동명 목록 두 순번 비교

- **Current phase / status** — [명시적 비교와 실제 연동 검증](AI_DETAIL_LOOKUP_2026-12-16.md#2026-12-17-동명-목록-두-순번-비교) 완료.
- **Completed in this session** — 서버에서 두 순번 비교 계획 생성, 중복·범위 밖 번호 재질문. Eclipse target/detail-pair-20261217-094302 백업 및 Java 3개 SHA-256 일치.
- **Files changed** — CatalogDetails, ChatRouter, GroundedConversationTest, AI_DETAIL_LOOKUP_2026-12-16.md, AI_PROGRESS.md.
- **Tests run and results** — 양쪽 python -B scripts/check_chat_streams.py Java 788/788, HTTP 34요청 89검증 PASS. 실제 OpenAI 18회, 14/14대화 36/36턴 통과.
- **Decisions / assumptions verified** — 원문 8/8, 축소 목록 역순 비교, 단일 정정, 추천, SSE·GET 일치. 비교 턴 모델 호출 없음.
- **Open issues / blockers** — 과거 오류 필드 미확정. 합성 H2·TMDB 대역. Eclipse F5 후 백엔드 중지·재실행 필요.
- **Next single feature** — 동명 목록 두 순번의 장르 등 차이 질문 안정화.
- **First files to inspect next session** — 위 검증표, CatalogDetails, ChatRouter, GroundedConversationTest.

## 2026-12-17 순번 부정과 정정

- **Current phase / status** — [순번 부정·정정 검증표](AI_DETAIL_LOOKUP_2026-12-16.md#2026-12-17-순번-부정과-정정) 완료.
- **Completed in this session** — 명확한 정정만 적용, 부정·상충 시 목록 유지와 재선택. Eclipse target/detail-correction-20261217-093012 백업 후 Java 3개 SHA-256 일치.
- **Files changed** — CatalogDetails, CatalogDetailsTest, GroundedConversationTest, AI_DETAIL_LOOKUP_2026-12-16.md, AI_PROGRESS.md.
- **Tests run and results** — 요청 한도에 걸린 테스트 분리 후 양쪽 python -B scripts/check_chat_streams.py Java 787/787, HTTP 34요청 89검증 PASS. 실제 OpenAI 총 26회, 순번 12/12대화 42/42턴 통과.
- **Decisions / assumptions verified** — 표시 ID 제한, 축소·동률 목록 재선택, 완료 턴 SSE·GET 일치.
- **Open issues / blockers** — 비교 대조군 최초 1/2 성공, 추가 2/2 성공. 합성 H2·TMDB 대역. Eclipse F5 후 백엔드 중지·재실행 필요.
- **Next single feature** — 동명 목록 순번 비교의 간헐적 DETAIL 오류 방지.
- **First files to inspect next session** — 위 검증표, ChatRouter, CatalogDetails, GroundedConversationTest.

## 2026-12-17 표시 범위 밖 순번과 재선택

- **Current phase / status** — [순번 재선택 검증표](AI_DETAIL_LOOKUP_2026-12-16.md#2026-12-17-표시-범위-밖-순번과-재선택) 완료.
- **Completed in this session** — 목록·번호 유지, 직전 안내 교체. Eclipse target/detail-ordinal-20261217-092141 백업 후 Java 3개 동기화 및 SHA-256 일치.
- **Files changed** — CatalogDetails, CatalogDetailsTest, GroundedConversationTest, AI_DETAIL_LOOKUP_2026-12-16.md, AI_PROGRESS.md.
- **Tests run and results** — 기존 예외 기대 1건 조정 후 양쪽 python -B scripts/check_chat_streams.py 각각 Java 786/786, HTTP 34요청 89검증 PASS. OrdinalProbe 실제 OpenAI 18회, 16/16대화 58/58턴 통과.
- **Decisions / assumptions verified** — 축소 목록과 동률 목록 재선택, 미표시 작품 제외, SSE·GET 일치.
- **Open issues / blockers** — 합성 H2·TMDB 대역. Eclipse F5 후 백엔드 중지·재실행 필요.
- **Next single feature** — 순번 부정·정정 표현에서 오선택 방지.
- **First files to inspect next session** — 위 검증표 마지막 절, CatalogDetails, CatalogDetailsTest, GroundedConversationTest.

## 2026-12-17 동명 후보 교집합 무결과

- **Current phase / status** — [교집합 무결과 검증표](AI_DETAIL_LOOKUP_2026-12-16.md#2026-12-17-표시-후보의-교집합이-비었을-때) 완료.
- **Completed in this session** — 직전 목록과 번호 유지, 중복 안내 방지. Eclipse target/detail-empty-20261217-090604 백업 후 Java 2개 동기화 및 SHA-256 일치.
- **Files changed** — CatalogDetails, CatalogDetailsTest, AI_DETAIL_LOOKUP_2026-12-16.md, AI_PROGRESS.md.
- **Tests run and results** — 양쪽 python -B scripts/check_chat_streams.py Java 786/786, HTTP 34요청 89검증 PASS. Eclipse 첫 방 생성 시간 초과 후 단독 재실행 통과. EmptyProbe 실제 OpenAI 18회, 16/16대화 50/50턴.
- **Decisions / assumptions verified** — 표시 범위 밖 추가 등록작 제외, 축소 목록 재선택, SSE·GET 일치.
- **Open issues / blockers** — 합성 H2·TMDB 대역. Eclipse F5 후 백엔드 중지·재실행 필요.
- **Next single feature** — 표시 범위 밖 순번 입력 후 목록 유지와 재선택.
- **First files to inspect next session** — 위 검증표 마지막 절, CatalogDetails, CatalogDetailsTest.

## 2026-12-17 연속 공통 범위

- **Current phase / status** — [연속 범위 검증표](AI_DETAIL_LOOKUP_2026-12-16.md) 완료.
- **Completed in this session** — 정정 전 연속 범위 교집합과 충돌 보류. Eclipse target/detail-chain-20261217-085938 백업 후 Java 2개 동기화 및 SHA-256 일치.
- **Files changed** — CatalogDetails, CatalogDetailsTest, AI_DETAIL_LOOKUP_2026-12-16.md, AI_PROGRESS.md.
- **Tests run and results** — 양쪽 python -B scripts/check_chat_streams.py 각각 Java 786/786, HTTP 34요청 89검증 PASS. ChainProbe 실제 OpenAI 연동 16/16대화 42/42턴, 모델 호출 18회.
- **Decisions / assumptions verified** — 범위 순서 교환·반복, 충돌·동률·날짜 미상 재선택, SSE·GET 일치.
- **Open issues / blockers** — 합성 H2·TMDB 대역. Eclipse F5 후 백엔드 중지·재실행 필요.
- **Next single feature** — 양립 가능한 조건의 일치작이 없을 때 표시 목록 유지와 재선택.
- **First files to inspect next session** — 위 검증표 마지막 절, CatalogDetails, CatalogDetailsTest.

## 2026-12-17 안에서·가운데 공통 범위

- **Current phase / status** — [공통 범위 확장 검증표](AI_DETAIL_LOOKUP_2026-12-16.md) 완료.
- **Completed in this session** — 안에서·가운데·가운데서 지원. Eclipse target/detail-range-20261217-085210 백업 후 Java 2개 동기화 및 SHA-256 일치.
- **Files changed** — CatalogDetails, CatalogDetailsTest, AI_DETAIL_LOOKUP_2026-12-16.md, AI_PROGRESS.md.
- **Tests run and results** — 양쪽 python -B scripts/check_chat_streams.py 각각 Java 786/786, HTTP 34요청 89검증 PASS. 실제 OpenAI 연동 16/16대화 42/42턴 통과, 모델 호출 18회.
- **Decisions / assumptions verified** — 단순 수식·충돌 보류, 동률·미상 재선택, SSE·GET 일치.
- **Open issues / blockers** — 합성 H2·TMDB 대역. 첫 범위 경계만 처리. Eclipse F5 후 백엔드 중지·재실행 필요.
- **Next single feature** — 연속된 공통 범위의 교집합과 충돌 처리.
- **First files to inspect next session** — 위 검증표 마지막 절, CatalogDetails, CatalogDetailsTest.

## 2026-12-17 정정 전 매체·연도 범위

- **Current phase / status** — [공통 범위 검증표](AI_DETAIL_LOOKUP_2026-12-16.md) 완료.
- **Completed in this session** — 명시된 공통 조건 병합, 충돌·불명확 시 목록 유지. Eclipse target/detail-scope-20261217-082629 백업 및 Java 2개 SHA-256 일치.
- **Files changed** — CatalogDetails, CatalogDetailsTest, AI_DETAIL_LOOKUP_2026-12-16.md, AI_PROGRESS.md.
- **Tests run and results** — 양쪽 python -B scripts/check_chat_streams.py 각각 Java 786/786, HTTP 34요청 89검증 PASS. 실제 OpenAI 연동 16/16대화 42/42턴 통과, 모델 호출 18회.
- **Decisions / assumptions verified** — ‘중/중에/중에서’ 범위, 표시 ID 제한, 동률·날짜 미상·재선택 및 SSE·GET 일치.
- **Open issues / blockers** — 합성 H2·TMDB 대역. 범위 표현 제한. Eclipse F5 후 백엔드 중지·재실행 필요.
- **Next single feature** — ‘안에서’, ‘가운데’ 공통 범위 표현 지원.
- **First files to inspect next session** — 위 검증표 마지막 절, CatalogDetails, CatalogDetailsTest.

## 2026-12-17 상대 시점 부정·정정·상충 처리

- **Current phase / status** — [동명 후보 오선택 방지 검증표](AI_DETAIL_LOOKUP_2026-12-16.md) 완료.
- **Completed in this session** — 명확한 정정만 재조회하고 나머지는 목록 유지·재질문. Eclipse target/detail-guard-20261217-082031 백업 및 Java 2개 SHA-256 일치.
- **Files changed** — CatalogDetails, CatalogDetailsTest, AI_DETAIL_LOOKUP_2026-12-16.md, AI_PROGRESS.md.
- **Tests run and results** — python -B scripts/check_chat_streams.py 작업본 연결 권한 오류 후 재실행 및 Eclipse 각각 Java 786/786, HTTP 34요청 89검증 PASS. 실제 OpenAI 연동 최종 16대화 42턴 통과, 18회 호출.
- **Decisions / assumptions verified** — 분류 전 전체 문장 검사. 동률·날짜 미상·순번 재선택과 SSE·GET 일치.
- **Open issues / blockers** — 합성 H2·TMDB 대역. 미등록 표현과 정정 전 조건 범위 한계. Eclipse F5 및 백엔드 중지·재실행 필요.
- **Next single feature** — 정정 전 매체·연도의 적용 범위 판별.
- **First files to inspect next session** — 위 검증표 마지막 절, CatalogDetails, CatalogDetailsTest.

## 2026-12-17 자유문 상대 공개 시점 선택

- **Current phase / status** — [실제 OpenAI 반복 검증표](AI_DETAIL_LOOKUP_2026-12-16.md). 최종 16/16 대화, 50/50턴 ID·SSE·GET 일치.
- **Completed in this session** — SELECT_RELEASE 분류와 서버 날짜 비교 연결. Eclipse target/detail-relative-20261217-081250 및 081448 백업 후 Java 7개 SHA-256 일치.
- **Files changed** — ChatIntent, ClassifierPlan, OpenAiClient, ChatRouter, CatalogDetails, ClassifierPlanTest, CatalogDetailsTest 및 문서 2개.
- **Tests run and results** — 양쪽 python -B scripts/check_chat_streams.py 각각 Java 786/786, HTTP 34요청 89검증 PASS. 실제 모델 최종 상대 선택 10/10, 대조 6/6, 사용량 보고 44회.
- **Decisions / assumptions verified** — 직전 동명 목록의 표시 ID만 재조회. 스키마 방향 필드 누락과 기존 계획 직렬화 회귀 7건 수정.
- **Open issues / blockers** — 안내 문구·모델 의미 판단 의존. 합성 H2·TMDB 대역, 운영 앱 미검증. Eclipse F5 후 백엔드 중지·재실행 필요.
- **Next single feature** — 부정·정정·상충 단서가 섞인 자유문에서 상대 시점 오선택 방지.
- **First files to inspect next session** — 위 검증표, ClassifierPlan, OpenAiClient, CatalogDetails, ClassifierPlanTest.

## 2026-12-17 동명 공개일 동률·미상

- **Current phase / status** — [실제 OpenAI 검증표](AI_DETAIL_LOOKUP_2026-12-16.md). 상대 선택 0/10 → 10/10, 최종 38턴 ID·SSE·GET 일치.
- **Completed in this session** — 표시 후보의 날짜 비교, 동률·미상 사유와 재선택 목록 유지. Eclipse target/detail-date-20261217-080617 백업 및 Java 2개 SHA-256 일치.
- **Files changed** — CatalogDetails, CatalogDetailsTest, 이 기록과 검증표.
- **Tests run and results** — 양쪽 python -B scripts/check_chat_streams.py 각각 Java 785/785, HTTP 34요청 89검증 PASS. 최종 DateProbe 실제 모델 20회, 서버 처리 18턴.
- **Decisions / assumptions verified** — 연도·매체 적용 후 공개일 전체 비교. 동률은 공동 후보만, 날짜 누락은 비교 대상 전체 유지.
- **Open issues / blockers** — 안내 문구·선택 문법 의존. 합성 H2·TMDB 대역, 운영 앱 미검증. Eclipse F5 후 백엔드 중지·재실행 필요.
- **Next single feature** — 자유문 상대 시점 선택을 구조화해 서버 날짜 비교로 연결.
- **First files to inspect next session** — 위 검증표, OpenAiClient, ClassifierPlan, ChatRouter, CatalogDetails.

## 2026-12-17 동명 복합 조건·간접 선택

- **Current phase / status** — [실제 OpenAI 반복 검증](AI_DETAIL_LOOKUP_2026-12-16.md). 최종 20/20 대화, 60/60턴 ID·SSE·GET 일치.
- **Completed in this session** — 표시 후보 조건 교집합·명시 순번 재조회, DETAIL 참조·제목·ID 스키마 분리. Eclipse target/detail-compound-20261217-075627 및 075809 백업, Java 8개 SHA-256 일치.
- **Files changed** — CatalogDetails, ClassifierPlan, OpenAiClient, CatalogDetailsTest, GroundedConversationTest, DurationClarificationTest, ExplanationPlanTest, OpenAiClientTest 및 문서 2개.
- **Tests run and results** — 양쪽 python -B scripts/check_chat_streams.py 각각 Java 783 PASS, HTTP 34요청 89검증 PASS. 최종 실제 모델 사용량 보고 44회, 서버 처리 16턴.
- **Decisions / assumptions verified** — 복합 조건 7/10 → 10/10. 조건 조합 적용 후 간접 표현·대조 5/10 → 최종 10/10. 질문별 분기 없음.
- **Open issues / blockers** — 합성 H2·TMDB 대역. 안내 문구와 자유문 모델 판단 의존. 운영 DB·앱 미검증. Eclipse F5 후 백엔드 중지·재실행 필요.
- **Next single feature** — 날짜 동률·미상 후보에서 상대 시점 선택 보류와 재질문 후 참조 검증.
- **First files to inspect next session** — 위 검증 기록, CatalogDetails, OpenAiClient, GroundedConversationTest.

## 2026-12-17 동명 작품 선택 후 후속 참조

- **Current phase / status** — [반복 검증 기록](AI_DETAIL_LOOKUP_2026-12-16.md). 선택 단계 6/15 → 15/15, 수정 후 전체 45턴 SSE·GET 일치.
- **Completed in this session** — 직전 동명 후보 ID 안에서 매체·연도 조건 재조회. 순번 재선택·대명사 참조 지침 보강. Eclipse target/detail-follow-20261217-074618 백업 후 Java 4개 SHA-256 일치.
- **Files changed** — CatalogDetails, ChatRouter, OpenAiClient, CatalogDetailsTest 및 문서 2개.
- **Tests run and results** — 실제 OpenAI FollowProbe 수정 후 사용량 보고 36회, 로컬 선택 9턴. 양쪽 python -B scripts/check_chat_streams.py 각각 Java 782/782, HTTP 34요청 89검증 PASS.
- **Decisions / assumptions verified** — 수정 전 DETAIL AI_INVALID_RESPONSE 9건. 현재 질문의 제목·ID 검증 유지. 조건 충돌과 목록 밖 ID 차단 확인.
- **Open issues / blockers** — 합성 H2·TMDB 대역. 안내 문구와 짧은 조건 문법에 의존. 운영 DB·앱 미검증. Eclipse F5 후 백엔드 중지·재실행 필요.
- **Next single feature** — 복합 조건과 자유문 선택 시 참조 안정성 평가.
- **First files to inspect next session** — 위 검증 기록, CatalogDetails, ChatRouter, CatalogDetailsTest.

## 2026-12-16 Recommend 화면 리뉴얼

- **Current phase / status** — 목업 11장 기반 UI 적용, 로컬 프로덕션 빌드 확인.
- **Completed in this session** — 공통 헤더, 홈·검색·상세·프로필·진입·가입 화면과 공개 이미지 GET 구현. Eclipse target/artwork-20261216174216 백업. Java 3개 SHA-256 일치, SecurityConfig는 실행본 Swagger 설정을 보존한 예상 결과 해시 일치.
- **Files changed** — 프론트 Cinema, HomePage, ContentDetailModal, MyPage, MainPage, LoginPage, TermsPage, RegisterPage, CompletePage, HomePage.test, PhoneVerification.test. 백엔드 ArtworkController, SecurityConfig 및 ArtworkControllerTest, SecurityFilterChainTest.
- **Tests run and results** — npm.cmd test -- --watchAll=false --runInBand 141/141, npm.cmd run build 성공. 최초 샌드박스 Maven 정지 후 일반 환경에서 .\mvnw.cmd test '-Dtest=ArtworkControllerTest,SecurityFilterChainTest' 양쪽 각 2/2. Chrome 모의 API와 카탈로그로 390/768/1024/1440/1920px 확인, target/ui-preview 캡처 20장.
- **Decisions / assumptions verified** — GET /public/artwork는 조회수 상위 20개 중 허용된 TMDB 이미지 URL만 반환. POST와 기존 인기 목록은 비로그인 차단. 기존 채팅 인라인 상세 유지.
- **Open issues / blockers** — 실제 로그인·SMS·데이터 변경 미검증. 약관 본문은 기존 요약 유지. Eclipse F5 후 백엔드 재실행 필요.
- **Next single feature** — 재실행한 앱에서 실제 로그인 전후 이미지·추천·찜 연동 확인.
- **First files to inspect next session** — Cinema.js, HomePage.js, ArtworkController.java.

## 2026-12-16 다단어·동명 상세 조회

- **Current phase / status** — [후속 검증표](AI_DETAIL_LOOKUP_2026-12-16.md). 실제 OpenAI 후보 수 일치 29/36 → 36/36.
- **Completed in this session** — 인용부호·선두 형식 및 연도 처리, 카탈로그 기반 소유격 조사 판별. SSE·GET 일치 72/72.
- **Files changed** — ClassifierPlan, OpenAiClient, CatalogDetails, ClassifierPlanTest, CatalogDetailsTest 및 문서 2개. Eclipse Java 5개 target/detail-multi-20261216-172920 백업 후 SHA-256 일치.
- **Tests run and results** — python -B scripts/check_chat_streams.py 양쪽 각 Java 781 PASS, HTTP 34요청 89검증 PASS. 작업본 최초 loopback 오류 85건은 허용 환경 재실행으로 해소. 작업본 0dd931716f584a8f9ca22b77bbe472a7, Eclipse 9dbb78ab34ba4d82af1dfac5bd0ae791.
- **Decisions / assumptions verified** — 동명 3건, 매체·연도별 2건, 조건 충돌 0건 유지. 원 제목 우선.
- **Open issues / blockers** — 모델 조사 포함 1건 서버 보정. 합성 H2·TMDB 대역. 앱 재시작 안 함. Eclipse F5 후 백엔드 재실행 필요.
- **Next single feature** — 동명 후보 선택 후 후속 참조 안정성 평가.
- **First files to inspect next session** — 위 검증표, ChatRouter, CatalogDetails, GroundedConversationTest.

## 2026-12-16 동일 작품 상세 조회와 실패 진단

- **Current phase / status** — [분석·재현 기록](AI_DETAIL_LOOKUP_2026-12-16.md). 최종 실제 OpenAI 원 질문 20/20, 대조 5/5 통과.
- **Completed in this session** — 제목 경계와 매체·연도 근거 분리, 명시 형식 누락 보완, 제목 없음·매체·연도·동명 조건 충돌 진단. 사용자 질문별 예외 없음.
- **Files changed** — OpenAiClient, ClassifierPlan, CatalogDetails, ChatDiagnostics 및 테스트 7개, 문서 2개. Eclipse Java 11개 원본 백업 후 SHA-256 일치. 설정·기존 문서 차이 보존.
- **Tests run and results** — 양쪽 `python -B scripts/check_chat_streams.py` 각각 780 PASS, HTTP 34요청 89검증 PASS. 실제 격리 RepeatProbe 전체 84턴, 최종 25턴 SSE 완료·저장 일치.
- **Decisions / assumptions verified** — 중간 반복에서 TITLE_BOUNDARY 2/10 및 TV 누락 재현. 최종 TV·연도 불일치 각각 의도한 0건. 무조건적인 조건 완화 없음.
- **Open issues / blockers** — 과거 trace의 구체적 추출값 미상. H2 합성 자료와 TMDB 대역 사용. 실행 앱 재시작·운영 DB 미검증. Eclipse F5 후 백엔드 중지·재실행 필요.
- **Next single feature** — 다양한 다단어 제목과 동명 작품을 대상으로 분류 안정성 평가 확대.
- **First files to inspect next session** — 위 기록, ClassifierPlan.java, CatalogDetails.java, ClassifierPlanTest.java.

## 2026-12-16 CLASSIFY 실제 OpenAI 및 SSE 확인
- **Current phase / status** — 실제 모델 분류 11/11, AI_INVALID_RESPONSE 0. 과거 13:35 실패 필드는 미확정.
- **Completed in this session** — 격리 H2·합성 JWT·로컬 HTTP, 실제 OpenAiClient, TMDB 대역. 매번 새 방에서 SF·회당 시간·제작사·개봉 연도·기법 설명·영문 제외·배경·비교 8건과 대조 3건. classify 진입 trace와 CHAT_DIAGNOSTIC 대조, started/progress/heartbeat/completed 및 GET 이력 2개 일치. 토큰 단위 출력 검사는 아님.
- **Files changed** — 이 기록만. 임시 LiveProbe/LiveFactory 및 live.log, userlive.log, control.log는 target/chat-sse-20261211/runs/1673b4ce4f734c8ba9b7373f2ccb59f0 아래. 대조용으로 LiveProbe 질문 교체. 기존 CLASSIFY 소스 2개·테스트 4개 Eclipse SHA-256 일치, 복사·재시작 없음.
- **Tests run and results** — python -B scripts/check_chat_streams.py 첫 샌드박스 루프백 실패 후 허용 환경에서 작업본·Eclipse 각 777 PASS, HTTP 34요청 89검증 PASS. 실제 호출은 별도 java @cp.args LiveProbe로 실행.
- **Decisions / assumptions verified** — 최초 상속 환경 1건은 401 AUTH_OR_ACCESS → AI_UNAVAILABLE → SSE error (814da164-819b-4aee-8b39-578ae8176495). 기존 check_web_activation.ps1처럼 Windows User의 OPENAI_API_KEY와 AI_MODEL을 자식 프로세스에 연결해 해소. 이후 11턴 13회 사용량 보고. 제품 검증·사전 라우팅 변경 없음.
- **Open issues / blockers** — 합성 MOVIE 한 건뿐. ‘우주 탐험의 개봉 연도를 알려 줘’ 최초 DETAIL_NOT_FOUND(1772354f-de13-4d90-9681-b8ea2222a5a8), 동일 재시도 및 제목 표시 대조는 정확한 제목으로 각 1건 조회. 최초 추출 필드 미확정. ‘회당 삼십 분 이내인 추리 드라마를 찾고 있어’ REQUEST_GOAL, 숫자와 TV·추천 명시 대조는 RECOMMEND/NO_CANDIDATES. 추천 품질·실행 중 Eclipse 앱은 미검증.
- **Next single feature** — 같은 합성 제목 조회를 반복해 제목 일치 여부와 매체·연도 필터별 누락 원인을 구분.
- **First files to inspect next session** — CatalogDetails.java, ClassifierPlan.java, ChatDiagnostics.java 및 위 대조 로그.

## 2026-12-16 AI 채팅 디자인 개편

- **Current phase / status** — React /chat 구현 및 합성 데이터 브라우저 확인 완료.
- **Completed in this session** — 추천 질문 4개, 대화 서랍, 3열 카드와 선택 목록, 비모달 상세 패널·시트, 이미지 대체와 스크롤 복원.
- **Files changed** — recommend-front/src/components의 ChatPage.js·css·test.js, ChatRecommendation.js, ChatContentDetail.js·test.js, ContentDetailModal.js, ChatSkyline.svg 및 이 기록.
- **Tests run and results** — 프론트에서 npm.cmd test -- --watchAll=false --runInBand 140/140, npm.cmd run build 성공. node scripts/qa6-mobile.cjs 기본 및 --touch 200건 이력 오차 ≤0.5px. 임시 target/design.cjs Chrome 합성 응답 1440·900·390·320px 상세 중 입력 및 닫기 위치 복원 확인.
- **Decisions / assumptions verified** — 방이 없으면 질문 선택 시 생성 후 초안만 채움. TMDB는 외부 링크 유지. 서버 소스 변경과 Eclipse 동기화 없음.
- **Open issues / blockers** — 실제 로그인·모델·포스터·실기기 키보드는 미검증. npm.cmd start 후 로그인해 /chat에서 확인.
- **Next single feature** — 기존 CLASSIFY 실환경 확인 과제 유지.
- **First files to inspect next session** — 아래 CLASSIFY 기록 및 ClassifierPlan.java, OpenAiClient.java.

## 2026-12-16 CLASSIFY 응답 검증

- **Current phase / status** — 분류 스키마와 서버 검증 불일치 수정. 13:35 실패 필드는 미확정.
- **Completed in this session** — 매체와 인용문, 확인 사유와 근거의 조합을 스키마에서 제한. 제작사 원문 지침 통일. Eclipse target/classify-backup-20261216162946 백업 후 6개 동기화 및 SHA-256 일치.
- **Files changed** — ClassifierPlan, OpenAiClient, OpenAiClientTest, ClarificationReasonTest, DurationClarificationTest, TitleBoundaryPlanTest 및 이 기록.
- **Tests run and results** — 샌드박스 첫 실행 중단 후 양쪽 `.\mvnw.cmd test '-Dtest=OpenAiClientTest,ClarificationReasonTest,DurationClarificationTest,TitleBoundaryPlanTest,ChatPlanTest,ChatRouterTest,ChatDiagnosticsTest,ExplanationPlanTest,DialogueBoundaryTest,ResponsePresentationTest,TrendingConversationTest,ChatCompoundTest,SecurityFilterChainTest'` 각 186 PASS. target/classify-final.log.
- **Decisions / assumptions verified** — 모의 SDK에서 JSON, MEDIA_PAIR, MEDIA_EVIDENCE, STUDIO, CLARIFICATION 거부 재현. 기존 502 유지. CLASSIFY validation과 서버 trace만 기록. 원문·예외 노출 및 추가 호출 없음.
- **Open issues / blockers** — 실제 모델 스키마 수락과 스트림 미검증. 기존 질문별 라우팅은 유지. 앱 미재시작.
- **Next single feature** — Eclipse F5 후 백엔드 중지·재실행, 기존 사전 라우팅을 거치지 않는 합성 요청으로 실환경 분류 확인. 재발 시 같은 trace의 CHAT_DIAGNOSTIC과 CLASSIFY validation 대조.
- **First files to inspect next session** — ClassifierPlan.java, OpenAiClient.java, OpenAiClientTest.java.

## 2026-12-16 브랜드 시리즈 추천 범위 확인

- **Current phase / status** — 13:35 CLASSIFY AI_INVALID_RESPONSE 대응. 원본 응답 필드 미확인.
- **Completed in this session** — 등록 브랜드 + 시리즈 추천만 모델 호출 전 TV/영화 연작 범위 질문. Eclipse target/series-backup-20261216133832 백업 후 3파일 해시 일치.
- **Files changed** — ChatRouter.java, ProductionStudio.java, ChatRouterTest.java, AI_PROGRESS.md.
- **Tests run and results** — 양쪽 `./mvnw.cmd test -Dtest=ChatRouterTest,OpenAiClientTest,SecurityFilterChainTest` 각 98 PASS.
- **Decisions / assumptions verified** — 마블·디즈니 단독 브랜드는 제작 조건으로 단정하지 않음. 명시적 제작·장르·복합 질문은 기존 분류 유지.
- **Open issues / blockers** — 실제 스트림·후속 추천 미검증. Eclipse F5 및 재실행 후 ‘마블 시리즈 추천해줘’로 확인.
- **Next single feature** — 다른 분류 실패 재발 시 민감정보 없는 검증 사유 구분.
- **First files to inspect next session** — ClassifierPlan.java, OpenAiClient.java, ChatDiagnostics.java.

## 2026-12-16 비동기 응답 인증 유지

- **Current phase / status** — ASYNC 재처리 인가 오류 대응, 실행 확인 대기.
- **Completed in this session** — 검증한 JWT 인증을 요청 속성에 저장. Eclipse target/async-backup-20261216133222 백업 후 패치 적용.
- **Files changed** — JwtFilter.java, SecurityFilterChainTest.java, AI_PROGRESS.md.
- **Tests run and results** — 양쪽 `./mvnw.cmd test -Dtest=SecurityFilterChainTest,JwtSecurityTest` 각 8 PASS. 수정 전 샌드박스 실행은 JwtSecurityTest에서 정체.
- **Decisions / assumptions verified** — 관리자 asyncDispatch 200 및 후속 무토큰 401. 테스트 해시 일치, 필터 해시 차이는 기존 공개 경로와 주석만 유지.
- **Open issues / blockers** — 로그에 URI 없음. Eclipse F5 및 백엔드 재실행 후 동일 요청 종료 시 Access Denied 재발 확인 필요.
- **Next single feature** — 기존 QA 계획 유지.
- **First files to inspect next session** — JwtFilter.java, SecurityFilterChainTest.java, AI_FINAL_QA.md.

## 2026-12-16 QA-6 P5-6 스냅샷과 공통 기한

- **Current phase / status** — [P5-6 완료](AI_FINAL_QA.md#qa6-p56). W4 오프라인 후보, A+P2 유지, P6 보류.
- **Completed in this session** — 혼합 문맥과 최종 검증 후 변경 재현, 실제 이력 SELECT 취소·저장 및 잠금 대기 측정.
- **Files changed** — scripts/java/Qa6P56.java, scripts/qa6_p56.py, docs/AI_FINAL_QA.md, docs/AI_PROGRESS.md. Eclipse 신규 평가 2개만 복사, SHA-256 일치, 덮어쓰기·백업 없음.
- **Tests run and results** — 양쪽 check_chat_streams --diversity/--p4/--p5 및 qa6_diversity, p4, p5, p52~56 통과. P55 12000턴, W4 2400턴 일치, p56.json 바이트 동일. [명령·측정·판정](AI_FINAL_QA.md#qa6-p56).
- **Decisions / assumptions verified** — W4 사전 변경 4건 라우터 호출 0, 첫/후속 57014·22012 및 손상 상한 뒤 저장 성공.
- **Open issues / blockers** — 검사 직후 삭제 시 라우터 호출 뒤 404. 대기+취소 최대 2213.615ms. 풀·MySQL 미검증.
- **Next single feature** — P5-7 호출 허가 시점과 2초 종료 보장 오프라인 검증.
- **First files to inspect next session** — AI_FINAL_QA.md#qa6-p56, Qa6P56.java, qa6_p56.py, ChatHistoryStore, ConversationService/Streams, ChatTurnControl.

## 2026-12-16 QA-6 P5-5 수신 전 예산·실패 통합

- **Current phase / status** — [P5-5 완료](AI_FINAL_QA.md#qa6-diversity). D2+V4만 후속 후보, 제품 A+P2 유지, P6 보류.
- **Completed in this session** — Java/H2와 Python 12,000턴 일치. 정상 104 SQL 711행 185554 B, 4답변 203 SQL 306행 80089 B. 큰 페이지 241430 B. 공개 조건 98개 뒤 복원. SQL·실행 중 취소·손상 상한 뒤 저장 재조회, 잠금 시간 초과와 삭제 경합 확인.
- **Files changed** — scripts/java/Qa6P55.java, scripts/qa6_p55.py 및 두 QA 문서. Eclipse 별도 지침·동명 파일 없음. 신규 평가 파일만 동기화·SHA-256 일치, 백업 대상·재시작 없음.
- **Tests run and results** — 양쪽 python -B scripts/check_chat_streams.py --diversity / --p4 / --p5 및 qa6_diversity.py, qa6_p4.py, qa6_p5.py, qa6_p52.py~qa6_p55.py PASS. 이전 각 JSON 16개 파싱 일치. chat 밖 19개 입력 차이 유지. -55-6 JSON 3개 파싱 일치, p55 SHA-256 a56248abb22f954ca165735ca482f33fb53322e87c44941f6c823c0541fcaf61.
- **Decisions / assumptions verified** — 추가 이력 투영 UTF-8 예산 256 KiB, 초과 본문 SQL 차단. 공개 조건은 전체 decode, 최대 99행. 소유·충돌 거부 4회 이후 이력 SQL 0.
- **Open issues / blockers** — prepare 중 20건과 22건 시점 혼합. 후속 조회와 저장은 409. 잠금 포함 기한, MySQL·DB 내부 비용·실제 이력 SQL 취소 미검증.
- **Next single feature** — P5-6 오프라인 prepare 스냅샷과 잠금 대기 포함 기한 검증. [상세 기준과 재현 절차](AI_FINAL_QA.md#qa6-diversity)는 문서에서 이어 읽고 다음 진행 프롬프트는 한두 문장으로 유지한다.
- **First files to inspect next session** — AI_FINAL_QA.md#qa6-diversity, Qa6P55.java, qa6_p55.py, ChatHistoryStore.java, ConversationService.java, ChatRoomRepository.java, ChatMessageRepository.java.

## 2026-12-16 QA-6 P5-4 조회 상한과 실패 격리

- **Current phase / status** — [P5-4 완료](AI_FINAL_QA.md#qa6-diversity). D2+U4 후속 선정, 제품 A+P2 유지, P6 보류.
- **Completed in this session** — Java/H2와 Python 본 실험 6,500턴 일치. 정상 104 SQL 711행, 4답변 203 SQL 306행. 공개 조건 30개 복원, 60개 보완 손실. SQL 오류 내부만 rollback-only, Spring 기한 초과 후에도 실제 저장, 동시 변경·삭제 거부 확인.
- **Files changed** — scripts/qa6_p54.py, scripts/java/Qa6P54.java 및 이 문서와 AI_FINAL_QA.md. Eclipse 별도 지침·동명 파일 없어 백업 대상 없음. 신규 평가 파일만 복사하고 SHA-256 일치 확인. 재시작 없음.
- **Tests run and results** — 양쪽 python -B scripts/check_chat_streams.py --diversity / --p4 / --p5 및 qa6_diversity.py, qa6_p4.py, qa6_p5.py, qa6_p52.py, qa6_p53.py, qa6_p54.py 순차 PASS. 기존 각 13 JSON 일치. 양쪽 -54-3 JSON 3개 파싱 일치, p54.json SHA-256 254A0AE31D50F3CC5D0C5425658FC69E018F4A2F104D118534F920C5E9BB3F52. 프로젝트 간 chat 밖 기존 입력 19개 차이 보존.
- **Decisions / assumptions verified** — 유효 근거와 non-null 행 구분, 과거 장르와 현재 후보 분리. 권한·충돌은 선택적 실패에서 제외.
- **Open issues / blockers** — 256 KiB 사후 검사 전 1,034,670바이트 반환. 사전 제한은 일반 30행에 10~19 SQL. JDBC 취소·잠금 대기·MySQL 미검증.
- **Next single feature** — P5-5 오프라인 수신 전 예산과 실패 경로 통합 검증.
- **First files to inspect next session** — AI_FINAL_QA.md#qa6-diversity, Qa6P54.java, qa6_p54.py, ChatHistoryStore.java, RecommendationProvenance.java.

## 2026-12-16 QA-6 P5-3 소유자 범위 추천 근거 조회

- **Current phase / status** — [P5-3 완료](AI_FINAL_QA.md#qa6-diversity). D2+T4 후속 후보, 제품 A+P2 유지, P6 보류.
- **Completed in this session** — T0–4 6,500턴 19,500장과 별도 경계 평가. H2 조회 결과와 Python 이력 대조. T4 공백 후 38턴 ID 7, 후보 이탈 후 63턴 ID 16, 본 실험 반복 0/52, 강한 손실 56장.
- **Files changed** — scripts/qa6_p53.py, scripts/java/Qa6P53.java, docs/AI_FINAL_QA.md, docs/AI_PROGRESS.md. Eclipse 별도 지침·덮어쓸 파일 없음. 신규 평가 파일만 복사, 백업 대상 없음. 파일 2개와 JSON 3개 SHA-256 각각 일치. 재시작 없음.
- **Tests run and results** — 양쪽 python -B scripts/check_chat_streams.py --diversity, --p4, --p5 각각과 qa6_diversity.py, qa6_p4.py, qa6_p5.py, qa6_p52.py 통과. 기존 7개 결과 파싱 일치. python -B scripts/qa6_p53.py <P5> <P5-2> <신규폴더> 통과. runs/p53-66ea4add-3 및 p53-09fba01a-3. 전체 회귀 미실행.
- **Decisions / assumptions verified** — 13조건 100턴 T4 이력 52문 + 소유 확인 52문, 1,440행, CSV·JSON 373,136바이트. 타인·없는 방·200메시지 이력 SQL 0. 개인화 근거와 공개 ID 구분.
- **Open issues / blockers** — 조건 전용 30개로 유효 추천 소실, 4답변 문맥 95회 4,940행, CLOB 비용, 실패 후 저장·동시성 미검증.
- **Next single feature** — P5-4 T4 이력 조회 상한 및 실패 격리 오프라인 검증.
- **First files to inspect next session** — AI_FINAL_QA.md#qa6-diversity, qa6_p53.py, Qa6P53.java, ChatHistoryStore.java, ChatMessage.java, RecommendationProvenance.java, ConversationService.java.

## 2026-12-16 QA-6 P5-2 약한 선호 작품 순환

- **Current phase / status** — [P5-2 완료](AI_FINAL_QA.md#qa6-diversity). D2+S4 후속 검증, A+P2 유지, P6 보류.
- **Completed in this session** — D2 고정 13×6×100턴과 보조·경계 검사. S0 순서 16조건 일치.
- **Files changed** — scripts/qa6_p52.py, docs/AI_FINAL_QA.md, docs/AI_PROGRESS.md. Eclipse 별도 지침 없음. 신규 스크립트만 복사, 덮어쓰기·백업 대상 없음. 스크립트와 결과 SHA-256 일치. 재시작 없음.
- **Tests run and results** — 양쪽 python -B scripts/check_chat_streams.py --diversity, --p4, --p5 각각 및 qa6_diversity.py, qa6_p4.py, qa6_p5.py, qa6_p52.py 통과. 기존 기준선 및 양쪽 결과 JSON 7개 일치. runs/p52-b271ddb9 및 Eclipse p52-6ff329a9.
- **Decisions / assumptions verified** — S4 100턴 회피 가능 반복 52→0, 누락 0/8, 강한 손실 56장 유지, negative 1→5편. 4답변 문맥에서도 순환.
- **Open issues / blockers** — 30답변 공백 후 반복 1건, 후보 이탈 후 2턴 간격 보완. 추가 이력 조회는 모사. 전체 회귀 미실행.
- **Next single feature** — P5-3 소유자 범위의 제한된 추천 근거 조회 오프라인 검증.
- **First files to inspect next session** — AI_FINAL_QA.md#qa6-diversity, qa6_p52.py, Qa6P4.java, ChatHistoryStore.java, ChatMessage.java, RecommendationProvenance.java, CatalogReranker.java.

## 2026-12-16 QA-6 P5 구간 간 재정렬 오프라인 비교

- **Current phase / status** — [P5 완료](AI_FINAL_QA.md#qa6-diversity). D+R4 후속 후보, 제품 A+P2 유지. P6 미착수.
- **Completed in this session** — D 고정 13조건 R0–4 독립 100턴과 20/50턴 접두 비교. 전체 이력 R2, A/B/D2, 추가 3조건 분리.
- **Files changed** — scripts/check_chat_streams.py, scripts/java/Qa6P4.java, scripts/qa6_p5.py, 두 QA 문서. Eclipse 별도 지침 없음. 기존 2개 원본 일치 확인·target/qa6-p5-341b341f 백업 및 SHA-256 검증, 평가 파일 3개만 동기화·해시 일치. 앱 재시작 없음.
- **Tests run and results** — python -B scripts/check_chat_streams.py --diversity, --p4 각각 및 qa6_diversity.py, qa6_p4.py 통과·기존 JSON 일치. P4 실행 중 조기 집계는 파일 생성 후 재실행, 변경 후 --p4 재검증 일치. 양쪽 --p5 지정 1/1, qa6_p5.py 통과(첫 저장 시 혼합 키 정렬 오류 수정), 세 JSON 파싱 일치.
- **Decisions / assumptions verified** — D+R4 20턴 누락 4→0/8, 직전 0%, 강한 손실 8장. A+R4 3/8 누락. D2도 B-CA 2편 중 1편만 100턴 14회.
- **Open issues / blockers** — 7턴 주기와 6턴 창, 겸작 편중, 가변 후보·짧은 이력·실서비스 비용 미검증.
- **Next single feature** — D2에서 6턴 이력 내 약한 선호 작품 순환 오프라인 검증.
- **First files to inspect next session** — AI_FINAL_QA.md#qa6-diversity, Qa6P4.java, qa6_p5.py, CatalogReranker.java, ChatHistoryStore.java.

## 2026-12-16 QA-6 P4 선호별 SQL 후보 오프라인 비교

- **Current phase / status** — [P4 완료](AI_FINAL_QA.md#qa6-diversity). D 후속 검증 선정, 제품은 A 유지. P5 미착수.
- **Completed in this session** — P3 350턴 재현 후 13조건 × 4방식 × 20턴 비교. D는 허용된 약한 선호 후보 누락 3/8→0/8, 표시 누락 4/8 그대로, 기존 후보 153/156 보존.
- **Files changed** — scripts/check_chat_streams.py, scripts/java/Qa6P4.java, scripts/qa6_p4.py, 두 QA 문서. Eclipse 별도 지침 없음. 기존 실행기 일치 확인 후 target/qa6-p4-8690cb52에 백업·검증, 평가 파일 3개만 동기화·SHA-256 일치. 앱 재시작 없음.
- **Tests run and results** — 작업본 --diversity 및 qa6_diversity.py 통과, 이전 P3 JSON 일치. 첫 P4 계측 오류를 rerank 메서드로 한정해 수정. 양쪽 python -B scripts/check_chat_streams.py --p4 각 1/1, python -B scripts/qa6_p4.py <P4> <P3> 통과, JSON 일치.
- **Decisions / assumptions verified** — 실제 H2 후보 조회와 Java 병합 후 기존 재정렬기로 독립 이력 시뮬레이션. D 16회 183행, A 13회 156행.
- **Open issues / blockers** — 구간 간 선택 불가, D 반복률 81.3→81.7%. 전체 회귀·MySQL 성능·외부 서비스 미검증.
- **Next single feature** — D 후보 고정 후 누적 노출을 반영한 구간 간 선택 오프라인 대조.
- **First files to inspect next session** — AI_FINAL_QA.md#qa6-diversity, Qa6P4.java, qa6_p4.py, CatalogReranker.java.

## 2026-12-16 QA-6 P3 장기 선호 노출

- **Current phase / status** — [P3 평가 완료](AI_FINAL_QA.md#qa6-diversity). 제품 변경 없음.
- **Completed in this session** — 두 계정 9조건 180턴. 겸작 없는 비동점에서 약한 장르 0/60 양방향, 동점 C31 A29. 유사도 감점 제거 시 3/180턴의 카드 집합 변화.
- **Files changed** — scripts/java/Qa6Diversity.java, scripts/qa6_diversity.py, 두 QA 문서. Eclipse 별도 지침 없음. 기존 해시 일치 확인 후 target/qa6-p3-20261216-7c830353에 스크립트 2개 백업·검증, 두 파일만 동기화하고 SHA-256 대조. 앱 재시작 없음.
- **Tests run and results** — 양쪽 python -B scripts/check_chat_streams.py --diversity 및 python -B scripts/qa6_diversity.py <실행 디렉터리> 통과. 각 1/1, 350턴 1,050장 동일. P2 기존 15건 일치. 모의·합성·격리 H2만 사용.
- **Decisions / assumptions verified** — SQL 후보부터 약한 선호 누락. 하나 이상 일치 540/540, 싫어요 0/540.
- **Open issues / blockers** — 고정 데이터와 실제 이력 기반 한 턴 대조. 실서비스·전체 회귀 미실행.
- **Next single feature** — 동일한 12편 한도에서 선호별 후보 확보 방안 오프라인 비교.
- **First files to inspect next session** — AI_FINAL_QA.md#qa6-diversity, Qa6Diversity.java, qa6_diversity.py, CatalogRetriever.java, CatalogReranker.java.

## 2026-12-16 QA-6 P2 혼합 개인화

- **Current phase / status** — [P2 완료 및 전체 비교](AI_FINAL_QA.md#qa6-diversity). P3 미착수.
- **Completed in this session** — 혼합 20턴 고유 8→12/46, 반복 86.7→80.0%, 최근 3·5회 92.2→51.0%·91.1→73.3%, 코미디 단독 0→12/60. 직전 중복과 선호 일치 100%, 제외 위반 0/27·개인화 싫어요 0/120 유지.
- **Files changed** — CatalogRetriever.java, CatalogRetrieverTest.java, AI_FINAL_QA.md, AI_PROGRESS.md. Eclipse 별도 지침 없음. 원본 일치 확인 후 target/qa6-p2-20261216-071456에 원본 2개와 중간 테스트 백업·검증. Java 2개만 동기화, 최종 SHA-256 일치. 앱 재시작 없음.
- **Tests run and results** — python -B scripts/check_chat_streams.py --diversity 및 python -B scripts/qa6_diversity.py <실행 디렉터리> 작업본 전후·Eclipse 후 각 1/1 PASS(170턴 510장). python -B scripts/check_chat_streams.py 양쪽 새 테스트 1건 실패 후 표준 장르 키로 테스트 입력 수정, 각각 JUnit 773/773·HTTP 89검증 PASS. 모의·합성·격리 H2만 사용.
- **Decisions / assumptions verified** — SQL 상위 12편과 표시 점수 보존. 재정렬에서만 최대 양수 장르 가중치 이상을 한 구간으로 묶어 기존 P1·MMR 적용.
- **Open issues / blockers** — 드라마 단독 0장, 장르 수 2 유지. 고정 후보 12편으로 60장 반복 하한 80%. 실제 서비스 미검증.
- **Next single feature** — QA-6 P3 장기 대화의 선호별 노출 편중 평가 제안.
- **First files to inspect next session** — AI_FINAL_QA.md#qa6-diversity, Qa6Diversity.java, qa6_diversity.py, CatalogRetriever.java, CatalogReranker.java.

## 2026-12-16 QA-6 P1 직전 추천 반복 개선

- **Current phase / status** — [P1 완료 및 전체 비교](AI_FINAL_QA.md#qa6-diversity). P2 미착수.
- **Completed in this session** — 같은 방 동점 구간에서 직전작을 후순위로 두고 MMR 유지. 동일 21/57→0/57, 다른 작품 9/27→0/27, 혼합 33/57→0/57, 공포 23/27→18/27.
- **Files changed** — CatalogReranker.java, CatalogRetriever.java 및 두 대응 Test.java, QA·진행 문서. Eclipse 별도 지침 없음, 기존 4개 해시 일치 확인 후 target/qa6-p1-20261216-070031 백업·검증, Java 4개만 동기화 후 SHA-256 일치. 앱 재시작 없음.
- **Tests run and results** — python -B scripts/check_chat_streams.py --diversity 및 python -B scripts/qa6_diversity.py <실행 디렉터리> 작업본 전후·Eclipse 변경 후 각 1/1 PASS, 170턴 510장. python -B scripts/check_chat_streams.py 작업본 최초 루프백 오류 84건, 재실행 및 Eclipse 각 JUnit 772/772, HTTP 89검증 PASS, 외부 호출 0.
- **Decisions / assumptions verified** — 개인화 검색어와 재정렬 이력 분리. 명시 제외 위반 0/27, 개인화 싫어요 0/120, 선호 일치 100%. 합성·모의·격리 H2만 사용.
- **Open issues / blockers** — 동일·혼합 전체 반복 80%·86.7% 유지, 3·5회 중복 증가, 일반 싫어요 2/30→3/30. 실제 모델 미검증.
- **Next single feature** — P2 혼합 개인화의 복수 장르 집중 완화 검토.
- **First files to inspect next session** — AI_FINAL_QA.md#qa6-diversity, ChatInteractionReader.java, ChatTaste.java, CatalogRetriever.java, CatalogReranker.java, Qa6Diversity.java.

## 2026-12-16 QA-6 추천 다양성 평가

- **Current phase / status** — [반복·다양성 평가 완료](AI_FINAL_QA.md#qa6-diversity). 실기기는 사용자 결정으로 SKIP.
- **Completed in this session** — 합성 49편, 두 계정. 동일 20턴 반복 80%, 직전 36.8%. 혼합 86.7%, 직전 57.9%. 명시 제외 위반 0/27.
- **Files changed** — scripts/check_chat_streams.py, scripts/java/Qa6Diversity.java, scripts/qa6_diversity.py 및 QA·진행 문서. 제품 변경 없음.
- **Tests run and results** — 작업본·Eclipse 각각 python -B scripts/check_chat_streams.py --diversity 및 python -B scripts/qa6_diversity.py <출력 경로>. 지정 JUnit 1/1 PASS, 15시나리오 170턴 510장, JSON·집계 일치. Eclipse target/qa6-diversity-20261216-065343에 기존 실행기 백업 후 평가 파일 3개 동기화·해시 일치. 앱 재시작 없음.
- **Decisions / assumptions verified** — 격리 H2와 모의 분류·선택만 사용. 기존 전체 회귀, 프런트, QA-5 재실행 없음.
- **Open issues / blockers** — 후보 12편 고정, 혼합 장르 집중, 일반 추천 싫어요 2/30. 실제 모델 동작은 미측정.
- **Next single feature** — 같은 방·동점 구간의 직전 중복 최소화.
- **First files to inspect next session** — AI_FINAL_QA.md#qa6-diversity, CatalogReranker.java, CatalogRetriever.java, Qa6Diversity.java.

## 2026-12-16 QA-6 실기기 준비

- **Current phase / status** — [실기기 보류 및 실행 절차](AI_FINAL_QA.md#qa6-device).
- **Completed in this session** — Android USB용 루프백 모의 서버, 화면·IME·초점 관찰 및 환경 회귀 추가.
- **Files changed** — 프런트 scripts/qa6-device.cjs, qa6-probe.js, qa6-device.test.cjs와 백엔드 QA·진행 문서.
- **Tests run and results** — 기존 build에서 node --test scripts/qa6-device.test.cjs 데스크톱 Chrome 1/1 PASS. 기존 Jest·빌드 결과는 이전 세션 기록.
- **Decisions / assumptions verified** — 일반 Enter 줄바꿈, 버튼 또는 Ctrl/⌘+Enter 전송. 합성 데이터만 사용. 제품 코드 변경 없어 Eclipse 동기화·재시작 없음.
- **Open issues / blockers** — 연결 기기·ADB·실행 에뮬레이터 미발견. 실제 키보드, 조합, 관성, 초점 및 뷰포트 미검증.
- **Next single feature** — Android Chrome 실측 및 재현된 QA-6 결함만 검토.
- **First files to inspect next session** — AI_FINAL_QA.md#qa6-device, 프런트 scripts/qa6-device.cjs, qa6-probe.js, src/components/ChatPage.js.

## 2026-12-16 QA-6 터치 후속

- **Current phase / status** — [Chrome 합성 검증 통과](AI_FINAL_QA.md#qa6-touch), 실기기 보류.
- **Completed in this session** — 축소 시 입력창 49px 가림 재현 및 보정, 터치와 지연 로딩 검사 추가.
- **Files changed** — 프런트 src/components/ChatPage.js, scripts/qa6-mobile.cjs 및 두 QA 문서.
- **Tests run and results** — npm.cmd run build PASS, npm.cmd test -- --watchAll=false --runInBand --cacheDirectory=node_modules/.cache/qa6 138/138 PASS. node scripts/qa6-mobile.cjs 기본 16/16 및 --touch 8/8 위치·초점 PASS, 이동 0px.
- **Decisions / assumptions verified** — 합성 응답만 사용. 서버 변경 없어 Eclipse 동기화·재시작 및 서버 회귀 없음.
- **Open issues / blockers** — 실기기 연결 미확인, ADB 미발견. 화면 높이 변경으로 OS 키보드 판정 불가.
- **Next single feature** — 실기기 키보드와 이력 탐색 검증.
- **First files to inspect next session** — AI_FINAL_QA.md#qa6-touch, ChatPage.js, qa6-mobile.cjs.

## 2026-12-16 QA-6 후속 · 이전 메시지 탐색 수정

- **Current phase / status** — [네 화면 위치·초점 16/16 PASS](AI_FINAL_QA.md#qa6-history).
- **Completed in this session** — 모바일 12/12 이탈 재현 후 이전 조회의 자동 끝 이동과 입력창 초점 복귀를 막고 기존 메시지 좌표를 보정했다.
- **Files changed** — 프런트 src/components/ChatPage.js, scripts/qa6-mobile.cjs 및 QA 문서 두 개.
- **Tests run and results** — node scripts/qa6-mobile.cjs 네 화면 각 200개, 이동 0px. Jest 138/138, 기존 Node 1/1, SSE 4/4, build PASS. 양쪽 python -B scripts/check_chat_streams.py --qa5 --qa6 각각 771/771, HTTP/SSE 34요청 89검증, QA-5·6 PASS. 상세 명령과 실행 ID는 위 링크 참조.
- **Decisions / assumptions verified** — 조회 버튼 초점 유지, 버튼 제거 시 기존 첫 메시지로 이동. 백엔드 소스·테스트 변경이 없어 Eclipse 복사·재시작 없음.
- **Open issues / blockers** — 실기기·타 브라우저 미검증. 추천 집중·QA-5 최적화 별도.
- **Next single feature** — 실기기에서 이력 탐색과 가상 키보드 동작 확인.
- **First files to inspect next session** — docs/AI_FINAL_QA.md QA-6 후속, 프런트 ChatPage.js와 scripts/qa6-mobile.cjs.

## 2026-12-16 QA-6 장기 대화·개인화 평가

- **Current phase / status** — [QA-6 합성 평가 완료](AI_FINAL_QA.md#qa6). 서버 보호 검증 PASS, 모바일 이전 이력 읽기 위치 유지 FAIL.
- **Completed in this session** — 장르 지정 24턴 72/72 일치, 초기화·명시적 제외·본문 생략 후 순번 조회 확인. 혼합 개인화 36/36 코미디, 반복 30/36. 단독 찜은 드라마 2/12→12/12. 반응 작품 재노출 0/72.
- **Files changed** — scripts/check_chat_streams.py, scripts/java/Qa6.java, 프런트 scripts/qa6-mobile.cjs, QA 문서 2개. Eclipse 기존 실행기 target/qa6-20261216-0625 백업 후 도구 2개 동기화·해시 일치. 제품 변경·재시작 없음.
- **Tests run and results** — 양쪽 python -B scripts/check_chat_streams.py --qa5 --qa6 격리 QA-5·6 및 771/771, HTTP/SSE 34요청 89검증 PASS. QA-6 JSON 내용 일치. Jest 138/138, Node 기존 1·SSE 4, build PASS. node scripts/qa6-mobile.cjs 3화면 각 200개 순서 정상, 12/12회 읽기 위치 이탈. 상세 명령과 증거는 QA-6 본문 참조.
- **Decisions / assumptions verified** — 합성 H2, 모의 AI·TMDB 및 요청 차단 Chrome. 실제 API·서비스 DB 접근 없음. 선호 장르 적중과 다양성은 별도 지표다.
- **Open issues / blockers** — 위치 이탈·추천 집중, 실기기·실제 만족도·운영 전송 장애·비용 미검증. QA-5 최적화 보류.
- **Next single feature** — 이전 메시지 추가 시 읽던 위치와 키보드 초점 유지.
- **First files to inspect next session** — docs/AI_FINAL_QA.md QA-6, 프런트 ChatPage.js, ChatPage.css, ChatPage.test.js, scripts/qa6-mobile.cjs.

## 2026-12-16 QA-5 격리 부하·비용 검증

- **Current phase / status** — [QA-5 검증 완료](AI_FINAL_QA.md#qa5). 제품 변경·최적화 없음.
- **Completed in this session** — 8스레드 × 4조건 × 3회, 경로 6종, 한도·저장 충돌·취소·실패·시간 초과 검증. 작업본 다른 방 대기 p95 28.2→205.1ms(준비에 25ms 주입), 거절 66건의 SELECT 132회, 동일 버전 두 요청에서 모델 4회·저장 1쌍.
- **Files changed** — scripts/check_chat_streams.py, scripts/java/Qa5.java, scripts/java/Qa5Provider.java, 두 QA 문서. Eclipse 기존 실행기 백업 후 측정 파일 3개 동기화·SHA-256 일치. 실행 서버 재시작 없음.
- **Tests run and results** — 양쪽 `python -B scripts/check_chat_streams.py --qa5` QA-5 및 771/771, HTTP/SSE 34요청 89검증 PASS. 프런트 Jest 138/138, Node 기존 1·SSE 4시나리오, build PASS. 명령과 결과 경로는 QA-5 본문 참조.
- **Decisions / assumptions verified** — 합성 H2·루프백 SDK·모의 TMDB 전용. 성공 응답당 입력 10·출력 3은 고정 모의 값. 실 API·서비스 DB 접근 없음.
- **Open issues / blockers** — 저장 충돌 시 생성 낭비 및 취소 후 작업 지속 재현. 실부하 빈도·실제 토큰·과금 미확인.
- **Next single feature** — 선택 QA-6 다회차 평가(미착수).
- **First files to inspect next session** — docs/AI_FINAL_QA.md, docs/AI_PROGRESS.md, scripts/check_chat_streams.py, GroundedConversationTest.java.

## 2026-12-16 QA-4 격리 회귀 및 SSE 합성 검증

- **Current phase / status** — [QA-4 완료 및 재현 명령](AI_FINAL_QA.md#qa4).
- **Completed in this session** — 누락 서비스 테스트 14클래스와 카탈로그 자료를 기본 실행기에 통합. 실제 전송 모듈과 루프백 SSE 서버를 연결.
- **Files changed** — scripts/check_chat_streams.py, scripts/java/ChatStreamRegressionTests.java, 프런트 scripts/chat-sse.test.cjs, 두 QA 문서. Eclipse 실행기 2개 백업 후 동기화 및 SHA-256 일치.
- **Tests run and results** — python -B scripts/check_chat_streams.py 작업본·Eclipse 각각 771/771, HTTP/SSE 34요청 89검증 PASS. Jest 138/138, node --test 기존 합성 1건과 SSE 4시나리오, npm.cmd run build PASS.
- **Decisions / assumptions verified** — ChatCompoundTest는 한 번만 선택. target 임시 스크립트 불필요. 제품 코드 변경·서버 재시작 없음.
- **Open issues / blockers** — 로컬 소켓 허용 필요. 이번 SSE 검증은 Node 전송 계층까지이며 브라우저·실기기·실제 제공자·서비스 DB 미검증.
- **Next single feature** — QA-5 격리 부하·비용 측정.
- **First files to inspect next session** — AI_FINAL_QA.md, ConversationStreams.java, ConversationService.java, ChatRequestLimiter.java.

## 2026-12-16 QA-3 지원 범위 안내

- **Current phase / status** — [QA-3 완료 및 검증표](AI_FINAL_QA.md#qa3).
- **Completed in this session** — 기존 안내에 외부 TMDB 미등록 가능성, 장르·공개 연도 반영 범위와 제작 국가·최저 평점 필터 제한 명시. 입력창 접근성 설명 회귀 추가.
- **Files changed** — 프런트 ChatPage.js, ChatPage.test.js 및 AI_PROGRESS.md, AI_FINAL_QA.md. 백엔드 소스·테스트 변경이 없어 Eclipse 동기화 대상 없음.
- **Tests run and results** — check_chat_streams.py 669 PASS, HTTP/SSE 34요청 89검증 PASS. qa1-run.py extra 111 PASS, 중복 제외 771 PASS. Jest 138 PASS, 합성 서버 1 PASS, build PASS. 합성 Chrome 3개 폭 및 QA-2 재확인.
- **Decisions / assumptions verified** — 내부 평점은 정렬에 사용. 전용 하한 필터 없음. 기존 디자인·전송 로직 유지.
- **Open issues / blockers** — 실제 제공자·서비스 DB·실기기 미검증. QA-3 차단 사항 없음.
- **Next single feature** — QA-4 격리 회귀 및 SSE 합성 검증 공백.
- **First files to inspect next session** — AI_FINAL_QA.md, scripts/check_chat_streams.py, 프런트 scripts/chat-ui-fixture.test.cjs와 src/api/chatStream.js.

## 2026-12-16 QA-2 전송 결과 불확실성과 수동 재전송

- **Current phase / status** — [QA-2 프런트 보호 완료 및 검증표](AI_FINAL_QA.md#qa2). 운영 장애 원인 미확인.
- **Completed in this session** — Chrome+격리 H2에서 완료 프레임 누락 재현. 일반 재전송 차단, 방별 초안·조회 중 편집 보존, 명시적 반복 허용. 정상 1건 포함 POST·모의 분류·추천 각 3→2, 저장·표시 6→4.
- **Files changed** — 프런트 ChatPage.js, ChatPage.test.js, chatStream.test.js 및 백엔드 문서 AI_FINAL_QA.md, AI_PROGRESS.md.
- **Tests run and results** — python -B scripts/check_chat_streams.py 669/669 및 HTTP/SSE 34요청 89검증. 추가 회귀 리소스 보완 후 111/111, 중복 제외 771. npm.cmd test -- --watchAll=false --runInBand --cacheDirectory=node_modules/.cache/qa2 137/137(신규 6), node --test scripts/chat-ui-fixture.test.cjs 1/1, npm.cmd run build PASS. Chrome 320·390·1280 확인.
- **Decisions / assumptions verified** — saving은 저장 전, COMPLETED_SENT 이후에도 수신 누락 가능. 기록은 요청 UUID를 제공하지 않는다. 백엔드 소스 변경 없어 Eclipse 동기화·재검증 없음.
- **Open issues / blockers** — 서버 멱등성 보장 없음. 새로고침 시 메모리 초안·보호 소멸. 실제 망·실기기·실시간 제한 미검증. 실제 서비스 DB·외부 API 미사용.
- **Next single feature** — QA-3 지원 범위 안내. 실행 프롬프트는 QA-2 기록 끝 참조.
- **First files to inspect next session** — AI_FINAL_QA.md, ChatPage.js, ChatPage.test.js, ChatRouter.java, ExternalDiscoveryEnrichment.java.

## 2026-12-16 QA-1 후속 질문 회귀 해결

- **Current phase / status** — QA-1 완료. [비교표와 실행 근거](AI_FINAL_QA.md#qa1). 공개 배포 판정 보류.
- **Completed in this session** — 원본 62·87행 실패 재현 후 분기별 재질문, 무조회, 추가 AI 호출 금지, 공개 ID 검증 강화. 기본 격리 목록에 9건 추가.
- **Files changed** — ChatCompoundTest.java, scripts/java/ChatStreamRegressionTests.java, docs/AI_FINAL_QA.md, docs/AI_PROGRESS.md.
- **Tests run and results** — python -B scripts/check_chat_streams.py 작업본·Eclipse 각각 669/669, HTTP 34요청 89검증 PASS. target/qa1-run.py 단독 7→9/9, 추가 111/111, 작업본 중복 제외 771/771. npm.cmd test -- --watchAll=false --runInBand --cacheDirectory=node_modules/.cache/qa1 131/131, node --test scripts/chat-ui-fixture.test.cjs 1/1 PASS.
- **Decisions / assumptions verified** — 기존 고정 문구 기대가 원인. Eclipse 원본 두 파일 일치 확인 후 target/qa1-backup-20261216-0534 백업, 두 Java 파일만 복사 및 SHA-256 검증. 제품·설정·실행 JVM 변경 없음.
- **Open issues / blockers** — QA-1 차단 사항 없음. 실제 API·서비스 DB 미사용. QA-2의 실제 전송 실패 원인은 미확인.
- **Next single feature** — QA-2 저장 후 완료 이벤트 누락과 수동 재전송 진단.
- **First files to inspect next session** — AI_FINAL_QA.md, ConversationStreams.java, ChatDiagnosticsTest.java, ChatPage.js, chatStream.js.

## 2026-12-16 AI 채팅 전체 격리 QA

- **Current phase / status** — [최종 QA](AI_FINAL_QA.md). 격리 시연 가능, 공개 배포 판단 보류.
- **Completed in this session** — 추천·문맥·외부 조회·개인화·저장·SSE·보안·화면 검증. Chrome 320/390/1280px 긴 답변·제목 가로 초과 0px. 합성 저장 후 완료 누락에서 기록 복원과 수동 재전송 가능성 확인.
- **Files changed** — docs/AI_FINAL_QA.md, docs/AI_PROGRESS.md. 임시 QA는 target 아래. 제품·원본 테스트·설정 변경 및 Eclipse 동기화·재시작 없음.
- **Tests run and results** — python -B scripts/check_chat_streams.py (6e4c21416ffd402e9568f5b50d20b98a) 660/660 및 HTTP 34요청 89검증 PASS. target/qa-extra2.py 추가 109/111, ChatCompoundTest 2 FAIL. 임시 의미 검사 9/9 별도 PASS. npm.cmd test -- --watchAll=false --runInBand --cacheDirectory=node_modules/.cache/finalqa 131/131 및 node --test scripts/chat-ui-fixture.test.cjs 1/1 PASS.
- **Decisions / assumptions verified** — Eclipse chat Java 75+237 및 테스트 자료 36개 일치. SecurityConfig·JwtFilter 차이 보존. 기본 45초·계산 50초·프런트 65초 확인. 실제 API·서비스 DB 미사용.
- **Open issues / blockers** — 원본 고정 문구 실패, 실제 전송 장애 원인·JVM 적용값·실모델 품질·운영 환경 미검증.
- **Next single feature** — QA-1 후속 질문 회귀 계약 정합성 복구만 진행.
- **First files to inspect next session** — 지침·로드맵·진행 기록, AI_FINAL_QA.md, ChatCompoundTest.java:62,87, ChatRouter.java:172–181,559–577, scripts/java/ChatStreamRegressionTests.java.

## 2026-12-15 채팅 응답 시간 제한 변경 및 종료

- **Current phase / status** — 처리 기본 20→45초, SSE emitter 25→50초, 프런트 65초 유지. 실제 장애 원인은 미확정인 채 종료.
- **Completed in this session** — 작업본·데모 설정 변경 및 기본값 테스트 추가. Eclipse target/timeout45-4d6d9298bb33480e8d92601b97718a23에 3개 파일 백업 후 Java 2개 SHA-256 일치, 로컬 설정은 해당 한 줄만 교체해 예상 해시 검증.
- **Files changed** — AiProperties.java, src/main/resources/application.properties, deploy/application.properties, ChatDiagnosticsTest.java, docs/AI_PROGRESS.md.
- **Tests run and results** — python -B scripts/check_chat_streams.py 작업본 b732d812e76e44b78945521952c7927f 및 Eclipse 0a78c65732c24e30869d6f256eaf86e5 각각 JUnit 660/660, 격리 HTTP/SSE 34요청 89검증 통과. 외부 호출·서비스 DB 접근 없음.
- **Decisions / assumptions verified** — AI_TIMEOUT_SECONDS 우선 유지. 자동 재시도와 추천 로직 변경 없음.
- **Open issues / blockers** — Eclipse F5 후 백엔드 중지·재실행 필요. JVM 적용값·실제 지연 개선 미검증. 데모 재배포 미실시.
- **Next single feature** — 별도 요청 시 결정. 재발할 때만 익명 진단 대조.
- **First files to inspect next session** — AGENTS.md, AI_ROADMAP.md, 이 기록 및 선택 기능 관련 파일.

## 2026-12-15 전송 실패 재발 분석 — 실건 식별 보류

- **Current phase / status** — 실제 발생 시각·시간대와 requestId, 해당 턴의 기존 기록 조회 결과가 제공되지 않았다. 작업본·프런트·Eclipse의 log/json/txt/jsonl/ndjson/out/csv에서 rg로 CHAT_STREAM을 찾은 7개 파일은 모두 테스트 산출물이다. 실건의 최초 실패·발생 순서·저장·completed 송신과 수신은 모두 미확인이다.
- **Completed in this session** — 코드상 정상 순서는 ACCEPTED → STARTED_SENT → TURN → saving 전송 → SAVE_STARTED → SAVE_OK → CHAT_DIAGNOSTIC 요약 → COMPLETED_SENT 경로다. 서버 송신 반환과 브라우저 수신은 별개다. saving은 저장 시도 전에도 보인다. 동일 시각대·UUID로 양쪽 CHAT_STREAM을 묶고 TURN.trace로 요약의 firstFailureStage/firstFailure와 failedStage/failure를 대조한다. 회복된 최초 오류와 최종 실패, 양쪽 elapsedMs의 다른 기점을 구분한다.
- **Files changed** — docs/AI_PROGRESS.md만 수정. Eclipse 동기화 대상 없음. 시간 제한·재시도·추천 변경 없음.
- **Tests run and results** — target/chat-delay-1215에서 node - after로 probe.cjs를 메모리에서 변형해 모의 fetch 2/2 통과. started → progress(saving) 뒤 정상 completed는 COMPLETED, DELETE 0회. 같은 프레임의 마지막 LF 1바이트만 제거 후 EOF는 lastEvent=progress, stage=saving, CHAT_STREAM_INCOMPLETE, 정리 DELETE 1회. 각각 POST 1회. 실제 API·서비스 DB 접근 없음. 프런트 파싱만 검증했으며 실제 단절이나 저장을 재현한 것은 아니다.
- **Decisions / assumptions verified** — 처리 예외 AI_TIMEOUT은 TURN 요약과 대조한다. 서버는 generating 이후 설정값(기본 20초)을 1초 주기로 검사하는 SERVER_DEADLINE과 설정값+5초의 EMITTER_TIMEOUT을 구분한다. 실제 설정 미확인. SSE 504/AI_TIMEOUT만으로 구별 불가. 프런트 65초는 CLIENT_DEADLINE, 중지 버튼은 USER_STOP, 기타 취소는 CLIENT_ABORT다. DISCONNECTED는 서버 종료 감지, INCOMPLETE는 EOF, INTERRUPTED는 읽기 예외로 단절 주체는 불명이다. DELETE만으로 사용자 중지를 판정하지 않는다.
- **Open issues / blockers** — SAVE_OK는 커밋 반환, SAVE_FAILED는 저장 예외다. 이후 COMPLETED_FAILED/SKIPPED는 송신·종료 예외/이미 종료를 뜻한다. 서버 요약 COMPLETED만으로 전달을 판정할 수 없다. 프런트 outcome=COMPLETED와 기존 조회 성공·해당 턴 유무를 별도로 확인해야 한다. 누락은 미저장 증거가 아니다.
- **Next single feature** — P0 실건 익명 자료 연결 및 중복 전송 방지를 위한 저장 확인 우선. 원인 확인 후 P1 처리 지연이면 실패 단계별 소요 분석, 서버 제한이면 두 콜백과 처리 경합 확인, 65초면 헤더·첫 프레임 지연 분리, 단절이면 마지막 프레임과 프록시 종료 시점 대조. P2 사용자 중지라면 중지 후 기록 재조회 안내 점검. 가설별 제안만 기록했다.
- **First files to inspect next session** — 아래 요청별 진단 기록, ChatDiagnostics.java, ConversationStreams.java, ChatTurnControl.java, ConversationService.java, chatStream.js, ChatPage.js.

## 2026-12-15 요청별 채팅 전송 진단

- **Current phase / status** — SSE 전송 관측 보강 완료. 과거 장애의 실제 원인과 저장 여부는 미확인.
- **Completed in this session** — R05-B와 지연 실험을 대조했다. 브라우저에서 요청 종료 시 콘솔 Info `CHAT_STREAM` 한 건을 출력한다. 서버 INFO `CHAT_STREAM`에서 같은 `requestId`를 찾고 `TURN` 행의 서버 생성 `trace`로 기존 `CHAT_DIAGNOSTIC`의 실패 단계와 시간을 확인한다. 요청 UUID는 인증 근거나 고유성 보장이 없으므로 발생 시각도 대조한다. 본문·예외 메시지·토큰·URL·계정/방 ID는 추가 로그에서 제외했다.
- **Files changed** — 서버 ChatDiagnostics, ConversationStreams, ConversationService, ChatTurnControl, ChatDiagnosticsTest. 프런트 chatStream, ChatPage 및 각각의 테스트. chatApi 안내, 인증, 시간 제한, 재시도, 추천 로직 유지. Eclipse 기존 5개 파일 해시 일치 확인 후 `target/send-diag-6cba095e2d1849e98399582ba62e3204` 백업 및 선택 복사, SHA-256 재대조 통과. 실행 JVM 미재시작.
- **Tests run and results** — `python -B scripts/check_chat_streams.py` 최초 작업본 575 통과·84 실패(루프백 권한 거부), 허용 후 작업본 `e0215c44cc494ec88bf7f117b61e3b1c`·Eclipse `54ac19d3e38e4015aa5472cd0b80e340` 각각 Java 17, JUnit 659 통과, 격리 H2 HTTP/SSE 34요청 89검증 통과. 합성 서버 제한과 단절이 SERVER_DEADLINE, DISCONNECTED로 분리됨. 저장 전 취소·저장 예외·커밋 후 송신 예외와 비밀값 제외 검사 통과. 프런트 `CI=true npm.cmd test -- --watchAll=false --runInBand` 최초 130 통과·1 실패(jsdom에서 abort 사유 미지원), 중지 버튼을 WeakSet으로 구분 후 13 suites 131 통과. `node target/chat-delay-1215/probe.cjs after` 6건 통과, 각 POST 1회. 실제 OpenAI·TMDB·서비스 DB 접근 0회.
- **Decisions / assumptions verified** — 재발 시 아래 순서로 대조한다.
  1. 브라우저 개발자 도구에서 로그 보존과 Info를 켜고 `CHAT_STREAM`만 필터링한다. 실패 시각, UUID, httpStatus, elapsedMs, headersMs, firstEventMs, lastEvent, stage, outcome만 확보한다. headersMs가 null이면 헤더 미확인, firstEventMs가 null이면 데이터가 있는 완전한 첫 프레임 미확인이다. 서버 ACCEPTED·STARTED_SENT 시간과 비교한다. 서버 시간은 start 진입 후부터이며 양쪽 시계의 시작점이 다르다.
  2. CLIENT_DEADLINE은 프런트 65초, USER_STOP은 중지 버튼, CLIENT_ABORT는 화면 이탈 등이다. CHAT_STREAM_INCOMPLETE는 완료 전 EOF, CHAT_STREAM_INTERRUPTED는 읽기 예외다. DELETE_RECEIVED는 정리 요청에도 남는다. 서버 SERVER_DEADLINE은 주기적 제한 검사, EMITTER_TIMEOUT은 서블릿 타임아웃, AI_TIMEOUT은 처리 경로에서 발생한 예외다. SSE 504 코드 하나로 원인을 확정하지 않는다. 여러 이벤트가 경합하면 시각과 단계도 본다.
  3. SAVE_STARTED → SAVE_OK(트랜잭션 반환) 또는 SAVE_FAILED(예외)를 확인한다. SAVE_OK 뒤 COMPLETED_FAILED는 송신/종료 예외, COMPLETED_SKIPPED는 이미 종료된 스트림이다. COMPLETED_SENT는 서버 API 반환만 의미한다. 브라우저 COMPLETED와 현재 대화 기록 확인 GET 결과(해당 턴 유무)까지 대조한다. 로그 누락이나 빈 조회만으로 미저장을 단정하거나 재전송하지 않는다.
- **Open issues / blockers** — 브라우저 콘솔은 영구 수집되지 않는다. 인증 차단·준비 실패 등 ACCEPTED 이전의 요청에는 서버 스트림 로그가 없을 수 있다. 실제 프록시 버퍼링·네트워크·실행 설정, 서블릿 타임아웃 콜백 실발생은 미검증. Eclipse F5 후 백엔드 중지·재실행, 프런트 최신 번들 반영 필요.
- **Next single feature** — 재발 시 익명 진단 대조로 실패 구간과 저장 여부 판정. 증거 부족 시 해당 경계만 합성 재현하고 개선안 적용은 별도 요청으로 분리한다.
- **First files to inspect next session** — AGENTS.md, 이 기록, ChatDiagnostics.java, ConversationStreams.java, ChatTurnControl.java, ConversationService.java, chatStream.js, ChatPage.js, chatApi.js.
- **다음 진행 프롬프트** — “Recommend 전송 실패 재발 건 하나를 분석해줘. 최신 AI_PROGRESS와 같은 시각·requestId의 CHAT_STREAM, TURN trace에 해당하는 CHAT_DIAGNOSTIC, 기록 조회 결과를 대조해 최초 실패 구간과 저장·수신 여부를 확인해줘. 확인 사실과 추정을 구분하고 부족한 경계만 합성 재현해줘. 원문·인증정보·개인정보 수집, 실제 외부 API·서비스 DB 접근, 타임아웃·재시도·추천 변경은 하지 마.”

## 2026-12-15 응답 지연과 전송 실패 진단

- **Current phase / status** — 합성 실패 경계 확인. 실제 재시도 성공 사례의 원인·저장 여부는 미확인.
- **Completed in this session** — R05-B의 `target/chat-r05b-20261213/after.json`과 현재 전송 경로를 대조했다. ChatPage → chatStream POST /api/chat/rooms/{roomId}/streams/{requestId} → ConversationController → ConversationStreams(started, generating) → ConversationService.replyPrepared(ChatDiagnostics.turn, saving, history.complete) → completed 순서다. 별도 JSON POST /messages는 이 화면의 전송 경로가 아니다.
- **Files changed** — docs/AI_PROGRESS.md만 변경. 임시 실험은 target/chat-delay-1215에 보관. 제품·정책·Eclipse 소스 변경 및 실제 OpenAI·TMDB·서비스 DB 접근 없음.
- **Tests run and results** — 작업본 `python -B scripts/check_chat_streams.py` 최초 573 통과·84 실패(루프백 권한 거부 발생), 허용 후 재실행 b4edeea0bee24874a117cde6ebe8097f JUnit 657 통과·합성 HTTP/SSE 34요청 89검증 통과. 프런트 `$env:CI='true'; npm.cmd test -- --watchAll=false --runInBand chatStream.test.js chatApi.test.js ChatPage.test.js` 3 suites 72 통과. `node target/chat-delay-1215/probe.cjs after` 가상 시계·가짜 Fetch 6건 통과. `python -B target/chat-delay-1215/unread.py` 격리 H2·루프백 추가 실험 통과.
- **Decisions / assumptions verified** — 첫 이벤트 64,999ms에 즉시 완료하면 성공. 첫 이벤트 전 또는 started 후 전송 시작 기준 65초 만료(ECONNABORTED)와 SSE error(504 AI_TIMEOUT)는 chatApi에서 같은 대기 시간 초과 안내다. completed 전 EOF(CHAT_STREAM_INCOMPLETE)와 읽기 예외(CHAT_STREAM_INTERRUPTED)는 같은 중단·기록 확인 안내다. 모두 POST 1회. 서버 기본 20초(실행값 미확인), 합성 1초 제한과 저장 전 단절은 GET 4→4. 별도 실험은 SSE 본문 미소비 상태에서 GET 2건 확인 후 닫기·늦은 DELETE 404·GET 질문/답변 유지. React의 현재 대화 기록 확인은 GET /messages로 목록을 교체하고 초안을 유지한다. 빈 결과는 조회 시점 기준이며 자동 재전송하지 않는다.
- **Open issues / blockers** — 저장된 franchise-upcoming-browser-20261215/live-backend.log의 별도 4.496초 COMPLETED 1건은 장애 증거가 아니다. 합성 서버 제한과 연결 종료 모두 CLASSIFY/CANCELLED로 기록됐다. 진단 trace는 SSE requestId와 다르고 completed 송신은 진단 범위 밖이다. 실제 실패 시각·경과 시간·HTTP 상태·마지막 SSE 종류/오류 코드·기록 GET 결과와 대응하는 서버 진단이 없다.
- **Next single feature** — 후속 요청 시 본문·토큰 없이 전송과 서버 진단을 연결할 최소 관측 항목 설계. 타임아웃·재시도 조정 보류.
- **First files to inspect next session** — ChatDiagnostics.java, ConversationStreams.java, ConversationService.java, chatStream.js, chatApi.js, ChatPage.js, docs/AI_CHAT_R05B_2026-12-13.md.

## 2026-12-15 같은 카탈로그 ID 비교 재질문

- **Current phase / status** — 같은 카탈로그 작품을 두 번 지정한 비교에서 다른 작품을 요청하도록 수정하고 작업본과 Eclipse 실행본을 검증했다.
- **Completed in this session** — 저장된 GPT-6 Luna 첫 턴은 `ID 1과 ID 1`을 포함한 구절을 단일 `CLARIFY/TITLE_BOUNDARY`로 반환했다. `ClassifierPlan.parseProvider`가 현재 질문의 인용문을 검증했고, `ChatRouter`는 카탈로그 조회와 동일 작품 검사 전에 제목 범위를 물었다. 분류 지침에 같은 ID도 두 `DETAIL` 대상으로 유지하도록 명시했다. 기존 형태의 오분류가 와도, 재질문 근거에 같은 양의 정수 ID 두 개가 명시되고 현재 입력 전체가 지원하는 단일 비교 문형에 맞으면 서버가 기존 비교 경로로 보낸다. 카탈로그 조회 뒤 원래의 동일 작품 안내와 추천 조건 보존을 재사용한다.
- **Files changed** — `OpenAiClient.java`, `ChatRouter.java`, `ChatRouterTest.java`, `GroundedConversationTest.java`, `docs/AI_PROGRESS.md`. `python -B target/chat-duplicate-comparison-20261215/sync.py java`로 Eclipse의 Java 4파일을 선택 동기화하고 SHA-256 일치를 확인했다. 실행본 진행 문서는 기존 내용 앞에 이 항목만 추가했다. 백업과 검증 해시는 실행본 `target/chat-duplicate-comparison-20261215`에 있다.
- **Tests run and results** — `python -B scripts/check_chat_streams.py` 수정 전 JUnit 656개 통과·저장 응답 재현 1개 실패(`35a559f046ea429c82c2d576010fa096`). 수정 후 양쪽에서 Java 17 컴파일, JUnit 각 657개, 합성 HTTP/SSE 각 34요청·89검증 통과. 작업본 `e2395e1cdf6648419fb57ada995e0dad`, 실행본 `89b8ab500f48443599f310ac38a1664d`. `python -B scripts/check_chat_comparison.py --run-offline --product-check <각 제품 run 경로>`도 양쪽에서 40사례·60턴·Promptfoo 80검증 통과. Eclipse에는 작업본의 Promptfoo 디렉터리를 `--tool-root`로 지정했다. 비교 run은 작업본 `752e69c543e846ffa4a8772e96b3a2d1`, 실행본 `4a2a7b6b08a44b2798786e3cb62a3928`.
- **Decisions / assumptions verified** — `target/chat-compound-live-20261215/verification-result.json`에 기록된 첫 두 질문과 제공자 응답의 해시를 확인했다. 첫 응답은 합성 H2 작품 ID를 넣어 기존 제공자 파서부터 이력 저장까지 재생했다. 동일 작품 안내에 작품 참조가 없고 영화·90분 이하·SF 조건이 저장 이력에 유지됐다. 다른 ID의 일반 비교와 순서, 실제 모호한 제목의 재질문, 중단된 복합 요청에서 기존 조건·초기화 상태가 유지되는 회귀도 통과했다. 인용 제목, 서로 다른 ID, 비교 외 요청이 섞인 문장, 불충분한 근거는 이 보정의 대상에서 제외했다.
- **Open issues / blockers** — 실제 OpenAI·TMDB 호출 및 서비스 DB 접근 0회. 수정된 지침의 실제 GPT-6 Luna 출력과 지원 문형 밖 오분류의 빈도는 미확인이다. 사용자 관찰로는 응답이 오래 걸릴 때 전송 실패가 발생했고 몇 차례 재시도 후 전송에 성공했다. 전송 실패의 원인은 미확인이며 진단은 별도 작업이다. 실행 중인 백엔드 반영에는 Eclipse F5 후 백엔드 중지·재실행이 필요하다.
- **Next single feature** — 별도 요청 시 전송 실패 진단.
- **First files to inspect next session** — `AGENTS.md`, 이 문서의 전송 실패 복구 기록, `ChatDiagnostics.java`.

## 2026-12-15 개봉 예정 카드 날짜 출처 표시

- **Current phase / status:** 채팅의 ‘개봉 예정’ 구역에 날짜 출처 표시를 추가했다.
- **Completed in this session:** 제목 아래에 `TMDB 컬렉션 날짜 · 국가 미지정`을 구역당 한 번 표시한다. 최초 응답과 방 재열기 이력에서 같은 컴포넌트를 사용한다.
- **Files changed:** 프런트 `src/components/ChatRecommendation.js`, `src/components/ChatPage.css`, `src/components/ChatPage.test.js`와 작업본 `docs/AI_PROGRESS.md`.
- **Tests run and results:** 프런트 `npm.cmd test -- --watchAll=false --runInBand --cacheDirectory=node_modules/.cache/jest` 13개 스위트·126개 테스트 통과. 같은 명령에 `--runTestsByPath src/components/ChatPage.test.js`를 추가한 실행도 31개 통과. UI 수정 전에는 출처 문구 누락으로 혼합·예정작 전용 테스트 2개가 실패했다.
- **Decisions / assumptions verified:** 모의 응답과 방 이력에서 문구 위치·중복 방지, 예정작이 없는 답변에서의 미표시, 원래 날짜 문자열과 `datetime`, 작품 순서, TMDB 링크와 새 탭 속성, 날짜 변경 안내를 검증했다. 기존 카드 데이터로 표시하며 실제 제공자 호출은 0회였다.
- **Open issues / blockers:** TMDB가 컬렉션 날짜를 선택하는 규칙은 미확인이다. 이번 세션의 화면 검증은 React 테스트에서 수행했다.
- **Next single feature:** 별도 요청을 받은 뒤 정한다.
- **First files to inspect next session:** `AGENTS.md`와 이 기록. 출처 표시와 관련된 요청이면 `ChatRecommendation.js`, `ChatPage.test.js`.

## 2026-12-15 아바타 4·5 개봉 예정 카드 날짜 출처 조사

- **Current phase / status:** 날짜 출처와 지역을 확인했다. 두 카드 날짜는 조회 시점의 TMDB 공개 표에서 각각 독일(DE) 극장 개봉일과 유일하게 일치했고, 미국(US) 극장 개봉일은 각각 이틀 뒤였다.
- **Completed in this session:** 아바타 4(216527)는 카드와 독일 날짜가 `2029-12-19`, 미국 날짜가 `2029-12-21`이다. 아바타 5(393209)는 카드와 독일 날짜가 `2031-12-17`, 미국 날짜가 `2031-12-19`다. 공개 표에는 각각 7개국, 6개국의 극장 개봉일이 표시됐고 양쪽 모두 한국(KR) 행은 없었다. [아바타 4 독일](https://www.themoviedb.org/movie/216527-avatar-4/releases#DE) · [아바타 4 미국](https://www.themoviedb.org/movie/216527-avatar-4/releases#US) · [아바타 5 독일](https://www.themoviedb.org/movie/393209-avatar-5/releases#DE) · [아바타 5 미국](https://www.themoviedb.org/movie/393209-avatar-5/releases#US)
- **Files changed:** `docs/AI_PROGRESS.md`만 갱신했다.
- **Tests run and results:** `python -B scripts/check_chat_streams.py`에서 Java 17 컴파일, JUnit 650개, 합성 TMDB·임시 H2 HTTP/SSE 34요청·89검증 통과. 결과는 `target/chat-sse-20261211/runs/f62cd91db64746cea8cfb43bf64271c4/result.json`에 있다. 초기 샌드박스 실행은 루프백 연결 거부로 JUnit 84개가 실패했고, 루프백을 허용한 재실행에서 모두 통과했다. `TmdbHttpClientTest`의 검색·상세 쿼리와 누락/잘못된 날짜 제외, `TrendingConversationTest`의 혼합/예정작 전용 이력과 서울 기준 오늘 경계, `IsolatedStreamChatSmoke`의 `2199-01-02` SSE 및 이력 동일성을 확인했다. 프런트 `npm.cmd test -- --watchAll=false --runInBand --cacheDirectory=node_modules/.cache/jest --runTestsByPath src/components/ChatPage.test.js` 31개 통과. 합성 예정일 2개가 응답과 방 재열기 모두에서 같은 텍스트와 `datetime`으로 표시됐다. 사전 고지한 공개 개봉일 페이지 두 주소는 웹 도구에서 각 1회 접근 실패했고, 브라우저에서 각 1회 열어 표를 확인했다. 예상 비용 US$0. 인증 TMDB·OpenAI 호출과 서비스 DB 접근은 각각 0회였다.
- **Decisions / assumptions verified:** `TmdbHttpClient`는 컬렉션 검색 `GET /3/search/collection?language=en-US&page=1&query=…`으로 ID와 이름을 얻고, 상세 `GET /3/collection/{id}?language=ko-KR`에서 `parts[].release_date`만 날짜로 읽어 `LocalDate`로 파싱한다. 두 요청 모두 `region`을 보내지 않는다. `language`는 현지화 요청이며 상세 날짜 필드에 국가·개봉 유형이 동반되지 않는다. `FranchiseDiscovery`의 서울 시간대는 오늘을 구해 정렬된 날짜를 개봉/예정으로 나누는 데만 쓰인다. 예정작의 원래 날짜는 `UpcomingWork.from`을 거쳐 `recommendation.upcoming[].releaseDate`가 된다. `ChatHistoryStore.complete`와 `ChatMessage`는 같은 날짜를 `recommendation_display`와 `franchise_context`에 저장한다. `ConversationDtos.Message.from`의 카드가 SSE 완료와 이력 조회에 공통으로 사용되며, 이력은 TMDB 재조회 없이 저장 당시 값을 복원한다. `ChatRecommendation.js`는 날짜 문자열을 검사하고 `<time>`에 그대로 표시한다. 따라서 두 날짜의 차이는 앱의 시간대 변환이 아니라 컬렉션의 국가 미표기 값과 공개 표의 미국 행을 비교한 결과다. [컬렉션 검색](https://developer.themoviedb.org/reference/search-collection) · [컬렉션 상세](https://developer.themoviedb.org/reference/collection-details) · [언어 설정](https://developer.themoviedb.org/docs/languages) · [지역 설정](https://developer.themoviedb.org/docs/region-support) · [작품별 개봉일](https://developer.themoviedb.org/reference/movie-release-dates)
- **Open issues / blockers:** 두 카드 날짜는 조회한 표에서 독일 행에만 일치했고 표에서 가장 이른 날짜이기도 했다. 이전 실제 호출의 원본 JSON은 이번에 확보하지 않았고, 컬렉션 필드에는 국가 코드가 없어 TMDB가 독일 행을 직접 선택했는지 또는 항상 가장 이른 날짜를 쓰는지는 미확인이다. 사이트 작품 메인 페이지의 날짜 선택 규칙도 이번 조사 범위에서는 미확인이다.
- **Next single feature:** 별도 요청 시 예정작 구역에 ‘TMDB 컬렉션 날짜 · 국가 미지정’을 표시해 새 응답과 저장 이력에서 날짜의 의미를 명확히 한다. 영향 범위는 `ChatRecommendation.js` 문구와 혼합/예정작 전용 복원 테스트이며 기존 날짜 값, API, DB, TMDB 호출 수는 그대로 사용할 수 있다.
- **First files to inspect next session:** 이 기록, `ChatRecommendation.js`, `ChatPage.test.js`.

## 2026-12-15 영화 시리즈 개봉작 카드 가로 넘침 수정

- **Current phase / status:** 프런트엔드 채팅의 카드 가로 넘침 수정을 완료했다. Chrome 158에서 데스크톱과 모바일 너비를 검증했다.
- **Completed in this session:** 추천 카드 목록의 Grid 열을 `minmax(0, 1fr)`로 지정했다. 기존 자동 열은 `white-space: nowrap`인 줄거리의 최소 콘텐츠 폭을 따라 커졌다. 수정 전 브라우저에서 열 정의만 임시 변경해 가로 넘침이 사라지는 것을 확인했다. 수정 후 접힌 줄거리는 포스터 옆에서 한 줄로 말줄임 처리되고, 펼친 줄거리는 카드 안에서 데스크톱 7줄, 모바일 16줄로 표시됐다.
- **Files changed:** 프런트 `src/components/ChatPage.css`와 `src/components/ChatPage.test.js`, 이 문서. 기존 혼합 시리즈 테스트에 긴 줄거리와 포스터, 접기 상태 및 펼치기 확인을 추가했다.
- **Tests run and results:** 프런트 `npm.cmd test -- --watchAll=false --runInBand --cacheDirectory=node_modules/.cache/jest` 13개 스위트·126개 테스트 통과. `npm.cmd run build` 수정 전후 모두 통과. 브라우저용 빌드는 `REACT_APP_API_BASE_URL=/`로 지정해 별도 디렉터리에 생성했다. 최초 샌드박스에서는 Chrome이 시작되지 않아 로컬 실행 권한으로 재검증했다.
- **Decisions / assumptions verified:** 291자의 합성 한국어 줄거리, 합성 포스터, 개봉작 3편·예정작 2편을 포함한 모의 SSE와 저장 이력으로 확인했다. 대화 영역의 표시 폭/내용 폭은 데스크톱 1280×1000에서 `797/3,447px → 797/797px`, 모바일 390×844에서 `362/3,406px → 362/362px`였다. 수정 후 접기·펼치기·방 재열기·페이지 새로고침 모두 가로 넘침이 없었다. 개봉작 순번과 예정작 제목·날짜·TMDB 링크 주소 및 새 탭 속성·날짜 변경 안내가 처음 응답과 같았다. 측정값·스크린샷·로컬 재현 스크립트는 작업본 `target/franchise-layout-20261215`에 있다. 실제 제공자 호출 0회.
- **Open issues / blockers:** 실제 아바타 응답 재요청, 외부 TMDB 페이지 열기, 실물 모바일 및 다른 브라우저 엔진 검증은 수행하지 않았다. 이전 기록의 아바타 4·5 카드 날짜(2029-12-19·2031-12-17)와 TMDB 미국 개봉일(2029-12-21·2031-12-19)이 이틀 차이 나는 이유와 카드 날짜의 지역은 미확인이다.
- **Next single feature:** 별도 요청 시 아바타 4·5 카드 날짜와 TMDB 미국 개봉일의 차이를 검토한다.
- **First files to inspect next session:** 이 문서의 직전 실행 환경 검증 기록, `FranchiseDiscovery.java`, `TmdbHttpClient.java`.

## 2026-12-15 영화 시리즈 개봉 예정 카드 실행 환경 검증

- **Current phase / status:** 격리 환경과 실제 OpenAI·TMDB·서비스 MySQL을 연결한 Eclipse 실행본에서 브라우저 검증을 완료했다. 실제 아바타 사례에서 카드 표시와 이력 복원은 통과했으며 날짜 표기 차이와 가로 넘침을 관찰했다.
- **Completed in this session:** 실제 ‘Avatar 시리즈 개봉순으로 보여줘’에서 개봉작은 1. 아바타 (2009), 2. 아바타: 물의 길 (2022), 3. 아바타: 불과 재 (2025) 순서로 표시됐다. ‘개봉 예정’에는 번호 없이 [아바타 4](https://www.themoviedb.org/movie/216527) 2029-12-19, [아바타 5](https://www.themoviedb.org/movie/393209) 2031-12-17이 가까운 순서로 표시됐다. 두 링크 모두 새 탭에서 해당 TMDB 작품 페이지를 열었다. 날짜 변경 가능 안내가 표시됐고 다른 방에서 돌아온 뒤와 브라우저 새로고침 뒤에 제목·날짜·링크·순번·안내가 최초 응답과 일치했다.
- **Files changed:** 진행 문서만 갱신했다. 제품 소스·테스트·Eclipse 실행본 파일은 수정하지 않았다. 로컬 검증 도구와 실행 로그는 작업본 `target/franchise-upcoming-browser-20261215`에 있다.
- **Tests run and results:** 시작 시 기본 프런트 3000과 백엔드 8080은 연결되지 않았다. 새 React 빌드 통과. 격리 H2·모의 제공자에서 혼합·예정작 전용 카드 및 양쪽 방 재열기 통과. 개봉작이 1편인 방에서 ‘두 번째 작품 줄거리 알려줘’는 해당 번호가 없다고 안내했다. 별도 로컬 포트의 실제 Spring 준비는 HTTP 200, 실제 브라우저 채팅 SSE 진단은 COMPLETED, 방 이력 재조회 2회는 HTTP 200이었다. 테스트 계정 삭제 HTTP 200을 확인하고 검증 서버를 종료했다.
- **Decisions / assumptions verified:** 승인한 공개 제목 질문 1건으로 GPT-6 Luna 분류 1회와 TMDB 컬렉션 검색·상세 각 1회를 실행했다. 입력 7,567·출력 41토큰이다. [OpenAI 표준 단가](https://developers.openai.com/api/docs/models/gpt-6-luna?site_locale=en) 기준 미캐시 추정 US$0.0007772이며 실청구는 미확인이다. 재시도·모델 웹 검색·방 재열기 시 추가 제공자 호출은 0회였다.
- **Open issues / blockers:** 연결된 TMDB 웹 페이지는 아바타 4의 미국 개봉일을 2029-12-21, 아바타 5를 2031-12-19로 표시했다. 두 날짜 모두 카드보다 이틀 늦다. 카드 날짜의 지역과 차이 원인은 미확인이다. 긴 줄거리 미리보기가 포함된 개봉작 목록에서 가로 스크롤을 확인했다. 대화 영역은 표시 폭 797px, 내용 폭 3,614px이었다. 검증용 로컬 중계에서 SSE 완료 응답을 브라우저에 전달한 뒤 마지막 청크를 읽는 중 `IncompleteRead`가 관찰됐다. 직접 연결에서 같은 현상이 발생하는지는 확인하지 않았다. 실제 예정작 전용 시리즈, 실제 번호 지정 줄거리 후속 요청, 모바일 화면은 미검증이다.
- **Next single feature:** 새 요청이 있으면 실제 아바타 응답에서 재현한 개봉작 카드의 가로 넘침부터 검토한다.
- **First files to inspect next session:** 이 문서, 프런트 `src/components/ChatPage.css`와 `src/components/ChatRecommendation.js`, 날짜 차이를 검토할 때는 `FranchiseDiscovery.java`와 `TmdbHttpClient.java`.


- **Current phase / status:** 2026-12-15 KST. 영화 시리즈 개봉순 답변의 개봉 예정 구역을 구현하고 작업본·Eclipse 실행본·React 회귀 검사를 완료했다.
- **Completed in this session:** 기존 TMDB 컬렉션 조회에서 서울 기준 오늘까지 개봉한 작품은 최대 12편까지 기존 순번으로 표시한다. 미래 날짜가 확인된 작품은 가까운 순서로 번호 없이 제목·날짜·작품별 TMDB 링크를 표시한다. 날짜가 없거나 잘못된 작품은 제외한다. 예정작만 있는 답변과 TMDB 예정일 변경 가능 안내를 지원한다. 방을 다시 열면 응답 시점의 카드가 그대로 복원된다.
- **Files changed:** 백엔드 제품 Java 7개(FranchiseDiscovery, FranchiseContext, RecommendationDisplay, ChatMessage, ChatResponse, ChatRouter, TmdbHttpClient), Java 회귀 테스트 2개와 HTTP/SSE 스모크 스크립트 1개, 프런트 ChatRecommendation.js·ChatPage.css·ChatPage.test.js, 이 기록.
- **Tests run and results:** 양쪽 `python -B scripts/check_chat_streams.py`에서 Java 17 컴파일, JUnit 650개, 로컬 HTTP/SSE 34요청·89검증 통과. 혼합·예정작만 있는 응답의 SSE와 저장 이력 일치, 소유권 404, 오늘·날짜 누락·최대 12편·두 번째 작품 줄거리·기존 v1 JSON 복원을 검증했다. 작업본 run `1e8a22fe2e0b4a19831e92eb87f713ce`, 실행본 run `cd5f85acb1aa43e68dd5057c48a319cd`. 첫 작업본 실행은 샌드박스의 루프백 제한과 테스트 분류 입력 오류가 있었으며, 입력 수정 후 루프백 허용 환경에서 재실행을 통과했다. 프런트 `npm.cmd test -- --watchAll=false --runInBand` 126개와 `npm.cmd run build` 통과.
- **Decisions / assumptions verified:** 기존 저장 JSON의 선택 필드로 예정작을 저장하며 DB 마이그레이션은 필요 없다. 후속 순번에는 개봉작만 사용한다. 기존 컬렉션 검색·상세 호출 한도를 유지한다. Eclipse 실행본에 소스·테스트 10개를 선택 동기화하고 `target/franchise-upcoming-20261215/backups`에 원본 10개를 백업했다. SHA-256으로 양쪽 10개와 백업 10개의 일치를 확인했고, 다른 Java 파일 및 pom.xml 393개의 해시가 일치했다. 실행본 근거는 `target/franchise-upcoming-20261215/verification-result.json`과 `target/chat-sse-20261211/runs/cd5f85acb1aa43e68dd5057c48a319cd/result.json`.
- **Open issues / blockers:** 실제 TMDB·OpenAI·서비스 DB와 브라우저 화면 검증은 이번 검사 범위에 포함되지 않았다. Eclipse 실행본의 파일 동기화가 끝났으며, 실행 중인 백엔드에 반영하려면 Eclipse에서 F5로 새로 고침하고 백엔드를 중지·재실행해야 한다.
- **Next single feature:** 새 요청에서 실행 환경의 브라우저로 개봉 예정 카드와 방 재열기 흐름을 한 번 검증한다.
- **First files to inspect next session:** AGENTS.md, docs/AI_PROGRESS.md, FranchiseDiscovery.java, ChatRecommendation.js, ChatPage.test.js.

- **Current phase / status:** 2026-12-15 KST. 영화 시리즈 탐색을 적용하고 실제 인증 채팅 API에서 시리즈 선택과 작품 순번 조회를 검증했다.
- **Completed in this session:** [TMDB 컬렉션 검색](https://developer.themoviedb.org/reference/search-collection)으로 시리즈를 찾고 [컬렉션 상세](https://developer.themoviedb.org/reference/collection-details)에서 소속과 개봉일을 확인한 개봉작을 최대 12편까지 순서대로 카드에 표시한다. 여러 후보가 있으면 번호나 이름으로 먼저 선택하게 한다. 대화방 소유권 확인 뒤, 표시한 작품 순서를 이용해 해당 작품의 상세를 조회한다.
- **Files changed:** 제품 Java 17개, Java 테스트 4개, 수동 관리용 SQL과 이 기록. Eclipse 실행본 23파일을 선택 동기화하고 기존 파일 20개를 `target/franchise-20261215/backups`에 보관했다. 프런트 ChatRecommendation과 ChatPage 테스트를 갱신했다.
- **Tests run and results:** 작업본·Eclipse 각각 JUnit 647개·HTTP/SSE 26요청 66검증 통과. 작업본 `18f0a5256e7740c482f57a1a7edd6de9`, 실행본 `d84b68eba0f04701a3497919bc3ce7c4`. React Jest 124개 및 빌드 통과. 실제 SSE에서 해리 포터 8편, 스파이더맨 선택지 5개, 토비 맥과이어 버전 3편을 확인했다. 후속 “두 번째 작품 줄거리 알려줘”는 [스파이더맨 2](https://www.themoviedb.org/movie/558)를 반환했다. 네 턴의 응답과 이력 일치 및 합성 계정 정리를 확인했다. 결과는 작업본 `target/franchise-20261215/live-result.json`.
- **Decisions / assumptions verified:** 선택지와 표시된 작품 순서는 서버 전용 `chat_messages.franchise_context`에 저장한다. 일반 카탈로그의 5개 참조 경계는 해당 답변을 확인할 때 적용한다. Eclipse 실행본을 재실행하여 8080 준비 및 신규 nullable 컬럼을 확인했고, 3000 채팅 문서와 개봉순 카드 번들을 HTTP로 검증했다.
- **Open issues / blockers:** 범위는 TMDB 영화 컬렉션 및 개봉일 확인이 가능한 개봉작이다. 이야기 시간순, TV 시즌, 컬렉션을 넘나드는 세계관 연결은 이번 범위 밖이다. 화면 조작 없이 서버와 React DOM에서 확인했다.
- **Next single feature:** 새 요청이 있으면 컬렉션 개봉순 결과에 개봉 예정작을 어떻게 표시할지 검토한다.
- **First files to inspect next session:** FranchiseDiscovery.java, FranchiseContext.java, TmdbHttpClient.java, ChatRecommendation.js.

- **Current phase / status:** 2026-12-15 KST. 승인된 카드형 채팅 답변을 적용하고 화면 조작 없이 서버에서 검증했다.
- **Completed in this session:** 단일 일반·개인화·제작사·TMDB 외부 추천에 요약과 순서가 검증된 작품 데이터를 추가했다. 프런트에서 제목·연도·근거를 먼저 배치하고, 줄거리는 한 줄에서 시작해 작품별로 펼칠 수 있다. 실제 주소가 있는 포스터만 표시하고 로드 실패 시 제거한다. 카탈로그 상세 버튼과 TMDB 출처를 연결한다.
- **Files changed:** 백엔드 제품 Java 8개, Java 회귀/서버 스모크 2개, 선택형 DDL과 이 문서. Eclipse 실행본 12파일을 선택 동기화하고 기존 파일 10개를 `target/chat-recommendation-cards-20261215/backups`에 보관했다. 프런트는 ChatRecommendation, ChatPage, ChatPage.css, ChatPage.test.js를 수정했다.
- **Tests run and results:** 양쪽 `python -B scripts/check_chat_streams.py`에서 각각 JUnit 644개·HTTP/SSE 26요청 66검증 통과. 작업본 `36da75bdcbde4682b450d716bdd44e56`, 실행본 `96fb6ff9b3f844c997eef63b45ac1199`. 프런트 Jest 123개와 `npm.cmd run build` 통과. 실행본 8080을 재실행했고, 3000의 채팅 문서와 변경된 번들을 HTTP로 확인했다. 소니 실제 요청에서 〈몬스터 호텔: 뒤바뀐 세계〉의 제목·2022년·Sony Pictures 제작 근거·줄거리·TMDB 포스터가 내려왔고 저장 이력의 카드와 SSE 카드가 일치했다. 검증용 합성 계정 정리 완료. 증거는 `target/chat-recommendation-cards-20261215/live-result.json`.
- **Decisions / assumptions verified:** 카드 데이터는 저장된 본문 및 추천 조건과 분리한 선택형 응답 필드다. 로컬 Hibernate가 nullable `chat_messages.recommendation_display` 컬럼을 추가했다. 스포일러 회피 요청에서 원문 줄거리가 카드에 들어가지 않고, 기록에 카드가 없거나 카탈로그 작품이 삭제되면 본문 표시로 복귀함을 검증했다.
- **Open issues / blockers:** 이전 메시지, 복합 답변, 개인 반응을 함께 표시하는 답변은 기존 텍스트 흐름으로 읽는다. 카드 동작은 Jest DOM에서, 실제 데이터 전송은 서버에서 확인했다. 브라우저 픽셀 비교는 실행하지 않았다.
- **Next single feature:** 새 요청이 있으면 시리즈·프랜차이즈 탐색을 검토한다.
- **First files to inspect next session:** RecommendationDisplay.java, ExternalDiscoveryEnrichment.java, ChatRecommendation.js, ChatPage.test.js.

- **Current phase / status:** 2026-12-15 KST. 범용 제작사명 추천을 구현했고, 소니·디즈니·마블을 실행본의 실제 채팅 SSE에서 검증했다.
- **Completed in this session:** 질문에 명시된 제작사명을 [TMDB 회사 검색](https://developer.themoviedb.org/reference/search-company)으로 확인하고, 확인된 회사 ID로 영화 후보를 검색한 뒤 상세의 제작 크레딧을 재검증한다. 소니처럼 여러 회사가 검색되는 경우 Sony Pictures의 공개 ID 34와 이름을 함께 확인한다. 다른 제작사의 동명 후보를 확정할 수 없으면 공식 회사명을 요청한다. 디즈니·마블의 기존 제작사 경로를 유지했다.
- **Files changed:** 제품 Java 8개(ProductionStudio, RecommendationConstraint, OpenAiClient, TurnBudget, ChatRouter, ExternalDiscoveryEnrichment, TmdbCatalogTool, TmdbHttpClient), 테스트 Java 4개(OpenAiClientTest, ExternalDiscoveryRouterTest, TmdbHttpClientTest, TmdbCatalogToolTest), 이 문서. Eclipse에 13파일을 선택 동기화하고 원본은 `target/named-studio-20261215/backups`, 보강 전 3파일은 `retry-backups`에 보관했다.
- **Tests run and results:** 양쪽 `python -B scripts/check_chat_streams.py`에서 각각 JUnit 644개·HTTP/SSE 26요청과 60검증 통과. 최종 작업본 `b1a9dd896db04deaa7d1e98f6efe9788`, Eclipse `e56c882006354994b2d215b37b241ade`. 첫 실제 검사에서는 소니가 회사명 중복으로 확인 질문을 반환했고 디즈니·마블은 통과했다. 보강 후 실제 검사 3건 모두 통과. 소니는 [몬스터 호텔: 뒤바뀐 세계](https://www.themoviedb.org/movie/585083), 디즈니는 헥스: 마녀왕국·주토피아 2, 마블은 어벤져스: 둠스데이·스파이더맨: 브랜드 뉴 데이를 반환했다. 모든 답변에 제작사와 TMDB 출처가 있었고, SSE 응답과 저장 이력이 일치했다. 두 검사의 합성 계정을 정리했다. 증거는 작업본 `target/named-studio-20261215/live-result.json`과 `live-result-final.json`.
- **Decisions / assumptions verified:** 해시 검증한 Eclipse 실행본을 기존 서버 설정으로 명령줄에서 다시 실행했고 8080에서 준비를 확인했다. 범용 제작사는 회사 검색·후보 탐색·상세 확인에 기존 TMDB 3회 한도를 써 한 턴에 한 작품까지 확인한다. 디즈니·마블은 상세 최대 두 작품을 계속 확인한다.
- **Open issues / blockers:** 공개 회사명과 제한된 별칭으로 탐색한다. 확인한 실제 제작사는 세 곳이며, 프랜차이즈 소속·개봉 및 시청 가능 여부·후속 턴은 이번에 검증하지 않았다. 답변 배치는 제안만 정리했다.
- **Next single feature:** 새 요청이 있으면 작품명·제작 근거를 먼저 보여주고 상세 줄거리를 펼쳐보는 응답 배치를 적용한다.
- **First files to inspect next session:** ExternalDiscoveryEnrichment.java, TmdbMetadata.java, 프런트의 ChatPage와 ChatSourceText.

- **Current phase / status:** 2026-12-15 KST. 제작사 추천 두 사례를 실제 채팅 UI에서 확인했다.
- **Completed in this session:** Eclipse에서 프로젝트를 새로 고침하고 기존 Spring Boot 실행 구성으로 재실행했다. 로컬 `GET /api/health/ready`는 HTTP 200을 반환했다. React 개발 서버를 실행했고, 사용자가 로그인한 뒤 두 질문을 각각 새 대화에서 전송했다.
- **Files changed:** 이 진행 문서. 실행본 진행 문서 원본은 `target/studio-recommendation-20261215/live-verification-backup/AI_PROGRESS.md`에 보관했다.
- **Tests run and results:** 실제 앱 채팅 2건 통과. “디즈니에서 만든 애니메이션 추천해줘”는 [헥스: 마녀왕국](https://www.themoviedb.org/movie/1538497)과 [주토피아 2](https://www.themoviedb.org/movie/1084242)를 반환했다. 두 작품 모두 화면에 Walt Disney Animation Studios 크레딧·애니메이션 장르·TMDB 출처가 표시됐다. “마블에서 만든 영화 추천해줘”는 [어벤져스: 둠스데이](https://www.themoviedb.org/movie/1003596)와 [스파이더맨: 브랜드 뉴 데이](https://www.themoviedb.org/movie/969681)를 반환했다. 두 작품 모두 Marvel Studios 크레딧·TMDB 출처가 표시됐다.
- **Decisions / assumptions verified:** 두 질문을 서로 다른 새 대화에서 실행했다. 제작사 조건 적용과 화면 표시를 확인했다. 개봉 여부·시청 가능 여부와 제공자 호출별 청구는 별도로 확인하지 않았다.
- **Open issues / blockers:** 제작 크레딧 경로의 지원 제작사는 디즈니·마블 스튜디오다. 일반 제작사명 탐색과 프랜차이즈 소속 조회는 미구현이고, 추천 조건을 유지하는 후속 턴은 미검증이다.
- **Next single feature:** 새 요청이 있으면 일반 제작사명 추천 경로를 확장한다.
- **First files to inspect next session:** ProductionStudio.java, OpenAiClient.java, ChatRouter.java, ExternalDiscoveryEnrichment.java, TmdbHttpClient.java.

- **Current phase / status:** 2026-12-15 KST. 사용자 테스트에서 나온 디즈니·마블 제작사 추천을 제작 크레딧 기반으로 보강했다.
- **Completed in this session:** 일반 추천 분류에 제작사 조건을 추가했다. 사용자가 제보한 표현은 이전 분류가 제작사를 주제로 잘못 추출해도 서버가 보정한다. [TMDB 영화 탐색](https://developer.themoviedb.org/reference/discover-movie)과 [TV 탐색](https://developer.themoviedb.org/reference/discover-tv)으로 후보를 가져온 후 상세의 제작사 ID와 요청한 장르·연도·길이를 대조한다. 확인된 후보와 TMDB 출처를 표시하고, 조회 실패나 일치 후보가 없을 때도 제작사 조건을 유지한다.
- **Files changed:** 제품 Java 9개(ProductionStudio, RecommendationConstraint, OpenAiClient, ChatRouter, RecommendationCriteria, ExternalDiscoveryEnrichment, TmdbCatalogTool, TmdbHttpClient, TmdbMetadata), 테스트 Java 4개(ExternalDiscoveryRouterTest, TmdbHttpClientTest, OpenAiClientTest, EvidenceResponsibilityContract), 이 문서. Eclipse에 14파일을 선택 동기화하고 13개의 기존 파일을 `target/studio-recommendation-20261215/backups`에 보관했다.
- **Tests run and results:** 양쪽에서 `python -B scripts/check_chat_streams.py` 통과. 각각 JUnit 640개, HTTP/SSE 26요청·60검증, 실제 외부 호출 0회. 작업본 실행 `c87f4e483f80423dace374cb1cadb125`, Eclipse 실행 `2242dee0d20c45b694271bd05bec91f3`. 새 조건 타입에 맞춰 기존 오프라인 계약과 스키마 검사를 갱신했다. 샌드박스에서 막힌 로컬 연결은 루프백 연결 허용 후 재검증했다.
- **Decisions / assumptions verified:** 지원 제작사는 디즈니 제작 레이블과 마블 스튜디오다. 제작사 조회는 기존 요청 한도 안에서 탐색 1회와 상세 최대 2회를 사용한다. 매체를 지정하지 않으면 영화부터 확인한다. 두 실제 질문을 모의 분류·자료로 재현해 제목만 일치하는 작품, 제작사는 일치하지만 장르가 다른 작품, TMDB 타임아웃을 검증했다.
- **Open issues / blockers:** 실제 OpenAI·TMDB 응답과 사용자 화면은 확인하지 않았다. 실행 중인 백엔드 적용에는 Eclipse F5 후 백엔드 재실행이 필요하다.
- **Next single feature:** 새 요청이 있으면 실제 앱에서 두 제작사 질문과 후속 조건 유지 동작을 확인한다.
- **First files to inspect next session:** ChatRouter.java, ProductionStudio.java, ExternalDiscoveryEnrichment.java, ExternalDiscoveryRouterTest.java.

- **Current phase / status:** 2026-12-15 KST. ‘찜 목록 보기 + 추천 조건 초기화’ 복합 요청의 분류 형식을 수정하고 초기화와 후속 추천을 실제 GPT‑6 Luna로 확인했다.
- **Completed in this session:** 응답 표시 옵션을 분류 JSON의 요청 조합 안으로 옮겼다. 비교 및 두 작업의 복합 요청에서는 스키마가 `presentation: null`만 허용한다. 단일 요청은 기존 개수·말투·스포일러 옵션을 지원한다. 초기화 뒤 빈 조건 상태가 있으면 분류기에 매체 조건도 비어 있음을 알리고, 이전 턴의 매체를 다시 적용하지 않도록 했다.
- **Files changed:** 제품 Java 2파일(ClassifierPlan, OpenAiClient), 기존 테스트 3파일, 진행 문서 1파일. Eclipse에 선택 동기화하고 6원본을 `target/chat-compound-presentation-20261215/backups`에 보관했다. 공개 API·DB 스키마 변경은 없다. 기존 분류 자료 형식을 계속 읽되 두 위치에 동시에 들어간 옵션은 거절한다.
- **Tests run and results:** 수정 전 기존 634통과·새 3실패. 첫 수정 후 스키마 필드 수 기대값 1건을 갱신했다. 최종 양쪽 `python -B scripts/check_chat_streams.py`에서 JUnit 638개와 HTTP/SSE 60검증 통과. 작업본 `4c44f33a062449cb8268ae64bec45baa`, 실행본 `89023dcd6f1743fb885f63f1683362f5`. 오프라인 F06 양쪽 40사례·60턴·Promptfoo 80건 통과. 작업본 `c6c59e49eb1a434da41d5cf607d3af75`, 실행본 `93fb896a44384692a31d085452990f91`.
- **Decisions / assumptions verified:** 동일 합성 찜+초기화 질문은 실제 모델에서 찜/추천을 반환하고 빈 조건을 저장했다. 첫 후속 질문은 초기화 전 ‘영화’를 재사용하려 해 서버가 미저장으로 거절했다. 보강 후 같은 실제 초기화 결과를 복원한 방에서 후속만 검증했고 `CONTINUE/ANY`, 빈 조건, 한 편 옵션으로 ID 2를 추천했다. 비공개 목록은 모델 이력과 공개 슬롯에서 제외됐다. 실제 호출 5회, 입력 28,717·출력 927토큰, [표준 공개 단가](https://developers.openai.com/api/docs/pricing?latest-pricing-expanded=true&site_locale=en) 미캐시 추정 $0.0033352. 실청구 UNKNOWN. 증거는 `target/chat-compound-presentation-20261215/verification-result.json`에 저장했다.
- **Open issues / blockers:** 실제 검증은 해당 합성 사례에 한정한다. 다른 복합 유형에서 확인한 중복 ID 비교의 부정확한 재질문과 일반 설명의 이전 추천 언급은 별도다. 동기화 후 적용하려면 Eclipse에서 F5로 갱신한 뒤 백엔드를 재실행해야 한다.
- **Next single feature:** 같은 카탈로그 ID로 비교를 요청했을 때 제목 범위 대신 다른 비교 대상을 요청하도록 분류를 보강한다.
- **First files to inspect next session:** AGENTS.md, docs/AI_PROGRESS.md, OpenAiClient.java, ClassifierPlan.java, ChatRouter.java, target/chat-compound-live-20261215/verification-result.json.

- **Current phase / status:** 2026-12-15 KST. GPT‑6 Luna의 다른 복합 요청 3유형을 실제 검증했다. 실행한 분류 7건이 모두 완료됐고 동작 검사는 5턴 통과, 2턴 실패, 의존 후속 1턴 미실행이었다.
- **Completed in this session:** 같은 ID 두 번 비교는 중복 ID 대신 제목 범위를 물었고 해당 턴에 조건 상태가 저장되지 않았다. 서로 다른 ID 1·3 비교로 바로잡은 뒤 “그중”에서 90분 이하 SF 조건으로 ID 1(82분)을 추천했다. 찜+일반 설명 뒤 비공개 목록의 첫 작품을 물으면 제목이나 ID를 요청했고, 이후 90분 이하 SF 추천도 통과했다. 설명에 이전 추천을 불필요하게 언급한 문단이 포함됐다.
- **Files changed:** 제품 변경 없이 AI_PROGRESS.md를 갱신했다. 검증기, 모의 실행, 실제 응답과 판정은 작업본 `target/chat-compound-live-20261215`에 보관했다. Eclipse에는 진행 기록 1파일을 동기화하며 실행 중인 JVM에 반영할 변경은 없다.
- **Tests run and results:** 작업본의 기존 634개 Java 회귀와 HTTP/SSE 통과 run `275cdfd893504d6db211c70f29f6af5d`의 입력 해시를 재검증했다. 새 검증기 모의 8턴과 실제 모드 7턴 결과를 수집했다. 첫 모의 실행에서 합성 계정의 분당 6회 한도에 걸려 시나리오별 합성 계정으로 분리했다. 실제 분류 7건의 최대 출력은 130토큰, 추론은 모두 0토큰이었다. 재현 입력과 판정 해시는 `target/chat-compound-live-20261215/verification-result.json` 참고.
- **Decisions / assumptions verified:** 찜+조건 초기화에서 모델은 LIST_BOOKMARK+RECOMMEND RESET을 끝까지 생성했으나 복합 계획에 단일 요청 전용 presentation을 붙였다. 서버는 AI_INVALID_RESPONSE로 거절했고 메시지 쌍은 저장되지 않았다. 실제 JSON 재생으로 동일 실패와 presentation만 null로 바꾼 대조본의 파싱을 확인했다. 실제 제공자 10회, 입력 57,654·출력 1,628토큰, [공개 단가](https://developers.openai.com/api/docs/pricing?latest-pricing-expanded=true&site_locale=en) 미캐시 추정 $0.0065794. 실청구 UNKNOWN.
- **Open issues / blockers:** 찜+초기화 후속 턴은 선행 실패로 미실행이다. 같은 ID 중복 비교의 엉뚱한 제목 질문, 찜+설명의 이전 추천 언급도 확인했다. 실제 사용자·운영 DB는 사용하지 않았다. 표본은 유형별로 한 대화다.
- **Next single feature:** 실제 응답을 회귀 사례로 삼아 찜 목록+RESET 분류에서 허용되지 않은 presentation 생성 문제를 보강한다.
- **First files to inspect next session:** AGENTS.md, docs/AI_PROGRESS.md, OpenAiClient.java, ClassifierPlan.java, ChatPlan.java, target/chat-compound-live-20261215/presentation-replay.json.

- **Current phase / status:** 2026-12-15 KST. GPT‑6 Luna 동명 작품 상세+추천 복합의 분류 토큰 소진을 분석하고 수정했다. 기존 합성 대화로 실제 재질문·후보 선택·조건 유지까지 확인했다.
- **Completed in this session:** 기본 설정으로 분류하면 Luna가 medium 추론을 사용하며 내부 추론과 분류 JSON이 같은 출력 상한을 쓴다. 이전 실패는 544토큰의 미완료 응답과 가시 JSON 없음이었다. 당시 추론량은 기록되지 않았다. 저장된 이전 추천 문맥과 같은 복합 질문을 복원해 수정 전 설정으로 1회 대조했고 이번에는 370토큰 중 추론 241토큰을 사용한 완료 응답을 받았다.
- **Files changed:** OpenAiClient에서 정확한 모델 이름 `gpt-6-luna`의 분류 요청에만 `reasoning.effort=none`을 지정했다. 기존 OpenAiClientTest에 SDK 전송과 출력 상한을 확인하는 검사를 추가했다. 진행 기록 포함 3파일을 Eclipse에 선택 동기화한다. 기존 3원본은 실행본 `target/chat-classifier-budget-20261215/backups`에 보관한다.
- **Tests run and results:** 수정 전 Java 실행 `05407936835b472ab1726019df0e807d`에서 기존 633개 통과·새 검사 1개 실패. 이후 `python -B scripts/check_chat_streams.py` 양쪽 Java 17 컴파일, JUnit 634개 및 HTTP/SSE 26요청 60검증 통과. 작업본 run `275cdfd893504d6db211c70f29f6af5d`, Eclipse run `3328039cf1b84037a67f40c593272490`. 모의 수정 전 1턴·수정 후 3턴을 통과한 후 각각 실제 검사했다.
- **Decisions / assumptions verified:** 수정 전·후 대조 요청은 JSON 키 순서를 정규화하고 추론 설정을 제외했을 때 같은 본문이다. 양쪽 분류 상한은 544토큰이다. 수정 후 복합 분류는 출력 128·추론 0토큰으로 완료했다. 동명 후보 ID 4·5의 재질문, 두 번째 ID 5 상세, 기존 영화·90분 이하·SF 조건과 다른 작품 ID 2(89분) 추천을 실제로 확인했다. 실제 요청 5건, 입력 32,383·출력 861토큰으로 [공개 단가](https://developers.openai.com/api/docs/pricing?latest-pricing-expanded=true&site_locale=en) 기준 미캐시 추정 $0.0036688. 실청구 UNKNOWN. 서버 시간/토큰 상한·엄격한 스키마 및 추천 생성 설정 유지, 재시도·count API·운영 DB 접근 0.
- **Open issues / blockers:** 한 합성 대화에 대한 실제 검증이다. 수정 전 설정도 대조 1회에서는 완료됐으므로 이전 실패 빈도는 알 수 없다. 실제 사용자 평가와 과거 전송 장애는 별도로 남아 있다. 세부 증거는 `target/chat-classifier-budget-20261215/verification-result.json`에 기록한다. Eclipse F5 후 백엔드를 중지·재실행해야 적용된다.
- **Next single feature:** 별도 요청이 있으면 실제 사용자 평가에서 다른 복합 요청의 분류 완결성과 재질문을 확인한다.
- **First files to inspect next session:** AGENTS.md, docs/AI_PROGRESS.md, OpenAiClient.java, TurnBudget.java, OpenAiClientTest.java, target/chat-classifier-budget-20261215/verification-result.json.

- **Current phase / status:** 2026-12-15 KST. GPT‑6 Luna 실제 다중 턴 검증은 부분 통과다. 단독 작품 재질문과 짧은 조건 유지 대화는 통과했고, 동명 작품이 들어간 복합 요청은 분류 단계에서 실패했다.
- **Completed in this session:** 현재 C02-K 제품의 OpenAiClient, ChatRouter, ConversationService와 저장 이력을 임시 H2의 합성 작품 5개로 검증했다. 90분 이하 SF 초기 추천은 82분 작품과 장르·시간 조건을 저장했다. 바로 다음 동명 작품 상세+추천은 공급자가 분류 출력 544토큰(제품 분류 상한)에 도달한 상태로 incomplete를 반환했다. 해당 경로의 동명 재질문, 후보 선택, 후속 조건 유지는 실제 모델에서 확인하지 못했다.
- **Files changed:** 제품 코드 변경 없이 AI_PROGRESS.md를 갱신했다. 이번 검증기, 소스와 클래스 핀, 모의 결과와 실제 요청/응답 기록은 작업본 `target/chat-live-multiturn-20261215`에 보관했다. Eclipse에는 진행 문서만 동기화하며 실행 중인 JVM에 반영할 변경은 없다.
- **Tests run and results:** 기존 제품 통과 run `10cd25622a364678840c107cdfbb3d5f`의 현재 소스 해시를 확인하고 Java 검증기를 컴파일했다. `run.py simulation-final` 원래 6턴과 독립 검증 4턴 전체 통과. 각 `run.py provider` 결과는 통과 5턴, 실패 1턴, 복합 후속 2턴 미실행이다. 독립 질문에서는 작품을 재질문한 뒤 명시 ID 2의 줄거리를 조회했고, “장르와 시간 조건은 그대로” 후속 요청은 CONTINUE로 분류돼 85분 이하 SF와 82분 작품을 유지했다.
- **Decisions / assumptions verified:** 첫 복합 실패를 재전송하지 않고, 기존 10회 한도 안에서 미실행 독립 재질문과 짧은 조건 유지 대화를 검증했다. 실제 Responses 생성 9회, 미완료 1회, 토큰 사전 계산·재시도·외부 도구·운영 DB 접근 각각 0. 확인된 입력 48,988·출력 2,003토큰의 [공개 Standard 단가](https://developers.openai.com/api/docs/pricing?latest-pricing-expanded=true&site_locale=en) 미캐시 추정 비용은 $0.0059003이다. 실청구는 UNKNOWN이다. 요청 및 검증 증거는 `target/chat-live-multiturn-20261215/verification-result.json`에서 확인한다.
- **Open issues / blockers:** 복합 조건 유지의 실제 모델 결과는 미검증이며 한 번 관찰한 incomplete의 빈도는 알 수 없다. 이번 실험의 의미 평가는 지정한 합성 사례에 한정한다. 기존 전송 장애 원인, 전체 의미·스타일·스포일러 사용자 평가와 청구 기록은 기존 상태를 유지한다.
- **Next single feature:** 동명 상세+추천의 분류 응답이 544토큰 상한에 도달하는 경로를 오프라인에서 진단한다.
- **First files to inspect next session:** AGENTS.md, docs/AI_PROGRESS.md, OpenAiClient.java, TurnBudget.java, ClassifierPlan.java, target/chat-live-multiturn-20261215/verification-result.json과 provider/request-03-response.json.

- **Current phase / status:** 2026-12-15 KST. C02-K 미완료 복합 요청 뒤 기존 추천 조건이 사라지는 현상을 재현하고 수정했다.
- **Completed in this session:** 작품 번호 미확정, 외부 상세 조합 제한, 근거를 확인할 수 없는 이유 요청, 추천 조건 재질문, 상세 조회의 동명·미등록, 같은 작품 비교로 복합 요청이 중단될 때 최신 추천 조건과 이미 적용된 초기화를 기존 v4로 이어 간다. 중단된 추천의 NEW·RESET은 적용하지 않는다.
- **Files changed:** ChatRouter와 기존 테스트 3파일, 진행 기록과 백로그 문서 3파일. Eclipse 실행본 7파일을 SHA 확인 뒤 선택 동기화하고 기존 7원본을 실행본 `target/chat-c02k-20261215/backups`에 보관했다. 무관한 Java 393개와 pom의 해시 일치를 확인했다.
- **Tests run and results:** 양쪽 `python -B scripts/check_chat_streams.py` Java 17 컴파일 및 JUnit 633개, HTTP/SSE 26요청 60검증 통과. 제품 run은 작업본 `10cd25622a364678840c107cdfbb3d5f`, 실행본 `085b4a7cad974533a59a64dcfcdf3ac2`. 양쪽 `python -B scripts/check_chat_comparison.py --run-offline --product-check <각 제품 run>` 40사례 60턴과 Promptfoo 80건 통과. 비교 run은 작업본 `92d86a3efe6b4350aa300fc71571e7bf`, 실행본 `a85aa31d01d8407e861cb6b3db1bde6d`. 실행본 비교는 작업본 기존 Promptfoo를 `--tool-root`로 사용했다.
- **Decisions / assumptions verified:** 수정 전 `ae864365eba04951af6a16a7b5f613dd`는 기존 625개 통과와 재현 2개 실패. 최초 조건 턴을 밀어낸 동명 재질문 6회 뒤 조건 사용 실패와 빈 초기화 값 누락을 확인했다. 첫 수정 검사의 기존 범위 기대값 1건을 갱신하고 원 로그를 보관했다. 최종 검사에서 후보 5개 순서, 확정되지 않은 새 조건·초기화, 조회와 추가 생성 상한, 비공개 목록 미조회, 소유권, 취소 시 미저장을 검증했다. `target/chat-c02k-20261215/verification-result.json`에 증거와 해시를 기록했다.
- **Open issues / blockers:** 실제 모델의 의미·스타일·스포일러 평가는 PENDING_USER, 이전 전송 장애 원인은 UNCONFIRMED다. 복합 답변의 작품별 추천 이유 연결은 별도다. 제품 검증에 실제 제공자·운영 DB를 사용한 건수는 0이다. Eclipse에서 F5 후 백엔드를 중지·재실행해야 실행 중인 앱에 적용된다.
- **Next single feature:** 사용자 의미 평가 재개 시 대표 다중 턴 시나리오에서 조건 유지와 재질문을 확인한다.
- **First files to inspect next session:** AGENTS.md, docs/AI_PROGRESS.md, docs/AI_CHAT_QUALITY_BACKLOG_2026-12-11.md, docs/AI_CHAT_F06_2026-12-11.md, ChatRouter.java, GroundedConversationTest.java.

- **Current phase / status:** 2026-12-14 KST. C02-J 완료된 공개 상세+추천 복합 응답의 새 조건 상태 저장 하나를 완료했다. 실제 사용자 의미 평가는 PENDING_USER다.
- **Completed in this session:** 공개 상세+RECOMMEND/PERSONALIZED를 합칠 때 검증된 새 조건/빈 RESET이 빠지던 문제를 재현·수정했다. 새 서버 내부 v5는 전체 질문·조건만 저장하고 공개 순서를 독립 유지한다. v4 전달과 달리 실제 조건 경계를 세워 예전 조건/취향 출처의 부활을 막고, 상세 조회는 허용하되 추천 근거/개인 점수를 부여하지 않는다. 비공개 복합은 기존 v3·전체 본문 가림/무참조를 유지한다.
- **Files changed:** 제품 Java4(ChatRouter/ChatHistoryStore/RecommendationProvenance/ChatMessage)·기존 테스트4·문서4. Eclipse12파일 선택 동기화·기존11원본 target/chat-c02j-20261214/backups·양쪽 SHA/manifest·무관한 Java389개/pom 보존. HTTP API/JSON·DB 스키마·프롬프트/SDK·React/설정 불변. 기존 v1~4 읽기 유지·기존 이력 재작성 없음.
- **Tests run and results:** 양쪽 python -B scripts/check_chat_streams.py PASS: 제품139/테스트258소스 Java17 컴파일·JUnit625(기존617+새8)/실패0/skip0·HTTP/SSE26요청60 assertion. F06 --run-offline --product-check <각 run>(Eclipse 기존 --tool-root 추가):40사례60턴/HTTP201/Promptfoo80건 양쪽 PASS. 수정 전619중기존617 PASS/새2 FAIL 재현. 첫 수정 후625중623 PASS/2 FAIL은 새 테스트의 timeout 대역 교체와 기존 unknown-version 기대값을 보완/로그 보존했다. 새8검사·기존2범위 갱신. 명령/run은 [C02-J 기록](AI_CHAT_C02J_2026-12-14.md), 무결성은 target/chat-c02j-20261214/verification-result.json 참조.
- **Decisions / assumptions verified:** 실제 H2의 빈 선택 RESET/후속 실제 ID 추천·옛 조건 차단, 개인화 SF/공개 합집합 순서·조건 경계/옛90분 출처 차단·이유 권한 미부여/현재 상세·ONLY_LAST, 상태 버전/상한/손상·원 질문 결합, timeout/저장 직전 취소/생성 중 상세 변경의 원자적 미저장·소유권/방 격리를 검증했다. 실제 OpenAI/count/TMDB·운영 DB·새 과금/예약0, 기존 승인/핀/잠금/보류·청구 UNKNOWN 보존.
- **Open issues / blockers:** 실제 모델 분류/의미/스타일/스포일러 미평가·전송 장애 원인 UNCONFIRMED. 미완료 복합/이유 포함 등 남은 경로·장기 기억은 별도다. 복합 공개 슬롯은 추천 근거가 아니므로 복합 답변의 추천 이유 재연결은 이번에도 제공하지 않는다. 앱/IDE 재시작·배포 없음. Eclipse F5 후 백엔드 중지·재실행 필요(IDE 재시작 불필요).
- **Next single feature:** 새 요청에서 미완료 복합의 선행 차단 응답 뒤 조건 소실 필요성 하나를 재현하거나 사용자 의미 평가를 재개한다. C01/C03·장기 기억·공개 배포를 자동 시작하지 않는다.
- **First files to inspect next session:** AGENTS.md, docs/AI_PROGRESS.md, docs/AI_CHAT_QUALITY_BACKLOG_2026-12-11.md, docs/AI_REMAINING_2026-12-11.md, docs/AI_CHAT_C02J_2026-12-14.md, ChatRouter.java, ChatHistoryStore.java, RecommendationProvenance.java, CatalogRecommendations.java.

- **Current phase / status:** 2026-12-14 KST. C02-I 완료된 조회·설명 복합 응답 뒤 추천 조건 유지 하나를 완료했다. 실제 사용자 의미 평가는 PENDING_USER다.
- **Completed in this session:** 상세/목록+설명·비교 복합의 조건 미전달과6회 뒤 소실을 재현했다. 기존 상태가 없고 모든 경로가 DETAIL/EXPLAIN/LIST_LIKE/LIST_DISLIKE/LIST_BOOKMARK인 완료 응답에 최신 조건/빈 RESET을 기존 v4로 연결한다. 공개 ID 순서/문구/usage를 유지하고 비공개 목록 포함 시 본문 전체 가림/무참조·조건만 보존한다. 추천/개인화/이유 포함 조합과 미완료 선행 차단은 제외한다.
- **Files changed:** 제품 Java1(ChatRouter)·기존 테스트2·문서4. Eclipse7파일 선택 동기화·기존6원본 target/chat-c02i-20261214/backups·양쪽 SHA/manifest·무관한 Java394개/pom 보존. 공개 API/JSON·DB/저장 버전·읽기 규칙·프롬프트/SDK·React/설정 불변.
- **Tests run and results:** 양쪽 python -B scripts/check_chat_streams.py PASS: 제품139/테스트258소스 Java17 컴파일·JUnit617(기존611+새6)/실패0/skip0·HTTP/SSE26요청60 assertion. F06 --run-offline --product-check <각 run>(Eclipse 기존 --tool-root 추가):40사례60턴/HTTP201/Promptfoo80건 양쪽 PASS. 수정 전613중기존611 PASS/새2 FAIL로 재현. 첫 수정 후617중616 PASS/새1 FAIL은 빈 방용 explain 대역 누락을 보완/로그 보존했다. 기존 범위 검사2개를 갱신했다. 상세 run·명령은 [C02-I 기록](AI_CHAT_C02I_2026-12-14.md), SHA는 target/chat-c02i-20261214/verification-result.json 참조.
- **Decisions / assumptions verified:** 공개/비공개 최신·빈 조건/전체 질문·ID/usage, H2의6회 비교/공개 순서/조회2회·원 턴 탈락/7번째429·원문/반응 불변, 실제 찜+설명 본문 가림/빈 RESET·실제 ID 추천, 새90분/ONLY_LAST, timeout/취소·생성 중 상세 변경의 최종 재검증/미저장·소유권/방 격리, 추천 포함 RESET의 전달 제외를 검증했다. 기존 호출·문맥/조건/참조·시간/토큰 상한 유지. 실제 OpenAI/count/TMDB·운영 DB·새 과금/예약0, 기존 승인/핀/잠금/보류·청구 UNKNOWN 보존.
- **Open issues / blockers:** 실제 모델 분류/의미/스타일/스포일러 미평가·전송 장애 원인 UNCONFIRMED. 추천/개인화/이유 포함·미완료 복합 등 다른 경로/장기 기억은 별도다. 기존 C02-H의 참조 읽기 지원을 재사용하며 새 인코딩/읽기 규칙·운영 DB 변환/기존 이력 재작성은 없다. 앱/IDE 재시작·배포는 하지 않았다. Eclipse F5 후 백엔드 중지·재실행 필요(IDE 재시작 불필요).
- **Next single feature:** 새 요청에서 추천 포함/미완료 복합 등 남은 경로의 조건 소실 필요성 하나를 재현하거나 사용자 의미 평가를 재개한다. C01/C03·장기 기억·공개 배포를 자동 시작하지 않는다.
- **First files to inspect next session:** AGENTS.md, docs/AI_PROGRESS.md, docs/AI_CHAT_QUALITY_BACKLOG_2026-12-11.md, docs/AI_REMAINING_2026-12-11.md, docs/AI_CHAT_C02I_2026-12-14.md, ChatRouter.java, ChatHistoryStore.java, RecommendationProvenance.java, CatalogRecommendations.java.

- **Current phase / status:** 2026-12-14 KST. C02-H 카탈로그 동명 후보 선택 중 추천 조건 유지 하나를 완료했다. 실제 사용자 의미 평가는 PENDING_USER다.
- **Completed in this session:** 동명 목록의 복수 ID/조건 동반 거부와6회 조회 뒤 조건 소실을 재현했다. 최종 검증된 단일 DETAIL의 실제 공개 ID 목록과 최신 조건/빈 RESET을 기존 v4로 보존한다. 양수/중복 없는 공개 ID는 기존 한도5개까지 허용하며 후보 순서/문구·조회6/표시5·추천 근거3 한도는 유지한다. 후보를 개인 근거로 취급하지 않고 선택은 현재 레코드를 조회한다.
- **Files changed:** 제품 Java3(ChatRouter/RecommendationProvenance/AiMessage)·기존 테스트3·문서4. Eclipse10파일 선택 동기화·기존9원본 target/chat-c02h-20261214/backups·양쪽 SHA/manifest·무관한 Java391개/pom 보존. 공개 API/JSON·DB/저장 버전·프롬프트/SDK·React/설정 불변.
- **Tests run and results:** 양쪽 python -B scripts/check_chat_streams.py PASS: 제품139/테스트258소스 Java17 컴파일·JUnit611(기존605+새6)/실패0/skip0·HTTP/SSE26요청60 assertion. F06 --run-offline --product-check <각 run>(Eclipse 기존 --tool-root 추가):40사례60턴/HTTP201/Promptfoo80건 양쪽 PASS. 수정 전607중기존605 PASS/새2 FAIL로 재현. 기존 경계 검사3개를 복수 허용/6개 거부·동명 조건 보존으로 갱신했다. 상세 run·명령은 [C02-H 기록](AI_CHAT_C02H_2026-12-14.md), SHA는 target/chat-c02h-20261214/verification-result.json 참조.
- **Decisions / assumptions verified:** 2/5 ID 순서/빈·기존 조건의 저장/복원/JSON 비노출·근거 선택 거부, 구형 추천3/6개·중복/음수/손상/역할 거부, H2의6회 동명 조회·공개5/미공개6번째/조회1회·7번째429·원문/반응 불변, 최신 빈 RESET/그룹 이유 차단·다섯 번째 실제 선택·과거 조건 거부, 새90분/ONLY_LAST 실제 ID 추천, 취소·소유권/방 격리·삭제 무대체/현재 조회, SDK5슬롯/조건 분리 검증. 기존 호출·문맥/조건·시간/토큰 상한 유지. 실제 OpenAI/count/TMDB·운영 DB·새 과금/예약0, 기존 승인/핀/잠금/보류·청구 UNKNOWN 보존.
- **Open issues / blockers:** 실제 모델 분류/의미/스타일/스포일러 미평가·전송 장애 원인 UNCONFIRMED. 복합 등 다른 경로·장기 기억은 별도다. 복수 카탈로그 ID 동반 v4 기록의 구버전 복귀에는 이번 참조 읽기 규칙 유지 필요. 운영 DB 변환/기존 이력 재작성 없음. 앱/IDE 재시작·배포는 하지 않았다. Eclipse F5 후 백엔드 중지·재실행 필요(IDE 재시작 불필요).
- **Next single feature:** 새 요청에서 복합 등 남은 경로의 조건 소실 필요성 하나를 재현하거나 사용자 의미 평가를 재개한다. C01/C03·장기 기억·공개 배포를 자동 시작하지 않는다.
- **First files to inspect next session:** AGENTS.md, docs/AI_PROGRESS.md, docs/AI_CHAT_QUALITY_BACKLOG_2026-12-11.md, docs/AI_REMAINING_2026-12-11.md, docs/AI_CHAT_C02H_2026-12-14.md, ChatRouter.java, ChatHistoryStore.java, RecommendationProvenance.java, ChatMessage.java.

- **Current phase / status:** 2026-12-14 KST(12월13일 시작). C02-G 외부 제목 후보·후속 상세 뒤 추천 조건 유지 하나를 완료했다. 실제 사용자 의미 평가는 PENDING_USER다.
- **Completed in this session:** 확인 후보의 초기 제목 조회 조건 소실과 v4/외부 참조 동시 복원 거부를 재현했다. ChatRouter/AiMessage가 기존 v4 전달과 검증 외부 참조1~2개를 함께 보존한다. 후속 상세의 v3 경계를 그대로 전달한 상태와 구분해 새 취향 출처를 가리지 않는다. 최신 빈 RESET·후보 순서/문장·기존 상태를 유지하며 내부 ID/개인 반응·추천 근거를 만들지 않는다.
- **Files changed:** 제품 Java2(ChatRouter/AiMessage)·기존 테스트4·문서4. Eclipse10파일 선택 동기화·기존9원본/새 보고서 첫 동기화본1 보관(target/chat-c02g-20261213/backups)·양쪽 SHA/manifest·무관한 Java391개/pom 보존. 공개 API/JSON·DB/저장 버전·프롬프트/SDK·React/설정 불변.
- **Tests run and results:** 양쪽 python -B scripts/check_chat_streams.py PASS: 제품139/테스트258소스 Java17 컴파일·JUnit605(기존597+새8)/실패0/skip0·HTTP/SSE26요청60 assertion. F06 --run-offline --product-check <각 run>(Eclipse 기존 --tool-root 추가):40사례60턴/HTTP201/Promptfoo80건 양쪽 PASS. 수정 전599중기존597 PASS/새2 FAIL로 재현. 기존 확인 후보의 무상태 기대1개를 최신 빈 RESET 전달로 갱신했다. 상세 run·명령은 [C02-G 기록](AI_CHAT_C02G_2026-12-13.md), SHA는 target/chat-c02g-20261213/verification-result.json 참조.
- **Decisions / assumptions verified:** v4/외부1~2참조의 저장/복원·JSON 비노출, 혼합 ID/역할/개인 근거/중복/상한 거부, H2의6회 제목 조회/조회1회·원 턴 탈락/7번째429, 동명2후보 정정/최신 RESET·카탈로그/추천 이유 권한 거부, 제목→상세 뒤 새90분 취향 출처·NEW/RESET 경계, 취소/소유권/방 격리·기존 상태/usage/호출·SDK 슬롯/조건 분리 검증. 기존 호출·문맥·조건·시간/토큰 상한 유지. 실제 OpenAI/count/TMDB·운영 DB·새 과금/예약0, 기존 승인/핀/잠금/보류·청구 UNKNOWN 보존.
- **Open issues / blockers:** 실제 모델 분류/의미/스타일/스포일러 미평가·전송 장애 원인 UNCONFIRMED. 복합/카탈로그 동명 후보 등 다른 경로·장기 기억은 별도다. 외부 참조 동반 v4 기록의 구버전 복귀에는 이번 문맥 읽기 규칙 유지 필요. 운영 DB 변환/기존 이력 재작성 없음. 앱/IDE 재시작·배포는 하지 않았다. Eclipse F5 후 백엔드 중지·재실행 필요(IDE 재시작 불필요).
- **Next single feature:** 새 요청에서 복합/카탈로그 동명 후보 등 남은 경로의 조건 소실 필요성 하나를 재현하거나 사용자 의미 평가를 재개한다. C01/C03·장기 기억·공개 배포를 자동 시작하지 않는다.
- **First files to inspect next session:** AGENTS.md, docs/AI_PROGRESS.md, docs/AI_CHAT_QUALITY_BACKLOG_2026-12-11.md, docs/AI_REMAINING_2026-12-11.md, docs/AI_CHAT_C02G_2026-12-13.md, ChatRouter.java, CatalogDetails.java, ChatHistoryStore.java, RecommendationProvenance.java.

- **Current phase / status:** 2026-12-13 KST. C02-F 단일 상세 복구 응답 뒤 추천 조건 유지 하나를 완료했다. 실제 사용자 의미 평가는 PENDING_USER다.
- **Completed in this session:** 직접/과거 참조 상세 실패와 외부 제목 조회의 결과 없는 조기 반환이 조건을 전달하지 않는 경계를 재현했다. 미검증·ID/외부 참조/기존 상태 없는 단일 복구 응답에 최신 조건/빈 RESET만 기존 v4로 연결한다. 복구 문구/호출 수와 확인된 외부 후보·복합 경계를 유지하며 자동 추천/재시도·작품 참조를 만들지 않는다.
- **Files changed:** 제품 Java1(ChatRouter)·기존 테스트3·문서4. Eclipse8파일 선택 동기화·기존7원본 target/chat-c02f-20261213/backups·양쪽 SHA/manifest·무관한 Java393개/pom 보존. 공개 API/JSON·DB/저장 버전·프롬프트/SDK·React/설정 불변.
- **Tests run and results:** 양쪽 python -B scripts/check_chat_streams.py PASS: 제품139/테스트258소스 Java17 컴파일·JUnit597(기존589+새8)/실패0/skip0·HTTP/SSE26요청60 assertion. F06 --run-offline --product-check <각 run>(Eclipse 기존 --tool-root 추가):40사례60턴/HTTP201/Promptfoo80건 양쪽 PASS. 수정 전591중기존589 PASS/새2 FAIL로 재현. 기존 상세 범위 검사1개에서 0건 응답의 조건 기대값만 갱신했다. 상세 run·명령은 [C02-F 기록](AI_CHAT_C02F_2026-12-13.md), SHA는 target/chat-c02f-20261213/verification-result.json 참조.
- **Decisions / assumptions verified:** 직접/과거 참조의 최신/빈 조건·문구/usage/무참조, H2의6회 실패/조회1회·7번째429·원문/반응 불변, 빈 RESET/명시적 실제 ID 추천·새90분 출처/ONLY_LAST 거부, 저장 직전 취소·소유권/방 격리, 가짜 TMDB의 DISABLED/NOT_FOUND/보고된 TIMEOUT·확인 후보/최신 RESET·취소/빈 방을 검증했다. 기존 호출·문맥·조건·시간/토큰 상한 유지. 실제 OpenAI/count/TMDB·운영 DB·새 과금/예약0, 기존 승인/핀/잠금/보류·청구 UNKNOWN 보존.
- **Open issues / blockers:** 실제 모델 분류/의미/스타일/스포일러 미평가·전송 장애 원인 UNCONFIRMED. 확인된 외부 제목 후보/복합·다른 경로·장기 기억은 별도다. 기존 C02-E의 ID 동반 v4 기록 구버전 복귀에는 해당 참조 읽기 규칙 유지 필요. 앱/IDE 재시작·배포는 하지 않았다. Eclipse F5 후 백엔드 중지·재실행 필요(IDE 재시작 불필요).
- **Next single feature:** 새 요청에서 확인된 외부 제목 후보/복합 등 남은 경로의 조건 소실 필요성 하나를 재현하거나 사용자 의미 평가를 재개한다. C01/C03·장기 기억·공개 배포를 자동 시작하지 않는다.
- **First files to inspect next session:** AGENTS.md, docs/AI_PROGRESS.md, docs/AI_CHAT_QUALITY_BACKLOG_2026-12-11.md, docs/AI_REMAINING_2026-12-11.md, docs/AI_CHAT_C02F_2026-12-13.md, ChatRouter.java, ExternalDiscoveryEnrichment.java, ChatHistoryStore.java.

- **Current phase / status:** 2026-12-13 KST. C02-E 단일 카탈로그 상세 뒤 조건·공개 작품 참조 유지 하나를 완료했다. 실제 사용자 의미 평가는 PENDING_USER다.
- **Completed in this session:** DETAIL6회 뒤 조건 소실과 전달 기록/ID 동반 거부를 재현했다. 기존 v4의 빈 근거 목록을 유지하며 별도 공개 참조에 현재 조회한 양수 ID 하나를 동반하도록 공통 검증/저장/복원 경계를 보강했다. 상세 참조는 현재 레코드를 조회하고 그 상세의 추천 이유 요청은 생성 없이 안내하며 원 추천 답변의 근거는 유지한다.
- **Files changed:** 제품 Java5(ChatRouter/RecommendationProvenance/ChatMessage/ChatResponse/AiMessage)·기존 테스트3·문서4. Eclipse12파일 선택 동기화·기존11원본 target/chat-c02e-20261213/backups·양쪽 SHA/manifest·무관한 Java389개/pom 보존. 공개 API/JSON·DB 테이블/내부 인코딩 버전·프롬프트/SDK·React/설정 불변.
- **Tests run and results:** 양쪽 python -B scripts/check_chat_streams.py PASS: 제품139/테스트258소스 Java17 컴파일·JUnit589(기존581+새8)/실패0/skip0·HTTP/SSE26요청60 assertion. F06 --run-offline --product-check <각 run>(Eclipse 기존 --tool-root 추가):40사례60턴/HTTP201/Promptfoo80건 양쪽 PASS. 수정 전583중기존581 PASS/새2 FAIL로 재현. 기존 carried-ID 거부 검사1개는 단일 허용/복수 거부로 경계 갱신. 상세 run·명령은 [C02-E 기록](AI_CHAT_C02E_2026-12-13.md), SHA는 target/chat-c02e-20261213/verification-result.json 참조.
- **Decisions / assumptions verified:** v4 근거 없이 단일 공개 ID 분리·구형 근거/음수/복수/중복/손상/역할 거부·JSON 비노출, H2의6회 상세/조회1회·원 턴 탈락·7번째429·원문/반응 불변, 최신 빈 RESET·상세 이유 차단/원 추천 이유 허용, 새90분 취향/ONLY_LAST 실제 ID, 취소·소유권/방 격리·삭제 재조회, 동명/0건/복합 경계·실제 SDK 슬롯/조건 분리 검증. 기존 호출/문맥/조건·시간/토큰 상한 유지. 실제 OpenAI/count/TMDB·운영 DB·새 과금/예약0, 기존 승인/핀/잠금/보류·청구 UNKNOWN 보존.
- **Open issues / blockers:** 실제 모델 분류/의미/스타일/스포일러 미평가·전송 장애 원인 UNCONFIRMED. 상세 실패/외부 전환/복합·다른 경로/장기 기억은 별도다. ID를 동반한 v4 저장 후 구버전 복귀 시 이번 참조 읽기 규칙도 유지해야 한다. 운영 DB 변환/기존 이력 재작성 없음. 앱/IDE 재시작·배포는 하지 않았다. Eclipse F5 후 백엔드 중지·재실행 필요(IDE 재시작 불필요).
- **Next single feature:** 새 요청에서 상세 실패/복합 등 남은 경로의 조건 소실 필요성 하나를 재현하거나 사용자 의미 평가를 재개한다. C01/C03·장기 기억·공개 배포를 자동 시작하지 않는다.
- **First files to inspect next session:** AGENTS.md, docs/AI_PROGRESS.md, docs/AI_CHAT_QUALITY_BACKLOG_2026-12-11.md, docs/AI_REMAINING_2026-12-11.md, docs/AI_CHAT_C02E_2026-12-13.md, ChatRouter.java, ChatHistoryStore.java, ChatMessage.java, RecommendationProvenance.java.

- **Current phase / status:** 2026-12-13 KST. C02-D 작품 대상 재질문 뒤 추천 조건 유지 하나를 완료했다. 실제 사용자 의미 평가는 PENDING_USER다.
- **Completed in this session:** WORK_TARGET/카탈로그·외부 순서 재질문 뒤 최신 조건이 전달되지 않고6회 뒤 소실되는 경계를 재현했다. 기존 내부 v4를 재사용해 최신 조건/빈 RESET만 현재 USER에 연결하고 작품 ID·외부 참조/개인 근거를 부여하지 않는다. 정정은 원 공개 답변을 다시 지정하며 복합 선행 차단은 유지한다.
- **Files changed:** 제품 Java1(ChatRouter)·기존 테스트2·문서4. Eclipse7파일 선택 동기화·기존6원본 target/chat-c02d-20261213/backups·양쪽 SHA/manifest·무관한 Java394개/pom 보존. API/DTO·DB/저장 버전·프롬프트/SDK·React/설정 불변.
- **Tests run and results:** 양쪽 python -B scripts/check_chat_streams.py PASS: 제품139/테스트258소스 Java17 컴파일·JUnit581(기존574+새7)/실패0/skip0·HTTP/SSE26요청60 assertion. F06 --run-offline --product-check <각 run>(Eclipse 기존 --tool-root 추가):40사례60턴/HTTP201/Promptfoo80건 양쪽 PASS. 수정 전576중기존574 PASS/새2 FAIL로 재현; 첫 수정 후581중580 PASS/새1 FAIL은 소유권 거부가 진단 전에 끝나는 테스트 로그 순서 기대값을 바로잡고 초기 로그 보존. 명령/run은 [C02-D 기록](AI_CHAT_C02D_2026-12-13.md), SHA는 target/chat-c02d-20261213/verification-result.json 참조.
- **Decisions / assumptions verified:** 최신/빈 조건·카탈로그/외부 무참조·개수/usage, H2의6회 뒤 조건·7번째429·원문/반응 불변, 빈 RESET/실제 ID 추천·새90분 출처, 재질문 자체 참조 거부/정정 후 조회1회, 위조 인용/취소 원자성·소유권/방 격리·복합/다른 사유 격리 검증. 기존 호출·문맥·조건·시간/토큰 상한 유지. 실제 OpenAI/count/TMDB·운영 DB·새 과금/예약0, 기존 승인/핀/잠금/보류·청구 UNKNOWN 보존.
- **Open issues / blockers:** 실제 모델 분류/의미/스타일/스포일러 미평가·전송 장애 원인 UNCONFIRMED. 성공한 카탈로그 상세의 공개 ID/조건 동시 보존·다른 경로·장기 기억은 별도다. 기존 v4 기록 구버전 복귀 시 v4 해석 코드 유지 필요. 앱/IDE 재시작·배포는 하지 않았다. Eclipse F5 후 백엔드 중지·재실행 필요(IDE 재시작 불필요).
- **Next single feature:** 새 요청에서 성공한 카탈로그 상세의 조건·공개 ID 동시 보존 등 한 경로의 필요성을 재현하거나 사용자 의미 평가를 재개한다. C01/C03·장기 기억·공개 배포를 자동 시작하지 않는다.
- **First files to inspect next session:** AGENTS.md, docs/AI_PROGRESS.md, docs/AI_CHAT_QUALITY_BACKLOG_2026-12-11.md, docs/AI_REMAINING_2026-12-11.md, docs/AI_CHAT_C02D_2026-12-13.md, ChatRouter.java, ChatHistoryStore.java, ChatMessage.java, RecommendationProvenance.java.

- **Current phase / status:** 2026-12-13 KST. C02-C 단일 일반 설명 뒤 기존 추천 조건 유지 하나를 완료했다. 실제 사용자 의미 평가는 PENDING_USER다.
- **Completed in this session:** EXPLAIN6회 뒤 원 추천 턴/검증 조건이 탈락하는 경계를 재현했다. C02-B의 내부 v4 전달 메서드를 DISCUSS와 성공한 단일 EXPLAIN에 재사용해 최신 조건/빈 RESET과 새 취향의 출처를 유지한다. 설명 본문·생성 메타데이터를 조건/ID 권위로 사용하지 않는다.
- **Files changed:** 제품 Java1(ChatRouter)·기존 테스트2·문서4. Eclipse7파일 선택 동기화·기존6원본 target/chat-c02c-20261213/backups·양쪽 SHA/manifest·무관한 Java394개/pom 보존. API/DTO·DB·프롬프트/SDK·React/설정 불변.
- **Tests run and results:** 양쪽 python -B scripts/check_chat_streams.py PASS: 제품139/테스트258소스 Java17 컴파일·JUnit574(기존568+새6)/실패0/skip0·HTTP/SSE26요청60 assertion. F06 --run-offline --product-check <각 run>(Eclipse 기존 --tool-root 추가):40사례60턴/HTTP201/Promptfoo80건 양쪽 PASS. 수정 전570중기존568 PASS/새2 FAIL로 재현; 첫 수정 후 새2건의 Mockito 재설정 오류는 타입 matcher로 해소하고 로그 보존. 명령/run은 [C02-C 기록](AI_CHAT_C02C_2026-12-13.md), SHA는 target/chat-c02c-20261213/verification-result.json 참조.
- **Decisions / assumptions verified:** H2의6회 설명 뒤 조건/무참조·7번째429·원문/반응 불변, 빈 RESET 뒤 과거 조건 거부·실제 ID, 설명 전 새90분 취향의 CONTINUE 추가, timeout/취소 원자성·소유권/방 격리, 생성 본문/가짜 메타데이터 비권위와 비공개 복합 격리를 확인했다. 기존 분류/설명 호출·미검증 안내·usage/조건·문맥·시간/토큰 상한 유지. 실제 OpenAI/count/TMDB·운영 DB·새 과금/예약0, 기존 승인/핀/잠금/보류·청구 UNKNOWN 보존.
- **Open issues / blockers:** 실제 모델의 분류/의미/스타일/스포일러 미평가·전송 장애 원인 UNCONFIRMED. 복합 설명/다른 비추천 경로·6턴 밖 새 취향/장기 기억은 별도다. 기존 v4 저장 후 구버전 복귀 시 v4 해석 코드 유지 필요. 앱/IDE 재시작·배포는 하지 않았다. Eclipse F5 후 백엔드 중지·재실행 필요(IDE 재시작 불필요).
- **Next single feature:** 새 요청에서 다른 비추천 경로의 조건 소실 필요성 하나를 재현하거나 사용자 의미 평가를 재개한다. C01/C03·장기 기억·공개 배포를 자동 시작하지 않는다.
- **First files to inspect next session:** AGENTS.md, docs/AI_PROGRESS.md, docs/AI_CHAT_QUALITY_BACKLOG_2026-12-11.md, docs/AI_REMAINING_2026-12-11.md, docs/AI_CHAT_C02C_2026-12-13.md, ChatRouter.java, ChatHistoryStore.java, RecommendationCriteria.java.

- **Current phase / status:** 2026-12-13 KST. C02-B 취향·감상 대화 중 기존 추천 조건 유지 하나를 완료했다. 계정 장기 기억은 별도이며 사용자 의미 평가는 PENDING_USER다.
- **Completed in this session:** DISCUSS6회 뒤 원 추천 턴과 검증 조건이 사라지는 경계를 재현했다. 기존 LOB의 내부 v4 전달 상태로 최신 조건/빈 RESET을 이어가며, 실제 조건 변경 경계와 구분해 대화 중 새 취향의 출처도 유지한다. 추가 모델/검색 없이 명시적 추천에서만 조건을 반영한다.
- **Files changed:** 제품 Java6·기존 테스트4·문서4. Eclipse14파일 선택 동기화·기존13원본 target/chat-c02b-20261213/backups·양쪽 SHA/manifest·무관한 Java387개/pom 보존. API/DB 테이블·React/설정 불변.
- **Tests run and results:** 양쪽 python -B scripts/check_chat_streams.py PASS: 제품139/테스트258소스 Java17 컴파일·JUnit568(기존560+새8)/실패0/skip0·HTTP/SSE26요청60 assertion. F06 --run-offline --product-check <각 run>(Eclipse 기존 --tool-root 추가):40사례60턴/HTTP201/Promptfoo80건 양쪽 PASS. 수정 전564중561 PASS/신규3 FAIL로 조건 소실 재현; 첫 제한 환경 loopback 권한 오류는 허용된 실행으로 구분/해소했다. 상세 run·명령은 [C02-B 기록](AI_CHAT_C02B_2026-12-13.md), 해시는 target/chat-c02b-20261213/verification-result.json 참조.
- **Decisions / assumptions verified:** H2의6회 대화 뒤 조건/무참조·7번째429·반응/이력 불변, 빈 RESET 뒤 과거 조건 거부/실제 ID, 대화 중 새90분 조건 추가, 취소 원자성·소유권/방 격리, v1~v3 호환/v4 엄격 검증·SDK 요청 표식/기존 usage를 확인했다. 조건8/최근12·12000자/기존 호출·시간·토큰 상한 유지. 실제 OpenAI/count/TMDB·운영 DB·새 과금/예약0; 기존 승인/핀/잠금/보류·청구 UNKNOWN 보존.
- **Open issues / blockers:** 실제 모델 분류/의미/스타일/스포일러 미평가·전송 장애 원인 UNCONFIRMED. 새 비구조화 취향은 보이는6턴 범위이며 EXPLAIN 등 다른 비추천 경로·장기 기억은 별도다. 실제 v4 저장 후 구버전 복귀 시 v4 해석 코드를 유지해야 한다. 앱/IDE 재시작·배포는 하지 않았다. Eclipse F5 후 백엔드 중지·재실행 필요(IDE 재시작 불필요).
- **Next single feature:** 새 요청에서 다른 비추천 경로의 조건 소실 필요성 하나를 재현하거나 사용자 의미 평가를 재개한다. C01/C03·장기 기억·공개 배포를 자동 시작하지 않는다.
- **First files to inspect next session:** AGENTS.md, docs/AI_PROGRESS.md, docs/AI_CHAT_QUALITY_BACKLOG_2026-12-11.md, docs/AI_REMAINING_2026-12-11.md, docs/AI_CHAT_C02B_2026-12-13.md, ChatRouter.java, ChatHistoryStore.java, RecommendationCriteria.java.

- **Current phase / status:** 2026-12-13 KST. F04-F 이전 작품 참조의 조회 실패 복구 하나를 완료했다. 사용자 의미/스타일/스포일러 평가는 추후 재개/PENDING_USER다.
- **Completed in this session:** 서버가 해결한 과거 공개 참조가 현재0건인데 제목/ID 재입력을 요구하던 경계를 재현했다. 참조 DETAIL의 위치만 기록해 순수 실패에 새 추천/다른 작품 선택을 안내한다. 직접 locator/모호한 순서·외부 참조·성공/상태 응답·복합 선차단은 유지한다.
- **Files changed:** 제품 Java1(ChatRouter)·기존 테스트2·문서4. Eclipse7파일 선택 동기화·기존6원본 target/chat-f04f-20261213/backups·양쪽 SHA/manifest·무관한 Java394개 보존. Java17/Boot4.0.0/openai-java4.105.0/pom·API/DB·React 불변.
- **Tests run and results:** 양쪽 python -B scripts/check_chat_streams.py PASS: 제품139/테스트258소스 컴파일·JUnit560(기존557+새3)/실패0/skip0·HTTP/SSE26요청60 assertion. F06 --run-offline --product-check <각 run>(Eclipse 기존 --tool-root 추가):40사례60턴/HTTP201/Promptfoo80건 양쪽 PASS. 합성 대안 안내false→true/제목·ID 재입력true→false·분류1/상세1·참조0 동일. 명령/run/SHA는 [F04-F 기록](AI_CHAT_F04F_2026-12-13.md)과 작업본 target/chat-f04f-20261213/verification-result.json 참조.
- **Decisions / assumptions verified:** 라우터의 서버 참조/직접 ID 구분·무추가 호출, 실제 H2 삭제 fixture의 상세 조회1회/무상태·명시적 다음 요청만 새 추천·실제 ID, 소유권/복합 선차단 검증. 삭제/장애 원인을 단정하지 않고 현재 미확인만 안내한다. 기존 보안/조건·도구/요청/시간/토큰 상한 유지. 추가 모델/검색/SQL0, 실제 OpenAI/count/TMDB/운영 DB·새 과금/예약0. 기존 유료 승인/핀/잠금/보류·청구 UNKNOWN 보존.
- **Open issues / blockers:** 실제 모델의 선택 표현 이해·의미/스타일/스포일러는 미평가다. 예전 전송 장애 원인은 UNCONFIRMED다. 앱/IDE 재시작·배포는 하지 않았다. Eclipse F5 후 백엔드 중지·재실행 필요(IDE 재시작 불필요).
- **Next single feature:** 새 요청에서 재현 가능한 품질 경계 또는 C01/C03·남은 C02 필요성 중 하나만 선택한다. 사용자 평가 추후 재개·공개 배포 마지막 순서는 유지한다.
- **First files to inspect next session:** AGENTS.md, docs/AI_PROGRESS.md, docs/AI_CHAT_QUALITY_BACKLOG_2026-12-11.md, docs/AI_REMAINING_2026-12-11.md, docs/AI_CHAT_F04F_2026-12-13.md, ChatRouter.java, CatalogDetails.java.

- **Current phase / status:** 2026-12-13 KST. F05-H 요청 편수보다 적은 추천의 안내 하나를 완료했다. 사용자 의미/스타일/스포일러 평가는 추후 재개/PENDING_USER다.
- **Completed in this session:** 표시 계획3편에 선택1~2편이 나와도 수를 설명하지 않던 경계를 재현했다. 기존 선택 ID/표시 계획/최종 검증을 재사용해 일반·개인화의 확인된 추천 수만 안내한다. 카탈로그 전체 수/부족 원인을 추정하지 않고 편수 충족·기본 표시·0건 복구는 유지한다.
- **Files changed:** 제품 Java1(CatalogRecommendations)·기존 테스트1·문서4. Eclipse6파일 선택 동기화·기존5원본 target/chat-f05h-20261213/backups·양쪽 SHA/manifest·무관한 Java395개 보존. Java17/Boot4.0.0/openai-java4.105.0/pom·API/DB·React 불변.
- **Tests run and results:** 양쪽 python -B scripts/check_chat_streams.py 최종 PASS: 제품139/테스트258소스 컴파일·JUnit557(기존554+새3)/실패0/skip0·HTTP/SSE26요청60 assertion. F06 --run-offline --product-check <각 run>(Eclipse 기존 --tool-root 추가):40사례60턴/HTTP201/Promptfoo80건 양쪽 PASS. 합성 편수 안내false→true·검색1/선택1/최종 검증1·ID1 동일. 초기 양쪽 회귀의 새 테스트 Mockito 재설정 NPE1건은 doReturn으로 수정/실패 산출물 보존. 명령/run/SHA는 [F05-H 기록](AI_CHAT_F05H_2026-12-13.md)과 작업본 target/chat-f05h-20261213/verification-result.json 참조.
- **Decisions / assumptions verified:** 실제 H2 후보3편/선택1~2편·ID/이력·세 번째 참조 무조회 거부, 로컬 개인화의 스포일러 생략/반응 불변/추가 생성 없음·소유권, 편수 충족/기본/선택0건 상태 검증. 기존 조건·공개 참조·도구/요청/시간/토큰 상한 유지. 추가 모델/검색/SQL0, 실제 OpenAI/count/TMDB/운영 DB·새 과금/예약0. 기존 유료 승인/핀/잠금/보류·청구 UNKNOWN 보존.
- **Open issues / blockers:** 실제 모델의 편수 이해·관련성·의미/스타일/스포일러는 미평가다. 예전 전송 장애 원인은 UNCONFIRMED다. 앱/IDE 재시작·배포는 하지 않았다. Eclipse F5 후 백엔드 중지·재실행 필요(IDE 재시작 불필요).
- **Next single feature:** 새 요청에서 재현 가능한 품질 경계 또는 C01/C03·남은 C02 필요성 중 하나만 선택한다. 사용자 평가 추후 재개·공개 배포 마지막 순서는 유지한다.
- **First files to inspect next session:** AGENTS.md, docs/AI_PROGRESS.md, docs/AI_CHAT_QUALITY_BACKLOG_2026-12-11.md, docs/AI_REMAINING_2026-12-11.md, docs/AI_CHAT_F05H_2026-12-13.md, CatalogRecommendations.java, ResponsePresentation.java.

- **Current phase / status:** 2026-12-13 KST. F04-E 외부 제목 탐색 실패의 이유별 복구 안내 하나를 완료했다. 사용자 의미/스타일/스포일러 평가는 추후 재개/PENDING_USER다.
- **Completed in this session:** NOT_FOUND도 일시 장애처럼 안내하던 경계를 재현했다. 기존 TMDB 상태로 후보 미확인/혼잡/시간 초과/조회 한도/형식·식별 미확인을 구분한다. 비활성/미허용·검증된 부분 후보·식별/출처 검증·자동 재시도 금지는 유지한다.
- **Files changed:** 제품 Java1(ExternalDiscoveryEnrichment)·기존 테스트2·문서4. Eclipse7파일 선택 동기화·기존6원본 target/chat-f04e-20261213/backups·양쪽 SHA/manifest·무관한 Java394개 보존. Java17/Boot4.0.0/openai-java4.105.0/pom·API/DB·React 불변.
- **Tests run and results:** 양쪽 python -B scripts/check_chat_streams.py 최종 PASS: 제품139/테스트258소스 컴파일·JUnit554(기존550+새4)/실패0/skip0·HTTP/SSE26요청60 assertion. F06 --run-offline --product-check <각 run>(Eclipse 기존 --tool-root 추가):40사례60턴/HTTP201/Promptfoo80건 양쪽 PASS. 합성 NOT_FOUND 원제/연도 안내false→true·일시 장애 안내true→false·검색1/참조0 동일. 초기 양쪽 회귀의 기존 TIMEOUT 문구 기대값1건 갱신/실패 산출물 보존. 명령/run/SHA는 [F04-E 기록](AI_CHAT_F04E_2026-12-13.md)과 target/chat-f04e-20261213/verification-result.json 참조.
- **Decisions / assumptions verified:** 상태 행렬/안전한 기본값·비활성 원응답/부분 성공·표시 유지, 실제 H2의 안내 저장/무참조·무조건 상태·분류1/검색1회·취소 원자성/소유권 검증. 기존 제목/유형/연도·실제 ID·도구/요청/시간/토큰 상한 유지. 추가 모델/검색/SQL0, 실제 OpenAI/count/TMDB/운영 DB·새 과금/예약0. 기존 유료 승인/핀/잠금/보류·청구 UNKNOWN 보존.
- **Open issues / blockers:** 실제 TMDB 장애 조사·모델 이해/의미/스타일/스포일러는 미평가다. 상태 범주로 실제 근본 원인을 단정하지 않으며 기존 전송 장애 원인은 UNCONFIRMED다. 앱/IDE 재시작·배포는 하지 않았다. Eclipse F5 후 백엔드 중지·재실행 필요(IDE 재시작 불필요).
- **Next single feature:** 새 요청에서 재현 가능한 품질 경계 또는 C01/C03·남은 C02 필요성 중 하나만 선택한다. 사용자 평가 추후 재개·공개 배포 마지막 순서는 유지한다.
- **First files to inspect next session:** AGENTS.md, docs/AI_PROGRESS.md, docs/AI_CHAT_QUALITY_BACKLOG_2026-12-11.md, docs/AI_REMAINING_2026-12-11.md, docs/AI_CHAT_F04E_2026-12-13.md, ExternalDiscoveryEnrichment.java, TmdbCatalogTool.java.

- **Current phase / status:** 2026-12-13 KST. F04-D 동명 작품을 고르는 재질문 개선 하나를 완료했다. 사용자 의미/스타일/스포일러 평가는 추후 재개/PENDING_USER다.
- **Completed in this session:** 동명 후보를 공개하면서도 ID 재입력을 요구하던 경계를 재현했다. 기존 공개 ID/오름차순 목록을 재사용해 [1]~[5] 번호·선택 가능한 순서를 안내한다. 연도/유형/ID 축소·모호성/표시 상한·현재 레코드 조회는 유지하며 새 조회/생성/상태를 추가하지 않는다.
- **Files changed:** 제품 Java1(CatalogDetails)·기존 테스트2·문서4. Eclipse7파일 선택 동기화·기존6원본 target/chat-f04d-20261213/backups·양쪽 SHA/manifest·무관한 Java394개 보존. Java17/Boot4.0.0/openai-java4.105.0/pom·API/DB·React 불변.
- **Tests run and results:** 양쪽 python -B scripts/check_chat_streams.py 최종 PASS: 제품139/테스트258소스 컴파일·JUnit550(기존547+새3)/실패0/skip0·HTTP/SSE26요청60 assertion. F06 --run-offline --product-check <각 run>(Eclipse 기존 --tool-root 추가):40사례60턴/HTTP201/Promptfoo80건 양쪽 PASS. 합성 순서 안내false→true/ID 재입력 의무true→false·조회1/공개 ID2개 동일. 최초 드라이버 import 충돌·초기 양쪽 회귀의 테스트 계획 위치6 거부1건은 수정/실패 산출물 보존. 명령/run/SHA는 [F04-D 기록](AI_CHAT_F04D_2026-12-13.md)과 target/chat-f04d-20261213/verification-result.json 참조.
- **Decisions / assumptions verified:** 실제 JPA 표시 편수/초점·결측이 후보를 임의 선택하지 않음, H2 동명 후보→제목/ID 없는 순서 선택·실제 ID/이력/분류만 실행·조회1회 유지, 최대5공개/위치6 계획 거부·모호한 선택 무조회·방/소유권·삭제 무대체 검증. 조회6/2000ms·참조 위치 최대5·기존 보안/조건·도구/요청/시간/토큰 상한 유지. 실제 OpenAI/count/TMDB/운영 DB·새 과금/예약0, 기존 유료 승인/핀/잠금/보류·청구 UNKNOWN 보존.
- **Open issues / blockers:** 실제 모델의 선택 표현 이해·안내 자연스러움·의미/스타일/스포일러는 미평가다. 전송 장애 원인은 UNCONFIRMED. 앱/IDE 재시작·배포는 하지 않았다. Eclipse F5 후 백엔드 중지·재실행 필요(IDE 재시작 불필요).
- **Next single feature:** 새 요청에서 재현 가능한 품질 경계 또는 C01/C03·남은 C02 필요성 중 하나만 선택한다. 사용자 평가 추후 재개·공개 배포 마지막 순서는 유지한다.
- **First files to inspect next session:** AGENTS.md, docs/AI_PROGRESS.md, docs/AI_CHAT_QUALITY_BACKLOG_2026-12-11.md, docs/AI_REMAINING_2026-12-11.md, docs/AI_CHAT_F04D_2026-12-13.md, CatalogDetails.java, ChatRouter.java.

- **Current phase / status:** 2026-12-13 KST. F05-G 후속 추천 이유의 줄거리 초점 반영 하나를 완료했다. 사용자 의미/스타일/스포일러 평가는 추후 재개/PENDING_USER다.
- **Completed in this session:** 유효한 RATIONALE/PLOT 계획에도 이유 해석이 표시되는 경계를 재현했다. 기존 plot()을 재사용해 단일/묶음 줄거리·간결함/결측·스포일러 생략을 적용하고 PLOT의 개인화 부록만 생략한다. 원래 서버 근거·이유/기본 표시·검증 경로는 유지한다.
- **Files changed:** 제품 Java2(CatalogRecommendations/ChatRouter)·기존 테스트1·문서4. Eclipse7파일 선택 동기화·기존6원본 target/chat-f05g-20261213/backups·양쪽 SHA/manifest·무관한 Java394개 보존. Java17/Boot4.0.0/openai-java4.105.0/pom·API/DB·React 불변.
- **Tests run and results:** 양쪽 python -B scripts/check_chat_streams.py PASS: 제품139/테스트258소스 컴파일·JUnit547(기존543+새4)/실패0/skip0·HTTP/SSE26요청60 assertion. F06 --run-offline --product-check <각 run>(Eclipse 기존 --tool-root 추가):40사례60턴/HTTP201/Promptfoo80건 양쪽 PASS. 같은 합성 입력의 줄거리false→true/해석true→false·조회2/이유 생성1회 동일. 최초 합성 드라이버 변수명 충돌 수정/실패 로그 보존. 명령/run/SHA는 [F05-G 기록](AI_CHAT_F05G_2026-12-13.md)과 target/chat-f05g-20261213/verification-result.json 참조.
- **Decisions / assumptions verified:** 실제 H2의 단일/묶음·Unicode/결측·공개 ID/순서·후속 참조·개인화 기준 보존/REASONS 복귀·소유권·숨긴 위조 근거/현재 스냅샷 변경 거부·원자성 검증. 기존 이유 생성/검증·보안/조건·도구/요청/시간/토큰 상한 유지. 추가 모델/검색/SQL0, 실제 OpenAI/count/TMDB/운영 DB·새 과금/예약0. 기존 유료 승인/핀/잠금/보류·청구 UNKNOWN 보존.
- **Open issues / blockers:** 실제 모델의 경로/초점 분류·의미/스타일/스포일러는 미평가다. 전송 장애 원인은 UNCONFIRMED. 앱/IDE 재시작·배포는 하지 않았다. Eclipse F5 후 백엔드 중지·재실행 필요(IDE 재시작 불필요).
- **Next single feature:** 새 요청에서 재현 가능한 품질 경계 또는 C01/C03·남은 C02 필요성 중 하나만 선택한다. 사용자 평가 추후 재개·공개 배포 마지막 순서는 유지한다.
- **First files to inspect next session:** AGENTS.md, docs/AI_PROGRESS.md, docs/AI_CHAT_QUALITY_BACKLOG_2026-12-11.md, docs/AI_REMAINING_2026-12-11.md, docs/AI_CHAT_F05G_2026-12-13.md, CatalogRecommendations.java, ChatRouter.java.

- **Current phase / status:** 2026-12-13 KST. F04-C 조건 종류에 맞는 검색 실패 복구 질문 하나를 완료했다. 사용자 의미/스타일/스포일러 평가는 추후 재개/PENDING_USER다.
- **Completed in this session:** 길이/연도 조건이 있어도 넓게 변경 조건을 묻던 경계를 재현했다. 기존 구조화 Kind·필수/선호 구분을 재사용해 적용된 필터 종류를 중복 없이 안내한다. 선호만 있으면 우선점을 묻고, 후보0건/선택 미확정의 설명·조건 상태와 자동 완화/재시도 금지는 유지한다. 실패 원인 기여도 진단은 아니다.
- **Files changed:** 제품 Java2(RecommendationCriteria/CatalogRecommendations)·기존 테스트2·문서4(새 AI_CHAT_F04C_2026-12-13 포함). Java17/Boot4.0.0/openai-java4.105.0/pom·API/JSON/DB·React 유지. Eclipse8파일 선택 동기화·기존7원본 target/chat-f04c-20261213/backups·양쪽 SHA/manifest·무관한 Java393개 보존. 설정·비밀·launch·생성 결과는 복사하지 않았다.
- **Tests run and results:** 양쪽 python -B scripts/check_chat_streams.py PASS: 제품139/테스트258소스 Java17 컴파일·JUnit543(기존539+새4)/실패0/skip0·HTTP/SSE26요청60 assertion. 작업본4c5c1911bc484924a7efab3d5cac4c6b/Eclipsed1e6d9d751e3403a9cf0e88a178c2e42. F06 --run-offline --product-check <각 run>(Eclipse는 기존 --tool-root 추가):40사례60턴/HTTP201/Promptfoo80건 양쪽 PASS(c9d26fdc37a24ea7aa0889753e8ea64c/89b374be2ac049f1bd1dc7ebce27b2ff). 같은 합성 입력의 종류별 질문false→true/조건 불변·길이 필터 유지. 명령/범위·SHA는 AI_CHAT_F04C_2026-12-13.md 및 target/chat-f04c-20261213/verification-result.json 참조.
- **Decisions / assumptions verified:** 필터 종류/중복 제거·선호/빈 조건 구분, 실제 H2 검색0건→명시적 길이 변경/연도 유지·실제 ID/이력·과거 제한 부활 거부, 선택 미확정/조건 전용 상태/무참조·소유권을 검증했다. 진단상 턴당 검색1회·기존 분류/선택 수 유지. 보안·필수 조건·도구/요청/시간/토큰 상한 유지, 추가 모델/검색/SQL0. 실제 OpenAI/count/TMDB/운영 DB·새 과금/예약0, 기존 유료 승인/핀/잠금/예약/보류·청구 UNKNOWN 보존.
- **Open issues / blockers:** 실제 모델의 변경 표현 이해·안내 자연스러움·의미/스타일/스포일러는 미평가다. 필터별 실패 원인/카탈로그 전체 부족 원인은 측정하지 않았다. 사용자 보고 전송 장애 원인은 UNCONFIRMED. 실행 중 앱/IDE 재시작·배포는 하지 않았다. Eclipse F5 후 백엔드 중지·재실행 필요(IDE 재시작 불필요).
- **Next single feature:** 새 요청에서 재현 가능한 품질 경계 또는 C01/C03·남은 C02 필요성을 확인해 하나만 선택한다. 사용자 평가 추후 재개·공개 배포 마지막 순서는 유지한다.
- **First files to inspect next session:** AGENTS.md, docs/AI_PROGRESS.md, docs/AI_CHAT_QUALITY_BACKLOG_2026-12-11.md, docs/AI_REMAINING_2026-12-11.md, docs/AI_CHAT_F04C_2026-12-13.md, RecommendationCriteria.java, CatalogRecommendations.java.

- **Current phase / status:** 2026-12-13 KST. F02-B 명시한 취향의 중복 재질문 개선 하나를 완료했다. 사용자 의미/스타일/스포일러 평가는 추후 재개/PENDING_USER다.
- **Completed in this session:** 명시한 빠른 전개 취향에도 빠른/느린 작품을 다시 고르게 하는 경계를 재현했다. 기존 PREFERENCE/IMPRESSION과 현재 USER 인용을 재사용해 취향은 선택적 추가 조건/바로 추천 요청 안내, 감상은 기존 aspect별 후속 질문으로 구분한다. 표현별 키워드 규칙·추가 생성/조회·자동 추천/반응 저장은 없다.
- **Files changed:** 제품 Java1(DialogueReflection)·기존 테스트2·문서4(새 AI_CHAT_F02B_2026-12-13 포함). Java17/Boot4.0.0/openai-java4.105.0/pom·API/JSON/DB·React 유지. Eclipse7파일 선택 동기화·기존6원본 target/chat-f02b-20261213/backups·양쪽 SHA/manifest·무관한 Java394개 보존. 설정·비밀·launch·생성 결과는 복사하지 않았다.
- **Tests run and results:** 양쪽 python -B scripts/check_chat_streams.py PASS: 제품139/테스트258소스 Java17 컴파일·JUnit539(기존535+새4)/실패0/skip0·HTTP/SSE26요청60 assertion. 작업본e8871386f82b475ea4cd92dd22a51446/Eclipse7f6d59d444a74711823c199be8765202. F06 --run-offline --product-check <각 run>(Eclipse는 기존 --tool-root 추가):40사례60턴/HTTP201/Promptfoo80건 양쪽 PASS(8ab54085ac73488eb5103d315d5597c7/1c07eebfa7cc4e2d8a509f699a167fd4). 같은 합성 입력의 중복 선택 질문true→false/취향 인용·감상 출력 동일. 범위·명령/SHA는 AI_CHAT_F02B_2026-12-13.md 및 target/chat-f02b-20261213/verification-result.json 참조.
- **Decisions / assumptions verified:** 여섯 aspect·다양한 고정 의미 표현의 분기/무조회, 실제 H2 취향→즉시 명시적 추천의 조건 출처/실제 ID·이력·반응 불변, 취향/감상 전환·과거 인용 위조/다른 소유자 거부·원자성 검증. DISCUSS는 분류1회/추천 근거·조건·참조 없음, 후속 추천은 기존 분류1/선택1 유지. 보안·조건·도구/요청/시간/토큰 상한 유지. 실제 OpenAI/count/TMDB/운영 DB·새 과금/예약0, 기존 유료 승인/핀/잠금/예약/보류·청구 UNKNOWN 보존.
- **Open issues / blockers:** 실제 모델의 행위/초점 분류·자연스러움·의미/스타일/스포일러와 일반 장기 기억은 미평가/별도 범위다. 사용자 보고 전송 장애 원인은 UNCONFIRMED. 실행 중 앱/IDE 재시작·배포는 하지 않았다. Eclipse F5 후 백엔드 중지·재실행 필요(IDE 재시작 불필요).
- **Next single feature:** 새 요청에서 재현 가능한 품질 경계 또는 C01/C03·남은 C02 필요성을 확인해 하나만 선택한다. 사용자 평가 추후 재개·공개 배포 마지막 순서는 유지한다.
- **First files to inspect next session:** AGENTS.md, docs/AI_PROGRESS.md, docs/AI_CHAT_QUALITY_BACKLOG_2026-12-11.md, docs/AI_REMAINING_2026-12-11.md, docs/AI_CHAT_F02B_2026-12-13.md, DialogueReflection.java, ChatRouter.java.

- **Current phase / status:** 2026-12-13 KST. F05-F 간결한 추천 이유 길이 제어 하나를 완료했다. 사용자 의미/스타일/스포일러 평가는 추후 재개/PENDING_USER다.
- **Completed in this session:** brief 요청에서도 근거/해석이 그대로 출력되는 경계를 재현했다. 기존 표시 설정·JDK code point 처리를 재사용해 간결 모드만 첫 근거80/해석120 code points 뒤 생략 표시한다. 일반/짧은 이유·스포일러 우선 처리·기존 줄거리 동작을 유지하고 원문 전체 검증 후 표시만 줄인다.
- **Files changed:** 제품 Java1(ResponsePresentation)·기존 테스트2·문서4(새 AI_CHAT_F05F_2026-12-13 포함). Java17/Boot4.0.0/openai-java4.105.0/pom·API/DB/설정·React 유지. Eclipse7파일 선택 동기화·기존6원본 target/chat-f05f-20261213/backups·양쪽 SHA/manifest·무관한 Java394개 보존. 설정·비밀·launch·생성 결과는 복사하지 않았다.
- **Tests run and results:** 양쪽 python -B scripts/check_chat_streams.py PASS: 제품139/테스트258소스 Java17 컴파일·JUnit535(기존530+새5)/실패0/skip0·HTTP/SSE26요청60 assertion. 작업본cb1b191201a64ea7ac85c0afa4f4f0fc/Eclipse5b20f4d45c364162afd02ed0caaa1ce7. F06 --run-offline --product-check <각 run>(Eclipse는 기존 --tool-root 추가):40사례60턴/HTTP201/Promptfoo80건 양쪽 PASS(a3f6f5286d83497880f7247b9313f063/85f35418b35f47e49c683e672771d65b). 합성 실제 렌더러 전후 간결529→227자/일반529자 동일. 범위·명령/SHA는 AI_CHAT_F05F_2026-12-13.md 및 target/chat-f05f-20261213/verification-result.json 참조.
- **Decisions / assumptions verified:** 80/120 경계·surrogate pair·일반/기본·스포일러/결측 안내, 실제 H2 새 추천→소유 후속 이유의 동일 ID/이력/호출 수, 화면 밖 위조 근거와 생성 중 스냅샷 변경 거부·소유권/원자성을 검증했다. 기존 보안/조건/도구/시간/출력/요청 상한 유지·추가 모델/검색/SQL0. 실제 OpenAI/count/TMDB/운영 DB·새 과금/예약0, 기존 유료 승인/핀/잠금/예약/보류·청구 UNKNOWN 보존.
- **Open issues / blockers:** 의미 보존 요약/복합 grapheme 처리·실제 모델의 표현 분류/스타일/스포일러는 미평가/별도 범위다. 사용자 보고 전송 장애 원인은 UNCONFIRMED. 실행 중 앱/IDE 재시작·배포는 하지 않았다. Eclipse F5 후 백엔드 중지·재실행 필요(IDE 재시작 불필요).
- **Next single feature:** 새 요청에서 재현 가능한 품질 경계 또는 C01/C03·남은 C02 필요성을 확인해 하나만 선택한다. 사용자 평가 추후 재개·공개 배포 마지막 순서는 유지한다.
- **First files to inspect next session:** AGENTS.md, docs/AI_PROGRESS.md, docs/AI_CHAT_QUALITY_BACKLOG_2026-12-11.md, docs/AI_REMAINING_2026-12-11.md, docs/AI_CHAT_F05F_2026-12-13.md, ResponsePresentation.java, CatalogRecommendations.java.

- **Current phase / status:** 2026-12-13 KST. F03-F 외부 작품 상세 후 활성 추천 조건 유지 하나를 완료했다. 사용자 의미/스타일/스포일러 평가는 추후 재개/PENDING_USER다.
- **Completed in this session:** 참조 기반 외부 DETAIL에서 검증 조건 체크포인트가 빠지는 경계를 재현했다. 기존 v3/서버 참조를 재사용해 가장 최신 활성 조건(명시적 빈 RESET 포함)을 현재 질문에 연결한다. 오래된 조회 대상의 조건 복원·본문 추정·작품 적합성/개인 근거 생성 없이 외부 상세를 이어간다.
- **Files changed:** 제품 Java1(ChatRouter)·기존 테스트1·새 테스트1·고정 선택기1·문서4(새 AI_CHAT_F03F_2026-12-13 포함). Java17/Boot4.0.0/openai-java4.105.0/pom·API/DB/설정·React 유지. Eclipse8파일 선택 동기화·기존6원본 target/chat-f03f-20261213/backups·양쪽 SHA/manifest·무관한 Java394개 보존. 설정·비밀·launch·생성 결과는 복사하지 않았다.
- **Tests run and results:** 양쪽 python -B scripts/check_chat_streams.py PASS: 제품139/테스트258소스 Java17 컴파일·JUnit530(기존524+새6)/실패0/skip0·JWT/HTTP/SSE26요청60 assertion. 작업본d7f7b68084e74817bf677730fb53a20f/Eclipsef480e5bf0af843fc9ef6bb5ea0c2a74a. F06 --run-offline --product-check <각 run>(Eclipse는 기존 --tool-root 추가):40사례60턴/HTTP201/Promptfoo80건 양쪽 PASS(5571288d28cb477bbbf988d172ba9a8d/0c6a3fa0142947749a7edcae5cebcb41). 최초 run82418bd62bc04b468b9daf3da01ff713의 Mockito 재설정 NPE1건은 doReturn으로 수정·실패 산출물 보존. 합성 전후 체크포인트false→true/분류1·상세1·참조1·ID0 동일. 명령/범위/SHA는 AI_CHAT_F03F_2026-12-13.md 및 target/chat-f03f-20261213/verification-result.json 참조.
- **Decisions / assumptions verified:** 최신 조건/RESET·원래 턴이 최근 창 밖으로 나간 뒤6회 상세·CONTINUE/NEW·7번째429·조회 불가/무재시도·취소/방/소유권 격리를 검증했다. 초기 검증 응답만 이력 fixture로 저장했고 사용자6회/분·전역60회/분·최근12/12000자·도구/조건/시간 상한 유지. 추가 모델/검색/SQL0, 실제 OpenAI/count/TMDB/운영 DB·새 과금/예약0. 기존 승인/핀/잠금/보류·청구 UNKNOWN 보존.
- **Open issues / blockers:** 실제 모델의 표현 이해/스타일/스포일러와6턴 밖 일반 장기 기억은 미평가/별도 범위다. 사용자 예비 보고의 전송 장애 원인은 UNCONFIRMED. 실행 중 앱/IDE 재시작·배포는 하지 않았다. Eclipse F5 후 백엔드 중지·재실행 필요(IDE 재시작 불필요).
- **Next single feature:** 새 요청에서 재현 가능한 품질 경계 또는 C01/C03·남은 C02의 필요성을 확인해 하나만 선택한다. 사용자 평가 추후 재개·공개 배포 마지막 순서는 유지한다.
- **First files to inspect next session:** AGENTS.md, docs/AI_PROGRESS.md, docs/AI_CHAT_QUALITY_BACKLOG_2026-12-11.md, docs/AI_REMAINING_2026-12-11.md, docs/AI_CHAT_F03F_2026-12-13.md, ChatRouter.java, ChatHistoryStore.java.

- **Current phase / status:** 2026-12-13 KST. F05-E 카탈로그 상세 조회의 이유 초점 분리 하나를 완료했다. 사용자 의미/스타일/스포일러 평가는 추후 재개/PENDING_USER다.
- **Completed in this session:** DETAIL에 REASONS 계획이 전달돼도 줄거리가 출력되는 경계를 재현했다. 기존 enum/렌더러를 재사용해 카탈로그 장르와 추천 이유 확인 한계만 표시한다. 장르 결측을 줄거리로 대체하지 않고, PLOT/FULL/기본 상세와 저장 추천의 RATIONALE 경로는 유지한다.
- **Files changed:** 제품 Java1(CatalogDetails)·기존 테스트2·고정 선택기1·문서4(새 AI_CHAT_F05E_2026-12-13 포함). Java17/Boot4.0.0/openai-java4.105.0/pom·의존성·DB·API/JSON·React 유지. Eclipse8파일 선택 동기화·기존7원본 target/chat-f05e-20261213/backups·양쪽 SHA/manifest·무관한 Java393개 보존. 설정·비밀·launch·생성 결과는 복사하지 않았다.
- **Tests run and results:** 양쪽 python -B scripts/check_chat_streams.py PASS: 제품139/테스트257소스 Java17 컴파일·JUnit524(기존513+관련 기존6+새5)/실패0/skip0·JWT/HTTP/SSE26요청60 assertion. 작업본8d5c74b058b74f37b088a8718991f582/Eclipsec7f39b5e6d854b529f170b278d419d95(각 target/chat-sse-20261211/runs). 기존 fixture/기대값 변경 없음. F06 양쪽40사례60턴/HTTP201요청·Promptfoo80건 PASS: 58135fbb1b2941b1a6c670f1d98a9d60/a54ddace83264cda91d3dabc18d61821(각 target/chat-comparison-20261211/runs). 같은 합성 입력 원문 출력true→false·장르/ID 유지·상세 조회1회/제공자0 동일. 코드/결과 SHA는 target/chat-f05e-20261213/comparison-synthetic.json 및 verification-result.json.
- **Decisions / assumptions verified:** 상세 사실과 개인별 추천 이유를 분리하고 새 provenance/모델 호출을 만들지 않는다. 현재 출처/실제 ID·조건/소유권·방 격리·원자성과 기존 조회6/2000ms·문자/토큰·후보/도구/시간 상한 유지. 추가 SQL/외부 조회 없음. 실제 OpenAI/count/TMDB·운영 DB·새 과금/예약0, 기존 승인/핀/잠금/예약/보류·청구 UNKNOWN 보존.
- **Open issues / blockers:** 자동 검사 차단 없음. 실제 모델의 DETAIL/REASONS/RATIONALE 분류·표현 품질은 미평가, 이전 전송 장애 원인 UNCONFIRMED를 유지한다. 앱/IDE 재시작·배포 없음. Eclipse F5 후 백엔드 중지/재실행 필요, IDE 재시작 불필요.
- **Next single feature:** 미선정. 다음 새 요청에서 남은 품질 범위 하나를 선택한다. 사용자 평가와 공개 배포는 기존 순서를 유지한다.
- **First files to inspect next session:** AGENTS.md·AI_PROGRESS·AI_REMAINING·AI_CHAT_QUALITY_BACKLOG·AI_CHAT_F05E_2026-12-13.md, CatalogDetails/ResponsePresentation·ChatRouter/CatalogRecommendations·관련 상세/이유 회귀·위 합성 전후 JSON/Promptfoo human-review.csv.

- **Current phase / status:** 2026-12-13 KST. 사용자 품질 평가 전의 개발을 재개해 F03-E 비공개 목록+추천 복합 요청의 조건 상태 유지 하나를 완료했다. 사용자 의미/스타일/스포일러 평가는 추후 재개/PENDING_USER다.
- **Completed in this session:** 합친 비공개 응답에서 추천 체크포인트가 빠지는 경계를 재현했다. 기존 v3·조건/요청 span 검증을 재사용해 일치하는 추천 상태를 전체 USER 질문의 조건 전용 상태로 변환한다. 다음 문맥에는 요청이 일치하는 조건 전용 상태만 전달하며 목록 본문·ID/외부 참조·개인화 점수/근거는 계속 제외한다.
- **Files changed:** 제품 Java2(ChatRouter/ChatHistoryStore)·기존 테스트3·문서4(새 AI_CHAT_F03E_2026-12-13 포함). Java17/Boot4.0.0/openai-java4.105.0/pom·의존성·DB/저장 버전·API/JSON·React 유지. Eclipse9파일 선택 동기화·기존8원본 target/chat-f03e-20261213/backups·양쪽 SHA/manifest·무관한 Java391개 보존. 설정·비밀·launch·생성 결과는 복사하지 않았다.
- **Tests run and results:** 양쪽 python -B scripts/check_chat_streams.py PASS: 제품139/테스트257소스 Java17 컴파일·JUnit513(기존504+새9)/실패0/skip0·JWT/HTTP/SSE26요청60 assertion. 작업본66ab560cc3ea4f4583aedfab54f9e517/Eclipse26c60eb89aab4b3f96b84ef62f5f3695(각 target/chat-sse-20261211/runs). 첫 작업본511/513은 새 대역 재설정의 null budget2건으로 matcher만 수정해 재통과·초기 로그 보존, 기존 fixture/기대값 유지. F06 양쪽40사례60턴/HTTP201요청·Promptfoo80건 PASS: b3758a8bd1714267bf5172fb9a50bf25/d13a486ec63a42bca2b38d437f257b57(각 target/chat-comparison-20261211/runs). 같은 합성 입력 체크포인트false→true·분류/목록/추천 각1회/공개 슬롯0 동일. SHA 근거는 target/chat-f03e-20261213/comparison-synthetic.json 및 verification-result.json.
- **Decisions / assumptions verified:** 현재 검증 조건과 개인 작품/반응 근거를 분리한다. 목록 마스킹·공개 참조 차단·현재 출처/실제 ID/소유권·방 격리·취소 원자성과 기존 문자/토큰·후보/도구/시간 상한 유지. 추가 SQL/모델/외부 조회 없음. 실제 OpenAI/count/TMDB·운영 DB·새 과금/예약0, 이전 승인/핀/잠금/예약/보류·청구 UNKNOWN 보존.
- **Open issues / blockers:** 자동 검사 차단 없음. 공개 DETAIL+추천의 ID별 조건/근거 조합·외부 상세 새 상태·장기 상태·복합 표시는 범위 밖이다. 실제 모델 품질은 미평가이며 이전 전송 장애 원인 UNCONFIRMED를 유지한다. 앱/IDE 재시작·배포 없음. Eclipse F5 후 백엔드 중지/재실행 필요, IDE 재시작 불필요.
- **Next single feature:** 미선정. 다음 새 요청에서 남은 품질 범위 하나를 선택한다. 사용자 평가와 공개 배포는 기존 순서를 유지한다.
- **First files to inspect next session:** AGENTS.md·AI_PROGRESS·AI_REMAINING·AI_CHAT_QUALITY_BACKLOG·AI_CHAT_F03E_2026-12-13.md, ChatRouter/ChatHistoryStore·RecommendationProvenance/RecommendationCriteria·관련 복합/비공개 회귀·위 합성 전후 JSON/Promptfoo human-review.csv.

- **Current phase / status:** 2026-12-13 KST. R05-B 채팅 전송 실패 구분·기록 확인 복구 하나를 완료했다. 사용자 품질 평가는 사용자 요청에 따라 추후 재개하며 의미/스타일/스포일러를 통과 처리하지 않는다.
- **Completed in this session:** 실제 프런트 클라이언트의 합성7사례로 JSON/SSE 형식 오류·완료 전 종료·통신 거부가 공통 연결 안내로 합쳐지는 경계를 확인했다. 기존 Fetch/Axios·SSE/AbortController를 재사용해 원인을 단정하지 않는 코드/안내를 구분하고, 실패 뒤 기존 메시지 GET으로 저장 기록을 확인하는 버튼을 추가했다. 자동 생성 재전송 없이 초안·중복 차단·계정 전환을 유지한다.
- **Files changed:** 프런트 제품3(chatApi/chatStream/ChatPage)·테스트3·백엔드 문서4(새 AI_CHAT_R05B_2026-12-13 포함). 백엔드 Java/테스트·API·pom·Java17/Boot4.0.0/openai-java4.105.0·프런트 package/lock 유지. Eclipse 문서4개만 동기화·기존3원본 target/chat-r05b-20261213/backups 보관·문서 SHA와 양쪽 Java각396개 불변 확인. 설정·비밀·launch·프런트/빌드 결과는 복사하지 않았다.
- **Tests run and results:** 프런트 CI=true npm test -- --watchAll=false --runInBand --json --outputFile=<작업 폴더>/frontend-tests.json: 13 suites/120(기존107+새13) PASS/실패0/skip0. CI=true npm run build: Compiled successfully/종료0. 첫119/120은 새 테스트 adapter의 mock spy 설정 누락1개였고 설정만 수정한 뒤 전체 재통과, 초기 JSON 보존. Node VM/가짜 Fetch·Axios의 동일7사례 전후 PASS. 새 검사는 wire/오류·안전/무재시도10·실제 React 기록 복구/GET 재확인/계정 격리3. 백엔드 제품 변경이 없어 Java/HTTP/Promptfoo는 재실행하지 않았고, 직전 양쪽504/HTTP60/Promptfoo80 결과의 현재 입력 SHA 일치를 확인했다. 증거는 target/chat-r05b-20261213/comparison-synthetic.json 및 verification-result.json.
- **Decisions / assumptions verified:** 전송 결과 불명과 저장 실패를 구분하며 원문 예외/본문/토큰을 표시·로그하지 않는다. HTTP/401·원래 토큰 취소·65초/취소5초·SSE1MiB/이벤트512KiB·검증 완료 전 미표시·기존 서버 보안/조건/ID·도구/호출 상한 유지. 실제 OpenAI/count/TMDB·운영 DB·새 과금/예약0, 기존 승인/핀/잠금/예약/보류·청구 UNKNOWN 보존.
- **Open issues / blockers:** 사용자가 보고한 전송 실패의 실제 원인은 UNCONFIRMED이며 인터넷/순서 참조/서버 장애로 확정하지 않는다. 실제 브라우저 장애/운영 복구·모델 품질은 미검증이다. 빌드의 기존 Node/caniuse-lite 안내는 남기고 의존성은 갱신하지 않았다. 앱/IDE 재시작·공개 배포 없음. 프런트 반영 후 브라우저 새로고침 필요, 이번 변경만을 위한 백엔드 재실행은 불필요하다.
- **Next single feature:** 미선정. 다음 새 요청에서 남은 품질 범위 하나를 선택한다. 사용자 평가는 추후 재개하며 공개 배포는 품질 정리 뒤 마지막 단계다.
- **First files to inspect next session:** AGENTS.md·AI_PROGRESS·AI_REMAINING·AI_CHAT_QUALITY_BACKLOG·AI_CHAT_R05B_2026-12-13.md, 프런트 chatApi/chatStream/ChatPage와 회귀·위 증거, 서버 ConversationStreams/ChatDiagnostics(원 장애 진단이 필요한 경우). 추가 실제 호출은 기존 승인·비용 범위부터 확인한다.

- **Current phase / status:** 2026-12-12 KST. 최신 기록/백로그에서 F04-B 작품 순서 참조의 재질문 개선 하나를 선택해 구현·회귀·Eclipse 동기화를 완료했다.
- **Completed in this session:** 이미 지정한 답변의 서버 공개 슬롯 수로 유효 순서를 안내한다. 범위 밖/모호한 상세 요청에 불필요한 제목·ID 재입력을 줄이고, 재질문에는 새 작품 슬롯을 부여하지 않는다. 정정 요청은 원래 답변의 현재 turn offset으로 다시 검증한다.
- **Files changed:** 제품 Java2(ChatRouter/OpenAiClient)·기존 테스트4·고정 선택기1·문서4(새 AI_CHAT_F04B_2026-12-12 포함). Java17/Boot4.0.0/openai-java4.105.0/pom·의존성·API/DB·React 유지. Eclipse11파일 선택 동기화·기존10원본 target/chat-f04b-20261212/backups·양쪽 SHA/manifest·무관한 Java390개 보존. 설정·비밀·launch·생성 결과는 복사하지 않았다.
- **Tests run and results:** 양쪽 python -B scripts/check_chat_streams.py PASS: 제품139/테스트257소스 Java17 컴파일·JUnit504(기존492+관련 기존4+새8)/실패0/skip0·JWT/HTTP/SSE26요청60 assertion. 작업본cafce562341647ab87587f23910a7a7f/Eclipse98c6c5f4ce29462abb7835866b72810b(각 target/chat-sse-20261211/runs). 숨긴 후보 거부 테스트의 안내 기대1개만 새 공개 수/없는 순서 안내로 강화하고 무조회·권한 검증은 유지했다. F06 양쪽40사례60턴/HTTP201요청·Promptfoo80건 PASS: 044bb2ba8895476986cdfce7a33678e2/579ed2ca3e3641c3a4780209d224a976(각 target/chat-comparison-20261211/runs). 같은 입력 전후는 유효 범위 안내false→true/제목·ID 요구true→false·분류1/조회0/새슬롯0 동일. 코드/결과 SHA는 target/chat-f04b-20261212/comparison-synthetic.json에 연결했다.
- **Decisions / assumptions verified:** 본문/비공개 목록을 파싱하거나 지정 turn을 건너뛰지 않는다. 복합 선실행·외부 개인화 권한 차단·ID/출처/조건/소유권·방 격리·원자성/기존 예산 유지. 추가 DB/도구/모델 호출 없음. 실제 OpenAI/count/TMDB·운영 DB·새 과금/예약0, 기존 승인/핀/잠금/예약/보류·청구 UNKNOWN 보존.
- **Open issues / blockers:** 자동 검사 차단 없음. 실제 모델 의미/스타일/스포일러·정정 표현 이해는 UNJUDGED/PENDING_USER. 대상 미지정 CLARIFY의 의미 추정·장기 참조 상태는 범위 밖이다. 앱 재시작 없음. Eclipse F5 후 백엔드 중지/재실행 필요, IDE 재시작 불필요.
- **Next single feature:** 미선정. 새 요청에서 재현된 실패 하나나 남은 선택 범위를 정한다. 공개 배포는 품질 정리 뒤 마지막 단계다.
- **First files to inspect next session:** AGENTS.md·AI_PROGRESS·AI_REMAINING·AI_CHAT_QUALITY_BACKLOG·AI_CHAT_F04B_2026-12-12.md, ChatRouter 참조/복구·OpenAiClient·관련 회귀와 위 합성 전후 JSON/Promptfoo human-review.csv.

- **Current phase / status:** 2026-12-12 KST. 최신 F05-C/백로그에서 F05-D 주제 기반 외부 후보의 표시 요청 연결 하나를 선택해 구현·합성 회귀·Eclipse 동기화를 완료했다. 새 모델/임베딩·공개 배포는 시작하지 않았다.
- **Completed in this session:** 카탈로그0건의 일반 추천에서 표시 계획 때문에 기존 TMDB 주제/배경 탐색을 건너뛰던 경계를 재현했다. 기존 ResponsePresentation·현재 검색어/조건 검사·discover/연결 인용·v3 상태를 재사용해 조건 검증 뒤 min(2,count)만 표시/참조 저장한다. 짧은 줄거리·원문/연결 인용 생략·미달 안내를 적용하며 개인정보/카탈로그 이유 권한을 만들지 않는다.
- **Files changed:** 제품 Java3(ChatRouter/ExternalDiscoveryEnrichment/OpenAiClient)·기존 테스트3·고정 선택기1·문서4(새 AI_CHAT_F05D_2026-12-12 포함). Java17/Boot4.0.0/openai-java4.105.0/pom·의존성·DB·공개 API/JSON·React 유지. 대상 지침/차이·원본 SHA 확인 후 Eclipse11파일 선택 동기화·기존10원본 target/chat-f05d-20261212/backups 보관·양쪽 SHA/manifest·무관한 기존 Java390개 보존. 설정·비밀·launch·생성 결과는 복사하지 않았다.
- **Tests run and results:** 양쪽 python -B scripts/check_chat_streams.py PASS: 제품139/테스트257소스 Java17 컴파일, JUnit492(기존482+관련 기존1+새9)/실패0/skip0, JWT/HTTP/SSE26요청60 assertion. 작업본7f4e8ac4b2104db2aeefdbb2d2ee4be1/Eclipsea5ac6a87c1884ea9994836d35850fe6e(각 target/chat-sse-20261211/runs). 새9개는 단위/라우터5·실제 H2 상태/숨긴 슬롯/권한/조건/위조·취소4. 첫 양쪽491통과/1실패는 기존 F05-C 상세 경계의 불필요한 provider 조회를 발견한 결과다. provider 준비를 일반 RECOMMEND에만 제한해 제품 수정했으며 기존 기대값은 유지하고 초기 로그/결과를 보존했다. F06 양쪽40사례60턴/HTTP201요청·Promptfoo80건 PASS: 작업본53cf896733d547d69fcf87d82fef1ee6/Eclipsed00f049e2c684e6c8aed8c636737519f(각 target/chat-comparison-20261211/runs). 같은 입력 전후 mock은 탐색/외부 참조0→1·분류1회/조건 상태/카탈로그ID0/원문 미노출 동일, target/chat-f05d-20261212/comparison-synthetic.json에 코드/결과 SHA 연결.
- **Decisions / assumptions verified:** 표시 편수는 조건 적용 뒤에 제한하며 표시한 외부 참조만 이력에 저장한다. 현재 USER 출처/해제 조건·실제 ID/외부 식별/소유권·방 격리·원자성 유지. 이번 입력의 차단된 탐색0→1이며 기존 검색1+최대2상세/공유 TMDB3회·여유5초·재시도 없음 유지. 추가 분류/생성 없음. 조건8/최근12/12000자·방200메시지·후보12/도구3/웹1·시간/출력/비용 상한 유지. 실제 OpenAI/count/TMDB·새 과금/예약·운영 DB 접근0, 이전 승인/핀/잠금/예약/보류·청구 UNKNOWN 보존.
- **Open issues / blockers:** 자동 검사 차단 없음. 실제 모델 의미/스타일/스포일러는 UNJUDGED/PENDING_USER. 원문 생략은 의미적 스포일러 판정이 아니다. 외부 후보는 카탈로그 카드/개인 추천 이유가 아니며 현재 시청 가능 여부도 미확인이다. 명시적 사실 조사·복합 표시/별도 장기 상태는 이번 범위 밖이다. 실행 중 앱 재시작 없음. Eclipse F5 후 백엔드 중지/재실행 필요, IDE 재시작 불필요.
- **Next single feature:** 미선정. 새 요청에서 재현된 품질 실패 하나나 남은 선택 범위를 정한다. 공개 배포는 품질 정리 뒤 마지막 단계다.
- **First files to inspect next session:** AGENTS.md·AI_PROGRESS·AI_REMAINING·AI_CHAT_QUALITY_BACKLOG·AI_CHAT_F05D_2026-12-12.md, ChatRouter/ExternalDiscoveryEnrichment/ResponsePresentation·관련 주제 탐색/이력 회귀와 합성 전후 JSON/Promptfoo human-review.csv. 실제 모델 평가 요청이면 기존 승인과 신규 범위/가격/핀/누적 비용을 먼저 구분한다.

- **Current phase / status:** 2026-12-12 KST. 최신 F05-B/백로그에서 F05-C 최초 제목 탐색의 표시 요청 연결 하나를 선택해 구현·합성 회귀·Eclipse 동기화를 완료했다. 새 모델/임베딩·공개 배포는 시작하지 않았다.
- **Completed in this session:** 카탈로그0건의 최초 제목 DETAIL에서 표시 계획이 있으면 기존 TMDB 제목 탐색을 건너뛰던 경계를 재현했다. ChatRouter 연결 조건과 기존 단일 분류 지침만 보완하고 lookupTitle/전체 제목·유형·연도/안전한 외부 식별 및 F05-B 표시 렌더러를 재사용했다. count1도 동명 후보2개를 임의로 선택하지 않는다.
- **Files changed:** 제품 Java2(ChatRouter/OpenAiClient)·기존 테스트3·고정 선택기1·문서4(새 AI_CHAT_F05C_2026-12-12 포함). Java17/Boot4.0.0/openai-java4.105.0/pom·의존성·DB·공개 API/JSON·React 유지. 대상 지침/차이·원본 SHA 확인 후 Eclipse10파일 선택 동기화·기존9원본 target/chat-f05c-20261212/backups 보관·양쪽 SHA/manifest·무관한 기존 Java391개 보존. 설정·비밀·launch·생성 결과는 복사하지 않았다.
- **Tests run and results:** 양쪽 python -B scripts/check_chat_streams.py PASS: 제품139/테스트257소스 Java17 컴파일, JUnit482(기존464+관련 기존10+새8)/실패0/skip0, JWT/HTTP/SSE26요청60 assertion. 작업본435f1678ec404198a9815c7ff16fd76b/Eclipse713bd9ee33fc4cabad809b9ed8178b92(각 target/chat-sse-20261211/runs). 새8개는 라우터/제목 검증4·실제 H2 최초/후속·동명·권한/현재 출처·취소/조회 불가4이며 기존 fixture/예상 결과 변경 없음. F06 양쪽40사례60턴/HTTP201요청·Promptfoo80건 PASS: 작업본12ec4296ceed4b59866d3e33009ed80d/Eclipse68d720a1079c42e98825e196fe9d1a78(각 target/chat-comparison-20261211/runs). 같은 입력 전후 mock은 제목 탐색/외부 참조0→1·분류1회/카탈로그ID0/원문 미노출 동일이며 target/chat-f05c-20261212/comparison-synthetic.json에 코드/결과 SHA 연결.
- **Decisions / assumptions verified:** 표시 옵션과 작품 선택/검색 조건을 분리하고, 등록 카탈로그 우선·전체 제목/현재 USER 인용·소유권/방 격리·외부 참조·원자성을 유지했다. 이번 입력의 차단된 검색은0→1이며 기존 검색1+최대2상세/공유 TMDB3회·완료 여유5초·재시도 없음은 유지한다. 추가 분류/생성 없음. 조건8/최근12/12000자·방200메시지·후보12/도구3/웹1·시간/출력/비용 상한 유지. 실제 OpenAI/count/TMDB·새 과금/예약·운영 DB 접근0, 이전 승인/핀/잠금/예약/보류·청구 UNKNOWN 보존.
- **Open issues / blockers:** 자동 검사 차단 없음. 실제 모델 의미/스타일/스포일러는 UNJUDGED/PENDING_USER. 최초 제목 탐색도 표시 요청을 적용하지만 명시적 외부 사실 조사는 기존 사실 경로를 유지한다. 표시 선택 있는 주제 기반 외부 추천·별도 장기 조건 상태/복합 표시는 이번 범위 밖이다. 실행 중 앱 재시작 없음. Eclipse F5 후 백엔드 중지/재실행 필요, IDE 재시작 불필요.
- **Next single feature:** 미선정. 새 요청에서 재현된 품질 실패 하나나 남은 선택 범위를 정한다. 공개 배포는 품질 정리 뒤 마지막 단계다.
- **First files to inspect next session:** AGENTS.md·AI_PROGRESS·AI_REMAINING·AI_CHAT_QUALITY_BACKLOG·AI_CHAT_F05C_2026-12-12.md, ChatRouter/OpenAiClient·ExternalDiscoveryEnrichment/TmdbTitleQuery·관련 제목/이력 회귀와 합성 전후 JSON/Promptfoo human-review.csv. 실제 모델 평가 요청이면 기존 승인과 신규 범위/가격/핀/누적 비용을 먼저 구분한다.

- **Current phase / status:** 2026-12-12 KST. 최신 기록/백로그에서 F05-B TMDB 외부 작품 후속 상세의 표시 요청 적용 하나를 선택해 구현·합성 회귀·Eclipse 동기화를 완료했다. 새 모델/임베딩·공개 배포는 시작하지 않았다.
- **Completed in this session:** 서버 외부 참조의 DETAIL이 표시 계획을 무시하며 원문을 출력하는 경계를 재현했다. 기존 ResponsePresentation·안전한 TMDB 표시/시각·인물 목록을 재사용해 PLOT/brief/spoilerFree를 적용하고, REASONS는 외부 개인별 적합성 미확인을 명시한다. 현재 인용을 검증한 같은 분류 계획을 사용하고 웹 조사 권한으로 확장하지 않는다. 표시 계획 없는 기존 사실/보강 경로는 유지한다.
- **Files changed:** 제품 Java2(ExternalDiscoveryEnrichment/OpenAiClient)·기존 테스트3·문서4(새 AI_CHAT_F05B_2026-12-12 포함). Java17/Boot4.0.0/openai-java4.105.0/pom·의존성·DB·공개 API/JSON·React 유지. 대상 지침/차이·원본 SHA 확인 후 Eclipse9파일 선택 동기화·기존8원본 target/chat-f05b-20261212/backups 보관·양쪽 SHA/manifest·무관한 기존 Java391개 보존. 설정·비밀·launch·생성 결과는 복사하지 않았다.
- **Tests run and results:** 양쪽 python -B scripts/check_chat_streams.py PASS: 제품139/테스트257소스 Java17 컴파일, JUnit464(기존454+새10)/실패0/skip0, JWT/HTTP/SSE26요청60 assertion. 작업본ee317b8bd79c4bff99eb948db3075c4d/Eclipse5bf9bb1af36849288c123d69c651c705(각 target/chat-sse-20261211/runs). 새10개는 표시/식별·웹 비승인 단위6·실제 H2 이력/권한/격리/취소3·SDK 단일 분류1이며 기존 fixture/예상 결과 변경 없음. F06 양쪽40사례60턴/HTTP201요청·Promptfoo80건 PASS: 작업본fd7fc585edbe4d06b7624ee887d81de4/Eclipse85ad120f93884882b4773da33f26350f(각 target/chat-comparison-20261211/runs). 같은 입력 전후 mock은 원문 노출true→false·782→239 code point/참조1·출처·상세 조회1회 유지이며 target/chat-f05b-20261212/comparison-synthetic.json에 코드/결과 SHA 연결.
- **Decisions / assumptions verified:** 기존 표시 계획·정확한 현재 USER 인용·서버 슬롯/외부 식별과 소유권·원자적 이력을 재사용했다. 외부 자료는 catalogGrounded=false/contentIds=[]·서버 참조1개, 개인 프로필/카탈로그 이유 권한을 만들지 않는다. 조건8/최근12/12000자·방200메시지·후보12/도구3/TMDB3/웹1·시간/출력/비용 상한 유지, 추가 SQL/모델/외부 조회 없음. 실제 OpenAI/count/TMDB·새 과금/예약·운영 DB 접근0, 이전 승인/핀/잠금/예약/보류·청구 UNKNOWN 보존.
- **Open issues / blockers:** 자동 검사 차단 없음. 실제 모델 의미/스타일/스포일러는 UNJUDGED/PENDING_USER. 원문 생략은 의미적 스포일러 판정이 아니다. 명시적 출연진/감독/OTT/관람평/흥행 사실은 기존 사실 경로, 최초 제목 탐색/외부 추천의 표시 계획 차단·별도 장기 조건 상태는 이번 범위 밖이다. 실행 중 앱 재시작 없음. Eclipse F5 후 백엔드 중지/재실행 필요, IDE 재시작 불필요.
- **Next single feature:** 미선정. 새 요청에서 재현된 품질 실패 하나나 남은 선택 범위를 정한다. 공개 배포는 품질 정리 뒤 마지막 단계다.
- **First files to inspect next session:** AGENTS.md·AI_PROGRESS·AI_REMAINING·AI_CHAT_QUALITY_BACKLOG·AI_CHAT_F05B_2026-12-12.md, ExternalDiscoveryEnrichment/ResponsePresentation·ChatRouter/OpenAiClient·관련 외부 상세 회귀·합성 전후 JSON/Promptfoo human-review.csv. 실제 모델 평가 요청이면 기존 승인과 신규 범위/가격/핀/누적 비용을 먼저 구분한다.

- **Current phase / status:** 2026-12-12 KST. 최신 기록/백로그에서 R02-B 줄거리 뒤쪽 근거의 검색 누락 개선 하나를 선택해 구현·합성 회귀·Eclipse 동기화를 완료했다. 임베딩/새 모델·공개 배포는 시작하지 않았다.
- **Completed in this session:** TOPIC/SETTING의 SQL 필수 조건과 후보가 앞400 code point만 보며 뒤쪽 근거를 누락하는 경계를 재현했다. SQL은 저장 필드 한도2000까지 검사하고, 제공자 뷰는 JDK17 BreakIterator로 모든 필수 주제/배경 근거를 담는 연속 원문 문장 구간400 이내로 선택한다. 검색·get_content·최종 snapshot·저장 조건에 근거한 단일/묶음 추천 이유에 같은 투영을 적용한다. 문장 재작성/분산 근거 이어붙이기·필수 조건 완화는 없다.
- **Files changed:** 제품 Java6(새 CatalogExcerpt 포함)·테스트4(새 CatalogExcerptTest 포함)·고정 선택기1·문서4(새 AI_CHAT_R02B_2026-12-12 포함). Java17/Boot4.0.0/openai-java4.105.0/pom·의존성·DB·공개 API/JSON·React 유지. 원본 SHA/대상 지침·차이 확인 후 Eclipse15파일 선택 동기화·기존12원본 target/chat-r02b-20261212/backups 보관·양쪽 SHA/manifest·무관한 기존 Java386개 보존. 설정·비밀·launch·생성 결과는 복사하지 않았다.
- **Tests run and results:** 양쪽 python -B scripts/check_chat_streams.py PASS: 제품139/테스트257소스 Java17 격리 컴파일, JUnit454(기존444+새10)/실패0/skip0, JWT/HTTP/SSE26요청60 assertion. 작업본86523887c06049d996f84e116b03d2bf/Eclipse2a8adfc9c1ec44b78414164dd5c8d00f(각 target/chat-sse-20261211/runs). 첫 전체449통과/새 H2 5실패는 SQL 앞400자 제품 경계를 발견한 결과이며 SQL 수정 후 집중97 PASS, 초기 결과 보존. 기존 도구1개 stub만 새 overload로 맞췄고 예상 결과 유지. F06 양쪽40사례60턴/HTTP201요청·Promptfoo80건 PASS: 작업본cb9baaae25e94108b9420159d4f0908f/Eclipse313ed9d28df049f3b2abe7cc2b707e69(각 target/chat-comparison-20261211/runs). 같은 입력 전후 mock의 후보0→1/원문396자·상세 조회1회 동일, H2 구형 SQL0건→실제 회수1건·시간 필터 유지. target/chat-r02b-20261212/comparison-synthetic.json에 코드/결과 SHA 연결.
- **Decisions / assumptions verified:** 기존 리터럴 조건·실제 Content ID/인용·최신 DB snapshot·저장 provenance/소유권·실패 원자성·F05 표시를 재사용했다. USER 출처/조건8·최근12/12000자·방200메시지·후보12/줄거리400자·도구3/TMDB3/웹1·요청/시간/출력 상한 유지. 추가 SQL/모델/외부 호출 없음. 실제 OpenAI/count/TMDB·새 과금/예약·운영 DB 접근0, 이전 승인/핀/잠금/예약/보류·청구 UNKNOWN 보존.
- **Open issues / blockers:** 자동 검사 차단 없음. 실제 모델 관련성/스타일/스포일러·운영 recall/지연은 UNJUDGED/PENDING_USER. 단어 일치는 주제 중심성 인증이 아니며2000자 밖 legacy·한400자 구간에 안 담기는 분산 근거는 여전히 제외될 수 있다. 실행 중 앱 재시작 없음. Eclipse F5 후 백엔드 중지/재실행 필요, IDE 재시작 불필요.
- **Next single feature:** 미선정. 다음 새 요청에서 재현된 품질 실패 하나나 남은 선택 범위를 정한다. 공개 배포는 품질 정리 뒤 마지막 단계다.
- **First files to inspect next session:** AGENTS.md·AI_PROGRESS·AI_REMAINING·AI_CHAT_QUALITY_BACKLOG·AI_CHAT_R02B_2026-12-12.md, CatalogExcerpt/RecommendationCriteria/CatalogRetriever·CatalogRecommendations/ChatRouter·관련 회귀와 합성 전후 JSON/Promptfoo human-review.csv. 실제 모델 평가 요청이면 기존 승인과 신규 범위/가격/핀/누적 비용을 먼저 구분한다.

- **Current phase / status:** 2026-12-12 KST. 최신 F03-C/백로그에서 F03-D 최신 탐색 필터 조건 상태 유지 하나를 선택해 구현·합성 회귀·Eclipse 동기화 완료했다. 새 장기 기억/모델·임베딩·공개 배포는 시작하지 않았다.
- **Completed in this session:** NEW/RESET TRENDING 뒤 상태가 없어 과거 조건이 수용되는 경로를 재현했다. 현재 질문을 검증한 지원 필터의 정상/부분/0건/도구가 보고한 조회 불가 안내에도 기존 v3 조건 전용 상태를 보존한다. 미지원/위조/충돌·예외/취소는 새 상태를 저장하지 않는다. 기존4인자 호출은 현재 질문을 추정하지 않는 호환 경로로 유지한다. day/week·탐색 의도는 자동 승계하지 않고 현재 USER 인용을 계속 요구한다.
- **Files changed:** 제품 Java2(ChatRouter/ExternalDiscoveryEnrichment)·기존 테스트 Java2·문서4(새 AI_CHAT_F03D_2026-12-12 포함). Java17/Boot4.0.0/openai-java4.105.0/pom·의존성·DB 열/저장 버전·공개 API/JSON·React 유지. 대상/상위 지침·차이/원본 SHA 확인 후 Eclipse8파일 선택 동기화·기존7원본 대상 target/chat-f03d-20261212/backups 보관·양쪽 SHA/manifest·무관한 Java390개/기존 비채팅 변경을 보존했다. 설정·비밀·launch·생성된 결과는 복사하지 않았다.
- **Tests run and results:** 양쪽 python -B scripts/check_chat_streams.py PASS: 제품138/테스트256소스 Java17 격리 컴파일, 고정 JUnit444(기존437+새7) PASS/실패0/skip0, JWT/HTTP/SSE26요청60 assertion PASS. 작업본 runs/ba64ee1037514f708c7cbbc3267d3dd4, Eclipse runs/1a99839d7022439dbc32e58e5d0c729b(각 target/chat-sse-20261211 아래). 새7개는 정상/0건/조회 불가·무추정 호환/거부 경로3·실제 H2 NEW/RESET/외부 상세·취소/방/소유권4이며 기존 fixture를 변경하지 않았다. F06도 양쪽40사례60턴/HTTP201요청·Promptfoo80건 PASS: 작업본3a30d41dbba94574a65e745f8f61a553/Eclipse0e20e03b99a64bbfb838ac390446af21(각 target/chat-comparison-20261211/runs). 전후 재현은 상태 보존false→true/과거 조건 수용true→false·분류/탐색 각1회/카탈로그ID0/외부슬롯1 동일이며 작업본 target/chat-f03d-20261212/comparison-synthetic.json에 코드/결과 SHA를 묶었다.
- **Decisions / assumptions verified:** 기존 v3·모델용 상태/원문 이력 분리·타입별 참조/원자적 저장·TMDB 검증 경계를 재사용했다. 필터 상태는 작품 사실/카탈로그 ID/개인 근거가 아니며 catalogGrounded=false/contentIds=[]를 유지한다. JWT/소유권·현재 USER 출처·필수 조건/실제 ID·근거/최종 검증·원자성, 최근12/12000자·조건8/방200메시지·후보12/도구3/TMDB3/웹1·요청/시간/출력 토큰 상한 유지. 추가 SQL/분류/생성/TMDB 호출 없음. 이전 유료 승인/핀/잠금/예약/보류·청구 UNKNOWN 보존, 실제 OpenAI/count/TMDB·새 과금/예약·운영 DB 접근0.
- **Open issues / blockers:** 자동 검사 차단 없음. 실제 모델 의미/스타일/스포일러·운영 품질은 UNJUDGED/PENDING_USER이며 개발 선행 조건으로 두지 않는다. 제목 탐색/외부 DETAIL·복합의 새 상태 생성,6턴 밖 별도 장기 상태·탐색 객체 없는 기존 안내는 추가하지 않았다. 보고된 도구 상태 안내와 예외 중단을 구분하며 후자는 미저장이다. 실행 중 앱 재시작 없음. Eclipse F5 후 백엔드 중지/재실행 필요, IDE 재시작 불필요.
- **Next single feature:** 미선정. 다음 새 요청에서 재현된 품질 실패 하나나 남은 선택 범위를 정하며 자동 착수하지 않는다. 공개 배포는 품질 정리 뒤 마지막 단계로 남긴다.
- **First files to inspect next session:** AGENTS.md·AI_PROGRESS·AI_REMAINING·AI_CHAT_QUALITY_BACKLOG·AI_CHAT_F03D_2026-12-12.md, ChatRouter/ExternalDiscoveryEnrichment·TrendingDiscovery/RecommendationCriteria·관련 후속 회귀·위 합성 전후 JSON/Promptfoo human-review.csv. 실제 모델 평가 요청이면 기존 한 번 승인과 신규 범위/가격/핀/누적 비용을 먼저 구분한다.

- **Current phase / status:** 2026-12-12 KST. 최신 F03-B/백로그의 남은 경계에서 F03-C TMDB 외부 후보 전환의 조건 상태 유지 하나를 선택해 구현·합성 회귀·Eclipse 동기화 완료했다. 새 장기 기억/모델·임베딩·공개 배포는 시작하지 않았다.
- **Completed in this session:** 카탈로그0건의 v3 체크포인트가 외부 응답으로 교체되며 사라져 과거 조건이 수용되는 경로를 재현했다. 현재 질문/전체 검증 조건·planned/충돌 없음이 일치하는 conditionOnly 상태만 외부 참조와 함께 전달한다. 기존 v3/외부 wire1·같은 기록 트랜잭션·제한된 AiMessage 투영을 재사용한다. 작품/개인 근거·카탈로그 ID/grounding·USER 역할과의 혼합은 계속 차단한다. 외부 ID를 카탈로그 이유/개인 반응/ONLY_LAST 권한으로 사용하지 않으며 과거 검색어만의 새 TMDB 탐색도 허용하지 않는다.
- **Files changed:** 제품 Java5(RecommendationProvenance/ChatMessage/ChatResponse/AiMessage/ExternalDiscoveryEnrichment)·기존 테스트 Java3·고정 선택기1·문서4(새 AI_CHAT_F03C_2026-12-12 포함). Java17/Boot4.0.0/openai-java4.105.0/pom·의존성·DB 열·공개 JSON/API·React 유지, 내부 조합 검증만 확장. 대상/상위 지침·차이/원본 SHA 확인 후 Eclipse13파일 선택 동기화·기존12원본 대상 target/chat-f03c-20261212/backups 보관·양쪽 SHA/manifest·무관한 Java386개/기존 비채팅 변경을 보존했다. 설정·비밀·launch·생성된 결과는 복사하지 않았다.
- **Tests run and results:** 양쪽 python -B scripts/check_chat_streams.py PASS: 제품138/테스트256소스 Java17 격리 컴파일, 고정 JUnit437(기존412+관련 기존17+새8) PASS/실패0/skip0, JWT/HTTP/SSE26요청60 assertion PASS. 작업본 runs/a485136774bb4c07b4b9b2813121f385, Eclipse runs/3327e966eab5438faa4d0008a9dff365(각 target/chat-sse-20261211 아래). 새8개는 경계/비노출2·현재 상태 전달/거부2·실제 H2 조건/상세·취소/격리/권한4이며 기존 외부17개 fixture를 바꾸지 않았다. 첫433통과/4실패는 새 Mockito fixture 재설정 문제로 테스트만 수정하고 집중28 PASS 후 양쪽 전체 통과했다. 초기 결과와 집중28 PASS 로그/인자는 target/chat-f03c-20261212 및 상세 문서에 보존했다. F06도 양쪽40사례60턴/HTTP201요청·Promptfoo80건 PASS: 작업본56f124d794ae42d39a5d62b90d9bfa95/Eclipse65bc6649ab1c4a90b2d236706d892220(각 target/chat-comparison-20261211/runs). 같은 입력 전후는 상태 보존false→true/과거 조건 수용true→false·탐색1회/카탈로그ID0/외부슬롯1 동일이며 작업본 target/chat-f03c-20261212/comparison-synthetic.json에 코드/결과 SHA를 묶었다.
- **Decisions / assumptions verified:** 기존 history/model memory 분리·조건 전용 v3·타입별 참조·TMDB 읽기/검증 경계를 재사용했다. 조건 상태는 작품 근거/개인 점수/카탈로그 ID 권한이 아니며 공개 응답은 catalogGrounded=false/contentIds=[]다. JWT/소유권·현재 USER 출처·필수 조건/실제 ID·근거/최종 검증·원자성, 최근12/12000자·조건8/방200메시지·후보12/도구3/TMDB3/웹1·요청/시간/출력 토큰 상한 유지. 추가 SQL/SDK/TMDB 호출 없음. 이전 유료 승인/핀/잠금/예약/보류·청구 UNKNOWN 보존, 실제 OpenAI/count/TMDB·새 과금/예약·운영 DB 접근0.
- **Open issues / blockers:** 자동 검사 차단 없음. 보존 대상은 기존 체크포인트가 있는 카탈로그→외부 supplement다. 최초 TRENDING/제목 탐색·외부 DETAIL의 새 조건 상태 생성, 복합/6턴 밖 장기 상태는 추가하지 않았다. 실제 모델 의미/스타일/스포일러·운영 품질은 UNJUDGED/PENDING_USER이며 개발 선행 조건으로 두지 않는다. 실행 중 앱 재시작 없음. 새 내부 조합 검증 반영을 위해 Eclipse F5 후 백엔드 중지/재실행 필요, IDE 재시작 불필요.
- **Next single feature:** 미선정. 다음 새 요청에서 재현된 품질 실패 하나나 남은 선택 범위를 정하며 자동 착수하지 않는다. 공개 배포는 품질 정리 뒤 마지막 단계로 남긴다.
- **First files to inspect next session:** AGENTS.md·AI_PROGRESS·AI_REMAINING·AI_CHAT_QUALITY_BACKLOG·AI_CHAT_F03C_2026-12-12.md, ExternalDiscoveryEnrichment와 상태/메시지 경계·ChatHistoryStore/RecommendationCriteria·관련 후속 회귀·위 합성 전후 JSON/Promptfoo human-review.csv. 실제 모델 평가 요청 시 기존 한 번 승인과 신규 범위/가격/핀/누적 비용을 먼저 구분한다.

- **Current phase / status:** 2026-12-12 KST. 최신 기록/백로그에서 재현 가능한 F03-B 후보·선택0건의 조건 상태 유지 하나를 선택해 구현·합성 회귀·Eclipse 동기화 완료했다. 장기 기억 전체·임베딩/모델 전환·공개 배포는 시작하지 않았다.
- **Completed in this session:** RESET 뒤 선택0건에서 새 상태가 없어 오래된 조건이 수용되는 기존 동작을 재현했다. CatalogRecommendations의 유효 planned 카탈로그 후보/선택0건 경로에서 기존 LOB에 조건 전용 v3(request/conditions·works=[]·positiveHistory=null)를 저장한다. v1/v2의 작품 근거/엄격 검증은 유지하고, 최신 빈/부분/새 상태로 과거 조건 부활을 거부한다. 같은 원자적 저장·AiMessage 공개 조건 투영·기존 서버 조건/ID 검증을 재사용하며 예외에는 새 상태를 저장하지 않는다. ID/개인 점수/작품 사실을 만들거나 조건을 완화하지 않는다.
- **Files changed:** 제품 Java2(RecommendationProvenance/CatalogRecommendations)·기존 테스트 Java2·고정 선택기1·문서4(새 AI_CHAT_F03B_2026-12-12 포함). Java17/Boot4.0.0/openai-java4.105.0/pom·의존성·공개 API/DTO·DB 열/React 유지, 내부 저장 v3만 추가. 대상 지침/차이/원본 SHA 확인 후 Eclipse9파일 선택 동기화·기존8원본 대상 target/chat-f03b-20261212/backups 보관·양쪽 SHA/manifest·무관한 Java390개/기존 비채팅 변경을 보존했다. 설정·비밀·launch·생성된 결과는 복사하지 않았다.
- **Tests run and results:** 양쪽 python -B scripts/check_chat_streams.py PASS: 제품138/테스트256소스 Java17 격리 컴파일, 고정 JUnit412(기존394+관련 기존 provenance11+새7) PASS/실패0/skip0, JWT/HTTP/SSE26요청60 assertion PASS. 작업본 runs/04c1ec3e65124a46a6713aaae798b7c3, Eclipse runs/8aa0fc8a1f4042e0b04f279876dba3b2(각 target/chat-sse-20261211 아래). 새7개는 v3 형식/비노출/구형 엄격성2·실제 H2 RESET/NEW/부분 해제·원자성·방/소유권·개인화 상태5이며 구형11개 fixture를 변경하지 않았다. F06도 양쪽40사례60턴/HTTP201요청·Promptfoo80건 PASS: 작업본59c6e4158fdb43538df41b9dc289471f/Eclipse5be0e2007932449aa03048ecea13cdf7(각 target/chat-comparison-20261211/runs). 같은 입력 전후: 과거 조건 수용true→false/상태 저장false→true(v3), 선택1회/실제 외부0 동일. 코드/결과 SHA는 작업본 target/chat-f03b-20261212/comparison-synthetic.json.
- **Decisions / assumptions verified:** 기존 history/model memory 분리·검증 조건 저장·읽기/소유권/메시지 트랜잭션을 재사용했다. 조건 전용 기록은 작품 근거가 아니며 공개 ID/카드/개인 근거를 갖지 않는다. 기존 JWT/소유권·현재 USER 출처·필수 조건/실제 ID·근거/최종 DB 스냅샷·실패 원자성, 최근12/12000자·방200메시지·후보12/도구3/TMDB3/웹1·요청/시간/출력 토큰 상한 유지. 상태용 추가 SQL/모델 호출 없음. 기존 유료 승인/핀/잠금/예약/보류·청구 UNKNOWN을 보존했으며 실제 OpenAI/count/TMDB·추가 과금/예약·운영 DB 접근0.
- **Open issues / blockers:** 자동 검사 차단 없음. 모델 의미/스타일/스포일러·운영 품질은 UNJUDGED/PENDING_USER이며 개발 선행 조건으로 두지 않는다. 유효한 planned 단일 카탈로그의0건 복구 범위다. 재질문/legacy·외부 전환/복합의 새 상태 저장·6턴 밖 장기 기억은 기존 범위로 남긴다. 예외/취소에는 상태도 저장하지 않는다. 실행 중 앱 재시작 없음. 새 v3 지원 코드 반영을 위해 Eclipse F5 후 백엔드 중지/재실행 필요, IDE 재시작 불필요.
- **Next single feature:** 미선정. 다음 새 요청에서 재현된 품질 실패 하나나 남은 선택 범위를 정하며 자동 착수하지 않는다. 공개 배포는 품질 정리 뒤 마지막 단계로 남긴다.
- **First files to inspect next session:** AGENTS.md·AI_PROGRESS·AI_REMAINING·AI_CHAT_QUALITY_BACKLOG·AI_CHAT_F03B_2026-12-12.md, RecommendationProvenance/CatalogRecommendations·ChatHistoryStore/RecommendationCriteria·관련 상태/후속 회귀·위 합성 전후 JSON/Promptfoo human-review.csv. 실제 모델 평가 요청이면 기존 한 번 승인과 신규 범위/가격/소스 핀/누적 비용을 먼저 구분한다.

- **Current phase / status:** 2026-12-12 KST. 최신 R05/백로그를 검토해 C02의 제한된 하위 범위인 C02-A 긴 답변 뒤 후속 문맥 유지 하나를 선택·구현·합성 회귀·Eclipse 동기화 완료했다. C02 장기 기억 전체·C01/C03·공개 배포는 시작하지 않았다.
- **Completed in this session:** 기존 prepare가 긴 답변 때문에 직전 턴의 조건/공개 ID까지 버리는 문제를 같은 합성 입력으로 재현했다(문맥1개/조건 없음→3개/조건 유지, 최근 조회1회/외부 호출0 유지). 기존 비공개 스냅샷 제거 후 모델용 ASSISTANT 본문이2000자를 넘거나 남은 예산에 안 들어가면 전체 본문 생략 표식을 사용한다. 원문 USER/DB·UI 이력·공개 조건/ID 순서·외부 슬롯·서버 provenance는 유지하고 모델 비전달 개인 근거를 문자 예산에 더하지 않는다. 본문을 잘라 사실/부정을 만들거나 요약 모델을 추가하지 않는다.
- **Files changed:** 제품 Java1(ChatHistoryStore)·기존 테스트 Java2·문서4(새 AI_CHAT_C02A_2026-12-12 포함). Java17/Boot4.0.0/openai-java4.105.0/pom·의존성·API/DTO·DB 스키마·React 유지. 대상 지침/차이/원본 SHA 확인 후 Eclipse7파일 선택 동기화·기존6원본 대상 target/chat-c02a-20261212/backups 보관·양쪽 SHA/manifest·무관한 Java391개/기존 비채팅 차이를 보존했다. 설정·비밀·launch·런타임 결과는 복사하지 않았다.
- **Tests run and results:** 양쪽 python -B scripts/check_chat_streams.py PASS: 제품138/테스트256소스 Java17 격리 컴파일, 고정 JUnit394(기존388+새6) PASS/실패0/skip0, JWT/HTTP/SSE26요청60 assertion PASS. 작업본 runs/b282e051f4684d9693350892fcea839c, Eclipse runs/76450f946896439492cdd5c7e40fdf7e(각 target/chat-sse-20261211 아래). 새6개는 비공개 목록/큰 provenance·빈 조건/문자/emoji·외부 슬롯, 실제 H2 조건 유지/RESET/원자성·순서/위조/삭제/방·소유권을 검사했다. 기존 예산 검사1개 갱신. 첫393통과/1실패는 새 경계 fixture의 유지 가능한 오래된 턴 기대값 누락으로 테스트만 수정했고 양쪽 초기 결과를 보존했다. F06도 양쪽40사례60턴/HTTP201요청·Promptfoo80건 PASS: 작업본b2f954fe33084c23b401ad9929e05c9f/Eclipse68f497c5427f4f6ea89d023b42fb8a09(각 target/chat-comparison-20261211/runs). 같은 입력 전후 JSON/코드·결과 SHA는 작업본 target/chat-c02a-20261212/comparison-synthetic.json.
- **Decisions / assumptions verified:** LangChain4j 공식 Chat Memory의 history/model memory 분리 설계와 기존 JPA/AiMessage·조건/참조 구조·비공개 제거 코드를 재사용했다. 최근12메시지+현재 질문/12000자, 조회/모델/도구/TMDB/웹/시간/출력/요청 상한을 늘리지 않는다. 사용자 발화·메타데이터+표식조차 못 들어가면 완전한 턴 단위 중단을 유지한다. JWT/소유권·현재 USER 출처·실제 ID·조건/근거·원자적 저장·과거 유료 승인/핀/잠금/예약/보류·청구 UNKNOWN 유지. 실제 OpenAI/count/TMDB·추가 과금/예약·운영 DB 접근0.
- **Open issues / blockers:** 자동 검사 차단 없음. 합성 저장 데이터/실제 H2 후속과 loopback SDK·고정 Promptfoo 회귀이며 실제 모델의 문맥 이해/의미/스타일/스포일러 품질은 UNJUDGED/PENDING_USER다. 긴 본문의 상세 사실/해설은 모델 문맥에서 생략되며 원문 UI에는 그대로다.6턴 밖 장기 상태 저장/새 취향 추출/영구 기억은 이번 범위 밖이다. 사람 판정 대기를 개발 선행 조건으로 두지 않는다. 실행 중 앱 재시작 없음. Eclipse F5 후 백엔드 중지/재실행 필요, IDE 재시작 불필요.
- **Next single feature:** 미선정. 다음 새 요청에서 재현된 품질 실패 하나나 남은 선택 범위를 정하며 자동 착수하지 않는다. 공개 배포는 품질 정리 뒤 마지막 단계로 남긴다.
- **First files to inspect next session:** AGENTS.md·AI_PROGRESS·AI_REMAINING·AI_CHAT_QUALITY_BACKLOG·AI_CHAT_C02A_2026-12-12.md, ChatHistoryStore/AiMessage/RecommendationCriteria·관련 저장/후속 회귀·위 합성 전후 JSON/Promptfoo human-review.csv. 실제 모델 평가 요청 시 기존 한 번 승인과 신규 범위/가격/핀/누적 비용을 먼저 구분한다.

- **Current phase / status:** 2026-12-12 KST. R05 단계별 관측·실패 진단의 구현·합성 회귀·Eclipse 동기화 완료. 이번에는 R05 하나만 수행했으며 선택적 C01~C03·공개 배포는 시작하지 않았다. 실제 모델 의미/스타일/스포일러는 UNJUDGED/PENDING_USER다.
- **Completed in this session:** 기존 전이 Micrometer Observation1.16.0/SLF4J와 안전한 ChatException/TMDB/웹 사유를 재사용해 서버 무작위 trace의 턴 종료 JSON을 추가했다. 분류/계획/참조·검색/상세·선택·실제 ID/근거·렌더/최종 검사·저장 및 중첩 SDK/도구/TMDB/웹 시간, 경로/재질문 사유·검색어/후보/선택 개수·도구 상태/캐시 확인 여부·검증된 SDK 사용량/미확인을 기록한다. 복구된 최초 실패와 최종 실패를 분리하고 단계/도구 각96이벤트·사유8·경로2로 제한한다. 동기/SSE 작업 스레드·단발 요청을 지원하고 종료 후 해제한다. 사람 평가는 기존 F06 human-review.csv/공개 합성 회귀를 재사용한다.
- **Files changed:** 제품 Java11(새 ChatDiagnostics 포함)·테스트 Java3(새 ChatDiagnosticsTest 포함)·고정 선택기1·문서4(새 AI_CHAT_R05_2026-12-12.md 포함). Java17/Boot4.0.0/openai-java4.105.0/pom·의존성·API/DTO·DB 스키마·React 유지. 대상 지침/차이/원본 SHA 확인 후 Eclipse19파일 선택 동기화·대상 target/chat-r05-20261212/backups에 기존16원본과 신규2파일 중간본의18파일을 보존했다. 양쪽 SHA/manifest·무관한 Java380개/기존 비채팅 차이를 보존하며 설정·비밀·launch·런타임 결과는 복사하지 않았다.
- **Tests run and results:** 양쪽 python -B scripts/check_chat_streams.py PASS: 제품138/테스트256소스 Java17 격리 컴파일, 고정 JUnit388(기존378+새10) PASS/실패0/skip0, JWT/HTTP/SSE26요청60 assertion PASS. 최종 작업본 runs/af50787be2f04296a0b376d982f595b8, Eclipse runs/6af0720e4e604b208e3700108720511f(각 target/chat-sse-20261211 아래). 새10개는 비노출/예외·사유/단계·상한/격리/취소·원자성/쿼터·TMDB 무조회/예산·실제 H2 검색/도구/ID/저장·SDK 사용량/429 무재시도를 검사했다. F06 --run-offline/--product-check도 양쪽40사례60턴/HTTP201요청·Promptfoo80건 PASS: 작업본1622e7a7bfb4493e8350b3184468043b/Eclipse1c8c7b121c41477cb10673b95f33340a(각 target/chat-comparison-20261211/runs 아래). 최종 합성438턴에서10유형의 실제 비식별 진단 JSON을 작업본 target/chat-r05-20261212/diagnostics-synthetic.json에 남겼다. 초기 loopback 권한73실패와 기존 정확한 로그 형식1실패의 원본/수정은 R05 문서에 기록했다.
- **Decisions / assumptions verified:** 새 진단은 원문/검색어 값·작품/개인 정보·ID·키/인증 토큰·예외/상위 응답을 받지 않는 enum/개수/시간/검증 사용량만 기록한다. INFO 비활성 시 수집을 건너뛰고 진단 RuntimeException이 응답/저장을 덮지 않는다. providerAttempts는 SDK 시도이며 실제 청구 보장이 아니고 미확인 사용량은 PARTIAL_UNKNOWN으로 남겨 확인 호출/재시도하지 않는다. 기존 인증/소유권·현재 USER 출처·필수 조건/실제 ID·근거/최종 스냅샷·원자적 저장·후보12/도구3/TMDB3/웹1·시간/토큰/요청 제한과 이전 유료 승인/핀/잠금/예약/보류·청구 UNKNOWN을 유지했다. 실제 OpenAI/count/TMDB·새 과금/예약·운영 DB 접근0.
- **Open issues / blockers:** 자동 검사 차단 없음. 로컬 종료 진단이며 외부 exporter/공개 진단 API·원문 수집/피드백 저장은 추가하지 않았다. 인증 필터/prepare 사전 검사는 관측 시작 전으로 기존 HTTP 오류 계약을 유지한다. 합성/loopback 관측과 Promptfoo 연결 회귀이며 실제 운영 실패율/모델 지연·의미 품질 인증이 아니다. 새 사람 판정 데이터는 없으며 개발 차단 조건으로 두지 않는다. 실행 중 앱 재시작 없음. Eclipse F5 후 백엔드 중지/재실행 필요, IDE 재시작 불필요.
- **Next single feature:** 미선정. 다음 새 요청에서 구체적인 실패 사례 보강이나 선택 기능 중 하나를 정하며 자동 착수하지 않는다. 공개 배포는 품질 정리 뒤 최종 단계로 남긴다.
- **First files to inspect next session:** AGENTS.md·AI_PROGRESS·AI_REMAINING·AI_CHAT_QUALITY_BACKLOG·AI_CHAT_R05_2026-12-12.md, ChatDiagnostics와 관련 서비스/SDK/TMDB 및 위 최종 JSON/Promptfoo human-review.csv. 실제 유료 평가 요청이면 기존 한 번 실행 승인과 신규 범위/가격/소스 핀/누적 비용을 먼저 구분한다.

- **Current phase / status:** 2026-12-12 KST. R04 카탈로그 필드 커버리지 검사의 구현·합성 회귀·Eclipse 동기화 완료. R05 이후 기능·공개 배포는 시작하지 않았다. 운영 카탈로그 전체 수치/현재 실행 JVM 캐시와 실제 모델 의미·스타일·스포일러는 미실측/UNJUDGED다.
- **Completed in this session:** 기존 ADMIN 정책의 GET /api/admin/contents/coverage?afterId=0&limit=100을 추가했다. 실제 카탈로그의 유형·제목/줄거리/장르/공개일·영화/회당 시간·인물 필드를 AVAILABLE/MISSING/INVALID/PARTIAL/NOT_STORED/NOT_APPLICABLE/UNKNOWN으로 집계한다. 최대100건 keyset 페이지의 분모/커서를 표시하고 원문/사람 이름/개인 정보는 반환하지 않는다. 기존 TMDB 매핑을 그룹 조회해 중복/부재/오류를 분리하고 importer UTC fetched_at·캐시 수집 시각/TTL·알 수 없는 원본 필드 갱신 시각을 구분한다. 기존 상세 보강 식별 함수를 공통화해 재사용하며 캐시를 채우거나 TTL/LRU/만료 제거/요청 예산을 변경하지 않는다. 캐시로 이미 지원 가능한 결측과 미확인을 나누며 자동 저장·보강은 없다.
- **Files changed:** 제품 Java6(새 CatalogCoverageService/AdminCatalogCoverageController 포함)·테스트 Java4(새 CatalogCoverageTest/CatalogCoverageApiTest 포함)·검사 선택기1·문서4(새 AI_CHAT_R04_2026-12-12.md 포함). Java17/Boot4.0.0/openai-java4.105.0/pom·기존 대화 API/DTO·스키마·React·의존성 유지. 대상 지침/차이/원본 SHA 확인 후 Eclipse15파일 선택 동기화·기존10원본 대상 target/chat-r04-20261212/backups 보관·양쪽 SHA·무관한 Java382개/비채팅19차이를 보존했다. 양쪽 target/chat-r04-20261212/sync-result.json 참조.
- **Tests run and results:** 양쪽 python -B scripts/check_chat_streams.py PASS: 제품137/테스트255소스 Java17 격리 컴파일, 고정 JUnit378(기존349+관련 상세 보강 기존12+새17) PASS/실패0/skip0, JWT/HTTP/SSE26요청60 assertion PASS. 새17개는 H2/실제 캐시 보고서8·캐시 무변경4·H2 매핑2·관리자 API MockMvc3으로 상태/분모·UTC·매핑 부재/변경/중복150행·만료/LRU·무네트워크/무쓰기·원문 비노출·JWT/DB역할/폐기 토큰·범위/쓰기 차단을 검사했다. 첫377개 중1실패는 H2 fixture DB_CLOSE_DELAY 누락으로 수정했고 b856bed51fcd445ab6bea9f1c4708341 로그를 보존했다. 최종 작업본 runs/be5fa6e8d1864a3899f683269ce74b29, Eclipse runs/d8ca7c15eec744aba817f403ee96168d(각 target/chat-sse-20261211 아래). F06도 --run-offline/--product-check로 양쪽40시나리오60턴/HTTP201요청·Promptfoo80건 PASS: d0635df0815b4e7aa643da32c787878e / 3873207cfd5d495ebf5474484ba7e2ef(각 target/chat-comparison-20261211/runs 아래). 같은 fixture 실제 집계 JSON은 작업본 target/chat-r04-20261212/coverage-synthetic.json이며 PUBLIC_SYNTHETIC_H2_CACHE/운영 데이터 아님을 표시했다.
- **Decisions / assumptions verified:** 일반 사용자403/미인증·폐기 토큰401/범위400/쓰기405이며 LLM 도구/공개 경로가 아니다. read-only REPEATABLE_READ/8초·문장당2초·카탈로그100+1/매핑100그룹, 현재 스키마 최대2 SELECT·이전 시간 열 부재 시 한정 fallback 포함 최대3회로 제한했다. 기존 importer의 UTC 수집 시각은 필드 갱신 시각이 아니며 공개일로 신선함을 보장하지 않는다. TV 참여 감독/대표 회당 시간·일부 인물 목록과 내용 정확성을 구분한다. 기존 보안/소유권·조건·실제 ID/근거·채팅 후보/SQL·도구/TMDB3회·모델/시간/출력 예산과 과거 유료 승인/핀/잠금/예약/보류·청구 UNKNOWN 유지. 실제 OpenAI/count/TMDB·새 과금/예약·운영 DB 접근0.
- **Open issues / blockers:** 자동 검사 차단 없음. 페이지별 관측이며 전체 DB/캐시의 동시 스냅샷·운영 커버리지 수치가 아니다. 캐시 TTL 내라는 것이 원본 신선도/사실 정확성의 증명은 아니다. 필드 부족 건수 우선순위는 질문 빈도가 아니며 대화 원문을 읽지 않았다. Content에는 인물/원본 필드 갱신 시각이 없어 미저장/미확인을 유지한다. 자동 보강 저장과 운영 카탈로그 실측·실제 모델 품질 평가는 미실행이다. 실행 중 앱 재시작 없음. Eclipse F5 후 백엔드 중지/재실행 필요, IDE 재시작 불필요.
- **Next single feature:** R05 단계별 관측·실패 진단(새 요청 시). 사용자 의미 평가는 PENDING_USER로 별도 보존하며 공개 배포는 품질 정리 후 마무리 단계다.
- **First files to inspect next session:** AGENTS.md·AI_PROGRESS·AI_REMAINING·AI_CHAT_QUALITY_BACKLOG·AI_CHAT_R04_2026-12-12.md, ChatRouter/ConversationService/CatalogRetriever/CatalogToolService/OpenAiClient·현재 실패 코드/요청 예산/로그 정책. 실제 유료 평가가 필요하면 기존 한 번 실행 승인과 신규 범위/가격/소스 핀/누적 비용을 구분한다.

- **Current phase / status:** 2026-12-12 KST. R03 후보 재정렬·다양성 제어의 구현·합성 회귀·Eclipse 동기화 완료. R04 이후 기능·공개 배포는 시작하지 않았다. 실제 모델 의미/관련성/스타일/스포일러는 사용자 담당/UNJUDGED다.
- **Completed in this session:** 기존 SQL 관련성/개인화 점수를 내부 tuple로 보존하고 두 점수가 같은 후보 구간에서만 로컬 greedy MMR을 적용했다. 기존 장르 정규화·공개 제목/줄거리 단서와 방의 서버 공개 슬롯을 재사용해 유사 후보·최근 반복을 소프트하게 낮춘다. 명시적 ORDER/“그중”은 기존 순서를 유지하고 최근작 제외는 기존 SQL/ID 검증으로 적용한다. 점수/개인 정보/특징은 provider DTO에 추가하지 않으며 실제 Content/인용·조건·저장 검증은 그대로다. 일반 모델에는 동급 후보에서 순서/다양성을 참고하게 하고, 로컬 개인화는 기존 편수만큼 직접 선택한다. 새 후보/사실/시리즈 관계를 생성하지 않는다.
- **Files changed:** 제품 Java3(새 CatalogReranker 포함)·테스트 Java4(새 CatalogRerankerTest 포함)·검사 선택기1·문서4(새 AI_CHAT_R03_2026-12-12.md 포함). Java17/Boot4.0.0/openai-java4.105.0/pom·API/DTO/스키마·React·의존성 유지. 대상 지침/차이/원본 SHA 확인 후 Eclipse12파일 선택 동기화·기존9원본을 대상 target/chat-r03-20261212/backups에 보관·양쪽 SHA·무관한 Java381개/비채팅19차이를 보존했다. 양쪽 target/chat-r03-20261212/sync-result.json 참조.
- **Tests run and results:** 양쪽 python -B scripts/check_chat_streams.py PASS: 제품135/테스트253소스 Java17 격리 컴파일, 고정 JUnit349(기존337+새12) PASS/실패0/skip0, JWT/HTTP/SSE26요청60 assertion PASS. 순수 MMR6·실제 H2 검색3·JPA 대화2·SDK loopback1로 관련성/개인화 구간 우선, 공개 슬롯만의 벌점, 참조/정렬/필터, ID 집합 보존·빈 자료, 일반/개인화 저장·방 격리·반응 제외·호출/DTO를 확인했다. 합성6후보의 기존 상위3개 장르 범위1→3, 별도 최근 슬롯 fixture 반복 ID3→0은 작은 결정적 비교이며 운영/모델 품질 점수가 아니다. 작업본 runs/076766aa9648465e958730335e97564f, Eclipse runs/c6772154b6de4309a1296f55d781a212(각 target/chat-sse-20261211 아래). F06도 --run-offline/--product-check로 양쪽40시나리오60턴/HTTP201요청·Promptfoo80건 PASS: 54d5e0e07a9d4cdbbb02fc812b83e091 / 4b80283090584c279f893a6ffd9432e0(각 target/chat-comparison-20261211/runs 아래). SAME_CAPTURE_SMOKE/호환 회귀이며 실제 모델 A/B 품질 측정은 아니다. 초기 실패 없음.
- **Decisions / assumptions verified:** Elastic MMR 설명·LangChain 공식 greedy MMR 구현을 확인하고 현재 공개 카탈로그 특징용 Java에 적용했다. 해당 패키지/벡터/검색 서버 도입은 아니다. 후보12개/SQL2초·도구3회·TMDB3회·모델/시간/출력 예산·개인화 제외·소유권·현재 Content 재조회/근거·기록 원자성을 유지한다. 추가 SQL/외부 호출·무작위 선택/전역 캐시 없음. 최근6개 ASSISTANT의 서버 공개 ID만 쓰고 텍스트/USER 주장·숨겨진 목록/외부 ID는 쓰지 않는다. 과거 유료 승인/핀/잠금/예약/보류·청구 UNKNOWN은 변경하지 않았다. 실제 OpenAI/count/TMDB·새 과금/예약·운영 DB 접근0.
- **Open issues / blockers:** 자동 검사 차단 없음. 실제 모델의 순서/다양성 지침 준수·품질과 운영 성능/반복률은 미측정이다. 제목/장르/줄거리 유사도는 프랜차이즈 확인이 아니며 실제 collection 관계는 없다. 같은 점수 구간의 평점/조회수 순서는 바뀔 수 있고, 점수가 다르면 편중이 남는다. 가중치/최근 벌점은 초기 제한 정책이며 최적값 품질 검증은 아니다. 최근 벌점은 강제 제외/미시청 보장이 아니다. 실행 중 앱 재시작 없음. Eclipse F5 후 백엔드 중지/재실행 필요, IDE 재시작 불필요.
- **Next single feature:** R04 카탈로그 필드 커버리지 검사(새 요청 시). 사용자 의미 평가는 PENDING_USER로 별도 보존하며 공개 배포는 품질 정리 후 마무리 단계다.
- **First files to inspect next session:** AGENTS.md·AI_PROGRESS·AI_REMAINING·AI_CHAT_QUALITY_BACKLOG·AI_CHAT_R03_2026-12-12.md, Content/CatalogCandidate/CatalogRetriever·기존 importer 매핑/TMDB 상세 캐시·근거/결측 검증. 실제 모델 평가가 필요하면 기존 한 번 실행 승인과 신규 범위/가격/소스 핀/누적 비용을 구분한다.

- **Current phase / status:** 2026-12-12 KST. R02 검색 질의 재작성의 구현·합성 회귀·Eclipse 동기화 완료. R03 이후 기능·공개 배포는 시작하지 않았다. 실제 모델 의미/관련성/스타일/스포일러는 사용자 담당/UNJUDGED다.
- **Completed in this session:** 기존 한 번의 구조화 분류/RecommendationConstraint.terms를 재사용해 검증 조건에서 독립 검색 묶음을 만든다. MOOD/SITUATION만 NFKC·조사형·기존 장르 동의어로 확장하며 원래 힌트를 먼저 보존한다. 동의어는 OR 묶음으로 한 번만 점수화하고 최대32단어/후보12개를 유지한다. 필수 TOPIC/SETTING·조건 SQL/최종 검증·실제 인용은 그대로다. 원문/저장 조건을 다시 쓰거나 새 자유 형식 질의/추가 모델 호출을 도입하지 않았다. NEW/CONTINUE/RESET의 기존 검증으로 후속 조건을 복원하고 빈 계획은 빈 검색 묶음이다.
- **Files changed:** 제품 Java3(새 CatalogSearchQuery 포함)·테스트 Java4(새 CatalogSearchQueryTest 포함)·검사 선택기1·문서4(새 AI_CHAT_R02_2026-12-12.md 포함). Java17/Boot4.0.0/openai-java4.105.0/pom·API/DTO/스키마·React·의존성 유지. Eclipse 대상 지침/차이/원본 SHA 확인 후12파일 선택 동기화·기존9원본 대상 target/chat-r02-20261212/backups 보관·양쪽 SHA·무관한 Java379개/비채팅19차이 보존. 결과는 양쪽 target/chat-r02-20261212/sync-result.json.
- **Tests run and results:** 양쪽 python -B scripts/check_chat_streams.py PASS: 제품134/테스트252소스 격리 컴파일·고정 JUnit337(기존326+새11) PASS/실패0/skip0, JWT/HTTP/SSE26요청60 assertion PASS. 새11개는 순수 변환4·실제 H2 검색4·실제 JPA 대화2·SDK loopback1이다. 동일 합성 카탈로그의 원래 literal 점수/12개 상한 비교에서 빠졌던 작품의 회수, 동의어 중복 점수 방지, 필수 조건/주제·%_ 리터럴, 원문/원래 조건 저장·후속/RESET·소유권·가짜 ID/위조 출처/파생 힌트의 거짓 인용 미저장, 기존 분류1회/출력544 상한을 확인했다. 작업본 runs/60784816d2cc429caf01dd821e7679ed, Eclipse runs/ef8da0258e234db894fcd59c4d12f88d(각 target/chat-sse-20261211 아래). F06도 --run-offline/--product-check로 양쪽40시나리오60턴/HTTP201요청·Promptfoo80건 PASS: e692f46781eb4e759129582a4d33f778 / 9d07e5ed2f0e4a45a5abef048d8e304c(각 target/chat-comparison-20261211/runs 아래). SAME_CAPTURE_SMOKE/호환 회귀이며 실제 모델 품질 비교가 아니다. 초기 실패 없음.
- **Decisions / assumptions verified:** LangChain4j CompressingQueryTransformer와 Spring AI 공식 QueryTransformer/Rewrite 구현을 확인했다. 별도 모델 호출/ChatClient를 추가하는 대신 독립 질의 구조를 현재 단일 분류에 적용하고 기존 JDK 정규화·단어/장르 코드를 재사용했다. 해당 라이브러리 실행/도입 결과는 아니다. SQL2초·도구3회·TMDB3회·모델/시간/출력 예산·개인화 제외·소유권/기록 원자성·현재 Content 재조회와 근거 검증을 유지한다. 기존 검토 메타데이터 활성/출처 검증·과거 유료 승인/핀/잠금/예약/보류·청구 UNKNOWN은 변경하지 않았다. 실제 OpenAI/count/TMDB·새 과금/예약·운영 DB 접근0.
- **Open issues / blockers:** 자동 검사 차단 없음. 제한된 합성 후보 회수 비교이며 실제 표현 이해/관련성이나 전체 카탈로그 recall 점수가 아니다. 한국어 전체 형태소 분석/범용 동의어 사전·필수 주제의 자동 확장·새 장기 기억은 범위 밖이다. 미지원/부재 보장은 기존 AVOID/UNVERIFIABLE 처리이며 자동 완화하지 않는다. 실행 중 앱 재시작 없음. Eclipse F5 후 백엔드 중지/재실행 필요, IDE 재시작 불필요.
- **Next single feature:** R03 후보 재정렬·다양성 제어(새 요청 시). 사용자 의미 평가는 PENDING_USER로 별도 보존하며 공개 배포는 품질 정리 후 마무리 단계다.
- **First files to inspect next session:** AGENTS.md·AI_PROGRESS·AI_REMAINING·AI_CHAT_QUALITY_BACKLOG·AI_CHAT_R02_2026-12-12.md, CatalogRetriever/CatalogSearchQuery/RecommendationCriteria/CatalogRecommendations·공개 최근 추천 참조 및 개인화/조건 회귀. 실제 모델 평가가 필요하면 기존 한 번 실행 승인과 신규 범위/가격/소스 핀/누적 비용부터 구분한다.

- **Current phase / status:** 2026-12-12 KST. R01 최신 탐색 읽기 도구의 구현·합성 회귀·Eclipse 동기화 완료. R02 이후 기능·공개 배포는 시작하지 않았다. 실제 모델 의미/스타일/스포일러는 사용자 담당/UNJUDGED다.
- **Completed in this session:** 기존 한 번의 분류에 단일 TRENDING(유형·DAY/WEEK·현재 USER 출처·NEW/CONTINUE/RESET)을 연결했다. 기존 TMDB HTTP/캐시/도구/매핑·외부 참조를 재사용해 영화/TV 관심 탐색과 로컬 평점·개봉일 정렬/한국 흥행·플랫폼 순위를 구분한다. 목록+최대2상세가 공유 TMDB3회/턴 한도 안에서 실행되며 기준 기간·목록/상세 수집 시각·캐시/부분 상태를 표시한다. 필수 조건을 검증하고 모르는 조건·실패는 자동 완화/카탈로그 대체 없이 안내한다. 실제 Content 연결을 읽기 JOIN/재조회로 확인하며 없거나 불확실하면 외부 후보로 표시하고 ID를 만들지 않는다. 카드와 섞지 않는 기존 서버 외부 참조 저장/소유권·후속 상세 경로를 유지했다.
- **Files changed:** 제품 Java11(새 TrendingDiscovery 포함)·테스트 Java6(새 TrendingDiscoveryTest/TrendingConversationTest 포함)·고정 검사 선택기1·문서4(새 AI_CHAT_R01_2026-12-12.md 포함). Java17/Boot4.0.0/openai-java4.105.0/pom·API/DTO/스키마·React·의존성은 유지했다. 대상 지침/차이/원본 SHA 확인 후 Eclipse22파일 선택 동기화, 대상 target/chat-r01-20261212/backups에 덮어쓴19원본(새 테스트 중간본1 포함) 보관·양쪽 SHA·무관한 Java367개/기존 비채팅19차이를 보존했다. 양쪽 target/chat-r01-20261212/sync-result.json 참조.
- **Tests run and results:** 양쪽 python -B scripts/check_chat_streams.py PASS: 제품133/테스트251소스 Java17 격리 컴파일, 고정 JUnit326(기존277+관련 TMDB 기존32+새17) PASS/실패0/skip0, 기존 JWT/HTTP/SSE26요청60 assertion PASS. SDK 가짜 loopback의 새 분기 파싱·분류1회/기존544출력 상한, TMDB HTTP6경로·형식/크기/시간/오류·캐시/전역 제한/3회 공유 예산·실제 H2 매핑 JOIN·출처/ID 거부·조건/편수/원문 생략·실제 JPA 소유권/미저장/기록/외부 후속을 검사했다. 최종 작업본 runs/4abd4b10b4984eb0936d6f8f6e6eb684, Eclipse runs/a7c5308b496e46e4916f0d2c1cf05ab3(각 target/chat-sse-20261211 아래). F06도 --run-offline/--product-check로 양쪽 HTTP201요청/40시나리오60턴·Promptfoo80건 PASS: 작업본 bc43fdafb7674b3bb40df27c9e52a222, Eclipse 9b7077b839744f65b7ca5686a96512a7(각 target/chat-comparison-20261211/runs 아래). 고정 과거 분류의 호환 회귀이며 실제 TRENDING 이해력 평가가 아니다. 초기 컴파일/모의 객체/schema 기대값 실패와 수정 로그는 R01 문서에 보존했다.
- **Decisions / assumptions verified:** 공식 TMDB movie/TV/all day/week 계약을 확인하고 고정 호스트/ko-KR·수신512KiB/엄격 JSON·proxy/redirect/재시도 금지·기존 동시성/분당 제한·deadline/완료 여유를 재사용했다. 목록 캐시는 최대6키/기존 TTL과15분 중 작은 값, 실패 시 만료 자료 재사용 없음. 지역·OTT 순위/실시간 보장 없음. 읽기만 수행하고 Content/import/반응 쓰기·추가 생성/웹 호출은 없다. 기존 app.tmdb.enabled·서버 토큰 설정을 따르며 설정/비밀/launch는 변경·복사하지 않았다. 과거 유료 승인/핀/잠금/예약/보류·청구 UNKNOWN은 갱신하지 않았다. 실제 OpenAI/count/TMDB·추가 과금/예약·운영 DB 접근0.
- **Open issues / blockers:** 자동 검사 차단 없음. 실제 TMDB 최신 응답/활성 설정·운영 접속과 실제 모델 의미·스타일·스포일러는 미검증이다. 목록 상위 최대2상세만 검증하므로 전체 목록의 조건 충족 여부를 단정하지 않는다. 외부 결과의 새 장기 조건 상태 저장·주제/분위기/추가 정렬/이전 목록 제외는 이번 탐색 범위 밖이며 미지원 조건은 버리지 않고 안내한다. 실행 중 앱 재시작 없음. Eclipse F5 후 백엔드 중지/재실행 필요, IDE 재시작 불필요.
- **Next single feature:** R02 검색 질의 재작성(새 요청 시). 사용자 의미 평가는 PENDING_USER로 별도 보존하며 공개 배포는 품질 정리 후 마무리 단계다.
- **First files to inspect next session:** AGENTS.md·AI_PROGRESS·AI_REMAINING·AI_CHAT_QUALITY_BACKLOG·AI_CHAT_R01_2026-12-12.md, CatalogRetriever/RecommendationCriteria/ClassifierPlan/OpenAiClient·기존 검색/조건/주제 회귀. 새 실제 유료 평가가 필요하면 이전 한 번 실행 승인과 신규 범위/가격/소스 핀/누적 비용을 구분한다.

- **Current phase / status:** 2026-12-11 KST. F06 비교 평가 연결의 구현·오프라인 검증·Eclipse 동기화 완료. Promptfoo 연결의 계약 통과이며 실제 모델 의미·스타일·스포일러는 사용자 담당/UNJUDGED다. 공개 배포와 다음 기능은 시작하지 않았다.
- **Completed in this session:** 공개 합성 단일30+3턴 대화10의40시나리오/60턴을 기존 실제 JWT/controller/service/JPA/H2·가짜 AI로 수집하고 Promptfoo0.127.0의 custom provider/4종 assertions/HTML A/B 비교에 연결했다. 질문·카탈로그·원본 SHA·입력 핀을 확인하고 ID/조건/재질문 단서/기록 동일성을 분리한다. 길이·HTTP 지연·반복 관측과 질문/답변/ID를 포함한 빈 사용자 평가 CSV120행을 남긴다. 같은 자료 스모크와 별도 자료 비교를 명시하며 실제 품질 상승으로 환산하지 않는다.
- **Files changed:** 평가 launcher/Python검사·Java수집기·기존 검사기의 결과 경로 반환·평가 패키지/lock/질문/provider/assertion/네트워크 차단/Node검사·문서4, 작업본 node_modules 제외. Java17/Boot4.0.0/openai-java4.105.0/pom·제품 Java/API/프롬프트는 그대로다. 평가 전용 Node24.15.0을 설치하고 전역 Node/React 의존성은 유지했다. 대상 지침/차이/원본 핀을 확인해 Eclipse15파일 선택 동기화, 대상 target/chat-f06-20261211/backups에 덮어쓴6원본 보관·양쪽 SHA·무관한 기존 Java381개 보존을 확인했다. 양쪽 target/chat-f06-20261211/sync-result.json 참조.
- **Tests run and results:** 양쪽 python -B scripts/check_chat_streams.py 계열: 제품132/테스트249소스 Java17 격리 컴파일·고정 JUnit277 PASS/실패0/skip0, HTTP/SSE26요청60 assertion PASS. 새 Python4/Node13 PASS. --run-offline 수집은 양쪽 HTTP201요청/60턴·Promptfoo A/B80 case checks(각4지표) PASS. 작업본 최종 runs/45344a02441341dea1efce0c07f4a405, Eclipse 최종 runs/f938af501efb4ffcb9d5a12d0d1ae153(각 target/chat-comparison-20261211 아래). 대상 최종 비교는 작업본/대상의 독립 합성 수집이며 개선 전후 모델 비교가 아니다. 위조 ID 음성 시험은79 PASS/1 FAIL/오류0와 비정상 종료·보고서 보존을 확인했다. 원본/추가 명령/초기 실패와 수정은 AI_CHAT_F06_2026-12-11.md에 기록했다.
- **Decisions / assumptions verified:** 기본 실행 비활성, 실제 모델/LLM judge/운영 URL/키 입력 경로 없음. 최소 환경·빈 env·telemetry/update/cache/share 비활성·재생 네트워크 차단, 수집 loopback/H2/시간·요청 상한을 적용했다. 기존 보안/소유권·실제 ID/필수 조건·제품 호출 상한은 변경하지 않았다. 이전 유료 승인은 고정 연결+3사례/4턴의 한 번 실행으로 새40사례에 재사용하지 않았고, 기존 핀/잠금/예약/청구 UNKNOWN을 보존했다. 실제 OpenAI/count/TMDB·새 과금/예약·운영 DB 접근0.
- **Open issues / blockers:** 자동 검사 차단 없음. 고정 분류/생성·합성 Content4건이므로 실제 모델 이해/관련성/스타일/스포일러 품질과 F01~F05의 전후 효과는 미측정이다. 질문 필요성 검사는 제한된 계약이며 의미 판정이 아니다. 추가 실제 모델 비교는 별도 범위/현재 가격·소스 핀·누적 비용·승인 확인이 필요하다. 실행 중 앱 재시작 없음. 평가 전용 변경이라 Eclipse F5만 필요하고 이번 기능으로 백엔드 재실행은 필요 없다.
- **Next single feature:** R01 최신 탐색 읽기 도구(새 요청 시). 의미/스타일/스포일러 사용자 평가는 PENDING_USER로 보존하되 개발 선행 조건으로 두지 않는다. 공개 배포는 품질 정리 후 마무리 단계다.
- **First files to inspect next session:** AGENTS.md·AI_PROGRESS·AI_REMAINING·AI_CHAT_QUALITY_BACKLOG·AI_CHAT_F06_2026-12-11.md, 기존 TMDB 읽기 도구/캐시·외부 후보 매핑·ChatRouter 및 관련 검증기. 실제 모델 평가를 요청하면 이전 승인/비용/잠금 원본과 신규 범위를 먼저 확인한다.

- **Current phase / status:** 2026-12-11 KST. F05 질문 맞춤 응답의 구현·자동 회귀·Eclipse 동기화 완료. F06 이후 기능·공개 배포는 시작하지 않았다. 의미·스타일·스포일러는 사용자 담당/UNJUDGED다.
- **Completed in this session:** 기존 구조화 분류에 현재 USER 인용으로 검증하는 presentation(편수1..3/FULL·PLOT·REASONS/brief/spoilerFree)을 연결했다. 한 편 요청을 생성 schema/서버/로컬 개인화 선택 상한에 적용하고 초과 선택은 미저장 실패 처리한다. 줄거리 전용 상세·이유 중심/간결 출력과 공개 참조 기반 이유를 기존 검증 뒤 렌더링한다. 스포일러 회피는 원문 줄거리·모델 해설을 억제하고 장르 근거 또는 소개 자료 부재 안내로 보수 처리한다. 일반 설명도 같은 호출에서 표시 지침을 받는다. 없는 옵션은 기존 출력이며 과거 표시 선호를 자동 승계하지 않는다.
- **Files changed:** 제품 Java10(새 ResponsePresentation 포함)·테스트 Java3(새 ResponsePresentationTest 포함)·고정 선택기1·문서4(새 AI_CHAT_F05_2026-12-11 포함). 대상 지침/차이/원본 해시 확인 후 Eclipse18파일 선택 동기화·기존15원본을 대상 target/chat-f05-20261211/backups에 보관했다. 양쪽 SHA와 무관한 기존 Java368개 보존을 확인했다. 결과는 양쪽 target/chat-f05-20261211/sync-result.json. 설정·비밀·launch는 복사하지 않았다.
- **Tests run and results:** 양쪽 python -B scripts/check_chat_streams.py PASS: Java17 제품132·테스트249소스 격리 컴파일, 고정 JUnit277 PASS/실패0/skip0, loopback JWT/HTTP/SSE26요청60 assertion PASS. 새7회귀는 옵션 출처/범위/직렬화, 실제 한 카드·초과 선택 원자성, 실제 DB 줄거리만·원문 생략, 이유의 공개 참조/해설 억제, 하드 필터/소유권 우회 거부, 생성 schema maxItems1 및 같은 두 호출/공유 예산을 검사한다. 기존270개 회귀 유지. 작업본 runs/53492391575843818a3481792c4a365c, Eclipse runs/5a18a9e24a324e4487946f6ed0360b56(각 target/chat-sse-20261211 아래). 초기 모의 객체 옵션 null 및 root properties/required 기대값2개를 수정했고 3a4f6b6f139141f69036215eff83f50a/d4d7f7fd99044b1aa328f94bc0952219/f09f2a348d4a427d9cda7e724fd520b1 로그를 보존했다. 실제 OpenAI/count/TMDB·새 과금·운영 DB 접근0.
- **Decisions / assumptions verified:** Java17/Boot4.0.0/openai-java4.105.0/pom·API·의존성 유지. 표현 선택은 검색 조건/권한이 아니며 실제 Content ID·필수 조건/주제 인용·스냅샷·인증/소유권·호출/시간/출력 토큰 상한과 기록 동일성을 유지한다. 표시 지정 단일 카탈로그 경로에는 외부 본문 보강을 덧붙이지 않고, 외부 사실은 기존 사실 경로를 사용한다. 복합 표시 요청은 작업 분리를 묻게 한다. 새 schema는 필드를 명시하되 이전 분류 wire의 필드 누락도 기본 출력으로 읽는다. 이전 유료 승인·핀·예약·잠금·보류·과금 UNKNOWN을 갱신하지 않았다.
- **Open issues / blockers:** 자동 검사 차단 없음. 고정 합성 회귀이며 실제 모델의 질문 이해/분량/스타일/스포일러 품질 점수는 없다. 스포일러 판정/새 안전 줄거리 생성기가 아니라 원문/해설 억제 정책이다. 단일 카탈로그 표시가 범위며 복합·외부 연구의 표시 재작성은 포함하지 않는다. 실행 중 앱은 재시작하지 않았다. Eclipse F5 후 백엔드 중지/재실행이 필요하며 IDE 재시작은 필요 없다.
- **Next single feature:** F06 비교 평가 연결. 기존 HTTP/검증기와 Promptfoo 등 공개 실행기를 우선 재사용한다. 유료 평가가 필요하면 기존 승인 범위와 비용을 먼저 확인한다. 이번에는 착수하지 않았고 공개 배포는 품질 개선 후 마무리 단계다.
- **First files to inspect next session:** AGENTS.md·AI_PROGRESS·AI_REMAINING·AI_CHAT_QUALITY_BACKLOG·AI_CHAT_F05_2026-12-11.md, 기존 chat_quality_connection/provider·관련 공개 합성 fixture/결과·현재 ConversationController/ChatRouter/검증기. 이전 유료 실행 원본/잠금과 신규 평가를 구분한다.

- **Current phase / status:** 2026-12-11 KST. 다음 단일 기능 F03 문맥·조건 상태 개선의 구현·자동 검증·Eclipse 동기화 완료. F05 이후 기능·공개 배포는 시작하지 않았다. 실제 모델 의미·스타일·스포일러는 사용자 담당/UNJUDGED다.
- **Completed in this session:** 성공한 단일 카탈로그 추천의 검증 조건8개 이내를 기존 provenance LOB v2로 저장하고 v1/null/명시적 빈 상태를 구분한다. 공개 조건만 내부 AiMessage/분류 입력에 전달하며 개인 반응·가중치는 분리한다. CONTINUE의 과거 출처는 최근 검증 상태 또는 그 이후 USER 발화로 제한해 해제된 조건 부활을 거부한다. NEW/RESET·서버 공개 ID 참조를 유지한다. 상태도 기존 과거12메시지+현재질문/12000자 예산에 포함하고 과거 이유 설명이 현재 상태를 덮지 않게 했다. 일반 EXPLAIN에는 제한된 USER 질문만 추가 호출 없이 전달한다.
- **Files changed:** 제품 Java9·테스트 Java3(새 ConditionContextTest 포함)·고정 검사 선택기1·문서4(새 AI_CHAT_F03_2026-12-11 포함). 대상 지침/차이/원본 해시 확인 후 Eclipse17파일 선택 동기화·원본15개를 대상 target/chat-f03-20261211/backups에 보관했다. 양쪽 SHA와 무관한 기존 Java367개 보존을 확인했다. 결과는 양쪽 target/chat-f03-20261211/sync-result.json. 설정·비밀·launch 파일은 복사하지 않았다.
- **Tests run and results:** 양쪽 python -B scripts/check_chat_streams.py PASS: Java17 제품131·테스트248소스 격리 컴파일, 고정 JUnit270 PASS/실패0/skip0, loopback JWT/HTTP/SSE26요청60 assertion PASS. 새6회귀는 원문 창 이탈 후 유지·초기화 후 부활 거부/원자성·방 격리·v1/v2/빈 상태·공개 JSON 제외·USER 전용 설명 문맥/공유 예산을 검사한다. 기존 짧은 후속/부분 해제/작품 순서·F01/F02/F04·보안/ID/조건/상한 포함. 작업본 runs/5bdc8bc0bff14f3abb91f577f9499476, Eclipse runs/08aee407ded6463c8e835d57556e30a0(각 target/chat-sse-20261211 아래). 초기 모의 설명 호출 누락과 장기 이력 테스트의 실제 요청 제한 실패를 수정하고 38ef62f1a71147b5a529e2f1a7afc539/da37de7ba1aa49479c1bae9ebeecb4bc 로그를 보존했다. 이력은 저장 계층에서 준비 후 실제 후속으로 검사했으며 실제 상한은 변경하지 않았다. 실제 OpenAI/count/TMDB·새 과금·운영 DB 접근0.
- **Decisions / assumptions verified:** Java17/Boot4.0.0/openai-java4.105.0/pom·API·의존성·DB 열 유지. 조건 상태는 검증된 요청 데이터이며 요약/작품 사실/ID/사용자 영구 사실의 권위가 아니다. 모델은 유지/추가/교체/해제 의미를 판단하고 서버는 출처·범위·SQL/최종 ID 검증을 한다. 기존 인증/소유권·호출/시간/토큰 상한과 이전 유료 승인·핀·예약·잠금·보류·과금 UNKNOWN을 유지했다.
- **Open issues / blockers:** 자동 검사 차단 없음. 새 상태 저장은 성공한 단일 카탈로그 추천에 한정하며 실패/재질문/복합/외부 추천은 제한된 USER 이력을 사용한다. 실제 모델의 문맥 이해 정확도는 미평가다. v2 기록은 v2 지원 코드가 필요하다. 실행 중 앱은 재시작하지 않았다. Eclipse F5 후 백엔드 중지/재실행이 필요하며 IDE 재시작은 필요 없다.
- **Next single feature:** F05 질문 맞춤 응답. 이번에는 착수하지 않았으며 공개 배포는 품질 정리 후 마무리 단계다.
- **First files to inspect next session:** AGENTS.md·AI_PROGRESS·AI_REMAINING·AI_CHAT_QUALITY_BACKLOG·AI_CHAT_F03_2026-12-11.md, OpenAiClient/CatalogRecommendations/CatalogDetails/ChatRouter 및 조건/문맥/응답 테스트. 양쪽 위 result.json과 동기화 결과를 참고한다.

- **Current phase / status:** 2026-12-11 KST. F04 이유별 재질문·복구의 구현·자동 회귀·Eclipse 동기화 완료. 이번에는 F04 하나만 수행했고 F03 이후 기능·공개 배포는 시작하지 않았다. 실제 모델 의미·스타일·스포일러는 사용자 담당/UNJUDGED다.
- **Completed in this session:** 기존 Clarification에 LATEST_DISCOVERY/WORK_TARGET/REQUEST_LIMIT/REQUEST_GOAL을 추가해 최신 전체 탐색·작품 대상·요청 개수·목적을 구분했다. 일반/미지원 안내의 공통 제목·ID 요구를 제거하고 실제 대상이 필요한 경우에만 묻는다. 최신 근거가 없는 전체 동향은 한계와 카탈로그 대안만 제안하며 대안은 선실행하지 않는다. 후보 없음/선택 미확정을 구분하고 충돌 항목만 묻는다. 기존 필수 필터와 분위기/상황/NEWER 선호를 분리해 표시하며 명시적 변경 전 자동 완화/재생성은 없다.
- **Files changed:** 제품 Java5·테스트 Java8(새 RecoveryBoundaryTest 포함)·검사기2·문서4(새 AI_CHAT_F04_2026-12-11 포함). 대상 지침/선택 차이/원본 해시를 확인하고 Eclipse19파일 선택 동기화·덮어쓴17원본을 대상 target/chat-f04-20261211/backups에 보관했다. 양쪽 SHA와 무관한 기존 Java365개 보존을 확인했다. 최종 무결성은 양쪽 target/chat-f04-20261211/sync-result.json. 설정·비밀·launch·무관한 변경은 복사하지 않았다.
- **Tests run and results:** 양쪽 python -B scripts/check_chat_streams.py PASS: Java17 제품131·테스트247소스 격리 컴파일, 고정 JUnit264 PASS/실패0/skip0, loopback JWT/HTTP/SSE26요청60 assertion PASS. 새15실행 사례 및 기존 연구 설정9사례 추가 선택, F01/F02·권한·ID·조건·상한·스트림 회귀 포함. 최신 대안 동의 전 무실행→나머지 조건 유지 복귀, 조건 해제 전 무추천, 후보/선택 상태 구분·비재시도·소유권/위조 출처 실패 원자성을 검증했다. 작업본 runs/3507e8a841514eb3815a1620b46eb8fa, Eclipse runs/9aacde9020684226b8a0b0856f0f931f(각 target/chat-sse-20261211 아래). 최초255/264의 fixture 상대 경로8/사유 기대값1 및 후속263/264의 이전 문장 일치1을 수정하고 ce075e9e8dd74304952f3f4936cd53a1/08a900a2761c49f0bf322839f3f3b82d 로그를 보존했다. 공개 fixture 원본은 유지하고 classpath 로딩/입력 SHA 추적을 보완했다. 실제 OpenAI/count/TMDB·새 과금·운영 DB 접근0.
- **Decisions / assumptions verified:** Java17/Boot4.0.0/openai-java4.105.0/pom·API·의존성 유지. 전체 최신 추세와 기존 활성화된 한 작품 연구를 분리하며 새 도구·제공자 호출·자동 조건 변경을 추가하지 않았다. 필수 필터/최종 matches·참조/인증/소유권·실제 Content ID·시간/토큰/도구/제공자 상한을 유지한다. 과거 사유 없는 계획은 일반 목적 안내로 재생하고 평가 원본을 새 사유로 고쳐 쓰지 않는다. 이전 유료 승인·소스 핀·예약·잠금·보류·과금 UNKNOWN을 갱신/재사용하지 않았다.
- **Open issues / blockers:** 자동 검사 차단 없음. 고정 합성 분류 응답의 실행/경계 검사이며 실제 모델의 최신 요구 분류·대화 의미·스타일·스포일러 품질 점수는 없다. 실행 중 앱은 재시작하지 않았다. Eclipse F5 후 백엔드를 중지/재실행해야 적용되며 IDE 자체 재시작은 필요 없다.
- **Next single feature:** F03 짧은 후속 표현의 문맥·조건 상태 개선. 새 요청에서 한 기능으로 진행한다. 공개 배포는 품질 정리 후 마무리 단계다.
- **First files to inspect next session:** AGENTS.md·AI_PROGRESS·AI_REMAINING·AI_CHAT_QUALITY_BACKLOG·AI_CHAT_F04_2026-12-11.md, ChatHistoryStore/ChatRouter/ClassifierPlan/ChatPlan/RecommendationCriteria와 F01/F02/F04 회귀. 양쪽 위 result.json과 동기화 결과를 함께 참고한다.

- **Current phase / status:** 2026-12-11 KST. F02 도메인 안의 취향·감상 대화 경계 개선의 구현·자동 회귀·Eclipse 동기화 완료. 이번에는 F02 하나만 수행했고 이후 기능과 공개 배포는 시작하지 않았다. 실제 모델 의미·스타일·스포일러는 사용자 담당/UNJUDGED다.
- **Completed in this session:** 기존 Structured Outputs에서 도메인과 대화 행위를 구분하도록 보완하고 단일 DISCUSS를 추가했다. IMPRESSION/PREFERENCE·대화 초점·현재 USER 인용(1..160자)을 분류 한 번에서 추출하고 서버가 검증해 짧게 반영/후속 질문한다. 불필요한 제목/ID 요구·카탈로그/반응 조회·추가 생성·반응 변경·영구 취향 저장 없이 처리한다. 감상+명확한 추천은 기존 경로를 사용하며 명시적 본인 목록·변경·타인 조회·도메인 밖 경계를 유지한다.
- **Files changed:** 제품 Java6(새 DialogueReflection 포함)·테스트 Java3(새 DialogueBoundaryTest 포함)·고정 검사 선택기1·문서4(새 AI_CHAT_F02_2026-12-11 포함). 대상 지침/차이/원본 해시 확인 후 Eclipse14파일 선택 동기화·덮어쓴 원본11개를 대상 target/chat-f02-20261211/backups에 보관했다. 양쪽 SHA와 무관한 기존 Java368파일 보존을 확인했다. 결과는 양쪽 target/chat-f02-20261211/sync-result.json. 로컬 설정·비밀·기존 무관한 변경을 보존했다.
- **Tests run and results:** 양쪽 python -B scripts/check_chat_streams.py PASS: Java17 제품131·테스트246소스 격리 컴파일, 고정 JUnit240 PASS/실패0/skip0, loopback JWT/HTTP/SSE26요청60 assertion PASS. 새9메서드/15사례는 감상·취향 변형, 분류1회/추가 서비스 호출 없음, 저장 반응 불변, 명시적 명령 경계, 공개 참조 없음, 소유권·위조/과거 출처 거부·실패 원자성·schema/직렬화를 검사한다. 기존 F01·보안·조건·ID·도구/스트림 회귀 포함. 작업본 runs/87be63f9de02493b9f79fabcb2fa1f21, Eclipse runs/eb635249fe6b464cabdaa029fbf7e444(각 target/chat-sse-20261211 아래). 최초239/240의 새 테스트 문장 끝 물음표 가정만 수정했으며 초기 ed8e048b28dc445697ae6d37f8e4b505 로그를 보존했다. 실제 OpenAI/count/TMDB·새 과금·운영 DB 접근0.
- **Decisions / assumptions verified:** Java17/Boot4.0.0/openai-java4.105.0/pom·API·의존성 유지. 감상은 검증된 현재 사용자 표현이며 작품 사실이나 계정 반응 기록의 권위가 아니다. DISCUSS는 ID/locator/추천 조건/mode/다른 요청과 결합할 수 없고 catalogGrounded=false/카드·공개 ID·provenance 없음으로 저장한다. 인증/소유권·실제 ID/조건·공유 시간/토큰·제공자/도구 호출 상한은 유지한다. 과거 고정 평가·소스 핀·예약·잠금·보류·과금 UNKNOWN을 갱신하거나 재사용하지 않았다.
- **Open issues / blockers:** 자동 검사 차단 없음. 합성 분류 응답의 실행/경계 검증이며 실제 모델의 도메인·의도 정확도나 자연스러움 점수는 산출하지 않았다. 의미·스타일·스포일러는 사용자 담당이며 개발 선행 조건이 아니다. 실행 중 앱은 재시작하지 않았다. 적용은 Eclipse F5 후 백엔드 중지/재실행이며 IDE 자체 재시작은 필요 없다.
- **Next single feature:** 백로그 순서의 F04 이유별 재질문·복구 개선. 새 요청에서 한 기능으로 진행하며 이번에는 착수하지 않았다. 공개 배포는 품질 정리 뒤 마무리 단계다.
- **First files to inspect next session:** AGENTS.md·AI_PROGRESS·AI_REMAINING·AI_CHAT_QUALITY_BACKLOG·AI_CHAT_F02_2026-12-11.md, ChatRouter의 CLARIFY/UNSUPPORTED·CatalogRecommendations/RecommendationCriteria·OpenAiClient/ClassifierPlan/Clarification 및 관련 회귀. F01/F02 경계와 양쪽 위 result.json을 함께 참고한다.

- **Current phase / status:** 2026-12-11 KST. F01 조건 없는 추천 개선의 구현·자동 회귀·Eclipse 동기화 완료. F02 이후 기능과 공개 배포는 시작하지 않았다. 실제 모델 의미·스타일·스포일러 품질은 사용자 담당/UNJUDGED다.
- **Completed in this session:** 기존 Structured Outputs에 NEW/CONTINUE/RESET을 명시하고 빈 조건 목록도 완전한 추천 계획으로 처리했다. 최초 SQL 조회에서 선택 위임 표현의 원문 키워드 추출/유형 추론/과거 질문 재사용을 건너뛴다. 영화 등 명시 조건, 후속 조건 유지·장르만 해제·전체 초기화를 구분하고 NEW/RESET의 과거 출처를 거부한다. 생성기에도 현재 계획을 전달한다. 엄격한 현재 제공자 파싱과 과거 고정 응답 재생을 분리했다.
- **Files changed:** 제품 Java9·테스트 Java7·기존 검사기2·문서4(새 AI_CHAT_F01_2026-12-11 포함). 대상 지침/차이/원본 해시 확인 후 Eclipse 실행본에 22파일 선택 동기화했다. 원본21개는 대상 target/chat-f01-20261211/backups에 보관하며 양쪽 SHA와 변경 대상 외 Java359개 보존을 확인했다. 최종 무결성은 양쪽 target/chat-f01-20261211/sync-result.json. 로컬 설정과 무관한 기존 변경은 보존한다.
- **Tests run and results:** 양쪽 python -B scripts/check_chat_streams.py PASS: 각 Java17 제품130·테스트245소스 격리 컴파일, 고정 선택 JUnit225 PASS/실패0/skip0, loopback JWT/HTTP/SSE26요청60 assertion PASS. 새9개 테스트 메서드와 기존 조건/권한/도구/기록/이전 응답 재생 회귀를 포함한다. 작업본 결과 target/chat-sse-20261211/runs/6f56a6853ac9492a925f5bd5cae41b71, Eclipse 결과 runs/622dee6251f749dd85cead44def02b2f. 초기 Turn DTO 컴파일 오류·제한 환경 Mockito attach 시간초과/loopback 차단·옛 모의 응답 mode 누락 및 후속 NEW 오지정 실패를 수정하고 로그를 보존했다. 검증된 캐시 Mockito premain과 로컬 검사 권한 확장으로 환경 차단을 해결했다. 실제 OpenAI/count/TMDB 호출·새 과금·운영 DB 접근0.
- **Decisions / assumptions verified:** Java17/Boot4.0.0/openai-java4.105.0/pom 유지. 고정 문구 분기나 새 프레임워크 없이 기존 분류·SQL·읽기 도구를 재사용했다. Content ID·필수 조건·최종 검증·인증/소유권·후보12/선택3·도구/시간/토큰/제공자 상한을 유지한다. 기존 유료 승인은 이전 고정 일회성 연결/4턴 평가 범위이며 이번 소스로 자동 재사용/재고정하지 않았다. 이전 평가 원본·잠금·보류·과금 UNKNOWN은 보존한다.
- **Open issues / blockers:** 자동 검사 차단 없음. 분류 응답을 고정한 합성 검사는 실제 모델의 표현 이해 정확도를 증명하지 않으며 새 의미 점수는 없다. 실제 실행 모델/사용자 DB에서의 체감 확인은 미실행이다. 소스 동기화만 완료했으며 실행 중 앱은 재시작하지 않았다. Eclipse F5 후 백엔드를 중지/재실행해야 적용된다. Eclipse 자체 재시작은 필요 없다.
- **Next single feature:** F02 도메인 안의 취향·감상 대화 경계 개선. 새 요청에서 한 기능으로 진행한다. 공개 배포는 품질 개선 후 마무리 단계다.
- **First files to inspect next session:** AGENTS.md·AI_PROGRESS·AI_REMAINING·AI_CHAT_QUALITY_BACKLOG·AI_CHAT_F01_2026-12-11.md, OpenAiClient/ClassifierPlan/ChatPlan/ChatRouter와 관련 분류·대화 테스트. F01 의미 유지 검증은 GroundedConversationTest와 양쪽 위 result.json을 참고한다.

- **Current phase / status:** 2026-12-11 KST. 품질 개선 우선순위와 기존 기술 재사용 조사 완료. 최종 목표는 Recommend의 영화·시리즈·취향 주제 안에서 유연하게 대화하는 챗봇이며, 검증된 공개 도구/구현 재사용을 선호한다. 공개 포트폴리오 배포는 품질 정리 후 마무리 단계다.
- **Completed in this session:** 현재 코드/기존 진단을 기준으로 P0필수6·P1권장5·P2선택3개와 완료 기준·상대 부담을 정리했다. OpenAI 공식 구조화 출력/도구/문맥/평가, Promptfoo HTTP/검사, TMDB Trending, LangChain4j RAG/Boot 통합, Spring AI RAG/Session/관측/릴리스, Routing/Context 원자료와 MMR/RRF를 웹에서 확인했다. 각 기능의 적용 추천은 프로젝트에 대한 판단이며 성능 보장이 아니다.
- **Files changed:** 새 AI_CHAT_QUALITY_BACKLOG_2026-12-11.md와 기존 AI_PROGRESS/AI_REMAINING 문서2개. Eclipse 문서3개 선택 동기화·해시 대조, 덮어쓴2개 원본은 target/chat-quality-backlog-20261211/backups에 보관한다. 제품·테스트·설정·의존성은 변경하지 않는다.
- **Tests run and results:** 코드/문서 읽기와 공식 웹 자료 조사만 수행했다. 의존성 설치·제품 테스트/빌드·API 모델 평가·DB 접근은 실행하지 않았다. 문서 차이/원본 보존/동기화 해시를 확인한다. 신규 제공자 호출/과금0. 기존 실제 평가4턴과 오프라인 검색어 진단을 새 실제 대화 품질 통과로 확장하지 않는다.
- **Decisions / assumptions verified:** 현재 pom은 Java17/Boot4.0.0/openai-java4.105.0이다. 기존 구조화 출력/읽기 도구/SQL RAG/개인화/대화/SSE를 재사용한다. 우선 조합은 기존 Spring/JPA/SDK + Promptfoo + TMDB 확장이다. LangChain4j 공식 문서는 Java17/Boot4.0+와 Boot4 starter를 명시하나 실제 이 프로젝트 연동은 미검증·예제 starter는 beta다. Spring AI2.1은 Boot4.2 기반이므로 즉시 전체 전환을 권하지 않는다. TMDB day/week는 TMDB 트렌드이며 한국어 응답을 한국 흥행 순위로 표시하지 않는다.
- **Open issues / blockers:** 아직 새 평가셋/Promptfoo adapter나 개선 기능을 구현하지 않았다. 품질 상승폭·실제 데이터 커버리지·도구 도입 버전/호환성/비용은 적용 단위에서 검증한다. 사람 의미/스타일/스포일러·청구 확인은 사용자 담당이며 준비/개발을 막지 않는다. 과거 유료 계획/실패/보류/잠금은 유지한다. 공개 배포 준비를 다시 시작하지 않았다.
- **Next single feature:** F01 조건 없는 추천 개선과 그 범위의 회귀 사례. 사용 표현을 검색어와 구분해 실제 카탈로그 추천을 시작하며 불필요한 제목/ID 요구를 줄인다. 새 요청과 조건 유지/해제를 구분하고 권한·ID·원 요청 검증은 유지한다. 이후 도메인 감상 대화/이유별 재질문·문맥·질문 맞춤 응답을 각각 한 기능씩 진행한다. 평가 도구는 필요 범위에서 재사용하며 장기간 준비 작업을 선행시키지 않는다.
- **First files to inspect next session:** AGENTS.md·AI_PROGRESS·AI_REMAINING·AI_CHAT_QUALITY_BACKLOG_2026-12-11.md, ChatRouter/OpenAiClient/CatalogRetriever/RecommendationCriteria/CatalogRecommendations와 관련 테스트, target/chat-quality-review-20261211/dialogue-probe/result.txt. 문서만 변경해 Eclipse 백엔드 재실행은 필요 없다.

- **Current phase / status:** 2026-12-11 KST. 대화 유연성 품질 진단. 사용자는 공개 포트폴리오 데모 배포를 마무리 단계로 미루고 체감 품질 개선을 우선했다. 기능 목록 완료와 대화 품질 완료를 구분한다.
- **Completed in this session:** 현재 라우터·분류 지침·검색·조건·응답 렌더링·문맥과 기존 공개 합성 실제 모델4턴을 검토했다. 사용자 보고: “아무거나 추천해줘”와 요즘 유행 질문에 작품 입력을 요구했던 것으로 기억한다. 원래 대화/로그를 확보하지 않아 해당 응답의 정확한 분류 경로는 미확인이다. 현재 소스와 일치하는 컴파일 산출물로 실제 검색어 추출을 실행해 아무거나/뭐든/아무/영화나가 검색어로 남는 것을 확인했다.
- **Files changed:** 제품 코드 변경 없이 AI_PROGRESS와 AI_REMAINING의 진단·우선순위를 갱신했다. Eclipse 문서2개는 현재 일치 여부를 확인하고 원본을 target/chat-quality-review-20261211/dialogue-probe/backups에 보관한 뒤 선택 동기화·SHA 대조한다. 기존 코드/설정/과거 평가/권위/잠금은 보존한다.
- **Tests run and results:** Java17 격리 DialogueProbe에서 실제 CatalogRetriever.terms를 반사 호출했다. 추천해줘→[], 아무거나 추천해줘→[아무거나], 뭐든 추천해줘→[뭐든], 아무 영화나 추천해줘→[아무, 영화나], 요즘 유행하는 거 추천해줘→[요즘, 유행하]. 이는 검색어 추출 재현이며 DB 조회/실제 모델 분류/사용자 대화 전체 재현은 아니다. 결과는 target/chat-quality-review-20261211/dialogue-probe/result.txt. 문서 변경만 수행해 전체 빌드/회귀는 재실행하지 않았다. 새 제공자/DB 접근0.
- **Decisions / assumptions verified:** 일반 CLARIFY는 제목/ID/순서를 요구하는 공통 안내다. 현재 연구 지침은 식별 가능한 한 작품만 허용하고 locator 부재 시 CLARIFY, 전체 순위/탐색은 UNSUPPORTED다. EXPLAIN 생성에는 해당 질문만 전달하며 상세 응답은 고정 전체 필드 형식이다. 기존142/107 회귀 통과를 의미 품질 점수로 확장하지 않는다. 기존 실제 평가는 공개 합성3사례/4턴의 계약 통과이고17턴 미평가·semanticQuality UNJUDGED다. 무조건 추천의 과도한 검색 조건, 부적절한 재질문, 좁은 지원 범위, 반복 렌더링이 유연성을 해칠 구조적 근거다. 새 수치 품질 점수는 산출하지 않았다.
- **Open issues / blockers:** 원래 사용자 두 대화의 정확한 문구/실행 설정/분류/응답은 미확인이다. 아무거나 검색어가 실제 데이터에서 반드시0건이거나 분류 실패의 직접 원인이라고 단정하지 않는다. 유행 질문에 최신 근거 없이 인기/순위를 만들어 답해서는 안 된다. 사람의 의미/스타일/스포일러 판단은 사용자 담당이며 코드 진단·자동 개선을 막지 않는다. 기존 과금 UNKNOWN/실패/보류 기록은 유지한다.
- **Next single feature:** 조건 없는 추천 요청의 분류·검색·응답 개선. 아무거나/뭐든/상관없음/아무 영화나 등은 콘텐츠 키워드로 강제하지 않고, 실제 카탈로그에서 추천을 시작하며 제목 입력을 요구하지 않도록 한다. 신선한 요청과 문맥상 제약 유지/명시적 해제를 구분하고 기존 보안/실제ID/조건 검증을 유지한다. 유행 요청의 범위 안내·가능한 대안, 질문 맞춤 응답/문맥 복원은 후속 단위로 평가한다. 이번에는 제품 개선 구현을 시작하지 않았다. 공개 데모 배포는 품질 정리 후 마무리 단계, 벡터 검색은 선택 후속으로 둔다.
- **First files to inspect next session:** AGENTS.md·AI_PROGRESS·AI_REMAINING, ChatRouter.java·OpenAiClient.java의 분류 지침·CatalogRetriever.java·RecommendationCriteria.java·CatalogRecommendations.java와 관련 테스트, 이번 DialogueProbe 결과. 기존 실제 모델4턴은 docs/evaluation/chat-quality-connection-result-v1.json. 문서 변경만으로 Eclipse 실행 재시작은 필요 없다.

- **Current phase / status:** 2026-12-11 KST. 로컬 운영 데모·배포 자동화 구현과 실제 Docker 검증 완료. nginx/API/별도 MySQL을 같은 주소로 제공하며 health·SSE·비밀 제외 빌드·기동/재기동/보존을 검증했다. 외부 운영 배포/실제 모델 품질 인증은 별도이며 사람 판단은 사용자 담당이다.
- **Completed in this session:** init/check/up/verify/down CLI와 Dockerfile/Compose/nginx·configtree 비밀·별도 DB/업로드 볼륨·비루트 실행·기본 AI 비활성을 추가했다. GET 로그인 화면/POST 로그인 API, API 경로·Host/포트·Bearer·SSE 버퍼링/75초 제한을 보존했다. 최소 GET health는 앱/DB 준비에 따라200/503만 반환한다. demo 프로필/빈 DB에만 합성 USER2명·작품3개를 초기화한다. 프런트 빈 API 주소를 지원하고 깨끗한 npm ci 실패를 일으킨 yaml 잠금 누락1항목만 보완했다.
- **Files changed:** 제품 Java3·신규 테스트2·실행/검사 Python/Java7·배포/ignore7·README1·작업 문서3, 프런트7파일. Eclipse18파일 선택 복사와 SecurityConfig/README/gitignore3파일 보존 패치, 최종 문서2파일·설명 갱신을 동기화·해시 확인했다. 기존8원본은 Eclipse target/chat-deploy-20261211/backups에 보관했다. 기존 비채팅 Java19차이·로컬 설정·이전 유료/실패/사람/잠금/예약/봉인 증거를 보존했다.
- **Tests run and results:** 양쪽 check_chat_streams.py: 제품130 Java 격리 컴파일·JUnit142 PASS/실패0/skip0·직접 HTTP26요청60 assertion. 양쪽 test_demo.py8 PASS·실제 nginx SSE26요청61 assertion·오프라인 Maven executable JAR+H2+nginx19 HTTP PASS. 작업본 Docker 깨끗한 npm ci/build·13 suites/107 PASS, MySQL/API/web healthy 및19흐름×2·추가11요청에서 DB 장애503/대화방·업로드·기존 토큰·합성3작품 재생성 보존 PASS. Docker network none의 실제 nginx/제품 H2·가짜 AI SSE26요청61 assertion PASS. Compose 설정·diff 공백 검사 PASS. 새 유료 제공자 호출/기존 운영 DB 접근0이며 공개 의존성은 다운로드했다.
- **Decisions / assumptions verified:** Docker Desktop4.57.0.215387의 런타임 소켓 오류1920을 실제 메타데이터/사용자 화면으로 확인했다. Docker 종료 후 소켓만 있던 run 및 docker-secrets-engine 폴더를 이름 변경 보관해 Engine29.1.3을 복구했다. 원본/설정/이미지/볼륨 삭제0이다. 초기 비 Docker JAR은 필수 /run/secrets 위치 때문에 실패해 명시적 테스트 위치 변수를 추가했다. 초기 동기화는 harness 기준 해시 누락으로 중단됐으며 이전 검증 SHA로 확인·보완 후 재개했다. 그때의 부분 동기화 검사 실패와 초기 npm ci 실패를 보존했다. 새 잠금 항목 외 기존 패키지는 바꾸지 않았다. 이미지 태그는 digest 고정 릴리스가 아니며 현재 소스 변경으로 과거 고정 계획/권위를 재승인하지 않는다.
- **Open issues / blockers:** 현재 로컬 데모의 자동 검사 차단 없음. 외부 TLS/도메인·실제 운영 DB 배포·실제 사용자/제공자 결합·부하/다중 인스턴스·원격 생성/과금 취소는 이번 인증 범위 밖이다. 사람 의미/스타일/스포일러·실제 청구/count 과금·수동 운영 인수는 사용자 담당/PENDING_USER·UNKNOWN으로 유지한다. 과거 TV 보류/61쌍·원래 권위 차단/잠금/예약은 유지한다. 테스트 Compose는 종료했고 전용 볼륨/상태와 Docker 소켓 보관 폴더는 남겼다.
- **Next single feature:** 계획된 로컬 채팅/데모 자동화의 필수 개발 잔여는 없다. 선택 후속 기능은 임베딩·벡터 검색의 SQL 검색 보완이며 새 요청과 범위에 따라 진행한다. 특정 공개 배포 환경이 정해지면 그 환경의 TLS/도메인/백업·인수 검증을 별도 작업으로 수행한다. 이번에는 다음 기능을 시작하지 않았다.
- **First files to inspect next session:** AGENTS.md·AI_ROADMAP.md·이 기록·AI_REMAINING_2026-12-11.md·AI_DEMO_DEPLOY_2026-12-11.md, deploy/compose.yaml·Dockerfile·demo.py와 관련 검사, 프런트 Dockerfile/nginx.conf/axiosInstance/package-lock. 양쪽 target/chat-deploy-20261211 결과를 참고한다. Eclipse F5 후 백엔드를 중지/재실행해야 새 health 코드가 적용된다. Eclipse 자체 재시작은 필요 없다.

- **Current phase / status:** 2026-12-11 KST. SSE 진행/완료 전달과 서버 취소 구현 완료. 검증 전 모델 토큰은 공개하지 않으며 검증·트랜잭션 저장 후 완성된 Turn을 전달한다. 사람 판단은 사용자 담당이며 개발을 막지 않는다.
- **Completed in this session:** JWT POST SSE·소유권을 확인하는 DELETE 취소, 활성 방/전역 동시성 상한·대기열 없음·1초 heartbeat·시간초과·단일 종료 이벤트를 추가했다. 취소 플래그/interrupt/스레드별 검사로 후속 도구·저장을 중단한다. 취소와 DB 커밋을 직렬화해 취소가 이기면 두 메시지 모두 미저장, 커밋이 이기면 완료 기록을 유지한다. React 중단 버튼·진행 표시·중단 후 기록 재조회·초안 유지·분할 UTF-8/CRLF 파서·계정 전환 보호를 연결했다. 기존 JSON API를 유지했다.
- **Files changed:** 제품 Java6파일(신규 ChatTurnControl/ConversationStreams 포함), 기존 저장 테스트1파일, 새 테스트 실행기/Java harness3파일, 프런트4파일, 설명/진행/잔여 문서3파일. Eclipse 대상 지침/기존 차이를 확인하고 코드10파일을 선택 동기화·SHA 대조했으며 덮어쓴5원본을 target/chat-sse-20261211/backups에 보관했다. 문서3파일도 기존2원본 백업·선택 동기화·SHA 대조했다. 기존 비채팅 Java19차이·로컬 설정·이전 유료/실패/사람/잠금/예약/봉인 릴리스를 보존한다.
- **Tests run and results:** 양쪽 python -B scripts/check_chat_streams.py PASS: 각각 전체 제품128 Java 격리 컴파일·JUnit133 PASS/실패0/skip0·실제 loopback JWT/SSE/H2/가짜 AI26요청·60 assertion PASS. 취소/커밋 경합·타인 취소·ID 주입·검증 실패·interrupt 무시·시간초과·연결 단절·미저장·기존 JSON을 확인했다. 작업본 run dcf9a10dc25249e89f8b0fc4c685585d/Eclipse 891ceeb63c104e14b6ec68b0e114851e. 프런트 CI=true npm test -- --watchAll=false --runInBand:13 suites/106 PASS; npm run build 성공. 전체 Maven/실제 OpenAI·운영 DB·배포/브라우저 통합은 미실행, 새 외부 API0. 기존 Browserslist/Node deprecation 경고는 유지된다.
- **Decisions / assumptions verified:** 원시 토큰 대신 실제 진행과 검증된 완료를 전송하며 부분 저장·자동 재접속/재전송·영구 멱등성은 제공하지 않는다. 이미 전송된 제공자 요청의 실제 종료/과금 취소는 보장하지 않는다. 취소 후 제공자 작업 종료까지 슬롯을 유지한다. 첫 HTTP는 sandbox loopback 제한으로 시작 전 실패했고 허용된 로컬 실행으로 검증했다. 첫 jsdom crypto 누락·테스트 보조 클래스 누락·실패 호출까지 포함한 카운터 기준을 수정해 최종 통과했으며 초기 로그를 보존했다. timeout/worker 종료 경합도 안전한 timeout 사유로 처리했다. 기존 current-input 고정 증거는 새 소스로 갱신/재승인하지 않는다.
- **Open issues / blockers:** 원격 생성 중단/환불·다중 인스턴스 취소·진행 이벤트의 배포 프록시 flush/CORS·실제 사용자/제공자/MySQL 통합은 검증하지 않았다. 네트워크 단절/POST보다 먼저 도착한 취소는 감지/시간 제한까지 남을 수 있고, 커밋과 경합하면 기록 재조회가 필요하다. 사람 의미/스타일/스포일러·청구/count 과금·수동 인수는 사용자 담당/PENDING_USER·UNKNOWN이다. 과거 TV 보류/61쌍·원래 권위 차단/잠금/예약은 유지한다.
- **Next single feature:** 운영 데모·배포 자동화 마감. 현재 SSE를 포함하는 재현 가능한 실행/배포 경로와 health/환경·프록시 설정 검사를 한정된 다음 기능으로 진행한다. 새 유료 호출이나 사람 판단 대기용 준비 기능을 선행 조건으로 추가하지 않는다. 이번에는 다음 기능을 시작하지 않았다.
- **First files to inspect next session:** AGENTS.md·AI_ROADMAP.md·이 기록·AI_REMAINING_2026-12-11.md·AI_CHAT_SSE_2026-12-11.md, README·Docker/실행 구성·배포 관련 파일과 check_chat_streams.py/양쪽 결과. Eclipse F5 후 백엔드를 중지/다시 실행해야 새 Java 코드가 적용된다. Eclipse 자체 재시작은 필요 없다.

- **Current phase / status:** 2026-12-11 KST. [채팅 운영 전 자동 검사](AI_CHAT_RUNTIME_CHECKS_2026-12-11.md) 구현/실행 완료. 사람이 보고 판단하는 모든 항목은 사용자 담당이며 개발 선행 조건으로 두지 않는다. 의미 품질 UNJUDGED·사람 PENDING_USER·청구/count 과금 UNKNOWN은 유지한다.
- **Completed in this session:** 외부 고정 실행기/실제 평가 SHA를 받아 현재 독립 릴리스·현재142입력·이전95검사 증거와 이미 사용한 실제4턴 journal/receipt/승인·요약을 검증하고 새 HTTP26요청을 연결했다. 전후 재검증·변조/경로/유형/권위 승격 거부·실패 단계 안전 기록·CLI 명시적 활성화를 구현했다. 사용자 품질/청구/수동 인수는 USER로 분리했다. 이번 새 외부 API/서비스DB/비밀 접근은0이다.
- **Files changed:** 신규 scripts/check_chat_runtime.py/test_check_chat_runtime.py, 설명 문서·docs/evaluation/chat-runtime-checks-v1.json 및 진행/잔여 문서 총6파일. Eclipse 지침/기존 차이 확인·문서2개와 초기 입력3개 target 백업·선택 동기화·SHA 대조했다. baseline2844 중 양쪽 진행/잔여4항목 외2840항목 및 이전 진행 이력 byte를 보존했다. 제품 main Java/설정/프런트·모든 과거 유료/실패/사람/잠금/예약/릴리스 증거는 변경하지 않았다.
- **Tests run and results:** 양쪽 python -B target/chat-runtime-checks-20261211/run_checks.py 최종32 PASS(신규20+기존 HTTP launcher12, 실패/오류/skip0; 작업본105.497s/Eclipse106.071s). 각 실제 loopback HTTP/JWT/H2·가짜 AI26요청·인증 거부6종/소유권/ID 덮어쓰기/기록/후속 참조/삭제/실패 저장 원자성 PASS. 각6개 harness 클래스 격리 컴파일·실행 전후 fresh2pass 릴리스518파일/제품126소스·219클래스·165JAR·JDK492파일 검토 및 기존 실제71파일/4턴·95검사/모의 증거 재검증 PASS. 전체 Maven/제품 Java/React·실제 운영/유료 검사는 재실행하지 않았다.
- **Decisions / assumptions verified:** 최초 작업본31검사/HTTP26은 통과했지만 Eclipse31검사는10오류였다. 두 체크아웃이 같다는 조건이 기존 비채팅 Java19파일 차이 때문에 틀렸음을 확인해, 실제 모델 증거는 작업본 현재 입력과 대조하고 Eclipse는 자체 릴리스를 별도로 검증하도록 수정했다. 초기 입력/결과와 기존19차이를 보존했으며, 새 검사도 차이와 모델 증거 적용 범위를 보고한다. 역사적 승인 유효기간은 원래 실행 시점 기준으로 확인하며 새 권한으로 갱신하지 않는다. 현재 체크아웃 소스가 변하면 해당 고정 증거를 거부한다. 해시/receipt는 신원/출처 attestation이나 운영 권위가 아니다.
- **Open issues / blockers:** 사람 의미/스타일/스포일러 검토·청구/count 과금·수동 운영 인수는 사용자 담당이며 다음 개발을 막지 않는다. 미선택17턴/일반 표현·반복·운영 MySQL/CORS/배포와 실제 사용자/제공자 통합은 이번 검증 범위 밖이다. 이전 TV 보류/61쌍·원래 PROOF_EXACT_SET 차단/잠금/예약은 유지한다. 검사 결과 TECHNICAL_CHECKS_PASSED지만 executionAuthority NONE·paidExecutionApproved/liveReady false다.
- **Next single feature:** SSE 스트리밍·서버 취소 구현. 인증/소유권·구조화 출력/실제 ID 검증·저장 원자성을 유지하고, 진행/실제 토큰/완료/오류·취소·부분 저장·재접속의 구체 범위는 현재 코드 조사 후 한 단일 기능으로 정한다. 이번에는 SSE 구현을 시작하지 않았다.
- **First files to inspect next session:** AGENTS.md·AI_ROADMAP.md·이 기록·AI_REMAINING_2026-12-11.md, ConversationController/ConversationService/ChatHistoryStore/ChatRouter/TurnBudget/OpenAiClient와 프런트 chatApi/ChatPage 및 관련 테스트. 새 검사 문서/JSON·양쪽 target/chat-runtime-checks-20261211 최신 checks/result를 참고한다. Eclipse F5만 필요하며 backend/IDE 재시작은 필요 없다.

- **Current phase / status:** 2026-12-11 KST. [최소 연결 검사와 실제 평가](AI_CHAT_QUALITY_CONNECTION_2026-12-11.md) 완료. 실제 gpt-6-luna/default 연결 count1/생성1과 Q01/Q03/Q07의3사례/4턴 평가 count6/생성6이 통과했다. 선택4턴 RECORDED·미선택17턴 유지. 의미 품질 UNJUDGED·독립 사람 PENDING이며 일반 품질/운영 인증은 아니다.
- **Completed in this session:** count 과금 VERIFIED 계약은 유지하고, UNKNOWN 경로에는 명시적 위험 수락·외부 고정된 실제 연결 성공 receipt·현재 소스/단가/승인 핀을 요구하도록 양쪽 Python/Java 가드를 수정했다. 소액 연결 검사에 입력1024/출력128·count3초/생성20초/프로토콜30초/부모60초·고정 HTTPS·재시도0·공통 잠금·fsync/SHA journal을 구현했다. 연결 성공 후 이번 사용자 승인에서 파생한 단일 평가 권한만 사용했으며 승인/잠금/예약을 보존했다. 결과/4턴 응답은 [새 결과 JSON](evaluation/chat-quality-connection-result-v1.json)에 있다.
- **Files changed:** 수정 chat_quality_provider.py/QualityProviderSession.java/ChatQualityProviderDriver.java/test_chat_quality_provider.py, 신규 chat_quality_connection.py/test_chat_quality_connection.py/설명 문서/결과 JSON 및 진행/잔여 문서 총10파일. Eclipse 지침/차이 확인·기존6파일 target 백업·선택 동기화·해시 대조했다. 초기 실행 환경3입력도 별도 백업했다. baseline1778 중 의도한 양쪽12항목 외1766항목 및 진행 이력 byte를 보존했다. 제품 main Java/설정/프런트·과거 실패/유료/사람/준비 증거는 변경하지 않았다.
- **Tests run and results:** 양쪽 python -B target/chat-quality-connection-20261211/run_checks.py 최종95 PASS(기존75+제공자 신규1+연결19, 실패/오류/skip0; 작업본126.668s/Eclipse118.656s). 실제 SDK+가짜 H2/HTTP20시나리오·중복2회/5경계crash/재실행5회 거부 유지, 신규 무키 실제 Python 자식 Git 부트스트랩·source drift·시간초과 잠금·과금/receipt/승인 유형·12개 Java receipt 변조 거부 PASS. Java UNKNOWN Grant 양성은 작업본만, Eclipse는 실제 실행 거부를 확인했다. 신규9클래스 격리 컴파일·현재142입력 및 릴리스518파일/제품126소스·219클래스·165JAR·JDK492파일 fresh2pass 검토 PASS. 앞선94검사 결과도 보존했다. 전체 Maven/제품 Java/React·운영 종단 간 검사는 실행하지 않았다.
- **Decisions / assumptions verified:** 사용자 ‘진행해줘’는 앞서 공개한 최소 연결 후 평가·제안 통합$0.20·count 과금 불명 수락 범위에 연결했다. 실제 호출은 count7/생성7이며 모델은 제공된 카탈로그 후보를 사용해 실제 추가 도구 호출은0이었다(모의 검사는3호출). 보고된 입력22924/출력995의 생성 명목 추정$0.0027899/보수 추정$0.006851350·예약$0.03518680 보존이며 실제 청구/count 별도 과금·잔액은 UNKNOWN이다. 키는 승인/공통 잠금 후 서버 환경에서만 사용하고 값/헤더/오류 원문을 출력하지 않았다. 처음 Git PATH 누락으로 Python 실행기가 요청 전 종료한 사실을 무키 재현했다. 자식 잠금/journal 없음·API0을 확인해 요청 전 실행 환경만 수정하고 새 핀으로 진행했으며, 최초 잠금/실패 결과/입력을 보존했다. 실제 요청 실패 재전송은0이다.
- **Open issues / blockers:** 독립 사람의 의미/스타일/스포일러 판정, 실제 청구/count 과금 확인, 미선택17턴·일반 표현/반복·운영 사용자 통합 검증이 남았다. 과거 TV 보류·사람61쌍·원래 운영 권위 차단/예약은 유지한다. 이번 제한된 평가 권한은 사용 완료이며 운영 권위/추가 유료 실행 권한으로 승격하지 않는다. 추가 준비 구현을 다음 기능으로 남기지 않는다.
- **Next single feature:** 새 결과 JSON의 실제4턴에 대한 독립 사람 품질 검토와 판정 입력 정리. 이번 고정 계약 통과와 모델 의미 품질/사람 승인을 구분한다. 기존 승인으로 자동 재실행하지 않는다.
- **First files to inspect next session:** AGENTS.md·AI_ROADMAP.md·이 기록·AI_REMAINING_2026-12-11.md, 새 연결 문서/결과 JSON의4턴·ready/승인/receipt/journal SHA, target/chat-quality-connection-20261211의 최종95검사·startup-fixed/actual-result·live-summary. Eclipse F5만 필요하며 backend/IDE 재시작은 필요 없다.

- **Current phase / status:** 2026-12-11 08:41 KST. 소규모 실제 모델 평가 진입 조건을 읽기 전용으로 재검토했다. 계정 접근/count 과금 확인 자료가 없어 실제 평가는 미실행이며 executionAuthority NONE·NOT_RUN·UNJUDGED·사람 PENDING을 유지한다. 새 구현/준비 기능을 추가하지 않았다.
- **Completed in this session:** 양쪽 기존 실행 증거464파일/현재139입력 핀·실행계획과 고정 릴리스 fresh2pass 대조 PASS. 공개 Standard gpt-6-luna 가격은 입력$0.10/출력$0.50(1M)로 계획과 같고 계획의24시간 유효기간 이내다. 사용자는 $5 충전/API 연결 상태를 설명했으며 잔액 자체는 직접 조회하지 않았다.
- **Files changed:** 이 진행 기록만 양쪽 선택 동기화하고 target/chat-quality-provider-adapter-20261211/account-review-*에 양쪽 기존 문서 백업/결과를 저장했다. 코드·고정 소스/준비 요약·실행계획/양식·기존 증거/잠금/예약은 변경하지 않았다.
- **Tests run and results:** 기존 MOCK SDK 증거 재검증과 현재 릴리스518파일/제품126소스·219클래스·165JAR·JDK492파일 fresh2pass 재검토 양쪽 PASS. Eclipse 초기 ISOLATED_REVIEW_GIT는 샌드박스 경로 접근 거부였고 권한을 적용한 읽기 전용 재검토에서 통과했다. 기존75개 회귀·SDK 모의 시나리오·실제 count/생성·전체 Maven/React·DB/운영 검사는 재실행하지 않았다. 이번 실제 외부 호출0이다.
- **Decisions / assumptions verified:** 프로세스 환경에 OPENAI_API_KEY라는 변수 이름이 존재함만 확인했으며 값은 읽거나 출력하지 않았다. 충전/연결 사실만으로 특정 모델/count API 접근·count 과금/현재 잔액을 확인 완료로 승격하지 않는다. 공식 가격표/토큰 count 문서에 별도 count 과금 조건이 명시됐음을 확인하지 못했으므로 무료라고 가정하지 않는다. 근거: https://developers.openai.com/api/docs/pricing.md 및 https://developers.openai.com/api/docs/guides/token-counting.md.
- **Open issues / blockers:** 연결된 도구에 계정 접근/과금 조회 기능이 없고 사용자가 설명한 상태에도 count 접근/과금 확인은 포함되지 않았다. clearance.json/approval.json을 만들거나 UNVERIFIED/NOT_REQUESTED 양식을 유효 권한으로 바꾸지 않았다. 실제 접근/과금 확인 자료와 현재 계획에 연결된 명시적 실행 승인 전에는 현재 provider_preflight 경로를 실행할 수 없다.
- **Next single feature:** 계정의 모델/count 접근·과금 조건 확인 후 기존3사례/4턴·생성9/count9·제안$0.20 범위의 실제 모델 평가. 모의 성공·환경변수 이름·충전 설명을 실제 평가 통과로 간주하지 않는다. 추가 오프라인 준비 구현은 필요 없다.
- **First files to inspect next session:** AGENTS.md·이 기록·AI_REMAINING_2026-12-11.md, docs/evaluation/chat-quality-provider-ready-v1.json의 WORKING 계획/핀, scripts/chat_quality_provider.py의 provider_preflight/execute_provider. 문서 변경만 있어 Eclipse F5 외 backend/IDE 재시작은 필요 없다.

- **Current phase / status:** 2026-12-11 KST. [평가용 제공자 어댑터·영속 증거](AI_CHAT_QUALITY_PROVIDER_ADAPTER_2026-12-11.md) 구현과 필요한 준비까지 완료했다. OFFLINE_COMPLETE_AWAITING_EXTERNAL_CLEARANCE·origin MOCK_SDK·executionAuthority NONE·실제 모델 NOT_RUN·의미 품질 UNJUDGED·사람 PENDING이다. 실제 외부 호출0이며 신규 실제 예약/계정·키 열람은 하지 않았다.
- **Completed in this session:** 고정 SDK 제공자 경로, 승인 digest 공통 CREATE_NEW 잠금, force(true)·SHA 체인 단계별 journal, 읽기 전용 prefix 복구/변조 거부, 최종 payload/count·모델/tier/usage·도구/ID/근거·시간/비용 가드를 구현했다. 잠금/예약은 실패·불명·crash에도 보존하고 자동 재전송하지 않는다. 양쪽 검증에 고정한 실행계획·공개 fixture·UNVERIFIED 확인 양식·NOT_REQUESTED 승인 양식·준비 manifest와 [준비 요약](evaluation/chat-quality-provider-ready-v1.json)을 생성했다. 추가 오프라인 준비 기능을 다음 작업으로 남기지 않는다.
- **Files changed:** 신규 scripts/java/QualityProviderSession.java·ChatQualityProviderDriver.java, scripts/chat_quality_provider.py·test_chat_quality_provider.py, 설명 문서·준비 요약 및 진행/잔여 문서 총8파일. Eclipse 지침/부재/차이 확인·기존2문서 target 백업 후 선택 동기화·SHA 대조했다. target/chat-quality-provider-adapter-20261211에 baseline824항목·실패 진단·양쪽 checks/실행 증거/ready·최종 검증을 보존했다. 변경 허용4문서 외 이전820항목 hash를 유지했고 이전 진행 이력은 byte 그대로 보존했다. 제품 main Java/설정/프런트·기존 유료/모의/준비/사람 결과는 변경하지 않았다.
- **Tests run and results:** 양쪽 python -B target/chat-quality-provider-adapter-20261211/run_checks.py 각75 PASS(기존55+신규20, 실패/오류/skip0; 작업본124.867s/Eclipse119.344s). 실제 SDK+가짜 HTTP 정상4턴(count9/생성9·도구3)과 오류19종, 별도 JVM 중복2회·5경계 강제 종료/5회 재실행 거부·prefix 복구·변조/승인 없는 전송 거부 PASS. 확인/승인 파서의 합성 양성/음성 검사는 작업본에서, Eclipse에서는 실제 실행 루트 거부를 확인했다. JDK17 신규9클래스 격리 컴파일, 각464파일 증거 hash·139입력 핀·준비 manifest 검증 PASS. 고정 릴리스518파일/제품126소스·219클래스·165JAR·JDK492파일을 전후 각 fresh2pass 확인했다. 초기 suite90초 초과·JSON 숫자 동등성·usage null 누락은 수정하고 실패 증거를 보존했다. 전체 Maven/제품 Java/React·운영 종단 간 검사는 실행하지 않았다.
- **Decisions / assumptions verified:** SDK 최종 JSON에서 count 입력을 추출하고 매 외부 경계 직전 현재 소스/남은 시간을 다시 검사한다. 실제 경로는 작업본·고정 API origin만 허용하며 외부 고정 계획/확인/새 승인 핀·24시간 유효기간·공통 잠금 후에만 서버 key supplier를 평가한다. JSON 승인 문구 자체는 사용자 신원/동의 증명이 아니다. fsync와 hash 체인은 Windows 디렉터리 전원 장애/호스트 무결성/적대적 ABA의 인증이 아니다. 공식 단가/count/tier를06:52:49 KST에 확인했고 제안$0.20·명목$0.021088/보수$0.05289680은 count 과금·실청구/계정 한도를 보장하지 않는다.
- **Open issues / blockers:** 계정 모델/count 접근·count 과금/사용량 확인, 유효한 현재 단가/확인 자료와 새 bound 명시적 실행 승인이 필요하다. real provider 경로는 컴파일/거부 경계만 검증했고 실제 호출은 하지 않았다. TV 보류·사람61쌍·청구 UNKNOWN·기존 권위 차단/예약은 유지한다. 모의 성공을 모델 의미 품질·운영 준비 완료로 세지 않는다.
- **Next single feature:** 외부 계정/count 과금 확인·현재 핀과 새 명시적 승인 확보 후 Q01/Q03/Q07의3사례/4턴 소규모 실제 모델 평가를 한 번 실행하고 독립 사람 판정을 수집한다. 단가 확인 후24시간 경과/소스 변경 시 핀을 갱신한다. 현재 준비 양식은 권한이 아니며 추가 준비 구현 세션은 필요 없다.
- **First files to inspect next session:** AGENTS.md·AI_ROADMAP.md·이 첫 기록·AI_REMAINING_2026-12-11.md, 새 어댑터 문서/준비 요약의 양쪽 ready/plan digest, scripts/chat_quality_provider.py의 provider_preflight/execute_provider와 QualityProviderSession. Eclipse F5만 필요하고 backend/IDE 재시작은 필요 없다.

- **Current phase / status:** 2026-12-11 KST. [실제 제공자 평가 실행 준비 패킷](AI_CHAT_QUALITY_EXECUTION_PACKET_2026-12-11.md) 작성/검토 완료. PREPARED_NOT_EXECUTABLE·승인 NOT_REQUESTED·executionAuthority NONE·approvalReady/liveReady/paidExecutionApproved false다. 사용자 요청의 준비 범위만 처리했다.
- **Completed in this session:** 공개 Q01/Q03/Q07의3사례/4턴·모델/tier·생성9/count9·입력2만/출력800·20초/턴/150초/전체·도구3·재시도0·제안$0.20과 중단/미실행/사람 판정 경계를 정리했다. 양쪽 모의 result/준비/draft/release/현재 소스 핀을 JSON에 연결하고 PROVIDER 증거 필드/상태 명세와7개 실행 전 조건을 작성했다. 기존 UUID 내부 모의 잠금과 scenario 종료 기록을 실제 공통 중복 방지/단계별 영속 journal로 간주하지 않는다.
- **Files changed:** 신규 docs/AI_CHAT_QUALITY_EXECUTION_PACKET_2026-12-11.md 및 docs/evaluation/chat-quality-execution-packet-v1.json, 진행/잔여 문서. Eclipse 지침/기존 차이 확인·기존2문서 target 백업 후4파일 선택 동기화·SHA 대조했다. target/chat-quality-execution-packet-20261211에799항목 baseline·양쪽 current-review/packet-verification·패킷 manifest·최종 보존 기록을 남겼다. 제품/설정/SDK/프런트·기존 준비/모의/계획/유료/사람 결과는 보존했다.
- **Tests run and results:** 양쪽 python -B target/chat-quality-execution-packet-20261211/review.py PASS(작업본14.666s/Eclipse14.871s). 각73파일 모의 증거/기존 계획 재검증과 현재 릴리스518파일/제품126소스/219클래스/165JAR/JDK492파일 fresh2pass 대조 PASS. 양쪽 python -B target/chat-quality-execution-packet-20261211/verify_packet.py PASS:동일 패킷 SHA c8ebc04350936b264714093054edf02196c823392f1032715e092c1cae1ec756·문서·41입력 핀/범위·Decimal 예산·권한/미구현 상태·기존 증거 연결 확인. 문서/자료 변경이라 신규 단위 검사·기존55개/SDK모의/전체 Java/React 회귀는 재실행하지 않았다.
- **Decisions / assumptions verified:** OpenAI Docs로2026-12-11 공개 gpt-6-luna/Standard 가격/count/tier 문서를 열람했다. 입력$0.10/출력$0.50(1M), 명목$0.021088/보수$0.05289680을 기존 계산과 대조했다. 계정 접근/사용량/count 별도 과금/청구는 확인하지 않았고 무료·총청구 상한을 가정하지 않는다.24시간 경과/조건 변경 시 재확인한다. 패킷은 명세 자료이며 PROVIDER 수집기/검증기를 구현하거나 기존 MOCK origin을 승격하지 않았다.
- **Open issues / blockers:** 실제 전송·계획/승인 digest 공통 잠금·호출 단계별 영속 기록·PROVIDER 검증기 미구현, 계정 접근/count 과금 미확인, 새 bound 실행 승인 미요청의7조건이 남았다. 과거 TV 보류·사람61쌍·청구UNKNOWN/권위 차단/기존 예약은 유지한다. 실제 생성/count API·서비스DB·TMDB·신규 실제 예약0이며 SDK 호출/운영 앱 재시작도0이다. 준비 결과를 모델 의미 품질 통과로 세지 않는다.
- **Next single feature:** 실제 제공자 어댑터·공통 실행 잠금·영속 요청 journal·PROVIDER 증거 검증기의 무키 dry-run 구현. 새 프로세스/UUID 중복·crash/timeout/usage 불명·중간 턴 실패·payload drift·승인 없는 전송0을 fake 전송으로 검증한다. 실제 실행기 digest가 고정된 뒤 계정/요금 확인·새 승인에 연결한다. 이번에는 다음 구현을 시작하지 않았다.
- **First files to inspect next session:** AGENTS.md/AI_ROADMAP.md/이 첫 기록·AI_REMAINING_2026-12-11.md·새 실행 준비 문서/JSON·양쪽 target current-review/packet-verification 및 원 모의 result, chat_quality_sdk_mock.py/ChatQualitySdkMock.java와 OpenAiClient/AiConfig/TurnBudget/ChatRouter/RecommendationProvenance. Eclipse F5만 필요하며 backend/IDE 재시작은 필요 없다.

- **Current phase / status:** 2026-12-11 KST. [평가 SDK 요청 가드·증거 수집 모의 구현](AI_CHAT_QUALITY_SDK_MOCK_2026-12-11.md) 완료. 실제 제품 SDK/ChatRouter/JPA와 loopback 가짜 서버/H2를 연결했다. origin=MOCK_SDK·executionAuthority=NONE·실제 모델 평가 NOT_RUN·의미 품질 UNJUDGED·사람 PENDING이다.
- **Completed in this session:** Q01/Q03/Q07의3사례/4턴에 고정 모델/default tier·최종 요청/count wire 일치·분류544/출력800/턴·입력2만/생성·생성9/count9·20초/턴/150초/전체/count3초·동시성1·반복1(재실행0)/재시도0·도구3/비공개 도구 차단을 구현했다. count 전 보수 예약과 CREATE_NEW 잠금은 실패/timeout/usage 불명에도 유지한다. 새 선택 턴/미선택13사례17턴/중단 후NOT_RUN·요청/턴 SHA·안전한 실패·전체 파일 집합/result 외부 핀 재검증을 추가했다. 실제 제공자용 실행 경로는 없다.
- **Files changed:** 신규 scripts/chat_quality_sdk_mock.py/test_chat_quality_sdk_mock.py, scripts/java/ChatQualitySdkMock.java, 설명 문서; 잔여/진행 문서 갱신. Eclipse 지침/부재/차이 확인 후6파일 선택 동기화·기존2문서 target 백업·SHA 대조했다. target/chat-quality-sdk-20261211에145항목 baseline·실패한 초기 모의 진단·양쪽 checks/73파일 증거/result 핀/최종 보존 기록을 남겼다. 제품 Java/설정/SDK버전·프런트·기존 평가/준비/계획/모의/유료/사람 결과는 보존했다.
- **Tests run and results:** 양쪽 python -B target/chat-quality-sdk-20261211/run_checks.py 각55 PASS(기존50+신규5, 작업본62.614s/Eclipse72.137s 전체 시간), 실패/skip0. 각 실제SDK 정상4턴(가짜 count9/생성9·도구3), 오류15종, 정책14검사 PASS. 신규 검사는 payload/usage/상태/ID/도구/정책15변조와 파일 추가/누락/변조6상황도 거부했다. JDK17로 새 harness6클래스 격리 컴파일·고정 릴리스518파일/제품126소스/219클래스/165JAR/JDK492파일 전후 각2pass 재검토·기존 계획 재검증·73파일 증거 재검증 PASS. 초기 경로 구분자/byte 대조·H2 연결 유지/컬럼·SDK 모델 union/서버 provenance 메시지 인덱스·테스트 시계 문제는 수정하고 실패 기록은 보존했다. 전체 Maven/Java/React 회귀와 운영 종단 간 검사는 실행하지 않았다.
- **Decisions / assumptions verified:** OpenAI 공식 count 문서를 확인해 model/input/instructions/tools/text/reasoning/tool_choice/parallel_tool_calls를 실제 직렬화된 최종 생성 payload에서 count로 전달했다. 제품의 생략 tier만 테스트 어댑터에서 default로 고정하고 제품 코드는 바꾸지 않는다. 공개 fixture 명령문은 데이터이며 가짜 SDK는 코드의 고정 loopback URL/가짜 키만 사용한다. 정상 모의 예약$0.05283630은 청구/실제 예약이 아니다. 본문 ID999999 대신 신뢰 메타데이터의102와 당시 '우주 배경'을 후속 이유에 연결했다.
- **Open issues / blockers:** approvalReady/liveReady/paidExecutionApproved=false 유지. 새 PROVIDER 실수집/실행 승인·계정 접근/현재 단가/실제 count 과금·실제 모델 품질/사람 독립성은 미검증이다. 원 DRAFT/구 MOCK 계약을 변경하거나 과거 승인/실패/예약을 승계하지 않았다. 과거 TV 보류·사람61쌍·청구UNKNOWN/기존 권위 차단은 유지한다. 모의 SHA/검사는 호스트 무결성/적대적 ABA attestation이 아니다. 실제 외부 생성/count API·서비스DB·TMDB·신규 실제 예약0이다.
- **Next single feature:** 실제 제공자 평가의 실행 준비·승인 패킷 구체화. 이번 양쪽 모의 증거를 고정해 현재 소스/실행계획·실제 제공자용 수집 계약·계정/과금/가격 확인·새 실행 범위/한도와 중단/결과 검토를 연결한다. 구체적 검토 결과를 만든 뒤 새 명시적 승인 경계를 적용하며 이번 모의 도구로 실제 호출하지 않는다.
- **First files to inspect next session:** AGENTS.md/AI_ROADMAP.md/이 첫 기록·AI_REMAINING_2026-12-11.md·새 SDK 모의 문서/실행기/Java/검사와 양쪽 target checks/result·기존 준비/계획 핀·OpenAiClient/AiConfig/TurnBudget/ChatRouter/provenance. 이번 단일 기능은 종료했으며 다음 기능은 시작하지 않았다. Eclipse F5만 필요하며 backend/IDE 재시작은 필요 없다.

- **Current phase / status:** 2026-12-11 KST. [소규모 실제 모델 평가 실행계획](AI_CHAT_QUALITY_PILOT_PLAN_2026-12-11.md) 수립 완료. DRAFT_NOT_EXECUTABLE·승인 NOT_REQUESTED·executionAuthority=NONE이며 실제 호출은 하지 않았다.
- **Completed in this session:** 현재 경로를 조사해 Q01/Q03/Q07의3사례/4턴·분류4+선택루프최대4+이유1=생성최대9회·입력 확인최대9회(HTTP18)로 제한했다. 입력2만/요청·출력800/턴(분류544)·20초/턴·150초/전체·순차1/반복1/재시도0과 경로/도구/중단/증거 정책을 정했다. 미선택13사례/17턴과 중단 후NOT_RUN을 구분한다. Decimal 비용 계산/고정 입력 기반 계획 생성기를 추가했다.
- **Files changed:** 신규 scripts/chat_quality_pilot_plan.py/test_chat_quality_pilot_plan.py, docs/evaluation/chat-quality-pilot-plan-v1.json, 설명 문서; 잔여/진행 문서 갱신. target/chat-quality-pilot-plan-20261211에125항목 baseline·원 준비 핀·문서 백업·양쪽 draft/검증 기록을 남겼다. Eclipse 대상 지침/차이·신규 부재 확인 후6파일 선택 동기화·기존2문서 백업·SHA 대조했다. 제품 Java/설정/SDK 버전·기존 평가/모의/유료/사람 결과·준비 패킷·프런트는 보존했다.
- **Tests run and results:** 양쪽 python -B target/chat-quality-pilot-plan-20261211/run_checks.py 각50 PASS(준비13+계약22+신규15, 작업본27.017s/Eclipse18.470s), 실패/skip0. 실제 고정 파일 기반 draft 생성/재검증 각각PASS(0.792s/0.522s). 신규15개 최초 검사PASS(11.517s), 기본 CLI DISABLED 확인. 범위/예산/가격/도구/네트워크 확대·승인/파일 변조·신구 소스 drift·정확 Decimal 산술을 검증했다. 캐시된SDK4.105.0의 inputtokens 관련 builder 필드는 javap으로 읽기 전용 확인했다. 제품 Java/SDK 호출·Java/React 회귀·실제 모델/입력 확인 API·DB/사람 판정은 실행하지 않았다.
- **Decisions / assumptions verified:** OpenAI Docs 스킬로 공식 모델/가격/토큰 확인/service_tier 문서를2026-12-11 열람했다. 기존 평가 이력과 같은 gpt-6-luna·default tier를 제안하며 운영 모델/키는 읽거나 바꾸지 않는다. 공식 Standard 입력$0.10/출력$0.50(1M) 기준 생성비 계산$0.021088, 보수 입력$0.25+1.10완충$0.05289680, 새 제안 예산$0.20/현재 신규 예약$0.00이다. 입력 확인 API 별도 과금은미확인·무료 가정 없음·전체 청구 상한 보장 아님. reasoning effort는 제품처럼 생략하고 출력 상한에 비가시 토큰도 포함한다.
- **Open issues / blockers:** 평가 SDK 가드/실제 wire와 count payload 일치·신규 PROVIDER 증거 계약은 미구현이다. 계정 접근/입력 확인 과금·현재 단가·새 실행 승인 확인 전 approvalReady=false 유지. 기존 MOCK 계약/16사례 전체 평가를 완화하거나 부분 범위를 전체 품질로 확대하지 않는다. 과거 TV 보류·사람61쌍·청구UNKNOWN/기존 권위 차단/실패·예약을 유지한다. 실제 생성/토큰 확인/서비스DB 접근/신규 예약0이며 기존 승인·지출 추정은 승계하지 않는다.
- **Next single feature:** 평가용 SDK 요청 가드와 신규 증거 수집 어댑터의 모의 구현/검증. 고정 모델/default tier·경로/공개 입력·단계별 count/생성/출력/시간/도구/예약·중단/기록 정책을 가짜 SDK에서 검증한다. 실제 호출/서비스DB/과거 승인 승계는 제외하고 구체적 구현 검증 뒤 별도 실행 승인을 받는다.
- **First files to inspect next session:** AGENTS.md/AI_ROADMAP.md/이 첫 기록·남은 작업·새 실행계획 문서/JSON/계산기/검사와 양쪽 target draft, OpenAiClient/AiConfig/TurnBudget/ChatRouter·신뢰 참조/provenance·기존 MOCK 계약. 실제 구현 전 공식 문서/모델 접근/가격 조건을 재확인한다. 이번 단일 기능은 종료했으며 다음 기능은 시작하지 않았다. Eclipse F5만 필요하고 backend/IDE 재시작은 필요 없다.

- **Current phase / status:** 2026-12-11 KST. [응답 증거·판정 입력 계약](AI_CHAT_QUALITY_CONTRACT_2026-12-11.md) 완료. 공개16사례/21턴의 모의 입력 연결을 검증했다. 실제 모델 평가 NOT_RUN·의미 품질 UNJUDGED·사람 PENDING 유지.
- **Completed in this session:** 기존 준비 manifest/fixture/소스 핀→질문·가시 catalog/연구 자료→턴 체인/응답 SHA→A/B 사례별 응답/근거/판정을 연결했다. 누락·중복·변조·잘못된 ID/인용·미실행 은폐를 거부한다. valid한 부정 판정·UNKNOWN/근거 부족·이견은 보존하고 자동 정답/다수결을 만들지 않는다. HUMAN 자기 선언도 실제 신원/독립성 인증으로 승격하지 않는다.
- **Files changed:** 신규 scripts/chat_quality_evidence_contract.py/test_chat_quality_evidence_contract.py, 설명 문서; 잔여/진행 문서 갱신. target/chat-quality-contract-20261211에 원본67항목 baseline·기존 준비 핀·문서 백업·양쪽 모의 입력/결과·보존 기록을 남겼다. Eclipse 대상 지침/신규 부재/차이 확인 후5파일 선택 동기화·기존2문서 백업·SHA 대조했다. 이전 준비 도구/fixture/패킷·제품 Java/설정·held-out/과거 유료/사람 결과·프런트는 수정하지 않았다.
- **Tests run and results:** 양쪽 python -B target/chat-quality-contract-20261211/run_checks.py 각35 PASS(준비13+신규22, 작업본13.911s/Eclipse9.452s), 실패/skip0. 별도 파일 기반 모의 시연·재검토 각각 PASS(0.640s/0.405s):16사례/21턴=RECORDED19·FAILED1·NOT_RUN1, 이견Q15·미해결15사례 유지. 기본 CLI DISABLED 확인. 신규22개만의 최초 검사도 PASS(10.480s). Java/React/실제 제공자/사람 판정은 실행하지 않았다.
- **Decisions / assumptions verified:** 응답은 명시적 MOCK 표식이며 모의 판정은 사람 양식의 대필이 아니다. 정확 인용 존재/해시 일치는 의미적 함의를 입증하지 않는다. 보고된 PASS/FAIL을 실제 제품 검사 결과로 부르지 않는다. 파일당2MiB·응답4000자·선정5개·인용12개 상한과 경로/정션/중복 키/엄격 타입 검증, 입력·준비 소스 전후 해시 대조를 적용했다. 네트워크/DB/키·환경 설정/서브프로세스/유료 실행기를 사용하지 않는다.
- **Open issues / blockers:** 실제 PROVIDER origin은 이 MOCK 계약에서 거부한다. 실제 응답 수집 어댑터·실행 단계별 요청/토큰/시간/도구/비용 상한·현재 모델/가격·새 승인과 실제 품질/사람 독립성 검토는 별도다. 기존 TV 보류·사람61쌍·청구UNKNOWN/이전 권위 차단·과거 실패/예약을 유지한다. OS/호스트 무결성·적대적 ABA attestation은 보장하지 않는다. 현재 결과는 실행 권한 NONE/실제 제공자 호출0이다.
- **Next single feature:** 현재 소스 기준 소규모 실제 모델 평가 실행계획 수립. 작은 공개 범위·모델/증거 수집 어댑터·단계별 상한·중단/기록 정책·최신 단가와 전체 비용 한도를 구체화한다. 승인 전 실제 호출/서비스DB 접근은 하지 않는다.
- **First files to inspect next session:** AGENTS.md/AI_ROADMAP.md/이 첫 기록·남은 작업·새 계약 문서/검증기/검사와 target 모의 결과, 기존 준비 패킷/공개16사례, OpenAiClient/TurnBudget 및 현재 웹 응답 계약. 이번 단일 기능은 종료했으며 다음 기능은 시작하지 않았다. Eclipse F5만 필요하고 backend/IDE 재시작은 필요 없다.

- **Current phase / status:** 2026-12-11 KST. [모델 품질 평가 준비](AI_CHAT_QUALITY_REVIEW_2026-12-11.md) 완료. 공개 합성 개발16사례·9개 기준·빈 A/B 검토 양식과 해시 고정 준비 도구를 추가했다. 평가 NOT_RUN·의미 품질 UNJUDGED·사람 PENDING 유지.
- **Completed in this session:** 필수조건/소재/TV시간/후보부족/조건변경/후속참조/개인화/다양성/간결함·스포일러/미보유 사실/외부·OTT·흥행·리뷰를 나눴다. 자동 사실/계약 확인과 가시 근거 인용을 요구하는 사람 의미 판정을 구분했다. 과거 TV 최초 거부 위치 미확인과 이후 현재 파서의 제한된 미실행 페이지 동작 제외 규칙을 구분해 기록했다. 과거 실패를 현재 통과/실패로 소급 변경하지 않았다.
- **Files changed:** 신규 scripts/prepare_chat_quality_review.py/test_prepare_chat_quality_review.py, docs/evaluation/chat-quality-review-v1.json, 설명 문서; 잔여/진행 문서 갱신. target/chat-quality-review-20261211에 원본30입력 해시·문서 백업·양쪽 준비 패킷/검증 기록을 남겼다. Eclipse 대상 지침/차이·신규 부재 확인 후6파일 선택 동기화·기존2문서 백업·SHA 대조. 제품 Java/설정·기존 corpus/held-out/사람 양식/유료 결과·실행기/릴리스는 수정하지 않았다.
- **Tests run and results:** python -B -m unittest discover -s scripts -p test_prepare_chat_quality_review.py 양쪽13 PASS(작업본2.360s/Eclipse1.608s), 실패/skip0. 기본 CLI DISABLED 확인. 양쪽 --prepare/verify는 실제 고정 파일로16사례·21계획턴·5파일 패킷을 생성/검증했다. 중복/누락/범위·source drift·출력 변조/추가 파일·해시 전용 비UTF8 입력·미판정/호출0 유지 검사를 포함한다. Java/React/실제 모델·웹/사람 판정은 이번에 실행하지 않았다.
- **Decisions / assumptions verified:** 새 사례는 전부 공개 합성 개발용이며 실제 Content/외부 제공 사실이나 held-out 평가가 아니다. 기존 개발/검증/corpus/판정 파일은 도구에서 해시만 읽고 질문으로 재사용하지 않는다. 준비 plan은 model=null·허용/실제 제공자 호출0·executionAuthority=NONE·청구UNKNOWN이며 과거 승인/예약을 승계하지 않는다. 네트워크/DB/키·환경 설정/서브프로세스를 사용하지 않는다. 패킷 검증은 원래 빈 양식만 검증하며 작성된 사람 판정의 수용기는 아니다.
- **Open issues / blockers:** 실제 추천/응답 품질·새 모델/최신 가격·실행 상한/승인·독립 사람 판정/현재 청구는 미확인이다. 두 양식만으로 독립 사람 검토가 성립하지 않는다. 기존61쌍 사람 검토·TV 보류·원래 운영 권위 차단은 유지한다. 새16개나 이전 계층별 회귀를 종합 정확도/만족도 점수로 합산하지 않는다. 공개 개발 세트와 독립 검증은 분리해야 한다.
- **Next single feature:** 공개16사례의 응답 증거·판정 입력 계약 검증. 모의 응답으로 사례/턴/가시 근거/응답 해시/판정 연결과 누락 거부를 확인한다. 실제 유료 실행은 새 계획·한도·명시적 승인 뒤 별도로 다룬다.
- **First files to inspect next session:** AGENTS.md/AI_ROADMAP.md/이 첫 기록·남은 작업·AI_CHAT_QUALITY_REVIEW_2026-12-11.md, 새 공개fixture/준비 도구/검사·양쪽 target 패킷, WebSearchEvidence/KoreanOttSources/ChatRouter 및 기존 사람 검토 안내. 이번 단일 기능은 종료했으며 다음 기능은 시작하지 않았다. Eclipse F5 갱신만 필요하고 backend/IDE 재시작은 필요 없다.

- **Current phase / status:** 2026-12-11 KST. [React 채팅 사용자 흐름 검증](AI_CHAT_UI_FLOW_2026-12-11.md) 완료. 계정 전환/만료 경계를 보완하고 로컬 합성 HTTP API·실제 IAB 브라우저로 확인했다. [남은 작업](AI_REMAINING_2026-12-11.md) 갱신.
- **Completed in this session:** ChatPage가 token storage 변경/clear·auth:expired를 구독하고 계정별 화면을 새로 만들어 기록/초안/상세와 이전 요청을 제거한다. Axios는 요청 당시 토큰이 현재 토큰과 같은 401만 세션을 만료시킨다. 브라우저에서 발견한 로그인 안내 소실 경쟁도 수정했다. 명시적 --serve·loopback 임시 포트·900초 제한·CSP·메모리 합성 API 및 경계 검사를 추가했다.
- **Files changed:** recommend-front/src/components/ChatPage.js/ChatPage.test.js, src/api/axiosInstance.js/axiosInstance.test.js, src/App.test.js, 신규 scripts/chat-ui-fixture.cjs/chat-ui-fixture.test.cjs; 백엔드 설명/잔여/진행 문서3개. target/chat-ui-flow-20261211에 baseline64·기존 프런트 원본/문서 백업·React/브라우저 결과·스크린샷·최종 보존 기록을 남겼다. Eclipse는 지침/차이 확인 후 문서3개만 선택 동기화하고 기존2문서를 target에 백업·SHA 대조했다. 백엔드 Java/설정/릴리스와 프런트 기존 CSS/출처 렌더러·의존성 변경은 보존했다.
- **Tests run and results:** 프런트 npm test -- --watchAll=false --runInBand 최종12 suite/88 PASS(기존83+신규5, 12.675s), 실패/skip0; node --test scripts/chat-ui-fixture.test.cjs 1 PASS(168.8702ms). REACT_APP_API_BASE_URL=/·CI=true npm run build 성공(main.7c4bc59f.js). IAB 실제 브라우저13흐름 PASS: 생성/전송 잠금/카드·출처/HTML 텍스트/상세 닫기·초안·포커스/새로고침/503·수동 재전송/401 안내/계정 전환·지연 응답 격리/삭제 확인·취소/다른 탭 로그아웃. 최종 서버 전송5=정상3+실패2·상세2·삭제1, 원래 계정 복원 메시지6개. 자동 브라우저 러너 통과 수가 아닌 수동 도구 실행 결과다. 최초 안내 경쟁과 합성 서버 GET /login 경로를 수정 후 최종 빌드로 재검사했다.
- **Decisions / assumptions verified:** 합성 HTTP 서버는 실제 Spring/JWT/로그인이 아니며 이전 Spring/H2 검증과 별도다. 공개 합성 계정/작품만 사용하고 외부 연결/이미지는 CSP로 제한했다. 테스트 탭·합성 토큰을 정리하고 임시 서버2개를 종료했다. 계정 변경 시 프런트 abort가 서버 작업 취소를 보장하지 않음도 확인했다. caniuse-lite 노후/Node fs.F_OK deprecation 안내는 남아 있으며 의존성 자동 업데이트는 하지 않았다.
- **Open issues / blockers:** 실제 비밀번호 로그인·Spring+React 통합/운영 CORS·모바일/다른 브라우저·실제 모델/OTT 품질·현재 청구/사람 판정·SSE/서버 취소·선택적 벡터 검색은 별도다. 동일 탭 임의 token 변경 전체를 다루는 전역 세션 저장소는 추가하지 않았다. 기존 운영 권위/청구/승인을 새로 연결하거나 과거 승인/증거를 repin하지 않았다. 실제 키/서비스DB/제공자 API/유료 실행0. 전체 Maven·기존 백엔드105검사는 이번 프런트 작업에서 재실행하지 않았다.
- **Next single feature:** 모델 품질 평가 준비. 공개 대표 사례·판정표·기존 TV 보류 조건을 정리하여 평가 범위를 구체화한다. 실제 유료 요청/서비스DB 접근은 자동 실행하지 않으며 새 범위·한도·명시적 승인이 필요하다.
- **First files to inspect next session:** AGENTS.md/AI_ROADMAP.md/이 첫 기록·남은 작업·AI_QUALITY_CLOSEOUT_2026-12-01.md·AI_OTT_LIVE_RECHECK_2026-12-01.md, 기존 공개 평가 fixtures/판정표 및 ChatRouter/OpenAiClient 관련 응답 계약. 이번 단일 기능은 종료했으며 다음 기능은 시작하지 않았다. 프런트는 개발 화면 새로고침, Eclipse 문서는 F5로 갱신하면 된다. backend/IDE 재시작은 필요 없다.

- **Current phase / status:** 2026-12-11 KST. [격리 HTTP/JWT 채팅 통합 스모크](AI_ISOLATED_HTTP_CHAT_2026-12-11.md) 완료. 실제 보안 필터/컨트롤러를 loopback HTTP·H2·가짜 AI·임시 JWT로 검증했다. 기본 비활성·executionAuthority=NONE 유지. [남은 작업](AI_REMAINING_2026-12-11.md) 갱신.
- **Completed in this session:** 실제 SecurityConfig/JwtFilter/JwtUtil/ConversationController/ChatExceptionHandler와 이전 서비스 테스트 설정을 조립했다. 401 인증 6종, 타인 방 조회/전송/삭제 거부, 본문 userId 주입 거부, 방 생성→추천→후속 문맥/기록→삭제, AI 장애/허위 ID 시 무저장을 HTTP로 확인했다. 전후 fresh reader·JAR 경계·소스 핀·결과 schema·timeout 검사와 회귀 12개를 추가했다.
- **Files changed:** 신규 scripts/isolated_http_chat_smoke.py/test_isolated_http_chat_smoke.py, scripts/java/IsolatedHttpChatSmoke.java, 설명 문서; 남은 작업/진행 기록 갱신. target/isolated-http-chat-20261211에 baseline1875·기존 핀·실행/보존 도우미·결과를 기록했다. 대상 지침/차이/신규 부재를 확인해 Eclipse에 선택 복사·SHA 대조했고 양쪽 진행/잔여 문서는 target 아래 백업했다. 기존 제품 Java·설정·이전 실행기/Java·계획·릴리스·공유 컴파일 산출물은 유지했다.
- **Tests run and results:** 양쪽 python -B target/isolated-http-chat-20261211/run_checks.py 각105 PASS(기존93+신규 mock12, 실제 Java canary8 포함; 작업본93.675s/Eclipse61.757s), 실패/오류/skip0. 별도 run_actual.py는 실제 HTTP 26요청/인증 6종 각각 PASS(34.021s/41.523s), 전후 reader 각2pass·518파일 검증 PASS. 최초 일반 샌드박스의 CONTEXT SocketException 실패 run을 보존하고 loopback 허용 실행에서 동일 소스를 검증했다. 전체 Maven/프런트/브라우저/실제 모델 검사는 실행하지 않았다.
- **Decisions / assumptions verified:** 서버는 127.0.0.1 임시 포트만 사용하고 종료 후 결과를 쓴다. 테스트 서명 키/JWT는 JVM 메모리에서만 생성·사용하며 결과/인자/로그에 저장하지 않는다. 공개 합성 계정2/작품1·H2 create-drop·가짜 AiClient만 사용했다. Spring 환경/시스템 속성 설정·자식 환경을 제거하고 원본 main/운영 자동 설정을 실행하지 않는다. JVM512MiB·javac30초/Java90초·HTTP 최대32요청/64KiB·프록시/redirect 금지를 적용했다.
- **Open issues / blockers:** UI/브라우저·비밀번호 로그인/CORS·운영 자동 설정/실제 모델/OTT 품질·현재 청구/사람 판정·SSE/서버 취소·선택적 벡터 검색은 미검증 또는 별도 기능이다. 보존 검증기는 baseline1875·양쪽 seal 각519파일·동기화11파일·백업·기존646 index·원래3940 leaf/추가82개를 대조하며 원래 권위의 PROOF_EXACT_SET 차단을 유지한다. 적대적 ABA/OS hard deadline/호스트 무결성은 보장하지 않는다. 실제 비밀/서비스DB/외부 API/청구 조회·claim·신규 예약·유료 실행0, 청구UNKNOWN/currentSpendVerified=false·humanReview=PENDING 유지.
- **Next single feature:** 제품·프런트 회귀와 실제 사용자 흐름 확인. 기존 React UI와 로컬 테스트 백엔드로 카드/출처·세션 만료·오류·중복 전송·사용자 전환을 검증한다. 실제 제공자 호출/서비스DB/운영 권위 연결·과거 승인 승계는 제외한다.
- **First files to inspect next session:** AGENTS.md/AI_ROADMAP.md/이 첫 기록·남은 작업 문서; recommend-front/package.json, src/components/ChatPage.js/ChatPage.test.js, src/api/chatApi.js/chatApi.test.js 및 이번 HTTP 실행기/Java/결과. 이번 단일 기능은 종료했으며 다음 기능은 시작하지 않았다. Eclipse F5로 갱신하면 되고 backend/IDE 재시작은 필요 없다.

- **Current phase / status:** 2026-12-11 KST. [격리 릴리스 H2·가짜 AI 채팅 스모크](AI_ISOLATED_CHAT_SMOKE_2026-12-11.md) 완료. 실제 채팅 서비스/JPA를 메모리 DB로 검사했고 [남은 작업과 권장 순서](AI_REMAINING_2026-12-11.md)를 정리했다. 기본 비활성·executionAuthority=NONE 유지.
- **Completed in this session:** 새 Java 테스트 컨텍스트에 실제 ConversationService/ChatRouter/ChatHistoryStore/카탈로그 검색·도구·저장소와 가짜 AiClient만 조립했다. 소유권 선행 거부, 실제 Content ID/카드·기록 저장, 후속 문맥, 상세, 허위 ID/AI 오류 시 무저장, 방 삭제와 provider 밖 트랜잭션 경계를 확인했다. 전후 reader 검증과 classpath/JAR 경계·배타 run·timeout/출력 schema 검사·실패 후 검토를 결합했다.
- **Files changed:** 신규 scripts/isolated_chat_smoke.py/test_isolated_chat_smoke.py, scripts/java/IsolatedChatSmoke.java, 설명 문서·남은 작업 문서, 이 기록. target/isolated-chat-smoke-20261211에 baseline1819/기존 release-pins·회귀/실제 H2 결과·보존 도우미를 기록했다. 대상 지침/신규 부재/차이를 확인한 뒤 새5파일을 Eclipse에 선택 동기화·SHA 대조하고 진행 기록은 양쪽 target에 백업해 원본 이력 앞에 추가했다. 제품 Java/설정·기존 계약/작성기/reader/bootstrap/계획/.gitignore/릴리스는 변경하지 않았다.
- **Tests run and results:** 양쪽 python -B target/isolated-chat-smoke-20261211/run_checks.py 각93 PASS(기존80+신규13, 작업본82.850s/Eclipse51.314s), 실패/오류/skip0. 신규13은 mock orchestration/실제 ZIP 경계 검사이며 기존 실제 Java canary8개도 포함한다. 별도 run_actual.py는 실제 Spring/JPA·H2 메모리 DB·가짜 AI로7시나리오 PASS(57.424s/45.435s), 전후 reader 각2pass PASS. 초기 EntityManager 중복 주입 실패는 테스트 설정 Primary로 해결했고 실패 run도 보존했다. Hibernate manifest162,883bytes에 맞춰 새 감사기의 메타 상한을256KiB로 정했으며13개 JarIndex는 자기 JAR만 참조함을 확인했다. 전체 Maven/프런트·실제 HTTP/JWT/브라우저·서비스DB/외부 API 검사는 실행하지 않았다.
- **Decisions / assumptions verified:** 고정 jdbc:h2:mem:isolated_chat_<UUID>·create-drop과 공개 합성 계정2/작품1만 사용한다. AiConfig/실제 SDK/RecommendApplication.main/웹 서버는 기동하지 않는다. 테스트용 enabled는 가짜 AI 객체에만 적용하며 실제 키·모델·런타임 설정을 읽거나 활성화하지 않는다. JAR manifest Class-Path/Extension-List와 외부 JarIndex 참조는 거부한다. 빈 javac source path로 원본 소스 fallback을 막고 JVM512MiB·javac30초/Java60초·환경 제거·출력 제한을 적용했다. 기존 reader/authority 제한·승인 경계는 유지한다.
- **Open issues / blockers:** 현재 성공은 서비스 계층이며 HTTP/JWT·UI·실제 모델 품질/OTT TV 수용·운영 준비/승인·최종 청구/사람 판정·SSE/서버 취소·선택적 벡터 검색은 별도다. 적대적 ABA/OS hard deadline/호스트 무결성·서명 attestation은 보장하지 않는다. 최종 보존 검증은 baseline1819·양쪽 store 각519파일·새 run·기존646 index·원래3940 leaf/추가82개·설정/백업/동기화 SHA를 대조한다. 원래 권위는 PROOF_EXACT_SET 차단 유지. 실제 비밀/서비스DB/외부·청구 조회/운영 준비·승인/claim/예약/유료 실행0, 청구UNKNOWN/currentSpendVerified=false·추가 사용/전체 반영UNVERIFIED·humanReview=PENDING 유지.
- **Next single feature:** 격리 릴리스 기반 로컬 HTTP/JWT 채팅 통합 스모크. 공개 합성 계정·임시 테스트 인증·H2·가짜 AI로401/소유권과 방 생성→질문→기록→삭제를 실제 컨트롤러 경계에서 확인한다. 서비스DB/비밀/실제 제공자·유료 실행/기존 운영 권위 연결·과거 승인 승계는 제외한다.
- **First files to inspect next session:** AGENTS.md/AI_ROADMAP.md/이 첫 기록·남은 작업 문서; 새 H2 실행기/Java/회귀와 기존 reader·release-pins; 실제 ConversationController/SecurityConfig/JwtFilter/JwtUtil 및 기존 합성 HTTP/JWT 도우미(개인 launch/env/키는 읽지 않음). 이번 단일 기능은 종료했으며 다음 기능은 시작하지 않았다. Eclipse F5만 필요하고 backend/IDE 재시작은 필요 없다.

- **Current phase / status:** 2026-12-06 KST. [로컬 Java bootstrap 메타데이터 스모크](AI_ISOLATED_EVIDENCE_BOOTSTRAP_2026-12-06.md) 완료. 양쪽 기존 릴리스를 별도 JVM에서 검사했으며 앱 main/서버는 기동하지 않았다. 기본 비활성·실행 권위 NONE 유지.
- **Completed in this session:** 고정된 release3pin/검사기 소스 SHA와 reader 전후 검증을 결합했다. 별도 UUID run에서 공개 검사기만 컴파일·실행하고 모든 앱 클래스219개를 초기화 없이 로드해 출처와 public static void main(String[]) 서명을 확인한다. 고정 의존 anchor5개도 명시한 JAR 출처인지 확인한다. 전용 loader는 platform 부모와 명시한 classes/JAR만 읽어 ambient classpath/JarIndex/manifest Class-Path fallback을 막는다. 자식 실패에도 후행 reader를 시도하고 변조·timeout·잘못된 출력이면 성공을 발급하지 않는다.
- **Files changed:** 신규 scripts/isolated_evidence_bootstrap.py/test_isolated_evidence_bootstrap.py, scripts/java/IsolatedBootstrap.java, 설명 문서, 이 기록. target/isolated-evidence-bootstrap-20261206에 baseline1770·이전 release-pins·회귀/실제 JVM 결과/보존 검증 도우미를 기록했다. Eclipse 대상 지침/신규 부재/차이를 확인하고 새4파일을 선택 동기화·SHA 대조했으며 진행 기록은 양쪽 target에 백업하고 원본 이력을 보존해 앞에 추가했다. 기존 계약/작성기/reader/계획/.gitignore/봉인 릴리스는 변경하지 않았다.
- **Tests run and results:** 양쪽 python -B target/isolated-evidence-bootstrap-20261206/run_checks.py 각80 PASS(기존61+새19, 작업본70.094s/Eclipse35.321s), 실패/오류/skip0. 새11개는 mock orchestration, 새8개는 실제 javac/JVM의 공개 합성 canary다. 초기화되면 실패하는 static initializer와 호출되면 실패하는 main의 비실행 및 초기화 negative control 실패, 누락 클래스/잘못된 main/ambient·manifest·JarIndex fallback/출처 사칭/경로 거부를 확인했다. 별도 run_actual.py는 실제 릴리스219클래스+의존5개와 main 서명/출처 PASS(64.376s/29.190s), 각 전후 reader도2pass씩 PASS. 전체 Maven·Spring/H2/서비스DB/외부 API 실행은 하지 않았다.
- **Decisions / assumptions verified:** JVM은 JDK/검사기를 실행하지만 앱/의존 클래스는 Class.forName(...,false,loader)로 초기화를 요청하지 않고 main을 호출하지 않는다. 실제13개 JAR에 JarIndex가 있어 경로 확장을 따르지 않는 전용 loader를 사용했다. javac/java 각30초 timeout·256MiB JVM heap·환경 제거·DEVNULL/제한된 결과 JSON을 적용했다. reader의 전후120초/기존 authority6초 제한은 유지한다. probeCompilerExecuted/probeJvmExecuted=true이나 readAuthorized/paidExecutionApproved/liveReady=false이며 운영 실행 승인이나 과거 승인 승계가 아니다.
- **Open issues / blockers:** 메타데이터 로딩 검사는 전체 method/native/resource 의존성·표준 Spring classloader/컨텍스트·실제 채팅 동작·출처 attestation을 검증하지 않는다. 적대적 ABA/마지막 검사 직후 변경·전원 장애/OS hard deadline/호스트 무결성은 보장하지 않는다. 최종 보존 검증은 baseline1770·양쪽 store 각519파일·새 run·기존646 index·원래3940 leaf/추가82개·설정/백업/동기화 SHA를 대조한다. 원래 권위의 PROOF_EXACT_SET 차단을 유지한다. 실제 비밀/설정/서비스DB/외부·청구 조회/준비·승인/claim/예약/유료 실행0, 청구UNKNOWN/currentSpendVerified=false·추가 사용/전체 반영UNVERIFIED·humanReview=PENDING 유지.
- **Next single feature:** 검증된 독립 릴리스만 사용하는 H2 메모리 DB·가짜 AI 기반 로컬 chat 경로 스모크 테스트. 공개 합성 입력/격리 테스트 설정으로 실제 채팅 코드의 최소 동작을 확인하고 전후 reader를 결합한다. 기존 운영 권위/서비스DB/비밀·외부·유료 실행/과거 승인 승계는 제외한다.
- **First files to inspect next session:** AGENTS.md/AI_ROADMAP.md/이 첫 기록; 새 bootstrap Python/Java/회귀/문서, 기존 reader/build/contract와 입력 계획; 이번 target의 python-result/actual-bootstrap-result/final-verification와 기존 로컬 H2/fake AI 테스트 도우미·실제 ChatService/설정 파일 경계(비밀 값은 읽지 않음). 이번 단일 기능은 종료하며 다음 기능은 시작하지 않았다. Eclipse F5만 필요하고 backend/IDE 재시작은 필요 없다.

- **Current phase / status:** 2026-12-06 KST. [영구 격리 릴리스 fresh reader](AI_ISOLATED_EVIDENCE_REVIEW_2026-12-06.md) 완료. 기존 두 릴리스를 변경 없이 읽기 재검증했으며 실행 권위 NONE/기본 비활성을 유지한다.
- **Completed in this session:** caller가 별도로 고정한 manifest·계획·receipt SHA를 받고, 현재 main 소스 전체/pom/기존 검증·작성기 코드·공개 JSON·순서 있는 JAR·전체 JDK와 릴리스 사본을 두 차례 새로 읽어 검증한다. canonical JSON/정확한 타입·전후 입력·고정 실효 compiler 옵션/Lombok·정확한 파일 집합/Git 제외/owner·writer lock·경로·시간/크기 제한을 검사한다. receipt를 repin해도 의미가 달라지면 거부하며 컴파일 출처나 실행 승인으로 승격하지 않는다.
- **Files changed:** 신규 scripts/isolated_evidence_review.py, scripts/test_isolated_evidence_review.py, 설명 문서, 이 기록. target/isolated-evidence-review-20261206에 baseline1737·이전 결과에서 고정한 release-pins·회귀/실제 검토/보존 검증 도우미와 결과를 기록했다. 대상 지침/신규 부재·기존 상태를 확인하고 새 파일3개와 도우미를 Eclipse에 선택 동기화했으며 진행 기록은 양쪽 target에 백업하고 원본 이력을 보존해 앞에 추가했다. 기존 계약/작성기/계획/.gitignore/릴리스 bytes는 변경하지 않았다.
- **Tests run and results:** 양쪽 python -B target/isolated-evidence-review-20261206/run_checks.py 각61 PASS(계약20+작성기18+reader23, 작업본50.762s/Eclipse23.962s), 실패/오류/skip0. unit은 공개 합성 fixture·mock compiler다. 별도 run_actual.py는 실제 기존 working/Eclipse 릴리스의 파일518개를 두 번씩 검토해 PASS(30.680s/13.506s); main126/class219/JAR165/JDK492와 현재 입력 일치. 메타/receipt 의미·중복/타입·복사본/현재 소스/JAR/JDK/리소스 drift·추가/삭제/빈 directory·두 pass 사이 변경·재호출 fresh hash·비활성/권한/경로/재분석·시간/크기·설정 canary 비복사/비노출 회귀를 확인했다. 이번 실제 javac/Java 앱/H2/전체 Maven/서비스DB/외부 API 실행0.
- **Decisions / assumptions verified:** manifest ID에 receipt가 포함되지 않으므로 별도 receipt SHA pin을 요구한다. 이전 빌드 final-verification/actual-javac-result에서 세 pin을 가져왔으며 릴리스 자체에서 기대값을 새로 만들어 신뢰하지 않았다. reader SHA=ae22b73271ff534918d6c0c904b6bd49753eae448c75ea2270cd6ad40856e98a를 결과에 별도 기록했다. 전체 deadline120초/Git10초와 기존 파일 상한을 적용하며 원래 authority6초 제한은 변경하지 않았다. compilerReceiptMatches=true이지만 compiledFromSourcesVerified/dependencyClosureVerified/readAuthorized/paidExecutionApproved/liveReady=false다.
- **Open issues / blockers:** source/bytecode 재현성·서명/컴파일 출처 attestation·새 운영 authority는 아직 없다. 두 검사 사이 ABA/마지막 검사 직후 변경·OS I/O hard deadline·호스트 도구 무결성은 보장하지 않는다. 최종 보존 검증은 baseline1737·양쪽 store 각519파일·기존646 index·원래3940 leaf/추가82개·설정/백업/동기화 SHA를 대조한다. 원래 권위는 PROOF_EXACT_SET 차단을 유지한다. 실제 비밀/설정/서비스DB/외부·청구 조회/준비·승인/claim/예약/유료 실행0. 청구UNKNOWN/currentSpendVerified=false·추가 사용/전체 반영UNVERIFIED·humanReview=PENDING 유지.
- **Next single feature:** 검증된 독립 릴리스의 classes/JAR만 사용하는 기본 비활성 로컬 Java bootstrap 스모크 테스트. 클래스 초기화 없이 main/의존성 로딩 경계를 확인하고 현재 reader 전후 검증을 결합한다. 앱 기동/서비스DB/외부·유료 실행/기존 권위 연결·과거 승인 승계는 제외한다.
- **First files to inspect next session:** AGENTS.md/AI_ROADMAP.md/이 첫 기록; 새 reader/회귀/설명 문서와 기존 build/contract·입력 계획; 이번 target의 release-pins/python-result/actual-review-result/final-verification 및 기존 봉인 릴리스. 이번 단일 기능은 종료하며 다음 기능은 시작하지 않았다. Eclipse F5만 필요하고 backend/IDE 재시작은 필요 없다.

- **Current phase / status:** 2026-12-06 KST. [독립 격리 빌드·seal 작성기](AI_ISOLATED_EVIDENCE_BUILD_2026-12-06.md)와 양쪽 로컬 실제 javac 검증 완료. CLI/API 기본 비활성, 실행 권위 NONE 유지.
- **Completed in this session:** 전체 main Java 126개·pom·계약/작성기 소스, 순서 있는 캐시 JAR 165개, JDK17 전체492파일과 공개 합성 JSON을 결합했다. 복사 전/컴파일 전후/seal 전 원본 집합·SHA와 seal 전후 사본 전체를 재검사한다. 명시한 Lombok 처리기·120초 timeout·정리한 환경으로 복사본만 컴파일하고, Git 제외·owner·배타 lock·UUID staging·내용 주소 release를 사용한다. 실패 staging 보존·기존 release 덮어쓰기/자동 잠금 회수 금지를 검증했다.
- **Files changed:** 신규 scripts/isolated_evidence_build.py/test_isolated_evidence_build.py/isolated_evidence_build_plan.json·설명 문서, 기존 isolated_evidence_contract.py의 JAR 상한, 양쪽 .gitignore의 제외 항목, 이 기록. target/isolated-evidence-build-20261206에 baseline/회귀·실제 javac 결과/보존 검증 도우미를 기록했다. 대상 지침/변경 여부 확인 후 덮어쓸 파일을 Eclipse target에 백업하고 선택 동기화·SHA 대조했다. 양쪽 .gitignore는 각 기존 bytes를 보존하여 별도 append했으며 기존 main 소스의 raw SHA 차이19개는 복사하지 않았다.
- **Tests run and results:** 양쪽 python -B target/isolated-evidence-build-20261206/run_checks.py 각38 PASS(기존 계약20+작성기18, 작업본17.832s/Eclipse9.454s), 실패/오류/skip0. unit compiler는 mock이다. 별도 run_actual.py는 실제 javac17.0.17로 양쪽 main126→class219 PASS(compiler7.561s/6.281s, 전체52.750s/31.075s). Python 기본 비활성·입력/JAR/JDK/사본/bytecode 변조·classpath 순서·컴파일 실패/timeout·동시/stale lock·저장 충돌·추가/빈 directory·설정 canary 비복사/환경 제거를 검증했다. 전체 Maven/Java 앱·H2/서비스DB/외부 API 테스트는 실행하지 않았다.
- **Decisions / assumptions verified:** target 밖 .ai-evidence/releases에 작업본 0f468f86835ad4231017986269fd22f80a9a74ab0db278095a343787cd444f01, Eclipse d43267a4d60f10702832df9f77c14d05bb8f9bb3214ecc97fd9da7d210a4075c로 각각 seal했다. 계획 SHA=d07a271d644bc9cdb5994eca7ae64befde244fe676ee7ef9c95f7ca42c535cd4. 실제 OpenAI core JAR 76,320,245bytes 때문에 파일별 상한을32→96MiB로 조정하고 총512MiB를 유지했다. JDK fingerprint는 전체 파일 map이며 Python/Git/OS는 호스트 신뢰 기반이다. main compile profile의 완전성/종료0 관측이며 전체 Maven/runtime dependency closure·재현성·서명/운영 승인 증명은 아니다.
- **Open issues / blockers:** 영구 release의 독립 fresh reader/운영 authority는 아직 없다. 동일 사용자 적대적 ABA·전원 장애 내구성·stale lock 자동 복구는 보장하지 않는다. final-verification은 새 seal/현재 입력/백업·baseline666·기존646 index·원래3940 leaf/추가82개·설정 보존을 확인한다. 원래 권위는 PROOF_EXACT_SET 거부를 유지하며 변경/승계하지 않았다. 실제 설정/비밀/서비스DB/외부·청구 조회/준비·승인/claim/예약/유료 발송0. 청구UNKNOWN/currentSpendVerified=false·추가 사용/전체 반영UNVERIFIED·humanReview=PENDING 유지.
- **Next single feature:** 봉인된 영구 release의 독립 fresh reader와 변조/현재 입력 drift 회귀. manifest·계획·receipt·실효 compiler 옵션·소스/도구/리소스/의존성·정확한 파일 집합을 매번 재검증하고, compiler receipt 자체를 실행 권위로 승격하지 않는다. 기존 권위 연결/실제 서비스·외부·유료 실행은 제외한다.
- **First files to inspect next session:** AGENTS.md/AI_ROADMAP.md/이 첫 기록; isolated_evidence_build.py/contract.py·양쪽 회귀·입력 계획·새 설명 문서; 이번 target의 actual-javac-result/python-result/final-verification 및 양쪽 .ai-evidence release. 이번 단일 기능은 종료하며 다음 기능은 시작하지 않았다. Eclipse F5만 필요하고 backend/IDE 재시작은 필요 없다.

- **Current phase / status:** 2026-12-06 KST. [독립 격리 증거 계약 V1](AI_ISOLATED_EVIDENCE_CONTRACT_2026-12-06.md) 설계·합성 검증 완료. 기존 권위/준비/승인을 변경하지 않았고 실제 영구 저장소/컴파일/seal/운영 발급은 없다.
- **Completed in this session:** 새 scope의 descriptor에 선언 소스·클래스·리소스·순서 있는 의존성·JDK17/도구 fingerprint·빌드 전후 입력 digest·검증 코드 SHA를 결합했다. fixture 전용 reader는 현재 소스와 릴리스 사본/정확한 파일 집합을 두 번 새 hash로 확인한다. 공유 IDE 출력은 검증 입력에서 분리하고 기존 scope/승인 승계·경로/JSON/변조/시간·크기 위반을 거부한다. CLI/API는 기본 비활성이다.
- **Files changed:** 신규 scripts/isolated_evidence_contract.py, scripts/test_isolated_evidence_contract.py, 설명 문서, 이 기록. target/isolated-evidence-contract-20261206에 합성 fixture/회귀/baseline/보존 검증 도우미를 저장했다. 대상 지침·신규 부재·차이 확인 후 새 파일/도우미6개와 진행 기록을 Eclipse에 선택 동기화하고 양쪽 진행 백업/SHA를 확인했다.
- **Tests run and results:** 양쪽 python -B target/isolated-evidence-contract-20261206/run_checks.py 각20 PASS(작업본4.636s/Eclipse2.315s), 실패/오류/skip0. IDE 출력 변경 무관성·현재 소스/사본/클래스/JAR/리소스 변조·classpath 순서·빌드 입력·승인 승계·기존 V9 parser의 새 계약 거부·경로/재분석/중복 JSON/반복 hash·canary 비실행/비노출을 확인했다. 합성 class/JAR/도구 선언이며 실제 javac/Java/H2·전체 Maven/이전 회귀/전체 V9 연결은 실행하지 않았다.
- **Decisions / assumptions verified:** 향후 위치는 target 밖 .ai-evidence/releases/<manifest SHA>이며 이번에는 문자열만 계산했다. 실제 directory/ignore 설정은 변경하지 않았다. release checkout을 별도로 묶고 현재 소스 drift는 거부한다. SHA 일치는 compiler 실행·전체 소스/의존성 closure 증명이 아니므로 관련3개 verified와 readAuthorized/paidExecutionApproved/liveReady를 false로 반환한다. 역사적 SHA는 계보만 나타내며 이전 승인/예산을 승계하지 않는다.
- **Open issues / blockers:** 실제 배타 저장·격리 빌드/완전성·toolchain 검증·새 독립 실행 authority는 미구현이다. 기존 원래 경로는 추가82개로 PROOF_EXACT_SET 거부를 유지한다. final-verification은 이전646 index/원래3940 leaf·추가82개·baseline658·설정/동기화/백업 보존을 확인하며 새 운영 권위 통과를 뜻하지 않는다. 실제 비밀/설정/서비스DB/외부/청구 조회·운영 준비/승인/claim/예약/유료 발송0. 청구UNKNOWN/currentSpendVerified=false·추가 사용/전체 반영UNVERIFIED·humanReview=PENDING 유지.
- **Next single feature:** 새 계약에 맞는 기본 비활성 격리 빌드·seal 작성기와 로컬 실제 javac 검증. 명시한 공개 소스/의존성/도구의 완전성·컴파일 전후 상태·배타 저장/Git 제외를 검증한다. 기존 권위 연결/과거 승인 승계/실제 서비스·비밀·외부·유료 실행은 제외한다.
- **First files to inspect next session:** AGENTS.md/AI_ROADMAP.md/이 첫 기록; 신규 계약 모듈/회귀/설명 문서·이 작업 python-result/final-verification; 실제 pom.xml/RecommendApplication.java와 기존 명시적 classpath/격리 javac 도우미(공개 입력만). 이번 범위는 종료했으며 다음 기능은 시작하지 않았다. Eclipse F5만 필요하고 backend/IDE 재시작은 필요 없다.

- **Current phase / status:** 2026-12-06 KST. [추가82클래스 한시 분리·원래 권위 합성 연결·완전 복원](AI_EXTERNAL_RESEARCH_USAGE_V9_NAMESPACE_2026-12-06.md) 완료. 원래 index/권위/6초 제한을 유지한 전체 합성9사례가 통과했고82개를 복원해 전후588클래스 집합/SHA가 일치한다. 복원 후 원래 namespace의 PROOF_EXACT_SET 거부도 확인했다.
- **Completed in this session:** 기본 비활성 모듈은 앞선 audit 원본 SHA와 현재 전체 상태를 결합하고, 원래506개/추가82개에 Windows 공유 핸들로 쓰기 잠금을 적용한다. 배타 transaction·모든82개 xb/fsync 독립 백업/SHA 확인 뒤에만 한시 rename한다. 클래스 집합 감시·부분 실패 복원·경쟁 파일 덮어쓰기 금지·검증된 백업 재생성·모든 핸들 정리를 구현했다. 고정 namespace/파일 경로를 벗어나는 쓰기는 허용하지 않는다.
- **Files changed:** 신규 scripts/external_research_usage_v9_namespace.py/test_external_research_usage_v9_namespace.py/설명 문서·이 기록. target/external-research-usage-v9-namespace-20261206에 baseline/새646 index/회귀·controlled/fresh 결과·worker logs/도우미를 보존했다. Eclipse의 같은 작업 target/transaction-v1에82개 백업·manifest/detached/restoration 기록을 남겼다. 대상 지침/신규 부재/차이 확인 후 소스·문서·도우미9개 선택 동기화와 진행 기록 양쪽 백업/최종 SHA 대조를 수행했다. 원래 클래스 bytes/설정/과거 준비·유료·실패 증거/이전622 index는 보존했다.
- **Tests run and results:** 양쪽 run_checks.py 각15 PASS(작업본1.468s/Eclipse1.068s), 실패/오류/skip0. 실제 Windows 잠금과 합성 파일로 부분 rename/본문 실패·재생성/복원 충돌·백업 복구·중복/경로/기본 비활성을 검사했다. 실제82개 한시 분리 상태에서 원래3940 proof PASS, 새 독립 가짜 준비→읽기 승인→claim→가짜 bootstrap/DB/TMDB/인증→paid_review 전체9/9 PASS. authority mock0·synthetic clock/가짜 앱·DB2/가짜HTTP9(4+5), 실제 Java/H2/서비스 인증은 이번 범위 밖이다. Windows 우선순위 복구 PASS. 전체 controlled 315.855s/감시825회, worker내 원래3940 proof 40회/새646 proof 40회(원래 최대3744ms), 별도 분리 직후 원래 proof1회 PASS/복원 뒤1회 거부, 무cache/원래6초 제한 유지. 전체 Maven/이전 전체 회귀/실환경 제품 테스트는 실행하지 않았다.
- **Decisions / assumptions verified:** 과거 paid_review 실패 helper/618·622 index/실패 fixture는 덮어쓰지 않고 이번646 index와 새 실행 경로를 사용했다. 초기 raw9사례 helper는 출력/증거 경로만 이번 작업으로 옮겼다. 모든82개 백업은 첫 이동 전에 완료됐고, 복원 뒤588클래스 SHA·원래3940 전체 조사·이전622/새646 index·baseline636/동기화/백업을 final-verification에서 대조한다. 경쟁 프로세스의 새 파일 생성 자체를 막는 것은 아니며 감지 시 worker를 중단하고 다른 bytes는 덮어쓰지 않는다. 이번 실제 실행에서는 충돌/변조/복원 실패0이다.
- **Open issues / blockers:** 합성 연결 수용이 통과했지만 원래 경로에 추가82개를 복원했으므로 운영 검증은 계속 PROOF_EXACT_SET으로 차단된다. 영구 산출물 격리/새 독립 증거 계약은 미구현이며 과거 승인을 승계할 수 없다. 전원 장애/강제 종료 자동 복구·적대적 namespace는 미검증이다. 실제 설정/비밀/서비스DB/외부/계정/청구 조회·운영 준비/승인/claim/예약/유료 발송0. 과거0.95/미정산0.89/청구UNKNOWN·currentSpendVerified=false·추가 사용/전체 반영UNVERIFIED·humanReview=PENDING·실제 backend/IDE 재시작0 유지.
- **Next single feature:** IDE 공유 생성 경로와 검증 산출물을 영구 분리하는 새 독립 증거 계약의 설계·오프라인 검증. 기존 원래 index/실패·유료 증거/준비·승인 원본은 보존하고 새 계약을 과거 권위 통과나 기존 실행 승인으로 해석하지 않는다. 실제 설정/외부/DB/비밀/운영 발급/유료 실행은 제외한다.
- **First files to inspect next session:** AGENTS.md/AI_ROADMAP.md/이 첫 항목; 신규 namespace 모듈/회귀/문서·이 작업 controlled-result/fresh-result/final-verification·646 index; Eclipse transaction-v1의 manifest/restoration; 기존 proof_recovery/원래3940 index/classpath·V9 contract authority(읽기만). 이번 범위는 종료하며 다음 기능은 시작하지 않았다. Eclipse F5만 필요하고 backend/IDE 재시작은 필요 없다.

- **Current phase / status:** 2026-12-06 KST. [동결 클래스 집합 조사·격리 복구 리허설](AI_EXTERNAL_RESEARCH_USAGE_V9_PROOF_RECOVERY_2026-12-06.md) 완료. 원래3940 leaf 변경0/누락0, Eclipse 추가82클래스만 확인했다. 원래 namespace/권위는 그대로이며 실제 경로의 PROOF_EXACT_SET 차단은 유지된다.
- **Completed in this session:** 고정 원래 index digest를 확인하고 모든 leaf/group·82 classfile this_class/경로·대응27 Java소스의 양쪽 존재/SHA를 조사했다. 원래506클래스만 별도 UUID directory에 복사해 원래 SHA를 대조하고 해당 group 경로만 치환한 전체3940/30그룹 검토용 projection을 기존 proof 알고리즘/6초 제한으로 검사했다. 전후 원본·추가82개 보존과 원래 live 검증의 계속된 거부를 확인했다. projection은 원래 권위/grant/실행 승인 대체물이 아니다.
- **Files changed:** 신규 external_research_usage_v9_proof_recovery.py/test_external_research_usage_v9_proof_recovery.py/설명 문서·이 기록. target/external-research-usage-v9-proof-recovery-20261206에 audit/summary/baseline/회귀·격리506개 복사·projection/result/도우미·보고 실패 이력을 저장했다. 대상 지침·신규 파일 부재·진행 차이 확인 후 선택 동기화/진행 양쪽 백업/덮어쓴 도우미·문서 revision 백업/해시 대조를 수행했다. 기존 제품/설정/원래 index/bytecode/유료·실패 증거는 변경하지 않았다.
- **Tests run and results:** 양쪽 run_checks.py 각14 PASS(작업본0.112s/Eclipse0.088s), 실패/오류/skip0. 원래 권위 mock0이며 합성 UUID 파일의 변경/누락/추가·파서/경로·staging 무변경·중복/부분 실패·기본 비활성을 확인했다. 최종 class bytes SHA 보강 뒤 작업본 동일14 PASS(0.126s)는 중복 집계하지 않는다. 양쪽 실제 inspect 보고 일치, run_rehearsal.py 각각 전체3940/30그룹 projection proof PASS(복사/전후 조사 포함 전체34.938s/20.874s, proof 자체는6초 제한). 원래 절대경로 proof는 양쪽 모두 PROOF_EXACT_SET 거부. V9 전체 통합·Java/전체 Maven/이전 전체 회귀는 실행하지 않았다.
- **Decisions / assumptions verified:** 추가82개는27소스에 대응하고 양쪽 소스SHA 모두 같지만 현재 소스로부터의 bytecode 재현성/실제 빌드 주체·시점은 미검증이다. Eclipse .classpath의 테스트 출력은 target/test-classes이며 작업본에는 .classpath가 없다. 보고 도우미가 이 파일 및 이전622 index가 양쪽 모두 있다고 가정해 audit 저장 후 baseline 단계에서 각각 실패했다. 후속 보고를 분리하고 canonical 증거 경로/부재를 기록했다. 진행 갱신 후 현재 SHA를 최초 백업과 비교한 추가 assertion 실패는 최초 작업본 baseline을 기준으로 수정하고 사본 baseline-final을 별도 생성했다. 성공 audit·실패/부분 baseline·사유는 보존했다. final-verification은 원래3940/추가82/이전622·선택 동기화/백업·양쪽 projection의 정확한 경로치환만 대조한다. 설정/생성 클래스 이동·삭제·원래 index 재핀0이다.
- **Open issues / blockers:** 실제 Eclipse 출력 집합을 그대로 보존했으므로 원래 권위/paid_review 전체 연결은 계속 차단된다. 격리 projection 통과를 원래 권위 통과로 계산하지 않는다. 장기적으로 mutable IDE 출력과 동결 검증 산출물 분리가 필요하다. 실제 설정/비밀/외부/DB/계정/청구 조회·운영 준비/승인/claim/예약/유료 발송0. 과거 확인0.95/미정산0.89/청구UNKNOWN·currentSpendVerified=false·추가 사용/전체 반영UNVERIFIED·humanReview=PENDING, 실제 backend/IDE 재시작0 유지.
- **Next single feature:** 추가82클래스의 백업→한시분리→원래 권위 합성 연결→완전복원 경로를 구현·검증한다. 동시 빌드/변조/복원 충돌 차단·원래 index와 전후 전체 SHA 보존이 필요하다. 실제 서비스/비밀/외부/DB/유료 호출·승인 발급은 제외하고, 복원 후 원래 namespace가 다시 차단됨을 명시한다. 장기 산출물 분리/새 독립 계약은 별도다.
- **First files to inspect next session:** AGENTS.md/AI_ROADMAP.md/이 첫 기록; 신규 proof_recovery 모듈/회귀/문서; 양쪽 audit-result/audit-summary/rehearsal-result와 작업본 final-verification; 기존3940 index의 Eclipse test-classes group 및 이전 paid_review 전체 실패 helper(읽기만). 이번 범위에서 클래스 이동/삭제는 없고 종료한다. Eclipse F5만 필요하며 backend 재실행은 필요 없다.

- **Current phase / status:** 2026-12-06 KST. [기본 비활성 V9 유료 단계 검토 경계](AI_EXTERNAL_RESEARCH_USAGE_V9_PAID_REVIEW_2026-12-06.md) 구현·합성 회귀 완료. 원래 전체 파일 증명은 Eclipse 생성 클래스 집합 차이로 차단되어 전체 연결 통과는 미검증이다.
- **Completed in this session:** 완료된 collector Handoff·준비/승인/claim/receipt·검사 앱 attempt/READY/CLOSED·명시적 facts 원본 SHA를 메모리 검토 결과에 결합했다. 원래 collector review와 semantic.validate_facts를 앞뒤로 재사용하고 원본 재읽기·mode/정확한 타입·정상 종료·만료/변조를 검사한다. 결과/CLI는 기본 비활성이고 liveReady/paidExecutionApproved/operationallyApproved=false다. facts 원문 저장·보정·설정 자동 탐색·승인/claim/예약/발송은 제공하지 않는다.
- **Files changed:** 신규 scripts/external_research_usage_v9_paid_review.py, test_external_research_usage_v9_paid_review.py, 설명 문서, 이 기록. target/external-research-usage-v9-paid-review-20261206에 단위/실패 통합 결과·원래 proof 진단·별도 검증 index/도우미를 보존했다. 대상 지침/차이 확인 후 선택 동기화·진행 기록 양쪽 백업·최종 SHA 대조를 수행했다. 기존 제품/설정/Java/bytecode/과거 증거는 수정하지 않았다.
- **Tests run and results:** 양쪽 python -B target/external-research-usage-v9-paid-review-20261206/run_checks.py 각17 PASS(작업본56.767s/Eclipse22.216s), 실패/오류/skip0. authority.verify는 mock이며 원래 readiness/facts 검증기는 실제 실행했다. SHA/bytes·중복 JSON·타입·미확인 청구/사람 검토 유지·종료·만료·proof/변조/비밀 비노출·읽기 전용 반복을 검사했다. 초기 최적화 전 동일17 PASS(263.950s)는 중복 집계하지 않는다. run_isolated.py의 원래 권위 전체 합성 검사는 준비 GENERATE에서 중단/완료0/9이며, 원래3940 proof가 PROOF_EXACT_SET으로 거부한 실패를 보존했다. 실제 설정/비밀/DB/외부/API/청구 조회·운영 발급/claim/예약/유료 실행0. Java/전체 Maven/이전 전체 회귀는 실행하지 않았다.
- **Decisions / assumptions verified:** 원래3940 index의 Eclipse target/test-classes에 추가82클래스/누락0이 있다. 원인/생성 시점은 미확정이며 클래스를 삭제/이동하거나 원래 목록을 재핀하지 않았다. 이전600 index는 유지하고 검토용 별도 최종622파일18그룹 index를 검증했다. 실패 시점618 index/실패 fixture/log도 보존한다. final-verification은 baseline1604·선택 동기화/백업·추가82클래스 SHA·기존600/새622 증거를 대조하며 전체 통합 통과를 뜻하지 않는다. 반환 검토는 현재 snapshot이며 영구 잠금/실행 grant가 아니다.
- **Open issues / blockers:** 기존 frozen 전체 proof의 클래스 집합 불일치로 원래 권위 연결 수용은 차단됐다. 실제 준비/사전 읽기/인증/청구/유료 성공은 미실행/미검증이다. 과거 확인0.95/미정산0.89/청구UNKNOWN·currentSpendVerified=false·추가 사용/전체 반영UNVERIFIED·humanReview=PENDING을 유지한다. 실제 V9 준비/승인/읽기/유료/registry-v7/v5·운영 sidecar와 실제 backend 재시작0이다.
- **Next single feature:** 기존 동결3940 proof와 Eclipse 생성 클래스 집합 차이를 조사하고 과거 증거/로컬 변경을 보존하는 복구 방안을 검증한다. 원래 전체 검사가 통과하기 전 유료 승인 발급 연결로 넘어가지 않는다. 실제 가격/청구/비밀/외부/DB 조회·새 실제 계획·승인/claim/예약/유료 발송은 제외한다.
- **First files to inspect next session:** AGENTS.md/AI_ROADMAP.md/이 기록 첫 항목; 새 paid_review 모듈/회귀/문서; 이 작업의 original-proof-diagnostic.json/fresh-result.json/worker.log/final-verification.json; 기존 external_research_usage_v8_operational._index/_bundle, external_registry_gated_offline.ReferenceProof.preparation, 원래 index의 Eclipse target/test-classes group(읽기만). Eclipse F5만 필요하며 backend/IDE 재시작은 필요 없다.

- **Current phase / status:** 2026-12-06 KST. [메모리 설정 공급자·전용 읽기 검사 앱 bootstrap](AI_EXTERNAL_RESEARCH_USAGE_V9_READ_BOOTSTRAP_2026-12-06.md) 연결 코드와 합성 H2 검증 완료. 요청한 이번 범위 종료이며 다음 기능은 시작하지 않았다. 실제 설정/비밀/서비스DB/TMDB/OpenAI/청구 조회·운영 발급/claim/예약/유료 실행0이다.
- **Completed in this session:** 기존 claim/proof·collector 슬롯·첫 SQL receipt 뒤 lookup9개를 메모리 snapshot으로 읽고, 별도 bootstrap 슬롯/owner·claim·nonce SHA를 결합한다. 고정 Java main/classpath·stdin 비밀 전달·공개 READY schema·120초 시작/STOP10초 종료·실패 kill/참조 정리를 구현했다. Java는 기존 제품 앱/로그인/JWT/보안 코드를 재사용하며 환경/기본 config 로딩 제거, loopback, AI/web/TMDB=false, JPA DDL=none/SQL init=never/고정 dialect/Hikari readOnly, JDBC SELECT guard와 두 읽기 경로 filter를 적용한다. 준비/종료 뒤 claim 재검증·부분/중복/변조/만료/종료 실패 차단을 연결했다.
- **Files changed:** 새 Python2/Java2/문서1·진행 기록, target/external-research-usage-v9-read-bootstrap-20261206의 helper/실패·성공 기록/별도600파일18그룹 인덱스. 대상 지침/차이 확인 후 소스·문서·검증 입력24개 선택 동기화·진행 기록 양쪽 백업·새 클래스8개 양쪽 별도 컴파일/SHA 대조·대상 검증을 수행했다. 기존 frozen/제품/설정/bytecode/과거 준비·실제 증거는 보존했다.
- **Tests run and results:** 작업본 unittest discover 새17 PASS(13.812s), Eclipse run_checks.py17 PASS(6.691s), 실패/오류/skip0. 연결 단위 authority.verify는 mock이다. Java/H2 양쪽5 PASS/실패·skip·aborted0: 기존 계정16/17 로그인/JWT/401·200·404, 쓰기 경로403, JDBC mutation/unwrap/resultset/metadata 우회 차단. 작업본 component-v3 6 PASS는 실제 Python stdin/READY/STOP→H2 인증5회를 검사하며 command authority만 대체한다. 최종 run_isolated.py10 PASS는 원래 authority/command를 대체하지 않고 독립 가짜 준비→승인→claim→bootstrap→실제 H2 제품 앱→collector/review→종료까지 검증했다. lookup9/가짜SQL2/가짜TMDB4/H2인증HTTP5, 중복 lookup·launch·I/O0, 상위 보존·비밀 canary 비저장·최종 변조 거부·child exit0·우선순위 복구를 확인했다. Eclipse 전체 체인/전체 Maven/이전 전체 회귀는 반복하지 않았다. CLI --approved --enable 양쪽 비활성이다.
- **Decisions / assumptions verified:** 원래3940 proof32회/새600 proof32회 모두 PASS·원래6초/무cache 유지(원래 최대3735ms). 최소 OS 환경 child와 가짜 DB/TMDB·합성 H2 조건이다. 모델/출력/공유시간/예산/재시도/기존 frozen 판정 변경0. 초기 Java lambda/dialect 문제·sandbox loopback 제한, Python fixture/classpath list/path-filter 문제, Windows Popen audit 문자열 차이를 수정했고 실패 증거는 보존했다. 최초 실패 component의 loopbackHttp=5는 예정값 오류였고 실제0회였으며 v2부터 관측값을 기록한다. 최종 readiness 변조는 의도된 거부 증거다. final-verification은 baseline6514 중 진행2 외6512·3940/직전544/새600·동기화/클래스/백업/실패·성공 증거를 대조한다.
- **Open issues / blockers:** caller가 제공할 실제 lookup/비밀 출처·서비스 MySQL/TMDB/실제 계정·실제 운영 준비/승인/claim/사전 읽기/유료 성공은 미실행/미검증이다. 자동 사용자 설정 탐색은 제공하지 않는다. 실제 DNS/TLS/강제 종료/전원 장애/적대적 namespace/cold·부하 보장도 미검증이다. 과거 확인0.95/미정산0.89/청구UNKNOWN·currentSpendVerified=false·추가 사용/전체 반영UNVERIFIED·humanReview=PENDING 유지. 실제 V9 준비/승인/읽기/유료/registry-v7/v5·발급/collector/bootstrap sidecar는 없다. 실제 backend 재시작0이다.
- **Next single feature:** 새 세션에서만, 읽기 완료 Handoff와 명시적 facts를 묶는 기본 비활성 유료 단계 검토 경계를 구현한다. 합성 입력으로 검사하며 실제 가격/청구/비밀/외부/DB 조회·새 실제 실행 계획·승인/claim/예약/유료 발송은 제외한다.
- **First files to inspect next session:** AGENTS.md/AI_ROADMAP.md/이 기록 첫 항목, 새 read_bootstrap Python/Java/회귀/문서,600 index·fresh-result/final-verification·component-v3-result, 기존 read_adapters/read_collector/semantic.validate_facts 경계. 이번 범위는 끝났으며 여기서 중단한다. 추가 승인/키 설정/사용자 직접 실행은 필요 없다. Eclipse F5로 새 파일을 갱신하면 되며 backend 재시작은 필요 없다.

- **Current phase / status:** 2026-12-06 KST. [기본 비활성 V9 읽기 어댑터 코드](AI_EXTERNAL_RESEARCH_USAGE_V9_READ_ADAPTERS_2026-12-06.md) 완료. 기존 collector의 경계를 mysql/고정 TMDB/loopback HTTP/HS256 검증 코드에 연결했다. 실제 설정·비밀·외부·DB·계정 조회/운영 발급/claim/예약/유료 실행0이다.
- **Completed in this session:** provider를 첫 claim/proof·collector 슬롯·SQL receipt 이후 한 번만 호출한다. 고정 SQL2배치/mysql child 환경 최소화/비밀번호 MYSQL_PWD·stdout/stderr150000bytes·60초 종료, TMDB443/고정GET4/4초, loopback401→login16→404→login17→404/8초를 구현했다. JWT 서명·HS256·uid16/17·subject/version/발급/만료·수명 검증과 인증 GET 직전 재검증, 고정 순서/정확한 타입/재사용 차단·예외 비노출·메모리 참조 정리를 적용했다. 설정 탐색·검사 앱 부팅은 제공하지 않는다.
- **Files changed:** 새 Python2/문서1·진행 기록, target/external-research-usage-v9-read-adapters-20261206 helper6/별도544파일16그룹 인덱스/결과. 대상 지침·차이 확인, 진행 기록 양쪽 백업, 새 파일/검증 입력13개 선택 동기화·SHA 대조·대상 회귀 완료. 기존 대상 UserController의 온보딩 주석 차이는 보존했고 /login 동작은 같았다. 나머지 직접 의존3파일은 양쪽 동일했다. 기존 frozen/설정/제품/bytecode/과거 증거는 변경하지 않았다.
- **Tests run and results:** 양쪽 python -B target/external-research-usage-v9-read-adapters-20261206/run_checks.py 각22 PASS(working14.271s/Eclipse6.355s), 실패/오류/skip0. 가짜 socket/process/합성 JWT로 목적지·SQL·환경/argv·순서·출력 cap·timeout/kill·redirect/오류·JWT/비밀 비노출·기존 collector/readiness 연결을 검사했다. 이 연결 단위 검사의 authority.verify는 mock이다. 작업본 run_isolated.py 10 PASS: 독립 가짜 준비→승인→claim→새 어댑터/collector→원래 review/semantic 재판정, provider1/DB2/TMDB4/인증5, 중복 provider/I/O0·상위 보존·JWT/원문/canary 비저장·최종 변조 거부·우선순위 복구. CLI --approved --enable 양쪽 비활성. Eclipse 전체 체인·이전 회귀 전부·Java/전체 Maven은 반복하지 않았다.
- **Decisions / assumptions verified:** 전체 연결의 원래3940 proof29회/새544 proof29회 모두 실제 원래 권위로 PASS, 기존6초 제한/무cache 유지(원래 최대4579ms). 최소 OS 환경 child/가짜 I/O 조건이다. Eclipse는 같은 새 파일 SHA와 대상22회귀로 검증했다. 실제 JWT/서비스 성공·DNS/TLS/강제 취소 지연·전원 장애·cold/부하 보장은 미검증이다. 마지막 readiness 변조는 의도한 거부 증거로 보존했다. final-verification은 baseline6452 중 진행2 외6450·3940/직전518/새544·동기화/백업·가짜 증거를 대조한다. 모델/출력/예산/재시도/기존 판정 변경0이다.
- **Open issues / blockers:** 실제 메모리 설정 공급자/전용 read-only 검사 앱 bootstrap 연결은 미구현이며 실제 설정/비밀/네트워크/MySQL/계정/JWT·운영 준비/승인/claim/읽기/readiness/paid launch는 미실행/미검증이다. provider와 port의 출처·검사 앱 설정은 미래 caller 책임이며 이번에는 합성 값만 사용했다. 실제 청구 조회0·과거 확인0.95/미정산0.89/청구UNKNOWN·currentSpendVerified=false·추가 사용/전체 반영UNVERIFIED·humanReview=PENDING 유지. 실제 V9 준비/승인/읽기/유료/registry-v7/v5와 발급/collector sidecar는 없다.
- **Next single feature:** 메모리 설정 공급자와 전용 read-only loopback 검사 앱 bootstrap 연결 코드를 구현하고 가짜 설정/H2로 검증한다. 실제 비밀/서비스DB/외부/계정 연결·운영 발급/claim/사전 읽기/유료 실행·새 실제 실행 계획은 제외한다.
- **First files to inspect next session:** 새 read_adapters 모듈/회귀/문서·544 index·fresh-result/final-verification, read_collector/read_claim, 기존 V8 readonlyAccounts/설정/인증 경계(읽기만). 추가 승인/키 설정/사용자 직접 실행은 필요 없다. Eclipse F5만 필요하며 backend 재시작은 필요 없다.

- **Current phase / status:** 2026-12-06 KST. [기본 비활성 V9 사전 읽기 collector 연결 코드](AI_EXTERNAL_RESEARCH_USAGE_V9_READ_COLLECTOR_2026-12-06.md)와 가짜 응답 회귀 완료. 실제 collector/review 활성 호출·설정/비밀/외부/DB/계정 조회·운영 발급/claim/예약/유료 실행0이다.
- **Completed in this session:** 기존 준비/승인/단일 claim Handoff를 결합하고 별도 atomic collector 슬롯·사전 receipt·xb/fsync/identity/readback·정확한 bounded tree를 적용했다. DB초기→TMDB4→DB최종→인증5의 각 호출 전후 원래 claim review/proof를 수행한다. 고정 공개 필드만 투영하고 기존 local/public_identity/readiness 판정을 호출한다. 실패/부분/중복/만료/변조는 후속 호출·재개를 차단한다. 결과 SHA Handoff와 반복 review는 검토용/유료 승인false다.
- **Files changed:** 새 Python2/문서1·진행 기록, target/external-research-usage-v9-read-collector-20261206의 helper6/별도518파일16그룹 인덱스/결과. 대상 지침·신규 파일 부재 확인 후 소스/문서/검증 입력13개 선택 동기화·진행 기록 양쪽 백업·SHA 대조·대상 검증을 수행했다. 기존 frozen/제품/설정/bytecode/준비/실제/실패 증거는 보존했다.
- **Tests run and results:** 작업본 python -B -m unittest discover -s scripts -p test_external_research_usage_v9_read_collector.py -q 21 PASS(258.375s); Eclipse run_checks.py 21 PASS(115.505s), 실패/오류/skip0. 단위 authority.verify는 mock, 원래 parser/readiness는 실제 호출했다. 양쪽 run_isolated.py 각12 PASS: 독립 가짜 준비→승인→claim→수집→review/원래 semantic 재판정, 고정2/4/5 호출·사전 receipt·중복 무변경·잘못된 SHA/최종 readiness 변조 거부·첫 읽기 실패 후 호출/재개0·상위 보존/canary 비노출·우선순위 복구. CLI --approved --enable도 양쪽 비활성이다. 이번 Java/전체 Maven은 실행하지 않았다.
- **Decisions / assumptions verified:** 원래3940 proof 각34회/총68회와 새518 proof 각34회가 모두 통과했다. 원래6초 제한 유지, working 최대5108ms/Eclipse3355ms. 최소 OS 환경 child·가짜 adapter 조건이며 실제 통신/JWT 검증 성공이나 cold/부하 보장이 아니다. collector는 adapter의 고정 status/signature projection을 검사하며 실제 인증은 adapter 책임이다. 관측 시각만 수집 시계에서 생성하고 응답/모델/출력/예산/재시도/원래 판정은 보정하지 않는다. 정상 fixture의 마지막 readiness 변조와 실패 fixture STOP은 의도한 거부 증거로 보존했다. 최종 대조는 baseline6330 중 진행2 외6328·3940/직전500/새518·동기화/백업·가짜 증거를 검사한다.
- **Open issues / blockers:** 실제 TMDB/DB/loopback 인증 adapter/설정/비밀/timeout/JWT 구현 연결 및 실제 운영 준비/승인/claim/collector/readiness/paid launch는 미구현 또는 미검증/미실행이다. directory fsync/전원 장애/적대적 namespace/전체 부하 보장도 미검증이다. 실제 청구 조회0, 과거 확인0.95/미정산0.89/청구UNKNOWN·currentSpendVerified=false·추가 사용/전체 반영UNVERIFIED·humanReview=PENDING 유지한다. 운영 V9 준비/승인/읽기/유료/registry-v7/v5와 발급/collector sidecar는 없다.
- **Next single feature:** 이 고정 읽기 경계의 TMDB/DB/loopback 인증 adapter 연결 코드를 별도 구현하고 가짜 I/O로 회귀 검증한다. 실제 설정/비밀 조회·외부/DB/계정 연결·운영 발급/claim/읽기/유료 실행이나 새 실제 실행 계획은 제외한다.
- **First files to inspect next session:** 새 read_collector 모듈/회귀/문서·518 index·fresh-result/final-verification, 기존 read_claim/semantic과 V8 읽기/인증 adapter 경계(읽기만). 추가 승인/키 설정/사용자 직접 실행은 필요 없다. Eclipse F5로 파일을 갱신하면 되며 backend 재시작은 필요 없다.

- **Current phase / status:** 2026-12-06 KST. [기본 비활성 V9 사전 읽기 단일 소비 claim 코드](AI_EXTERNAL_RESEARCH_USAGE_V9_READ_CLAIM_2026-12-06.md) 구현·가짜 기록 회귀 완료. 실제 운영 claim/review 활성 호출·실제 claim 발급/사전 읽기0이며, 양쪽 최소 OS 환경 child의 원래 full-fresh 검사가 통과했다.
- **Completed in this session:** 별도 발급 audit를 atomic mkdir로 먼저 소비하고 준비/준비receipt/승인/승인receipt SHA·owner/mode를 묶는다. 원래 승인 review/proof 뒤 만료·입력 변화를 재검사하고 C.FRESH를 배타 생성해 기존 run.lock schema와 승인 원본 bytes를 저장한다. raw claim의 false는 기존 semantic 형식이며 fixture는 marker/audit/Handoff=true로 구분한다. xb/fsync/identity·전체 재읽기·실패/부분/중복 재개 차단·stopped/만료/변조 거부를 적용했다. review는 반복 가능한 고정 claim 판독이며 collector/readiness 권한이 아니다.
- **Files changed:** 새 Python2/문서1·진행 기록 및 target/external-research-usage-v9-read-claim-20261206 helper/500파일16그룹 인덱스/결과. 대상 지침/차이 확인 후 Eclipse 관련13파일 선택 동기화·진행 기록 양쪽 백업·SHA 대조·대상 검증을 수행했다. 기존 frozen/제품/설정/bytecode·과거 준비/실제/실패 증거는 보존했다.
- **Tests run and results:** 양쪽 python -B target/external-research-usage-v9-read-claim-20261206/run_checks.py 각117(새20+이전97) PASS·실패/오류/skip0. run_isolated.py 각14 PASS: 독립 가짜 준비→명시적 승인→단일 claim→원래 full-fresh/repeat review·기존 S.FixtureReader/claim schema와 raw 승인 복사·중복 무변경·잘못된 SHA/만료/변조/stopped 거부·만료된 입력의 claim0/실패 후 재개 차단·우선순위 복구·상위 준비/승인 보존. 단위 authority mock과 원래 proof 권위를 구분했다. CLI 기본/--approved --enable도 양쪽 비활성이다. 실제 운영 claim/준비/승인 발급 활성 호출과 이번 Java/전체 Maven은 없다.
- **Decisions / assumptions verified:** 원래3940파일 proof 각8회/총16회 모두 기존6초 내 PASS(working 최대3841ms/Eclipse4093ms), 새500 proof 각8회다. 최소 OS 환경 child 조건이며 환경 단독 인과/직접 실행/cold·부하 보장은 아니다. 승인 digest는 재직렬화가 아닌 원본 bytes SHA를 사용한다. 승인 복사 변조와 stopped는 의도된 거부 검사로 보존했다. 모델/출력/공유시간/예산/재시도/판정 변경0. final-verification은3940/직전482/새500·baseline6256 중 진행2 외6254 보존·13파일 동기화·백업·가짜 증거를 대조한다.
- **Open issues / blockers:** 실제 claim/승인/준비 발급·collector/readiness·paid approval/paid claim/launch·운영 connect/키/서비스DB/provider와 전체 Maven/이번 Java는 미검증/미실행이다. claim review는 고정 두 파일과 audit만 검증하며 collector 최종 evidence inventory/의미 검증은 기존 별도 권위의 책임이다. 이전 source 직접 proof 실패 원인·directory fsync/전원 장애/적대적 namespace·전체 부하 보장은 미확정/미검증이다. 실제 API/TMDB/원문/계정/비밀/청구 조회·새 실제 claim/예약0. 과거0.95/미정산0.89/청구UNKNOWN·currentSpendVerified=false·추가 사용/전체 반영UNVERIFIED·humanReview=PENDING 유지한다. 실제 V9 준비/읽기/승인/유료/registry-v7/v5 및 발급 sidecar는 모두 없다.
- **Next single feature:** 새 claim을 검증하는 기본 비활성 V9 사전 읽기 collector 연결 코드와 가짜 응답 회귀. 실제 설정/비밀/외부 데이터/DB/계정 조회·claim/승인 발급·사전 읽기·유료 실행이나 새 실제 실행 계획은 제외한다.
- **First files to inspect next session:** 새 read_claim 모듈/회귀/문서·500 index·fresh-result/final-verification, 기존 read_approval/preparation_issuer/semantic과 V8 읽기 collector(읽기만). 키/추가 승인/사용자 직접 실행은 필요 없다. Eclipse F5만 필요하며 backend 재시작은 필요 없다.

- **Current phase / status:** 2026-12-06 KST. [준비물 SHA를 묶는 기본 비활성 V9 사전 읽기 승인 발급 코드](AI_EXTERNAL_RESEARCH_USAGE_V9_READ_APPROVAL_2026-12-06.md) 구현·가짜 기록 회귀 완료. 실제 운영 issue/review 활성 호출·실제 승인 발급/사전 읽기0이며, 양쪽 최소 OS 환경 child의 원래 full-fresh 검사가 통과했다.
- **Completed in this session:** 별도 발급기는 독립 준비 Handoff와 명시적 intent의 준비/receipt SHA·scope/정확한 true·timezone/최대30분·고정 읽기4/2/5를 검사한다. READ_KEYS는 수정하지 않고 별도 attempt/receipt에 준비SHA·준비receiptSHA·승인SHA·owner/mode/index/intentSHA를 결합한다. 원본 intent는 저장하지 않는다. 배타 슬롯/xb/fsync/identity·전체 재읽기·proof 전후/쓰기 후 만료 재검사·부분/중복 재개 차단을 구현했다. 운영 시계 override/collector/claim/launch/비밀 기능은 없다.
- **Files changed:** 새 Python2/문서1·진행 기록 및 target/external-research-usage-v9-read-approval-20261206 helper/482파일16그룹 인덱스/결과. 대상 지침/차이 확인 후 Eclipse 관련13파일 선택 동기화·진행 기록 양쪽 백업·SHA 대조·대상 검증을 수행했다. 기존 frozen/제품/설정/bytecode·과거 준비/실제/실패 증거는 보존했다.
- **Tests run and results:** 양쪽 python -B target/external-research-usage-v9-read-approval-20261206/run_checks.py 각97(새20+이전77) PASS·실패/오류/skip0. run_isolated.py 각12 PASS: 독립 가짜 준비 발급→명시적 intent 승인→원래 full-fresh/repeat review·기존 READ_KEYS 호환·중복 무변경·잘못된 SHA/변조 거부·proof 이후 만료 차단·false 동의 미보정/실패 후 재개 차단·우선순위 복구·준비물 보존. 단위 authority mock과 실제 원래 proof 권위를 구분했다. CLI 기본/--approved --enable도 양쪽 비활성이다. 실제 운영 승인/준비 발급 활성 호출은 없고 이번 Java/전체 Maven도 실행하지 않았다.
- **Decisions / assumptions verified:** 원래3940파일 proof 각6회/총12회 모두 기존6초 내 PASS(working 최대3332ms/Eclipse3405ms), 새482 proof 각6회다. 직전의 최소 OS 환경 child 방식을 그대로 사용했으며 환경 단독 인과/직접 실행/cold·부하 보장은 아니다. 모델/출력/공유시간/예산/재시도/판정 변경0. 최종 승인 payload 변조는 의도한 거부 검사로 보존했다. final-verification은3940/직전464/새482와 baseline6198 중 진행2 외6196 보존·13파일 동기화·백업·가짜 증거를 대조한다.
- **Open issues / blockers:** 실제 승인/준비 발급·읽기 단일 소비 claim/collector/readiness·paid approval/paid claim/launch·운영 connect/키/서비스DB/provider와 전체 Maven/이번 Java는 미검증/미실행이다. 직전 source 직접 proof 실패 원인·directory fsync/전원 장애/적대적 namespace·전체 부하 보장은 미확정/미검증이다. 실제 API/TMDB/원문/계정/비밀/청구 조회·새 실제 claim/예약0. 과거0.95/미정산0.89/청구UNKNOWN·currentSpendVerified=false·추가 사용/전체 반영UNVERIFIED·humanReview=PENDING 유지한다. 실제 V9 준비/읽기/승인/유료/registry-v7/v5 및 새 발급 sidecar는 모두 없다.
- **Next single feature:** 준비물·사전 읽기 승인 SHA에 묶인 기본 비활성 V9 사전 읽기 단일 소비 claim 발급 코드와 가짜 기록 회귀. 실제 claim/승인 발급·사전 읽기·외부 연결·유료 실행이나 새 실제 실행 계획은 제외한다.
- **First files to inspect next session:** 새 read_approval 모듈/회귀/문서·482 index·fresh-result/final-verification, 기존 preparation_issuer/contract 및 semantic의 읽기 run.lock schema(읽기만). 키/추가 승인/사용자 직접 실행은 필요 없다. Eclipse F5만 필요하며 backend 재시작은 필요 없다.

- **Current phase / status:** 2026-12-06 KST. [기본 비활성 V9 운영 준비물 발급 코드](AI_EXTERNAL_RESEARCH_USAGE_V9_PREPARATION_ISSUER_2026-12-06.md) 구현·가짜 기록 회귀 완료. 운영 issue/review 활성 호출0·실제 준비 봉인0이며, 최종 full-fresh 검사는 최소 OS 환경 별도 프로세스 조건에서 양쪽 통과했다.
- **Completed in this session:** 별도 issuer는 고정 작업 checkout/cwd만 운영 경로로 허용하고 Eclipse/foreign 운영 경로를 거부한다. 준비 directory를 atomic mkdir로 소비한 뒤 attempt/기존 생성기의 원래 준비 bytes/receipt만 xb/flush/fsync/identity·내용 대조로 저장한다. mode/marker/owner/index/전달 SHA 결합·실패/부분/중복 재개 차단·원래 proof/전체 재읽기를 구현했다. CLI는 어떤 인자에도 비활성이고 승인/읽기/claim/launch/비밀 기능은 없다.
- **Files changed:** 새 Python2/문서1·진행 기록 및 target/external-research-usage-v9-preparation-issuer-20261206 helper/결과·별도448/456/최종464파일16그룹 인덱스. 대상 지침/차이 확인 후 Eclipse 관련24파일 선택 동기화·진행 기록 양쪽 백업·SHA 대조·대상 검증을 수행했다. 기존 frozen/제품/설정/bytecode·과거 준비/실제/실패 증거와 개발 중 실패/이전 helper/index는 보존했다.
- **Tests run and results:** 양쪽 python -B target/external-research-usage-v9-preparation-issuer-20261206/run_checks.py 각77(새18+이전59) PASS·실패/오류/skip0. run_isolated.py 각10 PASS: 같은 발급 코어의 fixture 발급/원래 full-fresh review·반복 review·기존 PublicReader 호환·중복 무변경·잘못된 해시/변조 거부·원래 부모 위조 거부/실패 후 재개 차단·canonical fixture 거부·Windows 우선순위 복구. 운영 mode=false와 경로는 순수 함수 검사이며 실제 운영 issue/review를 활성 호출하지 않았다. CLI 기본/--approved --enable도 양쪽 비활성이다. 이번 새 Java/전체 Maven은 실행하지 않았다.
- **Decisions / assumptions verified:** 작업 checkout 직접 검사2회는 원래3940파일 proof6초 제한(6002/6015ms)으로 발급 전 실패했고 각 attempt/metadata를 보존했다. Eclipse 별도 검사10개는 통과했다(원래 proof4회·최대3825ms). 작업 checkout 읽기 전용 격리 probe는3752ms로 통과해 기존 최소 OS 환경 child 방식을 사용했다. 최종 원래 proof 각4회/총8회 모두6초 내 통과(working 최대3188ms/Eclipse3185ms), 최종464 proof 각3회다. 이는 격리 조건의 통과 관측이며 환경의 단독 인과/일반 실행/cold·부하 보장이 아니다. 모델/출력/공유시간/예산/재시도/판정 변경0. final-verification-isolated는3940/직전432/448/456/464·baseline6115 중 진행2 외6113 보존·24파일 동기화·백업·실패 증거 해시를 대조한다.
- **Open issues / blockers:** 실제 운영 발급/파일시스템·readiness/승인/claim 발급·운영 connect/키/서비스DB/provider 및 전체 Maven/이번 Java 실행은 미검증/미실행이다. 직접 source proof 실패 원인과 directory fsync/전원 장애/적대적 namespace·전체 부하는 미확정/미검증이다. 실제 API/TMDB/원문/계정/비밀/청구 조회·새 실제 claim/예약0. 과거0.95/미정산0.89/청구UNKNOWN·currentSpendVerified=false·추가 사용/전체 반영UNVERIFIED·humanReview=PENDING 유지한다. 실제 V9 준비/읽기/유료/registry-v7와 v5는 여전히 없다.
- **Next single feature:** 발급된 준비물 SHA를 묶는 기본 비활성 V9 사전 읽기 승인 발급 코드와 가짜 기록 회귀. 실제 승인 발급/사전 읽기/claim·외부 연결·유료 실행이나 새 실제 실행 계획은 제외한다.
- **First files to inspect next session:** 새 preparation_issuer 모듈/회귀/문서·464 index·fresh-result-isolated/final-verification-isolated, 보존한 직접 실패2건 및 기존 preparation/contract의 READ_KEYS/validate_approval(읽기만). 키/추가 승인/사용자 직접 실행은 필요 없다. Eclipse F5만 필요하며 backend 재시작은 필요 없다.

- **Current phase / status:** 2026-12-06 KST. [저장된 독립 V9 준비물→Java 전체 경로 오프라인 인수](AI_EXTERNAL_RESEARCH_USAGE_V9_PREPARATION_CHAIN_2026-12-06.md) 완료. 양쪽 생성/배타 저장/해시 전달/가짜 입력 연결/원래 Grant·Session/Java HTTP·JWT·H2 경로가 통과했다. 기본 비활성·liveReady=false·실제 운영 승인 아님을 유지한다.
- **Completed in this session:** 새 fixture 전용 attach가 원래 준비물 review 후 배타 슬롯을 소비하고 기존 가짜 읽기/승인/claim의 고정 입력 bytes만 xb/fsync로 복사한다. template 준비물은 의미만 비교하며 발급된 준비 bytes/receipt/attempt/marker를 바꾸지 않는다. template/destination 재읽기·변조/부분 실패/중복 재개 거부·양쪽 코드 coverage·고정 실패 코드를 적용했다. 기존 frozen/제품/driver/bytecode/정책 변경0이다.
- **Files changed:** 새 Python2/문서1·진행 기록 및 target/external-research-usage-v9-preparation-chain-20261206 helper/432파일16그룹 인덱스/결과. 대상 지침/차이 확인 후 Eclipse 관련15파일 선택 동기화·진행 기록 양쪽 백업·SHA 대조·대상 검증을 수행했다. 기존 설정/과거 준비/실제/실패 증거는 보존했다.
- **Tests run and results:** 양쪽 python -B target/external-research-usage-v9-preparation-chain-20261206/run_checks.py 각59(새10+이전 저장18/생성14+frozen proof15+authority2) PASS·실패/오류/skip0. run_integration.py 각10(전체 Java3사례+기본 비활성7) PASS. 정상 각16발송/16수신/11턴/22메시지·소유권, incomplete1/0/0·저장0·원래 STATUS/분류 wire544 진단 순서, 입력 변조0/0/0·저장0을 확인했다. 준비/receipt/claim SHA 보존·중복 Grant/launch 거부·Windows 우선순위 복구 PASS. 단위 authority mock과 전체 원래 proof/clock/transport 권위를 구분하며 비밀 getter는 호출금지 sentinel/실제 호출0이다.
- **Decisions / assumptions verified:** 원래3940파일 proof 각67회/총134회 모두 기존6초 내 통과(working 최대3827ms/Eclipse4006ms), 새432파일 proof도 각67회다. 정상34/incomplete17/변조16회씩이며 정상 전체184326/188942ms(준비 발급 handshake 전 단계 별도)다. 모든6 fixture의 준비 SHA는4a74dab7e39d511a060f28b5b61d6febabec625d51a9579b05f720cef166d431로 같다. 매번 재계산·fixture scheduling만 유지하며 cold/부하 보장은 아니다. 모델/출력/공유20초/WEB5초/전체900초·SDK6/60·재시도/예산 변경0. final-verification은3940/직전410/새432·baseline5499 중 진행2 외5497 보존·15파일 동기화·백업을 대조한다.
- **Open issues / blockers:** 새 연결/저장은 fixture 전용이며 실제 준비 봉인/읽기/승인/claim 발급·운영 connect/키/Java 운영 분기/서비스DB/provider 및 전체 Maven은 미검증/미실행이다. 전원 장애/적대적 namespace·전체 부하 보장은 없다. 실제 API/TMDB/원문/계정/비밀/청구 조회·새 실제 claim/예약0. 과거0.95/미정산0.89/청구UNKNOWN·currentSpendVerified=false·추가 사용/전체 반영UNVERIFIED·humanReview=PENDING 유지한다. 실제 V9 준비/읽기/유료/registry-v7와 v5는 여전히 없다.
- **Next single feature:** 기본 비활성 V9 운영 준비물 발급 코드와 가짜 기록 회귀. 실제 준비 봉인/승인/읽기/claim 발급·연결·유료 실행이나 새 실제 실행 계획은 제외한다.
- **First files to inspect next session:** 새 preparation_chain 모듈/회귀/문서·432 index·integration-result/final-verification, 기존 preparation/store/contract 및 connection/driver(읽기만). 키/추가 승인/사용자 직접 실행은 필요 없다. Eclipse F5만 필요하며 backend 재시작은 필요 없다.

- **Current phase / status:** 2026-12-06 KST. [V9 준비물 배타 저장·해시 전달](AI_EXTERNAL_RESEARCH_USAGE_V9_PREPARATION_STORE_2026-12-06.md) 완료: 가짜 기록에서 생성→1회 저장→해시 전달→원래 권위 재검토 경로를 연결했다. 기본 비활성·실제 준비 봉인/운영 승인 아님을 유지한다.
- **Completed in this session:** 새 fixture 전용 issuer는 atomic mkdir로 먼저 시도를 소비하고 xb/flush/fsync/identity·내용 대조 후 immutable Handoff를 반환한다. 실패/부분 기록·중복 발급은 덮어쓰기/삭제/재개하지 않는다. marker bytes/owner/attempt/receipt/index와 두 전달 SHA를 결합하고 review는 매번 원래 full-fresh proof 후 전체 재읽기를 수행한다. canonical/foreign/alias·reparse/예상 밖 파일·순회 한도·truthy enable·변조를 거부한다.
- **Files changed:** 새 Python2/문서1·진행 기록 및 target/external-research-usage-v9-preparation-store-20261206 helper/결과/410파일16그룹 인덱스. 대상 지침/차이 확인 후 Eclipse 관련12파일 선택 동기화·진행 기록 양쪽 백업·해시 대조·대상 검증을 수행했다. 기존 frozen/제품/설정/bytecode·과거 준비/실제/실패 증거는 보존했다.
- **Tests run and results:** 양쪽 python -B target/external-research-usage-v9-preparation-store-20261206/run_checks.py 각49(새18+이전 생성기14+frozen proof15+authority2) PASS·실패/오류/skip0. run_fresh.py 각9 PASS: 생성/저장/full-fresh review·반복 review·중복 무변경·기존 PublicReader로 전달 SHA 대조·잘못된 SHA/변조 거부·부분 시도 재개 차단·canonical 거부·우선순위 복구. 원래 proof/clock/transport 대체0이다. CLI 기본/--approved --enable도 양쪽 비활성을 확인했다. 최초 단위 오류1/실패1은 test import 수정과 marker bytes hash 결합으로 해결한 뒤 최종49개가 통과했다.
- **Decisions / assumptions verified:** 원래3940파일 proof 각3회/총6회 모두 기존6초 내 PASS(working 최대3716ms/Eclipse3309ms), 새410파일 proof 각3회다. fixture 전용 scheduling 복구 PASS·cold/부하 보장은 아니다. 양쪽 준비 bytes SHA는3a84cddad9d140947640ef0837e7dde800e44d0d3646bd64360733dcdd4128f6로 같고 owner별 receipt SHA는 다르다. 마지막 payload 변조는 의도된 거부 검사로 보존했다. final-verification은3940/직전394/새410과 baseline5457 중 진행2 외5455 보존·동기화12파일·백업을 대조한다. 모델/출력/공유시간/예산/재시도·판정 변경0이다.
- **Open issues / blockers:** 이번 새 저장 코드는 fixture 전용이다. 실제 준비/사전 읽기/승인/claim 발급·운영 connect/키/Java 운영 분기/서비스DB/provider 및 전체 Maven은 미검증/미실행이다. 디렉터리 fsync/전원 장애·적대적 namespace 동시 변경은 보장하지 않는다. 실제 API/TMDB/원문/계정/비밀/청구 조회·새 실제 claim/예약0. 과거0.95/미정산0.89/청구UNKNOWN·currentSpendVerified=false·추가 사용/전체 반영UNVERIFIED·humanReview=PENDING 유지한다. 실제 V9 준비/읽기/유료/registry-v7와 v5는 여전히 없다.
- **Next single feature:** 저장된 새 준비물과 전달 SHA를 기존 V9 가짜 사전 읽기/승인 기록 및 Java 전체 경로에 연결하는 오프라인 인수 검사. 실제 준비 봉인/승인/읽기/claim 발급·유료 실행이나 새 실제 실행 계획은 포함하지 않는다.
- **First files to inspect next session:** 새 preparation_store 모듈/회귀/문서·410 index·fresh-result/final-verification, 기존 preparation/contract/semantic/connection/driver 및 proof_worker full-fresh helper(읽기만). 키/추가 승인/사용자 직접 실행은 필요 없다. Eclipse F5만 필요하며 backend 재시작은 필요 없다.

- **Current phase / status:** 2026-12-06 KST. [V9 독립 준비물 생성기 코드](AI_EXTERNAL_RESEARCH_USAGE_V9_PREPARATION_2026-12-06.md)와 가짜 기록 회귀 완료. 반환은 메모리 bytes만이며 기본 비활성/liveReady=false/paidExecutionApproved=false·실제 준비 봉인/운영 승인 아님을 유지한다.
- **Completed in this session:** 별도 generate가 제한된 공개 부모 JSON와 독립 고정 index를 받아 이전 준비물 복사/보정 없이 정확한 V9 schema를 구성한다. 양쪽 새 코드 coverage·contract SHA 일치·index 분리 복사·원래 EvidenceAuthority.verify 매회 수행·결과 재검증을 적용했다. 실제 저장/승인/읽기/claim/실행 진입점은 없으며 CLI는 인자와 무관하게 비활성이다.
- **Files changed:** 새 Python2/설명 문서1·진행 기록, 별도 target/external-research-usage-v9-preparation-code-20261206의 helper/결과/394파일16그룹 인덱스. Eclipse 대상 지침/차이를 확인하고 해당 파일만 선택 동기화·진행 기록 양쪽 백업·SHA 대조·대상 검증을 수행했다. 기존 frozen/제품/bytecode/설정·과거 준비/실제/실패 증거는 보존했다.
- **Tests run and results:** 양쪽 python -B target/external-research-usage-v9-preparation-code-20261206/run_checks.py 각31(새14+기존 frozen proof15+기존 authority2) PASS·실패/오류/skip0. run_fresh.py 각5 PASS: 원래 권위의 정확한 생성·재생성 일치/캐시 없음·형식상 유효한 부모 위조 거부·Windows 우선순위 복구·준비/승인/claim 쓰기0. 두 CLI(기본/--approved --enable)도 양쪽 비활성 응답을 확인했다. 정상 결과 bytes SHA는 양쪽43989d5bb06d91552e82ea74171d86b744282a70627bb45adc8095bf12b7361c로 같으며 bytes 자체는 저장하지 않았다.
- **Decisions / assumptions verified:** 단위 authority 관측 mock과 full-fresh 무대체 검사를 구분했다. 원래3940파일 proof 각3회/총6회 모두 기존6초 내 통과(working 최대3916ms/Eclipse4069ms), 새394파일 proof 각2회다. 기존 fixture 전용 worker의 일시 scheduling·원래 값 복구 아래 관측이며 부하 보장은 아니다. 모델/출력/공유시간/예산/재시도·원래 판정 변경0. final-verification은 기존3940/직전378/새394 무결성, baseline5425 중 진행2 외5423 보존, 선택 동기화12파일과 백업을 대조한다.
- **Open issues / blockers:** 실제 준비물 발급/배타 저장·readiness/승인/claim 발급·운영 connect/키/Java 운영 분기/서비스DB/provider 및 전체 Maven은 미검증/미실행이다. 실제 API/TMDB/원문/계정/비밀/청구 조회·새 실제 claim/예약0. 과거0.95/미정산0.89/청구UNKNOWN·currentSpendVerified=false·추가 사용/전체 반영UNVERIFIED·humanReview=PENDING 유지한다. 실제 V9 준비/읽기/유료/registry-v7와 v5는 여전히 없다.
- **Next single feature:** 기본 비활성 V9 준비물 배타 저장·해시 전달 코드와 가짜 기록 회귀. 독립 준비 bytes를 검토용 경계에 결합하되 실제 준비 봉인/승인/읽기/claim 발급·유료 실행이나 새 실제 실행 계획으로 확장하지 않는다.
- **First files to inspect next session:** 새 preparation 모듈/회귀/문서, 새394 인덱스·fresh-result/final-verification, 기존 V9 contract/PublicReader/connection(읽기만). 사용자 키/추가 승인/직접 실행은 필요 없다. Eclipse F5만 필요하며 backend 재시작은 필요 없다.

- **Current phase / status:** 2026-12-06 KST. [V9 full-fresh 합성 실행 안정화](AI_EXTERNAL_RESEARCH_USAGE_V9_PROOF_STABILITY_2026-12-06.md) 완료: 원래 proof를 대체하지 않은 Java/HTTP/JWT/H2 전체 경로가 양쪽에서 통과했다. 기본 비활성/liveReady=false·실제 운영 승인 아님을 유지한다.
- **Completed in this session:** 표시된 새 fixture 전용 worker가 자기 Windows 프로세스만 NORMAL→ABOVE_NORMAL로 일시 조정하고 정상/예외 시 원래 값 복구·대조한다. 실제 root/foreign·누락·변조 marker/truthy enable/다른 기존 우선순위는 거부한다. frozen 코드·판정·clock/deadline·매번 hash 재계산·모델/출력/예산/재시도 변경0이다.
- **Files changed:** 새 Python2/문서1·진행 기록 및 별도 target helper/오프라인 인덱스. Eclipse 대상 지침·차이를 확인하고 새 파일만 선택 동기화했다. 진행 기록은 양쪽 target/backups에 보존하고 SHA 대조·대상 검증을 수행했다. 기존 설정/제품/frozen/bytecode·이전 준비/실제·실패 증거는 보존했다.
- **Tests run and results:** 양쪽 run_checks.py 25(새10+기존 frozen proof15) PASS·실패/오류/skip0. 양쪽 run_integration.py 8(원래 full-fresh 합성3+기본 비활성5) PASS. 정상은 각16발송/16수신/11턴/22메시지·소유권, incomplete1/0/0·저장0·원래 진단 순서/분류 wire544, 입력 변조0/0/0·저장0을 확인했다. 세 case 모두 claim SHA 보존·재진입 거부·실제 우선순위 복구 PASS다. 비밀 getter는 호출금지 sentinel이며 proof/clock/transport 사용량 권위는 대체하지 않았다.
- **Decisions / assumptions verified:** 원래3940파일 proof 총116회(각58회) 모두6초 안에 통과했다. 정상은 각31회, 관측 최대 working3910ms/Eclipse3849ms·전체182268/179646ms였다. 공유20초/WEB5초/전체900초·SDK6/60초 정책도 유지했다. 단독3회씩 비교는 두 Python 런타임 모두 통과했으며3.13 우위 근거가 없어 기존3.14를 유지했다. 일시 scheduling 조건에서의 성공 관측이며 단독 인과효과·cold/부하 보장은 아니다. 원래3940/이전362/새378·16그룹 무결성과 baseline4973 중 진행2 외 보존을 final-verification에서 대조한다.
- **Open issues / blockers:** 실제 운영 priority 정책/connect/키/Java 운영 분기/서비스DB·provider, 독립 준비/읽기/승인/claim 발급과 전체 Maven은 미검증/미실행이다. 원래6초 proof의 모든 호스트 부하 조건을 보장하지 않는다. 실제 API/TMDB/원문/계정/비밀/청구 조회·새 실제 claim/예약0. 과거0.95/미정산0.89/청구UNKNOWN·currentSpendVerified=false·추가 사용/전체 반영UNVERIFIED·humanReview=PENDING 유지한다.
- **Next single feature:** 기본 비활성 V9 독립 준비물 생성기 코드와 가짜 기록 회귀를 구현한다. 실제 준비 봉인/승인·읽기·claim 발급·유료 실행이나 새 실제 실행 계획은 별도이며 이번에 시작하지 않았다.
- **First files to inspect next session:** 새 proof_worker 모듈/회귀/문서·378 인덱스·full fresh 결과/final-verification, 기존 V9 contract/connection/driver(읽기만). 사용자가 제공할 키/추가 승인/직접 실행은 없다. Eclipse F5만 필요하고 backend 재시작은 필요 없다.

- **Current phase / status:** 2026-12-06 KST. [V9 Java driver/launcher 연결 코드](AI_EXTERNAL_RESEARCH_USAGE_V9_DRIVER_2026-12-06.md) 구현·기능 회귀 완료. 기본 CLI 비활성/liveReady=false이며 mock 없는 전체 fresh 인수는 frozen 6초 proof 제한으로 차단됐다. 실제 운영 준비 완료로 보지 않는다.
- **Completed in this session:** exact V9 Grant/Lease/Session→고정 Java command→인증 loopback→제품 HTTP/JWT/H2 경로를 별도로 연결했다. 배타 java-launch.lock·1회 handshake·V9 owner/claim/실행물 결합·중복/실패 후 재개 차단·child/server 정리·원래 finish_run을 적용했다. 임시 인증은 stdin만, stdout/stderr/예외 상세는 폐기한다. 미래 운영 호출자는 Java 설정 5개를 메모리로 제공하며 새 코드는 설정을 조회하지 않는다.
- **Files changed:** 새 Python2/Java test·main2/문서1·진행 기록과 별도 target helper/무결성 metadata. 대상 지침/차이 확인 후 Eclipse 선택 동기화·백업·SHA 대조 및 별도 classes/classes-v3 컴파일을 수행했다. 개발 중 이전 코드/bytecode/실패 fixture도 보존했다. 기존 frozen/제품/설정/준비/실제 증거 변경0이다.
- **Tests run and results:** 양쪽 run_checks.py Python229(기존214+새15) PASS·실패/오류/skip0, run_java_v3.py Java80(기존72+새8) PASS. 양쪽 run_integration_functional.py 6 PASS: 명시적 EvidenceAuthority mock 아래 실제 제품 HTTP/JWT/H2 NORMAL16발송/16수신/11턴/22메시지·소유권, incomplete1/0/0·저장0·원래 진단 순서와 Java 분류 wire544, 입력 변조0/0/0·저장0, 기본 비활성3검사를 확인했다. 가짜 예약은 각각1.37/0.02/0이며 실제 예약이 아니다. 작업 checkout 기본환경 회귀는360초 timeout 후 같은 제한/테스트의 범위 승인 환경에서120.973초 PASS, Eclipse197.589초 PASS다.
- **Decisions / assumptions verified:** wire/usage/첫 거부/공유20초/WEB5초/전체900초/SDK6·재시도/예산·모델·출력 정책 변경0이다. 매 SDK full fresh 권위를 유지했다. Windows 감사 이벤트 문자열 처리 오류를 helper에서 수정했다. 최종 mock 없는 양쪽 attempt-v5의 V9 합성 인수는 PROOF_DEADLINE(6000ms)로 SDK발송 전 중단했으며 잠금/실패물을 재개하지 않았다. 독립 read-only Engine 검증은 PASS했으나 전체 실행 통과를 대신하지 않는다. 기본환경 최초 기능 검사 BINDING 중단의 상세 원인은 미확정이고 새 fixture 범위 승인 환경에서는 양쪽 기능 검사가 통과했다.
- **Open issues / blockers:** 전체 fresh 합성 정상 경로/6초 proof 및 cold·부하별20초 안정성은 미통과/미검증이다. 실제 connect/비밀/운영 Java·서비스DB, 독립 준비/읽기/승인/claim 발급, 전체 Maven은 실행하지 않았다. 실제 API/TMDB/계정/청구 조회·새 실제 claim/예약0. 과거0.95/미정산0.89/청구UNKNOWN·currentSpendVerified=false·추가 사용/전체 반영UNVERIFIED·humanReview=PENDING 유지한다.
- **Next single feature:** 기존 frozen 판정과6초 제한을 유지한 V9 full-fresh 합성 실행 안정화: proof 병목을 재현·해소하고 mock 없는 전체 연결을 검증한다. 새 실제 준비 봉인/승인/읽기/claim·유료 실행이나 새 실행 계획으로 확대하지 않는다.
- **First files to inspect next session:** 새 driver 모듈/회귀/Java/문서, target/external-research-usage-v9-driver-20261206의 functional·attempt-v5·final-verification·frozen proof read-only 결과. 기존3968파일은 진행 기록 양쪽2개 외 보존하고 원래3940/262 및 새362 무결성을 최종 대조한다. 사용자가 제공할 키/승인/직접 실행은 없다. Eclipse F5만 필요하고 backend 재시작은 필요 없다.

- **Current phase / status:** 2026-12-06 KST(12-05 착수). [V9 운영 Grant/Session 연결 코드](AI_EXTERNAL_RESEARCH_USAGE_V9_CONNECTION_2026-12-05.md) 구현·오프라인 검증 완료. 기본 CLI 영구 비활성·liveReady=false이며 실제 운영 connect/비밀/transport는 호출하지 않았다.
- **Completed in this session:** 기존 독립 V9 claim을 검증하는 별도 Grant→Lease→transport→Session 코드. claim 생성/준비/수집/서버/Java launcher는 없다. 배타 connection-start.lock과 run/owner/activation/driver binding으로 생성 전 실패·부분 파일·중복 Grant/Session·재개를 차단한다. 운영/fixture·시계/transport의 exact 경계와 비밀 조회 전후 검증을 강제한다. 매 SDK 원래 wire/kind/date 뒤 full fresh 권위, 이후 reserve/dispatch/fsync/receive·usage/분류 거부 순서를 유지한다. 정상 종료 뒤 추가 stop 기록도 만들지 않는다.
- **Files changed:** 새 Python2·문서1·진행 기록1과 오프라인 helper/무결성 metadata. Eclipse 지침·대상 부재/차이를 확인하고 필요한 파일만 선택 동기화·SHA 대조했다. 진행 기록은 target/backups에 보존한다. 기존 제품/설정/frozen/bytecode·이전 준비/실제 증거/registry 변경0이다.
- **Tests run and results:** 양쪽 Python214(기존188+새26) PASS·실패/오류/skip0. 양쪽 day2/run_fresh 5(실제 fresh 가짜 인수3+기본/--approved 비활성2) PASS. NORMAL은 gate16·발송16/수신16/완료11·가짜 예약1.37, INCOMPLETE는1/0/0·원래 진단 순서·가짜0.02, 입력 변조는0/0/0·예약0이며 원래 claim SHA 보존·재진입 거부를 확인했다. 초기 marker 예외 타입 회귀1오류를 수정했다. 최초 fresh는 KST 자정 통과로 EVALUATION_DATE_CHANGED에서13/13/8 중단; 코드/날짜 검사를 바꾸지 않고 실패·소비 상태를 보존한 뒤 새 날짜/새 fixture로 검증했다. 실제 실행 재시도가 아니다.
- **Decisions / assumptions verified:** control/public은 원래 공개 입력 bytes·owner/연결/현재 승인 시각을 새로 확인하며 실행물 전체 proof는 매 SDK에서 수행한다. 캐시/검증 생략·기존 판정/정책·모델·출력/공유20초/전체900초·SDK6/재시도/예산 변경0이다. 신규256/262·12그룹 인덱스는 합성 무결성용이며 운영 준비/승인이 아니다. 원래3940/제품242 fresh proof·baseline3486 중 진행2 외 보존·소스/target SHA/백업·실패 fixture 보존 결과는 새 work final-verification에 기록한다. 정상 fresh 전체 시간 working105935ms/Eclipse106130ms는 실제 provider나 cold/부하별20초 인증이 아니다. helper wire는 기존 Python 합성 요청이며 실제 Java 분류544 경로는 지난 제품 인수와 별도다.
- **Open issues / blockers:** 실제 운영 분기·키 조회/real transport, 새 Grant의 Java HTTP/JWT/H2 driver 연결, 독립 준비/읽기/승인/claim 발급·실제 실행·전체 Maven은 미검증/미구현이다. 실제 설정·비밀/API/TMDB/서비스DB/계정/청구 조회·새 실제 claim/예약0이다. 과거0.95/미정산0.89/청구UNKNOWN·currentSpendVerified=false·추가 사용/전체 반영UNVERIFIED·humanReview=PENDING 유지. 기존 승인/registry/실제 실행 재사용·재개0이다.
- **Next single feature:** 기본 비활성 V9 Java 운영 driver/launcher 연결 코드를 별도로 구현하고 가짜 기록/메모리·loopback/H2로 검증한다. 실제 준비 봉인/승인·읽기·claim·비밀·예약·유료 실행/새 실행 계획은 포함하지 않는다.
- **First files to inspect next session:** 새 connection 모듈/회귀/문서·256/262/day2/final-verification, V9 binding/lifecycle/product Java 경계, 기존 frozen V8 driver/launch 컴포넌트(읽기만). 지금 사용자가 제공할 키/승인/직접 실행은 없다. Eclipse F5만 필요하고 backend 재시작은 필요 없다.

- **Current phase / status:** 2026-12-05 KST. [V9 SDK→Java 제품 합성 연결](AI_EXTERNAL_RESEARCH_USAGE_V9_PRODUCT_2026-12-05.md) 양쪽 검증 완료. V9 매 SDK fresh gate가 실제 제품 HTTP/JWT/격리 H2의 11턴·소유권·저장 경로에 연결됐다. 기본 비활성·운영 승인 false다.
- **Completed in this session:** 별도 stdio/loopback broker가 exact 기존 Consumer/Driver/SyntheticSession/Lease/메모리 transport를 사용한다. 기존 frozen Java 제품 helper는 항상 OFFLINE으로 재사용한다. 호환 /hello 메타데이터만 분리 투영하고 원래 V9 RUN 결합을 별도 대조한다. SDK 요청/응답 bytes·wire/kind/date→fresh gate→예약/발송/수신 순서 및 FINISH 권위를 유지한다. 임시 합성 capability는 파이프에서만 사용한다.
- **Files changed:** 새 Python2·Java test/main2·문서1·진행 기록1. Eclipse 지침/대상 차이 확인 후 해당 파일/helper·합성 무결성 metadata만 선택 동기화했고 새 bytecode는 별도 classes-v4에서 독립 컴파일했다. 덮어쓴 진행/개발 단계 코드와 기존 classes·초기 인덱스/실패물은 target 백업·attempt-initial/v2-code/v3-code에 보존한다. 로컬 설정/제품 원본/frozen/기존 준비·실제 증거 수정0이다.
- **Tests run and results:** 양쪽 Python188(기존178+새10), Java72(기존66+새6), fresh 제품 인수3+비활성3=6 PASS; 실패/오류/skip0. NORMAL은 V9 gate16·발송16/수신16/완료11·방4/메시지22·타인404/무인증401 뒤 SDK count 불변·COMPLETE_SYNTHETIC. INCOMPLETE는1/0/0·저장0·원래 usage 진단 순서/현재 캡처544·후속 차단. RUN 후 새 합성 영수증 변조는0/0/0·예약/저장0으로 중단했다. 독립 legacy 제품 helper OFFLINE 1회도16/16/11·22 PASS다. 초기 단위의 턴 전 active 가정, 통합의 공개 JSON 파서 경로 키 제한과 Windows CRLF 입력 거부를 수정하고 회귀를 추가했다. 초기 통합3회는 SDK 발송 전 중단했으며 코드/인덱스/실패물/소비 상태를 보존하고 각각 새 fixture로 검증했다.
- **Decisions / assumptions verified:** 정상 제품 인수 전체 working133362ms/Eclipse128246ms, SDK gate5338~5683ms/5097~5706ms다. 이는 실제 provider 지연이나 cold/부하별20초 안정성 인증이 아니다. 제품 H2 계정1/2와 공개 binding fixture16/17은 별도 합성 계층이다. 기존 모델/출력800·분류544/공유20초/전체900초/SDK6·재시도0/예산·원래 판정/첫 거부 순서 변경0, 검증 캐시/생략0이다. 신규 index v4 242/12그룹은 합성 무결성용이며 운영 준비/승인이 아니다. 기존3940/214·2973 baseline·개발 단계 인덱스/백업·소스/target SHA 대조 결과는 새 work final-verification에 기록한다.
- **Open issues / blockers:** 운영 Grant/Session·독립 준비/검토/승인과 실제 provider/TMDB/서비스DB 성공, cold/부하별 공유20초·전체 Maven은 미검증이다. 실제 비밀/설정·계정·API/TMDB/서비스DB/청구 조회·실제 claim/예약0이다. 과거0.95/미정산0.89/청구UNKNOWN·currentSpendVerified=false·추가 사용/전체 반영UNVERIFIED·humanReview=PENDING 유지. 기존 registry/실제 실행은 재개하지 않는다.
- **Next single feature:** 기본 비활성의 V9 운영 Grant/Session 연결 코드를 별도로 구현한다. 합성 fixture와 운영 권한/경로·실제 transport를 혼용하지 않고 코드/오프라인 검사만 진행한다. 실제 사전 읽기/claim/예약/유료 실행·기존 승인 재사용·새 실행 계획은 포함하지 않는다.
- **First files to inspect next session:** 새 product broker/Java 인수·v4 결과/final-verification, V9 contract/semantic/lifecycle/sdk의 합성 경계, 기존 V8 운영 Grant/Session 연결 코드(읽기만). 사용자가 지금 제공할 비밀/승인/직접 실행은 없다. Eclipse F5만 필요하며 실행 중 backend 재시작은 필요 없다.

- **Current phase / status:** 2026-12-05 KST. [V9 순차 합성 인수](AI_EXTERNAL_RESEARCH_USAGE_V9_ACCEPTANCE_2026-12-05.md) 양쪽 11턴 완료. 추가 진단기 확장을 중단하고 기존 SDK 경로의 전체 완료를 직접 검증했다. 운영 연결/승인은 아직 미완료다.
- **Completed in this session:** 기본 비활성 실행기가 공통 OS 잠금으로 중복 실행을 거부하고 working NORMAL/INCOMPLETE → Eclipse NORMAL/INCOMPLETE를 각1회 순차 수행한다. 새 UUID·배타적 시작/결과·실패 후 중단/재시도0·제한된 실패 결과 보존을 구현했다. 기존 exact Session/authority와 매 SDK fresh 검사를 그대로 호출한다.
- **Files changed:** 새 실행기·회귀·문서3개와 진행 기록. Eclipse 상위/대상 지침 부재·대상 차이 확인 후 해당 파일/helper만 선택 동기화하고 SHA를 대조한다. 덮어쓰는 진행 기록/helper는 target/backups에 보존한다. 기존 frozen/제품/설정/준비·실제 증거 수정0이다.
- **Tests run and results:** 양쪽 Python178(기존170+새8) PASS, 실패/오류/skip0. 새 pair b6304b5f4b26401a9acb953d8c975d8e의 양쪽 NORMAL은 발송16/수신16/완료11·합성 예약1.37·lifecycle COMPLETE_SYNTHETIC; INCOMPLETE는1/0/0·합성 예약0.02·중단 PASS다. 초기 단위 검사에서 sandbox 임시 경로 권한 오류가 있어 작업본 target 아래 임시 경로로 변경한 뒤 통과했다. 기존 증거 보존·frozen3940/직전 audit214 fresh 검사·동기화/백업 대조는 새 work final-verification에 기록한다.
- **Decisions / assumptions verified:** 정상 인수 전체 시간 working97099ms/Eclipse97030ms, gate4562~4642ms/4556~4655ms다. 이는 Eclipse 경로 쓰기 권한이 있는 프로세스의 순차 실행이며 과거 sandbox·동시 부하·파일 캐시 조건을 통제한 비교가 아니다. 과거 실패 원인을 동시 실행으로 확정하거나 성능 수정/20초 안정성을 인증하지 않는다. 모델/출력/공유20초/예산/재시도·판정 권위/첫 거부 순서 변경0, 캐시로 검증 생략0, 기존 봉인 재생성0이다.
- **Open issues / blockers:** 실제 서비스 경로에는 V9 per-SDK 검증이 아직 연결되지 않았다. 과거 실패 원인·cold/provider/공유20초 안정성·전체 Maven·운영 Grant/Session/독립 준비/승인은 미검증이다. 실제 OpenAI/TMDB/DB/비밀/계정/청구 조회·실제 claim/예약0; 과거0.95/미정산0.89/청구UNKNOWN·currentSpendVerified=false·추가 사용/전체 반영UNVERIFIED·humanReview=PENDING 유지. 기존 registry와 증거는 재개하지 않는다.
- **Next single feature:** V9 per-SDK gate를 실제 Java 제품의 HTTP/JWT/H2 합성 경로에 연결하고 11턴·소유권·저장을 검증한다. 기존 제한/권위/준비·증거는 보존하고 실제 서비스/유료 실행 없이 진행한다. proof 작업량 분석기 추가는 진행하지 않는다.
- **First files to inspect next session:** V9 sdk/lifecycle 및 기존 Java synthetic lifecycle/broker 연결부·본 acceptance 결과와 final-verification. 사용자가 지금 제공할 비밀/승인/직접 실행은 없다. Eclipse F5만 필요하며 이번 Python/문서 변경으로 backend 재시작은 필요 없다.

- **Current phase / status:** 2026-12-05 KST. [V9 읽기 전용 시간 진단 검증·병목 요약](AI_EXTERNAL_RESEARCH_USAGE_V9_TIMING_ANALYSIS_2026-12-05.md) OFFLINE_ANALYSIS_VERIFIED / 기본 비활성·운영 승인 false. 과거 진단6개를 검증·요약하며 기존 실패/20초 안정성·운영 연결을 해결하거나 승인하지 않는다.
- **Completed in this session:** stdlib 전용 별도 분석기가 정확한 schema/타입/관측 상태·단계11개 순서·시간/퇴장 수/중첩·반올림 관계를 검사한다. 포함 시간은 더하지 않고 self 순위·공동 최대·비관측 영역 범위와 RETURNED/RAISED별 제한된 최소/최대를 낸다. 관측 불가/null·누락·읽기 불가·변조는 고정 코드로 구분하며 원문/임의 키·값·경로/예외 메시지를 출력하지 않는다. 고정 manifest SHA와6개 경로/SHA·구성요소/파일 ID·읽기 전후/정확한 폴더 집합을 확인하는 collector만 명시적 읽기를 허용하고 설정/승인/registry/Session journal은 열지 않는다.
- **Files changed:** 새 Python2·문서1·진행 기록1 총4개. Eclipse 지침·대상 부재·문서 SHA 확인 후 새3개/helper3·오프라인 무결성 metadata2개를 선택 동기화/해시 대조했다. 덮어쓰는 진행 기록은 Eclipse target/backups에 보존한다. 기존 SDK/timing/authority/frozen/제품·로컬 설정·실제 준비/승인/증거 수정0이다.
- **Tests run and results:** 양쪽 run_checks.py Python170(기존141+새29) PASS/실패·오류·skip0. 초기 신규 검사 파일의 괄호 문법 오류1개를 수정 후 통과했다. 양쪽 run_analysis.py4사례(고정 working3/Eclipse3 기록 검증·기본/--live 비활성2) PASS; 보고서 canonical SHA f1e66137f8fea46e35dc1a9cae5744038a07edaf8fd2d215cbf03499d1c9111e 동일. 중복키/NaN/Infinity/불완전 JSON·누락/null/falsy/truthy·순서/중첩/한도/반올림/공동 최대·SHA/파일 ID 변조·폴더 순회 한도·manifest 재읽기·비밀 경로 차단/canary 포함. 분석 worker는 SDK/timing 모듈 import 없이 읽기만 했다. 전체 회귀에는 기존 메모리 합성 검사가 포함되며 새 fresh SDK 인수·Java 제품/전체 Maven·실제 서비스는 실행하지 않았다.
- **Decisions / assumptions verified:** 과거6개 모두 최대 self는 ARTIFACT_PROOF다. working RETURNED4502ms/RAISED4553~4638ms, Eclipse RETURNED3441ms/RAISED3436~3785ms다. 포함 시간 중복·밀리초 올림을 고려하고 전체/단계 시간을 20초에서 빼거나 원인/개선/독립 표본을 인증하지 않는다. 이전 timing audit202/frozen3940/실제186/기존 합성192·139 등은 보존하고 신규 audit214/10그룹은 무결성 전용이다. baseline2757 중 진행2 외 보존·source/target SHA/백업·동일 분석 결과는 새 work final-verification에 기록한다. 원본 pin/권위/준비 봉인 재생성0이다.
- **Open issues / blockers:** 지난 작업본 11턴 정상 인수 FAIL·과거 소실 시간/정확한 거부 원인·cold/실제 provider/공유20초 안정성은 미해결·미검증이다. 새 표본/운영 Grant/Session/독립 준비·승인/Java 제품 연결은 만들지 않았다. 한도·모델·출력/재시도 변경0, 실제 비밀/API/TMDB/DB/계정·claim/예약/청구 조회0이다. 과거0.95/미정산0.89/청구UNKNOWN·currentSpendVerified=false·추가사용/전체반영UNVERIFIED·humanReview=PENDING 유지.
- **Next single feature:** 고정 proof 인덱스의 파일 작업량과 중복 해시 구간을 비교·요약하는 읽기 전용 오프라인 분석. 검증 순서/권위·한도/모델/재시도 변경, 캐시로 검증 생략, 새 실행 계획/실제 실행은 포함하지 않는다.
- **First files to inspect next session:** 새 analysis 모듈/회귀/문서·양쪽 target/external-research-usage-v9-timing-analysis-20261205의 analysis/결과/audit-index/final-verification·기존 timing 기록과 SDK190/timing202/frozen3940 인덱스·fresh proof 순서. 키/계정/청구 정보·직접 실행 불필요. Eclipse F5만 필요하고 backend 재시작 불필요하다.

- **Current phase / status:** 2026-12-05 KST. [V9 SDK 고정 단계·실패 시간 진단](AI_EXTERNAL_RESEARCH_USAGE_V9_TIMING_2026-12-05.md) OFFLINE_TIMING_PERSISTENCE_VERIFIED / 기본 비활성·운영 승인 false. SDK 예외 종료에도 제한 시간 진단을 별도 파일에 보존하며, 지난 작업본 11턴 정상 인수 FAIL/운영 미연결은 해결하지 않았다.
- **Completed in this session:** 별도 Observer가 exact 기존 memory SyntheticSession을 그대로 호출한다. sys.monitoring의 고정 code11개 local start/return·code/호출스레드로 즉시 거르는 global unwind로 포함/self 시간과 퇴장 수만 관측한다. 반환값·같은 예외 객체를 그대로 전달하고 finally에서 새 합성 UUID/01~16.json에 xb/flush/fsync 기록한다. 원문/프레임 locals/임의 인수·값·예외 메시지는 읽거나 기록하지 않는다. 기존 debugger/profiler/tool 충돌·관측/시계/깊이/이벤트 한도는 고정 코드/null, 저장 실패는 기존 결과 불변·부분 보존·저장 재시도0이다.
- **Files changed:** 새 Python2·문서1·진행 기록1 총4개. Eclipse 지침·대상 부재·기존 진행 SHA 확인 후 새3개/helper3·별도 무결성 metadata를 선택 동기화하고 해시 대조했다. 수정 전 초기6개씩 양쪽 attempt-profiler에 보존/초기 index 대조, 진행 원본은 Eclipse target/backups에 백업한다. 기존 SDK/semantic/authority/frozen/제품·설정·실제 준비/승인/증거 수정0이다.
- **Tests run and results:** 양쪽 run_checks.py Python141(기존112+새29) PASS/실패·오류·skip0. 양쪽 run_integration.py fresh 인수5(단일 SUCCESS·CONTROLLED_DEADLINE·INCOMPLETE·기본/--live 비활성2) PASS. 성공1발송/1수신, 합성 시계20초 전진 실패0/0·예약0, incomplete1/0·기존 usage 진단 순서 유지; 실패 finally 파일을 다시 읽어 검증했다. 최초 전체 함수 profiler 인수는 준비 검증 중 RAISED로 실패했으나 ARTIFACT_PROOF7846ms 진단·코드·로그·139회귀 결과를 보존했고 함수별 monitoring으로 수정했다. local event 해제 회귀1실패는 명시적 local/global 해제로 수정 후 통과했다. Java 제품/전체 Maven·실제 서비스는 실행하지 않았다.
- **Decisions / assumptions verified:** SUCCESS SDK전체/gate/파일proof 누적은 작업본7896/7874/4502ms, Eclipse4875/4852/3441ms다. 통제된 기한 실패의 실제 관측 전체는7950/5230ms이며20초는 SDK 합성 시계 전진값이다. incomplete 전체7812/4888ms다. 포함 단계는 겹쳐 합산하지 않고 self는 선택 자식만 뺀 벽시계다. 기록은 원인/기한 여유/성공 수 인증이 아니며 관측 overhead를 포함한다. 기존 SDK index190 권위는 그대로 읽기 전용 사용; 신규 final audit202/10그룹은 무결성 전용이다. baseline2537 중 진행2 외 보존·frozen3940/실제186·기존 합성139·새 진단/증거 SHA·동기화는 새 work final-verification에 기록한다. 최초 audit는 초기 코드 보존 기록이고 현재 것은 audit-index-final이다.
- **Open issues / blockers:** 과거 실패의 소실 시간 복구·정확한 예외 원인 추정은 하지 않는다. cold/실제 provider·공유20초/11턴 안정성, 강제 종료/전원 손실의 마지막 기록 영속성, Java 제품 broker·운영 Grant/Session/준비/승인은 미검증·미연결이다. 기존 한도·모델·출력/재시도 변경0, 실제 비밀/API/TMDB/DB/계정·claim/예약/청구 조회0이다. 과거0.95/미정산0.89/청구UNKNOWN·currentSpendVerified=false·추가사용/전체반영UNVERIFIED·humanReview=PENDING 유지.
- **Next single feature:** 제한된 진단 파일의 schema/범위/단계 순서·무결성을 읽기 전용으로 검증하고, 포함 시간 중복 없이 병목 구간을 비교·요약하는 기본 비활성 오프라인 분석기. 권위·기한/한도/모델/재시도·실제 실행 정책 변경은 포함하지 않는다.
- **First files to inspect next session:** 새 timing 모듈/회귀/문서·양쪽 target/external-research-usage-v9-timing-20261205의 integration/초기 실패 보존/audit-index-final/final-verification·새 timing-offline UUID 기록·기존 SDK/semantic/authority/fresh proof 경계. 키/계정/청구 정보·직접 실행 불필요. Eclipse F5만 필요하고 backend 재시작 불필요하다.

- **Current phase / status:** 2026-12-05 KST. [V9 SDK별 합성 권한·공유20초 연결](AI_EXTERNAL_RESEARCH_USAGE_V9_SDK_2026-12-05.md) SYNTHETIC_BOUNDARY_VERIFIED / 기본 비활성·운영 승인 false. 정상 11턴 인수는 Eclipse PASS, 작업본은 DRIVER_DEADLINE으로 차단되어 FAIL이며 양쪽 안정적 완료 인증이 아니다.
- **Completed in this session:** 별도 SyntheticSession이 exact frozen memory Lease/Transport/Session을 재사용하고 기존 wire/kind/date 검사 뒤·예약 전에 V9 전체 fresh proof/의미·승인·facts/원본 bytes/lifecycle·단일 합성 owner binding을 매 SDK 재검사한다. 검증 시간도 원래 turn_started+20에 포함하며 예약/DISPATCHED fsync 뒤 frozen allowance를 유지한다. lifecycle mutex가 SDK 수신까지 FINISH/abort 교차를 막고 부분 생성/변조/만료·중복은 재개하지 않는다.
- **Files changed:** 새 Python2·문서1·진행 기록1 총4개. Eclipse 지침·대상 부재/문서 차이를 확인한 뒤 새3개/helper4개·공개 오프라인 audit metadata를 선택 동기화/해시 대조했다. 수정 helper 원본과 최초 오류 로그는 양쪽 target/attempt-initial에, 진행 기록 원본은 Eclipse target/backups에 보존한다. frozen/제품/로컬 설정·실제 승인/준비/증거 수정0이다.
- **Tests run and results:** 양쪽 run_checks.py Python112(기존88+새24) PASS/실패·오류·skip0. 초기 단위 검사의 웹 목적 없는 A1 선택 오류1개와 별도 인수 helper의 fixture 반환값 개수 오류를 수정했고 최초 기록/오프라인 index는 보존했다. mock 없는 fresh 인수: Eclipse NORMAL16발송/16수신/11완료·INCOMPLETE1/0/0·기본/--live 비활성2 PASS. 작업본 NORMAL 첫 시도는2발송/2수신/1완료 후 A3 WEB 전 DRIVER_DEADLINE FAIL, 재시도0·합성 예약0.04 유지·미완 lifecycle 보존; 해당 중단 journal hashchain/후속 발송 부재 재검사 PASS, 별도 INCOMPLETE1/0/0·비활성2 PASS다. boundary checks4 PASS와 정상 인수 FAIL은 별개로 보고한다. Java 제품/전체 Maven·실제 서비스는 실행하지 않았다.
- **Decisions / assumptions verified:** Eclipse NORMAL 전체118385ms는 lifecycle/start/finish 포함이며 턴 지연이 아니다. gate16개4769~6503ms, gate 후 최소잔여7172ms(기존 WEB 답변 reserve5초 제외 시 약2172ms, 이후 fsync/전송 비용 전)다. 작업본 incomplete gate7817ms/잔여12183ms; 정상 실패의 gate별 시간은 프로세스 종료로 보존되지 않아 UNKNOWN이다. cold/실제 provider 여유는 UNVERIFIED, 한도·모델·출력800/분류544·재시도0 유지. prior index176/frozen3940/실제186·기존 합성 증거 보존과 새 final index190/10그룹 fresh proof·동기화는 새 work final-verification에 기록한다. 초기 신규 audit index는 helper 수정 전 기록이며 최종 권위는 offline-index-final이다; 이전 실제/준비 봉인 재사용·재봉인0이다.
- **Open issues / blockers:** 작업본 정상 완료 실패와 검증 시간 변동·실패 gate 시간 미보존을 해결하지 않았다. Java 제품 HTTP/JWT/H2 broker의 V9 SDK 연결·운영 Grant/Session/준비/승인·실제 모델/원문/계정/서비스DB 저장은 미검증·미연결이다. 이전 preflight는 새 V9 namespace를 미검토로 차단하며 수정/재봉인하지 않았다. 실제 비밀/API/TMDB/서비스DB/계정·claim/예약/청구 조회0, 과거0.95/미정산0.89/청구UNKNOWN·currentSpendVerified=false·추가사용/전체반영UNVERIFIED·humanReview=PENDING 유지.
- **Next single feature:** SDK fresh proof를 고정 단계별로 오프라인 계측하고, 공유20초 중단 시에도 원문 없이 제한된 실패 시간 진단을 보존하는 기본 비활성 합성 기능. 권위/판정·한도·재시도 변경이나 실제 실행은 포함하지 않는다.
- **First files to inspect next session:** 새 SDK 모듈/회귀/문서·양쪽 target/external-research-usage-v9-sdk-20261205의 integration 결과/실패 로그/final index/보존 증거/final-verification·V9 lifecycle/semantic 및 frozen allowance/SDK/Lease 경계. 키/계정/청구 정보·직접 실행 불필요. Eclipse F5만 필요하고 backend 재시작 불필요하다.

- **Current phase / status:** 2026-12-05 KST. [V9 읽기 전용 운영 사전점검](AI_EXTERNAL_RESEARCH_USAGE_V9_PREFLIGHT_2026-12-05.md) OFFLINE_PREFLIGHT_VERIFIED / 결과 BLOCKED_NOT_OPERATIONAL. 진단 구현은 완료했으며 운영 준비 완료가 아니다. 기본 CLI 비활성·실행 권한 false다.
- **Completed in this session:** 고정 V9 소스 namespace·이전 index164 pin/전체 fresh proof·frozen3940 무결성을 확인하고 AST/Java 토큰으로 scope/registry-v7/run/command property·class·합성 모드/순서를 대조한다. 운영 constructor/Grant/Session·SDK별 V9 gate/운영 모드 누락을 고정 코드로 보고한다. 준비/읽기승인/유료승인/registry/run/readiness는 lstat만 하고 부재·존재미검증·관측불가를 구분한다. 내용 읽기 helper에도 이 경로와 비밀 설정을 금지했다. 자료를 실행/import/eval하거나 실제 승인·준비 봉인을 만들지 않는다.
- **Files changed:** 새 Python2·문서1·진행 기록1 총4개. Eclipse 대상 지침/차이 확인 후 새3개/helper3·공개 SHA metadata2개를 선택 동기화/해시 대조, 진행 원본은 target 아래 백업한다. 기존 소스/bytecode/준비/소비 상태·모델/출력/예산/재시도 변경0, 설정·실제 승인/증거 내용 복사0이다.
- **Tests run and results:** 양쪽 run_python.py Python88(기존66+새22)/run_inspection.py 읽기전용3사례 PASS·실패/오류/skip0. scope/registry/run/property/class/mode/order·변경/불명/큰 소스·AST 한도·누락/null/falsy/truthy·NaN/Infinity/음수/중복/순서/합계·미검증 존재·canary 비노출·승인/준비/비밀 내용읽기 차단·기본/--live 비활성 포함. 실제 read-only 점검은 양쪽 MATCH_PINNED_SYNTHETIC_ONLY이나 운영 누락5종류와 미래 경로6개 ABSENT·TURN_BUDGET_NOT_PROVEN/EXECUTION_NOT_AUTHORIZED를 반환했다. Java/제품/실제 Session·전체 Maven은 이번에 실행하지 않았다.
- **Decisions / assumptions verified:** 시간은 고정 과거 합성 NORMAL 보고서의 제한 투영뿐이다. 작업본 BEGIN11030/START5419/RUN5423/FINISH5423/전체44435ms, Eclipse11628/5374/5421/6000/45632ms(올림)다. 전체 시간을 턴20초에서 빼지 않고 SDK별 gate/provider latency는 null·cold UNVERIFIED·budget NOT_PROVEN으로 유지한다. proof는 무결성 확인이며 기존 O8.context 6초 통과/새 운영 준비를 대신하지 않는다. baseline6576 중 진행2 외6574·실제186/frozen3940/이전 index76·110·132·164/기존 합성 제품·race·lifecycle490와 새176 SHA 보존/동기화는 새 work final-verification에 기록한다.
- **Open issues / blockers:** 운영 constructor/Grant/Session/SDK별 gate·운영 모드/독립 준비·승인은 여전히 없고 이 기능은 고정 V9 경로만 진단한다. 실제 응답·사용량·11턴/서비스DB 저장·원문/최신 facts·cold 성능/실제20초 응답 여유·전원 손실은 미검증, V8 최초 예외UNKNOWN이다. 실제 비밀/API/TMDB/서비스DB/사용자 계정·claim/예약/청구 조회0. 과거0.95/U0.89/청구UNKNOWN·currentSpendVerified=false·추가사용/전체반영UNVERIFIED·humanReview=PENDING 유지.
- **Next single feature:** V9 SDK별 권한 검증과 공유20초 경계의 배치를 합성 환경에서 검증하는 기본 비활성 연결. 운영 Grant/Session·새 실제 승인/준비 봉인·사전 읽기·유료 실행은 포함하지 않는다.
- **First files to inspect next session:** 이번 문서·새 preflight/검사·양쪽 새 work의 inspection/시간 투영/index/final-verification·V9 lifecycle/semantic·frozen SDK/Lease/turn deadline 경계. 키/계정/청구 정보·직접 실행 불필요. Eclipse F5만 필요하고 backend 재시작 불필요하다.

- **Current phase / status:** 2026-12-05 KST. [V9 합성 driver lifecycle·제품 인수](AI_EXTERNAL_RESEARCH_USAGE_V9_LIFECYCLE_2026-12-05.md) SYNTHETIC_LIFECYCLE_PRODUCT_INTEGRATION_VERIFIED / 기본 비활성. 실제 운영 승인/준비/claim·서비스 실행은 없다.
- **Completed in this session:** 별도 Python Driver가 원래 의미 검증/단일 소비·handoff 뒤 시작 기록을 fsync하고 START/RUN/FINISH마다 전체 fresh proof·증거·시각·identity를 재검증한다. 새 Java가 원래 V9 binding과 단계 간 동일성을 확인한 뒤 합성 제품 callback1회만 시작한다. 고정 COMPLETE/STOPPED 종료 기록·부분 쓰기/만료/변조·프로세스 손실/중복 시작/재진입 차단을 연결했다. frozen private 인수 helper를 그대로 재사용하며 기존 승인/코드/준비·한도/모델/재시도는 바꾸지 않았다.
- **Files changed:** 새 Python2·Java2·문서1·진행 기록1 총6개. Eclipse 대상 지침/차이 확인 후 새5개/helper6·오프라인 SHA metadata2개를 선택 동기화·해시 대조하고 진행 기록 원본은 target 아래 백업한다. 설정·실제 승인/증거 내용 복사0이다.
- **Tests run and results:** 양쪽 run_python.py Python66(기존50+새16), run_java.py Java66(기존57+새9), run_integration.py 통합9 PASS·실패/오류/skip/abort0. 초기 unit16의 case 간 가짜 시각 누적 오류1개를 고친 후 최종 통과했다. 정상 fresh gate→fake SDK/loopback HTTP/JWT/H216수신·11턴·방4/메시지22, A1 incomplete 발송1·수신0·완료0·저장0·usage진단1. RUN 만료/시작 전 변조는 제품0, 프로세스 손실은 PROCESS_LOST/결과UNKNOWN·재개 거부다. 제품 후 FINISH 만료는 기존 합성22메시지를 보존하며 STOPPED로 끝난다. 기본/잘못된 모드3 probe도 통과했다.
- **Decisions / assumptions verified:** 전체 합성 정상 시간은 작업본44.434초/Eclipse45.632초로 시작/종료·fresh proof5회·제품 검사를 포함하며 실제20초 내 응답 여유/cold 안정성 인증이 아니다. V9는 lifecycle 경계만 연결했고 제품 내부 SDK별 permit은 기존 frozen V8 합성 broker다. 메모리 binding16/17과 H2가짜1/2는 별도 계층이다. baseline6005 중 진행2 외6003·실제186·기존 graph3940/후보76/V9 index110/의미132·기존 제품80/race8·새 index164/10그룹·새 합성 증거 SHA와 동기화는 새 work final-verification에 기록한다.
- **Open issues / blockers:** 실제 V9 운영 constructor/Grant/Session/SDK별 gate·독립 운영 준비/승인은 미연결·부재다. 최신 공식 facts/실제 계정·원문·모델 응답/11턴/서비스DB 저장·임의 in-flight 프로세스 손실·전원 손실 영속성은 미검증, V8 최초 내부 예외UNKNOWN이다. 전체 Maven은 실행하지 않았다. 실제 비밀/API/TMDB/서비스DB/사용자 계정·claim/예약/청구 조회0. 과거0.95/U0.89/청구UNKNOWN·currentSpendVerified=false·추가사용/전체반영UNVERIFIED·humanReview=PENDING 유지.
- **Next single feature:** 별도 후계 운영 연결의 준비 누락·scope/registry/launch 모드/검사 순서·시간 비용을 검사하는 기본 비활성 운영 사전점검. 실제 승인/준비 봉인·사전 읽기·유료 실행/소비 상태 재개는 포함하지 않는다.
- **First files to inspect next session:** 이번 문서·새 lifecycle Python/Java/검사·양쪽 새 work의 offline-index/identity/integration/final-verification·합성 시작/종료 및 제품 증거·기존 V9 contract/semantic과 frozen SDK/Lease 경계. 키/계정/청구 정보·직접 실행 불필요. Eclipse F5만 필요하고 backend 재시작 불필요하다.

- **Current phase / status:** 2026-12-05 KST. [V9 의미 검증·합성 단일 소비](AI_EXTERNAL_RESEARCH_USAGE_V9_SEMANTIC_2026-12-05.md) SEMANTIC_SINGLE_CONSUMPTION_OFFLINE_VERIFIED / REVIEW_ONLY. 기본 비활성·운영 실행 권한 없음. 실제 승인/준비/registry 부재를 유지한다.
- **Completed in this session:** V9의 고정26파일·13영수증/4증거 집합과 SHA/원본 승인·owner/시각 순서·공개 catalog/mapping/schema 전후 일치·고정 TMDB3작품·계정/JWT/HTTP 상태·쓰기0을 검증한다. frozen 공개 parser/정책SHA/facts 검증기를 직접 사용하며 기존 scope/승인을 변환하지 않는다. 전체 fresh proof/재캡처 뒤 합성 exclusive mkdir+write/flush/fsync로 소비하고 handoff에서 전체 재검증한다. 빈 폴더·쓰기/fsync 실패도 소비 상태로 유지한다.
- **Files changed:** 새 Python2·문서1·진행 기록1 총4개. Eclipse 지침/차이 확인·새3개/helper7·오프라인 metadata v1/v2 각2개 선택 동기화/SHA, 보완한 새 파일5개와 진행 기록을 target 아래 백업한다. 기존 봉인 소스/bytecode/준비/index/소비 상태·모델/한도/재시도 변경0, 설정·실제 승인·증거 내용 복사0이다.
- **Tests run and results:** 양쪽 run_python.py Python50(새24+기존26), 별도 runner의 Java57, run_integration.py 통합8 PASS·실패/오류/skip/abort0. 재해시한 영수증/작품/계정/JWT/가격·정책/최신성 오류, null/타입/한도·canary·첫 거부·검사 후 변경/만료·부분 소비·write/fsync 실패·재진입·thread 경쟁 포함. 정상 consume/handoff→Java review, 의미 실패/부분 슬롯/소비 후 변조 차단·기본 비활성2 probe·4개 process 소비1승자/3거부 통과. 정상 전체 합성 검사는 작업본16.368초/Eclipse9.548초이며 실제 턴 성능 인증은 아니다.
- **Decisions / assumptions verified:** 추가 검토에서 비문자열 DB column length=null의 정상 허용을 보완하고 회귀를 추가했다. 이번 초기 index/검사 결과와 수정 전 코드·Eclipse 원본5개를 보존하고 새 exclusive v2 index132/8그룹으로 검증했으며 기존 실제 준비를 재봉인하지 않았다. baseline5868 중 진행2 외5866·실제186·기존 graph3940/후보76/V9 index110·이전 합성 제품80·이번 합성 race 증거와 동기화는 새 work final-verification에 기록한다.
- **Open issues / blockers:** 운영 constructor/claim·Session/전체 driver lifecycle·제품 인수는 미연결이다. facts 검사는 고정 계약의 합성 자료 검사이며 최신 공식 요금 조회나 실제 인증을 뜻하지 않는다. cold proof/실제20초 내 응답·전원 손실 영속성/실제 모델·11턴·저장·원문은 미검증, V8 최초 내부 예외UNKNOWN이다. 실제 비밀/API/TMDB/DB/계정·claim/예약/청구 조회0. 과거0.95/U0.89/청구UNKNOWN·currentSpendVerified=false·추가사용/전체반영UNVERIFIED·humanReview=PENDING 유지.
- **Next single feature:** 의미 검증·합성 단일 소비를 전체 driver 시작/중단 lifecycle 및 합성 제품 인수 경로에 연결하는 기본 비활성 통합. 실제 읽기/유료 실행·소비 상태 재개는 포함하지 않는다.
- **First files to inspect next session:** 이번 문서·새 semantic 모듈/검사·양쪽 새 work의 v2 offline-index/identity/integration/process-race/final-verification·기존 V9 binding reader/Java·frozen SDK/Lease/driver. 사용자 키/계정/청구 정보·직접 실행 불필요. Eclipse F5만 필요하며 backend 재시작 불필요하다.

- **Current phase / status:** 2026-12-05 KST. [V9 독립 계약·reader](AI_EXTERNAL_RESEARCH_USAGE_V9_CONTRACT_2026-12-05.md) INDEPENDENT_CONTRACT_READER_OFFLINE_VERIFIED / REVIEW_ONLY. 기본 비활성·실행 권한 없음. 실제 후계 승인/준비/registry를 생성하지 않았다.
- **Completed in this session:** V9 scope·registry-v7·독립 승인/준비 schema와 고정7경로 public reader를 Java V9 결합 경계에 연결했다. 원래 필드를 그대로 대조하고 기존 frozen exact-type/기간/limits·O8 준비·부모186·새 양쪽110파일/6그룹 fresh proof를 유지한다. SHA/중복키/형태·순회 한도·redirect/reparse·파일 ID/mtime·전체 재읽기·만료/단일 관찰/동시 진입/고정 거부 코드·canary 비노출을 검사한다. 기존 봉인 소스/bytecode/소비 상태 수정0이다.
- **Files changed:** 새 Python2·Java2·계약 문서1·진행 기록1 총6개. Eclipse 대상 지침/차이 확인 후 새5개와 target helper6·오프라인 index metadata2를 선택 복사/SHA·동일 검사했다. 진행 기록은 기존 SHA 확인/target 아래 백업 후 동기화한다. 설정·실제 승인·증거 내용 복사0이다.
- **Tests run and results:** 양쪽 run_python.py Python26/ run_java.py Java57(기존39+새18)/ run_integration.py 통합7 PASS·실패/오류/skip/abort0. 정상 가짜 파일→기존 준비/부모/새 proof→stdio Java MATCH_REVIEW_ONLY, V8 승인/후보 해시/검사 중 run 변경 거부·기본 비활성3 probe 포함. 전체 정상 검사 시간은 작업본7.942초/Eclipse4.948초이며 기존6초 checkpoint를 바꾸지 않았다. baseline5795 중 진행2 외5793·실제186·기존 graph3940·이전 후보76/합성 제품 증거·새110 SHA와 선택 동기화는 새 work final-verification에 기록한다.
- **Decisions / assumptions verified:** reader 성공은 Grant/Session/운영 승인이나 readiness 인증이 아니다. 준비 파일은 외부 신뢰 SHA가 필요하고 이번 index는 회귀용 metadata다. canonical 운영 조회 코드는 작성했지만 호출0이며 회귀는 전용 UUID fixture만 읽는다. 부모는 v1/v2/v3/v4/v6·V7/V8 읽기를 포함하고 v5 부재를 유지한다. 실제 비밀/API/TMDB/서비스DB/전용 계정·실제 claim/예약/청구 조회0. 과거0.95/U0.89/청구UNKNOWN·currentSpendVerified=false·추가사용/전체반영UNVERIFIED·humanReview=PENDING 유지.
- **Open issues / blockers:** readiness/facts는 바이트SHA만 대조하며 receipt·계정·작품 사실/최신성/출처의 전체 의미 검증과 새 durable claim·전체 driver는 미연결이다. 실제 승인/준비 파일은 부재·liveReady=false다. cold 준비 proof 안정성과 실제 모델 응답/11턴/저장/원문·V8 최초 예외는 미검증/UNKNOWN이다. 전체 Maven·SDK/제품 합성 통합은 이번에 재실행하지 않았다.
- **Next single feature:** V9 독립 계약에 전체 readiness/facts 의미 검증과 단일 소비 경계를 합성 환경에서 결합한다. 실제 읽기·유료 실행/소비 상태 재개는 포함하지 않는다.
- **First files to inspect next session:** 이번 계약·새 Python/Java/검사·양쪽 새 work의 offline-index/identity/integration/final-verification·기존 G8/O8/A8/S8 readiness/facts 및 단일 소비 경계. 사용자 키/계정/청구 정보·직접 실행 불필요. Eclipse F5만 필요하며 backend 재시작 불필요하다.

- **Current phase / status:** 2026-12-05 KST. [전체 gate 오프라인 결합](AI_EXTERNAL_REGISTRY_GATED_OFFLINE_2026-12-05.md) FULL_GATE_OFFLINE_COMPATIBILITY_VERIFIED. frozen 승인 검증기·부모186·기존/후보 준비 proof를 stdio Java에 결합했다. 실제 후계 승인/준비 봉인은 만들지 않았다.
- **Completed in this session:** 정확한 synthetic Grant/root만 허용하는 adapter가 기존 Grant.validate를 전후 호출하고 양쪽 O8.context·부모186 SHA/종료 체인·후보76/4그룹 fresh proof를 검사한다. Java는 gate4회 ALLOW 없이 시작하지 않고 sequence/digest 변경을 거부한다. 기존 frozen 판정/코드/bytecode/소비 상태·원래6초 checkpoint를 바꾸지 않았다.
- **Files changed:** 새 Python2·Java2·문서1·진행 기록1 총6개. 새 target helper6·경로/SHA metadata2개를 포함해 Eclipse 대상 지침/차이 확인·선택 복사/해시·동일 검사, 진행 원본 백업. 실제 승인/증거 내용·설정 복사0이다.
- **Tests run and results:** 양쪽 Python17/Java39/전체 stdio6사례 PASS·실패/오류/skip/abort0. 승인 bytes/기간/receipt/facts·부모/예산/owner·manifest·proof/sequence/동시 진입·실패 후 재진입·canary 차단 포함. 전체 gate→합성 정상16수신/11턴/22메시지, incomplete 발송1/수신0/저장0·진단1. 승인 만료/후보·부모·준비 변조는 해당 단계에서 시작0이다. baseline5715 중 진행2 외5713·실제186·기존 graph3940·후보76 SHA와 동기화는 새 work final-verification에 기록한다.
- **Decisions / assumptions verified:** gate는 frozen 합성 검증기를 실제 호출하지만 원래 V8 schema의 호환성 검사다. 부모186은 기존156+V8실제30을 추가 proof로 결합하며 새 실제 scope/승인을 발급하지 않는다. test projection과 실제 원본을 구분하고 Java 최외곽 syntheticOnly=true/operationallyApproved=false를 유지한다. 실제 secret/API/TMDB/서비스DB/전용 계정·새 실제 claim/예약/청구 조회0. 과거0.95/U0.89/새 실제예약0.00/청구UNKNOWN·확인/추가사용 상태는 유지한다.
- **Open issues / blockers:** 초기 준비 단계는 약6.14초에 거부됐고 내부 원인 코드 미보존으로 정확한 조건은 확정하지 않는다. fresh 사전검사 후 정상 및 최종 묶음 PASS, cache/한도 완화0이나 cold 성능 안정성은 미인증이다. 새 실제 후계 계약/reader/준비는 미연결이고 실제 응답·11턴/저장/원문·V8 최초 예외는 미검증/UNKNOWN이다.
- **Next single feature:** 새 후계의 독립 scope/registry·승인/준비 계약과 reader를 경계에 연결하는 기본 비활성 운영 준비. 소비 상태 재개/기존 승인 전용·실제 읽기/유료 실행은 포함하지 않는다.
- **First files to inspect next session:** 이번 문서·새 gate/stdio Java/검사·양쪽 새 work의 candidate-proof/parent-actual-186/integration/final-verification·기존 G8/O8/A8/S8와 경계. 사용자 키/계정/청구 정보·직접 실행 불필요. Eclipse F5만 필요하고 backend 재시작 불필요하다.

- **Current phase / status:** 2026-12-05 KST. [후계 연결층 오프라인 통합](AI_EXTERNAL_REGISTRY_BOUND_DRIVER_2026-12-05.md) OFFLINE_CONNECTED_CANDIDATE_VERIFIED. 명령→Java→결합 검증→합성 제품 인수 경로를 연결했고 운영 gate/reader는 미연결이다.
- **Completed in this session:** 별도 Python 명령이 후보 계약을 대조하고 합성 전용 property/class만 생성한다. 새 Java 실행층이 gate→snapshot/hello→기존 verify→재조회/동일성→gate→시작을 호출한다. 첫 실패 전파·중복 진입/변경 차단을 구현했다. 후속 시작에 봉인 합성 test helper를 연결해 실제 SDK/HTTP/JWT/H2 경로도 검사했다. 소비 V8 소스는 여전히 명령 전 v5/v6 불일치로 거부한다.
- **Files changed:** 새 Python2·Java3·문서1·진행 기록1 총7개. 검사 helper5개는 새 target에만 둔다. Eclipse 대상 지침/차이 확인·진행 원본 백업·선택 복사/SHA 후 동일 검사. 기존 경계·봉인 소스/bytecode/준비/index/계약/정책·실제 증거/설정 변경0, 실제 승인/증거 복사0이다.
- **Tests run and results:** 양쪽 Python28(새13+기존15)/Java34(기존 경계16+실행층15+제품3) PASS·실패/오류/skip/abort0. Python→JVM probe20, 동시2진입1승자, gate/결합 변조·재조회/첫 거부·canary 검사 포함. 합성 정상16수신/11턴/22메시지, A1 incomplete 발송1/수신0/저장0·진단1, gate 실패 시 제품 시작0. 초기 Windows audit 직렬화 차단을 고쳤고 HttpClient sandbox IO 실패 뒤 loopback 승격 검사 PASS. baseline5622 중 진행2 외5620·실제186·준비 graph3940 SHA와 동기화는 새 work final-verification에 기록한다.
- **Decisions / assumptions verified:** 새 CLI는 memory ports만 제공하고 gate는 합성 callback이다. 제품 adapter는 봉인 private test helper를 reflection으로 재사용하며 기존 코드를 수정하지 않는다. 메모리16/17 결합과 H2 합성1/2 계정은 별도 검사다. 원본 승인/해시/기간/부모/예산 gate와 실제 durable claim을 대체하지 않는다. 과거0.95/U0.89/새 실제예약0.00/청구UNKNOWN·currentSpendVerified=false·추가사용/전체반영UNVERIFIED·humanReview=PENDING 유지.
- **Open issues / blockers:** 새 연결층은 전체 운영 gate/실제 reader에 미연결·새 후계 준비 미봉인이다. 실제 API/서비스DB/전용 계정/비밀 loader/claim·예약/청구 조회0. 실제 모델 응답/사용량·11턴/저장/원문 및 V8 최초 내부 예외는 미검증/UNKNOWN이다. 소비 상태 재개·기존 승인 전용0이다.
- **Next single feature:** 별도 후계의 전체 승인·부모186·준비 gate를 새 연결층에 결합하는 오프라인 검증. 모델/출력/예산/재시도 유지, 실제 읽기·유료 실행은 포함하지 않는다.
- **First files to inspect next session:** 이번 문서·새 Python/Java 실행층/검사·양쪽 새 work 결과/product-runs/final-verification·기존 경계와 G8/A8/S8 전체 gate. 사용자 키/계정/청구 정보·직접 실행 불필요. Eclipse F5만 필요하고 backend 재시작 불필요하다.

- **Current phase / status:** 2026-12-05 KST. [운영 registry 결합 오프라인 경계](AI_EXTERNAL_REGISTRY_BINDING_OFFLINE_2026-12-05.md) OFFLINE_BOUNDARY_VERIFIED_NOT_CONNECTED. 실제 서비스 없는 별도 경계·회귀를 완료했으며 소비 V8는 그대로다.
- **Completed in this session:** Python AST/제한된 Java 경로 인식기가 실제 봉인 V8의 v5/v6 불일치를 탐지한다. Java 순수 verify가 고정 경로·claim/run/hello projection·상태/타입/계정/scope/launch/승인SHA/소유자와 첫 거부 순서를 검증한다. 합성 운영 형태를 직접 전달해 offline=true 우회 없이 경계 자체를 검사했다. 운영 reader/호출부·새 후계 준비는 추가하지 않았다.
- **Files changed:** 새 Python2·Java2·문서1·진행 기록1 총6개. Eclipse 대상 지침/차이 확인·진행 원본 백업·선택 복사/SHA와 양쪽 검사 수행. helper2개는 별도 target에만 복사하며 실제 승인/증거·설정은 복사하지 않는다. 봉인 코드/bytecode/준비/index/계약/정책 변경0이다.
- **Tests run and results:** 양쪽 Python15/Java16 PASS·실패/오류/skip/abort0. 정상/이전·누락·변조/형태·타입/첫 거부/입력 불변/canary 비노출·소스 계산식/중복/주석/한도 차단 포함. Python 외부 audit 차단, Java JUnit+새 클래스만 별도 컴파일/최소 OS 환경 실행. baseline5582 중 진행2 외5580·기존 실제186·준비 graph3940 SHA 보존과 선택 동기화는 새 work의 final-verification에 기록한다. 전체 Maven·기존 소비 전 gate 회귀·실제 서비스는 실행하지 않았다.
- **Decisions / assumptions verified:** MATCH_CONTRACT_ONLY는 승인이나 live readiness가 아니다. projection 결합은 원본 승인/해시/기간/부모/예산 gate를 대체하지 않는다. 실제 V8 판정 REGISTRY_PATH_MISMATCH, 메모리 경로 대조만 MATCH. 실제 첫 예외는 여전히 UNKNOWN이다. 과거0.95/U0.89/이번 예약0.00/청구UNKNOWN·currentSpendVerified=false·추가사용/전체반영UNVERIFIED·humanReview=PENDING 유지.
- **Open issues / blockers:** 새 경계는 운영 실행기에 미연결이다. 소비 V8 결함은 보존했고 재실행/재봉인하지 않았다. 실제 모델 응답/사용량 계약·11턴/저장/원문은 미검증이다. 비밀 loader/API/DB/TMDB/claim·예약/청구 조회0이다.
- **Next single feature:** 새 순수 경계를 사용하는 별도 후계 실행기의 오프라인 연결과 통합 회귀. 기존 전체 gate 유지, 소비 상태 수정/재개·새 실제 읽기/유료 실행은 포함하지 않는다.
- **First files to inspect next session:** 이번 문서·새 Python/Java 경계와 검사·양쪽 새 work의 결과/무결성·봉인 V8 Bridge/G8/A8/S8 결합. 사용자 키/계정/청구 정보·직접 실행 불필요. Eclipse F5만 필요하고 backend 재시작 불필요하다.

- **Current phase / status:** 2026-12-05 KST. [V8 실제 실행 결과](AI_EXTERNAL_RESEARCH_USAGE_V8_RUN_2026-12-05.md) 사전 읽기 PASS / 유료 발송 전 STOPPED_NO_RESUME. 실제 OpenAI0·예약0·완료 턴0이며 전체 동작 검증은 미완료다.
- **Completed in this session:** 명시적 V8 사전 읽기+조건부 유료1회 승인으로 TMDB4/공개 SQL2·전용 계정16/17 HTTP5·JWT/권한을 확인했다. 현재 공식 facts/해시를 대조하고 registry-v6를1회 소비했으나 Java 활성화가 고정 오류로 중단됐다. 운영 Bridge의 registry-v5 잔존 참조를 소스·양쪽 봉인 bytecode에서 확인했다. 실제 최초 내부 예외는 숨김 처리로 관측 불가다.
- **Files changed:** 새 검토/결과 문서와 이 기록3개. 실행 operator·승인/검토/실제 증거·감사는 source target에 별도 보관한다. 봉인 코드/검사/bytecode/준비/index/계약/정책 변경0. 결과 문서·진행 기록2개를 Eclipse 대상 차이 확인·백업·선택 복사/SHA·링크 검증하며 실제 승인/증거·설정 복사0이다.
- **Tests run and results:** operator 기본 차단9사례 PASS 후 실제 읽기4/2/5 PASS. 실제 Java APPROVED ACK·driver-start·journal3행 체인/소유자·종료/0발송/0예약·registry 경로 결함 등 독립 오프라인26항목 PASS(외부 audit 차단). 이전 실제156/준비 graph3940·baseline5347 중 진행2 외5345 SHA 보존. 새 실제30파일(읽기22+유료8) SHA를 추가 보존한다. 이전 Python185/Java14/명령4/변조25 PASS는 보존하나 합성 Bridge의 offline=true가 운영 binding 분기를 놓쳤다. 소비 전 조건 회귀/전체 Maven/추가 실제 호출은 재실행하지 않았다.
- **Decisions / assumptions verified:** journal CLAIMED→BOUND_V8_PROTOCOL→DRIVER_STOPPED_REVIEW_REQUIRED, permit/dispatch/receive/턴0. v5 부재/v6 존재와 코드상 run/앱/방 생성 전 실패 장벽을 확인했고 추가 DB 조회는 하지 않았다. 과거0.95/U0.89/이번 예약0.00/청구UNKNOWN·currentSpendVerified=false·추가사용/전체반영UNVERIFIED·humanReview=PENDING 유지. 청구 재질문/조회·재시도·소비 상태 삭제/재개·제한 변경0이다.
- **Open issues / blockers:** Java 유료 경로의 v5 참조는 확정 결함이며 수정하지 않았다. 실제 첫 예외는 UNKNOWN, 실제 응답/사용량 계약·11턴/저장/원문·모델 접근 가능성은 미검증이다. 이번 승인은 소비됐고 다른 후계에 전용하지 않는다. V5 첫 거부/status·V6 원격 결과UNKNOWN 유지.
- **Next single feature:** 운영 registry 결합을 실제 서비스 없이 검사하는 별도 오프라인 경계·회귀. registry 경로 일치와 정상/이전/누락/binding 변조·Java 운영 분기를 합성 검증한다. 소비 V8 재봉인·재개/새 유료 실행은 포함하지 않는다.
- **First files to inspect next session:** 이번 결과·post-run-verification/actual-v8-files/final-verification·Java Bridge의 registry-v5 참조·G8.REGISTRY/A8.driver_grant/S8. 사용자 키/계정/청구 정보·실행 명령 불필요. Eclipse F5만 필요하고 backend 재시작 불필요하다.

- **Current phase / status:** 2026-12-05 KST. [V8 실제 검증 범위 검토](AI_EXTERNAL_RESEARCH_USAGE_V8_LIVE_REVIEW_2026-12-05.md) REVIEW_READY_NOT_APPROVED. 다음 실제 검증을 준비했으나 새 범위 승인 전이며 실제 조회/claim/예약0이다.
- **Completed in this session:** 현재 양쪽 V8 전체 context·준비 SHA c005b8b8…/062570bc…·부모156/정책U0.89·새 실제 경로 부재를 다시 확인했다. canonical 전용 operator가 새 범위 답변·승인 receipt SHA/30분/준비/계약/부모/정책·읽기 후 facts 검토 결합 없이는 진입하지 않도록 준비했다. 읽기4/2/5 통과 뒤 조건부 유료1회라는 구체적 범위를 작성했다.
- **Files changed:** 새 검토 문서와 이 기록2개만 저장소 변경. source의 별도 live-review target에 비활성 operator/해시 검증을 추가했다. 봉인 코드/Java/준비/index/정책 변경0. 문서2개를 Eclipse 대상 차이 확인·진행 원본 백업·선택 동기화/해시·링크 검증하며 실제 승인/증거/비밀은 복사하지 않는다.
- **Tests run and results:** operator 기본 비활성/승인 누락·old scope/pins·명시성·만료·schema 차단9사례 PASS·실제 진입 trap0, socket/winreg/process audit 차단. 정상 문서는 메모리 전용 합성이고 실제 승인 파일 생성0이다. 기존 Python185/Java14/명령4/변조25 통과는 현재 불변 입력으로 보존했으며 이번에 재실행하지 않았다. 현재 전체 graph/context와5347 baseline·양쪽 준비/기존 실제156 보존·문서 동기화는 live-review의 preapproval-verification/sync-receipt/final-verification에 기록한다.
- **Decisions / assumptions verified:** 모델/출력/20초/예산/재시도0·기존 승인 소비 유지. 과거0.95/U0.89/청구UNKNOWN/currentSpendVerified=false·추가사용/전체반영UNVERIFIED/humanReview=PENDING 유지. 청구 재질문/조회·비밀 loader·실제 API/TMDB/계정/서비스DB 조회·새 실제 승인/읽기/paid claim/예약0, 최신 공식 facts는 실제 읽기 통과 후에만 검토하며 예시 facts를 생성하지 않았다.
- **Open issues / blockers:** 실제 V8 계정/AI/전체11턴/저장·원문 지지는 미검증이다. 이전 조건부 승인은 소비된 V7 읽기 범위이고 이번 V8/registry-v6/부모156에 전용하지 않는다. 새 범위 승인 전에는 실제 작업을 시작하지 않는다. V5 첫 거부/status·V6 원격 결과 UNKNOWN 유지.
- **Next single feature:** 새 구체적 승인 후 V8 실제 사전 읽기→현재 공식 facts/해시 검토→조건 충족 시 승인된 유료1회·원문/저장 결과 검증. 실패/만료 시 삭제·재개·추가 호출하지 않는다.
- **First files to inspect next session:** 이번 검토 문서·구체적 사용자 승인 답변·run_reviewed.py/operator-wrapper-proof/preapproval-context·양쪽 prepared와 G8/O8/A8/S8·부모156/U0.89. 키/계정/청구 확인·backend 재시작 불필요, 승인/보류 답변만 필요하다.

- **Current phase / status:** 2026-12-04 KST. [V8 실행기·준비 연결](AI_EXTERNAL_RESEARCH_USAGE_V8_CONNECTION_2026-12-04.md) OFFLINE_SUCCESSOR_PREPARED_NOT_APPROVED. 새 실행기에 명령 모듈을 연결하고 양쪽 준비/변조/시간 검증까지 완료했다. 실제 읽기·계정·AI 실행은 하지 않았다.
- **Completed in this session:** 별도 G8/O8/A8/S8·Java V8 driver/test가 공통 successor_command의 v8.run/클래스 쌍을 사용한다. Java 고정 모드 ACK가 없으면 종료0도 거부한다. 새 부모156에 실패한 V7 읽기14·exact group/승인 결합을 추가했고 U0.89 정책은 기존 파일 그대로 사용한다. 제안 registry-v6/새 V8 read·paid 경로는 부재, v5도 생성0이다. 기존 V7 오류/소비/준비를 수정·재개하지 않았다.
- **Files changed:** 신규 소스/검사/계약10개(Python7·Java2·문서1), 기존 공통 명령 모듈·진행 기록2 수정, 저장소12개. helper8·해시 metadata3·새 index를 포함한24입력의 선택 동기화/동일성 검사를 수행하고 덮어쓴 공통모듈·진행 원본과 봉인 전 수정 파일을 실행본 target/backups에 보관한다. 실제 승인/증거 내용·설정 값 복사0이다.
- **Tests run and results:** 작업본/Eclipse 각각 최종 Python185/Java14/실제 A8.run_driver→Java 명령 probe4 PASS·실패/오류/skip0, 합성 read/paid 각각4프로세스 중1성공/3거부·가상변조25종 거부 PASS. 실제 진입 trap0/서비스 audit 차단. 합성 app/SDK/JWT/HTTP/H2 정상11턴·16수신·22메시지와 거부/저장/권한 회귀를 유지했다. 전체 prepared gate 작업본4.090/4.104초·Eclipse3.137/3.152초, 같은 비용을 적용한 합성 SDK 잔여11.792/13.696초 PASS(기존20초/6초 checkpoint 유지). 최초 Java sandbox loopback 실패·재사용 정책의 fixture 중복 해시·역사 경로43개 표기 거부는 봉인 전에 해결하고 초기 결과를 보존했다. 원래 메타데이터/SHA는 그대로이며 새 graph에서만 경로 표기를 정규화하고 별칭 중복을 거부한다. 전체 Maven/다운로드/기존 실행물 재컴파일0. 명령/양쪽 결과는 target/external-research-usage-v8-work-20261204 참조.
- **Decisions / assumptions verified:** 새 prepared SHA 작업본 c005b8b8…/Eclipse062570bc…, graph3940파일/30집합·index126e6f03…; status=PREPARED_NOT_APPROVED/liveReady=false/paidExecutionApproved=false. 기존5271 baseline 중 공통모듈/진행 양쪽4 외5267·실제156·기존350 Java씩·모든 기존 준비/bytecode 보존은 final-verification으로 확인한다. 새 driver8/app221/test506 bytes는 양쪽 같다. 과거0.95/U0.89/청구UNKNOWN/currentSpendVerified=false·추가사용/전체반영UNVERIFIED/humanReview=PENDING·모델/출력/예산/재시도0 유지·청구 재질문/조회0이다.
- **Open issues / blockers:** 오프라인 실행기/준비 연결은 완료했으나 실제 V8 계정 인증·OpenAI 응답/사용량·전체11턴/저장/원문 지지는 미검증이다. 명령 probe는 비canonical 경로와 공개 환경으로 강제하며 route/artifact precheck만 mock한다. 실제 준비/변조/시간 검사에는 mock을 쓰지 않는다. 모드 ACK나 합성 통과는 실운영 성공·원격 취소·실제 청구 인증이 아니다. V5 첫 거부/status·V6 원격 결과 UNKNOWN, V7 읽기 소비/유료 미실행 상태 유지.
- **Next single feature:** 새 구체적 승인 후에만 V8 사전 읽기→최신 공식 facts 검토→조건 충족 시 유료1회의 실제 검증과 결과 분석. 새 실패/만료도 삭제·재개·자동 재시도하지 않는다. 이번 작업에는 실제 승인/조회/claim/예약을 포함하지 않았다.
- **First files to inspect next session:** 이번 계약·G8/O8/A8/S8·공통 successor_command/Java V8 main·양쪽 prepared/performance-acceptance/preparation-proof/final-verification·부모156과 U0.89 정책. 현재 키/계정/청구 확인·backend 재시작 불필요, Eclipse F5만 필요하다.

- **Current phase / status:** 2026-12-04 KST. [JVM 옵션 연결부와 실제 Java 경계 회귀](AI_DRIVER_LAUNCH_CONTRACT_2026-12-04.md) OFFLINE_LAUNCH_COMPONENT_VERIFIED. 명령 생성/모드 전달 검증 완료, 기존 운영 실행기 미교체·새 실제 준비/실행 없음.
- **Completed in this session:** 별도 순수 command가 올바른 v7.run과 실제 Java 클래스 쌍을 고정한다. 허용 모드2개/argv·경로 검증·고정 오류/기본 비활성을 구현했다. 새 명령으로 봉인 Java main을 임시 작업 폴더에서 실행해 두 모드 인식→계정 처리 전 canonical 가드 거부를 확인했고, 예전 v6.run의 비활성 종료를 재현했다. 기존 봉인 A7의 오류는 역사 상태로 보존했다.
- **Files changed:** 신규 명령 모듈·13개 검사·구현 문서와 이 기록4개, offline helper1개를 Eclipse 선택 동기화. 기존 진행 원본은 실행본 target/backups에 백업·양쪽 SHA 대조. 기존 frozen/준비/index/Java/설정 변경0·실제 승인/증거·비밀 복사0이다.
- **Tests run and results:** 작업본/Eclipse 각각 13/13 PASS·실패/오류/skip0, 각 Java17 실제 main probe6개. 공개 실행 의존성 SHA/집합·소스의 가드 순서·실제 모드 전달/잘못된 옵션/누락·환경 canary·순수 함수 IO0/고정 오류를 검증했다. audit/trap 실제 진입0·계정/DB/API/claim/예약0. 초기 Windows audit 인수·HotSpot 빈 임시 디렉터리 fixture 오류는 수정하고 로그 보존. 전체 Maven/컴파일/다운로드/기존 봉인414 회귀 재실행0. 명령/양쪽 결과·동기화/5263 baseline 중 진행2 외5261·실제156·350 Java/기존 준비 보존은 target/external-driver-launch-contract-20261204의 regression/sync-receipt/final-verification 참조.
- **Decisions / assumptions verified:** Java 모드 인식과 private loader 이전 차단만 검증했으며 실제 계정 인증·OpenAI/전체11턴/저장·원문 성공을 뜻하지 않는다. 새 모듈은 명령 튜플만 반환하고 운영 진입/승인/비밀 조회가 없다. 과거 확인0.95/U0.89/청구UNKNOWN/currentSpendVerified=false·추가사용/전체반영UNVERIFIED/humanReview=PENDING·모델/출력/20초/재시도0 유지, 청구 재질문/조회0이다.
- **Open issues / blockers:** 새 연결부는 기존 봉인 실행기에 접속하지 않았다. 결함 있는 소비 V7를 고치거나 재개하지 않으므로 별도 후계 실행기·준비 결합이 필요하다. 실제 계정/AI/저장/원문·V5 첫 거부/status·V6 원격 결과는 미검증/UNKNOWN 유지.
- **Next single feature:** 이 검증된 연결부를 사용하는 별도 후계 실행기와 준비 검증의 오프라인 연결. 기존 소비 상태/준비를 재사용·재봉인하거나 실제 읽기/유료 실행하지 않는다.
- **First files to inspect next session:** 이번 문서·새 command/13검사·양쪽 regression/final-verification·봉인 A7.run_driver/G7/O7/S7/Java main·실제156 증거 식별. 키/계정/청구 확인·backend 재시작 불필요, Eclipse F5만 필요하다.

- **Current phase / status:** 2026-12-04 KST. [V7 실제 사전 읽기 결과](AI_EXTERNAL_RESEARCH_USAGE_V7_RUN_2026-12-04.md) STOPPED_NO_RETRY/유료 미실행. 구체적 V7 읽기+조건부 유료1회 승인 뒤 읽기1회가 계정 Java 모드 비활성으로 중단됐다.
- **Completed in this session:** 실제 TMDB4·공개 SQL READ ONLY2배치/전후 사실 동일을 확인했다. Python run_driver가 v6.run을 전달하고 새 Java main은 v7.run을 읽는 구현 오류를 확정했다. 실제 계정 검사/HTTP0·readiness/facts 미생성으로 유료 조건을 닫았으며 OpenAI/유료 claim·예약/방·메시지0이다. 소비된 읽기와 봉인 소스/준비는 고치거나 재개하지 않았다.
- **Files changed:** 새 결과 문서와 이 기록2개. 구현/검사/frozen/bytecode/index/설정 수정0. 진단·SHA/검증 결과만 source V7 work에 추가. 문서2개는 Eclipse 대상 차이 확인·진행 원본 백업 후 선택 동기화/해시 대조하며 실제 승인·읽기 내용·비밀은 복사하지 않는다.
- **Tests run and results:** 실제 명령 생성 함수의 두 모드 subprocess 캡처에서 옵션 불일치2건을 재현(프로세스·서비스·claim·예약0). 기존 양쪽 Python414/Java14/변조25 통과는 보존하지만 운영 Python→Java 옵션 경로 누락을 인정하며 전체 실운영 인증이 아니다. 실제 읽기 claim/승인 bytes·TMDB4/SQL2 receipt·공개 사실/STOPPED·계정 미실행·paid 부재/새 읽기14파일 SHA 검증 PASS. 새 공개 공식 요금/모델 문서 열람은 고정 계약과 일치, billing 조회0. 기존 실제142·4981 baseline 중 진행2 외4979·양쪽 준비/350 Java 보존과 문서 동기화는 post-readonly-final-verification에 기록한다. 소비 전 경로 부재를 전제로 한 봉인 회귀/전체 Maven/추가 실제 호출은 재실행하지 않았다.
- **Decisions / assumptions verified:** 과거 확인0.95/미정산0.89/이번 새 유료예약0.00/청구UNKNOWN/currentSpendVerified=false·추가사용/전체반영UNVERIFIED/humanReview=PENDING 유지. 신규 읽기13+승인1=14파일 보존. 최초 Java DISABLED 코드0 뒤 account-report 부재로 수집 중단. 원래 모델/출력800·분류544/20초/900초/재시도0 유지·응답 보정0이다.
- **Open issues / blockers:** 이번 V7는 실제 준비 전체 완료가 아니다. 계정/권한·OpenAI 응답/사용량·전체11턴/원문/저장은 미검증이며 옵션 오류 때문에 해당 실행물은 재사용하지 않는다. 기존 V5 첫 거부/status·V6 원격 결과/청구 UNKNOWN 유지. 이번 조건부 승인을 다른 후계/변경 실행물에 전용하지 않는다.
- **Next single feature:** 기존 봉인물을 보존한 새 후계의 JVM 옵션 연결 수정과 실제 명령 생성 경로를 포함한 오프라인 회귀. 또 다른 실제 읽기/유료 실행은 이번 작업에 포함하지 않는다.
- **First files to inspect next session:** 이번 결과 문서·launch-contract-audit/post-readonly-verification/final-verification·A7.run_driver·Java V7 main·기존 activation/Java 검사에서 명령 경로 누락. 사용자 키/계정/청구 확인·backend 재시작 불필요, Eclipse F5만 필요하다.

- **Current phase / status:** 2026-12-03 KST. [V7 별도 재실행 준비](AI_EXTERNAL_RESEARCH_USAGE_V7_RETRY_2026-12-03.md) PREPARED_NOT_APPROVED/liveReady=false/paidExecutionApproved=false. 사용자 “재시도” 요청에 기존 v4를 재개하지 않고, 시간 비용 검증을 보완한 새 V7/v5 후계 실행물을 준비했다. 아직 실제 재발송0이다.
- **Completed in this session:** V6 실제 잔여4.485초를 공유 마감 회귀에 추가했다. cProfile의 O6.artifacts20.667초 중 경로 검증 누적16.697초를 관측했고 반복 OS 조회를 줄이는 fresh proof를 별도 구현했다. 호출마다 모든 파일 bytes를 새 SHA·정확한 집합 전후 열거·component lstat 전후·canonical 부모/실제 leaf 이름으로 검증하며 호출 간 캐시0이다. 기존 권위가 통과한 입력을 포괄하고 최종 준비 전 기존 권위를 재실행했다. 새 scope/부모4·U0.89/단일 v5/새 승인/공통SDK/Java driver를 격리 구현했으며 frozen 파일/판정·모델/출력/20초/재시도0은 유지했다.
- **Files changed:** 신규 소스/검사/계약13개(Python10·Java2·문서1)와 이 기록,14개. helper7·해시 metadata/별도 정책5를 포함해26개를 Eclipse에 선택 동기화하고 진행 원본1개를 target 아래 백업·해시 검증했다. canonical 전용 비활성 operator wrapper는 source work에만 둔다. 실제 증거 내용·승인·설정 값을 실행본에 복사하지 않았다. 원래 두 설정 파일은 inherited proof와 같은 opaque SHA만 대조했고 값 파싱/키 해결0이다.
- **Tests run and results:** 양쪽 Python414 PASS(기존287+V7/시간/graph127), 격리 Java14/14 PASS·실패/오류/skip0. 실제 진입점 trap0/서비스 audit 차단, 새 합성 read/paid process 각각4중1성공/3거부, 양쪽 준비 가상변조25종 거부 PASS. 전체 prepared context 측정은 작업본3.984/3.947초·Eclipse3.050/3.052초, 동일 비용을 적용한 frozen SDK의 전송 잔여12.031/13.896초 PASS(원래20초 재설정0). Java 최초 sandbox loopback 권한 실패는 보존하고 로컬 합성 권한으로 해결했다. app221/test506/새driver8 SHA 일치, baseline4981 중 진행2 외4979·기존실제142·v1~v4·양쪽 기존 준비/소스/bytecode 보존을 V7 work final-verification에 기록한다.
- **Decisions / assumptions verified:** 실제성공 보장이 아니라 현실적 검증 비용/공유 마감·단일 소비·변조 검사를 보완한 준비다. 새 read/paid 승인·readiness/facts·v5/실제 claim/예약/새방·외부 조회0, operator wrapper 기본 비활성/승인 누락 차단3사례 PASS다. 기존 확인0.95·기존U0.87/새 V6예약0.02는 불변으로 두고 별도 파생 정책이U0.89를 결합했다. 청구UNKNOWN/currentSpendVerified=false·추가사용/전체반영UNVERIFIED·humanReview=PENDING, 청구 재질문/조회0이다.
- **Open issues / blockers:** 실제재실행은 아직 하지 않았다. 새 gate의6초 checkpoint는 실패를 닫는 경계이며 OS 호출 지연/실제 API·전체11턴 성공을 인증하지 않는다. 새 graph는 더 빠른 방식으로 같은 bytes/필수 집합을 검증하나 실제 응답/사용량·분류·저장·원문 전체 성공은 미검증이다. 과거 V5 첫 USAGE_CONTRACT/status 및 V6 원격 최종결과/청구는 UNKNOWN이다. v4는영구소비로 보존했다.
- **Next single feature:** 구체적 V7 사전 읽기와 조건부 유료1회의 승인을 받은 뒤에만 새 read4/2/5→현재 공식요금/새facts 검토→일치 시 v5/새할당1.50(내부최대1.37)/SDK최대16·새방4/메시지22·TMDB제품33/공식4/수동URL15의 실제1회·원문 대조를 진행한다. 어느 실패/만료도 삭제·재개·자동 재시도/repin으로 우회하지 않는다.
- **First files to inspect next session:** 구체적 조건부 실행 승인 답변·이번 V7 계약·양쪽 prepared(f145c0cb…/707237b7…)·performance-acceptance/preparation-proof/final-verification·source work run_retry.py·G7/O7/A7/S7와 새 시간·fresh graph 회귀. 현재 필요한 것은 범위 승인/보류뿐이며 키/계정/청구 재확인·기존 backend 재시작은 필요 없다.

- **Current phase / status:** 2026-12-03 KST. [V6 실제 유료1회 결과](AI_EXTERNAL_RESEARCH_USAGE_V6_RUN_2026-12-03.md) STOPPED_NO_RESUME/REMOTE_OUTCOME_UNKNOWN. 구체적 유료 범위에 “명시한 범위로 실제 유료 1회 승인” 답변 후 실행1회, A1 응답 헤더 TIMEOUT으로 중단했다. “작업 재개”에는 기존 종료 결과만 확인했고 실제 재실행0이다.
- **Completed in this session:** 사전 읽기 TMDB4/공개SQL2배치/계정HTTP5·JWT/권한 PASS 후 새 v4/paid/owner·launch·승인 bytes·driver-start를 결합했다. 실제 A1 CLASSIFY1 예약/DISPATCHED 뒤 HEADERS/TIMEOUT, httpStatus=null·usage미관측·RECEIVED0/완료0/후속0이다. Java finally JDBC 관측에서 신규방4개·각 메시지0을 확인했다. 안전 전송 진단과 원장8행 chain/sequence/단일 소비·중단 표식을 검증했다.
- **Files changed:** 이번 흐름의 신규 검토/읽기/유료 결과 문서3개와 진행 기록,총4개. 준비/소스/bytecode/설정은 변경하지 않았다. 실행 wrapper2·분석/검증은 target/external-research-usage-v6-live-review-20261203에만 추가했다. 마지막 결과 문서/진행2개는 Eclipse에 선택 동기화하고 기존 진행을 after-paid-backups에 백업·해시 대조했다. 실제 승인/원장/증거·비밀은 실행본에 복사하지 않았다.
- **Tests run and results:** 실제 사전 읽기 PASS. 유료 실행 FAIL: 전송 budget4485ms/elapsed4492ms/remaining0, FAILED/TIMEOUT/HEADERS/clockVALID. 사용량·분류 진단0(검사 전 중단), 유료TMDB제품/공식/수동원문0. old107/10폴더·read22·paid13 SHA와 owner/launch/승인·원장 chain·baseline4943 중 진행2 외4941·양쪽 준비 보존을 post-paid-final-verification에 기록한다. 기존 Python287/Java14는 앞선 결과이며 이번 실험에서 재실행하지 않았다. 실행 JVM/프로세스는 종료했고 사용자 backend 재시작0이다.
- **Decisions / assumptions verified:** 기존 $0.95/미정산$0.87 정책은 불변, 이번 새 예약$0.02를 별도로 보존해 합산예약$0.89·실제청구UNKNOWN/currentSpendVerified=false·추가사용/전체반영UNVERIFIED/humanReview=PENDING이다. 미발송/미과금/환급으로 단정하지 않고 청구 조회·재질문0이다. v4는 CONSUMED_NO_RESUME, 승인/읽기/paid 삭제·재개·재시도·새 경로 우회0이다. 모델/출력/20초/예산/재시도 변경0이다.
- **Open issues / blockers:** 이번 실패는 응답 헤더 대기 timeout이며 HTTP status·응답/usage·원격 최종 결과·청구는 미관측이다. 공유20초 중 전송 전 약15.5초 사용은 잔여 budget에서의 추론이며 단계별 독립 시간/각 원인 분해는 미검증이다. 이전 공개 검증17.750/18.321초를 이번 턴의 실제 span으로 치환하지 않는다. 실제11턴/웹5원문/저장 성공과 과거 V5 A1 첫 USAGE_CONTRACT 조건/status도 미검증/UNKNOWN이다.
- **Next single feature:** 실제 연결 없이 전송 전 pin/승인 검증 비용과 공유20초 잔여 예산의 오프라인 시간 분석·회귀를 구현한다. 중복 해시 검증 그래프·bounded 단계 메타데이터와 현실적 시간 소모를 검사하되 frozen 권위·신선도/핀·첫 순서·단일 소비/기존 마감을 유지한다. 이번 소비 승인/v4로 실제 재실행하지 않으며 별도 후계 검토/승인 전 유료 호출을 추가하지 않는다.
- **First files to inspect next session:** 이번 유료 결과 문서·paid-outcome-analysis/post-paid-final-verification·실제 SAFE_TRANSPORT_DIAGNOSTIC/8행 원장·Java storage·connected.sdk/Lease.guard·activation.Grant.validate/paid_gate/context·operational/completion.artifacts 검증 그래프. 지금 사용자에게 필요한 키/계정/청구 확인/실제 재실행 작업은 없고 Eclipse 문서 F5만 필요하다.

- **Current phase / status:** 2026-12-03 KST. [V6 실제 사전 읽기 결과·유료 검토](AI_EXTERNAL_RESEARCH_USAGE_V6_READONLY_RUN_2026-12-03.md) READ_ONLY_READY_PAID_APPROVAL_REQUIRED. 구체적 목적지/데이터/비밀 사용/단일 소비 질문에 사용자가 “위 범위의 실제 사전 읽기 1회 승인”으로 답한 뒤 고정 collector1회 성공했다. paidExecutionApproved=false/OpenAI0이다.
- **Completed in this session:** TMDB4·공개 READ ONLY SQL2배치·전용 계정HTTP5를 완료했다. 최초/최종 공개 사실 불변, 계정16/17·로그인200/200·JWT 서명/uid·무인증401/인증missing-room404/404를 검증했다. 새 읽기 승인 bytes/owner·핀/receipt13/evidence4를 재검증하고 실제 operator-facts를 결합했다. OpenAI Docs 스킬로 공개 공식 요금/모델을 열어 고정 gpt-6-luna Standard 단/장문맥 및 검색 요금·문맥과 일치를 확인했다. sourceReview는 원문 대조 절차 준비이며 모든 사이트 열람/주장 지지는 아니다.
- **Files changed:** 사전 읽기 범위·실제 결과/구체적 유료 검토 신규 문서2개와 이 기록,총3개. 준비/실행 코드·bytecode/설정/기존 봉인 파일 변경0. 실제 읽기21파일+승인1·operator-facts·22파일 SHA와 검토 증거는 작업본 target에만 보존하고 Eclipse에 실제 증거를 복사하지 않았다. 이번 결과 문서/진행2개를 선택 동기화하고 실행본 기존 진행 문서를 after-read-backups에 별도 백업·해시 검증했다.
- **Tests run and results:** 실제 사전 읽기 PASS(TMDB4/SQL2배치/HTTP5/JWT/권한), readiness/facts 공개 재검증 PASS(18.321초), 양쪽 준비 SHA 유지·과거 실제107/10폴더·baseline4943 중 진행2 외4941 보존. 원래 별도 검사 JVM 정상 종료, 사용자 backend 재시작0이다. Python287/Java14는 앞선 검사 결과이며 코드 변경 없는 이번 실행에서 재실행하지 않았다. 명령/결과·새 실제22 SHA·재검증·동기화/백업/보존은 이번 work의 read-execution-result/readiness-review/new-readonly-evidence-sha256/post-read-final-verification에 기록한다.
- **Decisions / assumptions verified:** 사전 읽기 승인18:00:24.544360~18:30:24.544360 KST, readiness18:03:07 KST. 새 읽기 claim1회는 영구 소비/삭제·재시도·재개0이다. 실제 API 유료/OpenAI 키 조회·paid 승인/v4/paid폴더·새 방/메시지·유료 예약0, 읽기 앱 쓰기 endpoint/DDL/DML0이다. SQL2는 계정 앱의 일반 DB 조회를 포함한 전체 query 수가 아니다. $0.95/미정산$0.87/실제청구UNKNOWN/currentSpendVerified=false·추가사용/전체반영UNVERIFIED/humanReview=PENDING 유지, 청구 재질문/조회0이다.
- **Open issues / blockers:** 실제 OpenAI16회/11턴·저장·웹5원문 지지·20초 마감 성공은 미검증이다. 기본 비활성/실패 시 중단·단일 소비·한도/모델/재시도는 유지한다. 앞선 자동 승인 거부는 구체적 사전 읽기 승인 후 해결됐고 기록은 보존했다. 유료 단계는 아직 승인되지 않았다. 과거 A1 첫 원인/status는 여전히 UNKNOWN이다.
- **Next single feature:** 구체적 유료 범위를 검토한 별도 승인 후에만 v1/v2/v3 보존/v4 단일후계·신규$1.50(내부예약최대1.37)/OpenAI최대16/전용계정·새방4/메시지22·TMDB제품33/공식4/수동고유URL15 한도의 실제1회와 원문 대조를 수행한다. 신선도/핀 변경·만료이면 실행하지 않고 자동 갱신/repin·읽기 재실행으로 우회하지 않는다.
- **First files to inspect next session:** 구체적 유료 승인 답변·이번 실제 결과/범위 문서·readiness-review·readiness/operator-facts·양쪽 operational prepared·activation.paid_gate/claim·connected.approved_entry. 사용자는 유료 범위 승인/보류만 답하면 되며 비밀 값·청구 확인은 필요 없다. Eclipse는 문서 F5만 필요하고 기존 backend 재시작 불필요하다.

- **Current phase / status:** 2026-12-03 KST. [V6 실제 사전 읽기 범위](AI_EXTERNAL_RESEARCH_USAGE_V6_READONLY_REVIEW_2026-12-03.md) AUTOMATIC_APPROVAL_REJECTED_BEFORE_PROCESS_START. 사용자 실제 실행 요청을 받아 사전 읽기를 시도했으나 프로세스 시작 전에 자동 승인 검토가 거부했다.
- **Completed in this session:** 최신 지침/진행/운영 계약·실제 코드를 확인했다. TMDB4/공개 READ ONLY SQL2배치/전용 계정HTTP5·메모리 비밀 사용·영구 읽기 소비·실패 뒤 재개0 범위를 문서화했다. 새 readiness 검토 전 paid 단계는 시작하지 않는다. 실제 runner는 새 검토 폴더에만 작성했고 거부 뒤 우회 실행0이다.
- **Files changed:** 새 사전 읽기 범위 문서와 이 기록,2개. 검토용 run_readonly.py·blocked-verification/baseline-public·동기화/보존 기록은 target/external-research-usage-v6-live-review-20261203에만 추가했다. 기존 소스/검사/bytecode/준비/계약/정책/설정은 변경하지 않았다.
- **Tests run and results:** 공개 로컬 O.artifacts 검증 PASS·기존 양쪽 준비 SHA 일치(검증17.750초), runner AST PASS, 실제 승인/읽기/paid/v4 경로 미생성·과거 실제107/10폴더 확인. Python287/Java14는 이전 결과이며 이번 문서 작업에서 재실행하지 않았다. source/target 진행 SHA·대상 문서 부재를 검사한 뒤 문서2개 선택 동기화/실행본 원본1개 백업·해시·baseline4943 중 진행2 외4941 보존을 같은 work의 sync-receipt/final-verification에 기록한다.
- **Decisions / assumptions verified:** 이번 거부는 실제 실행 실패가 아니라 프로세스 생성 전 자동 승인 거부다. 실제 진입·비밀/DB/TMDB/계정HTTP/OpenAI 조회·새 읽기 승인/claim·유료 승인/claim/예약0이다. $0.95/미정산$0.87/청구UNKNOWN/currentSpendVerified=false·추가사용/전체반영UNVERIFIED/humanReview=PENDING 유지, 청구 재질문/조회0이다. Eclipse는 실제 실행 대상이 아니며 JVM 재시작/로컬 설정 변경0이다.
- **Open issues / blockers:** 자동 승인 검토는 포괄적인 “실제 실행”만으로 목적지·전송 데이터·비밀 사용의 구체적 승인을 확인하기 어렵다고 판단했다. 이 사유에 따라 TMDB TLS 토큰/공개검색·ID, localhost MySQL 인증/공개SQL, loopback 로그인 자격증명/JWT, 기존 비밀 설정의 메모리 사용과 단일 읽기 claim을 명시해 확인 요청한다. 실제 환경/20초 IO 성공·과거 A1 원인/status는 여전히 미검증/UNKNOWN이다.
- **Next single feature:** 위 문서의 구체적인 사전 읽기 1회 승인이 오면 새30분 읽기 승인을 현재 시각에 결합해 기존 pinned collector를 한 번 실행한다. 유료/OpenAI 단계는 포함하지 않으며 readiness/facts와 구체적 비용·데이터 범위를 확인한 별도 단계로 남긴다. 실패/부분 소비는 자동 재개하지 않는다.
- **First files to inspect next session:** 구체적 승인 답변·이번 사전 읽기 범위 문서·blocked-verification/final-verification·기존 activation.collect/read_gate·양쪽 operational prepared. 사용자는 비밀 값을 제공할 필요 없이 구체적 읽기 범위 승인/보류만 답하면 된다. Eclipse는 문서 F5만 필요하며 backend 재시작 불필요하다.

- **Current phase / status:** 2026-12-03 KST. [V6 운영 연결 코드](AI_EXTERNAL_RESEARCH_USAGE_V6_OPERATIONAL_CODE_2026-12-03.md) CODE_IMPLEMENTED/OFFLINE_VERIFIED/PREPARED_NOT_APPROVED. 사용자의 “연결 코드 작성만 승인, 실제 실행은 금지” 답변 범위를 구현했다. liveReady=false/paidExecutionApproved=false이며 실제 실행 승인이 아니다.
- **Completed in this session:** 기본 비활성 운영 연결 프로필·검증기·공통 SDK/receive·새 Java driver를 추가했다. 읽기/paid 승인·readiness/facts·독점 claim/fsync·원본 승인 bytes·owner/launch·만료·부분 소비·단일 account/driver 시작을 결합했다. 합성 모드에서 같은 검증 본체를 검사하고 실제 transport는 synthetic Grant를 거부한다. frozen 권위·첫 거부 순서·모델/한도/예산/재시도·과거 파일을 변경하지 않았다. 이전 자동 검토 거부로 남았던 코드 작성 부분을 명시적 승인 후 완료했다.
- **Files changed:** 신규 Python4·Java2·문서1과 이 기록,8개. 새 helper5와 검증/준비 증거는 target/external-research-usage-v6-operational-work-20261203 및 operational-preparation-20261203에만 추가했다. 소스/검사/문서8개+helper5개를 Eclipse에 선택 동기화하고 덮어쓴 진행 원본1개를 실행본 target 아래 백업·해시 검증했다. 로컬 설정·제품·프런트·기존 실행물은 보존했다.
- **Tests run and results:** 양쪽 각각 Python287 PASS(이번74+기존213), 격리 Java14/14 PASS·실패/오류/skip0. 실제 진입점 trap 호출0·socket/winreg/process 차단, 합성 읽기/paid 각각 thread 및 process4개 중1성공/3거부, 양쪽 준비/가상 변조19종 거부 PASS. 두 합성 모드×5 수용 결과10개·app221/test506/새 driver8 파일 SHA 일치. 동기화13개·시작 baseline4905 중 진행2 외4903·기존 Java346씩·실제 증거107/10폴더·기존 Eclipse39·모든 과거 준비 보존은 sync-receipt/equivalence-proof/final-verification에 기록했다. 새 driver만 격리 컴파일했고 전체 Maven/다운로드·기존 bytecode 재컴파일0이다.
- **Decisions / assumptions verified:** 새 양쪽 prepared는 코드/합성 검사 입력을 고정하며 실제 승인·readiness가 아니다. 기존 작업본 V6 준비와 Eclipse의 그 manifest 미생성/거부 상태를 유지했다. 실제 연결/비밀/원문/DB 조회·새 실제 claim/예약/승인/registry-v4/readiness/paid 폴더0. 과거 $0.95/미정산$0.87/청구UNKNOWN/currentSpendVerified=false·추가사용/전체반영UNVERIFIED/humanReview=PENDING 유지, 청구 재질문/조회0이다.
- **Open issues / blockers:** 승인된 코드 작성 범위의 미완료 작업은 없다. 실제 API/TMDB/서비스DB/비밀·실제 Java 모드·운영 claim·IO 지연에서20초 성공·전원 장애 원자성은 미검증이다. 링크 거부는 경로/가상 flag 검사이며 실제 NTFS 링크 생성 검증이 아니다. 과거 실제 A1 첫 거부/status·원문 지지는 UNKNOWN이고 합성 결과로 확정하지 않는다. Eclipse 기존39 class의 컴파일 이력/의미 동일성도 미확정 상태로 보존했다.
- **Next single feature:** 승인된 코드 작성 작업은 완료했다. 다음 기능을 진행한다면 실제 환경 readiness/통합 검증이지만, 별도 명시적 실제 읽기/실행 승인 없이는 시작하지 않는다. 이번에는 실제 승인/새 유료 계획을 만들거나 운영 연결을 호출하지 않는다.
- **First files to inspect next session:** 이번 운영 계약·operational/activation/connected·74검사·ConnectedCheck/Test·양쪽 새 prepared와 work의 preparation-proof/final-verification. 사용자 직접 작업은 Eclipse F5뿐이며 backend/기존 JVM 재시작·계정/키 제공·청구 재확인은 필요 없다.

- **Current phase / status:** 2026-12-03 KST. [V6 격리 실행물·양쪽 준비](AI_EXTERNAL_RESEARCH_USAGE_V6_COMPLETION_2026-12-03.md) ISOLATION_COMPLETE_OPERATIONAL_CODE_APPROVAL_PENDING. 기존 실행물 보존 상태로 양쪽 새 격리 준비 완료/PREPARED_NOT_APPROVED, liveReady=false/paidExecutionApproved=false. 전체 운영 연결 구현 완료는 아니다.
- **Completed in this session:** 사전 bytecode39 차이를 분석했다. 대응 소스39 SHA/public·protected 선언39 동일, Eclipse switch-table 특징1 관측·컴파일 이력/의미 동일성은 미확정. 역사 pins/새 시작 baseline으로 검증한 작업본 class를 양쪽 새 isolated-app/tests에 바이트 복사하고 공개 리소스3개만 추가했다. 기존 target/classes/test-classes를 classpath에서 배제하고 실제 CodeSource까지 검사했다. 별도 합성 runtime/Java driver와 새 격리 준비 계약을 구현·검증했다. 기존 거부 guard나 old prepared를 변경하지 않았다.
- **Files changed:** 신규 Python3·Java2·보완 문서1과 이 기록,7개. helper5/분석·검사·준비 증거는 target/external-research-usage-v6-completion-20261203, 새 준비는 target/external-research-usage-v6-completion-preparation-20261203/prepared-v1.json 양쪽2개. 기존 V6/이하 소스·준비·bytecode·정책·실제 증거/설정 변경0. 소스의 설정 키 이름만 확인했고 설정 값 출력/복사·Eclipse 로컬 설정 변경0이다.
- **Tests run and results:** 양쪽 각각 Python213 PASS(신규48+기존165)·격리 JUnit12/12 PASS(원래10사례+CodeSource2), 실패/오류/skip0. 정상11턴/SDK16/메시지22 및 A1/A4 사용량·분류/null 거부 등 두 모드×5 수용 결과10개 일치. 격리 app221/test506/새 driver7 파일 exact734 SHA 일치. 양쪽 준비/가상 변조15종 거부·thread 경쟁·process4개 단일 성공 PASS. 소스·Eclipse 각각 격리 컴파일했으며 기존 bytecode 재컴파일0, 전체 Maven/다운로드0. 선택 동기화7개+helper5/진행 원본 백업·해시·baseline3376 중 진행2 외3374·기존 Java344씩/기존39 차이/실제107·10폴더 보존은 이번 work sync-receipt/final-verification에 기록한다.
- **Decisions / assumptions verified:** 기존 Eclipse39 파일은 손대지 않고 검사 실행물만 격리해 준비 장애를 해결했다. 이전 작업본 V6 prepared-v1과 Eclipse의 그 manifest 미생성 상태는 보존했다. 새 manifest는 합성 격리 구현만 인증하며 운영 연결/실행 승인이 아니다. 실제 조회/비밀/claim/예약/승인/registry-v4/readiness/paid 폴더0. 과거 $0.95/U0.87/청구UNKNOWN/currentSpendVerified=false·추가사용/전체반영UNVERIFIED/humanReview=PENDING 유지.
- **Open issues / blockers:** 실제 비밀 조회·TMDB/서비스DB·registry claim·유료 launch가 가능한 연결 코드 추가 패치는 자동 승인 검토가 다시 거부하여 미적용이다. 금지가 유지되는 상황에서 위험에 대한 명시적 재승인이 없다는 사유다. 해당 기능의 코드 작성만 승인하고 실제 실행은 금지하는 구체적 범위를 비동기로 확인 요청했으며 아직 답변을 승인으로 간주하지 않았다. 운영 연결/읽기 수집/readiness·facts/claim·owner·launch는 여전히 미구현·미검증, 실제 A1 첫 원인/status·원문 지지도 UNKNOWN이다. 직접 실제 접근으로 우회하지 않았다.
- **Next single feature:** 사용자 코드 작성 범위의 명시적 승인 후에만 운영 연결 모듈/driver·검증기를 구현하고 별도 새 실행물 준비/회귀를 진행한다. 실제 읽기·유료 실행/claim/예약은 이 코드 작성 승인에도 포함하지 않는다. 사용자 요청의 남은 독립 로컬 작업은 계속해 완료했고, 이 승인에 의존하는 부분만 대기 중이다.
- **First files to inspect next session:** 비동기 승인 질문·이번 보완 계약·completion/runtime/48검사·양쪽 새 prepared·work bytecode-analysis/equivalence-proof/preparation-proof/final-verification. 코드 범위 승인 여부 답변과 Eclipse F5만 필요하며 계정/키/청구 재확인·backend 재시작은 필요 없다.

- **Current phase / status:** 2026-12-03 KST. [V6 합성 실행기·순수 문서 검증](AI_EXTERNAL_RESEARCH_USAGE_V6_2026-12-03.md) PARTIAL_IMPLEMENTATION_NOT_LIVE_READY. 작업본 로컬 준비1개 생성/PREPARED_NOT_APPROVED, Eclipse 준비는 사전 bytecode 차이로 차단. paidExecutionApproved=false/liveReady=false.
- **Completed in this session:** V6 공통 OFFLINE/가짜 APPROVED SDK·receive와 새 USAGE_CONTRACT_DIAGNOSTIC_V1을 구현했다. 원래 wire bytes/이번 최대값 CAPTURED_WIRE·frozen 권위/첫 순서/한도/중단 수명 유지. 합성 전용 타입/경로·실제 진입 무조건 거부·정확한4종 schema/시간/type/핀/정책/후계 부모3 순수 검증·독점 합성 경쟁·SHA 준비/no-repin을 추가했다. 자동 승인 검토가 비밀/실제 transport/paid 진입 코드 패치를 범위 초과로 거부하여 해당 패치는 미적용, 운영 연결은 구현하지 않았다.
- **Files changed:** 신규 Python3·Java2·구현 문서1과 이 기록,7개. 새 격리 검증 helper5개와 결과는 target/external-research-usage-v6-work-20261203. 기존 frozen/제품/프런트/설정/bytecode/manifest/실제 증거 변경0. 파생 역사 정책은 양쪽 신규 생성, prepared-v1은 작업본만 생성했다. Eclipse manifest는 생성하지 않았다.
- **Tests run and results:** 작업본/Eclipse 각각 Python165 PASS(신규52+기존113), 격리 JUnit10/10 PASS·실패/오류/skip0. 두 모드×5 경우의 실제 합성 app/SDK/JWT/HTTP/H2 결과10개 일치: 정상11턴/16수신/22메시지·소유권404/무인증401/SDK증가0; A1 incomplete1/0/0·메시지0, A4 incomplete4/3/2·메시지4, A4분류4/4/2·메시지4, null usage 새 진단0. 양쪽 thread경쟁 및 별도 process4개 경쟁 단일 성공. 작업본 준비/13종 가상 변조 거부 PASS. Eclipse bytecode39개가 역사 V5 manifest와 다르지만 전부 작업 시작 baseline과 같음을 확인했고 준비가 정확히 거부했다. 기존 파일 복원/재컴파일/검사 완화/재봉인0. 초기 중복 메서드는 수정, sandbox loopback 거부는 별도 권한 합성 검사로 구분, fake APPROVED의 원래 검토 가드 대기는 합성 SAFE_ABSTENTION fixture로 해결했다. 전체 Maven/다운로드0. 선택 동기화7개+helper5개/진행 원본 백업/해시·baseline3304 중 진행2 외3302/기존 Java342씩·실제107/10폴더 보존은 sync-receipt/final-verification으로 기록한다.
- **Decisions / assumptions verified:** 역사 $0.95/U0.87/청구UNKNOWN/currentSpendVerified=false·추가사용/전체반영UNVERIFIED/humanReview=PENDING 유지. 과거 U0.85 정책은 불변, V5 journal SHA/예약0.02를 별도 파생 정책에 결합했다. 실제 조회/비밀/새 실제 claim·예약·승인/registry-v4/readiness/paid 폴더0. 모든 가짜 APPROVED 행은 syntheticOnly=true이며 운영 검증으로 승격하지 않는다. 실제 A1 status/첫 원인은 UNKNOWN이다.
- **Open issues / blockers:** V6 설계 전체 완료가 아니다. 실제 연결/운영 Java driver/읽기 수집·readiness/facts/claim owner·launch 수명은 자동 승인 검토 거부로 미구현·미검증. Eclipse의 사전 bytecode39 차이 원인은 미분석이며 기존 준비/실행물 보존 제약 때문에 덮어쓰지 않았다. 작업본 준비도 합성 부분 구현만 봉인하며 실제 준비/승인에 사용할 수 없다. 종료 요청은 검사 PID 대상 증거 부족으로 한 번 거부됐고 후속 읽기로 해당 JVM/자식 부재 확인, 사용자 backend 중지/재시작0.
- **Next single feature:** 새 요청에서 Eclipse 사전 bytecode39 차이와 역사 실행물 경계를 분석하고, 기존 파일을 바꾸지 않는 격리 classpath·새 준비 계약을 설계한다. 기존 준비의 자동 repin/재컴파일로 통과시키지 않는다. 운영 연결 코드 구현은 그 뒤 별도 명시 범위 승인/검토가 필요하며 실제 실행 승인이 아니다.
- **First files to inspect next session:** 이번 구현 문서·gate.snapshot/parent_evidence·작업본 prepared-v1·work의 eclipse-preparation-blocked/equivalence-proof/preparation-proof/final-verification·Eclipse 역사 V5 manifest와 시작 baseline. 사용자 계정/키/청구 확인/백엔드 재시작 불필요, Eclipse F5만 필요하다.

- **Current phase / status:** 2026-12-03 KST. [사용량 진단 V6 연결·준비/승인 계약](AI_EXTERNAL_RESEARCH_USAGE_V6_CONTRACT_2026-12-03.md) DESIGN_REVIEW_ONLY. 설계 완료·실행기/준비/승인 미구현·미생성, paidExecutionApproved=false/liveReady=false.
- **Completed in this session:** 새 V6 scope·공통 OFFLINE/APPROVED SDK/receive·부모107/registry-v1/v2/v3 보존·제안 v4 단일 후계 경계를 설계했다. V5의 역사U0.85/v3/known_runs/Java gate를 그대로 새 승인 권위로 쓰지 않고 새 파생U0.87 정책과 별도 준비/검증기로 결합하도록 명시했다. prepared/읽기/paid/파생정책 key 집합·순환 해시 방지·봉인 전 격리 컴파일/실행 중 재컴파일0·읽기/paid 분리 승인·claim/fsync/키 조회 순서·부분 소비/레이스/만료·진단 수명/회귀 기준을 고정했다.
- **Files changed:** 신규 설계 문서와 이 기록, 문서2개. 제품/스크립트/Java/bytecode/설정·기존 준비/승인/registry/실제 증거 변경0. 새 검토 증거만 target/external-research-usage-v6-contract-20261203에 추가했다. 제안 실행기/검사/준비/정책/읽기/paid/registry-v4/합성 경로는 양쪽에서 미생성이다.
- **Tests run and results:** 양쪽 순수 stdlib/AST/fixture/Decimal 검토 PASS·결과 일치: 순서11/CLASSIFY11+WEB5=SDK16/방4·메시지22/기존LIMITS12개·승인 schema key 집합/링크/부모107·10폴더 exact·제안10경로 부재 검증. 0.85+0.02=0.87, 내부예약최대1.37≤할당제안1.50, 0.95+0.87+1.50=3.32≤5/산술여유1.68 확인(현재 잔액 인증 아님). 운영 모듈 import0·socket/winreg/subprocess/os.system audit 차단. 기존 Python113/Java5·전체 Maven/실제 환경 검사는 문서 변경인 이번에 재실행하지 않았다. 문서2 선택 동기화/진행 원본1 백업·해시·baseline3291중 진행2외3289·기존 Java342/bytecode/준비·과거 증거 보존은 같은 폴더 contract-proof/sync-receipt/final-verification에 기록한다.
- **Decisions / assumptions verified:** 기존 정책파일U0.85는 과거값으로 보존하고 V5 예약0.02 증거 SHA를 별도 파생정책에 결합한다. 과거 확인$0.95·미정산$0.87·청구UNKNOWN/currentSpendVerified=false/추가사용·전체반영UNVERIFIED 유지. 청구 재질문/조회·공식 요금/원문 새 열람0이며 현재 요금 검증을 주장하지 않는다. 제안 새 경로/필드는 미구현 계약으로 표시하고 실제 승인 예시/임의 timestamp/SHA/true 플래그 파일을 만들지 않았다. 이번 “다음 작업”은 실제 읽기/paid 승인이 아니다.
- **Open issues / blockers:** V6 실행기/새 Java driver·공통 실제 transport/준비·승인 검증기는 아직 구현하지 않았다. 실제 A1 첫 원인/status·전체 실제11턴/A4/원문 지지는 UNKNOWN/미검증. 실제 API/TMDB/원문/서비스DB/사용자 비밀 조회·새 실제 claim/예약0, humanReview=PENDING·기존 승인 소비 유지. 사용자 backend/실행 JVM·로컬 설정 변경·재시작0.
- **Next single feature:** 새 요청에서만 이 계약의 기본 비활성 V6 형제 실행기·검사와 양쪽 준비를 구현한다. 실제 공개 확인/읽기·유료 승인/claim/실행은 포함하지 않는다.
- **First files to inspect next session:** 새 V6 계약/contract-proof/final-verification·오프라인 형제 Session/23검사/Java5·순수/메모리 진단·frozen V5 snapshot/facts/prerequisites/claim/Java gate·부모107/과거 정책 결합. 사용자 계정/키/청구 확인/백엔드 재시작 불필요, Eclipse F5만 필요하다.

- **Current phase / status:** 2026-12-03 KST. [사용량 진단 오프라인 형제 Session·합성 원장 통합](AI_USAGE_OFFLINE_SESSION_2026-12-03.md) OFFLINE_SESSION_VERIFIED_NOT_LIVE_READY. 기본 비활성, 운영 Session/유료 원장 미연결·실제 A1 첫 원인/status UNKNOWN 유지.
- **Completed in this session:** 새 형제 Session이 frozen wire/한도/예약·dispatch/Lease 합계/분류·참조/저장 가드를 유지하며 이전 메모리 receive와 순수 진단기를 재사용한다. 전용 새32hex 합성 폴더·정확한 메모리 transport·OFFLINE만 허용하고 loopback 외 socket/DNS·winreg·프로세스 접근을 broker audit로 차단한다. 같은 caller의 확정 거부만 최대1행→기존 terminal, 기록 전후/확인 실패·timeout/늦은 worker/동시 stop 뒤 추가 기록·발송0을 검증했다.
- **Files changed:** 신규 external_usage_offline_session.py·test_external_usage_offline_session.py·ExternalUsageOfflineSessionTest.java·구현 문서·이 기록,5개. 제품/프런트/설정·이전 진단기/경계/frozen/기존 bytecode/준비·실제 증거/소비 registry-v1/v2/v3 변경0.
- **Tests run and results:** 작업본/Eclipse 각각 Python113 PASS(신규23+기존90)·격리 컴파일 JUnit5/5 PASS, 실패/오류/skip0. 실제 app/SDK/JWT/HTTP/H2 정상11턴·16발송/수신·22메시지(A10/B8/C2/D2), 소유권404/무인증401/SDK증가0·history/Content352 불변. A1 incomplete합성1/0/0·메시지0/진단1, A4 incomplete4/3/2·메시지4/진단1, A4분류4/4/2·메시지4/기존분류진단1, null usage1/0/0·메시지0/새진단0. 합성 예약1.37/0.02/0.29는 실제 예산과 별개. 초기 시계 전달 누락/중복 imported-base discovery를 수정했고 최초Java5는 sandbox loopback 거부로 실패 후 동일 격리 검사 권한으로 PASS했다. 명령/초기·최종 결과는 새 문서와 target/external-usage-session-work-20261203의 regression/java-result/초기 로그 참조. 변경5 선택 동기화/해시·기존 진행1 원본 백업·baseline3250중 진행2외3248·기존 실제107파일/10폴더 exact·이전 소스/준비/bytecode·기존Java341 보존(신규1로342)은 같은 폴더 sync-receipt/final-verification으로 확인한다. 새 Java만 work/classes에 컴파일, Maven 전체 빌드/의존성 다운로드0.
- **Decisions / assumptions verified:** 새 원장 행은 별도 scope/syntheticOnly=true이며 기존 CLAIMED/예약 숫자는 합성 표식이고 실제 claim/예약0이다. 원본21경로/권위·첫 거부 순서 유지, null usage는 앞선 투영/합계는 뒤 Lease 책임, A4분류는 RECEIVED 뒤 기존 STOP 유지. 현재 합성 Java SDK wire 최대544/관계AT·STATUS 거부를 확인했으나 과거 실제응답의 incomplete 증거로 승격하지 않는다. 새 진단의 원문/질문/검색어/URL/임의 키·값/예외 메시지·args/비밀 기록0. 합성 디스크 writer/fsync·확인 실패 검증은 운영 원자성/전원 장애 인증이 아니다.
- **Open issues / blockers:** 실제 A1 첫 원인/status·전체 실제11턴/A4/원문 지지 미검증. 실제 provider/TMDB/원문/서비스DB/사용자 비밀 조회·새 실제 claim/예약·청구 재질문/조회0. 과거 확인$0.95·미정산$0.87·실제 청구UNKNOWN/humanReview=PENDING·기존 승인 소비 유지. 운영 Session/유료 원장 연결이나 새 유료 실행 계획/승인은 생성하지 않았다. Eclipse 실행 JVM/사용자 backend 재시작0.
- **Next single feature:** 새 요청에서만 별도 기본 비활성 후계 실행기의 진단 연결·준비/승인 계약을 설계한다. 기존 소비 승인/registry 재사용·재봉인 없이 실제 연결/실행/claim/예약을 포함하지 않는다.
- **First files to inspect next session:** 새 통합 문서·형제 Session/23검사·Java5/최종 보존 기록, 이전 메모리/순수 진단기·frozen V5 SDK/Lease와 기존 준비·소비 승인 경계. 사용자 계정/키/청구 확인/백엔드 재시작 불필요, Eclipse F5만 필요하다.

- **Current phase / status:** 2026-12-03 KST. [사용량 진단 오프라인 전송 경계·수명](AI_USAGE_OFFLINE_BOUNDARY_2026-12-03.md) 구현, DISABLED_MEMORY_ONLY_NOT_LIVE_INTEGRATION. 실제 Session/유료 원장 미연결·A1 첫 원인/status UNKNOWN 유지.
- **Completed in this session:** 별도 메모리 전용 receive 형제가 frozen 순서를 유지하며 usage/요청 출력 검사에 순수 진단기를 접합했다. 안전 투영/기존 행 확인 뒤에만 단일 caller 진단을 허용하고 첫 거부 전후 stop·timeout/늦은 worker·다른 thread/stale/중복·기록 전후/확인 실패를 차단한다. 기본 비활성·정확한 MemoryReply 타입/단일 사용·실제 transport/credential 입력 불허, PASS 새 진단0·마지막 기존 행 최대2/거부 행 최대1·snapshot 독립 복사다.
- **Files changed:** 신규 external_usage_offline_boundary.py·test_external_usage_offline_boundary.py·구현 문서·이 기록,4개. 제품/프런트/설정·이전 진단기/테스트·frozen/bytecode/준비·실제 증거/consumed registry-v1/v2/v3 변경0.
- **Tests run and results:** 작업본/Eclipse 각각 신규20 + 기존70 = Python90 PASS(실패/오류/skip0), socket/winreg/subprocess/os.system audit 차단. frozen receive AST 교체 범위·원본21경로의 반환/예외/기존 행 동등성·caller 단일 권위 호출·PASS 결과 객체 동일성·관측 생성/투영/snapshot 실패·중단/timeout/늦은 결과·기존/신규 기록 전후 실패·canary 비노출/후속0을 검증했다. 초기18검사 중5실패는 이벤트/계약 stage 충돌이었고 contractStage로 분리 후20/전체90 PASS. 명령·그룹별 결과는 새 문서와 target/external-usage-boundary-offline-20261203/regression.json 참조. 변경4 선택동기화/해시·기존 진행1 원본 백업·baseline1711중 진행2외1709/기존 실제107파일·10폴더 exact/이전 분석·진단 증거·준비/무관Java341 보존은 같은 폴더 sync-receipt/final-verification에 기록한다. 로컬 설정/백엔드 변경·재시작0. 전체 Java/Maven·실제 제공자/서비스DB 검사는 실행하지 않았다.
- **Decisions / assumptions verified:** 원본21경로의17거부 중16만 새 사용량 진단 대상이며 usage=null은 앞선 안전 투영에서 실패해 새 진단0이다. 앞선 투영/HTTP/JSON/기록 실패를 usage/status 첫 거부로 추정하지 않는다. 합계 검사는 뒤 Lease 책임 유지·800/분류544/예산/재시도 정책 변경0. 메모리 append/확인 실패 검증은 실제 디스크 fsync·원자성 인증이 아니다. 원문/질문/검색어/URL/임의 키·값/예외 메시지·args/비밀 기록0.
- **Open issues / blockers:** 실제 A1 첫 원인/status·전체11턴/A4/원문 지지 여전히 미검증. 실제 Session/운영 원장·예약/RECEIVED/디스크 기록과 새 경계 결합은 구현하지 않았다. 실제 API/TMDB/원문/서비스DB/사용자 비밀 조회·새 실제 claim/예약·청구 재질문/조회0. 과거 확인$0.95·미정산$0.87·실제 청구UNKNOWN/humanReview=PENDING·기존 승인 소비 유지.
- **Next single feature:** 새 요청에서만 별도 오프라인 형제 Session과 합성 원장에 한정해 이 경계를 사용하는 11턴 통합 회귀를 구현한다. 실제 Session/유료 원장 연결·새 실행 계획/승인·실제 호출/재실행은 자동 진행하지 않는다.
- **First files to inspect next session:** 새 구현 문서·경계/20검사·이번 final-verification, 순수 진단기·frozen receive·V5.sdk/Lease·FailureLifetimeTests·기존 11턴 합성 driver. 사용자 계정/키/청구 확인/백엔드 재시작 불필요, Eclipse F5만 필요하다.

- **Current phase / status:** 2026-12-03 KST. [기본 비활성 사용량 계약 오프라인 진단기](AI_USAGE_CONTRACT_DIAGNOSTICS_2026-12-03.md) 구현. 실제 Session/유료 원장 미연결, 실제 A1 첫 원인/status UNKNOWN 유지.
- **Completed in this session:** 별도 validate가 frozen B.usage→요청별 출력 검사를 판정 권위로 유지하고 성공 결과/원래 예외를 그대로 전달한다. 명시 활성 단일 호출 Observation만 상태/형태/고정 첫실패·bounded 토큰·요청최대 관계를 투영한다. 32항목 한도/초과·포화2·관측 불가/실패·재사용/동시 재사용·PASS 보고서0을 구현했다. 기존 falsy 수용/합계 검사의 Lease 위치를 유지하며 응답 보정/정책 변경은 없다.
- **Files changed:** 새 external_usage_contract_diagnostics.py·test_external_usage_contract_diagnostics.py·구현 문서·이 기록,4개. 제품/프런트/설정·frozen 코드/기존 bytecode·준비/실제 증거·registry-v1/v2/v3 변경0.
- **Tests run and results:** 작업본/Eclipse 각각 신규14 + transport19 + 분류진단18 + V3계약8 + V5 오프라인 실패수명11 = Python70 PASS(실패/오류/skip0). 기존21경로·첫 거부 순서·예외 객체 동일성·PASS 입력/결과 불변·누락/null/falsy/truthy·malformed output·32/33/1000·16/544/800·임의 긴 키/값/예외 canary 비노출·관측 실패/수명 검증. socket/winreg/subprocess/os.system audit 차단. 실행 명령/그룹별 결과는 새 문서와 target/external-usage-contract-diagnostics-20261203/regression.json 참조. 양쪽 변경4파일 선택 동기화/해시 일치·실행본 기존 진행1파일 원본 백업·baseline1691중 진행2외1689 보존·기존 실제107파일/10폴더 exact·기존 준비/분석/bytecode·무관Java341 보존 PASS, 같은 폴더 sync-receipt.json/final-verification.json 참조. 로컬 설정 복사/변경0. 전체 Java/Maven/실제 환경 검사는 실행하지 않았다.
- **Decisions / assumptions verified:** 진단 범위는 B.usage와 요청 출력 한도이며 X.receive 앞선 전송/안전 투영·기록 실패나 뒤 Lease 전체의 판정기를 대체하지 않는다. 미관측 suffix가 있으면 첫 도구 거부를 추정하지 않는다. AT 관계와 코드 재구성544는 실제 incomplete/wire의 증명이 아니다. 원문/임의 키·값/URL/검색어/질문/예외 메시지·args/비밀 기록0. 실제 제공자/TMDB/원문/서비스DB/사용자 비밀 접근·새 실제 claim/예약·청구 재질문/조회0.
- **Open issues / blockers:** 실제 첫 원인·A4/전체11턴/원문 지지 여전히 미검증. 실제 전송/유료 원장 접합부와 timeout/stop/늦은 worker의 신규 사용량 진단 기록 수명은 미구현·미인증이다. 기존 승인 소비·실패 증거 유지, 누적$0.95/미정산$0.87/실제 청구UNKNOWN/humanReview=PENDING 유지.
- **Next single feature:** 새 요청에서만 오프라인 전송 호출 경계의 진단 접합부와 중단/timeout/늦은 결과/기록 실패 수명 회귀를 구현한다. 실제 Session/유료 원장 연결·새 실행 계획/실제 실행은 별도이며 자동 진행하지 않는다.
- **First files to inspect next session:** 새 구현 문서·모듈/14테스트·이번 final-verification, frozen receive/usage·V5.sdk/Lease 및 기존 transport/V5 실패수명 테스트. 사용자 계정/키/청구 확인/백엔드 재시작 불필요. 동기화 후 Eclipse F5만 필요하다.

- **Current phase / status:** 2026-12-03 KST. [A1 사용량 계약 오프라인 분석·진단 설계](AI_USAGE_CONTRACT_OFFLINE_ANALYSIS_2026-12-03.md) OFFLINE_ANALYSIS_PASS_NOT_PROVIDER_REPRODUCTION. 실제 첫 거부/status/요청 wire는 UNKNOWN, 제품/실제 진단 변경 없음.
- **Completed in this session:** frozen B.usage/X.receive의 status/error/incomplete→사용량→output/도구→이번 요청 출력 한도와 이후 Lease 합계 검사를 분리했다. 턴800에서 답변여유256을 남겨 분류544를 배정하는 고정 경로를 발견했고 기존 compiled AiProperties/TurnBudget의 별도 Java 실행으로 확인했다. 실제 출력544와 같아 한도 소진을 우선 점검할 가설로 두되 incomplete/max_output_tokens·추론토큰은 확정하지 않는다. 값/본문 비노출의 상태/형태/첫실패/요청최대 관측·bounded 순회·기존 판정/기록 수명 보존과 다음 회귀 표를 설계했다.
- **Files changed:** 새 분석 문서·이 기록, 문서2개. replay.py/analysis.json·BudgetProof.java/산술 결과·보존 증거는 target/external-usage-contract-analysis-20261203에만 추가했다. 제품/프런트/설정·frozen 코드/bytecode/준비·실제 paid/registry/읽기 변경0.
- **Tests run and results:** 양쪽 합성21/21 기대결과 일치, input 불변/임의 canary 비노출·socket/winreg/subprocess/os.system 차단. 서로 다른13실패의 선택된 기존 투영이 실제와 같고 내부 첫 거부6종류, 요청544 조건만으로도12반례다. 양쪽 독립 Java 산술 전체800/분류544/여유256/사전소비0 PASS이며 당시 wire 캡처 아님. 기존944핀/진행 원본 백업·실제107파일 exact(과거77+V5 paid9/registry1/읽기20)·양쪽 준비·무관Java341/로컬설정·문서2 선택 동기화/기존1백업 보존은 같은 폴더 final-verification.json 참조. 전체 제품/Java JUnit/Maven/실제 환경 검사는 재실행하지 않았다.
- **Decisions / assumptions verified:** 공식 OpenAI Docs에서 출력 한도의 표시/추론 토큰 포함과 incomplete 가능성을 대조했다. 544재구성과 관측544의 일치는 실제 원인의 증거로 승격하지 않는다. 토큰3정수/비음수·합계 일치는 단순 누락/음수/합계 오류와 맞지 않지만 status/error/incomplete/output 종류는 미보존이다. 합계 불일치는 X.receive가 아닌 뒤쪽 Lease에서 거부되며 빈 error/incomplete의 기존 falsy 수용도 유지했다. 새 실제 API/TMDB/원문/서비스DB/비밀조회·실제 claim/예약0, 청구 재확인0·미정산$0.87/청구UNKNOWN/humanReview=PENDING 유지.
- **Open issues / blockers:** 실제 A1의 정확한 첫 거부 조건과 A4/전체11턴/OTT·흥행·관람평 원문 지지는 여전히 미검증. 새 안전 진단은 설계만 있으며 actual Session/원장에 연결하지 않았다. v1/v2/v3 소비 상태·기존 실패 증거를 변경하거나 재개하지 않는다.
- **Next single feature:** 기본 비활성의 순수 오프라인 사용량 계약 진단기/회귀 검사를 구현한다. frozen 검사 결과/예외·첫 거부 순서를 권위로 유지하고 상태/형태/요청최대·관측 불가를 고정 enum/bounded 정보로만 투영한다. 실제 전송/원장 연결·예산/출력 한도 변경·보정·새 유료 실행은 포함하지 않는다. 청구액 재확인은 요청하지 않는다.
- **First files to inspect next session:** 새 분석/21반례·Java 산술·최종 보존 기록·external_transport_diagnostics.py receive·external_integration_v2_bridge.py usage/wire_request·V5 SDK/Lease·기존 transport 진단/동시 중단 테스트. 사용자 계정/키/백엔드 작업 불필요, Eclipse F5만 필요·서버 재시작 불필요.

- **Current phase / status:** 2026-12-03 KST. [V5 실제 통합 검증 결과](AI_EXTERNAL_RESEARCH_FOLLOWUP_V5_RUN_2026-12-03.md) STOPPED_A1_USAGE_CONTRACT_NO_RETRY. 새1회 소비·후속 발송/재시도0, 전체11턴/분류 진단·원문 지지는 미검증.
- **Completed in this session:** 명시 읽기·유료1회 승인 뒤 중단 전 승인 파일만 생성했다. 미사용 승인 만료 후 사용자의 “작업 재개”를 동일1회 계속 지시로 기록하고 원본 SHA를 보존한 새 시각/30분 승인에 결합했다. 사전 TMDB4GET·공개 SQL2배치·전용 계정16/17 HTTP5/서명 JWT PASS 후 canonical registry-v3/paid를1회 소비했다. 실제 A1 CLASSIFY HTTP200/JSON 이후 USAGE_CONTRACT로 중단, 분류 가드/저장/후속10턴은 도달하지 않았다.
- **Files changed:** 새 V5 실제 결과·이 기록, 문서2개. 제품/프런트/설정·frozen V5/과거 코드·bytecode·준비·이전 paid/registry/읽기 변경0. 새 실행 증거는 target/external-research-followup-v5-authorized-20261202에 별도 보존한다.
- **Tests run and results:** 실제 Maven Check tests2/errors1/skipped1/failures0(다른 모드1 skip), 통합 실패. 발송1/RECEIVED0/완료0·원장9행·HTTP200/USAGE/USAGE_CONTRACT, 관측토큰5307입력/544출력/5851합계·보고검색0이다. finally의 이번 신규방35~38 저장 관측은 A0/B0/C0/D0이며 신규방4개는 유지했다. 오프라인 감사로 체인·scope/owner/launch/승인·paid9/registry1/읽기20 exact·양쪽 준비/기존 입력 보존·문서2 선택 동기화/진행 원본 백업을 확인했다. 준비 단계 양쪽 Python81/Java17 PASS는 실제 통합 PASS 아님, 이번에 재실행하지 않았다. 최종 보존은 같은 폴더 final-verification.json 참조.
- **Decisions / assumptions verified:** 청구 조회·금액/시각/별도 사용 재질문0, USE_LAST_CONFIRMED_NO_RECHECK/과거 B=$0.95·U=$0.85 유지 후 신규예약$0.02를 추가해 미정산$0.87/과거근거 합계$1.82다. 실제 청구UNKNOWN/currentSpendVerified=false·별도 사용/전체 반영UNVERIFIED 유지, 자동 감액/환급0. 관측토큰 단순 proxy$0.0008027은 청구액 아님. HTTP200/안전토큰 투영은 계약 통과/분류 성공 아님. terminal REMOTE_OUTCOME_UNKNOWN을 원격 실패·취소로 바꾸지 않는다.
- **Open issues / blockers:** 응답 status/error/incomplete/output종류/요청출력한도의 정확한 첫 거부 조건은 안전 투영에 없어 UNKNOWN이다. A4 진단v2/OTT·화제성·흥행·관람평/최종권한·22메시지·Content352 최종 불변은 NOT_RUN이다. 새 TMDB사전4/제품0, 공식제목·원문URL0, 추가SQL0. v1/v2/v3 모두 보존·v3 CONSUMED_NO_RESUME, humanReview=PENDING 유지.
- **Next single feature:** frozen B.usage/X.receive의 거부 조건과 현재 안전 투영 손실을 오프라인 분석하고, 원문/임의값 비노출의 세부 사용량 계약 진단·회귀 기준을 설계한다. 현재 실제 첫 원인을 확정하거나 계약 완화/보정/새 유료 실행을 하지 않는다. 청구액 재확인은 요청하지 않는다.
- **First files to inspect next session:** 새 실제 결과/원장9행·안전 응답/전송 진단·run-summary/paid/registry/readonly SHA목록·external_transport_diagnostics.py receive·external_integration_v2_bridge.py usage/wire_request·V5 SDK/관측 테스트. 사용자 계정/키/기존 백엔드 작업 불필요, Eclipse F5만 필요·서버 재시작 불필요.

- **Current phase / status:** 2026-12-02 KST. [V5 실행기 구현·모의 검증](AI_EXTERNAL_RESEARCH_FOLLOWUP_V5_2026-12-02.md) PREPARED_NOT_APPROVED. 기본 비활성·양쪽 새 prepared-v1 고정, 실제 유료·읽기 승인/claim/발송 없음.
- **Completed in this session:** 별도 V5 Session.sdk/HttpTransport/Java driver가 OFFLINE/APPROVED 같은 처리 본체를 사용한다. RECEIVED 뒤 순수 진단v2→기존 분류 가드 거부/STOP·PASS 진단0, 늦은 worker/동시 stop/기록 실패 뒤 추가 발송·기록을 차단한다. canonical 부모 exact77/consumed-v1/v2/단일 registry-v3 후계·소유자/새 승인 결합·부분 claim 영구 소비·추가 미검토 실행 거부를 구현했다. 고정11턴·SDK16·출력800·공유20초/WEB여유5초·900초/6회60초·예약$1.37/신규할당$1.50·출처/저장 한도를 유지한다.
- **Files changed:** external_research_followup_v5.py·test_external_research_followup_v5.py·run_external_research_followup_v5.ps1·ExternalResearchFollowupV5Check/Test.java·새 구현 문서·이 기록,7개. 제품/프런트/설정·과거 frozen 코드/준비/실제 paid·registry·읽기 변경0.
- **Tests run and results:** 양쪽 Python81(신규55+진단18+V3계약8)·Java17(신규4+문맥4+목적별9) PASS, 실패/오류/skip0. 실제 애플리케이션/SDK/JWT/HTTP/H2 합성11턴·16발송/수신·22메시지/최종404·401·SDK증가0/Content352 불변, 합성 A4는4발송/수신·2finish·OBJECT/UNSUPPORTED/진단1→STOP·A4메시지/B0/C0/D0. 가짜 APPROVED도 같은 SDK 본체의11턴/거부/수명 검사 PASS이며 실제 원문/과금 인증 아님. 초기 모의 기록 주입기의 목록 처리2오류와 Eclipse 테스트의 canonical 지시 경로19오류는 수정·증거 보존 후 최종 입력으로 재검사했다. Python 기본/--live 차단·PowerShell AST PASS, PowerShell -File은 로컬 실행 정책으로 차단돼 정책 변경/우회 없이 미검증으로 남겼다.
- **Decisions / assumptions verified:** USE_LAST_CONFIRMED_NO_RECHECK를 고정 지시 SHA와 새 준비/승인에 결합한다. 청구 조회·금액/시각/별도 사용 재질문 없이 B=$0.95/U=$0.85·계획 합계$3.30을 유지하고 currentSpendVerified=false/별도 사용·전체 반영=UNVERIFIED로 기록한다. 과거 시각의 현재값 위조·current billing gate 호출·범용 freshness 우회 없이 공식요금/출처/읽기/계정/승인30분·전체$5 검사는 유지한다. 양쪽 source/bytecode·새 준비/합성 binding·기존881핀/부모 exact77·선택동기화7/백업3·무관Java339 보존은 target/external-research-followup-v5-work-20261202/final-verification.json 참조.
- **Open issues / blockers:** 실제 A4 객체/선택 이유·전체11턴/OTT·흥행·관람평 원문 지지는 여전히 UNKNOWN/미검증. 새 구현의 실제 제공자/서비스DB/전용계정/원문/비밀 조회·유료·읽기 claim/신규예약0, 미정산$0.85·청구UNKNOWN/humanReview=PENDING 유지. PowerShell 로컬 정책은 유지하며 실제 실행 시 검증한 Python 진입점을 사용할 수 있다.
- **Next single feature:** 구현/모의 검사 결과와 고정 V5 계획을 검토한 새 명시 읽기·유료1회 승인 후에만 새 읽기4GET/SQL2/계정HTTP5→새 사실/준비 결합→고정11턴/SDK최대16/신규$1.50·원문 대조1회를 진행한다. 부모 v1/v2 보존·v3 단일 후계/재시도0이며 실패 시 중단한다. 청구액/시각/별도 사용 재확인은 요청하지 않는다.
- **First files to inspect next session:** V5 계획/구현 문서·새 실행기/테스트/Java driver·양쪽 prepared-v1/최종 증거·부모 exact77·고정 청구 지시/미정산0.85. 사용자 계정/키/기존 백엔드 작업 불필요, Eclipse F5만 필요·서버 재시작 불필요.

- **Current phase / status:** 2026-12-02 KST. [V5 실제 통합 검증 계획](AI_EXTERNAL_RESEARCH_FOLLOWUP_V5_PLAN_2026-12-02.md) PLAN_REVIEW_ONLY. 문서 검토 완료, 새 실행기/승인/읽기·유료 claim/실제 연결 없음.
- **Completed in this session:** 고정11턴/SDK최대16·웹5/공유출력800·신규방4/메시지22·TMDB사전4+제품33/공식제목4/원문15·SQL2/계정HTTP5 범위를 구체화했다. 동일 SDK 본체의 새 OFFLINE/APPROVED 형제 실행기·caller 진단v2·기존 가드 유지·원문 주장별 대조·단일 registry-v3 후계/기존 consumed-v1/v2 보존 계약을 계획했다. 실제 A4 객체/원인은 UNKNOWN 유지한다.
- **Files changed:** 새 V5 계획·이 기록, 문서2개. 제품/프런트/설정·기존 코드/bytecode/준비·실제 paid/registry/읽기 변경0.
- **Tests run and results:** fixture 질문/순서/방/웹목적11개·출처 allowlist·로컬 링크·Decimal 예산 산술 PASS. 기존876핀(진행 원본은 백업)·부모 exact77/양쪽 frozen준비·이전 Session binding/bytecode·제안 경로 양쪽 미생성·문서2 선택 동기화/기존1백업·무관Java339 보존은 target/external-research-followup-v5-plan-20261202/final-verification.json 참조. Python39/Java15 및 전체 제품/실제 제공자 검사는 이번에 재실행하지 않았다.
- **Decisions / assumptions verified:** 공식 요금/모델 문서를 실제 열람했다. 보수 proxy$1.2196·내부예약최대$1.37·신규할당제안$1.50이며 제공자 강제청구 상한은 아니다. 최신 사용자 지시 “청구액 다시 확인 하지말고 그대로 진행해줘”를 USE_LAST_CONFIRMED_NO_RECHECK로 반영한다. 대시보드/API 조회·금액/시각/별도 사용 재질문 없이 과거 B=$0.95(답변수신21:33:38 KST)·미정산U=$0.85를 유지, 계획 합계$3.30/계산상 여유$1.70이다. 현재 청구 검증=false/별도 사용·전체 반영=UNVERIFIED를 새 현재 확인으로 바꾸지 않는다. 이 정책은 향후 새 V5에만 구현하며 기존 freshness 검증기 수정/범용 예산 우회는 없다.
- **Open issues / blockers:** 실제 전체11턴/OTT·흥행·관람평 원문 지지·A4 실패 원인은 미검증이다. 새 구현/모의 검사가 필요하며 기존 승인 재사용·이번 새 실행 승인 생성0, 신규 제공자/TMDB/원문/서비스DB/비밀조회·예약0. 미정산$0.85·실제 청구UNKNOWN/humanReview=PENDING 유지.
- **Next single feature:** 계획의 새 V5 형제 실행기·동일 SDK 본체·진단 연결·단일 후계/청구 지시 정책을 기본 비활성으로 구현하고 합성 검증한다. 실제 key/계정/DB/API/paid·readonly claim 없이 구현·검사를 먼저 완료한다. 이후 새 실행 승인만 요청하며 청구액/시각/별도 사용은 재확인하지 않는다.
- **First files to inspect next session:** 새 V5 계획/검토증거·followup_classifier_session.py/진단기·V4 sdk/claim/prerequisites·부모 exact77/양쪽 입력 binding·기존 Java 합성 driver. 사용자 계정/키/백엔드 작업 불필요, Eclipse F5만 필요·서버 재시작 불필요.

- **Current phase / status:** 2026-12-02 KST. [분류 진단 오프라인 SDK Session 연결](AI_FOLLOWUP_CLASSIFIER_SESSION_2026-12-02.md) OFFLINE_ONLY_NOT_PAID_CONNECTED. 기본 비활성·새 합성 scope/경로/입력 binding, 실제 전송/승인/paid 연결 없음.
- **Completed in this session:** 새 Session이 닫힌 메모리 HTTP factory·기존 V4 wire/공유마감/사용량·V3 classifier/참조·dispatch를 재사용한다. RECEIVED 뒤 호출자만 진단v2 1회→기존 CLASSIFICATION_MISMATCH STOP, PASS는 추가 진단0이다. 쓰기 전/후 미확인 fsync 실패·timeout/동시 stop/늦은 worker·중단 후 SDK/public/control의 무기록/무발송을 검사했다. 새 run.lock/protocolScope는 합성 전용이며 기존 V4 hello는 명시 wire호환으로만 사용한다.
- **Files changed:** followup_classifier_session.py·test_followup_classifier_session.py·FollowupClassifierSessionTest.java·새 설명 문서·이 기록,5개. 제품/프런트/설정·기존 frozen 코드/준비·실제 paid/registry/읽기 변경0.
- **Tests run and results:** 양쪽 Python39(신규13+진단18+V3계약8)·Java15(신규2+문맥4+목적별9) PASS, 실패/오류/skip0. 정상 실제 애플리케이션/SDK/JWT/HTTP/H2 합성11턴/16발송·수신/22메시지/최종404·401·SDK증가0/Content352 불변. 합성 A4거부는4발송·수신/2finish/$0.29·OBJECT/UNSUPPORTED/누락6·진단1→STOP·H2 A4메시지/B0/C0/D0. 초기 새 테스트의 지침 표시/가짜시계·Java17 List 접근 문제는 수정·증거 보존 후 최종 입력으로 재검사했다. 전체 제품/실제 제공자 검증0.
- **Decisions / assumptions verified:** source7/관련bytecode/양쪽 frozen준비 해시를 hello/dispatch마다 대조한다. 합성 scope와 호환 wireProtocol을 분리했고 APPROVED/외부transport/실제paid경로/기존폴더 재사용을 거부한다. 합성 CLAIMED/$예약은 실제 claim/비용 아님. 기존800핀/진행원본백업·이전진단 bytecode·실제 exact집합/체인·5파일 선택동기화/기존1백업·무관Java338/로컬설정 보존과 최종/이전 합성binding 구분은 target/followup-classifier-session-work-20261202/final-verification.json 참조.
- **Open issues / blockers:** 실제 A4 route/객체/선택이유 및 실제 전체11턴/OTT·흥행·원문 지지는 여전히 UNKNOWN/미검증. 합성 출처 SAFE_ABSTENTION은 실제 자료 확보 인증 아님. 새 외부API/TMDB/원문/서비스DB/사용자비밀·실제claim/예약0, 미정산$0.85·청구UNKNOWN/humanReview=PENDING 유지.
- **Next single feature:** 진단을 실제 실행에 반영할 별도 실행 계획을 작성한다. consumed-v1/v2·미정산$0.85를 보존하는 단일 후계/전송 연결·최신 읽기/청구·호출/원문/비용 범위를 구체화한다. 아직 실제 연결/새 승인/유료 실행을 만들지 않는다.
- **First files to inspect next session:** 새 Session/문서/최종 binding·기존 V4 sdk/claim/prerequisites·새 진단기·실제 V4 paid13/registry-v2 1·고정11턴 계획. 사용자 계정/키/백엔드 작업 불필요, Eclipse F5만 필요·서버 재시작 불필요.

- **Current phase / status:** 2026-12-02 KST. [오프라인 V3 후속 분류 진단](AI_FOLLOWUP_CLASSIFIER_DIAGNOSTICS_2026-12-02.md) OFFLINE_ONLY_NOT_LIVE_CONNECTED. 기본 비활성·순수 진단/메모리 호출자 기록만 구현, 제품/실제 Session·paid 원장 미연결.
- **Completed in this session:** frozen classifier 판정/첫 reason·field를 유지한 별도 진단v2가 실제 연산 타입/허용 route/누락7·여분포화8 개수를 투영한다. 관측 한도/실패는 UNAVAILABLE·원문/임의값 비노출. 명시 OFFLINE recorder는 권위 있는 거부 뒤 호출자만1회 기록/동일 예외 재전파·중단/늦은 worker/중복 거부·PASS는 무기록이다. 공개 A1/A3+A4의5메시지/1,218자 fixture와 실제 SDK loopback 검사를 추가했다.
- **Files changed:** followup_classifier_diagnostics.py·test_followup_classifier_diagnostics.py·FollowupClassifierContextTest.java·a4-followup-public-context-v1.json·새 설명 문서·이 기록,6개. 제품/프런트/설정·frozen 소스/계획/준비/paid/registry/읽기 변경0.
- **Tests run and results:** 양쪽 Python26(신규18+V3계약8)·Java13(신규4+목적별지침9) PASS, 실패/오류/skip0. 286조합 판정/첫거부 동등성·6형태 구분·참조보안·관측한도/실패·비노출·기록수명·SDK5입력/2슬롯/flag·도메인예외/위조/합성 UNSUPPORTED·CLARIFY 비변환 검사. 최초 샌드박스 Java13오류는 localhost 권한 거부, 증거 보존 후 적정 권한 동일 로컬 검사 PASS. 전체 제품/실제11턴 재실행0. 양쪽 frozen검사·기존790핀/진행 원본백업·paid/registry/읽기 exact집합·선택동기화6/기존1백업·무관Java337/로컬설정 보존은 target/followup-classifier-diagnostics-work-20261202/final-verification.json 참조.
- **Decisions / assumptions verified:** fixture는 공개 고정 저장 text와 검증된 참조를 재구성했으며 당시 wire/모델 응답/DB snapshot 복원 아님. 합성 정답 반환은 모델 분류 개선 인증이 아니다. 현재 화제성 예외/외부 슬롯은 SDK 요청에 존재하지만 과거 A4 route/객체/선택이유 UNKNOWN 유지. 신규 API/TMDB/원문/서비스DB/비밀조회·유료claim/예약0, 미정산$0.85·청구UNKNOWN/humanReview=PENDING 유지.
- **Open issues / blockers:** 새 진단은 실제 SDK Session/원장에 미연결, 실제 A4 실패 원인 및 전체 화제성/OTT/흥행/최종권한·원문 지지 미검증. 과거 실행/잠금 재사용·준비 재봉인 없음. 기존 제품 응답은 바뀌지 않았다.
- **Next single feature:** 새 진단기를 별도 OFFLINE SDK Session에 연결해 고정11턴 정상/A4거부/늦은worker/진단 기록 실패의 합성 원장·중단 계약을 검사한다. 기본 비활성·기존 판정 유지, 실제 TLS/승인/paid 연결 없음.
- **First files to inspect next session:** 새 모듈/테스트/문서·공개 fixture/FollowupClassifierContextTest·V3 Session/Lease·V4 sdk/전송 진단 호출자 기록 경계. 사용자 계정/키/서버 작업 불필요, Eclipse F5만 필요·백엔드 재시작 불필요.

- **Current phase / status:** 2026-12-02 KST. [A4 분류 오프라인 분석·회귀 설계](AI_A4_CLASSIFIER_OFFLINE_ANALYSIS_2026-12-02.md) OFFLINE_ANALYSIS_PASS_NOT_PROVIDER_REPRODUCTION. 실제 A4 route/객체 형태/모델 선택 이유 UNKNOWN, 제품 개선 미구현.
- **Completed in this session:** V3 expect/ContractError의 value=None 기본값과 OPERATION_FIELDS 호출의 op 전달 누락을 확인했다. null/문자열/UNSUPPORTED·CLARIFY 객체/DETAIL 누락·추가 필드6경우가 실제 A4와 같은 NULL 진단을 만드는 반례를 재현했다. 따라서 과거 NULL 투영을 원응답 타입으로 해석할 수 없음을 별도 정정했다. A1/A3 저장·참조와 history/slot/목적 지침/스키마 경로를 분석하고 다음 회귀 인수 기준을 정리했다.
- **Files changed:** 새 분석 문서·이 기록, 문서2개. 증거 replay.py/analysis/test-results/보존목록은 target/external-a4-offline-analysis-20261202. 제품/프런트/설정·frozen 소스/bytecode/계획/준비·paid/registry/읽기 변경0.
- **Tests run and results:** frozen classifier 오프라인 합성13/13 기대결과 일치·입력 불변/임의 canary 비노출·네트워크/자식프로세스/private lookup 차단. 양쪽 기존 ContractTests 각각8 PASS. Java/실제 JVM/전체 회귀 미실행. 기존786핀(진행 문서 원본은 백업)·준비 검사·paid13/registry1/읽기20 exact집합·과거63/미승인준비2/입력백업7·문서2 선택 동기화/기존1백업·무관Java337/로컬설정 보존은 final-verification.json 참조.
- **Decisions / assumptions verified:** 저장된 고정 A1/A3+A4는 변환 전5메시지/1,218자, 현재 history 한도12/12,000 내다. 기대 외부 슬롯 turn1/2는 재구성이고 당시 SDK wire/DB snapshot 복원 아님. 활성 TREND/외부 DETAIL 예외는 코드에 존재하며 스키마가 허용하는 다른 route도 고정 시나리오 가드에서 거부될 수 있다. 모델 실제 route/가설은 확정하지 않았다.
- **Open issues / blockers:** 실제 A4 응답 본문/요청 wire 미보존으로 사후 원인 확정 불가. 진단 손실은 관측성 문제이며 분류 실패의 원인이라고 단정하지 않는다. 화제성/흥행·OTT·전체11턴·최종권한·원문 지지 여전히 미검증. 미정산$0.85/청구UNKNOWN/humanReview=PENDING 유지, 신규 외부호출/DB/예약/저장/claim0.
- **Next single feature:** 기존 판정을 변경하지 않는 기본 비활성 새 sibling 오프라인 V3 후속 분류 진단과 회귀 검사를 구현한다. 실제 객체 타입/허용 route/제한 필드 개수 투영·첫 거부 동등성·A1→A3→A4 SDK loopback/보안/늦은 결과·비밀 비노출을 검증한다. paid 진입/기존 frozen 변경·재봉인/실제 재실행 없음.
- **First files to inspect next session:** 새 분석 문서의 회귀 인수 표·replay.py/analysis.json·frozen V3 classifier/진단 _report·OpenAiClient/ClassifierPlan·ResearchClassifierInstructionsTest/ChatHistoryStore. 사용자 추가 작업/계정·키 재설정·백엔드 실행 불필요, Eclipse F5만 필요.

- **Current phase / status:** 2026-12-02 KST. [V4 실제 결과](AI_EXTERNAL_RESEARCH_DIAGNOSTIC_V4_RUN_2026-12-02.md) STOPPED_A4_CLASSIFICATION_MISMATCH_NO_RETRY. 승인한 읽기/유료 각1회 완료·registry-v2/실행 슬롯 소비, 전체 통합 미통과.
- **Completed in this session:** TMDB4/공개 READ ONLY SQL2/계정 HTTP5 PASS 뒤 새 고정 실행을 시작했다. A1 식별·저장/소유자 재조회 PASS, A3 분류/웹 HTTP200·저장 PASS 및 표시 내용 검토 SAFE_ABSTENTION(긍정 관람평 주장/원문 URL0, 자료 확보 성공 아님). A4 분류 HTTP200/완료 사용량 뒤 operation OPERATION_FIELDS·안전 투영 NULL로 중단, 웹 미발송/나머지8턴 NOT_RUN. 재시도/재개0.
- **Files changed:** 새 V4_RUN 보고서·이 기록, 문서2개. 제품/프런트/설정·frozen 실행 코드/계획/준비·기존 paid/registry 변경0. 승인/읽기/실행/분석 증거는 target/external-research-diagnostic-v4-authorized-20261202.
- **Tests run and results:** 실제 Maven Check tests2/errors1/skipped1/failures0(통합 실패). 원장38행 chain·4발송/4수신·안전 HTTP진단4·A1/A3 소유자/참조/저장 대조, finally 신규방31~34만 관측해 A4메시지/B0/C0/D0 확인. 최종 비소유자404/무인증POST401·SDK증가0·22메시지/Content352 불변 NOT_RUN. 문서만 변경해 준비 단계 Python161/Java12 재실행0. 양쪽 pin 검사/과거63·미승인준비2·부모43 exact 보존/신규 증거 exact집합·문서2 선택 동기화·기존1백업/무관Java337·로컬설정 보존은 final-verification.json 참조.
- **Decisions / assumptions verified:** 사용자 잔여$4.05를 기존 $5 기준 확인누적$0.95로 변환, 답변 수신21:33:38 KST/추가사용·처리중없음 기록. 공식 요금/모델 실행직전 열람. SDK 분류3+웹1, 입력26,172/출력1,361/합계27,533·과금검색1. 신규예약$0.29+이전$0.56=$0.85 유지; 확인누적+예약$1.80은 보수 합계/실제청구UNKNOWN. 새 TMDB7/이 흐름누적39·공식GET0/원문URL0·별도사후SQL0. A4는 분류계약 불일치이며 과거 V3 UNKNOWN 원인 복원 아님.
- **Open issues / blockers:** 화제성/흥행·한국OTT·전체11턴·최종권한·원문 지지 미검증. A4 안전투영만으로 원문 누락/null 및 출력 원인 구분 불가, A3 관람평 자료 확보 실패. humanReview=PENDING/실행후청구UNKNOWN. 소비 슬롯 재사용/자동 예약 감액 없음.
- **Next single feature:** 추가 API/DB 호출 없이 A4 후속 분류의 문맥·서버 참조·지침 계약을 오프라인 분석하고 회귀 사례를 설계한다. 실제 재검증은 별도 검토/새 승인 대상이며 이번 세션에서 구현/재실행하지 않는다.
- **First files to inspect next session:** V4_RUN·run-summary/CLASSIFIER_CONTRACT_DIAGNOSTIC·frozen V3 classifier·ResearchClassifierInstructionsTest·실제 AI client 지침/참조 구성. 사용자 계정/키 재설정·결제·백엔드 실행 불필요, 문서 갱신은 Eclipse F5만 필요.

- **Current phase / status:** 2026-12-02 KST. [V4 진단 연결·단일 후계 실행기](AI_EXTERNAL_RESEARCH_DIAGNOSTIC_V4_2026-12-02.md) EXTERNAL_RESEARCH_DIAGNOSTIC_V4/PREPARED_NOT_APPROVED, paidExecutionApproved=false/liveReady=false. 양쪽 모의 검사 PASS, 실제 승인/실행0.
- **Completed in this session:** 새 OFFLINE/APPROVED 동일 Session·HTTP 본체에 고정 표준TLS/메모리Bearer·Probe 진단/공유절대마감·기존 wire/사용량/분류/출처 가드를 연결했다. 부모 exact43/양쪽 진단 준비 앵커·v1 consumed/launch/소유자/terminal UNKNOWN·미정산$0.56 결합, v2 배타디렉터리+fsync/부분claim·빈디렉터리 재사용 금지·새 승인/fresh 읽기/계정·별도 JVM 실행을 구현했다. 최초 미승인 준비의 Eclipse 역사 경로 오류를 수정해 canonical11/checkout4를 명시 고정하고 prepared-v2로 개정, v1 준비2/입력7은 그대로 보존했다.
- **Files changed:** external_research_diagnostic_v4.py·test_external_research_diagnostic_v4.py·run_external_research_diagnostic_v4.ps1·ExternalResearchDiagnosticV4Check.java·ExternalResearchDiagnosticV4Test.java·AI_EXTERNAL_RESEARCH_DIAGNOSTIC_V4_2026-12-02.md·이 기록, 총7개. 제품/프런트/설정/기존 frozen 코드·준비/paid/registry·계획/실패 보고서 변경0.
- **Tests run and results:** 작업본/Eclipse 각각 Python161(신규30+기존131)·Java12(신규3+목적별9) PASS, 실패/오류/skip0. 동일 HTTP core 정상11턴/16합성 SDK/22메시지/최종404·401·SDK증가0, A3 BODY timeout/HTTP200·3발송/2수신/1완료/$0.27·신규방A4메시지/B·C·D0 관측. 합성계정HTTP5/대화쓰기0·8스레드/4프로세스 경쟁1성공·빈부분claim/만료·pin누락/오염·마감/비밀비노출·작업본 전용 역사 파일의 Eclipse 부재/다른 위치 오염 거부 PASS. Eclipse7파일 선택동기화/기존1백업+미승인입력7백업·무관Java335/로컬설정 보존. 양쪽 최종 준비v2/검사·합성binding·기존63핀/준비8+미승인준비2 보존은 final-verification.json 참조.
- **Decisions / assumptions verified:** source/bytecode/history 평탄화 pin을 전체 SHA로 다시 확인하며 시각/크기만 신뢰하지 않는다. 각205소스/253bytecode/15history/43부모증거, source/bytecode는 각 checkout·역사는 canonical11/checkout4에 고정한다. PowerShell AST·양쪽 .ps1/Python 기본 비활성 진입/과거승인 거부 PASS. 최초 샌드박스 AuthorizationManager/레지스트리 접근 차단은 적정 권한 기본실행 검사로 해결했고 정책 변경0이다. 실제 API/TMDB/서비스DB/사용자비밀·읽기갱신/유료claim·새승인0. 실제 미정산$0.56/마지막확인$0.95·현재청구UNKNOWN 유지.
- **Open issues / blockers:** 현재 새 명시 승인·현재청구/시각/별도사용·fresh 읽기/계정·요금/출처 사실 없음. 실제 TLS/인증/모델권한/원문지지·전체실제11턴 미검증, 과거 A3 원인/웹사용량/DB저장UNKNOWN 유지. 모의 A3 저장4메시지를 과거실제 저장에 적용하지 않는다. 예약 감액은 자동지원하지 않아 U≥$0.56을 유지한다.
- **Next single feature:** 이 구현/모의 결과와 고정11턴/최대16SDK/$1.50·읽기TMDB4/SQL2/계정HTTP5·신규방4/메시지22·원문한도·소비v1 보존/v2 단일후계 범위를 제시하고 새 명시 승인 및 현재청구를 확인한다. 그 뒤 승인 범위 읽기1회→최신 사실/승인 결합→유료1회/원문 검토. 승인 없이 갱신/발송·자동재시도/재개 없음.
- **First files to inspect next session:** 새 모듈/문서·양쪽 새 prepared-v2(미승인v1 보존)·target/external-research-diagnostic-v4-work-20261202/final-verification.json·고정 새 승인/현재청구 답변. 지금 사용자 키·계정 재설정/서버 실행 불필요. Eclipse F5만 필요하고 실제 실행은 별도 명시 승인 진입을 사용한다.

- **Current phase / status:** 2026-12-02 KST. [진단 연결·후계 실행 계획](AI_EXTERNAL_RESEARCH_DIAGNOSTIC_PLAN_2026-12-02.md) EXTERNAL_RESEARCH_DIAGNOSTIC_V4/PLAN_REVIEW_ONLY, paidExecutionApproved=false/liveReady=false. 실제 연결/새 실행 미구현·미승인.
- **Completed in this session:** 고정11턴/SDK16·신규할당 제안$1.50·예약최대$1.37과 읽기/계정/원문 한도를 유지하고, 같은 Session/HTTP 본체의 합성/승인 모드·표준TLS/인증/공유마감·안전진단·caller 기록/중단 계약을 정의했다. consumed-v1의 exact 집합/hash를 보존한 v2의 V4 단일 후계·부분claim 소비/재개 금지·새 명시 승인 결합을 설계했다.
- **Files changed:** 새 AI_EXTERNAL_RESEARCH_DIAGNOSTIC_PLAN_2026-12-02.md·이 기록, 문서2개. 제품/프런트/설정/기존 진단·가드·실패보고서/paid/registry·준비 manifest 변경0. 검토·산술/보존/동기화 증거는 target/external-research-diagnostic-plan-20261202.
- **Tests run and results:** fixture 질문11/순서/방/목적 완전일치·허용도메인·로컬링크·Decimal 비용/미정산/예산·제안 canonical 경로 미생성 검사 PASS. 문서 변경으로 이전 Python131/Java11 재실행0. 양쪽 기존 진단 --check/부모 준비8·실제49보존입력 포함 전체61핀·문서 동기화/무관Java335/로컬설정 검증은 final-verification.json 참조.
- **Decisions / assumptions verified:** 공식 요금/모델 문서를 실제 재열람, Standard short$0.10/$0.50·long$0.20/$0.75/M·웹$0.01+검색토큰 확인. 마지막 확인누적$0.95+미정산$0.56+신규할당 제안$1.50=$3.01/여유$1.99는 역사적 예시이며 현재청구 인증이 아니다. 실행직전 B+U+1.50≤5 요구, 불명확한 예약 유지. 실제 API/TMDB/서비스DB/사용자비밀·읽기갱신/유료 claim0.
- **Open issues / blockers:** 현재 진단은 OFFLINE 전용·실제 bearer/TLS 실행 연결 없음, consumed-v1 재사용 불가. 새 형제 실행기/후계가드·새 승인/현재청구/fresh 증거는 미완료. 실제 A3 원인/웹사용량/현재청구UNKNOWN·전체실제11턴/원문지지 미검증 유지.
- **Next single feature:** 이 계획에 따른 새 형제 실행기·v2 단일 후계가드를 기본 비활성으로 구현하고 실제 호출/키조회 없이 모의 검사한다. 기존 코드/준비/증거 보존·모델/질문/한도/재시도/출처 계약 불변. 결과가 검토 가능해진 뒤 새 실제 실행 승인을 마지막 단계로 요청한다.
- **First files to inspect next session:** 새 계획·plan-review/final-verification·새 진단 모듈의 Session/OfflineHttpTransport/receive와 기존 activation claim/private 경계. 지금 사용자 추가 작업/계정·키 재설정·백엔드 실행 불필요, Eclipse F5만 필요.

- **Current phase / status:** 2026-12-02 KST. [제한 전송 진단 오프라인 보강](AI_EXTERNAL_TRANSPORT_DIAGNOSTICS_2026-12-02.md), EXTERNAL_TRANSPORT_DIAGNOSTICS_OFFLINE_V1/OFFLINE_ONLY_NOT_LIVE_READY. 양쪽 준비/검사 PASS, 실제 유료 실행/재승인 없음.
- **Completed in this session:** 별도 OFFLINE Session/주입 HTTP 연결 모의 경계가 오류enum·HTTP상태·수신단계·배정예산/경과/남은시간을 제한 투영한다. 호출자만 봉인/원장 기록하며 늦은 worker·동시 중단 후 변경을 차단한다. 실패 진단→기존 UNKNOWN/중단·예약 유지·재시도 금지와 고정11턴/SDK16/기존 분류·출처 계약을 유지한다.
- **Files changed:** external_transport_diagnostics.py·test_external_transport_diagnostics.py·ExternalTransportDiagnosticsTest.java·AI_EXTERNAL_TRANSPORT_DIAGNOSTICS_2026-12-02.md·이 기록, 총5개. 제품/프런트/설정·기존 활성화/가드/원장/잠금·실행 보고서/준비 manifest 변경0.
- **Tests run and results:** 작업본/Eclipse 각각 Python131(신규19+기존112)·Java11(신규2+목적별9) PASS, 실패/오류/skip0. 정상11턴/합성16SDK/4방22메시지·소유권/404/401/Content352 불변, A3 WEB 합성실패 발송3/수신2/완료1/예약$0.27·이후9턴 미실행을 검사했다. Eclipse 5파일 선택동기화/기존1백업·무관Java334/로컬설정 보존. 양쪽 --prepare/--check·이전 준비6/paid13·stopped9/registry/readonly 보존 검사는 final-verification.json 참조.
- **Decisions / assumptions verified:** 원문/예외문구/URL/헤더/키/입력 해시·길이 없이 고정enum/숫자만 기록한다. 불투명한 모의 transport는 UNOBSERVED/null, 모의 HTTP 연결은 실제 연결 인증이 아니다. 기본/live/approved-entry 차단·키조회0/외부 OpenAI·TMDB·서비스DB0/새유료 claim·읽기갱신0. 실제 미정산$0.56/확인누적$0.95·보수합$1.51/실제 현재청구UNKNOWN 유지.
- **Open issues / blockers:** 과거 실제 A3 원인UNKNOWN 유지, 실제9턴/원문지지·전체 통합 미완료. 새 진단은 실제 유료 transport에 아직 연결하지 않았다. 시간은 호출에 배정된 예산의 남음이며 분/전체시간 잔여 인증이 아니다. 기존 승계 슬롯은 소비됐고 재사용할 수 없다.
- **Next single feature:** 실제 호출 없이 진단 후보를 향후 승인 실행에 연결할 계약과 새 전역 승계 정책의 계획·검토. 기존 증거/한도/재시도 금지·원문 대조 기준 유지, 새 실제 실행은 별도 검토/승인 후에만 진행한다.
- **First files to inspect next session:** 새 모듈/문서·target/external-transport-diagnostics-work-20261202/final-verification.json·양쪽 새 prepared-v1, 중단9/원래13/registry/readonly/이전준비6 보존 해시. 사용자 추가 계정·키 설정/서버 실행 불필요, Eclipse F5만 필요.

- **Current phase / status:** 2026-12-02 KST. [V3 실제 통합 검증](AI_EXTERNAL_RESEARCH_V3_RUN_2026-12-02.md)은 A1 통과·A3 웹 처리 UNKNOWN으로 중단. STOPPED_A3_WEB_REMOTE_OUTCOME_UNKNOWN_NO_RETRY. 새1회 승인/승계 슬롯 소비, 재개/재시도 없음.
- **Completed in this session:** 사용자 신규 읽기+유료1회 승인·현재누적$0.95/방금확인/추가사용·처리중없음을 기록했다. 고정 TMDB4GET/공개SQL2/계정HTTP5 갱신 PASS 후 새 소스·증거·운영자 사실/예산과 승인 해시를 결합했다. 실제 SDK3(분류2/웹1), A1 외부TV261145 저장/재조회·소유권/참조 대조 PASS, A3 분류 PASS 뒤 웹 응답 처리 UNKNOWN에서 종료했다.
- **Files changed:** 새 AI_EXTERNAL_RESEARCH_V3_RUN_2026-12-02.md·이 기록, 문서2개. 실행/갱신/승인·검토 증거는 target/external-research-authorized-v3-20261202·별도 READONLY/registry/paid 고정 경로에 기록. 제품/설정/프런트/가드/기존불변준비 변경0. 새 방27~30 생성, 방27의 A1 메시지2개 저장/재조회 확인. 기존 대화 삭제/수정 없음.
- **Tests run and results:** 실제 읽기 계정/공개 사전점검 PASS. 실제 paid Java error1/skip1 종료, A1만 완료·A3중단·나머지9 NOT_RUN. 알려진 분류 사용량 입력11049/출력470/합11519, 웹 사용량·과금검색 UNKNOWN. 신규 예약$0.27/이전$0.29·합$0.56 유지, 확인누적$0.95+예약=$1.51 보수합계/실청구UNKNOWN. TMDB사전4+제품3=신규7, 공식제목GET/원문열람0, 사후추가SQL0. 문서 변경이라 이전 Java12/Python112 재실행0. 양쪽 준비 --check/과거paid13·신규paid9/registry·갱신/이전준비6 해시 보존·문서 동기화 검사는 final-verification 참조.
- **Decisions / assumptions verified:** A3는 분류 계약 거부가 아니라 WEB 발송 후 REMOTE_OUTCOME_UNKNOWN/TRANSPORT_FAILED_DETAILS_WITHHELD다. 원래 오류 종류/HTTP상태/시간·본문/웹사용량을 확보하지 못해 정확한 원인UNKNOWN이며 타임아웃으로 단정하지 않는다. 분류만의 short$0.0013399/long$0.0025623 proxy는 총비용/실청구가 아니다. 이전 예약$0.29의 정산 증명이 없어 계속 포함한다. 미실행/미사용 할당 재배정·새폴더 우회·원장 삭제 없음.
- **Open issues / blockers:** 실제9턴/원문지지·전체11턴 성공 미완료. 최종 비소유자GET/POST404·무인증POST401/22메시지/Content352 불변 검사 NOT_RUN. A3 성공저장파일 없음·사후 DB저장 여부 미대조. 과거A3 원인 복원/모델 전체 품질/실제 청구 인증 불가. 중단 뒤 웹 원격 처리/과금 결과UNKNOWN 유지.
- **Next single feature:** 새 실제 호출 없이 전송 실패의 제한된 오류enum/HTTP상태/경과·남은시간/응답 수신 단계 진단을 오프라인으로 보강하고 검사한다. 기존 승인/paid/실패 증거 보존, 모델·한도·재시도/출처 계약을 완화하지 않는다. 새 실제 실행은 별도 계획/승인 대상이다.
- **First files to inspect next session:** 새 실행 보고서/run-summary·stopped-run-sha256·registry/readonly 해시·final-verification, RemoteTransport/bounded/Session.sdk의 제한 진단 경계. 사용자 추가 서버 실행/키·계정 재설정 불필요, Eclipse F5만 필요하고 서버는 꺼 둬도 된다.

- **Current phase / status:** 2026-12-02 KST. [V3 최신 증거·승인·유료 드라이버 연결](AI_EXTERNAL_RESEARCH_ACTIVATION_2026-12-02.md) 양쪽 모의 검사 완료. EXTERNAL_RESEARCH_ACTIVATION_V1/PREPARED_NOT_APPROVED, 실행scope=EXTERNAL_RESEARCH_RECHECK_V3, paidExecutionApproved=false/liveReady=false.
- **Completed in this session:** 별도 활성화 모듈이 V3 순서/분류/서버참조/Lease를 유지하며 OFFLINE/APPROVED 동일 Session·명시 Java/MySQL 실행기와 원문 검토 대기를 연결했다. 새 READONLY 승인 후 TMDB4GET/공개SQL2/계정HTTP5 갱신 및 보고서4·receipt13 해시/freshness, 현재 요금/청구/출처검토 사실·새승인 결합을 구현했다. canonical 전역승계/새run 바인딩 fsync 후 비밀 메모리 조회·hello/발송전 재검사·부모환경 불변/자식 provider키 제거·중단 후 재개 금지를 연결했다.
- **Files changed:** 새 external_research_activation.py·test_external_research_activation.py·run_external_research_activation.ps1·ExternalResearchActivationCheck.java·ExternalResearchActivationTest.java·AI_EXTERNAL_RESEARCH_ACTIVATION_2026-12-02.md·이 기록, 총7개. 제품/프런트/설정·기존V3/가드/fixture/과거승인·paid13 변경0. 실제 승인/현재청구/fresh 증거 파일 생성0.
- **Tests run and results:** 작업본/Eclipse 각각 Python112(신규26+기존86)·Java12(신규3+목적별9) PASS, 실패/오류/skip0. 정상11턴/16합성SDK/4방22메시지/$1.37·A3부정1턴/2SDK/$0.04·합성계정helper HTTP5/서명JWT/대화쓰기0. 최초 nickname unique fixture 중복을 각각 구분해 보완했다. PowerShell AST/기본비활성·과거승인 실제CLI차단 PASS. 양쪽 --prepare/--check·모의 binding bytes 일치, 각194소스/245bytecode/13history/paid13핀. Eclipse7파일 선택동기화/기존1백업/무관Java332·로컬설정 보존. target/external-research-activation-work-20261202/final-verification.json 참조.
- **Decisions / assumptions verified:** 실제 OpenAI/TMDB/서비스DB/사용자비밀 조회·읽기갱신·유료예약/승계claim0. 새canonical READONLY/registry/paid 경로 미생성, 기존paid13/양쪽이전준비4해시 보존. private loader는 claim 뒤 Windows allowlist만 읽고 읽기 모드에 OpenAI키를 제외한다. JWT helper의 비공개 파이프도 합성 fixture로 검사했으며 실제 키를 읽지 않았다. 실제 미정산$0.29/실청구UNKNOWN 유지. 공식 요금표/모델 재열람, 실행직전 요금/청구 갱신을 대체하지 않음.
- **Open issues / blockers:** 현재 B/집계시각·추가사용/미처리 요청은 미확인, 새 READONLY/유료 승인과 fresh 증거가 없다. 실제 MySQL/계정·TMDB·제공자 인증/모델 권한·원문 지지/전체실제11턴은 미검증이다. 소스의 liveTransportConnection READY는 고정 transport/로컬 연결 준비이지 실제 제공자 접속 성공 인증이 아니다. 과거A3 원인UNKNOWN 유지.
- **Next single feature:** 사용자에게 신규1회 고정11턴/최대16SDK/$1.50·TMDB4GET/공개SQL2/계정HTTP5·영구승계1회 범위를 제시하고 새 승인·현재누적/확인시각/추가사용을 확인한다. 승인된 읽기 갱신1회→요금/청구·출처 사실 확인→새 유료 승인/해시 결합→실제 검증1회·원문 검토로 진행한다. 실패/만료 시 자동갱신/재시도·잠금 해제 없음. 이전 승인이나 다음 작업만으로 실행하지 않는다.
- **First files to inspect next session:** 새 활성화 모듈/문서·양쪽 prepared-v1/final-verification·old-approval-rejection, 새 범위 승인/현재 청구 답변. 기존 계정/키 재설정·값 채팅 전달 불필요. 별도 JVM을 사용하므로 Eclipse 서버는 꺼 둬도 되고 문서/소스 확인은 F5만 필요하다.

- **Current phase / status:** 2026-12-02 KST. [V3 새 순서·참조·승계 가드 오프라인 구현](AI_EXTERNAL_RESEARCH_RECHECK_V3_2026-12-02.md) 양쪽 PASS. EXTERNAL_RESEARCH_RECHECK_V3/OFFLINE_VERIFIED_LIVE_ACTIVATION_UNAVAILABLE, paidExecutionApproved=false/liveReady=false.
- **Completed in this session:** A1,A3,A4,A2,A5,B1,B3,B2,B4,C1,D1 질문 불변 순서·단일 서버 참조 position0/1(명시 첫 번째 A2는1)·DB 직전 assistant/소유권 재대조를 새 모듈로 연결했다. 새 scope Lease의 fsync 예약/permit·한도·출처 UNVERIFIABLE 중단·동시 중단 후 늦은 응답의 원장 수정 차단을 검사했다. 격리된 승계 primitive/승인 결합 검사에서 프로세스4·스레드8 중 각각1개 claim, 과거승인/재사용/부분잠금 실패 재개 거부를 확인했다.
- **Files changed:** 새 external_research_recheck_v3.py·test_external_research_recheck_v3.py·ExternalResearchRecheckV3Check.java·ExternalResearchRecheckV3Test.java·AI_EXTERNAL_RESEARCH_RECHECK_V3_2026-12-02.md·이 기록, 총6개. 제품/설정/프런트·기존 fixture/가드/연결/승인·paid13 변경0.
- **Tests run and results:** 작업본/Eclipse 각각 Python86(신규22+기존64)·Java12(신규3+목적별9) PASS, 실패/오류/skip0. position0/1 정상 각각11턴/16합성 SDK/4방22메시지/$1.37·비소유자404/무인증401; 새 순서 A3 부정은1턴/2합성 SDK/$0.04 후 중단, 이후 발송/저장0. 최초 샌드박스 로컬 소켓 차단은 loopback 권한 실행으로 재검증했다. 양쪽 --prepare/--check 및 모의 binding bytes 일치, 각188소스/238bytecode/12history/paid13핀. Eclipse6파일 선택동기화/기존1백업·무관Java330/로컬설정 보존. target/external-research-recheck-v3-work-20261202/final-verification.json 참조.
- **Decisions / assumptions verified:** V3는 응답 보정/과거 가드 변경 없이 서버 저장 식별만 신뢰한다. 실제 진입 옵션은 파일/키/claim 전 차단하며 claim_successor도 검증 후 LIVE_ACTIVATION_NOT_IMPLEMENTED에서 중단한다. _validated_claim/_claim은 격리 모의 검사용 결합/잠금 primitive로만 사용했다. 실제 OpenAI/TMDB/서비스DB/키조회·신규 유료예약/승계 claim0, canonical 새 registry/paid 폴더 미생성. 기존13증거·이전 불변준비 보존, 실제 미정산$0.29/실청구UNKNOWN 유지.
- **Open issues / blockers:** 최신 읽기/계정·요금/청구 증명과 유료 transport/Java 런처·실행직전 재검사 연결은 아직 없다. 새 준비는 오프라인 전용이며 실제 전송 가능 인증이 아니다. 실제A3 원인UNKNOWN·수정 지침의 모델 품질/원문 지지/전체 실제11턴 미완료 유지. 새로운 유료승인/현재청구 확인도 미완료다.
- **Next single feature:** 새 scope의 최신 읽기 증거/계정·요금·청구 확인 계약과 유료 드라이버를 승계 가드에 연결하는 별도 기본 비활성 활성화 준비·모의 검사. 실제 claim은 canonical 전용/부모13·새 불변준비·최신 증명/새 승인에 묶고 실패 시 재개 금지. 그 결과가 검토 가능한 뒤 새 유료1회 승인 및 현재 청구 확인을 요청한다.
- **First files to inspect next session:** 새 V3 모듈/문서·양쪽 prepared-v1·final-verification, 기존 driver/evidence adapter의 읽기 증거·별도 JVM 실행/원문 검토 경계. 지금 사용자 계정/키 설정·백엔드 실행 불필요, Eclipse F5만 필요. 비밀 값 채팅 요청 금지.

- **Current phase / status:** 2026-12-02 KST. [수정본 실제 재검증 계획](AI_EXTERNAL_RESEARCH_RECHECK_PLAN_2026-12-02.md) 작성·문서/산술 검토 완료. 제안 EXTERNAL_RESEARCH_RECHECK_V3/PLAN_REVIEW_ONLY, paidExecutionApproved=false/liveReady=false.
- **Completed in this session:** 핵심7+안전4의 고정11턴을 관람평 우선 순서로 정리했다. 분류11/웹5/SDK16·예약최대$1.37/할당제안$1.50·새TMDB37GET(갱신4+제품33)/사전READ ONLY2·원문/표본/기간·중단 기준을 명시했다. 서버 단일참조 position0/1 동등성·기존13파일을 보존하는 새전역승계 가드·진입점의 구현/모의검사/새승인 조건을 구분했다.
- **Files changed:** 새 AI_EXTERNAL_RESEARCH_RECHECK_PLAN_2026-12-02.md·이 기록, 문서2개. 제품/설정/기존가드·순서fixture/불변준비/승인/paid원장 변경0. proposal-review/pricing-review·검증/동기화 증거는 target/external-research-recheck-plan-20261202에만 기록.
- **Tests run and results:** 기존fixture의 질문11개 완전일치·순서/목적/횟수·Decimal 비용/예산 산술·로컬링크·제안실행경로 미생성 확인 PASS. 공식 요금/모델 문서 실제 열람 및 양쪽 기존 오프라인 --check·prepared-v2 해시/paid13 보존 검사. 코드변경 없어 이전 Java11/Python64 재실행0. Eclipse문서2개 선택동기화/기존1백업·2쌍해시·무관Java330/로컬설정 보존, final-verification.json 참조.
- **Decisions / assumptions verified:** 12-02 17:07 KST 공식 gpt-6-luna Standard short$0.10/$0.50·long$0.20/$0.75/M·웹$0.01+검색토큰·ctx1,050,000 확인. 분류proxy$0.0106/웹$0.2206은 청구상한이 아님. 과거$0.94+미정산예약$0.29+새할당제안$1.50=$2.73은 역사적 예시이며 현재잔액증명이 아니다. 실행직전 B+U+1.50≤5·새승인 필요. 이번 실제 OpenAI/TMDB/서비스DB/키조회/갱신/새예약·승인·레지스트리 생성0.
- **Open issues / blockers:** 새순서·동등참조가드·전역승계진입점은 아직 미구현이며 기존승인/오프라인준비만으로 새유료 실행 불가. 현재누적/집계시각·추가사용·출처/식별·계정상태는 미갱신. 실제A3 원인UNKNOWN·전체실제통합/원문지지 미완료 유지. 계정/키 재설정이나 서버 실행을 현재 요구하지 않음.
- **Next single feature:** 새 scope의 진입점·순서/참조 계약·전역승계 가드를 기본 비활성으로 구현하고 발송 없는 모의 검사를 완료한다. 과거잠금/증거/불변준비 보존·자동재개/동일scope재실행 금지. 그 결과가 검토 가능해진 뒤 현재청구 확인과 실제 유료승인을 요청하며 이번 계획을 승인으로 해석하지 않는다.
- **First files to inspect next session:** 새계획·proposal-review/pricing-review·final-verification, CanonicalLease/DiagnosticSession·새 오프라인 snapshot 및 부모paid13 해시. 사용자 추가설정/백엔드 실행 불필요·Eclipse F5만, 비밀 값 채팅 요청 금지.

- **Current phase / status:** 2026-12-02 KST. [수정 제품 고정11턴 오프라인 통합 연결](AI_EXTERNAL_RESEARCH_REGRESSION_2026-12-02.md) 완료·양쪽 PASS. EXTERNAL_RESEARCH_OFFLINE_REGRESSION_V2/OFFLINE_PREPARED_NO_PAID_ENTRY, liveReady=false.
- **Completed in this session:** 새 오프라인 전용 연결이 DiagnosticSession과 exact SyntheticTransport만 선택하고 수정된 목적별 분류 지침을 실제 SDK 요청마다 확인한다. 작업본의 검토된 main1개 변경·기존 소스/증거와 Eclipse의 작업 전 기존20입력 차이를 각자 고정했다. 기존 고정11턴 run을 재사용해 저장/재조회·소유권·비소유자404/무인증401·22메시지와 합성A3 사용량→진단→중단을 확인했다.
- **Files changed:** 새 external_research_regression.py·test_external_research_regression.py·ExternalResearchRegressionTest.java·AI_EXTERNAL_RESEARCH_REGRESSION_2026-12-02.md·이 기록, 총5파일. 제품main/프런트/설정·기존가드/진단/유료진입점·승인/paid원장 변경0.
- **Tests run and results:** 작업본/Eclipse 각각 Java11 PASS(새통합2+목적별9), Python64 PASS(새9+기존55), 실패/오류/skip0. 정상11턴/SDK16/4방22메시지·합성예약$1.37 및 부정A3/SDK4/2턴/$0.29·후속저장0 PASS. 독립 정상/부정 실행의 offline-binding bytes가 각자 prepared-v2와 일치. 양쪽 --prepare/--check PASS, 각182소스/232bytecode/11history/paid13핀. Eclipse5파일 선택동기화/기존1백업/무관Java329·로컬설정 보존. 증거 target/external-research-regression-work-20261202/final-verification.json.
- **Decisions / assumptions verified:** 초기v1은 소스 동일성 가정으로 Eclipse Java19/설정1의 기존 차이에서 앱실행 전 차단됐다. 작업 전 해시로 기존 차이를 확인하고 별도 v2에서 각복사본을 고정했으며 v1/기존manifest를 덮어쓰지 않았다. Eclipse 채팅 main은 예외로 덮어쓸 수 없다. 실제 OpenAI/TMDB/서비스DB/키조회·추가승인/실제예약/기존실행 재개0. 모의H2/계정/예약만 사용, 실제 미확정예약$0.29/실청구UNKNOWN 보존.
- **Open issues / blockers:** 새 준비는 오프라인 전용이며 유료실행/승인검증/최신가격·출처·계정·청구 갱신 기능이 없다. 구 driver/diagnostic 준비의 제품변경 차단은 그대로 유지. 실제A3 거부필드/원인UNKNOWN·실제8사례/원문지지/전체11턴 성공 미확인. 양쪽전체checkout의 동일성이나 실제모델 분류 품질을 인증하지 않는다.
- **Next single feature:** 별도 실제 재검증 계획을 구체화한다. 최소 고정시나리오·새진입점/기존잠금보존·현재청구/미확정예약/비용한도·읽기전용갱신/원문대조·승인조건을 검토 가능한 문서로 준비하며 새유료호출은 계획 검토·명시승인 전 진행하지 않는다.
- **First files to inspect next session:** 새 연결/문서·양쪽prepared-v2 및 test-and-binding-results·eclipse-baseline-v1·v1 retirement, 기존 실제실행결과/paid13보존·새 검증에 필요한 최소범위. 사용자 설정/백엔드 실행 불필요·Eclipse F5만, 과거키/원문 불필요 열람 금지.

- **Current phase / status:** 2026-12-02 KST. [목적별 외부 연구 분류 지침 수정](AI_RESEARCH_CLASSIFIER_SCOPE_FIX_2026-12-02.md) 완료·양쪽 오프라인 회귀 PASS. 실제 모델 품질/A3 실패 해결은 미확인.
- **Completed in this session:** OpenAiClient의 OTT/관람평/흥행 예외를 기존 ResearchSources 목적별 허용 출처와 독립 연결했다. 카탈로그 및 TMDB_EXTERNAL 한 작품의 공개 연구를 명시하고 metadata만으로 읽히던 외부 안내를 수정했다. 기본 웹비활성/비지원 출처의 예외 미활성, 기존 참조·개인반응 격리·불확실성·비용한도는 유지했다.
- **Files changed:** OpenAiClient.java·새 ResearchClassifierInstructionsTest.java·AI_RESEARCH_CLASSIFIER_SCOPE_FIX_2026-12-02.md·이 기록, 총4파일. 프런트/설정/schema/파서/라우터/출처정책·frozen가드/승인/paid원장 변경0.
- **Tests run and results:** 작업본/Eclipse 각각 Java71 PASS(신규9+기존62), 실패/오류/skip0. 신규8출처×웹2×참조2=32 및 기본/위조텍스트1, 합성SDK33요청; 기존 HTTP/JWT/히스토리/H2 인수1·연구10 등 회귀 포함. Python/프런트 변경 없어 이전검사 재실행0. Eclipse4파일 선택동기화/기존2백업/4쌍해시·무관Java327/로컬설정 보존. 증거 target/research-classifier-scope-fix-20261202/final-verification.json.
- **Decisions / assumptions verified:** 공식 OpenAI 프롬프트/Structured Outputs 지침 확인 후 서버 업무검증 유지. 제품 변경으로 구 driver/diagnostic driver check는 PREPARATION_DRIFT_NO_AUTOMATIC_REPIN으로 예상 차단됨. 과거 핀을 새로 만들거나 덮어쓰지 않음. 실제 OpenAI/TMDB/서비스DB/환경키조회·추가승인/예약/기존실행 재개0, 미확정 예약$0.29/실청구UNKNOWN 유지.
- **Open issues / blockers:** 과거A3 원본분류/정확한 거부필드 미보존·원인UNKNOWN, 실제 외부 관람평 원문 지지/나머지8사례/전체11턴 성공 미확인. 새프롬프트의 실제 모델 선택 정확도도 미검증. 과거 준비는 수정본의 실행 근거로 사용 불가하며 단일 paid잠금·13증거 보존을 계속 적용한다.
- **Next single feature:** 수정 제품의 고정11턴을 위한 별도 오프라인 통합 회귀 연결과 현재 소스에 맞는 준비 범위 정리. 과거 준비/승인 재사용·핀 덮어쓰기·새 유료 실행/잠금 재개 없이 진행한다.
- **First files to inspect next session:** 새 수정 문서/테스트·product-change.diff·historical-preparation-impact, DiagnosticSession 새연결의 snapshot/parent검사와 고정11턴 SDK/H2 검사. 적용 시 Eclipse F5 후 RecommendApplication 실행(이미 실행중이면 중지/재실행); Eclipse 자체/계정/키 재설정 불필요. 오프라인 작업 중 백엔드는 꺼도 됨.

- **Current phase / status:** 2026-12-02 KST. [외부 관람평 후속 분류 계약 오프라인 점검](AI_EXTERNAL_REVIEW_CONTRACT_AUDIT_2026-12-02.md) 완료, PASS_CONTRACT_AUDIT_WITH_GAPS. 실제 A3 원인 UNKNOWN·제품 수정/유료 재실행 없음.
- **Completed in this session:** 고정 A3/A4 질문과 14개 합성 응답을 실제 SDK loopback 요청·schema·제품 파서/라우터·변경 없는 frozen guard로 대조했다. 외부 연구를 catalog로 한정한 분류 문구와 OTT 도메인에 종속된 연구 예외 활성 조건을 확인했다. 정상 position=1/이전 turn 참조의 제품 수용과 가드 거부, schema 수용/파서 거부, 모호·위조 참조의 안전 중단을 구분했다.
- **Files changed:** 새 ExternalReviewContractAuditTest.java·test_external_review_contract_audit.py·external_review_contract_schema_check.cjs·AI_EXTERNAL_REVIEW_CONTRACT_AUDIT_2026-12-02.md·이 기록, 총5파일. 제품main/프런트/설정·기존 지침/schema/가드·승인/원장 변경0.
- **Tests run and results:** 작업본/Eclipse 각각 Java63 PASS(신규2+관련61), Python58 PASS(신규3+기존55), failure/error/skip0. 실제 전송 schema를 기존 Ajv6.12.6으로14사례 대조, 도메인4설정 관측·독립 보고서3개 구조 동등 PASS. 최초 loopback 권한·빈 도메인 fixture·생성물 선행/로그폴더·Eclipse Ajv경로 오류는 보완 후 통과. 기존 driver/diagnostic driver --check PASS. Eclipse5파일 선택동기화/기존1백업/5쌍해시·무관Java327/로컬설정 보존, target/external-review-contract-audit-20261202/final-verification.json 참조.
- **Decisions / assumptions verified:** 14합성에서 schema13수용/1거부·제품파싱11/3·외부상세호출4/미호출10·frozen가드4/10은 서로 다른 계약 관측이며 모델 정확도가 아니다. 신규SDK18회는 소유 loopback 합성 응답만 사용. 실제 OpenAI/TMDB/서비스DB/키조회·추가승인/예약·기존실행 재개0. 과거 paid13파일/잠금/$0.29예약·실청구UNKNOWN과 기존 immutable 준비 핀 보존.
- **Open issues / blockers:** 정적 불일치를 실제 A3 실패 원인으로 단정할 수 없고 원래 분류 JSON/거부필드는 미보존 상태다. 외부 관람평 실제 원문 지지·미실행8사례·전체11턴 통합 성공은 미확인 유지. 새 테스트의 외부 상세 말단은 mock이며 기존 연구10회귀로 목적/출처/동일성 경계를 별도 확인했다.
- **Next single feature:** 분류 지침의 외부 작품 연구 범위와 목적별 도메인 활성 조건을 제품 지원과 일치시키는 작은 수정 및 오프라인 회귀. 참조/보안/불확실성·비용한도/frozen가드 유지. 제품 변경 시 과거 준비 핀의 효력 범위를 명시하고 덮어쓰지 않으며 유료 호출은 진행하지 않는다.
- **First files to inspect next session:** 새 감사 문서/contract-comparison·instruction-observations, OpenAiClient.classify 지침 조립, ResearchSources/KoreanOttSources.domains, 새 감사 테스트·ExternalResearchEnrichmentTest. Eclipse F5만·백엔드 꺼도 됨, 사용자 추가 설정/실제키 불필요.

- **Current phase / status:** 2026-12-02 KST. [진단 Session 실행 연결 버전](AI_EXTERNAL_DIAGNOSTIC_DRIVER_2026-12-02.md) 준비·양쪽 모의 통합 PASS. PREPARED_NOT_APPROVED/liveReady=false, 실제 후속 유료 슬롯 차단 유지.
- **Completed in this session:** 새 diagnostic driver의 동일 create_session에서 offline/paid 양쪽 DiagnosticSession을 명시 선택했다. 새6소스/자체Java테스트bytecode·과거adapter/driver/중단13파일 핀, 새scope+manifest 승인바인딩·기존공통시간/비용/출처검사·미확정예약$0.29 유지·실행직전hello 재검사를 연결했다. 기존 전역paid경로 존재 시 승인/키 조회 전 차단한다.
- **Files changed:** 새 external_integration_v2_diagnostic_driver.py·test_external_integration_v2_diagnostic_driver.py·ExternalDiagnosticDriverTest.java·AI_EXTERNAL_DIAGNOSTIC_DRIVER_2026-12-02.md·이 기록, 총5파일. 기존 진단2파일은 변경 없이 추가 핀. 제품main/프런트/설정·구driver8소스/226class/과거승인 변경0.
- **Tests run and results:** 작업본/Eclipse 각각 Python55 PASS(새10+기존45), Java4 PASS(새모의2+기존driver2), failure/error/skip0. 실제SDK/HTTP/JWT/H2의 합성11턴/16요청/22메시지·소유권 검사/$1.37와 합성A3거부/4요청/$0.29/REFERENCE_TURN 진단·추가발송0 PASS. 새 --prepare/--check·구driver --check PASS, 실제기존승인 --approved-entry 및 --live 차단 PASS. Eclipse5파일 선택동기화/기존1백업/5쌍해시·무관Java326/로컬설정 보존. 증거 target/external-v2-diagnostic-driver-work-20261202/final-verification.json.
- **Decisions / assumptions verified:** 새준비는 target/external-v2-diagnostic-driver-preparation-20261202/prepared-v1.json, scope EXTERNAL_DIAGNOSTIC_DRIVER_V1. 과거승인은 사용하지 않고 검증용 정규화는 복사에만 적용. 현재검토 기준 확인지출+미확정예약 최소$1.23 유지, 신규할당$1.50/최대예약$1.37·기존한도 동일. 실제 OpenAI/TMDB/서비스MySQL/비공개키조회/추가유료승인·예약/기존원장재개0. 모의용H2/임시서버와 원장만 사용.
- **Open issues / blockers:** 전역 paid run.lock은 이미 사용됐고13파일/$0.29예약을 보존하므로 새승인만으로 두번째실행 불가. 새버전준비는 유료재실행 허용/실제원문품질/전체통합 성공 인증이 아니다. 과거A3 실제거부필드·미실행8사례/실제신규방비소유자격리는 여전히 미확인. 추가청구/미확정 정산도 새로 확인하지 않음.
- **Next single feature:** 추가유료호출 없이 관람평 후속질문의 분류 프롬프트·schema·제품 라우팅·고정가드 기대값이 일치하는지 오프라인 계약 점검. 합성 사례로 경계를 재현하되 과거A3 원인을 복원/단정하지 않고 기존승인·실패원장은 보존한다.
- **First files to inspect next session:** 새연결 문서/모듈·prepared-v1·양쪽Java/Python결과, OpenAiClient 분류지침/ClassifierPlan·ChatRouter·bridge.classifier·DiagnosticSession. Eclipse F5만·운영백엔드 꺼도 됨, 실제키/과거유료원문 불필요 열람 금지.

- **Current phase / status:** 2026-12-02 KST. [분류 계약 안전진단](AI_EXTERNAL_CLASSIFIER_DIAGNOSTICS_2026-12-02.md) 모듈·선택형 Session 오프라인 검증 PASS. 실제 추가 유료 호출/기존 실행 재개0.
- **Completed in this session:** frozen classifier의 승인·거부를 그대로 사용하고 루트/constraints/route/참조 등 고정 거부 코드·필드 경로·타입/허용enum만 반환하는 diagnose를 추가했다. DiagnosticSession은 RECEIVED 뒤 세션 스레드에서 진단→중단을 기록하며 호출별 관찰 상자·transport 복원으로 늦은 결과의 journal 변경을 차단한다. 구 브리지/드라이버는 수정하지 않았다.
- **Files changed:** 새 external_integration_v2_classifier_diagnostics.py·test_external_integration_v2_classifier_diagnostics.py·AI_EXTERNAL_CLASSIFIER_DIAGNOSTICS_2026-12-02.md·이 기록, 총4파일. 제품 Java/프런트/설정·기존8소스/226class·과거 승인/manifest 변경0.
- **Tests run and results:** 작업본/Eclipse 각각 Python45 PASS(새17+기존브리지16/원장12). 고정11·변형517사례 판정차등 일치, private canary 비기록·인증loopback HTTP·합성11턴16요청/$1.37·합성A3거부/$0.29·진단쓰기실패/타임아웃후불변 PASS. 첫 새 HTTP fixture 경로 오류1을 실제 /v1/responses로 수정 후 통과. 기본 DISABLED/구driver --check PASS. Java변경없어 이전39 회귀 재실행0. Eclipse4파일 선택동기화/기존1백업/4쌍해시·무관Java326/로컬설정 보존. 증거 target/external-v2-classifier-diagnostics-20261202/final-verification.json.
- **Decisions / assumptions verified:** 진단에 실제 제목·숫자·알수없는키/constraints·본문/refusal/reasoning·예외메시지·문자열hash/길이를 남기지 않음. worker는 journal을 쓰지 않고 사용량 미확인을 분류거부로 오인하지 않음. 이번 실제 OpenAI/TMDB/서비스DB/키조회/추가예약/앱재시작0; 합성 원장만 사용. 과거 실패paid13파일/잠금/$0.29 예약은 hash-only 보존 검증.
- **Open issues / blockers:** 과거 A3의 실제 JSON/정확한 불일치 필드는 여전히 미확정이며 합성 예제를 원인으로 주장하지 않음. 기존 유료 진입점에는 새 Session이 자동 연결되지 않는다. 진단 보강은 분류 규칙 수정·실제 실패 해결·전체11턴 성공 인증이 아니다. 신규방 비소유자격리/관람평·순위·내부영화 실제 검증도 미완료 유지.
- **Next single feature:** 새 DiagnosticSession을 후속 실행용 별도 연결 버전에 명시적으로 선택하고 새 파일 핀·동일 한도/승인·공통잠금 유지와 모의 통합을 검사한다. 추가 유료 호출/기존 승인 재사용/실패 원장 재개 없이 준비한다.
- **First files to inspect next session:** 새 진단 모듈/문서/45검사결과·DiagnosticSession.sdk/stop와 frozen Session.sdk, 기존 실행 연결의 Session 생성 위치·실패paid 보존해시. Eclipse F5만, 백엔드 꺼도 됨. 키/기존 유료 원문 불필요 열람 금지.

- **Current phase / status:** 2026-12-02 KST. [고정 v2 실제 실행](AI_EXTERNAL_INTEGRATION_V2_RUN_2026-12-02.md)은 A3 CLASSIFICATION_MISMATCH로 STOPPED_REVIEW_REQUIRED. 사용자 승인1회 사용·재시도/재개0·전체 통합 미완료.
- **Completed in this session:** 사용자 “읽기전용 갱신과 유료 검증1회 승인”을 고정11턴/SDK16·할당$1.50/갱신4GET·DB2에 바인딩했다. 만료 자료를 보존한 새 감사/연결·승인에서 실제 갱신 PASS 후 기존 전역paidlease1곳으로 실행했다. A1 외부TV261145 저장/재조회 PASS, A2 OTT는 무출처 안전안내 SAFE_ABSTENTION 검토 후 진행, A3 분류 기대계약 불일치로 중단. 후속8사례 NOT_RUN.
- **Files changed:** 새 AI_EXTERNAL_INTEGRATION_V2_RUN_2026-12-02.md·이 기록, 문서2개. 일회성 새 감사/별도Java·연결/합성검사/승인/분석은 target/external-v2-approved-{preflight,execution}-20261202, 실제 증거는 기존 단일 target/external-integration-authorized-v1. 제품/설정/구 핀 변경0.
- **Tests run and results:** 새 Python합성7+8/Java독립합성1/PS AST PASS. 실제 갱신15:22 KST: TMDB4GET·DB READ ONLY2배치/쓰기0. 실제 수동 DriverCheck는 A3 중단으로 실패/전체미완료. SDK4(분류3/웹1) 모두 completed사용량, 입력26010/출력1135/전체27145·보고검색1, 제품TMDB3/공식자동제목GET0. 사후 새방23~26·Content352 한정 READ ONLY1배치로 방4/총메시지4(A1/A2)/A3추가0·공개식별일치 확인. Eclipse문서2개/기존1백업/2쌍해시·무관Java326/로컬설정 보존. 이전 양쪽 Python116/Java39 회귀 재실행0, final-verification.json 참조.
- **Decisions / assumptions verified:** 내부예약$0.29/한도$1.50 유지·실청구UNKNOWN, 할인제외short usage proxy$0.0131685/long보수proxy$0.01605325는 실제청구아님. 신규TMDB갱신4+제품3=7, 읽기전용흐름22/제품포함25·검토최대55 안. A2 실제 OTT주장/후보URL없음을 검토한 뒤 빈근거+별도이유/정확한저장응답해시 review를 원자게시, 원문확보성공으로 처리0·humanPENDING. journal체인/4permit·4완료 대응 PASS. 사용자 기존$0.94를 새 실제누적으로 갱신하지 않음.
- **Open issues / blockers:** A3 정확한 불일치 필드/분류JSON이 안전진단에 남지 않아 원인필드 미확정. 실제 신규방 비소유자GET/POST404·무인증401·최종22메시지 검사는 미도달/미실행. 나머지OTT·관람평·순위·내부영화 경로 품질 미검증. 실패paid13파일/잠금·예약 보존, 삭제/환급/대체문구/재발송0. 실제 검증 별도서버 종료·Eclipse 서버 재시작 불필요.
- **Next single feature:** 추가 유료 호출 없이 분류 계약 거부의 안전한 세부 진단(거부 지점·허용 구조/필드 상태)과 오프라인 검사를 보강한다. 이번에 보존하지 않은 실제 필드를 복원/추정하지 않으며 이번 승인으로 같은 실행을 재개하지 않는다.
- **First files to inspect next session:** 새 결과문서·outcome-summary/run-analysis/post-stop-db-report/stopped-run-sha256/final-verification, bridge.classifier/Session.sdk·제품분류schema/거부진단. 기존유료 원문/키는 불필요하게 읽지 않는다. Eclipse F5만, 백엔드 꺼도 됨.

- **Current phase / status:** 2026-12-02 KST. [최종 실행 조건 검토](AI_EXTERNAL_INTEGRATION_V2_FINAL_REVIEW_2026-12-02.md) 완료/조건부 보류. REVIEW_COMPLETE_WITH_CONDITIONS·paidExecutionApproved=false/liveReady=false.
- **Completed in this session:** 공식 Standard 요금/모델 컨텍스트·기존 비용 산식 재확인, 사용자 추가사용/처리중요청없음 재확인, 공개 원문3URL 접근성 구분, 원문 대조/근거파일→review 원자게시/15분 마감 절차를 구체화했다. 별도 임의포트 Spring 서버·컨텍스트 종료 코드를 확인해 Eclipse8080은 꺼도 됨을 안내했다.
- **Files changed:** 새 AI_EXTERNAL_INTEGRATION_V2_FINAL_REVIEW_2026-12-02.md·이 기록, 문서2개. TLS진단/좁은 검토 receipt/동기화·보존 증거는 target/external-v2-final-review-20261202에만 보관. 앱/설정/기존 소스·manifest/관측 변경0.
- **Tests run and results:** 실제 api.openai.com:443 TLS1회 PASS(TLSv1.3/인증서·호스트검증), HTTP/API/키조회0·재시도0. --check/--readiness PASS 및 Decimal 비용·예산/12-02 기준31일 경계/독립 서버 코드 검토 PASS. Netflix KR TV 차트 열람가능·KOBIS 조회폼만/대상행 미확인·나무위키 도구열람실패(원인추정/우회/재검색0). 제품변경없어 이전 양쪽 Python116/Java39 회귀 재실행0. Eclipse문서2개 선택동기화/기존1백업/2쌍해시·무관Java326/로컬설정 보존, final-verification.json 참조.
- **Decisions / assumptions verified:** gpt-6-luna Standard short입력/출력$0.10/$0.50·long$0.20/$0.75/M·웹$0.01/회+검색토큰으로 분류proxy$0.0106/웹$0.2206, 예약최대$1.37/할당$1.50 유지. 사용자 추가사용·처리중요청없음 답변으로 누적$0.94/잔여$4.06/할당후$2.56 기준 유지; 제공자 집계시각 인증과 구분. 이번 OpenAI/TMDB/서비스DB 호출·쓰기/새유료예약/실제승인파일·paidlease생성/서버시작·종료0.
- **Open issues / blockers:** 실제 제공자 인증/모델권한/응답과 인용별 원문 지지·신규방격리/저장 재조회는 미실행. 공개 원문 접근은 부분 확인이며 KOBIS0건을 관객수0으로, 나무위키 실패를403/삭제로 해석하지 않음. 5개 승인조건 일괄READY0. 23:59감사 신선도 경계12-02 00:28:59 KST; 자동갱신0·기존 보고서 덮어쓰기0.
- **Next single feature:** 사용자가 고정11턴/SDK최대16/신규할당$1.50 유료실행 범위를 명시 승인하면 최신 조건·신선도를 마지막으로 확인해 1회 실행. 만료 시 먼저 추가1회 읽기전용 범위와 새증거 연결 버전을 구체화하고 기존 잠금/기록은 보존. 준비 중 신선도만 반복 소진하지 않음.
- **First files to inspect next session:** 새 최종검토서·review-receipt/tls-report/final-verification·어댑터 prepared-v2와 기존 감사/계정 증거·bridge WAIT_SOURCE_REVIEW. 지금 추가설정/백엔드실행 불필요·문서는 Eclipse F5; 실제 드라이버 실행 때 MySQL 필요. 키/비밀번호 채팅요청금지.

- **Current phase / status:** 2026-12-02 KST. 새 재검증 증거 어댑터 준비·양쪽 오프라인 검사 PASS. PREPARED_NOT_APPROVED/liveReady=false, 실제 유료 실행 미승인.
- **Completed in this session:** [증거 어댑터](AI_EXTERNAL_INTEGRATION_V2_EVIDENCE_ADAPTER_2026-12-02.md)로 23:59 감사 준비/보고서·원문3개·GET영수증4개·실제 계정16/17 증거를 별도 고정 진입점에 연결했다. 승인 scope/버전·예산/신선도·기존 공통 paidlease·Java handshake 재검사·비공개 환경 wrapper를 추가했다. 과거 보고서의 paidAdapterImplemented=false와 기존 driver 허용2경로는 보존했다.
- **Files changed:** external_integration_v2_evidence_adapter.py·test_external_integration_v2_evidence_adapter.py·run_external_integration_v2_evidence.ps1·새 상세문서·이 기록, 총5파일. 기존 start_backend_with_user_env.ps1은 변경 없이 추가 핀. 새 운영 준비는 target/external-integration-v2-evidence-adapter-20261202/prepared-v2.json.
- **Tests run and results:** 작업본/Eclipse 각각 Python116 PASS(기존103/새13). 최초 Eclipse13오류는 테스트의 작업본 target 의존성으로 확인해 완전 합성 fixture로 수정; 첫 prepared-v1.json은 덮어쓰지 않고 보존/미사용, 수정본 v2를 별도 고정했다. PS AST/기본 비활성 PASS, 실제 --prepare/--check/--readiness 및 기존 driver --check PASS, 승인파일누락/--live 차단 PASS. Java/제품소스 변경0으로 이전 Java39 회귀 재실행0. Eclipse5파일 선택동기화/기존1백업/5쌍해시·무관Java326/로컬설정 보존. 최종 증거 target/external-v2-evidence-adapter-work-20261202/final-verification.json.
- **Decisions / assumptions verified:** 이번 작업의 OpenAI/TMDB/서비스DB 호출·쓰기/유료예약/실제승인파일/paidlease 생성·앱재시작0. 고정11턴/SDK16(분류11/웹5)/최대예약$1.37·할당$1.50·제품33GET 유지, 사용자 확인 누적$0.94 아래의 승인 청구액 거부. 기존 driver8소스/226바이트코드·감사 준비/원문·계정 성공 증거 보존. 실제 새 증거 신선도 검사 PASS, 보수적 경계 12-02 00:28:59 KST이며 자동재조회0.
- **Open issues / blockers:** 실제 유료 SDK·원문 지지 대조·신규방 소유권/저장 재조회·실제 Java 자식 환경 전달은 미실행. 현행 요금/기준 이후 청구·미확정 예약/원문 접근/실행 연결의 최종 검토와 명시적 유료 요청 필요; 5개 READY를 임의 생성하지 않음. 만료 후 같은 자료의 시간 갱신·기존 경로 복사 금지. 일반추천 빈후보 진단 별도.
- **Next single feature:** 고정11턴 유료 실행 전 최종 조건 검토(요금·예산기준시각·원문 대조 접근·실행 연결). 승인 파일은 실제 명시적 유료 요청과 전체 조건 충족 후에만 생성하며, 만료 시 추가 공개조회 범위를 먼저 구체화한다.
- **First files to inspect next session:** 새 어댑터 문서/prepare-v2·prerequisites/launch_paid·계정 성공 및 재검증 원문·기존 실행검토 예산/원문 대조 기준. 계정/키 재입력·백엔드 재시작 불필요, Eclipse F5. 새로운 설정값·키·비밀번호를 채팅에 요청하지 않는다.

- **Current phase / status:** 2026-12-02 KST. 12-01 23:59:20 관측의 추가공개사실재검증 PASS. READ_ONLY_REVALIDATION_READY_NO_PAID_ADAPTER/liveReady=false·유료미승인.
- **Completed in this session:** 사용자재검증요청에 새최대4GET/DB읽기2범위를고정해 실제초기DB→제품TMDB검색/상위2상세/영화대조→최종DB를각1회 실행했다. 영화352/1154154·외부TV261145식별/부재·스키마/전후사실/순서 일치. [재검증 결과·한계](AI_EXTERNAL_INTEGRATION_V2_REVALIDATION_2026-12-01.md)에 기존유료가드미연결을명시했다.
- **Files changed:** 새 AI_EXTERNAL_INTEGRATION_V2_REVALIDATION_2026-12-01.md·이기록, 문서2개. 일회성Python/PS/Java·합성검사/별도컴파일·실제증거는target/external-v2-revalidation-20261201에만보관. 제품/설정/기존핀·관측·계정/유료기록 변경0.
- **Tests run and results:** Java독립합성제품경로1 PASS(4회/5번째차단/중복거부)·Python7 PASS·PS AST PASS. 합성JDK소켓권한/검색·상세제목fixture실패수정후 실제조회시작. 실제TMDB4GET/새상한4·DB READ ONLY2배치/쓰기0·OpenAI/유료예약/앱재시작0, 실제재시도0. 종합12-01 23:59:20/가장이른증거30분경계12-02 00:28:59 KST. Eclipse문서2개선택동기화/기존1백업/2쌍해시·Java326/로컬설정보존. 앱소스변경없어 이전양쪽Java39/Python103회귀 재실행0. 증거 target/external-v2-revalidation-20261201/final-verification.json.
- **Decisions / assumptions verified:** 이전실제14+이번4=통합흐름18GET/향후제품33이면51, 이전미사용할당재배정0·제품33/비용한도변경0. 기존유료가드의2경로제한/만료거부유지, 새감사경로거부검사PASS·보고서복사/시간변조/paidlease생성0. 사용자계정16/17/예산$0.94·잔여$4.06 기준유지.
- **Open issues / blockers:** 새읽기전용증거는현재유료driver에연결되지않음. 실제신규방격리/저장재조회·Java자식환경/실행JVM산출물/원문대조·현행요금/기준이후예산·유료SDK미검증. 신선도만료시자동재조회0. 일반추천빈후보진단별도.
- **Next single feature:** 새재검증증거를소비할유료가드연결/실행전조건구체화. 기존단일paidlease/미확정예약/명시적유료요청·신선도/원문대조조건유지,이번PASS를유료실행승인으로사용하지않음.
- **First files to inspect next session:** 새재검증문서·target prepared/live/readiness/원문3개·final-verification, 기존driver validate_readiness/approved_entry/launch_paid·계정성공증거·예산기준. 키/계정값채팅요청금지·과거본문hash-only. 추가계정설정/백엔드재시작불필요, Eclipse F5.

- **Current phase / status:** 2026-12-01 KST. 사용자백엔드실행후 실제2계정 인증 점검 PASS. ACCOUNT_AUTH_READINESS_PASS·유료실행 미승인.
- **Completed in this session:** [실제 계정 재점검](AI_EXTERNAL_INTEGRATION_V2_ACCOUNT_RECHECK_2026-12-01.md)에서 8080리스너확인→무인증401→로그인200/200·서로다른ID16/17·기존JWT서명/사용자/유효기간대조→인증후비존재방404/404를 최대5요청으로 확인했다. 이전접속실패/잠금은보존하고 별도기록에서진행했다.
- **Files changed:** 새 AI_EXTERNAL_INTEGRATION_V2_ACCOUNT_RECHECK_2026-12-01.md·이기록, 문서2개. 일회성진단복사/검사/PSwrapper·실제보고서는새target감사폴더에만보관. 제품/설정/기존소스·핀·유료/갱신증거 변경0.
- **Tests run and results:** 합성7 PASS·PS AST PASS, 실제loopback HTTP5 PASS(로그인2/인증GET2/무인증GET1), 자동재시도0. OpenAI/TMDB/직접SQL/방·메시지변경/기존개인대화·프로필조회/유료예약/도구의앱시작·재시작0. Eclipse문서2개선택동기화/기존1백업/2쌍해시·Java326/로컬설정보존. 앱코드변경없어 이전양쪽Java39/Python103회귀 재실행0. 증거 target/external-v2-account-recheck-20261201/final-verification.json.
- **Decisions / assumptions verified:** 실제계정ID16/17은서버JWT재검증경로와기존키서명대조로확인. 설정4값/JWT는자식환경내부전달만하며값·길이·hash/로그인본문저장0. 비존재방404는실제타인소유방격리인증아님. 사용자계정추가설정/백엔드재시작불필요. 누적$0.94/잔여$4.06 기준유지.
- **Open issues / blockers:** 실제신규방소유권격리/저장재조회·Java자식환경/실행JVM산출물/원문대조·유료SDK미검증. 공개갱신23:33:37신선도경계이미지남; 자동재조회/관측덮어쓰기/paidlease생성0. 기존driver허용2경로를새폴더/버전으로우회하지않음. 일반추천빈후보진단별도.
- **Next single feature:** 계정준비완료를반영한 유료실행전잔여조건정리: 별도재검증경로/추가조회범위·실행산출물/자식환경·요금/기준이후예산·원문대조준비확인. 유료발송은별도명시요청/전체조건충족후.
- **First files to inspect next session:** 새계정재점검문서·새target live/report·scope-review/final-verification, driver validate_readiness/launch_paid/DriverCheck·만료된공개갱신증거·사용자예산확인기록. 계정값채팅요청금지/과거본문hash-only. Eclipse F5, 추가계정설정/재시작불필요.

- **Current phase / status:** 2026-12-01 KST. 전용계정4설정 등록확인, 실제인증진단은 로컬8080 접속불가로중단. SETTINGS_PRESENT/LOGIN_UNVERIFIED·유료실행 미승인.
- **Completed in this session:** 사용자설정4이름/비어있지않음·자식프로세스전달 확인. 기존JWT를내부재사용하고 진단자식에서제공자키제거. [계정준비 점검·사용자조치](AI_EXTERNAL_INTEGRATION_V2_ACCOUNTS_2026-12-01.md)에 실제첫무인증HTTP실패·별도TCPtimeout/8080리스너0과 Eclipse백엔드실행/포트확인 안내를 기록했다.
- **Files changed:** 새 AI_EXTERNAL_INTEGRATION_V2_ACCOUNTS_2026-12-01.md·이기록, 문서2개. 일회성진단/합성검사/PSwrapper는작업본target감사자료에만보관. 제품/설정/기존소스·핀/유료·갱신증거 변경0.
- **Tests run and results:** 합성계정진단7 PASS·기본DISABLED·PS AST PASS. 실제무인증HTTP시도1/응답없음, 별도자격증명없는TCP1 timeout/리스너0; 로그인POST0/계정ID미확인. OpenAI/TMDB/직접SQL/DB쓰기·유료예약·앱시작·재시작0. Eclipse문서2개선택동기화/기존1백업/2쌍해시·Java326/로컬설정보존. 코드변경없어 이전양쪽Java39/Python103 회귀는재실행0. 증거 target/external-v2-account-readiness-20261201/final-verification.json.
- **Decisions / assumptions verified:** 등록완료를로그인성공으로확정하지않음. 실제두계정이메일/비밀번호·JWT/토큰은출력/해시/파일저장0, 자식환경에만내부전달. 무인증경계에서중단돼로그인자격증명네트워크전송0. 존재하지않는방404계획은실제소유권격리인증과구분. 누적$0.94/잔여$4.06 기준유지.
- **Open issues / blockers:** 127.0.0.1:8080 연결불가/리스너관측0. 사용자가기존Eclipse실행설정으로RecommendApplication 실행·실제포트확인필요. 계정재입력/새JWT/Eclipse재시작불필요. 실제로그인/ID·권한/런타임산출물버전/원문대조·유료SDK미검증. 공개갱신23:33:37신선도경계·자동재조회0.
- **Next single feature:** 사용자가백엔드실행/포트확인을알려주면 이번실패자료를보존한별도진단으로 실제두계정로그인/ID·인증경계확인. 방/메시지생성·기존개인대화조회·유료호출은이단계에포함하지않음.
- **First files to inspect next session:** 새계정점검문서·target일회성account-probe/run-account-probe·live/report/reachability/listener-check/final-verification, UserController.login/UserService.login/JwtUtil/JwtFilter/ConversationController·현재계정설정존재. 값채팅요청금지. Eclipse F5문서확인, 백엔드는기존Run설정으로실행.

- **Current phase / status:** 2026-12-01 KST. v2 읽기전용 갱신 실제1회 PASS: V2_PUBLIC_PREFLIGHT_READY_LIVE_BLOCKED. 유료실행 미승인/liveReady=false.
- **Completed in this session:** 요청된 고정갱신 GET6/DB2·통합흐름49범위를검토하고 source승인→초기DB→공개TMDB→최종DB→종합을각1회 실행했다. Content352/MOVIE1154154/2024-10-01 매핑유지·TV261145/2023-10-13/원제/카탈로그부재·스키마/전후사실/시간순서 확인. [실제 결과·사용자 할 일](AI_EXTERNAL_INTEGRATION_V2_REFRESH_RESULT_2026-12-01.md)에 계정4설정의 로컬숨김입력 등록방법을 안내했다.
- **Files changed:** 새 AI_EXTERNAL_INTEGRATION_V2_REFRESH_RESULT_2026-12-01.md·이기록, 문서2개. 제품/설정/기존6소스·driver8/226·원본관측/유료자료 변경0. 새실제증거는 작업본target에만 기록.
- **Tests run and results:** 수동 ExternalIdentityV2RefreshCheck1 PASS, 실제TMDB4 GET/최대6·재시도0, 서비스MySQL READ ONLY2배치/DDL·DML0, OpenAI0/유료예약0/앱재시작0. 기존driver validate_readiness PASS. 종합23:04:25 KST/가장이른관측기준30분경계23:33:37. 기존서버launcher -CheckOnly로 제공자설정/JWT유효확인·값출력0/환경복원. 사용자안내PS는AST검사만PASS/실행0. Eclipse문서2개선택동기화/기존1백업/2쌍해시·Java326/로컬설정보존. 코드변경없어 이전양쪽Java39/Python103 회귀는 재실행0. 증거 target/external-v2-refresh-live-work-20261201/final-verification.json.
- **Decisions / assumptions verified:** 이번요청은 계획된읽기전용1회범위 진행으로수용, 유료요청으로확대안함. 기존실제10+이번4=통합흐름실제14GET/향후제품33더하면47≤검토범위49; 미사용2재배정0. 누적$0.94/잔여$4.06/향후$1.50할당후$2.56 기준 유지. 환경은이름존재만조회했으며 자격증명은 기존TMDB/서버CheckOnly에서내부사용·값/길이/hash기록0.
- **Open issues / blockers:** 전용2계정준비는사용자확인이나 드라이버계정4변수는프로세스/User양쪽이름없음. 실제로그인/서로다른ID/권한/자식환경연결·원문대조/유료SDK미검증. JWT는일치Eclipse실행설정에서유효하므로신규키불필요. 관측만료시자동갱신/같은폴더재실행0. 일반추천빈후보진단별도.
- **Next single feature:** 사용자가전용계정4변수를로컬등록한뒤 비공개드라이버환경연결·실제로그인/ID·권한 준비확인. 유료발송은별도명시요청과전체조건충족후진행하며이번결과를유료/전체품질인증으로사용하지않음.
- **First files to inspect next session:** 새결과문서의사용자할일·runtime-name-presence.json, 실제refresh source/readiness/원문3개, driver launch_paid/DriverCheck와기존start_backend_with_user_env.ps1 -CheckOnly, 이번final-verification. 키/계정값채팅요청금지·paid/held-out본문hash-only. Eclipse F5, 기존백엔드재시작불필요.

- **Current phase / status:** 2026-12-01 KST. v2 읽기전용 갱신 도구 준비·작업본/Eclipse 오프라인 검사 PASS. PREPARED_NOT_APPROVED/liveReady=false·실조회/유료실행 미승인.
- **Completed in this session:** [갱신 준비 도구](AI_EXTERNAL_INTEGRATION_V2_REFRESH_2026-12-01.md)의 비활성 기본값/6소스별도핀·준비와읽기전용승인분리·canonical단계잠금·고정SQL초기/최종2배치·검색상위2와대조군만/GET6·발송전fsync시도·만료/실패/중복차단·기존driver 증거호환 검사를 구현했다.
- **Files changed:** 새 external_integration_v2_refresh.py/검사·PSwrapper, ExternalIdentityV2RefreshCheck/Test, 상세문서·이기록. 총7파일. 제품main/프런트/설정/기존가드·소스핀·원본관측/유료자료 변경0.
- **Tests run and results:** 작업본/Eclipse 각각 Java39/Python103 PASS(새4/16포함, 실패/오류/skip0). 첫Python검사의 로케일조회까지막은fixture 수정, 기존loopback샌드박스차단은 로컬통신권한 검사로 통과. 출력없이대기하던첫Maven은중단후 같은모의검사로통과. default/--prepare/--check·기존driver --check PASS; 미승인실조회4진입/--live는차단. Eclipse7파일선택동기화/기존1백업/7쌍해시·무관Java324/로컬설정보존. 증거 target/external-v2-refresh-work-20261201/final-verification.json.
- **Decisions / assumptions verified:** 실제OpenAI/TMDB/서비스DB호출·쓰기/키조회/신규유료예약/앱재시작0. 준비6핀만생성, readOnlyScopeApproved=true manifest/관측/paid승인·lease 생성0. 이전139/133·driver8/226 유지. 사용자계정준비보고와 누적$0.94/잔여$4.06/향후$1.50할당후$2.56 유지.
- **Open issues / blockers:** 실제갱신은 미실행, 추가최대6GET/누적49제안(기존45와차이) 범위검토 필요. 실제계정로그인/실행환경·원문접근 미검증. source고정/모의PASS를 실제조회준비인증으로 바꾸지 않음. 일반추천빈후보원인 미확정 유지.
- **Next single feature:** 별도49GET범위 검토 후 읽기전용 사전점검1회 및 실제계정/실행환경 준비확인. 이번준비만으로 실조회·한도변경·유료발송을 연쇄실행하지 않음. 유료발송은 별도명시요청/전체조건충족 후.
- **First files to inspect next session:** 새refresh6소스·prepared-v1.json·이번final-verification, 기존driver validate_readiness·v2원본source/readiness, 사용자예산확인기록. Eclipse F5, 테스트도구변경으로 기존백엔드재시작 불필요.

- **Current phase / status:** 2026-12-01 KST. 사용자 전용 테스트2계정 준비 완료 보고·누적청구$0.94/잔여$4.06 확인 반영. REVIEWED_WITH_BLOCKERS/liveReady=false·유료실행 미승인.
- **Completed in this session:** [검토표](AI_EXTERNAL_INTEGRATION_V2_EXECUTION_REVIEW_2026-12-01.md)에 계정 USER_REPORTED_READY와 첨부22:44스크린샷의 잔액$4.06·월지출$0.00/$5.00을 기록했다. 사용자 “누적 청구액 저거 맞아 / $5-$4.06하면 돼” 확인으로 현재 예산 기준을 누적$0.94/잔여$4.06/새$1.50할당후$2.56으로 확정했다. 실제로그인/서로다른ID/권한은 별도 미검증이다.
- **Files changed:** 기존 실행전검토표·이기록, 문서2개. 코드/설정/이미지복사/기존핀·유료자료 변경0.
- **Tests run and results:** 누적/잔여/할당 Decimal산술·양쪽문서링크·driver8소스/226class·이전핀 보존 PASS. Eclipse문서2쌍 해시·기존2문서백업·Java324/로컬설정 보존 확인. 증거 target/external-v2-user-confirmation-20261201/final-verification.json. 문서만 변경해 Java/Python제품테스트 재실행0.
- **Decisions / assumptions verified:** 현재금액 USER_CONFIRMED_BASELINE, $0.94+$1.50=$2.44≤$5.00; 기준이전 보수예약$2.865221650을 같은 실행의 실청구와 중복가산하지 않음. 과거개별billing UNKNOWN/timeout/원장은 그대로 보존한다. 월지출0을 전체누적0으로 사용하지 않으며 파일명시각을 청구API집계시각으로 주장하지 않음. 실제OpenAI/TMDB/서비스DB호출·쓰기/키조회/신규유료예약/앱재시작0.
- **Open issues / blockers:** 실제계정/실행환경/원문접근·만료된사전점검 갱신 미완료. 실제발송직전 이번금액기준이후 추가지출/미정산예약 변동확인 필요. 추가GET49제안/유료실행 승인 없음.
- **Next single feature:** 별도 읽기전용 갱신 실행기의 비활성 기본값·한도·시도기록/핀·오프라인 검사 준비. 이번 정보제공만으로 실조회/상한변경/유료발송을 시작하지 않음.
- **First files to inspect next session:** 실행전검토표의 사용자추가확인·driver validate_readiness·v2_preflight/PS/ExternalIdentityV2PreflightCheck/Test·이번 final-verification. Eclipse F5, 문서변경으로 백엔드재시작 불필요.

- **Current phase / status:** 2026-12-01 KST. v2 실행 전 비밀 없는 요금·예산·갱신범위 검토 완료. REVIEWED_WITH_BLOCKERS/liveReady=false·유료실행 미승인.
- **Completed in this session:** [실행 전 검토표](AI_EXTERNAL_INTEGRATION_V2_EXECUTION_REVIEW_2026-12-01.md)에 원본21:27관측 만료, 갱신 GET6/DB읽기2 제안·통합흐름누적49(기존45와+4), 계정/환경/원문 미확인 조건과 실행 순서를 명시했다. 공식 Standard 요금표·모델문서를 열어 기존$1.37예약/$1.50할당 산식을 재확인했다.
- **Files changed:** 새 AI_EXTERNAL_INTEGRATION_V2_EXECUTION_REVIEW_2026-12-01.md·이기록, 문서2개. 제품/설정/프런트/기존소스·핀/원본관측·유료자료 변경0.
- **Tests run and results:** 문서링크·Decimal산술/고정한도·driver8소스/226class·이전139소스/133증거 보존/만료차단 PASS. canonical paid5폴더/19파일 hash-only대조·미검토paid폴더없음 확인. Java/Python 제품테스트는 변경없어 재실행0(이전양쪽35/87 PASS와 구분). Maven3.9.11/Java17.0.17/Python3.14.8 확인. Eclipse문서2개 선택동기화/기존1백업/2쌍해시일치·Java324/로컬설정보존. 증거 target/external-v2-execution-review-20261201/final-verification.json.
- **Decisions / assumptions verified:** 평가누적$2.165221650은 한번만, 웹$0.10+$0.20+$0.40=$0.70; 이전예약$2.865221650+$1.50=$4.365221650은 조건부산술이며 실제잔액 아님. budgetReconciled=false 유지. 실제OpenAI/TMDB/서비스DB호출·쓰기/키조회/신규유료예약/앱재시작0. 원문/held-out hash-only; 읽기전용갱신manifest/승인/paidlease 생성0.
- **Open issues / blockers:** 현재프로젝트 청구액·기준시각/미반영범위·기존전용2계정/실행환경·원문접근 미확인. 로컬3306/6379/8080 listener조회 행없음을 인증/서비스정지확정으로 해석하지 않음. 갱신실행기 미구현·추가GET한도변경제안 미승인. 스크린샷 빈후보원인 미확정 유지.
- **Next single feature:** 별도 읽기전용 갱신 실행기의 비활성 기본값·한도·시도기록/핀·오프라인 검사 준비. 갱신실조회/49GET상한변경/유료발송은 자동진행하지 않으며 계정·예산이 미해결인 채 신선도만 반복갱신하지 않음.
- **First files to inspect next session:** 새 실행전검토표·기존driver validate_readiness·v2_preflight/PS/ExternalIdentityV2PreflightCheck/Test·기존prepared/source/readiness 해시·이번 final-verification. 과거paid본문hash-only. Eclipse F5, 문서변경으로 백엔드재시작 불필요.

- **Current phase / status:** 2026-12-01 KST. v2 승인진입점·SDK/전역예약/제품HTTP·MySQL실행분기 준비 및 H2모의검증 완료. PREPARED_NOT_APPROVED/liveReady=false, 유료실행 미승인.
- **Completed in this session:** 별도8소스·컴파일226class 핀, v2승인/소스·bytecode/예산/기간·계정ID검사, 같은기존전역lease위치+v2바인딩, 인증loopback브리지의 발송전예약·분류/웹/실제검색상위2 TMDB·공식페이지 한도, 저장/전체본문재조회 proof·원문근거hash/검토대기를 연결했다. [준비계약·실행조건·스크린샷관찰](AI_EXTERNAL_INTEGRATION_V2_DRIVER_2026-12-01.md).
- **Files changed:** external_integration_v2_driver/bridge.py·각검사, ExternalIntegrationV2DriverCheck/Test·DriverTmdb, 상세문서·이기록. 총9파일. 제품main/설정/기존v1·v2검토/준비/사전점검·legacygate 변경0.
- **Tests run and results:** 작업본/Eclipse 각각 Java35 PASS(새2/기존33), Python87 PASS(새27/기존60). 새모의11턴/SDK16·TMDB4·공식GET0/4방22메시지·전역모의예약$1.37, 기존v1/v2양방향잠금경쟁·원문근거/시간/기간/표본·미확정/늦은응답 차단 확인. 첫모의A2 IO_ERROR/503 실패는 로컬HTTP1.1연결로 수정했고 합성속도시계와 실제20초마감을 분리했다. 기본DISABLED/--prepare/--check, 미생성승인파일·기존관측만료에서 키조회전차단/실제paidlease미생성 확인. Eclipse9파일 선택동기화/기존1백업/9쌍해시일치·무관Java321/로컬설정 보존. 증거 target/external-v2-driver-work-20261201/final-verification.json. Eclipse F5로 새파일 확인, 백엔드재시작 불필요.
- **Decisions / assumptions verified:** 실제API(OpenAI/TMDB)·서비스DB호출/쓰기·신규유료예약·앱재시작0. 실제APPROVED분기는 기존MySQL연결옵션을 유지하고 접속전fixed localhost:3306/myproject검사/ddl-auto=none, 기존전용2계정만사용/생성0. 새브리지만 provider키를 내부사용하도록 구성하고 Java에는임시session만전달. 원본또는1회별도검토갱신증거를허용하며임의폴더거부·paid전역위치고정. 기존139/133·v2검토/준비11/사전점검6핀·이전실제조회기록 보존.
- **Open issues / blockers:** 원본v2사전점검21:27관측은30분만료. 실제원격SDK/MySQL쓰기·계정/실행환경·현행요금/$5전체잔여예산·원문/사람품질 미검증. 갱신계획/실행기 미구현·추가호출0; 추가최대6 GET은 별도검토필수(이전실제10+갱신6+제품33=누적최대49제안, 기존45상한차이검토). 사용자20:42스크린샷은 지원범위/무작위빈후보 응답관찰만기록, 원인/호출수/비용미확정·제품수정0.
- **Next single feature:** 실행전비밀없는 준비상태 최종검토: 별도읽기전용갱신계획/추가호출한도·전용계정/실행환경·현재요금/중복없는전체예산 확인. 기존잠금삭제/관측덮어쓰기/유료승인생성·실제발송은 자동진행하지 않음.
- **First files to inspect next session:** 새driver문서/driver·bridge·검사/Java3, target/external-integration-v2-driver-20261201/prepared-v1.json·target/external-v2-driver-work-20261201/source-gate-audit.json·final-verification.json, 이전v2관측/핀·legacygate. 과거paid/held-out본문hash-only. 원문검토파일은 근거완성후원자게시/사람PENDING.

- **Current phase / status:** 2026-12-01 KST. v2 읽기전용 실제 사전점검 통과: V2_PUBLIC_PREFLIGHT_READY_LIVE_BLOCKED. 유료실행 미승인/liveReady=false.
- **Completed in this session:** 새불변6소스/단계별1회잠금·발송전GET시도fsync·별도6 GET상한을 연결하고 실제초기DB→고정TV제목/영화ID→최종DB를 점검했다. Content352/MOVIE1154154/2024-10-01 매핑, TV261145/2023-10-13 식별·고정별칭/매핑부재, 스키마·전후사실일치 확인. [범위·한도·명령·잔여조건](AI_EXTERNAL_INTEGRATION_V2_PREFLIGHT_2026-12-01.md).
- **Files changed:** 새 external_integration_v2_preflight.py/검사·PSwrapper, ExternalIdentityV2PreflightCheck/Test, 상세문서·이기록. 총7파일. 제품main/설정/기존v1·v2검토/준비·유료gate 변경0.
- **Tests run and results:** 작업본/Eclipse 각각 Java33 PASS(새4/기존29), Python60 PASS(새12/기존48). 실제TMDB4 GET/새한도6/재시도0, 서비스MySQL READ ONLY2배치·DDL/DML0, OpenAI0/신규유료예약0/앱재시작0. 21:27 KST 초기/최종 schema·카탈로그·매핑/시간순서 READY, 기본DISABLED/--prepare/--check/실제--live차단 확인. Eclipse7파일 선택동기화/기존1백업/7쌍해시일치·무관Java319/로컬설정 보존. 증거 target/external-v2-preflight-work-20261201/final-verification.json. Eclipse F5로 새파일 확인, 백엔드재시작 불필요.
- **Decisions / assumptions verified:** 영화는정확한내부1개·TV는외부부재로 판정하며 v1의외부영화조건을 재사용하지 않는다. 실패/timeout·만료·다른checkout·핀/식별/매핑/스키마변경·중복·시도증거누락에서차단. 합성토큰 PS환경/폴더복원검사. 실제값은 기존설정을 내부사용하고 값출력0. 새읽기전용6중잔여2를 다른조회에 재배정하지 않음. 이전6 GET/잠금·v1 BLOCKED_PRECONDITION 및 기존139/133·v2검토/준비11핀 보존.
- **Open issues / blockers:** 읽기전용준비 READY는 현재실행승인/유료웹/원문품질/실제채팅MySQL저장을 인증하지 않는다. 보고서는30분관측유효기준이며 향후발송시신선도 재검사필수. v2실제SDK/MySQL승인드라이버·현행요금/전체잔여예산·계정/실행JVM·원문/사람판정 미완료. 이전paid전역lease 미생성/소비0.
- **Next single feature:** v2 승인진입점과 실제SDK/MySQL 통합드라이버를 발송없이 준비. 기존전역소유권/미확정예약을 버전으로우회하지 않음. 유료발송은 계획검토후 별도명시요청 대상.
- **First files to inspect next session:** 새사전점검 문서/스크립트·Java2검사, target/external-integration-v2-preflight-20261201/{source-v1.json,readiness-v1.json,local-initial/report.json,tmdb/report.json,local-final/report.json}, target/external-v2-preflight-work-20261201/, 기존gate·v2guard/모의통합. 과거paid/held-out본문hash-only.

- **Current phase / status:** 2026-12-01 KST. v2 전용 발송 없는 준비·SDK/TMDB 가드·모의 HTTP/JWT/H2 통합 연결. OFFLINE_PREPARED_LIVE_BLOCKED, 실제유료실행 미승인.
- **Completed in this session:** 고정v2 11턴의 외부TV/내부Content352 참조·저장/복구·카탈로그우선·외부복합안내를 실제SDK/제품HTTP와 가짜제공자/H2로 연결했다. SDK직전 fsync모의예약·분류결과 의미/참조 검사·TMDB발송전 경로/ID/횟수 검사, 불변준비/기본DISABLED/--live차단을 추가했다. [범위·재현·잔여조건](AI_EXTERNAL_INTEGRATION_V2_PREPARATION_2026-12-01.md).
- **Files changed:** 새 ExternalIntegrationV2Guard/GuardTest/OfflineTest·ExternalIntegrationV2TmdbClient, external_integration_v2.py 및 검사, 준비문서·이기록. 총8파일. 제품main/설정/기존v1·v2검토 핀/전역유료gate 변경0.
- **Tests run and results:** 작업본/Eclipse 각각 Java29 PASS(새15/기존14), Python48 PASS(새7/기존41). v2 모의11턴/SDK16·TMDB3/4방22메시지, 내부카드352·외부메타저장/전체본문GET·소유권404/무인증401/거부·GET추가호출0 확인. 기본DISABLED/--prepare/--check/실제--live차단 확인. Eclipse8파일 선택동기화/기존1백업/8쌍해시일치·무관Java315/로컬설정 보존. 실제OpenAI/TMDB/서비스DB호출0/신규유료예약0/앱재시작0. 증거 target/external-v2-work-20261201/final-verification.json. Eclipse F5로 새파일 확인, 이번변경은 백엔드재시작 불필요.
- **Decisions / assumptions verified:** 준비11파일 해시+기존v2검토receipt·readiness5해시·이전139/133핀 연계. 가짜503/timeout/redirect·분류매체/참조불일치·TMDB경로/횟수·공유출력·공개식별변경·중복/저널실패·미확정usage/복수과금에서 중단·모의예약유지 검사. old계획/실패/paid/held-out 보존, 재분류/질문보정·실제키조회0. 별도클래스는 불변v1핀 보존을 위한 테스트전용이며 실제paid전역lease가 아님.
- **Open issues / blockers:** 실제v2사전점검/SDK·MySQL승인드라이버·현행요금/전체잔여예산·계정/실행JVM·원문접근/사람대조 미완료. 공식페이지대조는mock, UI/실제원문·MySQL원자성 미검증. 외부영화/외부동명선택 미검증 및 v1 BLOCKED_PRECONDITION 유지. 기존전역유료잠금/미확정예약 우회·소비0.
- **Next single feature:** v2용 읽기전용 공개식별/내부영화매핑·외부TV부재/스키마 사전점검의 새불변핀·1회잠금·별도최대6 GET 한도 준비. 이전소진6 GET/잠금을 재사용하지 않는다. 실제유료실행은 계획검토후 별도명시요청 대상.
- **First files to inspect next session:** 새준비문서/스크립트/검사4Java, 고정v2JSON·검토receipt, target/external-integration-v2-preparation-20261201/prepared-v1.json·external-integration-v2-offline/·external-v2-work-20261201/, 기존readiness/gate. 과거paid/held-out본문hash-only.

- **Current phase / status:** 2026-12-01 KST. 고정 시나리오 v2 계획 검토·오프라인 일치 검사 완료. REVIEW_ONLY_NOT_APPROVED/liveReady=false, 유료 실행 미승인.
- **Completed in this session:** 등록 영화 Content352를 내부 대조군으로 유지하고 외부 TV261145의 제목/OTT/관람평/플랫폼 순위와 분리했다. D1은 카탈로그 우선 경로, 기존 복합 B5는 외부 목적 선택 안내 A5로 이동했다. 새 11턴 JSON/문서/검토기·불변 receipt를 준비했다. [v2 고정 계획·원문 대조·한도](AI_EXTERNAL_INTEGRATION_PLAN_V2_2026-12-01.md).
- **Files changed:** 새 AI_EXTERNAL_INTEGRATION_PLAN_V2 문서, external-integration-v2.json, external_integration_review_v2.py 및 검사, 이 기록. 제품main/설정/기존v1 계획·준비·가드·gate 변경0.
- **Tests run and results:** 작업본/Eclipse 각각 `python -B -m unittest discover -s scripts -p 'test_external_integration*.py'` 41 PASS(새7/기존34). 기본 검토 및 --freeze OFFLINE_REVIEW_PASS_LIVE_BLOCKED, 실제 --live 차단 확인. 이번 API/TMDB/DB 호출0, 유료 예약0, 앱재시작0. Eclipse5파일 선택동기화/기존1백업/5쌍해시일치·무관Java315/로컬설정 보존. Java/프런트 변경·재검사0. 증거 target/external-review-v2-work-20261201/final-verification.json. Eclipse에서 새파일 확인은 F5, 이번변경으로 백엔드재시작 불필요.
- **Decisions / assumptions verified:** 11턴/분류11·웹5/최대16요청·내부예약최대$1.37/할당$1.50 제안 유지. 향후새TMDB6+제품33=39 GET이며 이전소진6과 분리(모두실행시누적45). 기존139소스/133이전증거·readiness원문5해시 대조. 합성임시자료로 경로/질문/종속성/한도·승인변경 거부와 freeze후소스변경·--live 차단 검사. 실제과거관측을 현재준비인증으로 바꾸지 않음.
- **Open issues / blockers:** 외부영화·외부동명2후보선택 미검증. 실제v2 SDK/MySQL드라이버·전용가드/신규사전점검·현행요금·전체잔여예산·계정/실행JVM·원문대조 미완료. 기존v1은 BLOCKED_PRECONDITION 그대로이며 기존실행기에 v2를 넣을 수 없음. 검토receipt는 승인/유료잠금이 아님.
- **Next single feature:** v2 전용 발송 없는 준비·가드/모의HTTP/JWT/H2 통합 연결. 기존전역중복방지/미확정예약을 버전으로 우회하지 않으며 실제유료실행은 계획검토후 별도명시요청 대상.
- **First files to inspect next session:** 새v2문서/JSON/검토기·검사, target/external-integration-review-v2-20261201/review-v2.json, 기존guard/gate/OfflineTest·readiness 보고서. 과거paid/held-out본문은hash-only 보존.

- **Current phase / status:** 2026-12-01 KST. 실제 공개식별/서비스DB 사전점검 및 승인진입점·전역예약 준비. 실제결과 BLOCKED_PRECONDITION: 고정영화가 이미 카탈로그에 등록돼 있음. 유료실행 미승인.
- **Completed in this session:** 고정제목/채팅스키마와 실제TMDB ID매핑을 읽기전용 점검했다. TV261145/2023-10-13, 영화1154154/2024-10-01, 동명TV236956/2024-10-21 확인. 영화는 Content352와 매핑돼 B1~B5/D1 외부경로 조건실패, 자동교체0. 작업본고정 승인진입점·만료/해시/$5잔여예산/준비상태 검사·전역 소유권/permit 예약·출처대조 대기·오류UNKNOWN 유지 구현. [실제 결과·제약](AI_EXTERNAL_INTEGRATION_READINESS_2026-12-01.md).
- **Files changed:** 새 external_integration_readiness.py/gate.py·각검사·PSwrapper, ExternalIdentityReadinessCheck/Test, 새상세문서·이기록. 총9파일. 제품main/설정/키/기존준비v1/v2·유료자료 변경0.
- **Tests run and results:** 양쪽 Java14 PASS(새2/기존12), Python34 PASS(새26/기존8). 실제서비스MySQL 읽기전용2배치/쓰기0, 실제TMDB6 GET/한도6소진/재시도0, OpenAI요청0/신규유료예약0. 실제external_references VARCHAR(2000) NULL 및 필요한열/InnoDB 확인. 기본명령외부접근0, 실제승인진입점 PUBLIC_PREFLIGHT_BLOCKED_NO_KEY_READ·전역실행잠금미생성 확인. Eclipse9파일 선택동기화/기존1백업/9쌍해시일치·무관Java313/로컬설정 보존. 이전고정85/유료19/이전14/새wave12·준비v1/v2 유지. 증거 target/external-integration-readiness-20261201/ 및 target/external-readiness-work-20261201/final-verification.json.
- **Decisions / assumptions verified:** 제목뿐아니라 TMDB매핑으로 기존작품 여부 대조, 영화352를 외부참조로 시험하려는 계획을 차단했다. TMDB 동명후보 존재와 제품카탈로그우선 경로를 구분한다. 새source7/이전prepared-v2 해시고정·이전139/133핀 유지. 실제전역claim/유료예약은 소비하지 않고 두프로세스경쟁·재사용/중복permit·journal실패·usage/검색한도·원문검토대기를 합성임시폴더에서 검사했다.
- **Open issues / blockers:** 고정11턴 중 B/D6사례의 외부경로 기대가 현재DB와 불일치. 기존계획/실패/잠금을 바꾸지 않았다. 실제SDK/MySQL 승인드라이버 연결, 현재요금/전체잔여예산/테스트계정/실행JVM/원문대조는 미완료이며 liveReady=false. 토큰/DB접속설정은 기존값을 내부사용하고 값출력0. 앱재시작0.
- **Next single feature:** 고정시나리오v2 검토: 등록영화352를 내부대조군으로 둘지·별도외부영화를 새읽기전용한도에서 선정할지 정하고 질문/기대경로/예산을 재고정. 대체작품·추가TMDB·유료호출은 이번에 시작하지 않음.
- **First files to inspect next session:** AI_EXTERNAL_INTEGRATION_READINESS_2026-12-01.md·기존고정계획/JSON, readiness-v1.json·local/tmdb/bindings 보고서, external_integration_readiness.py/gate.py·검사, ExternalIdentityReadinessCheck, 최종동기화/검사증거. 과거응답/held-out본문은읽지않는다.

- **Current phase / status:** 2026-12-01 KST. 외부 통합 검증의 유료 발송 없는 준비/SDK 가드·고정11턴 모의 수용 구현·작업본/Eclipse 검사 PASS. 실제 유료 실행 미승인.
- **Completed in this session:** 고정11턴 JSON·계획 대조/불변소스·이전증거 핀/기본prepare·check·offline 실행기, SDK발송직전 fsync예약·질문/종류/목적/공개식별·도메인·횟수/크기·출력/속도·마감 검사 추가. loopback/합성키만 허용하고 redirect/proxy/retry 차단, 오류·사용량UNKNOWN·복수과금·중복/저널실패에서 중단한다. [구현과 실제 실행 전 조건](AI_EXTERNAL_INTEGRATION_PREPARATION_2026-12-01.md).
- **Files changed:** scripts/external_integration.py와 검사, 테스트전용 ExternalIntegrationGuard/GuardTest/OfflineTest·ExternalIntegrationTmdbClient, 고정JSON, 계획/준비문서·이 기록. 총10파일. 제품main/설정/키/기존유료자료 변경0.
- **Tests run and results:** 양쪽 실제실행8클래스 Java47 PASS(새12포함), Python8 PASS. 실제SDK+모의HTTP/JWT/독립H2 고정11턴 PASS: 분류11/웹5=SDK모의16·TMDB모의6, 방4/메시지22·외부참조 저장/재조회·비소유자404/무인증401의외부호출0·Content/반응0 확인. 최종v2 prepare/check/실제offline명령 PASS, --live 발송전차단. 실제 API/서비스DB/키읽기/신규유료예약0. 최초샌드박스로컬소켓차단과 새fixture형식/공유예산/고정문구 오류 수정 후 통과. Eclipse10파일 선택동기화/기존1백업/10쌍해시일치·무관Java309/로컬설정 보존. 증거 target/external-integration-work-20261201/{source-test-summary,eclipse-test-summary,final-verification}.json.
- **Decisions / assumptions verified:** 합성예약$1.37≤제안$1.50, 실제청구UNKNOWN. 과거고정85/유료19/이전14/새wave12 해시보존. 최종v2 소스139/이전증거133핀·초기v1해시보존. 준비파일은 실제식별/서비스DB/현재요금/전체$5잔여예산 등UNVERIFIED, liveDispatchImplemented=false. 일부이전문서의 TurnBudgetTest 이름은 현재없어 집계하지 않았고 실제실행8클래스만 보고한다.
- **Open issues / blockers:** 실제모델 의미품질·원문대조·현재카탈로그부재/TMDB영화·동명후보·서비스MySQL열/계정/실행산출물·잔여예산 미확인. 유료전역중복방지/실제MySQL·제공자 진입점은 미구현이며 현재가드는모의SDK전용. 사람판정/과거실패·보류 유지. 앱재시작0.
- **Next single feature:** 유료발송 없이 실제공개식별/서비스DB준비상태의 좁은점검과 승인실행 진입점·전역중복방지 준비. 유료실행은 별도명시요청과 계획사전조건 충족후에만 진행.
- **First files to inspect next session:** AI_EXTERNAL_INTEGRATION_PREPARATION_2026-12-01.md·고정계획/JSON, external_integration.py, ExternalIntegrationGuard/OfflineTest, ConversationController/ChatHistoryStore, TmdbCatalogTool, prepared-v2.json·최종동기화/검사증거. 과거응답/held-out본문은읽지않는다.

- **Current phase / status:** 2026-12-01 KST. 외부 제목·OTT·흥행·관람평 실제 통합 검증 계획 준비 완료, 사용자 검토 대기. 실제 실행 미승인.
- **Completed in this session:** AGENTS/로드맵/최신 진행 및 실제 Router·외부 보강·출처/예산·저장·기존 검사 경로를 대조했다. 고정11턴/분류11+웹5=OpenAI최대16요청, TMDB준비6+제품33=39GET, 공식페이지4GET, 원문15URL, 신규내부한도$1.50(최대예약$1.37) 제안. 작품/기간/지표/관람평 표본·문장별 원문 대조, 안전한 근거 부족과 자료 확보 성공 분리, 중단/미실행·청구UNKNOWN 기록을 정했다. [검토용 계획](AI_EXTERNAL_INTEGRATION_PLAN_2026-12-01.md).
- **Files changed:** 새 AI_EXTERNAL_INTEGRATION_PLAN_2026-12-01.md, 이 기록. 제품/검사/설정/키/기존 유료 산출물 변경 없음.
- **Tests run and results:** 문서11시나리오/호출·비용 산술/계획링크/실제저장endpoint 대조 PASS, git diff --check PASS. 최신검증에 고정된 관련 소스·검사5파일 해시 보존 확인. 증거 target/external-integration-plan-20261201/document-check.json. 이번 세션 Java/Python/React 제품 테스트 재실행 없음. 실제 OpenAI/TMDB/서비스DB 호출0·키읽기0·비용예약0·서버재시작0. 기존422 PASS/6 SKIP와HTTP33시나리오는 이전 실행 결과다.
- **Decisions / assumptions verified:** 코드상20초/출력800공유·웹1·TMDB3·완료여유5초·SDK재시도0 확인. 공식OpenAI Standard short/long·웹단가 확인, 실행직전 재검증 필요. $1.50은 신규 내부예약 제안이며 제공자 청구 강제상한 아님. 기존전체$5/약$0.9보고·평가예약$2.165221650/웹예약$0.70은 잔액으로 단정하지 않고 중복없는 현재 장부 확인을 발송조건으로 둔다.
- **Open issues / blockers:** 이번11턴용 실제SDK경계 예약·중복방지·호출가드 실행기는 미구현. 영화/동명 후보의 현재 카탈로그 부재·TMDB식별, 서비스MySQL열·테스트계정·실행본 반영·원문 접근/최근자료·잔여예산 확인 필요. 사용자 계획 검토 전 유료 실행 없음. 소스/검사 변경0으로 Eclipse 소스동기화·앱재시작 불필요.
- **Next single feature:** 계획 검토 반영 및 유료 발송 없는 통합 실행 준비/가드 검증. 실제 유료1회 실행은 별도 명시 요청과 사전조건 충족 후에만 진행.
- **First files to inspect next session:** AI_EXTERNAL_INTEGRATION_PLAN_2026-12-01.md, ConversationController/ChatRouter/ChatHistoryStore, AiConfig/OpenAiClient/TurnBudget, ExternalDiscoveryEnrichment/WebResearchDetailEnrichment/ResearchSources, ExternalFollowupAcceptanceTest, 기존비용/잠금 manifest(과거원문은hash-only).

- **Current phase / status:** 2026-12-01 KST. 확정 TMDB 외부 작품의 흥행·관람평 연결 구현·작업본/Eclipse 회귀 PASS.
- **Completed in this session:** 단일 외부 작품의 연구 질문을 기존 구조화 검색/작품·연도·KR·목적별 지표·기간·인용 URL 검증에 연결했다. 일부 공개자료의 AI 요약/지표·기간/출처/검색시각을 표시한다. OTT/흥행/관람평 복합 목적은 먼저 선택받고, 제공자 차트 질문을 OTT로 바꾸지 않는다. 검색 뒤 같은 TMDB 자료인지 재대조하고 모든 결과의 외부 참조를 유지한다. [동작·아키텍처·한계](AI_EXTERNAL_RESEARCH_2026-12-01.md).
- **Files changed:** ExternalDiscoveryEnrichment/WebResearchDetailEnrichment/OttDetailEnrichment, ExternalFollowupAcceptanceTest, 새 ExternalResearchEnrichmentTest, 상세 문서·이 문서. 총7파일.
- **Tests run and results:** 양쪽56클래스/428건=422 PASS/6 SKIP/실패0. 집중 검사도 PASS. 로컬 HTTP/JWT/독립 H2 수용33시나리오 PASS(모의 TMDB 검색2/상세22/웹13). 잘못된 연도/지역/지표/오래된 기간/미인용 URL, 장애/비활성화/다른 사용자, 복합 목적/기본정보/동명/제목 내 Review, 자료 소실/후속 참조를 확인했다. 실제 제공자/서비스 DB 호출0·추가 비용 예약0. Eclipse7파일 선택 동기화/기존5백업/7쌍 해시·무관 Java304개 보존. 고정85/작업본 유료19/이전14/새wave12 유지. 증거 target/external-research-20261201/.
- **Decisions / assumptions verified:** 기존 승인 출처·웹 활성화·턴당1검색·토큰/전체 마감·완료 예약5초·TMDB3회/공유 캐시·분당/동시성 유지. 공개 제목/매체/공개일·고정 목적만 전송하며 질문/대화/취향/사용자/TMDB ID는 보내지 않는다. 관람평은 일부 자료의 AI 요약이며 전체 관객 합의/카탈로그 사실/작품 우열로 확정하지 않는다. Content/카드/반응/DB 열/설정/키 변경 없음.
- **Open issues / blockers:** 실제 모델+TMDB+유료 웹+서비스 MySQL 결합 검사는 미실행. 구조화/인용 URL 대조만으로 원문 숫자·표본·주장의 의미 정확도를 인증하지 않는다. 실제 검색 성공률·원문 부합성은 미검증. 과거 유료 평가 보류/비용 기록은 유지하며 자동 재실행0. Eclipse F5 후 백엔드 종료·재실행 필요, 서버 직접 재시작0.
- **Next single feature:** 외부 제목/OTT/연구 경로의 고정 시나리오·원문 대조·예산·실패 기록을 갖춘 별도 실제 통합 검증 계획 준비.
- **First files to inspect next session:** AI_EXTERNAL_RESEARCH_2026-12-01.md, ExternalDiscoveryEnrichment/WebResearchDetailEnrichment/ResearchSources, ExternalResearchEnrichmentTest/ExternalFollowupAcceptanceTest, 기존 유료 실행 계획/잠금·비용 기록, target/external-research-20261201/final-verification.json.

- **Current phase / status:** 2026-12-01 KST. 확정 TMDB 외부 작품의 한국 OTT 출처 연결 구현·작업본/Eclipse 회귀 PASS.
- **Completed in this session:** 한 작품으로 확정된 외부 제목·순서 참조에 OTT 질문이 들어오면 기존 OTT 검색·국가/제목/연도/유형/도메인 검증·공식/보조자료 렌더링을 재사용한다. 성공·장애 안내 모두 외부 참조를 보존하고, 검색 뒤 동일 TMDB 캐시 자료가 아니면 사실/출처를 제외한다. [동작·아키텍처·제약](AI_EXTERNAL_OTT_2026-12-01.md).
- **Files changed:** ExternalDiscoveryEnrichment/OttDetailEnrichment/TmdbCatalogTool, TmdbCatalogToolTest/ExternalFollowupAcceptanceTest, 새 ExternalOttEnrichmentTest, 상세 문서·이 문서. 총8파일.
- **Tests run and results:** 양쪽55클래스/418건=412 PASS/6 SKIP/실패0. 로컬 HTTP/JWT/독립 H2 수용22시나리오 PASS(모의 TMDB 검색2/상세12/웹6). 기존 SDK 모의 HTTP/카탈로그 OTT/권한/개인화 검사 포함. 첫 집중 검사의 Mockito fixture 응답 재설정3오류를 doReturn/doThrow/doAnswer로 수정한 뒤 통과. 실제 제공자/서비스 DB 호출0·추가 비용 예약0. Eclipse8파일 선택 동기화/기존6백업/8쌍 해시·무관 Java302개 보존. 고정85/작업본 유료19/이전14/새wave12 유지. 증거 target/external-ott-20261201/.
- **Decisions / assumptions verified:** 웹 질문에만 기존 활성화 설정 아래 턴당1검색, 공개 제목/매체/공개일·고정 목적만 전송하며 질문/취향/사용자/TMDB ID를 보내지 않는다. 기본정보/동명 미확정/식별 불일치는 웹 검색0. 기존 TMDB3회·웹/토큰/마감·공식 페이지 추가 대조 한도를 유지한다. 실제 재생/요금/구독 형태는 미확인, 나무위키는 보조자료. Content/카드/반응/DB 열/설정/키 변경 없음.
- **Open issues / blockers:** 실제 모델+TMDB+유료 웹+서비스 MySQL 결합 검사는 미실행이며 실제 출처 검색 성공률·한국 재생 가능 여부를 인증하지 않는다. 과거 유료 평가 보류/비용 기록 유지, 자동 재검사0. 외부 흥행·관람평은 미연결. Eclipse F5 후 백엔드 종료·재실행 필요, 서버 직접 재시작0.
- **Next single feature:** 확정 외부 작품의 흥행·관람평 자료 연결을 기존 구조화 근거 검증과 같은 한도 안에서 검토한다.
- **First files to inspect next session:** AI_EXTERNAL_OTT_2026-12-01.md, ExternalDiscoveryEnrichment/OttDetailEnrichment/WebResearchDetailEnrichment/TmdbCatalogTool, ExternalOttEnrichmentTest/ExternalFollowupAcceptanceTest, target/external-ott-20261201/final-verification.json.

- **Current phase / status:** 2026-12-01 KST. 사용자 재현 “amazing digital circus라는 애니메이션 알아?”의 카탈로그 종료 경로 수정·명시적 제목 TMDB 대조 구현·양쪽 회귀 PASS.
- **Completed in this session:** 단일 DETAIL의 현재 명시 제목이 카탈로그에 없으면 TMDB 검색·상세 최대2후보를 읽어 현지 제목/원제 전체·명시 연도/유형을 대조한다. 한 후보는 상세/원제/출처/수집시각, 두 후보는 선택 요청, 불일치/장애는 새 사실 없이 안내한다. 기존 외부 참조 저장과 “그 작품” 후속을 재사용한다. [동작·아키텍처·검증](AI_EXTERNAL_TITLE_LOOKUP_2026-12-01.md).
- **Files changed:** ChatRouter/ExternalDiscoveryEnrichment/TmdbCatalogTool/TmdbHttpClient, 새 TmdbTitleQuery, 기존 검사3·새 검사3·수동 readiness1, 상세 문서·이 문서. 총14파일.
- **Tests run and results:** 작업본·Eclipse 각각54클래스/408건=402 PASS/6 SKIP/실패0. 로컬 HTTP/JWT/독립 H2 수용12시나리오 PASS(모의 검색2·상세4). 첫 집중 검사의 새 fixture 공개일 누락1실패는 fixture 수정 후 해소. 실제 TMDB 수동1회 VERIFIED_MATCH: 어메이징 디지털 서커스/원제 The Amazing Digital Circus/TV/2023-10-13/id261145, 최대3 GET·재시도0·OpenAI0·DB0. 14파일 선택 동기화/기존8백업/14쌍 해시·무관 Java295개 보존. 고정85/작업본 유료19/이전14/새wave12 유지. 증거 target/title-lookup-20261201/.
- **Decisions / assumptions verified:** 카탈로그 등록/동명 결과와 제목 경계 확인 우선, ID/복합 질문은 외부 제목 탐색하지 않는다. 질문 전체/기록/사용자 정보는 전송하지 않고 고정 호스트의 허용 제목만 인코딩한다. 원제는 NFKC/대소문자/공백/아포스트로피와 선두 영어 The 생략만 대조하며 속편/부분 제목/임의 번역은 추론하지 않는다. 기존 턴3원격조회·캐시/분당/동시성/마감 유지. Content/반응 등록·새 DB 열·추가 OpenAI 생성 없음.
- **Open issues / blockers:** 실제 의도 분류+서비스 MySQL+TMDB 결합 재검사는 미실행(실제 TMDB 검사는 명시 locator fixture). 검색 상위2후보 상세만 확인하므로 전역 유일성·모든 별칭을 보장하지 않는다. 외부 OTT/흥행/관람평은 미연결. 과거 유료 평가 보류·비용 기록은 그대로다. Eclipse F5 후 백엔드 종료·재실행 필요, 서버 직접 재시작0.
- **Next single feature:** 현재 수정의 실사용 응답 확인 후, 확정 외부 작품의 한국 OTT 조회 연결 범위를 별도 단계로 검토한다.
- **First files to inspect next session:** AI_EXTERNAL_TITLE_LOOKUP_2026-12-01.md, ExternalDiscoveryEnrichment/TmdbTitleQuery/ChatRouter, ExternalTitleLookupTest/ExternalFollowupAcceptanceTest, target/title-lookup-20261201/live/report.json.

# Recommend AI — 최신 진행

- **Current phase / status:** 2026-12-01 KST. 서버 저장 TMDB 외부 참조로 한 작품 후속 상세 조회 구현·작업본 회귀 PASS.
- **Completed in this session:** 검색 결과의 매체/ID/제목/공개일을 별도 nullable 참조로 저장·복구하고 “첫/두 번째 상세”·“그 작품”을 본인 방의 최근 기록에서 해석한다. 기존 공유 캐시/한도에서 동일 작품을 재대조하고 공개 메타데이터·수집 시각·출처를 표시한다. [동작·DB·범위](AI_EXTERNAL_FOLLOWUP_2026-12-01.md).
- **Files changed:** ExternalWorkReference, ChatResponse/AiMessage/ChatMessage/ChatHistoryStore, ChatRouter/ExternalDiscoveryEnrichment/TmdbCatalogTool/OpenAiClient, 관련 검사·기본설정 fixture2, SQL·상세 문서·이 문서.
- **Tests run and results:** 제품395건=389 PASS/6 SKIP, 로컬 HTTP/JWT/독립 H2 새10시나리오 PASS/모의검색1·상세3. 실제 제공자/서비스 DB 호출·DDL/DML0. Mockito fixture2오류와 운영자 활성화 환경에 따른 기본설정2검사를 고친 뒤 통과. Eclipse도389 PASS/6 SKIP·새 HTTP10시나리오 PASS. 20파일 선택 동기화/기존14백업/20쌍 해시·무관 Java285개 보존. 고정85/작업본 유료19/이전14/새wave12 유지.
- **Decisions / assumptions verified:** 외부 메타데이터는 서버 전용·Content ID와 혼합 금지, 클라이언트 위조/본문URL 미복원. 기존 필터·카탈로그/반응 불변, 최대2참조·JSON2000자·턴당3원격조회/기존 분당/동시성/마감 유지. 이전 저장 답변은 백필하지 않는다. nullable 열은 기존 로컬 ddl-auto=update에서 재시작 시 추가될 수 있으며 SQL도 제공했다.
- **Open issues / blockers:** 실제 모델+TMDB 결합 수용·서비스 MySQL 열 적용은 미실행. 새 외부 검색 답변부터 후속 참조 지원, 기존 답변은 새로 검색해야 한다. 외부 제목/URL 직접 조회·OTT/연구·반응 저장은 미연결 유지. Eclipse F5/백엔드 종료·재실행 필요, 서버 직접 재시작0.
- **Next single feature:** 외부 작품의 명시적 제목 후속 조회를 동일 기록 범위에서 안전하게 해석하는 경로 검토. 이번에는 기록된 순서 참조의 상세만 마감한다.
- **First files to inspect next session:** AI_EXTERNAL_FOLLOWUP_2026-12-01.md, ExternalWorkReference/ExternalDiscoveryEnrichment/ChatRouter/ChatHistoryStore, ExternalFollowupAcceptanceTest, target/external-followup-20261201/.

- **Current phase / status:** 2026-12-01 KST. TMDB 외부 탐색 결과의 요청 연결 근거 표시 구현·작업본 회귀 PASS.
- **Completed in this session:** 기존 메타데이터에서 TOPIC/SETTING 요청어가 들어 있는160코드포인트 이하의 완전한 줄거리 문장1개를 인용한다. 짧은 줄거리 단서가 없으면 제목에 연결된 단어만 표시하고 줄거리 단서는 부족하다고 구분한다. 자유 요약·번역·추천 적합성 판정은 추가하지 않았다.
- **Files changed:** ExternalDiscoveryEnrichment.java, ExternalDiscoveryEnrichmentTest.java, 이 문서.
- **Tests run and results:** 작업본 외부 탐색/Router/TMDB HTTP·도구/ChatRouter 53 PASS(신규6 포함). 원문·부정문 보존, 제목 전용/빈 줄거리, 긴 문장 미절단, Unicode길이·대소문자·공백, 모조리/조리 단어 경계, markup/URL/제어문자 차단 검증. 실제 OpenAI/TMDB/서비스 DB 호출0. Eclipse도53 PASS. 3파일 선택 동기화/기존3백업/3쌍 해시 일치·무관 Java296개 보존. 기존 고정85/과거 유료19/이전14/새wave12 유지. 서버를 직접 재시작하지 않았다.
- **Decisions / assumptions verified:** 기존 조건·조회/토큰/시간 한도·후보 순위·Content ID 없음·출처/미확인 표시 유지. 인용은 정규화한 공개 원문의 문장 일부 선택이며 문장 내부를 자르지 않는다. 외부 원문의 지시를 실행하거나 AI에 전달하지 않는다. 이번 변경은 새 답변에만 반영되며 저장된 기록은 그대로다.
- **Open issues / blockers:** 단어가 연결되는 공개 단서이며 주제 중심성·추천 적합성·관람평/현재 제공·스포일러 없는 원문 여부의 독립 검증은 아니다. 인용 가능한 문장이 없으면 짧은 근거를 표시하지 않을 수 있다. 코드 반영은 Eclipse F5 후 백엔드 종료·재실행 필요.
- **Next single feature:** 외부 후보의 소유권 확인된 후속 상세 탐색 설계·구현을 별도 범위로 검토. 이번 요청은 연결 근거 표시만 마감한다.
- **First files to inspect next session:** ExternalDiscoveryEnrichment/ExternalDiscoveryEnrichmentTest, ChatRouter/ChatHistoryStore, target/discovery-evidence-20261201/.

- **Current phase / status:** 2026-12-01 KST. 사용자 실제 채팅 화면에서 TMDB 외부 탐색 경로 확인, 외부 결과의 가독성 보완.
- **Completed in this session:** 사용자가 ‘요리 관련 프로그램 추천’에 흑백요리사·페르마의 요리 외부 검색 결과가 표시된 화면을 공유했다. 화면에서 반복되던 카탈로그 부족/조건 완화 문구와 내부 ID 설명을 외부 탐색 성공 답변에서 제거하고, 적용 조건·번호·한국어 매체·출처를 후보별로 표시한다. 주제 적합성·시청 가능 미확인은 마지막 한 번으로 묶었다.
- **Files changed:** ExternalDiscoveryEnrichment.java, ExternalDiscoveryEnrichmentTest.java, 이 문서.
- **Tests run and results:** 외부 탐색·Router·TMDB 도구16 PASS. 제한 내 첫 검사는 출력 없이 대기해 해당 검사 프로세스만 정리했고 제한 밖 재실행은 통과했다. Eclipse도16 PASS. 3파일 선택 동기화/기존3백업/3쌍 해시 일치. 서버를 직접 종료·재시작하지 않았다. 이번 검사 실제 API/DB 호출0. 사용자 화면은 전체 품질·웹 검색 수용을 증명하는 점수로 사용하지 않음.
- **Decisions / assumptions verified:** 후보가 있는 경우에만 새 문구로 교체한다. 후보가 없거나 필수조건 불충족이면 원 답변 그대로. 필수조건/조회/예산/빈 Content ID/미등록·출처 구분은 유지. 이미 저장된 답변은 수정하지 않고 새 답변부터 반영.
- **Open issues / blockers:** 카탈로그 밖 후보의 주제 중심성·현재 제공 여부·등록/후속 상세 기능은 미확인/미연결 상태 유지. Java 반영은 서버 종료 후 재기동 필요.
- **Next single feature:** 이번 외부 검색 표시 보완 마감. 추가 유료 실행이나 추천 판정 완화 없음.
- **First files to inspect next session:** ExternalDiscoveryEnrichment/ExternalDiscoveryEnrichmentTest, target/discovery-copy-20261201/.

- **Current phase / status:** 2026-12-01 KST. PowerShell 백엔드 기동 실패 원인 확인·실행기 수정. 제품 Java 변경 없음.
- **Completed in this session:** 실제 오류는 `Could not resolve placeholder 'JWT_SECRET'`. 기존 실행기가 JWT를 전달하지 않아 발생했다. 프로세스/사용자 환경에 없으면 프로젝트recommend·실제main클래스가 일치하는 Eclipse 실행 설정에서 기존 JWT만 비공개로 가져온다. 키 생성/교체·launch 파일 수정0. 복수 상이 키/미설정/32바이트 미만은 발송 전 차단하고 실행 후 환경·현재 폴더를 복구한다.
- **Files changed:** scripts/start_backend_with_user_env.ps1, 신규 scripts/test_backend_start_launcher.py, 이 문서와 AI_QUALITY_CLOSEOUT_2026-12-01.md.
- **Tests run and results:** 임시 포트/ddl-auto=none 실제 기동 재현은 JWT 누락으로 종료; 수정 환경으로 STARTED 확인 후 진단 프로세스만 정리. OpenAI0/스키마 변경0. Windows PowerShell5·PowerShell7 가짜Maven/가짜키8검사 PASS, 실제 -CheckOnly는 JWT configured=True/valid length=True와 호출자 환경 복구 확인. Eclipse도8검사 PASS/-CheckOnly JWT True·길이 True. 4파일 선택 동기화/기존3백업/4쌍 해시 일치. Java·launch·키 변경0.
- **Decisions / assumptions verified:** 기존 Eclipse 설정 중 `com.example.demo.RecommendApplication`과 테스트main은 제외하고 `com.example.recommend.RecommendApplication`만 허용. 기존 로그인 키 유지, 키 값·일반 launch 환경 전체를 출력/복사하지 않는다. 최초 검사에서 PowerShell7의 absent/empty 환경 복구 차이를 발견해 Env provider에서 원래 존재 여부를 복원한 후8검사 재통과.
- **Open issues / blockers:** 현재 사용자 서버를 대신 계속 실행해 두지는 않았다. 임시 검증 서버는 정리했으므로 같은 실행 명령으로 재기동 필요. 정상기동은 새 AI 답변의 품질 검증을 뜻하지 않음.
- **Next single feature:** 기동 누락 수정 마감; 유료 호출·기능 확장 없음.
- **First files to inspect next session:** scripts/start_backend_with_user_env.ps1, scripts/test_backend_start_launcher.py, target/launcher-fix-20261201/diagnostic.json 및 after-jwt-fix/diagnostic.json.

- **Current phase / status:** 2026-12-01 KST. 사용자 일괄 진행 요청에 따라 보류된 출처/연구/탐색 연결과 실행 준비를 묶어 처리. 제품 회귀 PASS, 실제 OTT 전체 통과는 아님.
- **Completed in this session:** 웹 응답·보고 과금 수/고정 사유 검사, 제한적 공식 페이지 제목 재대조, 확정 작품 흥행·관람평 구조화/목적별 출처, 카탈로그 부족 시 별도 TMDB 제목 탐색·필수조건 검사, 출처 링크·실행 스크립트·웹 제한 모드 사용자 설정. [마감/잔여 목록](AI_QUALITY_CLOSEOUT_2026-12-01.md)과 새 아키텍처 PNG. 기존 회귀/실패·미판정·고정 평가 자료 보존.
- **Files changed:** 웹 client/정책·TMDB 검색/예산, 상세 보강3·외부 탐색·Router, 관련 검사/수동 실행기·Python/PowerShell, React ChatSourceText/검사, 문서5·아키텍처. DB/HTTP 계약/키/모델/launch 변경0.
- **Tests run and results:** 작업본 Java 제품331=325 PASS/6 SKIP·실제SDK/로컬가짜HTTP/H2/JWT/OSIV18시나리오/가짜웹14회 PASS, Python24 PASS, React37/build PASS. 광범위chat846=795 PASS/42 SKIP/9 과거 고정해시 PRODUCT_DRIFT 실패·오류를 보존해 전체 PASS라 하지 않음. 실제 새 웹4요청: 영화2회 통과·TV2회 보류. 별도 실제 TMDB 공개 탐색2작품 상세 확인/최대3 GET/OpenAI0/DB0. Eclipse도 동일325 PASS/6 SKIP·HTTP18/가짜웹14·Python24 PASS. 40파일 선택 동기화/기존22백업·40쌍 해시·무관 Java269 보존, 양쪽 고정85와 작업본 유료19/이전14/새wave12 유지. 서버 자동 재시작0.
- **Decisions / assumptions verified:** 기본 웹 false 유지, 사용자 웹=true/도메인6(netflix.com,tv.apple.com,namu.wiki,kobis.or.kr,kofic.or.kr,pedia.watcha.com) 저장·비밀 없는 실행 점검. 새로운 입력36680/출력1803/보고 과금 검색4, 환산$0.065661475/내부 예약$0.40/실청구UNKNOWN. 기존 웹예약$0.30·과거 평가 승인$3/예약$2.165221650/사람0/2/UNJUDGED 및 사용자 전체$5/누적약$0.9 보고는 분리. 추가 유료 호출0.
- **Open issues / blockers:** 실제 TV QUERY_NOT_ALLOWED/UNKNOWN_KEY 원문 원인 불명, 연구 실제 모델 의미 품질·전체 사용자 수용·최종 청구/독립 사람 판정 미확인. 후반 품질계획/SSE/벡터 검색을 완료로 간주하지 않음. 현재 JVM 반영은 미실행, Eclipse F5 후 백엔드 중지·재실행 필요. 사용자 환경 상속용 전용 실행 스크립트 제공.
- **Next single feature:** 이번에 가능한 출처/탐색 구현과 실행 준비를 마감한다. 추가 유료 평가를 자동 반복하지 않는다. 남은 개발·외부 자료 의존·별도 확장 계획은 마감 표에서 구분하며 완료로 처리하지 않는다.
- **First files to inspect next session:** docs/AI_QUALITY_CLOSEOUT_2026-12-01.md, AI_PROGRESS/AI_ROADMAP, WebResearchDetailEnrichment/ResearchSources, ExternalDiscoveryEnrichment/TmdbCatalogTool, ChatRouter, target/quality-closeout-20261201/{product-test-summary,public-settings-receipt}.json.

- **Current phase / status:** 2026-12-01 KST. **정규화 후 실제 OTT 웹 재검증: 영화 후보 통과·TV 실패, 전체 STOPPED_REVIEW_REQUIRED**. 실제2요청을 완료하고 추가 호출·활성화는 중단했다.
- **Completed in this session:** 명시적 -Recheck의 별도 계획·예산·독립 잠금·SDK 중복 잠금·과거 자료113개 검증을 추가했다. 같은 ID33 인사이드 아웃은 Apple TV KR 후보1개 통과, ID36 바이킹스는 검색 출력2개/미완료·비검색 항목으로 제품 계약에서 차단됐다. 인용 독립 진단 QUERY_NOT_ALLOWED1도 관측했으나 그것만이 실패 원인은 아니다. [실제 결과·비용·진단 한계](AI_OTT_LIVE_RECHECK_2026-12-01.md).
- **Files changed:** Python 실행기·PowerShell 실행기, 신규 Python검사/Java 수동 재검사, 재검증 문서·로드맵·이 문서. 제품 main/HTTP/프런트/DB/키·환경 변경 없음.
- **Tests run and results:** 작업본/Eclipse 각각 Python17 PASS(기존8+신규9)/Java35 PASS/PowerShell 구문 오류0. 양쪽 HTTP/JWT/OSIV/독립 H2/모의 SDK16시나리오·모의 웹12회 PASS. 별도 실제 수동 검사1은 2요청 후 TV 미통과로 FAIL을 보존했다. 실제 입력22364/출력823토큰, 두 공개 DB 스냅샷 사후 일치/쓰기0/TMDB0/기존 평가 호출0/과거 자료 일치. 변경/신규7파일 선택 동기화·기존4백업(`target/ott-recheck-sync-20261201/before`)·7쌍 해시 일치·무관 Java286개 보존. 양쪽 고정 입력85/작업본 과거 유료19·이전/이번 실행 자료14 유지, 실행본 과거 유료19는 원래 없어 미복사. 이번 변경은 F5 갱신만 필요하며 새 백엔드 재시작은 불필요; 앞선 정규화 제품 코드 미반영 시에만 별도 중지·재실행한다.
- **Decisions / assumptions verified:** 새 내부 예약$0.20/새 한도$0.25, 이전 웹 예약$0.10 유지/웹 합계예약$0.30. 1도구 가정 기록 환산$0.034979175, 모든 웹 출력 항목을 각각1회분으로 잡은 별도 보수 환산$0.045979175, 실제 청구UNKNOWN. 출력 항목 수를 과금 검색 수로 단정하지 않는다. 사용자 전체$5/누적약$0.9는 최근 보고값으로 유지하며 과거 평가 장부와 분리했다. 새 소스15핀·기존 유료/계획/잠금 유지, 앱 웹 기본 비활성/자동 재시작0.
- **Open issues / blockers:** TV 응답에는 completed/searching 도구 항목이 함께 있어 현재 계약과 불일치한다. 정확한 최초 거부 위치·그보다 앞선 sources URL 검사 결과/비검색 동작의 정확한 종류/미허용 쿼리 이름·값/실제 과금 수는 저장 정보로 복원 불가. 영화 통과는 현재 재생·판본·전체 의미 품질이나 변경의 독립 인과 효과를 보장하지 않는다.
- **Next single feature:** **웹 검색/비검색·미완료 출력 계약과 안전 비용·실패 진단 보강을 오프라인으로 검토**. 유료 재시도·세 번째 호출·활성화·무조건적인 계약 완화는 하지 않는다.
- **First files to inspect next session:** AGENTS.md, docs/AI_OTT_LIVE_RECHECK_2026-12-01.md, WebSearchEvidence/OpenAiClient, OttLiveProbe/OttLiveProbeTest, WebSearchEvidenceTest/OttWebSearchClientTest, scripts/ott_live_readiness.py, target/ott-recheck-work-20261201/result-review.json.

- **Current phase / status:** 2026-11-30 KST. **OTT 출처 URL·제목 제한 정규화와 안전 탈락 사유 구현·오프라인 PASS**. 실제 웹 재검증·활성화는 미실행이다.
- **Completed in this session:** 제목 양끝 LRM/RLM·기존 NFKC, 공식 작품의 한정 utm_* / Apple action=play 제거·중복 처리, 한국 TV /show/ 경로를 지원했다. 고정 첫 실패 코드/건수만 제품 로그·테스트 진단에 기록하며 URL/제목 투영을 새 진단에서 제거했다. [처리 규칙·공개 사례·검증](AI_OTT_SOURCE_NORMALIZATION_2026-11-30.md).
- **Files changed:** main KoreanOttSources/OttDetailEnrichment, 관련 테스트·진단5, 정규화 문서·로드맵·이 문서. HTTP 계약/DB/프런트/키·환경 설정 변경 없음.
- **Tests run and results:** 작업본/Eclipse 각각 Java35 PASS(새10+기존25)·Python8 PASS. 양쪽 HTTP/JWT/OSIV/독립 H2/모의 SDK 16시나리오·가짜 웹12회 PASS, 쿼리 제거 링크·대화 저장/실패 복귀·원문 없는 로그를 확인했다. 샌드박스 소켓 차단 실행은 정리 후 제한 밖에서 통과했고, 실행본 테스트의 자동 승인 검토 사용량 오류는 사용자 재개 후 해소되어 같은 검사를 완료했다. 실제 API/서비스 DB 접근·쓰기/새 예약0. 10파일 선택 동기화/기존9백업(`target/ott-source-normalization-sync-20261130/before`)/10쌍 해시 일치/무관 Java279개 보존. 작업본 고정 입력85·과거 유료19와 이전 실행 자료7개 보존, 실행본 고정85 일치. 과거 유료19는 실행본에 원래 없어 복사하지 않았다.
- **Decisions / assumptions verified:** 승인 도메인/한국 지역/매체/제목/연도 검사는 유지하고 unknown·redirect·중복·인코딩 쿼리와 내부 제어문자는 거부한다. 나무위키 보조자료 구분·현재 재생/요금 미확인 유지. 이전 실제 실패 원인을 확정하지 않았다. 전체 한도$5·누적약$0.9 보고/과거 평가 장부는 별도 보존한다. 이전 유료 계획·잠금·결과는 그대로이며 변경 소스3개로 기존 계획의 발송 차단이 정상이다.
- **Open issues / blockers:** 실제 출처 채택률·전체 채팅/의미 품질·현재 실행 JVM 반영은 미확인. 웹 기본 비활성 유지. 서버는 자동 재시작하지 않았고 반영 시 Eclipse F5 후 백엔드 중지·재실행 필요.
- **Next single feature:** **별도 새 계획·예약/호출 한도의 소수 실제 웹 재검증**. 이전 유료 결과/잠금 재사용·삭제 없이 진행하며 이번 요청에서 추가 유료 호출·활성화는 하지 않는다.
- **First files to inspect next session:** AGENTS.md, docs/AI_OTT_SOURCE_NORMALIZATION_2026-11-30.md, docs/AI_OTT_LIVE_READINESS_2026-11-30.md, ott_live_readiness.py/check_ott_live.ps1, OttLiveProbe/OttLiveReadinessCheck, KoreanOttSources.

- **Current phase / status:** 2026-11-30 KST. **별도 OTT 실제 웹 파일럿 도구 구현·1회 실행, STOPPED_REVIEW_REQUIRED**. API 연결은 정상이나 검증 가능한 출처가 없어 품질 통과/활성화는 보류했다.
- **Completed in this session:** 두 공개 작품 스냅샷/12개 소스 해시를 고정하고 별도 예약·단일 실행 잠금·요청 한도·실패 중단·안전 진단을 추가했다. 인사이드 아웃 1회 정상 응답 후 출처 검사 미통과로 중단; 바이킹스/재시도는 호출0. [실제 결과·비용·진단 한계](AI_OTT_LIVE_READINESS_2026-11-30.md).
- **Files changed:** Python 파일럿/검사2, PowerShell 실행1, test-source 진단/명시 실행/가짜 검사3, 결과 문서·로드맵·이 문서. 제품 main 코드/프런트/DB/개인 설정 변경 없음.
- **Tests run and results:** 작업본/Eclipse 각각 Java25 PASS(새4+기존21)·Python8 PASS, PowerShell 구문 오류0. 실제 수동 진단1은 출처 부재로 FAIL을 보존했다. 실제 OpenAI1/검색 sources13/citations1/채택0; 입력8812·출력486토큰. 두 공개 DB 스냅샷 사후 일치/쓰기0/TMDB0/기존 평가 호출0. 9파일 선택 동기화/기존 문서2백업(`target/ott-live-sync-20261130/before`, 마감 보강 전 Python2는 before-closeout)/9쌍 해시 확인/무관 Java283개 보존. 작업본 고정 입력85/유료19·과거 관측형 준비계획 해시 유지, Eclipse 고정85 일치/과거 유료19는 원래 없어 복사하지 않음. 실제 호출은 실행본에서 반복하지 않았다. 테스트/문서 변경이라 이번에는 Eclipse F5만 필요하며 백엔드 재시작 불필요.
- **Decisions / assumptions verified:** 사용자 최신 전체 한도$5·누적약$0.9 반영. 이번 내부 예약$0.10/한도$0.25; 보수적 사용량 환산$0.01624755이고 실제 청구UNKNOWN. 과거 평가 승인$3/예약$2.165221650/사람0/2/UNJUDGED 기록은 별도로 보존했다. 앱 웹 기본 비활성/새 활성화 변경0, 잠금·실패 결과 보존. 유료 발송을 작업본 경로로 제한해 Eclipse 복사본의 별도 재실행도 차단한다.
- **Open issues / blockers:** 응답은 completed이나 citation 안전 투영도 빈 배열이어서 실제 제외 이유를 복원할 수 없다. 별도 공개 Apple 페이지의 방향표시 제목·쿼리 변형과 현 엄격 정책의 불일치를 확인했으나 실제 인용의 원인으로 단정하지 않는다. 실제 청구·전체 채팅·현재 JVM 환경·전체 의미 품질은 미확인.
- **Next single feature:** **공식 작품 URL·제목의 제한적 정규화와 비밀 없는 출처 탈락 사유 보강**. 공개/가짜 사례로 먼저 검증하고 기존 지역·매체·작품 일치/나무위키 보조자료 구분을 유지한다. 이번 요청에서는 추가 유료 호출·활성화·다음 제품 기능을 시작하지 않는다.
- **First files to inspect next session:** AGENTS.md, docs/AI_OTT_LIVE_READINESS_2026-11-30.md, KoreanOttSources/WebSearchEvidence, OttLiveProbe/OttLiveProbeTest, OttWebSearchClientTest, KoreanOttSourcesTest.

- **Current phase / status:** 2026-11-30 KST. **품질4단계: 확정 작품 한국 OTT 출처 후보 검색·나무위키 보조자료 연결 완료**. 웹 기본 비활성/실제 API·의미품질 미검증. 사용자 이전 재실행 완료 보고를 반영했다.
- **Completed in this session:** 기존 상세/소유권 확인된 후속 참조에 선택형 OTT 검색을 연결했다. 공개 제목·매체·공개일만 검색하고, 공식 KR 작품 URL/나무위키 보조자료의 도메인·제목·경로를 검사해 링크·검색 시각만 표시한다. 현재 재생/구독/대여/구매는 미확인. 최종 전체 DB/TMDB 재검사·실패 복귀·기록·카드를 유지하고 React 출처 링크를 연결했다. [구현·한계·설정](AI_OTT_WEB_DETAIL_2026-11-30.md).
- **Files changed:** KoreanOttSources/OttDetailEnrichment, 웹 요청/SDK·분류 조건/AiClient·ChatRouter·TMDB 요구 판단, 신규 검사5, React ChatSourceText/검사·ChatPage/CSS, OTT 문서·품질계획·출처정책·로드맵·이 문서·아키텍처 PNG. DB/HTTP DTO/키/launch 파일 변경 없음.
- **Tests run and results:** 작업본 백엔드192 PASS(신규21+기존171, 모의 객체/환경 바인딩 fixture 수정 후 관련6 재검사 포함), HTTP/JWT/OSIV/실제SDK·가짜웹/H2 13시나리오 PASS(해당 앱의 가짜웹9회). 프런트27 PASS(신규9+기존18)/production build PASS, 그림 시각 검토. 실제 OpenAI/TMDB/서비스DB·새 예약0. Eclipse도192 PASS, 최종 정보요구 판정 보강 후 양쪽 관련12 재검사 PASS. 백엔드18파일 선택 동기화/기존10백업(`target/ott-web-sync-20261130/before`)/18쌍 해시 일치/무관 Java271개 보존. 고정 입력85/유료19·관측형 준비계획 해시 유지. 서버는 자동 재시작하지 않았으며 코드 반영은 Eclipse F5 후 백엔드 중지·재실행이 필요하다. 웹은 여전히 기본 비활성이고 새 사용자 도메인 환경은 향후 활성화 때 새 부모 프로세스에서 상속해야 한다.
- **Decisions / assumptions verified:** 사용자 추가 지시로 namu.wiki를 승인하고 편집형 보조자료로 구분했다. Windows 사용자 공개 도메인3개(netflix.com,tv.apple.com,namu.wiki) 설정/실제 Spring 바인딩 PASS; 웹 활성화 플래그는 변경하지 않았다. 턴당1검색/최대3링크/5초 최종 확인 예약/기존 토큰·도구 한도 유지. 기존 승인$3/예약$2.165221650/실청구UNKNOWN/사람0/2/UNJUDGED 보존, 평가예산을 웹 예산으로 전용하지 않음.
- **Open issues / blockers:** 현재 검색 메타데이터 기반 링크 후보이며 실제 페이지 원문·지역별 재생 권한·요금/제공 형태·독립 판본 식별/전체 의미품질 미확인. 넷플릭스·Apple TV·나무위키만 초기 지원, 번역/별칭/일부 문서 제목은 보수적으로 누락. 실제 AI 분류/웹 응답·비용·실행 JVM의 새 환경은 미검증. 기본 비활성 상태에서는 웹 화면 동작이 바뀌지 않는다.
- **Next single feature:** **소수 공개 작품의 실제 웹 검색 검증과 활성화 준비**. 전용 예산·최대 호출을 확인한 뒤만 실검증하며 기존 고정평가를 자동 재실행하지 않는다. 이번 요청에서 다음 기능은 시작하지 않는다.
- **First files to inspect next session:** AGENTS.md, docs/AI_OTT_WEB_DETAIL_2026-11-30.md, AiProperties/OpenAiClient/WebSearchRequest/KoreanOttSources, OttDetailEnrichment/ChatRouter, OttDetailAcceptanceTest, 프런트 ChatSourceText/ChatPage.

- **Current phase / status:** 2026-11-30 KST. **TMDB 활성화 준비·두 작품 실제 외부 조회 PASS**. Windows 사용자 토큰 저장과 APP_TMDB_ENABLED=true 확인. 실행 중 Eclipse/백엔드 재시작·실환경 전체 채팅 검증은 미실행.
- **Completed in this session:** 숨김 토큰 설정 스크립트, 읽기 전용 공개 영화/TV 각1편 선택·사후 재확인, 격리 H2에 실제 제품 매핑/캐시/보강 도구를 실행하는 선택형 실제 진단을 추가했다. ID33 인사이드 아웃(movie/150540), ID36 바이킹스(tv/44217) 모두 식별·출처·KST 시각·캐시/반복 일치. [실제 결과·실행·환경 상속 안내](AI_TMDB_READINESS_2026-11-30.md).
- **Files changed:** test-source 진단/수동 실행/단위 검사3, Python 진단/검사2, PowerShell 설정/실행2, 활성화 기록 문서·로드맵·이 문서. 제품 코드/HTTP 계약/DB 스키마/프런트/개인 launch 설정 변경 없음.
- **Tests run and results:** 작업본 Python5 PASS, Java41 PASS(신규5+관련36), 명시적 실제 진단1 PASS(실제 TMDB2 GET). 서비스 DB는 선택2작품 공개 정보만 읽고 사후 일치; DB 쓰기0/OpenAI0/새 예약0. Python 임시 경로 권한을 target 하위로 해결했고 Maven 첫 실행의 샌드박스 Attach 정지를 정리한 뒤 제한 밖에서 같은41 PASS. Eclipse 실행본 Python5/Java41 PASS. 관련10파일 선택 동기화/기존문서2백업(`target/tmdb-readiness-sync-20261130/before`)/10쌍 해시 일치/무관 Java273개 보존. 고정 입력85/유료19와 관측형 준비계획 해시 유지. 실제 GET은 작업본에서만2회 수행했고 Eclipse에서는 반복하지 않았다.
- **Decisions / assumptions verified:** 실제 진단은 두 공개 스냅샷을 H2로 재현하며 실행 중 채팅/JWT/LLM/저장은 거치지 않는다. 외부 실패 자동 재시도 없음/최대2회/단일 실행150초, 제품4초/512KiB/보수 식별·최종 검증 유지. 토큰 값/원본 HTTP/접속정보 미노출. 기존 평가 승인$3/예약$2.165221650/실청구UNKNOWN/사람0/2/UNJUDGED 유지.
- **Open issues / blockers:** 전체 카탈로그/독립 의미 품질·현재 서버의 새 환경 상속은 미확인. 기존 Eclipse는 새 사용자 환경을 자동 상속하지 않을 수 있어 이번에는 Eclipse/백엔드를 종료한 후 사용자 환경을 읽은 새 터미널에서 Eclipse를 실행하고 F5·RecommendApplication 실행이 필요할 수 있다. 두 표본 성공을 전체 품질로 해석하지 않는다.
- **Next single feature:** **확정된 카탈로그 작품의 한국 OTT 질문에 선택형 웹 보강 연결**. 기본 메타데이터/새 후보와 분리하고 실제 유료 호출은 자동 시작하지 않는다. 이번 요청에서 다음 기능은 시작하지 않는다.
- **First files to inspect next session:** AGENTS.md, docs/AI_TMDB_READINESS_2026-11-30.md, docs/AI_RECOMMEND_SOURCE_POLICY_2026-11-30.md, ChatRouter.java, CatalogDetailEnrichment.java, WebSearchEvidence.java, WebSearchRequest.java.

- **Current phase / status:** 2026-11-30 KST. **품질 고도화4단계: 확정된 카탈로그 작품의 TMDB 상세 보강 연결 완료**. 기본 비활성·실환경 설정/실제 API 검증 미완료이며 추천 새 후보/웹은 미연결이다.
- **Completed in this session:** 기존 DB 응답 뒤 별도 TMDB 자료/수집 시각/출처 표시, 보수적인 제목·매체·공개일 대조, 부족 필드/영화 감독·TV 회차 감독/창작자 구분, 원래 후속 질문 보존과 캐시/대화 기록을 연결했다. 외부 조회는 DB 트랜잭션 밖이고 최종 전체 매핑/DB 원문을 다시 검사한다. 실패 시 기존 상세, 변경/삭제 시 저장 차단. [구현·제약·다음 작업](AI_TMDB_DETAIL_2026-11-30.md).
- **Files changed:** `CatalogDetailEnrichment` 신규, `ChatRouter`/`CatalogDetails`/`TmdbCatalogTool`, 신규 단위/라우터/HTTP 수용 테스트3, 상세 연결 문서·도구/출처정책/품질계획/로드맵/이 문서와 아키텍처 PNG. DB/기존 HTTP DTO/프런트 변경 없음.
- **Tests run and results:** 작업본 compile 및 **171 PASS(신규13+기존158)**. 실제 로컬 HTTP/JWT/OSIV/독립 H2/가짜 TMDB **10시나리오 PASS**, 가짜 HTTP9회/실제 API0회. 정상 비교 추가 후 HTTP 재검사 PASS. 초기 비교 fixture 오류를 원래 계약에 맞춰 고쳤으며 제품 규칙은 완화하지 않았다. Eclipse 실행본도 동일 **171 PASS**. 선택14파일 동기화/기존9백업(`target/tmdb-detail-sync-20261130/before`)/14쌍 해시 일치/무관 Java266개 보존. 고정 입력85/유료19와 관측형 준비계획 해시 유지. 아키텍처 PNG를 시각 검토했다. 서버는 재시작하지 않았고 Eclipse F5 후 백엔드 중지·재실행으로 새 코드를 로드한다(Eclipse 자체 재시작 불필요). TMDB 기본 비활성 유지이므로 실제 서버 환경 설정과 실제 API 확인은 다음 단계다.
- **Decisions / assumptions verified:** TMDB 내용은 모델에 생성시키지 않고 최대4,000단위 별도 영역으로 표시한다. 외부 보강이면 catalogGrounded=false지만 실제 Content ID/카드/후속 참조를 보존한다. 단순 등록 줄거리/결말 질문은 무조회, 공개일 불명/식별 충돌은 보류한다. 5초를 최종 확인에 남기고 기존 호출/크기/시간 한도를 유지했다. 실제 키/환경·사용자 DB를 읽거나 쓰지 않고 새 예약0. 기존 평가 승인$3/예약$2.165221650/실청구UNKNOWN/사람0/2/UNJUDGED 보존.
- **Open issues / blockers:** 실제 TMDB 접근/정확한 번역·공개일 커버리지·MySQL/전체 의미품질 미검증. 보수 대조로 정상 별칭/지역별 공개일도 제외될 수 있다. URL은 기존 메시지 본문이며 클릭 가능한 웹 인라인 출처 UI/새 후보 탐색·웹은 미완료다. 새 설정은 실제 Java 프로세스 환경에서 준비해야 하며 키를 채팅에 보내지 않는다.
- **Next single feature:** **실행 환경의 TMDB 활성화 준비와 소수 실제 상세 조회 검증**. 제한된 공개 작품의 매핑/식별·캐시·실패 상태를 확인하며 OpenAI 유료 재평가/한도 해제를 자동 시작하지 않는다. 이번 요청에서 다음 기능을 시작하지 않는다.
- **First files to inspect next session:** `AGENTS.md`, `docs/AI_TMDB_DETAIL_2026-11-30.md`, `TmdbProperties.java`, `TmdbCatalogTool.java`, `TmdbSourceRepository.java`, `CatalogDetailEnrichment.java`, `TmdbDetailAcceptanceTest.java`.

- **Current phase / status:** 2026-11-30 KST. **품질 고도화4단계: 읽기 전용 TMDB 기본정보 내부 도구·캐시 구현 완료**. 기본 비활성·실제 채팅/모델 도구 목록/화면에는 미연결이다.
- **Completed in this session:** 기존 importer 매핑의 읽기 전용 조인·현재 작품 재검사, 영화/TV 고정 상세/credits 조회·자료 경계, 공개 메타데이터 캐시와 턴/서버 호출 한도·본문 수신까지의 timeout/512KiB 한도를 구현했다. TV 제작자/회차 참여 감독을 구분하고 실패/미확인은 별도 상태로 반환한다. [구현·설정·제약](AI_TMDB_TOOL_2026-11-30.md). 아키텍처의 TMDB를 구현·채팅 미연결 상태로 갱신했다.
- **Files changed:** 신규 `chat/tmdb` 설정·메타데이터·HTTP·매핑 저장소·도구6개/테스트3개, `TurnBudget`, TMDB 기록/품질계획/출처정책/로드맵/이 문서와 아키텍처 PNG. DB/HTTP API DTO/프런트 변경 없음.
- **Tests run and results:** 작업본 main compile PASS. 신규 TMDB23+기존108=**131 PASS**. MIME 검사/요청 언어 표기 보강 후 신규23 재검사 PASS. localhost 가짜 HTTP와 독립 메모리 H2만 사용. Eclipse도 동일 **131 PASS**. 코드/테스트/문서/그림16파일 선택 동기화·기존6백업(`target/tmdb-tool-sync-20261130/before`)·16쌍 해시 일치·무관 Java259개 보존. 고정 입력85/유료19와 관측형 준비계획 해시 유지. 그림을 직접 시각 검토했다. 서버는 자동 재시작하지 않았으며 Eclipse F5 후 백엔드 중지·재실행 시 새 코드를 로드한다(Eclipse 자체 재시작 불필요). 아직 채팅 미연결이므로 이 도구만으로 화면 답변은 바뀌지 않는다.
- **Decisions / assumptions verified:** 기존 `catalog_import_sources` 스키마/대문자 영화·TV 매핑 재사용. 실제 내부 ID와 외부 ID를 구분하고 캐시에서도 현재 매핑 재검사. 기본4초/턴 남은시간·외부3요청/캐시256개1시간·동시2/분당30. 공식 상세/append/aggregate/image/설정 바인딩 문서 확인. 실제 TMDB/OpenAI·사용자 DB 조회/쓰기·새 예약0. 기존 평가 승인$3/예약$2.165221650/실청구UNKNOWN·사람0/2·UNJUDGED 보존.
- **Open issues / blockers:** 실제 TMDB·MySQL timeout·의미 품질은 미검증. 제목/연도 충돌의 의미 대조·TMDB 결과의 모델 근거 검증/상세 표시·새 후보 발견·선택형 웹/화면/기록 연결은 미완료. 포스터는 상대 경로만 반환하고 configuration/이미지 렌더링은 다음 연결에서 검토한다. JDBC query timeout의 초 단위 정밀도/외부 요청의 원격 취소 보장은 별도 제약이다.
- **Next single feature:** **확정된 기존 카탈로그 작품의 상세 응답에 TMDB 보강 정보·출처 연결**. 기존 모호성/참조/최종 스냅샷과 DB/TMDB 충돌을 처리하고 외부 실패 시 기존 상세로 복귀한다. 이번 요청에서 다음 기능/실제 외부 호출을 자동 시작하지 않는다.
- **First files to inspect next session:** `AGENTS.md`, `docs/AI_TMDB_TOOL_2026-11-30.md`, `CatalogDetails.java`, `ChatRouter.java`, `TmdbCatalogTool.java`, `TmdbSourceRepository.java`, `TmdbMetadata.java`, `CatalogFreshnessAcceptanceTest.java`.

- **Current phase / status:** 2026-11-30 KST. **품질 고도화4단계: TMDB 우선/한국 웹 보조 정책·생성 페르소나 적용 완료**. TMDB 런타임/도구 선택/웹 채팅 연결·실제 품질은 미완료다.
- **Completed in this session:** 기존 생성 경로에 근거 중심 큐레이터 페르소나를 적용하고 분류기는 유지했다. 웹 내부 요청/결과를 OTT_KR/TREND_KR/REVIEW_KEYWORDS_KR 목적에 연결하고 KR 지역·질문 데이터를 분리했다. 기본 메타데이터는 웹 대체 대상에서 제외했다. 최신 사용자 정책으로 기존 일반 웹 부족분 보충 구상을 대체했다. [역할·구현·아키텍처](AI_RECOMMEND_SOURCE_POLICY_2026-11-30.md).
- **Files changed:** `RecommendationPersona`, `WebSearchRequest` 신규; `AiClient`, `OpenAiClient`, `WebSearchEvidence`, SDK/웹 테스트, 품질계획/로드맵/이전 웹기록/이 문서, 출처 정책 문서와 아키텍처 그림. 기존 API DTO/DB/프런트 변경 없음.
- **Tests run and results:** 작업본 `mvnw.cmd -o -q '-Dtest=WebSearchEvidenceTest,AiConfigTest,OpenAiClientTest,CatalogRecommendationsTest,ChatServiceTest,ChatRouterTest' test` **108 PASS**(웹16/설정4/SDK41/추천20/서비스7/라우터20). 로컬 가짜 provider를 위한 권한 확장 실행이며 실제 API/DB/키는 사용하지 않았다. Eclipse도 동일 **108 PASS**. 소스/테스트/문서/그림13파일 동기화·기존9백업(`target/source-persona-sync-20261130/before`)·13쌍 해시 확인, 무관 Java253개 보존. 기존 관측형 입력85/유료19/준비계획 해시 유지. 아키텍처 PNG 작성·직접 시각 검토 완료. 서버는 자동 재시작하지 않았으며 Eclipse F5 후 백엔드 중지·재실행 시 새 페르소나가 적용된다(Eclipse 자체 재시작 불필요).
- **Decisions / assumptions verified:** 실제 채팅의 TMDB 직접 호출은 없고 수집 스크립트만 존재한다. 페르소나는 현재 추천/설명 생성에 적용되지만 카탈로그 후보0개/서버 작성 안내를 해결하지 않는다. 모델·스키마·ID/소유권·호출 횟수·시간/출력 상한을 유지했다. 공식 OpenAI 프롬프트/TMDB 상세·credits·이미지·국가별 제공 문서를 확인했다. 실제 유료호출/새 예약/DB 쓰기0, 기존 승인$3/예약$2.165221650/실청구UNKNOWN 보존.
- **Open issues / blockers:** 실제 의미품질/입력 토큰·지연 효과 미측정. TMDB 조회/캐시·동일작품 대조·필요 정보별 도구 선택·한국 웹 실제 출처/최신성·기록/인라인 출처 연결 미구현. 기존 사람0/2·UNJUDGED/실패·미판정은 유지한다.
- **Next single feature:** **캐시/기존 매핑 기반 서버 읽기 전용 TMDB 기본정보 도구**. 이후 동일 작품 대조·선택형 웹 연결을 순차 검증한다. 이번 세션은 출처 정책/페르소나 기능으로 종료하며 추가 기능/유료 실행을 자동 시작하지 않는다.
- **First files to inspect next session:** `AGENTS.md`, `docs/AI_RECOMMEND_SOURCE_POLICY_2026-11-30.md`, `docs/AI_QUALITY_UPGRADE_PLAN_2026-11-25.md`, `CatalogSnapshotRepository.java`, `CatalogRetriever.java`, `scripts/catalog_pool.py`, `OpenAiClient.java`, `WebSearchRequest.java`.

- **Current phase / status:** 2026-11-30 KST. **품질 고도화 4단계에 웹 근거 보충 편입 / 4-W1 서버 어댑터 구현·작업본 검사 완료**. 채팅 연결·DB 동일작품 대조·외부 추천 화면·실제 검색 품질은 미완료다.
- **Completed in this session:** 공식 도메인 제한의 Responses 웹 근거 수집, provider 검색 sources와 인용 URL 일치 검사, HTTPS/호스트·크기·완료상태 검사, 전체 턴 1회 검색 예약과 기존 시간/토큰 한도를 구현했다. 기본 비활성이고 질문 외 전체 대화/취향을 자동 전송하지 않는다. 사용자 요청에 따라 외부 미등록 추천을 명시적으로 구분하는 최종 범위를 4단계에 추가하고 출처 화면은 7단계/실제 수용은 8단계에 연결했다. 기존 관측형 유료 재평가는 보류로 유지한다. [구현·제약·순서](AI_WEB_EVIDENCE_2026-11-30.md).
- **Files changed:** main의 `AiClient`, `OpenAiClient`, `TurnBudget`, `AiProperties`, 신규 `WebSearchEvidence`; 신규 `WebSearchEvidenceTest`; 품질 계획/로드맵/이 문서와 웹 근거 구현 기록. API DTO/DB/프런트 변경 없음.
- **Tests run and results:** 작업본 `mvnw.cmd -o -q -DskipTests compile` PASS. Java 17 테스트 문법 수정 후 권한 확장 환경에서 `mvnw.cmd -o -q '-Dtest=WebSearchEvidenceTest,AiConfigTest,OpenAiClientTest,CatalogRecommendationsTest,ChatServiceTest' test` **86 PASS(신규14+기존72)**. 최초 샌드박스 실행은 localhost 연결 차단으로 중단했으며 제품 실패로 집계하지 않는다. Eclipse 실행본도 동일 **86 PASS**. 변경10파일 동기화/기존7파일 `target/web-evidence-sync-20261130/before` 백업/10쌍 해시 일치/무관 Java252개 보존. 고정 관측형 입력85·유료19 해시와 준비계획 SHA `223ddc3fc84616bd4dae7dd48e0115bbb62b9c2c909dbeba464ab271d21ecb18` 유지. Eclipse F5 후 백엔드를 중지·재실행하면 신규 코드를 로드할 수 있으나, 웹 경로가 채팅에 연결되지 않아 화면 답변 변화는 아직 없다.
- **Decisions / assumptions verified:** OpenAI 공식 web_search/필터/인용/max_tool_calls 문서와 로컬 SDK4.105.0 타입을 대조했고 실제 SDK의 로컬 가짜 provider 요청/응답을 검증했다. 인용 URL 일치는 의미 정확성 판정이 아니다. 빈 허용 목록으로는 활성화 불가이며 별도 모델/토큰/시간 증가 없음. 실제 API·DB 쓰기·새 비용 예약 0. 기존 평가 $3 승인/누적 예약 $2.165221650/실청구 UNKNOWN은 웹 예산으로 전용하지 않는다. 고정 관측형 입력85/유료19/준비계획은 변경하지 않는다.
- **Open issues / blockers:** 실제 provider 모델의 검색 지원·출처/관련성·한국어 작품/시즌 대조·Unicode 인용 위치·캐시·실시간 지연/검색 도구 포함 비용은 미검증. 채팅은 아직 웹 어댑터를 호출하지 않아 현재 화면의 답변 동작은 동일하다. 기존 근거평가 사람0/2·UNJUDGED/실패·미판정은 유지한다.
- **Next single feature:** **4-W2 웹 근거에서 작품 후보 구조화·실제 DB 동일작품 대조**. 제목/별칭·연도·매체·시즌을 확인하고 모호하면 미매칭. 이후 별도 작업으로 채팅 부족 경로·출처 저장/화면을 연결한다. 이번에는 추가 기능/실제 유료 실행을 시작하지 않는다.
- **First files to inspect next session:** `AGENTS.md`, `docs/AI_WEB_EVIDENCE_2026-11-30.md`, `docs/AI_QUALITY_UPGRADE_PLAN_2026-11-25.md`, `WebSearchEvidence.java`, `OpenAiClient.java`, `CatalogRetriever.java`, `CatalogSnapshotRepository.java`, `RecommendationCriteria.java`.

- **Current phase / status:** 2026-11-30 KST. **품질 고도화4단계 진행 중: 별도 관측형 재평가 경로 준비·오프라인 검증 완료**. 실제이전timeout원인은소급확정불가·과거19후보완료/42미검증·사람0/2·의미UNJUDGED 유지.
- **Completed in this session:** SEMANTIC_BOUNDARY_OBSERVED_V1을추가했다. 기존D03완료5요청/19후보를제외하고 결과불명4+미시도38을고정wire그대로 새12요청/42후보로준비했다. 연결전체/전송/헤더대기/본문수신/메타투영/decode/선언검사/응답후재확인 등9구간을강제기록하고 마지막구간·허용metadata/usage를보존한다. timeout동결·늦은worker차단·민감자유문제거·별도canonical원장·기본무호출을검사했다. [범위·관측·한계](AI_SEMANTIC_BOUNDARY_OBSERVED_PREPARATION_2026-11-30.md).
- **Files changed:** 새Python관측실행기/검사·PowerShell launcher·별도정책·위보고서·이문서·AI_ROADMAP 총7파일. Eclipse선택동기화/기존문서2백업(`target/semantic-boundary-observed-sync-20261130/before`)/7파일hash일치. 사전기록영역 무관작업본360/Eclipse357파일·기존유료19·이전메모리SDK산출물10개씩 보존. 기존runner/launcher/정책/고정plan/유료/제품은수정하지않는다.
- **Tests run and results:** 작업본/Eclipse 각각 **Python134 PASS**(새21+기존113), 실패/오류/skip0. `test_semantic_boundary_observed`와이전분석/compact/adapter/경계/AI비교/사람비교/패킷7모듈을묶어실행했다. 기존pre-run-only live20모듈은이전실제원장생성후전체회귀대상에서제외한상태유지. 기본CLI/양쪽--prepare/기본launcher keyRead=false/providerCalls=0·PowerShell AST/공백검사통과. 불변계획SHA223ddc3fc84616bd4dae7dd48e0115bbb62b9c2c909dbeba464ab271d21ecb18/7380bytes양쪽일치. 미검토추가유료폴더/원장파일 발견시누적예산차단검사포함. 영수증 `target/semantic-boundary-observed-20261130/verification.json`. 이번실제provider/키조회/새실제예약/DB쓰기0. Java변경없음/Maven·제품/Spring/React/브라우저/서비스DB/전체회귀미실행.
- **Decisions / assumptions verified:** 기존결과불명예약을포함한 누적$2.165221650을유지하고 계산최대추가$0.338833550/누적$2.504055200≤기존승인$3. 요청20초/전체420초/출력4096/자동재시도0유지. 신선가격 만료2026-12-01 00:36:50 KST. 입력85/기존유료19hash연결·heldout24/주석/이전유료본문hash만·파싱/실행/정답사용0. 실제청구UNKNOWN.
- **Open issues / blockers:** CONNECT는DNS/TCP/TLS전체, WAIT_HEADERS는서버큐/생성/네트워크가합쳐진구간이며내부원인확정아님. 새관측의실환경동작/latency/원격취소완료/metadata/품질미검증. 사람0/2/의미함의·차원적용자기선언미인증·wholeRequestVerified/applicationEligible/meaningCertified=false. 기존B2원본위반/이전제품Java앱로드미확인 유지.
- **Next single feature:** **신선가격/누적예약/고정관측계획 재확인 후 명시적요청에 따른 관측형 공개재평가 1회 실행·중단구간/응답/usage 분석**. 기존stopped원장이어실행/20초·4096증가·추가유료/heldout실행/제품연결을자동시작하지않고 새요청전다음기능시작없음.
- **First files to inspect next session:** AGENTS.md; 이문서; 새OBSERVED_PREPARATION보고서/관측실행기·검사·launcher·정책; `target/semantic-boundary-observed-20261130/{prepared-v1/plan.json,verification.json}`; 이전LIVE_RUN보고서/중단원장/분석영수증. validation질문·키는읽지않는다.

이번 Python/정책·문서 변경은 **Eclipse F5만 필요**하며 앱/백엔드/IDE를 재시작하지 않았다. 아래는 이전 세션 이력이다.

## 2026-11-29 compact 실제개발평가 부분실행 기록

- **Current phase / status:** 2026-11-29 KST. **품질 고도화4단계 진행 중: compact 공개개발평가 1회 실행·6번째timeout 중단·부분 결과 분석**. 전체17요청 미완료·사람0/2·의미UNJUDGED·제품미반영 유지.
- **Completed in this session:** 사용자 전용키 등록 후 기존 고정launcher/계획으로LIVE1회 실행했다. D03 5요청/19후보는전체선언검사통과, D06-B01 4후보는20초timeout으로결과불명, 이후11요청/38후보미시도. 재시도/이어실행없음. 새무통신분석기로 원문7파일 불변보관→원장hashchain/순서/예약/usage/응답hash/전체선언/최종보고서 재검사·19모두근거부족 선언·미해결42를기록했다. [실행·부분결과·한계](AI_SEMANTIC_BOUNDARY_LIVE_RUN_2026-11-29.md).
- **Files changed:** 새Python분석기/검사, 위보고서, 이문서, AI_ROADMAP 총5파일. 기존runner/launcher/정책/고정plan/입력/유료원장은수정하지않는다. Eclipse선택동기화/기존문서2백업(`target/semantic-boundary-live-analysis-sync-20261129/before`)/5파일hash일치. 사전기록영역 무관작업본357/Eclipse354파일·기존유료12파일·기존준비영수증/양쪽plan 보존.
- **Tests run and results:** 작업본/Eclipse 각각 **Python113 PASS**(새분석15+기존98), 실패/오류/skip0. `test_analyze_semantic_boundary_live`와compact/adapter/경계/AI비교/사람비교/패킷6모듈을묶어실행했다. 실제평가전원장부재전제의기존live20모듈은이번전체회귀대상에서제외했다. 기본CLI무파싱/무통신·실제결과읽기재검사·Eclipse독립analysis/manifest 바이트일치. 분석SHA1bba1777ff1006845365a52ec904eccf591869adc039b304a2e2fa7f8596b8ec. 기존--prepare재진입은ALREADY_STARTED_REVIEW_REQUIRED/키조회0/추가호출0으로거부됐다. 영수증 `target/semantic-boundary-live-analysis-20261129/verification.json`. 실제LIVE실행은exit2/launcher exit1의 timeout중단이며17전체수용성공이아니다. Java변경없음/Maven·제품/Spring/React/브라우저/서비스DB/전체회귀미실행.
- **Decisions / assumptions verified:** 실제로컬전송시도6/예약6·usageKnown5/unknown1. 알려진토큰input33016/cached0/output12345(그안reasoning5333);output최대3095≤4096은완료5요청에만해당한다. 신규보수예약$0.171149550/누적$2.165221650/실청구UNKNOWN·timeout예약유지. schema/선언수용5요청,19후보모두D03 1질문/근거부족으로정확도개선이나전체경계검증아님. 키값/길이/hash의 로그·산출물기록0(사용자환경설정은사용자수행). heldout24/주석/이전유료본문 hash만·파싱/실행/정답사용0.
- **Open issues / blockers:** D06-B01 timeout이TLS/전송/생성/decode/후검사중어느구간인지기록없어원인미확정·usage/청구불명. 17전체/61후보중미검증42. 자연어함의/필수차원자기선언미인증·wholeRequestVerified/applicationEligible/meaningCertified=false. 기존B2원본위반/독립사람0/2/이전제품Java앱로드미확인 유지.
- **Next single feature:** **timeout 구간별관측·거부/미완료 응답 메타데이터 보존을갖춘 별도 기본비활성 재평가 준비**. stopped원장/계획/프로토콜을보존하고 결과불명예약포함 새누적예산을사용한다. 단순20초/4096증가·현원장이어실행·새실제유료평가/heldout실행/제품연결은자동시작하지않고 새요청전다음기능시작없음.
- **First files to inspect next session:** AGENTS.md; 이문서; 새LIVE_RUN보고서/분석기/검사; 기존LIVE_PREPARATION보고서/고정runner·launcher·정책; `target/semantic-boundary-live-20261129/paid/{journal.jsonl,report/result.json}` 및새분석/검증영수증. validation질문·키는읽지않는다.

이번 Python분석·문서 변경은 **Eclipse F5만 필요**하며 앱/백엔드/IDE를 재시작하지 않았다. 아래는 이전 세션 이력이다.

## 2026-11-29 compact 실제개발평가 실행기 준비 기록

- **Current phase / status:** 2026-11-29 KST. **품질 고도화4단계 진행 중: 새 compact 기본비활성 실제개발평가 실행기 준비·오프라인 검증 완료**. 실제모델/의미품질/제품반영 미검증·사람0/2·의미UNJUDGED 유지.
- **Completed in this session:** 별도 SEMANTIC_BOUNDARY_LIVE_V1 정책/준비·실행/launcher/검사를 추가했다. 공개17요청/61후보의 compact wire와4096상한을 보존하고 Python stdlib 직접HTTPS·전체선언 후검사를 연결했다. 기본CLI는 무파싱/무키조회, prepare는 무과금이다. 공식가격/스키마subset·양쪽checkout/고정입력82·이전유료12hash·누적예산·호출전강제예약/hashchain·일회실행·실패/시간/취소를 검사한다. [범위·가격·실행·한계](AI_SEMANTIC_BOUNDARY_LIVE_PREPARATION_2026-11-29.md).
- **Files changed:** Python실행기/검사, PowerShell launcher, 별도정책, 위보고서, 이문서, AI_ROADMAP 총7파일. Eclipse 선택동기화/기존문서2백업(`target/semantic-boundary-live-sync-20261129/before`)/7파일hash일치. 사전기록영역 무관작업본352/Eclipse349파일·기존유료12·이전메모리SDK산출물10개씩 보존.
- **Tests run and results:** 작업본/Eclipse 각각 **Python118 PASS**(새20+기존98), 실패/오류/skip0. `python -B -m unittest discover -s scripts -p test_semantic_boundary_live.py -v` 및 compact/adapter/경계/AI비교/사람비교/패킷 6개 기존모듈을 묶어 실행했다. 기본CLI와양쪽`--prepare`·기본launcher 무키조회/0호출 통과, PowerShell AST/공백검사 통과. 계획SHA e71064dc226f9910abca6149aa2ae023170b11039dbfb2e76e21ea582e4ac83e/11,428bytes 일치. Eclipse 첫검사의 유료원장경로 오류를 canonical작업본 참조로 수정한 뒤 양쪽최종전체118 통과. Java변경없음/Maven·실제provider/Spring/React/브라우저/서비스DB/제품회귀 미실행.
- **Decisions / assumptions verified:** 로컬schema17 최대깊이9/속성36/enum66/문자1280으로 공식subset상한 통과(provider수용미검증). 출력4096은reasoning포함·충분성미검증. 새전송은Python stdlib이며JavaSDK live인증아님. 계산최대예약$0.480800650/기존합산$2.474872750≤기존승인$3; 이번신규실제예약/provider호출0·기존누적$1.994072100/실청구UNKNOWN. 신선가격만료2026-11-30T11:51:07Z(KST20:51:07). 영수증 `target/semantic-boundary-live-20261129/verification.json`. heldout24/주석/이전유료본문 hash만·파싱/실행/정답사용0.
- **Open issues / blockers:** 실제provider 스키마수용/latency/token/cost/4096충분성/추천품질 미검증. 원격취소완료/실청구는보장하지않고결과불명예약을보존한다. 자연어함의/적용여부자기선언미인증·wholeRequestVerified/applicationEligible/meaningCertified=false. 기존B2원본위반/61쌍세부미해결/사람0/2/이전제품Java앱로드미확인 유지.
- **Next single feature:** **신선가격/누적원장/고정계획 재확인 후 명시적요청에 따른 공개개발평가 통제실행·응답/사용량/미해결항목 분석**. 이번준비에서유료실행하지않고 새요청전시작하지않는다. 가격만료시 새검토/버전계획이필요하다. 기존유료/프로토콜/정답/제품을덮어쓰지않고 heldout실행·제품연결 자동시작없음.
- **First files to inspect next session:** AGENTS.md; 이문서; 새LIVE_PREPARATION보고서; 새Python실행기/검사·launcher·정책; `target/semantic-boundary-live-20261129/{prepared-v1/plan.json,verification.json}`; 기존compact요청/계약. validation질문·키는읽지않는다.

이번 Python/정책·문서 변경은 **Eclipse F5만 필요**하며 앱/백엔드/IDE를 재시작하지 않았다. 아래는 이전 세션 이력이다.

## 2026-11-29 compact 메모리 SDK 기록

- **Current phase / status:** 2026-11-29 KST. **품질 고도화4단계 진행 중: 기존 입력상한을 유지한 별도 compact 메모리SDK 어댑터·후검사 완료**. 실제provider·의미품질·제품반영은 미검증이며 독립사람0/2·의미UNJUDGED 유지다.
- **Completed in this session:** 새 `OFFLINE_SEMANTIC_BOUNDARY_COMPACT_V1`으로 예시 반복양식을 줄였다. 가상16예시/7경계군의 질문·근거·판정·이유, 고정공개17요청/61후보의 질문·조건·그룹·서버검사·전체스냅샷을 보존했다. plan/기존입력pin·새fingerprint·스키마template/snapshotBindings를 묶고 실제openai-java4.105.0을 소유memory HTTP로 실행했다. SDK wire 전체JSON동등성·응답/usage/ID/snapshot 연결과 Python전체차원/그룹/인용/잔여의미 후검사를 분리해 61합성UNKNOWN 전체통과. [결과·제한·실행](AI_SEMANTIC_BOUNDARY_MEMORY_SDK_2026-11-29.md).
- **Files changed:** 새 Python준비/후검사·검사2개, test-only Java어댑터·검사2개, 위문서, 이문서, AI_ROADMAP 총7파일. Eclipse 선택동기화/기존문서2백업(`target/semantic-boundary-memory-sdk-sync-20261129/before`)/7파일hash일치. 사전기록영역의무관작업본429/Eclipse397파일·75정책pin·유료12파일·기존전체예시/계약/SDK/반환본/제품코드 보존.
- **Tests run and results:** 작업본/Eclipse 각각 **Java23 PASS**(새15+기존계약4/SDK4선택), **Python98 PASS**(새12+기존86), 실패·오류·skip0. 새JUnit `SemanticBoundaryMemorySdkTest`, 기존8선택과 `python -B -m unittest discover -s scripts -p test_semantic_boundary_compact.py -v` 및 이전5검사파일. Maven은`-o -q`로실행. `--build`/SDK재생/`--verify-sdk`·Ajv17schema/정상17/오류68거부 양쪽통과, 독립생성10파일바이트일치. 429/500무재시도·불완전/거절/model/usage오류·과대/다중바이트·잘못된fp/ID/snapshot·중복batch·시간초과/close후늦은결과·동시진입·호출자interrupt·후검사불일치를검사했다. 제품/Spring/React/브라우저/실제provider/서비스DB/전체회귀 미실행.
- **Decisions / assumptions verified:** 누적context UTF-16 **579,407→166,725 ≤196,608**(기존상한유지), 지침6,006자·17SDKwire총491,207bytes/최대30,531bytes. SDKclients1/attempts17/합성usageKnown17/unknown0, proxy769,735+2×outputAllowance69,632=908,999≤기존2,000,000. 합성usage input1700/cached340/output850/reasoning170은codec검사용이며실제토큰/청구아님. Java는decoded/bound상태만보고하고Python후검사에서전체선언규칙을확인한다. 실제의미함의·적용여부자기선언은미인증. 기존유료/validation24/주석hash만·파싱/실행/정답사용0. 신규provider/DB쓰기/실제예약0·기존누적$1.994072100/실청구UNKNOWN. 영수증 `target/semantic-boundary-memory-sdk-20261129/verification.json`.
- **Open issues / blockers:** 실제provider 스키마부분집합수용/출력상한4096충분성/지연·비용·추천품질 미검증. 합성UNKNOWN61은새모델판정이아니다. 기존full버전과고정SDK는변경하지않았으며새compactSDK만별도로검증했다. 모델의잘못된지원/NOT_REQUIRED자기선언을자동판별하지못함. 과거B2원본위반/61쌍세부미해결/사람0/2/의미UNJUDGED/wholeRequestVerified=false/applicationEligible=false/meaningCertified=false·실환경종합수용/이전제품Java앱로드미확인 유지.
- **Next single feature:** **새compact프로토콜의 기본비활성 실제개발평가 실행기 준비**. provider스키마/출력상한·신선한가격/누적예산·고정입력/원장/실패/시간한도를확인하는 별도경로로제한한다. 준비만으로실제호출하지않으며새요청전시작하지않는다. 기존유료원장·프로토콜/입력·정답·제품은덮어쓰지않는다. 실제유료평가·제품연결·validation실행 자동시작없음.
- **First files to inspect next session:** AGENTS.md; 이문서; 새MEMORY_SDK문서; 새compact Python/검사·Java어댑터/검사; `target/semantic-boundary-memory-sdk-20261129/{prepared-v1/memory-plan.json,sdk-accounting.json,post-sdk-check.json,verification.json}`; 이전disabled live개발평가/정책/launcher(수정전pin확인). validation질문은읽지않는다.

이번 test-only Java/Python·문서 변경은 **Eclipse F5만 필요**하며 앱/백엔드/IDE를 재시작하지 않았다. 아래는 이전 세션 이력이다.

## 2026-11-29 별도 오프라인 JSON 어댑터·호환성 기록

- **Current phase / status:** 2026-11-29 KST. **품질 고도화4단계 진행 중: 새 의미 경계의 별도 오프라인 JSON 요청·응답 어댑터/크기·스키마·binding 검사 완료**. 1단계완료/2단계사용자조정범위완료/3단계제한28작품기술완료/5~8단계예정. 실제SDK·provider·의미품질·제품반영은 미검증이다.
- **Completed in this session:** `OFFLINE_SEMANTIC_BOUNDARY_ADAPTER_V1`을 추가했다. 고정공개17wire/61후보의 질문·조건·그룹·서버검사·스냅샷을 보존하고 새지침/스키마template/부모wire에 새fingerprint를 묶는다. 응답의ID·snapshotSHA·그룹·인용·차원적용여부/선언일관성·전후현재스냅샷을 검사한다. 61기계적합성UNKNOWN 재생을 실제모델판정과 분리했다. 필수차원은 자동정답추가 없이 모델의 REQUIRED/NOT_REQUIRED/UNCERTAIN 자기선언으로 표시한다. [현재단계·결과·제약](AI_SEMANTIC_BOUNDARY_ADAPTER_2026-11-29.md).
- **Files changed:** `scripts/semantic_boundary_adapter.py`, `scripts/test_semantic_boundary_adapter.py`, `scripts/check_semantic_adapter_schema.cjs`, 위문서, 이문서, AI_ROADMAP 총6파일. Eclipse 선택동기화/기존문서2백업(`target/semantic-boundary-adapter-sync-20261129/before`)/6파일hash일치. 사전기록영역의무관작업본409/Eclipse383파일·75정책입력pin·유료12파일·기존반환본/분석/가상예시·Java계약/SDK/제품코드 보존.
- **Tests run and results:** 작업본/Eclipse 각각 **Python86 PASS**(새22+경계18+AI16+사람비교19+패킷11), 실패·오류·skip0. `python -B -m unittest discover -s scripts -p test_semantic_boundary_adapter.py -v` 및 기존 `test_evidence_semantic_boundaries.py`, `test_evidence_responsibility_ai_review.py`, `test_evidence_responsibility_compare.py`, `test_evidence_responsibility_review.py`. 기본CLI/`--build` 양쪽exit0·독립생성4JSON+Ajv기록1 바이트일치. 로컬기존Ajv6.12.6으로17schema/정상17통과·오류68거부;패키지설치/프런트변경0. ID/snapshot교차위조·변경된질문/지침/스키마/wire·검사중스냅샷변화·누락/중복·UNKNOWN/NA우회·위조인용·과대입력·기본무파싱·불변보관을 검사했다. Java/Maven/SDK/실제provider/Spring/React/브라우저/서비스DB/전체회귀 미실행.
- **Decisions / assumptions verified:** 단일context최대43,314bytes/65,536·wire최대89,223/262,144·총wire1,489,632/2,097,152로 새로컬상한통과. 단 누적context UTF-16 **579,407 > 기존SDK196,608**이며 고정계약재구성도 달라 **기존SDK직접호환불가**다. 기존상한을 변경하지 않았다. 출력상한4096은 원wire보존값일뿐 충분성/토큰·지연·비용효과 미측정. 구조-only3step은 이번의미어댑터대상제외이며새우회실행검증아님. JSONSchema로의미함의/provider부분집합수용을인증하지않는다. 기존유료/validation24/과거주석hash만·파싱/실행/정답사용0. 새provider/DB쓰기/예약0·기존누적$1.994072100/실청구UNKNOWN. 영수증 `target/semantic-boundary-adapter-20261129/verification.json`.
- **Open issues / blockers:** 모델이 적용여부나지지를잘못선언하면통과가능(한계검사포함). 실제의미판정/새질문개선/독립사람검토/제품채택미완료. 입력량축소와별도SDK메모리codec검사가필요하며실제provider스키마수용/출력상한충분성미확인. 과거B2원본위반/61쌍세부미해결/사람0/2/의미UNJUDGED/wholeRequestVerified=false/applicationEligible=false/meaningCertified=false·실환경종합수용/이전Java앱로드미확인 유지.
- **Next single feature:** **입력량을 기존상한안으로제한한 별도메모리SDK어댑터검증**. 핵심경계·원질문·후보를보존하며지침/예시구성을줄인새버전을만들고 in-memory직렬화·응답decode/binding/한도를검사한다. 이번전체예시초안/고정유료계약/입력·정답은덮어쓰지않는다. 새요청전시작하지않는다. 실제유료평가·제품연결·validation실행 자동시작없음.
- **First files to inspect next session:** AGENTS.md; 이문서; 새ADAPTER문서와Python/Node검사; 기존경계도구/16가상예시; 기존 EvidenceResponsibilityContract/EvidenceResponsibilitySdkAdapter 및관련검사(pin확인); `target/semantic-boundary-adapter-20261129/{verification.json,schema-check.json,adapter-f308a9613b6b032ce13c51f6892f9f9972f6dbc68b87d1b3442e6f7f1f66e42c/compatibility.json}`. validation 질문은읽지않는다.

이번 Python/Node·문서 변경은 **Eclipse F5만 필요**하며 백엔드/IDE를 재시작하지 않았다. 아래는 이전 세션 이력이다.

## 2026-11-29 의미 판정 경계 예시·회귀검사 기록

- **Current phase / status:** 2026-11-29 KST. **4단계 의미 판정 경계의 별도 오프라인 예시·선언 검사·회귀검사 완료**. 실제 모델 품질/제품 반영은 미검증이며 독립 사람0/2·의미UNJUDGED 유지다.
- **Completed in this session:** 새 `OFFLINE_SEMANTIC_BOUNDARIES_V1`에 가상16사례/17그룹·지침 초안·필수 차원 선언 검사를 추가했다. 동일 시공간 모순/가수·음악가 구체성/상호성/가족 맥락/중심성/UNKNOWN과 근거 부족/전체 질문 잔여 의미를 대비한다. 필수UNKNOWN·NOT_APPLICABLE로 지지 우회/범위미확인 모순/추출그룹만으로 전체지지/모호함을 근거부족으로 합침 등을 차단한다. 거짓 세부지지 자기선언은 여전히 통과할 수 있다는 한계도 검사했다. [범위·예시·실행·한계](AI_SEMANTIC_BOUNDARIES_2026-11-29.md).
- **Files changed:** `scripts/evidence_semantic_boundaries.py`, `scripts/test_evidence_semantic_boundaries.py`, `docs/reviews/evidence-semantic-boundaries-v1.json`, 위 문서, 이 문서, AI_ROADMAP 총6파일. Eclipse 선택 동기화/기존 문서2백업(`target/evidence-semantic-boundaries-sync-20261129/before`)/선택hash일치. 사전 기록 영역의 무관 작업본394/Eclipse370파일·유료12파일·기존 모델/AI 반환본·분석·75정책입력pin·Java 계약/프롬프트/스키마/SDK/제품 코드 보존.
- **Tests run and results:** 작업본/Eclipse 각각 **Python64 PASS**(신규18+AI비교16+사람비교19+패킷11), 실패·오류·skip0. `python -B -m unittest discover -s scripts -p test_evidence_semantic_boundaries.py -v` 및 기존 `test_evidence_responsibility_ai_review.py`, `test_evidence_responsibility_compare.py`, `test_evidence_responsibility_review.py`. 기본CLI/`--build` 양쪽exit0·독립생성4파일 바이트일치. 입력SHA/domain·원문인용·그룹누락/중복·경로/불변보관·데이터속명령·전체미해결·기본실행무파싱 검사 통과. Java/Maven/전체회귀/Spring/React/브라우저/실제모델/서비스DB 검사는 실행하지 않았다.
- **Decisions / assumptions verified:** 새 기대값은 작성자 설계 합성선언(지지5/부족8/모순2/UNKNOWN1)이며 실제모델 성과/독립정답이 아니다. requiredFacets는 자동 추출·진실 인증이 아닌 작성자 가정이다. 새scope의COMPLETE는 전체지지/명시적반증 선언이며 과거A/Bscope는 소급변환하지 않았다. 보충초안33,104바이트/상한65,536,실제토큰/latency/비용효과는미측정. 기존 유료/validation24/과거주석은hash만·파싱/실행/정답사용0. 신규provider/DB쓰기/예약0·기존누적$1.994072100/실청구UNKNOWN. 검증영수증 `target/evidence-semantic-boundaries-20261129/verification.json`.
- **Open issues / blockers:** 자연어에서 필수차원·의미함의·같은범위반증을 자동검증하지 않는다. 정확인용+지원자기선언만으로 의미를 인증할 수 없다. 새선언형식은 기존고정Java계약/SDK스키마에 직접호환되지 않으며 아직모델요청에연결하지않았다. 이전B2원본위반/실제61쌍세부미해결/사람미수행/wholeRequestVerified=false/applicationEligible=false/meaningCertified=false·일반화/실환경종합수용/이전Java앱로드미확인 유지.
- **Next single feature:** **새 지침·차원 선언의 별도 오프라인 요청/응답 어댑터와 기존 공개 개발요청의 크기·스키마·binding 호환성 검증**. 기존계약/유료프로토콜/고정입력·정답을 덮어쓰지 않는 새프로토콜로 한정한다. 새 요청 전 시작하지 않는다. 실제모델/유료평가·제품연결·validation실행은 자동시작하지 않는다.
- **First files to inspect next session:** AGENTS.md; 이 문서; AI_SEMANTIC_BOUNDARIES 문서; 새Python도구/검사·합성예시JSON; 기존 EvidenceResponsibilityContract/EvidenceResponsibilitySdkAdapter와 관련검사(수정전pin확인); `target/evidence-semantic-boundaries-20261129/{verification.json,examples-31f4837e927fb33210ba693ecd95fe80a191d95e2f9f89a1a73cc5baee65c9eb}`. validation 질문은 읽지 않는다.

이번 Python/예시·문서 변경은 **Eclipse F5만 필요**하며 백엔드/IDE를 재시작하지 않았다. 아래는 이전 세션 이력이다.

## 2026-11-29 Codex 반환본 비교·분석 기록

- **Current phase / status:** 2026-11-29 KST. **4단계 Codex 반환본2개의 오프라인 검증·비교 및 사후 원인 분석 완료**. AI 검토이며 독립 사람0/2·의미UNJUDGED·제품 연결 미완료를 유지한다.
- **Completed in this session:** 별도 AI 전용 검증기를 추가했다. A/B 각61쌍·73그룹의 hash/인용/형식 검증 후 반환본·부속파일 원본을 먼저 보관하고 고정 모델 선언과 비교했다. 최종 판정61/61일치(지지3/부족57/UNKNOWN1)이나 그룹판정72/73·중심성49/73·scope23/61일치다. A 일관성 위반0/B2를 분리하고 해결분모0/61·미해결61/61·정확도null을 공개했다. B의 사자/코렐라인 그룹 지지를 부족으로 보류하는 사후 제안2개와 기존 모델과 다른11건의 근거·원인 가설·후속 조치를 기록했다. 원본 수정/자동 정답/사람 판정 대체는 없다. [결과·한계·실행 방법](AI_EVIDENCE_RESPONSIBILITY_AI_REVIEW_2026-11-29.md).
- **Files changed:** `scripts/compare_evidence_responsibility_ai_review.py`, `scripts/test_evidence_responsibility_ai_review.py`, 위 문서, `docs/reviews/evidence-responsibility-ai-analysis-20261129.json`, 이 문서, AI_ROADMAP 총6파일. Eclipse 선택 동기화/기존 문서2백업(`target/evidence-responsibility-ai-review-sync-20261129/before`)/6파일hash일치. 사전 해시 기록 영역의 무관 작업본373/Eclipse352파일·paid12·기존 패킷/사람 비교기/정책입력을 보존했다.
- **Tests run and results:** 작업본/Eclipse 각각 **Python46 PASS**(AI16+기존비교19+패킷11), 실패·오류·skip0. `python -B -m unittest discover -s scripts -p test_evidence_responsibility_ai_review.py -v` 및 기존 `test_evidence_responsibility_compare.py`, `test_evidence_responsibility_review.py`. 기본 CLI/실제 두 AI 반환본 CLI 양쪽 exit0·최종 비교/봉인11파일 독립 생성 바이트일치. 위조인용/누락·중복/잘못된enum·group/AI와사람 경계/노출 메타데이터 보존/봉인실패 전 모델접근차단/변경불가 보관/0분모를 검증했다. Java/전체회귀/실제acceptance/Spring/React/브라우저/서비스DB 검사는 실행하지 않았다.
- **Decisions / assumptions verified:** 기존 모델과 차이11=지지→부족2/모순→부족8/부족→UNKNOWN1. 모순8은 시공간 범위7+다른 중심줄거리1로 원인 가설을 분리했다. 지지3도 세부 차원 이견으로 해결분모에 넣지 않았다. B2 수정안은 POST_OUTPUT_AI_PROPOSAL_NOT_APPLIED이며 원 최종판정은 부족으로 동일하다. 사후 분석은 독립 정답이 아니다. validation24/기존 주석은hash만·파싱/실행/정답사용0. 추가provider/DB쓰기/예약0·기존누적$1.994072100/실청구UNKNOWN. 검증 영수증은 `target/evidence-responsibility-ai-review-20261129/verification.json`.
- **Open issues / blockers:** 원본 B2 일관성 위반과61쌍의 세부 미해결은 남는다. AI 자기선언/두 파일/인용 존재는 독립성·의미 함의·정답 인증이 아니다. 사람 검토 미수행/의미품질UNJUDGED/wholeRequestVerified=false/applicationEligible=false/meaningCertified=false. 실제 프롬프트 수정 효과·카탈로그 보강 효과·일반화/실환경종합수용/이전Java앱로드 여부는 미검증이다.
- **Next single feature:** **판정 경계의 오프라인 예시·회귀검사 보강**: 동일 시공간의 명시적 모순, 좁은 요청과 넓은 근거, 상호성·가족 맥락·중심성, UNKNOWN과 근거 부족 구분. 기존 유료 프로토콜/고정 입력·정답/제품 경로는 변경하지 않는다. 새 요청 전 시작하지 않는다. 추가유료호출·제품연결·validation실행은 자동 시작하지 않는다. 실제 사람 독립 검토는 별도 미완료로 유지한다.
- **First files to inspect next session:** AGENTS.md; 이 문서; AI_EVIDENCE_RESPONSIBILITY_AI_REVIEW 문서; 위 분석JSON의11건과B2제안; 새AI비교기/검사; 기존 분리계약/고정프롬프트의 관련 경계(수정 전pin확인); `target/evidence-responsibility-ai-review-20261129/{verification.json,comparison-b3e55e5042e9a5f16a755e063be5c527b0494eb88fb2370f92cd05ac137b9e03/comparison.json}`. validation 질문은 읽지 않는다.

이번 Python/문서 변경은 **Eclipse F5만 필요**하며 백엔드/IDE를 재시작하지 않았다. 아래는 이전 세션 이력이다.

## 2026-11-29 사람 반환본 비교기 준비 기록

- **Current phase / status:** 2026-11-29 KST. **4단계 반환 양식의 오프라인 검증·비교기 구현 및 독립 사람 검토 안내 완료**. 실제 반환본은 없으며 독립 사람0/2·의미UNJUDGED·제품 연결 미완료다.
- **Completed in this session:** 전61쌍/전그룹·packet/protocol/slot·enum/설명·정확 인용·추출/잔여 의미·조건부 지지 규칙, 노출/독립성/서로 다른 가명과 조정자 원본hash 확인을 검증한다. 실제 모드는 검증 후 원본 바이트를 먼저 hash 보관하고서만 기존 모델 선언을 읽는다. 원 판정/그룹별 일치·이견·UNKNOWN·비교 가능/미해결 분모를 분리하며 자동 정답/이견 해결/의미 합격은 생성하지 않는다. [실제 사람 검토 절차·메타데이터·명령](AI_EVIDENCE_RESPONSIBILITY_HUMAN_REVIEW_GUIDE_2026-11-29.md).
- **Files changed:** 새 Python 비교기/검사2개·위 안내 문서·이 문서·AI_ROADMAP 총5파일. Eclipse 선택 동기화·기존 문서2개를 `target/evidence-responsibility-compare-sync-20261129/before`에 백업·선택 해시 일치. 무관 작업본486/Eclipse483파일 보존. 기존 패킷/빈 양식10파일은 양쪽 그대로 보존했다.
- **Tests run and results:** 작업본/Eclipse 각각 **Python30 PASS**(새19+기존패킷11), 실패·오류·skip0. `python -m unittest discover -s scripts -p test_evidence_responsibility_compare.py -v` 및 `test_evidence_responsibility_review.py`. 기본 CLI와 `--synthetic-demo`도 양쪽 exit0·독립 생성6파일 바이트 일치. 미작성/위변조/누락·중복/위조인용/지지 모순/동일인·노출/확인서hash·형식 오류/분모0/보관 실패 전 모델 접근 차단 등을 검사했다. Java/실제acceptance/서비스DB/Spring/React/브라우저/전체회귀는 재실행하지 않았다.
- **Decisions / assumptions verified:** 합성61쌍/60비교가능·1미해결은 형식 검사이며 실제 작품 의미 판정/모델 성과가 아니다. TEST_SYNTHETIC은 사람0/실제모드 혼용 차단. 실제 두 반환본과 조정자 확인이 통과할 때만2로 기록하되 COORDINATOR_ATTESTED_NOT_AUTHENTICATED를 함께 표시하고 의미UNJUDGED 유지. 정책75입력pin 양쪽 일치·paid12/이전target22/기존패킷10보존. validation24/주석/paid는 이번 실행 hash만·질문 미파싱/미실행·사후주석 정답사용0. 새provider/DB쓰기/예약0·누적$1.994072100/실청구UNKNOWN. 영수증은 작업본 `target/evidence-responsibility-compare-20261129/verification.json`.
- **Open issues / blockers:** 실제 사람 미모집/미배포·미반환·미판정, 실제 `--compare` 미실행. 실제 신원·독립성은 조정자가 확인하며 JSON 자기 선언/두 파일/정확 인용 존재로 자동 인증하지 않는다. wholeRequestVerified=false/applicationEligible=false/meaningCertified=false. 이견/불확실성 해결·일반화 품질·사전 독립풀·과거오류3/36·원래Phase7/실환경종합수용/이전Java앱로드미확인은 유지한다.
- **Next single feature:** **실제 독립 사람 두 명의 반환본 수용·비교와 이견 목록 검토**. 두 반환본/조정자 확인서가 있어야 실행하며 없으면 사람 검토 대기로 남긴다. 합성 답/Codex 판정으로 대체하지 않는다. 추가유료호출·제품연결·validation 질문 실행·다른 기능은 자동 시작하지 않는다.
- **First files to inspect next session:** AGENTS.md; 이 문서; HUMAN_REVIEW_GUIDE; 새 비교기/검사; 기존 packet-v1/coordinator와 두 packet; 작업본 `target/evidence-responsibility-review-returns-20261129/{reviewer-A.json,reviewer-B.json,coordinator-attestation.json}` 존재 여부 및 원본hash(현재 없음); `target/evidence-responsibility-compare-20261129/{readiness-v1,synthetic-v1,verification.json}`. validation 질문은 읽지 않는다.

이번 Python/문서 변경은 **Eclipse F5만 필요**하며 백엔드/IDE를 재시작하지 않았다. 아래는 이전 세션 이력이다.

## 2026-11-29 블라인드 패킷·빈 양식 준비 기록

- **Current phase / status:** 2026-11-29 KST. **4단계 실제 의미61쌍의 블라인드 패킷·빈 양식·검토 기준 준비 완료**. 독립 사람 검토/의미 품질 수용·제품 연결은 미완료다.
- **Completed in this session:** 고정17개 request wire의 SHA/바이트/context와 계획을 대조해 61쌍 전부를 포함했다. 질문/조건/그룹/가시근거를 보존하고 두 슬롯별 순서를 섞었다. 검토자 폴더에는 모델/Codex 선언·원ID·배치·검색 순위가 없다. 양식은 전부 미작성·각 packet hash에 연결되며 기존 작성 파일은 덮어쓰지 않는다. [배포·기준·한계](AI_EVIDENCE_RESPONSIBILITY_BLIND_REVIEW_2026-11-29.md).
- **Files changed:** Python 생성기/검사2개·위 새 문서·이 문서·AI_ROADMAP 총5파일. Eclipse 선택 동기화·기존 문서2개를 `target/evidence-responsibility-blind-sync-20261129/before`에 백업·해시 일치. 산출물은 양쪽 `target/evidence-responsibility-blind-20261129/packet-v1`에 독립 생성했다. 무관 작업본483/Eclipse480파일 보존.
- **Tests run and results:** 작업본/Eclipse 각각 **Python11 PASS**, 실패·오류·skip0. `python -m unittest discover -s scripts -p test_evidence_responsibility_review.py -v`; `python scripts/prepare_evidence_responsibility_review.py`. 원문/61쌍 포함 범위·blank/binding·판정 누출·위변조 차단·Unicode/HTML 이스케이프·기존 작성파일 보존 검사 통과, 생성10파일 양쪽 바이트 일치. 첫 작업본 실행의 sandbox 임시폴더 권한 오류2건은 전용 project target 임시폴더로 옮겨 해소했다. 기존 Java/실제acceptance/서비스DB/Spring/React/브라우저/전체 회귀는 재실행하지 않았다.
- **Decisions / assumptions verified:** 구조-only3배치/12후보·빈 후보는 의미 분모에서 제외. 작품 제목은 보이므로 판정 비공개이며 작품 정체성 맹검/사전 등록 검증셋은 아니다. 정책75입력pin은 양쪽 일치·기존paid12/이전target22파일 보존. validation24/주석/paid는 hash만·질문 미파싱/미실행, 사후주석 정답사용0. 새provider/DB쓰기/비용예약0·누적예약$1.994072100/실청구UNKNOWN 유지. 영수증은 작업본 `target/evidence-responsibility-blind-20261129/verification.json`.
- **Open issues / blockers:** 독립 사람0/2·의미UNJUDGED·wholeRequestVerified=false/applicationEligible=false/meaningCertified=false. 실제 사람 미모집/미배포·미판정이며 파일 두 개/자기 선언은 독립성 인증이 아니다. 모든 양식/그룹 작성·신원/노출 확인·반환 원본 봉인·이견 처리는 후속이다. 과거오류3/36·원래Phase7/실환경종합수용/이전Java앱로드미확인 유지.
- **Next single feature:** 반환 사람 양식의 **무과금 검증·비교기**. 먼저 합성 양식으로 packet binding/정확 인용/누락/이견·미해결 처리를 검증하고 실제 독립 반환본이 있을 때만 비교한다. 사람 판정 자동생성·추가유료호출·제품연결·validation 질문 실행은 하지 않는다. 새 요청 전 다음 기능을 시작하지 않는다.
- **First files to inspect next session:** AGENTS.md; 이 문서; BLIND_REVIEW 문서; `scripts/prepare_evidence_responsibility_review.py`/검사; 작업본 `target/evidence-responsibility-blind-20261129/packet-v1/{coordinator,reviewer-A,reviewer-B}`와 verification; 사람 반환본이 있으면 변경 전 별도 보관하고 원본 hash 확인. validation 질문은 읽지 않는다.

이번 Python/문서 변경은 **Eclipse F5만 필요**하며 백엔드/IDE를 재시작하지 않았다. 아래는 이전 세션 이력이다.

## 2026-11-29 분리 계약 실제 평가·결과 검토 기록

- **Current phase / status:** 2026-11-29 KST. **4단계 분리 계약의 실제 개발평가 1회 완료·결과 검토 완료**. 의미 품질 수용·제품 연결·4단계 전체 완료는 아니다.
- **Completed in this session:** 에이전트에 전용 키가 없어 사용자가 비공개 launcher로 실행했다. `EVALUATION_COMPLETE_CONTRACT_ONLY`, 8공개사례/73후보/20step 전체 검사·의미17호출/구조3우회/실패0/미시도0. 원장40항목의 hash chain/START·END·예약·결과와 정책·계획·이력 binding, 저장된 구조화 선언의 정확 인용/그룹/ID/snapshot 계약을 읽기 전용으로 재검사했다. 추가 호출/재시도0. [실제 결과와 한계](AI_EVIDENCE_RESPONSIBILITY_LIVE_2026-11-29.md).
- **Files changed:** 이 문서·AI_ROADMAP·위 LIVE 문서의 실제 결과 항목만 변경했다. 코드/정책/질문/후보/기존 결과는 보존했다. Eclipse 문서3개 선택 동기화·기존3백업(`target/evidence-responsibility-run-review-sync-20261129/before`)·해시 일치, 검사 범위 무관 작업본479/Eclipse476파일 보존. 실제 paid는 작업본 canonical 경로를 공유하며 Eclipse에 복사하지 않는다.
- **Tests run and results:** 사용자 실제 opt-in acceptance **1 PASS/169.675초**. 이번 에이전트 기본 source launcher도 별도1 PASS/READY/live=false/keyRead=false/providerCalls0이었다. target의 읽기 전용 Java 검토 도구 compile/실행 exit0·전73후보 계약 재검사 통과. 준비세션의 양쪽Java65/Python4는 이전 PASS 이력이며 이번 미실행/중복합산 없음. 실제평가17 provider호출 외에 검토용추가호출0. 서비스DB/Spring/React/브라우저/전체회귀는 미실행.
- **Decisions / assumptions verified:** 의미61후보=지원5/부족48/모순8, 구조12=NOT_REQUESTED. D15의 type/장르 입증을 모델 인용에 다시 맡기지 않았다. 입력33128/캐시0/출력25266(추론12480부분집합),usageKnown17/unknown0. 신규예약$0.292785900/누적$1.994072100/승인총$3/실청구UNKNOWN. 이전 실패예약도 유지한다. 고정52/유료이력10·정책75입력pin은 양쪽일치, 기존paid9/관련target22·새paid3파일 보존. validation24 hash만·질문미파싱/미실행·사후주석 정답사용0. 영수증·실제JUnit XML은 작업본 `target/evidence-responsibility-run-review-20261129`에 있다.
- **Open issues / blockers:** 의미품질UNJUDGED/독립사람0/2·wholeRequestVerified=false/applicationEligible=false/meaningCertified=false. 비교가능한61쌍에서 기존지원4유지/부족1→지원/기존모순4→부족/부족8→모순이며 계약·지시문이 달라 정확도/품질개선/동일조건반복안정성 점수가 아니다. D06사람존재와 시간·공간 범위의 모순강도 등 독립검토 필요. 성공원시본문은 미보관이므로 성공response SHA 독립재계산 대신 저장된 선언을 재구성해 계약 재검사했다. 과거오류3/36·원래Phase7/실환경종합수용/이전Java앱로드미확인 유지.
- **Next single feature:** 실제 의미61쌍의 독립 검토용 **블라인드 패킷·빈 양식·수용 기준 준비**. 모델 선언/Codex 사후 주석을 독립 정답으로 제공·사용하지 않는다. 완료 START 원장 삭제/초기화/재개·추가유료호출·제품연결은 자동 시작하지 않는다. 새 요청 전 다음 기능을 시작하지 않는다.
- **First files to inspect next session:** AGENTS.md; 이 문서; LIVE 문서 실제종료검토; 작업본 `target/evidence-responsibility-run-review-20261129/{live-review,verification,declaration-review-not-gold,declaration-transitions-not-gold}.json`; canonical `target/evidence-responsibility-live-20261129/paid/{journal.jsonl,result.json}`; 기존 독립 검토 양식/기준·분리계약. validation 질문은 읽지 않는다.

이번 문서 변경은 **Eclipse F5만 필요**하며 백엔드/IDE를 재시작하지 않았다. 아래 항목은 이전 세션 이력이다.

## 2026-11-29 분리 계약 실제 경로 준비 기록

- **Current phase / status:** 2026-11-29 KST. **4단계 분리 계약 전용 기본 비활성 실제 개발평가 경로 준비·무과금 검증 완료**. 실제 provider 평가/의미 수용/제품 연결은 하지 않았다.
- **Completed in this session:** 별도 `EVIDENCE_RESPONSIBILITY_LIVE_V1` 평가 실행기·영속 원장·75입력pin 정책·기본 비활성 launcher를 추가했다. 20step 중 의미17배치만 force된 예약 후 dispatch하고 구조3배치는 무예약 BYPASS로 기록한다. 현재 가격/양쪽 checkout/기존 완료 원장·누적 예약을 START·각 step 전에 재검사하며, 전용 launch marker/opt-in·공유 canonical 경로·TEST/LIVE transport 일치·새 원장 START 재개 금지를 적용했다. [설계·실행 경계](AI_EVIDENCE_RESPONSIBILITY_LIVE_2026-11-29.md).
- **Files changed:** 새 Evaluation/Journal·테스트/기본 acceptance Java5개, `evidence-responsibility-live-v1.json`, `run_evidence_responsibility.ps1`/합성 Python 검사, 위 문서·이 문서·AI_ROADMAP. Eclipse 총11파일 선택 동기화·기존 문서2백업(`target/evidence-responsibility-live-sync-20261129/before`)·해시 일치. 검사 범위의 무관 작업본471/Eclipse468파일·제품/로컬 설정을 보존했다. 기존 세 유료 프로토콜·분리 계약·SDK 어댑터는 수정하지 않았다.
- **Tests run and results:** 작업본/Eclipse 각각 **Java65 PASS/Python4 PASS**, 실패·오류·skip0. Java는 새18(원장8+평가9+기본준비1)+기존47이다. 명령 `mvnw.cmd -o -Dtest=EvidenceResponsibilityJournalTest,EvidenceResponsibilityEvaluationTest,EvidenceResponsibilityEvaluationAcceptanceTest,EvidenceResponsibilitySdkAdapterTest,EvidenceResponsibilityContractTest,EvidenceSingleQuoteProtocolTest,EvidenceContractDiagnosticsTest -DevidenceResponsibilityV1=false -DevidenceSingleQuoteV1=false test`; `python -m unittest discover -s scripts -p test_evidence_responsibility_launcher.py`. 최초 sandbox loopback 소켓 권한 오류5건은 허용된 로컬 실행으로 해소했다. 실제 기본 launcher도 양쪽 READY_FOR_EXPLICIT_RUN/liveRequested=false/keyRead=false/providerCalls0이며 내부 acceptance 반복은65에 중복 가산하지 않았다. 실제 provider/서비스DB/Spring/React/브라우저/전체 회귀는 미실행.
- **Decisions / assumptions verified:** 고정 공개8사례/73후보/20step의 loopback17호출/의미61합성UNKNOWN+구조12NOT_REQUESTED·우회3, usageKnown17/unknown0. 양쪽 prepared-plan/loopback-evaluation/readiness 바이트 일치. 현재 가격 검토 유효기간은 **2026-11-30 17:24:51 KST까지**, 예약 단가0.55/0.825·전체17호출 proxy$0.292785900/전부 예약시누적$1.994072100/승인총$3/세션$0.50·더낮은 기존한도 우선. TEST 예약은 실제 비용이 아니다. 실제 누적$1.701286200/실청구UNKNOWN·새유료호출/예약/서비스DB쓰기0를 유지하며 새paid디렉터리는 없다. 고정52/유료이력10은 양쪽기존핀 일치, 기존paid6+완료paid3/관련target22 보존. validation24는 hash만·질문미파싱/미실행, 사후주석 정답사용0. 영수증·XML·로그는 `target/evidence-responsibility-live-20261129/verification.json` 등에 있다.
- **Open issues / blockers:** 실제 provider의 새schema 수용/모델 의미 판정/정확 청구·원격취소는 미검증. 의미품질UNJUDGED/독립사람0/2·wholeRequestVerified=false/applicationEligible=false/meaningCertified=false. 바이트proxy는 실제 토큰·청구 상한 인증이 아니다. 실제 실행에는 사용자의 비공개 전용 평가 키/명시적 실행이 필요하다. 과거 오류3/36·원래Phase7/실환경종합수용/이전Java앱로드미확인 유지.
- **Next single feature:** 현재 가격·누적한도·기존 원장 gate를 재확인한 뒤 고정17의미배치의 실제 개발 평가를 **한 번** 실행하고 원장/결과·계약/사용량/예약을 검토한다. 키는 비공개 터미널만 사용한다. 이번 작업에서는 `-Run`을 실행하지 않았으며 자동 재시도/기존원장삭제·초기화·재개/제품연결은 하지 않는다. 새 요청 전 다음 기능을 시작하지 않는다.
- **First files to inspect next session:** AGENTS.md; 이 문서; 새 LIVE 설계 문서; 새 Evaluation/Journal/정책/launcher; `target/evidence-responsibility-live-20261129/{readiness,prepared-plan,verification}.json`; 새 canonical paid 유무 및 기존 세 paid 원장·누적 예약 근거. validation 질문은 읽지 않는다.

이번 테스트/문서 변경은 **Eclipse F5만 필요**하며 백엔드/IDE를 재시작하지 않았다. 아래 항목은 이전 세션 이력이다.

## 2026-11-29 분리 계약 SDK 메모리 검증 기록

- **Current phase / status:** 2026-11-29 KST. **4단계 분리 계약의 SDK 메모리 교환·구조 전용 우회 검증 완료**. 실제 모델 의미 수용·제품 연결·4단계 전체 완료는 아니다.
- **Completed in this session:** 별도 `EvidenceResponsibilitySdkAdapter`가 고정 openai-java 4.105.0으로 새 계약을 직렬화/역직렬화하고 로컬 validator를 연결한다. 구조 전용은 SDK 생성/직렬화/모의 예약/교환/usage를 전부 우회한다. 소유 메모리 transport·합성키·.invalid만 사용하며 실제 키/live factory가 없다. 상태/거절/사용량/전후 snapshot/정확 인용/응답 범위/상한·재시도0·취소/close/BUSY를 검사했다. [설계와 검증](AI_EVIDENCE_RESPONSIBILITY_SDK_2026-11-29.md).
- **Files changed:** 새 SDK 어댑터/테스트/위 문서, 이 문서·AI_ROADMAP 최신 항목. Eclipse 총5파일 선택 동기화·해시 일치. 기존 문서2개와 close 보강 전 동기화 Java2개를 실행본 `target/evidence-responsibility-sdk-sync-20261129/{before,before-close-fix}`에 총4백업했다. 무관 작업본468/Eclipse465파일과 제품 설정을 보존했다. 기존 계약/SDK·유료 프로토콜·정책은 수정하지 않았다.
- **Tests run and results:** 작업본/Eclipse 각각 **Java47 PASS/실패·오류·skip0**(새19+분리계약18+기존단일근거5+진단5). 명령 `mvnw.cmd -o -Dtest=EvidenceResponsibilitySdkAdapterTest,EvidenceResponsibilityContractTest,EvidenceSingleQuoteProtocolTest,EvidenceContractDiagnosticsTest -DevidenceSingleQuoteV1=false -DevidenceEvaluationLive=false test`. 초기 새 테스트의 괄호 오타에 따른 컴파일 실패1회는 수정했다. 전체 입력량 상한 및 구조-only 처리 중 close 경계를 보강한 최종본도 양쪽47 PASS이며 반복 결과를 합산하지 않았다. Spring/서비스DB/실제provider/React/브라우저/전체 회귀는 실행하지 않았다.
- **Decisions / assumptions verified:** 공개 고정8사례/20배치/73후보(빈 D01 유지): 구조-only3배치/12후보 NOT_REQUESTED, 의미17배치/61후보 합성UNKNOWN. SDK client1/메모리교환17/usageKnown17·unknown0. input1700/cached340/output850/reasoning170은 모의 사용량이며 부분집합을 중복 가산하지 않는다. request62199 UTF-16/모의 input proxy427890/output allowance69632는 USD 예약이 아니다. 양쪽 독립 생성 wire-requests.json/compatibility.json 바이트 일치. 고정52/유료이력10은 양쪽핀 일치·기존paid6+완료paid3 및 관련target20파일 보존. validation24 해시만·질문미파싱/미실행, 사후주석 정답사용0. 새유료호출/예약/서비스DB쓰기0, 실제 누적예약$1.701286200/실청구UNKNOWN 유지. 영수증·XML·로그는 `target/evidence-responsibility-sdk-20261129`에 있다.
- **Open issues / blockers:** 의미품질UNJUDGED/독립사람0/2·wholeRequestVerified=false/applicationEligible=false/meaningCertified=false. 실제 provider의 새schema 수용/계정·가격·HTTP 취소/모델 행동·전체 실행 loop deadline/영속 비용 원장은 미검증·미연결이다. SDK codec 통과는 의미적 함의 인증이 아니다. 과거 오류3/36·원래Phase7/실환경종합수용/이전Java앱로드미확인 유지.
- **Next single feature:** 새 분리 계약 전용의 **기본 비활성 실제 개발평가 경로 준비**. 고정17의미배치/3구조우회·최신가격/누적예약/승인한도·별도 영속원장/새계획binding·재실행차단을 무과금으로 검증한다. 이전 유료 실행기·원장은 보존하고 실제 유료 호출/제품 연결은 자동으로 시작하지 않는다. 새 요청 전 다음 기능을 시작하지 않는다.
- **First files to inspect next session:** AGENTS.md; 이 문서; 새 SDK 설계 문서; EvidenceResponsibilitySdkAdapter.java/테스트; EvidenceResponsibilityContract.java; 기존 EvidenceSingleQuoteEvaluation/Journal/acceptance 및 정책·launcher(읽기전용 참고); `target/evidence-responsibility-sdk-20261129/{compatibility,wire-requests,verification}.json`; 이전 paid 원장·현재 누적 예약 근거. validation 질문은 읽지 않는다.

이번 테스트/문서 변경은 **Eclipse F5만 필요**하며 백엔드/IDE를 재시작하지 않았다. 아래 항목은 이전 세션 이력이다.

## 2026-11-29 분리 계약 오프라인 검증 기록

- **Current phase / status:** 2026-11-29 KST. **4단계 서버 구조 검사/모델 의미 근거 분리 계약의 오프라인 검증 완료**. 의미 품질 수용·제품 연결·4단계 전체 완료는 아니다.
- **Completed in this session:** 별도 `OFFLINE_EVIDENCE_RESPONSIBILITY_V1`에서 유형/장르/연도/시간/참조·제외는 서버, 주제/배경/분위기/감상 상황은 모델, ORDER는 순위 의도, AVOID/UNVERIFIABLE은 차단으로 분류했다. 구조-only는 무인용 `NOT_REQUESTED`, 의미 그룹은 전체 원문/전 그룹/관계·중심성/잔여 의미 보류와 단일 정확 인용을 검사한다. 전체 자연어 추출 완전성은 인증하지 않는다. 작품/질문 예외 없이 기존 계약·유료 결과는 보존했다. [설계·검증 범위](AI_EVIDENCE_RESPONSIBILITY_CONTRACT_2026-11-29.md).
- **Files changed:** 새 `EvidenceResponsibilityContract.java`/`EvidenceResponsibilityContractTest.java`/위 설계 문서, 이 문서·AI_ROADMAP의 최신 항목. Eclipse 신규3파일 선택 동기화 후 기존 문서2개를 실행본 `target/evidence-responsibility-contract-sync-20261129/before`에 백업·동기화했다. 총5파일 해시 일치, 무관 작업본465/Eclipse462파일 보존. 제품 소스/설정·기존 프로토콜은 변경하지 않았다.
- **Tests run and results:** 작업본/Eclipse 각각 **Java50 PASS/실패·오류·skip0**(새18+기존 protocol5/union16/diagnostics5/criteria6). `mvnw.cmd -o -Dtest=EvidenceResponsibilityContractTest,EvidenceSingleQuoteProtocolTest,EvidenceUnionPrototypeTest,EvidenceContractDiagnosticsTest,RecommendationCriteriaTest -DargLine=-javaagent:C:/Users/jaehyeon/.m2/repository/org/mockito/mockito-core/5.20.0/mockito-core-5.20.0.jar -DevidenceSingleQuoteV1=false -DevidenceEvaluationLive=false test`. 초기 동일 criteria를 변조로 잘못 지정한 테스트 fixture1건은 수정했고, 동적 Mockito attach 정지2회는 해당 실행을 중단한 뒤 startup agent로 해소했다. 반복을 중복 집계하지 않았다. 실제 모델/DB/Spring/React/브라우저/전체 회귀는 실행하지 않았다.
- **Decisions / assumptions verified:** 고정 공개8사례/73후보/20배치 재생(빈 D01 유지): D15 12후보 구조PASS/NOT_REQUESTED, 나머지61후보 합성UNKNOWN. 양쪽 독립 생성 `target/evidence-responsibility-contract-20261129/offline-review.json` 바이트 일치. 기존 D15 4지지/8보류와 전체8/61/4는 교체하지 않았다. 고정52자료/유료이력10은 양쪽 기존핀 일치, 기존paid6+완료paid3파일/관련16target파일 해시 보존. validation24는 해시만·질문미파싱/미실행. 새검사에 Codex 사후 주석 정답 사용0. 새유료호출/예약/서비스DB쓰기0, 누적예약$1.701286200/실청구UNKNOWN유지. 보존·동기화·XML 영수증은 같은 target의 `verification.json`과 로그에 있다.
- **Open issues / blockers:** 의미품질UNJUDGED/독립사람0/2, wholeRequestVerified=false/applicationEligible=false/meaningCertified=false. 구조PASS는 추출된 predicate의 snapshot 검사이며 원문 추출 완전성·정렬의 전역 최적성·인용의 의미적 함의를 인증하지 않는다. 새schema의 실제 provider 수용/모델 행동은 미검증. 과거 오류3/36·원래Phase7/실환경종합수용/이전Java앱로드미확인 유지.
- **Next single feature:** 새 분리 계약의 SDK 요청/응답 직렬화 및 구조-only 우회 경로를 별도 **무과금 메모리 transport**에서 연결·검증한다. 기존 유료 실행기를 보존하고 새 요청 전 실제 유료 평가/제품 연결/다음 기능을 시작하지 않는다.
- **First files to inspect next session:** AGENTS.md; 이 문서; 새 설계 문서; EvidenceResponsibilityContract.java/테스트; EvidenceSingleQuoteProtocol.java; EvidenceSdkAdapter.java/테스트; `target/evidence-responsibility-contract-20261129/{offline-review,verification}.json`. validation 질문은 읽지 않는다.

이번 테스트/문서 변경은 **Eclipse F5만 필요**하며 백엔드/IDE를 재시작하지 않았다. 아래 항목은 이전 세션 이력이다.

## 2026-11-29 기존 단일근거 실제 평가 종료 기록

- **Current phase / status:** 2026-11-29 KST. **4단계 중복근거 수정 후 실제 개발평가20/20배치 완료·결과검토 완료**. 의미품질 수용·제품연결·4단계전체완료는 아니다.
- **Completed in this session:** 최초완료알림은가격만료/키입력전차단이었다. 공식가격재검토·현재가격/과거이력검증분리 후 사용자가비공개재실행했고 EVALUATION_COMPLETE_CONTRACT_ONLY로종료했다. 이전실패D06-B02통과·8개발사례/73후보 전체계약검사·원장43항목/정확한인용/최대근거1/사용량·예약binding검토를마쳤다. 새모델추가호출/자동재시도0.
- **Files changed:** EvidenceSingleQuoteEvaluation.java/EvidenceSingleQuoteEvaluationTest.java/evidence-single-quote-v1.json; docs/AI_EVIDENCE_PRICING_REFRESH_2026-11-29.md 및 이 문서·AI_ROADMAP·AI_QUALITY_UPGRADE_PLAN. Eclipse7파일선택동기화/기존6백업·해시일치,무관작업본463/Eclipse460보존. 이전고정52/유료보고서10/제품9핀/CatalogRationale/기존두paid6파일·새paid3파일보존.
- **Tests run and results:** 작업본/Eclipse각Java74 PASS/실패·오류·skip0. 실제기본launcherREADY/livefalse/keyReadfalse/providerCalls0확인후 사용자 opt-in실제acceptance **1 PASS/200.588초**. 실제LIVE호출20/배치통과20/실패0/미시도0·73판정(지지8/근거부족61/모순4). 기본/실제/오프라인실행을중복합산하지않았다. 읽기전용review_live.py원장/금액/인용검토PASS. Python4는이전PASS이력이며이번미실행. 서비스DB/Spring·React/브라우저·전체회귀미실행.
- **Decisions / assumptions verified:** 입력44,150/캐시0/출력29,617(그중추론15,672),사용량확인20/미상0. 신규예약$0.356023250/누적$1.701286200/승인$3/실청구UNKNOWN. 예전실패예약도유지한다. paid는작업본target/evidence-single-quote-20261127/paid에고정하고Eclipse와공유한다. 현재가격만료2026-11-30 03:06:09KST·요청20초/루프420초/최대20호출/재시도0. readiness는키읽기전기록이므로실제결과는paid원장/결과로판단한다.
- **Open issues / blockers:** 독립사람0/2·UNJUDGED·applicationEligible=false/meaningCertified=false·제품채택보류. D15동일영화/장르조건에서4개지지·8개는인용으로영화type을증명못한다며보류하는구조조건/텍스트근거혼재가관찰됐다. D06인간존재만으로모순을단정한3건도증거강도검토필요. 이는Codex사후잠정관찰이며정답/정확도인증이아니다. validation24해시만·과거오류3/36·원래Phase7/실환경종합수용/이전Java앱로드미확인유지.
- **Next single feature:** 서버구조조건검증과모델의미인용을분리하는개발평가계약설계·오프라인검증. 개별작품예외/판정자동수정/새유료실행/제품연결은새요청없이시작하지않는다. 세paid/START원장삭제·초기화·재개금지.
- **First files to inspect next session:** AGENTS.md; 이문서; docs/AI_EVIDENCE_PRICING_REFRESH_2026-11-29.md의실제종료검토; target/evidence-single-quote-20261127/{live-review,paid/result}.json; target/evidence-pricing-refresh-20261129/{provisional-review,verification}.json; 원래validator/단일근거protocol/서버구조조건검증경로. validation질문은읽지않는다.

이번 테스트 전용 변경은 **Eclipse F5만 필요**하며 백엔드/IDE를 재시작하지 않았다.

## 2026-11-29 가격만료 차단 확인·재실행 준비 기록 (실제결과는 위 참조)

- **Current phase / status:** 2026-11-29 KST. **4단계 단일근거 평가의 가격 만료 차단 확인·준비 복구 완료 / 실제 모델 평가 미완료**. 완료 알림의 실행은 키 입력 전 PRICE_REVIEW_REQUIRED였고 새 paid 원장/결과가 없다.
- **Completed in this session:** 공식 가격 재확인 후 현재 가격 검토를 단일근거 정책에 분리했다. 현재 시각의 최신가격을 먼저/START·각예약 전 검사하며, 과거 정책·유료 이력은 당시 가격 시각으로 HTTP 없이 재검증한다. 과거 날짜를 덮어쓰거나 만료 차단을 우회하지 않았다. 현재 유효기간은2026-11-30 03:06:09KST까지다.
- **Files changed:** EvidenceSingleQuoteEvaluation.java/EvidenceSingleQuoteEvaluationTest.java/evidence-single-quote-v1.json; 새 docs/AI_EVIDENCE_PRICING_REFRESH_2026-11-29.md; 이 문서·AI_ROADMAP·AI_QUALITY_UPGRADE_PLAN. Eclipse7파일 선택동기화/기존소스·정책3+문서3=6백업·해시 일치,무관작업본463/Eclipse460보존. 이전고정52·유료10·제품9핀/CatalogRationale·두paid6파일 보존.
- **Tests run and results:** 작업본/Eclipse 각각Java74 PASS/실패·오류·skip0. 새가격경계1+기존73이며 미래/만료/25시간/단가변경/형식/빈정책·유효경계,실제중복 재현/단일근거·20배치loopback/원장/사용량/timeout을 확인했다. 양쪽 실제 기본launcher도READY_FOR_EXPLICIT_RUN/live=false/keyRead=false/providerCalls0으로복구. 기본launcher 반복을74에중복가산하지 않았다. Python4는이전PASS이력이며이번미실행. DB/Spring·React/브라우저·전체회귀·실제모델미실행.
- **Decisions / assumptions verified:** 현재누적예약$1.345262950/실청구UNKNOWN유지. 새전체proxy$0.356023250/전부예약시$1.701286200/승인$3/세션상한$0.50불변. 모델·단가0.55/0.825·schema/wire/계획·20호출/요청20초·루프420초/재시도0유지. 새가격은checked2026-11-28T18:06:09Z/expires2026-11-29T18:06:09Z,양쪽같다. 신규유료호출/예약0.
- **Open issues / blockers:** 실제실행은아직미완료다. 에이전트에전용키가없어 사용자가 비공개 .\scripts\run_evidence_single_quote.ps1 -Run을유효기간안에재실행해야한다. 키는숨김입력만사용한다. 독립사람0/2·UNJUDGED·서비스채택보류·validation24해시만·과거오류3/36·원래Phase7/실환경종합수용/이전Java앱로드미확인유지.
- **Next single feature:** 현재요청의남은작업은실제실행종료후canonical paid 원장/결과·진단·예약/사용량·잠정의미검토다. 기존두paid/새START원장삭제·초기화·재개/실패후자동새호출/제품연결은하지않는다.
- **First files to inspect next session:** AGENTS.md; 이문서; docs/AI_EVIDENCE_PRICING_REFRESH_2026-11-29.md; 현재단일근거정책/실행기; target/evidence-pricing-refresh-20261129/{blocked-readiness,verification}.json; target/evidence-single-quote-20261127/{readiness,paid}의상태. validation질문은읽지않는다.

이번 테스트 전용 변경은 **Eclipse F5만 필요**하며 백엔드/IDE를 재시작하지 않았다.

## 2026-11-27 단일근거 오류 수정·첫 준비 기록 (가격갱신은 위 참조)

- **Current phase / status:** 2026-11-27 KST. **4단계 실제 중복 근거 오류 수정·새 실행 경로 무과금 검증 완료 / 새 실제 실행 미확인**. 기존 재시도는7호출 후 실패했으며 전체평가는 미완료다.
- **Completed in this session:** 실제 D06-B02/월-E(49)의 groups[1].evidence에서 OVERVIEW2개 중복을 재현했다. EvidenceSingleQuoteProtocol이 후보/그룹 evidence의 strict maxItems1 및 추가 지시문을 적용하고 서버도1개를 재검사한다. 기존 validator·질문/조건/후보/snapshot은 유지하고 응답을 삭제/병합하지 않는다. 이전 실행 코드/정책/두 원장 보존을 위해 별도 EVIDENCE_SINGLE_QUOTE_V1을 준비했다.
- **Files changed:** SingleQuoteProtocol/Evaluation/Journal와 테스트·acceptance Java7개; evidence-single-quote-v1.json; run_evidence_single_quote.ps1/test_evidence_single_quote_launcher.py; docs/AI_EVIDENCE_SINGLE_QUOTE_2026-11-27.md와 이 문서·AI_ROADMAP·AI_QUALITY_UPGRADE_PLAN. Eclipse14파일 선택동기화/기존문서3백업·무관452파일 보존, 작업본 무관455파일 보존. 기존52자료·유료10·제품9핀/CatalogRationale·두paid6파일 보존.
- **Tests run and results:** 작업본/Eclipse 각각 Java73 PASS(신규19+진단5+기존49)/Python4 PASS(WinPS/pwsh 모의Maven·합성키), 실패/오류/skip0. 실제 거절본문 재현·maxItems1/이전schema2 보존·두다른필드 거절·거짓인용/빈그룹/20초·420초경계·loopback20배치/UNKNOWN73·재생/실패원장/타임아웃/무재시도/이력 검증. 최초 테스트 checked exception 선언누락2곳 컴파일오류는 수정해 해소했다. 유료 재시도V1은 별도로1 FAIL/82.33초·7호출/6통과/1거절/13미시도다. DB/Spring·React/브라우저·전체회귀 미실행.
- **Decisions / assumptions verified:** V1신규예약$0.125571050을 유지해 현재누적$1.345262950/실청구UNKNOWN. 새계획20배치 예약proxy$0.356023250/전부예약시$1.701286200/승인$3/세션상한$0.50. 동일개발8사례/73후보지만 schema/지시문 변경으로wire/계획해시 재계산. 실측7배치82초를 반영해 새루프상한420초·요청20초/최대20호출/재시도0 유지. 양쪽READY/livefalse/keyReadfalse/calls0·새유료0. 가격만료2026-11-28 21:50KST.
- **Open issues / blockers:** 전용키가 에이전트환경에 없어 사용자 비공개 .\scripts\run_evidence_single_quote.ps1 -Run 실행이 필요하다. 수정된실제schema 수용/전체평가 성공은 미확인이고 다른계약오류·20초요청실패가 남을 수 있다. 첫실행 본문은 복원불가. 사람0/2·UNJUDGED·서비스채택보류·validation24해시만·과거오류3/36·원래Phase7/실환경종합수용/이전Java앱로드 미확인 유지.
- **Next single feature:** 현재 요청의 남은 작업은 새 실제 실행 종료 후 원장/진단/사용량/예약/잠정 의미 검토다. 두 이전 paid/새 START 원장은 삭제/초기화/재개하지 않으며 실패 시 자동 새 유료 호출은 하지 않는다. 제품 연결은 별도다.
- **First files to inspect next session:** AGENTS.md; 이 문서; docs/AI_EVIDENCE_SINGLE_QUOTE_2026-11-27.md; 새protocol/실행기/정책/launcher; target/evidence-single-quote-20261127/{readiness,offline-tests,verification}.json 및 canonical paid 원장/결과; 이전 target/evidence-retry-20261127/live-review.json. validation질문은 읽지 않는다.

이번 테스트 전용 변경은 **Eclipse F5만 필요**하며 백엔드/IDE를 재시작하지 않았다.

## 2026-11-27 거절 진단·첫 재시도 준비 기록 (이후 실패 결과는 위/새 보고서 참조)

- **Current phase / status:** 2026-11-27 KST. **4단계 계약 거절 진단·별도 재시도 경로 무과금 검증 완료 / 사용자 비공개 재시도 실행 대기**. 상세 원인을 잃은 이전 응답은 복구할 수 없으며 실제 재시도 성공·의미 품질 수용은 미확인이다.
- **Completed in this session:** 서버 정의 진단 코드/JSON 위치와 최대65,536 UTF-16 단위의 거절된 공개 개발 응답 보존/재생을 추가했다. 원래 validator가 최종 수용을 결정하고 동일 wire/개발8사례·73후보·20배치를 유지한다. 기존 실패 원장/코드/정책은 보존하고 EVIDENCE_RETRY_V1 별도 원장에서 누적 예약을 이어간다. 사용자는 새 비공개 실행기로 실행 후 알려주기로 했다.
- **Files changed:** EvidenceContractDiagnostics/RetryEvaluation/RetryJournal와 테스트·acceptance Java7개; evidence-retry-v1.json; run_evidence_retry.ps1/test_evidence_retry_launcher.py; docs/AI_EVIDENCE_RETRY_2026-11-27.md 및 이 문서·AI_ROADMAP·AI_QUALITY_UPGRADE_PLAN. Eclipse14파일 동기화/기존 문서3백업/해시 일치·무관441개 보존, 작업본 무관444개 보존. 제품/기존 고정 자료42·유료10·최초 paid3파일 보존.
- **Tests run and results:** 작업본/Eclipse 각각 Java68 PASS(신규19+기존49), Python4 PASS(WinPS/pwsh 모의 Maven·합성 키), 실패/오류/skip0. 합성20배치/UNKNOWN73·정확한 진단·실패 응답 해시/오프라인 재생·429/500/사용량/timeout·재시도/재실행 금지·원장 강제 저장/동시 JVM·낮은 상한/가격 만료를 확인했다. 초기 Eclipse2명령은 로그 경로 부재로 미실행했고 디렉터리 생성 후 실제 통과했다. 집중13개는68에 포함한다. 실행 명령/로그/사전 XML은 새 보고서·target/evidence-retry-20261127 참조. DB/Spring·React/브라우저·전체 회귀 미실행.
- **Decisions / assumptions verified:** 이전 예약 $1.219691900에서 시작하며 새 전체 계획 예약 proxy $0.352910250/전부 예약 시 누적 $1.572602150/승인 $3/실청구 UNKNOWN. 작성 시 새 paid 원장 없음·신규 유료 호출/예약0. 양쪽 preflight READY_FOR_EXPLICIT_RUN/live=false/keyRead=false/providerCalls0·합성4산출물 일치. 실제 실행 후 paid 결과가 기준이며 readiness는 키 읽기 전 기록이다. 기존 가격 유효기간2026-11-28 21:50KST·요청20초/실행루프120초·자동재시도0 유지.
- **Open issues / blockers:** 전용 키가 에이전트 환경에 없어 사용자 비공개 .\scripts\run_evidence_retry.ps1 -Run 실행/종료 결과를 기다린다. 기존 오류의 특정 필드·인용 원인은 미확인이고 같은 오류/시간 초과로 다시 중단될 수 있다. 사람0/2·UNJUDGED·서비스채택 보류·별도24턴 해시만 확인·과거오류3/36·원래Phase7/실환경종합수용/이전Java앱로드 미확인 유지. 두 paid 원장을 삭제/초기화/재개하지 않는다.
- **Next single feature:** 현재 요청의 남은 작업은 새 실제 재시도 종료 후 원장/사용량/예약/진단/의미 판정 결과 검토다. 새 코드 변경·세 번째 유료 실행·제품 연결은 자동 후속으로 시작하지 않는다.
- **First files to inspect next session:** AGENTS.md; 이 문서; docs/AI_EVIDENCE_RETRY_2026-11-27.md; target/evidence-retry-20261127/{readiness,offline-tests,verification}.json 및 canonical paid 원장/결과의 존재·상태; 진단/재시도 코드와 새 정책. validation 질문은 읽지 않는다.

이번 테스트 전용 변경은 **Eclipse F5만 필요**하며 백엔드/IDE를 재시작하지 않았다.

## 2026-11-27 첫 실제 평가 중단 결과 검토 기록

- **Current phase / status:** 2026-11-27 KST. **4단계 고정 개발 실제 모델 1회 실행·중단 결과 검토 완료 / 전체 평가 미완료**. 의미 품질 수용·제품 연결은 보류다.
- **Completed in this session:** 사용자 비공개 launcher 1회 실행 결과를 검토했다. D03-B01 통과 후 D03-B02 CONTRACT_OR_SNAPSHOT_INVALID에서 중단했고 재시도하지 않았다. 7개 원장 항목/해시 체인·20개 wire/계획/정책/이력 binding·예약/사용량·4개 통과 판정의 정확한 인용을 오프라인 확인했다. 실패 응답은 해시만 남아 상세 거절 사유는 복원할 수 없다.
- **Files changed:** 새 docs/AI_EVIDENCE_MODEL_EVALUATION_2026-11-27.md; 이 문서·AI_ROADMAP·AI_QUALITY_UPGRADE_PLAN. 코드/고정 정책 변경 0. Eclipse 문서 4개 선택 동기화/기존 3개 백업/해시 일치·무관 440개 보존, 작업본 무관 443개 보존. 양쪽 고정 42자료·유료 이력 10개·제품 9핀/CatalogRationale 보존.
- **Tests run and results:** 사용자 ./scripts/run_evidence_evaluation.ps1 -Run의 실제 acceptance **1 FAIL/오류0/skip0**, 테스트 24.862초·Maven 28.179초(사용자 출력). python target/evidence-model-evaluation-20261127/review_receipt.py의 읽기 전용 원장/회계/입력 검토 PASS. 전체 20배치 중 호출2/계약통과1/거절1/미시도18, 73후보 중 형식통과4/거절배치4/미시도65. 이전 Java67/Python4 PASS는 과거 이력이다. 이번 재호출/추가 Maven/DB/Spring·React/브라우저·전체 회귀 미실행.
- **Decisions / assumptions verified:** 입력4,566/캐시0/출력2,910(그중 추론1,284); 두 호출 모두 사용량 확인. 신규 예약 $0.035831400/누적 $1.219691900/승인 $3/실청구 UNKNOWN. 실패 예약도 유지한다. 4개 모두 INSUFFICIENT_EVIDENCE/UNCERTAIN이며 의미 정확도 인증이 아니다. canonical paid 원장은 작업본 target/evidence-live-20261127/paid에 보존하고 Eclipse와 공유한다. readiness의 호출0은 실행 전 기록이다.
- **Open issues / blockers:** 평가 18배치 미시도·비어 있지 않은 7사례 완전평가0. 실패 본문/검증 위치가 저장되지 않아 인용/길이/ID/그룹/snapshot 중 정확한 원인은 미확인. 사람0/2·UNJUDGED·applicationEligible=false/meaningCertified=false·별도24턴 해시만 확인·과거 오류3/36·원래 Phase7/실환경 종합 수용·이전 Java 앱 로드 미확인 유지. 기존 공동 원장은 삭제/초기화/재개하지 않는다.
- **Next single feature:** 무과금 계약 거절 진단 경로. 검증 위치/안전한 원인 코드와 필요한 공개 평가 응답 보존 범위를 합성 위반으로 검증한다. 기존 결과를 통과로 바꾸거나 잃은 본문을 복원할 수 없다. 새 유료 실행/제품 연결은 포함하지 않고 새 요청 전 시작하지 않는다.
- **First files to inspect next session:** AGENTS.md; 이 문서; docs/AI_EVIDENCE_MODEL_EVALUATION_2026-11-27.md; EvidenceLiveEvaluation.java/EvidenceUnionPrototype.java/CatalogRationale.java 및 관련 테스트; 변경하지 않은 canonical paid 원장/결과; target/evidence-model-evaluation-20261127/{review-verification,verification}.json. validation 질문은 읽지 않는다.

이번 문서 변경은 **Eclipse F5만 필요**하며 백엔드/IDE/실행 앱을 재시작하지 않았다.

## 2026-11-27 기본 비활성 실제 평가 경로·영속 원장 구현 기록

- **Current phase / status:** 2026-11-27 KST. **4단계 기본 비활성 실제 평가 경로·영속 예약 원장 구현/무과금 검사 완료**. 실제 모델 1회 평가·의미 품질 수용·제품 연결은 미완료다.
- **Completed in this session:** 별도 EVIDENCE_LIVE_V1 경로에 공동 OS 파일 잠금·append/hash-chain 원장·force 후 예약/호출·중복/재실행 거절·실패/결과 미상 예약 유지와 가격/양쪽 입력/기존 이력 재검사를 추가했다. 실제 loopback SDK/OkHttp 본문 읽기 취소·오류/잘림/위조·원시 크기/시간 제한을 검사했다. launcher는 기본 live=false/키 미열람이며 명시 실행의 임시 키/마커를 복구한다.
- **Files changed:** EvidenceRunJournal/EvidenceLiveEvaluation 및 테스트 Java 5개; evidence-live-v1.json; run_evidence_evaluation.ps1/test_evidence_evaluation_launcher.py; 새 보고서 docs/AI_EVIDENCE_LIVE_PATH_2026-11-27.md; 이 문서·AI_ROADMAP·AI_QUALITY_UPGRADE_PLAN. Eclipse 총 12파일 선택 동기화/기존 문서 3백업/해시 일치·무관 431파일 보존. 고정 32자료·유료 보고서 10개·제품 9핀/CatalogRationale·설정 보존.
- **Tests run and results:** 작업본/Eclipse 각각 Java 67 PASS(신규 원장 8+loopback/정책/상한 9+읽기 전용 preflight 1+기존 49)·Python 4 PASS(Windows PowerShell/pwsh 모의 launcher), 실패/오류/건너뜀 0. 명령/로그는 새 보고서·target/evidence-live-20261127 참조. 양쪽 실제 기본 launcher도 READY_FOR_EXPLICIT_RUN/liveRequested=false/keyRead=false/providerCalls=0. 초기 source loopback 권한 오류 6개는 로컬 연결 권한으로 재실행해 해소했고, 모의 환경의 PATHEXT 누락도 수정했다. 반복/기본 launcher 검사를 중복 합산하지 않았다. 실제 -Run/모델·DB/Spring·React/브라우저·전체 회귀 미실행.
- **Decisions / assumptions verified:** 고정 개발 8사례/73후보/20배치의 실제 loopback 교환·계약 검사 20, 합성 UNKNOWN 73·실패/미시도 0. TEST 원장의 예약 $0.352910250/누적 사본 $1.536770750은 유료 예약이 아니다. 실제 공동 paid 원장은 생성하지 않았으며 외부 제공자 호출/신규 유료 예약 0. 기존 승인 $3/예약 $1.1838605/실청구 UNKNOWN 불변. 별도 24턴은 해시만 확인했다.
- **Open issues / blockers:** 실제 키/계정·provider TLS/API schema/usage/취소/청구·의미 품질은 미검증. 로컬 취소 종료와 제공자 작업 중단/미청구를 구분한다. 예약 바이트 proxy는 청구 상한 인증이 아니다. 정책 가격 유효 기간은 2026-11-28 21:50 KST까지이며 이후 새 검토 필요. 사람 0/2·UNJUDGED·서비스 채택 보류·과거 오류 3/36·별도 24턴 미파싱/미실행·원래 Phase7/실환경 종합 수용·이전 Java 앱 로드 미확인 유지.
- **Next single feature:** 고정 개발 8사례/20배치 실제 모델 1회 평가와 결과 검토. 유효한 가격/현재 이력·상한/공동 원장/전용 키 준비를 확인하고 실패·미판정을 보존한다. 이번 작업의 자동 후속으로 유료 실행/제품 연결을 시작하지 않는다. 새 요청 전 다음 기능을 시작하지 않는다.
- **First files to inspect next session:** AGENTS.md; 이 문서; docs/AI_EVIDENCE_LIVE_PATH_2026-11-27.md; 새 실행기/원장/acceptance test·evidence-live-v1.json·launcher; target/evidence-live-20261127/{readiness,verification}.json; canonical paid 원장의 존재 여부와 고정 유료 이력. 별도 validation 질문은 읽지 않는다.

이번 테스트/문서 변경은 **Eclipse F5만 필요**하며 백엔드/IDE/실행 앱을 재시작하지 않았다.

## 2026-11-27 SDK 어댑터·무과금 호환 검사 기록

- **Current phase / status:** 2026-11-27 KST. **4단계 테스트 전용 SDK 어댑터·무과금 호환 검사 완료**. 실제 모델 평가/의미 품질 수용/서비스 연결은 미완료다.
- **Completed in this session:** 실제 openai-java 4.105.0의 JSON 직렬화·역직렬화를 메모리 HTTP로 검사했다. 엄격한 응답 schema·모델/tier·사용량·잘린 출력/거절·429/5xx/오류 비노출·원시 응답 크기·재시도 0·deadline/취소 후 늦은 갱신 금지와 호출 전 모의 USD 예약을 검증했다. 기존 실행기와 LIVE 비활성을 유지했다.
- **Files changed:** EvidenceSdkAdapter.java/EvidenceSdkAdapterTest.java; evidence-sdk-adapter-v1.json; docs/AI_EVIDENCE_SDK_ADAPTER_2026-11-27.md; 이 문서·AI_ROADMAP·AI_QUALITY_UPGRADE_PLAN. Eclipse 총 7파일 선택 동기화/기존 문서 3개 백업/해시 일치·무관 427파일 보존 확인. 제품/resource 9핀·CatalogRationale·고정 27자료/설정 보존.
- **Tests run and results:** 작업본/Eclipse 각각 49 PASS(신규 14+실행기 16+합집합 16+예산 3), 실패/오류/건너뜀 0. 명령 ./mvnw.cmd -o '-Dtest=EvidenceSdkAdapterTest,EvidenceEvaluationRunnerTest,EvidenceUnionPrototypeTest,RuntimeModelBudgetTest' test. 초기 builder/상태 값 비교/빈 그룹 schema 문제를 수정한 뒤 최종 통과했다. 반복 결과는 중복 집계하지 않았다. 양쪽 wire-requests 255,773바이트·compatibility 62,245바이트 일치. Spring/DB/소켓 없이 실행·외부 제공자 호출 0·별도 24턴 해시만 확인. 실제 네트워크/모델·React/브라우저·전체 회귀 미실행. 증거 target/evidence-sdk-adapter-20261127.
- **Decisions / assumptions verified:** 개발 8사례/73후보/20배치의 합성 SDK 교환·계약 검사 20, 비어 있지 않은 7사례 전체 범위/빈 1사례·UNKNOWN 73. 모의 신규 예약 $0.352910250/모의 누적 $1.536770750/합성 usage 추정 $0.00066400은 실제 예약·비용이 아니다. cached/reasoning은 부분집합이며 중복 가산하지 않는다. 실제 누적 예약 $1.1838605/실청구 UNKNOWN 불변·새 유료 예약 0.
- **Open issues / blockers:** 실제 live launcher/영속 원장·TCP/제공자 취소 완료·실제 API schema 수용/usage·의미 정확성은 미검증. 가격 snapshot/바이트 proxy는 실제 청구 상한 인증이 아니다. LIVE opt-in에도 LIVE_ADAPTER_REQUIRED. 사람 0/2·UNJUDGED·서비스 채택 보류·별도 24턴 미파싱/미실행·과거 오류 3/36·승인총 $3·원래 Phase7/실환경 종합 수용·이전 Java 앱 로드 미확인 유지.
- **Next single feature:** 고정 개발 평가용 기본 비활성 live 실행 경로와 영속 비용 예약 원장. 재실행/동시 실행 방지·신선한 가격/누적 예약 확인·실제 transport 취소와 결과 미상 처리를 준비한다. 실제 유료 평가/제품 연결은 이번 작업의 자동 후속으로 시작하지 않는다. 새 요청 전 다음 기능을 시작하지 않는다.
- **First files to inspect next session:** AGENTS.md; 이 문서; docs/AI_EVIDENCE_SDK_ADAPTER_2026-11-27.md; EvidenceSdkAdapter.java/테스트/manifest; 기존 실행기·모델 평가 launcher/누적 예약 자료; target/evidence-sdk-adapter-20261127/{compatibility,wire-requests,verification}.json. 별도 validation 질문은 읽지 않는다.

이번 테스트/문서 변경은 **Eclipse F5만 필요**하며 백엔드/IDE/실행 앱을 재시작하지 않았다.

## 2026-11-27 평가 실행기·고정 프로토콜·합성 리허설 기록

- **Current phase / status:** 2026-11-27 KST. **4단계 소규모 평가 실행기·고정 프로토콜·합성 리허설 완료**. 실제 모델 연결/의미 품질 수용/서비스 채택은 미완료다.
- **Completed in this session:** 테스트 전용 실행기에서 개발8사례/73후보를4개씩20배치로 분할하고 부모·배치 fingerprint·전 후보 범위를 보존했다. 호출 전 예약/무재시도/요청20초·실행120초/실패 후 중단/사용량·보류·실패·미시도 집계를 구현했다. 취소 무시와 snapshot 재조회 제한, 잘린·위조·누락 응답을 검사했다. 기본 LIVE 비활성/opt-in이어도 어댑터 미준비·호출0을 명시했다.
- **Files changed:** EvidenceEvaluationRunner.java/EvidenceEvaluationRunnerTest.java; src/test/resources/chat/evidence-evaluation-v1.json; docs/AI_EVIDENCE_EVALUATION_RUNNER_2026-11-27.md; 이 문서·AI_ROADMAP·AI_QUALITY_UPGRADE_PLAN. Eclipse 총7파일 선택 동기화/기존 문서3백업/선택파일 해시 일치·무관423파일 보존 확인 완료. 제품/resource9핀·CatalogRationale·기존22자료/설정을 보존했다.
- **Tests run and results:** 작업본/Eclipse 각각35 PASS(신규16+합집합16+예산3), 실패0/건너뜀0. 초기/후속 반복은 중복 집계하지 않았다. 양쪽 requests127,514바이트·SHA01023998c565a3a3f56a670ee9e1aa82bf4946f2ee4ed6497761bc7154d597a0/rehearsal56,317바이트·SHAb23d003665a82a198d29f4112a8a1cd0804b82f4280e6ea26c0dcd5cbf50c3c6 일치. Spring/DB 없이 실행·실제 provider/서비스DB 호출0·별도24턴 해시만 확인. 실제 모델/SDK·HTTP/React/브라우저/전체 회귀 미실행. 증거 target/evidence-evaluation-20261127.
- **Decisions / assumptions verified:** 합성20배치 계약 검사 완료·비어 있지 않은7사례 완전 범위/빈1사례·UNKNOWN73·실패/미시도0. 이는 기술 리허설이며 모델 정확도나 전부 보류한 실제 모델 관찰이 아니다. 모의 예약556,256단위/가상 관측4,000단위·가상 시계20ms는 USD 비용/성능 측정이 아니다. 실제 청구UNKNOWN/기존 누적 USD 예약 불변·새 유료 예약0. Codex 주석은 새 실행기의 입력/정답으로 쓰지 않았다.
- **Open issues / blockers:** 실제 어댑터·사용량 의미/가격/원장·취소 확인·실제 의미 품질은 미검증. LIVE는 opt-in에도 LIVE_ADAPTER_REQUIRED이며 미준비를 성공으로 표시하지 않는다. 사람0/2·UNJUDGED·서비스 채택 보류·별도24턴 미파싱/미실행·과거오류3/36·승인총$3/누적예약$1.1838605/실청구UNKNOWN·원래Phase7/실환경종합수용·이전Java앱로드 미확인 유지.
- **Next single feature:** 테스트 전용 실제 모델 검증 어댑터와 무과금 요청/응답 호환 검사. SDK/사용량·출력/시간 제한·취소·가격/누적 예약 연결을 확인하고 기본 비활성을 유지한다. 실제 유료 실행/서비스 연결은 자동 후속으로 시작하지 않는다. 새 요청 전 다음 기능을 시작하지 않는다.
- **First files to inspect next session:** AGENTS.md; 이 문서; docs/AI_EVIDENCE_EVALUATION_RUNNER_2026-11-27.md; EvidenceEvaluationRunner.java/EvidenceEvaluationRunnerTest.java/새manifest; EvidenceUnionPrototype.java; 기존 OpenAiClient/실제 모델 평가 SDK 호출과 예약 원장; target/evidence-evaluation-20261127/{requests,rehearsal,verification}.json. 별도 validation 질문은 읽지 않는다.

이번 테스트/문서 변경은 **Eclipse F5만 필요**하며 백엔드/IDE/실행 앱을 재시작하지 않았다.

## 2026-11-27 합집합/의미 판정 계약 prototype 기록

- **Current phase / status:** 2026-11-27 KST. **4단계 기존 후보 보존 합집합·의미 판정 계약의 오프라인 prototype 구현/재생 완료**. 실제 모델 의미 검증·서비스 채택은 미완료다.
- **Completed in this session:** 테스트 전용으로 기존12+확장12의 ID 합집합/최대24·기존 순서 보존·구조 조건 재검사와 원 요청/그룹별 근거 응답 계약을 구현했다. 요청·조건·snapshot·형식 fingerprint, 정확한 가시 인용·전 후보/그룹 범위·불확실/보류·최종 snapshot 재검사를 추가했다. 형식이 맞는 거짓 의미 선언도 인증되지 않음을 명시적으로 테스트했다.
- **Files changed:** EvidenceUnionPrototype.java/EvidenceUnionPrototypeTest.java; src/test/resources/chat/evidence-union-prototype-v1.json; docs/AI_EVIDENCE_UNION_PROTOTYPE_2026-11-27.md; 이 문서·AI_ROADMAP·AI_QUALITY_UPGRADE_PLAN. Eclipse 총7파일 선택 동기화/기존 문서3백업/선택파일 해시 일치·무관419파일 보존 확인 완료. 제품/resource9핀·CatalogRationale·기존30자료 해시/설정을 보존했다.
- **Tests run and results:** 작업본 단계별/Eclipse 각각32 PASS/1 opt-in SKIP(신규16+관련16 통과), 이번 실패0. 초기/집중 재검증은 중복 집계하지 않았다. 18계획×3=54행·역순 map 입력 결정성/양쪽 관찰527,383바이트 SHA1e227c72adf9fc5e18da17f294d9670203da0b3266130dcededb3326c01279f0와 summary902바이트 일치. 신규는 DB 없이, 관련 기존 구절 검사는 격리 H2에서 실행. 서비스DB·provider 호출0·별도24턴 해시만 확인. 실제 모델/HTTP/브라우저/React/전체 회귀 미실행. 증거 target/evidence-union-prototype-20261127.
- **Decisions / assumptions verified:** 세 대안 모두 기존116출현 보존/탈락0. 전체18질문 합집합 구절134/ANY176/ALL138, 의미15질문98/140/102. 사후 연결한 이전 Codex 지지 주석4/7/4를 보존하며 ANY에서 코코도 유지한다. 주석은 선택/검증 입력이 아니고 합성 응답은 UNKNOWN이므로 새 의미 성공이 아니다. applicationEligible=false/meaningCertified=false/CONTRACT_CHECKED_NOT_ENTAILED를 유지한다.
- **Open issues / blockers:** 실제 의미 판정 정확성·원 요청/그룹 추출 완전성·모델 prompt injection 내성·실제 비용/타임아웃·서비스 통합은 미검증. 사람0/2·UNJUDGED·서비스 채택 보류·별도24턴 미파싱/미실행·과거오류3/36·승인총$3/누적예약$1.1838605/실청구UNKNOWN·원래Phase7/실환경종합수용·이전Java앱로드 미확인 유지.
- **Next single feature:** 합집합/의미 판정 계약의 소규모 평가 실행기·평가 프로토콜 구현. 실제 모델 연결 전에 요청/응답·실패/비용/타임아웃/보류 집계를 고정하고 기본 비활성 opt-in 경로와 합성 리허설을 준비한다. 개발/별도24턴을 분리하고 Codex 주석을 독립 정답으로 쓰지 않는다. 제품 연결/새 유료 호출은 자동 후속으로 시작하지 않는다. 새 요청 전 다음 기능을 시작하지 않는다.
- **First files to inspect next session:** AGENTS.md; 이 문서; docs/AI_EVIDENCE_UNION_PROTOTYPE_2026-11-27.md; EvidenceUnionPrototype.java/EvidenceUnionPrototypeTest.java/새manifest; 기존 실제 모델 평가 실행기와 AI provider 계약; target/evidence-union-prototype-20261127/{observations,summary,verification}.json. 별도 validation 질문은 읽지 않는다.

이번 테스트/문서 변경은 **Eclipse F5만 필요**하며 백엔드/IDE/실행 앱을 재시작하지 않았다.

## 2026-11-27 Codex 잠정 의미 판정/비교 기록

- **Current phase / status:** 2026-11-27 KST. **4단계 고정177쌍 Codex 잠정 의미·근거 판정/전략 비교 완료**. 독립 사람 검토0/2·의미UNJUDGED·서비스 채택 보류를 유지한다.
- **Completed in this session:** 질문 전체와 가시 원문을 읽어177쌍을 직접 판정하고 전체 줄거리의 다른 뒷부분도 확인했다. 쌍/그룹별 인용·관계/부정·중심성·구조 사실·추출 문제/보류 이유를 별도 JSON에 저장했다. 비교기는 판정을 만들지 않고 인용·상태·범위·집계만 검증한다. 기존 A/B 양식·평가 정답·실패/자료를 보존했다.
- **Files changed:** docs/reviews/phrase-codex-provisional-v1.json; scripts/compare_phrase_semantic_review.py; scripts/test_phrase_semantic_review.py; docs/AI_PHRASE_SEMANTIC_REVIEW_2026-11-27.md; 이 문서·AI_ROADMAP·AI_QUALITY_UPGRADE_PLAN. Eclipse 선택 동기화7파일/기존 문서3백업/해시 일치·무관415파일 보존 확인 완료. 제품/resource pin9개와 CatalogRationale·로컬 설정·기존19자료 해시를 보존했다.
- **Tests run and results:** 작업본/Eclipse 각각27 PASS(신규13+기존14), 이번 실패0. 초기 신규13은 중복 집계하지 않았다. 양쪽 독립 생성6파일 바이트 일치, summary SHA3fd84beedc7430fe07c42dea8a8ebe11ef15ba69cccb5ddbe750e012e9c9c1c4. 서비스DB·제공자·외부검색 호출0, 별도24턴 해시만 확인. Maven/React/HTTP/브라우저/실제모델 검사는 미실행. 증거 target/phrase-semantic-review-20261127.
- **Decisions / assumptions verified:** 전체25잠정지지/141근거부족/11미확정. 필수 의미141쌍만 보면7지지/134근거부족이며 비교군36쌍을 섞지 않는다. 기존15질문 기준 지지4→구절3/ANY6/ALL3. ANY 조건밖42쌍 중3지지(월•E/마스크/프리솔로)·39근거부족, 세 대안 모두 기존6위 코코를 top12에서 잃었다. 진단용 단일 Codex 판단이며 precision/recall·사람 정답·의미 품질 합격이 아니다.
- **Open issues / blockers:** 사람0/2·UNJUDGED와 서비스 채택 보류. D02 전체 훈련 과정/D09 가족 범위/D12 주관적 효과/D17 도전 구체성은 독립 검토에서 이견 가능하다. 근거 부족은 작품 부적합 확정이 아니다. 별도24턴 미파싱/미실행·과거오류3/36·승인총$3/누적예약$1.1838605/실청구UNKNOWN·원래Phase7/실환경종합수용·이전Java앱로드 미확인 유지.
- **Next single feature:** 기존 후보를 보존하는 제한 합집합과 의미 검증 결과 계약의 오프라인 prototype. 범용 ID 중복 제거/상한/구조 조건과 질문 전체·그룹별 정확한 가시 인용·불확실/보류를 검증한다. 질문별 작품 허용 목록·이번 잠정 판정을 서비스 정답으로 내장하지 않는다. 제품 연결/새 유료 호출/별도24턴 사용은 시작하지 않는다. 새 요청 전 다음 기능을 시작하지 않는다.
- **First files to inspect next session:** AGENTS.md; 이 문서; docs/AI_PHRASE_SEMANTIC_REVIEW_2026-11-27.md; docs/reviews/phrase-codex-provisional-v1.json; scripts/compare_phrase_semantic_review.py; PhraseDiscoveryPrototype.java와 RecommendationCriteria/CatalogCandidate/CatalogRationale; target/phrase-semantic-review-20261127/result-v1/{summary,codex-review}.json. 별도 검증 질문은 읽지 않는다.

이번 Python/문서 변경은 **Eclipse F5만 필요**하며 백엔드/IDE/실행 앱을 재시작하지 않았다.

## 2026-11-27 후보별 검토 기준/자료 준비 기록

- **Current phase / status:** 2026-11-27 KST. **4단계 확장 후보의 의미·근거 검토 기준/빈 자료 준비 완료**. 의미 판정·서비스 채택은 미완료이며 제품 검색/프롬프트/DB 자료는 변경하지 않았다.
- **Completed in this session:** 고정18질문의 기존top12+세대안top12 합집합177쌍/134작품을 누락 없이 묶었다. 소재·배경/관계·부정/중심성/가시·전체근거/구조사실 기준, 정확한codepoint 가시창·원문해시, 빈 독립검토자A/B양식, 순위·검색신호를 분리한 provenance와읽기전용HTML을추가했다. 기존6제외사유·후보없는3질문·추출오류가능성을보존했다.
- **Files changed:** scripts/prepare_phrase_candidate_review.py; scripts/test_phrase_candidate_review.py; docs/AI_PHRASE_CANDIDATE_REVIEW_2026-11-27.md; 이 문서·AI_ROADMAP·AI_QUALITY_UPGRADE_PLAN. Eclipse 총6파일 선택 동기화/기존 문서3백업/해시 일치 확인 완료. 무관412파일·설정·제품/resource pin9개와 CatalogRationale·기존 평가/비교자료를 보존했다.
- **Tests run and results:** 작업본/Eclipse 각14 PASS. 초기 작업본 임시 폴더 권한 오류2개는 checkout target 임시 폴더로 해소했고, 추가 pin에 따른 검사 fixture 순서 의존1개를 수정한 후 통과했다. 양쪽 독립 생성7파일 바이트 일치, packet420,331바이트/SHA44239f8b83e489e9fd298a815e69882d8c1466e606377aa84956a97fb426b808. 서비스DB/제공자/외부검색 호출0·별도24턴 해시만 확인. Maven/React/HTTP/브라우저/모델 검사는 미실행. 증거 target/phrase-candidate-review-20261127.
- **Decisions / assumptions verified:** 177쌍=필수의미그룹있는141+기존비교용36. 기존SQL문자조건밖고유43쌍,prototype에없는기존후보54(비교용36+순위탈락18). 모두출력후진단모집단이며정답/recall분모가아니다. 가시근거와전체원문을분리하며문자통과/단어공존으로관계·중심성/서비스허가를결정하지않는다. 양식null/UNFILLED·applicationEligible=false/UNJUDGED유지.
- **Open issues / blockers:** 실제후보의미판정과정책선택은다음작업이다. 새양식가져오기/합의집계도이번범위밖. 사람0/2·별도24턴미파싱/미실행·과거오류3/36·승인총$3/누적예약$1.1838605/실청구UNKNOWN·원래Phase7/실환경종합수용·이전Java앱로드미확인유지. 검토자료생성은독립사람검토나품질개선합격이아니다.
- **Next single feature:** 고정177쌍의Codex잠정의미·근거판정작성과전략별비교. 직접가시인용/관계·부정/중심성/근거부족을기록하고독립사람판정과혼합하지않는다. 기존평가정답·실패·별도24턴은보존하고서비스연결·새유료호출은시작하지않는다. 새요청전다음기능시작하지않는다.
- **First files to inspect next session:** AGENTS.md; 이 문서; docs/AI_PHRASE_CANDIDATE_REVIEW_2026-11-27.md; scripts/prepare_phrase_candidate_review.py; target/phrase-candidate-review-20261127/review-v1/{packet,provenance,summary}.json・review.html; docs/AI_PHRASE_DISCOVERY_PROTOTYPE_2026-11-27.md. 별도검증질문은읽지않는다.

이번 Python/문서 변경은 **Eclipse F5만 필요**하며 백엔드/IDE/실행 앱을 재시작하지 않았다.

## 2026-11-27 구절 검색 prototype 비교 기록

- **Current phase / status:** 2026-11-27 KST. **4단계 범용 구절 검색 오프라인 prototype3종 구현·비교 완료**. 서비스 채택은 보류했고 제품 검색/프롬프트/DB 자료는 변경하지 않았다.4단계 전체는 진행 중이다.
- **Completed in this session:** src/test 전용으로 정규화구절/단어ANY/단어ALL과 공통IDF문자순위·구조조건 재검사를 구현했다. 기존18계획×3=54행/6제외사유를 보존하고 원래기준값을 재생했다. 유형/연도/시간/명시장르·제외/참조 범위·12상한·원문신호·입력역순결정성을 검증했다. 개별질문용동의어/작품목록은없고 확장후보는 applicationEligible=false/UNJUDGED다.
- **Files changed:** 신규 PhraseDiscoveryPrototype.java/PhraseDiscoveryPrototypeTest.java; src/test/resources/chat/phrase-discovery-prototype-v1.json; docs/AI_PHRASE_DISCOVERY_PROTOTYPE_2026-11-27.md; 이 문서·AI_ROADMAP·AI_QUALITY_UPGRADE_PLAN. 총7파일 Eclipse 선택동기화/기존문서3백업/해시확인, 무관408파일·설정·제품/resource pin9개·기존fixture/helper/평가자료 보존.
- **Tests run and results:** 작업본/Eclipse 각각61 PASS(신규9+기존52), 실패0. 작업본초기9확인은중복집계안함.54행입력역순일치/양쪽comparison.json437,838바이트·SHA858f4fb8664ae41730dc34e182d55ee32a7b4cef050a108e78aeb6008f0166ff 일치/구조조건위반0/원문추적확인. 기존72관찰도동일재생. 서비스DB·제공자호출0/별도24턴해시만확인. 모델/전체MySQL/HTTP·브라우저·대화/개인화수용미실행. 증거 target/phrase-discovery-prototype-20261127.
- **Decisions / assumptions verified:** 18개중TOPIC/SETTING없는D12/13/15는기준값만보존, 나머지15계획비교. 구절/ANY/ALL제안출현80/122/84,기존SQL문자조건밖0/42/4. ANY는빈D06/07/08에12/12/1제안을만들지만기존조건재적용시세정책모두출현80/빈6으로복귀한다. 공통순위때문에각각기존TOP12중18출현이바뀌며그의미적우열은미판정. 단어공존은관계/부정/중심소재증명이아니므로결과증가를품질합격으로계산하지않았다.
- **Open issues / blockers:** 서비스연결전의미·근거정책검토필요. 단순조사제거는명사도자를수있고ANY는넓음/ALL은이번빈결과미해소. 사람0/2·의미UNJUDGED·별도24턴미파싱/미실행·과거오류3/36·승인총$3/누적예약$1.1838605/실청구UNKNOWN 유지. 원래Phase7/실환경종합수용/이전Java앱로드미확인후속. 최종최단작동률좁힘·도구/개인화/대화/모델선정은이번prototype범위밖이다.
- **Next single feature:** 확장 후보의 의미·근거 검토 기준과 후보별 검토 자료 작성. 요청의 관계/부정/중심 소재·가시원문·검색단서·기존문자조건의허용범위를구분해서비스연결전정책을검토한다. Codex잠정검토를독립사람판정으로채우지않고기존평가정답/실패·별도24턴을보존한다. 새요청전시작하지않는다.
- **First files to inspect next session:** AGENTS.md; 이 문서; docs/AI_PHRASE_DISCOVERY_PROTOTYPE_2026-11-27.md; PhraseDiscoveryPrototype.java/PhraseDiscoveryPrototypeTest.java/새manifest; docs/AI_CANDIDATE_RANKING_AUDIT_2026-11-27.md; target/phrase-discovery-prototype-20261127/{comparison,summary,verification}.json; 기존RecommendationCriteria/RecommendationConstraint/CatalogRationale. 별도검증질문은읽지않는다.

이번 테스트/문서 변경은 **Eclipse F5만 필요**하며 백엔드/IDE/실행 앱을 재시작하지 않았다.

## 2026-11-27 후보·순위 첫 조사 기록

- **Current phase / status:** 2026-11-27 KST. **품질 고도화4단계 첫 조사·개발용 오프라인 비교 기준 수립 완료**. 제품 검색·순위 변경/모델 품질 검증은 하지 않았고4단계 전체는 진행 중이다.
- **Completed in this session:** 실제 조건→문자/검토단서 점수→12후보→도구/최종검증 경로를 조사했다. 현재468개/시간41 스냅샷과 기존D01–24 분류를 분리된 새 공개fixture로 고정하고 실제JPA H2에서native20·검색단서2×2/18계획72관찰을 재생했다. 나머지6개 확인/비추천/개인화/기존오류 사유를 보존했다. 합성 경계와MySQL문자열SELECT로방언차이를확인하고후속대안/수용기준을기록했다.
- **Files changed:** 신규 CandidateRankingAuditTest.java, src/test/resources/chat/candidate-ranking-audit-v1.json; docs/AI_CANDIDATE_RANKING_AUDIT_2026-11-27.md; 이 문서·AI_ROADMAP·AI_QUALITY_UPGRADE_PLAN. 총6파일 Eclipse 동기화/기존문서3백업/해시 확인, 무관405파일·설정·제품코드/검색resource pin9개 보존.
- **Tests run and results:** 양쪽 단계별52 PASS(신규7+관련45), 최종 진단카운터 추가 후 신규7개 양쪽 집중 재검증, 반복중복집계0. 첫 제한실행은Spring후대기해 해당검사worker만중단했고 정상권한실행통과/대기원인미확정.72관찰 전부순서반복일치/양쪽2종JSON정규화해시일치. MySQL합성스칼라1회SELECT/서비스행조회0·쓰기0·제공자호출0. 실제모델/HTTP/브라우저·전체MySQL재생미실행. 증거 target/candidate-ranking-audit-20261127.
- **Decisions / assumptions verified:** native20으로D17최초후보0→1(ID258),D16구조조건8→11이나주제포함0유지. 단서는D14의205를8→1위로변경/집합동일,다른17계획최초후보불변. 현재상태빈후보6/18·후보출현116은의미성공률이아니다. 구조조건만남긴진단집합은추천/모델입력에쓰지않았다.400codepoints가실제Java가시창이며H2합성창불일치는MySQL에서재현되지않음/현재468개영향0. 기존UTF16보조함수/문서차이는새보고서에정정기록하고옛자료는보존했다.
- **Open issues / blockers:** 주제·배경의긴문자조건/단서커버리지/후보12제한·점수의의미적합성은후속검토필요. 사람0/2·의미UNJUDGED·별도24턴미파싱/미실행·과거오류3/36·승인총$3/누적예약$1.1838605/실청구UNKNOWN 유지. 공개재생은개인화·대화/도구·소유권·모델선정검증이아니다. 원래Phase7/실환경종합수용과이전Java앱로드미확인은그대로다.
- **Next single feature:** 검색 단서와 필수 의미 조건을 분리한 범용 구절 검색의 오프라인 대안 비교 구현. 유형/연도/시간/명시장르·제외/참조를유지하고현행TOPIC/SETTING판정도기준값으로보존한다. 확장후보는진단용으로만표시하고서비스/모델입력에연결하지않는다. 새요청전다음기능시작하지않는다.
- **First files to inspect next session:** AGENTS.md; 이 문서; docs/AI_CANDIDATE_RANKING_AUDIT_2026-11-27.md; CandidateRankingAuditTest.java/새fixture; CatalogRetriever.java/RecommendationCriteria.java/RecommendationConstraint.java/CatalogCandidate.java; target/candidate-ranking-audit-20261127/{observations,summary,verification}.json. 별도24턴검증질문은읽지않는다.

이번 검사/문서 변경은 **Eclipse F5만 필요**하며 사용자 백엔드/IDE/실행 앱을 재시작하지 않았다.

## 2026-11-27 native 시간 서비스 적용 기록

- **Current phase / status:** 2026-11-27 KST. **품질 고도화3단계 제한28작품 배치의 기술 보강·서비스 적용 완료**. native 시간20개 실제반영/출처저장과 Eclipse 재실행0을 확인했다. 독립 의미평가/모델 품질 검증은 후속이다.
- **Completed in this session:** 새 서비스 runtime/search prepare·apply 도구를 추가했다. 원래 컴파일러/원문/검토/릴리스/검색81관계·평가정답은 보존하고 실제값·전체출처/시각·스키마/JSON숫자타입을 고정했다. 영화11개 전체/TV9개 대표회당 NULL을 출처와 원자적으로 채웠다. 검색event1/enabled1은 유지했으며 반영 후 검색회수 계획만 읽기전용 생성했다.
- **Files changed:** scripts/apply_metadata_runtime_release.py; 신규 Python검사2개; docs/AI_METADATA_RUNTIME_APPLICATION_2026-11-27.md; 이 문서·AI_ROADMAP·AI_QUALITY_UPGRADE_PLAN. 총7파일 Eclipse 동기화/기존 문서3백업/해시 확인, 무관401파일·로컬설정 보존.
- **Tests run and results:** 작업본40 PASS(오프라인35/소유MySQL5), Eclipse37 PASS(동일35/핵심소유MySQL2). 신규오프라인 첫7개 확인은 중복집계하지 않았다. 이번 실패0. 실제apply20/proof20/MATCH, Eclipse명시적replay0/시각포함전체상태바이트일치. 공개13필드468행의 대상20시간 외 값·기존21출처/원문1,048/검토1,537/매핑/검색/관련13스키마 보존. 양쪽 계획runtime13+사후검색13파일일치/임시스키마잔여0. Maven/React/HTTP/브라우저/모델 검사는 실행하지 않았다. 증거 target/metadata-runtime-application-20261127.
- **Decisions / assumptions verified:** 새 서비스계획SHA f3f8f1f9263e012d18e7074ec5884a30617aa569714df310c64050bf20c5fa76. 기존dry-run직접apply거부/새현재상태계획필수, 대상·해시변조/경쟁/롤백·빈DDL/ACK유실/사후검증실패·재실행0 검증. native테이블신규/시간21→41/미등록447→427, 작품/매핑468 유지. 새TMDB·LLM호출0, 원래runtime0a66/검토19ce재구성PASS. 이번에는 서비스반영 요청 범위로 실제DB쓰기를 수행했다.
- **Open issues / blockers:** 실제 모델 추천품질/독립의미평가·소재전체커버리지/실행앱HTTP·브라우저는 미검증. 사람0/2·의미UNJUDGED·별도24턴 미열람/미실행·과거오류3/36·승인총$3/누적예약$1.1838605/실청구UNKNOWN 유지. 원래Phase7/종합수용후속. 기존고정검색CLI는 이전시간기준이라 새서비스도구의search경로를 사용한다. 이전Java변경의실행앱로드여부는별개미확인이다.
- **Next single feature:** 품질 고도화4단계 첫 작업: 기존 검색 후보 확보·추천 순위 경로 조사와 범용 개선안/오프라인 비교 기준 수립. 고정 개발자료만 사용하고 별도검증질문·평가정답변경·새유료호출은 시작하지 않는다. 새 요청 전 다음 기능을 시작하지 않는다.
- **First files to inspect next session:** AGENTS.md; 이 문서; docs/AI_QUALITY_UPGRADE_PLAN_2026-11-25.md; docs/AI_METADATA_RUNTIME_APPLICATION_2026-11-27.md; docs/AI_QUALITY_BASELINE_2026-11-26.md; CatalogRetriever.java/CatalogRecommendations.java/ReviewedMetadataSearch.java와 해당 개발용검사; target/metadata-runtime-application-20261127/verification.json. 별도24턴검증질문은읽지않는다.

이번 Python/DB 변경은 **Eclipse F5만 필요**하며 백엔드/IDE/실행 앱을 재시작하지 않았다.

## 2026-11-27 검색 관리 호환 기록

- **Current phase / status:** 2026-11-27 KST. 품질 고도화 3단계 진행 중. **native 시간 출처와 검색 활성화/회수 관리의 호환 경로 구현·격리검증 완료**. 실제 서비스 반영은 하지 않았다.
- **Completed in this session:** 원래 컴파일러/스냅샷/릴리스/검색자료·v1이력 형식을 보존하는 별도 호환 도구를 추가했다. NULL 기준과 정확한20출처 상태에서 회수/활성화/재실행0, 시간 적용 후 새 계획 요구, 전체 출처·시각·스키마 고정, 롤백/ACK유실/변조·경쟁조건 차단을 검증했다. CLI는 읽기 전용 prepare이고 실행은 새 소유 임시DB로 제한했다.
- **Files changed:** scripts/metadata_search_runtime_compat.py; 신규 Python검사2개; docs/AI_METADATA_SEARCH_RUNTIME_COMPAT_2026-11-27.md; 이 문서·AI_ROADMAP·AI_QUALITY_UPGRADE_PLAN. 총7파일 Eclipse 선택 동기화/기존 문서3백업/해시 확인, 무관파일·로컬설정 보존.
- **Tests run and results:** 작업본33 PASS(오프라인28/소유MySQL5), Eclipse31 PASS(동일오프라인28/핵심소유MySQL3). 작업본 CHECK제거 추가 후 영향받은1개 재검증도 PASS, 반복은 중복 집계하지 않았다. 초기 오프라인1건의 공유 fixture변경을 깊은 복사로 수정했으며 제품 검증은 완화하지 않았다. 양쪽 계획11파일 일치/임시스키마 잔여0/서비스 상태 동일. Maven/React/HTTP/브라우저/모델 검사는 실행하지 않았다. 증거 target/metadata-search-runtime-compat-20261127.
- **Decisions / assumptions verified:** 원래 runtime0a66 및 검토19ce 계획 재구성 PASS. 새 읽기전용 검색계획SHA 029ce676fc7d086b10adc3b21663df0d3d3e4fa470f98f095513082e3507bea7. 실제 작품/매핑468·시간21/미등록447·원문1,048/검토1,537·검색event1/enabled1·기존출처/시각 보존, native테이블 부재. 서비스DB쓰기/새TMDB·LLM호출0. 정규화는 과거 기준 비교에만 쓰고 실제값/JSON숫자타입·모든 출처를 계획/SQL에서 고정한다.
- **Open issues / blockers:** 최초 제안의 서비스DB쓰기 API는 이번 읽기전용·격리 범위를 넘는다고 자동 승인 검토에서 거부됐다. 패치 미적용 후 소유 임시DB 실행만 허용하는 대안으로 완료했다. 서비스용 적용 경로/시간20 실제반영은 미완료다. 사람0/2·의미UNJUDGED·별도24턴 미열람/미실행·과거오류3/36·승인총$3/누적예약$1.1838605/실청구UNKNOWN 유지. 실제 모델품질·이전 Java의 실행앱 로드 여부 미검증.
- **Next single feature:** native 시간20개와 호환 검색 관리의 서비스DB 적용 경로 구현·검증 및 새 고정 계획에 따른 통제된 시간20개 반영. 현재 dry-run 계획은 서비스 적용 승인/영수증이 아니다. 새 요청 전 시작하지 않는다.
- **First files to inspect next session:** AGENTS.md; 이 문서; docs/AI_METADATA_SEARCH_RUNTIME_COMPAT_2026-11-27.md; docs/AI_METADATA_RUNTIME_DRY_RUN_2026-11-27.md; scripts/{metadata_search_runtime_compat,metadata_runtime_dry_run,metadata_search_activation}.py; target/metadata-search-runtime-compat-20261127/{live-plan,verification.json}. 별도 검증 질문 내용은 읽지 않는다.

이번 Python/문서 변경은 **Eclipse F5만 필요**하며 앱/백엔드/IDE를 재시작하지 않았다.

## 2026-11-27 NULL 시간 dry-run 기록

- **Current phase / status:** 2026-11-27 KST. 품질 고도화 3단계 진행 중. **메타데이터 NULL 시간 적용 도구의 dry-run 구현·격리 검증 완료**. 실제 서비스 DB 반영은 미실행이다.
- **Completed in this session:** 원문/검토 릴리스와 연결되는 별도 시간 출처 스키마·고정 계획·전체 잠금/NULL 채움·영수증/명시적 재실행을 구현했다. 실제 고정20개를 임시 DB에서 20반영→재실행0, 기존21출처/이력/시각 보존으로 검증했다. JSON 숫자 타입 변조를 canonical 해시로 차단한다. 적용 후 기존 검색 관리 CLI가 이전 시간 기준으로 차단되는 호환성 문제를 확인했다.
- **Files changed:** scripts/metadata_runtime_dry_run.py; 신규 Python검사2개; docs/sql/catalog_metadata_runtime_enrichments_v1.sql; AI_METADATA_RUNTIME_DRY_RUN_2026-11-27.md; 이 문서·AI_ROADMAP·AI_QUALITY_UPGRADE_PLAN. 총8파일 Eclipse 동기화/기존 문서3백업/해시 일치. 설정은 보존했다.
- **Tests run and results:** 작업본 단계별99 PASS(오프라인88/실제읽기1/소유MySQL10), 마지막 해시 보강 후 영향받은11오프라인·2MySQL 집중 재검증. Eclipse94 PASS(오프라인88/실제읽기1/핵심소유MySQL5). 반복은 중복 집계하지 않았다. 초기9 setup 스키마 차이와 JSON 동일값 갱신 fixture실패2회는 실제 스키마/저장 타입을 확인하는 자료로 수정 후 해소했다. 양쪽 계획11파일 일치/임시 스키마 잔여0/서비스DB 보존. Maven/React/브라우저/모델 검사는 반복하지 않았다.
- **Decisions / assumptions verified:** CLI는 읽기 전용 plan만, 쓰기는 새 UUID 소유 어댑터만 허용한다. 공개8열/매핑/원문1,048/검토1,537/검색이력/기존시간21 전체 출처·시각과 관련13테이블 스키마를 고정한다. 코드/입력/SQL 변조·경쟁조건·부분반영·잠금충돌·롤백/ACK유실·삭제CASCADE를 검증했다. 계획SHA 0a66f65827409876a30be22acaa9852f16612daf40c5f44f3fad6fa10605ebce. 서비스 작품/매핑468·시간21/미등록447·새출처테이블 부재 유지, DB쓰기/새TMDB·LLM호출0.
- **Open issues / blockers:** 임시DB 시간20 반영 후 기존 metadata_search_activation.current()가 이전 고정 시간 스냅샷 때문에 차단된다. 실제 반영 전 검색 활성화/회수 관리 경로의 native 출처 호환성 보강이 필요하다. 실제 반영/추천 품질/브라우저/모델·외부 시간 사실 대조는 미검증. 기존 사람0/2·의미UNJUDGED·별도24턴 미실행·오류3/36·승인총$3/누적예약$1.1838605/실청구UNKNOWN 유지.
- **Next single feature:** native 시간 출처가 있는 상태에서도 검증을 유지하는 검색 활성화/회수 관리 호환 경로 구현과 격리검증. 원래 스냅샷/평가 정답/컴파일러 코드 해시를 임의 변경하지 않는다. 서비스 DB 실제 시간 적용은 이후 별도 작업이다.
- **First files to inspect next session:** AGENTS.md; 이 문서; docs/AI_METADATA_RUNTIME_DRY_RUN_2026-11-27.md; scripts/{metadata_runtime_dry_run,metadata_search_activation,apply_metadata_review_release,apply_metadata_drafts}.py; target/metadata-runtime-dry-run-20261127/{validated-plan,verification.json}. 별도 검증 질문은 읽지 않는다.

이번 Python/SQL문서는 **Eclipse F5만 필요**하며 백엔드/IDE와 실행 앱은 재시작하지 않았다. 이전 Java 변경의 앱 로드 여부는 별개다.

## 2026-11-27 시간 후보 검증 기록

- **Current phase / status:** 2026-11-27 KST. 품질 고도화 3단계 진행 중. **시간 후보 20개의 출처·현재 NULL 검증과 적용 경로 검토 완료**. 실제 시간 반영은 하지 않았다.
- **Completed in this session:** 원문에서 영화 11개·TV 대표 회당 9개를 재계산하고 현재 서비스 DB의 유형·매핑·NULL/기존 출처 충돌 0을 확인했다. 기존 값 3개/빈 TV 5개를 분리했다. 과거 검색 세션과 원문·검토·검색·공개 8열 상태 및 시간 출처 21개의 전체 근거/시각 일치를 별도 확인했다. 기존 runtime 적용 형식과의 비호환 및 다음 경로 요건을 기록했다.
- **Files changed:** scripts/review_metadata_runtimes.py, scripts/test_metadata_runtime_review.py, docs/AI_METADATA_RUNTIME_REVIEW_2026-11-27.md, 이 문서, AI_ROADMAP.md, AI_QUALITY_UPGRADE_PLAN_2026-11-25.md. Eclipse 총 6개 선택 동기화/기존 문서 3개 백업/최종 해시 확인.
- **Tests run and results:** 양쪽 각 78 PASS(신규 오프라인 12+실제 MySQL 읽기 전용 1+기존 시간 관련 65). 양쪽 실제 검토 산출물 3개 바이트 일치. 최초 샌드박스 로컬 MySQL 접근 실패 후 허용된 실행에서 통과. 서비스 DB 쓰기·새 TMDB/LLM 호출 0. Java/React 변경이 없어 Maven/프런트/브라우저/모델 검사는 반복하지 않았다. 증거 target/metadata-runtime-review-20261127.
- **Decisions / assumptions verified:** 기술적인 출처·정책·현재 상태 검증이며 외부 사실/사람 독립 검토가 아니다. TV 값은 대표 회당 값이다. 기존 468작품/468매핑/21시간/원문1,048/검토1,537/검색 enable1/비활성 후보를 보존했다. packet SHA b32c4db575fbd1af66d64f2bfbe7503562ae9f7faefb4e0eff76b95b6d9597b9. 산출물은 apply 입력이 아니다.
- **Open issues / blockers:** 실제 시간은 여전히 21개 등록/447개 미등록이다. 이번 20개의 실제 반영·쓰기 롤백/경쟁조건·실제 추천 품질은 미검증. 새 출처 저장 구조는 미결정. 이전 Java 검색 변경의 실행 중 앱 로드 여부도 미확인. 기존 사람0/2·의미UNJUDGED·별도24턴 미실행·오류3/36·승인총$3/누적예약$1.1838605/실청구UNKNOWN 유지.
- **Next single feature:** 메타데이터 원문·검토 출처를 보존하는 NULL 시간 적용 도구의 dry-run 구현과 소유 임시 MySQL 검증. 실제 서비스 DB 적용은 그다음 별도 작업이다. 새 요청 전 시작하지 않는다.
- **First files to inspect next session:** AGENTS.md; 이 문서; docs/AI_METADATA_RUNTIME_REVIEW_2026-11-27.md; scripts/{review_metadata_runtimes,apply_runtime_enrichment,apply_metadata_review_release}.py; target/metadata-runtime-review-20261127/live. 별도 검증 질문 내용은 읽지 않는다.

이번 Python/문서는 **Eclipse F5만 필요**하며 앱을 재시작하지 않았다. 이전 Java 변경의 적용을 위한 백엔드 재실행 필요 여부는 별개다.

## 2026-11-26 검색 연결 완료 기록

- **Current phase / status:** 2026-11-26 KST. 품질 고도화3단계 진행 중. **검토 키워드26·별칭55의 추천 후보 검색 연결과 별도 DB 이용 활성화 완료**. 시간20개 반영·실제 모델 품질 비교는 미완료다.
- **Completed in this session:** SHA고정 검색자료/조회·후보확장/순위·바이트단위 작품변경 감지·활성화/회수 CLI를 추가했다. 원제 제외는 신뢰된ID로 고정해 도구/최종검증까지 유지한다. 실제 검색이력 enable1행 저장→Eclipse 동일계획 재실행0,전체 상태/타임스탬프 일치와 독립 읽기 검사 PASS.
- **Files changed:** CatalogRetriever/CatalogRecommendations;신규 ReviewedMetadataSearch,ReviewedMetadataSearchTest,ReviewedMetadataMysqlTest,검색resource,metadata_search_activation 및Python검사2개,스키마,AI_METADATA_SEARCH 보고서;기존 AI_PROGRESS/AI_ROADMAP/AI_QUALITY_UPGRADE_PLAN. 코드/자료/스키마10+문서4선택동기화,원본5백업/해시,계획5파일일치. 증거 target/metadata-search-20261126.
- **Tests run and results:** 양쪽 Java70(H2관련69+실제MySQL검색1)/Python오프라인5/소유MySQL3 PASS. 활성/회수·재실행0·원문/시간/근거 보존·손상/누락폴백·변경ID·하드필터·원제제외/도구·롤백/유실/변경거부 검증. 실제 원문1,048/검토1,537/Content468/매핑468/기존시간21/전체 공개정보·기존 시간출처 해시 보존. 소유 임시스키마 삭제/부재 확인. 새TMDB/LLM호출0,브라우저/실행중앱HTTP/실제모델 검증은 하지 않았다.
- **Decisions / assumptions verified:** 81관계는28작품의키워드26/공식·원제55(고유키49),시간0. 검색단서일 뿐 모델근거/필수TOPIC/시간조건을 대체하지 않는다. 원문 approved0/active0·UNKNOWN/UNJUDGED와 기존 후보active0 유지. 새검색이력만enabled1이며CODEX선언은인증된운영자/독립의미검토가아니다. 계획SHA eb977a694c3d345ebac49c7d2c3d4f09eaaad868b6746fc00e445d88a5df625c;검색SHA 438b0d950237932c6054677373c3346c31d92bd623f8790cc90d91a18bdfc889.
- **Open issues / blockers:** 실행중앱은 재시작하지 않아 새코드로드/실제브라우저/모델응답 미확인. 제한된28작품이며 전체주제 커버리지/품질개선을 측정하지 않았다. DDL은데이터트랜잭션밖,좁은백업/자동수리·재시도없음,회수는현재상태의새계획필요. 기존 사람0/2·의미UNJUDGED·별도검증24턴미실행·과거오류3/36·승인총$3/누적예약$1.1838605/실청구UNKNOWN 유지.
- **Next single feature:** 시간제안20개의 별도검증과 기존 NULL 시간보강 경로 검토. 현재검색연결에 시간20반영/작품추가/평가정답수정은 하지 않았다. 새요청전시작하지않는다.
- **First files to inspect next session:** AGENTS.md;docs/AI_METADATA_SEARCH_2026-11-26.md;docs/AI_METADATA_REVIEWED_CANDIDATE_2026-11-26.md;scripts/{metadata_search_activation,apply_runtime_enrichment}.py;검토후보의RUNTIME20자료;target/metadata-search-20261126/{live-verification,verification}.json. 별도검증질문내용은읽지않는다.

**Eclipse F5 후 백엔드 중지·재실행 필요**. IDE 자체 재시작은 필요 없다. 앱을 재시작하지 않았다. DB 검색이용은 활성화했으며 새코드가 실행중프로세스에 반영됐는지는 미확인이다. 상세 보고서에 회수 명령과 제한을 기록했다.

## 2026-11-26 커밋·푸시 준비 검증

- **Current phase / status:** 기존 작업의 Git 정리. 새 기능 단계는 시작하지 않았다.
- **Completed in this session:** 양쪽 origin 최신 이력 확인(각 HEAD와 원격 차이 0), 변경 파일 비밀값 패턴 검사(발견 0), 소스/테스트/문서 스테이징. 생성 PDF 2개는 제외했다. 삭제 작품의 현재 상세 카드까지 불변이라고 비교하던 기존 회귀 검사 1개를 수정해, 저장 메시지 ID/역할/본문/시각과 나머지 카드 전체를 보존하며 삭제 카드만 제외하는지 검증한다. 제품 코드는 수정하지 않았다.
- **Files changed:** PersonalizedRationaleAcceptanceTest.java, 이 기록. 기존 미커밋 작업은 함께 커밋 대상으로 정리했다.
- **Tests run and results:** 소스 `.\mvnw.cmd -q test`: 628개 중 553 PASS/75 조건부 SKIP, 실패·오류 0. 첫 실행의 카드 비교 실패 1개는 위 테스트 수정 후 전체 재실행으로 해소했다. `python -m unittest discover -s scripts -p 'test_*.py'`: 287개 중 228 PASS/59 opt-in SKIP. React 전체 71 PASS, `npm.cmd run build` PASS. 최초 샌드박스 로컬통신/캐시 권한 오류는 허용된 실행 및 저장소 내 Jest 캐시로 재검증했다. 로그: target/pre-push-java-final.log, target/pre-push-python.log, 프런트 node_modules/.cache/pre-push-{tests,build}.log.
- **Decisions / assumptions verified:** 유료 API/실제 DB 쓰기 검사는 활성화하지 않았다. Eclipse 기존 관련 215개 파일 해시 일치, Content.java 차이는 기존 주석 1줄뿐이라 보존, application.properties의 AI 설정 9개 일치 확인 후 로컬 설정은 보존했다.
- **Open issues / blockers:** Eclipse에 누락된 test_catalog_mysql.py/test_catalog_pool.py만 추가하고 수정 JUnit 1개는 target/commit-sync-20261126-234248 아래 원본 백업 후 동기화했다. 3파일 해시 일치. Eclipse 관련 Java 13 PASS/1 opt-in SKIP, 카탈로그 Python 19 PASS. 전체 Eclipse 회귀는 실행하지 않았고 앱도 재시작하지 않았다. 기존 문서/테스트의 EOF 공백 3곳과 Markdown 줄바꿈용 공백은 기능 변경 없이 보존했다.
- **Next single feature:** 기존과 동일: 시간제안 20개의 별도 검증과 기존 NULL 시간보강 경로 검토. 새 요청 전 시작하지 않는다.
- **First files to inspect next session:** AGENTS.md와 이 문서의 기존 최신 기능 기록, docs/AI_METADATA_SEARCH_2026-11-26.md.
