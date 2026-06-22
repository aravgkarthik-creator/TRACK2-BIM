# IFC Model Repair - Tech Stack

## Overview

```
┌────────────────────────────────────────────────────────────────┐
│                      TECH STACK LAYERS                         │
├────────────────────────────────────────────────────────────────┤
│ LAYER           │ TECH                    │ VERSION │ PURPOSE   │
├─────────────────┼─────────────────────────┼─────────┼───────────┤
│ Language        │ Python                  │ 3.10+   │ Core      │
│ IFC Toolkit     │ IfcOpenShell            │ 0.8+    │ Parse/validate│
│ ML Framework    │ PyTorch + Transformers  │ Latest  │ SLM       │
│ Fine-tuning     │ PEFT + TRL              │ Latest  │ LoRA      │
│ Data Processing │ Pandas + Numpy          │ Latest  │ Data      │
│ Validation      │ Pydantic + Jsonschema   │ Latest  │ Schema    │
│ UI              │ Streamlit               │ Latest  │ Web app   │
│ Testing         │ Pytest                  │ Latest  │ Tests     │
│ Dev/Ops         │ Git + Docker            │ Latest  │ Version/Deploy │
└────────────────────────────────────────────────────────────────┘
```

---

## Core Technologies

### 1. **Python Ecosystem**

```
Language: Python 3.10+
  ├─ 3.10 (minimum)
  ├─ 3.11 (recommended)
  └─ 3.12 (latest support)

Environment Management:
  ├─ venv (builtin)
  ├─ conda (optional, for CUDA)
  └─ pip (package manager)

Package Manager:
  └─ pip install -r requirements.txt
```

**Why Python?**
- Rich IFC ecosystem (IfcOpenShell)
- Strong ML/NLP libraries
- Fast prototyping
- Good performance for data processing

---

### 2. **IFC Toolkit - IfcOpenShell**

```
IfcOpenShell 0.8.0+
├─ Python bindings
├─ IFC 2x3 / IFC 4 support
├─ Schema validation
├─ Geometry processing
├─ STEP format parsing
└─ STEP format writing

Key Methods:
├─ ifcopenshell.open(path)           # Load IFC
├─ ifcopenshell.validate(ifc)        # Validate schema (0 errors = success)
├─ ifc.by_type('IFCCOLUMN')         # Query entities by type
├─ entity.get_info()                 # Get entity attributes
├─ ifc.create_entity('IFCSPACE')    # Create new entity
└─ ifc.write(path)                   # Save IFC
```

**Installation**:
```bash
pip install ifcopenshell
# Or with GDAL support (optional):
conda install -c conda-forge ifcopenshell
```

**Why IfcOpenShell?**
- Standard library for IFC processing
- Actively maintained by buildingSMART
- Comprehensive validation
- Used by industry tools (FreeCAD, BlenderBIM, etc.)

---

### 3. **Machine Learning Stack**

#### 3.1 PyTorch
```
PyTorch 2.0+
├─ Tensor operations
├─ GPU support (CUDA 11.8+ / 12.1+)
├─ Autograd
└─ Distributed training

Installation:
└─ pip install torch torchvision torchaudio --index-url https://download.pytorch.org/whl/cu118
```

#### 3.2 Hugging Face Transformers
```
Transformers 4.30+
├─ Pre-trained models
├─ Tokenizers
├─ Model loading/saving
├─ Auto classes
└─ Pipeline utilities

Base Models (≤4B params):
├─ microsoft/phi-3-mini-4k-instruct (3.8B) ⭐ RECOMMENDED
├─ Qwen/Qwen2.5-1.5B (1.5B)
├─ google/gemma-2b (2B)
└─ HuggingFaceTB/SmolLM2-1.7B (1.7B)

Installation:
└─ pip install transformers==4.40.0 safetensors
```

#### 3.3 PEFT (Parameter-Efficient Fine-Tuning)
```
PEFT 0.7+
├─ LoRA (Low-Rank Adaptation)
├─ QLoRA (Quantized LoRA)
├─ Prefix Tuning
├─ P-Tuning
└─ IA3

LoRA Config:
  ├─ r: 8 (rank, rank of LoRA matrix)
  ├─ lora_alpha: 16 (scaling factor)
  ├─ target_modules: ['q_proj', 'v_proj', 'k_proj']
  ├─ lora_dropout: 0.05
  └─ bias: 'none'

Installation:
└─ pip install peft==0.7.1
```

**Why LoRA?**
- Reduces parameters by 1000x (3.8B → ~30M trainable)
- Fits on single GPU with 8GB VRAM
- Fast training (~2-4 hours)
- Maintains model quality

#### 3.4 TRL (Transformer Reinforcement Learning)
```
TRL 0.7+
├─ SFT (Supervised Fine-Tuning) Trainer ⭐
├─ DPO (Direct Preference Optimization)
├─ PPO (Proximal Policy Optimization)
└─ Reward modeling

Trainer Config:
  ├─ per_device_train_batch_size: 4
  ├─ gradient_accumulation_steps: 2
  ├─ learning_rate: 2e-4
  ├─ num_train_epochs: 3
  ├─ max_steps: 1000
  ├─ logging_steps: 10
  ├─ save_steps: 100
  └─ eval_steps: 50

Installation:
└─ pip install trl==0.7.10
```

#### 3.5 Outlines (Constrained Generation)
```
Outlines 0.0.40+
├─ Grammar-constrained generation
├─ JSON schema validation
├─ Regex patterns
└─ Custom grammars

Use Case (Optional):
  └─ Ensure SLM outputs valid STEP format

Installation:
└─ pip install outlines==0.0.40
```

---

### 4. **Data Processing Stack**

#### 4.1 Pandas & Numpy
```
Pandas 2.0+
├─ DataFrames for structured data
├─ CSV/JSON reading
└─ Data manipulation

Numpy 1.24+
├─ Numerical arrays
├─ Linear algebra
└─ Vectorized operations

Installation:
└─ pip install pandas numpy
```

#### 4.2 Datasets (HuggingFace)
```
Datasets 2.14+
├─ JSONL file support
├─ Train/test splitting
├─ Caching
└─ Stream large files

Installation:
└─ pip install datasets==2.14.5
```

#### 4.3 JSONL Format
```
# File: data/synthetic/training.jsonl
# One JSON object per line (not an array)

{
  "id": "pair_001",
  "clean_ifc": "ISO-10303-21;...",
  "corrupted_ifc": "ISO-10303-21;...",
  "faults": [
    {
      "entity_id": "#802",
      "fault_type": "TRUNCATED_POLYLINE",
      "description": "IFCPOLYLINE #802 has 2 points, needs 3+"
    }
  ]
}
```

---

### 5. **Validation Stack**

#### 5.1 Pydantic
```
Pydantic 2.0+
├─ Data validation
├─ Type checking
├─ JSON schema generation
└─ Error messages

Fault Schema:
  @dataclass
  class Fault:
      entity_id: str
      fault_type: str
      description: str
      severity: Literal["HIGH", "MEDIUM", "LOW"]

Installation:
└─ pip install pydantic==2.5.0
```

#### 5.2 Jsonschema
```
Jsonschema 4.20+
├─ JSON schema validation
├─ Constraint checking
└─ Error reporting

Installation:
└─ pip install jsonschema
```

---

### 6. **UI Stack**

#### 6.1 Streamlit
```
Streamlit 1.28+
├─ Web framework
├─ File upload
├─ JSON display
├─ Download buttons
└─ Real-time updates

Features:
├─ No frontend coding needed
├─ Hot reload
├─ Deploy to Streamlit Cloud free
└─ Session state management

Installation:
└─ pip install streamlit==1.28.1

Usage:
  $ streamlit run bimrepair/ui/streamlit_app.py
  # Open http://localhost:8501
```

---

### 7. **Testing Stack**

#### 7.1 Pytest
```
Pytest 7.4+
├─ Unit tests
├─ Integration tests
├─ Fixtures
├─ Parametrization
└─ Coverage reporting

Installation:
└─ pip install pytest pytest-cov

Usage:
  $ pytest bimrepair/tests/
  $ pytest --cov=bimrepair bimrepair/tests/
```

#### 7.2 Fixtures
```
conftest.py
├─ Sample IFC files
├─ Corrupted IFCs
├─ Mock fault data
└─ Temporary directories

Key Fixtures:
├─ clean_ifc_path
├─ corrupted_ifc_path
├─ fault_list
└─ temp_dir
```

---

### 8. **Development & Deployment**

#### 8.1 Version Control
```
Git + GitHub
├─ Main branch
├─ Feature branches
├─ Pull requests
├─ Commit history
└─ Issue tracking
```

#### 8.2 Docker (Optional)
```
Dockerfile
├─ Python 3.11 base image
├─ CUDA 12.1 support (optional)
├─ Install dependencies
├─ Copy code
├─ Run orchestrator

Build:
  $ docker build -t ifc-repair:latest .

Run:
  $ docker run -v $(pwd)/data:/app/data \
              -v $(pwd)/model:/app/model \
              ifc-repair:latest python orchestrator.py
```

#### 8.3 GPU Support (Optional but recommended)
```
CUDA Toolkit 12.1+
├─ NVIDIA GPU driver
├─ cuDNN
├─ PyTorch with CUDA support
└─ 8GB+ VRAM recommended

Check GPU:
  $ python -c "import torch; print(torch.cuda.is_available())"
```

---

## Complete Requirements File

```yaml
# requirements.txt
# Core
python>=3.10

# IFC Processing
ifcopenshell>=0.8.0

# ML/DL
torch>=2.0.0
transformers>=4.40.0
peft>=0.7.1
trl>=0.7.10
datasets>=2.14.5

# Data Processing
pandas>=2.0
numpy>=1.24
scipy>=1.11

# Validation
pydantic>=2.5.0
jsonschema>=4.20

# UI
streamlit>=1.28.0

# Testing
pytest>=7.4
pytest-cov>=4.1

# Development
black>=23.0
flake8>=6.0
mypy>=1.0
jupyter>=1.0

# Optional: Quantization for smaller models
bitsandbytes>=0.41.0

# Optional: Grammar-constrained generation
outlines>=0.0.40
```

**Generate from this**:
```bash
pip install -r requirements.txt
```

---

## Hardware Requirements

### Minimum (CPU only)
```
├─ Processor: 4 cores
├─ RAM: 16GB
├─ Storage: 100GB (for data + models)
├─ GPU: Not needed
└─ Time: ~30 min per IFC repair
```

### Recommended (with GPU)
```
├─ Processor: 8+ cores
├─ RAM: 32GB
├─ Storage: 200GB SSD
├─ GPU: NVIDIA RTX 3090 / A6000 (24GB+)
├─ CUDA: 12.1
└─ Time: ~10s per IFC repair
```

### Training Hardware
```
├─ GPU: NVIDIA A100 (40GB) or 2x RTX 4090 (24GB each)
├─ RAM: 64GB
├─ Storage: 500GB SSD
└─ Time: ~2-4 hours to train (3 epochs, 500 pairs)
```

---

## Version Matrix (Tested Combinations)

| Component | Tested Version | Min Version | Max Version |
|-----------|---|---|---|
| Python | 3.11 | 3.10 | 3.12 |
| PyTorch | 2.1.0 | 2.0.0 | 2.3.0 |
| Transformers | 4.40.0 | 4.30.0 | 4.50.0 |
| PEFT | 0.7.1 | 0.7.0 | 0.10.0 |
| TRL | 0.7.10 | 0.7.0 | 0.8.0 |
| IfcOpenShell | 0.8.1 | 0.8.0 | 0.9.0 |
| Streamlit | 1.28.1 | 1.27.0 | 1.30.0 |
| Pytest | 7.4.3 | 7.0.0 | 8.0.0 |

---

## Model Selection Guide

### 1. Phi-3 Mini (Recommended) ⭐
```
microsoft/phi-3-mini-4k-instruct
├─ Size: 3.8B
├─ Context: 4K tokens
├─ Training speed: Fast (2-3h on A100)
├─ Performance: Good (fine-tuned on IFC)
├─ License: MIT
└─ Link: https://huggingface.co/microsoft/phi-3-mini-4k-instruct
```

### 2. Qwen 2.5 1.5B (Lightweight)
```
Qwen/Qwen2.5-1.5B
├─ Size: 1.5B (smallest)
├─ Context: 32K tokens
├─ Training speed: Very fast (1-2h)
├─ Performance: Basic
├─ License: Apache 2.0
└─ Link: https://huggingface.co/Qwen/Qwen2.5-1.5B
```

### 3. Gemma-2 2B (Google)
```
google/gemma-2b
├─ Size: 2B
├─ Context: 8K tokens
├─ Training speed: Fast
├─ Performance: Good
├─ License: Gemma
└─ Link: https://huggingface.co/google/gemma-2b
```

### 4. SmolLM2 1.7B (Hugging Face)
```
HuggingFaceTB/SmolLM2-1.7B
├─ Size: 1.7B
├─ Context: 8K tokens
├─ Training speed: Fast
├─ Performance: Optimized for efficiency
├─ License: Apache 2.0
└─ Link: https://huggingface.co/HuggingFaceTB/SmolLM2-1.7B
```

**Recommendation**: Use **Phi-3 Mini** for best balance of performance and speed.

---

## Dependency Graph

```
┌──────────────────────────────┐
│   Application Layer          │
│   (orchestrator.py)          │
└──────────┬───────────────────┘
           │
    ┌──────┴─────────┬────────────┬──────────────┐
    │                │            │              │
    ▼                ▼            ▼              ▼
 ┌─────────┐  ┌──────────┐  ┌──────────┐  ┌──────────┐
 │ Detectors│  │Repair    │  │ SLM      │  │Validator │
 └────┬────┘  │Ops       │  │Inference │  └──────────┘
      │       └────┬─────┘  └────┬─────┘
      │            │             │
      ▼            ▼             ▼
    ┌──────────────────────────────────────┐
    │   IfcOpenShell (IFC Toolkit)         │
    └──────────────────────────────────────┘
           │                    │
           ▼                    ▼
    ┌──────────┐         ┌──────────────┐
    │   STEP   │         │ Transformers │
    │  Parser  │         │ (HuggingFace)│
    └──────────┘         └────────┬─────┘
                                  │
                        ┌─────────┴──────────┐
                        │                    │
                        ▼                    ▼
                    ┌─────────┐       ┌──────────┐
                    │ PyTorch │       │   PEFT   │
                    └─────────┘       │  (LoRA)  │
                                      └──────────┘
                                           │
                                           ▼
                                      ┌──────────┐
                                      │   TRL    │
                                      │ (SFT)    │
                                      └──────────┘
```

---

## Installation Checklist

```bash
# 1. Create virtual environment
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate

# 2. Upgrade pip
pip install --upgrade pip setuptools wheel

# 3. Install PyTorch with CUDA support (optional but recommended)
pip install torch torchvision torchaudio --index-url https://download.pytorch.org/whl/cu118

# 4. Install all requirements
pip install -r requirements.txt

# 5. Verify installations
python -c "import ifcopenshell; print('✓ IfcOpenShell')"
python -c "import torch; print(f'✓ PyTorch {torch.__version__}')"
python -c "import transformers; print(f'✓ Transformers {transformers.__version__}')"
python -c "import peft; print(f'✓ PEFT {peft.__version__}')"

# 6. Download base model (optional, happens on first use)
python -c "from transformers import AutoTokenizer; AutoTokenizer.from_pretrained('microsoft/phi-3-mini-4k-instruct')"
```

---

## Performance Benchmarks

| Operation | CPU (4 cores) | GPU (RTX 4090) | Notes |
|-----------|---|---|---|
| Load IFC (small, <10MB) | 0.5s | 0.3s | IfcOpenShell |
| Detect faults | 2s | 1s | Parallel detectors |
| Run repair ops | 1s | 0.5s | Modifying in-memory object |
| SLM inference (no GPU) | 60s | - | Slow, not recommended |
| SLM inference (with GPU) | - | 5s | Recommended |
| Validate output | 1s | 0.5s | IfcOpenShell.validate() |
| **Total repair time** | ~65s | ~8s | End-to-end (with SLM) |

---

## Security & Best Practices

### 1. Model Trust
```
✓ Use official HuggingFace hub models only
✓ Verify model IDs before loading
✓ Check model license (MIT/Apache 2.0 preferred)
✗ Do NOT download models from untrusted sources
```

### 2. Data Privacy
```
✓ Keep training data on local machine
✓ Do NOT upload proprietary IFCs to cloud
✓ Use HTTPS for remote model loading
✗ Do NOT expose fault reports in logs
```

### 3. Code Quality
```
✓ Run tests before commit (pytest)
✓ Use type hints (mypy check)
✓ Format code (black)
✓ Lint code (flake8)
```

---

## Troubleshooting

| Issue | Solution |
|-------|----------|
| `ImportError: ifcopenshell` | `pip install ifcopenshell` |
| `CUDA out of memory` | Reduce batch size or use CPU |
| `Model not found on HuggingFace` | Check model ID spelling |
| `Validation errors (IfcOpenShell)` | Check repaired IFC schema |
| `Slow inference` | Enable GPU or use smaller model |
| `Training not improving` | Increase learning rate or epochs |

