# V7 실제 사전 읽기 중단 — 실행기 옵션 불일치

2026-12-04 KST. **STOPPED_NO_RETRY / 유료 단계 미실행 / humanReview=PENDING**.

사용자는 구체적 목적지·데이터·비밀 사용·횟수·비용·단일 소비를 제시한 질문에 “새 V7 범위의 사전 읽기와 조건부 유료 1회 승인”으로 답했다. 새 읽기를 한 번 실행했으나 계정 검사 단계에서 중단됐다. 유료 실행 조건인 읽기 통과가 충족되지 않아 유료 승인 파일·v5·유료 run·OpenAI 발송은 생성하지 않았다.

| 실제 확인 항목 | 결과 |
| --- | --- |
| TMDB | 고정 공개 GET4회 완료, 세 작품 식별 보고서 생성 |
| 공개 로컬 SQL | READ ONLY2배치 완료, 최초/최종 공개 작품·매핑·스키마 사실 동일 |
| 계정 검사 | Java 프로세스1회가 V7_DRIVER_DISABLED로 정상 종료. 계정 phase/HTTP/계정 보고서0 |
| 읽기 결과 | STOPPED_NO_RETRY. readiness/operator-facts 미생성 |
| 유료·쓰기 | OpenAI0·유료 claim/예약0·새 방/메시지0·DDL/DML0 |

필요한 기존 설정·비밀은 승인된 loader에서 메모리로 사용했다. 값/개인 대화는 출력·저장하거나 Eclipse에 복사하지 않았다. 기존 사용자 backend/JVM의 중지·재시작0이다.

## 확정한 원인과 검사 한계

봉인된 `external_research_usage_v7_activation.run_driver`는 `-Dexternal.research.usage.v6.run=READ_ONLY_V1`을 전달한다. 새 Java `ExternalResearchUsageV7ConnectedCheck.main`은 `external.research.usage.v7.run`을 읽으므로 기본 비활성 분기로 종료했다. Python은 종료 코드0을 통과시켰으나 후속 account-report 부재로 수집을 중단했다. 공개 SQL/TMDB 결과가 원인이라는 증거는 없다.

실제 명령 생성 함수를 두 모드(READ_ONLY_V1/APPROVED_V1)에서 별도 subprocess 캡처로 검사해 같은 불일치2건을 재현했다. 이 캡처는 subprocess 실행과 artifacts 검사를 mock하고 빈 환경을 사용했으며 실제 조회·claim·예약0이다. 실제 계정 로그의 고정 DISABLED 상태와 소스의 옵션 수신을 대조했다. 초기 진단 스크립트의 Windows 기본 인코딩 오류는 UTF-8로 읽어 해결했고 실제 실행을 다시 호출하지 않았다.

앞선 양쪽 Python414/Java14·변조25·시간 예산 회귀의 통과 기록은 보존한다. 그러나 그 검사는 **Python 운영 실행기의 JVM 옵션과 Java main 사이의 일치**를 검증하지 못했다. 따라서 실제 준비 전체가 검증됐다고 주장할 수 없다. 기존 검사 통과를 실운영 성공으로 승격하지 않는다. 실제 경로 부재를 전제로 하는 봉인 전 회귀 전체를 소비 후 재실행하거나 결과를 덮어쓰지 않았다.

공개 [Standard 요금](https://developers.openai.com/api/docs/pricing.md)에서 gpt-6-luna 단문맥 입력/출력 $0.10/$0.50, 장문맥 $0.20/$0.75 per1M이 고정 계약과 일치함을 새로 확인했다. [도구 요금](https://developers.openai.com/api/docs/pricing)의 웹 검색 $10/1천회+모델 토큰 요금, [모델 문서](https://developers.openai.com/api/docs/models/gpt-6-luna)의 문맥1,050,000도 확인했다. 계정 접근권/현재 청구 검증이 아니며 읽기 실패 뒤 operator-facts를 만들지 않았다.

## 보존·비용·동기화

기존 실제142파일·v1~v4·양쪽 V7 준비/소스/bytecode/index/설정은 변경하지 않았다. 새 읽기 폴더13파일과 읽기 승인1개, 총14개의 SHA를 별도로 기록했다. 읽기는 소비 상태이며 삭제·재개·재시도하지 않는다. 유료 조건 미충족으로 이번 조건부 승인을 다른 후계/변경 실행물에 사용하지 않는다.

과거 확인$0.95·미정산$0.89·새 유료 예약$0.00·청구UNKNOWN/currentSpendVerified=false·추가사용/전체반영UNVERIFIED/humanReview=PENDING을 유지한다. 청구액/확인 시각/추가 사용의 재질문·조회0이다. V5 첫 거부/status와 V6 원격 최종 결과는 여전히 UNKNOWN이다.

결과 문서와 AI_PROGRESS만 Eclipse에 추가 선택 동기화하고 기존 진행 기록은 실행본 target 아래 별도 백업한다. 실제 승인/읽기 증거/비밀·로컬 설정은 복사하지 않는다. 검증 결과는 source work의 `launch-contract-audit.json`, `new-readonly-evidence-sha256.json`, `post-readonly-verification.json`, `post-readonly-sync-receipt.json`, `post-readonly-final-verification.json`에 기록한다. 앞선 `final-verification.json`은 실제 실행 전 준비 시점 기록으로 불변 보존한다.

다음 단일 기능은 기존 봉인물을 보존한 **새 후계의 JVM 옵션 연결 수정과 실제 명령 생성 경로를 포함한 오프라인 회귀**다. 또 다른 실제 읽기/유료 실행은 이번 결과에 포함하지 않는다. 현재 사용자에게 키/계정/청구 확인이나 backend 재시작을 요청할 일은 없다. Eclipse에서는 F5 새로고침만 필요하다.
