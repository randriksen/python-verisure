"""Tests for queries sent to the My Pages schema."""

import json
from unittest.mock import MagicMock, patch

from click.testing import CliRunner

from verisure.__main__ import cli
from verisure.session import Session


def make_session(tmp_path):
    session = Session('user@example.com', 'password',
                      cookie_file_name=str(tmp_path / 'cookie'))
    session.set_giid('123')
    return session


def test_request_mypages_sends_single_operation(tmp_path):
    session = make_session(tmp_path)
    answer = {'data': {'installation': {'deviceBatteryLifeCycle': {'devices': []}}}}
    session._post_mypages = MagicMock(return_value=MagicMock(text=json.dumps(answer)))

    assert session.request_mypages(session.battery_status()) == answer

    args, kwargs = session._post_mypages.call_args
    assert args == ('/graphql/mypages',)
    assert kwargs['headers']['APPLICATION_ID'] == 'MyPages_Login'
    body = json.loads(kwargs['data'])
    assert body['operationName'] == 'BatteryStatus'
    assert body['variables'] == {'giid': '123'}


def test_cli_sends_mypages_queries_to_mypages(tmp_path):
    installations = {'data': {'account': {'installations': [{'giid': '123'}]}}}
    with patch.object(Session, 'login_cookie', return_value=installations), \
            patch.object(Session, 'request', return_value=[{'arm': 1}]) as request, \
            patch.object(Session, 'request_mypages', return_value={'battery': 1}) as mypages:
        result = CliRunner().invoke(
            cli, ['-c', str(tmp_path / 'cookie'), 'user', 'pass',
                  '--arm-state', '--battery-status'])

    assert result.exit_code == 0, result.output
    assert json.loads(result.output) == [{'arm': 1}, {'battery': 1}]
    assert [q['operationName'] for q in request.call_args.args] == ['ArmState']
    assert mypages.call_args.args[0]['operationName'] == 'BatteryStatus'


def test_cli_only_mypages_query_skips_normal_request(tmp_path):
    installations = {'data': {'account': {'installations': [{'giid': '123'}]}}}
    with patch.object(Session, 'login_cookie', return_value=installations), \
            patch.object(Session, 'request') as request, \
            patch.object(Session, 'request_mypages', return_value={'health': 1}):
        result = CliRunner().invoke(
            cli, ['-c', str(tmp_path / 'cookie'), 'user', 'pass', '--system-health'])

    assert result.exit_code == 0, result.output
    assert json.loads(result.output) == [{'health': 1}]
    request.assert_not_called()
