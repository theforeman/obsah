"""Exercise list metadata through the CLI, Ansible arguments, and persistence."""

import json

import pytest
import yaml

import obsah


@pytest.fixture
def list_config(tmp_path, monkeypatch):
    playbooks = tmp_path / 'playbooks'
    playbook = playbooks / 'export'
    playbook.mkdir(parents=True)
    (playbook / 'export.yaml').write_text('- hosts: [localhost]\n', encoding='utf-8')
    (playbook / 'metadata.obsah.yaml').write_text(yaml.safe_dump({
        'help': 'Export data',
        'variables': {
            'formats': {
                'help': 'Output formats',
                'type': 'CommaSeparatedList',
                'choices': ['json', 'yaml', 'text'],
            },
            'label': {'help': 'Label', 'choices': ['short', 'long']},
        },
    }), encoding='utf-8')
    monkeypatch.setenv('OBSAH_PLAYBOOKS', str(playbooks))
    monkeypatch.setenv('OBSAH_STATE', str(tmp_path / 'state'))
    monkeypatch.setenv('OBSAH_PERSIST_PARAMS', 'true')
    return obsah.ApplicationConfig


def test_list_metadata_and_ansible_args(list_config):
    parser = obsah.obsah_argument_parser(list_config)
    args = parser.parse_args(['export', '--formats', ' json, yaml,json '])
    assert args.formats == ['json', 'yaml']
    ansible_args = obsah.generate_ansible_args('inventory.yaml', args, parser.obsah_arguments)
    assert json.loads(ansible_args[-1])['formats'] == ['json', 'yaml']


@pytest.mark.parametrize('value', ['xml', 'json,xml', 'JSON'])
def test_list_choices_reject_invalid_element(list_config, value, capsys):
    parser = obsah.obsah_argument_parser(list_config)
    with pytest.raises(SystemExit) as exc:
        parser.parse_args(['export', '--formats', value])
    assert exc.value.code == 2
    assert 'invalid choice:' in capsys.readouterr().err


@pytest.mark.parametrize('value', ['', 'json,', 'json,,yaml'])
def test_list_cli_rejects_empty_entries(list_config, value, capsys):
    parser = obsah.obsah_argument_parser(list_config)
    with pytest.raises(SystemExit) as exc:
        parser.parse_args(['export', '--formats', value])
    assert exc.value.code == 2
    assert 'without empty entries' in capsys.readouterr().err


def test_list_without_choices():
    parser = obsah.ObsahArgumentParser()
    obsah.data_types.register_types(parser)
    parser.add_argument('--values', type='CommaSeparatedList')
    assert parser.parse_args(['--values', 'one,two']).values == ['one', 'two']


def test_scalar_choices_unchanged(list_config):
    parser = obsah.obsah_argument_parser(list_config)
    assert parser.parse_args(['export', '--label', 'short']).label == 'short'
    with pytest.raises(SystemExit):
        parser.parse_args(['export', '--label', 'short,long'])


def test_repeated_option_replaces_list(list_config):
    parser = obsah.obsah_argument_parser(list_config)
    args = parser.parse_args(['export', '--formats', 'json,yaml', '--formats', 'text'])
    assert args.formats == ['text']


def test_omitted_list_is_unset(list_config):
    parser = obsah.obsah_argument_parser(list_config)
    assert not hasattr(parser.parse_args(['export']), 'formats')


def test_list_persistence_replacement_and_reset(list_config):
    parser = obsah.obsah_argument_parser(list_config)
    args = parser.parse_args(['export', '--formats', 'json,yaml'])
    obsah.persist_args(list_config, args, parser.obsah_dont_persist)
    with open(list_config.persist_path(), encoding='utf-8') as persist_file:
        assert yaml.safe_load(persist_file)['formats'] == ['json', 'yaml']

    parser = obsah.obsah_argument_parser(list_config)
    assert parser.parse_args(['export']).formats == ['json', 'yaml']
    args = parser.parse_args(['export', '--formats', 'text'])
    assert args.formats == ['text']
    obsah.persist_args(list_config, args, parser.obsah_dont_persist)

    parser = obsah.obsah_argument_parser(list_config)
    assert parser.parse_args(['export']).formats == ['text']
    args = parser.parse_args(['export', '--reset-formats'])
    args = obsah.reset_args(list_config, args.playbook.metadata, args)
    assert not hasattr(args, 'formats')
    obsah.persist_args(list_config, args, parser.obsah_dont_persist)
    parser = obsah.obsah_argument_parser(list_config)
    assert not hasattr(parser.parse_args(['export']), 'formats')
