# V6 실제 유료 1회 — A1 응답 헤더 timeout으로 중단

2026-12-03 KST. **STOPPED_NO_RESUME / REMOTE_OUTCOME_UNKNOWN / humanReview=PENDING**.

사용자는 [구체적 유료 범위](AI_EXTERNAL_RESEARCH_USAGE_V6_READONLY_RUN_2026-12-03.md)에 대한 질문에 **“명시한 범위로 실제 유료 1회 승인”**으로 답했다. 새 v4와 새 paid 폴더를 한 번 소비했다. 뒤의 “작업 재개” 요청에는 이미 시작한 프로세스/결과 확인만 이어갔고, 새 실행·승인·재시도·v4 재사용은 하지 않았다.

## 실제 결과

| 항목 | 관측 |
| --- | --- |
| 사전 읽기 | TMDB4/공개 SQL READ ONLY2배치/계정HTTP5·JWT·권한 검증 통과 |
| 유료 A1 | CLASSIFY 예약1/DISPATCHED1, WEB0, RECEIVED0, 완료 턴0, 후속 발송0 |
| 전송 진단 | FAILED / TIMEOUT / HEADERS, httpStatus=null, clockStatus=VALID |
| 전송 잔여 시간 | budgetMs4485, elapsedMs4492, remainingMs0 |
| 사용량·분류 | 응답/usage 미관측. USAGE_CONTRACT_DIAGNOSTIC_V1 및 분류 진단0 |
| 저장 | 신규방4개, A/B/C/D 메시지 모두0. Java finally의 실제 JDBC 관측으로 확인 |
| 공개 보강 | 유료 흐름의 TMDB 제품 GET0/공식 페이지0/수동 원문0 |
| 종료 | REMOTE_OUTCOME_UNKNOWN 원장 terminal·STOPPED_NO_RESUME 표식. 별도 실행 JVM/프로세스 종료, 기존 사용자 백엔드 재시작0 |

HEADERS는 고정 HTTP 본체가 connect/request를 거쳐 응답 헤더를 기다리는 단계다. 요청1회는 발송됐지만 HTTP 응답 status·body·토큰·검색 수·실제 청구는 관측하지 못했다. timeout을 미발송/취소/미과금/HTTP200/사용량 계약 거부로 바꾸어 표시하지 않는다. 원문 응답/질문/검색어/URL/임의 키·값/예외 메시지/비밀은 새 안전 진단으로 출력하지 않았다.

이번 전송에는 원래 턴 공유20초 중4.485초만 남았다. 전송 전 검증·처리 등에 약15.5초가 사용됐다는 것은 남은 시간으로부터의 **추론**이다. 개별 pin 검사/SDK/기록 구간의 독립 span이 없어 각 비용과 전체 근본 원인은 아직 확정하지 않는다. 앞선 공개 준비 검증17.750초·readiness 재검증18.321초는 별도 측정이며 이번 턴 구간 측정으로 치환하지 않는다. provider가 정상 마감20초 전체를 받았더라면 성공했을지도 미검증이다.

이 결과는 과거 V5의 입력5307/출력544/합계5851 및 USAGE_CONTRACT 첫 원인/status를 복원하지 않는다. **과거 V5 첫 거부/status는 UNKNOWN**이며, 이번에는 응답/사용량 검사 전에 timeout이 관측됐다. 응답 보정·모델/출력/20초/예산/재시도 변경0이다.

## 비용과 보존

과거 확인$0.95·기존 미정산$0.87 정책/확인 시각은 불변으로 보존했다. 이번 A1 내부 예약 **$0.02**를 감액·환급하지 않고 별도로 유지한다. 보존 예약의 산술 합계는 **$0.87+$0.02=$0.89**이며 실제 청구액은 **UNKNOWN**이다. currentSpendVerified=false·추가사용/전체반영UNVERIFIED를 유지하고 청구 대시보드/API 조회·재질문0이다. 새 할당$1.50의 잔액을 후속 요청으로 전환하지 않았다.

소비된 registry-v1/v2/v3와 기존 실제107파일/10폴더를 보존했다. 새 사전 읽기21+승인1=22파일 및 이번 paid11+v4 1+승인1=13파일을 각각 SHA로 별도 기록했다. 새 증거35를 기존107의 승인 권위 map에 덮어씌우지 않았다. paid 원장8행의 chain/sequence, scope/syntheticOnly=false, owner/launch/승인 bytes SHA·driver-start 결합과 중단 표식을 검증했다. v4는 CONSUMED_NO_RESUME이며 삭제·재개·새 번호로 자동 우회하지 않는다.

실제 증거는 작업본 target에만 둔다. Eclipse에는 이번 결과 문서와 AI_PROGRESS만 선택 동기화하고 기존 진행 문서를 after-paid-backups에 백업한다. 로컬 설정·기존 소스/bytecode/준비·동작 JVM은 보존한다. 문서 새로고침 F5만 필요하다.

## 다음 단일 기능

**실제 연결 없이 전송 전 검증 비용과 공유20초 잔여 예산을 분석하는 오프라인 시간 진단/회귀**를 진행할 수 있다. 중복 해시 검증 그래프와 단계별 비용을 제한된 메타데이터로 측정하고, frozen 판정/신선도/핀·첫 거부/단일 소비·마감 의미를 유지할 방법을 먼저 검토한다. 이번 v4/paid/읽기 승인으로 실제 재실행하지 않는다. 별도 후계 준비·승인 없이는 유료 호출을 추가하지 않는다.

증거: `target/external-research-usage-v6-live-review-20261203/paid-execution-result.json`, `paid-outcome-analysis.json`, `new-paid-evidence-sha256.json`, `post-paid-final-verification.json`. 유료 승인 파일·비밀·실제 증거를 Eclipse로 복사하지 않는다.
