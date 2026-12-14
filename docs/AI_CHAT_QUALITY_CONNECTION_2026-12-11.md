# 최소 연결 검사와 소규모 평가 — 2026-12-11

사용자가 설명한 $5 충전/API 연결은 실제 잔액·모델/count 접근·count 과금의 독립 검증이 아니다. 2026-12-11 사용자가 count 과금 미확인을 보존한 소액 연결 검사 후 기존 평가로 진행하는 범위를 승인했다. 이 기록은 이전 준비 양식을 실제 승인으로 승격하거나 사용자 신원을 암호학적으로 인증하는 문서가 아니다. 신뢰한 실행자가 이번 대화의 실제 승인에 연결된 별도 session-consent SHA를 공급한다.

기존 제공자 평가 실행기에 두 경로를 둔다. 과금 VERIFIED인 기존 계약은 유지한다. count 과금 UNKNOWN인 새 경로는 명시적 countBillingRiskAccepted=true, 현재 계획에 고정한 실제 연결 성공 receipt SHA, 확인된 모델 접근과 최신 공개 가격이 모두 있어야 한다. boolean/type·만료·전체 소스/컴파일/증거 핀과 공통 중복 잠금을 유지한다. 계정 잔액·count 별도 과금·실청구는 UNKNOWN이며 성공해도 무료/실청구 상한 보장으로 표현하지 않는다.

새 chat_quality_connection.py는 기본 실행이 비활성이다. 승인된 작업본에서만 count 1회/생성 1회를 순서대로 수행한다. 고정 HTTPS api.openai.com:443, 공개 입력 `Reply with exactly OK.`, gpt-6-luna/default/store=false/reasoning none·출력128·입력1024를 사용한다. SDK 평가와 분리한 표준 HTTPS 클라이언트이며 proxy/redirect/retry/도구/대화/서비스DB를 사용하지 않는다. count 오류·초과 시 생성0, 생성 오류/출력/모델/tier/usage 불일치 시 후속 평가0이다. count3초/생성20초·프로토콜30초와 부모 프로세스60초 제한을 둔다. 부모 제한에는 새 고정 릴리스 읽기 전용 검토가 포함된다.

키는 외부 승인 핀/현재 소스 검증과 force+CREATE_NEW 공통 실행 잠금 후 서버 환경에서만 사용한다. Python 실행기에는 필요한 시스템 변수와 확인한 Git 디렉터리 PATH만 전달하며, 무키 실제 자식 프로세스로 Git 검토가 가능한지도 검사한다. 값/헤더/예외 원문/원격 오류 body를 출력·기록하지 않는다. 단계별 원자 배타 파일·fsync·순번/SHA 체인으로 예약/시도/완료/실패/결과불명을 보존한다. 중간 종료·불명·누락·변조를 읽기 전용으로 확인하고 자동 재전송/예약 해제를 하지 않는다. 파일 fsync는 Windows 디렉터리 전원 장애·호스트/적대적 ABA 무결성 인증이 아니다.

연결 보수 예약은 (1024×$0.25+128×$0.50)/1M×1.10=$0.00035200, 기존3사례/4턴 생성 예약 최대$0.05289680과 합계$0.05324880이다. 통합 제안 예산$0.20 아래이며 count 과금은 계산 불명이다. 전체 승인 범위는 연결 count1/생성1 + 평가 count최대9/생성최대9, 각각 한 번/재시도0이다. 실패 후 새 승인/자동 조정·질문/오라클 변경·재실행을 하지 않는다. 실제 제공자 결과가 제품의 엄격한 계약을 충족하지 못하면 실패 원본을 보존하고 중단한다.

OpenAI Docs의 [Standard 가격표](https://developers.openai.com/api/docs/pricing.md), [모델](https://developers.openai.com/api/docs/models/gpt-6-luna), [count 계약](https://developers.openai.com/api/docs/guides/token-counting.md)을 이번 실행 전에 확인한다. 단가 확인/승인/증거 핀이24시간을 넘거나 소스가 바뀌면 재검증한다. 단가 입력$0.10/출력$0.50(1M)와 보수 입력$0.25/완충1.10을 유지한다. 실제 결과·호출 수·실행 경로·SHA·검사/동기화 결과는 AI_PROGRESS 첫 기록과 docs/evaluation/chat-quality-connection-result-v1.json을 따른다. 모의 성공은 실제 접근·의미 품질 통과가 아니며 사람 판정 PENDING은 별도로 남는다.
