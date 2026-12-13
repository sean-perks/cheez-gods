from input_validation import *
import numpy as np
from Levenshtein import distance as levenshtein
import pandas as pd
import dask.dataframe as dd



def spell(word, ref_df, ref_df_column, count=3, allow_not_found=False):
    def compute_distances(df):
        df["lev_distance"] = df[ref_df_column].apply(
            lambda x: levenshtein(word, x)
        )
        df_sorted = df.sort_values("lev_distance", ascending=True).head(count)

        # get best matches
        return df_sorted[[ref_df_column, "lev_distance"]]

    meta = pd.DataFrame(columns=[ref_df_column, "lev_distance"], dtype='object')
    closest_matches = ref_df.map_partitions(compute_distances, meta=meta)
    closest_combined = closest_matches.compute().sort_values("lev_distance", ascending=True).head(count).reset_index()

    word_dict = {str(i + 1): row[ref_df_column] for i, row in closest_combined.iterrows()}
    return word_dict


def return_spell_checked_word_list(ref_df, ref_df_column):
    """dask powered spell checking device for a custom list"""
    c_list = list(ref_df[ref_df_column].unique())

    ref_df = pd.DataFrame({ref_df_column: c_list})
    df = dd.from_pandas(ref_df, npartitions=4)

    c = "beep boop"
    word_list = []
    print(f"\nFor ALL {ref_df_column}'s enter 'ALL', or..")
    while c != "Done" or c.lower() != 'x':
        word = input("Enter a country name one at a time or type 'x' to stop: ")
        print()
        if word.lower() == 'x':
            return word_list
        if word.lower() == "all":
            print("\nARE YOU SURE YOU WANT ALL? (This may take 30 - 60 minutes)??")
            yn = y_n("Confirm (y/n): ")
            if yn:
                return c_list
            else:
                pass
        if word not in c_list:
            d = spell(word, df, ref_df_column, count=3)
            choices = list(d.values()) + ["None of these", "Done"]
            c = select_item_by_number(prompt="\nChoose the correct spelling: ", error="no.", choices=choices)
            if c != "None of these" and c != "Done":
                word = c
                print(f"{word} added\n")
                if not word in word_list:
                    word_list.append(word)
            elif c == "None of these":
                print(f"{word} is not in {ref_df_column}")
                yn = y_n("Would you like to view the available words? (y/n): ", error="Enter 'y' or 'n'")
                if yn:
                    for w in c_list:
                        print(w)
            else:
                return word_list
        else:
            if not word in word_list:
                word_list.append(word)

    return word_list

if __name__ == "__main__":
    # test
    df = pd.read_csv(r"C:\Users\sperks\Downloads\prb-wpds-2026-flat-en.csv")
    df = df[df['indicator_name'] == "Population, mid-2026"]
    ref_df_column = "name"


    wl = return_spell_checked_word_list(df, ref_df_column)
    print(wl)