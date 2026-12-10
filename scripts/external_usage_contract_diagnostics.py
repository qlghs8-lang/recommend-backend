"""Disabled-by-default, in-memory usage diagnostics. No Session, ledger or transport.

validate() delegates to frozen B.usage and its existing per-request output predicate.
It returns their result or re-raises their original exception. An explicitly enabled,
single-use Observation captures at most one bounded rejection report in that SAME
call. It never validates Lease totals, repairs data, retries, or persists anything.
Only decoded JSON builtins are observable; arbitrary Python objects are unavailable.
"""
from copy import deepcopy
import threading

import external_integration_v2_bridge as frozen

_MISSING = object()
_TOKENS = ('input_tokens', 'output_tokens', 'total_tokens')
_CAP = 2_000_000_000
_OUTPUT_CAP = 32


def _type(value):
    if value is _MISSING: return 'MISSING'
    if value is None: return 'NULL'
    return {bool: 'BOOL', int: 'INTEGER', float: 'NUMBER', str: 'STRING',
            list: 'ARRAY', dict: 'OBJECT'}.get(type(value), 'OTHER')


def _enum(value, allowed):
    if value is _MISSING: return 'MISSING'
    if value is None: return 'NULL'
    if type(value) is not str: return 'TYPE_MISMATCH'
    # Never transform/return an untrusted string, including exception messages.
    return allowed.get(value, 'OTHER')


def _presence(value):
    kind = _type(value)
    if kind in ('MISSING', 'NULL'): state = kind
    elif kind == 'OTHER': state = 'UNAVAILABLE'
    else: state = 'TRUTHY' if bool(value) else 'FALSY'
    return dict(state=state, type=kind)


def _token(value):
    if value is _MISSING: return dict(state='MISSING')
    if value is None: return dict(state='NULL')
    if type(value) is bool: return dict(state='BOOL')
    if type(value) is not int: return dict(state='TYPE_MISMATCH')
    if value < 0: return dict(state='NEGATIVE')
    if value > _CAP: return dict(state='ABOVE_BOUND')
    return dict(state='VALID', value=value)


def _output(value):
    shape = ('MISSING' if value is _MISSING else 'NULL' if value is None
             else 'LIST' if type(value) is list else 'TYPE_MISMATCH')
    report = dict(shape=shape, inspectedItems=0, truncated=False,
                  observation='UNAVAILABLE', webSearchCountSaturated=0, webSearch=[])
    scan = dict(report=report, firstFailure=None, unavailableReason=None, firstSearch=None)
    if shape != 'LIST': return scan
    report.update(truncated=len(value) > _OUTPUT_CAP, observation='COMPLETE')
    if report['truncated']: report['observation'] = 'LIMIT'
    for index in range(min(len(value), _OUTPUT_CAP)):
        report['inspectedItems'] += 1
        item = value[index]
        if type(item) is not dict:
            report['observation'] = 'ACCESS_UNAVAILABLE'
            if _type(item) == 'OTHER': scan['unavailableReason'] = 'FIELD_TYPE'
            else: scan['firstFailure'] = _failure('OUTPUT', 'OUTPUT_ITEM_GET', 'ATTRIBUTE_ERROR')
            break
        item_type = item.get('type')
        if _type(item_type) == 'OTHER':
            report['observation'] = 'ACCESS_UNAVAILABLE'
            scan['unavailableReason'] = 'FIELD_TYPE'
            break
        if item_type == 'web_search_call':
            if scan['firstSearch'] is None: scan['firstSearch'] = item
            report['webSearchCountSaturated'] = min(2, report['webSearchCountSaturated'] + 1)
            if len(report['webSearch']) < 2:
                action = item.get('action', _MISSING)
                report['webSearch'].append(dict(
                    status=_enum(item.get('status', _MISSING), {'completed': 'COMPLETED'}),
                    actionType=_type(action),
                    action=_enum(action.get('type', _MISSING) if type(action) is dict else action,
                                 {'search': 'SEARCH', 'open_page': 'OPEN_PAGE', 'find_in_page': 'FIND_IN_PAGE'})))
    return scan


def _fields(response, request, origin):
    if type(response) is not dict: raise _Unavailable('ENVELOPE_TYPE')
    error = response.get('error', _MISSING)
    incomplete = response.get('incomplete_details', _MISSING)
    usage = response.get('usage', _MISSING)
    tokens = {name: _token(usage.get(name, _MISSING) if type(usage) is dict else _MISSING)
              for name in _TOKENS}
    maximum = request.get('max_output_tokens', _MISSING) if type(request) is dict else _MISSING
    valid_max = type(maximum) is int and 16 <= maximum <= 800
    out = tokens['output_tokens']
    relation = 'UNAVAILABLE'
    if valid_max and out['state'] == 'VALID':
        relation = 'BELOW' if out['value'] < maximum else 'AT' if out['value'] == maximum else 'ABOVE'
    scan = _output(response.get('output', _MISSING))
    fields = dict(status=_enum(response.get('status', _MISSING),
                            {'completed': 'COMPLETED', 'incomplete': 'INCOMPLETE', 'failed': 'FAILED'}),
                error=_presence(error), incomplete=_presence(incomplete),
                incompleteReason=_enum(incomplete.get('reason', _MISSING)
                    if type(incomplete) is dict else incomplete,
                    {'max_output_tokens': 'MAX_OUTPUT_TOKENS', 'content_filter': 'CONTENT_FILTER'}),
                usageType=_type(usage), tokens=tokens,
                validTokenMask=sum(1 << index for index, name in enumerate(_TOKENS)
                                   if tokens[name]['state'] == 'VALID'),
                output=scan['report'],
                requestMaxOutputTokens=maximum if valid_max else None,
                requestMaximumOrigin=_enum(origin, {'CAPTURED_WIRE': 'CAPTURED_WIRE',
                    'CODE_RECONSTRUCTED': 'CODE_RECONSTRUCTED', 'UNSPECIFIED': 'UNSPECIFIED'}),
                outputLimitRelation=relation)
    return fields, scan


class _Unavailable(Exception):
    def __init__(self, code):
        self.code = code
        super().__init__()


def _failure(stage, condition, reason):
    return dict(stage=stage, condition=condition, legacyReason=reason)


def _first(response, kind, request, scan):
    """Explain in frozen order, without exception args/text or unbounded output traversal.

    The frozen list comprehension inspects ALL output items before any tool predicate.
    A web item in the prefix cannot justify a first tool rejection if the suffix is
    unobserved or malformed. Caps affect explanation availability, never acceptance.
    """
    if type(response) is not dict: raise _Unavailable('ENVELOPE_TYPE')
    status = response.get('status')
    if _type(status) == 'OTHER': raise _Unavailable('FIELD_TYPE')
    if status != 'completed':
        return _failure('RESPONSE', 'STATUS', 'INCOMPLETE_RESPONSE')
    for name, condition in (('error', 'ERROR_TRUTHY'), ('incomplete_details', 'INCOMPLETE_TRUTHY')):
        value = response.get(name)
        if _type(value) == 'OTHER': raise _Unavailable('FIELD_TYPE')
        if value: return _failure('RESPONSE', condition, 'INCOMPLETE_RESPONSE')
    if 'usage' not in response: return _failure('USAGE', 'USAGE_MISSING', 'KEY_ERROR')
    usage = response['usage']
    if type(usage) is not dict:
        if _type(usage) == 'OTHER': raise _Unavailable('FIELD_TYPE')
        return _failure('USAGE', 'USAGE_GET', 'ATTRIBUTE_ERROR')
    for name, condition in zip(_TOKENS, ('INPUT_TOKENS', 'OUTPUT_TOKENS', 'TOTAL_TOKENS')):
        value = usage.get(name)
        if type(value) is not int or value < 0:
            return _failure('USAGE', condition, 'USAGE_UNKNOWN')
    if 'output' not in response: return _failure('OUTPUT', 'OUTPUT_MISSING', 'KEY_ERROR')
    output = response['output']
    if output is None or type(output) in (bool, int, float):
        return _failure('OUTPUT', 'OUTPUT_ITERATION', 'TYPE_ERROR')
    if type(output) is str and output:
        return _failure('OUTPUT', 'OUTPUT_ITEM_GET', 'ATTRIBUTE_ERROR')
    if type(output) is not list: raise _Unavailable('OUTPUT_TYPE')
    # Reuse the single bounded field scan; never traverse output a second time.
    if scan['unavailableReason']: raise _Unavailable(scan['unavailableReason'])
    if scan['firstFailure']: return scan['firstFailure']
    if len(output) > _OUTPUT_CAP: raise _Unavailable('OUTPUT_LIMIT')
    search_count = scan['report']['webSearchCountSaturated']
    first_search = scan['firstSearch']
    if type(kind) is not str: raise _Unavailable('KIND_TYPE')
    if kind == 'WEB':
        tools = response.get('tool_usage', {})
        if _type(tools) == 'OTHER': raise _Unavailable('FIELD_TYPE')
        if type(tools) is not dict: return _failure('WEB', 'TOOL_USAGE_GET', 'ATTRIBUTE_ERROR')
        web = tools.get('web_search', {})
        if _type(web) == 'OTHER': raise _Unavailable('FIELD_TYPE')
        if type(web) is not dict: return _failure('WEB', 'WEB_SEARCH_GET', 'ATTRIBUTE_ERROR')
        billed = web.get('num_requests')
        for ok, condition in ((type(billed) is int, 'BILLING_TYPE'),
                              (type(billed) is int and billed == 1, 'BILLING_COUNT'),
                              (search_count == 1, 'WEB_OUTPUT_COUNT')):
            if not ok: return _failure('WEB', condition, 'WEB_CONTRACT_OR_BILLING')
        status = first_search.get('status')
        if _type(status) == 'OTHER': raise _Unavailable('FIELD_TYPE')
        if status != 'completed':
            return _failure('WEB', 'WEB_STATUS', 'WEB_CONTRACT_OR_BILLING')
        action = first_search.get('action', {})
        if _type(action) == 'OTHER': raise _Unavailable('FIELD_TYPE')
        if type(action) is not dict: return _failure('WEB', 'ACTION_GET', 'ATTRIBUTE_ERROR')
        action_type = action.get('type')
        if _type(action_type) == 'OTHER': raise _Unavailable('FIELD_TYPE')
        if action_type != 'search':
            return _failure('WEB', 'ACTION_TYPE', 'WEB_CONTRACT_OR_BILLING')
    elif search_count: return _failure('OUTPUT', 'UNEXPECTED_WEB', 'UNEXPECTED_TOOL_OUTPUT')
    if type(request) is not dict: raise _Unavailable('REQUEST_TYPE')
    if 'max_output_tokens' not in request: return _failure('REQUEST', 'MAXIMUM_MISSING', 'KEY_ERROR')
    maximum = request['max_output_tokens']
    if type(maximum) is not int or not 16 <= maximum <= 800: raise _Unavailable('REQUEST_BOUND')
    if usage['output_tokens'] > maximum:
        return _failure('REQUEST', 'OUTPUT_ABOVE_MAXIMUM', 'REQUEST_OUTPUT_LIMIT')
    raise _Unavailable('UNEXPLAINED')


def _exception_type(error):
    return {frozen.P.PreparationError: 'PREPARATION_ERROR', KeyError: 'KEY_ERROR',
            TypeError: 'TYPE_ERROR', AttributeError: 'ATTRIBUTE_ERROR'}.get(type(error), 'OTHER')


def _diagnose(response, kind, request, origin, error):
    report = dict(diagnosticVersion=1, authorityDecision='REJECTED',
                  decision='UNAVAILABLE', exceptionType=_exception_type(error),
                  stage='UNAVAILABLE', condition='UNAVAILABLE', legacyReason='UNAVAILABLE',
                  unavailableReason='PROJECTION_FAILURE')
    try:
        report['fields'], scan = _fields(response, request, origin)
        first = _first(response, kind, request, scan)
        # An explanation cannot override the exception actually raised by frozen code.
        expected = first['legacyReason'] if first['legacyReason'] in {
            'KEY_ERROR', 'TYPE_ERROR', 'ATTRIBUTE_ERROR'} else 'PREPARATION_ERROR'
        if report['exceptionType'] != expected: raise _Unavailable('AUTHORITY_MISMATCH')
        report.update(first, decision='REJECTED', unavailableReason='NONE')
    except _Unavailable as unavailable:
        # All reasons below originate here, never from the authoritative exception.
        report['unavailableReason'] = unavailable.code
    except Exception:
        pass
    return report


class Observation:
    """Opt-in, single-invocation memory slot. PASS stores no rejection diagnostic.

    Reuse (including concurrent reuse) cannot add/overwrite a report. Callers obtain
    independent snapshots. This is not a durable journal or a live lifecycle guard.
    """
    def __init__(self, *, enabled=False):
        self._enabled = enabled is True
        self._used = False
        self._report = None
        self._lock = threading.Lock()

    @property
    def report(self):
        with self._lock: return deepcopy(self._report)

    def _begin(self):
        with self._lock:
            if not self._enabled or self._used: return False
            self._used = True
            return True

    def _capture(self, response, kind, request, origin, error):
        report = _diagnose(response, kind, request, origin, error)
        with self._lock: self._report = report


def validate(response, kind, request, *, observation=None, request_origin='UNSPECIFIED'):
    """Exactly B.usage -> frozen request-output check; Lease validation stays later.

    The decoded-JSON observer is explicitly enabled; it is not used by receive(),
    SDK/Session/Lease or any paid entry point. Observation failures never escape.
    """
    try: observe = type(observation) is Observation and observation._begin()
    except Exception: observe = False
    try:
        result = frozen.usage(response, kind)
        frozen.require(result['outputTokens'] <= request['max_output_tokens'], 'REQUEST_OUTPUT_LIMIT')
        return result
    except Exception as error:
        if observe:
            try: observation._capture(response, kind, request, request_origin, error)
            except Exception: pass
        raise


if __name__ == '__main__':
    print('{"status":"DISABLED_OFFLINE_ONLY_NO_INPUT","providerCalls":0,"newClaims":0,"newReservations":0}')
