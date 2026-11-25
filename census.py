import pandas as pd


IDB_FILE = "data/idbzip/idbsingleyear.txt"


df = pd.read_csv(
    IDB_FILE,
    sep="|",
    header=0,
    dtype={"GEO_ID": "string"},
)
df.columns = [column.removeprefix("#") for column in df.columns]

# GEO_ID ends with a two-character GENC country/area code.
df["GENC"] = df["GEO_ID"].str[-2:]

print("shape:", df.shape)
print("columns:", df.columns.tolist())
print("dtypes:")
print(df.dtypes)
print("\nhead:")
print(df.head())
print("\nyears:", df["YR"].min(), "through", df["YR"].max(),
      "(" + str(df["YR"].nunique()) + " years)")
print("ages:", df["AGE"].min(), "through", df["AGE"].max(),
      "(" + str(df["AGE"].nunique()) + " values)")
print("sex codes:")
print({0: "Both sexes", 1: "Male", 2: "Female"})
print("geographies:", df["GEO_ID"].nunique())
