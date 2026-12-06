"""Генерация синтетических составных диаграмм с разметкой YOLO."""
from pathlib import Path
import json, random, shutil
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

CLASSES=["bar","segment","percentage_label","column_label","bottom_value","legend_item"]

def generate_dataset(root: str | Path, train: int=60, val: int=20, test: int=20, seed: int=42) -> dict:
    """Создать синтетические PNG, YOLO labels и независимые split-выборки."""
    root=Path(root); rng=random.Random(seed); np_rng=np.random.default_rng(seed)
    for split in ("train","val","test"):
        (root/"images"/split).mkdir(parents=True,exist_ok=True);(root/"labels"/split).mkdir(parents=True,exist_ok=True)
    counts={"train":train,"val":val,"test":test}; total=0; class_counts={name:0 for name in CLASSES}
    for split,n in counts.items():
        for idx in range(n):
            ncols=rng.randint(3,7); nseg=rng.randint(3,5); vals=np_rng.uniform(5,35,size=(nseg,ncols)); vals=vals/vals.sum(axis=0)*100
            fig,ax=plt.subplots(figsize=(7,4),dpi=100); bottoms=np.zeros(ncols); colors=plt.get_cmap("Set2")(np.linspace(0,1,nseg))
            for s in range(nseg):
                ax.bar(np.arange(ncols),vals[s],bottom=bottoms,color=colors[s],width=.65,edgecolor="white",linewidth=.5)
                for c in range(ncols): ax.text(c,bottoms[c]+vals[s,c]/2,f"{vals[s,c]:.0f}%",ha="center",va="center",fontsize=6)
                bottoms+=vals[s]
            ax.set_xticks(range(ncols),[f"M{i+1}" for i in range(ncols)],fontsize=7);ax.set_ylim(0,100);ax.set_title(f"Synthetic stacked chart {idx}",fontsize=8);ax.grid(axis="y",alpha=.2)
            fig.tight_layout(); name=f"{split}_{idx:05d}.png"; image_path=root/"images"/split/name; fig.savefig(image_path);plt.close(fig)
            # Labels are generated from the exact plotting layout (normalized xywh).
            # This is a synthetic training fixture; real-slide labels must be manually validated.
            W,H=700,400; labels=[]
            left=75; right=680; top=45; bottom=335; plotw=right-left; ploth=bottom-top; slot=plotw/ncols; barw=slot*.65
            for c in range(ncols):
                x=left+(c+.5)*slot; bx1=x-barw/2; bx2=x+barw/2
                labels.append((0,(bx1+bx2)/2/W,(top+bottom)/2/H,barw/W,ploth/H));class_counts["bar"]+=1
                cum=0
                for s in range(nseg):
                    sh=vals[s,c]/100*ploth; ybottom=bottom-cum; ytop=ybottom-sh
                    labels.append((1,(bx1+bx2)/2/W,((ytop+ybottom)/2)/H,barw/W,sh/H));class_counts["segment"]+=1
                    labels.append((2,(x)/W,((ytop+ybottom)/2-1)/H,min(.07,barw/W),min(.035,sh/H)));class_counts["percentage_label"]+=1
                    cum+=sh
                labels.append((3,x/W,(350)/H,.07,.025));class_counts["column_label"]+=1
                labels.append((4,x/W,(365)/H,.07,.025));class_counts["bottom_value"]+=1
            with (root/"labels"/split/(Path(name).stem+".txt")).open("w",encoding="utf-8") as f:
                for cls,x,y,bw,bh in labels:
                    f.write(f"{cls} {min(.999,max(.001,x)):.6f} {min(.999,max(.001,y)):.6f} {min(.999,max(.001,bw)):.6f} {min(.999,max(.001,bh)):.6f}\n")
            total+=1
    yaml_text="path: .\ntrain: images/train\nval: images/val\ntest: images/test\nnames:\n"+"".join(f"  {i}: {name}\n" for i,name in enumerate(CLASSES))
    (root/"dataset.yaml").write_text(yaml_text,encoding="utf-8")
    meta={"seed":seed,"split_counts":counts,"total_images":total,"classes":CLASSES,"label_object_counts":class_counts,"note":"Synthetic labels are approximate for plotting geometry; validate before interpreting model metrics."}
    (root/"dataset_stats.json").write_text(json.dumps(meta,ensure_ascii=False,indent=2),encoding="utf-8")
    return meta
