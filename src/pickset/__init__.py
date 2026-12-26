import logging
from importlib.metadata import version

__version__ = version("pickset")

logging.getLogger("pickset").addHandler(logging.NullHandler())
