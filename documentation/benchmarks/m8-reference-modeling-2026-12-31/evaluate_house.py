"""Independent fixture evaluator; never supplied to the local modeling agent."""
import sys
import numpy as np
from PIL import Image
from collections import deque

COLORS = ["#d79552", "#a63d40", "#644835", "#4e95a6"]

def landmarks(path):
    rgb = np.asarray(Image.open(path).convert("RGB"), dtype=float)
    palette = np.array([[int(c[i:i+2],16) for i in (1,3,5)] for c in COLORS])
    distance = np.linalg.norm(rgb[:,:,None,:]-palette[None,None,:,:], axis=-1)
    foreground = np.linalg.norm(rgb-rgb[0,0],axis=-1)>20
    masks = [(distance.argmin(axis=-1)==i)&(distance[:,:,i]<85)&foreground for i in range(len(COLORS))]
    for index, mask in enumerate(masks):
        remaining = set(zip(*np.where(mask)))
        components = []
        while remaining:
            first = remaining.pop()
            queue = deque([first])
            component = [first]
            while queue:
                y,x = queue.popleft()
                for point in ((y-1,x),(y+1,x),(y,x-1),(y,x+1)):
                    if point in remaining:
                        remaining.remove(point)
                        queue.append(point)
                        component.append(point)
            components.append(component)
        filtered = np.zeros_like(mask)
        threshold = max(100, max(map(len,components),default=0)*0.1)
        for component in components:
            if len(component)>=threshold:
                yy,xx = zip(*component)
                filtered[yy,xx] = True
        masks[index] = filtered
    def bounds(mask):
        y,x = np.where(mask)
        if len(x)<100:
            raise ValueError("Missing reference color landmark.")
        return np.array([x.min(),y.min(),x.max()+1,y.max()+1],dtype=float)
    whole=bounds(np.logical_or.reduce(masks))
    boxes=[(bounds(mask)-np.tile(whole[:2],2))/np.tile(whole[2:]-whole[:2],2) for mask in masks]
    return boxes

def iou(a,b):
    overlap=np.maximum(0,np.minimum(a[2:],b[2:])-np.maximum(a[:2],b[:2])).prod()
    return float(overlap/((a[2:]-a[:2]).prod()+(b[2:]-b[:2]).prod()-overlap))

if __name__=="__main__":
    actual=landmarks(sys.argv[2])
    expected=landmarks(sys.argv[1])
    scores=[iou(a,b) for a,b in zip(actual,expected)]
    print("Landmark IoU (body, roof, door, windows):",scores)
    sys.exit(0 if min(scores)>=0.65 else 1)
