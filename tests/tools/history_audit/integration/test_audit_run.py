"""Integration tests: the audit against temporary git repositories.

Each repository plants its cases at run time (tokens are built from pieces and the
private terms are made up). The audit runs with a hostile git configuration in ``HOME``.
"""

import re
import runpy
import subprocess
import sys
lazy from pathlib import Path

import pytest

from tools import history_audit as audit

COOKIE = "session=" + "ab" * 10
GITLAB = "gl" + "pat-" + "x" * 12
HEX96 = "0123456789abcdef" * 6
HOST = "acme-secret-host"
NAME = "Jane Q Example"
USER = "jqexample"
ACCEPT_ALL = """\
[[accepted]]
kind = "private term"
path = "docs/**"
reason = "authorship"

[[accepted]]
kind = "token-like text"
path = "a.txt"
reason = "a made-up cookie"
max_occurrences = 5

[[accepted]]
kind = "secret-bearing path"
path = ".env"
reason = "a made-up file"
max_occurrences = 5
"""


def run_audit(
    capsys: pytest.CaptureFixture[str], repo: Path, data: Path, *extra: str
) -> tuple[int, str, str]:
    """Run the audit and return the exit status, standard output and standard error."""
    capsys.readouterr()
    status = audit.main(argv=["--repo", str(repo), "--data", str(data), *extra])
    captured = capsys.readouterr()
    return status, captured.out, captured.err


def summary_of(out: str) -> str:
    """Return the summary line of a report."""
    return next(line for line in out.splitlines() if line.startswith("history_audit:"))


@pytest.fixture
def planted(make_repo, data_file):
    """Return a repository with one case of each kind, and its data file path."""
    repo = make_repo()
    repo.commit({"README.md": "hello\n"}, message="first")
    secret = repo.commit(
        {".env": "KEY=1\n", "a.txt": "x " + COOKIE + "\n"}, message="add"
    )
    repo.commit({"src/aoc/y2025/day_01.py": "print(1)\n"}, message="solution")
    repo.commit({"docs/notes.md": f"by {NAME}\n"}, message="notes")
    repo.commit(delete=(".env",), message="remove the secret again")
    return repo, data_file(), secret


@pytest.mark.integration
def test_every_kind_is_found_and_a_removed_secret_keeps_its_adding_commit(
    planted, capsys
) -> None:
    repo, data, secret = planted

    status, out, err = run_audit(capsys, repo.path, data)

    assert status == 1
    assert err == ""
    assert f"{secret} secret-bearing path .env" in out
    assert f"{secret} token-like text a.txt" in out
    assert any(
        line.endswith("puzzle material src/aoc/y2025/day_01.py")
        for line in out.splitlines()
    )
    assert any(line.endswith("private term docs/notes.md") for line in out.splitlines())
    assert "audited HEAD " + repo.commits[-1] in out


@pytest.mark.integration
def test_accepted_entries_make_the_run_clean_and_are_counted(
    planted, capsys, data_file
) -> None:
    repo, _data, _secret = planted
    day = (
        '[[accepted]]\nkind = "puzzle material"\npath = "src/aoc/y2025/day_01.py"\n'
        'reason = "the owner read the file"\nmax_occurrences = 1\n'
    )
    deleted = (
        '[[accepted]]\nkind = "secret-bearing path"\npath = ".env"\n'
        'reason = "made up"\nmax_occurrences = 5\n'
    )
    data = data_file(
        accepted=ACCEPT_ALL.split('[[accepted]]\nkind = "secret', 1)[0] + day + deleted
    )

    status, out, _err = run_audit(capsys, repo.path, data)

    assert status == 0, out
    assert "accepted private term docs/**: 1 occurrences" in out
    assert "accepted puzzle material src/aoc/y2025/day_01.py: 1 of 1 occurrences" in out
    assert summary_of(out).startswith("history_audit: 5 commits, 0 findings")


@pytest.mark.integration
def test_the_summary_commit_count_equals_the_count_git_reports(planted, capsys) -> None:
    repo, data, _secret = planted

    _status, out, _err = run_audit(capsys, repo.path, data)

    assert f"{repo.count()} commits" in summary_of(out)


@pytest.mark.integration
def test_a_secret_only_on_a_side_branch_is_found_once(
    make_repo, data_file, capsys
) -> None:
    repo = make_repo()
    repo.commit({"README.md": "x\n"}, message="first")
    repo.run("switch", "-q", "-c", "side")
    side = repo.commit({"b.txt": COOKIE + "\n"}, message="side")
    repo.run("switch", "-q", "main")
    repo.commit({"c.txt": "main work\n"}, message="main work")
    repo.run("merge", "-q", "--no-ff", "-m", "merge side", "side")

    status, out, _err = run_audit(capsys, repo.path, data_file())

    assert status == 1
    token_lines = [line for line in out.splitlines() if "token-like text b.txt" in line]
    assert token_lines == [f"{side} token-like text b.txt"]


@pytest.mark.integration
def test_a_secret_that_exists_only_in_a_merge_resolution_is_found(
    make_repo, data_file, capsys
) -> None:
    repo = make_repo()
    repo.commit({"f.txt": "base\n"}, message="first")
    repo.run("switch", "-q", "-c", "side")
    repo.commit({"s.txt": "side\n"}, message="side")
    repo.run("switch", "-q", "main")
    repo.commit({"m.txt": "main\n"}, message="main")
    repo.run("merge", "-q", "--no-ff", "--no-commit", "side")
    repo.write("evil.txt", COOKIE + "\n")
    repo.run("add", "evil.txt")
    repo.run("commit", "-q", "-m", "merge with a secret")
    merge = repo.run("rev-parse", "--short=12", "HEAD").strip()

    status, out, _err = run_audit(capsys, repo.path, data_file())

    assert status == 1
    assert f"{merge} token-like text evil.txt" in out


@pytest.mark.integration
def test_commits_reachable_only_from_a_tag_or_a_remote_ref_are_found(
    make_repo, data_file, capsys
) -> None:
    repo = make_repo()
    repo.commit({"README.md": "x\n"}, message="first")
    repo.run("switch", "-q", "-c", "gone-tag")
    tagged = repo.commit({"t.txt": COOKIE + "\n"}, message="tagged")
    repo.run("tag", "v1")
    repo.run("switch", "-q", "main")
    repo.run("branch", "-q", "-D", "gone-tag")
    repo.run("switch", "-q", "-c", "gone-remote")
    remote = repo.commit({"r.txt": GITLAB + "\n"}, message="remote")
    repo.run("update-ref", "refs/remotes/origin/x", "HEAD")
    repo.run("switch", "-q", "main")
    repo.run("branch", "-q", "-D", "gone-remote")

    _status, out, _err = run_audit(capsys, repo.path, data_file())

    assert f"{tagged} token-like text t.txt" in out
    assert f"{remote} token-like text r.txt" in out


@pytest.mark.integration
def test_a_detached_head_and_an_unborn_head_and_an_empty_repository_work(
    make_repo, data_file, capsys
) -> None:
    detached = make_repo("detached")
    first = detached.commit({"a.txt": "x\n"}, message="first")
    detached.run("switch", "-q", "--detach", first)
    only_here = detached.commit({"d.txt": COOKIE + "\n"}, message="on no branch")
    unborn = make_repo("unborn")
    unborn.commit({"a.txt": "x\n"}, message="first")
    unborn.run("checkout", "-q", "--orphan", "fresh")
    empty = make_repo("empty")

    _s, detached_out, _e = run_audit(capsys, detached.path, data_file())
    status, unborn_out, _e = run_audit(capsys, unborn.path, data_file())
    empty_status, empty_out, _e = run_audit(capsys, empty.path, data_file())

    assert f"{only_here} token-like text d.txt" in detached_out
    assert status == 0
    assert "1 commits" in summary_of(unborn_out)
    assert empty_status == 0
    assert "0 commits" in summary_of(empty_out)
    assert "audited HEAD none" in empty_out


@pytest.mark.integration
def test_a_work_tree_file_named_head_is_not_ambiguous(
    make_repo, data_file, capsys
) -> None:
    repo = make_repo()
    repo.commit({"a.txt": "x\n"}, message="first")
    repo.write("HEAD", "just a file\n")

    status, out, err = run_audit(capsys, repo.path, data_file())

    assert (status, err) == (0, "")
    assert "1 commits" in summary_of(out)


@pytest.mark.integration
def test_tokens_in_messages_are_findings_that_cannot_be_accepted(
    make_repo, data_file, capsys
) -> None:
    repo = make_repo()
    repo.commit({"a.txt": "x\n"}, message="first")
    bad = repo.commit({"b.txt": "y\n"}, message="fix " + COOKIE)
    repo.run("tag", "-a", "-m", "release " + GITLAB, "v1")
    tag_id = repo.run("rev-parse", "--short=12", "v1").strip()

    status, out, err = run_audit(capsys, repo.path, data_file())

    assert status == 1
    assert f"{bad} token-like text (message)" in out
    assert f"tag {tag_id} token-like text (tag message)" in out
    assert COOKIE not in out + err
    assert GITLAB not in out + err


@pytest.mark.integration
def test_the_message_of_an_inner_tag_on_a_chain_is_scanned(
    make_repo, data_file, capsys
) -> None:
    repo = make_repo()
    repo.commit({"a.txt": "x\n"}, message="first")
    repo.run("tag", "-a", "-m", "inner " + COOKIE, "inner")
    inner = repo.run("rev-parse", "inner").strip()
    repo.run("tag", "-a", "-m", "outer", "outer", inner)
    repo.run("tag", "-d", "inner")

    _status, out, _err = run_audit(capsys, repo.path, data_file())

    assert f"tag {inner[:12]} token-like text (tag message)" in out


@pytest.mark.integration
def test_a_ref_to_a_blob_even_through_a_tag_chain_is_a_hard_stop(
    make_repo, data_file, capsys
) -> None:
    repo = make_repo()
    repo.commit({"a.txt": "x\n"}, message="first")
    blob = repo.run("rev-parse", "HEAD:a.txt").strip()
    repo.run("tag", "plain-blob-tag", blob)
    repo.run("tag", "-a", "-m", "m", "tag-of-blob", blob)
    tag_object = repo.run("rev-parse", "tag-of-blob").strip()
    repo.run("tag", "-a", "-m", "m", "tag-of-tag", tag_object)
    repo.run("tag", "-d", "plain-blob-tag", "tag-of-blob")

    status, out, err = run_audit(capsys, repo.path, data_file())

    assert status == 1
    assert "commit" in err
    assert blob[:12] in err
    assert "tag-of-tag" not in out + err
    assert out == ""


@pytest.mark.integration
def test_a_path_with_a_private_term_is_redacted_unless_revealed(
    make_repo, data_file, capsys
) -> None:
    repo = make_repo()
    repo.commit({f"docs/{USER}-notes.md": "x\n"}, message="first")

    _s, hidden, _e = run_audit(capsys, repo.path, data_file())
    _s, shown, _e = run_audit(capsys, repo.path, data_file(), "--reveal-paths")

    assert USER not in hidden
    assert "<redacted path 1>" in hidden
    assert f"docs/{USER}-notes.md" in shown


@pytest.mark.integration
def test_a_stale_entry_fails_unless_stale_entries_are_allowed(
    make_repo, data_file, capsys
) -> None:
    repo = make_repo()
    repo.commit({"a.txt": "x\n"}, message="first")
    stale = (
        '[[accepted]]\nkind = "secret-bearing path"\npath = "gone/.env"\n'
        'reason = "r"\nmax_occurrences = 1\n'
    )

    strict, out, _e = run_audit(capsys, repo.path, data_file(accepted=stale))
    lax, out_lax, _e = run_audit(
        capsys, repo.path, data_file(accepted=stale), "--allow-stale"
    )

    assert strict == 1
    assert "stale secret-bearing path gone/.env" in out
    assert lax == 0
    assert "stale (allowed) secret-bearing path gone/.env" in out_lax
    assert summary_of(out_lax).endswith("(partial: stale entries allowed)")


@pytest.mark.integration
def test_the_staged_mode_audits_the_commit_about_to_be_made(
    make_repo, data_file, tmp_path, capsys
) -> None:
    repo = make_repo()
    repo.commit({"a.txt": "x\n"}, message="first")
    repo.write("new.txt", COOKIE + "\n")
    repo.run("add", "new.txt")
    message = tmp_path / "message.txt"
    message.write_text("subject\n\n" + GITLAB + "\n", encoding="utf-8")

    plain, plain_out, _e = run_audit(capsys, repo.path, data_file())
    staged, out, _e = run_audit(
        capsys, repo.path, data_file(), "--staged", "--message", str(message)
    )

    assert plain == 0
    assert "STAGED" not in plain_out
    assert staged == 1
    assert "STAGED token-like text new.txt" in out
    assert "STAGED token-like text (message)" in out
    assert "1 commits" in summary_of(out)


@pytest.mark.integration
def test_a_missing_message_file_is_a_bad_argument(
    make_repo, data_file, tmp_path, capsys
) -> None:
    repo = make_repo()
    repo.commit({"a.txt": "x\n"}, message="first")

    status, _out, err = run_audit(
        capsys,
        repo.path,
        data_file(),
        "--staged",
        "--message",
        str(tmp_path / "none.txt"),
    )

    assert status == 2
    assert "message" in err


@pytest.mark.integration
def test_a_shallow_clone_and_a_partial_clone_are_refused(
    make_repo, folder_repo, data_file, tmp_path, capsys
) -> None:
    source = make_repo()
    source.commit({"a.txt": "1\n"}, message="one")
    source.commit({"a.txt": "2\n"}, message="two")
    holder = folder_repo
    holder.run("clone", "-q", "--depth", "1", f"file://{source.path}", "shallow")
    shallow = tmp_path / "shallow"
    holder.run("clone", "-q", f"file://{source.path}", "partial1")
    holder.run("clone", "-q", f"file://{source.path}", "partial2")
    for name, key, value in (
        ("partial1", "extensions.partialClone", "origin"),
        ("partial2", "remote.origin.promisor", "true"),
    ):
        subprocess.run(  # noqa: S603  # fixed test command
            ["git", "-C", str(tmp_path / name), "config", key, value],  # noqa: S607
            check=True,
        )

    assert (
        source.run("-C", str(shallow), "rev-parse", "--is-shallow-repository").strip()
        == "true"
    )
    codes = [
        run_audit(capsys, path, data_file())
        for path in (shallow, tmp_path / "partial1", tmp_path / "partial2")
    ]

    for status, out, err in codes:
        assert status == 1
        assert out == ""
        assert re.search(r"shallow|partial", err)


@pytest.mark.integration
def test_awkward_paths_are_found_and_shown_escaped(
    make_repo, data_file, capsys
) -> None:
    repo = make_repo()
    repo.commit({"dir with space/.env": "a\n", 'q"uote/.env': "b\n"}, message="first")
    repo.commit({"caf\u00e9/.env": "c\n", "d b/e/.env": "d\n"}, message="second")
    repo.commit({"new\nline/.env": "e\n"}, message="third")

    status, out, _err = run_audit(capsys, repo.path, data_file())

    assert status == 1
    assert "secret-bearing path dir with space/.env" in out
    assert 'secret-bearing path q\\"uote/.env' in out
    assert "secret-bearing path caf\u00e9/.env" in out
    assert "secret-bearing path d b/e/.env" in out
    assert "secret-bearing path new\\nline/.env" in out


@pytest.mark.integration
def test_symlinks_mode_changes_binary_files_and_empty_files_do_not_stop_the_run(
    make_repo, data_file, capsys
) -> None:
    repo = make_repo()
    repo.commit(
        {"run.sh": "echo\n", "empty.txt": "", "b.bin": b"\x00\x01\x02" * 50},
        message="first",
    )
    (repo.path / "link").symlink_to("run.sh")
    (repo.path / "run.sh").chmod(0o755)
    repo.commit(message="link and mode")

    status, out, err = run_audit(capsys, repo.path, data_file())

    assert (status, err) == (0, "")
    assert "2 commits" in summary_of(out)


@pytest.mark.integration
def test_a_repo_path_with_spaces_works(make_repo, data_file, capsys) -> None:
    repo = make_repo("with spaces")
    repo.commit({"a.txt": "x\n"}, message="first")

    status, _out, err = run_audit(capsys, repo.path, data_file())

    assert (status, err) == (0, "")


@pytest.mark.integration
def test_a_folder_that_is_not_a_repository_is_refused(
    tmp_path, data_file, capsys
) -> None:
    status, out, err = run_audit(capsys, tmp_path, data_file())

    assert status == 1
    assert out == ""
    assert "repository" in err


@pytest.mark.integration
@pytest.mark.parametrize("body", ["not toml = =", ""])
def test_an_invalid_or_missing_data_file_gives_exit_two_and_one_line(
    make_repo, tmp_path, capsys, body
) -> None:
    repo = make_repo()
    repo.commit({"a.txt": "x\n"}, message="first")
    path = tmp_path / "bad.toml"
    if body:
        path.write_text(body, encoding="utf-8")

    status, out, err = run_audit(capsys, repo.path, path)

    assert status == 2
    assert out == ""
    assert len(err.strip().splitlines()) == 1


@pytest.mark.integration
def test_the_audit_changes_nothing_and_never_fetches(planted, capsys) -> None:
    repo, data, _secret = planted
    repo.run("remote", "add", "origin", "http://127.0.0.1:9/none.git")
    before = repo.snapshot()
    config_before = (repo.path / ".git" / "config").read_bytes()

    run_audit(capsys, repo.path, data)
    run_audit(capsys, repo.path, data, "--allow-stale")

    assert repo.snapshot() == before
    assert (repo.path / ".git" / "config").read_bytes() == config_before
    assert not (repo.path / ".git" / "FETCH_HEAD").exists()


@pytest.mark.integration
def test_the_hostile_configuration_is_really_read_by_plain_git(make_repo) -> None:
    repo = make_repo()
    repo.commit({"a.txt": "x\n"}, message="first")

    done = subprocess.run(  # noqa: S603  # fixed test command
        ["git", "-C", str(repo.path), "log", "-p", "-1", "--format="],  # noqa: S607
        capture_output=True,
        text=True,
        check=False,
    )

    assert "--- a/" not in done.stdout
    assert "+++ a.txt" in done.stdout or "+++ b/a.txt" not in done.stdout


@pytest.mark.integration
def test_the_module_runs_as_a_script_and_exits_with_the_status(
    make_repo, data_file, monkeypatch, capsys
) -> None:
    repo = make_repo()
    repo.commit({"a.txt": "x\n"}, message="first")
    monkeypatch.delitem(sys.modules, "tools.history_audit")
    monkeypatch.setattr(
        sys,
        "argv",
        ["history_audit", "--repo", str(repo.path), "--data", str(data_file())],
    )

    with pytest.raises(SystemExit) as caught:
        runpy.run_module("tools.history_audit", run_name="__main__")

    assert caught.value.code == 0
    assert "audited HEAD" in capsys.readouterr().out


@pytest.mark.integration
def test_a_ref_straight_to_a_blob_is_a_hard_stop(make_repo, data_file, capsys) -> None:
    repo = make_repo()
    repo.commit({"a.txt": "x\n"}, message="first")
    blob = repo.run("rev-parse", "HEAD:a.txt").strip()
    repo.run("tag", "blob-tag", blob)

    status, out, err = run_audit(capsys, repo.path, data_file())

    assert (status, out) == (1, "")
    assert blob[:12] in err


@pytest.mark.integration
def test_a_staged_run_without_a_message_file_audits_the_staged_files_only(
    make_repo, data_file, capsys
) -> None:
    repo = make_repo()
    repo.commit({"a.txt": "x\n"}, message="first")
    repo.write("b.txt", COOKIE + "\n")
    repo.run("add", "b.txt")

    status, out, _err = run_audit(capsys, repo.path, data_file(), "--staged")

    assert status == 1
    assert "STAGED token-like text b.txt" in out
    assert "(message)" not in out


@pytest.mark.integration
def test_the_data_file_inside_the_repository_may_hold_the_private_terms(
    make_repo, data_file, capsys
) -> None:
    repo = make_repo()
    body = data_file().read_text(encoding="utf-8")
    repo.commit({"audit/own.toml": body, "other.txt": f"{HOST}\n"}, message="first")
    inside = repo.path / "audit" / "own.toml"

    status, out, _err = run_audit(capsys, repo.path, inside)

    assert status == 1
    assert "private term other.txt" in out
    assert "private term audit/own.toml" not in out


@pytest.mark.integration
def test_tags_that_share_an_inner_tag_report_its_message_once(
    make_repo, data_file, capsys
) -> None:
    repo = make_repo()
    repo.commit({"a.txt": "x\n"}, message="first")
    repo.run("tag", "-a", "-m", "inner " + COOKIE, "inner")
    inner = repo.run("rev-parse", "inner").strip()
    repo.run("tag", "-a", "-m", "one", "one", inner)
    repo.run("tag", "-a", "-m", "two", "two", inner)

    _status, out, _err = run_audit(capsys, repo.path, data_file())

    assert (
        out.splitlines().count(f"tag {inner[:12]} token-like text (tag message)") == 1
    )


@pytest.mark.integration
def test_a_token_in_a_binary_file_is_found_and_a_root_commit_is_not_hidden(
    make_repo, data_file, capsys
) -> None:
    repo = make_repo()
    root = repo.commit(
        {"blob.bin": b"\x00\x01" + COOKIE.encode() + b"\x00\x02\n"}, message="root"
    )

    status, out, _err = run_audit(capsys, repo.path, data_file())

    assert status == 1
    assert f"{root} token-like text blob.bin" in out


@pytest.mark.integration
def test_a_file_renamed_to_a_secret_path_is_found(make_repo, data_file, capsys) -> None:
    repo = make_repo()
    repo.commit({"plain.txt": "one\ntwo\nthree\nfour\n"}, message="first")
    repo.run("mv", "plain.txt", ".env")
    renamed = repo.commit(message="rename")

    _status, out, _err = run_audit(capsys, repo.path, data_file())

    assert f"{renamed} secret-bearing path .env" in out


@pytest.mark.integration
def test_a_replacement_ref_does_not_hide_the_real_commit(
    make_repo, data_file, capsys
) -> None:
    repo = make_repo()
    repo.commit({"a.txt": "x\n"}, message="first")
    secret = repo.commit({"b.txt": COOKIE + "\n"}, message="secret")
    repo.run("switch", "-q", "--detach", "HEAD~1")
    clean = repo.commit({"c.txt": "clean\n"}, message="clean")
    repo.run("replace", secret, clean)

    _status, out, _err = run_audit(capsys, repo.path, data_file())

    assert f"{secret} token-like text b.txt" in out


@pytest.mark.integration
def test_the_audit_asks_for_the_isolated_configuration(
    make_repo, data_file, monkeypatch, capsys
) -> None:
    repo = make_repo()
    repo.commit({"a.txt": "x\n"}, message="first")
    seen: list[bool] = []
    real = audit.session_snapshot.stream_git

    def spy(repo: Path, args: list[str], *, isolate_config: bool = False):
        seen.append(isolate_config)
        return real(repo=repo, args=args, isolate_config=isolate_config)

    monkeypatch.setattr(audit.session_snapshot, "stream_git", spy)

    run_audit(capsys, repo.path, data_file(), "--staged")

    assert seen == [True, True]


@pytest.mark.integration
def test_a_nul_byte_in_the_staged_message_does_not_hide_a_token_after_it(
    make_repo, data_file, tmp_path, capsys
) -> None:
    repo = make_repo()
    repo.commit({"a.txt": "x\n"}, message="first")
    repo.write("b.txt", "y\n")
    repo.run("add", "b.txt")
    message = tmp_path / "message.txt"
    message.write_bytes(b"fine\x00 " + COOKIE.encode() + b"\n")

    _status, out, _err = run_audit(
        capsys, repo.path, data_file(), "--staged", "--message", str(message)
    )

    assert "STAGED token-like text (message)" in out
