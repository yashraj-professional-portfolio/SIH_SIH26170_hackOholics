import unittest
import os
import sys

# Add backend to path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from ml_engine.dataset_generator import generate_burnin_dataset
from ml_engine.module_a_outlier import ModuleAOutlierDetector
from ml_engine.module_b_drift import ModuleBDriftPredictor
from ml_engine.decision_engine import DecisionEngine

class TestBurnGuardAIML(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.records = generate_burnin_dataset(n_lots=4, components_per_lot=50, random_seed=42)
        cls.mod_a = ModuleAOutlierDetector()
        cls.mod_a.fit(cls.records)
        cls.mod_b = ModuleBDriftPredictor()
        cls.mod_b.fit(cls.records)

    def test_dataset_generation(self):
        self.assertEqual(len(self.records), 200)
        sample = self.records[0]
        self.assertIn("val_0h", sample)
        self.assertIn("val_24h", sample)
        self.assertIn("val_168h", sample)
        self.assertIn("qa_ground_truth", sample)

    def test_module_a_nominal_component(self):
        # Nominal component: 0h = 10.2, 24h = 10.5
        res = self.mod_a.predict_component(val_0h=10.2, val_24h=10.5, lot_id="LOT-2026-01")
        self.assertIn(res["status"], ["NORMAL", "SUSPICIOUS"])
        self.assertLess(res["anomaly_score"], 0.65)

    def test_module_a_outlier_detection(self):
        # Severe anomaly: 0h = 10.2, 24h = 24.8 (drift rate 0.6 uA/h, ~20x normal)
        res = self.mod_a.predict_component(val_0h=10.2, val_24h=24.8, lot_id="LOT-2026-01")
        self.assertIn(res["status"], ["ANOMALY", "SUSPICIOUS"])
        self.assertGreater(res["slope_to_lot_ratio"], 2.0)
        self.assertGreater(len(res["contributing_factors"]), 0)

    def test_module_b_drift_prediction(self):
        # Latent drifter: 0h = 10.0, 24h = 16.0 -> should predict > 40 uA at 168h
        res = self.mod_b.predict_component(val_0h=10.0, val_24h=16.0, spec_limit=50.0, safety_slope=0.15)
        self.assertGreater(res["predicted_168h"], 35.0)
        self.assertTrue(res["exceeds_safety_slope"] or res["drift_risk"] in ["WARNING", "CRITICAL"])
        self.assertIn("predicted_interval_95", res)

    def test_decision_engine_rejection(self):
        res_a = self.mod_a.predict_component(val_0h=10.0, val_24h=20.0, lot_id="LOT-2026-01")
        res_b = self.mod_b.predict_component(val_0h=10.0, val_24h=20.0, spec_limit=50.0, safety_slope=0.15)
        card = DecisionEngine.evaluate(
            component_id="CMP-TEST-001",
            lot_id="LOT-2026-01",
            parameter="Leakage Current",
            val_0h=10.0,
            val_24h=20.0,
            module_a_res=res_a,
            module_b_res=res_b,
            spec_limit=50.0,
            safety_slope=0.15
        )
        self.assertEqual(card["decision"]["disposition"], "REJECT")
        self.assertIn("qa_rationale", card["decision"])
        self.assertGreater(len(card["decision"]["qa_rationale"]), 10)

if __name__ == "__main__":
    unittest.main()
