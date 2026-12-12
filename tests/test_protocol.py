"""Regression checks for actual materials and the paired temporal 2AFC."""
import json
from pathlib import Path
import subprocess
import sys
from types import SimpleNamespace

import numpy as np
import pytest
import yaml

from src.utils import make_schedule, score, summarize

ROOT = Path(__file__).resolve().parents[1]


def read(profile):
    return yaml.safe_load((ROOT / 'config' / profile).read_text(encoding='utf8'))


def test_archived_geometry_schedule_and_trial_branches():
    subprocess.run([sys.executable, 'validation/check_semantics.py'], cwd=ROOT, check=True)


def test_turns_and_material_mapping():
    pairs = json.loads((ROOT / 'assets/manifest.json').read_text())['pairs']
    reference = read('config.yaml')
    assert len({pair['item_id'] for pair in pairs}) == 100
    for p in pairs:
        segments = np.diff(p['backbone_vertices'], axis=0)
        angles = np.arctan2(segments[:, 1], segments[:, 0])
        turns = np.abs(np.rad2deg(np.diff(np.unwrap(angles))))
        assert len(turns) == 11 and np.all(np.abs(turns-p['bend_deg']) <= 10)
        for kind in ('signal', 'null'):
            name = p['item_id'] + '_' + kind
            stim = reference['stimuli'][name]
            assert stim['image'] == p[kind+'_file'] == f'assets/arrays/{name}.png'
            assert stim['size'] == [512, 512] and stim['units'] == 'pix' and stim['pos'] == [0, 0]


@pytest.mark.parametrize('profile', ['config_qa.yaml', 'config_scripted_sim.yaml', 'config_sampler_sim.yaml'])
def test_profiles_are_isolated(profile, monkeypatch):
    import main
    cfg = read(profile)
    base = read('config.yaml')
    assert cfg['timing'] == base['timing'] and cfg['triggers'] == base['triggers']
    assert cfg['stimuli']['instruction']['text'] == read('config_qa.yaml')['stimuli']['instruction']['text']
    for key, value in base['stimuli'].items():
        if value['type'] == 'image':
            assert cfg['stimuli'][key] == value
    assert len(make_schedule(SimpleNamespace(**cfg['task'], subject_id=134))) == 10
    monkeypatch.setattr(main, 'SubInfo', lambda *_: pytest.fail('Unexpected participant registration'))
    with pytest.raises(ValueError, match='research configuration'):
        main.run(SimpleNamespace(config_path=ROOT / 'config' / profile, mode='human'))


def test_bad_identity_or_unbalanced_design_fails_closed():
    cfg = read('config.yaml')['task']
    for bad in [dict(subject_id='101.0'), dict(subject_id=134.5), dict(first_key='j'),
                dict(conditions=['bend_15'] * 5), dict(diagnostic=True),
                dict(trial_per_block=0), dict(condition_weights=[1]*5)]:
        with pytest.raises(ValueError):
            make_schedule(SimpleNamespace(**(cfg | {'subject_id': 134} | bad)))


def test_omissions_remain_in_total_only():
    row = score(None, None, 1)
    assert row['chosen_interval'] is None and row['response_rt_s'] is None
    only_missing = summarize([dict(bend_deg=15, **row)])['conditions'][0]
    assert only_missing['accuracy_all'] == 0
    assert only_missing['accuracy_valid'] is None
