#!/usr/bin/env python3
"""Source-gated offline harness: no physical/radio access."""
import argparse, hashlib, pathlib, re, subprocess, tempfile
UPSTREAM={
"main/adapter/adapter.h":"7319ec3d8896254344a95d9c94f36012c919ee27",
"main/adapter/adapter.c":"9310da85b1a2d6273d1c1945bc8c81b6f2bfbdb9",
"main/bluetooth/host.c":"25edb3d52564e07582b5d72c3c8404121459000f",
"main/adapter/hid_parser.c":"c9327e7a9810b65b1057117f9d1fd1fb53cbafc2",
"main/adapter/hid_parser.h":"6b2dfd36ddb31b877fb0c87481d248a2449947ef",
"main/adapter/wireless/hid_generic.c":"2ef13e626f2e653aeb22c82e1829ed20e9326b25",
"main/adapter/wireless/hid_generic.h":"b9e7aeca06dadfe32686d9305799ab2256204829",
"main/adapter/mapping_quirks.c":"98e88672061e9d99c74f0373e79ec4e25340b26f",
"main/adapter/mapping_quirks.h":"63a1ba8c31c894a7b10c0e35c17924b88096394b",
"main/zephyr/usb_hid.h":"3e08955061e5c7264f40ec118c94b9a978d648d3",
"main/zephyr/types.h":"1de1e570865c4bbdab8f12c06c7377bc85f54098",
"main/zephyr/atomic.h":"638302dd7c1ba7564125f7829a61c08337b4a969",
"main/tools/util.h":"6061e287f604ad3ec3b31f5d73828696e2dc69b9",
"main/bluetooth/hci.c":"9217881bb90e996ba0ada7b1ef9bdbc8c4a981ed",
"main/bluetooth/att_hid.c":"afc679ea2cdab1cda6fb16dba4c9b7ff6de6a416",
"main/adapter/config.c":"521be074b94d4d1babb8bc5d97ca05cd79ef4d71",
"main/adapter/config.h":"ca9ba36ee34563751a5d8d4b39fe448734e09d23",
"main/adapter/wired/genesis.c":"1d94ea57ae0da15f899fb82f9032092a571077ef",
"main/adapter/wired/genesis.h":"d17a524d2a2fd407e530aa9ab8f23787a8513390",
"main/adapter/wired/wired.h":"7a4d47aa70ed3940eeaf974048ba259d1850d5de"}
PRIOR={
"chr_r04_pad/pad.c":"b30d578d69cf04f44f56c320849ce031d9327e7f039a5bbd4b18c3af0a51e54e",
"chr_r04_pad/pad.h":"fdb3775a0913e7200e8da6e7315fee716859c0a6c2dc28b6dd15a5bbf7b414b1",
"chr_r05_hid/esp_adapter.c":"55daaebe4faa504705e274a2f141971ad4a9d5374c0eb3cadae44e7c6e5b9d8c",
"chr_r05_hid/tx_policy.c":"4ff20a8b0be040e031106c7a8ce87465f0bdb55ad88a6069a6ad0134c97da83a",
"chr_r05_hid/tx_policy.h":"5db0f5a72c76ee652546c2cc57cf4aba337170455aed517039de2f6a78dcbbf1",
"chr_r06_telemetry/supervisor.c":"36bac06a1a128cbf32e221b0bc7e18fbc467d71555be345b4dd81d2118fe656e",
"chr_r06_telemetry/supervisor.h":"4e3b7b36d7570ec5f1633d89578a5abdae1984ac5331ed7a109f75c8afdd0dd7"}
def blobsha(d):return hashlib.sha1(b"blob "+str(len(d)).encode()+b"\0"+d).hexdigest()
def write(root,p,d):
    path=root/p;path.parent.mkdir(parents=True,exist_ok=True);path.write_bytes(d)
def fragment(d,a,b):return b"".join(d.splitlines(keepends=True)[a-1:b])
def main():
    p=argparse.ArgumentParser();p.add_argument("blueretro",type=pathlib.Path)
    p.add_argument("--prior-root",type=pathlib.Path,default=pathlib.Path.cwd()/"research")
    p.add_argument("--staged-root",type=pathlib.Path)
    p.add_argument("--idf",type=pathlib.Path,required=True);p.add_argument("--cc",default="cc");a=p.parse_args()
    here=pathlib.Path(__file__).resolve().parent.parent/"research/chr_r09_bluetooth"
    exact={}
    for f,sha in UPSTREAM.items():
        d=(a.blueretro/f).read_bytes()
        if blobsha(d)!=sha:raise ValueError(f"upstream hash mismatch: {f}")
        exact[f]=d
    prior={}
    for f,sha in PRIOR.items():
        source=a.staged_root/("chr-"+f.split("/")[0].split("_")[1])/"research"/f if a.staged_root else a.prior_root/f
        d=source.read_bytes()
        if hashlib.sha256(d).hexdigest()!=sha:raise ValueError(f"research hash mismatch: {f}")
        prior[f]=d
    print(f"R09_BLUERETRO_SOURCE_GATE_PASS files={len(exact)} prior_files={len(prior)}",flush=True)
    m=re.search(rb"static const uint8_t map\[\]=\{([^}]+)\};",prior["chr_r05_hid/esp_adapter.c"]);assert m
    desc=bytes(int(v,16) for v in re.findall(rb"0x([0-9a-fA-F]{2})\b",m.group(1)))
    assert hashlib.sha256(desc).hexdigest()=="207597e6bae300a957f5af3a9eb9e90ec689111e38da8a71bf91c1c6d511dd19"
    with tempfile.TemporaryDirectory(prefix="chr-r09-bt-") as t:
        root=pathlib.Path(t)
        for f,d in exact.items():
            if f not in ("main/adapter/adapter.c","main/bluetooth/host.c","main/bluetooth/hci.c","main/bluetooth/att_hid.c"):
                write(root,f[5:],d)
        for f,d in prior.items():
            if not f.endswith("esp_adapter.c"):write(root,"prior/"+f,d)
        bridge=fragment(exact["main/bluetooth/host.c"],713,748)
        const=fragment(exact["main/adapter/adapter.c"],27,41)
        assert bridge.startswith(b"void bt_host_bridge(") and bridge.rstrip().endswith(b"}")
        assert const.startswith(b"const uint32_t hat_to_ld_btns")
        write(root,"upstream_bridge_fragment.h",bridge)
        cfg=exact["main/adapter/config.c"]
        adapter=exact["main/adapter/adapter.c"]
        write(root,"upstream_md_fragments.h",fragment(cfg,114,116)+fragment(cfg,217,252)+fragment(adapter,51,216)+fragment(adapter,238,408))
        write(root,"upstream_constants.c",b'#include "adapter/adapter.h"\n#include "tools/util.h"\n'+const)
        write(root,"lab18n_map.h",b"static uint8_t lab18n_map[]={"+b",".join(hex(v).encode() for v in desc)+b"};\n")
        write(root,"esp_attr.h",b"#pragma once\n#define IRAM_ATTR\n#define DRAM_ATTR\n")
        write(root,"esp_heap_caps.h",b"#pragma once\n#include <stdlib.h>\n#define MALLOC_CAP_32BIT 1\nstatic inline void *heap_caps_aligned_alloc(size_t a,size_t n,unsigned c){(void)a;(void)c;return calloc(1,n);}\n")
        write(root,"tests/cmds.h",b"#pragma once\n#define TESTS_CMDS_LOG(...) ((void)0)\n")
        write(root,"bluetooth/mon.h",b"#pragma once\n#define bt_mon_log(...) ((void)0)\n#define BT_MON_LOG(...) ((void)0)\n")
        write(root,"system/manager.h",b"#pragma once\n#define SYS_MGR_CMD_WIRED_RST 1\nvoid sys_mgr_cmd(unsigned);\n")
        write(root,"driver/gpio.h",b"#pragma once\n")
        write(root,"quiet.h",b"#include <stdio.h>\n#define printf(...) ((void)0)\n")
        # Upstream unaligned word loads rely on packet storage; padded fixture.
        # Disable alignment sanitizer for Xtensa-specific style on host only.
        common=[a.cc,"-std=gnu11","-O1","-g","-DBLUERETRO","-DCONFIG_ATOMIC_OPERATIONS_BUILTIN",
            "-fsanitize=address,undefined","-fno-sanitize=alignment","-fno-sanitize-recover=all","-fno-strict-aliasing","-ffunction-sections","-fdata-sections",
            "-I",str(root),"-I",str(here)]
        for d in ("chr_r04_pad","chr_r05_hid","chr_r06_telemetry"):common+=["-I",str(root/"prior"/d)]
        objs=[]
        for n in ("adapter/hid_parser.c","adapter/wireless/hid_generic.c","adapter/mapping_quirks.c","upstream_constants.c"):
            obj=root/(pathlib.Path(n).stem+".o")
            subprocess.run(common+["-include",str(root/"quiet.h"),"-c",str(root/n),"-o",str(obj)],check=True,timeout=60)
            objs.append(str(obj))
        ours=[str(here/"test_receiver.c"),str(here/"receiver_gate.c")]
        ours += [str(root/"prior"/f) for f in PRIOR if f.endswith(".c") and not f.endswith("esp_adapter.c")]
        exe=root/"repro"
        subprocess.run(common+["-Wall","-Wextra","-Werror","-Wno-format","-Wno-address-of-packed-member","-Wno-sign-compare"]+ours+objs+["-lm","-o",str(exe)],check=True,timeout=60)
        subprocess.run([str(exe)],check=True,timeout=15)
        md_obj=root/"genesis.o"
        subprocess.run(common+["-include",str(root/"quiet.h"),"-c",str(root/"adapter/wired/genesis.c"),"-o",str(md_obj)],check=True,timeout=60)
        md=root/"md_repro"
        subprocess.run(common+["-Wall","-Wextra","-Werror","-Wno-format","-Wno-address-of-packed-member","-Wno-sign-compare","-Wno-unused-variable"]+[str(here/"test_md_hat.c"),str(here/"md_hat.c"),str(root/"prior/chr_r04_pad/pad.c")]+objs+[str(md_obj),"-Wl,--gc-sections","-lm","-o",str(md)],check=True,timeout=60)
        subprocess.run([str(md)],check=True,timeout=15)
        esp=root/"esp"
        for f,sha in {
            "components/esp_hid/include/esp_hid_common.h":"d3dfc204b8f7948468192b60a81b31e4b3466fdc",
            "components/esp_hid/src/esp_hid_common.c":"364073ed9cb07a103d5625ae2613ccfdc6fc1324"
        }.items():
            d=(a.idf/f).read_bytes()
            if blobsha(d)!=sha:raise ValueError(f"IDF hash mismatch: {f}")
            write(esp,pathlib.Path(f).name,d)
        write(esp,"esp_log.h",b"#include <stdlib.h>\n#define ESP_LOGE(...) ((void)0)\n")
        write(esp,"esp_err.h",b"")
        e=root/"esp_repro"
        subprocess.run([a.cc,"-std=c11","-O1","-g","-fsanitize=address,undefined",
            "-fno-sanitize-recover=all","-I",str(esp),"-I",str(here),
            str(esp/"esp_hid_common.c"),str(here/"test_esp_map.c"),"-I",str(root/"prior/chr_r04_pad"),"-o",str(e)],check=True,timeout=60)
        subprocess.run([str(e)],check=True,timeout=15)
if __name__=="__main__": main()
