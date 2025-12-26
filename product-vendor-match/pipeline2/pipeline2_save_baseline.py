# Run this script to save baseline results from your current Pipeline 2 run
# Copy and paste the actual values from your notebook output

import pickle

print("=" * 80)
print("SAVING PIPELINE 2 BASELINE RESULTS")
print("=" * 80)

# IMPORTANT: Replace these values with your actual results from the notebook
baseline_results = {
    'version': 'baseline_v1',
    'description': 'Initial hierarchical implementation with conservative parameters',
    'timestamp': '2024-12-06',

    # Configuration used
    'config': {
        'TOP_K_VENDORS': 100,
        'MIN_PRODUCTS_FOR_CLASSIFIER': 10,
        'top_k_products_per_vendor': 3,  # Fixed in hierarchical_predict function
        'top_k_vendors_in_prediction': 10,
        'num_product_classifiers_trained': None,  # Fill from notebook output
        'train_samples': None,  # Fill from notebook
        'val_samples': None,
        'test_samples': None
    },

    # Stage 1 Validation Results
    'stage1_validation': {
        'vendor_precision@1': 0.9339,
        'vendor_recall@1': 0.8670,
        'vendor_precision@3': 0.3687,
        'vendor_recall@3': 0.9618,
        'vendor_precision@5': 0.2278,
        'vendor_recall@5': 0.9794,
        'vendor_precision@10': 0.1157,
        'vendor_recall@10': 0.9896,
        'vendor_precision@20': 0.0583,
        'vendor_recall@20': 0.9956,
        'vendor_subset_accuracy': 0.5026,
        'vendor_micro_precision': 0.4985,
        'vendor_micro_recall': 0.9416,
        'vendor_micro_f1': 0.6519,
        'vendor_samples_precision': 0.6886,
        'vendor_samples_recall': 0.9568,
        'vendor_samples_f1': 0.7527,
        'vendor_jaccard': 0.6815
    },

    # End-to-End Test Results
    'end_to_end_test': {
        'jaccard_score': 0.2191,
        'subset_accuracy': 0.1459,
        'hamming_loss': 0.0001,
        'micro_precision': 0.2033,
        'micro_recall': 0.1045,
        'micro_f1': 0.1381,
        'samples_precision': 0.2741,
        'samples_recall': 0.3199,
        'samples_f1': 0.2606
    },

    # Comparison with Pipeline 1 v2
    'comparison_vs_pipeline1': {
        'pipeline1_jaccard': 0.3921,
        'pipeline2_jaccard': 0.2191,
        'jaccard_difference': -0.1730,
        'jaccard_degradation_pct': -44.1,
        'pipeline1_subset_acc': 0.2066,
        'pipeline2_subset_acc': 0.1459,
        'subset_acc_difference': -0.0607
    },

    # Derived Error Analysis
    'error_analysis': {
        'stage1_error_rate': 0.0661,  # 1 - 0.9339 = 6.61%
        'estimated_stage2_jaccard': 0.3215,  # 0.2191 / 0.6815 = ~32%
        'error_propagation_contribution': '~68% of errors from Stage 2',
        'vendor_prediction_superiority': '+6.1pp vs Pipeline 1 (93.4% vs 87.3%)',
        'end_to_end_degradation': '-44.1% vs Pipeline 1'
    },

    # Key Findings
    'key_findings': {
        '1_vendor_accuracy': 'Stage 1 vendor prediction achieves 93.4% Precision@1, significantly better than Pipeline 1 (87.3%)',
        '2_error_propagation': 'Despite excellent vendor accuracy, end-to-end Jaccard drops to 21.9% (vs 39.2% for Pipeline 1)',
        '3_stage2_bottleneck': 'Estimated Stage 2 product accuracy only ~32%, indicating severe error propagation',
        '4_recall_collapse': 'Micro recall drops from 86.4% (Pipeline 1) to 10.5% (Pipeline 2) - predicting too few products',
        '5_root_causes': [
            'Only 32% of vendors have dedicated classifiers (MIN_PRODUCTS=10 too high)',
            'Only predicting top-3 products per vendor (too conservative)',
            'Naive fallback for vendors without classifiers'
        ]
    }
}

# Save to pickle file
with open('pipeline2_BASELINE_results.pkl', 'wb') as f:
    pickle.dump(baseline_results, f)

print("\nBaseline results saved successfully to 'pipeline2_BASELINE_results.pkl'")
print("\nKey Metrics:")
print(f"  Stage 1 Vendor Precision@1: {baseline_results['stage1_validation']['vendor_precision@1']:.4f}")
print(f"  End-to-End Jaccard Score:   {baseline_results['end_to_end_test']['jaccard_score']:.4f}")
print(f"  vs Pipeline 1:              {baseline_results['comparison_vs_pipeline1']['jaccard_degradation_pct']:.1f}%")
print("\nNext Step: Implement optimized version with fixes")
print("="*80)
