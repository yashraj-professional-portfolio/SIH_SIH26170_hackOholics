import math
import statistics
import json
import os
from typing import Dict, Any, List, Optional

class ModuleAOutlierDetector:
    """
    Module A: Dynamic Outlier / Anomaly Detection for Electronic Components.
    Answers: 'Is this component behaving unusually compared with other components in the same lot?'
    
    Implements:
    - Robust Lot-Level Baselines (Median, MAD, IQR, Robust Z-scores)
    - Early Drift & Slope Metrics (0h-24h delta, slope, slope/lot median ratio)
    - Multi-dimensional Anomaly Scoring (0.0 to 1.0)
    - Ultra-low False Negative Thresholding
    """

    def __init__(self, contamination: float = 0.12):
        self.contamination = contamination
        self.lot_stats: Dict[str, Dict[str, Any]] = {}
        self.global_stats: Dict[str, Any] = {}
        self.is_fitted = False
        self.anomaly_threshold = 0.55

    def _calculate_stats(self, values: List[float]) -> Dict[str, float]:
        if not values:
            return {"median": 0.0, "mad": 0.1, "iqr": 0.1}
        med = float(statistics.median(values))
        abs_devs = [abs(x - med) for x in values]
        mad = float(statistics.median(abs_devs)) or 0.05
        # Standard deviation approximation from MAD: 1.4826 * MAD
        return {
            "median": med,
            "mad": mad,
            "std_approx": 1.4826 * mad
        }

    def fit(self, records: List[Dict[str, Any]]) -> "ModuleAOutlierDetector":
        """
        Computes robust population baselines across lots and parameters.
        """
        grouped = {}
        all_0h = []
        all_24h = []
        all_slopes = []

        for r in records:
            lot_id = r.get("lot_id", "GLOBAL")
            param = r.get("parameter", "Leakage Current")
            key = f"{lot_id}::{param}"
            
            v0 = float(r["val_0h"])
            v24 = float(r["val_24h"])
            slope = (v24 - v0) / 24.0
            
            all_0h.append(v0)
            all_24h.append(v24)
            all_slopes.append(slope)
            
            if key not in grouped:
                grouped[key] = {"0h": [], "24h": [], "slopes": []}
            grouped[key]["0h"].append(v0)
            grouped[key]["24h"].append(v24)
            grouped[key]["slopes"].append(slope)

        # Global fallbacks
        g_0h = self._calculate_stats(all_0h)
        g_24h = self._calculate_stats(all_24h)
        g_s = self._calculate_stats(all_slopes)
        
        self.global_stats = {
            "median_0h": g_0h["median"],
            "mad_0h": g_0h["mad"],
            "median_24h": g_24h["median"],
            "mad_24h": g_24h["mad"],
            "median_slope": max(g_s["median"], 0.001),
            "mad_slope": max(g_s["mad"], 0.001)
        }

        # Lot-specific stats
        self.lot_stats = {}
        for key, vals in grouped.items():
            s_0 = self._calculate_stats(vals["0h"])
            s_24 = self._calculate_stats(vals["24h"])
            s_sl = self._calculate_stats(vals["slopes"])
            
            self.lot_stats[key] = {
                "count": len(vals["0h"]),
                "median_0h": s_0["median"],
                "mad_0h": s_0["mad"],
                "median_24h": s_24["median"],
                "mad_24h": s_24["mad"],
                "median_slope": max(s_sl["median"], 0.001),
                "mad_slope": max(s_sl["mad"], 0.001)
            }

        self.is_fitted = True
        return self

    def predict_component(
        self,
        val_0h: float,
        val_24h: float,
        lot_id: str = "LOT-2026-01",
        parameter: str = "Leakage Current",
        spec_limit: float = 50.0
    ) -> Dict[str, Any]:
        """
        Evaluates a single component at 24h milestone.
        Returns Anomaly Score (0.0 to 1.0), Status, and Contributing Reasons.
        """
        lot_key = f"{lot_id}::{parameter}"
        stats = self.lot_stats.get(lot_key, self.global_stats)
        if not stats:
            stats = self.global_stats or {
                "median_0h": val_0h,
                "mad_0h": 0.5,
                "median_24h": val_24h,
                "mad_24h": 0.5,
                "median_slope": 0.015,
                "mad_slope": 0.005
            }

        delta_0_24 = val_24h - val_0h
        early_slope = delta_0_24 / 24.0
        pct_change = (delta_0_24 / max(abs(val_0h), 1e-4)) * 100.0

        # Robust Z-scores: (x - median) / (1.4826 * MAD)
        denom_0 = max(stats["mad_0h"] * 1.4826, 0.05)
        denom_24 = max(stats["mad_24h"] * 1.4826, 0.05)
        denom_s = max(stats["mad_slope"] * 1.4826, 0.002)

        z_0 = (val_0h - stats["median_0h"]) / denom_0
        z_24 = (val_24h - stats["median_24h"]) / denom_24
        z_slope = (early_slope - stats["median_slope"]) / denom_s

        med_slope = max(stats["median_slope"], 0.001)
        slope_ratio = max(0.0, early_slope / med_slope)

        # Composite Anomaly Score: Sigmoidal mapping of robust distance
        # Gives highest weight to drift slope deviation and 24h elevation
        composite_z = (0.20 * max(0, z_0)) + (0.35 * max(0, z_24)) + (0.45 * max(0, z_slope))
        # Logistic curve mapping
        raw_anomaly = 1.0 / (1.0 + math.exp(-1.2 * (composite_z - 1.8)))
        anomaly_score = round(min(1.0, max(0.0, raw_anomaly)), 3)

        # Status categorization
        if anomaly_score >= 0.65 or z_slope >= 3.2 or slope_ratio >= 2.8:
            status = "ANOMALY"
            risk_level = "HIGH"
        elif anomaly_score >= 0.40 or z_slope >= 1.8 or slope_ratio >= 1.7 or z_0 >= 2.5:
            status = "SUSPICIOUS"
            risk_level = "MODERATE"
        else:
            status = "NORMAL"
            risk_level = "LOW"

        contributions = []
        if slope_ratio >= 2.0:
            contributions.append(f"Early drift rate ({early_slope:.3f}) is {slope_ratio:.1f}x the lot median drift ({stats['median_slope']:.3f})")
        if z_0 >= 2.5:
            contributions.append(f"Initial 0h measurement ({val_0h:.2f}) is elevated ({z_0:.1f} MADs above lot median {stats['median_0h']:.2f})")
        if z_24 >= 2.5:
            contributions.append(f"24h measurement ({val_24h:.2f}) diverged significantly ({z_24:.1f} MADs above lot median)")
        if not contributions and status == "NORMAL":
            contributions.append(f"Component tracks lot baseline closely (drift ratio {slope_ratio:.2f}x within nominal bounds)")

        return {
            "module": "Module A (Outlier Detection)",
            "anomaly_score": anomaly_score,
            "status": status,
            "risk_level": risk_level,
            "lot_id": lot_id,
            "lot_median_0h": round(stats["median_0h"], 2),
            "lot_median_24h": round(stats["median_24h"], 2),
            "lot_median_slope": round(stats["median_slope"], 4),
            "early_slope": round(early_slope, 4),
            "pct_change_24h": round(pct_change, 1),
            "robust_z_slope": round(z_slope, 2),
            "slope_to_lot_ratio": round(slope_ratio, 2),
            "contributing_factors": contributions
        }

    def to_dict(self) -> Dict[str, Any]:
        return {
            "lot_stats": self.lot_stats,
            "global_stats": self.global_stats,
            "anomaly_threshold": self.anomaly_threshold,
            "is_fitted": self.is_fitted
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "ModuleAOutlierDetector":
        inst = cls()
        inst.lot_stats = data.get("lot_stats", {})
        inst.global_stats = data.get("global_stats", {})
        inst.anomaly_threshold = data.get("anomaly_threshold", 0.55)
        inst.is_fitted = data.get("is_fitted", True)
        return inst
