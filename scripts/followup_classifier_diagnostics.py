"""Inert offline V3 follow-up diagnostics. No transport, credentials, files or paid entry."""
import argparse
import json
import threading
import external_research_recheck_v3 as frozen

_MISSING = object()
_UNAVAILABLE = object()
DETAIL_FIELDS = frozenset(('route', 'media', 'title', 'contentId', 'releaseYear', 'referenceTurn', 'referencePosition'))
FOLLOWUPS = frozenset(('A2', 'A3', 'A4', 'A5', 'B2', 'B3', 'B4'))
ROUTES = frozenset(('RECOMMEND', 'PERSONALIZED', 'LIST_LIKE', 'LIST_DISLIKE', 'LIST_BOOKMARK',
                    'DETAIL', 'RATIONALE', 'EXPLAIN', 'DENIED', 'CLARIFY', 'UNSUPPORTED', 'OUT_OF_SCOPE', 'GREETING'))
_REASONS = frozenset(('OUTPUT_TYPE', 'OUTPUT_ITEM_KIND', 'CONTENT_TYPE', 'CONTENT_PART_KIND', 'TEXT_LIMIT',
                     'ROOT_FIELDS', 'COMPOSITION_FIELDS', 'ROUTE', 'TITLE_OR_CLARIFY_CONTRACT', 'OPERATION_FIELDS',
                     'FOLLOWUP_FIELDS', 'FOLLOWUP_MEDIA', 'REFERENCE_TURN', 'REFERENCE_POSITION', 'SERVER_LOCATOR', 'SHAPE_OR_JSON'))
_FIELDS = frozenset(('output', 'output.type', 'content', 'content.type', 'content.text', 'root', 'composition',
                    'operation', 'operation.route', 'operation.title', 'operation.contentId', 'operation.releaseYear',
                    'operation.media', 'operation.referenceTurn', 'operation.referencePosition', 'server.locator', 'json'))
_EXPECTED = frozenset(('V3_FIXED_CONTRACT', 'NULL', 'ANY', 'TURN_ONE_INTEGER', 'TRUSTED_SINGLE_SLOT',
                      'OWNED_IMMEDIATE_SINGLE_EXPECTED_WORK'))


def _type(value):
    if value is _UNAVAILABLE: return 'UNAVAILABLE'
    if value is _MISSING: return 'MISSING'
    if value is None: return 'NULL'
    return {dict: 'OBJECT', list: 'ARRAY', str: 'STRING', bool: 'BOOL', int: 'INTEGER', float: 'NUMBER'}.get(type(value), 'OTHER')


def _operation(response):
    """Best-effort bounded observation, never a second acceptance decision."""
    try:
        if type(response) is not dict or type(response.get('output')) is not list or len(response['output']) > 64:
            return _UNAVAILABLE
        fragments = []; size = 0; parts = 0
        for item in response['output']:
            if type(item) is not dict: return _UNAVAILABLE
            if item.get('type') == 'reasoning': continue
            if item.get('type') != 'message' or type(item.get('content')) is not list: return _UNAVAILABLE
            for part in item['content']:
                parts += 1
                if parts > 64 or type(part) is not dict or part.get('type') != 'output_text' or type(part.get('text')) is not str:
                    return _UNAVAILABLE
                size += len(part['text'])
                if size > 32000: return _UNAVAILABLE
                fragments.append(part['text'])
        value = frozen.B.decode(''.join(fragments))
        if type(value) is not dict or set(value) != {'composition', 'constraints'} or value['constraints'] != []:
            return _UNAVAILABLE
        c = value['composition']
        if (type(c) is not dict or set(c) != {'requests', 'comparison', 'splitAfter'} or c['comparison'] is not False
                or c['splitAfter'] is not None or type(c['requests']) is not list or len(c['requests']) != 1):
            return _UNAVAILABLE
        return c['requests'][0]
    except Exception:
        return _UNAVAILABLE


def _report(response, scenario, error=None):
    # Only fixed values from the frozen rejection are retained; never exception text.
    old = error.report if error is not None else {}
    reason = old.get('reason'); field = old.get('field'); expected = old.get('expectedRelation')
    report = dict(diagnosticVersion=2, decision='ACCEPTED' if error is None else 'REJECTED',
                  reason='PASS' if error is None else reason if type(reason) is str and reason in _REASONS else 'UNAVAILABLE',
                  field='none' if error is None else field if type(field) is str and field in _FIELDS else 'UNAVAILABLE',
                  expectedRelation='NONE' if error is None else expected if type(expected) is str and expected in _EXPECTED else 'UNAVAILABLE',
                  operationObservation='NOT_APPLICABLE', operationType='UNAVAILABLE', operationRoute='UNAVAILABLE',
                  missingDetailFields=None, extraDetailFields=None)
    if type(scenario) is not dict or type(scenario.get('id')) is not str or scenario['id'] not in FOLLOWUPS: return report
    try: op = _operation(response)
    except Exception: op = _UNAVAILABLE
    report['operationObservation'] = 'UNAVAILABLE' if op is _UNAVAILABLE else 'OBSERVED'
    report['operationType'] = _type(op)
    if op is _UNAVAILABLE: return report
    if type(op) is not dict:
        report['operationRoute'] = 'NOT_OBJECT'; return report
    route = op.get('route', _MISSING)
    report.update(operationRoute='MISSING' if route is _MISSING else 'NULL' if route is None
                  else route if type(route) is str and route in ROUTES else 'UNKNOWN',
                  missingDetailFields=len(DETAIL_FIELDS - op.keys()),
                  extraDetailFields=min(8, len(op.keys() - DETAIL_FIELDS)))
    return report


def diagnose(response, scenario, locator=None, owner=None, room=None, latest=None):
    """Frozen guard is the sole authority. The report contains no raw response values."""
    try:
        frozen.classifier(response, scenario, locator, owner, room, latest)
    except frozen.ContractError as error:
        return _report(response, scenario, error)
    return _report(response, scenario)


class OfflineClosedError(RuntimeError):
    pass


class OfflineRecorder:
    """Opt-in in-memory caller boundary. Rejection/stop is terminal; no journal integration."""
    def __init__(self, *, enabled=False):
        self._enabled = enabled is True
        self._lock = threading.RLock(); self._active = None; self._stopped = False; self._events = []

    @property
    def events(self):
        with self._lock: return tuple(dict(row) for row in self._events)

    def stop(self):
        with self._lock: self._stopped = True; self._active = None

    def _begin(self):
        with self._lock:
            if not self._enabled or self._stopped or self._active is not None:
                raise OfflineClosedError('OFFLINE_DISABLED_BUSY_OR_STOPPED')
            token = (object(), threading.get_ident()); self._active = token
            return token

    def _finish(self, token, report=None):
        with self._lock:
            if self._stopped or token is not self._active or token[1] != threading.get_ident(): return False
            self._active = None
            if report is not None:
                self._events.append(dict(report)); self._stopped = True
            return True

    def classify(self, response, scenario, locator=None, owner=None, room=None, latest=None):
        token = self._begin()
        try:
            frozen.classifier(response, scenario, locator, owner, room, latest)
        except frozen.ContractError as error:
            # Runs after the authoritative rejection on this caller, never a network worker callback.
            self._finish(token, _report(response, scenario, error))
            raise
        finally:
            self._finish(token)


def main(argv=None):
    argparse.ArgumentParser(description=__doc__).parse_args(argv)
    print(json.dumps(dict(status='OFFLINE_DIAGNOSTICS_DISABLED', actualProviderCalls=0, newPaidClaims=0)))
    return 0


if __name__ == '__main__': raise SystemExit(main())
