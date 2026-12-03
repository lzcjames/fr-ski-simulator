#!/usr/bin/env python3
"""Compare the official name seed with actual OSM geometry and game-retained pistes.
Names are candidates, never proof of entire piste or sector coverage.
"""
import argparse,json,math,re,unicodedata
from collections import Counter,defaultdict
from pathlib import Path
from build_game import prepare_data
from resort_config import load_config

def norm(s):
    s=unicodedata.normalize("NFKD",s.casefold())
    s="".join(c for c in s if not unicodedata.combining(c))
    return re.sub(r"[^a-z0-9]+","",s)

def length(p):
    return sum(math.dist(a,b) for a,b in zip(p,p[1:]))

def main():
    p=argparse.ArgumentParser(description=__doc__)
    for name in ("config","data","checklist","out"):p.add_argument("--"+name,type=Path,required=True)
    a=p.parse_args()
    cfg=load_config(a.config);raw=json.loads(a.data.read_text());ref=json.loads(a.checklist.read_text())
    playable=prepare_data(raw,cfg)
    keep={x["id"] for x in playable["pistes"]}
    races={w for c in playable["courses"] for w in c["osmWays"]}
    down=[x for x in raw["pistes"] if x.get("k")=="downhill"]
    byname=defaultdict(list)
    for x in down:
        if x.get("n"):byname[norm(x["n"])].append(x)
    names=Counter(norm(n) for ns in ref["sectors"].values() for n in ns)
    aliases=ref.get('candidateAliases',{})
    rows=[]
    for sector,ns in ref["sectors"].items():
        for name in ns:
            hits=byname[norm(name)]
            alias=aliases.get(name) if not hits else None
            if alias:hits=byname[norm(alias)]
            usable=[x for x in hits if x["id"] in keep]
            clipped=any(x.get("clipped") for x in hits)
            status=("missing-name" if not hits else "no-classified-geometry" if not usable else
                    "boundary-review" if clipped else "sector-review" if names[norm(name)]>1 else "alias-review" if alias else "name-match")
            rows.append(dict(sector=sector,name=name,status=status,candidateAlias=alias,osmIds=sorted({x["osmId"] for x in hits}),
                fragments=len(hits),retainedFragments=len(usable),mappedKm=round(sum(length(x["p"]) for x in usable)/1000,3),
                timedCandidate=any(x["osmId"] in races for x in usable)))
    counts=Counter(r["status"] for r in rows)
    # Preserve missing difficulty and boundary clipping as explicit work items.
    report=dict(source=ref["source"],advertisedPistes=ref["officialAdvertisedPistes"],advertisedKm=ref["officialAdvertisedKm"],
        referenceEntries=len(rows),referenceCountGap=ref["officialAdvertisedPistes"]-len(rows),statusCounts=dict(counts),
        bbox=cfg["bbox"],grid=[g["step"] for g in raw["grids"]],
        rawDownhillSegments=len(down),retainedDownhillSegments=sum(x["id"] in keep for x in down),
        mappedNamedDownhill=len(byname),retainedPisteSegments=len(playable["pistes"]),
        retainedConnectionSegments=sum(x.get("k")=="connection" for x in playable["pistes"]),
        rawConnectionSegments=sum(x.get("k")=="connection" for x in raw["pistes"]),
        retainedLifts=len(playable["lifts"]),timedCandidates=len(playable["courses"]),
        clippedDownhill=[dict(id=x["id"],name=x.get("n")) for x in down if x.get("clipped")],
        omittedPistes=[dict(id=x["id"],name=x.get("n"),kind=x.get("k"),difficulty=x.get("d")) for x in raw["pistes"] if x["id"] not in keep],
        omittedLifts=[dict(id=x["id"],name=x.get("n"),clipped=x.get("clipped")) for x in raw["lifts"] if x["id"] not in {l["id"] for l in playable["lifts"]}],
        unmappedReferenceNames=[r for r in rows if r["status"]!="name-match"],
        additionalMappedNames=sorted({x["n"] for x in down if x.get("n") and norm(x["n"]) not in names}),
        checklist=rows,coverageCertified=False,
        note="Exact normalized name match is only a reconciliation candidate. Check sector, geometry continuity, aliases, official count discrepancy, access links and actual skiing before claiming all pistes.")
    a.out.parent.mkdir(parents=True,exist_ok=True)
    a.out.write_text(json.dumps(report,ensure_ascii=False,indent=2)+"\n")
    print(json.dumps({k:v for k,v in report.items() if not isinstance(v,list)},ensure_ascii=False))
if __name__=="__main__":main()
