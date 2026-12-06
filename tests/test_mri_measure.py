"""Phantom tests for otb.mri_measure. Synthetic volumes with known answers."""
import numpy as np
import pytest

from otb import mri_measure as mm

SHAPE = (80, 60, 60)          # axis 0 is right(0) -> left(79), like LPS


@pytest.fixture
def phantom():
    """A box 'brain', a cavity on the right, a bright 'lesion' next to it, flat tissue elsewhere.

    Normal tissue: FLAIR 100, ADC 750. Lesion: FLAIR 200 (ratio 2.0), ADC 1200 (1.6x).
    """
    brain = np.zeros(SHAPE, bool)
    brain[5:75, 5:55, 5:55] = True
    cav = np.zeros(SHAPE, bool)
    cav[15:25, 25:35, 25:35] = True                 # right side (low index)
    brain_minus_cav = brain & ~cav
    envelope = brain.copy()                         # envelope = brain + cavity filled
    lesion = np.zeros(SHAPE, bool)
    lesion[25:30, 25:35, 25:35] = True              # 5x10x10 = 500 voxels = 0.5 mL
    flair = np.where(brain_minus_cav, 100.0, 0.0).astype(np.float32)
    flair[lesion] = 200.0
    adc = np.where(brain_minus_cav, 750.0, 0.0).astype(np.float32)
    adc[cav] = 3000.0
    adc[lesion] = 1200.0
    return {"brain": brain_minus_cav, "envelope": envelope, "cav": cav,
            "lesion": lesion, "flair": flair, "adc": adc}


def test_cavity_found_on_right(phantom):
    reg = mm.regions(phantom["brain"], phantom["envelope"], roi_mm=12)
    found = reg["cavity"]
    assert (found & ~phantom["cav"]).sum() == 0               # nothing outside the cavity
    assert found.sum() >= 0.85 * phantom["cav"].sum()         # opening trims only edges
    assert bool(reg["cavity_on_right"])


def test_symmetric_fluid_is_not_cavity(phantom):
    """A ventricle-like hole present on both sides must not be picked up as cavity."""
    brain = phantom["brain"].copy()
    brain[20:24, 10:14, 10:14] = False                        # right 'ventricle'
    mid = mm.midline_index(brain)
    brain &= ~mm.mirror(~brain & phantom["envelope"] & ~phantom["cav"], mid)  # its twin
    cav = mm.cavity_mask(brain, phantom["envelope"])
    assert cav[20:24, 10:14, 10:14].sum() == 0


def test_mirror_is_an_involution():
    m = np.zeros(SHAPE, bool)
    m[10:20, 5:9, 5:9] = True
    mid = 39.5
    assert np.array_equal(mm.mirror(mm.mirror(m, mid), mid), m)
    assert mm.mirror(m, mid)[60:70].sum() == m.sum()


def test_known_lesion_volume_and_adc(phantom):
    reg = mm.regions(phantom["brain"], phantom["envelope"], roi_mm=12)
    out = mm.measure_scan(phantom["flair"], phantom["adc"], reg)
    assert out["flair_bright_ml"] == pytest.approx(0.5)
    assert out["flair_bright_ml_mirror"] == 0.0          # control side is clean
    assert out["radc_bright"] == pytest.approx(1200 / 750)
    assert out["radc_mirror"] == pytest.approx(1.0)


def test_scanner_gain_cancels(phantom):
    """A scanner that reads everything 1.7x brighter must give the same numbers."""
    reg = mm.regions(phantom["brain"], phantom["envelope"], roi_mm=12)
    a = mm.measure_scan(phantom["flair"], phantom["adc"], reg)
    b = mm.measure_scan(phantom["flair"] * 1.7, phantom["adc"] * 1.3, reg)
    for k in ("flair_bright_ml", "flair_bright_ml_mirror", "radc_bright", "radc_mirror"):
        assert b[k] == pytest.approx(a[k])


def test_threshold_monotone(phantom):
    reg = mm.regions(phantom["brain"], phantom["envelope"], roi_mm=12)
    vols = [mm.measure_scan(phantom["flair"], phantom["adc"], reg, threshold=t)["flair_bright_ml"]
            for t in (1.2, 1.5, 2.5)]
    assert vols[0] >= vols[1] >= vols[2] and vols[2] == 0.0


def test_fluid_excluded_from_reference(phantom):
    adc = phantom["adc"].copy()
    adc[60:70, 20:40, 20:40] = 3000.0                     # a 'ventricle' in the reference
    reg = mm.regions(phantom["brain"], phantom["envelope"], roi_mm=12)
    assert mm.reference_median(adc, reg["reference"], adc) == pytest.approx(750.0)


def test_small_region_gives_nan_adc():
    adc = np.full((5, 5, 5), 700.0, np.float32)
    region = np.zeros((5, 5, 5), bool)
    region[0, 0, :3] = True
    assert np.isnan(mm.relative_adc(adc, region, 700.0))
