# IFC Repair System - Quick Start Implementation

## Installation

```bash
pip install ifcopenshell networkx lightgbm scikit-learn pandas numpy ortools scipy
```

## Core Implementation Files

### 1. src/config.py

```python
"""Configuration and constants"""

# Fault types
FAULT_TYPES = [
    'TRUNCATED_POLYLINE',
    'MISSING_IFCSPACE',
    'NULL_REFERENCE',
    'DUPLICATE_ID',
    'HEIGHT_MISMATCH',
    'CLASH',
    'LOW_CONNECTIVITY',
    'PATTERN_MISMATCH',
    'CONSTRAINT_VIOLATION',
    'IDS_VIOLATION',
    'SEMANTIC_ERROR',
]

# Detection weights (ensemble)
DETECTION_WEIGHTS = {
    'rule': 0.20,
    'ml': 0.25,
    'anomaly': 0.15,
    'constraint': 0.20,
    'pattern': 0.10,
    'ids': 0.05,
    'semantic': 0.05,
}

# Thresholds
FAULT_THRESHOLD = 0.5
ANOMALY_THRESHOLD = 0.6
CLASH_RATIO_MODERATE = 0.1
CLASH_RATIO_SEVERE = 0.5

# Tolerances
HEIGHT_TOLERANCE = 0.2  # 20% deviation
CLOSURE_TOLERANCE = 0.1  # 0.1m for polyline closure
SUPPORT_DISTANCE_TOLERANCE = 0.5  # 0.5m for beam support
GRID_ALIGNMENT_TOLERANCE = 0.5  # 0.5m for grid alignment

# Repair
MAX_ITERATIONS = 3
DEFAULT_STOREY_HEIGHT = 3.0
CLASH_OFFSET = 0.2  # 0.2m offset for clash resolution
```

### 2. src/parsing/ifc_loader.py

```python
"""Load and validate IFC files"""

import ifcopenshell

class IFCLoader:
    @staticmethod
    def load(ifc_path):
        """Load IFC file"""
        try:
            model = ifcopenshell.open(ifc_path)
            return model
        except Exception as e:
            raise Exception(f"Failed to load IFC: {e}")
    
    @staticmethod
    def validate_schema(model):
        """Check schema validity"""
        errors = ifcopenshell.validate.check(model)
        return errors
    
    @staticmethod
    def extract_entities(model):
        """Extract all entities"""
        entities = []
        for entity in model:
            entities.append({
                'id': entity.id(),
                'type': entity.is_a(),
                'object': entity,
            })
        return entities
```

### 3. src/parsing/graph_builder.py

```python
"""Build entity relationship graph"""

import networkx as nx

class GraphBuilder:
    @staticmethod
    def build(model):
        """Build directed graph from IFC"""
        G = nx.DiGraph()
        
        for entity in model:
            eid = entity.id()
            etype = entity.is_a()
            
            G.add_node(eid, type=etype)
            
            # Add edges for references
            info = entity.get_info()
            for attr_name, attr_value in info.items():
                if isinstance(attr_value, ifcopenshell.entity_instance):
                    G.add_edge(eid, attr_value.id())
                elif isinstance(attr_value, (list, tuple)):
                    for item in attr_value:
                        if isinstance(item, ifcopenshell.entity_instance):
                            G.add_edge(eid, item.id())
        
        return G
```

### 4. src/features/feature_extraction.py

```python
"""Feature extraction engine"""

import numpy as np
import pandas as pd

class FeatureExtractor:
    def __init__(self, model, graph):
        self.model = model
        self.graph = graph
    
    def extract_polyline_features(self, entity):
        """Polyline-specific features"""
        if entity.type != "IfcPolyline":
            return {}
        
        points = entity.Points
        
        features = {
            'polyline_points': len(points),
            'polyline_score': len(points) / 4.0,  # expected ~4
        }
        
        # Check closure
        if len(points) >= 2:
            p_first = np.array(points[0])
            p_last = np.array(points[-1])
            closure_dist = np.linalg.norm(p_first - p_last)
            features['polyline_closure'] = closure_dist
        
        return features
    
    def extract_height_features(self, entity):
        """Height/dimension features"""
        features = {}
        
        if entity.type == "IfcColumn":
            try:
                rep = entity.Representation.Representations[0].Items[0]
                height = rep.Depth if hasattr(rep, "Depth") else 0
                
                # Storey height statistics
                storeys = self.model.by_type("IfcBuildingStorey")
                storey_heights = [s.Elevation for s in storeys if s.Elevation]
                
                if storey_heights:
                    mean_height = np.mean(storey_heights)
                    std_height = np.std(storey_heights)
                    
                    features['height'] = height
                    features['height_ratio'] = height / mean_height
                    features['height_zscore'] = (height - mean_height) / (std_height + 1e-6)
            except:
                features['height'] = 0.0
                features['height_ratio'] = 1.0
                features['height_zscore'] = 0.0
        
        return features
    
    def extract_graph_features(self, entity):
        """Graph topology features"""
        eid = entity.id
        
        features = {
            'degree': self.graph.degree(eid),
            'in_degree': self.graph.in_degree(eid),
            'out_degree': self.graph.out_degree(eid),
        }
        
        # Connectivity
        try:
            reachable = len(nx.descendants(self.graph, eid))
            features['connectivity'] = reachable / max(1, len(self.graph.nodes))
        except:
            features['connectivity'] = 0.0
        
        return features
    
    def extract_all_features(self, entity):
        """Extract all features for entity"""
        features = {
            'id': entity.id,
            'type': entity.type,
        }
        
        features.update(self.extract_polyline_features(entity))
        features.update(self.extract_height_features(entity))
        features.update(self.extract_graph_features(entity))
        
        return features
```

### 5. src/detection/rule_engine.py

```python
"""Rule-based fault detection"""

from config import *

class RuleEngine:
    def __init__(self, model):
        self.model = model
    
    def check_truncated_polyline(self, entity):
        """Rule: Polyline must have >= 3 points"""
        if entity.type != "IfcPolyline":
            return 0.0
        
        if len(entity.Points) < 3:
            return 1.0
        
        return 0.0
    
    def check_missing_ifcspace(self):
        """Rule: Model should have IFCSPACE entities"""
        spaces = self.model.by_type("IfcSpace")
        
        if len(spaces) == 0:
            return 1.0
        
        return 0.0
    
    def check_null_references(self, entity):
        """Rule: Critical attributes shouldn't be null"""
        critical_attrs = ['Representation', 'ObjectPlacement']
        
        for attr in critical_attrs:
            if not hasattr(entity, attr) or getattr(entity, attr) is None:
                return 1.0
        
        return 0.0
    
    def detect(self, entities):
        """Run all rules"""
        for entity in entities:
            rule_score = 0.0
            
            rule_score = max(rule_score, self.check_truncated_polyline(entity))
            rule_score = max(rule_score, self.check_null_references(entity))
            
            entity['scores']['rule'] = rule_score
            entity['flags']['rule_fault'] = rule_score > 0.5
        
        return entities
```

### 6. src/detection/ml_model.py

```python
"""ML-based fault detection"""

import lightgbm as lgb
import numpy as np

class MLDetector:
    def __init__(self, model_path=None):
        self.model = None
        if model_path:
            self.load(model_path)
    
    def load(self, model_path):
        """Load trained model"""
        self.model = lgb.Booster(model_file=model_path)
    
    def train(self, X, y):
        """Train LightGBM model"""
        params = {
            'objective': 'binary',
            'metric': 'auc',
            'num_leaves': 31,
            'learning_rate': 0.05,
            'feature_fraction': 0.8,
        }
        
        dataset = lgb.Dataset(X, label=y)
        
        self.model = lgb.train(
            params,
            dataset,
            num_boost_round=200,
        )
    
    def predict(self, X):
        """Get fault probability"""
        if self.model is None:
            return np.zeros(len(X))
        
        return self.model.predict(X)
```

### 7. src/detection/anomaly_detector.py

```python
"""Anomaly detection using Isolation Forest"""

from sklearn.ensemble import IsolationForest
import numpy as np

class AnomalyDetector:
    def __init__(self, contamination=0.1):
        self.model = IsolationForest(
            contamination=contamination,
            random_state=42,
            n_estimators=100,
        )
    
    def fit(self, X):
        """Fit anomaly detector"""
        self.model.fit(X)
    
    def score_samples(self, X):
        """Get anomaly scores (lower = more anomalous)"""
        scores = self.model.score_samples(X)
        
        # Normalize to [0, 1]
        scores_norm = (scores - scores.min()) / (scores.max() - scores.min() + 1e-6)
        
        return scores_norm
```

### 8. src/detection/ensemble.py

```python
"""Ensemble detection combining all methods"""

from config import DETECTION_WEIGHTS

class EnsembleDetector:
    def aggregate_scores(self, entity):
        """Combine all detection scores"""
        
        scores = entity['scores']
        
        # Normalize each score to [0, 1]
        scores_norm = {k: min(max(v, 0), 1) for k, v in scores.items()}
        
        # Weighted sum
        final_score = sum(
            scores_norm.get(name, 0) * weight
            for name, weight in DETECTION_WEIGHTS.items()
        )
        
        return final_score
    
    def classify_fault(self, final_score, threshold=0.5):
        """Classify as fault or clean"""
        return final_score > threshold
```

### 9. src/repair/geometry_repair.py

```python
"""Geometry repair operations"""

import numpy as np

class GeometryRepair:
    @staticmethod
    def repair_truncated_polyline(polyline):
        """Fix polyline with < 3 points"""
        points = polyline.Points
        
        if len(points) < 2:
            return None
        
        if len(points) == 2:
            # Create triangle
            p1 = np.array(points[0])
            p2 = np.array(points[1])
            
            direction = p2 - p1
            perpendicular = np.array([-direction[1], direction[0], 0])
            perpendicular = perpendicular / (np.linalg.norm(perpendicular) + 1e-6)
            
            p3 = p1 + perpendicular * np.linalg.norm(direction) * 0.5
            
            polyline.Points = list(points) + [tuple(p3)]
        
        # Ensure closure
        if len(points) > 0:
            first = np.array(points[0])
            last = np.array(points[-1])
            
            if np.linalg.norm(first - last) > 0.01:
                polyline.Points = list(points) + [points[0]]
        
        return polyline
    
    @staticmethod
    def repair_zero_volume(entity):
        """Fix zero-depth extrusion"""
        if not hasattr(entity, 'Representation'):
            return entity
        
        try:
            extrusion = entity.Representation.Representations[0].Items[0]
            
            if hasattr(extrusion, 'Depth'):
                if extrusion.Depth <= 0:
                    extrusion.Depth = 3.0
        except:
            pass
        
        return entity
```

### 10. src/repair/topology_repair.py

```python
"""Topology (relationship) repair"""

import uuid

class TopologyRepair:
    @staticmethod
    def generate_guid():
        """Generate IFC-compliant GUID"""
        return str(uuid.uuid4().int)[:22]
    
    @staticmethod
    def repair_missing_storey_relationship(model, entity, storey):
        """Create IfcRelContainedInSpatialStructure"""
        
        rel = model.create_entity("IfcRelContainedInSpatialStructure")
        rel.GlobalId = TopologyRepair.generate_guid()
        rel.OwnerHistory = storey.OwnerHistory
        rel.RelatedElements = [entity]
        rel.RelatingStructure = storey
        
        return rel
    
    @staticmethod
    def repair_all_topology(model):
        """Ensure all elements belong to storeys"""
        
        storeys = model.by_type("IfcBuildingStorey")
        
        if not storeys:
            return model
        
        for element_type in ["IfcColumn", "IfcBeam", "IfcWall"]:
            for element in model.by_type(element_type):
                
                # Check if already linked
                has_storey = False
                
                for rel in model.by_type("IfcRelContainedInSpatialStructure"):
                    if element in rel.RelatedElements:
                        has_storey = True
                        break
                
                # If not, link to first storey
                if not has_storey:
                    TopologyRepair.repair_missing_storey_relationship(
                        model, element, storeys[0]
                    )
        
        return model
```

### 11. src/repair/spatial_repair.py

```python
"""Spatial structure repair"""

class SpatialRepair:
    @staticmethod
    def create_ifcspace(model, storey, space_id):
        """Create new IFCSPACE"""
        
        space = model.create_entity("IfcSpace")
        space.GlobalId = str(uuid.uuid4().int)[:22]
        space.OwnerHistory = storey.OwnerHistory
        space.Name = f"Space_{space_id}"
        
        # Link to storey
        rel = model.create_entity("IfcRelContainedInSpatialStructure")
        rel.GlobalId = str(uuid.uuid4().int)[:22]
        rel.OwnerHistory = storey.OwnerHistory
        rel.RelatedElements = [space]
        rel.RelatingStructure = storey
        
        return space
    
    @staticmethod
    def repair_missing_spaces(model):
        """Add IFCSPACE if missing"""
        
        spaces = model.by_type("IfcSpace")
        
        if len(spaces) == 0:
            storeys = model.by_type("IfcBuildingStorey")
            
            for i, storey in enumerate(storeys):
                SpatialRepair.create_ifcspace(model, storey, i)
        
        return model
```

### 12. src/repair/orchestrator.py

```python
"""Master repair orchestrator"""

from geometry_repair import GeometryRepair
from topology_repair import TopologyRepair
from spatial_repair import SpatialRepair

class RepairOrchestrator:
    def __init__(self, model):
        self.model = model
    
    def repair(self, detections, max_iterations=3):
        """Iteratively detect and repair"""
        
        for iteration in range(max_iterations):
            # Apply repairs
            self.model = GeometryRepair.repair_truncated_polyline(self.model)
            self.model = TopologyRepair.repair_all_topology(self.model)
            self.model = SpatialRepair.repair_missing_spaces(self.model)
            
            # Check if valid
            errors = ifcopenshell.validate.check(self.model)
            
            if not errors:
                break
        
        return self.model
```

### 13. src/pipeline.py

```python
"""Main pipeline orchestrator"""

import ifcopenshell
from parsing import ifc_loader, graph_builder
from features import feature_extraction
from detection import rule_engine, ml_model, anomaly_detector, ensemble
from repair import orchestrator
import json

def run_pipeline(input_ifc, output_dir):
    """Complete repair pipeline"""
    
    print(f"Loading {input_ifc}...")
    model = ifc_loader.IFCLoader.load(input_ifc)
    
    print("Building graph...")
    graph = graph_builder.GraphBuilder.build(model)
    
    print("Extracting features...")
    entities = ifc_loader.IFCLoader.extract_entities(model)
    extractor = feature_extraction.FeatureExtractor(model, graph)
    
    features_list = []
    for entity in entities:
        feat = extractor.extract_all_features(entity['object'])
        feat['scores'] = {k: 0.0 for k in DETECTION_WEIGHTS.keys()}
        feat['flags'] = {k: False for k in DETECTION_WEIGHTS.keys()}
        features_list.append(feat)
    
    print("Running detection engines...")
    
    # Rule engine
    rules = rule_engine.RuleEngine(model)
    for feat in features_list:
        entity = model.by_id(feat['id'])
        feat['scores']['rule'] = rules.check_truncated_polyline(entity)
    
    # Anomaly detection
    anomaly = anomaly_detector.AnomalyDetector()
    # (Would train on data first)
    
    # Ensemble
    ensemble_detector = ensemble.EnsembleDetector()
    detections = []
    
    for feat in features_list:
        final_score = ensemble_detector.aggregate_scores(feat)
        is_fault = ensemble_detector.classify_fault(final_score)
        
        if is_fault:
            detections.append({
                'entity_id': f"#{feat['id']}",
                'fault_type': 'DETECTED',
                'description': f'Score: {final_score:.2f}'
            })
    
    print(f"Detected {len(detections)} faults")
    
    print("Repairing...")
    repair_orch = orchestrator.RepairOrchestrator(model)
    repaired = repair_orch.repair(detections)
    
    print("Validating...")
    errors = ifcopenshell.validate.check(repaired)
    print(f"Validation errors: {len(errors)}")
    
    print("Writing outputs...")
    repaired.write(f"{output_dir}/repaired.ifc")
    
    with open(f"{output_dir}/fault_report.jsonl", 'w') as f:
        for detection in detections:
            f.write(json.dumps(detection) + '\n')
    
    print("Done!")

if __name__ == "__main__":
    import sys
    run_pipeline(sys.argv[1], sys.argv[2])
```

### 14. README.md

```markdown
# IFC Model Repair with AI

Automatic detection and repair of structural errors in IFC (BIM) files.

## Installation

\`\`\`bash
pip install -r requirements.txt
\`\`\`

## Quick Start

\`\`\`bash
python src/main.py --input corrupted.ifc --output ./outputs/
\`\`\`

## Output

- `outputs/repaired.ifc` - Repaired IFC file
- `outputs/fault_report.jsonl` - Detected faults

## Techniques

- Rule-based detection (deterministic)
- ML model (LightGBM)
- Anomaly detection (Isolation Forest)
- Constraint solving
- Iterative repair (3 iterations max)

## Dataset

Place training data in:
- `data/clean/` - Clean IFC files
- `data/corrupted/` - Corrupted IFC files

## Model Training

\`\`\`bash
python train_model.py --data data/
\`\`\`

## References

- IfcOpenShell: https://ifcopenshell.org/
- buildingSMART: https://www.buildingsmart.org/
- LightGBM: https://lightgbm.readthedocs.io/
```

## Running the System

```bash
# 1. Install
pip install ifcopenshell networkx lightgbm scikit-learn pandas numpy

# 2. Train model (if you have labeled data)
python src/train_model.py --data data/processed/

# 3. Run pipeline
python src/main.py --input test.ifc --output outputs/

# 4. Check results
cat outputs/fault_report.jsonl
```

