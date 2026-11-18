#!/usr/bin/env python3
"""Operate the local Sign in with ChatGPT registration outside a research run."""
import argparse
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'src'))

from jaxatari_harness.backends.custom import siwc


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action', choices=('sign-in', 'refresh', 'disconnect'))
    args = parser.parse_args()
    try:
        home = siwc.account_home()
        if home.is_relative_to(Path(__file__).resolve().parents[1]):
            raise siwc.AccountError('Keep the SIWC account directory outside the repository')
        if args.action == 'sign-in':
            siwc.sign_in(home)
        elif args.action == 'refresh':
            siwc.access_token(home, None, timeout=10)
        else:
            siwc.disconnect(home)
    except siwc.AccountError as error:
        raise SystemExit(str(error)) from None
    print('SIWC registration updated' if args.action != 'refresh' else 'SIWC access token is current')


if __name__ == '__main__':
    main()
