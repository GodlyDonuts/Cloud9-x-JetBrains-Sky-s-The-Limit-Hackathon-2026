"""Independent invariants for the draft and adversarial decision contracts."""
from collections import Counter
from copy import deepcopy
from itertools import combinations
from random import Random
import json
import unittest

from metis.audit import audit
from metis.catalog import CHAMPIONS, LANES, ROLES, TAGS
from metis.draft import (ARCHIVE, PICKS, SEATS, assignments, cases, completions,
                         history, picks, snapshot, validate)
from metis.lab import DEFAULT, context, decision, opening, reveal, short_result, stress
from metis.search import (_plans, certificate, envelope, mixed_value, solve, thresholds)


class DraftTests(unittest.TestCase):
    def test_order_and_roster(self):
        self.assertEqual([i for i in PICKS if SEATS[i] == 'F'], [6, 9, 10, 17, 18])
        self.assertEqual([i for i in PICKS if SEATS[i] == 'S'], [7, 8, 11, 16, 19])
        self.assertEqual(len(set(CHAMPIONS)), len(CHAMPIONS))
        self.assertTrue(all(LANES[c] for c in CHAMPIONS))
        self.assertTrue(all(set(g['actions']).issubset(CHAMPIONS) for g in ARCHIVE))

    def test_full_archive_and_locks(self):
        self.assertEqual(len(ARCHIVE), 210)
        series = {}
        for g in ARCHIVE:
            games = series.setdefault(g['series'], [])
            games.append(g['actions'])
            self.assertEqual(len(games), g['game'])
            self.assertEqual(len(validate(games)), 10*(len(games)-1))
        self.assertEqual(len(cases()), 37)
        self.assertEqual(ARCHIVE[DEFAULT]['side'], 'red')
        self.assertEqual(ARCHIVE[DEFAULT]['first'], 'Cloud9')

    def test_bans_reset_both_teams_picks_stay_locked(self):
        g = CHAMPIONS[:20]
        self.assertEqual(len(validate([g, g[:6]])), 10)
        for i in (6, 7, 17, 19):
            with self.assertRaises(ValueError):
                validate([g, [g[i]]])
        for games in ([], [g[:5], []], [[*g, CHAMPIONS[20]]], [['Ahri', 'Ahri']],
                      [['unknown']], [g]*6):
            with self.assertRaises(ValueError):
                validate(games)

    def test_flexible_roles_survive_until_commit(self):
        pools = dict(Top=['A','B'], Jungle=['J'], Mid=['A','B','M'], Bot=['D'], Support=['S'])
        partial = ['A','D','S']
        possible = completions(partial, pools, set())
        self.assertEqual(len(possible[('B','J')]), 2)
        self.assertEqual(len(possible[('J','M')]), 1)
        self.assertEqual(len(list(assignments(['A','A','A'], pools))), 0)
        self.assertNotIn(('B','J'), completions(partial, pools, {'B'}))

    def test_split_series_and_filter(self):
        archive = [dict(at=d, series=s, patch=p) for d,s,p in (
            ('2026-01-01','x','a'), ('2026-01-02','x','a'),
            ('2026-01-01','y','b'), ('2026-01-01','z','a'))]
        self.assertEqual(history('2026-01-02', 'a', archive), [archive[-1]])
        self.assertEqual(history('2026-01-02', None, archive), archive[2:])

    def test_future_isolation(self):
        before = decision({})
        future = ARCHIVE[DEFAULT]['actions']
        original = future[:]
        try:
            future[16:] = list(reversed(original[16:]))
            self.assertEqual(before, decision({}))
            self.assertEqual(reveal({})['actions'], future[16:])
        finally:
            future[:] = original
        self.assertNotIn(ARCHIVE[DEFAULT]['series'], {g['series'] for g in before['scouts']['F']['games']})
        self.assertEqual(len(before['games'][-1]), 16)
        self.assertNotIn('winner', json.dumps(before))

    def test_coaching_inputs(self):
        for config in (dict(before="2026-06-14"), dict(id=-1), dict(minimum=0), dict(side="north"),
                       dict(opponent="Cloud9"), dict(traits={"Azir":["unknown"]}),
                       dict(edits={"F":{"Bot":{"Nami":"yes"}}})):
            with self.assertRaises(ValueError):
                context(config)
        with self.assertRaises(ValueError):
            reveal(dict(opponent="LYON"))
        s = context(dict(edits={"F":{"Top":{"Teemo":True,"Malphite":False}}}))
        self.assertIn("Teemo",s["pools"]["F"]["Top"])
        self.assertNotIn("Malphite",s["pools"]["F"]["Top"])

    def test_no_support_not_fake_zero(self):
        s = decision(dict(before="2026-01-01"))
        self.assertIn('reason', s['result'])
        self.assertNotIn('floor', s['result'])
        self.assertEqual(s['scouts']['F']['games'], [])
        self.assertNotIn('result', decision({'games':[[]]}))


class SolverTests(unittest.TestCase):
    def test_threshold_envelopes_match_scalar(self):
        rng = Random(85)
        for n in (1, 2, 10, 64, 120):
            for _ in range(100):
                x, y = ([rng.randrange(6) for _ in range(n)] for _ in range(2))
                row = list(map(max,x,y))
                self.assertEqual(envelope(thresholds(x), thresholds(y), (1<<n)-1),
                                 (min(row),sum(row)))

    def test_mix(self):
        self.assertEqual(mixed_value([(1,5),(5,1)]), {'river':.5,'value':3.})
        self.assertEqual(mixed_value([(1,5),(5,1),(1,1)])['value'],1)
        self.assertEqual(mixed_value([(0,4),(5,1)])['value'],2.5)

    def test_cover_solver_matches_brute_force(self):
        rng = Random(22)
        for _ in range(100):
            responses = [dict(name=str(j),floor=3) for j in range(7)]
            options = [dict(pair=(i,100-i),support=i,values={str(j):rng.randrange(6) for j in range(7)})
                       for i in range(8)]
            cert = certificate(options,responses)
            missing = [r['name'] for r in responses if all(o['values'][r['name']]<3 for o in options)]
            self.assertEqual([g['name'] for g in cert['gaps']],missing)
            if not missing:
                size = next(k for k in range(1,9) if any(
                    all(max(o['values'][r['name']] for o in sub)>=3 for r in responses)
                    for sub in combinations(options,k)))
                self.assertEqual(len(cert['replacements']), size)

    def test_same_player_cannot_be_in_two_places(self):
        m = dict(Top="K'Sante", Jungle="Vi", Mid="Twisted Fate", Bot="Ezreal", Support="Lulu")
        ends = {("K'Sante","Vi"):[m]}
        def side(rejoin=False, sequential=False):
            return next(x for x in _plans(["Twisted Fate","Ezreal","Lulu"],ends,Counter(),TAGS,
                                          rejoin,sequential) if x["mode"]=="side")
        self.assertEqual(side()['features']['reset'],1)
        self.assertEqual(side(True)['features']['reset'],2)
        self.assertEqual(side()['mover'],'Twisted Fate')
        self.assertIsNone(side()['holder'])
        self.assertEqual(side(sequential=True)['holder'],'Twisted Fate')

    def test_default_and_counterexample(self):
        s=opening()
        r=s['result']
        self.assertEqual(len(s['locked']),20)
        self.assertEqual([r['bestFixed']['value'],r['same']['value'],r['floor']],[2,3,3])
        self.assertEqual(r['switches'],[4,3])
        self.assertEqual(r['certificate'][0]['gaps'][0], dict(name='Xin Zhao',target=4,best=3))
        self.assertEqual(r['plans'][1]['mover'],'Pantheon')
        self.assertEqual(r['plans'][1]['holder'],'Twisted Fate')
        self.assertEqual([x['eligible'] for x in r['unseen']],[10,5])
        self.assertEqual([x['faced'] for x in r['unseen']],[0,0])
        attack=r['attack']
        self.assertEqual(len(attack['changes']),1)
        self.assertEqual(attack['fourth'],'Wukong')
        self.assertFalse(any(all(d['denied'] for d in x['details']) for x in r['responses']))
        repair=decision(dict(games=[*s['games'][:-1],attack['witness'][:16]]))
        self.assertIn('plans', repair['result'])
        self.assertFalse(repair['historical'])

    def test_timing_crosscheck(self):
        self.assertEqual(short_result(dict(sequential=True))['same'],4)
        self.assertEqual(short_result(dict(sequential=True))['delayed'],3)
        self.assertEqual(short_result(dict(id=151,playerMinimum=0))['delayed'],3)
        self.assertEqual(short_result(dict(id=151,playerMinimum=0,rejoin=True))['delayed'],4)
        r=decision(dict(id=151,playerMinimum=0))['result']
        hinge=next(d for d in r['dependencies'] if d['champion']=='Ryze' and d['role']=='Top')
        self.assertEqual(hinge['counts'],{'excluded':8,'possible':1})
        self.assertIn('Galio',hinge['replies'])
        self.assertEqual(len(hinge['replies']),7)
        s=short_result(dict(id=151,playerMinimum=0,edits={'S':{'Top':{'Ryze':False}}}))
        self.assertEqual(s['replies'],19)
        self.assertEqual(s['fixed']['value'],5)

    def test_invariants_over_every_historical_case(self):
        for case in cases():
            state=decision({'id':case['id']})
            r=state['result']
            if 'reason' in r:
                continue
            with self.subTest(case=case['id']):
                self.assertLessEqual(r['fixed'],r['mixed']['value'])
                self.assertLessEqual(r['mixed']['value'],r['floor'])
                self.assertLessEqual(r['same']['value'],max(r['tactics'].values()))
                self.assertEqual(r['floor'],min(x['floor'] for x in r['responses']))
                self.assertEqual(len(r['responses']), r['search']['replies'])
                games=state['games']
                if r['attack']:
                    witness=r['attack']['witness']
                    validate(games[:-1]+[witness])
                    for p in r['plans']:
                        self.assertTrue(set(witness[:17]).intersection(p['pair']))
                    for seat in 'FS':
                        self.assertTrue(list(assignments(picks(witness,seat),state['pools'][seat])))
                for row in r['responses']:
                    self.assertLessEqual(row['count'], row['available'])
                    for d,p in zip(row['details'],r['plans']):
                        self.assertEqual(d['denied'],row['name'] in p['pair'])
                        if d['denied']:
                            continue
                        self.assertEqual(d['score'],min(z['score'] for z in d['alternatives']))
                        self.assertEqual(d['score'],sum(d['tests']))
                        for z in d['alternatives']:
                            actions=[*games[-1],row['name'],*p['pair'],z['last']]
                            self.assertEqual(len(set(actions)),20)
                            self.assertTrue(set(actions).isdisjoint(state['locked']))
                            self.assertEqual(set(z['enemy'].values()),set(picks(actions,'S')))
                            self.assertEqual(set(p['mapping'].values()),set(picks(actions,'F')))
                            self.assertEqual(set(z['enemy']),set(ROLES))

    def test_audit_reports_negative_results(self):
        r=audit()
        self.assertEqual((r['cases'],r['supported'],r['irreducible']),(37,10,1))
        self.assertEqual(r['gains']['same'],0)
        self.assertEqual(r['coverage'],10)
        legacy = audit(player_minimum=0)
        self.assertEqual((legacy['supported'],legacy['irreducible'],legacy['coverage']),(23,3,20))
        self.assertEqual(legacy['gains']['same'],1)

    def test_assumption_sweep_does_not_mutate_catalog(self):
        before=deepcopy(TAGS)
        self.assertTrue(stress({}))
        self.assertEqual(before,TAGS)
        state=opening()
        with self.assertRaises(ValueError):
            solve([snapshot(DEFAULT)[-1][:-1]],state['pools'],state['scouts'])
