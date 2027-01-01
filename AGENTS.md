# PIXSEL STUDIOS — Development Rules (PS-DEV-01)
Adopted 28 December 2026 for all Pixsel Studios development. Apply alongside project-specific constraints; never weaken protected baselines or hardware approval gates.

**Research first. Recover existing work. Reuse, rotate, mirror, adapt. Replace only when necessary.**

1. **Research before implementation.** Search existing Pixsel repositories, previous branches, handovers, code, test receipts and approved assets. Search external projects, official documentation and community reports to discover whether someone already solved the same problem. Record links, exact revisions, licence, hardware match, maturity and gaps. Do not infer compatibility from names alone.
2. **Reuse before creating.** Prefer qualified internal code, shared modules, fonts, tiles, sprites, artwork, audio (when permitted), toolchains, tests and data formats. Preserve interfaces and avoid parallel implementations. Reuse third-party code/assets only when rights and licence permit; retain attribution and obligations. Treat binary-only/proprietary projects as references or interoperability targets, not reusable source by default.
3. **Rotate, mirror, recolour or rearrange eligible assets instead of redrawing.** Use native hardware flip/rotation facilities where supported and verify visual orientation, collision, palette, tile/sprite budget and performance. Never transform protected third-party artwork as a workaround, flip text or directional indicators blindly, or sacrifice correctness to save bytes.
4. **Adapt the smallest necessary part.** Prefer configuration, wrappers, shared routines or portable adapters over wholesale rewrites. Replace or create only when existing work demonstrably fails requirements, cannot legally be reused, is unsafe, or costs more to adapt than replace. Document the reason and preserve rollback.
5. **Prove before promoting.** Pin source revisions and hashes; run reproducible tests, actual emulator captures for visual changes, and hardware tests only when separately permitted. Label claims as proven, externally reported, model-only or speculative. Compare ROM/RAM, performance, safety and regression costs where relevant. Never represent fixtures as physical tests or invented data as live data.
6. **Take ownership and coordinate.** Use agents when requested to divide bounded tasks; keep a single integration owner, share recovered components, avoid duplicate efforts, publish source, evidence and handover in the project's research branch. Protect approved gameplay, original firmware, physical compatibility and saves; no unapproved physical writes or master promotion.

## Pre-build checkpoint (required for nontrivial features)
- What existing internal implementation or approved asset can be reused?
- Who has already solved this externally, and what source revision, licence and actual hardware evidence exist?
- Can rotation, mirroring, configuration or a narrow adaptation satisfy the requirement?
- What is the smallest unresolved gap, and how will it be tested?
- Why is any proposed replacement necessary, and how will we preserve rollback?

If evidence is missing, investigate first; no repeated demo or new implementation merely to fill a progress report. Small bounded experiments are appropriate when reuse cannot yet be qualified. Retain existing work and recorded features for future integration rather than silently discarding them.

## PS-TEST-01 — One ZIP for owner-run tests (1 January 2027)
For all Pixsel Studios projects whenever Chris is asked to run a local build, diagnostic, emulator or physical hardware test, provide a copy-and-paste PowerShell evidence collector (or include an equivalent one-click collector with the test package). Collect only the relevant test reports, logs, manifests, checksums and requested evidence into one timestamped, project/revision-labelled ZIP on the Windows Desktop. Preserve relative paths, report missing expected files, leave original evidence intact, and print the exact ZIP location. Prefer one ZIP upload rather than asking Chris to locate multiple files or paste long logs. Never collect unrelated personal data, credentials, original games/saves or other protected material by default; include binaries only when needed and authorized. No automatic upload, hardware programming, destructive changes or bypass of qualification gates. Apply on failures as well as successes. Carry this rule into each project's AGENTS.md and test-package handover when working on it.
