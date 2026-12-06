"""
    .. module:: entrypoints
    :platform: Darwin, Linux, Unix, Windows
    :synopsis: A set of standaridized entry point functions that provide standardized test environment
    startup and test run commencement utilizing the :class:`ccai.testbase.testsequencer.TestSequencer`
    object.

    .. moduleauthor:: Myron Walker <myron.walker@gmail.com>
"""

__author__ = "Myron Walker"
__copyright__ = "Copyright 2025, Code Craft AI LLC"
__credits__ = []


from typing import TYPE_CHECKING, Optional, Type

import argparse
import inspect

import os
import sys

from ccai.xmodules.xlogging.levels import LOG_LEVEL_NAMES
from ccai.xmodules.ximport import import_by_name
from ccai.xmodules.xlogging.enhancedloggers import getEnhancedLogger

from ccai.thisapp.wellknown import ThisApplicationSingleton

from ccai.thisapp.paths import get_path_for_testresults

from ccai.testbase.injection.injectionregistry import InjectionRegistry
from ccai.testbase.utilities import find_testmodule_root, find_testmodule_fullname

# NOTE: 'ccai.testplus.distributedtestjob' must not be imported at module level.  Its import chain reaches the
# landscaping 'Landscape' class, whose class body needs the application persona, and a test module imports this
# module before 'distributed_test_entrypoint' has established the persona.
if TYPE_CHECKING:
    from ccai.testplus.distributedtestjob import DistributedTestJob


def distributed_test_entrypoint(job_type: Optional[Type["DistributedTestJob"]] = None):
    """
        This is the generic test entry point for test modules.  It provides a standardized set of
        commanline parameters that can be used to run test files as scripts.

        :param job_type: The derived 'DistributedTestJob' type that is used to provide configuration information and
        is used to execute the tests associated with this entrypoint.  When ``None`` (the default),
        :class:`ccai.testplus.distributedtestjob.DefaultDistributedTestJob` is used.

        .. note::
        The `distributed_test_entrypoint` is a useful tool to place at the bottom of test files to allow them to easily
        be run for debugging purposes.

    """
    from ccai.testplus.initialize import initialize_testplus_runtime, initialize_testplus_results
    initialize_testplus_runtime()

    if job_type is None:
        from ccai.testplus.distributedtestjob import DefaultDistributedTestJob
        job_type = DefaultDistributedTestJob

    base_parser = argparse.ArgumentParser()

    base_parser.add_argument("-i", "--include", dest="includes", action="append", default=[], help="Add an include search statement.")
    base_parser.add_argument("-x", "--exclude", dest="excludes", action="append", default=[], help="Add an exclude filter statement.")
    base_parser.add_argument("--console-level", dest="consolelevel", action="store", default=None, choices=LOG_LEVEL_NAMES, help="The logging level for console output.")
    base_parser.add_argument("--logfile-level", dest="logfilelevel", action="store", default=None, choices=LOG_LEVEL_NAMES, help="The logging level for logfile output.")

    # The arguments are parsed before logging is activated so the log levels given on the command line apply.
    args = base_parser.parse_args()

    from ccai.runtime.optionoverrides import AM_RUNTIME_OPTION_OVERRIDES

    # Test job types that inherit from 'DistributedTestJob' can set the requires_credentials, requires_landscape, requires_topology,
    # and requires_runtime to indicate that the test framework must load the appropriate configuration maps.
    from ccai.configuration.configurationmaps import resolve_configuration_maps
    resolve_configuration_maps(use_credentials=job_type.requires_credentials, use_landscape=job_type.requires_landscape,
                               use_runtime=job_type.requires_runtime, use_topology=job_type.requires_topology)

    if args.consolelevel is not None:
        AM_RUNTIME_OPTION_OVERRIDES.override_loglevel_console(args.consolelevel)

    if args.logfilelevel is not None:
        AM_RUNTIME_OPTION_OVERRIDES.override_loglevel_file(args.logfilelevel)

    # Initialize test results and also logging; this activates the process as a test run, so the
    # profile must not be activated anywhere else.
    initialize_testplus_results()

    logger = getEnhancedLogger()

    # We must exit with a result code, initialize it to 0 here
    result_code = 0

    test_module = sys.modules["__main__"]

    this_app = ThisApplicationSingleton()
    env = this_app.context.lookup("/environment")

    # Set the jobtype
    env["jobtype"] = "testrun"

    test_results_dir = get_path_for_testresults()
    if not os.path.exists(test_results_dir):
        os.makedirs(test_results_dir)
    env["output_directory"] = test_results_dir

    tpmod = sys.modules["ccai.testbase"]
    tpmod.logger = logger

    testroot = find_testmodule_root(test_module)
    module_fullname = find_testmodule_fullname(test_module, testroot=testroot)

    module_lastdot = module_fullname.rfind('.')
    if module_lastdot > -1:
        # We need to import every module up to the test module
        parent_module_name = module_fullname[:module_lastdot]
        import_by_name(parent_module_name)

    # Copy the test module to the name of the module_fullname name so the loader won't reload it
    sys.modules[module_fullname] = test_module

    if test_module.__name__ == "__main__":
        test_module.__name__ = module_fullname

        # Re-map the object classes from the module over to the module name we just registered the test
        # module under.
        test_class_coll = inspect.getmembers(test_module, inspect.isclass)
        for testclass_name, testclass_obj in test_class_coll:
            tcobj_module_name = testclass_obj.__module__
            if tcobj_module_name == "__main__":
                testclass_obj.__module__ = module_fullname

        # Re-map the object function objects from the module over to the module name we just registered
        # the test module under.
        test_func_coll = inspect.getmembers(test_module, inspect.isfunction)
        for testfunc_name, testfunc_obj in test_func_coll:
            tfobj_module_name = testfunc_obj.__module__
            if tfobj_module_name == "__main__":
                testfunc_obj.__module__ = module_fullname

        resource_registry = InjectionRegistry()
        resource_registry.rename_resource_origins_from_main(module_fullname)

    includes = args.includes
    excludes = args.excludes
    if len(includes) == 0:
        includes.append("*")

    with job_type(logger, testroot, includes=includes, excludes=excludes, test_module=test_module) as tjob:
        result_code = tjob.execute()

    sys.exit(result_code)
