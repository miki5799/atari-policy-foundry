"""Reject malformed pools and evaluation requests before any work."""
import unittest
from seeds import validate_seeds


class SeedTests(unittest.TestCase):
    def test_invalid_pool_or_batch_is_rejected(self):
        for values in (None, [], [0, 0], [True], [-1], [1.0]):
            with self.subTest(values=values), self.assertRaises(ValueError):
                validate_seeds(values)
        for values in ([24], list(range(9))):
            with self.subTest(values=values), self.assertRaises(ValueError):
                validate_seeds(values, allowed=range(24))
