"""Pure launcher for an exclusively synthetic bound-driver candidate. No process runner."""
import json
import external_registry_binding_offline as binding
import external_research_usage_driver_launch as launch

PROPERTY = 'external.registry.bound.run'
DRIVER = 'com.example.recommend.chat.config.ExternalRegistryBoundDriver'
MODE = 'BINDING_SYNTHETIC_V1'
FAULTS = frozenset(('NONE','OLD_REGISTRY','BAD_RUN','GATE_FAILURE','MISSING_CLAIM',
    'MISSING_RUN','MISSING_HELLO','WRONG_SCOPE','APPROVAL_MISMATCH','OWNER_MISMATCH',
    'LAUNCH_MISMATCH','CLAIM_DRIFT','RUN_DRIFT','CONTINUE_FAILURE','HELLO_FAILURE','MALFORMED_BOOL'))
_REFERENCE = ('CANONICAL.resolve("target/external-integration-paid-registry-v6/successor.lock");'
              'CANONICAL.resolve("target/external-research-usage-v8-approved-v1/run.lock");')


class BoundDriverError(ValueError):
    pass


def command(candidate_source, gate_source, mode, classpath, *, fault='NONE'):
    """Audit a candidate contract, then build only the closed memory-harness argv.

    Candidate source is inspected, never compiled/executed here. The target is
    the synthetic orchestration entry, not the candidate's operational main.
    """
    if type(mode) is not str or mode != MODE:
        raise BoundDriverError('BOUND_DRIVER_MODE')
    if type(fault) is not str or fault not in FAULTS:
        raise BoundDriverError('BOUND_DRIVER_FAULT')
    for source in (_REFERENCE, candidate_source):
        if binding.audit(source, gate_source)['status'] != 'MATCH_CONTRACT_ONLY':
            raise BoundDriverError('BOUND_DRIVER_SOURCE_CONTRACT')
    # Reuse the existing public classpath validation without altering its frozen pair.
    base = launch.successor_command('APPROVED_V1', classpath)
    return (base[0], '-D' + PROPERTY + '=' + MODE, base[2], base[3], DRIVER, fault)


def main():
    print(json.dumps(dict(status='BOUND_DRIVER_DISABLED', actualCalls=0)))
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
