# 로컬 배포 데모 — 2026-12-11

한 호스트에서 nginx 웹·Spring Boot API·별도 MySQL을 실행하는 Docker Compose 경로다. 기존 개발 DB/업로드/IDE 설정을 사용하지 않는다. 웹 주소와 API 주소를 같게 만들어 브라우저에서 `/api`, `/contents`, `/user` 등을 상대 주소로 요청한다. 기존 localhost:3000 개발 CORS 정책은 유지한다.

## 시작과 중지

Docker Desktop의 Linux 엔진, Docker Compose, Python 3와 두 저장소가 필요하다. 이미지 빌드 중 Maven/npm 공개 의존성을 내려받는다. 백엔드 저장소에서 실행한다.

```powershell
python -B scripts/demo.py init --frontend ../recommend-front
python -B scripts/demo.py check
python -B scripts/demo.py up
python -B scripts/demo.py verify
python -B scripts/demo.py down
```

기본 주소는 `http://127.0.0.1:8088`이다. 포트를 바꾸려면 최초 init에 `--port 18088`을 사용한다. 다른 상태 폴더를 쓰면 모든 명령에 같은 `--state-dir`을 전달한다. Eclipse 복사본에서는 init에 `--frontend C:/Users/jaehyeon/recommend-front`를 명시한다.

init은 `.env.demo`와 `.demo-secrets`를 처음 한 번만 만들며 기존 파일을 덮어쓰지 않는다. 생성한 JWT/DB/데모 암호는 출력하지 않는다. 비밀 폴더는 Git 및 Docker 빌드 문맥에서 제외된다. MySQL·API에는 호스트 포트를 열지 않고 웹만 loopback으로 공개한다. down은 컨테이너/네트워크를 중지하고 DB·업로드 볼륨을 보존한다. 같은 볼륨을 다시 사용하려면 기존 비밀 파일도 보존해야 한다.

up은 Compose 설정 검사 → 빌드 → DB 준비 → API 준비 → 웹 준비 순서로 기다린다. 이미지 태그는 Java17/Maven3/Node22/MySQL8.4/nginx stable 계열이며 digest로 고정한 배포 릴리스는 아니다. 패키지 버전은 기존 pom/package-lock을 사용한다.

## 데모 계정과 AI

`demo` Spring 프로필에서 users와 contents가 모두 비어 있을 때만 합성 사용자 2명과 작품 3개를 한 트랜잭션으로 만든다. 계정은 `demo@example.invalid`, `other@example.invalid`이며 둘 다 일반 USER다. 암호는 로컬 편집기로 `deploy/.demo-secrets/app.demo.password`를 확인해 입력한다. 이 데모 초기화는 일반 IDE 실행 프로필에서 활성화되지 않으며 기존 계정·작품을 덮어쓰지 않는다. 실제 카탈로그 468개나 개인 기록을 복사하지 않는다.

AI는 기본 false, 모델은 빈 값, 제공자 키 파일은 비어 있다. 이 상태에서 로그인·홈·대화방 관리가 동작하고 질문은 안전한 503과 초안 유지로 끝난다. 실제 AI를 사용하려면 서버의 `app.ai.api-key` 파일에 키를 직접 설정하고 `.env.demo`에서 AI_ENABLED=true와 사용할 AI_MODEL을 명시한 뒤 up으로 재생성한다. 키를 채팅이나 프런트 REACT_APP 변수에 넣지 않는다. TMDB/웹 검색은 데모 구성에서 비활성이다.

verify는 AI가 활성화돼도 모델에 질문하지 않는다. 생성 품질·비용·청구를 자동 통과시키지 않는다. 사람이 판단하는 품질/청구/수동 인수는 사용자 담당이다. 공개 운영에는 demo 프로필/합성 계정 처리, TLS·DB 스키마 변경/백업 정책 등을 실제 운영 환경에 맞게 결정해야 한다. 이 구성의 범위는 로컬 단일 API 인스턴스 데모다.

## 프록시·health 계약

- `GET /login`은 SPA 화면이고 `POST /login`은 원래 로그인 API다. `/chat` 등 화면 경로는 index.html로, 존재하지 않는 정적 JS는 404로 처리한다.
- API의 메서드·URI·Bearer 헤더를 유지한다. Host에 원래 포트를 포함하고 전달 헤더를 nginx에서 설정해 같은 출처 요청을 유지한다. 프런트는 명시적 빈 REACT_APP_API_BASE_URL을 같은 출처로 사용하고, 값이 없으면 기존 개발 주소를 사용한다.
- SSE 응답/요청 버퍼링·캐시를 끄고 HTTP/1.1 및 75초 proxy read/send 제한을 사용한다. 기존 최대 AI60초/프런트65초보다 길다. 연결 단절은 upstream으로 전달한다.
- `GET /api/health/ready`만 공개한다. 앱이 트래픽 수락 상태이고 DB 연결 isValid(2)가 성공하면 200/UP, 준비 중·종료 중·DB 실패이면 503/DOWN이다. 응답에는 DB/환경/계정/키/제공자 상태를 넣지 않는다. 데모 DB pool 대기는 2초다. health는 제공자를 호출하지 않는다.
- backend Dockerfile은 개발 application.properties를 복사하지 않는다. 공개 Java·redis/catalog 리소스와 새 deploy/application.properties만 패키징한다. 런타임 비밀은 configtree:/run/secrets/에서 읽는다. 비 Docker 격리 검사는 DEMO_SECRETS_LOCATION으로 자체 테스트 폴더를 지정한다. API/웹은 비루트 사용자로 실행하며 SQL·nginx access 로그를 끈다.

## 자동 검증

```powershell
python -B -m unittest discover -s scripts -p test_demo.py -v
python -B scripts/check_chat_streams.py
# 로컬 nginx 실행 파일과 위 검사 출력의 run 경로를 지정한다.
python -B scripts/check_demo_proxy.py --nginx <nginx.exe> --frontend ../recommend-front --compiled-run <run-directory>
# Dockerfile과 같은 공개 입력/설정으로 패키징한 executable JAR을 검사한다.
python -B scripts/check_demo_package.py --jar <app.jar> --nginx <nginx.exe> --frontend ../recommend-front
```

check_demo_proxy는 실제 nginx와 제품 서비스·JPA·JWT·SSE의 H2/가짜 AI 서버를 연결한다. check_demo_package는 실제 실행 JAR에 캐시된 H2 테스트 드라이버만 추가하고 임시 비밀/합성 DB를 만들어 nginx·실제 로그인·health·대화방 소유권·AI 비활성 경로를 확인한다. 포트/임시 경로/Windows worker 수만 바꾸며 실제 프록시 라우팅·헤더·버퍼링·시간제한은 유지한다. 각 실행은 고유 target 하위에 로그를 남기고 자신이 시작한 프로세스를 종료한다.

작업본과 Eclipse 각각 제품130소스 격리 컴파일·JUnit142 PASS/0실패/0skip, 직접 HTTP26요청60 assertion, 실제 nginx 경유 SSE26요청61 assertion, executable JAR/H2/nginx19 HTTP 흐름, Python8검사가 통과했다. 프런트13 suites/107 PASS와 build, Compose 설정 해석도 통과했다.

작업본 Docker 실제 빌드·MySQL/API/web healthy·로그인/소유권/비활성 AI19흐름을 재생성 전후 각각 통과했다. 별도11요청에서 DB 중단 시 health503, 재생성 후 대화방·프로필 업로드·기존 토큰·3개 합성 작품 유지와 초기화 중복 방지를 확인했다. 실제 API/웹 이미지의 network none 공유 loopback에서 H2·가짜 AI SSE26요청61 assertion도 통과했다. 깨끗한 Docker npm ci 설치와107개 프런트 회귀/build도 통과했다. 잠금 파일에 빠진 tailwindcss 하위 yaml 항목 하나만 추가했으며 기존 패키지 항목/버전과 package.json은 보존했다.

테스트용 Compose 프로젝트는 종료했고 DB·업로드 볼륨 및 상태 파일은 target에 보존했다. 새 유료 제공자 호출과 기존 운영 DB 접근은0이며 공개 의존성만 다운로드했다. 실제 제공자 품질·외부 TLS/도메인/클라우드 배포·일반 부하/다중 인스턴스는 이 결과로 인증하지 않는다. 정확한 결과 경로와 Eclipse 동기화는 AI_PROGRESS 최신 기록을 따른다.

## 이번 Docker Desktop 복구

Desktop4.57.0.215387이 Windows 오류1920으로 dockerInference, 이어서 Secrets Engine engine.sock을 열거나 지우지 못해 엔진이 시작되지 않았다. 각 폴더의 디렉터리/재분석 지점 여부와 항목 이름만 확인했으며 소켓 외 저장 파일은 없었다. Docker 종료를 확인하고 아래 런타임 폴더를 이름 변경해 보존한 뒤 재시작해 Engine29.1.3 응답과 실제 컨테이너 검증을 확인했다.

- `%LOCALAPPDATA%/Docker/run.stale-20261211-104200`
- `%LOCALAPPDATA%/Docker/run.stale-20261211-104524`
- `%LOCALAPPDATA%/docker-secrets-engine.stale-20261211-104524`

설정 파일·이미지·볼륨을 초기화하거나 기존 소켓을 삭제하지 않았다. 이 복구는 이번 증상에 대한 결과이며 Windows 근본 원인을 확정한 것은 아니다. 같은 증상/부모 폴더 보관 방식은 [Docker의 공개 이슈](https://github.com/docker/desktop-feedback/issues/460)에 보고돼 있다.

참고: [Compose startup/health](https://docs.docker.com/compose/how-tos/startup-order/), [Compose secrets](https://docs.docker.com/compose/how-tos/use-secrets/), [nginx proxy buffering/timeouts](https://nginx.org/en/docs/http/ngx_http_proxy_module.html), [nginx named error location의 메서드 보존](https://nginx.org/en/docs/http/ngx_http_core_module.html#error_page).
