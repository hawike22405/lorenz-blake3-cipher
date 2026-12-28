"""Make vector timing plots from the validated historical table and repeated CPU pilot."""
import argparse
import csv
import sqlite3
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("project",type=Path)
    parser.add_argument("output",type=Path)
    args=parser.parse_args()
    base=args.project.resolve()/"Dataset Evaluation Hybrid/results/research-hybrid-full/experiments.db"
    db=sqlite3.connect(base.as_uri()+"?mode=ro&immutable=1",uri=True)
    plt.rcParams.update({"font.size":8,"pdf.fonttype":42,"svg.fonttype":"none"})
    names=[r[0] for r in db.execute("select distinct dataset from images order by dataset")]
    colors=plt.colormaps["tab10"].colors
    fig,(ax,bx)=plt.subplots(1,2,figsize=(7.1,2.7),layout="constrained")
    handles=[]
    for idx,name in enumerate(names):
        rows=list(db.execute("select raw_bytes,total_s,encrypt_MB_s from images where dataset=?",(name,)))
        ax.scatter([r[0]/1e6 for r in rows],[r[1] for r in rows],s=4,c=[colors[idx]],alpha=.27,
                   edgecolors="none",rasterized=True)
        handles.append(Line2D([],[],color=colors[idx],marker="o",linestyle="",markersize=4,label=name))
        bx.boxplot([r[2] for r in rows],positions=[idx],orientation="horizontal",showfliers=False,
                   widths=.5,patch_artist=True,boxprops={"facecolor":colors[idx],"alpha":.65},
                   medianprops={"color":"black"})
    ax.set(xscale="log",yscale="log",xlabel="Decoded raster (MB)",ylabel="Per-image total (s)")
    ax.legend(handles=handles,ncol=2,fontsize=6)
    bx.set(xscale="log",xlabel="Encryption throughput (MB/s)",yticks=range(len(names)),yticklabels=names)
    fig.savefig(args.output/"historical-timing.pdf")
    plt.close(fig)
    with (args.output/"new-pilot-repeats.csv").open() as f:
        rows=list(csv.DictReader(f))
    fig,(ax,bx)=plt.subplots(1,2,figsize=(6,2.2),layout="constrained")
    run=[r["repeat"] for r in rows]
    ax.bar(run,[float(r["wall_s"]) for r in rows],color="#38678b")
    bx.bar(run,[int(r["max_rss_KiB"])/1024 for r in rows],color="#478365")
    ax.set(xlabel="Serial CPU pilot repetition",ylabel="Elapsed time (s)")
    bx.set(xlabel="Serial CPU pilot repetition",ylabel="Maximum process RSS (MiB)")
    fig.savefig(args.output/"pilot-resources.pdf")
    plt.close(fig)


if __name__=="__main__":
    main()
