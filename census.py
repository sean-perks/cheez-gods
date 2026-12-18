import pandas as pd
import numpy as np


def prepare_census(wpds_census):
    census_df = pd.read_csv(wpds_census)
    # subset census to just include population
    census_df = census_df[census_df['indicator_code'] == 'population']
    # wpds pop units are in millions
    census_df['population'] = [int(v * 1000000) for v in census_df['value']]

    return census_df


def calculate_eez_dspc(cheez_df, census_df, eez_column, depth):
    per_cap_col = f'deeper_than_{depth}_per_capita'
    pop_list = []
    for t in cheez_df[eez_column]:
        match = np.nan
        for index, row in census_df.iterrows():
            if t.lower() == row['name'].lower():
                match = row['population']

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
    # https://wpds.prb.org/2026
    wpds_census = r"data/prb-wpds-2026-flat-en.csv"

    # created in main.py
    cheez_soverign = r"data/output/EEZ Hadal Depths_by_sovereign1.csv"
    cheez_territory = r"data/output/EEZ Hadal Depths.csv"

    cheez_sovereign_df = pd.read_csv(cheez_soverign)
    cheez_territory_df = pd.read_csv(cheez_territory)

    cdf = prepare_census(wpds_census)

    deep_sov = calculate_eez_dspc(cheez_sovereign_df, cdf, 'SOVEREIGN1')
    deep_ter = calculate_eez_dspc(cheez_territory_df, cdf, 'TERRITORY1')

    deep_sov.to_csv(r"data/output/deep_eez_sovereign.csv", index=False)
    deep_ter.to_csv(r"data/output/deep_eez_territory.csv", index=False)



