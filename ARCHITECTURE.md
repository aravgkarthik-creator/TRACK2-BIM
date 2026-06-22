# IFC Model Repair System - Architecture

## System Overview

```
┌─────────────────────────────────────────────────────────────────┐
│                    IFC MODEL REPAIR PIPELINE                     │
└─────────────────────────────────────────────────────────────────┘

INPUT (Corrupted IFC)
         ↓
    ┌────────────────────────────────────────┐
    │  PARSER LAYER (bimrepair/parser/)      │
    │  ├─ ifc_loader.py: Load IFC → objects  │
    │  └─ Validate STEP syntax               │
    └────────────────────────────────────────┘
         ↓
    ┌────────────────────────────────────────┐
    │  DETECTION LAYER (bimrepair/detectors/)│
    │  ├─ geom_checks.py: Geometry faults    │
    │  ├─ graph_checks.py: Connectivity      │
    │  ├─ schema_checks.py: Entity structure │
    │  └─ custom_rules.py: Semantic checks   │
    └────────────────────────────────────────┘
         ↓
    ┌────────────────────────────────────────┐
    │  FAULT CLASSIFICATION (cases/)         │
    │  ├─ schema.py: Fault type definitions  │
    │  ├─ store.py: Fault storage            │
    │  └─ retriever.py: Fault lookup         │
    └────────────────────────────────────────┘
         ↓
    ┌────────────────────────────────────────┐
    │  INFERENCE LAYER (bimrepair/slm/)      │
    │  ├─ infer.py: SLM inference            │
    │  ├─ prompt.py: Prompt generation       │
    │  └─ Fine-tuned model: Phi-3/Qwen       │
    └────────────────────────────────────────┘
         ↓
    ┌────────────────────────────────────────┐
    │  REPAIR LAYER (bimrepair/repair/)      │
    │  ├─ ops.py: Repair operations          │
    │  ├─ applier.py: Apply repairs          │
    │  └─ bcf_export.py: Export faults       │
    └────────────────────────────────────────┘
         ↓
    ┌────────────────────────────────────────┐
    │  VALIDATION LAYER                      │
    │  ├─ IfcOpenShell.validate()             │
    │  ├─ bimrepair/validator/                │
    │  └─ Output validation                  │
    └────────────────────────────────────────┘
         ↓
OUTPUT (Repaired IFC + Fault Report)
```

---

## Component Architecture

### 1. PARSER LAYER (`bimrepair/parser/`)

**Purpose**: Load and parse IFC files into Python objects

```python
# ifc_loader.py
class IFCLoader:
    def load(filepath: str) -> ifcopenshell.file
    def get_entities_by_type(ifc, entity_type: str) -> List[Entity]
    def get_entity_attributes(entity) -> Dict
    def validate_step_syntax(filepath: str) -> bool
```

**Inputs**: `.ifc` file (STEP format text)
**Outputs**: Parsed IFC object model in memory

**Key Functions**:
- Load IFC file with IfcOpenShell
- Extract all entity types (IFCCOLUMN, IFCBEAM, etc.)
- Map entity references (#id → entity object)
- Validate STEP format compliance

---

### 2. DETECTION LAYER (`bimrepair/detectors/`)

**Purpose**: Identify all fault types in corrupted IFC

#### 2.1 Geometry Checks (`geom_checks.py`)
```python
class GeometryDetector:
    def detect_truncated_polylines(ifc) -> List[Fault]
        # IFCPOLYLINE with < 3 points
        
    def detect_invalid_extrusions(ifc) -> List[Fault]
        # IFCEXTRUDEDAREASOLID validation
        
    def detect_geometry_clashes(ifc) -> List[Fault]
        # Overlapping element bounding boxes
        
    def detect_dimension_mismatch(ifc) -> List[Fault]
        # Column height < storey height, etc.
```

**Fault Types Detected**:
- `TRUNCATED_POLYLINE`: Points < 3
- `ELEMENT_CLASH`: Overlapping solids
- `GEOMETRIC_INCONSISTENCY`: Dimension mismatches
- `INVALID_EXTRUSION`: Bad geometry definitions

#### 2.2 Graph Checks (`graph_checks.py`)
```python
class GraphDetector:
    def detect_disconnected_entities(ifc) -> List[Fault]
        # Entities not linked to storey/building
        
    def detect_missing_relationships(ifc) -> List[Fault]
        # Missing IFCRELCONTAINEDINSPATIALSTRUCTURE
        
    def detect_dangling_references(ifc) -> List[Fault]
        # References to non-existent entities
```

**Fault Types Detected**:
- `DISCONNECTED_ENTITY`: Not in spatial hierarchy
- `MISSING_RELATIONSHIP`: Missing containment links
- `DANGLING_REFERENCE`: Broken entity links

#### 2.3 Schema Checks (`schema_checks.py`)
```python
class SchemaDetector:
    def validate_entity_types(ifc) -> List[Fault]
        # Check all entities match IFC 2x3 schema
        
    def validate_mandatory_attributes(ifc) -> List[Fault]
        # Check required attributes are set
        
    def detect_duplicate_global_ids(ifc) -> List[Fault]
        # Multiple entities with same GlobalId
```

**Fault Types Detected**:
- `INVALID_ENTITY_TYPE`: Unknown IFC class
- `MISSING_ATTRIBUTE`: Required attr is $
- `DUPLICATE_GLOBALID`: ID collision

#### 2.4 Custom Rules (`custom_rules.py`)
```python
class CustomRules:
    def check_storey_hierarchy(ifc) -> List[Fault]
        # IFCBUILDINGSTOREY structure validation
        
    def check_space_coverage(ifc) -> List[Fault]
        # Missing IFCSPACE entities
        
    def check_opening_validity(ifc) -> List[Fault]
        # IFCDOOR/IFCWINDOW validation
```

**Fault Types Detected**:
- `MISSING_SPATIAL_ELEMENTS`: No IFCSPACE
- `INVALID_STOREY_HIERARCHY`: Broken floor structure
- `INVALID_OPENING`: Bad door/window definition

---

### 3. FAULT CLASSIFICATION LAYER (`bimrepair/cases/`)

**Purpose**: Store and retrieve fault metadata

```python
# schema.py
@dataclass
class Fault:
    entity_id: str          # "#802"
    fault_type: str         # "TRUNCATED_POLYLINE"
    description: str        # "IFCPOLYLINE #802 has 2 points (< 3)"
    severity: str           # "HIGH" | "MEDIUM" | "LOW"
    repair_strategy: str    # How to fix it
    affected_geometry: bool # Does it affect 3D geometry?

@dataclass
class FaultReport:
    ifc_file: str
    entities_total: int
    entities_faulty: int
    faults: List[Fault]
    repair_feasibility: float  # 0-1 score
```

**Functions** (`store.py`, `retriever.py`):
- Store faults in JSON/JSONL
- Retrieve faults by type/entity
- Compute repair priority

---

### 4. INFERENCE LAYER (`bimrepair/slm/`)

**Purpose**: Use fine-tuned SLM to generate repair instructions

#### 4.1 Prompt Generation (`prompt.py`)
```python
class PromptGenerator:
    def generate_repair_prompt(ifc_text: str, faults: List[Fault]) -> str
        """
        INPUT: 
          - Corrupted IFC as text
          - Detected faults with entity IDs
        OUTPUT:
          - Prompt for SLM: "Repair these faults in the IFC"
        """
        
    def generate_few_shot_examples(faults: List[Fault]) -> str
        """Few-shot prompts from training data"""
```

**Prompt Template**:
```
You are an IFC repair expert. Fix the following corrupted IFC model.

CORRUPTED IFC:
[truncated IFC text]

DETECTED FAULTS:
- #802 (IFCPOLYLINE): Truncated (2 points, needs 3+)
- #316 (IFCCOLUMN): Height inconsistent (2m < storey 3m)

OUTPUT:
[Repaired IFC text with fixes applied]
```

#### 4.2 Inference (`infer.py`)
```python
class IFCRepairInference:
    def __init__(self, model_id: str):
        # Load fine-tuned model from HuggingFace
        
    def infer_repair(corrupted_ifc: str, faults: List[Fault]) -> str
        """
        INPUT: Corrupted IFC + faults
        OUTPUT: Repaired IFC text
        """
        
    def validate_output_ifc(repaired_ifc: str) -> bool
        """Check repaired IFC is valid STEP format"""
```

**Model Candidates** (pick 1):
- Phi-3 Mini (3.8B)
- Qwen 2.5 1.5B
- Gemma-2 2B
- SmolLM2 1.7B

#### 4.3 Training (`train_lora.py`)
```python
class LoRATrainer:
    def prepare_dataset(training_jsonl: str):
        # Convert (corrupted_ifc, clean_ifc) pairs to training data
        
    def train(model_id, train_data, val_data, epochs=3):
        # Fine-tune with PEFT LoRA
        # Save weights to model/
```

**Training Pipeline**:
```
training.jsonl
    ↓
Tokenize (IFC text → tokens)
    ↓
Create LoRA config (r=8, lora_alpha=16)
    ↓
SFT Trainer (TRL library)
    ↓
Fine-tuned weights
    ↓
Push to HuggingFace Hub
```

---

### 5. REPAIR LAYER (`bimrepair/repair/`)

**Purpose**: Apply repairs to corrupted IFC

#### 5.1 Repair Operations (`ops.py`)
```python
class RepairOps:
    # TRUNCATED_POLYLINE fixes
    def fix_truncated_polyline(entity_id, min_points=3) -> bool
        """Reconstruct polyline by interpolation/extension"""
        
    def extend_polyline_points(polyline) -> List[Point3D]
        """Add missing points using linear interpolation"""
    
    # ELEMENT_CLASH fixes
    def resolve_element_clash(entity1_id, entity2_id) -> bool
        """Move/scale one entity to avoid overlap"""
        
    def compute_separation_vector(box1, box2) -> Vector3D
        """Find minimal separation to eliminate clash"""
    
    # GEOMETRIC_INCONSISTENCY fixes
    def adjust_column_height(column_id, target_height) -> bool
        """Scale column to match storey height"""
        
    def normalize_extrusion_profile(extrusion_id) -> bool
        """Fix invalid extrusion geometry"""
    
    # MISSING_SPATIAL_ELEMENTS fixes
    def add_missing_spaces(building_id) -> List[str]
        """Generate IFCSPACE entities for each storey"""
        
    def create_spatial_hierarchy() -> str
        """Link IFCSPACE to IFCBUILDINGSTOREY"""
    
    # DANGLING_REFERENCE fixes
    def remove_dangling_refs(ifc) -> int
        """Remove references to non-existent entities"""
        
    def fix_duplicate_global_ids(ifc) -> int
        """Regenerate GlobalIds with unique values"""
```

**Repair Strategy Matrix**:
| Fault Type | Strategy |
|------------|----------|
| TRUNCATED_POLYLINE | Interpolate missing points |
| ELEMENT_CLASH | Translate one entity away |
| GEOMETRIC_INCONSISTENCY | Scale to match storey height |
| MISSING_SPATIAL_ELEMENTS | Create IFCSPACE + links |
| DANGLING_REFERENCE | Remove or fix reference |
| DUPLICATE_GLOBALID | Generate new IDs |

#### 5.2 Repair Applier (`applier.py`)
```python
class RepairApplier:
    def apply_all_repairs(ifc, faults: List[Fault]) -> ifcopenshell.file
        """
        INPUT: IFC object + detected faults
        PROCESS: For each fault, call repair op
        OUTPUT: Repaired IFC object
        """
        
    def apply_repair_by_type(ifc, fault_type, entity_id):
        """Route to correct repair operation"""
        
    def save_repaired_ifc(ifc, output_path):
        """Write repaired IFC back to STEP format"""
```

**Repair Sequence**:
```
Input IFC + Faults
    ↓
Sort faults by dependency
    ↓
For each fault:
  1. Load fault details
  2. Call appropriate repair op
  3. Validate change doesn't break other entities
  4. Apply change
    ↓
Write repaired IFC to disk
    ↓
Validate output with IfcOpenShell
```

#### 5.3 BCF Export (`bcf_export.py`)
```python
class BCFExporter:
    def export_fault_report_bcf(faults: List[Fault], ifc_path: str):
        """Export faults as BCF (BIM Collaboration Format)"""
        
    def generate_bcfzip(faults, output_path):
        """Create .bcfzip with fault annotations"""
```

---

### 6. VALIDATION LAYER

**Purpose**: Ensure repaired IFC is valid

```python
class IFCValidator:
    def validate_step_syntax(filepath: str) -> Tuple[bool, List[str]]
        """Check STEP format compliance"""
        
    def validate_schema(filepath: str) -> Tuple[bool, List[str]]
        """Use IfcOpenShell.validate() → zero errors required"""
        
    def validate_entity_integrity(ifc) -> Tuple[bool, List[str]]
        """Check all references are valid, no circular deps"""
        
    def validate_spatial_structure(ifc) -> Tuple[bool, List[str]]
        """Verify storey/space/element hierarchy"""
        
    def validate_geometry(ifc) -> Tuple[bool, List[str]]
        """Check all geometry is valid (polylines, extrusions)"""
```

**Success Criteria**:
- ✅ STEP syntax valid
- ✅ IfcOpenShell.validate() → 0 errors
- ✅ All entity references valid
- ✅ Spatial structure intact
- ✅ All geometry valid

---

### 7. ORCHESTRATOR (`bimrepair/orchestrator.py`)

**Purpose**: Coordinate entire pipeline

```python
class IFCRepairOrchestrator:
    def repair_ifc(corrupted_ifc_path: str) -> Tuple[str, FaultReport]:
        """
        Full pipeline:
        1. Load IFC
        2. Detect all faults
        3. Generate repair prompt
        4. Run SLM inference (if faults detected)
        5. Apply repairs
        6. Validate output
        7. Return repaired IFC + fault report
        """
        
    def process_batch(ifc_paths: List[str]) -> Dict[str, FaultReport]:
        """Process multiple IFCs"""
```

**Orchestrator Sequence**:
```python
def repair_ifc(corrupted_ifc_path):
    # 1. PARSE
    ifc = IFCLoader.load(corrupted_ifc_path)
    
    # 2. DETECT
    faults = []
    faults += GeometryDetector.detect_all(ifc)
    faults += GraphDetector.detect_all(ifc)
    faults += SchemaDetector.detect_all(ifc)
    faults += CustomRules.check_all(ifc)
    
    # 3. CLASSIFY
    fault_report = FaultReport(
        ifc_file=corrupted_ifc_path,
        faults=faults,
        ...
    )
    
    # 4. INFER (optional - if SLM available)
    if len(faults) > 0 and MODEL_LOADED:
        repair_prompt = PromptGenerator.generate(ifc_text, faults)
        repaired_ifc_text = Inference.infer(repair_prompt)
        ifc = IFCLoader.parse_from_text(repaired_ifc_text)
    
    # 5. REPAIR (rule-based, guaranteed to work)
    ifc = RepairApplier.apply_all_repairs(ifc, faults)
    
    # 6. VALIDATE
    assert IFCValidator.validate_all(ifc)
    
    # 7. OUTPUT
    output_path = corrupted_ifc_path.replace('.ifc', '.repaired.ifc')
    IFCLoader.save(ifc, output_path)
    
    return output_path, fault_report
```

---

### 8. DATA LAYER (`bimrepair/data/`)

**Purpose**: Training data generation and management

#### 8.1 Defect Injection (`data/inject_defects.py`)
```python
class DefectInjector:
    def inject_truncated_polyline(ifc, num_corruptions=5) -> ifcopenshell.file
        """Delete points from IFCPOLYLINE"""
        
    def inject_element_clash(ifc, num_clashes=3) -> ifcopenshell.file
        """Translate element to overlap another"""
        
    def inject_geometric_inconsistency(ifc) -> ifcopenshell.file
        """Scale column shorter than storey"""
        
    def inject_missing_spaces(ifc) -> ifcopenshell.file
        """Remove IFCSPACE entities"""
        
    def inject_random_faults(ifc, num_faults=5) -> ifcopenshell.file
        """Random mix of fault types"""
        
    def create_corrupted_ifc_pair(clean_ifc_path) -> Tuple[str, str]:
        """
        INPUT: Clean IFC file
        OUTPUT: (clean_ifc_path, corrupted_ifc_path)
        """
```

**Dataset Generation**:
```
input_ifc/
  ├─ real_ifc_1.ifc
  ├─ real_ifc_2.ifc
  └─ ...
    ↓
DefectInjector.inject_random_faults() × 10 per input
    ↓
data/synthetic/
  ├─ 0000.clean.ifc
  ├─ 0000.broken.ifc
  ├─ 0001.clean.ifc
  ├─ 0001.broken.ifc
  └─ ...
    ↓
Convert to JSONL:
  {
    "clean_ifc": "ISO-10303-21;...",
    "corrupted_ifc": "ISO-10303-21;...",
    "faults": [{"type": "TRUNCATED_POLYLINE", ...}]
  }
    ↓
data/synthetic/training.jsonl (80% of pairs)
data/synthetic/cases.jsonl (20% of pairs - validation)
```

---

### 9. TEST LAYER (`bimrepair/tests/`)

**Purpose**: Unit and integration tests

```python
# test_corruption_ops.py
class TestCorruptionOps:
    def test_inject_truncated_polyline()
    def test_inject_element_clash()
    def test_inject_missing_spaces()

# test_e2e.py
class TestEndToEnd:
    def test_repair_corner_beam_intersection()
    def test_repair_corner_column_shorter()
    def test_repair_model()
    
# test_smoke.py
class TestSmoke:
    def test_can_load_ifc()
    def test_detectors_exist()
    def test_validators_work()
```

---

### 10. UI LAYER (`bimrepair/ui/`)

**Purpose**: Streamlit web interface (optional)

```python
# streamlit_app.py
def main():
    st.title("IFC Model Repair")
    
    uploaded_file = st.file_uploader("Upload corrupted IFC")
    if uploaded_file:
        # Run repair
        repaired, fault_report = orchestrator.repair(uploaded_file)
        
        st.success("Repair complete!")
        st.download_button("Download repaired IFC", repaired)
        st.json(fault_report)
```

---

## Data Flow Diagram

```
┌─────────────────┐
│  Corrupted IFC  │
└────────┬────────┘
         │
         ▼
    ┌─────────────┐
    │   PARSER    │  Load STEP format
    └──────┬──────┘
           │
           ▼
    ┌─────────────────────────────────────┐
    │  DETECTORS (parallel execution)     │
    │  ├─ Geometry: clashes, truncation   │
    │  ├─ Graph: connectivity, refs       │
    │  ├─ Schema: entities, attributes    │
    │  └─ Custom: spaces, hierarchy       │
    └──────┬──────────────────────────────┘
           │
           ▼
    ┌─────────────────────────────────────┐
    │  FAULTS CLASSIFIED                  │
    │  List: [Fault, Fault, Fault, ...]   │
    └──────┬──────────────────────────────┘
           │
           ├──────────────────────┐
           │                      │
           ▼                      ▼
    ┌──────────────────┐  ┌──────────────────┐
    │  RULE-BASED      │  │  SLM INFERENCE   │
    │  REPAIR          │  │  (Optional)      │
    │  (Guaranteed)    │  │                  │
    └────────┬─────────┘  └─────────┬────────┘
             │                      │
             └──────────┬───────────┘
                        ▼
                 ┌──────────────────┐
                 │  MERGE REPAIRS   │
                 └────────┬─────────┘
                          ▼
                 ┌──────────────────┐
                 │   VALIDATORS     │
                 │   (IfcOpenShell) │
                 └────────┬─────────┘
                          ▼
           ┌──────────────────────────┐
           │  REPAIRED IFC + REPORT   │
           │  ├─ tp_0501.repaired.ifc │
           │  └─ fault_report.jsonl   │
           └──────────────────────────┘
```

---

## Key Design Decisions

### 1. **Dual Repair Strategy**
- **Rule-based repairs** (deterministic, guaranteed to work)
- **SLM inference** (can learn complex patterns, optional enhancement)
- **Hybrid**: Try rule-based first, SLM for uncertain cases

### 2. **Modular Detectors**
- Each fault type has dedicated detector
- Detectors run in parallel for speed
- Easy to add new fault types

### 3. **Fault Priority**
- High: Affects geometry/structure (truncated polylines)
- Medium: Affects connectivity (dangling refs)
- Low: Affects metadata (wrong properties)

### 4. **Validation First**
- Always validate repaired IFC before output
- Use IfcOpenShell as ground truth
- Never ship invalid IFC

### 5. **Traceability**
- Every fault has entity ID + description
- Repair operations logged
- Fault report shows before/after

---

## File Structure Summary

```
Track2BIM/
├── bimrepair/
│   ├── parser/
│   │   └── ifc_loader.py          # IFC parsing
│   ├── detectors/
│   │   ├── geom_checks.py         # Geometry faults
│   │   ├── graph_checks.py        # Graph connectivity
│   │   ├── schema_checks.py       # Schema validation
│   │   └── custom_rules.py        # Custom semantics
│   ├── cases/
│   │   ├── schema.py              # Fault data model
│   │   ├── store.py               # Fault storage
│   │   └── retriever.py           # Fault lookup
│   ├── slm/
│   │   ├── train_lora.py          # LoRA training
│   │   ├── infer.py               # Inference
│   │   └── prompt.py              # Prompt generation
│   ├── repair/
│   │   ├── ops.py                 # Repair operations
│   │   ├── applier.py             # Apply repairs
│   │   └── bcf_export.py          # BCF export
│   ├── data/
│   │   └── inject_defects.py      # Defect injection
│   ├── validator/
│   │   ├── custom_rules.py        # Validation rules
│   │   ├── geom_rules.py          # Geometry rules
│   │   └── ids_rules.py           # IDS validation
│   ├── ui/
│   │   └── streamlit_app.py       # Web UI
│   ├── tests/
│   │   ├── test_e2e.py
│   │   ├── test_corruption_ops.py
│   │   └── test_smoke.py
│   └── orchestrator.py            # Main pipeline
├── data/
│   ├── seed/                      # Original IFC files
│   ├── synthetic/                 # Generated pairs
│   │   ├── training.jsonl         # Training data
│   │   ├── cases.jsonl            # Validation data
│   │   └── clean_office/          # Sample outputs
│   └── cache/                     # Cached outputs
├── notebooks/
│   ├── 00_reproduce.ipynb
│   └── 01_train_phi3_lora.ipynb
├── scripts/
│   ├── generate_dataset.py        # Batch generation
│   ├── run_e2e.sh/bat             # End-to-end test
│   └── download_seeds.py          # Fetch real IFCs
├── demo/
│   ├── broken_office.ifc
│   ├── clean_office.ifc
│   └── cache/                     # Demo outputs
├── docs/
│   ├── defects.md                 # Fault taxonomy
│   ├── pitch_deck.md              # Presentation
│   ├── ARCHITECTURE.md            # THIS FILE
│   ├── DESIGN.md                  # Design patterns
│   └── TECH_STACK.md              # Technologies
├── requirements.txt               # Python dependencies
├── README.md                      # Getting started
└── SUBMISSION_README.md           # Submission guide
```

---

## Execution Flow (CLI)

```bash
# 1. SETUP
python scripts/download_seeds.py                # Get real IFCs
python scripts/generate_dataset.py --num 500    # Create training pairs

# 2. TRAIN
python bimrepair/slm/train_lora.py \
  --model_id "microsoft/phi-3-mini-4k-instruct" \
  --train_data data/synthetic/training.jsonl \
  --val_data data/synthetic/cases.jsonl \
  --epochs 3 \
  --output_dir model/

# 3. TEST (individual)
python -m bimrepair.orchestrator \
  --input corrupted.ifc \
  --output repaired.ifc \
  --report report.jsonl

# 4. TEST (batch - on 3 test files)
python scripts/run_e2e.sh
```

---

## Success Metrics

| Metric | Target | Measurement |
|--------|--------|-------------|
| Fault Detection Accuracy | 95%+ | % faults correctly identified |
| Schema Validity | 100% | IfcOpenShell.validate() errors = 0 |
| Entity Recovery | 90%+ | % broken entities restored |
| Spatial Coherence | 95%+ | % elements correctly placed |
| Inference Speed | <30s | Time to repair one IFC |
| Dataset Size | 500+ | Total (clean, broken) pairs |

