"""ANDE CSV exchange: export research batches and import AI submissions.

This package is an adapter over the existing completion pipeline. It never
writes canonical datasets; imported rows become completion candidates and must
pass the same evidence and promotion gates as every other observation.
"""

from .package import PackageError, export_batch, read_package
from .submission import import_submission

__all__ = ["PackageError", "export_batch", "read_package", "import_submission"]
