
import pandas as pd
import numpy as np


def prepare_census(wpp_census):
    ndf = pd.read_csv(
        wpp_census,
        compression='gzip',
        low_memory=False
    )

    # Filter population data
    df = ndf[
        (ndf["Time"] == 2025) &
        (ndf["Variant"] == "Medium")
    ]
    # these are country names that do not match the eez, change em here
    normal_dict = {"United States of America": "United States", "Russian Federation": "Russia"}
    df["Location"] = df["Location"].replace(normal_dict)

    # population is by thousands, so multiply TPopulation1Jan by 1000
    df["TPopulation1Jan"] = df["TPopulation1Jan"]*1000
    # remove text in parentheses in the location (republic of) (french part)... etc
    df["Location"] = df["Location"].str.replace(r"\s*\([^)]*\)", "", regex=True).str.strip()

    # @fixme add EEZ populations that may be missing
    missing_populations = {"Alaska": 738003, "Hawaii": 1430688}
    new_rows = pd.DataFrame({
        "Location": missing_populations.keys(),
        "TPopulation1Jan": missing_populations.values()
    })
    df = pd.concat([df, new_rows], ignore_index=True)

    return df

def calculate_eez_dspc(cheez_df, census_df, eez_column, depth):
    per_cap_col = f'm_under_{depth}_per_capita'
    pop_list = []
    for t in cheez_df[eez_column]:
        match = np.nan
        for index, row in census_df.iterrows():
            if t.lower() == row["Location"].lower():
                match = row["TPopulation1Jan"]

        pop_list.append(match)

    cheez_df['population'] = pop_list

    # get only non-zero values for area under threshold
    #deep_df = cheez_df[cheez_df['area_under_threshold'] > 0]

    # add "deep sea per capita" column
    dspc_m2 = []
    for i, r in cheez_df.iterrows():
        if np.isnan(r['population']) or r['population'] == 0:
            dspc_m2.append(np.nan)
        else:
            dspc_m2.append(int((r['area_under_threshold_km2'] / 0.000001) / r['population']))

    cheez_df[per_cap_col] = dspc_m2
    deep = cheez_df.sort_values(by=per_cap_col, ascending=False)

    return deep


if __name__ == "__main__":

    file_path = r"C:\Users\seanp\Downloads\WPP2024_Demographic_Indicators_Medium.csv.gz"
    df = prepare_census(file_path)
    df.to_csv(r"C:\Users\seanp\PycharmProjects\cheez-gods\data\testing\test_output\wpp2024.csv")