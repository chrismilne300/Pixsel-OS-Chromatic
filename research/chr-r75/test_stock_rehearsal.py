"""Synthetic tests, no device or firmware I/O."""
import copy
import json
from classify_stock_rehearsal import classify, EXE, ARCHIVE, BLOCKED, ID

stamp = "2026-12-31T20:00:00.0000000Z"
report = dict(schema="pixsel.chromatic.diagnostics/2", tool="CHR-USB-R02",
              created_utc=stamp, exe_sha256=EXE, archive_sha256=ARCHIVE,
              blocked_stages=BLOCKED, firmware_loaded=False, cart_commands=False,
              sd_sectors_read=0, stock_boot="OWNER_CONFIRMED_NORMAL",
              inventory={"Links":[{"Status":"OK","Service":"WinUSB"}],
                         "Composite":[{"Status":"OK"}]},
              scan=dict(attempted=True, status="FPGA_ID_MATCH", termination_confirmed=True,
                        exit_code=0, identity=ID, stdout_length=128, stderr_length=0))
obs = dict(receipt_created_utc=stamp, same_unit=True, empty_slot_throughout=True,
           usb_unplugged_before=True, usb_unplugged_after=True, normal_stock_boot_before=True,
           normal_stock_boot_after=True, ordinary_power_switch_cycle=True, one_scan_only=True,
           anomaly=False, power_source="OFFICIAL_MODRETRO_RECHARGEABLE",
           fpga_before="18.14", fpga_after="18.14")
results = []
def test(name, r, o, good=False):
    result = classify(r, o)
    assert (result["status"] != "HOLD") == good, (name, result)
    assert not any(result[k] for k in ("device_attested", "reload_qualified",
                  "programming_authorized", "usb03_08_authorized", "custom_recovery_proven"))
    results.append({"case":name, "pass":True, "expected_status":result["status"]})

test("synthetic_consistent", report, obs, True)
for k in report:
    r = copy.deepcopy(report); del r[k]; test("missing_report_"+k, r, obs)
for k in obs:
    o = copy.deepcopy(obs); del o[k]; test("missing_observation_"+k, report, o)
for k,v in [("firmware_loaded",True),("cart_commands",True),("sd_sectors_read",False),
            ("exe_sha256","wrong"),("archive_sha256","wrong"),("stock_boot","OWNER_REPORTED_FAILURE"),
            ("blocked_stages",[])]:
    r=copy.deepcopy(report); r[k]=v; test("bad_"+k,r,obs)
for k,v in [("attempted",False),("exit_code",False),("status","TIMEOUT"),
            ("termination_confirmed",False),("identity",{"idcode":"wrong"}),
            ("stdout_length",0)]:
    r=copy.deepcopy(report); r["scan"][k]=v; test("bad_scan_"+k,r,obs)
for k,v in [("Links",[]),("Links",report["inventory"]["Links"]*2),
            ("Composite",[]),("Links",[{"Status":"OK","Service":"other"}])]:
    r=copy.deepcopy(report); r["inventory"][k]=v; test("bad_inventory_"+str(v),r,obs)
for k,v in [("fpga_after","18.15"),("fpga_before",None),("anomaly",True),
            ("one_scan_only",False),("receipt_created_utc","wrong")]:
    o=copy.deepcopy(obs); o[k]=v; test("bad_observation_"+k,report,o)
test("malformed_inputs", [], None)
print(json.dumps({"scope":"SYNTHETIC_ONLY", "passed":len(results), "total":len(results),
                  "hardware_tested":False, "cases":results}, indent=2))
