"""Submit the currently saved policy and close learning."""
import json
from pathlib import Path
import time
from uuid import uuid4


def finish():
    mailbox = Path(__file__).resolve().parent / 'mailbox'
    request = mailbox / 'requests' / (uuid4().hex + '.json')
    temporary = request.with_suffix('.tmp')
    temporary.write_text('{"op":"finish"}\n')
    temporary.replace(request)
    response = mailbox / 'responses' / request.name
    deadline = time.monotonic() + 60
    while not response.exists():
        if time.monotonic() >= deadline:
            raise TimeoutError('Submission response unavailable. Inspect the existing request.')
        time.sleep(.005)
    reply = json.loads(response.read_text())
    if not reply['ok']:
        raise ValueError(reply['error'])
    return reply['result']


if __name__ == '__main__':
    print(json.dumps(finish()))
