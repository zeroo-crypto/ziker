"""
ZEROo Local Document Agent — One PDF operation at a time

Requests run in several threads so the application keeps answering (B14), but PyMuPDF is not thread-safe.
"""

import functools
import threading

pdf_lock = threading.RLock()


def one_at_a_time(function):
    @functools.wraps(function)
    def run(*args, **kwargs):
        with pdf_lock:
            return function(*args, **kwargs)
    return run
