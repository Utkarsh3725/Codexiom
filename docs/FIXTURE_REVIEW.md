# Integration fixture review

This update completes the missing Harbor task.toml, Dockerfile and solve.sh; replaces classname-based manifests with actual pytest node IDs produced by Linux calibration; and adds reproducible preparation and Harbor run scripts. It preserves the existing reference patch and baseline archive. The source archive's embedded commit and SHA-256 were checked against a fresh Git archive of the chosen commit in the uploaded snapshot.

The user's macOS default suite passed. A separate sandbox Linux run without `less` failed 24 pager tests and had different parameter IDs and installed package metadata. The new image installs `less`, Git, and Click as an editable package, and calibrates manifests in the image itself. Docker and Harbor runs must still be executed on the user's Mac. The Python base image is a mutable tag and the flit build dependency is range-pinned; this is not a fully byte-for-byte reproducible environment yet.

The fixture is hand-authored integration infrastructure, not one of the five final automatically generated tasks. The factory is not implemented yet. No Harbor rewards have been measured here.
