#!/usr/bin/env python3
"""Non-executing byte/flag provenance and bounded poll-exit motifs.
Static aggregates only. Never export ROM, opcodes, proprietary offsets, command
constants or sequences; no mapper or device calls. Reuses R09 graph and pointer
must-constants. Unknown state remains unknown. Not an SD/mapper protocol.
"""
from collections import Counter, defaultdict, deque
from dataclasses import dataclass
from pathlib import Path
import argparse

from chr_r09_kaico_dataflow import (
    load_table, graph, propagate, owners, components, decode, pair,
    mem_shapes, vendor_os, UNKNOWN as PTR_UNKNOWN, LIMIT, CANDIDATES,
    CALL, RST, JP, JR, RETC,
)
REGS = "ABCDEHL"
UNKNOWN = (None,)*(len(REGS)+2)
Z, C = len(REGS),len(REGS)+1
WINDOW = (0xa000,0xc000)
CHAIN_LIMIT = 24

@dataclass(frozen=True)
class Origin:
    kind: str
    addr: int|None
    site: int|None
    derived: bool=False

CONST = Origin("constant",None,None)

def origin_for(addr,site):
    if addr is None:kind="unresolved_memory"
    elif 0xa000<=addr<0xc000:kind="external"
    elif 0xc000<=addr<0xfe00:kind="wram_or_echo"
    elif 0xff80<=addr<=0xfffe:kind="hram"
    elif 0x8000<=addr<0xa000:kind="vram"
    elif 0<=addr<0x8000:kind="rom_window"
    else:kind="other_memory"
    return Origin(kind,addr,site)

def transform(o):
    return None if o is None else CONST if o.kind=="constant" else Origin(o.kind,o.addr,o.site,True)

def addr_for(b,p,a,pointers):
    name=a["name"]
    if a["immediate"]:return None
    if name=="a16":return b[p+1]|b[p+2]<<8
    if name in ("BC","DE","HL"):return pair(pointers,name)
    if name=="a8":return 0xff00|b[p+1]
    if name=="C":
        c=pointers[1]
        return None if c is None else 0xff00|c
    return None

def read_src(b,p,a,state,pointers):
    name=a["name"]
    if not a["immediate"]:return origin_for(addr_for(b,p,a,pointers),p)
    if name in REGS and len(name)==1:return state[REGS.index(name)]
    if name in {"n8","n16","e8"}:return CONST
    return None

def setreg(out,name,o):
    if len(name)==1 and name in REGS:out[REGS.index(name)]=o
    elif name in {"BC","DE","HL"}:
        for r in name:out[REGS.index(r)]=o
    elif name=="AF":
        out[REGS.index("A")]=o
        out[Z]=out[C]=None

def transfer(b,p,d,state,pointers):
    """Conservative classified byte-copy origins + potential flag-test origins.
    Transform labels do not imply mathematical dependency or retained bits.
    Calls and unknown operations kill provenance, no memory-store tracking."""
    m=d["mnemonic"]; args=d["operands"]; out=list(state)
    # Changed flags default to unknown (including constant flag changes).
    for i,flag in ((Z,"Z"),(C,"C")):
        if d["flags"][flag]!="-":out[i]=None
    if b[p] in CALL|RST:return UNKNOWN
    if m in {"LD","LDH"} and len(args)==2:
        dst,src=args
        if dst["immediate"]:setreg(out,dst["name"],read_src(b,p,src,state,pointers))
        for a in args:
            if a.get("increment") or a.get("decrement"):
                setreg(out,a["name"],None)
    elif m in {"INC","DEC"} and len(args)==1:
        a=args[0]
        if a["immediate"]:
            # 16-bit pointer arithmetic changes bytes across carries, kill pair.
            o=state[REGS.index(a["name"])] if len(a["name"])==1 and a["name"] in REGS else None
            setreg(out,a["name"],transform(o))
            if d["flags"]["Z"]=="Z":out[Z]=transform(o)
    elif m=="ADD" and len(args)==2 and args[0]["name"]=="HL":
        setreg(out,"HL",None)
    elif m=="POP":
        setreg(out,args[0]["name"],None)
    elif m in {"BIT","SET","RES"}:
        a=args[-1]
        o=read_src(b,p,a,state,pointers)
        if m=="BIT":out[Z]=transform(o)
        elif a["immediate"]:setreg(out,a["name"],transform(o))
    elif m in {"AND","OR","XOR","CP","SUB","ADD","ADC","SBC"} and args and args[0]["name"]=="A":
        a=state[REGS.index("A")]
        src=args[-1];s=read_src(b,p,src,state,pointers)
        selfop=(len(args)==2 and src["immediate"] and src["name"]=="A")
        imm=b[p+1] if src["immediate"] and src["name"]=="n8" else None
        # Only narrow tested operations. Unknown dual inputs/carry arithmetic
        # invalidate accumulator origin. Do NOT infer real flag outcomes.
        o=None
        if selfop:
            if m in {"AND","OR"}:o=a
            elif m in {"XOR","SUB","CP"}:o=CONST
        elif m in {"AND","OR","XOR","CP"} and len(args)==2:
            if imm is not None:
                if (m=="AND" and imm==0) or (m=="OR" and imm==255):o=CONST
                else:o=transform(a)
            elif a==CONST and s is not None:o=transform(s)
            elif s==CONST and a is not None:o=transform(a)
        if m=="CP":
            if o is not None:
                out[Z]=o
                # CP immediate zero leaves carry constant; don't attribute it.
                if imm!=0:out[C]=o
        else:
            setreg(out,"A",o)
            if o is not None and m in {"AND","OR","XOR","SUB"}:out[Z]=o
            # No carry inference for arithmetic other than CP.
    elif m in {"RLC","RRC","RL","RR","SLA","SRA","SWAP","SRL"}:
        a=args[-1]
        if a["immediate"]:setreg(out,a["name"],None)
    elif m in {"RLCA","RRCA","RLA","RRA","DAA","CPL"}:
        setreg(out,"A",None)
    elif m=="ADD" and args and args[0]["name"]=="SP":
        pass
    elif m in {"SCF","CCF","NOP","JP","JR","RET","RETI","PUSH","DI","EI","STOP","HALT"}:
        pass
    else:return UNKNOWN
    return tuple(out)

def provenance(b,table,edges,roots,ptrs):
    states={p:UNKNOWN for p in roots if p in edges}
    q=deque(states);pending=set(q);steps=0
    while q:
        p=q.popleft();pending.remove(p);steps+=1
        assert steps<=LIMIT,"provenance worklist limit"
        out=transfer(b,p,decode(b,p,table),states[p],ptrs.get(p,PTR_UNKNOWN))
        for d in edges[p]:
            new=tuple(x if x==y else None for x,y in zip(states[d],out)) if d in states else out
            if d not in states or states[d]!=new:
                states[d]=new
                if d not in pending:pending.add(d);q.append(d)
    return states,steps

def explicit_accesses(b,p,d,pointers):
    """Read/write address candidates; only explicit LD and R09 pair operands."""
    op=b[p];args=d["operands"];out=[]
    if op in (0xfa,0xea):
        out.append((b[p+1]|b[p+2]<<8,"read" if op==0xfa else "write"))
    for name,direction in mem_shapes(d):
        out.append((pair(pointers,name),direction))
    return out

def memory_store(b,p,d,state,pointers):
    """Only byte LD with explicit memory destination; no SP-wide or RMW."""
    args=d["operands"]
    if d["mnemonic"] not in {"LD","LDH"} or len(args)!=2 or args[0]["immediate"]:return None
    if args[1]["name"]=="SP":return None
    dest=addr_for(b,p,args[0],pointers)
    o=read_src(b,p,args[1],state,pointers)
    return dest,o

def window(a):return a is not None and WINDOW[0]<=a<WINDOW[1]

def conditional_branch(b,p,d,state):
    if b[p] not in (JP|JR)-{0xc3,0x18}:return None
    condition=d["operands"][0]["name"]
    if condition not in {"NZ","Z","NC","C"}:return None
    o=state[Z if condition in {"NZ","Z"} else C]
    return o if o is not None and o.kind=="external" else None

def src_class(o):
    if o is None:return "unknown"
    if o.kind=="constant":return "constant"
    return ("derived_" if o.derived else "copy_")+o.kind

def chain_access(b,p,edge,owners_,label,accesses,table,forward=True):
    """At most 24 sites, same unique root, no branches/calls/loops through chain.
    Return first resolved external access before following beyond that site.
    A candidate at first site is allowed, but never traverse an ambiguous edge.
    """
    if label is None:return None
    seen=set()
    for _ in range(CHAIN_LIMIT):
        if p in seen or p not in edge or owners_.get(p)!=label:return None
        seen.add(p)
        if any(a is None for a,_ in accesses[p]):return None
        found=tuple((a,d) for a,d in accesses[p] if window(a))
        if found:
            if len(found)==1:return found[0]
            return None
        if b[p] in CALL|RST|JP|JR|RETC or decode(b,p,table)["mnemonic"] in {"RET","RETI","PUSH","POP","STOP","HALT"}:return None
        if len(edge[p])!=1:return None
        p=edge[p][0]
    return None

def motif(b,p,o,seen,edges,comp,sizes,own,accesses,table):
    """SCC-contained candidate status source and conditional backedge. A
    different-SCC fallthrough is a structural exit, not execution proof."""
    if o.site not in seen or comp[o.site]!=comp[p] or sizes[comp[p]]<2:return None
    if not any(d<=o.site and comp[d]==comp[p] for d in edges[p]):return None
    nxt=p+seen[p]
    label=own.get(p)
    if nxt not in edges[p] or comp[nxt]==comp[p] or own.get(o.site)!=label:return (None,None,False)
    # For pre-loop side, require unique external entry into whole SCC.
    # Limit scanning to this already bounded graph, only no branch/unknown.
    entries=[(u,v) for u,nxts in edges.items() if comp[u]!=comp[p] for v in nxts if comp[v]==comp[p]]
    before=None
    if len(entries)==1:
        u,v=entries[0]
        if len(edges[u])==1:
            rev={q:[] for q in edges}
            for x,ds in edges.items():
                for y in ds:rev[y].append(x)
            # backwards walk additionally enforces predecessor's unique forward
            # edge, so a different branch source cannot invent a clean path.
            revsafe={q:[x for x in rs if len(edges[x])==1] if len(rs)==1 else [] for q,rs in rev.items()}
            before=chain_access(b,u,revsafe,own,label,accesses,table,False)
    after=chain_access(b,nxt,edges,own,label,accesses,table)
    return before,after,True

def analyze(b,table,start=0x100,header=True):
    seen,roots,edges,_=graph(b,table[2],start,header)
    ptrs,_=propagate(b,table,roots,edges)
    own=owners(roots,edges);comp,sizes=components(edges)
    states,steps=provenance(b,table,edges,roots,ptrs)
    access={p:explicit_accesses(b,p,decode(b,p,table),ptrs.get(p,PTR_UNKNOWN)) for p in seen}
    writes=Counter();wr_other=Counter();external_to_mem=Counter();read_sinks=defaultdict(set)
    explicit_write_counts=Counter();cyclic_byte_copies=Counter();auto_update_copies=Counter()
    transfer_regions=defaultdict(lambda:defaultdict(set))
    test_sites=Counter();test_reads=defaultdict(set);poll=Counter();poll_exit=Counter();prior=Counter();after=Counter();triad=Counter()
    for p in seen:
        d=decode(b,p,table);s=states.get(p,UNKNOWN);ptr=ptrs.get(p,PTR_UNKNOWN)
        for addr,direction in access[p]:
            if window(addr) and direction=="write":explicit_write_counts[addr]+=1
        store=memory_store(b,p,d,s,ptr)
        if store is not None:
            a,o=store
            if window(a):
                writes[a,src_class(o)]+=1
                if o is not None and not o.derived and o.kind=="unresolved_memory":
                    if own.get(p) is not None and own.get(o.site)==own.get(p):
                        transfer_regions[a][own[p]].add("from_unresolved")
                    if comp[o.site]==comp[p] and sizes[comp[p]]>1:
                        cyclic_byte_copies[a,"from_unresolved"]+=1
                    origin_desc=decode(b,o.site,table)
                    if any(not x["immediate"] and (x.get("increment") or x.get("decrement")) for x in origin_desc["operands"]):
                        auto_update_copies[a,"from_unresolved"]+=1
            if o is not None and o.kind=="external":
                if window(a):wr_other[o.addr,a,"derived" if o.derived else "copy"]+=1
                else:
                    kind=origin_for(a,p).kind
                    external_to_mem[o.addr,kind,"derived" if o.derived else "copy"]+=1
                    read_sinks[o.addr].add(o.site)
                    if a is None and not o.derived:
                        if own.get(p) is not None and own.get(o.site)==own.get(p):
                            transfer_regions[o.addr][own[p]].add("to_unresolved")
                        if comp[o.site]==comp[p] and sizes[comp[p]]>1:
                            cyclic_byte_copies[o.addr,"to_unresolved"]+=1
                        if d["operands"][0].get("increment") or d["operands"][0].get("decrement"):
                            auto_update_copies[o.addr,"to_unresolved"]+=1
        o=conditional_branch(b,p,d,s)
        if o is None:continue
        test_sites[o.addr]+=1;test_reads[o.addr].add(o.site)
        mot=motif(b,p,o,seen,edges,comp,sizes,own,access,table)
        if mot is None:continue
        poll[o.addr]+=1
        before,next_,exit_=mot
        if not exit_:continue
        poll_exit[o.addr]+=1
        if before:prior[o.addr,*before]+=1
        if next_:after[o.addr,*next_]+=1
        if before and next_ and before[0]==next_[0]!=o.addr and before[1]=="write" and next_[1]=="read":triad[o.addr,before[0]]+=1
    assert all(sum(v for (a,k),v in writes.items() if a==addr)<=n for addr,n in explicit_write_counts.items())
    return dict(seen=len(seen),states=len(states),steps=steps,writes=writes,wr_other=wr_other,
                explicit_write_counts=explicit_write_counts,cyclic_byte_copies=cyclic_byte_copies,
                auto_update_copies=auto_update_copies,transfer_regions=transfer_regions,
                external_to_mem=external_to_mem,read_sinks=read_sinks,test_sites=test_sites,test_reads=test_reads,
                poll=poll,poll_exit=poll_exit,prior=prior,after=after,triad=triad)

def selftest(t):
    checks=0
    def go(b):return analyze(bytes(b),t,0,False)
    # Fixture: a synthetic constant write, status-like loop, then external-byte
    # read copied to WRAM. Constants are synthetic, not vendor command values.
    m=go([0x3e,0x12,0xea,0,0xbe,0xfa,0x80,0xbe,0xe6,1,0x20,0xf9,0xfa,0,0xbe,0xea,0,0xc0,0xc9])
    assert m["writes"][0xbe00,"constant"]==1
    assert m["poll"][0xbe80]==m["poll_exit"][0xbe80]==1
    assert m["triad"][0xbe80,0xbe00]==1
    assert m["external_to_mem"][0xbe00,"wram_or_echo","copy"]==1;checks+=5
    # Pointer-indirect WRAM data -> external; raw origin survives register copy.
    m=go([0x21,0,0xc0,0x7e,0x47,0x21,0,0xbe,0x70,0xc9])
    assert m["writes"][0xbe00,"copy_wram_or_echo"]==1;checks+=1
    # Unknown pointer is not reclassified as a known memory address.
    m=go([0x7e,0xea,0,0xbe,0xc9])
    assert m["writes"][0xbe00,"copy_unresolved_memory"]==1;checks+=1
    # Explicit XOR self and AND zero kill external provenance.
    for ops in ([0xaf],[0xe6,0]):
        m=go([0xfa,0x80,0xbe,*ops,0xea,0,0xbe,0x20,0xf5,0xc9])
        assert m["writes"][0xbe00,"constant"]==1 and not m["test_sites"];checks+=2
    # Pair-derived external load copied through B to unresolved memory.
    m=go([0x21,0,0xbe,0x46,0x78,0x12,0xc9])
    assert m["external_to_mem"][0xbe00,"unresolved_memory","copy"]==1;checks+=1
    # CALL clobbers provenance across both source/continuation roots.
    m=go([0xfa,0,0xbe,0xcd,10,0,0xea,0x80,0xbe,0xc9,0xc9])
    assert m["writes"][0xbe80,"unknown"]==1 and not m["wr_other"];checks+=2
    # BIT doesn't write carry; branch on carry after BIT is not attributed.
    m=go([0xfa,0,0xbe,0xcb,0x47,0x38,0xf9,0xc9])
    assert not m["test_sites"];checks+=1
    # CP zero carry always cleared, no data-dependent branch attribution.
    m=go([0xfa,0,0xbe,0xfe,0,0x38,0xf9,0xc9])
    assert not m["test_sites"];checks+=1
    # Pair-indirect CB BIT on external address with Z-based branch.
    m=go([0x21,0,0xbe,0xcb,0x46,0x20,0xfc,0xc9])
    assert m["poll"][0xbe00]==1 and m["poll_exit"][0xbe00]==1;checks+=2
    # Different source sites merge unknown even if same external family.
    m=go([0x20,5,0xfa,0,0xbe,0x18,3,0xfa,0x80,0xbe,0xea,0,0xbf,0xc9])
    assert m["writes"][0xbf00,"unknown"]==1 and not m["wr_other"];checks+=2
    # Mask/ALU source is classified as derived, not an unchanged byte copy.
    m=go([0xfa,0,0xbe,0xe6,0x0f,0xea,0,0xc0,0xc9])
    assert m["external_to_mem"][0xbe00,"wram_or_echo","derived"]==1;checks+=1
    # Post-loop branch prevents adjacency claim.
    m=go([0xfa,0x80,0xbe,0xe6,1,0x20,0xf9,0x18,0,0xfa,0,0xbe,0xc9])
    assert m["poll_exit"][0xbe80]==1 and not m["after"];checks+=2
    # Strict chain stops on unresolved pointer memory before a resolved read.
    m=go([0xfa,0x80,0xbe,0xe6,1,0x20,0xf9,0x7e,0xfa,0,0xbe,0xc9])
    assert m["poll_exit"][0xbe80]==1 and not m["after"];checks+=2
    # In-loop copy to unresolved auto-incremented pointer.
    m=go([0xfa,0,0xbe,0x22,0x18,0xfa])
    assert m["auto_update_copies"][0xbe00,"to_unresolved"]==1
    assert m["cyclic_byte_copies"][0xbe00,"to_unresolved"]==1;checks+=2
    # Opposite in-loop copy sourced from unresolved post-increment pointer.
    m=go([0x2a,0xea,0,0xbe,0x18,0xfa])
    assert m["auto_update_copies"][0xbe00,"from_unresolved"]==1
    assert m["cyclic_byte_copies"][0xbe00,"from_unresolved"]==1;checks+=2
    # Same root's two-way unresolved-memory copies, not an SD proof.
    m=go([0x2a,0xea,0,0xbe,0xfa,0,0xbe,0x22,0xc9])
    assert any(s=={"from_unresolved","to_unresolved"} for s in m["transfer_regions"][0xbe00].values());checks+=1
    print("R10_KAICO_PROVENANCE_SELFTEST_PASS", checks)

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("opcodes");p.add_argument("--selftest-only",action="store_true")
    p.add_argument("--inventory",default=str(Path(__file__).with_name("chr_r06_kaico_inventory.py")))
    args=p.parse_args();t=load_table(args.opcodes);selftest(t)
    if args.selftest_only:return
    b=vendor_os(args.inventory);m=analyze(b,t)
    print("R10_KAICO_PROVENANCE_COVERAGE"," ".join(f"{k}={m[k]}" for k in ("seen","states","steps")))
    for a in sorted(CANDIDATES):
        w={k:v for (addr,k),v in m["writes"].items() if addr==a}
        e={f"{kind}_{mode}":v for (addr,kind,mode),v in m["external_to_mem"].items() if addr==a}
        print(f"R10_KAICO_ORIGIN {a:04X}",
              "writes="+str(sorted(w.items())),"other_or_unresolved_sinks="+str(sorted(e.items())),
              f"explicit_write_directions={m['explicit_write_counts'][a]}",
              f"classified_ld_writes={sum(w.values())}",
              f"cyclic_copy_from_unresolved={m['cyclic_byte_copies'][a,'from_unresolved']}",
              f"cyclic_copy_to_unresolved={m['cyclic_byte_copies'][a,'to_unresolved']}",
              f"auto_update_copy_from_unresolved={m['auto_update_copies'][a,'from_unresolved']}",
              f"auto_update_copy_to_unresolved={m['auto_update_copies'][a,'to_unresolved']}",
              f"bidirectional_unresolved_copy_regions={sum(x=={'from_unresolved','to_unresolved'} for x in m['transfer_regions'][a].values())}",
              f"distinct_read_sources_with_sinks={len(m['read_sinks'][a])}",
              f"flag_branch_sites={m['test_sites'][a]}",f"flag_read_sources={len(m['test_reads'][a])}",
              f"poll_scc_sites={m['poll'][a]}",f"poll_scc_exits={m['poll_exit'][a]}")
    for kind in ("wr_other","prior","after","triad"):
        for key,n in sorted(m[kind].items()):
            # Only known R09 candidate addresses; omit all newly observed address
            # details and raw instruction offsets.
            if key[0] in CANDIDATES and key[1] in CANDIDATES:
                print("R10_KAICO_AGGREGATE",kind,f"{key[0]:04X}",f"{key[1]:04X}",*key[2:],"count",n)
    print("R10_KAICO_PROVENANCE_PASS_NOT_SD_PROTOCOL")
if __name__=="__main__":main()
