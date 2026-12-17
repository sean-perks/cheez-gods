from input_validation import *
import numpy as np
from Levenshtein import distance as levenshtein
import pandas as pd



def spell(word, names, count=3):
    """
    Return the `count` names closest to `word` (by Levenshtein edit distance)
    as a dict like {'1': 'Norway', '2': 'Norfolk Island', ...}.

    Comparison ignores case, so 'norway' is an exact match for 'Norway'.
    """
    w = word.lower()
    ranked = sorted(names, key=lambda n: levenshtein(w, n))
    return {str(i + 1): n for i, n in enumerate(ranked[:count])}


def return_spell_checked_word_list(ref_df, ref_df_column):
    """
    Interactively build a list of valid names from ref_df[ref_df_column].

    The user types names one at a time. Exact matches (any capitalization) are
    added directly; anything else shows the closest spellings to choose from.
    Typing 'all' (after confirming) returns every unique name; typing 'x' or
    choosing 'Done' stops and returns the names collected so far.
    """
    # every unique valid name (dropna so a blank cell can't break the comparison)
    c_list = list(ref_df[ref_df_column].dropna().unique())
    # lowercase -> proper spelling, for case-insensitive exact matching
    lookup = {name.lower(): name for name in c_list}

    word_list = []
    print(f"\nFor ALL {ref_df_column}'s enter 'ALL', or..")

    while True:
        word = input("Enter a country name one at a time or type 'x' to stop: ")
        print()

        if word.lower() == 'x':
            return word_list

        if word.lower() == "all":
            print("\nARE YOU SURE YOU WANT ALL? (This may take up to 20 minutes)?")
            if y_n("Confirm (y/n): "):
                return c_list
            continue  # not confirmed: ask for the next name

        # exact match (ignoring case): add it and move on
        if word.lower() in lookup:
            name = lookup[word.lower()]
            if name not in word_list:
                word_list.append(name)
            continue

        # no exact match: offer the closest spellings
        suggestions = spell(word, c_list, count=3)
        choices = list(suggestions.values()) + ["None of these", "Done"]
        choice = select_item_by_number(
            prompt="\nChoose the correct spelling: ", error="no.", choices=choices
        )

        if choice == "Done":
            return word_list

        if choice == "None of these":
            print(f"{word} is not in {ref_df_column}")
            if y_n("Would you like to view the available words? (y/n): ",
                   error="Enter 'y' or 'n'"):
                for name in c_list:
                    print(name)
            continue

        # user picked one of the suggested spellings
        print(f"{choice} added\n")
        if choice not in word_list:
            word_list.append(choice)


if __name__ == "__main__":
    # quick manual test
    import pandas as pd

    df = pd.read_csv(r"C:\Users\seanp\PycharmProjects\cheez-gods\data\wpds_census_2026\prb-wpds-2026-flat-en.csv")
    df = df[df['indicator_name'] == "Population, mid-2026"]

    print(return_spell_checked_word_list(df, "name"))
