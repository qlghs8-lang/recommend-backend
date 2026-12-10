# V9 순차 합성 인수

목적은 별도 진단 확장이 아니라 기존 V9 SDK 경로의 11턴 완료 여부를 양쪽 checkout에서 직접 검증하는 것이다. 실행기는 기본 비활성이며 명시적 `--offline`에서만 메모리 합성을 수행한다. 실제 서비스 연결 또는 유료 실행 권한을 만들지 않는다.

## 변경과 수용 기준

- `scripts/external_research_usage_v9_acceptance.py`가 working NORMAL/INCOMPLETE, Eclipse NORMAL/INCOMPLETE를 순서대로 각 1회 실행한다. 공통 OS 파일 잠금으로 이 실행기의 다른 인스턴스를 즉시 거부한다. 다른 프로그램의 부하는 통제하지 않는다.
- 두 실행기 바이트가 같아야 하며 SDK190 인덱스의 기존 SHA/digest를 그대로 사용한다. frozen·authority·Consumer·Driver·Session·Lease·transport를 수정하거나 대체하지 않는다. SDK마다 기존 전체 fresh 검사를 수행한다. 캐시/검증 생략/시계 초기화/제한 변경은 없다.
- NORMAL은 DISPATCHED16/RECEIVED16/TURN_FINISHED11 및 합성 예약1.37, lifecycle COMPLETE_SYNTHETIC을 요구한다. INCOMPLETE는 1/0/0 및 합성 예약0.02, 중단을 요구한다. 이는 메모리 journal 값이며 실제 예약은0이다.
- 각 실행은 새 UUID와 배타적 시작/결과 파일을 쓴다. 최초 실패 후 후속 case/checkout을 실행하지 않고 재시도·기존 증거 덮어쓰기·이어서 실행하지 않는다. 실패 시 제한된 phase/완료 수/성공 gate 표본만 보존한다. 원문 요청·응답·예외 메시지는 기록하지 않는다.
- 자식은 기존 테스트의 socket/process/registry 접근 차단 audit를 설치하고 exact memory SyntheticSession을 호출한다. 전체 인수에서는 proof mock 없이 실제 디스크 검증과 실제 monotonic 공유20초를 사용한다. 합성 lease rate만 기존 방식대로 전진한다.

## 해석의 한계

순차 실행은 두 checkout의 이 실행기끼리 무결성 검증을 겹치지 않게 한다. 이전 실패의 원인이 동시 실행이었다고 확정하거나 다른 환경의 20초 안정성을 보장하지 않는다. 한 번의 새 통과는 해당 실행의 11턴 완료 증거다. 실제 OpenAI/TMDB/DB/비밀/청구 조회·읽기/유료 claim·예약은 수행하지 않는다.

Java 제품 HTTP/JWT/H2와 V9 per-SDK gate의 연결은 별도 미완료 기능이다. 운영 Grant/Session·독립 준비/검토/승인·실제 provider 성공도 미검증이다. 과거 확인0.95/미정산0.89/청구UNKNOWN, currentSpendVerified=false, 추가 사용/전체 반영UNVERIFIED, humanReview=PENDING을 유지한다.

검사 결과와 동기화 증거는 `target/external-research-usage-v9-acceptance-work-20261205`에, 새 합성 시도는 `target/external-research-usage-v9-acceptance/<UUID>`에 기록한다. 최신 실제 결과는 AI_PROGRESS.md에 기재한다. 기존 실패/합성/실제 증거와 준비 봉인은 보존한다.
