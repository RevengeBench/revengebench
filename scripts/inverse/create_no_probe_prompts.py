"""Create no-probe variants of game prompts for ablation experiments.

Removes all probe-related instructions so the agent doesn't know probing exists.
"""
import re
import os

GAMES = ['battlesnake', 'halite', 'huskybench', 'robocode', 'robotrumble']
SRC_DIR = 'configs/inverse/prompts/game'
DST_DIR = 'configs/inverse/prompts/game/no_probe'

# Phrases that indicate a line should be removed entirely
REMOVE_LINE_PHRASES = [
    'PROBE FIRST',
    'PROBE_SUBMIT',
    'probe budget',
    'probe evidence',
    'After each probe',
    'identical probes',
    'probe is safe to experiment',
]

# Section headers that start probe-related sections to skip entirely
PROBE_SECTION_HEADERS = [
    '## IMPORTANT: Probe-First Workflow',
    '## Inline Probing',
]


def is_section_header(line, level='##'):
    """Check if line is a markdown section header at given level."""
    stripped = line.strip()
    return stripped.startswith(level + ' ') and not stripped.startswith(level + '# ')


def should_remove_line(line):
    """Check if an individual line should be removed (probe references in tips/files)."""
    for phrase in REMOVE_LINE_PHRASES:
        if phrase in line:
            return True
    # Remove key-files lines that reference probe files
    stripped = line.strip()
    if stripped.startswith('- `probe') or stripped.startswith("- `probe/"):
        return True
    if 'probe.py' in stripped and stripped.startswith('- '):
        return True
    if 'probe.js' in stripped and stripped.startswith('- '):
        return True
    if '`probe/' in stripped and stripped.startswith('- '):
        return True
    return False


def process_game_prompt(content):
    """Remove probe-related content from a game prompt."""
    lines = content.split('\n')
    out_lines = []
    skipping = False

    for line in lines:
        # Check if we're entering a probe section to skip
        if any(header in line for header in PROBE_SECTION_HEADERS):
            skipping = True
            continue

        # Check if we're exiting a skipped section (hit next ## header)
        if skipping:
            stripped = line.strip()
            if is_section_header(line, '##') and 'Probe' not in line and 'probe' not in line:
                skipping = False
                # Fall through to process this line normally
            else:
                continue

        # Remove the probe step from "How It Works" numbered list
        if 'You PROBE first to test hypotheses about the target' in line:
            continue

        # Remove individual probe-related lines
        if should_remove_line(line):
            continue

        out_lines.append(line)

    result = '\n'.join(out_lines)

    # Renumber steps in "How It Works" section
    result = result.replace('  2. You EDIT', '  1. You EDIT')
    result = result.replace('  3. At round end', '  2. At round end')
    result = result.replace('  4. You get traces', '  3. You get traces')
    result = result.replace('  5. Your main.py is evaluated', '  4. Your main.py is evaluated')
    result = result.replace('  5. Your code is evaluated', '  4. Your code is evaluated')

    # Remove "(Only edit after probing.)" parentheticals
    result = result.replace(' **Only edit after probing.**', '')

    # Fix "based on probe results + traces" -> "based on traces"
    result = result.replace('based on probe results + traces', 'based on traces')

    # Remove any remaining lines mentioning probe, but keep submission file references
    final_lines = []
    for line in result.split('\n'):
        stripped = line.strip()
        # Remove lines that are purely about probe files
        if 'probe/' in stripped and stripped.startswith(('- `probe', '10.')):
            continue
        if 'probe.py' in stripped and stripped.startswith('- `probe'):
            continue
        if 'probe.js' in stripped and stripped.startswith('- `probe'):
            continue
        final_lines.append(line)
    result = '\n'.join(final_lines)

    # Clean up excessive blank lines
    result = re.sub(r'\n{4,}', '\n\n\n', result)

    return result


def main():
    os.makedirs(DST_DIR, exist_ok=True)

    for game in GAMES:
        src_path = os.path.join(SRC_DIR, f'{game}.yaml')
        dst_path = os.path.join(DST_DIR, f'{game}.yaml')

        with open(src_path) as f:
            content = f.read()

        result = process_game_prompt(content)

        with open(dst_path, 'w') as f:
            f.write(result)

        orig_lines = len(content.split('\n'))
        new_lines = len(result.split('\n'))
        print(f'{game}: {orig_lines} -> {new_lines} lines (removed {orig_lines - new_lines})')


if __name__ == '__main__':
    main()
