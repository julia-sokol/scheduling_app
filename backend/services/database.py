import psycopg2
from sqlalchemy import (
    BigInteger,
    Boolean,
    Column,
    DateTime,
    Integer,
    Float,
    String,
    Text,
)
from sqlalchemy.orm import sessionmaker

from sqlalchemy_utils import (
    database_exists,
    create_database,
)
from sqlalchemy import create_engine, Integer, Float, String, inspect
from sqlalchemy.orm import declarative_base


import numpy as np
import pandas as pd


def get_engine(user, password, host, port, db):
    url = f"postgresql://{user}:{password}@{host}:{port}/{db}"
    if not database_exists(url):
        create_database(url)
    engine = create_engine(url, pool_size=50, echo=False)
    return engine


def get_engine_from_settings(settings):
    keys = ["pguser", "pgpassword", "pghost", "pgport", "pgdb"]
    if not all(key in keys for key in settings.keys()):
        raise Exception("Bad config file")

    return get_engine(
        settings["pguser"],
        settings["pgpassword"],
        settings["pghost"],
        settings["pgport"],
        settings["pgdb"],
    )


def get_session(engine):
    session = sessionmaker(bind=engine)()
    return session


def infer_type(value):
    try:
        int(value)
        return Integer
    except:
        try:
            float(value)
            return Float
        except:
            return String


def create_json_data(table_name, data_df):

    columns = data_df.columns

    columns_metadata = {}
    for i in range(len(columns)):
        name = columns[i]
        data_array = data_df.to_numpy()
        # type = data_array[1][i - 1]
        type = infer_type(data_array[1][i])
        columns_metadata.update({name: {"type": type}})
    # column_metadata = {"type": type}
    # columns_metadata.update({name: column_metadata})

    json_data = {f"{table_name}": columns_metadata}
    return json_data


Base = declarative_base()


def convert_table_classname(name):
    return "".join(x.capitalize() or "_" for x in name.split("_"))


def mapping_for_json(table_name, engine, schema):
    # for table_key, table_values in schema.items():

    for table_name, col_data in schema.items():

        json_cls_schema = {
            "tablename": table_name,
            "columns": [{"name": "id", "type": Integer, "is_pk": True}],
            # "columns": [],
        }

        for col_name, constraints in col_data.items():
            new_col = {"name": col_name, "type": constraints["type"]}

            # if "type" in constraints and constraints["type"] in _type_lookup:
            #     new_col.update(
            #         {"name": col_name, "type": _type_lookup[constraints["type"]]}
            #     )

            # if "default" in constraints:
            #     _type_lookup.update({"default": constraints["default"]})

            # for x in constraints:
            #     if x is not "type" and x in _type_lookup:
            #         new_col.update(
            #             {
            #                 "name": col_name,
            #                 "type": _type_lookup[constraints["type"]],
            #                 x: _type_lookup[x],
            #             }
            #         )

            json_cls_schema["columns"].append(new_col)

        clsdict = {
            "clsname": convert_table_classname(table_name),
            "__tablename__": json_cls_schema["tablename"],
        }

        clsdict.update(
            {
                record["name"]: Column(
                    record["type"],
                    primary_key=record.get("is_pk", False),
                    nullable=record.get("required", False),
                    unique=record.get("unique", False),
                    default=record.get("default", False),
                )
                for record in json_cls_schema["columns"]
            }
        )

        cls = type(clsdict["clsname"], (Base,), clsdict)
        inspector = inspect(engine)
        if table_name not in inspector.get_table_names():
            Base.metadata.create_all(engine)
        return cls


def save_data_to_db(settings, data_df, table_name):
    json_data = create_json_data(table_name, data_df)
    engine = get_engine_from_settings(settings)
    session = get_session(engine)
    class_name = mapping_for_json(table_name, engine, json_data)
    id = 2
    for _, row in data_df.iterrows():
        obj = class_name(id=id, **row.to_dict())
        session.add(obj)
        session.commit()
        id += 1
