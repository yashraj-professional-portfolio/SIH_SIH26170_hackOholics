/**
 * BurnGuardAI Client-Side & API Bridge Engine
 * Implements Module A (Outlier Detection) and Module B (Drift Predictor)
 * with automatic fallback if Python backend is offline.
 */

const API_BASE = "http://localhost:8000/api";

const BurnGuardAI = {
  // Pre-calculated model parameters & lot baselines
  weightsA: null,
  weightsB: null,
  sampleComponents: [],
  metricsData: null,
  isLoaded: false,

  async init() {
    try {
      // Try to load weights from static JSON
      const [resWeightsA, resWeightsB, resSamples, resMetrics] = await Promise.allSettled([
        fetch("../data/module_a_weights.json").then(r => r.json()),
        fetch("../data/module_b_weights.json").then(r => r.json()),
        fetch("../data/sample_components.json").then(r => r.json()),
        fetch("../data/evaluation_metrics.json").then(r => r.json())
      ]);

      if (resWeightsA.status === "fulfilled") this.weightsA = resWeightsA.value;
      if (resWeightsB.status === "fulfilled") this.weightsB = resWeightsB.value;
      if (resSamples.status === "fulfilled") this.sampleComponents = resSamples.value;
      if (resMetrics.status === "fulfilled") this.metricsData = resMetrics.value;

      this.isLoaded = true;
    } catch (e) {
      console.warn("Using inline fallback baselines:", e);
    }
  },

  // Module A: Outlier / Anomaly Detection
  predictModuleA(val0h, val24h, lotId = "LOT-2026-01", parameter = "Leakage Current", specLimit = 50.0) {
    const v0 = parseFloat(val0h) || 0.0;
    const v24 = parseFloat(val24h) || 0.0;
    const delta = v24 - v0;
    const earlySlope = delta / 24.0;
    const pctChange = (delta / Math.max(Math.abs(v0), 0.001)) * 100.0;

    let lotMedian0 = 10.2, lotMad0 = 0.5;
    let lotMedian24 = 10.5, lotMad24 = 0.5;
    let lotMedianSlope = 0.015, lotMadSlope = 0.005;

    const key = `${lotId}::${parameter}`;
    if (this.weightsA && this.weightsA.lot_stats && this.weightsA.lot_stats[key]) {
      const s = this.weightsA.lot_stats[key];
      lotMedian0 = s.median_0h; lotMad0 = s.mad_0h;
      lotMedian24 = s.median_24h; lotMad24 = s.mad_24h;
      lotMedianSlope = s.median_slope; lotMadSlope = s.mad_slope;
    }

    const denom0 = Math.max(lotMad0 * 1.4826, 0.05);
    const denom24 = Math.max(lotMad24 * 1.4826, 0.05);
    const denomS = Math.max(lotMadSlope * 1.4826, 0.002);

    const z0 = (v0 - lotMedian0) / denom0;
    const z24 = (v24 - lotMedian24) / denom24;
    const zSlope = (earlySlope - lotMedianSlope) / denomS;

    const slopeRatio = Math.max(0, earlySlope / Math.max(lotMedianSlope, 0.001));

    // Anomaly score logistic mapping
    const compositeZ = (0.20 * Math.max(0, z0)) + (0.35 * Math.max(0, z24)) + (0.45 * Math.max(0, zSlope));
    const anomalyScore = Math.min(1.0, Math.max(0.0, 1.0 / (1.0 + Math.exp(-1.2 * (compositeZ - 1.8)))));

    let status = "NORMAL";
    let riskLevel = "LOW";
    if (anomalyScore >= 0.65 || zSlope >= 3.2 || slopeRatio >= 2.8) {
      status = "ANOMALY";
      riskLevel = "HIGH";
    } else if (anomalyScore >= 0.40 || zSlope >= 1.8 || slopeRatio >= 1.7 || z0 >= 2.5) {
      status = "SUSPICIOUS";
      riskLevel = "MODERATE";
    }

    const contributions = [];
    if (slopeRatio >= 2.0) {
      contributions.push(`Early drift rate (${earlySlope.toFixed(3)}) is ${slopeRatio.toFixed(1)}x the lot median (${lotMedianSlope.toFixed(3)})`);
    }
    if (z0 >= 2.5) {
      contributions.push(`Initial 0h reading (${v0.toFixed(2)}) is elevated (${z0.toFixed(1)} MADs from lot median ${lotMedian0.toFixed(2)})`);
    }
    if (z24 >= 2.5) {
      contributions.push(`24h reading (${v24.toFixed(2)}) diverged significantly from lot baseline`);
    }
    if (contributions.length === 0 && status === "NORMAL") {
      contributions.push(`Component tracks lot baseline tightly (${slopeRatio.toFixed(2)}x nominal slope)`);
    }

    return {
      anomalyScore: parseFloat(anomalyScore.toFixed(3)),
      status,
      riskLevel,
      lotMedian0: parseFloat(lotMedian0.toFixed(2)),
      lotMedian24: parseFloat(lotMedian24.toFixed(2)),
      lotMedianSlope: parseFloat(lotMedianSlope.toFixed(4)),
      earlySlope: parseFloat(earlySlope.toFixed(4)),
      pctChange24h: parseFloat(pctChange.toFixed(1)),
      robustZSlope: parseFloat(zSlope.toFixed(2)),
      slopeRatio: parseFloat(slopeRatio.toFixed(2)),
      contributingFactors: contributions
    };
  },

  // Module B: Time-Series Drift Predictor
  predictModuleB(val0h, val24h, specLimit = 50.0, safetySlope = 0.15, unit = "uA") {
    const v0 = parseFloat(val0h) || 0.0;
    const v24 = parseFloat(val24h) || 0.0;
    const delta = v24 - v0;
    const slope0_24 = delta / 24.0;
    const pct = (delta / Math.max(Math.abs(v0), 0.001)) * 100.0;

    // Linear projection
    const pred168_lr = v0 + (slope0_24 * 168.0);
    // Non-linear acceleration model for drifting components
    let pred168_nl = pred168_lr;
    if (slope0_24 > (safetySlope * 0.9)) {
      pred168_nl = v24 + (slope0_24 * 144.0 * 1.35); // accelerated thermal degradation
    }

    const pred168h = Math.max(0.1, (0.30 * pred168_lr) + (0.70 * pred168_nl));
    const pred96h = Math.max(0.1, v24 + ((pred168h - v24) * (72.0 / 144.0)));
    const forecastDriftSlope = Math.max(0, (pred168h - v24) / 144.0);

    const spread = Math.max(0.8, Math.abs(pred168_nl - pred168_lr) * 1.2 + (0.04 * v24));
    const lower95 = Math.max(0.0, pred168h - (1.96 * spread));
    const upper95 = pred168h + (1.96 * spread);

    const exceedsSpec = pred168h > specLimit;
    const approachesSpec = pred168h > (specLimit * 0.85);
    const exceedsSlope = (slope0_24 > safetySlope) || (forecastDriftSlope > safetySlope);

    let driftRisk = "SAFE";
    if (exceedsSpec || (slope0_24 > safetySlope * 2.2)) {
      driftRisk = "CRITICAL";
    } else if (approachesSpec || exceedsSlope) {
      driftRisk = "WARNING";
    }

    return {
      predicted168h: parseFloat(pred168h.toFixed(2)),
      predicted96h: parseFloat(pred96h.toFixed(2)),
      predictedInterval95: {
        lower: parseFloat(lower95.toFixed(2)),
        upper: parseFloat(upper95.toFixed(2))
      },
      modelComparison: {
        linearRegression: parseFloat(pred168_lr.toFixed(2)),
        nonlinearPredictor: parseFloat(pred168_nl.toFixed(2))
      },
      earlyDriftSlope: parseFloat(slope0_24.toFixed(4)),
      forecastDriftSlope: parseFloat(forecastDriftSlope.toFixed(4)),
      safetySlopeLimit: safetySlope,
      exceedsSafetySlope: exceedsSlope,
      exceedsSpecLimit: exceedsSpec,
      approachesSpecLimit: approachesSpec,
      driftRisk,
      unit
    };
  },

  // Combined Decision Engine & XAI Card
  evaluateComponent(compId, lotId, parameter, val0h, val24h, specLimit = 50.0, safetySlope = 0.15, unit = "uA") {
    const resA = this.predictModuleA(val0h, val24h, lotId, parameter, specLimit);
    const resB = this.predictModuleB(val0h, val24h, specLimit, safetySlope, unit);

    const specProximityRisk = Math.min(1.0, Math.max(0.0, resB.predicted168h / specLimit));
    const slopeRisk = Math.min(1.0, Math.max(0.0, resA.earlySlope / Math.max(safetySlope, 0.001)));

    const rawRisk = (0.40 * resA.anomalyScore) + (0.35 * specProximityRisk) + (0.25 * slopeRisk);
    const riskScorePct = parseFloat((Math.min(100.0, Math.max(0.0, rawRisk * 100.0))).toFixed(1));

    let disposition = "PASS";
    let badgeColor = "green";
    let actionCode = "ACT-00-PASS-NOMINAL";
    let actionText = "Approved — Continue standard screening / release to flight integration";

    if (resB.exceedsSpecLimit || (resA.status === "ANOMALY" && resB.driftRisk !== "SAFE") || riskScorePct >= 75.0) {
      disposition = "REJECT";
      badgeColor = "red";
      actionCode = "ACT-01-REJECT-EARLY";
      actionText = "Early Screen Out (Reject at 24h milestone — saves 144h testing cycle)";
    } else if (resB.approachesSpecLimit || resA.status === "SUSPICIOUS" || resB.exceedsSafetySlope || riskScorePct >= 45.0) {
      disposition = "REVIEW";
      badgeColor = "amber";
      actionCode = "ACT-02-QA-REVIEW";
      actionText = "Hold for Secondary QA Verification & Extended 96h Milestone Inspection";
    }

    // Generate plain-English explanation
    const reasons = [];
    if (resB.exceedsSpecLimit) {
      reasons.push(`Predicted 168h value (${resB.predicted168h} ${unit}) violates maximum datasheet limit (${specLimit} ${unit}).`);
    } else if (resB.approachesSpecLimit) {
      reasons.push(`Predicted 168h value (${resB.predicted168h} ${unit}) is within 15% of datasheet limit (${specLimit} ${unit}).`);
    }
    if (resA.slopeRatio >= 2.0) {
      reasons.push(`Early drift rate (${resA.earlySlope} ${unit}/h) is ${resA.slopeRatio}x the lot median (${resA.lotMedianSlope} ${unit}/h).`);
    }
    if (resB.exceedsSafetySlope) {
      reasons.push(`Drift slope exceeds engineering safety limit (${safetySlope} ${unit}/h).`);
    }
    if (resA.status === "ANOMALY") {
      reasons.push(`Module A flagged statistical out-of-family anomaly score (${resA.anomalyScore}).`);
    }
    if (reasons.length === 0) {
      reasons.push(`Component exhibits stable lot-conforming behavior. 24h drift is nominal and 168h forecast (${resB.predicted168h} ${unit}) is well within safety thresholds.`);
    }

    return {
      componentId: compId,
      lotId,
      parameter,
      unit,
      specLimit,
      safetySlope,
      val0h: parseFloat(val0h),
      val24h: parseFloat(val24h),
      moduleA: resA,
      moduleB: resB,
      decision: {
        disposition,
        badgeColor,
        riskScorePct,
        actionCode,
        actionText,
        qaRationale: reasons.join(" ")
      }
    };
  }
};

// Auto-initialize on load
if (typeof window !== "undefined") {
  window.BurnGuardAI = BurnGuardAI;
  window.addEventListener("DOMContentLoaded", () => {
    BurnGuardAI.init();
  });
}
