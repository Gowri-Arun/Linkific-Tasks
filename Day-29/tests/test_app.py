import sys
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from app import app

client = TestClient(app)

def test_success_simulation_uses_reviewed_engine():
    response = client.post('/api/simulations', json={'name':'test-success','failure_type':'success','max_retries':0})
    assert response.status_code == 200
    body = response.json()
    assert body['status'] == 'success' and body['attempts'] == 1
    assert body['response']['status'] == 'ok'

def test_recoverable_and_exhausted_failures_are_bounded():
    recovered = client.post('/api/simulations', json={'name':'recover','failure_type':'api_timeout','recoverable':True,'max_retries':1})
    exhausted = client.post('/api/simulations', json={'name':'stop','failure_type':'tool_failure','recoverable':False,'max_retries':1})
    assert recovered.json()['status'] == 'success'
    assert exhausted.json()['status'] == 'failed'
    assert exhausted.json()['reason'] == 'retries_exhausted'
    assert exhausted.json()['attempts'] == 2


@pytest.mark.parametrize(
    ('failure_type', 'recoverable', 'max_retries', 'status', 'attempts'),
    [
        ('success', True, 1, 'success', 1),
        ('api_timeout', True, 1, 'success', 2),
        ('api_timeout', False, 1, 'failed', 2),
        ('tool_failure', False, 1, 'failed', 2),
        ('invalid_response', False, 1, 'failed', 2),
        ('api_timeout', True, 0, 'failed', 1),
    ],
)
def test_simulation_uses_the_requested_failure_plan(failure_type, recoverable, max_retries, status, attempts):
    response = client.post('/api/simulations', json={
        'name': f'{failure_type}-{recoverable}-{max_retries}',
        'failure_type': failure_type,
        'recoverable': recoverable,
        'max_retries': max_retries,
    })
    body = response.json()
    assert response.status_code == 200
    assert body['failure_type'] == failure_type
    assert body['recoverable'] is recoverable
    assert body['max_retries'] == max_retries
    assert body['status'] == status
    assert body['attempts'] == attempts
    assert body['logs'][-1]['event'] == ('workflow_completed' if status == 'success' else 'workflow_stopped')


def test_rejects_string_boolean_to_prevent_truthiness_bugs():
    response = client.post('/api/simulations', json={'recoverable': 'false'})
    assert response.status_code == 422


def test_api_responses_cannot_be_served_from_cache():
    response = client.post('/api/simulations', json={'failure_type': 'success'})
    assert response.headers['cache-control'] == 'no-store'


def test_workflow_recovers_timeout_and_stops_persistent_tool_failure():
    recovered = client.post('/api/workflow', json={'failure_type': 'api_timeout', 'safeguards': True}).json()['safeguarded']
    stopped = client.post('/api/workflow', json={'failure_type': 'tool_failure', 'safeguards': True}).json()['safeguarded']
    assert (recovered['status'], recovered['attempts'], len(recovered['stages'])) == ('success', 2, 5)
    assert (stopped['status'], stopped['attempts'], len(stopped['stages'])) == ('failed', 3, 2)

def test_evaluation_and_downloads_are_actual_results():
    evaluation = client.get('/api/evaluation').json()
    assert evaluation['scenario_count'] == 16
    assert evaluation['enhanced']['execution_correctness'] == 100.0
    assert len(evaluation['rows']) == 32
    assert client.get('/api/evaluation/download?format=csv').status_code == 200

def test_invalid_request_is_rejected():
    assert client.post('/api/simulations', json={'name':'bad name!','max_retries':9}).status_code == 422
