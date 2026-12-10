# 사용량 진단 오프라인 전송 경계·기록 수명

2026-12-03 KST. `DISABLED_MEMORY_ONLY_NOT_LIVE_INTEGRATION`.
[순수 진단기](AI_USAGE_CONTRACT_DIAGNOSTICS_2026-12-03.md)의 다음 단일 기능이다. 실제 Session/유료 원장·registry-v1/v2/v3·기존 준비/실제 증거를 변경하지 않는다. 신규 유료/읽기 승인·계획·claim/예약·비밀 조회·외부/서비스DB 접근은 없다.

## 구현과 판정 범위

`scripts/external_usage_offline_boundary.py`의 `OfflineBoundary(enabled=True).receive(MemoryReply(bytes), {'max_output_tokens': 544}, 'CLASSIFY')`만 명시적으로 메모리 모의를 수행한다. 기본은 비활성이고, 직접 실행은 비활성 상태만 출력한다. MemoryReply 정확한 타입/단일 사용만 허용하며 실제 HTTP factory/transport/credential/질문 입력을 받지 않는다. HTTP는 기존 OfflineHttpTransport와 순수 메모리 연결을 사용한다. SDK 요청 본문은 합성 `b'{}'`이고 요청 최대값16..800/CLASSIFY·WEB은 합성 메타데이터다. wire_request나 과거 요청 wire의 캡처/재구성을 수행하지 않는다.

별도 `_receive`는 frozen `external_transport_diagnostics.receive`의 처리 순서를 유지한다. 차이는 기존 `B.usage → 요청 출력 한도` 쌍을 이전 진단기의 `validate(..., observation=...)`로 호출하는 부분이다. frozen 파일/호출자를 수정하거나 전역 monkeypatch하지 않는다. AST 회귀가 이 교체 외의 처리 변경을 차단하고, 합성21경로에서 반환/예외 타입·고정 args/기존 진단 행을 대조한다. 사용량 판정 권위는 여전히 frozen이며 새 진단이 검사를 재실행하지 않는다.

순서는 HTTP/body → JSON → **기존 안전 사용량 투영·행 확인** → frozen usage/요청 최대 → **기존 전송 진단 행 확인** → 호출자 종료/새 진단이다. 예를 들어 `status=incomplete, usage=null`은 앞선 `.items()`에서 중단되므로 새 usage 거부 진단0이다. 그런 실패를 status 거부로 추정하지 않는다. 원본21경로의17거부 중16개만 새 사용량 진단 대상이고, 나머지1개는 앞선 투영 실패다. 합계 불일치는 뒤 Lease 책임이므로 receive가 새로 거부하지 않는다. 새 경계는 실제 Lease의 총량·예약·RECEIVED/원격 상태를 구현하거나 인증하지 않는다.

## 기록 수명

- 메모리 `_CallLease`는 receive에 필요한 mutex/stopped/event 인터페이스만 제공하며 파일·claim·예약·fsync가 없다. 기존 행은 마지막 호출의 최대2개만 보관한다. 성공 시 새 거부 진단0이며 다음 독립 메모리 호출을 허용한다.
- 첫 호출 거부 시 scope를 먼저 영구 중단한 뒤 새 진단을 최대1행 기록한다. 이벤트 단계는 `USAGE_CONTRACT_DIAGNOSTIC_OFFLINE_V1`, 내부 계약 단계는 `contractStage`로 구분한다. 나머지 필드는 이전 안전 진단의 bounded enum/정수만이다. 본문/질문/검색어/URL/임의 키·값/예외 메시지·args/비밀을 기록하지 않는다.
- caller thread·활성 invocation token 소유자만 기존 행/새 행을 추가할 수 있다. worker는 메모리 HTTP만 수행한다. stop/busy/중복/다른 thread/stale token/늦은 결과는 새 행과 다음 전송을 만들 수 없다. snapshot은 독립 복사본이다.
- timeout/HTTP/JSON/앞선 투영 실패는 새 usage 진단0이고 terminal stop이다. timeout 뒤 worker 완료는 봉인된 전송 진단과 행을 바꾸지 않는다. 권위 검사 중 또는 기존 전송 행 확인 뒤 동시 stop도 새 진단을 막는다.
- 기존 전송 행 기록이 실패하거나 기록됐어도 확인 반환에 실패하면 새 진단을 추가하지 않는다. 새 행 기록이 쓰기 전/후 실패해도 scope는 닫힌 채이며 원래 receive 예외를 유지하고 재기록/재시도하지 않는다. 이는 **메모리 append 모의 검증**이며 실제 디스크 원자성/fsync나 운영 원장 결합의 인증이 아니다.
- observation 생성/투영/시작/snapshot 실패가 frozen 결과·예외를 교체하지 않는다. 투영 실패는 UNAVAILABLE, 관측 자체 불가면 새 행0이다. 32항목 관측 한도는 이전 모듈 그대로이며 frozen acceptance를 바꾸지 않는다.

## 검사와 보존

신규 `test_external_usage_offline_boundary.py` **20개**: 기존21경로·앞선 투영 실패·caller 단일 권위 호출/행 순서·PASS 결과 객체 동일성·기본 비활성/실제 transport 불허·HTTP/JSON/OS 오류·첫 거부 종료·timeout/늦은 worker·전송 중/검사 중/행 확인 후 stop·기존/신규 기록 전후 실패·관측 생성/투영/snapshot 실패·busy/foreign/stale/duplicate·응답 공유 경쟁·WEB/출력 한도·합계 책임 위치·서비스/파일/환경 접근 없는 모의를 검증한다. 기존70을 합쳐 총90개이며 socket/winreg/subprocess/os.system audit 차단하에 실행한다.

실행 명령:

```text
python -B -m unittest discover -s scripts -p test_external_usage_offline_boundary.py -v
python -B target/external-usage-boundary-offline-20261203/run_offline.py
```

초기18검사 중5실패는 이벤트/계약 양쪽 `stage` 이름 충돌로 새 행이 저장되지 않는 결함이었다. `contractStage` 분리 후20검사와 전체90으로 재검증했다. 이전 테스트 파일/진단기/frozen을 수정하지 않는다. source/Eclipse 각각의 최종 결과·선택4파일 동기화·백업/해시·기존 증거 보존은 [AI_PROGRESS](AI_PROGRESS.md)와 새 target 폴더의 baseline/regression/sync-receipt/final-verification으로 구분한다. 과거 분석/진단 target 기록은 덮어쓰지 않는다.

실제 A1 첫 원인/status는 여전히 UNKNOWN이며 한도544와 incomplete/max_output_tokens를 동일시하지 않는다. 과거 확인 누적$0.95·미정산 예약$0.87·실제 청구UNKNOWN/humanReview=PENDING을 유지한다. 청구 재질문/조회·실제 OpenAI/TMDB/원문/서비스DB/비밀 조회·새 실제 claim/예약0. 전체 Java/Maven/실제 제공자 검사는 이번 범위 밖이다. 사용자 계정/키/청구 확인/백엔드 재시작은 필요 없고, 동기화 후 Eclipse F5만 필요하다.
