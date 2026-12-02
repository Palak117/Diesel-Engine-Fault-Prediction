"""
AutoGuard AI - Complete Master Technical Viva Q&A PDF Generator
Machine Learning-Based Diesel Engine Fault Prediction and Sensor Forecasting
Author: Palakpreet Kaur | B.Tech CSE (AI/ML), Lovely Professional University
"""

import os
import sys
import re
from pathlib import Path

import reportlab
from reportlab.lib.pagesizes import letter
from reportlab.platypus import (
    SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, PageBreak, KeepTogether, HRFlowable
)
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib import colors
from reportlab.pdfgen import canvas

# ==============================================================================
# NUMBERED CANVAS (RUNNING HEADER & FOOTER WITH DYNAMIC TOTAL PAGES)
# ==============================================================================

class NumberedCanvas(canvas.Canvas):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self._saved_page_states = []

    def showPage(self):
        self._saved_page_states.append(dict(self.__dict__))
        self._startPage()

    def save(self):
        num_pages = len(self._saved_page_states)
        for state in self._saved_page_states:
            self.__dict__.update(state)
            self.draw_page_decorations(num_pages)
            super().showPage()
        super().save()

    def draw_page_decorations(self, page_count):
        if self._pageNumber == 1:
            return  # Suppress running header/footer on cover page

        self.saveState()
        self.setFont("Helvetica-Bold", 7.5)
        self.setFillColor(colors.HexColor("#475569"))

        # Running Header
        self.drawString(36, 756, "AutoGuard AI — Master Project Viva Questions & Answers Guide")
        self.setFont("Helvetica", 7.5)
        self.drawRightString(576, 756, "Palakpreet Kaur | B.Tech CSE (AI/ML) LPU")
        self.setStrokeColor(colors.HexColor("#CBD5E1"))
        self.setLineWidth(0.6)
        self.line(36, 750, 576, 750)

        # Running Footer
        self.line(36, 42, 576, 42)
        self.setFont("Helvetica", 7.5)
        self.setFillColor(colors.HexColor("#64748B"))
        self.drawString(36, 32, "Confidential Project Viva Defense | Diesel Engine ML Diagnostics & Forecasting")
        page_str = f"Page {self._pageNumber} of {page_count}"
        self.drawRightString(576, 32, page_str)
        self.restoreState()


# ==============================================================================
# DATA DEFINITIONS: 14 TOPICS & 114 SPOKEN VIVA QUESTIONS
# ==============================================================================

VIVA_TOPICS = [
    {
        "id": 1,
        "title": "Introduction, Objectives, and Problem Statement",
        "desc": "Foundational understanding of diesel engine diagnostics, air-path coupling, and project motivation.",
        "questions": [
            ("What is AutoGuard AI in simple words?",
             "AutoGuard AI is an integrated machine learning system that monitors diesel engines in real time. It detects whether an engine is healthy or faulty, identifies the exact fault type and severity, forecasts future sensor values, and visualizes the engine status on a 3D digital twin."),
            ("What real-world problem does this project solve?",
             "In modern turbocharged diesel engines, unexpected component failures lead to expensive vehicle breakdowns, high repair costs, and excessive toxic emissions. AutoGuard AI provides early automated diagnosis before a minor degradation turns into catastrophic engine failure."),
            ("Why is fault diagnosis in diesel engines so difficult for traditional rules?",
             "Diesel engines have closely interconnected air-intake, turbocharging, and EGR subsystems where a single fault changes multiple sensor readings simultaneously. Simple threshold rules trigger false alarms because sensor values naturally fluctuate across changing driving speeds and engine loads."),
            ("What are the main objectives of your research project?",
             "The main objectives are: (1) build a binary classifier to screen engine health; (2) build a multiclass classifier to pinpoint specific fault types and severity; (3) forecast 17 sensor channels across multi-step horizons; and (4) provide an interactive 3D digital twin for visual maintenance diagnostics."),
            ("What are the four core software modules in AutoGuard AI?",
             "The four core modules are: (1) Fault Diagnosis (binary and multiclass neural networks); (2) Sensor Forecasting (multi-output Ridge regression); (3) 3D Digital Twin Visualization (WebGL and Three.js); and (4) Monitoring, Fleet Analytics, and Maintenance Retesting."),
            ("Does AutoGuard AI replace human mechanics and automotive engineers?",
             "No, AutoGuard AI serves as an intelligent decision-support assistant for technicians. It pinpoints anomalous subsystems and recommends maintenance actions, but physical mechanical repairs and final sign-offs remain strictly human-led."),
            ("What is the difference between fault detection, fault isolation, and fault forecasting?",
             "Fault detection answers 'Is there a fault?' (binary classification). Fault isolation answers 'Where is the fault and how severe is it?' (ten-class classification). Fault forecasting answers 'What will the sensor readings be in the near future?' (multi-horizon regression)."),
            ("Why is physical engine testing alone not enough for early fault research?",
             "Physical engine testbenches are extremely expensive, hazardous to intentionally damage with severe faults, and cannot easily simulate thousands of hours of rare sensor drifts under repeatable driving conditions.")
        ]
    },
    {
        "id": 2,
        "title": "Dataset, 17 Sensors, and 10 Fault Classes",
        "desc": "Telemetry channels, continuous physical quantities, fault mechanisms, and simulation parameters.",
        "questions": [
            ("Which dataset did you use and where did it come from?",
             "I used the open-access Automotive Diesel Engine Dataset published by Brinkmann et al. (Zenodo, Feb 2026). It was generated using a validated mean-value engine model (MVEM) representing a two-stage turbocharged commercial diesel engine across 15 distinct driving cycles with 1,572,243 samples."),
            ("Why does your project use 17 sensor channels when the raw dataset had 18?",
             "The raw dataset contained 18 physical sensor signals, but exploratory data analysis proved that the exhaust pressure channel (ExPrs) was an exact duplicate of the EGR pressure channel (PrsEGR) across all 1,572,243 rows (correlation 1.0). I removed ExPrs to eliminate redundant collinearity, leaving 17 independent telemetry channels."),
            ("Can you name the key engine sensors used in your model?",
             "Key sensors include engine speed (EngRPM), engine torque (EngTq), mass airflow (MAF), manifold absolute pressure (MAP), EGR gas temperature (TempEGR), exhaust pressure (PrsEGR), exhaust oxygen (O2ConcEx), tailpipe NOx concentration (NOxConcEx), and commanded EGR valve position."),
            ("What are the 10 operating condition classes in AutoGuard AI?",
             "The 10 classes consist of 1 Healthy baseline class and 9 simulated fault classes covering three physical degradation mechanisms across three discrete severity levels."),
            ("What are the three physical fault mechanisms simulated in the dataset?",
             "The three mechanisms are: (1) EGR valve clogging (mechanical restriction in exhaust gas recirculation); (2) MAF sensor low drift (air mass measurement under-reporting); and (3) MAP sensor low drift (intake manifold pressure under-reporting)."),
            ("What are the three severity levels for each fault mechanism?",
             "For EGR clogging: EGVClog_10 (10% restriction), EGVClog_20 (20%), and EGVClog_30 (30%). For MAF drift: MAFLowDrift_70 (-30% error), MAFLowDrift_80 (-20%), and MAFLowDrift_90 (-10%). For MAP drift: MAPLowDrift_70 (-30%), MAPLowDrift_80 (-20%), and MAPLowDrift_90 (-10%)."),
            ("Which driving cycles in the dataset contain fault injections?",
             "Fault injections are confined exclusively to two Real Driving Emissions cycles: Cycle_RDE_Eifel and Cycle_RDE_Eifel2. The remaining 13 driving cycles represent completely healthy nominal operating conditions."),
            ("How many total samples and continuous recording segments are in the dataset?",
             "The dataset contains 1,572,243 continuous temporal samples organized into 33 uninterrupted recording segments."),
            ("Are these measurements from a physical road truck or a computer simulation?",
             "They were generated using an industry-standard Mean-Value Engine Model (MVEM) in simulation. While MVEM accurately models non-linear thermodynamics, real CAN-bus telemetry contains electrical sensor noise and mechanical vibration that will require physical testbench validation.")
        ]
    },
    {
        "id": 3,
        "title": "Data Preprocessing and Feature Engineering (166 Features)",
        "desc": "Physics-informed residuals, causal temporal dynamics, difference operators, and input dimensionality.",
        "questions": [
            ("How many features does your final classification model use?",
             "The final classifier takes exactly 166 features, which is the sum of 102 causal dynamic features and 64 learned physics-residual features."),
            ("What are the 102 causal dynamic features?",
             "They consist of: 17 raw instantaneous sensor signals, 17 backward differences (t minus t-1), and 68 rolling statistical aggregations (mean, standard deviation, minimum, and maximum) calculated over 5-step and 10-step backward time windows."),
            ("What is a 'physics-informed residual' feature?",
             "A physics-informed residual is the mathematical difference between an actual sensor reading and the expected baseline value predicted by a healthy physical engine model. If the engine is operating normally, the residual is near zero; if a component is faulty, the residual spikes."),
            ("How were the 64 learned residual features calculated?",
             "I trained operating-point and cross-sensor Ridge regression baselines strictly on healthy training data. These baselines estimate what sensors like MAF, MAP, and boost temperatures should be based on engine speed and torque; the model inputs are the deviations from these expected values."),
            ("Why are these features called 'causal'?",
             "They are called causal because every feature is computed strictly using current (t) and past (t-k) observations. No future observations are ever referenced, guaranteeing zero temporal data leakage during online operation."),
            ("Why did you calculate rolling statistics over 5 and 10 steps?",
             "Diesel engine thermodynamics exhibit physical inertia: temperatures and pressures do not jump instantly. Five-step and ten-step windows capture short-term rate-of-change and transient stability without introducing excessive latency."),
            ("How does your preprocessing handle missing or corrupted sensor values?",
             "Incoming inputs undergo physical plausibility checks: invalid non-numeric values are converted, and readings outside physical limits are flagged or clipped to valid physical ranges."),
            ("What is boundary replication in your feature pipeline?",
             "When the system starts up or processes the very first incoming reading, historical steps (like t-5) do not exist yet. Boundary replication pads the missing historical slots with the earliest available valid reading so the mathematical pipeline never crashes.")
        ]
    },
    {
        "id": 4,
        "title": "Complete Machine Learning Pipeline & Architecture",
        "desc": "Five-stage operational pipeline, REST APIs, parallel processing, and inference data flow.",
        "questions": [
            ("Walk me through the end-to-end AutoGuard AI machine learning pipeline.",
             "The pipeline has five stages: (1) Telemetry Input receives 17 sensor readings; (2) Preprocessing performs plausibility checks and Z-score conversion; (3) Feature Engineering extracts 166 causal and residual features; (4) Machine Learning models execute binary classification, multiclass classification, and sensor forecasting; and (5) Visualization updates the React dashboard and Three.js 3D Digital Twin."),
            ("Do the classification and forecasting pipelines run sequentially or in parallel?",
             "They execute in parallel in the FastAPI backend. Once the 17-channel input is validated, the feature pipeline feeds the 166-feature vector to the MLP classifiers while the forecasting service processes the 5-step history buffer."),
            ("What validation checks occur before model inference?",
             "Pydantic schemas validate that all 17 expected keys exist with valid numeric types, followed by domain plausibility boundary checks to ensure values like RPM and temperatures are physically realistic."),
            ("How does data flow between the browser and machine learning models?",
             "The React frontend sends sensor payloads via HTTP POST requests to FastAPI REST endpoints (/api/v1/predict and /api/v1/forecast). FastAPI executes the models in CPU memory using Joblib-loaded artifacts and returns structured JSON responses in under 25 milliseconds."),
            ("Why is the pipeline designed to be stateless?",
             "Stateless inference means each API call contains all the information needed for prediction. This ensures horizontal scalability, zero session corruption, and fast cloud container restarts on platforms like Render."),
            ("How does the pipeline handle unexpected server restarts or database disconnects?",
             "The machine learning models are pre-loaded in memory at FastAPI startup, allowing diagnostic inference to continue even if the database logging connection temporarily experiences network jitter.")
        ]
    },
    {
        "id": 5,
        "title": "Binary and Multiclass MLP Neural Network Models",
        "desc": "Architectures, layer dimensions, activation functions, loss formulations, and decision thresholds.",
        "questions": [
            ("What machine learning architecture is used for engine fault classification?",
             "AutoGuard AI uses supervised Multilayer Perceptrons (MLPs), which are fully connected deep artificial neural networks implemented in scikit-learn."),
            ("What is the exact architecture of the Binary Classifier?",
             "The binary MLP has an input layer of 166 features, followed by two hidden layers of 128 and 64 neurons with ReLU activations, and a single output neuron with a Sigmoid activation function."),
            ("What is the exact architecture of the Multiclass Classifier?",
             "The multiclass MLP has an input layer of 166 features, two hidden layers of 192 and 96 neurons with ReLU activations, and an output layer of 10 neurons with a Softmax activation function."),
            ("Why did you use ReLU activation for the hidden layers?",
             "ReLU (Rectified Linear Unit) avoids the vanishing gradient problem, computes extremely fast because it is simply max(0, x), and allows the neural network to learn complex non-linear thermodynamic interactions."),
            ("What loss functions were used to train the two neural networks?",
             "The binary classifier was trained using Binary Cross-Entropy loss. The multiclass classifier was trained using Categorical Cross-Entropy loss."),
            ("What optimizer and training hyperparameters did you choose?",
             "Both models were trained using the Adam optimizer with an initial learning rate of 0.001, a batch size of 2048 samples, L2 weight decay of 0.001, and early stopping with patience of 10 iterations."),
            ("What is the decision threshold for the binary model, and why is it 0.45 instead of 0.50?",
             "The canonical threshold is 0.50, but I selected an operational threshold of tau = 0.45 using the inner validation set. Setting tau = 0.45 increases sensitivity to early subtle faults while still maintaining an outstanding 99.56% fault precision."),
            ("How does the multiclass model assign the predicted class?",
             "It uses the argmax decision rule: whichever of the 10 Softmax output probabilities is highest is selected as the predicted operating condition."),
            ("How did you balance the training data for binary classification?",
             "The training data was balanced by keeping all 294,840 healthy samples and selecting exactly 294,840 faulty samples via stratified sampling across the nine fault classes, resulting in 589,680 balanced training rows."),
            ("Why did you NOT balance the multiclass training data?",
             "The multiclass model was trained on the natural class distribution so that it learns the true operational prevalence of healthy driving versus rare fault injections.")
        ]
    },
    {
        "id": 6,
        "title": "Multi-Output Ridge Regression Sensor Forecasting",
        "desc": "L2 regularization, multi-output closed-form regression, 170-dim feature inputs, and point forecasts.",
        "questions": [
            ("What algorithm is used for sensor forecasting and why?",
             "AutoGuard AI uses multi-output Ridge Regression. It was chosen because it handles collinear multi-sensor inputs cleanly via L2 regularization, trains rapidly using a closed-form analytical solution, and delivers sub-millisecond inference."),
            ("What are the inputs and outputs of the forecasting model?",
             "The input is a 170-dimensional feature vector derived from the 5-reading historical window. The output consists of 68 continuous predicted values: exactly 17 sensor channels forecasted at 4 distinct future horizons (+1, +3, +5, and +10 steps)."),
            ("What is the mathematical formulation of Ridge Regression?",
             "Ridge minimizes the penalized residual sum of squares: Loss = ||Y - X*W||^2 + alpha * ||W||^2. The closed-form analytical weight solution is W = (X^T * X + alpha * I)^(-1) * X^T * Y."),
            ("How was the regularization parameter alpha = 10.0 chosen?",
             "Alpha was selected through grid search across candidate values of 10.0, 100.0, and 500.0 evaluated on the inner validation partition; alpha = 10.0 yielded the lowest validation RMSE."),
            ("Why use a single multi-output Ridge model instead of 68 separate regression models?",
             "A multi-output model shares the feature covariance matrix (X^T * X + alpha * I), allowing all 68 predictions to be computed in a single fast matrix multiplication rather than 68 independent model passes."),
            ("Does your forecasting model output uncertainty intervals (like 95% confidence bands)?",
             "No, the current implementation produces deterministic point forecasts. Adding probabilistic uncertainty quantification using conformal prediction or quantile regression is part of my future work."),
            ("How are forecasted standardized Z-scores converted back into physical units for display?",
             "They are inverted using the inverse Z-score formula: x_pred = (z_pred * sigma_cal) + mu_cal, converting the standardized predictions back into RPM, degrees Celsius, and kiloPascals for technician interpretation."),
            ("What is the forecasting model's latency during live serving?",
             "Because Ridge regression inference is a single matrix-vector dot product, execution takes less than 2 milliseconds on a standard CPU.")
        ]
    },
    {
        "id": 7,
        "title": "Model Comparison, Benchmarking & Model Selection",
        "desc": "Empirical comparison with Logistic Regression, ExtraTrees, HistGradientBoosting, XGBoost, and CatBoost.",
        "questions": [
            ("Which machine learning models did you benchmark during development?",
             "I benchmarked six distinct classifier families: Logistic Regression, ExtraTrees, HistGradientBoosting, XGBoost, CatBoost, and Multilayer Perceptron (MLP) across five feature views."),
            ("Why did you select MLP over tree-based ensembles like XGBoost or CatBoost for production?",
             "While XGBoost and HistGradientBoosting showed slightly higher training accuracy, MLP demonstrated superior cross-cycle generalization (92.81% accuracy on unseen driving cycles), smoother continuous probability calibration, smaller serialized file size, and sub-millisecond inference."),
            ("How did Logistic Regression perform compared to MLP?",
             "Logistic Regression achieved only 79.11% validation accuracy on raw signals and 83.86% on causal features. It struggled because engine thermodynamic relationships are highly non-linear and cannot be separated by a simple linear hyperplane."),
            ("How did ExtraTrees perform in your experiments?",
             "ExtraTrees suffered from significant overfitting: it achieved nearly 88.5% training accuracy but dropped to 79.5% on validation, showing that unpruned randomized trees memorize specific driving cycles rather than learning general physics."),
            ("Which feature view gave the best performance across all models?",
             "The combined 166-feature view (102 causal dynamic + 64 physics-informed residuals) achieved the highest accuracy, ROC-AUC, and F1-score across every single candidate model family."),
            ("Why not use LSTM or Recurrent Neural Networks for forecasting?",
             "LSTMs require substantial compute for training, suffer from higher inference latency, and are prone to hidden-state drift in production. Multi-output Ridge achieved an exceptional R² of 0.9808 at +1 step in under 2 milliseconds, making it vastly more practical for real-time serving."),
            ("Did you evaluate ARIMA or Prophet for time-series forecasting?",
             "ARIMA and Prophet are univariate models that cannot capture cross-channel coupling between engine speed, mass airflow, and manifold pressure. They also cannot update in real-time at 100 Hz frequencies.")
        ]
    },
    {
        "id": 8,
        "title": "Chronological Partitioning, Cross-Validation, K-Fold & Data Leakage",
        "desc": "Temporal split integrity, intra-recording partitions, data leakage prevention, and Leave-One-Cycle-Out.",
        "questions": [
            ("How was the dataset split between training, validation, and testing?",
             "The dataset was partitioned chronologically within each of the 33 continuous recording segments: the first 60% was allocated to inner training (943,326 samples), the next 20% to inner validation (314,442 samples), and the final 20% strictly reserved for independent testing (314,475 samples)."),
            ("Why did you NOT use standard K-Fold cross-validation or random train_test_split?",
             "In time-series telemetry, adjacent sensor readings are highly correlated. Random shuffling causes massive temporal data leakage because the model would train on reading t and test on reading t+1, falsely inflating performance. Chronological splitting strictly tests on future unseen time steps."),
            ("What is the Cross-Driving-Cycle robustness experiment?",
             "It is a strict Leave-One-RDE-Cycle-Out validation: models trained exclusively on Cycle_RDE_Eifel were tested on the unseen Cycle_RDE_Eifel2, and vice versa. This proved the models learn general engine fault physics rather than memorizing a single driving route."),
            ("What were the results of the cross-driving-cycle test?",
             "When trained on Eifel and tested on Eifel2, the binary model achieved 92.81% accuracy and 92.99% balanced accuracy; the multiclass model achieved 91.57% accuracy and 92.19% macro F1. In the reverse direction, accuracy was 92.59% and 90.79% respectively."),
            ("How did you ensure feature transformers did not cause data leakage?",
             "All feature transformers—including StandardScaler and the PhysicsResidualTransformer—were fitted strictly on training data only. The test partition was transformed using the frozen parameters learned from the training set."),
            ("What is the 'inherited global standardization' limitation acknowledged in your paper?",
             "Before the dataset was published on Zenodo, the original authors standardized 16 of the raw channels using healthy observations across the complete simulation duration. While our downstream transformers are strictly leak-free, this upstream characteristic is transparently documented as an inherited limitation."),
            ("Why did you exclude the last observations of each segment during forecasting evaluation?",
             "When evaluating a +10-step forecast, the final 10 samples of a recording segment do not have 10 future ground-truth steps to compare against. They were cleanly excluded to prevent boundary distortion.")
        ]
    },
    {
        "id": 9,
        "title": "Evaluation Metrics (Accuracy, Precision, Recall, F1, ROC-AUC, MAE, RMSE, R²)",
        "desc": "Performance metrics, confusion matrix values, mathematical definitions, and class-wise breakdowns.",
        "questions": [
            ("What are the final reported metrics for your Binary Classifier on the independent test set?",
             "On the 314,475 test samples, the binary classifier achieved: 89.24% Accuracy, 92.54% Balanced Accuracy, 99.56% Fault Precision, 86.33% Fault Recall, 92.47% Fault F1-score, 98.74% Specificity, 0.9426 ROC-AUC, and 0.9842 PR-AUC."),
            ("What are the exact numbers in your binary confusion matrix?",
             "Out of 314,475 test samples: True Healthy = 72,798; True Faulty = 207,847; False Positives = 927; and False Negatives = 32,903."),
            ("Why is Fault Precision (99.56%) so high, and what does it mean practically?",
             "It means that when AutoGuard AI flags an engine as faulty, it is correct 99.56% of the time, producing only 927 false alarms out of over 208,000 predictions. This eliminates unnecessary, costly shop inspections."),
            ("What are the final reported metrics for your Multiclass Classifier?",
             "On the independent test set, the 10-class model achieved: 77.60% Overall Accuracy, 74.08% Balanced Accuracy, 86.39% Macro Precision, 74.08% Macro Recall, and 78.03% Macro F1-score."),
            ("Which fault classes were easiest and hardest for the multiclass model to identify?",
             "Manifold pressure (MAP) sensor drift was easiest, achieving F1-scores of 0.98, 0.96, and 0.88. The hardest were mild 10% EGR clogging (F1 = 0.58) and mild 70% MAF drift (F1 = 0.60) because minor degradation closely mimics healthy engine transients."),
            ("What is the difference between standard Accuracy and Balanced Accuracy?",
             "Standard Accuracy is simply total correct divided by total samples. Balanced Accuracy is the unweighted average of recall across each class: (Sensitivity + Specificity) / 2, which prevents an imbalanced majority class from masking poor minority performance."),
            ("Define Precision and Recall in the context of engine fault screening.",
             "Precision = True Faults / (True Faults + False Alarms): out of all flagged engines, how many were actually broken? Recall = True Faults / (True Faults + Missed Faults): out of all broken engines, how many did the AI successfully catch?"),
            ("What is F1-score and why is it preferred over accuracy for imbalanced data?",
             "F1-score is the harmonic mean of precision and recall: 2 * (Precision * Recall) / (Precision + Recall). It penalizes extreme imbalances where a naive model predicts only the majority class."),
            ("What is ROC-AUC and PR-AUC, and what were your scores?",
             "ROC-AUC measures the model's ability to separate classes across all possible decision thresholds (AutoGuard AI achieved 0.9426). PR-AUC plots Precision vs Recall and is superior for class imbalance (AutoGuard AI achieved 0.9842)."),
            ("What is the Coefficient of Determination (R²) and what does an R² of 0.9808 mean?",
             "R² measures the proportion of variance in the dependent variable explained by the model: R² = 1 - (SS_res / SS_tot). An R² of 0.9808 at +1 step means the Ridge model explains 98.08% of all future sensor variability."),
            ("What is the difference between MAE and RMSE in forecasting?",
             "MAE (Mean Absolute Error) is the average linear error magnitude. RMSE (Root Mean Squared Error) squares the errors before averaging, penalizing large outlier prediction spikes more severely.")
        ]
    },
    {
        "id": 10,
        "title": "Dual Input Modes: Physical Measurements & Standardized Z-Scores",
        "desc": "Calibrated input pipeline, Z-score formulas, calibration baseline constants, and mathematical parity.",
        "questions": [
            ("What are the two input modes supported by AutoGuard AI?",
             "AutoGuard AI supports: (1) Standardized Z-score mode (unitless statistical deviations used by ML models) and (2) Physical Measurement mode (real engineering units like RPM, °C, kPa, g/s, and %)."),
            ("Why is supporting both physical units and Z-scores necessary?",
             "Machine learning models require normalized zero-mean unit-variance numbers to prevent high-magnitude signals (like 4000 RPM) from dominating low-magnitude signals (like 5% oxygen). However, human mechanics require real units like 90°C and 250 kPa to make maintenance decisions."),
            ("What formula converts physical sensor measurements into Z-scores?",
             "The transformation formula is: z_i = (x_i - mu_cal,i) / sigma_cal,i, where x_i is the measured physical value, mu_cal,i is the calibration mean, and sigma_cal,i is the calibration standard deviation."),
            ("How is the commanded EGR valve position handled during Z-score conversion?",
             "EGR position uses an identity mapping with physical clipping between 0% and 75% because it is an explicit control command percentage rather than an unconstrained thermodynamic state."),
            ("Where did the calibration means and standard deviations come from?",
             "They were pre-calculated strictly from healthy nominal driving cycles in the development dataset partition, establishing the baseline distribution of a properly functioning engine."),
            ("How did you verify that both input modes give identical model predictions?",
             "I implemented automated dual-mode verification tests in the backend: passing matched physical values and their calculated Z-scores through the API yields identical fault probabilities and classification labels to four decimal places."),
            ("What happens if a user inputs a physical value that violates physical limits (e.g., negative RPM)?",
             "The backend physical plausibility validator intercepts the request, rejects impossible readings with an HTTP 422 Unprocessable Entity error, and alerts the user to sensor failure or input error.")
        ]
    },
    {
        "id": 11,
        "title": "Multi-Horizon Forecasting (+1, +3, +5, +10 Steps) Dynamics",
        "desc": "Multi-step prediction performance, error degradation, temporal horizons, and buffer mismatch.",
        "questions": [
            ("What are the four forecasting horizons in AutoGuard AI?",
             "The four horizons are +1 time step, +3 time steps, +5 time steps, and +10 time steps ahead."),
            ("What do these time steps represent in real wall-clock time?",
             "In the MVEM simulation sampled at 100 Hz (10 ms per step), +1 step represents 0.01 seconds, +3 steps represents 0.03 seconds, +5 steps represents 0.05 seconds, and +10 steps represents 0.10 seconds ahead."),
            ("What are the exact forecasting performance numbers across the four horizons?",
             "At +1 step: Mean R² = 0.9808, MAE = 0.1812, RMSE = 0.3922. At +3 steps: Mean R² = 0.9486, MAE = 0.4438, RMSE = 0.6464. At +5 steps: Mean R² = 0.9042, MAE = 0.6938, RMSE = 0.9444. At +10 steps: Mean R² = 0.7935, MAE = 1.0927, RMSE = 1.4319."),
            ("Why does forecasting accuracy decrease and error increase as the horizon grows longer?",
             "Because of dynamic entropy and external driver inputs: short-term sensor momentum is highly predictable, but over 10 steps, driver throttle changes, gear shifts, and braking inject unpredictable external dynamics that cannot be inferred from past telemetry alone."),
            ("Which sensor channel had the lowest forecasting R² at +10 steps?",
             "Exhaust gas temperature (ExTemp) and intake throttle position had lower R² (minimum sensor R² dropped to 0.1029) because throttle movements are abrupt driver commands rather than smooth thermodynamic states."),
            ("How does the online forecasting service maintain history during live inference?",
             "The backend maintains a rolling FIFO history buffer of the last five consecutive readings for each registered engine. When a new reading arrives, it updates the buffer and executes multi-step inference."),
            ("What is the 'history buffer mismatch' acknowledged in your paper?",
             "During offline training, features were computed using historical lags up to t-9. In the online serving backend, memory constraints led to using a 5-reading buffer with boundary replication for older lags. This slight feature mismatch is documented in Section V-B.")
        ]
    },
    {
        "id": 12,
        "title": "Full-Stack Architecture: React, FastAPI, Neon PostgreSQL & 3D Digital Twin",
        "desc": "System architecture, REST APIs, WebGL 3D rendering, database schemas, and microservice integration.",
        "questions": [
            ("What technologies make up the full-stack architecture of AutoGuard AI?",
             "The frontend is built with React 19 and Vite; the backend is powered by FastAPI (Python 3.10); the persistent database is Neon Serverless PostgreSQL; and 3D visualization uses Three.js and WebGL."),
            ("What primary RESTful endpoints does the FastAPI backend expose?",
             "Key endpoints include: /api/v1/predict (fault classification), /api/v1/forecast (multi-step sensor forecasting), /api/v1/engines (engine registration and state), /api/v1/maintenance (work order management), and /health."),
            ("What is the 3D Digital Twin and what purpose does it serve?",
             "The 3D Digital Twin is an interactive browser-based WebGL model of a commercial diesel engine. It translates abstract sensor numbers into visual component health states so technicians can instantly see which mechanical subassembly is malfunctioning."),
            ("What are the 11 engine subsystems represented in the 3D Digital Twin?",
             "The 11 subsystems are: Air Intake, Compressor, Intercooler (CAC), Intake Throttle, Intake Manifold, Combustion Cylinder Block, Exhaust Manifold, High-Pressure Turbine, Low-Pressure Turbine, EGR Cooler, and EGR Valve."),
            ("How do the color states work on the 3D Digital Twin?",
             "Subassemblies dynamically update their materials based on live diagnostic outputs: Green indicates Healthy, Amber/Orange indicates Warning or Mild Degradation, Red indicates Severe Fault, and Grey indicates Inactive/Standby."),
            ("What data is stored in Neon PostgreSQL?",
             "Neon PostgreSQL persistently stores: registered engine profiles, chronological telemetry streams, binary and multiclass prediction logs, forecast runs, diagnostic alerts, and maintenance work orders."),
            ("How does the React frontend interact with the 3D canvas?",
             "React manages the application state and UI overlays, passing diagnostic telemetry and fault probability scores down as props to the Three.js canvas component, which updates shader colors and mesh animations."),
            ("How does the backend prevent CORS and rate-limiting issues?",
             "FastAPI implements CORSMiddleware with whitelisted frontend origins and custom exponential backoff retry logic (handling HTTP 429 Too Many Requests) in the frontend API client.")
        ]
    },
    {
        "id": 13,
        "title": "Fault Detection, Maintenance Retesting, Work Orders & Fleet Management",
        "desc": "Diagnostic workflows, maintenance verification, closed-loop retesting, and fleet telemetry aggregation.",
        "questions": [
            ("What happens in the system when an engine fault is detected?",
             "When the binary classifier outputs a fault probability >= 0.45, the system: (1) flags the engine as FAULTY; (2) runs the multiclass classifier to isolate the fault; (3) turns the affected 3D engine components red; (4) logs a diagnostic incident in PostgreSQL; and (5) prompts the creation of a maintenance work order."),
            ("What is 'Maintenance Retesting' in AutoGuard AI?",
             "Maintenance retesting is a closed-loop verification workflow: after a technician performs a repair (like cleaning an EGR valve or replacing a MAF sensor), new telemetry is submitted to verify that fault probability drops below 0.45 and health status returns to Green."),
            ("Does maintenance retesting physically verify that the engine is repaired?",
             "No, it provides software-level telemetry verification based on incoming sensor readings. It confirms that the reported sensor values match healthy operational physics, but cannot replace physical inspection by a certified mechanic."),
            ("What fields are tracked in a Maintenance Work Order?",
             "Work orders track: Work Order ID, Engine ID, Detected Fault Type, Severity Level, Creation Timestamp, Assigned Technician Notes, Status (Open, In-Progress, Resolved), and Post-Maintenance Retest Verdict."),
            ("How does the Fleet Management view work?",
             "The Fleet Management dashboard aggregates telemetry across all registered engines, displaying fleet-wide health percentages, active fault distributions, maintenance schedules, and sorting engines by highest failure risk.")
        ]
    },
    {
        "id": 14,
        "title": "System Testing, Live Deployment, Critical Limitations & Future Scope",
        "desc": "Render cloud deployment, automated test suites, physical testbench limits, RUL, and future work.",
        "questions": [
            ("Where and how is AutoGuard AI deployed live?",
             "The frontend is deployed on Render as a static web service (https://autoguard-ai-frontend-h74t.onrender.com), the backend is deployed as a Dockerized FastAPI service on Render (https://autoguard-ai-backend-h74t.onrender.com), connected to Neon Serverless PostgreSQL."),
            ("What automated testing was conducted on the project?",
             "I implemented comprehensive test suites including: Pytest backend unit tests for preprocessing and calibration, API endpoint integration tests, physical plausibility stress tests, and automated Playwright browser tests verifying live dual-mode forecasting and 3D rendering."),
            ("What are the primary limitations of your current research?",
             "The primary limitations are: (1) evaluated on MVEM simulation telemetry rather than physical vehicle road tests; (2) inherited global standardization in 16 source benchmark channels; (3) offline training vs online 5-reading buffer mismatch; and (4) deterministic point forecasting without confidence intervals."),
            ("Why is Remaining Useful Life (RUL) estimation outside the present scope?",
             "RUL estimation requires run-to-failure degradation datasets tracking a component continuously from brand new until complete breakdown. The Brinkmann benchmark contains discrete stepped fault injections rather than continuous multi-thousand-hour wear trajectories."),
            ("What is your planned future work for AutoGuard AI?",
             "Future work will focus on: (1) physical engine testbench validation with real SAE J1939 CAN bus telemetry; (2) conformal prediction to output probabilistic uncertainty bounds; (3) edge deployment on automotive microcontrollers (ARM Cortex / NVIDIA Jetson); and (4) transient thermal modeling in the 3D Digital Twin."),
            ("What is the single most important technical claim you can defend in your viva?",
             "I can confidently defend that AutoGuard AI successfully integrates physics-informed residual feature engineering, high-precision neural classification (89.24% accuracy, 99.56% precision), sub-millisecond multi-horizon sensor forecasting, and real-time 3D visualization into a single unified full-stack application.")
        ]
    }
]

# ==============================================================================
# MAIN PDF BUILD SCRIPT
# ==============================================================================

def build_pdf(output_pdf_path: str):
    print(f"Generating AutoGuard AI Viva PDF -> {output_pdf_path}")

    doc = SimpleDocTemplate(
        output_pdf_path,
        pagesize=letter,
        leftMargin=36,
        rightMargin=36,
        topMargin=46,
        bottomMargin=48
    )

    # Color Palette
    C_NAVY_DARK = colors.HexColor("#0B132B")
    C_NAVY = colors.HexColor("#0F172A")
    C_BLUE = colors.HexColor("#0284C7")
    C_SLATE = colors.HexColor("#1E293B")
    C_MUTED = colors.HexColor("#64748B")
    C_LIGHT_BG = colors.HexColor("#F8FAFC")
    C_ALT_ROW = colors.HexColor("#F1F5F9")
    C_BORDER = colors.HexColor("#CBD5E1")
    C_BORDER_LIGHT = colors.HexColor("#E2E8F0")
    C_RED = colors.HexColor("#DC2626")
    C_AMBER = colors.HexColor("#B45309")
    C_GREEN = colors.HexColor("#16A34A")

    # Typography Stylesheet
    styles = getSampleStyleSheet()

    title_badge_style = ParagraphStyle(
        "TitleBadge",
        parent=styles["Normal"],
        fontName="Helvetica-Bold",
        fontSize=8,
        leading=10,
        textColor=C_BLUE,
        spaceAfter=3,
        textTransform="uppercase"
    )

    title_style = ParagraphStyle(
        "DocTitle",
        parent=styles["Normal"],
        fontName="Helvetica-Bold",
        fontSize=17,
        leading=21,
        textColor=C_NAVY,
        spaceAfter=3
    )

    subtitle_style = ParagraphStyle(
        "DocSubtitle",
        parent=styles["Normal"],
        fontName="Helvetica",
        fontSize=9,
        leading=12.5,
        textColor=colors.HexColor("#334155"),
        spaceAfter=7
    )

    meta_key_style = ParagraphStyle(
        "MetaKey",
        parent=styles["Normal"],
        fontName="Helvetica-Bold",
        fontSize=7.5,
        leading=10,
        textColor=C_NAVY
    )

    meta_val_style = ParagraphStyle(
        "MetaVal",
        parent=styles["Normal"],
        fontName="Helvetica",
        fontSize=7.5,
        leading=10,
        textColor=C_SLATE
    )

    sec_banner_style = ParagraphStyle(
        "SecBanner",
        parent=styles["Normal"],
        fontName="Helvetica-Bold",
        fontSize=9.5,
        leading=12.5,
        textColor=colors.white
    )

    sec_desc_style = ParagraphStyle(
        "SecDesc",
        parent=styles["Normal"],
        fontName="Helvetica-Oblique",
        fontSize=7.5,
        leading=10.5,
        textColor=colors.HexColor("#475569"),
        spaceAfter=5
    )

    q_title_style = ParagraphStyle(
        "QTitle",
        parent=styles["Normal"],
        fontName="Helvetica-Bold",
        fontSize=8.5,
        leading=11.5,
        textColor=C_NAVY
    )

    a_text_style = ParagraphStyle(
        "AText",
        parent=styles["Normal"],
        fontName="Helvetica",
        fontSize=8,
        leading=11,
        textColor=C_SLATE,
        spaceAfter=2
    )

    tbl_hdr_style = ParagraphStyle(
        "TblHdr",
        parent=styles["Normal"],
        fontName="Helvetica-Bold",
        fontSize=7,
        leading=9,
        textColor=colors.white,
        alignment=1  # Center
    )

    tbl_cell_style = ParagraphStyle(
        "TblCell",
        parent=styles["Normal"],
        fontName="Helvetica",
        fontSize=7,
        leading=9,
        textColor=C_SLATE
    )

    tbl_cell_center = ParagraphStyle(
        "TblCellCenter",
        parent=styles["Normal"],
        fontName="Helvetica",
        fontSize=7,
        leading=9,
        textColor=C_SLATE,
        alignment=1
    )

    tbl_cell_bold_center = ParagraphStyle(
        "TblCellBoldCenter",
        parent=styles["Normal"],
        fontName="Helvetica-Bold",
        fontSize=7,
        leading=9,
        textColor=C_NAVY,
        alignment=1
    )

    callout_hdr_style = ParagraphStyle(
        "CalloutHdr",
        parent=styles["Normal"],
        fontName="Helvetica-Bold",
        fontSize=8.5,
        leading=11,
        textColor=C_RED
    )

    callout_txt_style = ParagraphStyle(
        "CalloutTxt",
        parent=styles["Normal"],
        fontName="Helvetica",
        fontSize=7.5,
        leading=10.5,
        textColor=C_SLATE
    )

    elevator_hdr_style = ParagraphStyle(
        "ElevatorHdr",
        parent=styles["Normal"],
        fontName="Helvetica-Bold",
        fontSize=8.5,
        leading=11,
        textColor=C_BLUE
    )

    story = []

    # ==========================================================================
    # 1. COVER PAGE / EXECUTIVE BRIEFING BLOCK
    # ==========================================================================
    story.append(Paragraph("INTEGRATED AI DIAGNOSTIC PLATFORM • B.TECH CSE (AI/ML) RESEARCH VIVA DEFENSE", title_badge_style))
    story.append(Paragraph("AutoGuard AI: Machine Learning-Based Diesel Engine Fault Prediction and Sensor Forecasting", title_style))
    story.append(Paragraph("Complete Technical Viva Questions & Answers Guide (114 Spoken Answers, Mathematical Formulations & Defense)", subtitle_style))

    # Metadata Card Table
    meta_data = [
        [
            Paragraph("<b>Candidate:</b> Palakpreet Kaur (B.Tech AI/ML)", meta_key_style),
            Paragraph("<b>Institution:</b> Lovely Professional University, Punjab, India", meta_key_style)
        ],
        [
            Paragraph("<b>Primary Research Paper:</b> INT395 Published Report (Feb 2026)", meta_val_style),
            Paragraph("<b>Domain:</b> Heavy-Duty Automotive AI & Cyber-Physical Diagnostics", meta_val_style)
        ],
        [
            Paragraph("<b>Target System:</b> 2-Stage Turbocharged Diesel Engine (MVEM Model)", meta_val_style),
            Paragraph("<b>Input Modes:</b> Dual-Mode (Physical Units & Calibrated Z-Scores)", meta_val_style)
        ],
        [
            Paragraph("<b>Evaluated Dataset:</b> Brinkmann et al. (1,572,243 rows, 15 driving cycles)", meta_val_style),
            Paragraph("<b>Deployment:</b> Live on Render (Frontend & FastAPI Backend + Neon DB)", meta_val_style)
        ]
    ]
    meta_table = Table(meta_data, colWidths=[270, 270])
    meta_table.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, -1), C_LIGHT_BG),
        ('BOX', (0, 0), (-1, -1), 0.8, C_BORDER),
        ('INNERGRID', (0, 0), (-1, -1), 0.5, C_BORDER_LIGHT),
        ('TOPPADDING', (0, 0), (-1, -1), 3),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 3),
        ('LEFTPADDING', (0, 0), (-1, -1), 6),
        ('RIGHTPADDING', (0, 0), (-1, -1), 6),
    ]))
    story.append(meta_table)
    story.append(Spacer(1, 6))

    # How to Use & Examiner Mindset
    intro_p1 = (
        "<b>How to Use This Viva Guide:</b> Questions are organized into 14 progressive topics matching an oral university defense: "
        "Problem Scope &rarr; Dataset & Telemetry &rarr; Preprocessing &rarr; Pipeline &rarr; Neural Network Models &rarr; "
        "Sensor Forecasting &rarr; Model Benchmarking &rarr; Validation Integrity &rarr; Metrics & Confusion Matrix &rarr; "
        "Dual Modes &rarr; Forecasting Dynamics &rarr; Full-Stack & 3D Digital Twin &rarr; Maintenance Retesting &rarr; Deployment & Limits. "
        "Every response is strictly <b>1–3 sentences of simple, spoken English</b> that you can speak directly in front of examiners. "
        "Formulas, confusion matrix figures, and verified test results reflect actual repository and research paper values."
    )
    story.append(Paragraph(intro_p1, a_text_style))
    story.append(Spacer(1, 4))

    # Critical Weak Spots Alert Box
    weak_spots_content = [
        [Paragraph("<b>CRITICAL EXAMINER ALERT: 5 VULNERABLE WEAK SPOTS & SPOKEN DEFENSE STRATEGY</b>", callout_hdr_style)],
        [Paragraph(
            "<b>1. Simulation Data vs Real Physical Truck:</b> The dataset was generated using a Mean-Value Engine Model (MVEM), not physical on-road trucks. "
            "<i>Spoken Defense:</i> Acknowledge directly. Explain that MVEM accurately captures non-linear thermodynamics and allows repeatable, dangerous fault testing. Physical CAN-bus validation (SAE J1939) is documented as our primary future work.",
            callout_txt_style
        )],
        [Paragraph(
            "<b>2. Inherited Global Standardization in Benchmark:</b> The original Zenodo dataset creators normalized 16 signals across the entire duration before publishing. "
            "<i>Spoken Defense:</i> State that while AutoGuard AI fit all downstream scalers and residual transformers strictly on training data only, this inherited characteristic is formally documented as a source-data limitation.",
            callout_txt_style
        )],
        [Paragraph(
            "<b>3. History Buffer Mismatch (Offline vs Online):</b> Offline training used historical lags up to t-9, while online serving uses a 5-reading buffer with boundary replication. "
            "<i>Spoken Defense:</i> Explain that a 5-step rolling window was chosen for sub-millisecond API response times and memory efficiency; boundary replication smoothly pads earlier lags without system crashes.",
            callout_txt_style
        )],
        [Paragraph(
            "<b>4. Deterministic Point Forecasts (No Confidence Bands):</b> The Ridge forecaster predicts exact point numbers without 95% uncertainty bounds. "
            "<i>Spoken Defense:</i> Defend that Ridge regression provides ultra-fast linear point predictions (R² = 0.9808 at +1 step); adding conformal prediction for probabilistic bounds is scheduled for future work.",
            callout_txt_style
        )],
        [Paragraph(
            "<b>5. Maintenance Retesting is Software Verification:</b> Retesting evaluates subsequent sensor readings, not physical wrench repairs. "
            "<i>Spoken Defense:</i> Clarify that retesting is automated software-level telemetry reassessment to confirm sensor readings have returned to healthy physics; it does not replace a physical mechanic's inspection.",
            callout_txt_style
        )]
    ]
    weak_spots_table = Table(weak_spots_content, colWidths=[540])
    weak_spots_table.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, -1), colors.HexColor("#FEF2F2")),
        ('BOX', (0, 0), (-1, -1), 1, colors.HexColor("#F87171")),
        ('LINEBELOW', (0, 0), (-1, 0), 0.8, colors.HexColor("#FCA5A5")),
        ('TOPPADDING', (0, 0), (-1, -1), 2.5),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 2.5),
        ('LEFTPADDING', (0, 0), (-1, -1), 5),
        ('RIGHTPADDING', (0, 0), (-1, -1), 5),
    ]))
    story.append(weak_spots_table)
    story.append(Spacer(1, 5))

    # Executive Elevator Pitch Callout Box
    elevator_content = [
        [Paragraph("<b>EXECUTIVE ELEVATOR PITCH: 30-SECOND VIVA OPENING STATEMENT</b>", elevator_hdr_style)],
        [Paragraph(
            "<i>\"AutoGuard AI is an integrated machine learning framework for diesel engine health monitoring and predictive maintenance. In modern turbocharged engines, complex subsystem interactions make early fault diagnosis difficult. AutoGuard AI processes 17 continuous sensor channels through physical and Z-score modes, extracts 166 causal and physics-residual features, and executes binary fault screening (89.24% accuracy, 99.56% precision) and ten-class fault identification (77.60% accuracy). It forecasts future sensor values across multi-step horizons (R² = 0.9808) and couples predictive intelligence with an interactive Three.js 3D Digital Twin representing 11 engine subsystems, backed by FastAPI, React, and Neon PostgreSQL.\"</i>",
            callout_txt_style
        )]
    ]
    elevator_table = Table(elevator_content, colWidths=[540])
    elevator_table.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, -1), colors.HexColor("#F0F9FF")),
        ('BOX', (0, 0), (-1, -1), 1, colors.HexColor("#38BDF8")),
        ('LINEBELOW', (0, 0), (-1, 0), 0.8, colors.HexColor("#7DD3FC")),
        ('TOPPADDING', (0, 0), (-1, -1), 3),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 3),
        ('LEFTPADDING', (0, 0), (-1, -1), 5),
        ('RIGHTPADDING', (0, 0), (-1, -1), 5),
    ]))
    story.append(elevator_table)

    # Hard PageBreak to begin Topic 1 cleanly on Page 2
    story.append(PageBreak())

    # ==========================================================================
    # HELPER: SECTION BANNER & Q&A RENDERER
    # ==========================================================================
    def render_section_banner(sec_id: int, title: str):
        banner_content = [[
            Paragraph(f"<b>TOPIC {sec_id}: {title.upper()}</b>", sec_banner_style)
        ]]
        t = Table(banner_content, colWidths=[540])
        t.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, -1), C_NAVY),
            ('TOPPADDING', (0, 0), (-1, -1), 3),
            ('BOTTOMPADDING', (0, 0), (-1, -1), 3),
            ('LEFTPADDING', (0, 0), (-1, -1), 6),
            ('RIGHTPADDING', (0, 0), (-1, -1), 6),
        ]))
        return t

    q_counter = 1

    for topic in VIVA_TOPICS:
        t_id = topic["id"]
        t_title = topic["title"]
        t_desc = topic["desc"]

        # Strategic page breaks before large tables or major architectural shifts
        # Natural flow
        # if t_id in []: story.append(PageBreak())
        else:
            story.append(Spacer(1, 5))

        story.append(render_section_banner(t_id, t_title))
        story.append(Spacer(1, 2))
        story.append(Paragraph(f"<b>Topic Scope:</b> {t_desc}", sec_desc_style))
        story.append(Spacer(1, 2))

        # SPECIAL HANDLING FOR TOPIC 7: MODEL COMPARISON TABLE
        if t_id == 7:
            comp_data = [
                [
                    Paragraph("<b>Model Family</b>", tbl_hdr_style),
                    Paragraph("<b>Type / Architecture</b>", tbl_hdr_style),
                    Paragraph("<b>Core Strengths</b>", tbl_hdr_style),
                    Paragraph("<b>Validation Finding & Production Selection Status</b>", tbl_hdr_style)
                ],
                [
                    Paragraph("<b>Multilayer Perceptron (MLP)</b><br/>(Chosen Classifier)", tbl_cell_bold_center),
                    Paragraph("Deep Neural Net<br/>(128,64) / (192,96)", tbl_cell_center),
                    Paragraph("Learns non-linear thermodynamic interactions; smooth continuous probability calibration; sub-ms inference.", tbl_cell_style),
                    Paragraph("<b>Selected for Production:</b> 89.24% test accuracy, 99.56% fault precision, and superior cross-cycle generalization (92.81%).", tbl_cell_style)
                ],
                [
                    Paragraph("<b>XGBoost</b>", tbl_cell_bold_center),
                    Paragraph("Gradient Boosted<br/>Decision Trees", tbl_cell_center),
                    Paragraph("High tabular accuracy; automatic feature split handling; robust to outliers.", tbl_cell_style),
                    Paragraph("Achieved 89.45% validation F1, but showed higher cross-cycle variance and larger serialized memory footprint than MLP.", tbl_cell_style)
                ],
                [
                    Paragraph("<b>HistGradientBoosting</b>", tbl_cell_bold_center),
                    Paragraph("Binned Gradient<br/>Boosted Ensemble", tbl_cell_center),
                    Paragraph("Fast histogram binning; excellent native support for large sample sizes.", tbl_cell_style),
                    Paragraph("Achieved 90.18% validation F1 on causal features, but required higher inference latency than neural network forward pass.", tbl_cell_style)
                ],
                [
                    Paragraph("<b>CatBoost</b>", tbl_cell_bold_center),
                    Paragraph("Symmetric Decision<br/>Tree Boosting", tbl_cell_center),
                    Paragraph("High resistance to overfitting; handles categorical features natively.", tbl_cell_style),
                    Paragraph("Achieved 88.57% validation F1; slower CPU training and inference than lightweight MLP on continuous telemetry.", tbl_cell_style)
                ],
                [
                    Paragraph("<b>ExtraTrees</b>", tbl_cell_bold_center),
                    Paragraph("Extremely Randomized<br/>Tree Ensemble", tbl_cell_center),
                    Paragraph("Fast parallel tree construction; low variance on small datasets.", tbl_cell_style),
                    Paragraph("Severely overfit training cycles (88.5% train vs 79.5% validation); failed to learn continuous thermodynamic curves.", tbl_cell_style)
                ],
                [
                    Paragraph("<b>Logistic Regression</b>", tbl_cell_bold_center),
                    Paragraph("Linear Generalized<br/>Linear Model", tbl_cell_center),
                    Paragraph("Closed-form / convex optimization; instant training; highly interpretable.", tbl_cell_style),
                    Paragraph("Failed to separate non-linear engine physics (only 79.11% accuracy); linear hyperplanes cannot model coupled air-paths.", tbl_cell_style)
                ],
                [
                    Paragraph("<b>Multi-Output Ridge</b><br/>(Chosen Forecaster)", tbl_cell_bold_center),
                    Paragraph("L2 Penalized<br/>Linear Regression", tbl_cell_center),
                    Paragraph("Analytical closed-form matrix solution; instant sub-2ms multi-step scoring; handles collinear channels.", tbl_cell_style),
                    Paragraph("<b>Selected for Production:</b> R² of 0.9808 at +1 step and 0.9042 at +5 steps across all 17 telemetry channels.", tbl_cell_style)
                ]
            ]
            comp_table = Table(comp_data, colWidths=[85, 75, 180, 200])
            comp_table.setStyle(TableStyle([
                ('BACKGROUND', (0, 0), (-1, 0), C_NAVY),
                ('GRID', (0, 0), (-1, -1), 0.5, C_BORDER),
                ('ROWBACKGROUNDS', (0, 1), (-1, -1), [colors.white, C_ALT_ROW]),
                ('TOPPADDING', (0, 0), (-1, -1), 2),
                ('BOTTOMPADDING', (0, 0), (-1, -1), 2),
                ('LEFTPADDING', (0, 0), (-1, -1), 3),
                ('RIGHTPADDING', (0, 0), (-1, -1), 3),
            ]))
            story.append(comp_table)
            story.append(Spacer(1, 4))

        # SPECIAL HANDLING FOR TOPIC 9: METRICS SUMMARY TABLE
        if t_id == 9:
            metrics_data = [
                [
                    Paragraph("<b>Evaluation Metric</b>", tbl_hdr_style),
                    Paragraph("<b>Binary Classifier (tau=0.45)</b>", tbl_hdr_style),
                    Paragraph("<b>Multiclass Classifier (10-Class)</b>", tbl_hdr_style),
                    Paragraph("<b>Operational Meaning in Real SOC / Shop</b>", tbl_hdr_style)
                ],
                [
                    Paragraph("<b>Overall Test Accuracy</b>", tbl_cell_bold_center),
                    Paragraph("<b>89.24%</b> (280,645 / 314,475)", tbl_cell_center),
                    Paragraph("<b>77.60%</b>", tbl_cell_center),
                    Paragraph("Proportion of all test readings classified completely correctly.", tbl_cell_style)
                ],
                [
                    Paragraph("<b>Balanced Accuracy</b>", tbl_cell_bold_center),
                    Paragraph("<b>92.54%</b>", tbl_cell_center),
                    Paragraph("<b>74.08%</b>", tbl_cell_center),
                    Paragraph("Unweighted average of recall across classes, preventing majority class bias.", tbl_cell_style)
                ],
                [
                    Paragraph("<b>Precision (Fault / Macro)</b>", tbl_cell_bold_center),
                    Paragraph("<b>99.56%</b>", tbl_cell_center),
                    Paragraph("<b>86.39%</b> (Macro)", tbl_cell_center),
                    Paragraph("Extremely low false alarm rate; flagged faults are genuine 99.56% of the time.", tbl_cell_style)
                ],
                [
                    Paragraph("<b>Recall (Fault / Macro)</b>", tbl_cell_bold_center),
                    Paragraph("<b>86.33%</b>", tbl_cell_center),
                    Paragraph("<b>74.08%</b> (Macro)", tbl_cell_center),
                    Paragraph("Successfully captures 86.33% of all broken/degraded engine operating states.", tbl_cell_style)
                ],
                [
                    Paragraph("<b>F1-Score (Fault / Macro)</b>", tbl_cell_bold_center),
                    Paragraph("<b>92.47%</b>", tbl_cell_center),
                    Paragraph("<b>78.03%</b> (Macro)", tbl_cell_center),
                    Paragraph("Harmonic mean of precision and recall; balanced diagnostic quality.", tbl_cell_style)
                ],
                [
                    Paragraph("<b>Specificity</b>", tbl_cell_bold_center),
                    Paragraph("<b>98.74%</b> (Healthy Recall)", tbl_cell_center),
                    Paragraph("74.08% (Average)", tbl_cell_center),
                    Paragraph("Ability to correctly identify normal healthy operation without false alarms.", tbl_cell_style)
                ],
                [
                    Paragraph("<b>ROC-AUC / PR-AUC</b>", tbl_cell_bold_center),
                    Paragraph("<b>0.9426</b> / <b>0.9842</b>", tbl_cell_center),
                    Paragraph("Not specified – verify", tbl_cell_center),
                    Paragraph("Discriminative threshold separation; exceptional area under PR curve.", tbl_cell_style)
                ],
                [
                    Paragraph("<b>Confusion Matrix Counts</b>", tbl_cell_bold_center),
                    Paragraph("TN: 72,798 | FP: 927<br/>FN: 32,903 | TP: 207,847", tbl_cell_center),
                    Paragraph("Best: MAP Drift (F1 0.98)<br/>Worst: EGR 10% (F1 0.58)", tbl_cell_center),
                    Paragraph("Evaluated on exact 314,475 independent chronological test samples.", tbl_cell_style)
                ]
            ]
            metrics_table = Table(metrics_data, colWidths=[100, 110, 100, 230])
            metrics_table.setStyle(TableStyle([
                ('BACKGROUND', (0, 0), (-1, 0), C_NAVY),
                ('GRID', (0, 0), (-1, -1), 0.5, C_BORDER),
                ('ROWBACKGROUNDS', (0, 1), (-1, -1), [colors.white, C_ALT_ROW]),
                ('TOPPADDING', (0, 0), (-1, -1), 2),
                ('BOTTOMPADDING', (0, 0), (-1, -1), 2),
                ('LEFTPADDING', (0, 0), (-1, -1), 3),
                ('RIGHTPADDING', (0, 0), (-1, -1), 3),
            ]))
            story.append(metrics_table)
            story.append(Spacer(1, 4))

        # SPECIAL HANDLING FOR TOPIC 11: FORECASTING TABLE
        if t_id == 11:
            forecast_data = [
                [
                    Paragraph("<b>Prediction Horizon</b>", tbl_hdr_style),
                    Paragraph("<b>Equivalent Time (100 Hz)</b>", tbl_hdr_style),
                    Paragraph("<b>Mean Test R²</b>", tbl_hdr_style),
                    Paragraph("<b>Minimum Sensor R²</b>", tbl_hdr_style),
                    Paragraph("<b>Mean Absolute Error (MAE)</b>", tbl_hdr_style),
                    Paragraph("<b>Root Mean Squared Error (RMSE)</b>", tbl_hdr_style),
                    Paragraph("<b>Evaluated Test Samples</b>", tbl_hdr_style)
                ],
                [
                    Paragraph("<b>+1 Step Ahead</b>", tbl_cell_bold_center),
                    Paragraph("0.01 seconds (10 ms)", tbl_cell_center),
                    Paragraph("<b>0.9808</b>", tbl_cell_bold_center),
                    Paragraph("0.9247", tbl_cell_center),
                    Paragraph("<b>0.1812</b>", tbl_cell_center),
                    Paragraph("<b>0.3922</b>", tbl_cell_center),
                    Paragraph("314,145 samples", tbl_cell_center)
                ],
                [
                    Paragraph("<b>+3 Steps Ahead</b>", tbl_cell_bold_center),
                    Paragraph("0.03 seconds (30 ms)", tbl_cell_center),
                    Paragraph("<b>0.9486</b>", tbl_cell_bold_center),
                    Paragraph("0.8065", tbl_cell_center),
                    Paragraph("0.4438", tbl_cell_center),
                    Paragraph("0.6464", tbl_cell_center),
                    Paragraph("314,079 samples", tbl_cell_center)
                ],
                [
                    Paragraph("<b>+5 Steps Ahead</b>", tbl_cell_bold_center),
                    Paragraph("0.05 seconds (50 ms)", tbl_cell_center),
                    Paragraph("<b>0.9042</b>", tbl_cell_bold_center),
                    Paragraph("0.5848", tbl_cell_center),
                    Paragraph("0.6938", tbl_cell_center),
                    Paragraph("0.9444", tbl_cell_center),
                    Paragraph("314,013 samples", tbl_cell_center)
                ],
                [
                    Paragraph("<b>+10 Steps Ahead</b>", tbl_cell_bold_center),
                    Paragraph("0.10 seconds (100 ms)", tbl_cell_center),
                    Paragraph("<b>0.7935</b>", tbl_cell_bold_center),
                    Paragraph("0.1029", tbl_cell_center),
                    Paragraph("1.0927", tbl_cell_center),
                    Paragraph("1.4319", tbl_cell_center),
                    Paragraph("313,848 samples", tbl_cell_center)
                ]
            ]
            forecast_table = Table(forecast_data, colWidths=[70, 85, 65, 75, 75, 80, 90])
            forecast_table.setStyle(TableStyle([
                ('BACKGROUND', (0, 0), (-1, 0), C_NAVY),
                ('GRID', (0, 0), (-1, -1), 0.5, C_BORDER),
                ('ROWBACKGROUNDS', (0, 1), (-1, -1), [colors.white, C_ALT_ROW]),
                ('TOPPADDING', (0, 0), (-1, -1), 2),
                ('BOTTOMPADDING', (0, 0), (-1, -1), 2),
                ('LEFTPADDING', (0, 0), (-1, -1), 3),
                ('RIGHTPADDING', (0, 0), (-1, -1), 3),
            ]))
            story.append(forecast_table)
            story.append(Spacer(1, 4))

        # RENDER QUESTIONS IN CURRENT TOPIC
        for q_title, q_ans in topic["questions"]:
            q_block = []

            # Format Q Title
            q_header_para = Paragraph(
                f"<b><font color='#0284C7'>Q{q_counter}.</font> {q_title}</b>",
                q_title_style
            )
            q_block.append(q_header_para)

            # Format Answer Text
            formatted_ans = q_ans.replace("\n", " ").strip()
            formatted_ans = re.sub(r'\s{2,}', ' ', formatted_ans)
            q_block.append(Paragraph(f"<b>Spoken Answer:</b> {formatted_ans}", a_text_style))

            story.append(KeepTogether(q_block))
            story.append(Spacer(1, 2.5))
            q_counter += 1

    # ==========================================================================
    # TOPIC 15: HIGH-YIELD VIVA FORMULA & NUMBER CHEAT SHEET
    # ==========================================================================
    story.append(PageBreak())
    story.append(render_section_banner(15, "High-Yield Viva Formula & Number Cheat Sheet"))
    story.append(Spacer(1, 4))

    cheat_intro = (
        "<b>Examiner Quick-Check Reference:</b> Memorize these exact numerical constants, architectural dimensions, and mathematical formulas. "
        "Examiners frequently ask for instantaneous numerical precision, dataset dimensions, or exact formula definitions."
    )
    story.append(Paragraph(cheat_intro, sec_desc_style))

    cheat_rows = [
        [Paragraph("<b>Parameter / Metric Item</b>", tbl_hdr_style), Paragraph("<b>Verified Repository & Paper Value</b>", tbl_hdr_style)],
        [Paragraph("<b>Raw Dataset & Source</b>", tbl_cell_bold_center), Paragraph("Automotive Diesel Engine Dataset (Brinkmann et al., Zenodo 2026) — <b>1,572,243 rows</b> across 15 driving cycles.", tbl_cell_style)],
        [Paragraph("<b>Continuous Recording Segments</b>", tbl_cell_bold_center), Paragraph("<b>33 continuous recording segments</b>; chronological 80/20 intra-recording partition.", tbl_cell_style)],
        [Paragraph("<b>Development Partition (80%)</b>", tbl_cell_bold_center), Paragraph("<b>1,257,768 samples</b> (further split into 943,326 inner train and 314,442 inner validation).", tbl_cell_style)],
        [Paragraph("<b>Independent Test Partition (20%)</b>", tbl_cell_bold_center), Paragraph("<b>314,475 samples</b> (strictly future temporal hold-out across all 33 recording segments).", tbl_cell_style)],
        [Paragraph("<b>Telemetry Channel Count</b>", tbl_cell_bold_center), Paragraph("<b>17 channels retained</b> (ExPrs dropped as 100% redundant duplicate of PrsEGR across all 1.57M rows).", tbl_cell_style)],
        [Paragraph("<b>Feature Engineering Vector</b>", tbl_cell_bold_center), Paragraph("<b>166 features</b> = 17 raw base + 17 backward differences + 68 rolling stats (5 & 10 steps) + 64 physics residuals.", tbl_cell_style)],
        [Paragraph("<b>Binary MLP Architecture</b>", tbl_cell_bold_center), Paragraph("Input 166 &rarr; Dense(128, ReLU) &rarr; Dense(64, ReLU) &rarr; Dense(1, Sigmoid). Loss: Binary Cross-Entropy.", tbl_cell_style)],
        [Paragraph("<b>Binary Decision Thresholds</b>", tbl_cell_bold_center), Paragraph("Canonical: <b>0.50</b> | Operational Serving Threshold: <b>tau = 0.45</b> (tuned on inner validation set).", tbl_cell_style)],
        [Paragraph("<b>Binary Performance (tau=0.45)</b>", tbl_cell_bold_center), Paragraph("Accuracy: <b>89.24%</b> | Balanced Acc: <b>92.54%</b> | Fault Precision: <b>99.56%</b> | Fault Recall: <b>86.33%</b> | F1: <b>92.47%</b>.", tbl_cell_style)],
        [Paragraph("<b>Binary Confusion Matrix</b>", tbl_cell_bold_center), Paragraph("True Healthy: <b>72,798</b> | True Faulty: <b>207,847</b> | False Positives: <b>927</b> | False Negatives: <b>32,903</b>.", tbl_cell_style)],
        [Paragraph("<b>Multiclass MLP Architecture</b>", tbl_cell_bold_center), Paragraph("Input 166 &rarr; Dense(192, ReLU) &rarr; Dense(96, ReLU) &rarr; Dense(10, Softmax). Loss: Categorical Cross-Entropy.", tbl_cell_style)],
        [Paragraph("<b>Multiclass Performance</b>", tbl_cell_bold_center), Paragraph("Accuracy: <b>77.60%</b> | Balanced Acc: <b>74.08%</b> | Macro Precision: <b>86.39%</b> | Macro F1-score: <b>78.03%</b>.", tbl_cell_style)],
        [Paragraph("<b>Forecasting Architecture</b>", tbl_cell_bold_center), Paragraph("Multi-Output Ridge Regression (alpha = 10.0). Input: 170 features. Output: 68 predicted values (17 &times; 4 horizons).", tbl_cell_style)],
        [Paragraph("<b>Forecasting R² by Horizon</b>", tbl_cell_bold_center), Paragraph("+1 step: <b>0.9808</b> (MAE 0.18) | +3 steps: <b>0.9486</b> (MAE 0.44) | +5 steps: <b>0.9042</b> (MAE 0.69) | +10 steps: <b>0.7935</b> (MAE 1.09).", tbl_cell_style)],
        [Paragraph("<b>Cross-Cycle Robustness</b>", tbl_cell_bold_center), Paragraph("Train Eifel &rarr; Test Eifel2: Binary Acc <b>92.81%</b>, Multiclass Acc <b>91.57%</b>. Train Eifel2 &rarr; Test Eifel: Binary Acc <b>92.59%</b>.", tbl_cell_style)],
        [Paragraph("<b>Full-Stack Tech Stack</b>", tbl_cell_bold_center), Paragraph("React 19 (Vite), FastAPI 0.116 (Python 3.10), Neon PostgreSQL, Three.js 0.187 (11 Engine Subassemblies).", tbl_cell_style)],
        [Paragraph("<b>Live Cloud URLs</b>", tbl_cell_bold_center), Paragraph("Frontend: <code>autoguard-ai-frontend-h74t.onrender.com</code> | Backend: <code>autoguard-ai-backend-h74t.onrender.com</code>", tbl_cell_style)]
    ]
    cheat_table = Table(cheat_rows, colWidths=[150, 390])
    cheat_table.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, 0), C_NAVY),
        ('GRID', (0, 0), (-1, -1), 0.5, C_BORDER),
        ('ROWBACKGROUNDS', (0, 1), (-1, -1), [colors.white, C_ALT_ROW]),
        ('TOPPADDING', (0, 0), (-1, -1), 2),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 2),
        ('LEFTPADDING', (0, 0), (-1, -1), 4),
        ('RIGHTPADDING', (0, 0), (-1, -1), 4),
    ]))
    story.append(cheat_table)
    story.append(Spacer(1, 5))

    # Formulas Card Table
    formula_content = [
        [Paragraph("<b>CORE MATHEMATICAL FORMULAS & THEORETICAL DERIVATIONS</b>", callout_hdr_style)],
        [Paragraph(
            "<b>1. Calibrated Z-Score Input Transformation:</b><br/>"
            "&nbsp;&nbsp;&nbsp;&nbsp;<b>z<sub>i</sub> = (x<sub>i</sub> - &mu;<sub>cal,i</sub>) / &sigma;<sub>cal,i</sub></b><br/>"
            "&bull; <b>x<sub>i</sub>:</b> Raw physical sensor measurement (e.g., 2400 RPM, 85 kPa).<br/>"
            "&bull; <b>&mu;<sub>cal,i</sub>, &sigma;<sub>cal,i</sub>:</b> Baseline mean and standard deviation learned strictly from healthy training cycles.<br/>"
            "&bull; <i>Exception:</i> Commanded EGR valve position uses identity mapping with clipping: clip(x<sub>EGR</sub>, 0%, 75%).",
            callout_txt_style
        )],
        [Paragraph(
            "<b>2. Multi-Output Ridge Regression Objective Function:</b><br/>"
            "&nbsp;&nbsp;&nbsp;&nbsp;<b>min<sub>W</sub> &nbsp; || Y - X W ||<sub>F</sub><sup>2</sup> + &alpha; || W ||<sub>F</sub><sup>2</sup></b><br/>"
            "&bull; <b>Analytical Closed-Form Solution:</b> <b>W = (X<sup>T</sup> X + &alpha; I)<sup>-1</sup> X<sup>T</sup> Y</b><br/>"
            "&bull; <b>&alpha;:</b> L2 regularization strength = <b>10.0</b> (tuned via validation grid search over 10.0, 100.0, 500.0).<br/>"
            "&bull; <b>X &isin; R<sup>N &times; 170</sup>:</b> 5-reading historical lag matrix. <b>Y &isin; R<sup>N &times; 68</sup>:</b> 17 channels across 4 future horizons (+1, +3, +5, +10).",
            callout_txt_style
        )],
        [Paragraph(
            "<b>3. Neural Network Activation & Loss Functions:</b><br/>"
            "&bull; <b>Hidden Layers (ReLU):</b> f(z) = max(0, z)<br/>"
            "&bull; <b>Binary Output (Sigmoid):</b> &sigma;(z) = 1 / (1 + e<sup>-z</sup>)<br/>"
            "&bull; <b>Binary Cross-Entropy Loss:</b> L<sub>BCE</sub> = - [ y ln(p) + (1 - y) ln(1 - p) ]<br/>"
            "&bull; <b>Multiclass Output (Softmax):</b> Softmax(z<sub>i</sub>) = e<sup>z<sub>i</sub></sup> / &sum;<sub>j=1</sub><sup>10</sup> e<sup>z<sub>j</sub></sup><br/>"
            "&bull; <b>Categorical Cross-Entropy Loss:</b> L<sub>CCE</sub> = - &sum;<sub>k=1</sub><sup>10</sup> y<sub>k</sub> ln(p<sub>k</sub>)",
            callout_txt_style
        )],
        [Paragraph(
            "<b>4. Core Diagnostic & Forecasting Evaluation Metrics:</b><br/>"
            "&bull; <b>Accuracy</b> = (TP + TN) / (TP + TN + FP + FN)<br/>"
            "&bull; <b>Balanced Accuracy</b> = 0.5 &times; [ (TP / (TP + FN)) + (TN / (TN + FP)) ] = 0.5 &times; (Sensitivity + Specificity)<br/>"
            "&bull; <b>Precision</b> = TP / (TP + FP) &nbsp;&nbsp;|&nbsp;&nbsp; <b>Recall</b> = TP / (TP + FN) &nbsp;&nbsp;|&nbsp;&nbsp; <b>F1-Score</b> = 2 &times; (Precision &times; Recall) / (Precision + Recall)<br/>"
            "&bull; <b>Coefficient of Determination (R²)</b> = 1 - [ &sum;(y<sub>i</sub> - &ycirc;<sub>i</sub>)<sup>2</sup> / &sum;(y<sub>i</sub> - y&#772;)<sup>2</sup> ]<br/>"
            "&bull; <b>MAE</b> = (1/n) &sum; |y<sub>i</sub> - &ycirc;<sub>i</sub>| &nbsp;&nbsp;|&nbsp;&nbsp; <b>RMSE</b> = &radic;[ (1/n) &sum; (y<sub>i</sub> - &ycirc;<sub>i</sub>)<sup>2</sup> ]",
            callout_txt_style
        )]
    ]
    formula_table = Table(formula_content, colWidths=[540])
    formula_table.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, -1), colors.HexColor("#F0FDF4")),
        ('BOX', (0, 0), (-1, -1), 1, colors.HexColor("#86EFAC")),
        ('LINEBELOW', (0, 0), (-1, 0), 0.8, colors.HexColor("#BBF7D0")),
        ('TOPPADDING', (0, 0), (-1, -1), 2.5),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 2.5),
        ('LEFTPADDING', (0, 0), (-1, -1), 5),
        ('RIGHTPADDING', (0, 0), (-1, -1), 5),
    ]))
    story.append(formula_table)

    # Build PDF
    doc.build(story, canvasmaker=NumberedCanvas)
    print("AutoGuard AI Viva PDF build complete successfully!")

if __name__ == "__main__":
    out_pdf = r"c:\Users\PALAK\Desktop\AutoGuard_AI\AutoGuard_AI_Complete_Viva_Preparation.pdf"
    build_pdf(out_pdf)
