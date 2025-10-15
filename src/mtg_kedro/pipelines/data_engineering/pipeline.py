"""
This is a boilerplate pipeline 'data_engineering'
generated using Kedro 1.0.0
"""

from kedro.pipeline import Pipeline, node, pipeline
from .nodes import clean_cards, decks_to_long

def create_pipeline(**kwargs) -> Pipeline:
    return pipeline([
        node(func=clean_cards,  
            inputs="raw_cards",
            outputs="cards_clean_by_name",
            name="clean_cards"),
        node(func=decks_to_long,
            inputs="raw_decks",
            outputs="standard_decks_long",
            name="decks_to_long"),
    ])
