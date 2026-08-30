import random
import math
import csv
import json
import os
from typing import List, Dict, Any

def generate_burnin_dataset(
    n_lots: int = 8,
    components_per_lot: int = 150,
    random_seed: int = 42
) -> List[Dict[str, Any]]:
    """
    Generates realistic semiconductor Environmental Stress Screening (ESS) burn-in data.
    Milestones: 0h, 24h, 96h, 168h under 125°C thermal stress.
    
    Includes:
    - Normal components (~84%)
    - Latent drifters (~8%): in-spec at 0h-24h, but rapid drift leading to 168h violation
    - Initial anomalies (~5%): out-of-family 0h starting point
    - Accelerating failures (~3%): degradation speeding up after 24h
    """
    random.seed(random_seed)
    
    records = []
    component_idx = 1
    
    parameters = [
        {"name": "Leakage Current", "unit": "uA", "base_mean": 10.2, "base_std": 0.8, "limit": 50.0, "safety_slope": 0.15},
        {"name": "Standby Current (Iddq)", "unit": "uA", "base_mean": 24.5, "base_std": 1.5, "limit": 100.0, "safety_slope": 0.35},
        {"name": "Propagation Delay", "unit": "ns", "base_mean": 1.25, "base_std": 0.08, "limit": 3.00, "safety_slope": 0.008},
    ]
    
    for lot_num in range(1, n_lots + 1):
        lot_id = f"LOT-2026-{lot_num:02d}"
        
        # Lot-to-lot baseline shift
        lot_shifts = {
            "Leakage Current": random.gauss(0, 0.35),
            "Standby Current (Iddq)": random.gauss(0, 0.75),
            "Propagation Delay": random.gauss(0, 0.025)
        }
        
        for _ in range(components_per_lot):
            comp_id = f"CMP-{component_idx:05d}"
            component_idx += 1
            
            # Select parameter
            roll_p = random.random()
            if roll_p < 0.70:
                p_choice = parameters[0]
            elif roll_p < 0.88:
                p_choice = parameters[1]
            else:
                p_choice = parameters[2]
                
            param_name = p_choice["name"]
            unit = p_choice["unit"]
            limit = p_choice["limit"]
            safety_slope = p_choice["safety_slope"]
            
            lot_mean = p_choice["base_mean"] + lot_shifts[param_name]
            lot_std = p_choice["base_std"]
            
            behavior_roll = random.random()
            
            if behavior_roll < 0.84:
                # Normal component
                behavior = "Normal"
                v0 = max(0.1, random.gauss(lot_mean, lot_std))
                drift_rate = max(0.001, random.gauss(0.015 * (lot_mean / 10.0), 0.005))
                noise24 = random.gauss(0, 0.02 * v0)
                noise96 = random.gauss(0, 0.03 * v0)
                noise168 = random.gauss(0, 0.04 * v0)
                
                v24 = v0 + (drift_rate * 24) + noise24
                v96 = v0 + (drift_rate * 96) + noise96
                v168 = v0 + (drift_rate * 168) + noise168
                qa_ground_truth = "PASS"
                
            elif behavior_roll < 0.92:
                # Latent Drifter: normal 0h, but steep slope exceeding safety limits
                behavior = "Latent Drifter"
                v0 = max(0.1, random.gauss(lot_mean, lot_std * 0.85))
                slope_mult = random.uniform(2.4, 4.2)
                drift_rate = safety_slope * slope_mult * (lot_mean / 10.0)
                
                v24 = v0 + (drift_rate * 24) + random.gauss(0, 0.15)
                v96 = v0 + (drift_rate * 96) + random.gauss(0, 0.35)
                v168 = v0 + (drift_rate * 168) + random.gauss(0, 0.60)
                
                qa_ground_truth = "REJECT" if v168 > (limit * 0.85) else "REVIEW"
                
            elif behavior_roll < 0.97:
                # Initial Anomaly: out-of-family 0h value
                behavior = "Initial Anomaly"
                outlier_factor = random.uniform(2.5, 4.0)
                v0 = lot_mean + (outlier_factor * lot_std * 2.8)
                drift_rate = max(0.01, random.gauss(0.035, 0.012))
                
                v24 = v0 + (drift_rate * 24) + random.gauss(0, 0.25)
                v96 = v0 + (drift_rate * 96) + random.gauss(0, 0.45)
                v168 = v0 + (drift_rate * 168) + random.gauss(0, 0.70)
                qa_ground_truth = "FLAG" if v168 <= limit else "REJECT"
                
            else:
                # Accelerating Failure
                behavior = "Accelerating Defect"
                v0 = max(0.1, random.gauss(lot_mean, lot_std))
                v24 = v0 + random.uniform(0.6, 1.4) * (safety_slope * 24)
                v96 = v24 + random.uniform(2.2, 3.6) * (safety_slope * 72)
                v168 = v96 + random.uniform(3.8, 6.2) * (safety_slope * 72)
                qa_ground_truth = "REJECT"
                
            prec = 2 if unit == "uA" else 4
            v0 = round(float(v0), prec)
            v24 = round(float(v24), prec)
            v96 = round(float(v96), prec)
            v168 = round(float(v168), prec)
            
            records.append({
                "component_id": comp_id,
                "lot_id": lot_id,
                "parameter": param_name,
                "unit": unit,
                "spec_limit": limit,
                "safety_slope": safety_slope,
                "temp_c": 125.0,
                "val_0h": v0,
                "val_24h": v24,
                "val_96h": v96,
                "val_168h": v168,
                "behavior_type": behavior,
                "qa_ground_truth": qa_ground_truth
            })
            
    return records

def save_sample_dataset(output_path: str = None) -> str:
    if output_path is None:
        base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        output_path = os.path.join(base_dir, "data", "burnin_screening_dataset.csv")
        
    os.makedirs(os.path.dirname(output_path), exist_ok=True)
    records = generate_burnin_dataset(n_lots=8, components_per_lot=150)
    
    if records:
        keys = list(records[0].keys())
        with open(output_path, "w", newline="", encoding="utf-8") as f:
            writer = csv.DictWriter(f, fieldnames=keys)
            writer.writeheader()
            writer.writerows(records)
            
    print(f"Burn-in dataset saved to: {output_path} ({len(records)} records)")
    return output_path

if __name__ == "__main__":
    save_sample_dataset()
