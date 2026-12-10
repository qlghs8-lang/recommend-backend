# 확정 작품의 한국 OTT 출처 검색 연결

2026-11-30 KST. 품질 고도화4단계의 선택형 웹 연결을 **한국 OTT 확인용 출처 후보** 범위로 구현했다. 사용자가 Eclipse/백엔드 재실행 완료를 알렸으며, 이번 코드를 반영하기 위한 재실행과는 구분한다. **제품 웹 검색 기본 비활성 유지, 이번 실제 OpenAI/TMDB/유료 웹 호출0, 서비스 DB 접근/쓰기0**이다. 아래 DB/HTTP 검사는 합성 계정과 독립 H2/localhost 모의 제공자만 사용한다.

## 동작과 정확성 경계

1. 기존 인증·방 소유권·분류·제목/명시ID/서버 후속 참조로 **실제 Content 한 작품**을 확정한다. 미등록/모호한 작품은 검색하지 않는다. 활성화된 승인 도메인이 있는 경우에만 분류 프롬프트에 좁은 OTT DETAIL 예외를 더한다. 새 route/schema는 만들지 않았고 비활성 시 기존 분류 지침을 유지한다.
2. 서버가 원래 질문에서 OTT/어디서 볼 수 있는지 등의 요구를 검사한다. 제목 자체의 해당 단어는 제외한다. 단순 줄거리/감독/장르·일반 추천·개인 반응 목록에는 웹 검색을 추가하지 않는다. 나무위키를 언급했다는 이유만으로 기본 메타데이터를 웹에서 찾지 않는다. 자연어 표현의 모든 의도 정확성은 미입증이다.
3. 웹으로 전송하는 자료는 **확정 작품의 공개 제목·영화/TV·공개일**과 서버의 고정 조사 목적뿐이다. 원래 사용자 질문/기록/계정/취향/내부 ID는 보내지 않는다. TMDB 기본정보와 웹 목적 OTT_KR를 분리하며 OTT만 묻는 경우 불필요한 TMDB credits 조회도 생략한다.
4. 운영자 승인 목록과 좁은 지원 도메인의 교집합으로 검색한다. 초기 공식 출처는 넷플릭스의 `/kr/title/{id}`, Apple TV의 `/kr/movie/.../umc.cmc...` 또는 `/kr/tv-show/.../umc.cmc...`다. **사용자의 추가 지시로 `namu.wiki`의 작품 문서도 승인**했다. 출처는 SDK 검색 sources와 인용 URL에 함께 있어야 하며, 서버가 HTTPS/호스트/국가·작품 경로/제목을 다시 검사한다. 홈/도움말/검색/타국/리다이렉트 쿼리/다른 제목/후속편/명시된 다른 연도는 제외한다.
5. **제공자 자유 문장은 전혀 표시하지 않는다.** 승인된 인용 제목이 카탈로그 제목과 맞는 최대3링크만 서버가 정해진 문장으로 표시한다. 공식 KR 작품 페이지 후보와 나무위키의 ‘편집형 보조자료·공식 제공 근거 아님’을 구분하고 검색 시각 KST를 표시한다. 인용 제목에 연도가 없으면 미확인이라고 표시한다. 검색 실패는 서비스 미제공/작품 부재라는 뜻이 아니다.
6. 검색·인용 메타데이터는 실제 페이지 원문/권한/지역별 재생 여부의 독립 확인이 아니다. **현재 한국 시청 가능 여부, 구독·대여·구매 형태와 가격은 미확인**으로 남긴다. 동일 제목의 다른 판본/매체, 번역명/별칭, 실제 검색 커버리지도 제약이다. 특히 나무위키는 현재 제공의 확정 근거가 아니다. 이 단계를 ‘한국 OTT 제공 현황 검증 완료’로 부르지 않는다.
7. 외부 HTTP는 DB 트랜잭션 밖에서 실행한다. 모든 외부 작업 뒤 원래 DB 상세 전체를 다시 생성하고, 앞서 보강한 TMDB의 모든 매핑도 다시 검사한다. 변경·삭제/매핑 변화는 답변 전체의 저장을 차단한다. 일반 검색 실패는 기존 답변+미확인 안내로 복귀한다. 전체 턴 만료/DB 오류까지 항상 fallback 저장에 성공한다고 보증하지 않는다.

## 한도·화면·기록

- 기존 턴의 시간/출력 토큰을 공유하며 `max_tool_calls=1`, 낮은 문맥, 재시도0을 유지한다. DB 최종 확인용5초를 남기고 부족하면 검색하지 않는다. 복합 요청에서도 웹 검색은 **첫 적격 작품1개/턴**으로 제한하고 나머지는 별도 질문을 안내한다. 웹 캐시/추가 추출 모델 호출은 추가하지 않았다. 후속 턴은 새로운 검색이다.
- 검색 도구 호출1회가 검색 쿼리 정확히1개나 고정 비용을 뜻하지 않는다. 기존 유료 평가의 승인$3/예약$2.165221650은 제품 웹 예산으로 전용하지 않는다. 실청구UNKNOWN/사람0/2/UNJUDGED와 고정 평가 자료는 보존한다.
- 기존 ChatResponse/DB 스키마는 유지한다. 외부 링크가 표시되면 catalogGrounded=false지만 실제 Content ID/카드/서버 참조는 유지한다. 본문에 출처·확인 한계를 함께 저장하므로 대화 기록에도 남는다.
- React `ChatSourceText`는 AI 메시지의 정확한 `출처: https://...`/`TMDB 출처:` 줄만 승인 호스트의 HTTPS 링크로 표시한다. 외부 링크는 새 탭·noopener noreferrer, 눈에 띄는 밑줄을 사용한다. 사용자 문장/HTML/Markdown을 실행하지 않으며 미승인/인증정보/쿼리 URL은 일반 텍스트다. 기존 TMDB 출처도 클릭할 수 있다.

## 실제 설정 상태

저장소 기본 `app.ai.web-search-enabled=false`는 유지했다. 운영자가 AI를 활성화하고 모델/키를 서버에 설정한 상태에서 웹 플래그와 승인 목록이 필요하다. 이번에는 **사용자 요청에 따라 Windows 사용자 환경의 공개 도메인 목록만** `netflix.com,tv.apple.com,namu.wiki`로 설정했다. 기존 목록이 있다면 검증 후 병합하고, 인덱스형 설정과 충돌하면 덮어쓰지 않는 절차를 사용했다. 실제 목록3개이며 웹 활성화 플래그는 바꾸지 않았다.

| 설정 | 환경변수 | 이번 상태 |
|---|---|---|
| `app.ai.web-search-allowed-domains` | `APP_AI_WEBSEARCHALLOWEDDOMAINS` | 공식2+나무위키 승인, 쉼표 목록의 실제 Spring 바인딩 검사 PASS |
| `app.ai.web-search-enabled` | `APP_AI_WEBSEARCHENABLED` | 변경 안 함, 사용자 환경 true 아님/제품 기본 false |

실제 유료 웹 검색/모델 지원 여부/검색 품질·비용은 아직 검증하지 않았다. 기능 설정만 켜는 것도 실제 호출과 비용을 만들 수 있으므로 이번에는 켜지 않았다. 실제 검증은 별도 범위·한도를 정한 다음 단일 작업이다. 키를 채팅/Git에 넣지 않는다.

## 실행한 검증

백엔드 관련 **192개 PASS(신규21+기존171)**. HTTP 통합1개 안의 **13시나리오/가짜 웹9회**도 PASS다: 401/다른 소유자404 조기 차단, 공식 링크 성공·보존·카드·후속 참조·기록 재조회, 나무위키 보조표시, 429 무재시도, 타국·미승인 URL 보류, 검색 중 DB 갱신/삭제 시502·메시지0, 메타데이터/짧은 예산/비활성/동명 모호성 무조회, 두 상세의 한 검색 공유. OSIV의 오래된 관리 엔티티가 있어도 최종 DB 변경을 검출했고 외부 요청 중 DB 트랜잭션 없음도 확인했다.

```powershell
.\mvnw.cmd -o -q '-Dtest=OttDetailEnrichmentTest,KoreanOttSourcesTest,OttWebSearchClientTest,OttDetailRouterTest,OttDetailAcceptanceTest,TmdbDetailAcceptanceTest,CatalogDetailEnrichmentTest,TmdbDetailRouterTest,CatalogDetailsTest,GroundedConversationTest,ChatRouterTest,ChatCompoundTest,CatalogFreshnessAcceptanceTest,TmdbHttpClientTest,TmdbCatalogToolTest,TmdbConfigRepositoryTest,OpenAiClientTest,WebSearchEvidenceTest,AiConfigTest,ChatServiceTest' test
```

최초 모의 예외 재설정 오류는 `doReturn`으로 수정했고, 새 환경 바인딩 검사는 로컬 BindResult API와 표준 systemEnvironment/설정 소스 연결을 사용하도록 수정했다. 제품 범위를 늘리거나 계약을 완화하지 않았다. 작업본 전체 회귀에서 그 바인딩1개 오류 뒤 해당6개를 재검사해192개가 모두 통과했다. 초기 로그도 `target/ott-web-20261130`에 보존한다. 실환경 AI 분류 의미 품질/제공자 실제 응답은 검증하지 않았다.

프런트 `CI=true npm test -- --watch=false --runInBand ChatSourceText ChatPage` **27 PASS(신규9+기존18)**, `CI=true npm run build` PASS. 링크 검사/기존 채팅 회귀·production 빌드이며 실제 브라우저 서비스/유료 채팅 검증은 아니다. 갱신 아키텍처 PNG는 직접 시각 검토했다. Eclipse도 전체192 PASS. 서비스명만 있는 감독/장르 질문·Scott 같은 단어가 불필요한 OTT 검색을 유발하지 않도록 최종 보강한 후 양쪽 관련12개와 HTTP13시나리오를 다시 통과했다. 백엔드18파일 선택 동기화/기존10파일 `target/ott-web-sync-20261130/before` 백업/18쌍 해시 일치/무관 Java271개 보존. 고정 입력85/유료19·준비계획 해시 유지. 서버는 자동 재시작하지 않았으며 Eclipse F5·백엔드 중지/재실행이 필요하다. 웹 플래그는 비활성 유지이며 새 사용자 도메인 환경은 향후 활성화 때 새로운 부모 프로세스에서 상속해야 한다.

## 다음 단일 기능

**소수 공개 작품의 실제 웹 검색 검증과 활성화 준비**. 전용 예산/최대 호출·재시도 정책을 확인하고 공식·나무위키 실제 인용/목적 선택/실패를 점검한 뒤 활성화를 판단한다. 트렌드·관람평·새 추천 후보 확보·실제 페이지의 판본/제공 형태 검증은 별도 작업으로 남긴다.

API의 도메인 필터·sources/인용과 클릭 가능한 출처 표시는 [OpenAI Docs: Web search](https://developers.openai.com/api/docs/guides/tools-web-search?api-mode=responses)를 확인했다. 한국 경로는 [넷플릭스 한국](https://www.netflix.com/kr/), [Apple TV 한국](https://tv.apple.com/kr)과 대조했으며 이 홈 페이지 자체를 특정 작품 제공 근거로 사용하지 않는다.

![현재 아키텍처](C:/Users/jaehyeon/recommend-backend/docs/architecture/recommend-source-policy-20261130.png)
