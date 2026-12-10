# TMDB 활성화 준비와 두 작품 실제 조회 검증

2026-11-30 KST. 실제 TMDB GET **2회**로 기존 카탈로그의 영화·TV 각1편을 검증했다. Windows 사용자 환경의 `APP_TMDB_READACCESSTOKEN` 저장을 값 노출 없이 확인하고 `APP_TMDB_ENABLED=true`를 설정했다. 저장소의 기본 비활성 설정은 유지했다. **실행 중인 Eclipse/백엔드는 재시작하지 않았다.**

## 확인한 범위와 결과

| 실제 내부 ID | 공개 작품 | 외부 소스 | 결과 |
|---|---|---|---|
| 33 | 인사이드 아웃 | TMDB movie/150540 | FOUND, 제목·매체·공개일 일치, 출처·KST 시각 표시, 캐시/반복 응답 일치 |
| 36 | 바이킹스 | TMDB tv/44217 | FOUND, 동일 식별 확인, TV 회차 참여 감독/창작자 구분, 캐시/반복 응답 일치 |

공개 `contents`/`catalog_import_sources`에서 정해진 SELECT만 읽기 전용 일관 스냅샷으로 실행해 각 매체의 가장 작은 유효 ID를 선택했다. 사용자/대화/리뷰 테이블은 조회하지 않았다. 실제 DB에서 두 작품의 공개 필드·매핑을 읽고, 별도 H2에 재현해 **제품의 `TmdbSourceRepository`/`TmdbCatalogTool`/`CatalogDetailEnrichment`**를 실행했다. 마지막에 실제 DB의 같은 두 ID를 다시 읽어 처음 선택한 모든 필드/매핑과 일치함을 확인했다. 서비스 DB 쓰기0, OpenAI 호출0, 새 유료 평가 예약0이다.

이것은 공개 스냅샷을 이용한 실제 외부 통신/도구/보강 진단이다. 실행 중인 서버의 JWT/전체 ChatRouter/실제 AI 분류/채팅 저장을 거친 실환경 종단 검증은 아니다. 두 표본의 성공을 전체 카탈로그 커버리지나 의미 품질 합격으로 일반화하지 않는다. 실제 출연·감독 정보의 독립적인 인적 사실 검토도 별도다.

기록: `target/tmdb-readiness-20261130/20261130T083340Z-4f6c0274/{public-snapshot.json,provider-report.json,verification.json,maven.log}`. 제공자 보고서에는 두 공개 작품의 보강 미리보기와 출처를 보관하며 키/원본 HTTP/접속정보는 기록하지 않는다. `verification.json`의 backendActivated=false는 해당 진단 프로세스가 서버를 활성화하지 않았다는 뜻이다. 이후 사용자 환경 플래그 설정은 별도 `target/tmdb-readiness-work-20261130/activation.json`에 기록했다.

## 도구와 제한

- `scripts/set_tmdb_token.ps1`: 개인 터미널에서 숨김 입력으로 토큰을 저장하고 존재 여부만 출력한다. 실패한 입력은 기존 값을 덮어쓰지 않는다. 키를 채팅/Git/launch 파일에 넣지 않는다.
- `scripts/check_tmdb_readiness.ps1`: 사용자 환경의 전용 토큰을 자식 프로세스에 일시 전달하고 원래 프로세스 값을 복원한다. 기본 실행은 준비만 하며 `-Run`만 실제 조회를 허용한다. 이 스크립트는 활성화 플래그를 바꾸지 않는다.
- `scripts/tmdb_readiness.py`: 고정 로컬 DB의 공개 SELECT, 2개 입력/크기·ID·자료형 검증, 고유 실행 폴더, 시작/실패 결과 보존, 단일 Maven 실행/150초 제한, 실제 DB 사후 재확인을 담당한다. 토큰 누락 시 DB도 열지 않는다.
- `TmdbReadinessProbe`: 격리 H2에서 실제 제품 도구의 두 성공·캐시/출처·최종 매핑 검사를 실행한다. 매번 실제 원격 호출은 최대2회, 실패 자동 재시도 없음. 첫 외부 실패는 두 번째 작품 요청도 중단한다. 기본 제품 HTTP4초/512KiB/출처·식별 검증은 유지한다.
- `TmdbLiveReadinessCheck`: 일반 테스트 이름 패턴에서 제외했고 명시적 실행 환경 표식이 있을 때만 수행한다. 토큰은 환경변수로만 전달하며 예외/제공자 원문을 보고서에 내보내지 않는다.

재실행은 새로운 두 실제 조회를 의미한다. 이번 진단을 Eclipse에서 실제 API로 반복하지 않는다.

```powershell
# 준비만: 실제 TMDB 호출 없음, 공개 카탈로그 SELECT 있음
powershell -NoProfile -ExecutionPolicy Bypass -File scripts/check_tmdb_readiness.ps1
# 필요할 때만: 최대 두 실제 GET, 한 번 실행, 자동 재시도 없음
powershell -NoProfile -ExecutionPolicy Bypass -File scripts/check_tmdb_readiness.ps1 -Run
```

## Eclipse에 반영하기

사용자 환경을 바꿔도 **이미 실행 중인 Eclipse가 보유한 환경은 갱신되지 않을 수 있다.** 이번에는 새 환경변수 도입 때문에 F5와 백엔드 재실행만으로 충분하지 않을 수 있다. 기존 Eclipse/백엔드를 종료한 후 새 PowerShell에서 다음처럼 사용자 환경을 현재 터미널로 읽고 Eclipse를 실행하면 상속 경로가 명확하다. 키를 출력하거나 명령 인수에 넣지 않는다.

```powershell
$env:APP_TMDB_READACCESSTOKEN = [Environment]::GetEnvironmentVariable('APP_TMDB_READACCESSTOKEN','User')
$env:APP_TMDB_ENABLED = [Environment]::GetEnvironmentVariable('APP_TMDB_ENABLED','User')
# 이 터미널에서 본인의 설치 경로의 eclipse.exe를 실행한다.
# 기존 Eclipse 프로세스를 완전히 종료한 상태여야 한다.
```

Eclipse에서 프로젝트 F5 후 기존 `RecommendApplication` 백엔드를 실행한다. `Evidence*Test` 클래스는 진단/평가용이므로 서버 실행 대상으로 고르지 않는다. Run Configuration에 `app.tmdb.enabled=false`/별도 토큰 등이 명시되어 있다면 환경보다 우선할 수 있으므로 개인적으로 점검한다. 이번 작업은 개인 launch 설정/다른 설정 파일을 읽거나 덮어쓰지 않았다.

로그인 후 실제 카탈로그 **`ID 33 감독과 배우 알려줘`**, 이어서 **`그 작품 감독은?`**를 질문해 `TMDB 보강 정보`·출처·수집 시각과 기록 재조회를 확인할 수 있다. 이 수동 채팅은 기존 AI 분류 호출/대화 저장을 사용하므로 이번 2회 진단과 구분한다. 비활성화는 사용자 환경의 `APP_TMDB_ENABLED=false`로 설정하고 새 환경을 상속해 재실행한다.

## 실행한 검사와 남은 작업

- Python 단위5 PASS: 키 누락 무접근, 자료형/범위/중복, 준비 무호출, 한 번 실행·사후 재확인, DB 변경 검출/실패 기록.
- Java 신규5+관련기존36=**41 PASS**: 실제 도구 캐시/반복 출처, 외부 실패 중단, 식별 불일치 차단, 잘못된 범위 무호출, 예외 민감정보 억제/시도 횟수 보존. 관련 기존 HTTP 수용10시나리오도 포함한다.
- 첫 Python 실행은 Windows 샌드박스 임시 폴더 권한 문제였고, 임시 폴더를 프로젝트 target 하위로 제한해 해결했다. 첫 Maven 실행은 샌드박스의 JVM Attach 도구에서 멈춰 이번 테스트 프로세스만 종료했다. 샌드박스 밖에서 동일41 검사를 통과했다.
- 실제 TMDB 두 표본 PASS, 사후 공개 DB 일치. 실환경 전체 채팅/현재 실행 중 JVM의 설정 상속은 미확인이다. 기존 평가 승인$3/예약$2.165221650/실청구UNKNOWN/사람0/2/UNJUDGED를 변경하지 않았다.
- Eclipse도 Python5/Java41 PASS. 관련10파일 동기화, 기존문서2파일을 `target/tmdb-readiness-sync-20261130/before`에 백업, 10쌍 해시 일치/무관 Java273개 보존을 확인했다. 실제 GET2회는 작업본에서만 실행했고 Eclipse에서 반복하지 않았다. 고정 입력85/유료19와 관측형 준비계획 해시도 유지했다.

다음 단일 기능: **확정된 카탈로그 작품의 한국 OTT 질문에 선택형 웹 보강 연결**. 기존 웹 수집 도구의 목적/공식 출처 정책과 호출 한도를 유지하고 최신 시청 가능 여부를 TMDB 기본 메타데이터와 분리한다. 새 작품 자동 수집/추천 후보 확대, 클릭 가능한 출처 UI, 유료 실평가는 각각 별도 작업으로 남긴다.
