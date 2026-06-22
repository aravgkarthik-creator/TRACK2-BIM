"""
bimrepair.parser.ifc_loader
===========================

IFC file loading and parsing utilities using IfcOpenShell.

Example:
    >>> from bimrepair.parser import IFCLoader
    >>> ifc = IFCLoader.load("model.ifc")
    >>> print(f"Loaded {len(ifc)} entities")
"""

import logging
from pathlib import Path
from typing import List, Dict, Any, Optional, Tuple

import ifcopenshell

logger = logging.getLogger(__name__)


class IFCLoader:
    """Load, parse, and validate IFC files using IfcOpenShell."""

    @staticmethod
    def load(filepath: str) -> ifcopenshell.file:
        """
        Load an IFC file from disk.

        Args:
            filepath: Path to the IFC file.

        Returns:
            Loaded ifcopenshell.file object.

        Raises:
            FileNotFoundError: If file doesn't exist.
            ValueError: If file can't be parsed.
        """
        path = Path(filepath)
        if not path.exists():
            raise FileNotFoundError(f"IFC file not found: {filepath}")

        try:
            ifc = ifcopenshell.open(str(path))
            logger.info(f"Loaded IFC: {filepath} ({len(ifc)} entities)")
            return ifc
        except Exception as e:
            raise ValueError(f"Failed to parse IFC file {filepath}: {e}")

    @staticmethod
    def save(ifc: ifcopenshell.file, filepath: str) -> None:
        """
        Save an IFC file to disk.

        Args:
            ifc: The IFC file object to save.
            filepath: Destination path.
        """
        try:
            ifc.write(str(filepath))
            logger.info(f"Saved IFC: {filepath}")
        except Exception as e:
            raise ValueError(f"Failed to save IFC file {filepath}: {e}")

    @staticmethod
    def validate(ifc: ifcopenshell.file) -> Tuple[bool, List[str]]:
        """
        Validate IFC schema compliance.

        Args:
            ifc: The IFC file object.

        Returns:
            Tuple of (is_valid, error_messages).
        """
        errors = ifcopenshell.validate(ifc)
        if errors:
            logger.warning(f"Validation found {len(errors)} issues")
            return False, list(errors)
        return True, []

    @staticmethod
    def get_entities_by_type(ifc: ifcopenshell.file, entity_type: str) -> List[Any]:
        """
        Get all entities of a specific type.

        Args:
            ifc: The IFC file object.
            entity_type: IFC entity type (e.g., 'IFCCOLUMN', 'IFCSPACE').

        Returns:
            List of entities.
        """
        return ifc.by_type(entity_type)

    @staticmethod
    def get_entity_attributes(entity: Any) -> Dict[str, Any]:
        """
        Get all attributes of an entity.

        Args:
            entity: An IFC entity object.

        Returns:
            Dictionary of attribute names to values.
        """
        info = entity.get_info()
        return info

    @staticmethod
    def get_entity_count(ifc: ifcopenshell.file) -> int:
        """Get total number of entities in IFC."""
        return len(ifc)

    @staticmethod
    def get_entity_types_count(ifc: ifcopenshell.file) -> Dict[str, int]:
        """
        Get count of each entity type.

        Returns:
            Dictionary mapping entity type to count.
        """
        types = {}
        for entity in ifc:
            type_name = entity.is_a()
            types[type_name] = types.get(type_name, 0) + 1
        return types

    @staticmethod
    def get_spatial_hierarchy(ifc: ifcopenshell.file) -> Dict[str, List[str]]:
        """
        Get spatial hierarchy (building, storeys, spaces).

        Returns:
            Dictionary with building, storeys, and spaces.
        """
        hierarchy = {
            "building": [],
            "storeys": [],
            "spaces": []
        }

        # Get building
        buildings = ifc.by_type("IFCBUILDING")
        hierarchy["building"] = [b.GlobalId for b in buildings]

        # Get storeys
        storeys = ifc.by_type("IFCBUILDINGSTOREY")
        hierarchy["storeys"] = [s.GlobalId for s in storeys]

        # Get spaces
        spaces = ifc.by_type("IFCSPACE")
        hierarchy["spaces"] = [s.GlobalId for s in spaces]

        return hierarchy
