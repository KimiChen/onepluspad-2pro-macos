"""Offline model for the OPD2413 report. Only uses synthetic tables and the repository's simulated devices."""
from collections import Counter
from dataclasses import replace
from itertools import product
import json
from pathlib import Path
import re
import sys
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src/tests/installer"))
import test_install as fixtures
import layout
from main import CFG

def check(condition, message):
    if not condition:
        raise AssertionError(message)

def reject(action):
    try:
        action()
    except ValueError as exc:
        return str(exc)
    raise AssertionError("unexpected acceptance")

def changed(table, index, **fields):
    p = table.parts[index - 1]
    entries = list(table.parts)
    entries[index - 1] = replace(p, **fields)
    return replace(table, parts=entries)

def make_table(base, vector):
    for n,kind in enumerate(vector, 6):
        base=changed(base,n,kind=kind)
    return base

def fixture_test():
    data=json.loads((ROOT/'slot-a-layout-check.json').read_text())
    base=fixtures.distinct(fixtures.stock_table())
    check((base.sectors,base.last,len(base.parts),base.part('userdata').size) ==
          (data['sectors'],data['last'],data['count'],data['userdata_bytes']), 'stock geometry')
    check(data['model']=='OnePlus Pad 2 Pro', 'unexpected model')
    standard=tuple(p.kind for p in base.parts[5:9])
    mirror=tuple(standard[i] for i in (1,0,3,2))
    check(len(set(standard))==3 and standard[1]==standard[3], 'unexpected type assignment')
    check([row['partition'] for row in data['differences']]==[6,7,8,9], 'not the observed pair set')
    for i,d in enumerate(data['differences']):
        check(d['actual_name']==base.parts[i+5].name, 'unexpected name')
        check(d['expected_and_observed']=={'type':[standard[i],mirror[i]]}, 'unexpected difference')
    reference=CFG['protected']
    check(len(reference)==14 and CFG is layout.CFG, 'unexpected board model')
    observed=make_table(base,mirror)
    observed=layout.parse(fixtures.captured(observed))
    check(observed==make_table(base,mirror), 'fixture round-trip')
    refusal=reject(lambda:layout.validate(observed))
    check('REJECTED: '+refusal==data['result'], 'did not reproduce the captured refusal')
    check(layout.validate(base)=='stock','upstream control')
    check(reject(lambda:layout.plan(observed,'macos',0))==refusal, 'write path gate')
    # Two separate fixed board hypotheses, never a per-partition allow-list.
    # Only the test process's in-memory model is scoped by patch.dict.
    candidate=[dict(item,type=mirror[i-5]) if 5<=i<=8 else dict(item) for i,item in enumerate(reference)]
    counts=Counter()
    reviewed=[]
    for vector in product(sorted(set(standard)),repeat=4):
        table=make_table(base,vector)
        recognized=[]
        for label,profile in [('v0.8.1',reference),('observed-model',candidate)]:
            with patch.dict(CFG,protected=profile):
                try: layout.validate(table)
                except ValueError: continue
                recognized.append(label)
        expected=['v0.8.1'] if vector==standard else ['observed-model'] if vector==mirror else []
        check(recognized==expected,'type vector classification mismatch')
        counts[(recognized or ['rejected'])[0]]+=1
        if recognized:reviewed.append([recognized[0],[k[:8] for k in vector]])
    negative=0
    cases=[]
    for profile,fixture in ((reference,base),(candidate,observed)):
        with patch.dict(CFG,protected=profile):
            check(layout.validate(fixture)=='stock','model not recognized')
            for p in fixture.parts[:14]:
                for field,value in [('first',p.first+1),('last',p.last-1),('name',p.name+'_other'),
                                    ('kind',fixtures.GUID),('number',p.number+1)]:
                    reject(lambda:layout.validate(changed(fixture,p.number,**{field:value})))
                    negative+=1
            for wrong in (replace(fixture,sectors=fixture.sectors-1),
                          replace(fixture,parts=fixture.parts[:14]),
                          changed(fixture,15,first=fixture.parts[14].first+1),
                          changed(fixture,15,kind=fixtures.GUID),
                          changed(fixture,15,last=fixture.last-1),
                          changed(fixture,15,name=fixture.parts[0].name)):
                reject(lambda:layout.validate(wrong))
                negative+=1
            reject(lambda:layout.plan(fixture,'macos',0,android_gib=15))
            reject(lambda:layout.plan(fixture,'macos',500*layout.GIB))
            negative+=2
            # Exercise the stock planner with synthetic identities. No subprocess or device calls.
            target=layout.plan(fixture,'macos',453578*layout.MIB,android_gib=16)
            check(layout.validate(target)=='macos','unexpected projected layout')
            check(target.parts[:14]==fixture.parts[:14],'protected prefix changed')
            check(target.part('userdata')==replace(fixture.part('userdata'),last=target.part('userdata').last),
                  'userdata fields changed beyond its end')
            check(target.part('userdata').size==16*layout.GIB,'unexpected placeholder')
            check(target.part('macos').last==fixture.last,'wrong end')
            args=layout.commands(fixture,target)  # Examine list in memory; never run it.
            targets=set()
            for arg in args:
                if arg.startswith('--') and not arg.startswith('--set-alignment='):
                    match=re.fullmatch(r'--(?:delete|new|typecode|change-name|partition-guid|attributes)=(\d+)(?::.*)?',arg)
                    check(match is not None,'unknown operation')
                    targets.add(int(match[1]))
            check(targets=={15,16,17,18},'mutates a protected or unknown entry')
            check(layout.commands(target,target) is None,'unexpected repeated change')
            cases.append(dict(protected_unchanged=True, affected=sorted(targets),
                              tail_bytes={p.name:p.size for p in target.parts[14:]}))
    check(cases[0]==cases[1],'layout plans differ')
    check(CFG['protected'] is reference and reject(lambda:layout.validate(observed))==refusal,
          'upstream check did not return to original state')
    return {'synthetic_fixture':True,'live_install_supported':False,'upstream_refusal':refusal,
            'type_vectors':sum(counts.values()),'results':dict(counts),'matches':reviewed,
            'negative_checks':negative,'simulated_plan':cases[1]},candidate

class ContinuityChecks(fixtures.Acceptance):
    def test_connection(self):
        for key,bad,reason in [('current-slot','b','Only active slot A'),
                               ('unlocked','no','Unlock the tablet'),
                               ('is-userspace','yes','Use bootloader fastboot')]:
            app=self.app(table=fixtures.stock_table())
            original=app.fb.variable
            with patch.object(app.fb,'variable',side_effect=lambda name: bad if name==key else original(name)):
                with self.assertRaisesRegex(ValueError,reason):
                    self.run_app(app)
            self.assertFalse(self.writes(app))
            self.assertFalse(any('boot' in cmd for cmd in app.fb.commands))

    def test_saved_identity(self):
        initial=fixtures.stock_table()
        app=self.app(apply=True,layout='macos',table=initial)
        self.run_app(app)
        target=app.channel.table
        self.assertEqual(target.parts[:14], initial.parts[:14])
        vector=tuple(p.kind for p in initial.parts[5:9])
        other=tuple(vector[i] for i in (1,0,3,2))
        other_profile=[dict(p,type=other[i-5]) if 5<=i<=8 else dict(p)
                       for i,p in enumerate(CFG['protected'])]
        # To isolate the equality guards, let each synthetic table pass its own
        # profile at connection. Restore then validates the saved table under
        # its original profile. Never change an equality check or the tables.
        for changed_table,connection_profile in [
                (changed(target,6,guid='01010101-0000-4000-8000-000000000006'),CFG['protected']),
                (changed(target,9,flags='0000000000000001'),CFG['protected']),
                (make_table(target,other),other_profile)]:
            for action,reason in [('resume','Live GPT differs'),
                                  ('restore-android','Protected partitions differ from backup')]:
                probe=self.app(action=action,apply=True,table=changed_table,bundle=app.bundle)
                probe.args.backup=app.work/'backup'
                if action=='resume':
                    probe.args.work=probe.work=app.work
                with fixtures.contextlib.redirect_stdout(self.log):
                    with patch.dict(CFG,protected=connection_profile):
                        probe.connect()
                    with self.assertRaisesRegex(ValueError,reason):
                        getattr(probe,action.replace('-','_'))()
                self.assertFalse(self.writes(probe))

def run():
    result,model=fixture_test()
    # Run the same upstream acceptance tests on both models with simulated devices.
    names=['test_recorded_geometry_all_four_layouts','test_reject_unknown_and_wrong_guids',
           'test_default_install_and_update_read_only','test_backup_failure_stops_all_writes',
           'test_resume_rejects_changed_table_and_bundle','test_restore_and_readonly_restore',
           'test_all_four_layouts_install_single_boot_a_write_and_hook_modes',
           'test_trial_boot_failure_and_readback_mismatch_protect_boot_a']
    result['simulated_acceptance_passed']={}
    for label,profile in [('v0.8.1',CFG['protected']),('observed-model',model)]:
        print(label, file=sys.stderr)
        with patch.dict(CFG,protected=profile):
            suite=unittest.TestSuite(fixtures.Acceptance(n) for n in names)
            suite.addTests(ContinuityChecks(n) for n in ['test_connection','test_saved_identity'])
            tests=unittest.TextTestRunner(verbosity=2).run(suite)
        check(tests.wasSuccessful() and not tests.skipped and tests.testsRun==len(names)+2,'acceptance tests failed')
        result['simulated_acceptance_passed'][label]=dict(upstream=len(names),extra=2,connection_refusals=3,identity_refusals=6)
    check(fixture_test()[0]['upstream_refusal']==result['upstream_refusal'],'upstream drift')
    print(json.dumps(result,indent=2))

if __name__=='__main__':
    run()
