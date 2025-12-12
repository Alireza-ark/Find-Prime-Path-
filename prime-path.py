#!/usr/bin/env python3
import re
from collections import defaultdict
import tkinter as tk
from tkinter import scrolledtext
import networkx as nx
import matplotlib.pyplot as plt
from matplotlib.patches import Circle
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg

# -----------------------
# Parsing helpers
# -----------------------
_EDGE_RE = re.compile(r'^\s*([^,\-\s>]+)\s*(?:,|->|>|-|:|\s)\s*([^,\-\s>]+)\s*$')
def parse_edge(line: str):
    m = _EDGE_RE.match(line.strip())
    if not m:
        return None
    return m.group(1), m.group(2)

# -----------------------
# Graph structure
# -----------------------
class Graph:
    def __init__(self):
        self.adj = defaultdict(list)
        self.nodes = set()
    def add_edge(self, u, v):
        if v not in self.adj[u]:
            self.adj[u].append(v)
        self.nodes.add(u)
        self.nodes.add(v)
    def neighbors(self, u):
        return list(self.adj.get(u, []))

# -----------------------
# Input
# -----------------------
def read_graph_interactive():
    g = Graph()
    entry = input("Enter Entry node: ").strip()
    final = input("Enter Final node: ").strip()
    print("Enter edges (A B or A->B). Enter '-' or empty line to stop:")
    while True:
        line = input().strip()
        if not line or line=="-":
            break
        pr = parse_edge(line)
        if not pr:
            print("Incorrect format:", line)
        else:
            g.add_edge(*pr)
    g.nodes.add(entry)
    g.nodes.add(final)
    return g, entry, final

# -----------------------
# Path generation
# -----------------------
def _sort_key(x):
    try: return (0,int(x))
    except: return (1,x)

def generate_levels(graph, final_node):
    levels = {}
    lvl0=[]
    for n in sorted(graph.nodes, key=_sort_key):
        lvl0.append(([n],"!" if n==final_node else ""))
    levels[0]=lvl0
    level=1
    while True:
        prev=levels[level-1]
        next_level=[]
        for path,status in prev:
            if status!="": 
                continue
            last=path[-1]
            neighs=graph.neighbors(last)
            if not neighs:
                next_level.append((path,"*"))
                continue
            for nxt in neighs:
                if nxt in path:
                    next_level.append((path+[nxt],"*"))
                    continue
                if nxt==final_node:
                    next_level.append((path+[nxt],"!"))
                    continue
                new_path=path+[nxt]
                nn=graph.neighbors(nxt)
                if not nn or all(t in new_path for t in nn):
                    next_level.append((new_path,"*"))
                    continue
                next_level.append((new_path,""))
        if not next_level:
            break
        levels[level]=next_level
        if not any(s=="" for _,s in next_level):
            break
        level+=1
    return levels

def _flatten(levels):
    out=[]
    for L in sorted(levels.keys()):
        out.extend(levels[L])
    return out

def _is_subpath(a,b):
    if len(a)>len(b):
        return False
    for i in range(len(b)-len(a)+1):
        if b[i:i+len(a)]==a:
            return True
    return False

def extract_prime_paths(levels):
    flat=_flatten(levels)
    primes=[]
    for i,(p,s) in enumerate(flat):
        if len(p)<2:
            continue
        sub=False
        for j,(q,sq) in enumerate(flat):
            if j!=i and len(q)>len(p) and _is_subpath(p,q):
                sub=True
                break
        if not sub:
            primes.append((p,s))
    out=[]
    seen=set()
    for p,s in primes:
        key=tuple(p)+(s,)
        if key not in seen:
            seen.add(key)
            out.append((p,s))
    return out

# -----------------------
# GUI + Visualization
# -----------------------
def visualize_graph_special_nodes(graph, levels, entry, final):
    root = tk.Tk()
    root.title("Graph Visualization with Scrollable Output")
    root.geometry("1000x700")

    fig, ax = plt.subplots(figsize=(7,5))
    G = nx.DiGraph()
    for u in graph.adj:
        for v in graph.adj[u]:
            G.add_edge(u,v)
    pos = nx.spring_layout(G, seed=42)

    # Draw all nodes normally except final
    node_colors = ["lightblue" if n != final else "red" for n in G.nodes()]
    node_sizes = [1200 if n != final else 2000 for n in G.nodes()]  # bigger final node
    nx.draw(G, pos, with_labels=True, node_size=node_sizes, node_color=node_colors, arrowsize=20, ax=ax)

    # Draw paths with colors
    flat_paths = _flatten(levels)
    for path,status in flat_paths:
        edges=[(path[i],path[i+1]) for i in range(len(path)-1)]
        if not edges:
            continue
        color="green" if status=="!" else "red" if status=="*" else "blue"
        nx.draw_networkx_edges(G,pos,edgelist=edges,edge_color=color,width=2.5,ax=ax)

    # Draw entry arrow
    entry_pos = pos[entry]
    ax.annotate("", xy=entry_pos, xytext=(entry_pos[0]-0.15, entry_pos[1]+0.15),
                arrowprops=dict(arrowstyle="->", color="black", lw=2))

    # Draw extra double circle around final node
    final_pos = pos[final]
    outer_circle = Circle(final_pos, radius=0.12, fill=False, color='orange', linewidth=3)
    inner_circle = Circle(final_pos, radius=0.08, fill=False, color='yellow', linewidth=2)
    ax.add_patch(outer_circle)
    ax.add_patch(inner_circle)

    ax.set_title("Graph Paths Visualization\nEntry marked with arrow, Final node highlighted")

    # Embed figure in Tkinter
    canvas = FigureCanvasTkAgg(fig, master=root)
    canvas.draw()
    canvas.get_tk_widget().pack(side=tk.TOP, fill=tk.BOTH, expand=1)

    # Scrollable Text widget for output
    text_frame = tk.Frame(root)
    text_frame.pack(side=tk.BOTTOM, fill=tk.BOTH, expand=0)
    scroll_text = scrolledtext.ScrolledText(text_frame, height=15, wrap=tk.WORD, font=("Consolas", 20))
    scroll_text.pack(fill=tk.BOTH, expand=True)

    # Insert paths with status (* or !) at the end
    scroll_text.insert(tk.END, "All Paths by Level:\n")
    for L in sorted(levels.keys()):
        scroll_text.insert(tk.END, f"Level {L}:\n")
        for p,s in levels[L]:
            status=s if s else ""
            scroll_text.insert(tk.END, f"  {p} {status}\n")

    primes = extract_prime_paths(levels)
    scroll_text.insert(tk.END, "\nPrime Paths:\n")
    for p,s in primes:
        status=s if s else ""
        scroll_text.insert(tk.END, f"  {p} {status}\n")

    scroll_text.configure(state=tk.DISABLED)
    root.mainloop()

# -----------------------
# MAIN
# -----------------------
def main():
    g, entry, final = read_graph_interactive()
    levels = generate_levels(g, final)
    visualize_graph_special_nodes(g, levels, entry, final)

if __name__=="__main__":
    main()
1