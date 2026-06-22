"""
bimrepair.detectors.base
========================

Abstract base class and data structures for fault detection.
"""

from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from enum import Enum
from typing import List, Optional


class FaultSeverity(Enum):
    """Severity levels for faults."""
    HIGH = "HIGH"
    MEDIUM = "MEDIUM"
    LOW = "LOW"


class FaultType(Enum):
    """Types of faults that can be detected."""
    TRUNCATED_POLYLINE = "TRUNCATED_POLYLINE"
    ELEMENT_CLASH = "ELEMENT_CLASH"
    GEOMETRIC_INCONSISTENCY = "GEOMETRIC_INCONSISTENCY"
    MISSING_SPATIAL_ELEMENTS = "MISSING_SPATIAL_ELEMENTS"
    DANGLING_REFERENCE = "DANGLING_REFERENCE"
    DUPLICATE_GLOBALID = "DUPLICATE_GLOBALID"
    INVALID_ENTITY_TYPE = "INVALID_ENTITY_TYPE"
    MISSING_ATTRIBUTE = "MISSING_ATTRIBUTE"
    DISCONNECTED_ENTITY = "DISCONNECTED_ENTITY"
    INVALID_GEOMETRY = "INVALID_GEOMETRY"


@dataclass
class Fault:
    """Represents a detected fault in an IFC model."""
    entity_id: str  # e.g., "#802"
    fault_type: FaultType
    description: str
    severity: FaultSeverity = FaultSeverity.HIGH
    repair_strategy: Optional[str] = None
    affected_geometry: bool = True
    auto_repairable: bool = True

    def to_dict(self) -> dict:
        """Convert to dictionary."""
        return {
            "entity_id": self.entity_id,
            "fault_type": self.fault_type.value,
            "description": self.description,
            "severity": self.severity.value,
            "repair_strategy": self.repair_strategy,
            "affected_geometry": self.affected_geometry,
            "auto_repairable": self.auto_repairable,
        }


@dataclass
class FaultReport:
    """Report containing all detected faults."""
    ifc_file: str
    entities_total: int = 0
    entities_faulty: int = 0
    faults: List[Fault] = field(default_factory=list)
    repair_feasibility: float = 0.0
    timestamp: str = ""

    def to_dict(self) -> dict:
        """Convert to dictionary."""
        return {
            "ifc_file": self.ifc_file,
            "entities_total": self.entities_total,
            "entities_faulty": self.entities_faulty,
            "faults": [f.to_dict() for f in self.faults],
            "repair_feasibility": self.repair_feasibility,
            "timestamp": self.timestamp,
        }


class FaultDetector(ABC):
    """Abstract base class for fault detectors."""

    def __init__(self):
        self.logger = None

    @abstractmethod
    def detect(self, ifc) -> List[Fault]:
        """
        Detect faults in the IFC model.

        Args:
            ifc: The loaded IFC model.

        Returns:
            List of detected Fault objects.
        """
        pass

    def get_name(self) -> str:
        """Get detector name."""
        return self.__class__.__name__
