# XR32: response to the review of December 2026 (base SVN r12425)

This branch holds only documents, patch files, logs and lab tools. It answers prissi's review in the forum thread "Simutrans 32-bit graphics" (posts #117 and #118).

It is a proposal for review. Nothing in it is approved, and nothing is committed to SVN.

## Code branches

| Branch | Content |
| --- | --- |
| `xr32/upstream-stage-2-r12425` | five small Standard patches on r12425 (S2-1 … S2-5). No XR32 code. |
| `xr32/trunk-integration-r12425` | the XR32 tree ("patch2") rebased onto r12425 plus stage 2, with the `stlab_` names replaced |

The earlier branches on r12423 are unchanged.

## Reading order

1. `XR32-PRISSI-FEEDBACK-AUDIT.md`: each point of the review and what was done about it.
2. `XR32-STAGE-2-PATCHSET.md`: the five small patches, with how they apply, build and test.
3. `XR32-SIMGRAPH0-COLOR-PRECISION.md` and `XR32-NOSPECIAL-IMPLEMENTATION.md`: the two patches with a measurable effect or a format question.
4. `XR32-GET-SYSTEM-COLOR-MIGRATION.md` and `XR32-PRODUCTION-NAMING-CLEANUP.md`: the XR32 tree.
5. `XR32-UPSTREAM-MERGED-PATCH-ANALYSIS.md` and `XR32-UPSTREAM-CONVERGENCE-MATRIX.md`: what r12424/r12425 took, and where every earlier patch is now.
6. `XR32-MAINTAINER-FEEDBACK-VALIDATION.md`: all measurements and their controls.
7. `XR32-INTEGRATION-STATUS.md`: the state of each part, and the open questions.

## Folders

- **`patches/`:** S2-1 … S2-5 in `svn diff` layout. Apply them with `patch -p0` from the trunk root. They are hashed in `SHA256SUMS`.
- **`logs/`:** the raw logs the documents cite. `$LAB` stands for the lab's working folder.
- **`tools/`:** the lab scripts and unit tests that produced the logs. They are for reproduction only, not for the trunk. The scripts expect the lab's folder layout.
