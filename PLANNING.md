# IFC Model Repair - Implementation Planning

## Executive Summary

**Project**: IFC Model Repair with AI (Hackathon Challenge)  
**Timeline**: 16 days (Oct 1 - Oct 16, 2026)  
**Team**: Solo development  
**Goal**: Build AI system to detect and repair corrupted IFC building models  
**Success Criteria**: 3 test IFCs repaired with 95%+ accuracy and IfcOpenShell validation

---

## Gantt Chart

```
PHASE 1: Foundation (Days 1-2)
├─ Learn IFC format        [████░░░░░░░░░░░░░░] 40%
├─ Install IfcOpenShell    [████░░░░░░░░░░░░░░] 40%
├─ Audit codebase          [████░░░░░░░░░░░░░░] 40%
└─ Setup environment       [████░░░░░░░░░░░░░░] 40%

PHASE 2: Data Pipeline (Days 3-5)
├─ Download real IFCs      [░░░░░░░░░░░░░░░░░░] 0%
├─ Enhance inject_defects  [░░░░░░░░░░░░░░░░░░] 0%
├─ Generate 500+ pairs     [░░░░░░░░░░░░░░░░░░] 0%
└─ Create training.jsonl   [░░░░░░░░░░░░░░░░░░] 0%

PHASE 3: Detection (Days 6-7)
├─ Geometry detectors      [░░░░░░░░░░░░░░░░░░] 0%
├─ Graph detectors         [░░░░░░░░░░░░░░░░░░] 0%
├─ Schema validators       [░░░░░░░░░░░░░░░░░░] 0%
└─ Fault report JSONL      [░░░░░░░░░░░░░░░░░░] 0%

PHASE 4: Repair Ops (Days 8-9)
├─ Truncated polyline fix  [░░░░░░░░░░░░░░░░░░] 0%
├─ Element clash resolver  [░░░░░░░░░░░░░░░░░░] 0%
├─ Dimension fixer         [░░░░░░░░░░░░░░░░░░] 0%
└─ Space generator         [░░░░░░░░░░░░░░░░░░] 0%

PHASE 5: SLM Training (Days 10-12)
├─ Setup trainer           [░░░░░░░░░░░░░░░░░░] 0%
├─ Tokenize dataset        [░░░░░░░░░░░░░░░░░░] 0%
├─ Fine-tune 3 epochs      [░░░░░░░░░░░░░░░░░░] 0%
└─ Push to HuggingFace     [░░░░░░░░░░░░░░░░░░] 0%

PHASE 6: Integration (Days 13-14)
├─ Orchestrator pipeline   [░░░░░░░░░░░░░░░░░░] 0%
├─ E2E test on samples     [░░░░░░░░░░░░░░░░░░] 0%
└─ Debug issues            [░░░░░░░░░░░░░░░░░░] 0%

PHASE 7: Submission (Days 15-16)
├─ Repair 3 test IFCs      [░░░░░░░░░░░░░░░░░░] 0%
├─ Write README.md         [░░░░░░░░░░░░░░░░░░] 0%
├─ Write report.pdf        [░░░░░░░░░░░░░░░░░░] 0%
└─ Prepare submission.zip  [░░░░░░░░░░░░░░░░░░] 0%
```

---

## Detailed Phase Breakdown

### PHASE 1: Foundation & Understanding (Days 1-2)

**Objective**: Understand IFC format, IfcOpenShell API, and current codebase state

#### Day 1: IFC Learning & Environment Setup

**Morning (3 hours)**
- [ ] Read IFC 2x3 schema overview (1h)
- [ ] Study STEP format syntax (30 min)
- [ ] Install IfcOpenShell and dependencies (30 min)
- [ ] Run first IFC load test (1h)

**Deliverable**: 
```bash
python -c "
import ifcopenshell
ifc = ifcopenshell.open('data/seed/bs_pcert_arch.ifc')
print(f'Loaded: {len(ifc)} entities')
for col in ifc.by_type('IFCCOLUMN')[:2]:
    print(f'  Column: {col.Name} at {col.ObjectPlacement}')
"
```

**Afternoon (3 hours)**
- [ ] Read IfcOpenShell documentation (1.5h)
- [ ] Learn key API methods: open, by_type, get_info, validate (1.5h)

**Deliverable**: Cheat sheet of 10 essential IfcOpenShell methods

**Evening (2 hours)**
- [ ] Review Track2BIM codebase structure (1h)
- [ ] Identify what's implemented vs. missing (1h)

**Deliverable**: Implementation status table

#### Day 2: Codebase Audit & Planning

**Morning (3 hours)**
- [ ] Run existing tests to assess current state (1h)
- [ ] Review `bimrepair/detectors/` - what detectors exist? (1h)
- [ ] Review `bimrepair/data/inject_defects.py` - what injection types? (1h)

**Deliverable**: Codebase readiness assessment

**Afternoon (3 hours)**
- [ ] Review `bimrepair/slm/` - check trainer and inference (1.5h)
- [ ] Review `bimrepair/repair/` - what repair ops exist? (1.5h)

**Deliverable**: List of 10+ implementation gaps

**Evening (2 hours)**
- [ ] Analyze sample fault files to understand fault types (2h)

**Deliverable**: Fault taxonomy document with real examples

#### Day 2 Success Criteria
- ✅ IfcOpenShell installed and working
- ✅ Can load and inspect sample IFC files
- ✅ Identified all 4 fault types in samples
- ✅ Codebase gaps documented
- ✅ Environment ready for development

---

### PHASE 2: Data Pipeline (Days 3-5)

**Objective**: Build diverse training dataset with 500-1000 corrupted-clean pairs

#### Day 3: Download Real IFCs & Setup

**Morning (3 hours)**
- [ ] Clone buildingSMART Sample-Test-Files repo (1h)
- [ ] Clone IfcOpenShell test inputs (1h)
- [ ] Download NIBS BIM files (1h)

**Deliverable**: 50-100 real IFC files in `data/downloads/`

**Afternoon (3 hours)**
- [ ] Create dataset generation script structure (1.5h)
- [ ] Implement CSV manifest of all downloaded IFCs (1.5h)

**Deliverable**: `scripts/downloaded_ifcs.csv` with file sizes, entity counts

**Evening (2 hours)**
- [ ] Test that all downloaded IFCs can be loaded (2h)

**Deliverable**: Success rate report

#### Day 4: Enhance Defect Injection

**Morning (3 hours)**
- [ ] Review current `inject_defects.py` (1h)
- [ ] Enhance with all 6 fault injection types (2h):
  1. Truncated polylines
  2. Element clashes
  3. Geometric inconsistencies
  4. Missing IFCSPACE entities
  5. Duplicate GlobalIds
  6. Dangling references

**Deliverable**: `DefectInjector` class with 6 methods

**Afternoon (3 hours)**
- [ ] Implement batch corruption (1.5h)
  - Each clean IFC → 10 corrupted versions with different fault combinations
- [ ] Create JSONL serialization (1.5h)

**Deliverable**: Corrupted IFCs saved with fault metadata in JSONL

**Evening (2 hours)**
- [ ] Test injection on 10 sample files (2h)

**Deliverable**: 100 corrupted IFC files with fault logs

#### Day 5: Generate Training Dataset

**Morning (3 hours)**
- [ ] Batch generate 500+ clean/corrupted pairs (2h)
  - Use 50 real IFCs × 10 corruptions each = 500 pairs
- [ ] Monitor progress and handle errors (1h)

**Deliverable**: `data/synthetic/training.jsonl` (500 pairs)

**Afternoon (3 hours)**
- [ ] Create validation set (80/20 split) (1h)
  - 400 training pairs
  - 100 validation pairs
- [ ] Verify JSONL format correctness (1h)
- [ ] Compute dataset statistics (1h)

**Deliverable**: `data/synthetic/cases.jsonl` (100 pairs)

**Evening (2 hours)**
- [ ] Generate dataset report (2h)
  - Fault type distribution
  - File sizes
  - Corruption severity

**Deliverable**: `DATASET_REPORT.md`

#### Phase 2 Success Criteria
- ✅ 500+ training pairs with diverse faults
- ✅ 6 fault injection types working
- ✅ JSONL format correct
- ✅ Dataset statistics documented

---

### PHASE 3: Fault Detection Pipeline (Days 6-7)

**Objective**: Build comprehensive fault detection system

#### Day 6: Implement Detectors

**Morning (3 hours)**
- [ ] Enhance `GeometryDetector`:
  1. Detect truncated polylines (< 3 points) (1h)
  2. Detect element clashes (overlapping bounds) (1h)
  3. Detect dimension inconsistencies (1h)

**Deliverable**: `detectors/geom_checks.py` with 3 detection methods

**Afternoon (3 hours)**
- [ ] Implement `GraphDetector`:
  1. Detect disconnected entities (not in spatial hierarchy) (1.5h)
  2. Detect missing relationships (IFCRELCONTAINEDINSPATIALSTRUCTURE) (1.5h)

**Deliverable**: `detectors/graph_checks.py`

**Evening (2 hours)**
- [ ] Implement `SchemaDetector`:
  1. Validate entity types (1h)
  2. Check mandatory attributes (1h)

**Deliverable**: `detectors/schema_checks.py`

#### Day 7: Detector Testing & Fault Reports

**Morning (3 hours)**
- [ ] Test detectors on sample files (2h)
- [ ] Implement `CustomRuleDetector` for semantic checks (1h)

**Deliverable**: Passing tests for all detectors

**Afternoon (3 hours)**
- [ ] Build fault report generator (1.5h)
  - Output JSONL format with entity_id, fault_type, description
- [ ] Implement fault classification (1.5h)
  - Assign severity levels (HIGH, MEDIUM, LOW)

**Deliverable**: `Fault` + `FaultReport` data classes + generator

**Evening (2 hours)**
- [ ] Test fault report format (2h)
  - Verify JSONL matches submission schema

**Deliverable**: `fault_report.jsonl` sample

#### Phase 3 Success Criteria
- ✅ All 4+ fault types detectable
- ✅ Detectors pass unit tests
- ✅ Fault reports in correct JSONL format
- ✅ 95%+ fault detection accuracy on samples

---

### PHASE 4: Repair Operations (Days 8-9)

**Objective**: Build repair operations for each fault type

#### Day 8: Implement Core Repair Ops

**Morning (3 hours)**
- [ ] Implement `TruncatedPolylineRepair` (1.5h)
  - Reconstruct polyline by interpolating missing points
- [ ] Implement `ElementClashRepair` (1.5h)
  - Move one entity away from another

**Deliverable**: `repair/ops.py` with 2 repair strategies

**Afternoon (3 hours)**
- [ ] Implement `GeometricInconsistencyRepair` (1.5h)
  - Scale column to match storey height
- [ ] Implement `MissingSpatialElementsRepair` (1.5h)
  - Generate IFCSPACE entities

**Deliverable**: `repair/ops.py` with 4 repair strategies

**Evening (2 hours)**
- [ ] Unit test each repair operation (2h)

**Deliverable**: Passing repair tests on sample faults

#### Day 9: Repair Applier & Integration

**Morning (3 hours)**
- [ ] Implement `RepairApplier` (1.5h)
  - Orchestrate repair sequence
  - Handle dependencies
- [ ] Implement remaining repairs:
  - `DanglingReferenceRepair` (45 min)
  - `DuplicateGlobalIdRepair` (45 min)

**Deliverable**: Complete `repair/applier.py`

**Afternoon (3 hours)**
- [ ] Test repairs on corrupted sample files (2h)
- [ ] Verify output IFCs pass validation (1h)

**Deliverable**: Repaired sample files validated

**Evening (2 hours)**
- [ ] Document repair strategies (2h)

**Deliverable**: `REPAIR_STRATEGIES.md`

#### Phase 4 Success Criteria
- ✅ 6 repair operations implemented
- ✅ All repairs pass unit tests
- ✅ Repaired IFCs validate with IfcOpenShell
- ✅ No corruption introduced by repairs

---

### PHASE 5: SLM Training (Days 10-12)

**Objective**: Fine-tune base model for IFC repair

#### Day 10: Setup Training Pipeline

**Morning (3 hours)**
- [ ] Download base model (Phi-3 Mini recommended) (1h)
- [ ] Setup PEFT LoRA configuration (1h)
- [ ] Prepare tokenizer and data (1h)

**Deliverable**: Model downloaded, tokenizer initialized

**Afternoon (3 hours)**
- [ ] Create training dataset from JSONL (1.5h)
  - Convert (corrupted_ifc, clean_ifc) pairs to token sequences
- [ ] Implement prompt generation (1.5h)
  - "Repair this corrupted IFC: [truncated IFC] → [fixed IFC]"

**Deliverable**: Training data ready in correct format

**Evening (2 hours)**
- [ ] Setup TRL SFT Trainer (2h)
  - Configure learning rate, batch size, epochs

**Deliverable**: Trainer initialized and ready

#### Day 11: Start Training

**Morning (3 hours)**
- [ ] Start training on GPU (async, will run all day) (1h)
- [ ] Setup monitoring (TensorBoard) (1h)
- [ ] Verify training loop working (1h)

**Deliverable**: Training started, logging metrics

**Afternoon (3 hours)**
- [ ] Monitor training progress (1h)
- [ ] Prepare validation set evaluation (1h)
- [ ] Document hyperparameters used (1h)

**Deliverable**: Training hyperparameter log

**Evening (2 hours)**
- [ ] Check intermediate checkpoints (2h)
- [ ] Monitor GPU memory and speed

**Deliverable**: Training progress report

#### Day 12: Complete Training & Evaluation

**Morning (3 hours)**
- [ ] Wait for training to complete (depends on GPU) (1h)
- [ ] Evaluate on validation set (1h)
- [ ] Compute metrics (perplexity, BLEU, etc.) (1h)

**Deliverable**: Training metrics report

**Afternoon (3 hours)**
- [ ] Test inference on sample corrupted IFCs (1h)
- [ ] Compare SLM output vs. rule-based repairs (1h)
- [ ] Push model to HuggingFace Hub (1h)

**Deliverable**: Model uploaded, model ID documented

**Evening (2 hours)**
- [ ] Create inference script (2h)

**Deliverable**: `slm/infer.py` ready for production

#### Phase 5 Success Criteria
- ✅ Model trained successfully
- ✅ Validation metrics acceptable (perplexity < 5)
- ✅ Model inference working on test samples
- ✅ Model uploaded to HuggingFace

---

### PHASE 6: Integration & Testing (Days 13-14)

**Objective**: Build end-to-end pipeline and debug

#### Day 13: E2E Orchestrator

**Morning (3 hours)**
- [ ] Implement `IFCRepairOrchestrator` (2h)
  1. Load IFC
  2. Detect faults
  3. Apply repairs
  4. Optionally run SLM inference
  5. Validate output
- [ ] Add error handling (1h)

**Deliverable**: `orchestrator.py` complete

**Afternoon (3 hours)**
- [ ] Create CLI interface (1.5h)
  - Command: `python orchestrator.py --input broken.ifc --output repaired.ifc`
- [ ] Add progress reporting (1.5h)

**Deliverable**: CLI tool working

**Evening (2 hours)**
- [ ] Test on sample files (2h)
  - Run on IFC corner beam intersection
  - Run on IFC corner column shorter
  - Run on IFC model

**Deliverable**: E2E working on samples

#### Day 14: Comprehensive Testing & Optimization

**Morning (3 hours)**
- [ ] Test on unknown synthetic corrupted IFCs (1.5h)
- [ ] Verify fault reports correct (1.5h)

**Deliverable**: Test report

**Afternoon (3 hours)**
- [ ] Profile and optimize speed (1.5h)
  - Target < 30s per IFC repair
- [ ] Test on edge cases (1.5h)
  - Large files
  - Many faults
  - Complex hierarchies

**Deliverable**: Performance report

**Evening (2 hours)**
- [ ] Debug any issues (2h)

**Deliverable**: Known issues list + fixes applied

#### Phase 6 Success Criteria
- ✅ E2E pipeline works on all sample files
- ✅ Fault reports correct format
- ✅ Repair speed < 30s per IFC
- ✅ No validation errors on output

---

### PHASE 7: Submission Preparation (Days 15-16)

**Objective**: Prepare final submission

#### Day 15: Test Files & Documentation

**Morning (3 hours)**
- [ ] Run pipeline on 3 test IFCs (tp_0501, tp_0502, tp_0503) (2h)
- [ ] Generate fault_report.jsonl (1h)

**Deliverable**: Repaired IFCs + fault reports

**Afternoon (3 hours)**
- [ ] Write README.md (2h)
  - Installation steps
  - Training commands
  - Inference commands
  - Test commands
- [ ] Verify all commands work (1h)

**Deliverable**: README.md tested and working

**Evening (2 hours)**
- [ ] Start writing report.pdf (2h)
  - Section 1: Approach overview
  - Section 2: Fault detection strategy

**Deliverable**: 1-2 pages of report

#### Day 16: Final Report & Submission

**Morning (3 hours)**
- [ ] Complete report.pdf (2h)
  - Section 3: Repair operations
  - Section 4: Results and evaluation
  - Section 5: Ablations and lessons
- [ ] Proofread (1h)

**Deliverable**: Complete 2-4 page report

**Afternoon (3 hours)**
- [ ] Organize submission structure (1h)
  ```
  submission/
    ├─ README.md
    ├─ report.pdf
    ├─ repaired_ifc/
    │  ├─ tp_0501.ifc
    │  ├─ tp_0502.ifc
    │  └─ tp_0503.ifc
    ├─ fault_report.jsonl
    ├─ src/
    │  └─ bimrepair/
    └─ model/
       └─ model_id.txt
  ```
- [ ] Create submission.zip (1h)
- [ ] Final validation (1h)

**Deliverable**: submission.zip ready

**Evening (1 hour)**
- [ ] Submit (1h)

**Deliverable**: Submission complete ✅

#### Phase 7 Success Criteria
- ✅ 3 test IFCs repaired successfully
- ✅ Repaired IFCs pass IfcOpenShell validation
- ✅ Fault reports in correct format
- ✅ README clear and tested
- ✅ Report complete and professional
- ✅ Submission ready to upload

---

## Risk Management

### Risk 1: Limited Training Data
**Impact**: Model underfits, poor repair quality
**Probability**: Medium
**Mitigation**:
- Generate 1000+ synthetic pairs if needed
- Use data augmentation (variations of same fault)
- Focus on rule-based repairs (more reliable than SLM)

### Risk 2: Model Training Fails
**Impact**: Can't complete Phase 5
**Probability**: Low
**Mitigation**:
- Start training early (Day 10)
- Have GPU alternative (rent cloud GPU if needed)
- LoRA is lightweight, should fit any GPU
- Fallback: Use rule-based repairs only (still valid solution)

### Risk 3: Repaired IFCs Don't Validate
**Impact**: Submission rejected
**Probability**: Low
**Mitigation**:
- Test every repair immediately after applying
- Use IfcOpenShell.validate() as ground truth
- Keep original IFC as backup
- Rollback any repair that breaks validation

### Risk 4: Detectors Miss Faults
**Impact**: Low repair accuracy
**Probability**: Medium
**Mitigation**:
- Manually review sample files to identify all fault patterns
- Implement 6+ detection methods
- Test detection on known corruptions
- Add custom rules for edge cases

### Risk 5: Time Pressure in Final Days
**Impact**: Rushed submission, bugs
**Probability**: Medium
**Mitigation**:
- Complete core functionality by Day 14
- Reserve Days 15-16 only for testing/submission
- Write documentation as you go
- Have backup submission format ready

---

## Metrics & Tracking

### Key Performance Indicators

| Metric | Target | Current | Status |
|--------|--------|---------|--------|
| Training pairs generated | 500+ | 0 | ⏳ |
| Fault types detected | 6+ | ? | ⏳ |
| Detection accuracy | 95%+ | ? | ⏳ |
| Repair success rate | 90%+ | ? | ⏳ |
| Validation pass rate | 100% | ? | ⏳ |
| Inference speed | <30s/IFC | ? | ⏳ |
| Model trained | 1 | 0 | ⏳ |
| Test IFCs repaired | 3 | 0 | ⏳ |
| Submission ready | Yes | No | ⏳ |

### Daily Progress Checklist

- [ ] Code committed to git with message
- [ ] Tests passing: `pytest bimrepair/tests/`
- [ ] No linting errors: `flake8 bimrepair/`
- [ ] Type hints correct: `mypy bimrepair/`
- [ ] Documentation updated
- [ ] Progress logged

---

## Resource Allocation

### Time Budget (16 days × 8 hours = 128 hours)

| Phase | Days | Hours | % |
|-------|------|-------|-----|
| Foundation | 2 | 16 | 12% |
| Data Pipeline | 3 | 24 | 19% |
| Detection | 2 | 16 | 12% |
| Repair | 2 | 16 | 12% |
| SLM Training | 3 | 24 | 19% |
| Integration | 2 | 16 | 12% |
| Submission | 2 | 16 | 12% |
| **TOTAL** | **16** | **128** | **100%** |

### Hardware Requirements

- **GPU**: NVIDIA RTX 4090 (24GB) or equivalent
  - Training: 8-12 hours
  - Inference: <5s per IFC
  
- **CPU**: 8+ cores for parallel processing
- **RAM**: 32GB
- **Storage**: 500GB SSD
- **Network**: High-speed internet for model downloads

---

## Definition of Done (DoD)

Each task is "Done" when:
- [ ] Code is written and tested
- [ ] Unit tests pass (80%+ coverage)
- [ ] Linting passes (flake8, pylint)
- [ ] Type hints correct (mypy)
- [ ] Documentation written
- [ ] Peer reviewed (or self-reviewed)
- [ ] Committed to git with clear message

---

## Contingency Plan

If behind schedule:
1. **Day 10 decision point**: If data pipeline not done
   - Skip some fault types, focus on top 3
   - Reduce training pairs from 500 to 200
   
2. **Day 12 decision point**: If training not converging
   - Use smaller model (Qwen 1.5B instead of Phi-3)
   - Submit rule-based repairs only (still valid)
   
3. **Day 14 decision point**: If E2E not working
   - Focus on 1-2 fault types
   - Extend submission timeline if possible

---

## Success Criteria (Final)

**Submission is successful if:**
1. ✅ 3 test IFCs repaired with **zero** IfcOpenShell validation errors
2. ✅ Fault reports correct (entity_id, fault_type, description)
3. ✅ README.md clear and all commands work
4. ✅ report.pdf professional and complete
5. ✅ Source code organized and commented
6. ✅ All submission artifacts in ZIP file

**Bonus achievements:**
- ✅ 95%+ fault detection accuracy
- ✅ SLM model trained and uploaded
- ✅ Inference <10s per IFC
- ✅ Web UI (Streamlit) deployed

---

## Next Steps

1. **Immediately** (Today):
   - [ ] Review ARCHITECTURE.md
   - [ ] Review TECH_STACK.md
   - [ ] Review this PLANNING.md
   - [ ] Audit current codebase
   - [ ] Make Phase 1 checklist

2. **This Week**:
   - [ ] Complete Phase 1 (Foundation)
   - [ ] Start Phase 2 (Data Pipeline)

3. **Daily**:
   - [ ] Update progress in /memories/session/progress.md
   - [ ] Commit code to git
   - [ ] Run tests

