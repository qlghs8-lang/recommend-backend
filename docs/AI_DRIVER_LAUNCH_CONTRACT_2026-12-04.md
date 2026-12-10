# JVM 옵션 연결부 수정과 실제 Java 진입점 회귀

2026-12-04 KST. **OFFLINE_LAUNCH_COMPONENT_VERIFIED / 운영 실행기 미교체 / 실제 실행 준비 아님**.

이번 단일 기능은 V7에서 놓친 Python 명령 생성→JVM 속성→Java 모드 선택 경계를 검증하는 것이다. 소비된 읽기/승인·봉인 V7 소스/Java/준비/index/증거는 변경하지 않았다. 별도 `external_research_usage_driver_launch.command`에 Java 클래스와 정확한 `external.research.usage.v7.run` 속성 쌍을 고정했다. 두 모드만 허용하고 경로/argv 형태를 검증하며 오류에 입력 값을 포함하지 않는다. 명령 튜플만 반환하고 subprocess/환경·비밀 로더/claim/transport는 없다. 기본 CLI도 비활성이다.

새 모듈은 후계 실행기에서 사용할 수정된 연결부다. 기존 봉인 `A7.run_driver`는 역사 증거로 보존했으며 여전히 잘못된 옵션을 가진다. **기존 실행기에 자동 접속하거나 기존 승인으로 실행하지 않는다.** 새 운영 실행기와 그 준비/승인 결합은 다음 기능이다. 이번 작업으로 실운영 수정이 배포됐거나 실제 계정/AI 검증이 완료됐다고 주장하지 않는다.

## 실행한 검사

작업본과 Eclipse 실행본 각각 새 Python unittest **13/13 PASS**, 오류/실패/skip0. 명령은 각 프로젝트에서 `python -B target/external-driver-launch-contract-20261204/run_checks.py`다. 각 검사에서 실제 Java17 프로세스6개를 실행했다. Maven·컴파일·의존성 다운로드는 하지 않았다.

| 경로 | 검증 결과 |
| --- | --- |
| 새 명령 READ_ONLY_V1 / APPROVED_V1 | 봉인된 실제 V7 Java main이 모드를 인식하고 canonical 경로 가드에서 거부 |
| 과거 v6.run 옵션, 두 모드 | 실제 Java main의 V7_DRIVER_DISABLED/종료0을 재현 |
| 옵션 누락 | 실제 Java main 비활성 유지 |
| 부모 환경 canary | OpenAI/JWT/JVM 옵션을 자식에 전달하지 않고 올바른 모드 선택 |
| 과거 Python 실제 명령 함수 캡처 | 두 잘못된 옵션을 그대로 재현하고 새 명령과 비교, 프로세스 실행0 |
| 순수 명령 함수 | 허용 모드/정확한 속성·클래스/단일 cp 인수, 잘못된 타입·길이·구분자·제어문자 거부, IO/프로세스0, 고정 오류 코드 |

실제 Java 검사는 기존 공개 index의 고정 SHA에 따라 driver 소스·클래스·classpath 전체 실행 의존성 bytes/집합을 먼저 검증했다. 프로세스 작업 경로는 새 임시 폴더여서 canonical 작업본과 다르다. 봉인 소스에서 경로 검사가 ProcessBuilder와 설정 로더보다 앞섬을 확인하고, 올바른 모드의 고정 거부 결과를 관측했다. subprocess 환경은 SystemRoot/WINDIR/PATH/TEMP/TMP만 허용하며 PATH에는 Java 경로만 있다. Python runner는 socket/winreg/os.system과 허용된 Java probe 외 프로세스를 audit로 거부하고 실제 연결 진입점을 trap했다. 진입 횟수0/추가 서비스 접근0이다.

이는 **모드 인식과 계정 처리 전 경계**의 검증이다. 실제 계정 로그인·DB 연결·OpenAI 응답·전체11턴/저장/원문 검증을 실행한 것이 아니다. Java 경로 가드가 이미 검증된 immutable bytes라는 전제 아래의 차단이며 자식 JVM 전체에 대한 일반적인 OS sandbox 인증이 아니다.

초기 runner의 Windows subprocess audit 인수 형태 오류와 JVM의 빈 hsperfdata 임시 디렉터리를 애플리케이션 파일로 오인한 오류를 수정했다. 초기 로그/결과는 attempt-01/02에 보존했다. 애플리케이션/claim 파일 생성은 여전히 금지하고, JVM이 남기는 빈 디렉터리만 별도 확인한다. 기존 운영 소스나 검사 권위를 완화해 통과시키지 않았다.

## 보존·동기화·남은 일

작업본/Eclipse의 신규 모듈·검사·문서와 AI_PROGRESS, 총4개 저장소 파일 및 offline helper1개를 선택 동기화했다. 대상 지침/차이를 먼저 확인했고 덮어쓴 진행 원본1개는 실행본 target의 backups 아래 보관한다. SHA·양쪽13개 검사·기존5263 baseline 중 진행2 외5261파일·원래 실제142+새 읽기14=156개·기존 준비/350 Java 보존은 같은 새 work의 sync-receipt/final-verification에 기록한다. 로컬 설정/비밀·실제 승인/증거 내용은 복사하지 않았다. 설정은 기존 proof의 opaque SHA 경계만 유지했다.

과거 확인$0.95/미정산$0.89/청구UNKNOWN, currentSpendVerified=false·추가사용/전체반영UNVERIFIED·humanReview=PENDING을 유지한다. 실제 API/TMDB/계정/서비스DB 조회·새 유료/읽기 claim·예약·방/메시지0이며 청구 재질문/조회0이다. 모델/출력/예산/20초/재시도0은 변경하지 않았다.

다음 단일 기능은 **이 검증된 연결부를 사용하는 별도 후계 실행기와 준비 검증의 오프라인 연결**이다. 기존 소비 상태/준비를 수정하거나 재봉인하지 않으며 실제 실행은 포함하지 않는다. 사용자에게 키/계정/청구 확인이나 backend 재시작을 요청할 일은 없다. Eclipse F5만 필요하다.
