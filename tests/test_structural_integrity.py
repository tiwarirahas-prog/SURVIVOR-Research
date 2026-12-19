"""Archive tests only. No strategy evaluation or network."""
import json
import subprocess
import sys
import unittest
from datetime import date
from pathlib import Path
from unittest.mock import patch
import structural_report as report

ROOT=Path(__file__).resolve().parents[1]

class StructuralIntegrity(unittest.TestCase):
    def test_elapsed_invested_time_counts_overlapping_assets_once(self):
        opens=dict(a=0,b=1,c=4,d=5,e=6)
        trades=[['a','c',0],['b','d',1]]
        self.assertAlmostEqual(report.time_in_market(trades,opens,2),5/6)
        self.assertEqual(report.time_in_market([],opens,2),0)
        with self.assertRaises(ValueError):
            report.time_in_market([['a','c',0],['b','d',0]],opens,2)

    def test_optimized_verifier_rejects_future_metadata(self):
        code="""import structural_report as r
try: r.cached_qqq({'meta': {'price': 1}}, {})
except ValueError: raise SystemExit(0)
raise SystemExit(1)"""
        subprocess.run([sys.executable,'-B','-O','-c',code],cwd=ROOT,check=True)

    def test_discovery_is_descriptive_only(self):
        self.assertIn('NON-CAUSAL',report.DISCOVERY)
        self.assertIn('2021',report.DISCOVERY)

    def test_optimized_interpreter_rejects_bad_pin(self):
        code="""import structural_report as r
r.FREEZE='0'*64
try:
    r.verify()
except ValueError as e:
    if 'Archive integrity failure' in str(e): raise SystemExit(0)
raise SystemExit(1)"""
        subprocess.run([sys.executable,'-B','-O','-c',code],cwd=ROOT,check=True)

    def test_weighted_weekend_and_terminal_open(self):
        rows=[[None,2,0,0,0,0,x] for x in (1,0,2)]
        self.assertAlmostEqual(report.elapsed(rows,[0,3*86400,4*86400]),.375)
        with self.assertRaises(ValueError):
            report.elapsed(rows,[0,1,1])

    def test_crash_boundary_and_joint_requirement(self):
        def prices(x): return [[0,0,0,100],[0,0,0,x]]
        self.assertTrue(report.joint_crash([prices(95),prices(92)],1))
        self.assertFalse(report.joint_crash([prices(95),prices(95.01)],1))
        with self.assertRaises(ValueError):
            report.joint_crash([prices(10)],0)

    def test_refuse_metadata_extra_fields_and_bad_clock(self):
        grid={date(2020,1,2):(1577975400,1577998800)}
        row=['2020-01-02',1577975400,1577998800,2,3,1,2,0]
        obj=dict(source='https://query1.finance.yahoo.com/v8/finance/chart/QQQ?period1=1577836800&period2=1785542400&interval=1d&events=div%2Csplits%2CcapitalGains',rows=[row])
        report.cached_qqq(obj,grid)
        for bad in (dict(obj,meta={}),dict(obj,rows=[row+[99]]),dict(obj,source='unbounded'),
                    dict(obj,rows=[['2099-12-31']+row[1:]]),dict(obj,rows=[])):
            with self.assertRaises(ValueError):
                report.cached_qqq(bad,grid)

    def test_archive_check_is_offline_and_read_only(self):
        files=[report.lab.OUT,report.lab.CFG,Path('STRUCTURAL_ALPHA_TABLES.md'),
               Path('STRUCTURAL_ALPHA_TRIAL_LEDGER.csv'),Path('reports/structural_v2_integrity.json')]
        before=[report.lab.sha(p) for p in files]
        with patch.object(report.lab.inp,'fetch',side_effect=AssertionError), \
             patch.object(report.lab,'evaluate',side_effect=AssertionError), \
             patch.object(report.lab,'signals',side_effect=AssertionError),patch('builtins.print'):
            report.main(['check'])
        self.assertEqual(before,[report.lab.sha(p) for p in files])
        supplement=json.loads(files[-1].read_bytes())
        self.assertIsNone(supplement['passive_elapsed'])
        self.assertAlmostEqual(supplement['E']['elapsed_proxy'],.16410,places=5)
        self.assertEqual([len(supplement[k]['crash_dates']) for k in 'DE'],[47,4])

    def test_disallow_republishing_or_running(self):
        for arg in ('publish','run','freeze'):
            with self.assertRaises(ValueError):
                report.main([arg])
