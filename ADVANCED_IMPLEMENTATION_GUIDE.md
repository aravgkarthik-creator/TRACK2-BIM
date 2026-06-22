# Advanced IFC Repair Implementation - Optimization & Edge Strategies

## Table of Contents
1. [Advanced Detection Techniques](#advanced-detection-techniques)
2. [Optimization Strategies](#optimization-strategies)
3. [Feature Engineering Deep Dive](#feature-engineering-deep-dive)
4. [Model Training & Tuning](#model-training--tuning)
5. [Production Hardening](#production-hardening)
6. [Competitive Advantages](#competitive-advantages)

---

## Advanced Detection Techniques

### 1. Bayesian Inference for Fault Scoring

Instead of independent scoring, use Bayes' theorem to combine signals.

**Theory:**
```
P(Fault | Features) = P(Features | Fault) * P(Fault) / P(Features)

Using log-odds for numerical stability:
log(odds) = log(P(Fault|F) / P(~Fault|F))
          = log(P(F|Fault) / P(F|~Fault)) + log(P(Fault) / P(~Fault))
```

**Implementation:**

```python
import numpy as np
from scipy.stats import norm

class BayesianFaultDetector:
    def __init__(self):
        # Prior probabilities from dataset
        self.p_fault_prior = 0.15  # 15% of entities are faulty
        self.p_clean_prior = 0.85
        
        # Likelihood parameters (learned from training data)
        self.likelihoods = {
            'polyline_points': {
                'fault_mean': 1.5,
                'fault_std': 0.8,
                'clean_mean': 4.2,
                'clean_std': 0.5,
            },
            'connectivity': {
                'fault_mean': 0.1,
                'fault_std': 0.1,
                'clean_mean': 0.6,
                'clean_std': 0.2,
            },
            'height_ratio': {
                'fault_mean': 0.4,
                'fault_std': 0.4,
                'clean_mean': 1.0,
                'clean_std': 0.1,
            }
        }
    
    def compute_likelihood(self, feature_name, value, hypothesis='fault'):
        """
        P(feature_value | hypothesis)
        Using Gaussian likelihood
        """
        params = self.likelihoods[feature_name][f'{hypothesis}_']
        mean = params['mean']
        std = params['std']
        
        # Gaussian PDF
        likelihood = norm.pdf(value, mean, std)
        return likelihood + 1e-10  # Avoid log(0)
    
    def predict_fault_probability(self, features):
        """
        Combine multiple features via Bayesian inference
        """
        log_odds = np.log(self.p_fault_prior / self.p_clean_prior)
        
        for feature_name, value in features.items():
            if feature_name not in self.likelihoods:
                continue
            
            p_given_fault = self.compute_likelihood(feature_name, value, 'fault')
            p_given_clean = self.compute_likelihood(feature_name, value, 'clean')
            
            log_odds += np.log(p_given_fault / p_given_clean)
        
        # Convert back to probability
        prob_fault = 1.0 / (1.0 + np.exp(-log_odds))
        
        return prob_fault
```

**Advantage:** Handles uncertainty naturally, combines weak signals robustly.

---

### 2. Gradient Boosting Feature Importance Analysis

Extract which features drive fault predictions.

```python
import lightgbm as lgb
import pandas as pd

class FeatureAnalyzer:
    def __init__(self, model):
        self.model = model
    
    def get_feature_importance(self, importance_type='gain'):
        """
        Get feature importance from LightGBM
        importance_type: 'gain', 'split', 'cover'
        """
        importance = self.model.feature_importance(
            importance_type=importance_type
        )
        
        return pd.DataFrame({
            'feature': self.model.feature_name(),
            'importance': importance,
        }).sort_values('importance', ascending=False)
    
    def explain_prediction(self, entity_features, top_k=5):
        """
        SHAP-style explanation of why entity is flagged
        """
        # Get feature contribution via SHAP values
        import shap
        
        explainer = shap.TreeExplainer(self.model)
        shap_values = explainer.shap_values(entity_features)
        
        return shap_values
    
    def optimize_thresholds(self, y_true, y_pred_proba):
        """
        Find optimal decision threshold for different metrics
        """
        from sklearn.metrics import precision_recall_curve, f1_score
        
        precision, recall, thresholds = precision_recall_curve(y_true, y_pred_proba)
        
        # Find threshold that maximizes F1
        f1_scores = 2 * (precision * recall) / (precision + recall + 1e-10)
        best_idx = np.argmax(f1_scores)
        best_threshold = thresholds[best_idx]
        
        return best_threshold, f1_scores[best_idx]
```

---

### 3. Ensemble Methods Beyond Voting

Combine multiple models intelligently.

```python
from sklearn.base import BaseEstimator

class StackedDetector(BaseEstimator):
    """
    Stack multiple detectors with a meta-learner
    """
    def __init__(self):
        self.base_detectors = [
            ('rule', RuleEngine()),
            ('ml', MLDetector()),
            ('anomaly', AnomalyDetector()),
            ('constraint', ConstraintSolver()),
        ]
        
        self.meta_learner = LogisticRegression()
    
    def fit(self, X, y):
        """
        Train all base detectors and meta-learner
        """
        # Collect base detector predictions
        meta_features = []
        
        for name, detector in self.base_detectors:
            if hasattr(detector, 'fit'):
                detector.fit(X, y)
            
            preds = detector.predict(X)
            meta_features.append(preds)
        
        # Stack predictions for meta-learner
        X_meta = np.column_stack(meta_features)
        self.meta_learner.fit(X_meta, y)
        
        return self
    
    def predict(self, X):
        """
        Generate base predictions and combine via meta-learner
        """
        meta_features = []
        
        for name, detector in self.base_detectors:
            preds = detector.predict(X)
            meta_features.append(preds)
        
        X_meta = np.column_stack(meta_features)
        return self.meta_learner.predict_proba(X_meta)[:, 1]
```

---

### 4. Temporal Consistency (for Iterative Repair)

Track how fault scores change across iterations.

```python
class IterativeDetectionTracker:
    def __init__(self, max_iterations=3):
        self.max_iterations = max_iterations
        self.history = []
    
    def track_iteration(self, iteration, entity_scores):
        """
        Record fault scores at each iteration
        """
        self.history.append({
            'iteration': iteration,
            'scores': entity_scores.copy(),
            'timestamp': time.time(),
        })
    
    def detect_unresolvable_faults(self):
        """
        Find entities whose fault scores aren't improving
        """
        if len(self.history) < 2:
            return []
        
        unresolvable = []
        
        for entity_id in self.history[0]['scores'].keys():
            scores = [h['scores'][entity_id] for h in self.history]
            
            # Check if improving (decreasing scores = better)
            if all(scores[i] <= scores[i+1] for i in range(len(scores)-1)):
                # Score not decreasing → not improving
                unresolvable.append(entity_id)
        
        return unresolvable
    
    def get_repair_priority(self):
        """
        Prioritize entities by:
        1. Fault severity
        2. Impact on other entities
        3. Ease of repair
        """
        latest_scores = self.history[-1]['scores']
        
        priorities = []
        
        for entity_id, score in latest_scores.items():
            priority = {
                'entity_id': entity_id,
                'severity': score,
                'iterations_failed': len(self.history),
                'repair_priority': score * (1 + len(self.history) * 0.1),
            }
            priorities.append(priority)
        
        return sorted(priorities, key=lambda x: x['repair_priority'], reverse=True)
```

---

## Optimization Strategies

### 1. Feature Selection via Correlation Analysis

Remove redundant features to speed up training.

```python
import pandas as pd
from scipy.stats import spearmanr

def select_features_by_correlation(X, y, correlation_threshold=0.95, importance_threshold=0.01):
    """
    Remove highly correlated features (multicollinearity)
    Keep features that correlate with target
    """
    
    # Compute correlation matrix
    corr_matrix = X.corr().abs()
    
    # Find feature pairs with high correlation
    upper_triangle = corr_matrix.where(
        np.triu(np.ones(corr_matrix.shape), k=1).astype(bool)
    )
    
    to_drop = set()
    for col in upper_triangle.columns:
        for idx, row in upper_triangle[col].items():
            if row > correlation_threshold:
                to_drop.add(col)  # Drop the latter feature
    
    X_reduced = X.drop(columns=to_drop)
    
    # Also check correlation with target
    target_corr = X_reduced.corrwith(y).abs()
    important_features = target_corr[target_corr > importance_threshold].index
    
    X_final = X_reduced[important_features]
    
    return X_final, list(X_final.columns)
```

### 2. GPU Acceleration (Optional)

If you have GPU, use it for model training.

```python
import lightgbm as lgb

def train_with_gpu(X, y):
    """
    Train LightGBM on GPU for 10-50x speedup
    """
    
    params = {
        'objective': 'binary',
        'metric': 'auc',
        'device': 'gpu',
        'gpu_device_id': 0,
        'num_leaves': 31,
        'learning_rate': 0.05,
    }
    
    dataset = lgb.Dataset(X, label=y)
    
    model = lgb.train(
        params,
        dataset,
        num_boost_round=500,
        callbacks=[
            lgb.log_evaluation(period=50),
            lgb.early_stopping(stopping_rounds=20),
        ]
    )
    
    return model
```

### 3. Parallel Processing for Feature Extraction

Use multiprocessing to speed up feature computation.

```python
from multiprocessing import Pool
import numpy as np

def extract_entity_features_parallel(model, entities, n_jobs=4):
    """
    Extract features for all entities in parallel
    """
    
    def process_entity(entity):
        return {
            'id': entity.id(),
            'type': entity.is_a(),
            'geometry': extract_geometry_features(entity, model),
            'graph': extract_graph_features(entity, model),
        }
    
    with Pool(n_jobs) as pool:
        features = pool.map(process_entity, entities)
    
    return features
```

---

## Feature Engineering Deep Dive

### 1. Interaction Features

Create features that represent interactions between base features.

```python
def create_interaction_features(df):
    """
    Create polynomial and interaction features
    """
    
    df['polyline_x_connectivity'] = df['num_points'] * df['connectivity']
    df['height_ratio_x_grid_deviation'] = df['height_ratio'] * df['grid_deviation']
    df['degree_x_anomaly'] = df['degree'] * df['isolation_score']
    
    # Squared terms
    df['height_ratio_sq'] = df['height_ratio'] ** 2
    df['polyline_points_sq'] = df['num_points'] ** 2
    
    return df
```

### 2. Domain-Specific Features

Create features that encode BIM domain knowledge.

```python
def create_domain_features(entity, model):
    """
    Features that only make sense in BIM context
    """
    
    features = {}
    
    # 1. Storey alignment score
    if entity.type == "IfcColumn":
        storeys = model.by_type("IfcBuildingStorey")
        closest_storey = min(storeys, key=lambda s: abs(entity.z - s.Elevation))
        features['storey_alignment'] = 1.0 - abs(entity.z - closest_storey.Elevation) / 1.0
    
    # 2. Support count (how many elements support this beam?)
    if entity.type == "IfcBeam":
        support_count = count_supporting_elements(entity, model)
        features['support_count'] = support_count
    
    # 3. Spacing regularity (for columns in grid)
    if entity.type == "IfcColumn":
        columns = model.by_type("IfcColumn")
        spacing_distances = compute_nearest_neighbor_distances(entity, columns)
        features['spacing_cv'] = np.std(spacing_distances) / (np.mean(spacing_distances) + 1e-6)
    
    return features
```

### 3. Temporal Features (for Iterative Repair)

Track how features evolve as repairs are applied.

```python
def compute_temporal_features(entity_scores_history):
    """
    Create features from historical fault score trends
    """
    
    temporal_features = {}
    
    scores = entity_scores_history['scores']
    
    # 1. Score trend
    if len(scores) > 1:
        trend = np.diff(scores)
        temporal_features['trend'] = trend[-1]  # Last change
        temporal_features['trend_direction'] = 1.0 if trend[-1] < 0 else 0.0  # Improving?
    
    # 2. Volatility
    temporal_features['volatility'] = np.std(scores)
    
    # 3. Stability
    temporal_features['stability'] = 1.0 - temporal_features['volatility']
    
    return temporal_features
```

---

## Model Training & Tuning

### 1. Hyperparameter Optimization

Use Bayesian optimization instead of grid search.

```python
from skopt import gp_minimize, space
from sklearn.model_selection import cross_val_score

def optimize_lightgbm_hyperparams(X, y):
    """
    Find optimal LightGBM hyperparameters
    """
    
    # Define search space
    search_space = [
        space.Integer(7, 255, name='num_leaves'),
        space.Real(0.001, 0.1, name='learning_rate'),
        space.Real(0.5, 1.0, name='feature_fraction'),
        space.Real(0.5, 1.0, name='bagging_fraction'),
    ]
    
    def objective(params):
        num_leaves, lr, ff, bf = params
        
        model = lgb.LGBMClassifier(
            num_leaves=int(num_leaves),
            learning_rate=lr,
            feature_fraction=ff,
            bagging_fraction=bf,
            random_state=42,
        )
        
        # Minimize negative AUC (we want to maximize)
        scores = cross_val_score(model, X, y, cv=5, scoring='roc_auc')
        return -scores.mean()
    
    result = gp_minimize(
        objective,
        search_space,
        n_calls=20,
        random_state=42,
    )
    
    return result.x
```

### 2. Handling Imbalanced Data

If faulty entities are rare, use techniques to handle imbalance.

```python
from imblearn.over_sampling import SMOTE
from imblearn.under_sampling import RandomUnderSampler
from imblearn.pipeline import Pipeline as ImbPipeline

def handle_imbalanced_data(X, y):
    """
    Balance dataset using SMOTE + undersampling
    """
    
    # Check imbalance ratio
    ratio = (y == 1).sum() / len(y)
    print(f"Fault ratio: {ratio:.2%}")
    
    if ratio < 0.2:  # If <20% faulty, use resampling
        
        sampling_strategy = 0.5  # Make faulty = 50% of clean
        
        pipeline = ImbPipeline([
            ('smote', SMOTE(sampling_strategy=sampling_strategy)),
            ('undersample', RandomUnderSampler(sampling_strategy=0.7)),
        ])
        
        X_resampled, y_resampled = pipeline.fit_resample(X, y)
        
        return X_resampled, y_resampled
    
    return X, y
```

### 3. Cross-Validation Strategy

Use stratified k-fold to preserve fault distribution.

```python
from sklearn.model_selection import StratifiedKFold

def evaluate_with_cross_validation(X, y, model_factory, k=5):
    """
    Robust evaluation using stratified k-fold
    """
    
    skf = StratifiedKFold(n_splits=k, shuffle=True, random_state=42)
    
    scores = {
        'auc': [],
        'f1': [],
        'precision': [],
        'recall': [],
    }
    
    for fold, (train_idx, test_idx) in enumerate(skf.split(X, y)):
        X_train, X_test = X.iloc[train_idx], X.iloc[test_idx]
        y_train, y_test = y.iloc[train_idx], y.iloc[test_idx]
        
        model = model_factory()
        model.fit(X_train, y_train)
        
        y_pred = model.predict(X_test)
        y_proba = model.predict_proba(X_test)[:, 1]
        
        scores['auc'].append(roc_auc_score(y_test, y_proba))
        scores['f1'].append(f1_score(y_test, y_pred))
        scores['precision'].append(precision_score(y_test, y_pred))
        scores['recall'].append(recall_score(y_test, y_pred))
        
        print(f"Fold {fold+1}: AUC={scores['auc'][-1]:.3f}, F1={scores['f1'][-1]:.3f}")
    
    return {k: np.mean(v) for k, v in scores.items()}
```

---

## Production Hardening

### 1. Error Handling & Fallbacks

```python
class RobustPipeline:
    def run_with_fallback(self, model_path, output_dir):
        """
        Run pipeline with graceful degradation
        """
        
        try:
            model = ifcopenshell.open(model_path)
        except Exception as e:
            print(f"ERROR: Failed to load IFC: {e}")
            return None
        
        try:
            detections = self.run_detection(model)
        except Exception as e:
            print(f"WARNING: Detection failed, using fallback: {e}")
            detections = self.run_simple_rule_detection(model)
        
        try:
            repaired = self.run_repair(model, detections)
        except Exception as e:
            print(f"WARNING: Repair failed, returning original: {e}")
            repaired = model
        
        try:
            self.validate(repaired)
        except Exception as e:
            print(f"ERROR: Validation failed: {e}")
            return None
        
        return repaired
```

### 2. Logging & Monitoring

```python
import logging

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('repair_pipeline.log'),
        logging.StreamHandler(),
    ]
)

logger = logging.getLogger(__name__)

def log_detection(entity_id, fault_type, scores):
    logger.info(f"Entity #{entity_id}: {fault_type}, scores={scores}")

def log_repair(entity_id, repair_type, before, after):
    logger.info(f"Repaired #{entity_id}: {repair_type}, before={before}, after={after}")
```

### 3. Ablation Study Framework

```python
class AblationStudy:
    def run(self, model_path, include_detectors=['rule', 'ml', 'anomaly']):
        """
        Evaluate with/without specific detectors
        """
        
        results = {}
        
        for subset in itertools.combinations(include_detectors, len(include_detectors)):
            active_detectors = set(subset)
            
            detections = self.detect(
                model_path,
                active_detectors=active_detectors
            )
            
            repaired = self.repair(model_path, detections)
            score = self.evaluate(repaired)
            
            results['_'.join(subset)] = score
        
        return results
```

---

## Competitive Advantages

### 1. Semantic Loss Detection (Autodesk Strategy)

Detect loss of information in repair process.

```python
def compute_semantic_loss(original, repaired):
    """
    Measure how much information was lost/changed
    """
    
    original_entities = set()
    repaired_entities = set()
    
    for entity in original:
        original_entities.add((entity.is_a(), str(entity.get_info())))
    
    for entity in repaired:
        repaired_entities.add((entity.is_a(), str(entity.get_info())))
    
    lost = original_entities - repaired_entities
    gained = repaired_entities - original_entities
    
    loss_ratio = len(lost) / max(1, len(original_entities))
    
    return {
        'lost_count': len(lost),
        'gained_count': len(gained),
        'loss_ratio': loss_ratio,
        'acceptable': loss_ratio < 0.05,  # Allow <5% loss
    }
```

### 2. Custom Rule Packs (Solibri Strategy)

Allow configuration of validation rules per project.

```yaml
# config/rules_residential.yaml
rules:
  wall_thickness:
    type: numeric_range
    attribute: thickness
    min: 0.15
    max: 0.30
  
  door_height:
    type: numeric_range
    attribute: height
    min: 1.8
    max: 2.5
  
  column_spacing:
    type: distance_regularity
    tolerance: 0.5
```

### 3. Explainable AI (SHAP)

Provide explanations for flagged faults.

```python
import shap

def explain_fault_prediction(model, entity_features, top_k=5):
    """
    Use SHAP to explain why entity is faulty
    """
    
    explainer = shap.TreeExplainer(model)
    shap_values = explainer.shap_values(entity_features)
    
    # Get top contributing features
    feature_importance = np.abs(shap_values).mean(axis=0)
    top_features = np.argsort(feature_importance)[-top_k:]
    
    explanation = []
    for feature_idx in top_features:
        feature_name = model.feature_name()[feature_idx]
        contribution = shap_values[feature_idx]
        
        explanation.append({
            'feature': feature_name,
            'contribution': contribution,
            'interpretation': f"{'Increases' if contribution > 0 else 'Decreases'} fault probability"
        })
    
    return explanation
```

### 4. Continuous Learning

Update model with new faults discovered in testing.

```python
def retrain_with_feedback(base_model, new_labeled_data):
    """
    Incrementally retrain model with new examples
    """
    
    # Load existing model
    existing_model = lgb.Booster(model_file='model/lightgbm_model.txt')
    
    # Combine with new data
    X_existing = load_training_data('data/training_set.csv')
    X_new = new_labeled_data
    
    X_combined = pd.concat([X_existing, X_new])
    y_combined = pd.concat([y_existing, y_new])
    
    # Train on combined data
    new_model = lgb.train(
        params,
        lgb.Dataset(X_combined, y_combined),
        init_model=existing_model,  # Continue from existing
        num_boost_round=50,  # Just a few more rounds
    )
    
    # Save updated model
    new_model.save_model('model/lightgbm_model_v2.txt')
    
    return new_model
```

---

## Winning Submission Checklist

- [ ] **Hybrid Detection**: Rules + ML + Anomaly + Constraints + Patterns
- [ ] **Feature Engineering**: Geometry + Graph + Spatial + Domain-specific
- [ ] **Iterative Repair**: Detect → Fix → Re-detect loop
- [ ] **Robust Evaluation**: F1 + Validity + Entity Recovery
- [ ] **Explainability**: Can explain why each entity is flagged
- [ ] **Error Handling**: Graceful degradation if components fail
- [ ] **Documentation**: Clear README + comments
- [ ] **Ablation Study**: Show impact of each detection component
- [ ] **Leaderboard**: Simulate scoring on test set
- [ ] **Submission Format**: Correct JSONL + IFC + PDF report

---

## Reference Implementations

### GitHub repositories for learning:
1. **IfcOpenShell examples**: https://github.com/IfcOpenShell/IfcOpenShell/tree/master/src/examples
2. **LightGBM optimization**: https://github.com/microsoft/LightGBM/tree/master/examples
3. **SHAP interpretability**: https://github.com/slundberg/shap
4. **Scikit-learn ML pipelines**: https://scikit-learn.org/stable/modules/pipeline.html

