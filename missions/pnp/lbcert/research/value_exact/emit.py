"""Research-only exact-value proof assembly using checked restriction lemmas.

No lease, compiler, or PR operation. A value template must come independently
from the public desk catalog. Candidate bytes are checked by the town validator.
"""
import argparse
import itertools
import json
from pathlib import Path
import re
import subprocess
import sys
from census import FULL,active,compress,restrict

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parents[1]/"onenot"))
sys.path.insert(0,str(HERE.parents[4]))
from missions.pnp import validate

def fixed(t,p,b):
    return sum((t>>((x&~(1<<p))|(int(b)<<p))&1)<<x for x in range(64))

def permuted(t,perm):
    return sum((t>>sum(((x>>p)&1)<<i for i,p in enumerate(perm))&1)<<x for x in range(64))

def permutation(t,source):
    for p in itertools.permutations(range(6)):
        if permuted(t,p)==source:return p
    raise ValueError("source and restricted table are not permutation-equivalent")

def witness(table,bound,known=None):
    import monotone_witness
    import onenot
    if known is not None:
        known=[(a,b,{int(i):v for i,v in tt.items()} if isinstance(tt,dict) else tt) for a,b,tt in known]
    inc=all(not(table>>x&1) or table>>(x|1<<i)&1 for x in range(64) for i in range(6))
    f=table if inc else FULL^table
    if not all(not(f>>x&1) or f>>(x|1<<i)&1 for x in range(64) for i in range(6)):
        raise ValueError("not a unate function")
    bits=[f>>x&1 for x in range(64)]
    for width in (3,8,16):
        w=known if known is not None else monotone_witness.synthesize(6,bits,width=width,budget=2,decompose=True)
        if w and len(w)+int(not inc)<=bound:
            assert all(onenot.evaluate(6,w,x)==bits[x] for x in range(64))
            gates=[("or" if tt[1] else "and",(a,b)) for a,b,tt in w]
            out=5+len(gates)
            if not inc:
                gates.append(("not",(out,)));out+=1
            for x in range(64):
                vals=[bool(x>>i&1) for i in range(6)]
                for op,args in gates:
                    assert all(0<=a<len(vals) for a in args)
                    if op=="and":vals.append(all(vals[a] for a in args))
                    elif op=="or":vals.append(any(vals[a] for a in args))
                    else:vals.append(not vals[args[0]])
                assert vals[out]==bool(table>>x&1)
            return gates,out
    raise ValueError("audited upper witness unavailable")

def bind(gap,t,k):
    gid=gap["id"]
    if not re.fullmatch(r"L-meta-\d+",gid) or type(k) is not int:
        raise ValueError("invalid value identity")
    module="V_"+gid[2:].replace("-","_")+"__k"+str(k)
    form="lean/PEqualNP/Outside/V_"+gid[2:].replace("-","_")+"__k<k>.lean"
    fn=f"PEqualNP.MetaComplexity.HasCircuitSize 6 (fun x : Fin 6 → Bool => ({t} : ℕ).testBit (PEqualNP.MetaComplexity.tableIndex x))"
    expected=fn+" @@VALUE@@ ∧ ∀ t : ℕ, "+fn+" t → @@VALUE@@ ≤ t"
    tpl=gap.get("template","")
    if (" ".join(tpl.split())!=expected or gap.get("file_form")!=form or
        gap.get("value_holes")!=2 or type(gap.get("value_max")) is not int or not 0<=k<=gap["value_max"]):
        raise ValueError("independent desk template or range differs")
    return dict(gap,statement=tpl.replace("@@VALUE@@",str(k)),file=form.replace("<k>",str(k)),
                module="PEqualNP.Outside."+module,value=k)

def read_base(mirror,rev,fact):
    path=fact["source"];blob=fact["blob"]
    git=["git","--git-dir="+str(mirror)]
    resolved=subprocess.check_output(git+["rev-parse",rev+":"+path],text=True).strip()
    if resolved!=blob:raise ValueError("source blob mismatch")
    src=subprocess.check_output(git+["cat-file","blob",blob],text=True)
    if re.search(r"[\u0400-\u052f]",src):raise ValueError("unsupported language")
    if fact["kind"]!="internal" or not re.fullmatch(r"lo\d+",fact["lemma"]):
        raise ValueError("only the checked internal q70 family is supported")
    root="PEqualNP.Outside."+Path(path).stem
    if "namespace "+root not in src or "lemma q70 " not in src or "lemma yn " not in src:
        raise ValueError("source helper interface unavailable")
    start=re.search(r"(?m)^lemma "+fact["lemma"]+r"\s",src)
    if not start:raise ValueError("lower declaration absent")
    following=re.search(r"(?m)^(?:lemma|theorem|def|end)\s",src[start.end():])
    if not following:raise ValueError("cannot delimit lower declaration")
    end=start.end()+following.start()
    # Keep the exact checked prefix through the lower lemma. No import of
    # outside proof, no altered numerical literals in its proof engine.
    body=src[:end].rstrip()
    if not re.search(r"(?m)^def tableFn \(a : Nat\) \(x : Fin 6 → Bool\) : Bool := a\.testBit \(tableIndex x\)$",body):
        raise ValueError("table semantics not verified")
    return root,body

def rename_exact_namespace(text, old, nested):
    """Rehome both absolute and relative references, including old_aux."""
    short=old.rsplit('.',1)[-1]
    text=text.replace(old+"_aux",nested+".Aux").replace(old,nested)
    # Do not replace a longer identifier or a name qualified by another
    # namespace. The new name is fully qualified to prevent autoImplicit
    # from silently turning a stale reference into a type parameter.
    for name,target in ((short+"_aux",nested+".Aux"),(short,nested)):
        text=re.sub(r"(?<![\w.])"+re.escape(name)+r"(?=\.)",lambda _:target,text)
    return text


def split_scoped_open(prefix):
    """Move a trailing scoped open with its theorem, not with the namespace."""
    scope=re.search(r"(?m)^open [^\n]+ in\s*\Z",prefix)
    if scope:return prefix[:scope.start()],scope[0].strip()+"\n"
    return prefix,""


def read_exact_base(mirror,rev,fact,root):
    git=["git","--git-dir="+str(mirror)]
    path=fact["source"];blob=fact["blob"]
    if subprocess.check_output(git+["rev-parse",rev+":"+path],text=True).strip()!=blob:
        raise ValueError("exact source blob mismatch")
    src=subprocess.check_output(git+["cat-file","blob",blob],text=True)
    if re.search(r"[\u0400-\u052f]",src):raise ValueError("unsupported language")
    old="PEqualNP.Outside."+Path(path).stem
    end=re.search(r"(?m)^end "+re.escape(old)+r"\s*$",src)
    if end is not None:
        # Keep helpers and proof body unchanged, only move the final theorem
        # into the new helper namespace as a local lemma.
        nested=root+".Base"
        imports=re.findall(r"(?m)^import ([A-Za-z0-9_.]+)$",src)
        prefix=rename_exact_namespace(src[:end.end()],old,nested)
        prefix=re.sub(r"(?m)^import [A-Za-z0-9_.]+\s*\n","",prefix)
        tail=rename_exact_namespace(src[end.end():].replace("theorem "+old+" :", "lemma exactBase :",1),old,nested)
        if "lemma exactBase :" not in tail:raise ValueError("exact base theorem absent")
        source=prefix+"\n\nnamespace "+nested+"\n"+tail.rstrip()+"\nend "+nested
    else:
        hit=list(re.finditer(r"(?m)^theorem "+re.escape(old)+r"\s*:",src))
        if len(hit)!=1:raise ValueError("ambiguous exact theorem")
        m=hit[0];nested=root+".Base"
        imports=re.findall(r"(?m)^import ([A-Za-z0-9_.]+)$",src)
        prefix=re.sub(r"(?m)^import [A-Za-z0-9_.]+\s*\n","",src[:m.start()])
        prefix,scope=split_scoped_open(prefix)
        def rename(text):
            return rename_exact_namespace(text,old,nested)
        source=rename(prefix)+"\nnamespace "+nested+"\n"+rename(scope)+"lemma exactBase :"+rename(src[m.end():]).rstrip()+"\nend "+nested
    # Pin the independently checked generic restriction helper, not the
    # instance-specific leaf proof that follows it.
    generic_path="lean/PEqualNP/Outside/V_meta_9949__k9.lean"
    generic=subprocess.check_output(git+["show",rev+":"+generic_path],text=True)
    generic_blob=subprocess.check_output(git+["rev-parse",rev+":"+generic_path],text=True).strip()
    if re.search(r"[\u0400-\u052f]",generic):raise ValueError("unsupported language")
    a=generic.index("-- Lower bound adapted from L-meta-5446.")
    b=generic.index("def tableFn ")
    c=generic.index("lemma lo18368211356893118184 ")
    generic=generic[:a]+generic[b:c]
    generic=generic.replace("PEqualNP.Outside.V_meta_9949__k9",root)
    generic=re.sub(r"(?m)^import [A-Za-z0-9_.]+\s*\n","",generic)
    note=("-- Adapted from open-goat/pequalnp-proofs (Apache-2.0).\n"
          "-- Exact base "+path+" blob "+blob+".\n"
          "-- Restriction helper "+generic_path+" blob "+generic_blob+".\n")
    imports=list(dict.fromkeys(["PEqualNP.Defs"]+imports))
    body="".join("import "+x+"\n" for x in imports)+"\n"+note+source+"\n\n"+generic.rstrip()
    body=re.sub(r"(?m)^(\s*)(private |protected )?theorem\b",r"\1\2lemma",body)
    return body if end is not None else re.sub(r"(?m)^(set_option [A-Za-z.]+ [0-9]+ in) +(?=set_option )",r"\1\n",body)

def general_permutation(t,source,n):
    a=active(t,6);b=active(source,n)
    if len(a)!=len(b):raise ValueError("different essential supports")
    for q in itertools.permutations(b):
        p=[0]*6
        for i,j in zip(a,q):p[i]=j
        if all((t>>sum(((x>>j)&1)<<i for i,j in enumerate(p))&1)==(source>>x&1)
               for x in range(1<<n)):
            return p
    raise ValueError("no exact input map")

def replay_literal(table,bound,certificate):
    gates,out=certificate
    if len(gates)!=bound:raise ValueError("literal size mismatch")
    for x in range(64):
        v=[bool(x>>i&1) for i in range(6)]
        for op,args in gates:
            if any(type(i) is not int or not 0<=i<len(v) for i in args):raise ValueError("invalid wire")
            if op=="and" and len(args)==2:v.append(v[args[0]] and v[args[1]])
            elif op=="or" and len(args)==2:v.append(v[args[0]] or v[args[1]])
            elif op=="not" and len(args)==1:v.append(not v[args[0]])
            else:raise ValueError("invalid gate")
        if type(out) is not int or not 0<=out<len(v) or v[out]!=bool(table>>x&1):
            raise ValueError("literal witness does not replay")
    return gates,out

def build(mirror,rev,row,gap,certificate=None):
    k=row["lower"];t=row["table"]
    if row["upper"]!=k or not row["chain"] or row["chain"][-1]["kind"]!="source":
        raise ValueError("no matching bound chain")
    meta=bind(gap,t,k);root=meta["module"]+"_aux"
    fact=row["chain"][-1]["fact"]
    if fact["kind"]=="internal":
        old,base=read_base(mirror,rev,fact)
        base=base.replace(old,root)
        base=re.sub(r"(?m)^(\s*)(private |protected )?theorem\b",r"\1\2lemma",base)
        base=base.replace("namespace "+root,
            "-- Adapted from open-goat/pequalnp-proofs, "+fact["source"]+" (Apache-2.0).\n"
            "-- Upstream blob "+fact["blob"]+"; unchanged checked helper prefix.\n"
            "namespace "+root,1)
    elif fact["kind"]=="exact":
        base=read_exact_base(mirror,rev,fact,root)
    else:raise ValueError("unsupported lower source")
    current=t;cur_size="t";cur_h="h";decl=[]
    for j,step in enumerate(row["chain"][:-1],1):
        if step["kind"]!="restriction":raise ValueError("unexpected chain")
        z,n,a=compress(current,6)
        if (z,n)!=(step["table"],step["n"]):raise ValueError("restriction trace mismatch")
        p=a[step["i"]];b=bool(step["b"]);new=fixed(current,p,b)
        if compress(new,6)[:2]!=compress(step["child"],n-1)[:2]:raise ValueError("child mismatch")
        dep=next(x for x in range(64) if (current>>x^current>>(x^(1<<p)))&1)
        nc0=next(x for x in range(64) if not(new>>x&1))
        nc1=next(x for x in range(64) if new>>x&1)
        bt=str(b).lower();hs=f"size{j}";s=f"s{j}";h=f"reduced{j}"
        decl.extend([
            f"  have eq{j} : fix (tableFn {current}) {p} {bt} = tableFn {new} :=",
            "    equalSix (by decide)",
            f"  obtain ⟨{s}, {hs}, {h}⟩ := q70 5 (tableFn {current}) {p} {bt} {cur_size}",
            f"    ⟨assignment {dep}, by decide⟩ ⟨assignment {nc0}, assignment {nc1}, by decide⟩ {cur_h}",
            f"  change HasCircuitSize 6 (fix (tableFn {current}) {p} {bt}) {s} at {h}",
            f"  rw [eq{j}] at {h}"])
        current,cur_size,cur_h=new,s,h
    z,n,_=compress(current,6)
    if (z,n)!=(row["chain"][-1]["table"],row["chain"][-1]["n"]):
        raise ValueError("leaf trace mismatch")
    nbase=fact.get("n",6)
    if fact["kind"]=="internal":
        p=permutation(current,fact["table"])
        leaf=f"tableFn {fact['table']}"
        leaf_proof="    equalSix (by decide)"
        lower=f"{fact['lemma']} {cur_size} mapped"
    else:
        p=general_permutation(current,fact["table"],nbase)
        leaf=f"(fun x : Fin {nbase} → Bool => ({fact['table']} : ℕ).testBit (tableIndex x))"
        leaf_proof="    by decide"
        lower=f"Base.exactBase.2 {cur_size} mapped"
    if fact["lower"]+len(decl)//6!=k:raise ValueError("lower arithmetic mismatch")
    pm="!["+", ".join(map(str,p))+"]"
    gates,out=(witness(t,k,row.get("improved_witness")) if certificate is None
               else replay_literal(t,k,certificate))
    gl=",\n    ".join("⟨GateOp."+op+", ["+", ".join(map(str,a))+"]⟩" for op,a in gates)
    final="\n".join([
        "",f"lemma targetLower (t : Nat) (h : HasCircuitSize 6 (tableFn {t}) t) : {k} ≤ t := by",
        *decl,
        f"  let r : Fin 6 → Fin {nbase} := {pm}",
        f"  have eqLeaf : (fun x : Fin {nbase} → Bool => tableFn {current} (x ∘ r)) = {leaf} :=",
        leaf_proof,
        f"  have mapped := yn r (tableFn {current}) {cur_size} {cur_h}",
        "  rw [eqLeaf] at mapped",
        f"  have hl := {lower}",
        "  omega",
        "",f"def targetWitness : Circuit := ⟨[{gl}], {out}⟩",
        "",f"lemma targetUpper : HasCircuitSize 6 (tableFn {t}) {k} := by",
        "  refine ⟨targetWitness, by simp [FanInTwo, targetWitness], by decide, ?_⟩",
        f"  have eq : (fun x : Fin 6 → Bool => targetWitness.eval (List.ofFn x)) = tableFn {t} :=",
        "    equalSix (by decide)",
        "  exact congrFun eq",
        "",f"end {root}","",
        f"theorem {meta['module']} : {meta['statement']} := by",
        f"  exact ⟨{root}.targetUpper, {root}.targetLower⟩",""])
    data=(base+"\n"+final).encode()
    digest=validate.validate(meta,data)
    return meta,data,digest

def main():
    p=argparse.ArgumentParser()
    p.add_argument("mirror",type=Path);p.add_argument("census",type=Path)
    p.add_argument("catalog",type=Path);p.add_argument("output",type=Path)
    a=p.parse_args();a.output.mkdir(parents=True,exist_ok=True)
    d=json.loads(a.census.read_text())
    catalog={r["id"]:r for r in json.loads(a.catalog.read_text())["gaps"]}
    results=[]
    for row in d["rows"]:
        if row["lower"]!=row["upper"]:continue
        gid=row["gid"];gap=catalog.get(gid)
        if not gap or not gap.get("template"):continue
        try:
            meta,data,digest=build(a.mirror,d["revision"],row,gap)
        except (ValueError,validate.InvalidCandidate) as e:
            print(gid,"refused",str(e)[:180],flush=True);continue
        file=a.output/Path(meta["file"]).name
        file.write_bytes(data)
        results.append(dict(gid=gid,value=meta["value"],file=file.name,sha256=digest,
                            bytes=len(data),offerable=gap.get("offerable_now"),pr_open=gap.get("pr_open")))
        print(gid,meta["value"],len(data),"static",digest[:12],flush=True)
    (a.output/"results.json").write_text(json.dumps(results,indent=2)+"\n")
    print("static candidates",len(results),flush=True)
if __name__=="__main__":main()
