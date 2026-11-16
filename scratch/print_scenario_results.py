import json

data = json.load(open('scratch/four_scenarios_deployed_output.json'))
for d in data:
    s = d['sequence_with_15_context']
    print('****************************************************************')
    print('SCENARIO:', d['scenario_name'])
    print('EXPECTED LABEL:', d['expected_label'])
    fp = s['fault_probability']
    bc = s['binary_confidence']
    mc = s['multiclass_confidence']
    print(f"BINARY CONDITION: {s['overall_condition']} (Fault Prob: {fp:.4f}, Confidence: {bc:.4f})")
    print(f"MULTICLASS PREDICTED: {s['predicted_fault_category']} (Confidence: {mc})")
    top_classes = sorted(s['class_probabilities'].items(), key=lambda x: x[1], reverse=True)[:5]
    print(f"CLASS PROBABILITIES (Top 5): {top_classes}")
    print(f"ABNORMAL SENSORS ({len(s['abnormal_sensors'])}): {s['abnormal_sensors']}")
    print(f"SECONDARY CORRELATED SENSORS ({len(s['secondary_correlated_sensors'])}): {s['secondary_correlated_sensors']}")
    print("SUBSYSTEMS:")
    for sub_id, sub in s['subsystems'].items():
        print(f"  - {sub['subsystem_name']}: Status={sub['status']}, Score={sub['health_score']}")
    print(f"FAULT EVIDENCE CONSISTENCY: {s['fault_evidence']['consistency_status']}")
    print(f"SUPPORTING EVIDENCE: {s['fault_evidence']['supporting_evidence']}")
    print(f"CONFLICTING EVIDENCE: {s['fault_evidence']['conflicting_evidence']}")
    print(f"MAINTENANCE PRIORITY: {s['maintenance']['priority']}")
    print(f"MAINTENANCE SUSPECTED FAULT: {s['maintenance']['suspected_fault']}")
    print(f"WHAT TO INSPECT: {s['maintenance']['what_to_inspect']}")
    print(f"SENSOR-LEVEL RECS COUNT: {len(s['maintenance']['sensor_recommendations'])}")
    print(f"SUBSYSTEM-LEVEL RECS COUNT: {len(s['maintenance']['subsystem_recommendations'])}")
    print()

