# Compact 공개 개발평가 1회 실행·부분 결과 분석 — 2026-11-29

**전체 17요청 평가는 완료되지 않았다.** 준비된 SEMANTIC_BOUNDARY_LIVE_V1을 한 번 실행했으며 D03의 5요청/19후보 선언 검증 후, 6번째 D06-B01에서 20초 deadline이 초과되어 중단됐다. 11요청/38후보는 미시도이고, timeout4후보를 합쳐 42후보가 미검증이다. 자동 재시도·예약 환급·이어 실행·새 유료 실행은 하지 않았다.

## 실행과 원장

사용자가 전용 키 설정을 완료한 뒤 Windows 사용자 환경에서 런타임으로만 전달했다. 키 값·길이·hash를 출력하거나 파일에 기록하지 않았다. 기존 launcher `scripts/run_semantic_boundary_live.ps1 -Run`을 사용했으며 실행기·정책·고정 compact 요청·출력4096/요청20초/전체420초/가격 만료시각을 변경하지 않았다.

고정계획 SHA e71064dc226f9910abca6149aa2ae023170b11039dbfb2e76e21ea582e4ac83e와 양쪽checkout, 입력82파일, 기존 유료12파일, 누적 예산을 확인했다. 2026-11-29 실행 전 공식 [Standard 가격](https://developers.openai.com/api/docs/pricing.md)과 [GPT-6 Luna](https://developers.openai.com/api/docs/models/gpt-6-luna)를 재확인했고 기존 보수 예약 단가/24시간 유효기간 안에서 실행했다. 새 전체 최대예약 $0.480800650/누적 최대 $2.474872750≤기존승인 $3 계획이었다.

| 실제 기록 항목 | 결과 |
|---|---:|
| 로컬 전송 시도 / 예약 | 6 / 6 |
| 전체 선언 검증 완료 요청 | 5 / 17 |
| 전체 선언 검증 후보 | 19 / 61 |
| timeout 요청 / 후보 | 1 / 4 |
| 미시도 요청 / 후보 | 11 / 38 |
| usage 알려진 요청 / 불명 요청 | 5 / 1 |
| 이번 보수 예약액 | $0.171149550 |
| 기존 포함 누적 보수 예약액 | $2.165221650 |
| 실제 청구액 | UNKNOWN |

알려진 5요청의 usage 합계는 input33,016/cached0/output12,345/reasoning5,333이다. reasoning은 output에 이미 포함되므로 다시 더하지 않는다. 이 합계는 timeout 요청을 포함하지 않는다. 알려진 output은 요청별 2,321/2,744/2,233/3,095/1,952토큰으로 모두4096 이내였다. 이는 완료된5요청의 관측일 뿐 전체17요청에서 충분하다는 증거가 아니다. 토큰 합계·보수 예약액을 실청구액으로 바꾸어 주장하지 않는다.

원장은 작업본 `target/semantic-boundary-live-20261129/paid` 단일 경로에 보존했다. raw journal SHA **4a9c92da7a70b6824c89ad17f6ecb08ea5014101e2fbd3fa9e881145ba3a5d6c**, result SHA **5e029ac31e1954d35bb39651e1ecb3429f159327c405efee7f7020482ed6c14b**다. timeout 예약은 결과 불명으로 유지하며 원격 취소 완료/실제 처리 완료를 보증하지 않는다. 기존 `--prepare`도 시작된 원장을 감지해 재진입을 거부한다.

## 선언 분석과 의미상 한계

검증된 후보는 모두 D03 질문 **“가수가 되는 꿈과 가족의 기대 사이에서 고민하는 영화가 보고 싶어.”**에 속한다. 19전체/19그룹이 INSUFFICIENT_EVIDENCE, 해석CLEAR/잔여의미RESOLVED/scopeUNCERTAIN으로 선언됐다. specificity는19모두 REQUIRED/UNKNOWN, temporalAndSpatialScope는19모두 NOT_REQUIRED/NOT_APPLICABLE이다. familyContext SUPPORTED5/UNKNOWN14, relationship과centrality는 각각SUPPORTED1/UNKNOWN18이다.

현재 가시 자료와 새 응답을 대조한 Codex 관찰이며 독립 정답이 아니다:

- ID41 「코코」는 뮤지션 지망과 가족의 음악 금기를 인용했다. 모델은 관계/가족 맥락/중심성을 지지하면서, 뮤지션이 곧 가수라는 좁은 조건을 입증하지 못한다고 선언했다. “뮤지션→가수” 구체성 경계가 이번 응답에서 드러난 사례다. 작품 기억으로 부족한 근거를 보충하거나 gold로 확정하지 않는다.
- ID127 「오만과 편견」,295 「마더」,95 「슈렉2」,386 「하트랜드」 등은 가족 맥락이 있어도 요청의 가수 지망/그와 연결된 고민을 별도로 확인하지 못한다고 응답했다. 가족 등장이나 가수 등장만으로 전체 지지를 선언하지 않았다.
- 다른 줄거리 초점만으로 CONTRADICTED를 선언한 응답은 관측되지 않았다. 그러나 이번 완료분은 한 질문뿐이므로 동일범위 반증·상호성·모호한 질문 등 전체7경계군을 실제 검증했다고 볼 수 없다.

원문의미 함의·필수차원 적용여부·지원 자기선언의 정답성을 자동으로 인증하지 않는다. 사람0/2·의미UNJUDGED·accuracy=null·wholeRequestVerified/applicationEligible/meaningCertified=false를 유지한다. 이전 AI 반환본/모델 판정을 정답으로 사용하거나 이번과의 정확도 개선을 계산하지 않았다. heldout24·과거 주석·이전 유료 본문은 hash만 확인했고 파싱/실행하지 않았다. 서비스DB/제품 코드/React/제품 응답에 연결하지 않았다.

## 검증·관측 범위

새 `scripts/analyze_semantic_boundary_live.py`는 기본 비활성/무키조회/무통신 도구다. `--analyze`에서 새 원문을 불변 보관한 후 HEADER/START/RESERVE/RESULT/END의 순서·hashchain·고정계획/예약합계·usage·정수와bool구분·원본응답hash·전체선언재검사·최종보고서 일치를 확인한다. 분석 전후 파일이 같아야 결과를 보관한다. 이는 로컬 기록 일관성 검사이며 독립 HTTP/청구 증명은 아니다. 분석은 시간 만료 후에도 읽기만 가능하도록 실제 호출용 가격 시계를 조작하지 않고 원래 고정 입력을 재구성한다.

실제 새 원문7파일(journal/result/응답5개)을 먼저 불변 보관했고 manifest SHA **278180c04c3d9d364e94d3f90d163d64d156ae1abb3feb9e326ee3dd09ec50b0**의 run 디렉터리 아래 분석을 저장했다. 기존 원장/준비 영수증은 덮어쓰지 않았다. 새 분석기15검사는 소유 합성 원장을 사용하며 이번 실제 응답을 정답으로 쓰지 않는다. 작업본/Eclipse 각각 **Python113 PASS**(새분석15+기존98), 실패/오류/skip0이다. 새분석모듈과 compact/adapter/경계/AI비교/사람비교/패킷6모듈을 묶어 실행했다. 실제 평가 전 원장 부재를 전제로 하는 기존live20모듈은 이번 전체회귀 대상에서 제외했다(앞선 준비 세션의118PASS는 이전 기록이다). Java변경이 없어 Maven은 재실행하지 않았다. 기본CLI는 무파싱/무통신이고 실제 결과 분석은 원격 호출 없이 통과했다.

Eclipse에서 독립 재계산한 analysis와manifest는 바이트 일치하며 analysis SHA **1bba1777ff1006845365a52ec904eccf591869adc039b304a2e2fa7f8596b8ec**다. 선택5파일을 동기화하고 기존문서2개를 Eclipse `target/semantic-boundary-live-analysis-sync-20261129/before`에 백업했다. 사전기록영역의 무관 작업본357/Eclipse354파일, 기존유료12파일, 앞선 준비영수증/양쪽고정계획은 보존 확인했다. 실제 유료 원장은 Eclipse에 복제하지 않았다. `--prepare` 재진입도 ALREADY_STARTED_REVIEW_REQUIRED/keyRead=false/providerCalls=0으로 거부됐다. 최종 영수증은 `target/semantic-boundary-live-analysis-20261129/verification.json`이다.

완료5응답은 model/tier/usage/정확schema응답/ID/snapshot/전체선언 검사를 통과했다. provider schema 수용은 이5요청의 결과로만 확인한다. 타임아웃 시 원문 응답/usage가 없어 생성 길이 부족인지, TLS·전송·모델 생성·decode·Python후검사 지연인지 특정할 수 없다. 20초는 전송부터decode/선언검사까지 작업 단위에 적용된다. 구간별 latency/P95/원격 취소완료를 새로 측정했다고 주장하지 않는다.

다음 단일 작업은 **타임아웃 구간별 관측과 거부/미완료 응답 메타데이터 보존을 갖춘 별도 기본비활성 재평가 준비**다. 현재 stopped원장/계획/프로토콜을 보존하고 결과불명 예약을 포함한 새 누적예산을 사용한다. 단순 deadline/출력상한 증가나 현재 원장 이어 실행은 하지 않는다. 새 실제 유료 실행은 다음 명시적 요청 전 자동 시작하지 않는다. 이번 test-only Python/문서 변경은 Eclipse F5만 필요하고 앱/백엔드/IDE는 재시작하지 않았다.
