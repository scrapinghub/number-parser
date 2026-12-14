#!/usr/bin/env python

from pathlib import Path

from setuptools import find_packages, setup

version = (Path(__file__).parent / "number_parser/VERSION").read_text("ascii").strip()


setup(
    name="number-parser",
    version=version,
    description="parse numbers written in natural language",
    long_description=Path("README.rst").read_text(encoding="utf8")
    + "\n\n"
    + Path("CHANGES.rst").read_text(),
    author="Arnav Kapoor",
    author_email="arnavk805@gmail.com",
    url="https://github.com/scrapinghub/number-parser/",
    packages=find_packages(exclude=["tests"]),
    include_package_data=True,
    install_requires=[
        "attrs >= 17.3.0",
    ],
    zip_safe=False,
    classifiers=[
        "Development Status :: 5 - Production/Stable",
        "Intended Audience :: Developers",
        "License :: OSI Approved :: BSD License",
        "Natural Language :: English",
        "Operating System :: OS Independent",
        "Programming Language :: Python :: 3",
        "Programming Language :: Python :: 3.9",
        "Programming Language :: Python :: 3.10",
        "Programming Language :: Python :: 3.11",
        "Programming Language :: Python :: 3.12",
        "Programming Language :: Python :: 3.13",
        "Programming Language :: Python :: 3.14",
        "Programming Language :: Python :: 3.15",
    ],
)
