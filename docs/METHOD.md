# Method

Two layers, with very different epistemic status.

## 1. The lacing kernel (exact)

For camera *i* with azimuth *aᵢ* and horizontal field of view *wᵢ*, its
azimuthal footprint is the arc

    Fᵢ = [aᵢ − wᵢ/2, aᵢ + wᵢ/2]   on Z₃₆₀

and its cross-camera share is

    σᵢ = |Fᵢ ∩ ⋃_{j≠i} Fⱼ| / |Fᵢ|                                    (1)

Equation (1) is set algebra on 1D arcs. It needs no scene, no point cloud, no
depth, no rendering and no learned model, and it is exact to machine precision.
It is the quantity a rig designer controls and the quantity a corpus consumer
inherits.

For a **uniform** ring (*aᵢ* = 360*i*/*n*, *wᵢ* = *w*):

    n · w = 360 (1 + ρ),  ρ ≥ 0                                        (2)
    σ    = ρ / (1 + ρ)                one neighbour
    σ    = min(1, 2ρ/(1 + ρ))         both neighbours (the union)

so the ceiling on cross-camera support for a uniform ring is 2ρ/(1+ρ), and any
design that raises it pays for it in field of view per camera, hence in angular
resolution θ = w/W at a fixed raster width W.

## 2. Reuse yield (approximate)

Let V(j) be the sweep returns visible from target camera j — inside its frustum
and not behind a nearer return in its own 320 × 180 visibility grid (tolerance
5 % of depth + 0.40 m). Then

    Y(j; C) = |{p ∈ V(j) : ∃ i∈C, p∈V(i), θᵢ ≤ θⱼ}| / |V(j)|          (3)

The adequacy condition θᵢ ≤ θⱼ is not a weighting: a coarser source cannot seed
a target pixel without upsampling, so it is not evidence at the target's
resolution.

Three losses, each mapping to one design lever:

| Term | Meaning | Lever |
|---|---|---|
| frame loss | no corpus camera sees the surface | where cameras point |
| depth loss | seen but hidden behind nearer structure | baseline |
| sample loss | served only by coarser cameras | focal-length distribution |

The **same-name premium** is

    σⱼ = Y(j; C) − Y(j; C \ {j})                                       (4)

the coverage that exists only because the camera being reconstructed was in the
corpus. It bounds how much of a reported coverage figure survives an actual
platform change.

## 3. Focal-length admissibility

From Equation (3), the number of corpus cameras able to serve camera j is

    N(j) = |{ i : θᵢ ≤ θⱼ }|                                            (5)

This is a hard necessary condition. A rig holding one telephoto among wide
lenses orphans that telephoto, and no reprojection method, baseline or
completion model repairs it.

## Status of each claim

| Claim | Depends on | Status |
|---|---|---|
| Equation (1), (2) | calibration only | exact, identity |
| Equation (5) | calibration only | follows from the definition of θ |
| Equation (3), level | sweep + calibration | MAE 2.15 pts on rig R2 |
| Equation (3), ranking | sweep + calibration | **fails** (Spearman 0.14) |
| σ of Equation (4) | sweep + calibration | reported with the same caveat as (3) |
