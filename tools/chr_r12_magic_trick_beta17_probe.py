#!/usr/bin/env python3
"""Reproduce selected Magic Trick beta.17 host-only upstream fixtures.
Pass a source checkout/extract. No downloads, real device or firmware I/O.
"""
import hashlib
from pathlib import Path
import importlib.abc
import importlib.util
import os
import socket
import subprocess
import sys
import tempfile
import unittest

REV="1d687d20de6303ba2d55ad99300f57967600ab0d"
BLOBS={
"installer/cartridge.py":"1b72b0dfd1afa2057115a7bfc7374c13cea5fa5d",
"installer/library.py":"a8b73c226e589d0bc6b06cafad24b081ebe03839",
"installer/tests/test_cartridge.py":"3317dd4802affba9f6ddf80cd8f8e0452391d0fc",
"mcu/tests/host/nes_rom_test.c":"f386f90ed9ec77deb3ec1c13dbf21bbff9c182ab",
"mcu/main/nes_rom.h":"522e1787a5fb9cc876faddd3f39c2a3bdf8258fd",
"mcu/tests/host/core_switch_test.c":"5a5b5a67802fb8aada0bfb007a67b700d36ab9bc",
"mcu/main/core_switch.c":"35206c50c65332f4030e94ca9553770414958bb1",
"mcu/main/core_switch.h":"abaff10ff7cab07d36d1ee6c7b21ecda64119c11",
"mcu/main/last_game.c":"87ae514eb7979b4c3d99a652afec74a56dad574a",
"mcu/main/last_game.h":"f56e7622b8b3351f66613e02fa7d961f30c81bf6",
"mcu/main/cart_store.h":"eba92eaf459f7c40775c9d33b0f179f9b5c40db2",
"mcu/main/fpga_tx.h":"0feac6227b235e148be6e569562a6b95a3f7ceac",
"mcu/components/common/rom_title.c":"c8ae8d37c4b1eb50ebb2e949da0272f7e6910f61",
"mcu/components/common/rom_title.h":"ce2b1c9773f84404f20b47e49050b896a9afad3e",
"mcu/tests/host/stubs/esp_err.h":"01309adc3dd2f52f586cf3ae0448a084306bd8c0",
"mcu/tests/host/stubs/nvs.h":"d4464ee282156b9347fee6e2c5b92c10de7f5426",
"mcu/tests/host/stubs/esp_random.h":"947267b9d9befb38b8efa34ab972679dbb4c7e7a",
"mcu/tests/host/stubs/freertos/FreeRTOS.h":"10e7f5ced0088f0e88c4f34d5c0e25e2c6f69317",
"mcu/tests/host/stubs/freertos/task.h":"6379f5b0788c2d21c02a33b1e7918cb212e0ead6",
}
SKIP={"test_more_than_ten_games_and_box_art","test_full_cart_and_names","test_own_art_needs_its_check"}
def verify(root):
    for filename,expected in BLOBS.items():
        data=(root/filename).read_bytes()
        actual=hashlib.sha1(b"blob "+str(len(data)).encode()+b"\0"+data).hexdigest()
        if actual != expected:
            raise SystemExit("wrong source: "+filename)
        print(actual,filename,flush=True)
def deny(*args,**kwargs):
    raise RuntimeError("fixture-only access gate")
def native_tests(root):
    common=["gcc","-Wall","-Wextra","-Werror","-I","mcu/main","-I","mcu/tests/host/stubs"]
    with tempfile.TemporaryDirectory(prefix="chr-r12-host-") as tmp:
        nes=Path(tmp)/"nes"
        subprocess.run(common+["-std=c11","mcu/tests/host/nes_rom_test.c","-o",str(nes)],cwd=root,check=True)
        subprocess.run([str(nes)],check=True)
        print("PASS NES parser normal",flush=True)
        subprocess.run(common+["-std=c11","-fsanitize=address,undefined","-fno-omit-frame-pointer","mcu/tests/host/nes_rom_test.c","-o",str(nes)],cwd=root,check=True)
        subprocess.run([str(nes)],env={**os.environ,"ASAN_OPTIONS":"detect_leaks=0"},check=True)
        print("PASS NES parser ASan/UBSan; leak checks disabled",flush=True)
        cs=Path(tmp)/"core"
        subprocess.run(common+["-std=gnu11","-I","mcu/components/common","mcu/tests/host/core_switch_test.c","mcu/main/core_switch.c","mcu/main/last_game.c","mcu/components/common/rom_title.c","-o",str(cs)],cwd=root,check=True)
        subprocess.run([str(cs)],check=True)
def python_tests(root):
    sys.dont_write_bytecode=True
    sys.path.insert(0,str(root/"installer"))
    # Import standard dependencies before replacing socket constructor (ssl
    # subclasses the real class during import); pinned modules only define APIs.
    import library
    spec=importlib.util.spec_from_file_location("test_cartridge",root/"installer/tests/test_cartridge.py")
    mod=importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    socket.socket=deny
    class NoSerial(importlib.abc.MetaPathFinder):
        def find_spec(self,name,path=None,target=None):
            if name.split(".")[0]=="serial":
                raise ImportError("fixture-only")
    sys.meta_path.insert(0,NoSerial())
    library.WifiTarget.__init__=deny
    library.UsbTarget.__init__=deny
    suite=unittest.TestSuite()
    for group in unittest.defaultTestLoader.loadTestsFromModule(mod):
        for case in group:
            if case._testMethodName in SKIP: print("EXCLUDED binary asset test",case.id(),flush=True)
            else: suite.addTest(case)
    if suite.countTestCases()!=13: raise SystemExit("Unexpected test count")
    return unittest.TextTestRunner(verbosity=2).run(suite).wasSuccessful()
if __name__=="__main__":
    if len(sys.argv)!=2: raise SystemExit("Usage: chr_r12_magic_trick_beta17_probe.py /local/beta17/source")
    root=Path(sys.argv[1]).resolve()
    print("Revision",REV, "Python",sys.version.split()[0],flush=True)
    subprocess.run(["gcc","--version"],check=True)
    verify(root)
    native_tests(root)
    raise SystemExit(0 if python_tests(root) else 1)
