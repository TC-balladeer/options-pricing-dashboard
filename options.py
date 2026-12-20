"""European BSM, American/European CRR, implied volatility and book risk."""
from __future__ import annotations
from math import exp, expm1, sqrt, log, erfc, pi, isfinite
import numpy as np

DAY=1/365

def cdf(x): return .5*erfc(-x/sqrt(2))
def pdf(x): return exp(-x*x/2)/sqrt(2*pi)

def contract(x):
    out={k:float(x[k]) for k in ("spot","strike","years","rate","volatility")}
    out["dividend"]=float(x.get("dividend",0)); out["type"]=x["type"]
    if out["type"] not in ("call","put") or not all(isfinite(v) for k,v in out.items() if k!="type") or min(out["spot"],out["strike"])<=0 or min(out["years"],out["volatility"])<0:
        raise ValueError("Invalid option contract")
    return out

def intrinsic(x):
    x=contract(x)
    return max(0,(x["spot"]-x["strike"])*(1 if x["type"]=="call" else -1))

def bounds(x):
    x=contract(x)
    s=x["spot"]*exp(-x["dividend"]*x["years"]); k=x["strike"]*exp(-x["rate"]*x["years"])
    return (max(s-k,0),s) if x["type"]=="call" else (max(k-s,0),k)

def bsm(x):
    x=contract(x)
    S,K,T,r,q,v=(x[k] for k in ("spot","strike","years","rate","dividend","volatility"))
    call=x["type"]=="call"; lower,upper=bounds(x)
    if T==0 or v==0:
        return dict(price=intrinsic(x) if T==0 else lower,delta=None,gamma=None,vega=None,theta=None,rho=None,
                    d1=None,d2=None,lowerBound=lower,upperBound=upper)
    root=sqrt(T); ds=exp(-q*T); dk=exp(-r*T)
    d1=(log(S/K)+(r-q+v*v/2)*T)/(v*root); d2=d1-v*root
    N1,N2,n1=cdf(d1),cdf(d2),pdf(d1)
    price=S*ds*N1-K*dk*N2 if call else K*dk*cdf(-d2)-S*ds*cdf(-d1)
    delta=ds*(N1 if call else N1-1)
    gamma=ds*n1/(S*v*root)
    vega=S*ds*n1*root*.01
    theta=(-S*ds*n1*v/(2*root)+(-r*K*dk*N2+q*S*ds*N1 if call else r*K*dk*cdf(-d2)-q*S*ds*cdf(-d1)))*DAY
    rho=(K*T*dk*N2 if call else -K*T*dk*cdf(-d2))*.01
    return dict(price=min(upper,max(lower,price)),delta=delta,gamma=gamma,vega=vega,theta=theta,rho=rho,d1=d1,d2=d2,lowerBound=lower,upperBound=upper)

def implied_vol(x, price):
    x=contract(x); lo,hi=bounds(x); eps=1e-10*max(1,hi)
    if x["years"]==0 or not isfinite(price) or not lo+eps<price<hi-eps:
        raise ValueError("Price must lie strictly inside discounted European bounds")
    lower,upper=1e-8,1.0
    f=lambda v:bsm(dict(x,volatility=v))["price"]
    while f(upper)<price and upper<8: upper*=2
    if f(upper)<price: raise ValueError("Volatility exceeds numerical ceiling")
    for _ in range(100):
        mid=(lower+upper)/2; modeled=f(mid)
        if abs(modeled-price)<eps: return mid
        if modeled<price: lower=mid
        else: upper=mid
    return (lower+upper)/2

def crr(x,steps=400,exercise="american"):
    x=contract(x)
    if exercise not in ("american","european") or not isinstance(steps,int) or not 10<=steps<=2000:
        raise ValueError("Invalid tree settings")
    S,K,T,r,q,v=(x[k] for k in ("spot","strike","years","rate","dividend","volatility"))
    sign=1 if x["type"]=="call" else -1
    payoff=lambda spots:np.maximum(sign*(spots-K),0)
    if T==0: return intrinsic(x)
    if v==0:
        ts=np.linspace(0,T,steps+1); vals=payoff(S*np.exp((r-q)*ts))*np.exp(-r*ts)
        return float(vals[-1] if exercise=="european" else vals.max())
    dt=T/steps; du=v*sqrt(dt); discount=exp(-r*dt)
    p=expm1((r-q)*dt+du)/expm1(2*du)
    if not isfinite(p) or not 0<=p<=1: raise ValueError("CRR probability outside [0,1]")
    j=np.arange(steps+1,dtype=float); values=payoff(S*np.exp((2*j-steps)*du))
    for i in range(steps-1,-1,-1):
        values=discount*((1-p)*values[:-1]+p*values[1:])
        if exercise=="american":
            values=np.maximum(values,payoff(S*np.exp((2*j[:i+1]-i)*du)))
    if not isfinite(values[0]): raise ValueError("Tree overflow")
    return float(values[0])

def stress(x,s,steps=400):
    x=contract(x); p,vol,bp,days=(float(s.get(k,0)) for k in ("spotPct","volPoints","rateBp","days")); style=s.get("style","european")
    if style not in ("american","european") or not all(map(isfinite,(p,vol,bp,days))) or p<=-1 or days<0: raise ValueError("Invalid stress")
    y=contract(dict(x,spot=x["spot"]*(1+p),volatility=x["volatility"]+vol/100,rate=x["rate"]+bp/10000,years=max(0,x["years"]-days*DAY)))
    a,b=bsm(x),bsm(y)
    start,end=(crr(x,steps,style),crr(y,steps,style)) if style=="american" else (a["price"],b["price"])
    ds=y["spot"]-x["spot"]
    approx=(a["delta"]*ds+.5*a["gamma"]*ds**2+a["vega"]*vol+a["rho"]*bp/100+a["theta"]*min(days,x["years"]*365)) if style=="european" and a["delta"] is not None else None
    return dict(basePrice=start,shockedPrice=end,exactPnL=end-start,approxPnL=approx,residual=None if approx is None else approx-(end-start),
                shockedSpot=y["spot"],shockedVolatility=y["volatility"],shockedRate=y["rate"],shockedYears=y["years"])

def scale(p):
    q,m=float(p["quantity"]),float(p["multiplier"])
    if not isfinite(q) or not isfinite(m) or m<=0: raise ValueError("Invalid position")
    return q*m

def portfolio(positions):
    if not positions: raise ValueError("Empty book")
    first=contract(positions[0]); totals={k:0. for k in ("marketValue","delta","gamma","vega","theta","rho")}; rows=[]
    for p in positions:
        x=contract(p)
        if p["underlying"]!=positions[0]["underlying"] or x["spot"]!=first["spot"]: raise ValueError("Single underlying and spot required")
        n=scale(p); a=bsm(x)
        if a["delta"] is None: raise ValueError("Positive expiry and volatility required")
        row=dict(id=p["id"],underlying=p["underlying"],type=x["type"],quantity=p["quantity"],multiplier=p["multiplier"],optionPrice=a["price"],marketValue=n*a["price"])
        row.update({k:n*a[k] for k in ("delta","gamma","vega","theta","rho")})
        for k in totals: totals[k]+=row[k]
        rows.append(row)
    return dict(underlying=positions[0]["underlying"],spot=first["spot"],positions=rows,totals=totals)

def portfolio_stress(positions,s):
    portfolio(positions)
    rows=[]
    for p in positions:
        a=stress(p,dict(s,style="european")); n=scale(p)
        rows.append(dict(id=p["id"],baseValue=n*a["basePrice"],shockedValue=n*a["shockedPrice"],exactPnL=n*a["exactPnL"],approxPnL=n*a["approxPnL"],residual=n*a["residual"]))
    return dict(rows=rows,totals={k:sum(r[k] for r in rows) for k in ("baseValue","shockedValue","exactPnL","approxPnL","residual")})

