# 외부 정보 통합 검증: 유료 발송 없는 실행 준비

2026-12-01 KST. 범위는 [고정 계획](AI_EXTERNAL_INTEGRATION_PLAN_2026-12-01.md)의 다음 단일 작업인 오프라인 실행 준비/가드 검증이다. **실제 유료 발송 경로는 구현하지 않았으며, 사용자 ‘다음 작업’ 요청을 유료 실행 승인으로 해석하지 않았다.**

## 구현

- 고정 11턴의 정확한 문구/순서/방/목적과 한도를 `src/test/resources/chat/external-integration-v1.json`으로 분리했다. Python은 계획서 표와 JSON을 대조하고, Java 검사는 같은 JSON을 읽는다. 질문을 줄이거나 실패한 작품을 교체하지 않는다.
- `scripts/external_integration.py`의 기본/`--prepare`는 소스·검사·설정·계획·과거 증거의 해시를 담은 불변 준비 파일만 만든다. DB/TMDB/API/키에 접근하지 않는다. `--check`는 차이를 차단하며 기존 파일을 새 소스로 다시 맞추지 않는다. `--offline`은 새 모의 검사 2클래스만 실행하고 전후 해시를 대조한다. `--live`는 준비·환경 조회·발송·잠금·예약 전에 항상 거부된다.
- `ExternalIntegrationGuard`는 테스트 소스 전용이다. 실제 SDK의 `responses().create(params, options)` 바로 앞에서 요청 종류·고정 질문·모델·저장 금지·출력 잔량·목적/공개 작품/허용 도메인·요청 크기·호출 수·예약·속도/마감을 검사한다. journal을 디스크에 flush/fsync한 뒤에만 SDK를 호출한다. 제품 bean/HTTP 계약/설정은 변경하지 않았다.
- 분류 11회 × $0.02 + 웹 5회 × $0.23 = 합성 예약 $1.37, 내부 한도 $1.50. 실제 돈을 예약하지 않는 모의 검사다. 800 출력토큰 공유, 분류 요청 50,000바이트, 웹 요청 12,000바이트, 동시 실행 방지·15분 마감·분당 6회 제한을 확인한다. 오프라인 속도 검사에는 주입한 가상 시계를 사용하며 실제 대기나 시간 한도 상향은 없다.
- 생성한 실행 폴더의 `run.lock`은 close/오류 뒤에도 남아 같은 폴더의 재실행을 차단한다. 소유권 없는 병렬 요청·추가 생성도 차단한다. 제공자 오류·타임아웃·incomplete·사용량 누락·복수/미보고 검색 과금 시 예약을 유지하고 후속 요청을 막는다. 저널 쓰기 실패도 발송 전에 차단한다. 서로 다른 폴더를 통한 **실제 유료 전역 중복 방지**는 아직 구현됐다고 주장하지 않는다. 유료 transport 자체가 없다.
- 오프라인 SDK는 `127.0.0.1`의 literal HTTP origin과 고정 합성 키만 받는다. 설치된 SDK 4.105.0에서 리다이렉트 기본값이 true임을 확인해 이 검사 전용 transport에서는 리다이렉트/프록시/재시도를 끈다. 로컬 서버가 반환한 다른 endpoint로 이동하지 않는지도 검사한다. TMDB 대체 origin도 테스트 전용 loopback adapter만 허용한다.
- 로그에는 시나리오/단계/가상 경과시간/요청 해시·종류/예약/응답 ID·상태/제공된 사용량·보고 과금 수만 남긴다. 고정 질문 전체·API/JWT·비밀번호·거부 URL/쿼리·제공자 오류 본문은 저널에 넣지 않는다. 과거 모델 응답/held-out/주석은 본문을 파싱하지 않고 해시로만 확인한다.

SDK 발송 직전 가드는 실제 제품 요청을 검사하므로 UI의 채팅 1회와 실제 API 1회를 혼동하지 않는다. 웹은 분류와 별도 API 요청이며 같은 턴의 출력 예산을 사용한다. [공식 Java SDK 문서](https://developers.openai.com/api/reference/java)와 설치된 4.105.0 소스를 대조했고 SDK 업그레이드는 하지 않았다.

## 새 오프라인 통합 검사

`ExternalIntegrationOfflineTest`는 제품 HTTP/JWT/소유권·기록 저장/복구·Router·실제 SDK 분류 JSON 역직렬화와 웹 인용 처리·실제 TMDB HTTP parser/cache를 연결한다. 모든 제공자는 loopback 모의 HTTP이며 서비스 DB 대신 고유한 H2를 사용한다. 분류 응답은 정해진 합성 JSON이므로 실제 모델의 자연어 분류 품질 검사가 아니다.

계획의 11턴에서 분류 11 + 웹 5 = SDK 모의 HTTP 16회, 방 4개/메시지 22개, 외부 참조 저장/재조회·동명 영화/TV 선택·복합 목적 안내·빈 방 참조 안내를 검증한다. 비소유자 GET/POST 404와 무인증 POST 401에서 SDK/TMDB 호출 증가가 없고, Content/반응 레코드도 0인지 확인한다. 관람평·흥행·OTT의 출처/지표 표시 검사는 합성 자료만 사용한다.

TMDB 영화 ID 99001/동명 TV 99002와 공개일 2024-01-02, 배우·관람평·흥행 숫자/문구는 **명시적인 합성 fixture**다. 실제 ‘대도시의 사랑법’의 식별 정보나 원문으로 보고하지 않는다. 이전 공개 TMDB TV ID 261145도 이번 검사의 응답 본문은 합성이다.

## 실행 명령과 증거

작업본에서:

```powershell
python scripts/external_integration.py --prepare
python scripts/external_integration.py --check
python scripts/external_integration.py --offline
```

`--prepare`/기본 명령은 키가 없어도 동작하며 유료 호출을 하지 않는다. 기존 준비 파일 뒤 소스가 바뀌면 `PREPARATION_DRIFT_NO_AUTOMATIC_REPIN`으로 차단한다. 바뀐 준비의 별도 버전/검토 없이 파일을 삭제해 다시 고정하지 않는다. Eclipse 복사본에서는 새 Java/Python 단위 검사만 실행하며 과거 유료 장부를 복사하거나 새 유료 실행을 열지 않는다.

최종 준비 파일: `target/external-integration-preparation-20261201/prepared-v2.json`. 검사에서 재사용하는 기존 HTTP helper 검사 파일의 해시 핀도 포함한다. 처음 만든 prepared-v1은 덮어쓰지 않고 v2에 그 해시를 보존한다. 오프라인 결과는 `target/external-integration-offline/<고유 ID>/report.json` 및 journal이다. 첫 실패 산출물도 보존한다. 전체 기록/동기화·최종 검사 수는 AI_PROGRESS 최신 항목과 `target/external-integration-work-20261201/final-verification.json`을 따른다.

처음 Java 실행은 샌드박스의 loopback 소켓 차단으로 실패했고 로컬 소켓이 허용된 검사에서 재실행했다. 새 fixture의 nullable 순서 값 자동 unboxing, TMDB 검색의 adult 필드 누락, 공백 포함 인용 URL 인코딩, 모의 웹의 공유 출력 예산·제품 목적별 고정 문구를 수정했다. 제품 규칙/보안 검사를 완화하지 않았다. 초기 HTTP 401은 테스트 예외의 error dispatch 결과였으며 실제 JWT 결함으로 확정하거나 제품 인증 코드를 바꾸지 않았다.

## 실제 실행 전 남은 조건

준비 파일의 `liveReadiness`는 모두 UNVERIFIED이며 `liveDispatchImplemented=false`다. 이 상태를 실제 통합 PASS나 유료 발송 가능 상태로 표시하지 않는다.

1. 사용자 명시적 유료 실행 요청, 현재 요금/중복 없는 전체 $5 잔여 예산 확인.
2. 고정 작품의 현재 카탈로그 부재·TMDB 식별·동명 2후보, 서비스 MySQL 열·전용 계정/방·실행 산출물 확인. 이번 단계의 실제 DB/TMDB 접근은 0이다.
3. 단일 승인 실행을 checkout/Eclipse/프로세스/서로 다른 폴더 사이에서도 중복 발송하지 못하게 하는 실제 실행 소유권과 durable ledger, 모든 제공자 HTTP 경계의 한도 확인. 현재 가드는 loopback SDK 요청에만 설치된다. 실제 MySQL 테스트 행/공개 스냅샷을 사용하는 진입점은 아직 없다.
4. TMDB·공식 페이지·원문 열람 한도와 신원/소스 핀, 실제 웹 응답 다음 사람 대조 완료 전 후속 유료 발송 금지. 현재 11턴 오프라인 검사는 사람 검토 대기를 대신하지 않는다.
5. 계획의 문장별 원문 대조표·실제 UI 확인·사람 검토. 원문 대조/의미 인증/실제 OTT 제공 확인은 모두 미실행이다.

이번에는 실제 예약·유료 호출·서비스 DB DDL/DML·사용자 앱 재시작이 없다. 테스트/스크립트/문서만 Eclipse에 선택 동기화한다. 제품 Java가 바뀌지 않았으므로 이 단계 때문에 백엔드를 재시작할 필요는 없다. 이전 제품 변경이 아직 실행 JVM에 반영되지 않았다면 실제 검증 전 Eclipse F5와 백엔드 중지·재실행은 별도로 필요하다.

다음 단일 작업은 **실제 공개 식별/서비스 DB 준비 상태를 좁게 점검하고 승인 실행 진입점·전역 중복 방지를 준비하는 단계**다. 그 단계에서도 유료 발송은 별도 명시 요청 전까지 금지한다.
