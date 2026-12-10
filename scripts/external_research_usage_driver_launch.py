"""Pure successor launch component for the immutable V7 Java input contract.

This module builds arguments only. It has no activation, environment loader,
claim, transport, subprocess runner, or connection to a consumed approval.
"""
import os
from pathlib import PurePath

RUN_PROPERTY = 'external.research.usage.v7.run'
DRIVER_CLASS = 'com.example.recommend.chat.config.ExternalResearchUsageV7ConnectedCheck'
MODES = frozenset({'READ_ONLY_V1', 'APPROVED_V1'})
SUCCESSOR_PROPERTY = 'external.research.usage.v8.run'
SUCCESSOR_CLASS = 'com.example.recommend.chat.config.ExternalResearchUsageV8ConnectedCheck'


class LaunchContractError(ValueError):
    pass


def command(mode, classpath):
    """Return an argv tuple; reject malformed inputs without echoing values."""
    return _command(mode, classpath, RUN_PROPERTY, DRIVER_CLASS)


def successor_command(mode, classpath):
    """Closed V8 pair; no arbitrary property/class override or activation."""
    return _command(mode, classpath, SUCCESSOR_PROPERTY, SUCCESSOR_CLASS)


def _command(mode, classpath, property_name, driver_class):
    if type(mode) is not str or mode not in MODES:
        raise LaunchContractError('DRIVER_LAUNCH_MODE')
    if type(classpath) is not tuple or not 1 <= len(classpath) <= 256:
        raise LaunchContractError('DRIVER_LAUNCH_CLASSPATH')
    for entry in classpath:
        if (type(entry) is not str or not entry or len(entry) > 4096
                or any(c in entry for c in ('\0', '\r', '\n', os.pathsep))
                or not PurePath(entry).is_absolute()):
            raise LaunchContractError('DRIVER_LAUNCH_CLASSPATH')
    return ('java', '-D' + property_name + '=' + mode, '-cp',
            os.pathsep.join(classpath), driver_class)


def main():
    print('{"status":"DRIVER_LAUNCH_COMPONENT_DISABLED","actualCalls":0}')


if __name__ == '__main__':
    main()
