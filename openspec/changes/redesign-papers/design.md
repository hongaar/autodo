# Design: Papers

## Context

Documents live in per-scope folder trees (ARC-006) and arrive by mail (MTR-011) or the file inbox (INB).
The base gives the folder `papers`, `api/contracts/papers.py`, `?area=` and the kit.

## Decisions

**D1. Tiles merge by path, ignoring case**, because the taxonomy bootstrap (ARC-007) gives every area the
same top folders. A folder is addressed in the API by its path, not by one scope's id, so a tile in All
areas opens every area's folder of that path at once. *Alternative:* one tile per area and folder. Rejected:
the screens show one `Bills`, with the area's edge on each paper.

**D2. The year of a paper** is its document date, else its filing date, so undated papers do not vanish
into "older".

**D3. Adding uses the inbox.** The upload is an `inbox_file` with origin `upload`; the screen polls the
paper's state. In All areas it goes to the default area (`Household` unless renamed), and `scope.assign` may still
move it as for every inbox file.

**D4. The file is shown, not rendered by autodo**: PDFs and images are served with their content type and
`Content-Disposition: inline` from the API, inside the CSP of `redesign-base`. No server-side rendering of
pages to images.

## Risks / Trade-offs

- [Two areas with different subfolders under the same tile] → the folder view lists the union, each paper
  with its area's edge.
