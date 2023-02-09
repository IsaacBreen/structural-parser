# setup.py
from __future__ import annotations

from setuptools import Extension
from setuptools import find_packages
from setuptools import setup

ext = Extension(
    name="structural_parser.fbs",
    # 'mypackage.mymodule'
    sources=["structural_parser/lib/fbs.c"],
    # list of source files (to compile)
    include_dirs=["structural_parser/lib"],
    # list of directories to search for C/C++ header files (in Unix form for portability)
    py_limited_api=True
    # opt-in flag for the usage of Python's limited API <python:c-api/stable>.
)

setup_args = dict(
    packages=find_packages(where="structural_parser"),  # list
    package_dir={"": "structural_parser"},  # mapping
    ext_modules=[ext],  # list
    # scripts         = ["examples/fbs_test.py"]          # list
)

setup(**setup_args)
