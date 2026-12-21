"""PropConfidence (PA-Confidence): portable valuation + measured confidence band.

Lift this folder anywhere: `from propconfidence import PropConfidence`
then `model = PropConfidence.load(); model.predict({...})`.
No hard-coded paths: artifact/config resolve relative to the package root,
overridable by env PROPCONFIDENCE_HOME or explicit paths.
"""
from .model import PropConfidence, PropConfidence8Societies2026

__all__ = ["PropConfidence", "PropConfidence8Societies2026"]
__version__ = "0.1.0"
