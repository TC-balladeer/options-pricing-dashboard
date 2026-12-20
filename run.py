"""Execute option analytics, market quote trial, and Matplotlib dashboard."""
from pathlib import Path
from datetime import date
import csv
import json
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import options as O

ROOT=Path(__file__).resolve().parent
OUT=ROOT/"results"

def load(name): return json.loads((ROOT/name).read_text(encoding="utf-8-sig"))
def save(name,rows):
    with (OUT/name).open("w",newline="",encoding="utf-8") as f:
        writer=csv.DictWriter(f,fieldnames=list(rows[0])); writer.writeheader(); writer.writerows(rows)

def quote_cases():
    for c in load("market_data/option_quote_examples.json")["cases"]:
        years=(date.fromisoformat(c["expiry"])-date.fromisoformat(c["quoteDate"])).days/365
        dividend=sum(c["dividends"])/c["spot"]
        yield c,dict(spot=c["spot"],strike=c["strike"],years=years,rate=c["rate"],dividend=dividend)

def run():
    OUT.mkdir(exist_ok=True)
    book=load("sample_positions.json"); scenarios=load("sample_scenarios.json")
    contracts=[]
    for p in book:
        b=O.bsm(p); tree_e=O.crr(p,600,"european"); tree_a=O.crr(p,600,"american")
        contracts.append(dict(id=p["id"],type=p["type"],strike=p["strike"],years=p["years"],volatility=p["volatility"],
                              price=b["price"],delta=b["delta"],gamma=b["gamma"],vega_per_vol_point=b["vega"],theta_per_day=b["theta"],
                              rho_per_100bp=b["rho"],implied_volatility=O.implied_vol(p,b["price"]),lower_bound=b["lowerBound"],
                              upper_bound=b["upperBound"],crr_european=tree_e,crr_american=tree_a,early_exercise_premium=tree_a-tree_e))
    book_risk=O.portfolio(book); summaries=[]; details=[]; surface=[]
    for s in scenarios:
        a=O.portfolio_stress(book,s); summaries.append(dict(scenario=s["id"],spot_pct=s["spotPct"],vol_points=s["volPoints"],rate_bp=s["rateBp"],days=s["days"],**a["totals"]))
        details.extend(dict(scenario=s["id"],**r) for r in a["rows"])
    for spot in [60,70,80,90,100,110,120,130,140]:
        for vol in [.1,.15,.2,.25,.3,.4,.5]: surface.append(dict(spot=spot,volatility=vol,**O.bsm(dict(book[0],spot=spot,volatility=vol))))
    for file,rows in [("contract_analytics.csv",contracts),("position_greeks.csv",book_risk["positions"]),
                      ("portfolio_summary.csv",[dict(underlying=book_risk["underlying"],spot=book_risk["spot"],**book_risk["totals"])]),
                      ("portfolio_scenarios.csv",summaries),("position_scenarios.csv",details),("spot_vol_surface.csv",surface)]: save(file,rows)
    (OUT/"results.json").write_text(json.dumps(dict(provenance="Illustrative contracts and portfolio",contracts=contracts,portfolio=book_risk,scenarioSummary=summaries,stressDetails=details,surface=surface),indent=2),encoding="utf-8")
    rows=[]; pairs=[]; stresses=[]
    for c,common in quote_cases():
        for q in c["options"]:
            x=dict(common,type=q["type"],volatility=q["reportedIV"]); a=O.bsm(x); tree=O.crr(x,1000,"american")
            mid=(q["bid"]+q["ask"])/2; iv=O.implied_vol(x,mid)
            rows.append(dict(underlying=c["underlying"],contract=q["id"],quote_date=c["quoteDate"],expiry=c["expiry"],spot=c["spot"],
                             strike=c["strike"],type=q["type"],tenor_days=common["years"]*365,rate_pct=c["rate"]*100,
                             dividend_proxy_pct=common["dividend"]*100,bid=q["bid"],ask=q["ask"],mid=mid,vendor_iv_pct=q["reportedIV"]*100,
                             bsm_at_vendor_iv=a["price"],bsm_error=a["price"]-mid,bsm_inside_spread=q["bid"]<=a["price"]<=q["ask"],
                             american_tree_at_vendor_iv=tree,american_error=tree-mid,american_inside_spread=q["bid"]<=tree<=q["ask"],
                             european_mid_iv_pct=iv*100,iv_gap_points=(iv-q["reportedIV"])*100,delta=a["delta"],gamma=a["gamma"],vega_per_point=a["vega"],theta_per_day=a["theta"],rho_per_100bp=a["rho"]))
            for s in [dict(name="spot_down_5pct",spotPct=-.05),dict(name="spot_up_5pct",spotPct=.05),dict(name="vol_up_5_points",volPoints=5),dict(name="combined_downside",spotPct=-.10,volPoints=5,days=5)]:
                stresses.append(dict(contract=q["id"],scenario=s["name"],**O.stress(dict(x,volatility=iv),s)))
        call=next(q for q in c["options"] if q["type"]=="call"); put=next(q for q in c["options"] if q["type"]=="put")
        cm=(call["bid"]+call["ask"])/2; pm=(put["bid"]+put["ask"])/2
        iv=O.implied_vol(dict(common,type="call",volatility=call["reportedIV"]),cm)
        test=O.bsm(dict(common,type="put",volatility=iv))["price"]
        parity=cm-pm-(c["spot"]*np.exp(-common["dividend"]*common["years"])-c["strike"]*np.exp(-c["rate"]*common["years"]))
        pairs.append(dict(underlying=c["underlying"],call_mid=cm,put_mid=pm,call_calibrated_iv_pct=iv*100,put_price_using_call_iv=test,put_error=test-pm,put_inside_spread=put["bid"]<=test<=put["ask"],european_parity_residual=float(parity)))
    for file,data in [("market_quote_trial.csv",rows),("market_pair_crosscheck.csv",pairs),("market_quote_scenarios.csv",stresses)]: save(file,data)
    bsm_mae=sum(abs(r["bsm_error"]) for r in rows)/len(rows); tree_mae=sum(abs(r["american_error"]) for r in rows)/len(rows)
    (OUT/"market_quote_trial.json").write_text(json.dumps(dict(provenance=load("market_data/option_quote_examples.json")["provenance"],rows=rows,pairChecks=pairs,scenarioRows=stresses,bsmMAE=bsm_mae,americanMAE=tree_mae),indent=2),encoding="utf-8")
    plot(rows,summaries,surface,book_risk)
    for r in rows: print(f"{r['underlying']} {r['type']}: quoted mid {r['mid']:.4f}, BSM {r['bsm_at_vendor_iv']:.4f}, American CRR {r['american_tree_at_vendor_iv']:.4f}")
    print(f"BSM MAE={bsm_mae:.6f}; American CRR MAE={tree_mae:.6f} USD per underlying unit")

def plot(rows,summaries,surface,book_risk):
    plt.rcParams.update({"svg.fonttype":"none","axes.spines.top":False,"axes.spines.right":False,"axes.grid":True,"grid.alpha":.18})
    fig,ax=plt.subplots(1,2,figsize=(11.5,4.7),constrained_layout=True)
    x=np.arange(len(rows)); labels=[r["underlying"]+" "+r["type"] for r in rows]; mid=np.array([r["mid"] for r in rows])
    err=np.array([[r["mid"]-r["bid"] for r in rows],[r["ask"]-r["mid"] for r in rows]])
    ax[0].errorbar(x,mid,yerr=err,fmt="o",capsize=5,color="#30343b",label="Observed midpoint and bid-ask")
    ax[0].scatter(x-.10,[r["bsm_at_vendor_iv"] for r in rows],marker="x",s=54,color="#2469a0",label="BSM, vendor IV")
    ax[0].scatter(x+.10,[r["american_tree_at_vendor_iv"] for r in rows],marker="^",s=46,color="#ba651e",label="American CRR, vendor IV")
    ax[0].set_xticks(x,labels); ax[0].set_ylabel("USD per underlying unit"); ax[0].set_title("Quoted vs. model prices"); ax[0].legend(frameon=False,fontsize=8)
    ax[1].bar(x-.17,[r["bsm_error"] for r in rows],width=.33,color="#2469a0",label="BSM")
    ax[1].bar(x+.17,[r["american_error"] for r in rows],width=.33,color="#ba651e",label="American CRR")
    ax[1].axhline(0,color="black",lw=.8); ax[1].set_xticks(x,labels); ax[1].set_ylabel("Model minus midpoint (USD)"); ax[1].set_title("Pricing discrepancies"); ax[1].legend(frameon=False)
    fig.suptitle("Published historical option quote examples | SPY 2019, AAPL 2025",fontweight="bold",fontsize=14)
    for ext in ["png","svg"]: fig.savefig(OUT/f"market_quote_chart.{ext}",dpi=190,bbox_inches="tight")
    plt.close(fig)
    fig,ax=plt.subplots(1,2,figsize=(12,5.4),constrained_layout=True)
    xx=np.arange(len(summaries))
    ax[0].bar(xx-.17,[r["exactPnL"] for r in summaries],width=.34,label="Exact repricing",color="#2469a0")
    ax[0].bar(xx+.17,[r["approxPnL"] for r in summaries],width=.34,label="Greek approximation",color="#ba651e")
    ax[0].set_xticks(xx,[r["scenario"] for r in summaries],rotation=45,ha="right",fontsize=8); ax[0].set_ylabel("Portfolio P&L (USD)"); ax[0].legend(frameon=False,fontsize=9); ax[0].set_title("Portfolio stress scenarios")
    spots=sorted({r["spot"] for r in surface}); vols=sorted({r["volatility"] for r in surface})
    vals=np.array([[next(r["price"] for r in surface if r["spot"]==s and r["volatility"]==v) for s in spots] for v in vols])
    image=ax[1].contourf(spots,np.array(vols)*100,vals,levels=15,cmap="viridis")
    fig.colorbar(image,ax=ax[1],label="Call value (USD)")
    ax[1].set(xlabel="Underlying spot (USD)",ylabel="Volatility (%)",title="First option: spot/volatility sensitivity")
    fig.suptitle("Options risk dashboard | illustrative signed portfolio",fontweight="bold",fontsize=14)
    for ext in ["png","svg"]: fig.savefig(OUT/f"portfolio_dashboard.{ext}",dpi=190,bbox_inches="tight")
    plt.close(fig)

if __name__=="__main__": run()

