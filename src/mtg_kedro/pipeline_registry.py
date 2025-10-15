"""Project pipelines."""
from __future__ import annotations
from kedro.pipeline import Pipeline, pipeline

from mtg_kedro.pipelines.data_engineering.pipeline import create_pipeline as de_pipeline
from mtg_kedro.pipelines.features.pipeline import create_pipeline as feat_pipeline
from mtg_kedro.pipelines.modeling.pipeline import create_pipeline as mdl_pipeline

def register_pipelines() -> dict[str, Pipeline]:
    de = de_pipeline()
    fe = feat_pipeline()
    md = mdl_pipeline()
    return {
        "__default__": de + fe + md,
        "data_engineering": de,
        "features": fe,
        "modeling": md,
    }
