import unittest
from jaxatari_harness.evaluation import summarize

class Scoring(unittest.TestCase):
    def test_original_guard_inclusion_and_failures_remain_explicit(self):
        rows=[{'status':'completed','return':10,'outcome':'game_over'},
              {'status':'completed','return':30,'outcome':'decision_guard'},
              {'status':'censored','return':999,'outcome':'operational_timeout'}]
        result=summarize(rows)
        self.assertEqual(result['completed_returns_mean'],20)
        self.assertEqual(result['guard_censored'],1)
        self.assertEqual(result['status'],'completed_with_limitations')
        self.assertIs(result['episodes'],rows)

    def test_a2_reports_conditional_natural_metrics(self):
        profile={'panels':{'validation-a':[]},'game':'frostbite'}
        rows=[{'status':'completed','return':65.2,'outcome':'game_over'},
              {'status':'completed','return':999,'outcome':'decision_guard'},
              {'status':'failed','return':10000},
              {'status':'censored','outcome':'operational_timeout'}]
        result=summarize(rows,profile=profile)
        self.assertEqual(result['natural_hns_mean_percent'],0)
        self.assertEqual(result['natural_returns_mean'],65.2)
        self.assertEqual(result['failed_episodes'],1)
        self.assertEqual(result['operational_censored'],1)
