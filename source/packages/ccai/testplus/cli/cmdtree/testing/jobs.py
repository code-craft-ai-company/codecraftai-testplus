"""
    .. module:: jobs
    :platform: Darwin, Linux, Unix, Windows
    :synopsis: CLI commands for listing, showing and running TestPlus jobs.

    .. moduleauthor:: Myron Walker <myron.walker@gmail.com>
"""

__author__ = "Myron Walker"
__copyright__ = "Copyright 2025, Code Craft AI LLC"
__credits__ = []

import os
import sys

import click

from ccai.xmodules.xlogging.levels import LOG_LEVEL_NAMES
from ccai.xmodules.xlogging.enhancedloggers import getEnhancedLogger

@click.group("jobs", help="Contains commands for working with test jobs.")
def group_testplus_testing_jobs():
    """
        CLI command group for interacting with TestPlus jobs.

        :returns: ``None``
    """

    return

HELP_ROOT = "The root directory to use when scanning for tests."
HELP_JOB = "The identifier of the job to run."
HELP_FILTER = "Add a job filter expression."
HELP_OUTPUT = "The output directory where results and artifacts are collected."
HELP_START = r"A time stamp to associate with the start of the run. Example: 2020-10-17T15:30:11.989120  Bash: date +%Y-%m-%dT%H:%M:%S.%N"
HELP_BRANCH = "The name of the branch to associate with the test run results."
HELP_BUILD = "The name of the build to associate with the test run results."
HELP_FLAVOR = "The name of the flavor to associate with the test run results."
HELP_CONSOLE_LOG_LEVEL = "The logging level for console output."
HELP_FILE_LOG_LEVEL = "The logging level for logfile output."
HELP_DEBUG = "Output debug information to the console."

@click.command("list")
@click.option("--root", default=".", type=str, help=HELP_ROOT)
@click.option("--filter", "-f", required=False, help=HELP_FILTER)
@click.option("--debug", default=False, type=bool, help=HELP_DEBUG)
def command_testing_jobs_list(root, filter, debug):
    """
        Lists available TestPlus jobs.

        :param root: Root directory used when scanning for jobs.
        :param filter: Optional job filter expression.
        :param debug: Whether to emit debug output.

        :returns: ``None``
    """

    click.echo("The 'jobs list' command is not yet implemented.", err=True)

    return

@click.command("show")
@click.option("--root", default=".", type=str, help=HELP_ROOT)
@click.option("--job", "-j", required=True, help=HELP_JOB)
@click.option("--debug", default=False, type=bool, help=HELP_DEBUG)
def command_testplus_testing_jobs_show(root, job, debug):
    """
        Displays information about a specific TestPlus job.

        :param root: Root directory used when scanning for jobs.
        :param job: The identifier of the job to show.
        :param debug: Whether to emit debug output.

        :returns: ``None``
    """

    click.echo("The 'jobs show' command is not yet implemented.", err=True)

    return

@click.command("run")
@click.option("--root", default=".", type=str, help=HELP_ROOT)
@click.option("--job", "-j", required=True, help=HELP_JOB)
@click.option("--output", "-o", required=False, help=HELP_OUTPUT)
@click.option("--start", default=None, required=False, help=HELP_START)
@click.option("--branch", default=None, required=False, help=HELP_BRANCH)
@click.option("--build", default=None, required=False, help=HELP_BUILD)
@click.option("--flavor", default=None, required=False, help=HELP_FLAVOR)
@click.option("--console-level", default=None, required=False, type=click.Choice(LOG_LEVEL_NAMES, case_sensitive=False), help=HELP_CONSOLE_LOG_LEVEL)
@click.option("--logfile-level", default=None, required=False, type=click.Choice(LOG_LEVEL_NAMES, case_sensitive=False), help=HELP_FILE_LOG_LEVEL)
def command_testplus_testing_jobs_run(root, job, output, start, branch, build, flavor, console_level, logfile_level):
    """
        Executes a specified TestPlus job.

        :param root: Root directory used when scanning for tests.
        :param job: Fully qualified job identifier.
        :param output: Directory for test results.
        :param start: Time stamp to associate with the start of the run.
        :param branch: Branch name to associate with the results.
        :param build: Build name to associate with the results.
        :param flavor: Build flavor to associate with the results.
        :param console_level: Logging level for console output.
        :param logfile_level: Logging level for logfile output.

        :returns: ``None``
    """

    # pylint: disable=unused-import,import-outside-toplevel

    # We do the imports of the automation framework code inside the action functions because
    # we don't want to startup loggin and the processing of inputs and environment variables
    # until we have entered an action method.  Thats way we know how to setup the environment.

    # IMPORTANT: We need to load the context first because it will trigger the loading
    # of the default user configuration

    from ccai.xmodules.ximport import import_by_name
    from ccai.xmodules.xpython import prepend_python_path

    # STEP 1 - Initialize the Runtime (Performed by the root command)

    # STEP 2 - Resolve the configuration variables (Performed by the root command)

    from ccai.runtime.optionoverrides import AM_RUNTIME_OPTION_OVERRIDES

    from ccai.testplus.cli.cmdtree.testing.options import parse_start_option

    # STEP 3 - Apply any 'Configuration' related option overrides (this command has none)

    # STEP 4 - Resolve the Configuration Maps (which maps are used comes from the configuration)
    from ccai.configuration.configurationmaps import resolve_configuration_maps
    resolve_configuration_maps()

    # STEP 5 - The application of the remaining options must happen after we have resolved configuration
    # maps because some of those settings will get overridden by the options.  So the runtime
    # needs to be loaded and set first before we apply runtime options

    if branch is not None:
        AM_RUNTIME_OPTION_OVERRIDES.override_build_branch(branch)

    if build is not None:
        AM_RUNTIME_OPTION_OVERRIDES.override_build_name(build)

    if flavor is not None:
        AM_RUNTIME_OPTION_OVERRIDES.override_build_flavor(flavor)

    if console_level is not None:
        AM_RUNTIME_OPTION_OVERRIDES.override_loglevel_console(console_level)

    if logfile_level is not None:
        AM_RUNTIME_OPTION_OVERRIDES.override_loglevel_file(logfile_level)

    if output is not None:
        AM_RUNTIME_OPTION_OVERRIDES.override_output_directory(output)

    if start is not None:
        AM_RUNTIME_OPTION_OVERRIDES.override_starttime(parse_start_option(start))

    # STEP 6 - Initialize the Results Output (performed below, after the root is validated; the process
    # is activated as a test run by 'initialize_testplus_results', so it must not be activated here)

    # STEP 7 - Create and kick off the job


    test_root = os.path.abspath(os.path.expandvars(os.path.expanduser(root)))
    if not os.path.isdir(test_root):
        errmsg = "The specified root folder does not exist. root=%s" % root
        if test_root != root:
            errmsg += " expanded=%s" % test_root
        raise click.BadParameter(errmsg, param_hint="--root")

    # Make sure we extend PATH to include the test root
    prepend_python_path(test_root)

    # Activation of the runtime happens when we initialize test results
    from ccai.testplus.initialize import initialize_testplus_results
    initialize_testplus_results()

    logger = getEnhancedLogger()

    tpmod = sys.modules["ccai.testplus"]
    tpmod.logger = logger

    from ccai.thisapp.wellknown import ConfiguredSuperFactorySingleton
    from ccai.testbase.factoryprotocols import TestBaseFactoryProtocol

    # At this point in the code, we either lookup an existing test job or we create a test job
    # from the includes, excludes or test_module
    sfactory = ConfiguredSuperFactorySingleton()
    TestJobType = sfactory.get_override_types_by_order(TestBaseFactoryProtocol.get_testbase_default_job_type)

    if job is not None:
        job_parts = job.split("@")
        if len(job_parts) != 2:
            errmsg = "A --job parameter must be of the form 'package.module@JobClass'"
            raise click.UsageError(errmsg)

        job_package, job_class = job_parts

        try:
            job_mod = import_by_name(job_package)
        except ImportError as imperr:
            errmsg = "Failure while importing job package %r"  % job_package
            raise click.BadParameter(errmsg, param_hint="--job") from imperr

        if not hasattr(job_mod, job_class):
            errmsg = "The job package %r does not have a job type %r." % (job_package, job_class)
            raise click.BadParameter(errmsg, param_hint="--job")

        TestJobType = getattr(job_mod, job_class)

    result_code = 0
    with TestJobType(logger, test_root) as tjob:
        result_code = tjob.execute()

    sys.exit(result_code)

    return

group_testplus_testing_jobs.add_command(command_testing_jobs_list)
group_testplus_testing_jobs.add_command(command_testplus_testing_jobs_show)
group_testplus_testing_jobs.add_command(command_testplus_testing_jobs_run)
