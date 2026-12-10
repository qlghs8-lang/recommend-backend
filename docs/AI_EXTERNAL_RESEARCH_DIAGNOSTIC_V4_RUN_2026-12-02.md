# V4 실제 통합 검증 — A4 분류 계약 불일치로 중단

2026-12-02 KST. `EXTERNAL_RESEARCH_DIAGNOSTIC_V4` / `STOPPED_A4_CLASSIFICATION_MISMATCH_NO_RETRY`.

사용자가 읽기 갱신과 유료 1회를 새로 승인했다. 잔여 $4.05·추가 사용/처리 중 없음이라는 답변을 21:33:38 KST에 수신했고, 기존 사용자 산식 $5−$4.05로 확인 누적 $0.95를 기록했다. 이 시각은 답변 수신 시각이며 대시보드의 독립적인 집계 시각이 아니다. 이전 미정산 예약 $0.56과 신규 할당 $1.50을 포함한 실행 전 검토 합계는 $3.01≤$5였다.

[고정 계획](AI_EXTERNAL_RESEARCH_DIAGNOSTIC_PLAN_2026-12-02.md)·[V4 구현](AI_EXTERNAL_RESEARCH_DIAGNOSTIC_V4_2026-12-02.md)·양쪽 `prepared-v2.json`과 새 승인/읽기 증거를 결합했다. 기존 consumed-v1은 그대로 보존했고, 승인한 registry-v2 후계와 V4 실행 슬롯을 각각 한 번 소비했다. 실패 후 재시도·재개·잠금 삭제·다른 경로 실행은 없었다.

## 실제 결과

사전 갱신은 PASS다. 고정 TMDB4 GET으로 TV261145/MOVIE1154154/동명 TV236956을 확인했고, 공개 SQL READ ONLY2배치의 카탈로그/매핑/schema가 일치했다. 계정16/17의 HTTP5회는 로그인200×2·없는방GET404×2·무인증GET401, 서명 JWT/계정 ID 대조를 통과했다. 이 단계의 OpenAI 호출·대화 저장은 0이다.

| 순서 | 시나리오 | 관측 결과 |
| --- | --- | --- |
| 1 | A1 외부 TV 제목 | PASS — TV261145, 외부 참조1/내부 카드0, 저장·소유자 재조회·JDBC 대조 |
| 2 | A3 외부 관람평 | 구조적 경로/저장 PASS, 원문 판정 `SAFE_ABSTENTION` |
| 3 | A4 외부 TV 화제성 | 분류 응답 수신 후 `OPERATION_FIELDS`로 STOP, 웹 미발송 |
| 4 | A2 외부 TV 한국 OTT | NOT_RUN |
| 5 | A5 혼합 목적 안내 | NOT_RUN |
| 6 | B1 내부 영화 제목 | NOT_RUN |
| 7 | B3 내부 영화 극장 흥행 | NOT_RUN |
| 8 | B2 내부 영화 한국 OTT | NOT_RUN |
| 9 | B4 내부 영화 출연진 | NOT_RUN |
| 10 | C1 빈 방 참조 확인 | NOT_RUN |
| 11 | D1 카탈로그 우선/동명 구분 | NOT_RUN |

A3 웹은 HTTP200·완료 사용량·과금 검색1을 확보했다. 표시 답변은 TMDB 메타데이터와 “작품·기간·출처를 함께 확인할 수 있는 보조자료가 부족해 요약을 표시하지 않았어요”라는 안내였다. 관람평 키워드·평가 인용·관객 합의·관람평 출처 URL은 제시하지 않았다. 표시 내용을 검토한 뒤 긍정 주장 없는 안전 안내로 판정하고, 원장의 정확한 transcriptSha256에 빈 evidence와 review를 결합해 마지막에 게시했다. 원문 확보/관람평 요약 품질 성공으로 계산하지 않으며 `humanReview=PENDING`이다. 원문 URL 열람은 0회다.

A4는 HTTP200, `status=completed`, 사용량 검증 뒤 분류 계약에서 거부됐다. 안전 진단은 `field=operation / observedType=NULL / observedEnum=NOT_APPLICABLE / reason=OPERATION_FIELDS`다. 이 투영만으로 원응답의 누락과 명시적 null을 구분하지 않으며, 모델이 그렇게 출력한 이유도 단정하지 않는다. 이번 중단은 관측된 분류 계약 불일치이며 전송 타임아웃으로 보고하지 않는다. 과거 V3의 UNKNOWN 원인은 여전히 미확정이다.

계정16 소유 신규 방 A31/B32/C33/D34를 만들었다. A1/A3의 응답·저장·소유자 API 재조회와 JDBC 본문/참조/소유권 대조가 통과했다. 실행기의 `finally`가 **이번 신규 방만** 조회한 실제 최종 저장 관측은 A4메시지/B0/C0/D0, 합계4메시지다. A4의 성공 저장 파일은 없고 최종 A방 수는 A1/A3 두 쌍과 일치한다. 기존 개인 대화는 조회하지 않았고 별도 사후 SQL 배치를 추가하지 않았다.

11턴 뒤 예정된 신규방 비소유자 GET/POST404·무인증 POST401·SDK 증가0·22메시지·Content352 최종 불변 검사는 NOT_RUN이다. 사전 계정 검사와 이를 혼동하지 않는다. 별도 JVM은 종료됐으며 사용자 백엔드를 켤 필요가 없다.

## 호출·진단·예산

| 항목 | 실제 관측 |
| --- | --- |
| OpenAI 발송/수신 | 분류3 + 웹1 = 4요청, 모두 완료 사용량 확보, 재시도0 |
| 알려진 사용량 | 입력26,172 / 출력1,361 / 합계27,533토큰, 과금 검색1 |
| HTTP 안전 진단 | 4회 모두 HTTP200·USAGE·RETURNED·error NONE |
| A3 웹 시간 | 배정10,875ms / 경과7,366ms / 잔여3,509ms |
| 신규 내부 예약 | 분류 $0.02×3 + 웹 $0.23 = **$0.29**, 정산 전 유지 |
| 이전+신규 미정산 예약 | $0.56+$0.29=**$0.85** |
| 확인 누적+예약 보수 합계 | $0.95+$0.85=**$1.80**, 실제 청구액 아님 |
| 실행 후 실제 청구액 | UNKNOWN; 자동 예약 감액/환급 없음 |
| TMDB | 사전4 + 제품3 = 신규7 GET, 이 통합 흐름 기존32와 합계39 |
| 공식 제목 GET / 수동 원문 URL | 0 / 0 |
| 사후 추가 SQL 배치 | 0; 승인 실행기 finally의 신규방 수 관측과 구분 |

공식 [요금](https://developers.openai.com/api/docs/pricing.md)과 [모델 문서](https://developers.openai.com/api/docs/models/gpt-6-luna.md)를 실행 직전에 실제 열람했다. Standard 요금과 컨텍스트 상한은 고정 계획과 일치했다. 위 예약은 청구액이나 전체 프로젝트 사용량의 인증이 아니다.

## 검증·보존과 다음 작업

실제 Maven `ExternalResearchDiagnosticV4Check` 실행은 tests2/errors1/skipped1/failures0이며 통합 실행 실패다. 다른 모드용 테스트1은 skip됐다. 준비 단계의 양쪽 Python161/Java12 PASS를 이번 실제 통합 PASS로 대체하지 않는다. 이번 세션은 실행/분석/문서만 수행해 모의 회귀 테스트를 반복하지 않았다.

원장38행의 sequence/previousSha256 체인을 검증했다. 실제 paid13파일·registry1파일·읽기20파일의 exact 집합/SHA와 새 승인/분석은 `target/external-research-diagnostic-v4-authorized-20261202`에 보관한다. 과거63핀·부모 exact43·미승인 준비v1 두 개·양쪽 준비v2와 실행 소스/bytecode, 로컬 설정/Java 보존 및 문서2개 선택 동기화 결과는 같은 폴더 `final-verification.json`을 따른다. Eclipse 덮어쓰기 원본은 실행 프로젝트의 `target/external-research-diagnostic-v4-authorized-sync-20261202/before`에 백업한다.

다음 단일 기능은 **추가 호출 없이 A4 후속 분류의 실제 문맥/서버 참조와 지침 계약을 오프라인 분석하고 회귀 사례를 설계하는 것**이다. 현재 승인 슬롯은 소비됐다. 제품/모델/한도/기존 frozen 실행기를 이번 세션에서 수정하지 않으며, 실제 재검증은 별도 구체적 결과 검토와 새 승인 대상이다. 지금 사용자에게 계정/키 재설정·결제·서버 실행은 필요하지 않다. 문서를 보려면 Eclipse F5만 하면 된다.
