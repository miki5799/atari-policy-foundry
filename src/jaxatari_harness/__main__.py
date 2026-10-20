"""Read-only inspection of development contracts; deliberately no launch command."""
import argparse
from .recipes import PROFILE_IDS, resolve

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("profile", choices=sorted(PROFILE_IDS))
    parser.add_argument("--model", required=True)
    parser.add_argument("--reasoning-effort", required=True)
    args = parser.parse_args()
    result = resolve(args.profile, model=args.model, reasoning_effort=args.reasoning_effort)
    print(result.canonical_json)

if __name__ == "__main__":
    main()
