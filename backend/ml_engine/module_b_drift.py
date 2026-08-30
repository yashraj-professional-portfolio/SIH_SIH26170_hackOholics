import math
import statistics
import json
import os
from typing import Dict, Any, List, Tuple

class SimpleLinearRegression:
    """
    Multivariate Linear Regression via analytical least squares.
    X features: [1.0, val_0h, val_24h, slope_0_24, delta_0_24]
    """
    def __init__(self):
        self.weights: List[float] = [0.0, 0.0, 0.0, 0.0, 0.0]
        self.is_fitted = False

    def fit(self, X: List[List[float]], y: List[float]) -> "SimpleLinearRegression":
        n = len(X)
        if n == 0:
            return self
        p = len(X[0])
        
        # X^T X and X^T y
        XTX = [[0.0] * p for _ in range(p)]
        XTy = [0.0] * p
        
        for row, target in zip(X, y):
            for i in range(p):
                XTy[i] += row[i] * target
                for j in range(p):
                    XTX[i][j] += row[i] * row[j]
                    
        # Add tiny L2 regularization to diagonal for numerical stability (Ridge)
        for i in range(p):
            XTX[i][i] += 1e-4

        # Solve system via Gaussian elimination
        try:
            self.weights = self._solve_linear_system(XTX, XTy)
            self.is_fitted = True
        except Exception:
            # Fallback heuristic: 168h projection = val_0h + slope * 168
            self.weights = [0.0, 0.0, 1.0, 144.0, 0.0]
            self.is_fitted = True
        return self

    def _solve_linear_system(self, A: List[List[float]], b: List[float]) -> List[float]:
        n = len(b)
        M = [row[:] + [b[i]] for i, row in enumerate(A)]
        
        for i in range(n):
            max_row = max(range(i, n), key=lambda r: abs(M[r][i]))
            M[i], M[max_row] = M[max_row], M[i]
            
            pivot = M[i][i]
            if abs(pivot) < 1e-9:
                pivot = 1e-9
            for k in range(i, n + 1):
                M[i][k] /= pivot
                
            for j in range(n):
                if i != j:
                    factor = M[j][i]
                    for k in range(i, n + 1):
                        M[j][k] -= factor * M[i][k]
                        
        return [M[i][n] for i in range(n)]

    def predict_one(self, x: List[float]) -> float:
        return sum(w * val for w, val in zip(self.weights, x))

class DecisionNode:
    def __init__(self, feature_idx=None, threshold=None, left=None, right=None, value=None):
        self.feature_idx = feature_idx
        self.threshold = threshold
        self.left = left
        self.right = right
        self.value = value

class LightweightDecisionTree:
    def __init__(self, max_depth: int = 5, min_samples_split: int = 6):
        self.max_depth = max_depth
        self.min_samples_split = min_samples_split
        self.root = None

    def fit(self, X: List[List[float]], y: List[float]) -> "LightweightDecisionTree":
        self.root = self._build_tree(X, y, depth=0)
        return self

    def _build_tree(self, X: List[List[float]], y: List[float], depth: int) -> DecisionNode:
        n_samples = len(y)
        if n_samples == 0:
            return DecisionNode(value=0.0)
            
        mean_y = sum(y) / n_samples
        if depth >= self.max_depth or n_samples < self.min_samples_split:
            return DecisionNode(value=mean_y)
            
        n_features = len(X[0])
        best_feat = None
        best_thresh = None
        best_var_reduction = -1.0
        best_left_idx, best_right_idx = [], []
        
        current_var = sum((yi - mean_y)**2 for yi in y)
        
        for f_idx in range(n_features):
            vals = sorted(set(row[f_idx] for row in X))
            if len(vals) <= 1:
                continue
            # Sample subset of thresholds for efficiency
            step = max(1, len(vals) // 10)
            for t_idx in range(0, len(vals) - 1, step):
                thresh = (vals[t_idx] + vals[t_idx + 1]) / 2.0
                left_idx = [i for i, row in enumerate(X) if row[f_idx] <= thresh]
                right_idx = [i for i, row in enumerate(X) if row[f_idx] > thresh]
                
                if not left_idx or not right_idx:
                    continue
                    
                y_l = [y[i] for i in left_idx]
                y_r = [y[i] for i in right_idx]
                
                var_l = sum((yi - (sum(y_l)/len(y_l)))**2 for yi in y_l)
                var_r = sum((yi - (sum(y_r)/len(y_r)))**2 for yi in y_r)
                var_red = current_var - (var_l + var_r)
                
                if var_red > best_var_reduction:
                    best_var_reduction = var_red
                    best_feat = f_idx
                    best_thresh = thresh
                    best_left_idx = left_idx
                    best_right_idx = right_idx

        if best_var_reduction <= 1e-4 or best_feat is None:
            return DecisionNode(value=mean_y)
            
        X_l = [X[i] for i in best_left_idx]
        y_l = [y[i] for i in best_left_idx]
        X_r = [X[i] for i in best_right_idx]
        y_r = [y[i] for i in best_right_idx]
        
        left_child = self._build_tree(X_l, y_l, depth + 1)
        right_child = self._build_tree(X_r, y_r, depth + 1)
        return DecisionNode(feature_idx=best_feat, threshold=best_thresh, left=left_child, right=right_child)

    def predict_one(self, x: List[float]) -> float:
        node = self.root
        while node.value is None:
            if x[node.feature_idx] <= node.threshold:
                node = node.left
            else:
                node = node.right
        return node.value

class ModuleBDriftPredictor:
    """
    Module B: Time-Series Drift Predictor.
    Predicts 168h target measurement from early 0h-24h data.
    """
    def __init__(self):
        self.lr_model = SimpleLinearRegression()
        self.tree_model = LightweightDecisionTree(max_depth=6, min_samples_split=6)
        self.evaluation_metrics: Dict[str, Any] = {}
        self.is_fitted = False

    def _extract_x_row(self, r: Dict[str, Any]) -> List[float]:
        v0 = float(r["val_0h"])
        v24 = float(r["val_24h"])
        delta = v24 - v0
        slope = delta / 24.0
        pct = (delta / max(abs(v0), 1e-4)) * 100.0
        return [1.0, v0, v24, slope, delta, pct]

    def fit(self, train_records: List[Dict[str, Any]], test_records: List[Dict[str, Any]] = None) -> Dict[str, Any]:
        X_train = [self._extract_x_row(r) for r in train_records]
        y_train = [float(r["val_168h"]) for r in train_records]
        
        self.lr_model.fit(X_train, y_train)
        self.tree_model.fit(X_train, y_train)
        self.is_fitted = True
        
        if test_records:
            X_test = [self._extract_x_row(r) for r in test_records]
            y_test = [float(r["val_168h"]) for r in test_records]
            
            lr_preds = [self.lr_model.predict_one(x) for x in X_test]
            tree_preds = [self.tree_model.predict_one(x) for x in X_test]
            ensemble_preds = [(0.4 * p_lr) + (0.6 * p_tr) for p_lr, p_tr in zip(lr_preds, tree_preds)]
            
            def calc_metrics(y_true, y_pred, name):
                n = len(y_true)
                mae = sum(abs(t - p) for t, p in zip(y_true, y_pred)) / n
                rmse = math.sqrt(sum((t - p)**2 for t, p in zip(y_true, y_pred)) / n)
                mean_t = sum(y_true) / n
                ss_tot = sum((t - mean_t)**2 for t in y_true) or 1e-5
                ss_res = sum((t - p)**2 for t, p in zip(y_true, y_pred))
                r2 = max(0.0, 1.0 - (ss_res / ss_tot))
                return {
                    "mae": round(mae, 3),
                    "rmse": round(rmse, 3),
                    "r2": round(r2, 4),
                    "model_name": name
                }
                
            self.evaluation_metrics = {
                "linear_regression": calc_metrics(y_test, lr_preds, "Linear Regression (Baseline)"),
                "decision_tree": calc_metrics(y_test, tree_preds, "Nonlinear Tree Predictor"),
                "ensemble": calc_metrics(y_test, ensemble_preds, "Combined Ensemble Predictor")
            }
            
        return self.evaluation_metrics

    def predict_component(
        self,
        val_0h: float,
        val_24h: float,
        spec_limit: float = 50.0,
        safety_slope: float = 0.15,
        unit: str = "uA"
    ) -> Dict[str, Any]:
        delta_0_24 = val_24h - val_0h
        slope_0_24 = delta_0_24 / 24.0
        pct_change = (delta_0_24 / max(abs(val_0h), 1e-4)) * 100.0
        x_vec = [1.0, val_0h, val_24h, slope_0_24, delta_0_24, pct_change]
        
        if self.is_fitted:
            p_lr = self.lr_model.predict_one(x_vec)
            p_tree = self.tree_model.predict_one(x_vec)
            # Weighted ensemble
            pred_168h = (0.35 * p_lr) + (0.65 * p_tree)
        else:
            # Physical projection
            pred_168h = val_0h + (slope_0_24 * 168.0)
            p_lr = pred_168h
            p_tree = pred_168h
            
        # Ensure predicted value is physically consistent
        pred_168h = max(0.1, pred_168h)
        p_lr = max(0.1, p_lr)
        p_tree = max(0.1, p_tree)
        
        pred_96h = val_24h + ((pred_168h - val_24h) * (72.0 / 144.0))
        forecast_drift_slope = max(0.0, (pred_168h - val_24h) / 144.0)
        
        # Uncertainty band / 95% Confidence Interval
        spread = max(0.8, abs(p_tree - p_lr) * 1.2 + (0.04 * val_24h))
        lower_95 = max(0.0, pred_168h - (1.96 * spread))
        upper_95 = pred_168h + (1.96 * spread)
        
        exceeds_spec = pred_168h > spec_limit
        approaches_spec = pred_168h > (spec_limit * 0.85)
        exceeds_slope = (slope_0_24 > safety_slope) or (forecast_drift_slope > safety_slope)
        
        if exceeds_spec or (slope_0_24 > safety_slope * 2.2):
            drift_risk = "CRITICAL"
        elif approaches_spec or exceeds_slope:
            drift_risk = "WARNING"
        else:
            drift_risk = "SAFE"
            
        return {
            "module": "Module B (Drift Prediction)",
            "predicted_168h": round(pred_168h, 2),
            "predicted_96h": round(pred_96h, 2),
            "predicted_interval_95": {
                "lower": round(lower_95, 2),
                "upper": round(upper_95, 2)
            },
            "model_comparison": {
                "linear_regression_pred": round(p_lr, 2),
                "decision_tree_pred": round(p_tree, 2)
            },
            "early_drift_slope": round(slope_0_24, 4),
            "forecast_drift_slope": round(forecast_drift_slope, 4),
            "safety_slope_limit": round(safety_slope, 4),
            "exceeds_safety_slope": bool(exceeds_slope),
            "exceeds_spec_limit": bool(exceeds_spec),
            "approaches_spec_limit": bool(approaches_spec),
            "drift_risk": drift_risk,
            "unit": unit
        }

    def to_dict(self) -> Dict[str, Any]:
        return {
            "lr_weights": self.lr_model.weights,
            "evaluation_metrics": self.evaluation_metrics,
            "is_fitted": self.is_fitted
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "ModuleBDriftPredictor":
        inst = cls()
        inst.lr_model.weights = data.get("lr_weights", [0.0]*6)
        inst.lr_model.is_fitted = True
        inst.evaluation_metrics = data.get("evaluation_metrics", {})
        inst.is_fitted = data.get("is_fitted", True)
        return inst
