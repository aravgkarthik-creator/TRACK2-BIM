# IFC Model Repair - Design Patterns & Best Practices

## Table of Contents
1. [Design Principles](#design-principles)
2. [Architecture Patterns](#architecture-patterns)
3. [Code Structure](#code-structure)
4. [Data Structures](#data-structures)
5. [Error Handling](#error-handling)
6. [Performance Optimization](#performance-optimization)
7. [Testing Strategy](#testing-strategy)
8. [Documentation Standards](#documentation-standards)

---

## Design Principles

### 1. Single Responsibility Principle (SRP)
Each module has one job:
```
parser/ifc_loader.py        → Parse IFC files
detectors/geom_checks.py    → Detect geometry faults
repair/ops.py               → Repair operations
slm/infer.py                → Run SLM inference
validator/                  → Validate output
```

### 2. Open/Closed Principle
**Open for extension, closed for modification**
```python
# BAD: Adding new fault type requires modifying existing code
if fault_type == "TRUNCATED_POLYLINE":
    fix_truncated()
elif fault_type == "ELEMENT_CLASH":
    fix_clash()
elif fault_type == "NEW_FAULT":  # Add new condition
    fix_new()

# GOOD: Use registry pattern
FAULT_HANDLERS = {
    "TRUNCATED_POLYLINE": fix_truncated,
    "ELEMENT_CLASH": fix_clash,
}

def repair(fault_type, entity):
    handler = FAULT_HANDLERS.get(fault_type)
    if handler:
        handler(entity)
```

### 3. Dependency Inversion Principle
Depend on abstractions, not concretions:
```python
# Inject dependencies
class RepairApplier:
    def __init__(self, detector: FaultDetector, repair_ops: RepairOps):
        self.detector = detector
        self.repair_ops = repair_ops
    
    def repair(self, ifc):
        faults = self.detector.detect(ifc)
        return self.repair_ops.apply(ifc, faults)
```

### 4. Don't Repeat Yourself (DRY)
```python
# BAD: Duplicate code
def validate_truncated_polyline(polyline):
    if len(polyline.points) < 3:
        return False
    return True

def validate_truncated_polygon(polygon):
    if len(polygon.points) < 3:
        return False
    return True

# GOOD: Extract common logic
def validate_closed_profile(profile):
    return len(profile.points) >= 3
```

---

## Architecture Patterns

### 1. Pipeline Pattern
Repair process flows through stages:
```
Corrupted IFC
    ↓
[PARSE] → IFC Object
    ↓
[DETECT] → Fault List
    ↓
[CLASSIFY] → Fault Report
    ↓
[INFER] → Repair Suggestion (optional)
    ↓
[REPAIR] → Apply Fixes
    ↓
[VALIDATE] → Check Output
    ↓
Repaired IFC + Fault Report
```

**Implementation**:
```python
class Pipeline:
    def __init__(self):
        self.parser = IFCParser()
        self.detector = FaultDetector()
        self.repairer = RepairApplier()
        self.validator = IFCValidator()
    
    def execute(self, ifc_path):
        ifc = self.parser.parse(ifc_path)
        faults = self.detector.detect(ifc)
        ifc = self.repairer.repair(ifc, faults)
        self.validator.validate(ifc)
        return ifc
```

### 2. Strategy Pattern
Different repair strategies for different faults:
```python
class RepairStrategy(ABC):
    @abstractmethod
    def can_handle(self, fault: Fault) -> bool:
        pass
    
    @abstractmethod
    def repair(self, ifc, fault) -> ifcopenshell.file:
        pass

class TruncatedPolylineStrategy(RepairStrategy):
    def can_handle(self, fault):
        return fault.fault_type == "TRUNCATED_POLYLINE"
    
    def repair(self, ifc, fault):
        # Reconstruct polyline
        pass

class ElementClashStrategy(RepairStrategy):
    def can_handle(self, fault):
        return fault.fault_type == "ELEMENT_CLASH"
    
    def repair(self, ifc, fault):
        # Resolve overlap
        pass
```

### 3. Factory Pattern
Create fault detectors and repair strategies:
```python
class DetectorFactory:
    @staticmethod
    def create_detector(detector_type: str) -> FaultDetector:
        detectors = {
            "geometry": GeometryDetector,
            "graph": GraphDetector,
            "schema": SchemaDetector,
            "custom": CustomRuleDetector,
        }
        return detectors[detector_type]()

# Usage
detector = DetectorFactory.create_detector("geometry")
faults = detector.detect(ifc)
```

### 4. Registry Pattern
Register handlers for different operations:
```python
FAULT_TYPE_REGISTRY = {}

def register_fault_type(name: str):
    def decorator(cls):
        FAULT_TYPE_REGISTRY[name] = cls
        return cls
    return decorator

@register_fault_type("TRUNCATED_POLYLINE")
class TruncatedPolylineFault:
    severity = "HIGH"
    
    @staticmethod
    def repair(ifc, entity_id):
        # Repair logic
        pass

# Usage
fault_class = FAULT_TYPE_REGISTRY["TRUNCATED_POLYLINE"]
fault_class.repair(ifc, "#802")
```

### 5. Observer Pattern
Track repair progress:
```python
class Observer(ABC):
    @abstractmethod
    def update(self, event: str, data: dict):
        pass

class RepairProgressObserver(Observer):
    def update(self, event, data):
        if event == "fault_detected":
            print(f"Found {data['count']} faults")
        elif event == "repair_complete":
            print(f"Repaired {data['count']} faults")

class Repairer:
    def __init__(self):
        self.observers = []
    
    def attach(self, observer: Observer):
        self.observers.append(observer)
    
    def notify(self, event, data):
        for observer in self.observers:
            observer.update(event, data)
    
    def repair(self, ifc):
        self.notify("repair_start", {"ifc": ifc})
        # ... repair logic ...
        self.notify("repair_complete", {"count": len(self.faults)})
```

---

## Code Structure

### 1. Module Organization

```
bimrepair/
├── __init__.py                    # Package initialization
│
├── orchestrator.py               # Main entry point
│   └─ class IFCRepairOrchestrator
│      ├─ repair_ifc(path)
│      └─ process_batch(paths)
│
├── parser/
│   ├── __init__.py
│   └── ifc_loader.py
│       └─ class IFCLoader
│          ├─ load(path)
│          ├─ save(ifc, path)
│          └─ validate_step_syntax(path)
│
├── detectors/
│   ├── __init__.py
│   ├── base.py                   # Abstract base
│   │   └─ class FaultDetector(ABC)
│   ├── geom_checks.py
│   │   └─ class GeometryDetector(FaultDetector)
│   ├── graph_checks.py
│   │   └─ class GraphDetector(FaultDetector)
│   ├── schema_checks.py
│   │   └─ class SchemaDetector(FaultDetector)
│   └── custom_rules.py
│       └─ class CustomRuleDetector(FaultDetector)
│
├── cases/
│   ├── __init__.py
│   ├── schema.py                 # Data classes
│   │   ├─ @dataclass Fault
│   │   ├─ @dataclass FaultReport
│   │   └─ @dataclass RepairPlan
│   ├── store.py
│   │   └─ class FaultStore
│   └── retriever.py
│       └─ class FaultRetriever
│
├── repair/
│   ├── __init__.py
│   ├── base.py
│   │   └─ class RepairOperation(ABC)
│   ├── ops.py
│   │   ├─ class TruncatedPolylineRepair
│   │   ├─ class ElementClashRepair
│   │   ├─ class GeometricInconsistencyRepair
│   │   ├─ class MissingSpatialElementsRepair
│   │   ├─ class DanglingReferenceRepair
│   │   └─ class DuplicateGlobalIdRepair
│   ├── applier.py
│   │   └─ class RepairApplier
│   └── bcf_export.py
│       └─ class BCFExporter
│
├── slm/
│   ├── __init__.py
│   ├── prompt.py
│   │   └─ class PromptGenerator
│   ├── infer.py
│   │   └─ class IFCRepairInference
│   ├── train_lora.py
│   │   └─ class LoRATrainer
│   └── eval.py
│       └─ class ModelEvaluator
│
├── data/
│   ├── __init__.py
│   └── inject_defects.py
│       └─ class DefectInjector
│
├── validator/
│   ├── __init__.py
│   ├── base.py
│   │   └─ class IFCValidator(ABC)
│   ├── geom_rules.py
│   │   └─ class GeometryValidator
│   ├── custom_rules.py
│   │   └─ class CustomRuleValidator
│   └── ids_rules.py
│       └─ class IDSValidator
│
├── ui/
│   ├── __init__.py
│   └── streamlit_app.py
│       └─ Streamlit web interface
│
└── tests/
    ├── __init__.py
    ├── conftest.py               # Pytest fixtures
    ├── test_parser.py
    ├── test_detectors.py
    ├── test_repair_ops.py
    ├── test_orchestrator.py
    └── fixtures/
        ├── clean_office.ifc
        └── corrupted_office.ifc
```

### 2. Import Organization

```python
# Standard library first
import json
import logging
from pathlib import Path
from typing import List, Dict, Tuple, Optional
from abc import ABC, abstractmethod
from dataclasses import dataclass
from enum import Enum

# Third-party libraries
import ifcopenshell
import torch
from transformers import AutoModelForCausalLM, AutoTokenizer
from peft import LoraConfig, get_peft_model

# Local imports
from .cases.schema import Fault, FaultReport
from .detectors import GeometryDetector, GraphDetector
from .repair import RepairApplier
```

---

## Data Structures

### 1. Fault Data Model

```python
from dataclasses import dataclass
from typing import List, Optional
from enum import Enum

class FaultSeverity(Enum):
    HIGH = "HIGH"
    MEDIUM = "MEDIUM"
    LOW = "LOW"

class FaultType(Enum):
    TRUNCATED_POLYLINE = "TRUNCATED_POLYLINE"
    ELEMENT_CLASH = "ELEMENT_CLASH"
    GEOMETRIC_INCONSISTENCY = "GEOMETRIC_INCONSISTENCY"
    MISSING_SPATIAL_ELEMENTS = "MISSING_SPATIAL_ELEMENTS"
    DANGLING_REFERENCE = "DANGLING_REFERENCE"
    DUPLICATE_GLOBALID = "DUPLICATE_GLOBALID"
    INVALID_ENTITY_TYPE = "INVALID_ENTITY_TYPE"
    MISSING_ATTRIBUTE = "MISSING_ATTRIBUTE"

@dataclass
class Fault:
    entity_id: str                    # "#802"
    fault_type: FaultType            # Enum
    description: str                 # "IFCPOLYLINE #802 has 2 points"
    severity: FaultSeverity          # HIGH | MEDIUM | LOW
    repair_strategy: Optional[str]   # "interpolate_polyline"
    affected_geometry: bool          # Does it affect 3D?
    auto_repairable: bool            # Can it be fixed automatically?

@dataclass
class FaultReport:
    ifc_file: str
    entities_total: int
    entities_faulty: int
    faults: List[Fault]
    repair_feasibility: float        # 0-1 score
    timestamp: str                   # ISO8601
    
    def to_jsonl_line(self) -> str:
        """Convert to JSONL format for submission"""
        return json.dumps({
            "id": Path(self.ifc_file).stem,
            "faults": [
                {
                    "entity_id": f.entity_id,
                    "fault_type": f.fault_type.value,
                    "description": f.description
                }
                for f in self.faults
            ]
        })

@dataclass
class RepairPlan:
    faults: List[Fault]
    repair_sequence: List[str]       # Order of repairs
    estimated_success_rate: float
    risks: List[str]                 # Potential issues
```

### 2. Configuration Data

```python
from dataclasses import dataclass
from typing import Optional

@dataclass
class DetectionConfig:
    detect_truncated_polylines: bool = True
    detect_element_clashes: bool = True
    detect_geometric_inconsistencies: bool = True
    detect_missing_spaces: bool = True
    detect_dangling_refs: bool = True
    
    min_polyline_points: int = 3
    clash_threshold_distance: float = 0.001  # mm
    max_severity_to_auto_repair: str = "HIGH"

@dataclass
class RepairConfig:
    auto_repair_enabled: bool = True
    slm_inference_enabled: bool = True
    preserve_original_ids: bool = False
    validation_before_save: bool = True
    
    max_repair_attempts: int = 3
    rollback_on_error: bool = True

@dataclass
class TrainingConfig:
    model_id: str = "microsoft/phi-3-mini-4k-instruct"
    learning_rate: float = 2e-4
    batch_size: int = 4
    gradient_accumulation_steps: int = 2
    num_epochs: int = 3
    max_steps: int = 1000
    
    lora_r: int = 8
    lora_alpha: int = 16
    lora_dropout: float = 0.05
    
    output_dir: str = "model/"
```

### 3. Logging and Reporting

```python
import logging
from datetime import datetime

# Set up structured logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)

logger = logging.getLogger(__name__)

# Log repairs
logger.info(f"Repair started: {ifc_path}")
logger.info(f"Detected {len(faults)} faults")
logger.info(f"Fault #{802}: TRUNCATED_POLYLINE - Repairing...")
logger.info(f"Fault #{802}: TRUNCATED_POLYLINE - Success")
logger.info(f"Repair completed: output saved to {output_path}")
```

---

## Error Handling

### 1. Custom Exceptions

```python
class IFCRepairError(Exception):
    """Base exception for IFC repair"""
    pass

class IFCParsingError(IFCRepairError):
    """Error parsing IFC file"""
    pass

class FaultDetectionError(IFCRepairError):
    """Error detecting faults"""
    pass

class RepairError(IFCRepairError):
    """Error applying repairs"""
    pass

class ValidationError(IFCRepairError):
    """Error validating repaired IFC"""
    pass

class ModelLoadError(IFCRepairError):
    """Error loading SLM model"""
    pass

# Usage
try:
    ifc = IFCLoader.load(path)
except FileNotFoundError:
    raise IFCParsingError(f"IFC file not found: {path}")
except Exception as e:
    raise IFCParsingError(f"Failed to parse IFC: {str(e)}")
```

### 2. Graceful Degradation

```python
class Orchestrator:
    def repair(self, ifc_path):
        try:
            # Parse
            ifc = self.parser.load(ifc_path)
        except IFCParsingError as e:
            logger.error(f"Parse error: {e}")
            raise
        
        try:
            # Detect
            faults = self.detector.detect(ifc)
        except FaultDetectionError as e:
            logger.warning(f"Detection error: {e}, continuing...")
            faults = []
        
        try:
            # Repair (optional)
            ifc = self.repairer.repair(ifc, faults)
        except RepairError as e:
            logger.warning(f"Repair error: {e}, returning original...")
        
        try:
            # Validate
            self.validator.validate(ifc)
        except ValidationError as e:
            logger.error(f"Validation error: {e}")
            raise
        
        return ifc
```

### 3. Try-Except Best Practices

```python
# BAD: Bare except
try:
    result = risky_operation()
except:
    print("Error")

# GOOD: Specific exception handling
try:
    result = risky_operation()
except SpecificError as e:
    logger.error(f"Operation failed: {e}")
    handle_specific_error(e)
except Exception as e:
    logger.critical(f"Unexpected error: {e}")
    raise
finally:
    cleanup()
```

---

## Performance Optimization

### 1. Caching

```python
from functools import lru_cache

class IFCCache:
    def __init__(self):
        self._entities_by_type = {}
    
    @lru_cache(maxsize=1024)
    def get_entity_bounds(self, entity_id: str):
        """Cache bounding box calculations"""
        entity = self.ifc.by_id(entity_id)
        return compute_bounds(entity)
    
    def clear(self):
        self.get_entity_bounds.cache_clear()

# Usage
cache = IFCCache()
bounds = cache.get_entity_bounds("#802")  # First call: computed
bounds = cache.get_entity_bounds("#802")  # Second call: cached
```

### 2. Batch Processing

```python
def detect_clashes_batch(ifc, entities: List[str]) -> List[Fault]:
    """Detect clashes in batch instead of one-by-one"""
    # Pre-compute all bounds
    bounds = {eid: compute_bounds(ifc.by_id(eid)) for eid in entities}
    
    # Compare in batches
    faults = []
    for i, eid1 in enumerate(entities):
        for eid2 in entities[i+1:]:
            if bounds_overlap(bounds[eid1], bounds[eid2]):
                faults.append(Fault(eid1, "ELEMENT_CLASH", ...))
    
    return faults
```

### 3. Parallel Processing

```python
from concurrent.futures import ThreadPoolExecutor
import multiprocessing

def detect_all_faults_parallel(ifc) -> List[Fault]:
    """Run detectors in parallel"""
    detectors = [
        GeometryDetector(),
        GraphDetector(),
        SchemaDetector(),
        CustomRuleDetector(),
    ]
    
    faults = []
    with ThreadPoolExecutor(max_workers=4) as executor:
        results = executor.map(lambda d: d.detect(ifc), detectors)
        for fault_list in results:
            faults.extend(fault_list)
    
    return faults
```

### 4. Lazy Loading

```python
class LazyModel:
    def __init__(self, model_id: str):
        self.model_id = model_id
        self._model = None
    
    @property
    def model(self):
        """Load model only when accessed"""
        if self._model is None:
            logger.info(f"Loading model {self.model_id}...")
            self._model = AutoModelForCausalLM.from_pretrained(self.model_id)
        return self._model
    
    def infer(self, prompt):
        return self.model.generate(prompt)
```

---

## Testing Strategy

### 1. Unit Tests

```python
# test_detectors.py
import pytest
from bimrepair.detectors import GeometryDetector

class TestGeometryDetector:
    @pytest.fixture
    def detector(self):
        return GeometryDetector()
    
    @pytest.fixture
    def ifc_with_truncated_polyline(self):
        """Load IFC with known fault"""
        return ifcopenshell.open("fixtures/truncated_polyline.ifc")
    
    def test_detect_truncated_polyline(self, detector, ifc_with_truncated_polyline):
        faults = detector.detect(ifc_with_truncated_polyline)
        
        assert len(faults) > 0
        assert faults[0].fault_type == "TRUNCATED_POLYLINE"
        assert faults[0].entity_id == "#802"
    
    def test_clean_ifc_has_no_faults(self, detector):
        ifc = ifcopenshell.open("fixtures/clean.ifc")
        faults = detector.detect(ifc)
        
        assert len(faults) == 0
```

### 2. Integration Tests

```python
# test_orchestrator.py
class TestOrchestrator:
    def test_end_to_end_repair(self):
        orchestrator = IFCRepairOrchestrator()
        
        output_ifc, report = orchestrator.repair("fixtures/broken.ifc")
        
        # Verify output exists
        assert Path(output_ifc).exists()
        
        # Verify output is valid
        repaired = ifcopenshell.open(output_ifc)
        ifcopenshell.validate(repaired)
        
        # Verify fault report
        assert len(report.faults) > 0
        assert report.repair_feasibility > 0.5
```

### 3. Fixtures

```python
# conftest.py
@pytest.fixture(scope="session")
def clean_ifc():
    """Load clean IFC once per session"""
    return ifcopenshell.open("fixtures/clean.ifc")

@pytest.fixture
def corrupted_ifc():
    """Load corrupted IFC for each test"""
    return ifcopenshell.open("fixtures/corrupted.ifc")

@pytest.fixture
def temp_output(tmp_path):
    """Provide temporary directory for outputs"""
    return tmp_path / "output.ifc"
```

### 4. Test Coverage

```bash
# Run tests with coverage
pytest --cov=bimrepair bimrepair/tests/

# Generate HTML report
pytest --cov=bimrepair --cov-report=html bimrepair/tests/
# Open htmlcov/index.html
```

---

## Documentation Standards

### 1. Module Docstrings

```python
"""
bimrepair.detectors.geom_checks
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~

Geometry fault detection for IFC models.

This module detects:
- Truncated polylines (< 3 points)
- Element clashes (overlapping geometry)
- Geometric inconsistencies (dimension mismatches)

Example:
    >>> detector = GeometryDetector()
    >>> faults = detector.detect(ifc)
    >>> for fault in faults:
    ...     print(f"Found {fault.fault_type} in {fault.entity_id}")
"""
```

### 2. Function Docstrings

```python
def detect_truncated_polylines(ifc: ifcopenshell.file) -> List[Fault]:
    """
    Detect all IFCPOLYLINE entities with fewer than 3 points.
    
    Args:
        ifc: Loaded IFC model
    
    Returns:
        List of Fault objects with type TRUNCATED_POLYLINE
    
    Raises:
        FaultDetectionError: If detection fails
    
    Example:
        >>> ifc = ifcopenshell.open("model.ifc")
        >>> faults = detect_truncated_polylines(ifc)
        >>> len(faults)
        5
    
    Note:
        Polylines need at least 3 points to form a closed profile.
        This check is performed on all IFCPOLYLINE entities.
    """
    pass
```

### 3. Class Docstrings

```python
class GeometryDetector(FaultDetector):
    """
    Detect geometry faults in IFC models.
    
    Attributes:
        logger: Instance logger for debug/info output
        config: Detection configuration
    
    Methods:
        detect: Detect all geometry faults
        detect_truncated_polylines: Specific detection
        detect_element_clashes: Specific detection
    
    Example:
        >>> detector = GeometryDetector(config=DetectionConfig())
        >>> faults = detector.detect(ifc)
    """
    pass
```

### 4. Type Hints

```python
from typing import List, Dict, Optional, Tuple, Union

def repair_faults(
    ifc: ifcopenshell.file,
    faults: List[Fault],
    config: Optional[RepairConfig] = None
) -> Tuple[ifcopenshell.file, List[str]]:
    """
    Repair multiple faults in IFC.
    
    Args:
        ifc: IFC model to repair
        faults: List of faults detected
        config: Repair configuration (optional)
    
    Returns:
        Tuple of (repaired_ifc, applied_repairs)
    """
    pass
```

### 5. Inline Comments

```python
# Good: Explain WHY, not WHAT
def compute_polyline_bounds(polyline):
    # Polylines need at least 3 points to form a closed profile
    # We calculate bounds on the assumption that the last point connects to the first
    if len(polyline.points) < 3:
        raise ValueError("Invalid polyline")
    
    # ...

# Bad: Explain WHAT (obvious from code)
# Loop through points
for point in polyline.points:
    # Get x coordinate
    x = point.X
```

---

## Code Style Guide

### 1. Naming Conventions

```python
# Classes: PascalCase
class GeometryDetector:
    pass

# Functions/methods: snake_case
def detect_truncated_polylines():
    pass

# Constants: UPPER_SNAKE_CASE
MAX_POLYLINE_POINTS = 1000
FAULT_SEVERITY_LEVELS = ["HIGH", "MEDIUM", "LOW"]

# Private methods: _leading_underscore
def _compute_bounding_box(entity):
    pass

# Magic numbers: Named constants
MIN_POLYLINE_POINTS = 3  # Good
if len(polyline) < 3:    # Bad
```

### 2. Code Formatting

```python
# Use Black formatter
# max-line-length: 100
# target-version: py310

# Good: Clear, concise
faults = [
    Fault(eid, FaultType.TRUNCATED_POLYLINE, desc)
    for eid, desc in truncated_entities.items()
]

# Bad: Too long on one line
faults = [Fault(eid, FaultType.TRUNCATED_POLYLINE, desc) for eid, desc in truncated_entities.items()]

# Good: Multiple lines for readability
results = orchestrator.repair(
    ifc_path="data/broken.ifc",
    config=RepairConfig(auto_repair=True),
    verbose=True
)

# Bad: Cramped
results = orchestrator.repair("data/broken.ifc", RepairConfig(auto_repair=True), True)
```

### 3. Pylint / Flake8 Configuration

```ini
# .flake8
[flake8]
max-line-length = 100
exclude = .git,__pycache__,venv,.venv
ignore = E203,E501,W503

# pyproject.toml (Black)
[tool.black]
line-length = 100
target-version = ['py310']
```

---

## Summary Checklist

- ✅ Follow SOLID principles
- ✅ Use design patterns consistently
- ✅ Keep modules focused (SRP)
- ✅ Handle errors gracefully
- ✅ Document all public APIs
- ✅ Write type hints
- ✅ Test thoroughly
- ✅ Optimize for performance
- ✅ Use consistent code style
- ✅ Keep data structures simple

