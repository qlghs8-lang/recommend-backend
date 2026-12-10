# V9 full-fresh 오프라인 실행 안정화

기존 frozen 판정, 원래 hash 재계산, 6초 proof deadline, 공유20초/WEB5초 reserve/전체900초와 단일 소비를 유지한다. frozen 검증기·연결/driver·이전 준비/실제 증거를 수정하지 않는다.

별도 기본 비활성 worker 범위는 표시된 신규 공개 fixture에만 적용된다. Windows 현재 프로세스가 NORMAL일 때만 ABOVE_NORMAL로 일시 변경하고 정상/예외 종료 시 원래 값으로 복구·대조한다. 임의 PID/다른 프로세스/전역 설정을 변경하는 API가 없다. canonical/Eclipse 실제 root·누락/변조 marker·다른 우선순위·truthy enable은 거부한다. 실제 실행 진입점·비밀 조회·claim 발급·네트워크 기능을 제공하지 않는다.

이것은 해시 캐시, proof 반환값 대체, clock/deadline 변경이나 검증 생략이 아니다. 원래 Grant/Session→Java driver 전체 경로와 frozen 판정을 그대로 호출한다. 새 worker는 가짜 기록·메모리 provider·loopback/H2에만 사용한다. 처리량/실제 provider/cold·외부 부하별 안정성을 보장하지 않는다.

초기 read-only 비교에서 Python3.13/3.14 모두 단독 원래 검증3회가 통과했고 3.13의 속도 우위를 확인하지 못했다. 런타임 교체/설치 없이 기존3.14를 사용한다. cProfile 측정은 원인 탐색용이며 deadline 인수 통과 자료로 사용하지 않는다. 실행 결과·한계는 최신 AI_PROGRESS 및 새 target/external-research-usage-v9-proof-stability-20261206에 기록한다.

실제 OpenAI/TMDB/원문/서비스DB/계정/비밀/청구 조회, 새 실제 승인/claim/예약/유료 실행은 제외한다. 과거 확인0.95/미정산0.89/청구UNKNOWN 및 humanReview=PENDING을 유지한다.
