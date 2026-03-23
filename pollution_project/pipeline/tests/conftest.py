import pandas as pd
import pytest


@pytest.fixture
def df_cleaned():
    return pd.read_csv("C:/Users/KIIT/Desktop/pollution_project/pipeline/data/raw/cleaned_dataset.csv")


@pytest.fixture
def stack_master():
    return pd.read_csv("C:/Users/KIIT/Desktop/pollution_project/pipeline/data/raw/plant_stack_mapping_updated.csv")