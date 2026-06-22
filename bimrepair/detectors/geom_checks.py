"""
bimrepair.detectors.geom_checks
===========================

Geometry fault detection for IFC models.

Detects:
- Truncated polylines (< 3 points)
- Element clashes (overlapping geometry)
- Geometric inconsistencies (dimension mismatches)
- Invalid extrusions
"""

import logging
from typing import List, Optional

from .base import FaultDetector, Fault, FaultType, FaultSeverity

logger = logging.getLogger(__name__)


class GeometryDetector(FaultDetector):
    """Detect geometry-related faults in IFC models."""

    def __init__(self, min_polyline_points: int = 3):
        """
        Initialize geometry detector.

        Args:
            min_polyline_points: Minimum points required for a valid polyline.
        """
        super().__init__()
        self.min_polyline_points = min_polyline_points

    def detect(self, ifc) -> List[Fault]:
        """
        Detect all geometry faults.

        Args:
            ifc: Loaded IFC model.

        Returns:
            List of detected Fault objects.
        """
        faults = []
        faults.extend(self.detect_truncated_polylines(ifc))
        faults.extend(self.detect_invalid_extrusions(ifc))
        faults.extend(self.detect_geometry_clashes(ifc))
        faults.extend(self.detect_dimension_mismatch(ifc))
        return faults

    def detect_truncated_polylines(self, ifc) -> List[Fault]:
        """
        Detect IFCPOLYLINE entities with fewer than 3 points.

        Args:
            ifc: Loaded IFC model.

        Returns:
            List of Fault objects for truncated polylines.
        """
        faults = []
        polylines = ifc.by_type("IFCPOLYLINE")

        for polyline in polylines:
            entity_id = f"#{polyline.id()}"
            points = polyline.Points

            if points is None or len(points) < self.min_polyline_points:
                fault = Fault(
                    entity_id=entity_id,
                    fault_type=FaultType.TRUNCATED_POLYLINE,
                    description=f"IFCPOLYLINE {entity_id} has {len(points) if points else 0} points, needs {self.min_polyline_points}+",
                    severity=FaultSeverity.HIGH,
                    repair_strategy="interpolate_polyline",
                    affected_geometry=True,
                    auto_repairable=True,
                )
                faults.append(fault)
                logger.debug(f"Found truncated polyline: {entity_id}")

        return faults

    def detect_invalid_extrusions(self, ifc) -> List[Fault]:
        """
        Detect invalid IFCEXTRUDEDAREASOLID entities.

        Args:
            ifc: Loaded IFC model.

        Returns:
            List of Fault objects for invalid extrusions.
        """
        faults = []
        extrusions = ifc.by_type("IFCEXTRUDEDAREASOLID")

        for extrusion in extrusions:
            entity_id = f"#{extrusion.id()}"
            depth = extrusion.Depth

            if depth is None or depth <= 0:
                fault = Fault(
                    entity_id=entity_id,
                    fault_type=FaultType.INVALID_GEOMETRY,
                    description=f"IFCEXTRUDEDAREASOLID {entity_id} has invalid depth: {depth}",
                    severity=FaultSeverity.HIGH,
                    repair_strategy="fix_extrusion_depth",
                    affected_geometry=True,
                    auto_repairable=True,
                )
                faults.append(fault)
            elif depth > 10000:  # Sanity check: 10m max
                fault = Fault(
                    entity_id=entity_id,
                    fault_type=FaultType.GEOMETRIC_INCONSISTENCY,
                    description=f"IFCEXTRUDEDAREASOLID {entity_id} has unusually large depth: {depth}",
                    severity=FaultSeverity.MEDIUM,
                    repair_strategy="validate_extrusion",
                    affected_geometry=True,
                    auto_repairable=False,
                )
                faults.append(fault)

        return faults

    def detect_geometry_clashes(self, ifc) -> List[Fault]:
        """
        Detect overlapping element bounding boxes (simplified clash detection).

        Args:
            ifc: Loaded IFC model.

        Returns:
            List of Fault objects for element clashes.
        """
        faults = []

        # Get elements with geometry
        elements = []
        for element_type in ["IFCCOLUMN", "IFCBEAM", "IFCWALL", "IFCSLAB"]:
            elements.extend(ifc.by_type(element_type))

        # Compute bounding boxes for elements with representation
        element_boxes = []
        for element in elements:
            try:
                if element.Representation:
                    bounds = self._get_bounding_box(element)
                    if bounds:
                        element_boxes.append((element, bounds))
            except Exception:
                continue

        # Check for overlaps (simplified O(n^2) check)
        for i, (elem1, box1) in enumerate(element_boxes):
            for elem2, box2 in element_boxes[i + 1:]:
                if self._boxes_overlap(box1, box2):
                    fault = Fault(
                        entity_id=f"#{elem1.id()}",
                        fault_type=FaultType.ELEMENT_CLASH,
                        description=f"Element #{elem1.id()} overlaps with #{elem2.id()}",
                        severity=FaultSeverity.MEDIUM,
                        repair_strategy="resolve_clash",
                        affected_geometry=True,
                        auto_repairable=False,
                    )
                    faults.append(fault)
                    logger.debug(f"Found clash: #{elem1.id()} vs #{elem2.id()}")

        return faults

    def detect_dimension_mismatch(self, ifc) -> List[Fault]:
        """
        Detect dimension inconsistencies (e.g., column height vs storey height).

        Args:
            ifc: Loaded IFC model.

        Returns:
            List of Fault objects for dimension mismatches.
        """
        faults = []

        # Get building storeys
        storeys = ifc.by_type("IFCBUILDINGSTOREY")
        storey_heights = {}

        for storey in storeys:
            try:
                elevation = storey.Elevation or 0
                storey_heights[storey.GlobalId] = elevation
            except Exception:
                continue

        # Check columns against storey heights
        columns = ifc.by_type("IFCCOLUMN")
        for column in columns:
            entity_id = f"#{column.id()}"
            try:
                # Get column placement
                placement = column.ObjectPlacement
                if placement and placement.RelativePlacement:
                    rel_placement = placement.RelativePlacement
                    if hasattr(rel_placement, 'Location'):
                        coords = rel_placement.Location.Coordinates
                        if coords and len(coords) >= 3:
                            z_coord = coords[2]
                            # Check if column z-position aligns with storey
                            for storey_gid, elevation in storey_heights.items():
                                if abs(z_coord - elevation) < 0.01:
                                    # Column base aligns with storey - check depth
                                    if column.Representation:
                                        for rep in column.Representation.Representations:
                                            if rep.RepresentationType == "SweptSolid":
                                                for item in rep.Items:
                                                    if item.is_a("IFCEXTRUDEDAREASOLID"):
                                                        depth = item.Depth
                                                        if depth < 1.0 or depth > 10.0:
                                                            fault = Fault(
                                                                entity_id=entity_id,
                                                                fault_type=FaultType.GEOMETRIC_INCONSISTENCY,
                                                                description=f"Column {entity_id} has suspicious depth: {depth}m",
                                                                severity=FaultSeverity.MEDIUM,
                                                                repair_strategy="adjust_column_depth",
                                                                affected_geometry=True,
                                                                auto_repairable=True,
                                                            )
                                                            faults.append(fault)
            except Exception:
                continue

        return faults

    def _get_bounding_box(self, element) -> Optional[tuple]:
        """Get bounding box for an element (simplified)."""
        try:
            # Try to get representation
            if not element.Representation:
                return None

            min_coords = [float('inf')] * 3
            max_coords = [float('-inf')] * 3

            for rep in element.Representation.Representations:
                for item in rep.Items:
                    # Simplified: just get the bounding box of the representation
                    try:
                        if hasattr(item, 'BoundingBox'):
                            bb = item.BoundingBox
                            if bb:
                                min_coords[0] = min(min_coords[0], bb.X.Min)
                                min_coords[1] = min(min_coords[1], bb.Y.Min)
                                min_coords[2] = min(min_coords[2], bb.Z.Min)
                                max_coords[0] = max(max_coords[0], bb.X.Max)
                                max_coords[1] = max(max_coords[1], bb.Y.Max)
                                max_coords[2] = max(max_coords[2], bb.Z.Max)
                        elif hasattr(item, 'Coordinates'):
                            coords = item.Coordinates
                            if coords:
                                for i, c in enumerate(coordinates):
                                    if i < 3:
                                        min_coords[i] = min(min_coords[i], c)
                                        max_coords[i] = max(max_coords[i], c)
                    except Exception:
                        continue

            if min_coords[0] == float('inf'):
                return None

            return tuple(min_coords), tuple(max_coords)
        except Exception:
            return None

    def _boxes_overlap(self, box1: tuple, box2: tuple, threshold: float = 0.01) -> bool:
        """
        Check if two bounding boxes overlap.

        Args:
            box1: First bounding box ((min_x, min_y, min_z), (max_x, max_y, max_z)).
            box2: Second bounding box.
            threshold: Minimum gap to consider as overlap.

        Returns:
            True if boxes overlap.
        """
        (min1, max1) = box1
        (min2, max2) = box2

        return (
            max1[0] > min2[0] + threshold and min1[0] < max2[0] - threshold and
            max1[1] > min2[1] + threshold and min1[1] < max2[1] - threshold and
            max1[2] > min2[2] + threshold and min1[2] < max2[2] - threshold
        )
