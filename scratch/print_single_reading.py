import json
data = json.load(open('scratch/four_scenarios_deployed_output.json'))
for d in data:
    s = d['single_reading_no_context']
    print('SCENARIO:', d['scenario_name'], '(Single Reading, No History Context)')
    fp = s['fault_probability']
    print(f"  Condition: {s['overall_condition']} (Prob: {fp:.4f})")
    print(f"  Multiclass: {s['predicted_fault_category']} (Conf: {s['multiclass_confidence']})")
    print(f"  Abnormal: {s['abnormal_sensors']}")
    print(f"  Secondary: {s['secondary_correlated_sensors']}")
    print(f"  Consistency: {s['fault_evidence']['consistency_status']}")
    print(f"  Maint Priority: {s['maintenance']['priority']}, Suspected: {s['maintenance']['suspected_fault']}")
    print()

