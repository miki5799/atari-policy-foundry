"""Submit the current policy and close learning."""
import json

from lab import finish


if __name__ == '__main__':
    print(json.dumps(finish()))
