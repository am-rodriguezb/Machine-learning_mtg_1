"""
This is a boilerplate pipeline 'modeling'
generated using Kedro 1.0.0
"""

from kedro.pipeline import Pipeline, node, pipeline
from .nodes import split_train_test, train_rf, evaluate_rf, save_model

def create_pipeline(**kwargs) -> Pipeline:
    return pipeline([
        node(func=split_train_test,
            inputs=dict(df="deck_features", test_size="params:test_size", random_state="params:random_state", min_support="params:min_support"),
            outputs=["train_df","test_df"],
            name="split_train_test"),
        node(func=train_rf,
            inputs=dict(train_df="train_df", random_state="params:random_state"),
            outputs="rf_artifact",
            name="train_rf"),
        node(func=evaluate_rf,
            inputs=dict(model_artifact="rf_artifact", test_df="test_df"),
            outputs="rf_metrics",
            name="evaluate_rf"),
        node(func=save_model,
            inputs=dict(model_artifact="rf_artifact", path="rf_model_path", feature_cols_path="rf_feature_cols_path"),
            outputs=None,
            name="save_rf"),
    ])
