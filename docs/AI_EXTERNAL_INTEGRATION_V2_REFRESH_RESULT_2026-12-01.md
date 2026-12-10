# v2 읽기전용 갱신 실제 결과와 사용자 준비 사항

2026-12-01 KST. **V2_PUBLIC_PREFLIGHT_READY_LIVE_BLOCKED.** 사용자의 다음 단계 진행 요청에 따라 [준비된 갱신 도구](AI_EXTERNAL_INTEGRATION_V2_REFRESH_2026-12-01.md)를 한 번 실행했다. 유료 OpenAI 실행은 요청/승인/발송하지 않았다.

## 실제 결과

| 항목 | 관측 |
| --- | --- |
| 종합 관측 | **2026-12-01 23:04:25 KST** |
| 초기 DB / 원격 완료 / 최종 DB | 23:03:37 / 23:03:55 / 23:04:21 KST |
| 보수적 신선도 만료 경계 | **23:33:37 KST**: 가장 이른 초기 관측+30분. 실제 진입 시 각 증거를 다시 검사 |
| 실제 TMDB | **4 GET / 별도 최대6**, 재시도0, 검색1+상위2상세2+영화대조1 |
| 실제 서비스 MySQL | **READ ONLY 2배치**, 쓰기/DDL/DML0, 개인 사용자/대화 행 조회0 |
| OpenAI / 유료 예약 / 앱 재시작 | **0 / 0 / 0** |
| 영화 내부 대조군 | Content352 / MOVIE1154154 / 대도시의 사랑법 / 2024-10-01, 매핑 유지 |
| 외부 TV | TV261145 / 어메이징 디지털 서커스 / The Amazing Digital Circus / 2023-10-13, 카탈로그 제목·매핑 부재 |
| 검사 결과 | 스키마·카탈로그·외부부재·신선도·초기/최종사실일치·시간순서·TMDB식별 모두 READY |
| 최종 검사 | 기존 driver.validate_readiness가 새 source/원문3해시/시도파일을 그대로 검사해 통과 |

이번 요청은 이미 제시한 갱신 GET6/DB2와 통합흐름 최대49 GET 범위의 읽기전용1회를 진행하라는 지시로 반영했다. 별도 scope-review.json을 보관한 뒤 --approve-readonly로 source manifest를 기록했다. 과거 v1 실제6+v2 실제4+이번 실제4=통합 검증 흐름의 실제14 GET이다. 이번 미사용2 GET은 다른 조회로 재배정하지 않는다. 향후 제품 최대33을 모두 사용하면 실제누적최대47이며 검토된 보수적49 범위 안이다. 프로젝트 전체 과거 TMDB 합계를 뜻하지 않는다.

원본 v2 21:27 관측/잠금·기존6소스 준비 manifest/유료 전역 경로는 보존했다. 새 실제 증거는 작업본 `target/external-integration-v2-preflight-refresh-20261201/`에만 있다. Eclipse에 복사해 별도 실조회 슬롯을 만들지 않는다. 원본 또는 새 관측의 시각을 고치거나 같은 갱신을 재실행하지 않는다. 만료하면 이 결과는 당시의 관측으로만 남으며 자동 갱신하지 않는다.

실행 명령은 --approve-readonly → wrapper -InspectLocal → -InspectTmdb → -InspectFinal → -Summary 순서로 각각 한 번이었다. 실제 Java `ExternalIdentityV2RefreshCheck` 1건 PASS. 코드 변경이 없어 이전 양쪽 Java39/Python103 회귀를 이번에 반복하지 않았다. 추가 로컬 확인은 아래 환경 이름 존재 여부 및 기존 backend launcher의 -CheckOnly뿐이다. 전체 API/JWT/채팅 저장/원문 의미 품질 통과를 뜻하지 않는다.

## 비공개 환경 확인 결과

환경변수 **이름 존재 여부만** 현재 프로세스/Windows 사용자 환경에서 확인했다. 모든 환경값을 출력하거나 저장하지 않았다.

| 항목 | 결과 |
| --- | --- |
| 전용 계정2개 | 사용자 준비 완료 보고 유지. 실제 로그인/서로 다른 ID/권한 검사는 아직 미실행 |
| 드라이버 전용 계정 설정4개 | 현재 프로세스·Windows 사용자 환경 모두 이름 없음 |
| OpenAI/TMDB 제공자 설정 | 이름 존재; 기존 launcher -CheckOnly에서 configured=True. 실제 유료 SDK 전송은 미검증 |
| JWT_SECRET | 현재 프로세스/사용자 환경에 이름 없음. 기존 launcher가 일치하는 Eclipse 실행 설정에서 내부 확인: configured=True/길이유효=True |

`start_backend_with_user_env.ps1 -CheckOnly`는 값을 숨기고 기존 서버 설정을 내부 확인한 뒤 프로세스 환경을 복원했다. 서버 시작/재시작·설정 변경0이다. JWT를 새로 만들거나 값을 채팅으로 전달할 필요가 없다. 실제 paid driver는 프로세스 환경을 사용하므로 향후 실행 준비에서 기존 Eclipse JWT와 아래 지정4설정을 비공개로 해당 자식 프로세스에 전달해야 한다. 현재 드라이버가 Windows 사용자 환경을 자동 재조회한다고 가정하지 않는다.

## 사용자가 할 일 — 계정 설정4개만 등록

계정을 다시 만들 필요는 없다. 준비한 Recommend 계정2개의 값을 Windows **사용자 환경변수**에 아래 이름으로 등록한다. 소유자 계정은 새 테스트 방을 만들 계정이고, 다른 사용자 계정은 그 방의 접근 거절을 확인할 별도 계정이다.

| 환경변수 이름 | 입력할 값 |
| --- | --- |
| INTEGRATION_V2_OWNER_EMAIL | 소유자 테스트 계정 이메일 |
| INTEGRATION_V2_OWNER_PASSWORD | 그 계정의 비밀번호 |
| INTEGRATION_V2_OTHER_EMAIL | 다른 테스트 계정 이메일 |
| INTEGRATION_V2_OTHER_PASSWORD | 그 계정의 비밀번호 |

Windows의 “계정의 환경 변수 편집” → 사용자 변수에서 등록할 수 있다. 또는 **본인 PC의 별도 PowerShell**에서 아래 코드를 실행하면 각 값을 숨김 입력으로 받아 사용자 환경에 저장한다. 비밀번호를 코드/명령줄에 직접 쓰지 않으므로 명령 기록에 값이 들어가지 않는다. 값은 해당 Windows 사용자 환경에 저장되며 소스/Git에는 저장하지 않는다. 빈 값은 거부하며, 도중 취소하면 먼저 등록된 항목은 남는다.

```powershell
$integrationNames = @(
  'INTEGRATION_V2_OWNER_EMAIL', 'INTEGRATION_V2_OWNER_PASSWORD',
  'INTEGRATION_V2_OTHER_EMAIL', 'INTEGRATION_V2_OTHER_PASSWORD'
)
foreach ($integrationName in $integrationNames) {
  $integrationSecret = Read-Host -Prompt $integrationName -AsSecureString
  try {
    $integrationValue = [Net.NetworkCredential]::new('', $integrationSecret).Password
    if ([string]::IsNullOrWhiteSpace($integrationValue)) { throw '빈 값은 등록할 수 없습니다.' }
    [Environment]::SetEnvironmentVariable($integrationName, $integrationValue, 'User')
  } finally {
    $integrationValue = $null
    $integrationSecret.Dispose()
  }
}
Write-Output '테스트 계정 설정 등록 완료. 값은 공유하지 마세요.'
```

이 코드는 이번에 실행하지 않았다. **설정 후에는 “계정 설정 완료”라고만 알려주면 된다. 이메일/비밀번호/키/JWT 값이나 값이 나온 화면을 채팅에 보내지 않는다.** 그다음 단계에서 지정 환경을 프로세스에 전달하고 실제 계정 ID/로그인/권한 준비를 확인한다. 이 준비만으로 유료 호출을 승인한 것으로 취급하지 않는다.

Eclipse/기존 백엔드를 재시작할 필요는 없다. 결과 문서·진행 기록 확인은 F5면 된다. MySQL/TMDB의 이번 점검은 이미 끝났으므로 사용자가 같은 wrapper를 다시 실행할 필요도 없다.

## 예산과 다음 단계

사용자 확인 기준 누적$0.94/잔여$4.06, 향후$1.50할당후$2.56을 유지한다. 이번 OpenAI 호출과 유료 예약은0이며, 현재 대시보드 청구액을 새로 조회한 것은 아니다. 향후 발송 전 이 기준 이후 추가지출만 재확인한다.

다음 단일 작업은 **전용 계정의 비공개 실행환경 연결과 실제 로그인/ID·권한 준비 확인**이다. 유료 실행은 명시적 요청·예산/현행요금·원문대조 준비·신선한 증거 등 전체조건이 충족된 뒤에만 진행한다. 이번 갱신이 만료되더라도 계정 준비 중 자동 재조회하지 않는다. 스크린샷의 일반 추천 빈 후보 원인은 별도 미완료 진단으로 남는다.

증거: 실제 갱신 폴더의 readiness-v1.json 및 `target/external-v2-refresh-live-work-20261201/`의 scope-review/runtime-name-presence/final-verification. 기존 증거는 덮어쓰지 않는다.
