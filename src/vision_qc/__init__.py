"""Vision QC Inspector package."""

from .image import GrayImage, load_pgm, save_pgm
from .inspector import InspectionConfig, InspectionResult, inspect_batch, inspect_file, inspect_image
from .synthetic import DEFECT_TYPES, generate_dataset, generate_part

__all__ = [
    "DEFECT_TYPES",
    "GrayImage",
    "InspectionConfig",
    "InspectionResult",
    "generate_dataset",
    "generate_part",
    "inspect_batch",
    "inspect_file",
    "inspect_image",
    "load_pgm",
    "save_pgm",
]

__version__ = "0.1.0"
