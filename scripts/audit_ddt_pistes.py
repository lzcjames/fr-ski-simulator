#!/usr/bin/env python3
"""Read the DDT Savoie open-licence piste dataset for reconciliation only.

Do not turn polygons, old data or uncertain names into fictional ski runs.
"""
import argparse,hashlib,io,json,re,unicodedata,urllib.request,urllib.parse,zipfile
from pathlib import Path
from xml.etree import ElementTree as ET

RESOURCE="https://www.data.gouv.fr/api/1/datasets/r/f20efeda-87ed-4d33-aba7-e58ab7783a07"
SOURCE="https://www.data.gouv.fr/datasets/pistes-de-ski-savoie"
CREDIT="DDT Savoie (DDT 73), Licence Ouverte / Open Licence 2.0; catalogue metadata updated 2022-05-18"
MAX=50_000_000

def norm(s):
    return re.sub("[^a-z0-9]","", "".join(c for c in unicodedata.normalize("NFKD",str(s).casefold()) if not unicodedata.combining(c)))
def fetch(url):
    p=urllib.parse.urlsplit(url)
    if p.scheme!="https" or not p.hostname or not (p.hostname.endswith(".gouv.fr") or p.hostname.endswith(".geopf.fr")):
        raise ValueError("unapproved source host "+str(p.hostname))
    req=urllib.request.Request(url,headers={"User-Agent":"FR-Ski-Simulator/2.1 GIS reconciliation"})
    with urllib.request.urlopen(req,timeout=60) as r:
        raw=r.read(MAX+1);final=r.geturl()
    if len(raw)>MAX:raise ValueError("resource exceeds 50 MB")
    if urllib.parse.urlsplit(final).scheme not in ("http","https"):raise ValueError("invalid final URL")
    return raw,final
def download(out):
    raw,url=fetch(RESOURCE)
    (out/"resource-response.bin").write_bytes(raw)
    if not zipfile.is_zipfile(io.BytesIO(raw)):
        # Catalogue may return an Atom download feed, not the actual archive.
        root=ET.fromstring(raw)
        links=[]
        for el in root.iter():
            if el.tag.split("}")[-1]=="link":
                href=el.attrib.get("href","")
                if href and (".zip" in href.casefold() or "zip" in el.attrib.get("type","").casefold()):
                    links.append(urllib.parse.urljoin(url,href))
        if not links:raise ValueError("catalogue response has no ZIP enclosure")
        raw,url=fetch(links[0])
    if not zipfile.is_zipfile(io.BytesIO(raw)):raise ValueError("not a ZIP archive")
    path=out/"ddt-pistes.zip";path.write_bytes(raw)
    return path,url,hashlib.sha256(raw).hexdigest()

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--out",type=Path,required=True)
    p.add_argument("--config",type=Path,required=True)
    p.add_argument("--reference",type=Path,required=True)
    a=p.parse_args();a.out.mkdir(parents=True,exist_ok=True)
    report={"source":SOURCE,"resource":RESOURCE,"credit":CREDIT,"purpose":"review-only; no new game geometry","passed":False}
    try:
        import pyogrio
        from pyproj import CRS,Transformer
        from shapely.geometry import box,mapping
        from shapely.ops import transform
        path,url,digest=download(a.out);report.update(downloadUrl=url,sha256=digest)
        bbox=json.loads(a.config.read_text())["bbox"]
        names=[(s,n) for s,ns in json.loads(a.reference.read_text())["sectors"].items() for n in ns]
        domain=box(*bbox)
        layers=[];features=[];matches=[]
        with zipfile.ZipFile(path) as z:
            infos=z.infolist()
            if sum(i.file_size for i in infos)>200_000_000:raise ValueError("expanded ZIP too large")
            shps=[i.filename for i in infos if i.filename.lower().endswith(".shp") and ".." not in Path(i.filename).parts]
            if not shps:raise ValueError("no shapefile")
        for shp in shps:
            uri="zip://"+str(path.resolve())+"!"+shp
            info=pyogrio.read_info(uri)
            crs=info["crs"]
            if not crs:raise ValueError("missing source CRS")
            forward=Transformer.from_crs("EPSG:4326",crs,always_xy=True).transform
            back=Transformer.from_crs(crs,"EPSG:4326",always_xy=True).transform
            frame=pyogrio.read_dataframe(uri,bbox=transform(forward,domain).bounds)
            if len(frame)>10000:raise ValueError("too many local features")
            frame=frame.to_crs("EPSG:4326")
            layer={"file":shp,"crs":crs,"fields":list(info["fields"]),"geometryType":info["geometry_type"],"localFeatures":0}
            for ix,row in frame.iterrows():
                g=row.geometry
                if g is None or g.is_empty or not g.intersects(domain):continue
                props={k:str(v) for k,v in row.items() if k!=frame.geometry.name and v is not None}
                props.update(sourceLayer=shp,sourceRow=str(ix))
                layer["localFeatures"]+=1
                fid=str(len(features))
                features.append({"type":"Feature","id":fid,"geometry":mapping(g),"properties":props})
                # Exact normalized attribute match only. No spatial inference or guessed naming.
                for sector,name in names:
                    fields=[k for k,v in props.items() if norm(v)==norm(name)]
                    if fields:matches.append({"sector":sector,"name":name,"featureId":fid,"fields":fields,"geometryType":g.geom_type})
            layers.append(layer)
        report.update(layers=layers,localFeatures=len(features),exactNameMatches=matches,passed=True)
        (a.out/"local-ddt-features.geojson").write_text(json.dumps({"type":"FeatureCollection","features":features},ensure_ascii=False),encoding="utf-8")
    except Exception as e:
        report["error"]=str(e)
    finally:
        (a.out/"ddt-audit.json").write_text(json.dumps(report,indent=2,ensure_ascii=False),encoding="utf-8")
        print(json.dumps(report,ensure_ascii=False))
    if not report["passed"]:raise SystemExit("Open-data source audit failed; no geometry imported")
if __name__=="__main__":main()
