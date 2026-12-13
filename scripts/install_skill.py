"""Install the video-to-lesson skill for Claude, GPT (Codex) or Grok, or zip it for web upload.

  python scripts/install_skill.py claude           # this repo: .claude/skills/
  python scripts/install_skill.py gpt --user       # home folder: ~/.codex/skills/
  python scripts/install_skill.py grok --zip       # .local/skills/video-to-lesson-grok.zip
  python scripts/install_skill.py all
"""
from pathlib import Path
import argparse
import shutil

ROOT = Path(__file__).resolve().parents[1]
NAME = 'video-to-lesson'
TARGETS = {
    'claude': ('.claude/skills', '.claude/skills'),
    'gpt': ('.agents/skills', '.codex/skills'),
    'grok': ('.grok/skills', '.grok/skills'),
}


def install(tool, user, zip_only):
    source = ROOT / 'skills' / tool / NAME
    if zip_only:
        out = ROOT / '.local/skills'
        out.mkdir(parents=True, exist_ok=True)
        archive = shutil.make_archive(str(out / f'{NAME}-{tool}'), 'zip', source.parent, NAME)
        print(f'{tool}: {archive}')
        return
    project, home = TARGETS[tool]
    destination = (Path.home() / home if user else ROOT / project) / NAME
    if destination.exists():
        shutil.rmtree(destination)
    shutil.copytree(source, destination)
    print(f'{tool}: {destination}')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('tool', choices=[*TARGETS, 'all'])
    parser.add_argument('--user', action='store_true', help='install into the home folder instead of this repository')
    parser.add_argument('--zip', action='store_true', help='create a zip for claude.ai / ChatGPT / Grok web upload')
    args = parser.parse_args()
    for tool in TARGETS if args.tool == 'all' else [args.tool]:
        install(tool, args.user, args.zip)
