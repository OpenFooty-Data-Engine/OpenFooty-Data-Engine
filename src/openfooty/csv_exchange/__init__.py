"""Legacy ANDE CSV exchange: export research batches and import AI submissions.

Deprecated for new work in favour of the authenticated direct interface
(``openfooty chatgpt-data``). This adapter remains for backward compatibility
with existing ANDE packages and historical submissions. It never writes
canonical datasets; imported rows become completion candidates and must pass
the same evidence and promotion gates as every other observation.
"""

from .package import PackageError, export_batch, read_package
from .submission import import_submission

__all__ = ["PackageError", "export_batch", "read_package", "import_submission"]
