# Faithful equipment photography

## Resolve the source on cloud and local hosts

- Inspect inline photos immediately for quantity, visible parts and identification.
  Check the current message for original bytes, an attachment path (including
  paths supplied under `/tmp/codex-remote-attachments/`), or a readable file
  handle. Use an authorized host attachment tool when available. Check actual
  file access and decode the image before promising an upload. Never guess
  paths or scan unrelated personal files.
- For an existing Notion photo, fetch that page and retrieve the exact native
  image with the connector's file-content tool if available. Prefer a supplied
  uncropped original. Do not treat a preview thumbnail as a full original.
- If the owner approved a specific presentation image, retrieve that exact
  output from the conversation or editing tool. Do not regenerate it. If it is
  unavailable, explain that a new edit would differ before substituting anything.
- Prefer the original-file workflow when the source is readable. Otherwise
  use the inline workflow below for presentation images.

## Inline presentation images

1. Use an image editor that can reference the actual inline photo. Select the
   correct view, even across turns. Never generate equipment from text alone.
   Skip this path for serial plates, barcodes, damage reports, condition records
   and requests for unaltered originals. Keep any existing evidence photos.
2. Request a straightened, tightly framed cutout on pure white with shadows
   reduced. Preserve the original perspective, proportions, hardware, lettering
   and wear. Do not reconstruct hidden parts or combine different views.
3. Compare the result with the original. Check the logo, model, ports, controls,
   vents, mounting holes and included parts. Reject misleading changes. Minor
   texture differences are acceptable for presentation only. Never infer facts,
   identifiers or condition from an edited image.
4. Save the returned image bytes to a temporary file. For a base64 data URL,
   decode the payload after the comma. Check the format and dimensions and
   confirm that the file opens. Use the matching extension. A preview alone
   cannot be uploaded. Caption the native image “AI-edited presentation image”
   with the equipment name. Follow the upload and verification steps below.

If the editor cannot access the source, the result fails review or the required
file is unavailable, complete the supported record and explain the missing photo
once. On iPhone suggest Share → Save to Files, then attach through Files. Avoid
repeat requests and placeholder blocks. Resume on the established page.

## Original files

1. Keep the original unchanged. Use deterministic, non-generative editing tools.
   Correct orientation and rotate each distinct item to level its main edges.
   Keep kit layout, scale and proportions. Avoid perspective distortion.
2. Mask the entire background, including visible gaps and cast shadows on the
   surface. Composite onto solid white (#FFFFFF). Preserve the actual item,
   including white edges, cables, labels, markings and wear. Remove shadows on
   the item by default where feasible. Correct uneven illumination locally using
   original pixels. Inspect edges and markings for lost contrast or color shifts.
   Retain and disclose residual shadows if removing them would obscure detail.
   Never invent surfaces, retouch condition, or reconstruct obscured details.
3. Crop tightly with a modest even margin. Inspect at full size against the
   source for clipped parts, halos, residual surroundings and changed details.
   Save a cleanly named PNG. If isolation or rotation would damage evidence,
   fall back to a faithful crop or original and disclose the limitation in chat.

## Upload and verification for both workflows

Upload one image per block with a factual caption. Multiple views do not
imply multiple units. For replacements verify the fresh upload first, then
target only the old image block, retaining its caption and unrelated content.
Fetch the saved file when possible and compare it to the prepared image.
Distinguish file verification from seeing the rendered Notion page.

## Estimates

Only estimate dimensions when asked. Use a short range and state which dimension
it describes, what visual scale it uses, and that it is approximate. Account for
perspective. A shoe without known dimensions is a weak reference. If the item is
packed, estimate the visible packed case only; do not infer opened dimensions
from an assumed folding ratio. Do not change between incompatible estimates
without explaining the revision. Keep estimates out of the title unless useful
and explicitly marked approximate.

## Manuals

If requested, prefer an exact manufacturer-hosted PDF. Check the cover/model and
revision before attaching it. A successful download must be a real PDF rather
than an HTML error/login page. Upload/embed the PDF and retain a source link;
do not rely solely on a fragile remote embed. A manual naming multiple models
does not prove that every listed component is physically in the kit.
