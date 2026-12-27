#!/usr/bin/env python3
"""Non-executing, output-limited Kaico OS static dataflow study.

R08's exact entry-rooted graph supplies candidate instruction starts. We
construct a conservative call-split graph with abstract *pointer constants*
only; no hardware access, memory contents, instruction execution/emulator,
command values, code offsets, raw disassembly, archive export or protocol.
"""
from collections import Counter, deque, defaultdict
from hashlib import sha256
from io import BytesIO
from pathlib import Path
from zipfile import ZipFile
import argparse, contextlib, io, json, runpy

from chr_r08_kaico_cfg import walk, gitblob, JP, JR, CALL, RETC, RST, ILLEGAL
from chr_r07_kaico_static import ARCHIVE_SHA, OS_SHA, X_REGS

TABLE_BLOB = "6d5e4f309252ce6fa6b0716738ffdd5a1501747d"
REGS = "BCDEHL"
PAIRS = ("BC", "DE", "HL")
UNKNOWN = (None,) * len(REGS)
CANDIDATES = (0xa000, *X_REGS, 0xbe00, 0xbe80, 0xbf00, 0xbf80)
STOPS = ILLEGAL | {0xc9, 0xd9, 0xe9, 0x10, 0x76}
LIMIT = 2_000_000

def load_table(path):
    b = Path(path).read_bytes()
    assert gitblob(b) == TABLE_BLOB, "opcode table blob mismatch"
    table = json.loads(b)
    base, cb = tuple([table[k][f"0x{i:02X}"] for i in range(256)]
                     for k in ("unprefixed", "cbprefixed"))
    lens = [d["bytes"] for d in base]
    assert all(n in (1,2,3) for n in lens) and lens[0xcb] == 1
    assert all(x["bytes"] == 2 for x in cb)
    lens[0xcb] = 2
    return base, cb, lens

def graph(b, lens, start, header):
    seen, conflicts, stops, hits = walk(b,lens,start,header)
    # Descendants of conflicting starts could themselves be ambiguous; do not
    # continue or publish any dataflow record if R08 reports overlap.
    assert not conflicts, "overlapping decode: dataflow refused"
    roots = {start}
    edges = {}
    for p,n in seen.items():
        op = b[p]
        next_ = p+n
        dests = []
        if op in JP|CALL:
            target = b[p+1]|b[p+2]<<8
            if op in CALL:
                if target in seen: roots.add(target)
                dests.append(next_)  # after call, state is clobbered
            else:
                dests.append(target)
                if op != 0xc3: dests.append(next_)
        elif op in JR:
            d = b[p+1] if b[p+1]<128 else b[p+1]-256
            dests.append((next_+d)&0xffff)
            if op != 0x18: dests.append(next_)
        elif op in RST:
            target=op&0x38
            if target in seen: roots.add(target)
            dests.append(next_)
        elif op not in STOPS:
            dests.append(next_)  # includes conditional return fallthrough
        edges[p] = tuple(dict.fromkeys(d for d in dests if d in seen))
    return seen, roots, edges, hits

def decode(b,p,table):
    return table[1][b[p+1]] if b[p] == 0xcb else table[0][b[p]]

def pair(state, name):
    if name not in PAIRS: return None
    hi,lo = (state[REGS.index(x)] for x in name)
    return None if hi is None or lo is None else (hi<<8)|lo

def value(state,name):
    if name in PAIRS: return pair(state,name)
    if name in REGS and len(name)==1: return state[REGS.index(name)]
    return None

def setreg(s,name,val):
    if name in PAIRS:
        s[REGS.index(name[0])] = None if val is None else (val>>8)&255
        s[REGS.index(name[1])] = None if val is None else val&255
    elif name in REGS and len(name)==1:
        s[REGS.index(name)] = val

def adjust(state,name,delta):
    v = value(state,name)
    if v is None: return None
    return (v+delta)&(0xffff if name in PAIRS else 255)

def join(a,b):
    return tuple(x if x == y else None for x,y in zip(a,b))

def transfer(b,p,desc,state):
    """Only pointer-register byte constants. Calls and all unknown ops kill
    state; known A/flags-only and memory-only operations preserve it."""
    s=list(state)
    m=desc["mnemonic"]; args=desc["operands"]
    if b[p] in CALL|RST: return UNKNOWN
    if m == "LD" and len(args) == 2:
        dst,src=args
        d=dst["name"]; v=None
        if dst["immediate"]:
            if src["immediate"]:
                if src["name"]=="n16": v=b[p+1]|b[p+2]<<8
                elif src["name"]=="n8": v=b[p+1]
                else: v=value(state,src["name"])
            setreg(s,d,v)
        for arg in args:
            if arg.get("increment"): setreg(s,arg["name"],adjust(state,arg["name"],1))
            if arg.get("decrement"): setreg(s,arg["name"],adjust(state,arg["name"],-1))
    elif m in {"INC","DEC"} and len(args)==1:
        a=args[0]
        if a["immediate"]:
            setreg(s,a["name"],adjust(state,a["name"],1 if m=="INC" else -1))
    elif m=="ADD" and len(args)==2 and args[0]["name"]=="HL":
        x,y=pair(state,"HL"),pair(state,args[1]["name"])
        setreg(s,"HL",None if x is None or y is None else (x+y)&0xffff)
    elif m=="POP":
        setreg(s,args[0]["name"],None)
    elif m in {"RLC","RRC","RL","RR","SLA","SRA","SWAP","SRL","RES","SET"}:
        a=args[-1]
        if a["immediate"]: setreg(s,a["name"],None)
    elif m in {"ADD","ADC","SUB","SBC","AND","OR","XOR","CP","BIT","DAA","CPL",
                "SCF","CCF","RLCA","RRCA","RLA","RRA","NOP","JP","JR","RET","RETI",
                "PUSH","LDH","DI","EI","STOP","HALT"}:
        pass
    else:
        return UNKNOWN
    return tuple(s)

def propagate(b,table,roots,edges):
    states={p:UNKNOWN for p in roots if p in edges}
    q=deque(states); pending=set(q); steps=0
    while q:
        p=q.popleft(); pending.remove(p); steps+=1
        assert steps <= LIMIT, "pointer lattice bound exceeded"
        out=transfer(b,p,decode(b,p,table),states[p])
        for nxt in edges[p]:
            new=join(states[nxt],out) if nxt in states else out
            if states.get(nxt)!=new:
                states[nxt]=new
                if nxt not in pending: q.append(nxt);pending.add(nxt)
    return states,steps

def owners(roots,edges):
    # Root labels with a conservative merged (None) state; entry at another
    # known call target is not treated as unambiguous part of the caller.
    labels={p:p for p in roots if p in edges}
    q=deque(labels); pending=set(q); steps=0
    while q:
        p=q.popleft(); pending.remove(p); steps+=1
        assert steps<=LIMIT,"region bound exceeded"
        for d in edges[p]:
            if d in roots: continue
            new=labels[p] if d not in labels or labels[d]==labels[p] else None
            if d not in labels or labels[d]!=new:
                labels[d]=new
                if d not in pending: q.append(d);pending.add(d)
    return labels

def components(edges):
    """Iterative Kosaraju so large code graphs cannot exhaust Python stack."""
    rev={p:[] for p in edges}
    for p,nxt in edges.items():
        for q in nxt: rev[q].append(p)
    marked=set(); order=[]
    for p in edges:
        if p in marked: continue
        marked.add(p); stack=[(p,iter(edges[p]))]
        while stack:
            u,it=stack[-1]
            try: v=next(it)
            except StopIteration: order.append(u);stack.pop();continue
            if v not in marked:
                marked.add(v);stack.append((v,iter(edges[v])))
    labels={}; sizes=Counter()
    for p in reversed(order):
        if p in labels: continue
        labels[p]=p; stack=[p]
        while stack:
            u=stack.pop(); sizes[p]+=1
            for v in rev[u]:
                if v not in labels: labels[v]=p;stack.append(v)
    return labels,sizes

def mem_shapes(desc):
    """Return pair-addressed memory operand/direction candidates only."""
    args=desc["operands"]; m=desc["mnemonic"]; out=[]
    for i,a in enumerate(args):
        if a["immediate"] or a["name"] not in PAIRS: continue
        if m=="LD": dirs=("write",) if i==0 else ("read",)
        elif m in {"ADD","ADC","SUB","SBC","AND","OR","XOR","CP","BIT"}: dirs=("read",)
        elif m in {"INC","DEC","RLC","RRC","RL","RR","SLA","SRA","SWAP","SRL","SET","RES"}: dirs=("read","write")
        else: raise AssertionError("unclassified pointer-memory shape")
        out.extend((a["name"],d) for d in dirs)
    return out

def branch_test(b,p,seen,edges,table,comp,sz):
    # Tightly adjacent accumulator read -> explicit flag test -> conditional
    # direct branch. This is a shape, not proof that the address is a status
    # register. A cyclic classification also checks graph SCC membership.
    d=decode(b,p,table)
    args=d["operands"]
    if d["mnemonic"]!="LD" or len(args)!=2 or args[0]["name"]!="A" or not args[0]["immediate"]: return (False,False)
    t=p+seen[p]
    if t not in seen or t not in edges[p]: return (False,False)
    test=decode(b,t,table)
    if test["mnemonic"] not in {"AND","OR","CP","XOR","BIT"}: return (False,False)
    operands=test["operands"]
    if test["mnemonic"]=="BIT":
        if operands[-1]["name"]!="A" or not operands[-1]["immediate"]: return (False,False)
    elif not operands or operands[0]["name"]!="A" or not all(x["immediate"] for x in operands): return (False,False)
    q=t+seen[t]
    if q not in seen or q not in edges[t] or b[q] not in (JP|JR)-{0xc3,0x18}:return (False,False)
    cond=decode(b,q,table)["operands"][0]["name"]
    # BIT leaves carry alone; AND/OR/XOR force carry to zero. Restrict to
    # tested-value flags, not an unrelated or constant flag.
    if cond not in {"NZ","Z"} and not (test["mnemonic"]=="CP" and cond in {"NC","C"}):return (False,False)
    dests=[v for v in edges[q] if v<=p]
    cyclic=(sz[comp[p]]>1 and comp[p]==comp[t]==comp[q] and any(comp[v]==comp[p] for v in dests))
    return True,cyclic

def analyze(b,table,start=0x100,header=True):
    seen,roots,edges,r08=graph(b,table[2],start,header)
    states,steps=propagate(b,table,roots,edges)
    own=owners(roots,edges)
    comp,sz=components(edges)
    # Only report unique sites, directions and address groups; never raw offsets.
    direct=Counter(); indirect=Counter(); ambiguous=Counter()
    testing=Counter(); polling=Counter(); cyclic=Counter()
    unresolved=Counter(); regions=defaultdict(set); both=defaultdict(lambda:defaultdict(set))
    for p in seen:
        d=decode(b,p,table); op=b[p]
        accesses=[]
        if op in (0xfa,0xea):
            accesses.append((b[p+1]|b[p+2]<<8,"read" if op==0xfa else "write",False))
        if op==0x08:  # wide LD (a16),SP, classify separately, never equate with a byte command
            a=b[p+1]|b[p+2]<<8
            for addr in (a,(a+1)&0xffff):
                if 0xa000<=addr<=0xbfff:direct[addr,"wide_write"]+=1
        for name,direction in mem_shapes(d):
            addr=pair(states.get(p,UNKNOWN),name)
            if addr is None:unresolved[direction]+=1
            else:accesses.append((addr,direction,True))
        for addr,direction,derived in accesses:
            if not 0xa000<=addr<=0xbfff:continue
            (indirect if derived else direct)[addr,direction]+=1
            if sz[comp[p]]>1 or p in edges[p]:cyclic[addr,direction]+=1
            label=own.get(p)
            if label is None:
                ambiguous[addr,direction]+=1
            else:
                regions[addr].add(label);both[addr][label].add(direction)
            if direction=="read":
                flag,loop=branch_test(b,p,seen,edges,table,comp,sz)
                if flag:testing[addr]+=1
                if loop:polling[addr]+=1
    # A direct count must match R08's aligned read/write for every address.
    assert all(direct[a,k]==r08[a,k] for a in range(0xa000,0xc000) for k in ("read","write"))
    return dict(direct=direct,indirect=indirect,testing=testing,polling=polling,cyclic=cyclic,
                unresolved=unresolved,ambiguous=ambiguous,regions=regions,both=both,
                seen=len(seen),roots=len(roots),states=len(states),steps=steps,
                merged=sum(v is None for v in own.values()),components=len(sz))

def selftest(table):
    checks=0
    def go(b):return analyze(bytes(b),table,0,False)
    # Constant split-byte pointer, ordinary and auto-increment accesses.
    m=go([0x26,0xbe,0x2e,0x00,0x7e,0x22,0x7e,0xc9])
    assert m["indirect"][0xbe00,"read"]==1 and m["indirect"][0xbe00,"write"]==1
    assert m["indirect"][0xbe01,"read"]==1;checks+=3
    # POP destroys pointer, not inherited through a direct CALL either.
    m=go([0x21,0,0xbe,0xe1,0x7e,0xc9])
    assert not m["indirect"] and m["unresolved"]["read"]==1;checks+=2
    m=go([0x21,0,0xbe,0xcd,8,0,0x7e,0xc9,0x7e,0xc9])
    assert not m["indirect"] and m["unresolved"]["read"]==2;checks+=2
    # Two paths merge differing L: low-byte constant must be unknown.
    m=go([0x21,0,0xbe,0x20,2,0x2e,0x80,0x7e,0xc9])
    assert not m["indirect"] and m["unresolved"]["read"]==1;checks+=2
    # Two paths merge identical pointer: address remains known.
    m=go([0x21,0,0xbe,0x20,2,0x2e,0,0x7e,0xc9])
    assert m["indirect"][0xbe00,"read"]==1;checks+=1
    # BC/DE accesses, increment/decrement, memory RMW, bit test.
    m=go([0x01,0,0xbe,0x0a,0x03,0x02,0x11,0x80,0xbe,0x1a,0x1b,0x12,
          0x21,0,0xbf,0x34,0xcb,0x46,0xc9])
    assert m["indirect"][0xbe00,"read"]==1 and m["indirect"][0xbe01,"write"]==1
    assert m["indirect"][0xbe80,"read"]==1 and m["indirect"][0xbe7f,"write"]==1
    assert m["indirect"][0xbf00,"read"]==2 and m["indirect"][0xbf00,"write"]==1;checks+=6
    # Direct read/test/backbranch and direct write; distinguish shape from map.
    m=go([0xfa,0,0xbe,0xe6,1,0x20,0xf9,0xea,0,0xbf,0xc9])
    assert m["direct"][0xbe00,"read"]==1 and m["direct"][0xbf00,"write"]==1
    assert m["testing"][0xbe00]==1 and m["polling"][0xbe00]==1
    assert m["cyclic"][0xbe00,"read"]==1 and not m["cyclic"][0xbf00,"write"];checks+=6
    # Same test forward branch must not be called a backward polling shape.
    m=go([0xfa,0,0xbe,0xfe,1,0x20,1,0x00,0xc9])
    assert m["testing"][0xbe00]==1 and not m["polling"][0xbe00];checks+=2
    # AND clears carry: do not classify C-branch as data-dependent test.
    m=go([0xfa,0,0xbe,0xe6,1,0x38,0xf9,0xc9])
    assert not m["testing"][0xbe00] and not m["polling"][0xbe00];checks+=2
    # Unmodeled LD HL,SP+e8 and CB SET kill prior constant; unknown stack.
    m=go([0x21,0,0xbe,0xf8,0,0x7e,0xc9])
    assert not m["indirect"] and m["unresolved"]["read"]==1;checks+=2
    m=go([0x21,0,0xbe,0xcb,0xc4,0x7e,0xc9])
    assert not m["indirect"] and m["unresolved"]["read"]==1;checks+=2
    # Positive detection of pointer-derived X7-reference address in fixture.
    m=go([0x21,0,0xbd,0x7e,0x77,0xc9])
    assert m["indirect"][0xbd00,"read"]==1 and m["indirect"][0xbd00,"write"]==1;checks+=2
    # Shared tail of two calls must not be uniquely attributed to either.
    m=go([0xcd,7,0,0xcd,10,0,0xc9,0xc3,13,0,0xc3,13,0,0xfa,0,0xbe,0xc9])
    assert m["direct"][0xbe00,"read"]==1 and m["ambiguous"][0xbe00,"read"]==1
    assert not m["regions"][0xbe00];checks+=3
    # Loop-varying pointer has no must-constant at the read site.
    m=go([0x21,0,0xbe,0x7e,0x23,0x18,0xfc])
    assert not m["indirect"] and m["unresolved"]["read"]==1;checks+=2
    # Wide writes reported separately; direct byte counts remain unchanged.
    m=go([0x08,0,0xbe,0xc9])
    assert m["direct"][0xbe00,"wide_write"]==1 and m["direct"][0xbe01,"wide_write"]==1
    assert not m["direct"][0xbe00,"write"];checks+=3
    # Overlap fails closed.
    try:go([0x20,1,0x21,0,0xbe,0xc9])
    except AssertionError as e:
        assert "overlapping decode" in str(e);checks+=1
    else:raise AssertionError("overlap not rejected")
    # Every table-defined pair-addressed memory opcode is classified.
    count=sum(len(mem_shapes(d)) for d in table[0]+table[1]);assert count>50;checks+=1
    print("R09_KAICO_DATAFLOW_SELFTEST_PASS",checks,"pair_mem_opcode_directions",count)

def vendor_os(inventory_path):
    # Retain the R06 bounded retrieval/inventory logic, suppress unnecessary
    # archive filenames/markers (including saves) from new published output.
    with contextlib.redirect_stdout(io.StringIO()):
        prior=runpy.run_path(str(inventory_path))
    data=prior["data"]
    assert len(data)==25753 and sha256(data).hexdigest()==ARCHIVE_SHA
    with ZipFile(BytesIO(data)) as z:
        i=z.getinfo("EDGB/GBOS.GB");assert i.file_size==32768
        with z.open(i) as f:b=f.read(32769)
    assert len(b)==32768 and sha256(b).hexdigest()==OS_SHA
    print("R09_KAICO_ARCHIVE_HASH_GATE_PASS",len(data),ARCHIVE_SHA)
    print("R09_KAICO_HASH_GATE_PASS",len(b),OS_SHA)
    return b

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("opcodes")
    p.add_argument("--selftest-only",action="store_true")
    p.add_argument("--inventory",default=str(Path(__file__).with_name("chr_r06_kaico_inventory.py")))
    args=p.parse_args();table=load_table(args.opcodes)
    selftest(table)
    if args.selftest_only:return
    b=vendor_os(args.inventory);m=analyze(b,table)
    print("R09_KAICO_DATAFLOW_COVERAGE", " ".join(f"{k}={m[k]}" for k in ("seen","roots","states","steps","merged","components")))
    print("R09_KAICO_UNRESOLVED_PAIR", " ".join(f"{k}={v}" for k,v in sorted(m["unresolved"].items())))
    print("R09_KAICO_EXTERNAL_WINDOW_TOTALS", " ".join(f"{family}_{d}={sum(v for (a,k),v in m[family].items() if k==d)}" for family in ("direct","indirect") for d in ("read","write","wide_write")))
    for a in sorted(CANDIDATES):
        n=sum(1 for s in m["both"][a].values() if {"read","write"}<=s)
        print(f"R09_KAICO_CANDIDATE {a:04X}", " ".join(
              [f"{fam}_{d}={m[fam][a,d]}" for fam in ("direct","indirect","cyclic","ambiguous") for d in ("read","write")]+
              [f"read_test_branch={m['testing'][a]}",f"read_test_backbranch_scc={m['polling'][a]}",f"uniquely_owned_regions={len(m['regions'][a])}",f"read_write_regions={n}"]))
    print("R09_KAICO_DATAFLOW_PASS_NOT_REGISTER_PROTOCOL")
if __name__=="__main__":main()
