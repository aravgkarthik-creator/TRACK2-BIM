"""
bimrepair.detectors.graph_checks
===========================

Graph connectivity fault detection for IFC models.

Detects:
- Disconnected entities (not in spatial hierarchy)
- Missing relationships (IFCRELCONTAINEDINSPATIALSTRUCTURE)
- Dangling references (references to non-existent entities)
"""

import logging
from typing import List, Set, Optional

from .base import FaultDetector, Fault, FaultType, FaultSeverity

logger = logging.getLogger(__name__)


class GraphDetector(FaultDetector):
    """Detect graph/connectivity-related faults in IFC models."""

    def detect(self, ifc) -> List[Fault]:
        """
        Detect all graph connectivity faults.

        Args:
            ifc: Loaded IFC model.

        Returns:
            List of detected Fault objects.
        """
        faults = []
        faults.extend(self.detect_disconnected_entities(ifc))
        faults.extend(self.detect_missing_relationships(ifc))
        faults.extend(self.detect_dangling_references(ifc))
        return faults

    def detect_disconnected_entities(self, ifc) -> List[Fault]:
        """
        Detect entities not linked to the spatial hierarchy.

        An entity is disconnected if it's not contained in any spatial structure
        (building, storey, or space).

        Args:
            ifc: Loaded IFC model.

        Returns:
            List of Fault objects for disconnected entities.
        """
        faults = []

        # Get all contained entities through relationships
        contained_entities: Set[int] = set()

        # Check IFCRELCONTAINEDINSPATIALSTRUCTURE
        for rel in ifc.by_type("IFCRELCONTAINEDINSPATIALSTRUCTURE"):
            for element in rel.RelatedElements:
                contained_entities.add(element.id())

        # Check IFCRELAGGREGATES
        for rel in ifc.by_type("IFCRELAGGREGATES"):
            for element in rel.RelatedObjects:
                contained_entities.add(element.id())

        # Check IFCRELDEFINESBYPROPERTIES
        for rel in ifc.by_type("IFCRELDEFINESBYPROPERTIES"):
            if hasattr(rel, 'RelatedObjects'):
                for element in rel.RelatedObjects:
                    contained_entities.add(element.id())

        # Check IFCRELCONNECTSSTRUCTURALACTIVITY
        for rel in ifc.by_type("IFCRELCONNECTSSTRUCTURALACTIVITY"):
            if hasattr(rel, 'RelatedStructuralActivity'):
                contained_entities.add(rel.RelatedStructuralActivity.id())

        # Check product elements that should be connected
        product_types = [
            "IFCCOLUMN", "IFCBEAM", "IFCWALL", "IFCSLAB",
            "IFCDOOR", "IFCWINDOW", "IFCROOF", "IFCCURTAINWALL",
            "IFCSTAIR", "IFCRAMP", "IFCPROXY", "IFCFURNISHINGELEMENT"
        ]

        disconnected_count = 0
        for product_type in product_types:
            for product in ifc.by_type(product_type):
                if product.id() not in contained_entities:
                    entity_id = f"#{product.id()}"
                    fault = Fault(
                        entity_id=entity_id,
                        fault_type=FaultType.DISCONNECTED_ENTITY,
                        description=f"{product_type} {entity_id} is not contained in any spatial structure",
                        severity=FaultSeverity.LOW,
                        repair_strategy="add_to_spatial_structure",
                        affected_geometry=False,
                        auto_repairable=True,
                    )
                    faults.append(fault)
                    disconnected_count += 1

        if disconnected_count > 0:
            logger.info(f"Found {disconnected_count} disconnected entities")

        return faults

    def detect_missing_relationships(self, ifc) -> List[Fault]:
        """
        Detect entities with missing required relationships.

        Args:
            ifc: Loaded IFC model.

        Returns:
            List of Fault objects for missing relationships.
        """
        faults = []

        # Check for building without building storeys
        buildings = ifc.by_type("IFCBUILDING")
        for building in buildings:
            building_storeys = ifc.by_type("IFCBUILDINGSTOREY")
            if not building_storeys:
                fault = Fault(
                    entity_id=f"#{building.id()}",
                    fault_type=FaultType.MISSING_SPATIAL_ELEMENTS,
                    description=f"Building #{building.id()} has no building storeys",
                    severity=FaultSeverity.HIGH,
                    repair_strategy="add_building_storeys",
                    affected_geometry=False,
                    auto_repairable=True,
                )
                faults.append(fault)

        # Check for elements with representation but no spatial containment
        elements_with_representation = []
        for entity in ifc:
            if hasattr(entity, 'Representation') and entity.Representation:
                if entity.is_a() not in ['IFCREPRESENTATION', 'IFCSHAPEREPRESENTATION']:
                    elements_with_representation.append(entity)

        # Get all contained elements
        contained = set()
        for rel in ifc.by_type("IFCRELCONTAINEDINSPATIALSTRUCTURE"):
            for elem in rel.RelatedElements:
                contained.add(elem.id())

        for element in elements_with_representation:
            if element.id() not in contained:
                entity_id = f"#{element.id()}"
                fault = Fault(
                    entity_id=entity_id,
                    fault_type=FaultType.MISSING_RELATIONSHIP,
                    description=f"Element {entity_id} has representation but no spatial containment",
                    severity=FaultSeverity.MEDIUM,
                    repair_strategy="add_spatial_containment",
                    affected_geometry=False,
                    auto_repairable=True,
                )
                faults.append(fault)

        return faults

    def detect_dangling_references(self, ifc) -> List[Fault]:
        """
        Detect references to non-existent entities (dangling references).

        Args:
            ifc: Loaded IFC model.

        Returns:
            List of Fault objects for dangling references.
        """
        faults = []
        all_entity_ids = {entity.id() for entity in ifc}

        for entity in ifc:
            entity_id = f"#{entity.id()}"

            # Check inverse attributes for references
            try:
                info = entity.get_info(include_identifier=True, include_label=True)

                # Check common reference attributes
                ref_attrs = [
                    'ConnectedTo', 'ConnectedFrom', 'RelatingStructure',
                    'RelatedElements', 'RelatingElement', 'RelatedElement',
                    'RelatingProduct', 'RelatedProducts', 'OwnerHistory'
                ]

                for attr_name in ref_attrs:
                    if hasattr(entity, attr_name):
                        attr_value = getattr(entity, attr_name, None)
                        if attr_value is None:
                            continue

                        # Handle single entity reference
                        if hasattr(attr_value, 'id'):
                            if attr_value.id() not in all_entity_ids:
                                fault = Fault(
                                    entity_id=entity_id,
                                    fault_type=FaultType.DANGLING_REFERENCE,
                                    description=f"Entity {entity_id} has dangling reference in {attr_name}",
                                    severity=FaultSeverity.HIGH,
                                    repair_strategy="fix_dangling_reference",
                                    affected_geometry=False,
                                    auto_repairable=True,
                                )
                                faults.append(fault)
                                continue

                        # Handle list of entities
                        if isinstance(attr_value, (list, tuple)):
                            for item in attr_value:
                                if hasattr(item, 'id'):
                                    if item.id() not in all_entity_ids:
                                        fault = Fault(
                                            entity_id=entity_id,
                                            fault_type=FaultType.DANGLING_REFERENCE,
                                            description=f"Entity {entity_id} references non-existent entity",
                                            severity=FaultSeverity.HIGH,
                                            repair_strategy="fix_dangling_reference",
                                            affected_geometry=False,
                                            auto_repairable=True,
                                        )
                                        faults.append(fault)
                                        break

            except Exception as e:
                logger.debug(f"Error checking entity {entity_id}: {e}")
                continue

        return faults
