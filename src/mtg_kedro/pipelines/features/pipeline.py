"""
This is a boilerplate pipeline 'features'
generated using Kedro 1.0.0
"""

from kedro.pipeline import Pipeline, node, pipeline
from .nodes import build_features

def create_pipeline(**kwargs) -> Pipeline:
    return pipeline([
        node(func=build_features,
            inputs=dict(standard_decks_long="standard_decks_long",
                        cards_clean_by_name="cards_clean_by_name"),
            outputs="deck_features",
            name="build_deck_features"),
    ])

