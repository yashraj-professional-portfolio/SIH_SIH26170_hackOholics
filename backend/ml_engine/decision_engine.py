from typing import Dict, Any, List
import numpy as np

class DecisionEngine:
    """
    Combined Decision Engine & Explainable AI (XAI) Generator.
    Synthesizes Module A (Outlier Anomaly) and Module B (Drift Prediction)
    into actionable aerospace screening decisions: PASS, REVIEW, or REJECT.
    """
    
    @staticmethod
    def evaluate(
        component_id: str,
        lot_id: str,
        parameter: str,
        val_0h: float,
        val_24h: float,
        module_a_res: Dict[str, Any],
        module_b_res: Dict[str, Any],
        spec_limit: float = 50.0,
        safety_slope: float = 0.15,
        unit: str = "uA"
    ) -> Dict[str, Any]:
        """
        Synthesizes both models into a final disposition and explainability card.
        """
        anomaly_score = module_a_res.get("anomaly_score", 0.0)
        a_status = module_a_res.get("status", "NORMAL")
        slope_ratio = module_a_res.get("slope_to_lot_ratio", 1.0)
        lot_median_slope = module_a_res.get("lot_median_slope", 0.01)
        early_slope = module_a_res.get("early_slope", (val_24h - val_0h) / 24.0)
        
        pred_168h = module_b_res.get("predicted_168h", val_24h)
        b_risk = module_b_res.get("drift_risk", "SAFE")
        exceeds_spec = module_b_res.get("exceeds_spec_limit", False)
        approaches_spec = module_b_res.get("approaches_spec_limit", False)
        exceeds_slope = module_b_res.get("exceeds_safety_slope", False)
        
        # Calculate Unified Risk Index (0 - 100)
        # Weighted composite: Anomaly Score (40%) + Specification Proximity (35%) + Slope Breach (25%)
        spec_proximity_risk = min(1.0, max(0.0, (pred_168h / spec_limit)))
        slope_risk = min(1.0, max(0.0, (early_slope / max(safety_slope, 1e-4))))
        
        raw_risk = (0.40 * anomaly_score) + (0.35 * spec_proximity_risk) + (0.25 * slope_risk)
        risk_score_pct = round(min(100.0, max(0.0, raw_risk * 100.0)), 1)
        
        # Decision Routing Logic
        if exceeds_spec or (a_status == "ANOMALY" and b_risk in ["WARNING", "CRITICAL"]) or risk_score_pct >= 75.0:
            disposition = "REJECT"
            badge_color = "red"
            action_code = "ACT-01-REJECT-EARLY"
            action_text = "Early Screen Out (Reject at 24h milestone — saves 144h testing time)"
        elif approaches_spec or a_status == "SUSPICIOUS" or exceeds_slope or risk_score_pct >= 45.0:
            disposition = "REVIEW"
            badge_color = "amber"
            action_code = "ACT-02-QA-REVIEW"
            action_text = "Hold for Secondary QA Verification & Extended 96h Milestone Inspection"
        else:
            disposition = "PASS"
            badge_color = "green"
            action_code = "ACT-00-PASS-NOMINAL"
            action_text = "Approved — Continue standard screening / release to flight integration"
            
        # Build Plain-English Engineering Explanation
        reasons = []
        if exceeds_spec:
            reasons.append(f"Predicted 168h value ({pred_168h:.1f} {unit}) violates maximum datasheet limit ({spec_limit:.1f} {unit}).")
        elif approaches_spec:
            reasons.append(f"Predicted 168h value ({pred_168h:.1f} {unit}) is within 15% of datasheet limit ({spec_limit:.1f} {unit}).")
            
        if slope_ratio >= 2.0:
            reasons.append(f"Early drift rate ({early_slope:.3f} {unit}/h) is {slope_ratio:.1f}× the lot median ({lot_median_slope:.3f} {unit}/h).")
            
        if exceeds_slope:
            reasons.append(f"Drift slope exceeds engineering safety limit ({safety_slope:.3f} {unit}/h).")
            
        if a_status == "ANOMALY":
            reasons.append(f"Module A flagged statistical out-of-family behavior (Anomaly score: {anomaly_score:.2f}).")
            
        if not reasons:
            reasons.append(f"Component exhibits stable lot-conforming behavior. 24h drift is nominal and 168h projection ({pred_168h:.1f} {unit}) is well within safety thresholds.")

        detailed_rationale = " ".join(reasons)
        
        # Summary XAI Card
        xai_card = {
            "component_id": component_id,
            "lot_id": lot_id,
            "parameter": parameter,
            "unit": unit,
            "spec_limit": spec_limit,
            "safety_slope": safety_slope,
            "observed_measurements": {
                "0h": val_0h,
                "24h": val_24h,
                "change_0_24": round(val_24h - val_0h, 3),
                "early_slope": round(early_slope, 4)
            },
            "lot_context": {
                "lot_id": lot_id,
                "lot_median_slope": lot_median_slope,
                "slope_multiplier": round(slope_ratio, 2)
            },
            "model_evidence": {
                "module_a_anomaly_score": anomaly_score,
                "module_a_status": a_status,
                "module_b_pred_168h": pred_168h,
                "module_b_confidence_interval": module_b_res.get("predicted_interval_95", {}),
                "module_b_drift_risk": b_risk
            },
            "decision": {
                "disposition": disposition,
                "badge_color": badge_color,
                "risk_score_pct": risk_score_pct,
                "action_code": action_code,
                "action_text": action_text,
                "qa_rationale": detailed_rationale
            }
        }
        
        return xai_card
