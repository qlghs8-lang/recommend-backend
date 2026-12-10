# V9 동결 클래스 집합 조사와 격리 복구 리허설

기본 비활성 `external_research_usage_v9_proof_recovery.py`는 기존 V8 전체 index의 고정 digest를 확인한 뒤 현재 파일과 생성 클래스 집합을 조사한다. 원래 index/권위/제품/설정/bytecode는 변경하지 않는다. 새 CLI도 비활성이며 provider·DB·비밀 조회나 유료 기능은 없다.

`inspect(enabled=True)`는 3940개의 원래 leaf SHA와 모든 exact group을 확인한다. 추가·누락·변경을 분리하고 추가 클래스의 classfile `this_class`를 실제 경로와 비교한다. 대응하는 양쪽 테스트 Java 소스의 존재/SHA도 기록한다. 소스 SHA가 같다는 관측은 그 bytecode가 현재 소스에서 컴파일되었다는 증명이 아니다. `.classpath`의 테스트 출력 설정은 충돌 경로를 설명하지만 빌드 실행 주체/시점을 확정하지 않는다.

`rehearse(enabled=True)`는 기존 leaf 변경/누락이 없고 추가 클래스만 한 Eclipse 테스트 출력 group에 있는 경우에만 동작한다. 별도 UUID directory에 원래 목록의 클래스 bytes만 복사하고 원래 SHA를 대조한다. 원래 index를 메모리에서 복사해 해당 group과 그 class 경로만 이 별도 directory로 치환한 **검토용 projection**에 같은 `external_fresh_artifact_proof.verify` 알고리즘/6초 제한을 적용한다. projection index/result는 별도 이름으로 저장한다. 원래 클래스/추가 클래스/권위 index를 삭제·이동·갱신하지 않는다. 실패한 부분 directory는 재사용하지 않는다.

앞뒤 조사 결과가 같아야 하며, 마지막에 원래 live index가 여전히 `PROOF_EXACT_SET`으로 거부됨을 확인한다. 이는 보존된 bytes만으로 동결된 layout을 별도 재구성할 수 있다는 검증이다. 원래 절대 경로의 권위 통과나 V9 전체 통합 통과가 아니다. projection을 기존 manifest/grant/paid review의 권위로 대체하지 않는다. liveReady/paidExecutionApproved는 false다.

현재 namespace에서 원래 exact 검증을 통과하려면 생성 클래스 집합과 그 목록이 같아야 한다. 따라서 실제 복구에는 현재 출력 경로의 추가 클래스 분리/복원 작업이 필요하거나, 이후 개발 단계에서 새 독립 산출물과 별도 증거 계약을 설계해야 한다. 첫 방안은 Eclipse 재빌드로 재발할 수 있고 두 번째는 과거 준비/승인을 승계할 수 없다. 이번 범위는 읽기 전용 조사와 별도 복사 리허설이며 실제 namespace 변경/원래 계약 완화/새 승인 발급은 하지 않는다.

실행 결과·보존 확인·다음 단일 기능은 AI_PROGRESS에 기록한다. 회귀는 synthetic UUID directory에서 변경/누락/추가·classfile 파싱·경로/해시·중복/부분 실패·원본 보존·기본 비활성을 검사한다. 실제 조사/리허설과 단위 검사를 구분한다.

작업본 조사에서는 3940 leaf 변경0/누락0, 추가82클래스/대응27소스를 확인했다. 27소스는 양쪽 모두 존재하고 SHA가 같으며 82 classfile의 실제 이름이 경로와 일치했다. 별도 디렉터리의 원래506클래스 복사와 전체3940/30그룹 projection proof가 6초 제한 안에 통과했다. 원래 경로의 검증은 여전히 PROOF_EXACT_SET으로 거부됐다. Eclipse 빌드가 실제 생성 주체였다는 로그/시점 증거는 없으므로 원인을 단정하지 않는다.

초기 보고 도우미가 작업본에도 .classpath가 있다고 가정해 audit 저장 이후 baseline 단계에서 실패했다. 작업본에는 해당 파일이 없고 Eclipse에만 존재하며, 수정된 도우미는 이 부재를 기록한다. 원래 성공 audit와 후속 보고·실패 사유를 보존했다. 실제 검증 알고리즘이나 원래 index를 수정한 실패는 아니다.

Eclipse의 audit도 본 검사는 저장했으나 이전 최종 검토 index가 Eclipse에도 있다고 가정한 후속 baseline 단계에서 실패했다. 도우미는 canonical 작업본의 기존 증거 경로를 사용하도록 수정했으며 audit와 별도 baseline 보고를 분리했다. 기존 결과를 덮어쓰지 않고 완료 보고를 별도로 남긴다.

사본 완료 보고를 진행 기록 갱신 후 실행하면서 현재 기록 SHA를 최초 백업 SHA와 비교한 assertion도 실패했다. 최초 작업본 baseline을 신뢰 기준으로 사용하도록 수정했고, 사본의 실패한 부분 baseline은 보존한 채 baseline-final을 별도 생성한다. 이 세 보고 단계 실패는 원래 3940 leaf/82개 추가 클래스나 검증 알고리즘을 바꾸지 않았다.
