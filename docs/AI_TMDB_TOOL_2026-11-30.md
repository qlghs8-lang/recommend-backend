# 읽기 전용 TMDB 기본정보 도구

**최신 — 2026-11-30, TMDB 상세 응답 연결:** [확정 카탈로그 작품의 상세 보강](AI_TMDB_DETAIL_2026-11-30.md)을 연결했다. 제목/매체/공개일 대조, 별도 TMDB 정보·KST 수집 시각·출처, 캐시 후속 참조/기록, 최종 DB/매핑 재검사를 구현했다. 작업본171검사와 로컬HTTP10시나리오 PASS. **기본 비활성/실제 API 미검증**, 추천 새 후보·웹은 미연결이다. 다음 단일 기능은 **TMDB 실행 설정 준비와 소수 실제 상세 조회 검증**이다. 아래 이전 미연결/다음 작업 문구는 이력이다.

2026-11-30. 품질 고도화 4단계의 TMDB 우선 메타데이터 도구를 구현했다. **서버 내부 도구/설정 빈까지 구현됐으며 현재 ChatRouter·모델 도구 목록·화면에는 아직 연결하지 않았다.** 기본 비활성이다. 다음 기능은 확정된 카탈로그 작품의 상세 응답에 TMDB 보강 정보와 출처를 연결하는 것이다.

## 실행 경계

`TmdbCatalogTool.session(eligibleIds, turnBudget).getMetadata(contentId)`는 서버가 허용한 최대 12개 공개 카탈로그 ID 범위에서만 작동한다. 이 범위는 향후 호출자가 검증한 실제 후보/확정 작품 ID로 공급해야 한다. 외부 HTTP 엔드포인트, 임의 URL, 자유 SQL, 모델이 지정하는 TMDB ID 입력은 추가하지 않았다.

1. 범위와 활성화 설정을 검사한다. 비활성이면 DB/HTTP 조회 없이 DISABLED를 반환한다.
2. 기존 importer의 `catalog_import_sources(media_type,tmdb_id,content_id,fetched_at)`와 `contents`를 읽기 전용 SQL로 조인한다. 내부 ID·영화/TV·양의 int32 TMDB ID·작품 존재를 확인한다. 매핑이 없거나 중복/매체 불일치면 외부 호출하지 않는다. 테이블 생성/수정/자동 마이그레이션은 없다.
3. `영화/TV + TMDB ID`의 공개 메타데이터 메모리 캐시를 먼저 확인한다. 언어는 ko-KR 고정이다. 기본 최대 256개 LRU/TTL 1시간이고 프로세스별 캐시다. 실제 기존 import 시각을 새로운 TMDB 상세 수집 시각으로 간주하지 않는다.
4. 캐시가 없으면 호출 슬롯을 예약하고 고정 TMDB 경로를 조회한다. 응답 ID가 요청 ID와 같아야 한다. 영화/TV의 동일 숫자 ID는 서로 다른 캐시/경로로 취급한다.
5. 매핑/현재 작품의 ID·타입·제목·개봉일 스냅샷을 다시 읽는다. 변경/삭제가 발견되면 CHANGED로 반환하고 결과를 캐시에 넣지 않는다. 성공만 캐시에 저장한다. 만료된 자료를 오류 시 최신 자료처럼 반환하지 않는다.

기존 매핑은 importer가 확보한 관계로 신뢰하되, 이번에는 **DB의 제목/연도와 TMDB 응답의 동일 작품 의미 대조까지 완료한 것은 아니다**. 실서비스 연결 시 충돌 처리와 최종 응답 전 재검증이 필요하다. 이 도구는 새 작품 발견/카탈로그 추가 기능도 아니다.

## 메타데이터와 호출

| 종류 | 고정 GET 요청 | 반환하는 제한된 정보 |
|---|---|---|
| 영화 | `/3/movie/{id}?language=ko-KR&append_to_response=credits` | 제목/원제/줄거리/개봉일/장르/러닝타임/포스터 경로, 최대 배우10·감독5 |
| TV | `/3/tv/{id}?language=ko-KR&append_to_response=aggregate_credits` | 제목/원제/줄거리/첫 방영일/장르/제공된 회당 시간 목록/포스터 경로, 최대 배우10·회차 참여 감독5·제작자5 |

TV aggregate credits의 감독은 **회차 참여 감독**이며 전 작품의 단독 대표 감독이나 제작자와 동일시하지 않는다. `created_by`는 별도 creators다. null/빈 값/시간0은 미확인으로 남기고 줄거리는 2,000 UTF-16 단위로 제한하며 잘렸는지 표시한다. 제목200/인명120/장르20개 등 출력도 제한한다.

포스터는 검증된 상대 `poster_path`만 반환한다. 임의 외부 이미지 URL은 받지 않는다. 이번에는 TMDB configuration 조회나 완전한 이미지 URL/화면 로딩을 추가하지 않았다. `requestedLanguage=ko-KR`는 요청 언어이며 모든 응답 필드가 한국어라는 보장이 아니다. 공개 TMDB 작품 출처 URL과 수집 시각을 함께 반환한다. 외부 응답의 본문/제목/인명은 추후 모델에 전달하더라도 신뢰하지 않는 자료다.

- 전체 턴을 공유하는 `TurnBudget`에서 **최대 3개의 서로 다른 외부 메타데이터 HTTP 요청**을 전송 전에 예약한다. 새 세션으로 한도를 초기화하지 못하며 실패/결과 불명 요청을 같은 턴에서 재시도하지 않는다. 캐시 적중은 외부 호출 슬롯을 쓰지 않는다.
- 프로세스 전체 기본 동시 요청2, 분당30. 동시 슬롯이 없으면 대기하지 않고 BUSY다. 분당 슬롯은 실패에도 사용된다. 애플리케이션 재시도 루프는 없으며 모의 302/401/404/429/500에서 추가 요청이 없음을 확인했다.
- HTTP 제한은 기본 4초와 턴의 남은 시간 중 작은 값이다. 헤더 이후 본문 수신도 future 대기 제한에 포함하고 시간 초과 시 취소한다. 원격 서버의 처리 취소를 보증하지 않으므로 예약은 돌려주지 않는다.
- 본문을 받는 도중 **512 KiB**를 초과하면 구독을 취소한다. JSON Content-Type, 중복키/후행 JSON, ID/타입/날짜/포스터 경로를 검사한다. 잘못된 응답이나 거절 본문을 사용자/모델 오류에 싣지 않는다.
- HTTPS 호스트는 코드의 `api.themoviedb.org`로 고정한다. 임의 base URL 설정, 시스템 프록시, 리다이렉트 추적은 없다. 테스트만 package-private 생성자로 localhost를 사용한다. 토큰은 Authorization 헤더로만 전송하며 URL/로그/결과에 넣지 않는다.
- DB 쿼리는 자체 2초 제한과 조회 전후 턴 시간 검사를 사용한다. JDBC 드라이버의 초 단위 취소 정밀도와 실제 MySQL timeout 동작은 실환경에서 별도 확인해야 한다. 네트워크 대기 중 DB 잠금을 잡거나 카탈로그를 갱신하는 SQL은 추가하지 않았다.

결과 상태는 FOUND, DISABLED, NO_MAPPING, NOT_ALLOWED, NOT_FOUND, BUSY, TIMEOUT, UNAVAILABLE, INVALID_RESPONSE, CHANGED, LIMIT_REACHED다. 실패 시 metadata는 null이고 ‘없는 작품’과 ‘조회하지 못함’을 구분한다. 기존 상세 응답/추천 DTO를 변경하지 않았다.

## 설정

`app.tmdb.enabled=false`가 기본이다. 활성화할 때만 `app.tmdb.read-access-token`이 필요하다. 예외에는 설정 값이 포함되지 않는다. 환경변수 이름은 Spring Boot의 바인딩 규칙에 따라 **`APP_TMDB_ENABLED`**, **`APP_TMDB_READACCESSTOKEN`**이다. 기존 수집 스크립트의 `TMDB_READ_ACCESS_TOKEN`과 별개이며 자동으로 읽지 않는다. 키 값을 Git/문서/채팅에 넣지 않는다. 이번 작업에서 실제 키나 환경의 값을 확인하거나 설정하지 않았다.

지원 범위: timeout1~10초, 동시1~4, 분당1~120, 캐시1~1024개, TTL1~86400초. 기존 AI 모델·프롬프트·토큰 상한은 변경하지 않았다. 설정만 활성화해도 아직 채팅에서 외부 조회가 시작되는 것은 아니다.

## 검증

작업본 main compile PASS. 신규 TMDB **23 PASS**(HTTP9/캐시·범위·예산10/설정·실제 H2 조인4), 기존 회귀 **108 PASS**다. HTTP MIME 검사/요청 언어 표기를 보강한 후 신규23개를 다시 통과했다.

```powershell
.\mvnw.cmd -o -q '-Dtest=TmdbHttpClientTest,TmdbCatalogToolTest,TmdbConfigRepositoryTest,AiConfigTest,WebSearchEvidenceTest,OpenAiClientTest,CatalogRecommendationsTest,ChatServiceTest,ChatRouterTest' test
.\mvnw.cmd -o -q '-Dtest=TmdbHttpClientTest,TmdbCatalogToolTest,TmdbConfigRepositoryTest' test
```

localhost 가짜 provider와 독립 메모리 H2만 사용했다. 테스트 H2 테이블/행 생성은 실제 사용자 DB 쓰기와 구분한다. 실제 TMDB/OpenAI 호출·사용자 DB 조회/쓰기·새 유료 예약은 0이다. 실제 TMDB 응답/한국어 커버리지/캐시 적절성/MySQL 취소·권한/모델 의미품질은 미검증이다. 기존 평가 입력/유료 원장/UNJUDGED를 보존한다. Eclipse도 동일 **131 PASS**. 코드/테스트/문서/그림16파일 동기화·기존6파일 백업·16쌍 해시 일치·무관 Java259개 보존. 기존 고정 입력85/유료19와 관측형 준비계획을 변경하지 않았다. 아키텍처 PNG도 갱신·시각 검토했다. 서버를 자동 재시작하지 않았으며 Eclipse F5·백엔드 중지/재실행으로 새 코드를 로드할 수 있다. 채팅 연결 전까지 현재 답변 동작은 동일하다.

## 다음 단일 기능

**확정된 기존 카탈로그 작품의 상세 응답에 TMDB 보강 정보·출처 연결**. 현재 상세 경로의 모호한 제목/참조 해석·소유권·최종 스냅샷 규칙을 보존하고 제목/연도/매체 충돌·미확인 필드를 처리한다. 기존 DB 정보와 TMDB 보강을 구분하고 실패하면 기존 상세로 복귀한다. 새 후보 발견·전면 추천 변경·웹 자동 라우팅을 함께 시작하지 않는다.

공식 확인 자료: [Movie details](https://developer.themoviedb.org/reference/movie-details), [TV details](https://developer.themoviedb.org/reference/tv-series-details), [Append to response](https://developer.themoviedb.org/docs/append-to-response), [TV aggregate credits](https://developer.themoviedb.org/reference/tv-series-aggregate-credits), [Image basics](https://developer.themoviedb.org/docs/image-basics), [Spring Boot 환경 바인딩](https://docs.spring.io/spring-boot/reference/features/external-config.html#features.external-config.typesafe-configuration-properties.relaxed-binding.environment-variables).
