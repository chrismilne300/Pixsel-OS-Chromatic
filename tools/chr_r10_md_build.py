#!/usr/bin/env python3
"""Reuse exact R08 link-only disposable build; replace only BLE component root."""
import hashlib, pathlib, subprocess, sys, tempfile
root=pathlib.Path(sys.argv[1])
out=pathlib.Path(sys.argv[2])
def gate(p,sha):
    assert hashlib.sha256((root/p).read_bytes()).hexdigest()==sha,p
pins={
 "tools/chr_r08_memory_build.py":"2325e70d436a1022c8037cc45f2bf4e06892853cfcc782edffdc63f5ea96426d",
 "tools/chr_r07_size_matrix.sh":"a17feb1d80d596754acb14f543acbbf01fa2acb996e9399a15f4287d40f793e9",
 "research/chr_r09_bluetooth/md_hat.c":"43239f5284fff40220f540245ecdc9789b4efcab00776d5ce16ed18a595aa253",
 "research/chr_r09_bluetooth/md_hat.h":"332affb223374f7b0bb45d595570aa35b9466b641f0cfcbb21ea9e31189e13a6",
 "research/chr_r09_bluetooth/receiver_gate.c":"433b5bf4064b691d2f67295eb54211f24af1d52dd052daca5c0c4a7cddc5e6bc",
 "research/chr_r09_bluetooth/receiver_gate.h":"72e2d99ffa965c3585bfe86aed5165665085034fdf7af1b55edf7f23e2048927",
 "research/chr_r05_hid/tx_policy.c":"4ff20a8b0be040e031106c7a8ce87465f0bdb55ad88a6069a6ad0134c97da83a",
 "research/chr_r05_hid/tx_policy.h":"5db0f5a72c76ee652546c2cc57cf4aba337170455aed517039de2f6a78dcbbf1",
 "research/chr_r06_telemetry/supervisor.c":"36bac06a1a128cbf32e221b0bc7e18fbc467d71555be345b4dd81d2118fe656e",
 "research/chr_r06_telemetry/supervisor.h":"4e3b7b36d7570ec5f1633d89578a5abdae1984ac5331ed7a109f75c8afdd0dd7",
}
for p,sha in pins.items():gate(p,sha)
print("R10_PRIOR_SOURCE_GATE_PASS files="+str(len(pins)),flush=True)
with tempfile.TemporaryDirectory(prefix="chr-r10-r08-") as td:
    p=pathlib.Path(td)/"r08.sh"
    subprocess.run([sys.executable,str(root/"tools/chr_r08_memory_build.py"),str(root/"tools/chr_r07_size_matrix.sh"),str(p)],check=True)
    s=p.read_text()
def after(line,addition):
    global s
    assert s.count(line)==1,line
    s=s.replace(line,line+"\n"+addition)
after('echo "R08_LINK_ONLY_MEMORY_PROBE_ADDED"', '''cp /research/research/chr_r09_bluetooth/{md_hat.c,md_hat.h,receiver_gate.c,receiver_gate.h} components/chr_r05_hid/
cp /research/research/chr_r06_telemetry/{supervisor.c,supervisor.h} components/chr_r05_hid/
cp /research/research/chr_r10_md/{esp_adapter.c,md_transport.c,md_transport.h} components/chr_r05_hid/
sed -i 's/"pad.c"/"pad.c" "md_hat.c" "receiver_gate.c" "supervisor.c" "md_transport.c"/; s/chr_r05_link_probe/chr_r10_link_probe/' components/chr_r05_hid/CMakeLists.txt
echo "R10_MD_LINK_ONLY_REPLACED_BLE_ROOT"''')
s=s.replace('chr_r05_link_probe','chr_r10_link_probe')
# Restore the exact CMake substitution above after changing audit names.
s=s.replace('s/chr_r10_link_probe/chr_r10_link_probe/','s/chr_r05_link_probe/chr_r10_link_probe/')
after('  echo "R08_MEMORY_ROOTS_PRESENT_NO_DIRECT_CALL_FOUND"', '''  for symbol in chr_md_tick chr_r09b_hat_from_pad chr_r09_tick chr_r09_arm chr_r09_remote_neutral chr_sup_tick; do
    grep -E " [Tt] $symbol$" "$tmp/symbols"
  done
  if grep -E " [Tt] chr_r05_link_probe$" "$tmp/symbols"; then exit 1; fi
  echo "R10_MD_ROOTS_PRESENT_OLD_ROOT_ABSENT"''')
after('  echo "APP_BYTES=$bytes R06_MATCHED_BYTES=$baseline SAVED_BYTES=$((baseline-bytes)) FACTORY_BYTES=1048576 REMAINING_BYTES=$((1048576-bytes))"', '''  echo "R10_APP_BYTES=$bytes R08_MATCHED_BYTES=874192 R10_DELTA_BYTES=$((bytes-874192))"''')
out.write_text(s)
