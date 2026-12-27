#!/usr/bin/env python3
"""Host harness with pinned actual IDF report parser; HIDD transport mocked."""
import argparse,hashlib,pathlib,subprocess,tempfile
p=argparse.ArgumentParser()
p.add_argument("idf",type=pathlib.Path)
p.add_argument("--prior-root",type=pathlib.Path,default=pathlib.Path.cwd()/"research")
p.add_argument("--cc",default="cc")
a=p.parse_args()
here=pathlib.Path(__file__).resolve().parent.parent/"research/chr_r10_md"
pins={
 "chr_r04_pad/pad.c":"b30d578d69cf04f44f56c320849ce031d9327e7f039a5bbd4b18c3af0a51e54e",
 "chr_r04_pad/pad.h":"fdb3775a0913e7200e8da6e7315fee716859c0a6c2dc28b6dd15a5bbf7b414b1",
 "chr_r09_bluetooth/md_hat.c":"43239f5284fff40220f540245ecdc9789b4efcab00776d5ce16ed18a595aa253",
 "chr_r09_bluetooth/md_hat.h":"332affb223374f7b0bb45d595570aa35b9466b641f0cfcbb21ea9e31189e13a6",
 "chr_r09_bluetooth/receiver_gate.c":"433b5bf4064b691d2f67295eb54211f24af1d52dd052daca5c0c4a7cddc5e6bc",
 "chr_r09_bluetooth/receiver_gate.h":"72e2d99ffa965c3585bfe86aed5165665085034fdf7af1b55edf7f23e2048927",
 "chr_r05_hid/tx_policy.c":"4ff20a8b0be040e031106c7a8ce87465f0bdb55ad88a6069a6ad0134c97da83a",
 "chr_r05_hid/tx_policy.h":"5db0f5a72c76ee652546c2cc57cf4aba337170455aed517039de2f6a78dcbbf1",
 "chr_r06_telemetry/supervisor.c":"36bac06a1a128cbf32e221b0bc7e18fbc467d71555be345b4dd81d2118fe656e",
 "chr_r06_telemetry/supervisor.h":"4e3b7b36d7570ec5f1633d89578a5abdae1984ac5331ed7a109f75c8afdd0dd7",
}
idf={
 "components/esp_hid/include/esp_hidd.h":"3e1bfc2c06f3cbec0c34f577ff71518ec6ca299c",
 "components/esp_hid/include/esp_hidd_transport.h":"ee8d681be4a4224d7a49c8e0d4fff4e14e92030a",
 "components/esp_hid/include/esp_hid_common.h":"d3dfc204b8f7948468192b60a81b31e4b3466fdc",
 "components/esp_hid/src/esp_hid_common.c":"364073ed9cb07a103d5625ae2613ccfdc6fc1324",
}
for f,sha in pins.items():assert hashlib.sha256((a.prior_root/f).read_bytes()).hexdigest()==sha,f
def blob(d):return hashlib.sha1(b"blob "+str(len(d)).encode()+b"\0"+d).hexdigest()
with tempfile.TemporaryDirectory(prefix="chr-r10-md-") as tmp:
    root=pathlib.Path(tmp)
    for f,sha in idf.items():
        d=(a.idf/f).read_bytes()
        assert blob(d)==sha,f
        (root/pathlib.Path(f).name).write_bytes(d)
    print(f"R10_HOST_SOURCE_GATE_PASS prior={len(pins)} idf={len(idf)}",flush=True)
    # Public HIDD types/prototypes exact; no SDK lifecycle or transport.
    for f,s in {
        "sdkconfig.h":"#pragma once\n#define CONFIG_GATTS_ENABLE 0\n",
        "esp_err.h":"#pragma once\ntypedef int esp_err_t;\n#define ESP_OK 0\n",
        "esp_event.h":"#pragma once\n#include <stdbool.h>\n#include <stdint.h>\n#define ESP_EVENT_ANY_ID -1\n#define ESP_EVENT_DECLARE_BASE(X) extern const char* X\ntypedef void (*esp_event_handler_t)(void *,const char *,int32_t,void *);\n",
        "esp_log.h":"#include <stdlib.h>\n#define ESP_LOGE(...) ((void)0)\n",
        "nimble/nimble_port.h":"#pragma once\nint nimble_port_init(void);\nint nimble_port_deinit(void);\n",
    }.items():
        path=root/f;path.parent.mkdir(exist_ok=True,parents=True);path.write_text(s)
    includes=[root,here]+sorted({a.prior_root/pathlib.Path(f).parent for f in pins})
    cc=[a.cc,"-std=c11","-O1","-g","-fsanitize=address,undefined","-fno-sanitize-recover=all"]
    for x in includes:cc+=["-I",str(x)]
    obj=root/"parser.o"
    subprocess.run(cc+["-c",str(root/"esp_hid_common.c"),"-o",str(obj)],check=True)
    files=[here/f for f in ("md_transport.c","esp_adapter.c")]
    files += [here.parent/"chr_r10_md_test"/"test_md_transport.c"]
    files += [a.prior_root/f for f in pins if f.endswith(".c")]
    exe=root/"test"
    subprocess.run(cc+["-Wall","-Wextra","-Werror","-Wno-enum-compare"]+list(map(str,files))+[str(obj),"-o",str(exe)],check=True)
    subprocess.run([str(exe)],check=True,timeout=20)
