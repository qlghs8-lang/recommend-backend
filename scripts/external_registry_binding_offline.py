"""Pure, narrow source-contract comparison. No activation, file access or imports of runners."""
import ast
import json
import re

MAX_SOURCE = 262144
_LEX = re.compile(r'//[^\r\n]*|/\*.*?\*/|"(?:\\.|[^"\\])*"|\'(?:\\.|[^\'\\])*\'|[A-Za-z_$][\w$]*|[^\s]', re.S)


def _contract(source):
    tree = ast.parse(source)
    nodes = list(ast.walk(tree))
    if len(nodes) > 16000:
        raise ValueError()
    for key in ('SCOPE', 'REGISTRY', 'PAID'):
        if sum(isinstance(n, ast.Name) and n.id == key and isinstance(n.ctx, (ast.Store, ast.Del)) for n in nodes) != 1:
            raise ValueError()
    values = {}
    for node in tree.body:
        if isinstance(node, ast.Assign):
            for name in node.targets:
                if isinstance(name, ast.Name) and name.id in {'SCOPE', 'REGISTRY', 'PAID'}:
                    if name.id in values or not isinstance(node.value, ast.Constant) or type(node.value.value) is not str:
                        raise ValueError()
                    values[name.id] = node.value.value
    if set(values) != {'SCOPE', 'REGISTRY', 'PAID'}:
        raise ValueError()
    scope = re.fullmatch(r'EXTERNAL_RESEARCH_USAGE_V([1-9][0-9]*)', values['SCOPE'])
    if not scope or not re.fullmatch(r'target/external-integration-paid-registry-v[1-9][0-9]*', values['REGISTRY']):
        raise ValueError()
    if values['PAID'] != 'target/external-research-usage-v' + scope[1] + '-approved-v1':
        raise ValueError()
    return values


def _locations(source):
    tokens = [m[0] for m in _LEX.finditer(source) if not m[0].startswith(('//', '/*'))]
    if len(tokens) > 65536:
        raise ValueError()
    locations = []
    for i in range(len(tokens) - 3):
        if tokens[i:i+4] == ['CANONICAL', '.', 'resolve', '(']:
            if i + 5 >= len(tokens) or tokens[i+5] != ')' or not re.fullmatch(r'"[A-Za-z0-9_./-]+"', tokens[i+4]):
                raise ValueError()
            locations.append(tokens[i+4][1:-1])
    return locations


def audit(java_source, python_gate_source):
    """Recognizes direct literal paths only; MATCH is never operational authorization."""
    def result(code):
        return dict(status=code, operationallyApproved=False, actualCalls=0)
    if any(type(s) is not str or len(s) > MAX_SOURCE for s in (java_source, python_gate_source)):
        return result('SOURCE_UNSUPPORTED')
    try:
        contract = _contract(python_gate_source)
    except (SyntaxError, ValueError, TypeError, RecursionError, MemoryError):
        return result('PYTHON_CONTRACT_UNSUPPORTED')
    try:
        locations = _locations(java_source)
        registries = [p for p in locations if p.endswith('/successor.lock')]
        runs = [p for p in locations if p.endswith('/run.lock')]
        if len(registries) != 1 or len(runs) != 1:
            raise ValueError()
    except (ValueError, TypeError, RecursionError, MemoryError):
        return result('JAVA_LOCATIONS_UNSUPPORTED')
    if registries[0] != contract['REGISTRY'] + '/successor.lock':
        return result('REGISTRY_PATH_MISMATCH')
    if runs[0] != contract['PAID'] + '/run.lock':
        return result('RUN_PATH_MISMATCH')
    return result('MATCH_CONTRACT_ONLY')


def main():
    print(json.dumps(dict(status='OFFLINE_BINDING_DISABLED', actualCalls=0)))
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
