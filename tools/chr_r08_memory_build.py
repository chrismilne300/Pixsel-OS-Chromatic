"""Derive R08's link-only build from qualified R07, with exact source gate."""
import hashlib
import sys
from pathlib import Path

source = Path(sys.argv[1]).read_bytes()
assert hashlib.sha256(source).hexdigest() == "a17feb1d80d596754acb14f543acbbf01fa2acb996e9399a15f4287d40f793e9"
s = source.decode()
def after(line, addition):
    global s
    assert s.count(line)==1, line
    s=s.replace(line,line+"\n"+addition)
after('cp /research/research/chr_r05_hid/{CMakeLists.txt,esp_adapter.c,tx_policy.c,tx_policy.h} components/chr_r05_hid/', '''cp /research/research/chr_r08_memory/{probe.c,probe.h,memory_gate.c,memory_gate.h} components/chr_r05_hid/
sed -i 's/"pad.c"/"pad.c" "probe.c" "memory_gate.c"/; s/REQUIRES esp_hid bt/REQUIRES esp_hid bt lvgl/' components/chr_r05_hid/CMakeLists.txt
cat >> components/chr_r05_hid/CMakeLists.txt <<'R08CMAKE'
target_link_libraries(${COMPONENT_LIB} INTERFACE "-Wl,-u,chr_r08_mem_probe" "-Wl,-u,chr_r08_mem_gate")
R08CMAKE
echo "R08_LINK_ONLY_MEMORY_PROBE_ADDED"''')
after('  xtensa-esp32-elf-objdump -d build/mcu_fw.elf > "$tmp/disassembly"', '''  for symbol in chr_r08_mem_probe chr_r08_mem_gate; do
    grep -E " [Tt] $symbol$" "$tmp/symbols"
    if grep -E "call[048x]+.*<$symbol>" "$tmp/disassembly"; then
      echo "R08_UNEXPECTED_DIRECT_CALL"; exit 1
    fi
  done
  echo "R08_MEMORY_ROOTS_PRESENT_NO_DIRECT_CALL_FOUND"''')
Path(sys.argv[2]).write_text(s)
