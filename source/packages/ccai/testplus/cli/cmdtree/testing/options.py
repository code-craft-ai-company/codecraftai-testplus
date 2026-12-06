"""
    .. module:: options
    :platform: Darwin, Linux, Unix, Windows
    :synopsis: Helpers shared by the ``testplus testing`` commands for converting option values.

    .. moduleauthor:: Myron Walker <myron.walker@gmail.com>
"""

__author__ = "Myron Walker"
__copyright__ = "Copyright 2026, Code Craft AI LLC"
__credits__ = []


import os
import re

from datetime import datetime

import click

from ccai.xmodules.xdatetime import DATETIME_FORMAT_FILESYSTEM, DATETIME_FORMAT_TIMESTAMP, parse_datetime


START_FORMATS = [DATETIME_FORMAT_TIMESTAMP, DATETIME_FORMAT_FILESYSTEM]

# 'date +%N' produces nanoseconds (9 digits) but '%f' only accepts up to 6 fractional digits.
REGEX_EXCESS_FRACTION = re.compile(r"^(.*\.[0-9]{6})[0-9]+$")


def parse_start_option(start: str) -> datetime:
    """
        Parses the value of the '--start' option into a :class:`datetime`.  The value is parsed with the same
        timestamp and filesystem formats that are used to resolve the 'AM_STARTTIME' runtime variable.  Fractional
        seconds beyond microseconds (as produced by ``date +%N``) are truncated to microseconds.

        :param start: The time stamp string passed to the '--start' option.

        :returns: The start time as a :class:`datetime`.
        :raises: click.BadParameter
    """

    starttime = None

    candidate = start.strip()
    mobj = REGEX_EXCESS_FRACTION.match(candidate)
    if mobj is not None:
        candidate = mobj.group(1)

    for start_format in START_FORMATS:
        try:
            starttime = parse_datetime(candidate, datetime_format=start_format)
            break
        except ValueError:
            continue

    if starttime is None:
        err_msg_lines = [
            "The '--start' option value is not a valid time stamp.",
            f"    VALUE: {start}",
            "EXPECTED FORMATS:",
        ]
        for start_format in START_FORMATS:
            err_msg_lines.append(f"    {start_format}")
        errmsg = os.linesep.join(err_msg_lines)
        raise click.BadParameter(errmsg, param_hint="'--start'")

    return starttime
