import argparse

import pytest

from obsah import data_types


def test_registered_types():
    assert data_types.REGISTRY


@pytest.mark.parametrize('value, expected', [
    ('first', ['first']),
    ('first,second', ['first', 'second']),
    (' first , second ', ['first', 'second']),
    ('second,first,second', ['second', 'first']),
    ('First,first', ['First', 'first']),
])
def test_comma_separated_list(value, expected):
    assert data_types.CommaSeparatedList().validate(value) == expected


@pytest.mark.parametrize('value', ['', ' ', ',', ',first', 'first,', 'first,,second', 'first, ,second'])
def test_comma_separated_list_rejects_empty_entries(value):
    with pytest.raises(argparse.ArgumentTypeError, match='without empty entries'):
        data_types.CommaSeparatedList().validate(value)
