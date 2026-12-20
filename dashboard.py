"""Native Python interactive option calculator (Tkinter + Matplotlib)."""
import tkinter as tk
from tkinter import ttk, messagebox
from matplotlib.figure import Figure
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
from run import load,quote_cases
import options as O
import numpy as np

def main():
    root=tk.Tk(); root.title("Options Pricing and Risk Dashboard"); root.geometry("1080x700")
    examples={x["id"]:dict(x) for x in load("sample_positions.json")}
    for case,common in quote_cases():
        for q in case["options"]:
            examples[q["id"]]=dict(common,type=q["type"],volatility=q["reportedIV"],target=(q["bid"]+q["ask"])/2)
    controls=ttk.Frame(root,padding=15); controls.pack(side="left",fill="y")
    chart=ttk.Frame(root,padding=12); chart.pack(side="right",fill="both",expand=True)
    choice=tk.StringVar(value=next(iter(examples)))
    ttk.Label(controls,text="Contract preset").pack(anchor="w")
    selector=ttk.Combobox(controls,textvariable=choice,values=list(examples),state="readonly",width=28); selector.pack(fill="x",pady=(0,10))
    fields={}
    for key,label in [("type","Option type"),("spot","Spot"),("strike","Strike"),("years","Years to maturity"),("rate","Risk-free rate (%)"),("dividend","Dividend yield (%)"),("volatility","Volatility (%)"),("target","Target midpoint (optional)"),("spotPct","Spot shock (%)"),("volPoints","Volatility shock (points)")]:
        ttk.Label(controls,text=label).pack(anchor="w"); fields[key]=tk.StringVar()
        if key=="type": ttk.Combobox(controls,textvariable=fields[key],values=["call","put"],state="readonly").pack(fill="x")
        else: ttk.Entry(controls,textvariable=fields[key]).pack(fill="x")
    figure=Figure(figsize=(6,4),dpi=100); ax=figure.add_subplot(111)
    canvas=FigureCanvasTkAgg(figure,master=chart); canvas.get_tk_widget().pack(fill="both",expand=True)
    result=tk.StringVar(); ttk.Label(chart,textvariable=result,justify="left",font=("Consolas",11)).pack(fill="x",pady=8)
    def reprice():
        try:
            x={k:float(fields[k].get()) for k in ("spot","strike","years","rate","dividend","volatility")}
            for k in ("rate","dividend","volatility"): x[k]/=100
            x["type"]=fields["type"].get()
            a=O.bsm(x); tree=O.crr(x,600,"american")
            s=O.stress(x,dict(spotPct=float(fields["spotPct"].get())/100,volPoints=float(fields["volPoints"].get())))
            target=fields["target"].get().strip()
            iv=O.implied_vol(x,float(target))*100 if target else None
            fmt=lambda v:"n/a" if v is None else f"{v:.5f}"
            result.set(f"European BSM: {a['price']:.5f}    American CRR: {tree:.5f}\n"
                       f"Delta: {fmt(a['delta'])}  Gamma: {fmt(a['gamma'])}  Vega: {fmt(a['vega'])}\n"
                       f"Theta: {fmt(a['theta'])}  Rho: {fmt(a['rho'])}  Stress P&L: {s['exactPnL']:.5f}"
                       +(f"\nMidpoint implied vol: {iv:.4f}%" if iv is not None else ""))
            spots=np.linspace(x["spot"]*.65,x["spot"]*1.35,61)
            modeled=[O.bsm(dict(x,spot=float(spot)))["price"] for spot in spots]
            payoffs=[O.intrinsic(dict(x,spot=float(spot))) for spot in spots]
            ax.clear(); ax.plot(spots,modeled,label="BSM value"); ax.plot(spots,payoffs,"--",label="Expiry payoff")
            ax.axvline(x["spot"],color="gray",lw=.8); ax.set(xlabel="Underlying spot",ylabel="Option value",title="Spot sensitivity"); ax.grid(alpha=.2); ax.legend()
            figure.tight_layout(); canvas.draw()
        except (ValueError,TypeError,OverflowError) as error: messagebox.showerror("Invalid entry",str(error))
    def select(_=None):
        x=examples[choice.get()]
        for k in fields:
            value=x.get(k,0 if k in ("spotPct","volPoints") else "")
            if k in ("rate","dividend","volatility"): value=float(value)*100
            fields[k].set(str(value))
        reprice()
    ttk.Button(controls,text="Calculate and stress",command=reprice).pack(fill="x",pady=10)
    selector.bind("<<ComboboxSelected>>",select); select()
    root.mainloop()

if __name__=="__main__": main()

