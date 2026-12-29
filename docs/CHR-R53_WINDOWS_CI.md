# CHR-R53 — Windows CI receipt

Source commit `45834d7fe539b9e8e89a438c2fdf31a91552dea3`.

[GitHub Actions run 52590411036](https://github.com/chrismilne300/Pixsel-OS-Chromatic/actions/runs/52590411036), job 162730140595. Run and job conclusion: success. Windows PowerShell parser step succeeded and log reports:

```
2026-12-29T18:53:40.0312934Z SELFTEST PASS 18/18 (synthetic input, no device calls)
```

The test invokes only synthetic PowerShell inputs, no real USB/PnP inventory or physical hardware. The delivered ZIP remains SHA256 c3c72a63a6fb8d1e6c00703a0bd4670cad6e9799bdcca18806400919fe2003b2; original README correctly says the local Linux workspace did not have a Windows runtime. This later remote CI confirms the Windows synthetic tests, not owner device compatibility.
