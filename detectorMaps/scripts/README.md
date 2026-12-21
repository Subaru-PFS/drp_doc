# Figure scripts

Scripts that make the figures in `../figures` (run with the LSST stack and `drp_stella` set up).
Each script's docstring has an example command.

- `plotDetectorCorrections.py`: the detector correction (`BSplineDistortion`) of each camera,
  from detectorMap files (e.g., `detectorMap_candidate` from `u/price/pipe2d-1823/20261116-detectorMap`).
  Writes `detectorCorrections.png` and `.csv`. Pass only the current file for each camera: in the local
  butler, `20261116-detectorMap/20261117T163134Z` holds an older n1 that the collection chain supersedes.
- `correlateDetectorCorrections.py`: correlation of the detector corrections between arms of each
  spectrograph (r and m share detectors; b is a control).
- `plotDetectorMapResiduals.py`: arc-line residual maps about the fitted detectorMaps,
  from `detectorMapLines` and `detectorMap_candidate` in the butler.
- `compareTraceResiduals.py`: x residuals of the arc lines and of the traces about the fitted detectorMap,
  and their difference, for a single camera.
- `plotBiasChange.py`: centroid shift, change in peak-to-centroid bias, and peak shift over the detector
  for a `psfMatchKernel` and the reference `imagePsf_forVisit` (needs `setup cp_pipe`).
- `plotCentroidBiasData.py`: the peak-to-centroid bias measured from arc lines (median in bins),
  from the per-line differences written by `centroid_bias_from_data.py`.
- `plotPsfMatchQa.py`: psfMatch shifts and target-check soften values,
  from the `psfMatchCalibs_log` datasets of the psfMatchCalibs output collections.

The `run26_*.png` figures are from the Run 26 validation report attached to PIPE2D-1823.
