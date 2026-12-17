"""The alternative to a static lane model must survive stronger scrutiny."""
from copy import deepcopy
import csv
import gzip
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from metis.catalog import ROLES
from metis.draft import ARCHIVE, history, picks, scout, validate
from metis.lab import DEFAULT, context, decision, opening
from metis.players import PLAYERS, enrich
from tools.players import extract


class PlayersTests(unittest.TestCase):
    def test_one_to_one_join_and_nominal_roles(self):
        self.assertEqual(len(PLAYERS),len(ARCHIVE))
        self.assertEqual(len(PLAYERS),len({p["ref"] for p in PLAYERS.values()}))
        for g in ARCHIVE:
            row=PLAYERS[f"{g['series']}/{g['game']}"]
            for k in ("first","second"):
                team=row[g[k]]
                self.assertEqual(set(team),set(ROLES))
                self.assertEqual({x[1] for x in team.values()},set(picks(g["actions"],k[0].upper())))
                self.assertEqual(len({x[0] for x in team.values()}),5)
                for _,_,cs10,cs15,gold10,gold15 in team.values():
                    self.assertLessEqual(cs10,cs15)
                    self.assertLessEqual(gold10,gold15)

    def test_join_rejects_ambiguous_or_misdated_rows(self):
        game=ARCHIVE[0]
        rows=[]
        for side,k in [('red','first'),('blue','second')]:
            for i,(c,pos) in enumerate(zip(picks(game['actions'],k[0].upper()),('top','jng','mid','bot','sup'))):
                rows.append(dict(game_id='one',league='LCS',year='2026',date=game['at'],
                        team_name=game[k],side=side,champion=c,position=pos,playername=f'p{i}',patch='16.02',
                        csat10=50,csat15=80,goldat10=2000,goldat15=3000))
        with TemporaryDirectory() as d:
            def read(data):
                path=Path(d)/'players.csv.gz'
                with gzip.open(path,'wt') as f:
                    w=csv.DictWriter(f,fieldnames=list(rows[0]))
                    w.writeheader()
                    w.writerows(data)
                return extract(path,[game])
            self.assertEqual(len(read(rows)),1)
            for items in (rows+[dict(x,game_id='two') for x in rows],rows[1:],
                          [dict(x,date='2026-01-24 04:00') for x in rows],
                          [dict(x,side='red') for x in rows]):
                with self.assertRaises(ValueError):
                    read(items)

    def test_player_selection_is_prior_and_role_specific(self):
        state=context({})
        us=state['scouts']['F']
        self.assertEqual(us['lineup']['Top'],'Thanatos')
        self.assertEqual(us['played']['Top']['Twisted Fate'],1)
        self.assertEqual(us['played']['Mid']['Twisted Fate'],2)
        self.assertEqual(us['played']['Jungle']['Malphite'],2)
        self.assertEqual(us['played']['Top']['Malphite'],1)
        self.assertEqual(state['scouts']['S']['played']['Mid']['Ryze'],9)
        self.assertNotIn('Ryze',state['pools']['S']['Top'])
        self.assertIn('Twisted Fate',state['pools']['F']['Top'])
        with self.assertRaises(ValueError):
            context(dict(rosters={'F':{'Top':'Unobserved'}}))
        two=context(dict(playerMinimum=2))
        self.assertNotIn('Twisted Fate',two['pools']['F']['Top'])
        override=context(dict(playerMinimum=2,edits={'F':{'Top':{'Twisted Fate':True}}}))
        self.assertIn('Twisted Fate',override['pools']['F']['Top'])

    def test_future_assignments_are_unavailable(self):
        key=f"{ARCHIVE[DEFAULT]['series']}/3"
        row=PLAYERS.pop(key)
        try:
            state=context({})
        finally:
            PLAYERS[key]=row
        self.assertEqual(state,context({}))
        before=history('2026-06-13')
        self.assertEqual(enrich(scout('Cloud9',before),source={})['lineup']['Top'],None)
        records=[dict(series='old',at='2026-06-12 18:00'),dict(series='new',at='2026-06-12 15:00'),
                 dict(series='new',at='2026-06-12 18:01')]
        self.assertEqual(history('2026-06-13',archive=records),records[:1])

    def test_role_escape_is_necessary_and_sufficient(self):
        state=opening()
        row=next(x for x in state['result']['responses'] if x['name']=='Wukong')
        rescue=row['details'][0]['rescue']
        self.assertEqual(rescue['score'],row['floor'])
        self.assertEqual(rescue['count'],3)
        self.assertEqual(rescue['shifted'],[('Top','Twisted Fate')])
        self.assertEqual(rescue['mapping']['Top'],'Twisted Fate')
        self.assertTrue(all("Annie" in pair for pair in rescue['options']))
        validate(state['games'][:-1]+[state['games'][-1]+[row['name'],*rescue['pair'],rescue['last']]])
        alternate=decision({'edits':{'F':{'Top':{'Twisted Fate':False}}}})['result']
        missed=next(g for g in alternate['certificate'][0]['gaps'] if g['name']=='Wukong')
        self.assertEqual(missed,dict(best=1,target=3,name='Wukong'))

    def test_prevent_type_coercion(self):
        for bad in (dict(minimum=True),dict(id=True),dict(playerMinimum=-1),
                    dict(sequential=1),dict(patchOnly='no'),dict(edits={'E':{}})):
            with self.assertRaises(ValueError):
                context(bad)

    def test_reject_stale_references(self):
        s=scout('Cloud9',history("2026-06-13"))
        records=deepcopy(PLAYERS)
        records[f"{s['games'][0]['series']}/1"]['Cloud9']['Top'][1]='Not in this draft'
        with self.assertRaises(ValueError):
            enrich(s,source=records)
