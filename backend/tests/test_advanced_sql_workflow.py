import os
import unittest
from unittest.mock import patch
import pandas as pd
from backend.app.agents.advanced_sql_workflow import run_advanced_sql, validate_advanced

class AdvancedAgentTests(unittest.TestCase):
    def setUp(self):
        self.frame = pd.DataFrame({"region":["A","A","B"], "revenue":[10,20,50]})
        self.plan = {"metrics":[
            {"operation":"sum","column":"revenue","alias":"total_revenue"},
            {"operation":"avg","column":"revenue","alias":"average_revenue"},
            {"operation":"count","column":None,"alias":"transactions"}],
            "group_by":"region", "order_by":"total_revenue", "limit":2}

    def test_disabled_by_default(self):
        with patch.dict(os.environ, {"DATACREW_ENABLE_ADVANCED_SQL":"false"}):
            with self.assertRaises(RuntimeError):
                run_advanced_sql("top regions", self.frame, planner=lambda q,f:self.plan)

    def test_graph_executes_and_validates_without_llm(self):
        with patch.dict(os.environ, {"DATACREW_ENABLE_ADVANCED_SQL":"true"}):
            result = run_advanced_sql("top regions", self.frame, planner=lambda q,f:self.plan)
        self.assertEqual(result["status"], "completed")
        self.assertEqual(result["validation"]["status"], "verified")
        self.assertEqual(result["trace"], ["supervisor","sql_analyst","validator"])
        self.assertEqual(result["sql"]["rows"][0]["total_revenue"],50)

    def test_tampered_result_fails_validation(self):
        fake={"rows":[{"group_value":"B","total_revenue":999,"average_revenue":50,"transactions":1},
                      {"group_value":"A","total_revenue":30,"average_revenue":15,"transactions":2}]}
        self.assertEqual(validate_advanced(self.frame,self.plan,fake)["status"],"mismatch")

    def test_invented_column_rejected(self):
        bad={"metrics":[{"operation":"sum","column":"invented","alias":"total"}]}
        with patch.dict(os.environ, {"DATACREW_ENABLE_ADVANCED_SQL":"true"}):
            with self.assertRaises(ValueError):
                run_advanced_sql("bad",self.frame,planner=lambda q,f:bad)
