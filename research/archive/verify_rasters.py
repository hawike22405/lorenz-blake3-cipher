"""Re-decode manifest inputs. Digest each decoded pixel buffer without running any cipher."""
import argparse
import csv
import gzip
import hashlib
import sys
from collections import Counter
from pathlib import Path
from zipfile import ZipFile
from audit import check, write_csv


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("project",type=Path)
    parser.add_argument("output",type=Path)
    args=parser.parse_args()
    root=args.project.resolve()
    sys.path.insert(0,str(root/"Dataset Evaluation Hybrid/scripts"))
    from inputs import decode
    with gzip.open(args.output/"manifest.csv.gz","rt",newline="") as f:
        manifest=list(csv.DictReader(f))
    rows=[]
    for collection in sorted({r["dataset"] for r in manifest}, key=lambda k: (k=="BURSTbase",k)):
        group=[r for r in manifest if r["dataset"]==collection]
        with ZipFile(root/"Datasets"/group[0]["archive"]) as z:
            counts=Counter()
            for r in group:
                arr,_,mode=decode(z.read(r["member"]),Path(r["member"]).suffix.lower())
                height,width=arr.shape[:2]
                check((width,height,mode,arr.nbytes)==(int(float(r["width"])),int(float(r["height"])),
                      r["mode"],int(float(r["raw_bytes"]))),f"geometry mismatch {r['image_id']}")
                check(hashlib.sha256(arr).hexdigest()==r["raw_sha256"],f"raster mismatch {r['image_id']}")
                counts["matching_rasters"]+=1
                counts["decoded_bytes"]+=arr.nbytes
                del arr
        rows.append(dict(dataset=collection,**counts))
        write_csv(args.output/"raster-replay.csv",rows)
        print(collection,dict(counts),flush=True)


if __name__=="__main__":
    main()
