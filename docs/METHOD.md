# Quantities used in the revised manuscript

## Shared directions (Equations 1–3)

For azimuth aᵢ and horizontal field of view wᵢ, camera i covers the circular interval Fᵢ = [aᵢ − wᵢ/2, aᵢ + wᵢ/2] modulo 360°. Its directional share is σᵢ = |Fᵢ ∩ (⋃ⱼ≠ᵢ Fⱼ)| / |Fᵢ|. A hole-free uniform ring satisfies n w = 360° (1 + ρ). Its union share is min(1, 2ρ/(1 + ρ)). These are exact interval calculations. Finite-range visibility additionally depends on mount translations, depth and occluders.

## Sampled return yield (Equations 4 and 5)

V(j) contains target-visible sweep returns. Project each return into the target camera, apply the frustum and positive-depth tests, bin the returns and take the smallest depth in each bin. Apply the minimum filter in the selected square neighbourhood. Accept a return at depth z when z ≤ (1 + tol) z_nearest + floor. Apply the same rule to each source. The default grid is 480 × 270 with a radius of two bins, tol = 0.05 and floor = 0.40 m. Table 3 reports V with the full pool at 480 × 270 and source removal at 320 × 180 (mean difference 75.43 points). The common-grid check uses 320 × 180 for both pools (74.33 points). Table 8 varies these settings symmetrically.

For each return in V(j), count it once if any visible source i has θᵢ ≤ αθⱼ, where θ = 1/fₓ at the optical axis. Divide the count by |V(j)| to obtain Y(j; C) for source pool C. The difference Δⱼ = Y(j; C) − Y(j; C excluding j) measures support lost when the corresponding historical stream is removed.

| Loss term | Returns that fail |
|---|---|
| Frame | The return falls outside every source frustum. |
| Depth | A source frustum contains the return, but the return fails the visibility test in every such source. |
| Sampling | One or more sources see the return, but all visible sources exceed αθⱼ. |

## Optical eligibility and the design screen (Equation 6)

N(j) counts optically eligible sources before testing visibility. The strict rule uses α = 1. In this calibration the telephoto has one eligible source, its own stream. For the mixed-policy design screen, the upward focal margin uses α = 1.25. The estimated margins are conditional on the sampled scene, yield floor and source configuration. Learned synthesis and temporal aggregation can use different evidence.

## Comparison with the measured rig

The source camera pose for a return expressed in the exported R frame is EᵢH, where H maps target-frame coordinates to original LiDAR coordinates. With the corresponding source retained, matched R2 return yield differed from frame-40 measured pixel coverage by 2.13 percentage points in mean absolute error. The estimated camera rank correlation was −0.14 (seven cameras, exact two-sided p = 0.78). The virtual control V retains the historical design-sweep geometry. See the [replay record](REPLAY.md) for the transforms, aggregated denominators, sensitivity results and reproducibility commands.
