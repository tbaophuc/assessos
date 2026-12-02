# Input adapter — C01/C05 development addendum

API (backward compatible with three positional arguments):

```python
prepare_omr_input(image, image_mode, template, *, preprocessing_config=None)
```

Pass `config['preprocessing']` from `configs/omr.json` explicitly. If omitted, Otsu is the development default. `adaptive_gaussian` is also supported (`block_size=91`, `c_value=9.0` are trial settings). No blur or geometry changes are performed here. `binary_inv` is validated and copied without re-thresholding; preprocessing parameters do not apply to that mode.

Input must already be aligned, correctly oriented, and uint8. The output is a new 2D uint8 array (height, width), 255=ink and 0=paper. Size and format are validated; polarity cannot be inferred from binary values alone. A/B must verify alignment success, template ID/version and declared polarity separately. Full template/ROI validation belongs to C02. The incomplete template scaffold is sufficient for this adapter's dimension check only.

Otsu/Adaptive settings are provisional until B confirms the input pipeline and actual sheets are available. Avoid applying a threshold twice. Synthetic tests verify the adapter contract, not real-world OMR accuracy.


## B v0.2 integration
Use `image_mode="binary"` for B output (ink=0). The adapter validates and inverts it. Dimensions are read from `aligned_image` or legacy flat dimensions.

For A integration prefer `core.integration.recognize_aligned_sheet()` (see `docs/integration.md`). The old adapter API remains available. Shared image validation is in `core/validation.py`.
