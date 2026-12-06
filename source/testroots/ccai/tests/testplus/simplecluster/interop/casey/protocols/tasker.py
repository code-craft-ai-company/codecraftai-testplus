
__author__ = "Myron Walker"
__copyright__ = "Copyright 2025, Code Craft AI LLC"
__credits__ = []


from typing import Generator, List

import os
import tempfile
import time
import zipfile

from ccai import testplus


from ccai.thisapp.paths import get_path_for_output

from ccai.testbase.results.model.taskingresult import TaskingResult
from ccai.testbase.sequencing.testsequencer import TestSequencer

from ccai.errors.exceptions import SkipError

# The tasker lives in codecraftai-interop-ext-tasker, which depends on testplus and so cannot be a
# testplus dependency: without it installed this cluster test module still imports (for test
# discovery) and its resource factory skips.
try:
    from ccai.interop.protocols.tasker.taskernode import TaskerClientNode
    from ccai.interop.protocols.tasker.taskercontroller import ClientTaskerController
    from ccai.interop.protocols.tasker.taskingadapter import TaskingAdapter

    from ccai.interop.protocols.tasker.examples.helloworldtasking import HelloWorldTasking
    TASKER_IMPORT_ERROR = None
except ModuleNotFoundError as tasker_import_error:
    TASKER_IMPORT_ERROR = tasker_import_error

    class TaskerClientNode:  # pylint: disable=too-few-public-methods
        """Placeholder so the annotations below resolve; the resource factory skips."""

    class TaskingAdapter:  # pylint: disable=too-few-public-methods
        """Placeholder so the annotations below resolve; the resource factory skips."""

    ClientTaskerController = None
    HelloWorldTasking = None

from ccai.landscaping.landscape import Landscape
from ccai.landscaping.includefilters import IncludeDeviceByDeviceType
from ccai.landscaping.clients.linux.linuxclient import LinuxClient


@testplus.register.resource_factory()
def create_tasking_adapter(sequencer: TestSequencer, lscape: Landscape, constraints={}) -> Generator[LinuxClient, None, None]:
    
    if TASKER_IMPORT_ERROR is not None:
        raise SkipError("codecraftai-interop-ext-tasker is not installed: {}".format(TASKER_IMPORT_ERROR))

    lcl_output_dir = get_path_for_output()

    lcl_taskings_dir = os.path.join(lcl_output_dir, "taskings")
    lcl_output_basename = os.path.basename(lcl_output_dir)

    rmt_output_dir = os.path.join("~/mjr/results/testresults", lcl_output_basename)
    rmt_tasking_dir = os.path.join("~/mjr/results/testresults", lcl_output_basename, "taskings")

    includes = [IncludeDeviceByDeviceType("network/client-linux")]

    client_list = lscape.get_devices(include_filters=includes)

    tcontroller = ClientTaskerController()

    tcontroller.start_tasker_network(client_list, output_directory=rmt_output_dir)

    tadapter = TaskingAdapter(tcontroller, sequencer)

    yield tadapter

    tcontroller.stop_tasker_network()

    zip_contexts = []

    tasker_nodes = tcontroller.tasker_nodes

    tnode: TaskerClientNode

    for nidx, tnode in enumerate(tasker_nodes):
        zfile = f"tasking-results-{nidx}.zip"
        zip_contexts.append((tnode, zfile))
    
    for tnode, zfile in zip_contexts:
        lcl_archive_file = tempfile.mktemp(suffix=".zip", prefix="taskings-archive-")
        
        archive_basename = os.path.basename(lcl_archive_file)
        rmt_archive_file = tnode.archive_folder(folder_to_archive=rmt_tasking_dir, dest_folder="~/archives", archive_name=archive_basename)

        client: LinuxClient = tnode.client

        client.ssh.file_pull(rmt_archive_file, lcl_archive_file)

        if not os.path.exists(lcl_taskings_dir):
            os.makedirs(lcl_taskings_dir)

        with zipfile.ZipFile(lcl_archive_file, 'r') as zipf:
            zipf.extractall(lcl_taskings_dir)


@testplus.attach.parameter(create_tasking_adapter, identifier="tadapter")
def test_tasker_say_hello(tadapter: TaskingAdapter):

    with tadapter.create_tasking_group_scope("Hello Group") as hgrp:

        hgrp.execute_tasking(tasking=HelloWorldTasking, message="Hello World", iterations=100)

        time.sleep(5)

        for prom in hgrp.promises:
            prom.call_tasking_method("log_message", "Special Message")

        results: List[TaskingResult] = hgrp.wait_for_tasking_results()
        testplus.verify_tasking_results(results, "The specified taskings did not complete successfully.", hgrp.name)

    return
