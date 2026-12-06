"""
    .. module:: test_activation_paths
    :platform: Darwin, Linux, Unix, Windows
    :synopsis: Regression tests that drive ``testplus testing run``, ``testplus testing jobs run`` and
               :func:`distributed_test_entrypoint` through the REAL persona and activation path
               (MYT-131, MYT-132, MYT-512).

    The other single-host tests patch ``activate_profile_job`` and ``initialize_testplus_results``,
    which hid a double activation that crashed every real use.  The persona and the activation
    profile are process-wide state, so each scenario here runs in a fresh interpreter with HOME
    pointed at a temporary directory; results land there and are removed afterwards.

    .. moduleauthor:: Myron Walker <myron.walker@gmail.com>
"""

__author__ = "Myron Walker"
__copyright__ = "Copyright 2026, Code Craft AI LLC"
__credits__ = []


import os
import shutil
import subprocess
import sys
import tempfile
import textwrap

from typing import List, Tuple


MULTIPLE_ACTIVATION = "activate multiple environment activation profiles"

START_EXAMPLE = "2020-10-17T15:30:11.989120"
START_EXAMPLE_FOLDER = "2020-10-17T153011.989120"

NAMED_JOB_IDENTIFIER = "ccai.tests.testplus.singlehost.fakes@NamedStubJob"

CLI_SNIPPET = """
    import sys
    from click.testing import CliRunner
    from ccai.testplus.cli.testplus_command import testplus_root_command
    result = CliRunner().invoke(testplus_root_command, sys.argv[1:])
    print("EXIT", result.exit_code)
    print("EXC", repr(result.exception))
    print(result.output)
"""


def _run_fresh(snippet: str, *args: str) -> Tuple[int, str, List[str]]:
    """
        Runs ``snippet`` in a new interpreter with HOME set to a temporary directory that is
        removed afterwards.

        :param snippet: The python source to run.
        :param args: The arguments made available to the snippet as ``sys.argv[1:]``.

        :returns: A tuple of (returncode, combined output, names of the result folders created).
    """
    home = tempfile.mkdtemp(prefix="testplus-home-")
    try:
        env = {
            "PATH": os.environ.get("PATH", os.defpath),
            "HOME": home,
            "USERPROFILE": home,
            "PYTHONPATH": os.pathsep.join(p for p in sys.path if p),
            "PYTHONDONTWRITEBYTECODE": "1",
        }
        if "SYSTEMROOT" in os.environ:
            env["SYSTEMROOT"] = os.environ["SYSTEMROOT"]

        proc = subprocess.run([sys.executable, "-B", "-c", textwrap.dedent(snippet), *args],
                              cwd=home, env=env, capture_output=True, text=True, timeout=300, check=False)

        results = os.path.join(home, "ccai", "results", "testresults")
        result_names = sorted(os.listdir(results)) if os.path.isdir(results) else []
    finally:
        shutil.rmtree(home, ignore_errors=True)

    rtnval = (proc.returncode, proc.stdout + proc.stderr, result_names)
    return rtnval


def test_jobs_run_activates_the_profile_once() -> None:
    """
        MYT-131: ``testplus testing jobs run`` must not activate the job profile twice; with an
        unimportable job package it reaches the ``--job`` validation (click usage error, exit 2).
    """
    root = tempfile.mkdtemp(prefix="testplus-root-")
    try:
        _code, output, _names = _run_fresh(CLI_SNIPPET, "testing", "jobs", "run", "--root", root,
                                           "--job", "no_such_package_myt131@NoJob")
    finally:
        shutil.rmtree(root, ignore_errors=True)

    assert MULTIPLE_ACTIVATION not in output, output
    assert "EXIT 2" in output, output
    return


def test_jobs_run_applies_the_start_option_and_runs_the_job() -> None:
    """
        MYT-131: ``testplus testing jobs run`` applies ``--start`` before results are initialised
        (the results folder is named after it) and runs the named job to its exit code.
    """
    root = tempfile.mkdtemp(prefix="testplus-root-")
    try:
        _code, output, names = _run_fresh(CLI_SNIPPET, "testing", "jobs", "run", "--root", root,
                                          "--job", NAMED_JOB_IDENTIFIER, "--start", START_EXAMPLE)
    finally:
        shutil.rmtree(root, ignore_errors=True)

    assert MULTIPLE_ACTIVATION not in output, output
    assert "EXIT 4" in output, output
    assert START_EXAMPLE_FOLDER in names, (names, output)
    return


def test_run_start_option_is_parsed() -> None:
    """
        MYT-512: ``testplus testing run --start <help-text example>`` parses the time stamp: no
        AttributeError, and the results folder is named after the given start time.
    """
    root = tempfile.mkdtemp(prefix="testplus-root-")
    try:
        _code, output, names = _run_fresh(CLI_SNIPPET, "testing", "run", "--root", root,
                                          "--start", START_EXAMPLE)
    finally:
        shutil.rmtree(root, ignore_errors=True)

    assert "strftime" not in output, output
    assert START_EXAMPLE_FOLDER in names, (names, output)
    return


def test_run_start_option_accepts_nanoseconds() -> None:
    """
        MYT-512: the help text's ``date +...%N`` produces nine fractional digits; they are
        truncated to microseconds rather than rejected.
    """
    root = tempfile.mkdtemp(prefix="testplus-root-")
    try:
        _code, output, names = _run_fresh(CLI_SNIPPET, "testing", "run", "--root", root,
                                          "--start", START_EXAMPLE + "123")
    finally:
        shutil.rmtree(root, ignore_errors=True)

    assert START_EXAMPLE_FOLDER in names, (names, output)
    return


def test_run_rejects_an_unparseable_start() -> None:
    """
        MYT-512: an unparseable ``--start`` is a click usage error (exit 2), not a traceback.
    """
    root = tempfile.mkdtemp(prefix="testplus-root-")
    try:
        _code, output, _names = _run_fresh(CLI_SNIPPET, "testing", "run", "--root", root,
                                           "--start", "not-a-time")
    finally:
        shutil.rmtree(root, ignore_errors=True)

    assert "EXIT 2" in output, output
    assert "--start" in output, output
    return


def test_entrypoints_import_without_persona() -> None:
    """
        MYT-132: importing the entry point in a fresh process (no persona yet) works; the
        documented use is ``distributed_test_entrypoint()`` at the bottom of a test file.
    """
    code, output, _names = _run_fresh("""
        from ccai.testplus.entrypoints import distributed_test_entrypoint
        print("IMPORT-OK")
    """)

    assert code == 0 and "IMPORT-OK" in output, output
    return


def test_entrypoint_activates_the_profile_once() -> None:
    """
        MYT-132: ``distributed_test_entrypoint()`` does not raise the multiple-activation error,
        and ``--console-level`` given on its command line is applied before logging starts.
    """
    code, output, _names = _run_fresh("""
        import sys
        from ccai.thisapp.runtimevariables import RuntimeVariables
        from ccai.testplus import initialize
        from ccai.testplus.entrypoints import distributed_test_entrypoint

        def results_then_report():
            initialize_results()
            print("CONSOLE-LEVEL", RuntimeVariables.AM_LOG_LEVEL_CONSOLE)
            raise SystemExit(0)

        initialize_results = initialize.initialize_testplus_results
        initialize.initialize_testplus_results = results_then_report

        sys.argv = ["myt132", "--console-level", "ERROR"]
        distributed_test_entrypoint()
    """)

    assert MULTIPLE_ACTIVATION not in output, output
    assert code == 0, output
    assert "CONSOLE-LEVEL ERROR" in output, output
    return
