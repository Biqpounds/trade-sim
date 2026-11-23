"""Week 16: archive the classroom source, never runtime accounts or secrets."""
import hashlib
import importlib
import json
import zipfile
from pathlib import Path

import pytest


def packaging():
    return importlib.import_module('package_submission')


def test_archive_allowlist_excludes_private_data_and_verifies_manifest(tmp_path):
    root = tmp_path/'project'
    keep = {'app.py':'print("classroom")', 'README.md':'# TradeSim',
            'templates/base.html':'<html></html>', 'static/style.css':'body {}',
            'data/evaluation_cases.json':'{}', 'tests/test_sample.py':'def test_ok(): assert True',
            'docs/final/report.md':'# Report'}
    excluded = ['instance/tradesim.db','instance/backups/saved.db','.env','.codex/state.json',
                '.agents/secret.md','.venv/private.py','__pycache__/app.pyc','docs/private.db',
                'docs/.env','unrelated-notes.txt','docs/.hidden/secret.md','dist/old.zip']
    for name, value in {**keep, **{name:'PRIVATE' for name in excluded}}.items():
        path = root/name
        path.parent.mkdir(parents=True,exist_ok=True)
        path.write_text(value)
    output = root/'dist'/'submission.zip'
    packaging().build_submission(root,output)
    with zipfile.ZipFile(output) as archive:
        assert set(archive.namelist()) == set(keep) | {'MANIFEST.json'}
        manifest = json.loads(archive.read('MANIFEST.json'))
        assert manifest['format'] == 'tradesim-submission-v1'
        assert len(manifest['files']) == len(keep)
        for item in manifest['files']:
            data = archive.read(item['path'])
            assert hashlib.sha256(data).hexdigest() == item['sha256']
            assert len(data) == item['bytes']
        assert all(b'PRIVATE' not in archive.read(name) for name in archive.namelist())


def test_archive_refuses_existing_output(tmp_path):
    root = tmp_path/'project'; root.mkdir()
    (root/'app.py').write_text('# source')
    target = tmp_path/'keep.zip'; target.write_bytes(b'keep')
    with pytest.raises(FileExistsError): packaging().build_submission(root,target)
    assert target.read_bytes() == b'keep'


def test_archive_never_follows_source_symlinks(tmp_path):
    root = tmp_path/'project'; (root/'docs').mkdir(parents=True)
    (root/'app.py').write_text('# source')
    private = tmp_path/'secret.md'; private.write_text('PRIVATE')
    (root/'docs'/'linked.md').symlink_to(private)
    outside = tmp_path/'outside'; outside.mkdir()
    (outside/'leak.md').write_text('PRIVATE')
    (root/'docs'/'linked-folder').symlink_to(outside,target_is_directory=True)
    target = tmp_path/'submission.zip'
    packaging().build_submission(root,target)
    with zipfile.ZipFile(target) as archive:
        assert set(archive.namelist()) == {'app.py','MANIFEST.json'}


def test_archive_cannot_be_written_over_source(tmp_path):
    root = tmp_path/'project'; root.mkdir()
    source = root/'app.py'; source.write_text('# source')
    with pytest.raises(FileExistsError): packaging().build_submission(root,source)
    assert source.read_text() == '# source'
