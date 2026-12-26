import json
from pathlib import Path
import subprocess
import sys
import unittest

base = Path(__file__).resolve().parent
sys.path.insert(0, str(base.parent))
import main
from strategy import plan


class Checks(unittest.TestCase):
    def setUp(self):
        self.s = dict(commit="abcdef12"*5, next_n=8, pending=False,
                      asof="2026-12-28T15:00:00Z", equity=10000, start_equity=10000,
                      cash=10000, low_equity=10000, quotes={k:dict(open=99, vwap=99, bid="99.98", ask=100, shares=0)
                                          for k in ("SPY","AAPL","NVDA")})

    def test_cli(self):
        def run():
            return subprocess.check_output([sys.executable,"-B","strategy.py"],input=json.dumps(self.s).encode())
        first = run()
        self.assertEqual(first, run())
        result = json.loads(first)
        self.assertEqual(result["next_n"],11)
        self.assertEqual([o["client_order_id"] for o in result["orders"]], [f"mf1.abcdef12.{n}" for n in range(8,11)])
        self.assertEqual([o["qty"] for o in result["orders"]],["15"]*3)

    def test_calendar(self):
        for day,time in [(25,"16:00"),(26,"16:00"),(24,"18:00"),(30,"21:00"),(31,"15:00"),(23,"14:29")]:
            self.s["asof"]=f"2026-12-{day}T{time}:00Z"
            self.assertEqual(plan(self.s)["reason"],"closed")
        self.s["asof"]="2026-12-24T12:45:00-05:00"
        self.s["quotes"]["SPY"]["shares"]=3
        self.assertEqual(plan(self.s)["orders"][0]["side"],"sell")

    def test_budget(self):
        self.s["cash"]=299
        self.assertEqual([o["qty"] for o in plan(self.s)["orders"]],["2"])
        self.s["pending"]=True
        self.assertFalse(plan(self.s)["orders"])

    def test_loss(self):
        self.s["equity"]=9900
        self.s["low_equity"]=9900
        self.s["quotes"]["NVDA"]["shares"]=7
        orders=plan(self.s)["orders"]
        self.assertEqual([(o["side"],o["qty"]) for o in orders],[("sell","7")])

    def test_recovery(self):
        self.s["low_equity"]=9850
        self.assertFalse(plan(self.s)["orders"])
        self.s["pending"]=True
        self.assertIn("cancel",plan(self.s)["reason"])

    def test_atomic(self):
        directory=base/"atomic-test"
        directory.mkdir()
        dest=directory/"bytes.bin"
        try:
            for data in [bytes(range(256))*64,b"abc\r\n",b"abc\r\n"]:
                main.write_atomic(dest,data)
                self.assertEqual(dest.read_bytes(),data)
                self.assertEqual(list(dest.parent.iterdir()),[dest])
        finally:
            dest.unlink(missing_ok=True)
            directory.rmdir()

    def test_strict_json(self):
        for raw, message in [(b'{"x":{"a":1,"a":2}}',"duplicate"),(b'[NaN]',"constant")]:
            with self.assertRaisesRegex(ValueError,message):
                main.validate(raw)

    def test_vwap(self):
        self.s["quotes"]["SPY"].update(shares=4,vwap=101)
        self.s["quotes"]["NVDA"].update(bid=99)
        orders=plan(self.s)["orders"]
        self.assertEqual([(o["symbol"],o["side"]) for o in orders],[("SPY","sell"),("AAPL","buy")])

    def test_bad(self):
        for bad in ["NaN",-1,101,True]:
            self.s["quotes"]["SPY"]["bid"]=bad
            with self.assertRaises(ValueError):
                plan(self.s)

    def test_missing(self):
        with self.assertRaisesRegex(ValueError,"Missing"):
            main.package(base,base/"out")
        self.assertFalse((base/"out").exists())

    def test_invalid(self):
        for raw in [b"",b"[]",b"{}",b"\xff",b" "*16385]:
            with self.assertRaises(ValueError):
                main.validate(raw)

unittest.main()
