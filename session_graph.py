"""Follow startup edges only. Keep literal systemd unit-name escapes."""
import re
import subprocess
import sys

START = ('Requires', 'Wants', 'BindsTo', 'Upholds')
FIELDS = ('Id', 'LoadState', 'ActiveState', 'Names', 'ConsistsOf', *START)
NAME = re.compile(r'(?:[a-zA-Z0-9:_.@-]|\\x[0-9a-fA-F]{2})+\.[a-z]+')

def names(value):
    # Unit names cannot contain whitespace. Undo one display quoting
    # layer only. Never interpret a literal backslash-xNN as a character.
    for token in value.split():
        if token.startswith('"') and token.endswith('"'):
            token = token[1:-1].replace('\\\\', '\\')
        if not NAME.fullmatch(token):
            raise RuntimeError('Unexpected systemd unit encoding')
        yield token

def show(unit):
    result = subprocess.run(
        ['/usr/bin/systemctl', '--user', 'show', '--no-pager', '--all',
         '-p', ','.join(FIELDS), '--', unit],
        timeout=6, capture_output=True, text=True)
    if result.returncode or result.stderr:
        raise RuntimeError('systemctl lookup failed or emitted diagnostics')
    rows = result.stdout.splitlines()
    data = dict(line.split('=', 1) for line in rows)
    if len(rows) != len(FIELDS) or set(data) != set(FIELDS):
        raise RuntimeError('Incomplete systemd properties')
    return data

def shared(unit):
    return unit.startswith(('umbra-orbit', 'orbit-wallpaper-engine', 'noctalia')) and unit.endswith(
        ('.service', '.path', '.socket', '.timer'))

def check_graph(query=show):
    queue = ['umbriel.service']
    seen = set(queue)
    stops = set()
    mandatory = set(queue)
    absent = set()
    for index, unit in enumerate(queue, 1):
        try:
            data = query(unit)
            canonical, = names(data['Id'])
            aliases = set(names(data['Names']))
            if any(map(shared, {unit, canonical} | aliases)):
                raise RuntimeError('Shared startup dependency')
            if not {canonical, unit} <= aliases:
                raise RuntimeError('Unresolved alias')
            # A missing weak dependency is not a failed query. Still
            # traverse its edges and reject later stronger references.
            if data['LoadState'] == 'not-found' and data['ActiveState'] == 'inactive':
                absent.add(unit)
            elif data['LoadState'] != 'loaded':
                raise RuntimeError('Unit unresolved or not loaded')
            stops.update(filter(shared, names(data['ConsistsOf'])))
            for rel in START:
                for child in names(data[rel]):
                    if rel != 'Wants':
                        mandatory.add(child)
                    if child not in seen:
                        seen.add(child)
                        if len(seen) > 512:
                            raise RuntimeError('Unexpected dependency graph size')
                        queue.append(child)
        except RuntimeError as exc:
            raise RuntimeError(f'Graph node {index}: {exc}') from None
        except Exception:
            raise RuntimeError(f'Graph node {index}: lookup or parsing failed') from None
    if mandatory & absent:
        raise RuntimeError('Missing root or non-Wants dependency')
    if absent:
        print(f'NOTICE: {len(absent)} inactive, missing Wants-only units.')
    print(f'No shared startup path. Checked {len(seen)} names, {len(stops)} shared lifecycle links.')

if __name__ == '__main__':
    try:
        check_graph()
    except RuntimeError as exc:
        sys.exit(str(exc))
