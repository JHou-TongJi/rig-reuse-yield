"""Reuse-yield analysis for camera-rig geometry.

Two layers:

  rigreuse.lacing   exact cross-camera redundancy from (azimuth, field of view)
  rigreuse.reuse    scene-dependent reuse yield from a LiDAR sweep

The first is an identity and reproduces measured values to machine precision.
The second reproduces the level of measured coverage but not its ranking; see
the manuscript, Section 4.5.
"""
__version__ = "1.0.0"
