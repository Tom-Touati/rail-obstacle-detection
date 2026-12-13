"""one block per spec file: things (appears/lasting + hits by band) and false events per minute by zone"""
import sys,re,glob,os
short=lambda s: s.replace("ride person (person_far)","ride far worker").replace("ride person (person_near)","ride near worker")
for p in sys.argv[1:]:
    L=open(p).read().split("\n"); spec=next((l[10:] for l in L if l.startswith("#### spec")),p)
    T=[];F=[]
    for l in L:
        m=re.match(r"^(\S.*?)\s+(real|simulated)\s+(.*?)\s+(never|\d+ m)\s+(never|\d+ m)",l)
        if m and not l.startswith(("thing","==")):
            hits=m.group(3).split(); T.append((short(m.group(1)),m.group(2),"/".join(h.split("/")[0] if h!="-" else "-" for h in hits[:7]),m.group(4).replace(" m",""),m.group(5).replace(" m","")))
        m=re.match(r"^\s+(=? ?[\w ]+?)\s+([\d.]+) \|\s+([\d.]+) \|\s+([\d.]+)",l)
        if m: F.append(f"{m.group(1).strip()} {m.group(3)}/{m.group(4)}")
    b=next((l for l in L if l.startswith("range of a track")),"")
    print("##",spec, "|", re.sub(r"range of a track at a thing against the label: ","bias ",b)[:60])
    for px in ("real","simulated"):
        print("  ",px+":", "; ".join(f"{t[0]} {t[2]} [{t[3]}|{t[4]}]" for t in T if t[1]==px))
    print("   FALSE ev/min / s/min:", "; ".join(F))
