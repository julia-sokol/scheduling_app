# import numpy as np
# import pandas as pd
# from sqlalchemy import inspect
# from local_settings import posgresql as settings
# from sqlalchemy import create_engine
# from sqlalchemy_utils import (
#     database_exists,
#     create_database,
# )


# def get_engine(user, password, host, port, db):
#     url = f"postgresql://{user}:{password}@{host}:{port}/{db}"
#     if not database_exists(url):
#         create_database(url)
#     engine = create_engine(url, pool_size=50, echo=False)
#     return engine


# def get_engine_from_settings(settings):
#     keys = ["pguser", "pgpassword", "pghost", "pgport", "pgdb"]
#     if not all(key in keys for key in settings.keys()):
#         raise Exception("Bad config file")
#     return get_engine(
#         settings["pguser"],
#         settings["pgpassword"],
#         settings["pghost"],
#         settings["pgport"],
#         settings["pgdb"],
#     )


# def main():

#     engine = get_engine_from_settings(settings)
#     inspector = inspect(engine)

#     if "Employee" in inspector.get_table_names():
#         print("Table exists")
#     else:
#         print("Table does not exist")


# if __name__ == "__main__":
#     main()
