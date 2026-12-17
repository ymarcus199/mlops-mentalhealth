# Multilingual Distress Model Comparison (5 Models)

> [!WARNING]
> **Dataset Disclaimer**: The evaluation dataset (`seed_distress.csv`) contains 540 synthetic student messages. Because the dataset is small and curated with clear sentiment markers, test split scores are inherently optimistic. In clinical production with heterogeneous real-world speech, variance will increase.

### 5-Model Performance Scorecard

| Model | Architecture | Accuracy | Macro F1 | Severe Recall | Severe Precision | Severe F1 | Train F1 (Overfit Gap) | 5-Fold CV Severe Recall |
| :--- | :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| **LogisticRegression** | Classical ML (TF-IDF) | 1.000 | 1.000 | **1.000** | 1.000 | 1.000 | 1.000 (+0.000) | 0.986 |
| **SVM (LinearSVC/RBF)** | Classical ML (TF-IDF) | 1.000 | 1.000 | **1.000** | 1.000 | 1.000 | 1.000 (+0.000) | 0.986 |
| **RandomForest** | Classical ML (TF-IDF) | 1.000 | 1.000 | **1.000** | 1.000 | 1.000 | 1.000 (+0.000) | 0.951 |
| **BiLSTM** | Deep Learning (PyTorch) | 0.991 | 0.991 | **0.972** | 1.000 | 0.986 | 1.000 (+0.009) | N/A |
| **1D CNN (TextCNN)** | Deep Learning (PyTorch) | 0.991 | 0.991 | **0.972** | 1.000 | 0.986 | 1.000 (+0.009) | N/A |

### Per-Class Recall Breakdown

| Model | Low Distress Recall | Moderate Distress Recall | Severe Distress Recall |
| :--- | :---: | :---: | :---: |
| **LogisticRegression** | 1.000 | 1.000 | **1.000** |
| **SVM (LinearSVC/RBF)** | 1.000 | 1.000 | **1.000** |
| **RandomForest** | 1.000 | 1.000 | **1.000** |
| **BiLSTM** | 1.000 | 1.000 | **0.972** |
| **1D CNN (TextCNN)** | 1.000 | 1.000 | **0.972** |

### Model Selection & Safety Policy
- **Primary Selection Metric**: Recall on the `severe` distress class (minimizing false negatives in student crises).
- **Deployment Decision**: The live web application continues using the validated baseline (`LogisticRegression` / rule-based fallback). Deep models (`BiLSTM` and `TextCNN`) are preserved as audited research benchmarks and require explicit approval before live swap.