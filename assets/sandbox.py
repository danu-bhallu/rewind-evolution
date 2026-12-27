"""Runs one submitted fix in its own process.

It is only ever given the inputs. The expected answers stay with the scorer, so
a fix cannot look them up or fake a pass. File, network and process access are
switched off before the fix runs. This stops cheating and accidents; it is not a
security wall against determined malware.
"""
import json
import os
import sys

# Loaded up front, because nothing can be read from disk once the fix is running.
import _strptime, abc, bisect, calendar, collections, copy, dataclasses, datetime  # noqa: E401,F401
import decimal, enum, fractions, functools, heapq, itertools, math, operator  # noqa: E401,F401
import random, re, statistics, string, textwrap, time, typing  # noqa: E401,F401

BLOCKED = ("open", "os.", "subprocess.", "socket.", "ctypes.", "shutil.", "winreg.",
           "_winapi.", "msvcrt.", "tempfile.", "glob.", "pathlib.")
MAX_ANSWER = 200_000


def guard(event, _args):
    if event.startswith(BLOCKED):
        raise PermissionError("Fixes can't use files, the network or other programs.")


def describe(error):
    return {"error": type(error).__name__, "message": str(error)[:200]}


def main():
    job = json.loads(sys.stdin.buffer.read())
    answers_to = os.dup(1)
    quiet = os.open(os.devnull, os.O_WRONLY)
    os.dup2(quiet, 1)
    os.dup2(quiet, 2)
    write, dumps = os.write, json.dumps

    sys.addaudithook(guard)
    results = []
    try:
        space = {"__name__": "fix"}
        exec(compile(job["code"], "fix.py", "exec"), space)
        function = space[job["function"]]
    except BaseException as error:
        if isinstance(error, KeyError):
            error = NameError(f"The function {job['function']} is missing.")
        results = [describe(error)] * len(job["inputs"])
    else:
        for args in job["inputs"]:
            try:
                value = function(*args)
                text = dumps({"value": value, "inputs": args}, allow_nan=False)
                if len(text) > MAX_ANSWER:
                    raise ValueError("The answer was far too long.")
                results.append(json.loads(text))
            except BaseException as error:
                results.append(describe(error))
    data = dumps(results).encode()
    while data:
        data = data[write(answers_to, data):]


if __name__ == "__main__":
    main()
