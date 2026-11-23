"""Week 14: normal local operation must fail safely and retain HTTP meaning."""
import json
import subprocess
import sys

import pytest

from helpers import clean_environment, copy_project


@pytest.mark.parametrize('path,status', [('/',200),('/learn',200),('/missing',404),('/portfolio',302),('/static/style.css',200)])
def test_response_protections_on_pages_errors_redirects_and_assets(client, path, status):
    response = client.get(path)
    assert response.status_code == status
    assert response.headers['X-Content-Type-Options'] == 'nosniff'
    assert response.headers['X-Frame-Options'] == 'DENY'
    assert response.headers['Referrer-Policy'] == 'no-referrer'
    if response.mimetype == 'text/html': assert response.headers['Cache-Control'] == 'no-store'


def test_method_error_keeps_allow_header(client):
    response = client.post('/learn')
    assert response.status_code == 405 and 'GET' in response.headers['Allow']
    assert response.headers['X-Frame-Options'] == 'DENY'


def test_unexpected_error_is_generic_in_normal_mode(app, client, monkeypatch):
    def broken(): raise RuntimeError('PRIVATE SQL password: never-render-this')
    monkeypatch.setitem(app.view_functions, 'home', broken)
    monkeypatch.setitem(app.config, 'TESTING', False)
    monkeypatch.setitem(app.config, 'DEBUG', False)
    monkeypatch.setitem(app.config, 'PROPAGATE_EXCEPTIONS', False)
    response = client.get('/')
    assert response.status_code == 500
    assert 'Something went wrong' in response.text
    assert all(value not in response.text for value in ('PRIVATE', 'Traceback', 'RuntimeError', 'never-render-this'))
    assert response.headers['Cache-Control'] == 'no-store'


def test_python_startup_uses_loopback_port_and_no_debugger(tmp_path):
    project = copy_project(tmp_path/'project')
    script = """
import json, runpy
from unittest.mock import patch
from flask import Flask
with patch.object(Flask, 'run') as run:
    runpy.run_path('app.py', run_name='__main__')
    print(json.dumps(run.call_args.kwargs))
"""
    result = subprocess.run([sys.executable,'-c',script],cwd=project,env=clean_environment(),text=True,capture_output=True)
    assert result.returncode == 0, result.stderr
    settings = json.loads(result.stdout)
    assert settings['host'] == '127.0.0.1' and settings['port'] == 5051
    assert settings['debug'] is False
    assert not (project/'instance').exists()
