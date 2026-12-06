"""Measurements for analysis 02_mri_trend. Pure functions on numpy arrays.

The method, in short (full reasoning in docs/METHODS.md, "Measurement"):

1. The resection cavity is the intracranial envelope minus the brain mask, cleaned up
   and reduced to its largest connected piece. Masks are static (one set for all
   dates), so the cavity is a fixed anchor, not a per-date measurement.
2. The region of interest (ROI) is brain tissue within ROI_DISTANCE_MM of the cavity,
   minus a thin rim at the brain surface. Its mirror image across the midline is the
   control region: healthy tissue that should not "change".
3. Each scan is normalized to deep tissue on the healthy side (far from the cortex,
   with fluid excluded by ADC). That cancels scanner gain, so a 1.5 T scan and a 3 T
   scan land on the same scale, to first order.
4. FLAIR-bright volume = voxels in the ROI whose normalized FLAIR exceeds
   FLAIR_RATIO_THRESHOLD, in mL. Relative ADC = median ADC in that bright tissue
   divided by the healthy-side reference.

Assumes all arrays share one 1 mm isotropic grid in LPS orientation (axis 0 increases
toward the patient's left), as the bundle's headers state.
"""
from __future__ import annotations

import numpy as np
from scipy import ndimage

# --- constants (each justified in docs/METHODS.md, "Measurement") ---------------------
VOXEL_ML = 0.001                 # 1 mm^3 = 0.001 mL
LR_AXIS = 0                      # LPS: axis 0 is right -> left
ROI_DISTANCE_MM = 40             # how far from the cavity we look
CAVITY_MIRROR_ERODE_MM = 3       # cavity = non-brain whose mirror image is solid brain (3 mm in)
SURFACE_RIM_MM = 3               # skip the outer rim (skull/fat-suppression artifacts)
REFERENCE_DEPTH_MM = 15          # reference tissue must be this deep (mostly white matter)
CSF_ADC_RATIO = 2.5              # ADC above 2.5x the healthy reference is fluid, not tissue
FLAIR_RATIO_THRESHOLD = 1.8      # lowest cut-off where the mirror side stays near 0 mL (METHODS)
MIN_BRIGHT_VOXELS_FOR_ADC = 50   # below this, relative ADC is not reported


def erode_mm(mask: np.ndarray, mm: int) -> np.ndarray:
    """Erode a boolean mask by `mm` millimetres using a distance transform (1 mm voxels)."""
    if mm <= 0:
        return mask.copy()
    return ndimage.distance_transform_edt(mask) > mm


def largest_component(mask: np.ndarray) -> np.ndarray:
    """The largest 26-connected piece of a boolean mask (empty in, empty out)."""
    labels, n = ndimage.label(mask, structure=np.ones((3, 3, 3)))
    if n == 0:
        return np.zeros_like(mask, dtype=bool)
    sizes = ndimage.sum(mask, labels, index=range(1, n + 1))
    return labels == (int(np.argmax(sizes)) + 1)


def cavity_mask(brain: np.ndarray, envelope: np.ndarray,
                mirror_erode_mm: int = CAVITY_MIRROR_ERODE_MM) -> np.ndarray:
    """Resection cavity, found by asymmetry.

    "Envelope minus brain" holds the cavity but also the ventricles and the fluid around
    the brain. Those come in left-right pairs; the cavity doesn't. So keep only non-brain
    voxels whose mirror image is solid brain (at least `mirror_erode_mm` deep), clean up
    with one opening, and take the largest piece on whichever side holds more.
    """
    raw = envelope & ~brain
    mid = midline_index(brain)
    mirrored_brain = mirror(erode_mm(brain, mirror_erode_mm), mid)
    best = np.zeros_like(brain, dtype=bool)
    for side in side_masks(brain.shape, mid):
        asym = ndimage.binary_opening(raw & side & mirrored_brain)
        piece = largest_component(asym)
        if piece.sum() > best.sum():
            best = piece
    return best


def midline_index(brain: np.ndarray, axis: int = LR_AXIS) -> float:
    """Position of the mid-sagittal plane: the brain mask's centroid along the L-R axis."""
    return float(ndimage.center_of_mass(brain)[axis])


def mirror(mask: np.ndarray, mid: float, axis: int = LR_AXIS) -> np.ndarray:
    """Reflect a mask across the plane `index = mid` along `axis`."""
    idx = np.arange(mask.shape[axis])
    src = np.rint(2 * mid - idx).astype(int)
    valid = (src >= 0) & (src < mask.shape[axis])
    out = np.zeros_like(mask, dtype=bool)
    sl_out = [slice(None)] * mask.ndim
    sl_src = [slice(None)] * mask.ndim
    sl_out[axis] = idx[valid]
    sl_src[axis] = src[valid]
    out[tuple(sl_out)] = mask[tuple(sl_src)]
    return out


def side_masks(shape: tuple[int, ...], mid: float, axis: int = LR_AXIS) -> tuple[np.ndarray, np.ndarray]:
    """(right, left) half-space masks. In LPS, lower indices on axis 0 are the right side."""
    coord = np.arange(shape[axis]).reshape([-1 if i == axis else 1 for i in range(len(shape))])
    right = np.broadcast_to(coord < mid, shape)
    return right.copy(), ~right


def regions(brain: np.ndarray, envelope: np.ndarray,
            roi_mm: int = ROI_DISTANCE_MM) -> dict[str, np.ndarray]:
    """Cavity, ROI, mirror ROI, and the healthy-side reference region (all boolean).

    The reference is deep brain on the side opposite the cavity. CSF is removed per scan
    later, because it depends on that scan's ADC. Depth is measured from the outer
    brain surface (cavity filled in), so tissue on the cavity wall is kept.
    """
    cav = cavity_mask(brain, envelope)
    mid = midline_index(brain)
    right, left = side_masks(brain.shape, mid)
    solid = brain | envelope                # bundle README: brain mask + envelope = brain + cavity;
    tissue = erode_mm(solid, SURFACE_RIM_MM) & brain & ~cav   # depth from the outer surface only
    near = ndimage.distance_transform_edt(~cav) <= roi_mm if cav.any() else np.zeros_like(brain)
    cav_on_right = cav[right].sum() >= cav[left].sum()
    lesion_side, healthy_side = (right, left) if cav_on_right else (left, right)
    roi = tissue & near & lesion_side
    roi_mirror = mirror(roi, mid) & tissue & healthy_side
    reference = erode_mm(solid, REFERENCE_DEPTH_MM) & brain & healthy_side
    return {"cavity": cav, "roi": roi, "roi_mirror": roi_mirror, "reference": reference,
            "midline": np.array(mid), "cavity_on_right": np.array(cav_on_right)}


def tissue_voxels(reference: np.ndarray, adc: np.ndarray) -> np.ndarray:
    """Reference voxels that are tissue, not fluid.

    Two passes so the cut-off scales with the scanner: a first median over the whole
    reference, then drop voxels above CSF_ADC_RATIO times that median.
    """
    base = reference & (adc > 0)
    if not base.any():
        raise ValueError("reference region is empty")
    m0 = float(np.median(adc[base]))
    sel = base & (adc < CSF_ADC_RATIO * m0)
    if not sel.any():
        raise ValueError("reference region is empty after removing fluid")
    return sel


def reference_median(vol: np.ndarray, reference: np.ndarray, adc: np.ndarray) -> float:
    """Median of `vol` over reference tissue, with fluid (high ADC) excluded."""
    return float(np.median(vol[tissue_voxels(reference, adc)]))


def bright_volume_ml(flair_norm: np.ndarray, region: np.ndarray,
                     threshold: float = FLAIR_RATIO_THRESHOLD) -> float:
    """Volume (mL) of `region` voxels whose normalized FLAIR exceeds `threshold`."""
    return float(np.count_nonzero(region & (flair_norm > threshold)) * VOXEL_ML)


def relative_adc(adc: np.ndarray, region: np.ndarray, adc_ref: float) -> float:
    """Median ADC over `region` (fluid excluded) divided by the reference median.

    Returns NaN if fewer than MIN_BRIGHT_VOXELS_FOR_ADC usable voxels remain.
    """
    sel = region & (adc > 0) & (adc < CSF_ADC_RATIO * adc_ref)
    if np.count_nonzero(sel) < MIN_BRIGHT_VOXELS_FOR_ADC:
        return float("nan")
    return float(np.median(adc[sel]) / adc_ref)


def measure_scan(flair: np.ndarray, adc: np.ndarray, reg: dict[str, np.ndarray],
                 threshold: float = FLAIR_RATIO_THRESHOLD) -> dict[str, float]:
    """All per-scan numbers for one date. Scale-invariant in both FLAIR and ADC gain."""
    flair_ref = reference_median(flair, reg["reference"], adc)
    adc_ref = reference_median(adc, reg["reference"], adc)
    fn = flair / flair_ref
    roi_bright = reg["roi"] & (fn > threshold)
    return {
        "flair_bright_ml": bright_volume_ml(fn, reg["roi"], threshold),
        "flair_bright_ml_mirror": bright_volume_ml(fn, reg["roi_mirror"], threshold),
        "radc_bright": relative_adc(adc, roi_bright, adc_ref),
        "radc_roi": relative_adc(adc, reg["roi"], adc_ref),
        "radc_mirror": relative_adc(adc, reg["roi_mirror"], adc_ref),
        "adc_reference": adc_ref,
    }
