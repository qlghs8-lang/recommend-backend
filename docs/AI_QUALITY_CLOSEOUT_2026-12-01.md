# 품질 보류 작업 일괄 처리 — 2026-12-01

사용자의 “지금 전부 진행 가능한 것들” 요청으로, 종전 세션당 한 기능 제한을 이번 묶음에 한해 해제했다. 이전 평가·실패·예약·미판정은 보존하고, 최신 상태는 이 문서와 AI_PROGRESS의 첫 항목을 따른다.

## 이번 구현과 확인

| 항목 | 처리 결과 | 확인 범위 |
|---|---|---|
| 웹 응답 계약·진단 | 정확히 1회 완료 검색과 1개 메시지, 선택적 과금 검색 수 검증. 제한된 미실행 페이지 동작은 근거로 사용하지 않고 제외. 잘못된 미사용 검색 결과는 제외하되 표시 인용은 완료 검색 출처와 연결 | 모의 SDK·잘못된 인용·상태·한도 회귀 |
| OTT 링크 | 한국/작품/매체/연도 검사와 정규화 유지. 알 수 없는 쿼리는 원 쿼리를 전송하지 않고 공식 페이지의 제목을 별도로 대조한 경우에만 정규 URL 채택 | 로컬 HTTP에서 리다이렉트·지연·제목 불일치·본문 상한 검사. 실제 TV는 여전히 미채택 |
| 흥행·화제성 | 확정된 카탈로그 한 작품에 KOBIS/KOFIC/Netflix 자료, KR·집계기간·지표·인용 URL을 구조화해 검사 | 관객수/매출/플랫폼 순위/화제성을 구분. 최근 31일 안의 명시적 기간 필수. 실제 새 모델 요약 미검증 |
| 관람평 키워드 | 왓챠피디아/나무위키 중 목적별 승인 출처, 작품 동일성·연도·JSON·최대 3개 키워드/짧은 설명 검사 | 일부 공개자료의 AI 요약으로 표시. 전체 관객 합의·사실로 단정하지 않음. 실제 새 모델 요약 미검증 |
| 카탈로그 부족 시 탐색 | 일반 추천의 현재 질문에 명시된 소재·배경만 TMDB 제목 검색에 사용. 최대 2개 검색 결과를 상세 재조회하고 기존 필수조건 검사 | 별도 외부 제목 검색 힌트. 내부 Content ID 생성·DB 등록·개인 반응 읽기·LLM 추가 호출 없음 |
| 실제 TMDB 탐색 | 고정 공개 검색어 ‘요리’로 흑백요리사: 요리 계급 전쟁 / 페르마의 요리 상세 대조 | 최대 3회 TMDB GET, OpenAI0/DB0. 검색어를 제품에 하드코딩하지 않음. 제목 검색이므로 일반 소재 의미검색의 완전한 재현율은 보장하지 않음 |
| 프런트·기록 | 승인된 연구 출처 클릭, KOBIS의 고정 movieCd 쿼리만 예외 허용, 저장/재조회·카드·소유권 보존 | React37 PASS, 실제 SDK+가짜 HTTP+독립 H2/JWT/OSIV 18시나리오 PASS·가짜웹14회 |
| 활성화 | 사용자 환경 웹=true, 승인 도메인6개. 앱 기본값 false 유지. 전용 실행 스크립트 추가 | 제한된 출처/연구 모드이며 품질 인증 아님. 키·모델 변경0, 실행 JVM 재시작0 |

TMDB는 기본 메타데이터, 웹은 요청한 한국 OTT·흥행·관람평 보조자료라는 역할을 유지한다. 공개 작품 정보만 외부에 전달하며 개인 질문/대화·반응 목록은 웹 검색 요청에 포함하지 않는다. 실패·근거 부족 시 원 카탈로그 답변과 구체적인 미확인 사유로 복귀한다. 두 연구 목적을 동시에 요청하면 한 목적을 선택하도록 안내하며, 턴당 웹 검색1회·TMDB 원격 요청3회·기존 출력/마감시간 한도를 공유한다.

흥행/관람평은 출처·형식·동일성 검사 후의 **AI 요약**이다. 원문으로 문장별 의미를 독립 판정한 시스템은 아니며, 요약이 실제 원문에 함의되는지까지 인증한 것은 아니다. Netflix 자료는 그 플랫폼의 한국 순위이며 전체 OTT 순위가 아니다. 나무위키는 편집형 보조자료이고 공식 시청 제공 근거가 아니다.

## 실제 유료 확인 — 추가 호출 종료

고정 공개 DB ID33/36으로 두 wave, 총4요청을 실행했다. 두 wave 모두 영화는 채택, TV는 QUERY_NOT_ALLOWED/UNKNOWN_KEY로 보류되어 **STOPPED_REVIEW_REQUIRED**다. 공식 페이지 추가 대조를 도입한 두 번째 확인도 TV 후보를 채택하지 못했다. 정확한 거부 쿼리는 저장하지 않아 원인을 특정하지 않는다. Netflix에서 관찰한 다른 공개 추적 쿼리를 이 실패의 원인으로 단정하거나 전면 허용하지 않았다.

새4요청의 응답 보고 과금 검색 수는 각각1이다. 입력36680/출력1803토큰, 보수적 환산 합계 **$0.065661475**, 새 내부 예약 **$0.40**, 실제 청구 **UNKNOWN**이다. 기존 웹 예약$0.30과 합쳐 예약$0.70이며 실제 지출 합계가 아니다. 사용자 전체 한도$5/누적 약$0.9는 최근 사용자 보고값으로 남긴다. 과거 평가 장부 승인$3/예약$2.165221650/사람0/2/의미UNJUDGED는 별도다. 더 이상의 자동 유료 재시도는 하지 않았다.

wave 결과는 당시 OTT 코드의 관측이다. 그 뒤 추가한 연구/탐색 코드는 오프라인 회귀와 TMDB 별도 읽기로 확인했으며, 예전 wave의 소스 핀을 새 코드로 다시 맞추거나 실제 모델 검증으로 재해석하지 않았다. 모든 wave 계획·잠금·결과·로그를 보존했다.

## 검사와 보존

- 제품 관련 Java: **331실행, 325 PASS / 6 조건부 SKIP**, 실패0. `-Dtest=AiConfigTest,OpenAiClientTest,Chat*Test,Catalog*Test,Recommendation*Test,Tmdb*Test,Web*Test,Ott*Test,KoreanOttSourcesTest,OfficialTitlePageVerifierTest,ResearchSourcesTest,ExternalDiscovery*Test,TurnBudgetTest`.
- 별도 광범위 chat 실행: 846실행 / 795 PASS / 42 SKIP / **9 실패·오류**. 과거 고정 제품 해시를 요구하는 Evidence 평가 코드의 PRODUCT_DRIFT/고정해시 차이이며, 해당 검증·기준을 완화하지 않았다. 따라서 전체 테스트 통과로 보고하지 않는다.
- Python 새 실행기7 + 이전 OTT17 = **24 PASS**. PowerShell 구문 검사, 프런트3suite37검사·production build PASS. 초기 Jest 임시 캐시 권한 실패는 프로젝트 내 캐시로 재실행해 해소했다. 초기 제한 내 Java 로컬 소켓 실패는 제한 밖 로컬 모의 검사로 확인했다. Pillow 미설치로 도식 생성 첫 시도는 실패했고 .NET 렌더링으로 완성·시각 검토했다.
- 고정 입력85 / 과거 유료19 / 이전 실행14 해시 일치. held-out은 해시만 확인하며 질문을 읽거나 새 평가에 사용하지 않았다. 새로운 wave 산출물도 별도 고정했다. 서비스 DB 쓰기0, 과거 평가 실제 호출0.
- 증거: `target/quality-closeout-20261201/`의 `product-test-summary.json`, `product-regression.log`, `backend-final-tests.log`, `python-*.log`, `frontend-final.log`, `frontend-build.log`, `wave-*/`, `tmdb-discovery/report.json`, `public-settings-receipt.json`, 보존/동기화 검증 자료. Eclipse도 동일331=325 PASS/6 SKIP·HTTP18/가짜웹14·Python24 PASS. 40파일 선택 동기화/기존22백업/40쌍 해시 일치/무관 Java269 보존, 고정 입력85 일치. 초기 백업은 그대로 두고 마감 때 수정한 문서2개의 중간 사본도 별도 보존했다. 서버 자동 재시작0.

## 실제 실행 반영

Eclipse 실행본에 해당 소스/테스트/스크립트/문서만 선택 동기화하고 원본을 실행본 `target/quality-closeout-sync-20261201/before`에 백업한다. 무관한 변경·로컬 설정·키·launch 파일과 과거 유료 결과는 복사하지 않는다. 사용자 앱은 강제로 종료/재시작하지 않았다.

Eclipse에서 F5 후 백엔드를 중지·재실행해야 새 Java가 반영된다. 이미 열린 Eclipse의 환경에는 새 사용자 설정이 없을 수 있다. 새 부모 환경에서 실행하거나, 기존 백엔드를 중지한 뒤 개인 PowerShell에서 다음을 실행하면 지정된 사용자 환경만 비공개로 가져와 실행한다. Eclipse 자체 재시작은 필수 아님.

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File C:\Users\jaehyeon\eclipse-workspace\recommend\scripts\start_backend_with_user_env.ps1
```

2026-12-01 기동 오류 보완: 위 실행기의 최초 버전에서 JWT_SECRET 전달이 빠져 Spring이 JwtUtil을 만들지 못했다. 수정 버전은 프로세스/사용자 환경에 JWT가 없으면 Eclipse 실행 설정 중 project=recommend / main=com.example.recommend.RecommendApplication이 일치하는 기존 JWT만 비공개로 가져온다. 다른 main·테스트·상이한 복수 키는 자동 선택하지 않는다. 키 생성·교체나 launch 파일 변경은 없으며, 32 UTF-8 바이트 미만/누락은 Maven 전 사유를 안내한다. 두 PowerShell 호스트의 모의 실행8검사와 기존 키를 사용한 임시 포트/스키마 변경 없는 실제 STARTED를 확인했다. 확인용 서버는 정리했다.

실행 전에 `-CheckOnly`를 붙이면 키 값 없이 설정 유무만 확인한다. 실제 앱 기동은 서비스 DB/포트의 사용자 로컬 설정을 이용하며 이번에는 실행하지 않았다. 동일한 8080 서버를 동시에 두 개 실행하지 않는다.

## 보류·계획 항목의 구분

| 항목 | 이번 처리 / 남은 조건 |
|---|---|
| 웹 연결·안전 진단·흥행/리뷰·외부 TMDB 탐색 | 제품 연결·회귀·실행 설정 완료. 실제 TV 채택과 연구 요약 의미 품질은 미완료로 공개 |
| 이전 평가 독립 판정/실제 청구 | 사람 A/B 판정과 제공자 최종 청구 자료가 없어 대체하지 않음. Codex 결과를 독립 사람 판정으로 바꾸지 않음 |
| 고정 관측형 평가 재실행 | 제품 해시가 바뀌어 기존 계획은 자동 차단. 이번에 정한 추가4요청을 소진했으므로 자동 유료 확장 없음 |
| 간헐 503 근본 원인 | 안전 진단과 오류 복귀 회귀 확인. 실제 재발의 비밀 없는 제공자 사건 자료 없이는 원인 확정 불가 |
| 카탈로그 대량 추가·전체 시간/메타데이터 | 이번에는 읽기 전용 탐색으로 보충. 검토되지 않은 대량 DB 반영을 완료로 바꾸지 않음 |
| 품질계획5/6/7·종합 수용8 | 기존 조건 관리·개인화·후속 이유·카드/출처 회귀는 확인. 새 품질계획의 모든 자연어·다양성·간결함/스포일러·실사용자 수용은 아직 달성하지 않음. 이번 구현을 이 단계 전체 완료로 표기하지 않음 |
| SSE/취소·벡터 검색 | 기존 로드맵의 별도 확장 계획. 이번 TMDB/선택형 웹 기능에 구현됐다고 표시하지 않음 |

정확도·추천 만족도 개선율은 아직 측정하지 않았다. 기대효과는 카탈로그 밖 탐색 기회 증가, 출처 부족을 이유로 한 과도한 답변 중단 감소, 최신 정보와 메타데이터 혼동 감소다. 검색 인용이 부족하면 의도적으로 안내만 남을 수 있다.

## 공개 참고와 구조

[TMDB multi search](https://developer.themoviedb.org/reference/search-multi)는 영화/TV/인물 검색이므로 서버에서 인물을 제외한다. [KOBIS 일별](https://www.kobis.or.kr/kobis/business/stat/boxs/findDailyBoxOfficeList.do)·[KOFIC 박스오피스](https://www.kofic.or.kr/kofic/business/infm/introBoxOffice.do), [Netflix 한국 TV Top10](https://www.netflix.com/tudum/top10/south-korea/tv), [왓챠피디아 공개 작품 사례](https://pedia.watcha.com/ko/contents/mdEwAR2)를 확인했다. [OpenAI 응답 API](https://developers.openai.com/api/reference/java/resources/responses/methods/create)의 보고 과금 검색 수와 실제 청구 확정을 구분했다. 공개 페이지 확인과 제품의 실제 AI 요약 수용 검증은 별개다.

![구현 아키텍처와 검증 한계](C:/Users/jaehyeon/recommend-backend/docs/architecture/recommend-quality-closeout-20261201.png)
