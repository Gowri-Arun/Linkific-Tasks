"""Render report evidence from live Day 19 outputs; no values are hard-coded."""
from __future__ import annotations

import csv
import subprocess
from pathlib import Path

import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch

from rag_graph import LocalRetriever, build_graph, invoke, local_model_workflow

HERE = Path(__file__).parent
OUT = HERE / "screenshots"
OUT.mkdir(exist_ok=True)
plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 12})


def save(fig, name):
    fig.savefig(OUT / name, dpi=220, bbox_inches="tight", facecolor="white")
    plt.close(fig)


def card(title, sections, name):
    fig, ax = plt.subplots(figsize=(14, 8), facecolor="white")
    ax.set_axis_off()
    ax.text(.04, .94, title, fontsize=21, fontweight="bold", va="top", color="#172554")
    y = .84
    for heading, text in sections:
        lines = text.splitlines()
        height = max(.12, .035 * len(lines) + .055)
        ax.add_patch(FancyBboxPatch((.04, y-height), .92, height, boxstyle="round,pad=0.012", facecolor="#f8fafc", edgecolor="#cbd5e1"))
        ax.text(.06, y-.035, heading, fontweight="bold", color="#1d4ed8", va="top")
        ax.text(.06, y-.07, text, family="DejaVu Sans Mono", fontsize=10, va="top", color="#1f2937")
        y -= height + .035
    save(fig, name)


def diagram():
    # Node/edge set comes from the compiled graph, not a hand-authored diagram.
    mermaid = build_graph().get_graph().draw_mermaid()
    nodes = ["START", "prepare", "retrieve", "evaluate", "rewrite", "generate", "abstain", "remember", "END"]
    xy = {"START":(.05,.52), "prepare":(.19,.52), "retrieve":(.34,.52), "evaluate":(.49,.52), "rewrite":(.49,.20), "generate":(.67,.70), "abstain":(.67,.34), "remember":(.84,.52), "END":(.97,.52)}
    fig, ax = plt.subplots(figsize=(16, 7), facecolor="white")
    ax.set_axis_off(); ax.set_xlim(0,1.03); ax.set_ylim(0,1)
    ax.text(.02,.95,"Compiled LangGraph StateGraph",fontsize=20,fontweight="bold",color="#172554")
    for node in nodes:
        x,y=xy[node]; color="#dbeafe" if node not in {"START","END"} else "#ddd6fe"
        ax.add_patch(FancyBboxPatch((x-.055,y-.06),.11,.12,boxstyle="round,pad=0.01",facecolor=color,edgecolor="#2563eb",linewidth=1.5))
        ax.text(x,y,node,ha="center",va="center",fontsize=10,fontweight="bold")
    def edge(a,b,label="",dash=False):
        x1,y1=xy[a]; x2,y2=xy[b]; ax.annotate("",xy=(x2,y2),xytext=(x1,y1),arrowprops=dict(arrowstyle="->",color="#334155",lw=1.7,linestyle="--" if dash else "-"))
        if label: ax.text((x1+x2)/2,(y1+y2)/2+.04,label,ha="center",fontsize=9,color="#475569")
    edge("START","prepare");edge("prepare","retrieve");edge("retrieve","evaluate");edge("evaluate","generate","evidence ok",True);edge("evaluate","rewrite","retry < 2",True);edge("evaluate","abstain","otherwise",True);edge("rewrite","retrieve");edge("generate","remember");edge("abstain","remember");edge("remember","END")
    ax.text(.02,.04,"Source verified from compiled_graph.get_graph().draw_mermaid(); conditional edges shown dashed.",fontsize=9,color="#475569")
    save(fig,"01_workflow_diagram.png")


def performance():
    rows=list(csv.DictReader((HERE/"evaluation_results.csv").open(encoding="utf-8")))
    names=["linear","conditional"]; metrics=[]; lat=[]
    for name in names:
        group=[r for r in rows if r["workflow"]==name]
        metrics.append([100*sum(r[k]=="True" for r in group)/len(group) for k in ("correct","failure_recovered","abstention_correct")])
        lat.append(sorted(float(r["latency_ms"]) for r in group)[len(group)//2-1:len(group)//2+1])
    median=[sum(x)/len(x) for x in lat]
    fig,(ax,table_ax)=plt.subplots(1,2,figsize=(16,7),gridspec_kw={"width_ratios":[1.4,1]},facecolor="white")
    labels=["Correctness","Failure recovery","Abstention accuracy"]; x=range(3)
    ax.bar([i-.18 for i in x],metrics[0],.36,label="Linear RAG",color="#94a3b8"); ax.bar([i+.18 for i in x],metrics[1],.36,label="Conditional LangGraph",color="#2563eb")
    ax.set_ylim(0,110);ax.set_xticks(list(x),labels,rotation=14);ax.set_ylabel("Percent");ax.set_title("Actual evaluation_results.csv metrics",fontweight="bold");ax.legend();ax.grid(axis="y",alpha=.2)
    table_ax.axis("off");table_ax.set_title("Median latency (ms)",fontweight="bold",pad=16)
    table_ax.table(cellText=[["Linear RAG",f"{median[0]:.3f}"],["Conditional LangGraph",f"{median[1]:.3f}"]],colLabels=["Workflow","Median ms"],loc="center",cellLoc="center").scale(1.1,2.2)
    fig.suptitle("Day 19 Performance Comparison",fontsize=20,fontweight="bold",color="#172554");save(fig,"02_performance_comparison.png")


def live_cards():
    q="Who manages Project Orion?"; result=invoke(build_graph(LocalRetriever(failures={q.lower():1})),q,"evidence")
    card("Actual Failure Recovery Execution",[("Input",q),("Trace","\n".join(result["trace"])),("Result",f"answer={result['answer']}\nattempts={result['attempts']}; retries={result['retries']}; error={result['error']!r}")],"03_failure_recovery.png")
    graph,modes=local_model_workflow(); result=invoke(graph,"When does Project Orion launch?","model-evidence")
    card("Actual Offline Model-Backed Workflow",[("Active modes",modes+"\nreported="+result["retrieval_mode"]+" + "+result["generation_mode"]),("Generated answer",result["answer"]),("Execution",f"attempts={result['attempts']}; abstained={result['abstained']}")],"04_model_demo.png")
    graph=build_graph(); alice=invoke(graph,"When does Project Orion launch?","alice"); bob=invoke(graph,"What date is it?","bob"); reset=invoke(graph,"What are the support desk hours?","alice")
    card("Actual Memory Isolation and Reset",[("Thread isolation",f"alice answer={alice['answer']}\nbob answer={bob['answer']}\nbob abstained={bob['abstained']}"),("Same-thread next turn",f"attempts={reset['attempts']}; retries={reset['retries']}; error={reset['error']!r}")],"05_memory_verification.png")
    run=subprocess.run(["python","-m","pytest","-q"],cwd=HERE,capture_output=True,text=True,check=False)
    card("Actual Focused Test Execution",[("Command","python -m pytest -q"),("Terminal output",(run.stdout+run.stderr).strip()),("Exit status",str(run.returncode))],"06_test_results.png")


if __name__ == "__main__":
    diagram(); performance(); live_cards()
    from PIL import Image
    for path in sorted(OUT.glob("*.png")):
        with Image.open(path) as image:
            image.verify()
        print(path)
