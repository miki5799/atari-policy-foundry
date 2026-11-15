"""Canonical immutable run contracts."""
from dataclasses import dataclass
from hashlib import sha256
import json


def canonical(value):
    return json.dumps(value, sort_keys=True, separators=(',', ':'), allow_nan=False)


@dataclass(frozen=True)
class ResolvedRecipe:
    canonical_json: str

    @property
    def sha256(self):
        return sha256(self.canonical_json.encode()).hexdigest()

    def as_dict(self):
        return json.loads(self.canonical_json)

    @property
    def contract(self):
        return self.as_dict()['contract']


def recorded_contract(record):
    """Read an existing frozen or historical result without upgrading its recipe."""
    if 'contract' in record:
        return record['contract']
    return {**record['profile'], 'model': record.get('model'),
            'reasoning_effort': record.get('reasoning_effort')}
