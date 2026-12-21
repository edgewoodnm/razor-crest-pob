"""Check Crest source patches or stage changed files outside the source tree."""
import argparse
from pathlib import Path
import re
import sys


HERE = Path(__file__).resolve().parent
SERVER = 'src/engine/server/library/serverGame/src/shared/object/'
UI = 'src/game/client/library/swgClientUserInterface/src/shared/page/'
FILES = {
    'seat': (SERVER + 'CreatureObject_Ships.cpp',),
    'bridge': (SERVER + 'CellObject.cpp',),
    'client': (UI + 'SwgCuiShipView.cpp', UI + 'SwgCuiTicketPurchase.cpp'),
}


def require(ok, message):
    if not ok:
        raise ValueError(message)


def source(root, name):
    path = (root / name).resolve(strict=True)
    require(root in path.parents and path.is_file(), f'Expected a file under the input root: {name}')
    raw = path.read_bytes()
    plain = raw.replace(b'\r\n', b'\n')
    require(b'\0' not in raw and b'\r' not in plain, f'Unsupported format: {name}')
    require(plain == raw or plain.replace(b'\n', b'\r\n') == raw, f'Mixed line endings: {name}')
    return plain.decode('latin1'), '\n' if raw == plain else '\r\n'


def read_patch(component):
    """Only accept the bundled unified-diff format, in the expected file order."""
    text = (HERE / (component + '.patch')).read_text(encoding='ascii')
    blocks = re.split(r'(?m)^--- a/', text)
    names = FILES[component]
    require(blocks[0] == '' and len(blocks) == len(names) + 1, 'Unexpected patch file count')
    for name, block in zip(names, blocks[1:]):
        header = name + '\n+++ b/' + name + '\n'
        require(block.startswith(header), f'Unexpected path for {name}')
        sections = re.split(r'(?m)^@@ -\d+,(\d+) \+\d+,(\d+) @@\n', block[len(header):])
        require(sections[0] == '' and len(sections) > 1, f'Missing hunks in {name}')
        hunks = []
        for i in range(1, len(sections), 3):
            removed, added, body = sections[i:i+3]
            rows = body.splitlines(keepends=True)
            require(all(row[0] in ' +-' for row in rows), f'Invalid hunk in {name}')
            before = ''.join(row[1:] for row in rows if row[0] in ' -')
            after = ''.join(row[1:] for row in rows if row[0] in ' +')
            require(before and after and before.count('\n') == int(removed)
                    and after.count('\n') == int(added), f'Hunk length mismatch in {name}')
            hunks.append((before, after))
        yield name, hunks


def transform(text, name, hunks, reverse):
    # Compare complete lines. Never use a best match or discard context.
    pieces = []
    start = 0
    for number, (before, after) in enumerate(hunks, 1):
        if reverse:
            before, after = after, before
        hits = list(re.finditer('^' + re.escape(before), text, re.M))
        require(len(hits) == 1 and hits[0].start() >= start,
                f'{name} hunk {number} has no unique ordered match. Check branch or previous edits.')
        pieces += [text[start:hits[0].start()], after]
        start = hits[0].end()
    return ''.join(pieces) + text[start:]


def check_contract(component, root, name, text):
    """Reject known incompatible call paths even if the small diff still fits."""
    if component == 'seat':
        tokens = ('bool CreatureObject::unpilotShip()', 'getPobShipPilotSlotId()',
                  'ContainerInterface::transferItemToCell(*destCell, *this, tr, 0, errorCode)',
                  'ContainerInterface::transferItemToWorld(*this, containingObject->getTransform_o2w()',
                  'client->removeControlledObject(*ship)', 'return unpilotedShip;')
    elif component == 'bridge':
        perms, _ = source(root, SERVER + 'CellPermissions.cpp')
        signature = 'bool CellPermissions::isOnList(PermissionList const &permList, CreatureObject'
        body = perms.partition(signature)[2].partition('\n}')[0].split('{', 1)[-1]
        body = re.sub(r'//[^\n]*|\s+', '', body)
        require(body.startswith('if(who.getClient()&&who.isPlayerControlled()){if(who.getClient()->isGod()){returntrue;}'),
                'No matching unconditional God-mode membership found. Skip bridge or review it manually.')
        tokens = ('CellObject::getOwnerShip() const', 'CellObject::isAllowed(CreatureObject const &who) const',
                  'getOwnerBuilding()', 'if (getIsPublic())', '!CellPermissions::isOnList(m_banned.get(), who)',
                  'CellObject::onContainerAboutToGainItem(', '!isAllowed(*creatureItem)')
    else:
        tokens = ('SwgCuiSpaceGroupLaunch::getAcceptedMembers()', 'ClientCommandQueue::enqueueCommand ("launchIntoSpace"')
        require(text.count(tokens[0]) == text.count(tokens[1]) == 1, f'Unexpected launch routes in {name}')
    cursor = 0
    for token in tokens:
        pos = text.find(token, cursor)
        require(pos >= cursor, f'{name} missing expected call or declaration: {token}')
        cursor = pos + len(token)


def stage(component, root, reverse=False):
    output = {}
    for name, hunks in read_patch(component):
        text, newline = source(root, name)
        if not reverse:
            check_contract(component, root, name, text)
        changed = transform(text, name, hunks, reverse)
        require(transform(changed, name, hunks, not reverse) == text, f'Round trip failed: {name}')
        output[name] = changed.replace('\n', newline).encode('latin1')
    return output


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('component', choices=FILES)
    parser.add_argument('root', type=Path, help='Source checkout containing src/')
    parser.add_argument('--out', type=Path, help='New directory for a source overlay. Default is check only.')
    parser.add_argument('--reverse', action='store_true', help='Remove precisely the selected edits from the overlay')
    args = parser.parse_args()
    root = args.root.resolve(strict=True)
    output = stage(args.component, root, args.reverse)
    if args.out:
        dest = args.out.resolve()
        require(dest != root and root not in dest.parents, 'Choose a new output directory outside the source tree.')
        dest.mkdir(exist_ok=False)
        for name, data in output.items():
            target = dest / name
            target.parent.mkdir(exist_ok=True, parents=True)
            with target.open('xb') as stream:
                stream.write(data)
    for name in output:
        print('Staged' if args.out else 'Checked', name)


if __name__ == '__main__':
    try:
        main()
    except (OSError, ValueError) as exc:
        sys.exit(f'Cannot stage patch. {exc}')
