# 고정 v2 재검증 증거 어댑터

12-01 23:59 공개 재검증과 실제 계정 인증 기록을 별도 유료 진입 가드에 연결한다. 이번 변경은 실행 준비이며 유료 승인·전체 품질 인증이 아니다. 기존 driver 8소스/226바이트코드, 허용된 과거 2경로, 과거 보고서의 `paidAdapterImplemented=false`는 그대로 보존한다.

## 고정 입력과 실행 조건

- 어댑터: `scripts/external_integration_v2_evidence_adapter.py`; 비공개 환경 전달: `scripts/run_external_integration_v2_evidence.ps1`.
- 새 준비: `target/external-integration-v2-evidence-adapter-20261202/prepared-v2.json`. 최초 준비 후 변경·재핀 거부. 어댑터/검사/wrapper/기존 환경 helper/이 문서를 핀으로 고정한다. 첫 prepared-v1.json은 Eclipse 합성 검사의 작업본 target 의존성을 발견한 시점의 기록으로 보존하고 더 이상 진입에서 사용하지 않는다. 수정된 검사는 운영 증거 없이 합성 자료만 생성한다. 두 버전 모두 유료 승인·예약을 생성하지 않았다.
- 정확히 `target/external-v2-revalidation-20261201`의 준비·종합 보고서와 `target/external-v2-account-recheck-20261201/live/report.json`의 검토한 SHA256만 수용한다. 임의 경로·새 보고서 복사·시각 갱신을 허용하지 않는다. 기존 감사의 의존 파일 전체 핀, 원문 3개, GET 영수증 4개를 다시 확인한다. 고정 원문의 TV261145/내부영화352·1154154 판정은 재검증 당시 관측에 한정한다.
- 신선도는 초기/최종 DB, 공개 수집·종합 시각, 각 작품 수집·GET 예약 시각 모두 30분으로 제한한다. 가장 이른 증거 경계는 **2026-12-02 00:28:59 KST**. 만료되면 자동 조회 없이 중단한다. `--check`는 무결성 검사이며 신선도 인증이 아니다.
- 실제 계정 인증 증거는 ID16/17만 수용한다. 실제 타인 소유 신규방 격리와 저장 재조회는 유료 고정 드라이버 실행 중 검사할 사항이며 기존 비존재방404로 대체하지 않는다.
- 새 승인 scope는 `EXTERNAL_INTEGRATION_FIXED_11_V2_EVIDENCE_V1`. 기존 공통 승인 필드/5개 READY 조건·30분 승인 유효기간·엄격한 예산 검사를 재사용한다. 추가 필드는 `adapterManifestSha256`, `driverManifestSha256`, `accountEvidenceSha256`, `readinessDirectory`, `accountIds`. sourceManifestSha256은 감사 prepared.json, readinessSha256은 감사 live/readiness.json에 연결한다. 임의 추가 필드도 거부한다.
- 명시적 유료 실행 요청과 최신 요금/예산·원문 접근·실행 산출물/연결 조건 확인 후에만 실제 승인 파일을 만든다. 이번 작업에서는 승인 파일을 만들지 않는다.

## 기존 실행·비용 정책 유지

고정 11턴, SDK16회(분류11/웹5), 최대 예약 $1.37/신규 할당 $1.50, 제품 TMDB 최대33GET, 공식페이지4/리뷰URL15, 턴20초·실행15분·분당6회 등 기존 정책을 재사용한다. 사용자 확인 기준 누적 $0.94/잔여 $4.06, 신규 $1.50 할당 후 $2.56이며 기준 이후 변경·미확정 예약은 실행 직전에 별도 확인한다. 과거 평가의 보수적 예약 합계를 현재 실제 청구액에 중복 가산하지 않는다.

유료 잠금은 기존 `target/external-integration-authorized-v1` 하나만 사용한다. 어떤 버전의 선점도 다른 버전을 차단한다. 새 디렉터리에 유료 슬롯을 만들거나 실패 후 재개하지 않는다. 새 binding 파일은 승인·구/신 manifest 해시를 기록한다.

frozen Java `ExternalIntegrationV2DriverCheck`와 bridge/ledger를 재사용한다. Maven 재컴파일 뒤 Java handshake에서 새 승인/증거 및 기존 소스·바이트코드 핀을 다시 확인한다. provider 키는 Python broker에만 전달하고 Java 자식 환경에서는 제거한다. 계정/JWT는 기존 로컬 설정을 비공개로 전달하고 부모 환경은 복원한다. helper는 `-CheckOnly`로만 호출하며 기존 서버를 시작하지 않는다. 실제 키 값·길이·해시를 기록하지 않는다.

## 안전한 점검 명령

작업본에서 `python -B scripts/external_integration_v2_evidence_adapter.py --prepare`, `--check`, `--readiness`를 각각 사용한다. 인자 없는 Python/PS 실행은 비활성이다. `--validate-approval <path>`는 승인·증거만 검사하고 키 조회·예약을 하지 않는다. `--live`는 항상 거부한다. 실제 유료 실행용 `-ApprovalPath`는 검토·명시적 승인 전 사용하지 않는다.

새 Python 합성 검사는 증거/영수증 변조, 만료, 예산/승인 필드 누락, 계정·버전 바인딩, 공통 유료 잠금, handshake 재검사, 자식 환경 키 제거, 실패 후 중단을 확인한다. 합성 검사의 통과는 실제 원문 지지·SDK 성공·청구액 검증을 뜻하지 않는다. Eclipse에는 소스/검사/문서만 선택 동기화하며 실행 증거와 승인/paid 슬롯은 복사하지 않는다.
