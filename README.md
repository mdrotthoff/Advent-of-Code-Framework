# Advent-of-Code

Workspace for developing [Advent of Code](https://adventofcode.com) solutions. Not an installable package.

## Development

Python 3.15, managed with [uv](https://docs.astral.sh/uv/). Ruff, Pyrefly, Spec Kit (`specify`) and pre-commit are used from the global install.

```bash
uv sync                          # create .venv and install dependencies
uv run pytest                    # tests (tests/)
ruff check . && ruff format .    # lint + format
pyrefly check                    # secondary type check
pre-commit install               # enable git hooks
```

Layout: `src/aoc` (solutions in `yYYYY/day_NN.py` with `part1`/`part2`, plus common solution code), `src/framework` (local aocd enhancements: `users`, `cache`, `site`), `src/utils` (shared helpers for solving puzzles), tests in `tests/` mirroring `src/`.
Runtime data (tokens, cached pages, puzzle inputs) lives in `aoc-data/` and is gitignored; never commit puzzle text or inputs.


## Multi-user support

Several Advent of Code accounts can be managed side by side; each user has a short local name (`^[a-z][a-z0-9_-]{0,31}$`), its own token, and its own cached puzzle data. Every call names its user: there is no default user, and `AOC_SESSION` and aocd's own token file are never used. Tokens are never printed or logged (at most the last four characters appear in messages), and the owner always signs in themselves in a real browser window.

Run these from the project root (`PYTHONPATH=src` is needed because this workspace is not an installable package):

```bash
# register a user without a token (no network, nothing secret typed)
PYTHONPATH=src uv run python -c "from framework.users import add_user; add_user(name='me')"
# explicit assisted login: needs an interactive terminal and a display; a Firefox window opens
PYTHONPATH=src uv run python -c "from framework.users import refresh_token; print(refresh_token(name='me'))"
PYTHONPATH=src uv run python -c "from framework.users import list_users; print(list_users())"
```

In solution or framework code:

```python
from framework.users import get_user, guard_dead_token

user = get_user(name="me")  # name is required
puzzle = user.puzzle(year=2025, day=1)  # an aocd Puzzle bound to this user only
with guard_dead_token(user=user):  # an expired token names refresh_token(name='me')
    data = puzzle.input_data
```

Also available: `replace_token`, `remove_user(name=..., purge_data=False)` (removing a user never deletes another user's data), `check_token`, and `configure_aocd`. Runtime data lives in the private, gitignored `aoc-data/` folder: `tokens.json` (mode 0600), `users.json` (recorded accounts) and one `<account id>/` folder of cached data per user. See [the quickstart](specs/001-multi-user-support/quickstart.md) for the checks that prove it works.



## Getting started

To make it easy for you to get started with GitLab, here's a list of recommended next steps.

Already a pro? Just edit this README.md and make it your own. Want to make it easy? [Use the template at the bottom](#editing-this-readme)!

## Add your files

* [Create](https://docs.gitlab.com/user/project/repository/web_editor/#create-a-file) or [upload](https://docs.gitlab.com/user/project/repository/web_editor/#upload-a-file) files
* [Add files using the command line](https://docs.gitlab.com/topics/git/add_files/#add-files-to-a-git-repository) or push an existing Git repository with the following command:

```
cd existing_repo
git remote add origin http://gitlab.rotthoff.home/advent-of-code/advent-of-code.git
git branch -M main
git push -uf origin main
```

## Integrate with your tools

* [Set up project integrations](http://gitlab.rotthoff.home/advent-of-code/advent-of-code/-/settings/integrations)

## Collaborate with your team

* [Invite team members and collaborators](https://docs.gitlab.com/user/project/members/)
* [Create a new merge request](https://docs.gitlab.com/user/project/merge_requests/creating_merge_requests/)
* [Automatically close issues from merge requests](https://docs.gitlab.com/user/project/issues/managing_issues/#closing-issues-automatically)
* [Enable merge request approvals](https://docs.gitlab.com/user/project/merge_requests/approvals/)
* [Set auto-merge](https://docs.gitlab.com/user/project/merge_requests/auto_merge/)

## Test and Deploy

Use the built-in continuous integration in GitLab.

* [Get started with GitLab CI/CD](https://docs.gitlab.com/ci/quick_start/)
* [Analyze your code for known vulnerabilities with Static Application Security Testing (SAST)](https://docs.gitlab.com/user/application_security/sast/)
* [Deploy to Kubernetes, Amazon EC2, or Amazon ECS using Auto Deploy](https://docs.gitlab.com/topics/autodevops/requirements/)
* [Use pull-based deployments for improved Kubernetes management](https://docs.gitlab.com/user/clusters/agent/)
* [Set up protected environments](https://docs.gitlab.com/ci/environments/protected_environments/)

***

# Editing this README

When you're ready to make this README your own, just edit this file and use the handy template below (or feel free to structure it however you want - this is just a starting point!). Thanks to [makeareadme.com](https://www.makeareadme.com/) for this template.

## Suggestions for a good README

Every project is different, so consider which of these sections apply to yours. The sections used in the template are suggestions for most open source projects. Also keep in mind that while a README can be too long and detailed, too long is better than too short. If you think your README is too long, consider utilizing another form of documentation rather than cutting out information.

## Name
Choose a self-explaining name for your project.

## Description
Let people know what your project can do specifically. Provide context and add a link to any reference visitors might be unfamiliar with. A list of Features or a Background subsection can also be added here. If there are alternatives to your project, this is a good place to list differentiating factors.

## Badges
On some READMEs, you may see small images that convey metadata, such as whether or not all the tests are passing for the project. You can use Shields to add some to your README. Many services also have instructions for adding a badge.

## Visuals
Depending on what you are making, it can be a good idea to include screenshots or even a video (you'll frequently see GIFs rather than actual videos). Tools like ttygif can help, but check out Asciinema for a more sophisticated method.

## Installation
Within a particular ecosystem, there may be a common way of installing things, such as using Yarn, NuGet, or Homebrew. However, consider the possibility that whoever is reading your README is a novice and would like more guidance. Listing specific steps helps remove ambiguity and gets people to using your project as quickly as possible. If it only runs in a specific context like a particular programming language version or operating system or has dependencies that have to be installed manually, also add a Requirements subsection.

## Usage
Use examples liberally, and show the expected output if you can. It's helpful to have inline the smallest example of usage that you can demonstrate, while providing links to more sophisticated examples if they are too long to reasonably include in the README.

## Support
Tell people where they can go to for help. It can be any combination of an issue tracker, a chat room, an email address, etc.

## Roadmap
If you have ideas for releases in the future, it is a good idea to list them in the README.

## Contributing
State if you are open to contributions and what your requirements are for accepting them.

For people who want to make changes to your project, it's helpful to have some documentation on how to get started. Perhaps there is a script that they should run or some environment variables that they need to set. Make these steps explicit. These instructions could also be useful to your future self.

You can also document commands to lint the code or run tests. These steps help to ensure high code quality and reduce the likelihood that the changes inadvertently break something. Having instructions for running tests is especially helpful if it requires external setup, such as starting a Selenium server for testing in a browser.

## Authors and acknowledgment
Show your appreciation to those who have contributed to the project.

## License
For open source projects, say how it is licensed.

## Project status
If you have run out of energy or time for your project, put a note at the top of the README saying that development has slowed down or stopped completely. Someone may choose to fork your project or volunteer to step in as a maintainer or owner, allowing your project to keep going. You can also make an explicit request for maintainers.
