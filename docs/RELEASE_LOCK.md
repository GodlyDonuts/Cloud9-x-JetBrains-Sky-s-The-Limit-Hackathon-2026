# Frozen predictions for the two events

December 17, 2026. The [exploratory plan](RELEASE_PILOT.md) is at 6b41b52. The [comparison rules](RELEASE_PROTOCOL.md) were committed at e78f78a. Version 8c4803b fixed the training coefficients, forecast boundary and scorer. The following SHA-256 was computed and recorded before running the reveal.

- Forecast file · `789d83d525d5866e01d836b8891c75095cc9deb5f0d0391c5e28f0823b116772`
- Coefficients · `dbf34e2054ba1b1d9dd1b4184b0287bc8ad3b39a3b405ae8957ab3464b4716ee`
- Protocol · `dc2ab562289421fba29cf423d61ded3c2e3d231d825c4cb0e0fe8b327034b44c`

The local file contains per-seat predictions, a digest of full ranking records, coverage and source fingerprints. It omits the draft histories used as inputs because a later game can disclose an earlier target. No one needs to open this file during evaluation. The loader sees completed games to validate eligibility. For prediction, the caller sends detached counts, the public prefix and prior games. The scorer verifies the stored predictions and a separate replay before joining targets.

This freeze documents a retrospective procedure. A Git commit by the analyst is not independent registration. No public claim of prospective forecasting or team intent follows.
