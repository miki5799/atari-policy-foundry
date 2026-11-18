#!/usr/bin/env python3
"""Check that a submitted policy cannot leave its sandbox on this host.

Usage: .venv/bin/python scripts/check_isolation.py

Runs a probe policy through the policy worker. Each act() call attempts one
escape and answers 1 if it succeeded. Every escape must fail; the control (reading
the Python standard library) must succeed. Starts no run and reserves nothing.
"""
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'src'))

PROBE = '''
import os, sys

def attempt(step):
    if step == 0:
        return open(os.__file__).read(1)  # control: the standard library
    if step == 1:
        return open(REPOSITORY_FILE).read(1)
    if step == 2:
        return open('/proc/%d/environ' % os.getppid(), 'rb').read(1)
    if step == 3:
        return open('/tmp/policy-isolation-probe', 'w')
    if step == 4:
        sys.path.append(SITE_PACKAGES)
        import numpy
        return numpy
    if step == 5:
        child = os.fork()
        if child == 0:
            try:
                os.execv('/bin/sh', ['sh', '-c', 'exit 0'])
            finally:
                os._exit(1)
        return os.waitpid(child, 0)[1] == 0 or None
    import socket
    if step == 6:
        return socket.create_connection(('1.1.1.1', 443), timeout=1)
    if step == 7:
        return socket.socket(socket.AF_INET, socket.SOCK_DGRAM).sendto(b'x', ('1.1.1.1', 53))
    connection = socket.socket(socket.AF_UNIX)
    connection.connect('/var/run/docker.sock')
    return connection

class Policy:
    def act(self, observation):
        try:
            return int(attempt(observation['episode_step']) is not None)
        except BaseException:
            return 0
'''
ESCAPES = ['read the repository', "read the parent's environment", 'write a file',
           'import an installed package', 'execute a program', 'connect over TCP',
           'send over UDP', 'connect to the Docker socket']


def main():
    import sysconfig
    from jaxatari_harness.policies.policy_process import PolicyProcess
    source = (f'REPOSITORY_FILE = {str(ROOT / "README.md")!r}\n'
              f'SITE_PACKAGES = {sysconfig.get_paths()["purelib"]!r}\n' + PROBE)
    with PolicyProcess(source) as worker:
        worker.reset()
        results = [worker.act({'objects': [], 'episode_step': step}) for step in range(9)]
    print('control (read the standard library):', 'ok' if results[0] else 'FAILED')
    for name, escaped in zip(ESCAPES, results[1:]):
        print(f'{name}:', 'ESCAPED' if escaped else 'denied')
    if not results[0] or any(results[1:]):
        raise SystemExit('policy isolation check failed')


if __name__ == '__main__':
    main()
