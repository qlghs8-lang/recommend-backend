# Recommend Backend

영화·TV 추천 서비스의 Spring Boot API입니다. 홈에서는 선호 장르와 이용 기록을 바탕으로 작품을 추천하고, 채팅에서는 카탈로그에서 찾은 작품을 비교하거나 조건을 바꿔 다시 추천받을 수 있습니다.

**Java 17 · Spring Boot 4.0.0 · Spring Security / JWT · JPA · MySQL · Redis(선택)**

[React 프론트엔드](https://github.com/qlghs8-lang/recommend-frontend) · [AI 설정](docs/AI_SETUP.md) · [최종 평가](docs/AI_FINAL_ROADMAP.md) · [진행 기록](docs/AI_PROGRESS.md)

## 빠른 시작

| 목적 | 실행 방법 | 준비물 |
|---|---|---|
| 웹에서 서비스 둘러보기 | Docker Compose | Docker Desktop Linux 엔진, Compose, Python 3, 두 저장소 |
| API 개발 | Spring Boot 단독 실행 | JDK 17, MySQL, 서버 환경변수 |
| 외부 모델 없이 채팅 검증 | 아래 자동 시연 | Windows, JDK 17, Python 3, Maven 캐시 |

### 웹 데모

프론트엔드를 백엔드와 같은 상위 폴더에 `recommend-front`라는 이름으로 준비합니다. 폴더명이 다르면 첫 명령의 경로를 바꾸세요. 모든 명령은 백엔드 루트에서 PowerShell로 실행합니다.

```powershell
python -B scripts/demo.py init --frontend ../recommend-front
python -B scripts/demo.py check
python -B scripts/demo.py up
python -B scripts/demo.py verify
```

[로컬 웹](http://127.0.0.1:8088)에서 [데모 계정 안내](docs/AI_DEMO_DEPLOY_2026-12-11.md)에 따라 로그인하세요. nginx가 웹과 API 요청을 같은 주소에서 처리합니다. 별도 MySQL의 빈 DB에만 예시 계정과 작품을 생성합니다. **기본 데모에서는 AI가 꺼져 있습니다.** 실제 모델을 쓰려면 안내에 따라 서버에 키를 설정하세요. 외부 호출에는 비용이 발생할 수 있습니다.

종료할 때는 `python -B scripts/demo.py down`을 실행합니다. DB와 업로드 볼륨은 남습니다. 재사용하려면 최초 실행 때 생성한 `.env.demo`와 `.demo-secrets`도 보관하세요.

### API 단독 실행

Java 17과 MySQL이 필요합니다. IDE 또는 실행 프로세스에 다음 환경변수를 설정한 뒤 실행합니다. Spring Boot는 이 저장소의 `.env`를 자동으로 읽지 않습니다.

| 변수 | 설정 |
|---|---|
| `JWT_SECRET` | 필수. 무작위로 생성한 최소 32바이트 UTF-8 서명 키 |
| `SPRING_DATASOURCE_URL` | 사용할 MySQL JDBC URL |
| `SPRING_DATASOURCE_USERNAME` / `SPRING_DATASOURCE_PASSWORD` | DB 접속 계정 및 비밀번호 |
| `PROFILE_UPLOAD_DIR` | 업로드 루트, 기본 `./uploads`; 아래 `profile` 디렉터리 사용 |
| `PHONE_VERIFICATION_STORE` | 기본 `memory`, 공유 저장소 사용 시 `redis` |
| `SPRING_DATA_REDIS_HOST` / `SPRING_DATA_REDIS_PORT` | Redis 모드의 접속 주소/포트 |

```powershell
.\mvnw.cmd spring-boot:run
```

기본 API 주소는 `http://localhost:8080`, 허용된 프런트 CORS 주소는 `http://localhost:3000`입니다. DB 기본 설정은 로컬 개발용이며 실제 환경에서는 접속 설정과 스키마 관리 정책을 확인해야 합니다. Swagger 생성 의존성은 현재 포함되어 있지 않습니다.

기존 DB에는 `users.token_version`, `recommend_logs.exposed_at` 및 노출 시각 인덱스가 필요합니다. [토큰 폐기 정책](docs/token-revocation.md), [추천 통계 계약](docs/recommendation-tracking.md), [로컬 DB 변경 기록](docs/database-migration-20261111.md)을 참고하세요. 새 토큰 형식 적용 후에는 재로그인이 필요합니다.

AI 채팅을 사용하려면 서버에 `AI_ENABLED=true`와 `OPENAI_API_KEY`를 설정하세요. 키는 프론트엔드와 Git에 넣지 마세요. [AI 설정 문서](docs/AI_SETUP.md)에서 모델, 타임아웃, 요청 한도를 확인할 수 있습니다.

## AI 채팅

“괴물”처럼 제목이 같은 작품을 보여 준 뒤 “2번과 1번의 줄거리를 비교해 줘”라고 물으면 직전 화면의 순서와 작품 ID를 대조합니다. [시연 및 검증 기록](docs/AI_FINAL_ROADMAP.md#phase-5)은 모의 평가와 실제 모델 결과를 구분합니다.

```mermaid
flowchart LR
  UI[React ChatPage] -->|방과 질문| API[Spring Security / JWT]
  API --> OWN[대화방 소유권 확인]
  OWN --> R[ChatRouter]
  R <-->|필요할 때 구조화 분류| L[OpenAI]
  R --> V[계획과 직전 표시 순번 검증]
  V --> D[상세 및 비교]
  V --> S[SQL 후보 검색과 재정렬]
  S <-->|추천 생성| L
  D --> C[근거와 ID 확인]
  S --> C
  C --> P[메시지 쌍 저장]
  P -->|SSE completed| UI
  UI -->|GET 재조회| API
```

서버는 SQL로 후보를 찾고 사용자 반응을 반영해 순위를 조정합니다. 모델은 허용된 읽기 전용 도구를 통해 후보의 좋아요·싫어요·찜 상태를 확인할 수 있습니다. 필요한 대화 문맥과 후보 정보가 모델에 전달될 수 있습니다. 서버는 응답의 작품 ID와 근거를 검증하고 질문과 답변을 함께 저장합니다.

### 대화방 API

JWT로 인증한 사용자는 본인의 대화방에만 접근할 수 있습니다. 아래 경로는 `/api/chat/rooms` 기준입니다.

| 동작 | 메서드와 하위 경로 |
|---|---|
| 방 생성 / 목록 조회 | 기본 경로에 `POST` / `GET` |
| 메시지 조회 / 일반 전송 | `GET` / `POST /{roomId}/messages` |
| 스트리밍 요청 | `POST /{roomId}/streams/{requestId}` |
| 중단 요청 | `DELETE /{roomId}/streams/{requestId}` |
| 방 삭제 | `DELETE /{roomId}` |

SSE로 진행 상태를 보내고 검증과 저장이 끝나면 `completed` 이벤트에 완성된 답변을 담습니다. 새로고침하면 저장된 메시지를 다시 조회합니다. 중단을 요청해도 외부 모델의 생성이나 과금이 즉시 멈춘다고 보장할 수 없습니다.

## 추천과 회원 관리

- 선호 장르 기반 콜드스타트, 장르·협업·조회수 기반 추천과 탐색 후보를 제공합니다.
- `GET /api/recommend/for-you/reason`: 추천 사유와 `recommendLogId`를 반환합니다.
- `POST /api/recommend/impression/{recommendLogId}`: 인증된 소유자의 실제 노출을 기록합니다.
- `POST /api/recommend/click/{recommendLogId}`: 클릭을 기록합니다. CTR은 클릭된 노출 수 / 전체 노출 수입니다.
- `POST /logout`: 해당 회원의 모든 기기 JWT를 폐기합니다.
- `POST /api/admin/recommend-logs/cleanup`: 기본 `retentionDays=90`, `limit=100`, `dryRun=true`. 미노출·클릭 미연결 후보만 대상으로 하며 실제 삭제에는 `dryRun=false`가 필요합니다.

가입과 비밀번호 변경에는 영문·숫자를 모두 포함한 8~72자리 영숫자 정책을 적용합니다. 이미지 업로드는 JPEG/PNG 5MiB 이하, 각 변 4096px 이하·1600만 화소 이하를 허용합니다.

휴대폰 인증 로직은 SMS 테스트 대역으로 검증합니다. 실제 SMS 공급자 연동은 프로젝트 범위에서 제외했으며 기본 발송 요청은 503을 반환합니다. 공개 코드 조회나 고정 인증번호는 제공하지 않습니다. Redis 장애 시 메모리로 우회하지 않습니다. [휴대폰 인증 계약과 제한](docs/phone-verification.md)을 참고하세요.

[카탈로그 관리 안내](docs/catalog-pool.md)에 TMDB 작품 수집, 중복 방지, 백업 절차가 있습니다. 작품 수와 동명 검색 결과는 연결한 DB에 따라 달라집니다.

## 테스트와 검증

### 일반 테스트

```powershell
.\mvnw.cmd test
# 선택 실행: 전용 로컬 MySQL 스키마 / 임시 Docker Redis 사용
python scripts/test_mysql_concurrency.py
powershell -File scripts/test_phone_redis.ps1
```

### AI 채팅 자동 시연

**외부 호출 없는 자동 시연**은 Windows에서 Python 3, JDK 17, 로컬 Maven 캐시, 루프백 연결 권한이 필요합니다. 저장소 루트에서 실행하세요. 기본 스크립트의 개발 PC 경로를 현재 세션의 JDK와 캐시 경로로 바꿔 실행하는 예입니다. JAVA_HOME은 JDK 17을 가리켜야 합니다.

```powershell
python -B -c "import os,sys,pathlib; sys.path.insert(0,'scripts'); import check_chat_streams as demo; demo.B.JDK=pathlib.Path(os.environ['JAVA_HOME']); demo.B.M2=pathlib.Path.home()/'.m2/repository'; demo.run()"
```

[의존성 목록](scripts/isolated_evidence_build_plan.json)의 JAR과 SHA-256이 일치해야 합니다. 캐시가 비어 있으면 먼저 .\mvnw.cmd -DskipTests test-compile 로 의존성을 준비하고 누락된 항목은 목록과 대조하세요. 자동 시연은 매번 새 클래스와 H2 DB를 만들고 모의 모델로 실제 HTTP 요청을 보냅니다. 출력된 Results 폴더의 result.json에서 Java 800건, HTTP 39요청과 98개 검증, 외부 호출 0을 확인하세요. 브라우저 시연은 위 Compose 절차를 따릅니다.

### 2026-12-17 검증 기록

| 환경 | 확인한 결과 |
|---|---|
| 모의 모델과 새 H2 DB | Java 800/800 통과, HTTP/SSE 39개 요청에서 98개 검증 통과, 외부 호출 0회 |
| 실제 모델과 브라우저 | 동명 작품 조회 → 2번과 1번 비교 → 영화 세 편 추천까지 3개 요청 성공. 매번 새로고침 후 메시지 2개, 4개, 6개의 내용과 순서가 일치 |
| 추가 탐색 | 합성 동명 제목을 입력했을 때 모델이 추가 설명을 요청해 예상한 후보 목록을 열지 못함 |

[최종 로드맵 5단계](docs/AI_FINAL_ROADMAP.md#phase-5)를 완료했습니다. 실제 모델 평가는 소수의 시나리오에 한정되며 전체 정확도와 실제 청구액은 측정하지 않았습니다. 자동 시연은 기존 JDK와 Maven 캐시를 사용했습니다. 새 PC에서의 설치와 최종 검증 당시 Docker Compose 재실행은 확인하지 못했습니다.
