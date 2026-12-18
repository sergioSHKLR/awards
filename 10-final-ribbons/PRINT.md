# Print Notes — Office Depot

- Vector PDF is the delivery format.
- Ribbons are dynamically resized; SVGs stay resolution-independent.
- Fabric layer is optional and decided at print time (`--fabric` flag).
- Minimum outline stroke is applied in user units so it remains visible after resize.
- No PDF/X or custom CMYK profile required for Office Depot consumer print.
- Raster fallback (if ever needed): 300 dpi.
