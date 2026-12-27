#!/usr/bin/env python3
"""Original pySerial 3.5 Win32 backend exercised with an entirely fake Win32 API.
No USB, hardware, actual Win32 DLL loading or serial port access.
"""
import ctypes
import hashlib
import pathlib
import sys
import types

PINS={"serial/serialwin32.py":"17681ea9a650120c71db1aae9b8881301a40d38c47b34bb0da050e3f5bfbbe00",
      "serial/serialutil.py":"3c84f8c7c319f161a85d6f8db5bedc4f65255714589bdcbeee6f2daf65a17c0a"}
def main():
    assert len(sys.argv)==2,"usage: script /path/to/pyserial-v3.5"
    root=pathlib.Path(sys.argv[1]); source={}
    for path,digest in PINS.items():
        raw=(root/path).read_bytes()
        assert hashlib.sha256(raw).hexdigest()==digest,f"source hash mismatch: {path}"
        source[path]=raw
    calls=[]
    pkg=types.ModuleType("serial")
    pkg.__path__=[]  # no package discovery or real serial imports
    sys.modules["serial"]=pkg
    util=types.ModuleType("serial.serialutil")
    sys.modules[util.__name__]=util
    exec(compile(source["serial/serialutil.py"],"PINNED_serialutil.py","exec"),util.__dict__)
    pkg.__dict__.update({k:v for k,v in util.__dict__.items() if not k.startswith("_")})
    win=types.ModuleType("serial.win32")
    pkg.win32=win
    sys.modules[win.__name__]=win
    class Dummy(ctypes.Structure):
        _fields_=[("unused",ctypes.c_uint32)]
    for name in ("OVERLAPPED","COMMTIMEOUTS","DCB","DWORD"):
        setattr(win,name,Dummy)
    # Only logical test tokens, not Win32 bit values; flags distinguish read/write.
    constants={"GENERIC_READ":1,"GENERIC_WRITE":2,"INVALID_HANDLE_VALUE":-1,
       "FILE_ATTRIBUTE_NORMAL":4,"FILE_FLAG_OVERLAPPED":8,"OPEN_EXISTING":3,
       "MAXDWORD":0xffffffff,"EV_ERR":1,"NOPARITY":0,"ONESTOPBIT":0,
       "RTS_CONTROL_ENABLE":1,"RTS_CONTROL_DISABLE":0,
       "DTR_CONTROL_ENABLE":1,"DTR_CONTROL_DISABLE":0,
       "PURGE_TXCLEAR":1,"PURGE_TXABORT":2,"PURGE_RXCLEAR":4,"PURGE_RXABORT":8,
       "SETRTS":3,"CLRRTS":4,"SETDTR":5,"CLRDTR":6}
    for name,value in constants.items():setattr(win,name,value)
    def fake_create(port,access,*args):
        assert port=="MOCK_ONLY","no actual port names allowed"
        calls.append(("CreateFile",access));return 123
    def fake_state(handle,pointer):
        obj=pointer._obj
        calls.append(("SetCommState",obj.fDtrControl,obj.fRtsControl,obj.BaudRate))
        return True
    def generic(name):
        def inner(*args):
            calls.append((name,));return True
        return inner
    win.CreateFile=fake_create
    win.SetCommState=fake_state
    for name in ("CreateEvent","SetupComm","GetCommTimeouts","SetCommTimeouts",
        "SetCommMask","GetCommState","PurgeComm","CloseHandle","GetOverlappedResult"):
        setattr(win,name,generic(name))
    backend=types.ModuleType("serial.serialwin32")
    sys.modules[backend.__name__]=backend
    exec(compile(source["serial/serialwin32.py"],"PINNED_serialwin32.py","exec"),backend.__dict__)
    for dtr,rts in [(True,True),(False,False),(False,True),(True,False)]:
        calls.clear()
        serial=backend.Serial(port=None,baudrate=115200,timeout=0.1)
        if not(dtr and rts):
            serial.dtr=dtr;serial.rts=rts
        assert not calls, "preconfiguration should not open port"
        serial.port="MOCK_ONLY"
        serial.open()
        original=list(calls)
        assert ("CreateFile",3) in original
        assert ("SetCommState",int(dtr),int(rts),115200) in original
        assert ("PurgeComm",) in original
        serial.close()
        assert ("CloseHandle",) in calls
        assert all(c[0] not in ("WriteFile","ReadFile") for c in calls)
        print(f"PASS: mock open/close with DTR={int(dtr)} RTS={int(rts)} requests read+write handle and SetCommState; no UART write called")
    print("SOURCE-backed Win32 API invocation only: no driver/USB transaction capture and no physical access.")
if __name__=="__main__":main()
