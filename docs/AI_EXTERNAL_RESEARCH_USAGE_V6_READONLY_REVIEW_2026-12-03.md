# V6 실제 사전 읽기 — 실행 범위 확인

2026-12-03 KST. 상태: **AUTOMATIC_APPROVAL_REJECTED_BEFORE_PROCESS_START / AWAITING_SPECIFIC_READONLY_AUTHORIZATION**.

사용자는 “실제 실행 부터 다음 작업 진행해줘”라고 요청했다. 최신 저장소 지침·진행/운영 계약과 기존 소스를 확인하고 사전 읽기를 먼저 시도했으나 자동 승인 검토가 실행 프로세스 생성 전에 거부했다. 사유는 목적지·전송 데이터·비밀 사용을 포괄 요청만으로 구체적으로 승인했다고 보기 어렵다는 것이다. 우회 실행하지 않았다. 실제 승인 파일/읽기 claim/조회/유료 예약은 생성되지 않았다.

## 검토할 단일 단계

운영 root는 `C:/Users/jaehyeon/recommend-backend` 하나이며 Eclipse에서는 실제 검증을 실행하지 않는다. 기존 양쪽 준비 SHA와 계약/부모107/정책을 검사한 뒤, 새 30분 읽기 승인과 `target/external-research-usage-v6-readonly-v1/run.lock`을 단 한 번 생성한다. 이것은 유료 registry claim이 아닌 사전 읽기의 영구 소비 표식이다. 실패/부분 기록/만료도 보존하며 자동 삭제·재시도·재개하지 않는다.

| 목적지 | 전송/사용 데이터 | 상한·목적 |
| --- | --- | --- |
| `https://api.themoviedb.org:443` | TMDB Bearer 토큰과 고정 공개 검색어 `amazing digital circus`, TV261145/영화1154154/TV236956, `ko-KR`·credits 옵션 | GET4회. 공개 검색/작품 식별 확인. 프록시/리다이렉트/재시도 없음 |
| 로컬 MySQL `127.0.0.1:3306/myproject` | 기존 DB 인증 정보, 고정 READ ONLY SQL | 공개 작품/매핑 및 스키마만 SQL2배치. 계정 검사 앱의 설정된 전용 계정 조회는 이 두 배치와 별도. 과거 개인 대화 조회·DDL/DML 없음 |
| 별도 로컬 검사 앱 `http://127.0.0.1:<임시 포트>` | 설정된 전용 계정16/17의 이메일·비밀번호를 `/login`에, 반환 JWT를 로컬 인증 요청에 사용 | HTTP5회: 무인증 `/api/chat/rooms/0/messages`1, `/login`2, 인증된 동일 missing-room GET2. 401/200·200/404·404와 JWT 서명·계정 ID 확인 |

TMDB 고정 경로는 `/3/search/multi`, `/3/tv/261145`, `/3/movie/1154154`, `/3/tv/236956`이다. 질의/쿼리 값은 이미 봉인된 기존 코드의 바이트를 유지한다. 외부로 전용 계정·DB 인증·JWT·대화 데이터를 보내지 않는다. 별도 검사 앱은 loopback 바인딩/AI·웹·TMDB 기능 비활성/DDL none으로 시작하고 검사 후 종료한다. 사용자의 기존 백엔드는 중지·재시작하지 않는다.

## 비밀 사용·기록

Windows 사용자 환경 및 기존 fallback에서 `APP_TMDB_READACCESSTOKEN`, `JWT_SECRET`, `INTEGRATION_V2_OWNER_EMAIL/PASSWORD`, `INTEGRATION_V2_OTHER_EMAIL/PASSWORD`를 메모리로 로드한다. 필요하면 기존 backend launch helper의 JWT 조회 함수만 사용한다. 고정 `src/main/resources/application.properties`와 해당 환경에서 로컬 DB 연결 정보 및 검사 앱 설정을 메모리로 사용한다. 값을 채팅으로 요청하거나 출력·복사하지 않는다. TMDB 토큰은 TMDB TLS 인증에만, DB 비밀번호는 로컬 DB 인증에만 사용한다(MySQL CLI 자식 환경/검사 앱 메모리). 계정 자격증명/JWT는 별도 로컬 검사 앱에만 전달한다. OpenAI 키는 이 단계에서 조회하지 않는다.

새 읽기 폴더에는 승인/owner/시도 receipt, 제한된 공개 작품·스키마 투영, 상태 코드·계정 ID·JWT 검증 boolean·해시만 기록한다. 계정 이메일/비밀번호/JWT/DB 인증/TMDB 토큰/원문 응답/개인 대화를 기록하지 않는다. 실패 메시지·stacktrace는 실행 wrapper에서 출력하지 않는다. Java 로그는 기존 driver의 로그 설정을 유지하며 내용을 사용자에게 덤프하지 않는다.

OpenAI 호출·유료 승인·v4 registry·새 방/메시지·유료 예약은 **0**이다. 과거 $0.95/미정산$0.87/실제 청구UNKNOWN/currentSpendVerified=false·추가사용/전체반영UNVERIFIED를 유지하며 청구액·확인 시각·추가 사용 여부를 묻거나 조회하지 않는다.

## 확인한 결과와 다음 경계

이번 공개 로컬 검증에서 양쪽 준비 SHA가 이전 최종 기록과 일치했다. `O.artifacts()` 검증 시간은17.750초였다. 이는 실제 dispatch의20초 성공이나 운영 지연을 인증하지 않는다. 고정 설정 파일의 존재만 확인했고 실제 설정 값은 읽지 않았다. 검토용 runner AST 검사 PASS, 실제 승인/읽기/paid/v4 경로 부재를 확인했다. 기존 Python287/Java14는 이전 실행 결과이며 이번 문서 작업에서 재실행하지 않았다.

구체적인 위 범위 승인 후에만 새 읽기 승인을 실제 현재 시각에 결합하고 사전 읽기를 한 번 실행한다. 유료 단계는 이 승인의 범위에 포함하지 않는다. 새 readiness/facts와 현재 공개 요금/모델·출처 준비를 확인한 뒤 구체적인 한도/비용/데이터를 별도로 검토해야 한다. 실패하면 소비 상태를 보존하고 새 경로나 수정된 승인으로 우회하지 않는다.

증거: `target/external-research-usage-v6-live-review-20261203/blocked-verification.json`. 준비/실행 코드·bytecode·기존 봉인 파일은 수정하지 않았다.
