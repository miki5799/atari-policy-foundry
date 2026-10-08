"""Development-fold protocol tests; no simulator execution."""
import unittest

from folds import DevelopmentFolds, FoldError, all_development_seeds


class FoldTests(unittest.TestCase):
    def test_exploration_reuses_only_declared_seeds(self):
        folds=DevelopmentFolds()
        self.assertEqual(folds.claim("exploration",[7,0]).seeds,(7,0))
        self.assertEqual(folds.claim("exploration",[0]).name,"exploration")
        with self.assertRaises(FoldError):folds.claim("exploration",[8])

    def test_protected_folds_are_disjoint_and_one_way(self):
        folds=DevelopmentFolds()
        self.assertEqual(folds.claim("validation-a").seeds,(8,9,10,11))
        self.assertEqual(folds.claim("validation-a").seeds,(12,13,14,15))
        with self.assertRaisesRegex(FoldError,"no unused"):folds.claim("validation-a")
        self.assertEqual(folds.claim("validation-b").seeds,(16,17,18,19))
        self.assertEqual(all_development_seeds(),frozenset(range(24)))

    def test_validation_b_requires_prior_model_validation(self):
        folds=DevelopmentFolds()
        with self.assertRaisesRegex(FoldError,"before validation-b"):folds.claim("validation-b")
        folds.claim("validation-a")
        self.assertEqual(folds.claim("validation-b").name,"validation-b-1")

    def test_malformed_or_overlapping_contract_is_rejected(self):
        config={"exploration":[0],"validation-a":[[1]],"validation-b":[[1]]}
        with self.assertRaisesRegex(FoldError,"globally disjoint"):DevelopmentFolds(config)


if __name__ == "__main__":unittest.main()
