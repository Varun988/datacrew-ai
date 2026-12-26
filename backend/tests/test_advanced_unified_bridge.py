import os
import unittest
from unittest.mock import patch
from backend.app.agents.advanced_unified_bridge import is_advanced_request, run_advanced_unified

class UnifiedBridgeTests(unittest.TestCase):
    def test_default_off(self):
        with patch.dict(os.environ, {"DATACREW_ENABLE_ADVANCED_SQL":"false"}):
            self.assertFalse(is_advanced_request("advanced: top regions"))

    def test_requires_explicit_prefix(self):
        with patch.dict(os.environ, {"DATACREW_ENABLE_ADVANCED_SQL":"true"}):
            self.assertFalse(is_advanced_request("top regions"))
            self.assertTrue(is_advanced_request(" Advanced: top regions"))

    def test_unified_contract(self):
        fake={"plan":{"metrics":[]},"sql":{"rows":[{"group_value":"A","total":3}],"row_count":1},
              "validation":{"status":"verified"},"trace":["supervisor","sql_analyst","validator"],"status":"completed"}
        with patch.dict(os.environ, {"DATACREW_ENABLE_ADVANCED_SQL":"true"}), \
             patch("backend.app.agents.sql_workflow.read_dataset",return_value=object()), \
             patch("backend.app.agents.advanced_sql_workflow.run_advanced_sql",return_value=fake) as run:
            result=run_advanced_unified("advanced: top regions","sales.csv",b"csv")
        self.assertEqual(result["validation"]["status"],"verified")
        self.assertEqual(result["sql"]["rows"][0]["total"],3)
        self.assertEqual(result["plan"]["tasks"],["sql_analyst"])
        self.assertEqual(result["trace"],fake["trace"])
        self.assertEqual(run.call_args.args[0],"top regions")

    def test_empty_advanced_question(self):
        with patch.dict(os.environ, {"DATACREW_ENABLE_ADVANCED_SQL":"true"}):
            with self.assertRaises(ValueError): run_advanced_unified("advanced: ","sales.csv",b"x")
