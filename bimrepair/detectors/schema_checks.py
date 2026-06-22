"""
bimrepair.detectors.schema_checks
===========================

Schema validation fault detection for IFC models.

Detects:
- Invalid entity types
- Missing mandatory attributes
- Duplicate GlobalIds
- Invalid attribute values
"""

import logging
from typing import List, Set, Dict, Any

from .base import FaultDetector, Fault, FaultType, FaultSeverity

logger = logging.getLogger(__name__)


class SchemaDetector(FaultDetector):
    """Detect schema-related faults in IFC models."""

    # IFC 2x3 schema entities that require GlobalId
    ENTITIES_REQUIRING_GLOBALID = {
        "IFCPRODUCT", "IFCPROCESS", "IFCRESOURCE", "IFCOWNERHISTORY",
        "IFCRELASSIGNMENTS", "IFCDOCUMENTINFORMATION", "IFCMATERIAL",
        "IFCACTORROLE", "IFCCONTEXT", "IFCOBJECTDEFINITION"
    }

    # Mandatory attributes for key entity types
    MANDATORY_ATTRIBUTES = {
        "IFCBUILDING": ["GlobalId", "Name"],
        "IFCBUILDINGSTOREY": ["GlobalId", "Name"],
        "IFCCOLUMN": ["GlobalId", "Name"],
        "IFCBEAM": ["GlobalId", "Name"],
        "IFCWALL": ["GlobalId", "Name"],
        "IFCSLAB": ["GlobalId", "Name"],
        "IFCDOOR": ["GlobalId", "Name"],
        "IFCWINDOW": ["GlobalId", "Name"],
        "IFCSPACE": ["GlobalId", "Name"],
        "IFCROOF": ["GlobalId", "Name"],
    }

    def detect(self, ifc) -> List[Fault]:
        """
        Detect all schema-related faults.

        Args:
            ifc: Loaded IFC model.

        Returns:
            List of detected Fault objects.
        """
        faults = []
        faults.extend(self.detect_duplicate_global_ids(ifc))
        faults.extend(self.detect_missing_mandatory_attributes(ifc))
        faults.extend(self.validate_entity_types(ifc))
        return faults

    def detect_duplicate_global_ids(self, ifc) -> List[Fault]:
        """
        Detect multiple entities with the same GlobalId.

        Args:
            ifc: Loaded IFC model.

        Returns:
            List of Fault objects for duplicate GlobalIds.
        """
        faults = []
        global_ids: Dict[str, List[int]] = {}

        # Collect all GlobalIds
        for entity in ifc:
            if hasattr(entity, 'GlobalId') and entity.GlobalId:
                gid = str(entity.GlobalId)
                if gid not in global_ids:
                    global_ids[gid] = []
                global_ids[gid].append(entity.id())

        # Find duplicates
        for gid, entity_ids in global_ids.items():
            if len(entity_ids) > 1:
                entity_id = f"#{entity_ids[0]}"
                fault = Fault(
                    entity_id=entity_id,
                    fault_type=FaultType.DUPLICATE_GLOBALID,
                    description=f"GlobalId {gid} is used by {len(entity_ids)} entities: {entity_ids}",
                    severity=FaultSeverity.HIGH,
                    repair_strategy="regenerate_global_id",
                    affected_geometry=False,
                    auto_repairable=True,
                )
                faults.append(fault)
                logger.warning(f"Duplicate GlobalId {gid} found in entities: {entity_ids}")

        return faults

    def detect_missing_mandatory_attributes(self, ifc) -> List[Fault]:
        """
        Detect entities with missing mandatory attributes.

        Args:
            ifc: Loaded IFC model.

        Returns:
            List of Fault objects for missing attributes.
        """
        faults = []

        for entity_type, mandatory_attrs in self.MANDATORY_ATTRIBUTES.items():
            for entity in ifc.by_type(entity_type):
                entity_id = f"#{entity.id()}"

                for attr_name in mandatory_attrs:
                    attr_value = getattr(entity, attr_name, None)

                    # Check for None or empty string
                    if attr_value is None or (isinstance(attr_value, str) and not attr_value.strip()):
                        fault = Fault(
                            entity_id=entity_id,
                            fault_type=FaultType.MISSING_ATTRIBUTE,
                            description=f"{entity_type} {entity_id} missing mandatory attribute: {attr_name}",
                            severity=FaultSeverity.MEDIUM,
                            repair_strategy="fill_mandatory_attribute",
                            affected_geometry=False,
                            auto_repairable=True,
                        )
                        faults.append(fault)
                        logger.debug(f"Missing attribute {attr_name} in {entity_id}")

        return faults

    def validate_entity_types(self, ifc) -> List[Fault]:
        """
        Validate that all entity types are valid IFC entities.

        Args:
            ifc: Loaded IFC model.

        Returns:
            List of Fault objects for invalid entity types.
        """
        faults = []

        # Known valid IFC 2x3 entity types
        valid_ifc_types = {
            # Kernel
            "IFCOWNERHISTORY", "IFCOBJECTDEFINITION", "IFCOBJECT", "IFCPROJECT",
            "IFCRELASSIGNS", "IFCRELASSIGNSACTOR", "IFCRELASSIGNSCONTROL",
            "IFCRELASSIGNSPROCESS", "IFCRELASSIGNESPRODUCT", "IFCRELASSIGNSGROUP",
            "IFCRELCONNECTS", "IFCRELCONNECTSSTRUCTURALELEMENT",
            "IFCRELCONNECTSSTRUCTURALMEMBER", "IFCRELCONNECTSWITHECENTRICITY",
            "IFCRELCONNECTSWITHREALIZINGELEMENTS", "IFCRELDECOMPOSES",
            "IFCRELDEFINESBYPROPERTIES", "IFCRELDEFINESBYTYPE",
            "IFCRELSPACEBOUNDARY", "IFCRELFILLSELEMENT", "IFCRELCONTAINEDINSPATIALSTRUCTURE",
            "IFCRELAGGREGATES", "IFCRELASSOCIATES", "IFCRELASSOCIATESDOCUMENT",
            "IFCRELASSOCIATESLIBRARY", "IFCRELASSOCIATESMATERIAL",
            "IFCRELASSOCIATESAPPROVAL", "IFCRELCONNECTSPATHSELEMENT",
            # Product extension
            "IFCPRODUCT", "IFCPROXY", "IFCELEMENT", "IFCELEMENTCOMPONENT",
            "IFCBUILDING", "IFCBUILDINGSTOREY", "IFCBUILDINGELEMENTPART",
            "IFCBEAM", "IFCBEAMSTANDARDCASE", "IFCCOLUMN", "IFCCOLUMNSTANDARDCASE",
            "IFCCURTAINWALL", "IFCDOOR", "IFCDOORSTANDARDPROCESS",
            "IFCFLOWSEGMENT", "IFCFLOWTERMINAL", "IFCFURNITURE", "IFCFURNISHINGELEMENT",
            "IFCMEMBER", "IFCMEMBERSTANDARDCASE", "IFCPLATE", "IFCPLATESTANDARDCASE",
            "IFCRAILING", "IFCRAMP", "IFCRAMPDING", "IFCROOF", "IFCSLAB",
            "IFCSLABSTANDARDCASE", "IFCSTAIR", "IFCSTAIRFLIGHT", "IFCSYSTEMFURNITUREELEMENT",
            "IFCWALL", "IFCWALLSTANDARDCASE", "IFCWINDOW", "IFCWINDOWSTANDARDPROCESS",
            "IFCSPATIALSTRUCTUREELEMENT", "IFCSPACETYPE", "IFCSPACE", "IFCZONE",
            # Geometric representation
            "IFCGEOMETRICREPRESENTATIONITEM", "IFCGEOMETRICREPRESENTATIONCONTEXT",
            "IFCGEOMETRICREPRESENTATIONSUBCONTEXT", "IFCBOUNDINGBOX",
            "IFCCARTESIANPOINT", "IFCAXIS2PLACEMENT2D", "IFCAXIS2PLACEMENT3D",
            "IFCDIRECTION", "IFCVECTOR", "IFCPOINTONCURVE", "IFCPOINTONSURFACE",
            "IFCCONIC", "IFCCIRCLE", "IFCELLIPSE", "IFCLINE", "IFCOFFSETCURVE",
            "IFCCONVERSIONBASEDUNIT", "IFCCURVE", "IFCCURVESTYLE", "IFCDESCRIPTIVESTYLE",
            "IFCFILLAREASTYLE", "IFCPRESENTATIONSTYLE", "IFCSTYLEDITEM",
            "IFCDRAUGHTINGPREDEFINEDCOLOUR", "IFCDRAUGHTINGPREDEFINEDCURVEFONT",
            "IFCEXTRUDEDAREASOLID", "IFCGEOMETRICSET", "IFCHALFSPACESOLID",
            "IFCMAPPEDITEM", "IFCPOLYLINE", "IFCPRIMITIVE2D", "IFCPRIMITIVE3D",
            "IFCREPRESENTATIONMAP", "IFCSHAPEREPRESENTATION", "IFCSOLIDMODEL",
            "IFCSURFACE", "IFCSURFACESTYLE", "IFCTEXTSTYLE", "IFCTOPOLOGICALREPRESENTATIONITEM",
            # Quantity sets
            "IFCELEMENTQUANTITY", "IFCQUANTITYAREA", "IFCQUANTITYCOUNT",
            "IFCQUANTITYLENGTH", "IFCQUANTITYVOLUME", "IFCQUANTITYWEIGHT",
            # Property sets
            "IFCPROPERTYSET", "IFCPROPERTY", "IFCPROPERTYSINGLENAME",
            "IFCPROPERTYBOUNDEDVALUE", "IFCPROPERTYENUMERATEDVALUE",
            "IFCPROPERTYLISTVALUE", "IFCPROPERTYREFERENCEVALUE", "IFCPROPERTYTABLEVALUE",
            # Material
            "IFCMATERIAL", "IFCMATERIALLAYER", "IFCMATERIALLAYERSET",
            "IFCMATERIALLAYERSETUSAGE", "IFCMATERIALPROPERTIES", "IFCPREDEFINEDMATERIAL",
            # Structural
            "IFCSTRUCTURALACTIVITY", "IFCSTRUCTURALANALYSISMODEL",
            "IFCSTRUCTURALITEM", "IFCSTRUCTURALMEMBER", "IFCSTRUCTURALREACTION",
            # Others
            "IFCANNOTATIONFILLAREA", "IFCGRID", "IFCGRIDAXIS", "IFCGRIDPLACEMENT",
            "IFCRELHASSTRUCTURALMEMBERS", "IFCSECTIONPROPERTIES", "IFCSECTIONREINFORCEMENTPROPERTIES",
            "IFCSHADINGDEVICESUBTRACTION", "IFCSHADINGDEVICE", "IFCGEOTECHNICALSTRATUM",
            "IFCMECHANICALFASTENER", "IFCELEMENTASSEMBLY", "IFCELEMENTQUANTITY",
        }

        for entity in ifc:
            entity_type = entity.is_a()

            if entity_type not in valid_ifc_types:
                # Check if it's a known variant (some entities have subtypes)
                is_known_type = any(
                    entity_type.startswith(prefix)
                    for prefix in ["IFC", "PREDEFINED"]
                )

                if not is_known_type:
                    entity_id = f"#{entity.id()}"
                    fault = Fault(
                        entity_id=entity_id,
                        fault_type=FaultType.INVALID_ENTITY_TYPE,
                        description=f"Unknown entity type: {entity_type}",
                        severity=FaultSeverity.HIGH,
                        repair_strategy="validate_entity_type",
                        affected_geometry=False,
                        auto_repairable=False,
                    )
                    faults.append(fault)

        return faults
