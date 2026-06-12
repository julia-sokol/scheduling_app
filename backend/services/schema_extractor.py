import pandas as pd


def infer_type(series):
    if series.dtype == "object":
        return "categorical"
    return "numeric"


def extract_schema(df):

    schema = {}

    for col in df.columns:
        attribute_name = df[col][0]
        values = df[col].dropna().unique().tolist()

        schema[col] = {
            "attribute_name": attribute_name,
            "type": infer_type(df[col]),
            "values": values,
        }

    return schema
