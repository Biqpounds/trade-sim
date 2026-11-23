"""Build a clean classroom ZIP from an explicit source/artifact allowlist."""
import argparse
import hashlib
import json
import zipfile
from pathlib import Path

ROOT_FILES = {
    'app.py', 'auth.py', 'database.py', 'schema.sql', 'security.py', 'portfolio.py',
    'market.py', 'trading.py', 'history.py', 'valuation.py', 'leaderboard.py',
    'trends.py', 'insights.py', 'evaluation.py', 'demo.py', 'package_submission.py',
    'market_storage.py', 'market_provider.py', 'market_refresh.py', 'market_online.py',
    'README.md', 'requirements.txt', 'requirements-dev.txt', 'tradesim-project-plan.html',
    'tradesim-week-10-guide.html', 'tradesim-week-11-guide.html', 'tradesim-final-guide.html',
}
FOLDER_TYPES = {'templates': {'.html'}, 'static': {'.css','.js','.txt'}, 'tests': {'.py'},
                'data': {'.json'}, 'docs': {'.md', '.html', '.json', '.jpg', '.jpeg', '.png', '.svg'}}


def source_files(project):
    """Ignore hidden/runtime files and links, even inside allowed folders."""
    for path in sorted(project.rglob('*')):
        relative = path.relative_to(project)
        if (not path.is_file() or any(part.startswith('.') or part == '__pycache__' for part in relative.parts)
                or path.is_symlink() or any(parent.is_symlink() for parent in path.parents if parent != project)):
            continue
        if (len(relative.parts) == 1 and relative.name in ROOT_FILES
                or len(relative.parts) > 1 and path.suffix in FOLDER_TYPES.get(relative.parts[0], set())):
            yield path, relative.as_posix()


def build_submission(project, output):
    project, output = Path(project).resolve(), Path(output)
    output.parent.mkdir(parents=True, exist_ok=True)
    manifest = []
    # Exclusive creation refuses to replace any existing file, including source.
    with output.open('xb') as target, zipfile.ZipFile(target, 'w', zipfile.ZIP_DEFLATED) as archive:
        for path, name in source_files(project):
            if path.resolve() == output.resolve():
                continue
            content = path.read_bytes()
            archive.writestr(name, content)
            manifest.append({'path': name, 'bytes': len(content), 'sha256': hashlib.sha256(content).hexdigest()})
        archive.writestr('MANIFEST.json', json.dumps({'format': 'tradesim-submission-v1', 'files': manifest}, indent=2))
    return manifest


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, required=True, help='New ZIP path; existing files are never replaced')
    args = parser.parse_args()
    try:
        manifest = build_submission(Path(__file__).resolve().parent, args.output)
    except OSError:
        parser.exit(2, 'Could not create the archive. Choose a new writable output path.\n')
    print(f'Packaged {len(manifest)} files plus MANIFEST.json. No instance database is included.')


if __name__ == '__main__':
    main()
