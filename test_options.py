"""Analytic, numerical, portfolio and dated quote calibration tests."""
import unittest
from math import exp,isfinite
import options as O
from run import load,quote_cases

REF=dict(type="call",spot=100,strike=100,years=1,rate=.05,dividend=0,volatility=.2)
BOOK=load("sample_positions.json")

class OptionTests(unittest.TestCase):
    def test_bsm(self):
        self.assertAlmostEqual(O.bsm(REF)["price"],10.45058,delta=2e-5)
        self.assertAlmostEqual(O.bsm(dict(REF,type="put"))["price"],5.57353,delta=2e-5)
    def test_normal(self): self.assertAlmostEqual(O.cdf(0),.5); self.assertAlmostEqual(O.cdf(2)+O.cdf(-2),1)
    def test_parity(self):
        x=dict(REF,dividend=.02)
        self.assertAlmostEqual(O.bsm(x)["price"]-O.bsm(dict(x,type="put"))["price"],100*exp(-.02)-100*exp(-.05))
    def test_bounds(self):
        for x in BOOK:
            a=O.bsm(x); self.assertLessEqual(a["lowerBound"],a["price"]); self.assertLessEqual(a["price"],a["upperBound"])
    def test_expiry(self):
        a=O.bsm(dict(REF,spot=110,years=0)); self.assertEqual(a["price"],10); self.assertIsNone(a["delta"])
    def test_zero_vol(self): self.assertAlmostEqual(O.bsm(dict(REF,volatility=0))["price"],100-100*exp(-.05))
    def test_delta(self):
        h=.01
        self.assertAlmostEqual(O.bsm(REF)["delta"],(O.bsm(dict(REF,spot=100+h))["price"]-O.bsm(dict(REF,spot=100-h))["price"])/(2*h),delta=.00003)
    def test_gamma(self):
        h=.1; v=O.bsm(REF)
        self.assertAlmostEqual(v["gamma"],(O.bsm(dict(REF,spot=100+h))["price"]+O.bsm(dict(REF,spot=100-h))["price"]-2*v["price"])/h**2,delta=.0001)
    def test_vega(self):
        h=.0001
        self.assertAlmostEqual(O.bsm(REF)["vega"],(O.bsm(dict(REF,volatility=.2+h))["price"]-O.bsm(dict(REF,volatility=.2-h))["price"])/(2*h)*.01,delta=.00001)
    def test_theta(self):
        h=1e-5
        self.assertAlmostEqual(O.bsm(REF)["theta"],(O.bsm(dict(REF,years=1-h))["price"]-O.bsm(dict(REF,years=1+h))["price"])/(2*h*365),delta=.00001)
    def test_rho(self):
        h=.0001; x=dict(REF,type="put")
        self.assertAlmostEqual(O.bsm(x)["rho"],(O.bsm(dict(x,rate=.05+h))["price"]-O.bsm(dict(x,rate=.05-h))["price"])/(2*h)*.01,delta=.00003)
    def test_iv(self):
        for p in BOOK: self.assertAlmostEqual(O.implied_vol(p,O.bsm(p)["price"]),p["volatility"],delta=1e-8)
    def test_invalid_iv(self):
        for p in [-1,100]:
            with self.assertRaises(ValueError): O.implied_vol(REF,p)
        with self.assertRaises(ValueError): O.implied_vol(dict(REF,years=0),1)
    def test_tree(self): self.assertAlmostEqual(O.crr(REF,1500,"european"),O.bsm(REF)["price"],delta=.004)
    def test_american_put(self):
        p=dict(REF,type="put",spot=80); a=O.crr(p,600,"american")
        self.assertGreaterEqual(a,O.crr(p,600,"european")); self.assertGreaterEqual(a,20)
    def test_american_call(self): self.assertAlmostEqual(O.crr(REF,600,"american"),O.crr(REF,600,"european"),places=8)
    def test_american_zero_vol(self): self.assertGreaterEqual(O.crr(dict(REF,type="put",spot=70,volatility=0),200),30)
    def test_small_stress(self):
        a=O.stress(REF,dict(spotPct=.001,volPoints=.01,rateBp=1))
        self.assertAlmostEqual(a["approxPnL"],a["exactPnL"],delta=.00005)
    def test_expiry_stress(self): self.assertAlmostEqual(O.stress(REF,dict(spotPct=.1,days=365))["shockedPrice"],10)
    def test_portfolio(self):
        a=O.portfolio(BOOK)
        self.assertAlmostEqual(a["totals"]["delta"],sum(p["delta"] for p in a["positions"]))
        p=BOOK[1]; self.assertAlmostEqual(a["positions"][1]["marketValue"],p["quantity"]*p["multiplier"]*O.bsm(p)["price"])
        self.assertLess(a["positions"][1]["gamma"],0)
    def test_portfolio_stress(self):
        a=O.portfolio_stress(BOOK,dict(spotPct=-.05,volPoints=5))["totals"]
        self.assertAlmostEqual(a["exactPnL"],a["shockedValue"]-a["baseValue"])
        self.assertAlmostEqual(a["residual"],a["approxPnL"]-a["exactPnL"])
    def test_invalid(self):
        with self.assertRaises(ValueError): O.bsm(dict(REF,spot=0))
        with self.assertRaises(ValueError): O.stress(REF,dict(volPoints=-25))
        with self.assertRaises(ValueError): O.crr(REF,2)
        with self.assertRaises(ValueError): O.portfolio([BOOK[0],dict(BOOK[1],underlying="OTHER")])

def quote_check(common,q):
    def check(self):
        x=dict(common,type=q["type"],volatility=q["reportedIV"]); mid=(q["bid"]+q["ask"])/2
        lo,hi=O.bounds(x); self.assertTrue(lo<mid<hi)
        iv=O.implied_vol(x,mid)
        self.assertAlmostEqual(O.bsm(dict(x,volatility=iv))["price"],mid,delta=.000001)
        self.assertTrue(isfinite(O.crr(x,1000,"american")))
    return check

for c,common in quote_cases():
    for q in c["options"]: setattr(OptionTests,"test_quote_"+q["id"],quote_check(common,q))

if __name__=="__main__": unittest.main(verbosity=2)

