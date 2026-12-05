"""UTF-8 JSON streams even when a terminal defaults to a legacy code page."""
import sys


def utf8_output():
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, 'reconfigure'):
            stream.reconfigure(encoding='utf-8')
