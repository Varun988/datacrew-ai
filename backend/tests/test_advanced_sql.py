import unittest
import pandas as pd
from backend.app.services.advanced_sql import execute_advanced

class AdvancedSQLTests(unittest.TestCase):
    def setUp(self):
        self.frame=pd.DataFrame({"region":["A","A","B"],"revenue":[10,20,50],"order_id":[1,2,3]})

    def test_grouped_multi_metric_top_n(self):
        result=execute_advanced(self.frame,{"metrics":[
            {"operation":"sum","column":"revenue","alias":"total_revenue"},
            {"operation":"avg","column":"revenue","alias":"avg_revenue"},
            {"operation":"count","column":None,"alias":"transactions"}],
            "group_by":"region","order_by":"total_revenue","limit":1})
        self.assertEqual(result["rows"],[{"group_value":"B","total_revenue":50,"avg_revenue":50.0,"transactions":1}])

    def test_reject_unknown_column(self):
        with self.assertRaises(ValueError): execute_advanced(self.frame,{"metrics":[{"operation":"sum","column":"missing","alias":"total"}]})

    def test_reject_bad_sort(self):
        with self.assertRaises(ValueError): execute_advanced(self.frame,{"metrics":[{"operation":"count","alias":"n"}],"order_by":"revenue"})

    def test_quoted_column_name(self):
        frame=pd.DataFrame({'revenue"; DROP TABLE dataset;--':[4,6]})
        result=execute_advanced(frame,{"metrics":[{"operation":"sum","column":frame.columns[0],"alias":"total"}]})
        self.assertEqual(result["rows"][0]["total"],10)
