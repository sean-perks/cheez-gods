import pandas as pd
import matplotlib.pyplot as plt
import plotly.express as px
from matplotlib.patches import Rectangle, Circle
import numpy as np
from ColorTools import *
from input_validation import *
from matplotlib.colors import to_rgb, LogNorm

"""
plot tools is under development but will be implemented in cg_main to visualize results when done

"""


# visualize deep sea per cap
def lolipop_chart(df, eez_column, deeper_col, depth):
    if len(df) <= 20:
        top_n = len(df)
    else:
        top_n = 20

    top = (df.dropna(subset=[deeper_col])
             .nlargest(20, deeper_col)
             .sort_values(deeper_col))   # ascending, so the biggest ends up on top

    fig, ax = plt.subplots(figsize=(8, 7))

    ax.hlines(y=top[eez_column], xmin=1, xmax=top[deeper_col],
              color="gray", lw=1.5)
    ax.scatter(top[deeper_col], top[eez_column],
               s=80, color="#1f77b4", zorder=3)

    ax.set_xscale("log")
    ax.set_xlabel(f"Deeper than {depth} m per person (m², log scale)")
    ax.set_title(f"Deeper than {depth} per capita, top {top_n}")
    ax.grid(axis="x", alpha=0.3)
    plt.tight_layout()
    plt.show()


# best to view large scale country EEZ size and deep sea
def treemap(df, depth, cheesify="blue"):
    colors = ColorTools.cmap_to_plotly(ColorTools.get_cheese_theme(cheesify)) if cheesify else "Viridis"
    rc = "#fdf6e3" if cheesify else "lightgrey"

    # filter on just some deep
    df = df[df["area_under_threshold_km2"] > 0]
    fig = px.treemap(
        df,
        path=["SOVEREIGN1", "TERRITORY1"],
        values="eez_area",
        color="pct_deep",
        color_continuous_scale=colors,
    )
    fig.update_traces(root_color=rc)

    fig.update_layout(
        title=dict(
            text=("<b>Who Owns the Deep?</b><br>"
                  "<sup>Box size = a territory's ocean area (EEZ), grouped by the country that governs it. "
                  f"Color = share of that ocean deeper than {depth} m.</sup>"),
            x=0.01, xanchor="left", font=dict(size=24, color="#1f3b4d"),
        ),
        margin=dict(t=100, l=25, r=25, b=25),
        coloraxis_colorbar=dict(title=f"% deeper<br>than {depth} m"),
    )

    fig.show()


# default visualizes max depth on x, avg on y, total eez area with bubble size, and pct_deep for bubble color
# fully customizable in the function.
def bubble_chart(df, eez_column, x="max_depth", y="average_depth", bub_size="EEZ_KM2_Validation",
                 color_col="pct_deep",
                 xlab=None,
                 ylab=None,
                 title=None,
                 color_label=None,
                 cheesify=None):

    fig, ax = plt.subplots(figsize=(10, 7))
    xlab = xlab if xlab else x
    ylab = ylab if ylab else y
    title = title if title else f"{x} vs {y} (bubble size = {bub_size})"
    color_label = color_label if color_label else color_col

    # Style settings: default vs. cheese
    if cheesify:
        cmap, edge, bg, line = ColorTools.get_cheese_theme(cheesify), "#8a5a00", "#fffaf0", "#8a5a00"
    else:
        cmap, edge, bg, line = "viridis", "white", "white", "gray"

    fig.patch.set_facecolor(bg)
    ax.set_facecolor(bg)

    sc = ax.scatter(
        df[x],
        df[y],
        s=df[bub_size] / 5000,  # bubble size is tweak the divisor
        c=df[color_col],
        cmap=cmap,
        alpha=0.7,
        edgecolor=edge,
    )

    # outliers here, the 5 largest EEZs and the 5 deepest max depths
    outliers = pd.concat([
        df.nlargest(5, bub_size),
        df.nsmallest(5, x),
    ]).drop_duplicates()

    for _, r in outliers.iterrows():
        ax.annotate(
            r[eez_column],
            xy=(r[x], r[y]),  # the bubble
            xytext=(20, 20),                          # label offset in points
            textcoords="offset points",
            fontsize=8,
            arrowprops=dict(arrowstyle="-", color=line, lw=0.8),
        )

    ax.set_xlabel(xlab)
    ax.set_ylabel(ylab)
    ax.set_title(title)
    fig.colorbar(sc, label=color_label)
    plt.show()


# best for seeing top area under deep by sovereign and what territories make up the total.
def sidebar_rollup(df, depth):
    """works on territory1 only"""
    df = df[df["area_under_threshold_km2"] > 0]
    top_n = 10 if len(df) >= 10 else len(df)
    # top 10 sovereigns by total hadal area
    totals = df.groupby("SOVEREIGN1")["area_under_threshold_km2"].sum()
    top = totals.nlargest(top_n).index

    # rows = sovereigns, columns = territories, values = hadal area
    pivot = (df[df["SOVEREIGN1"].isin(top)]
             .pivot_table(index="SOVEREIGN1", columns="TERRITORY1",
                          values="area_under_threshold_km2", aggfunc="sum", fill_value=0))
    pivot = pivot.loc[totals[top].sort_values().index]  # biggest ends up on top

    ax = pivot.plot(kind="barh", stacked=True, figsize=(10, 6),
                    legend=False, colormap="tab20", edgecolor="white")

    # this labels only the segments big enough to read
    cutoff = totals.max() * 0.05
    for c in ax.containers:
        labels = [c.get_label() if bar.get_width() > cutoff else "" for bar in c]
        ax.bar_label(c, labels=labels, label_type="center", fontsize=7, rotation=15)

    ax.set_xlabel(f"Total area in EEZ deeper than {depth}m (km²)")
    ax.set_ylabel("")
    ax.set_title(f"km² of deeper than {depth}m, by sovereign, split by territory")
    plt.tight_layout()
    plt.show()


def plot_menu(df, eez_column, depth, deeper_col):
    if eez_column == 'TERRITORY1':
        figure = None
        while figure != "Exit":
            print("""
                
            Select plot type:
            
                1. Stacked Sidebar 
                    - Total area under threshold and which territories make the most deep fraction of the sovereign
                
                2. Bubble Chart
                    - Visualize max and Avg Depth in relation to the size of the country/territory and its percent deep.
                    
                3. Treemap
                    - visualize the entire dataset with sovereign nations total size and the territories that make 
                        it up. 
                        
                4. Lollipop Chart - Visualize deep sea per capita
                
                5. EXIT/STOP
            
            """)
            # @fixme this needs to be a dict of choices so it is easier to differentiate between the plots that must be grouped by territory1 vs not
            choice_list = ["Stacked Sidebar", "Bubble Chart", "Treemap", "Lollipop Chart", "Exit"]
            chart = input_int("\nSelect number (1 - 5): ", "no.", ge=1, le=5)
            figure = choice_list[chart-1]
            if figure == "Stacked Sidebar":
                sidebar_rollup(df, depth)

            elif figure == "Bubble Chart":
                bubble_chart(df, eez_column, x="max_depth", y="average_depth", bub_size="eez_area",
                             color_col="pct_deep",
                             xlab="Max depth (m)",
                             ylab="Average depth (m)",
                             title="Max vs. average depth (bubble size = EEZ area)",
                             color_label="pct_deep",
                             cheesify="blue")
            elif figure == "Treemap":
                treemap(df, depth)

            elif figure == "Lollipop Chart":
                lolipop_chart(df, eez_column, deeper_col, depth)


def wheels(df, eez_column, depth, n=10, ncols=5, cheesify=None):
    top = df[df["pct_deep"] > 0].nlargest(n, "pct_deep").reset_index(drop=True)
    bite = 90 * top["pct_deep"] / top["pct_deep"].max()

    cmap = ColorTools.get_cheese_theme(cheesify) if cheesify else plt.get_cmap("viridis")
    bg = "#2b1d0e" if cheesify else "#0b1f33"

    nrows = int(np.ceil(len(top) / ncols))
    fig, axes = plt.subplots(nrows, ncols, figsize=(2.4 * ncols, 2.7 * nrows),
                             facecolor=bg, squeeze=False)

    for i, ax in enumerate(axes.flat):
        ax.axis("off")
        if i >= len(top):
            continue
        b = bite[i]
        ax.pie([b, 360 - b], colors=[bg, cmap(b / 90)], startangle=-b / 2,
               wedgeprops=dict(edgecolor="white", linewidth=1.5))
        ax.set_title(f"{top.loc[i, eez_column]}\n{top.loc[i, 'pct_deep']:.2f}%",
                     color="white", fontsize=9)

    ter_label = "Territories" if eez_column == "TERRITORY1" else "Sovereign nations"
    fig.suptitle(f"{ter_label} with the most percent depth under {depth}m", color="white")
    plt.show()



if __name__ == "__main__":
    df = pd.read_csv(r"data/output/ALL_EEZ_STATS_BY_TERRITORY.csv")

    eez_column = 'TERRITORY1'
    depth = 6000
    deeper_col = f"deeper_than_6000_per_capita"

    plot_menu(df, eez_column, depth, deeper_col)







""" 
# test the plots:

    sidebar_rollup(df, 6000)
    lolipop_chart(df, "TERRITORY1", "deeper_than_6000_per_capita", 6000)
    bubble_chart(df, "TERRITORY1", x="max_depth", y="average_depth", bub_size="EEZ_KM2_Validation",
                 color_col="pct_deep",
                 xlab="Max depth (m)",
                 ylab="Average depth (m)",
                 title="Max vs. average depth (bubble size = EEZ area)",
                 color_label="pct_deep",
                 cheesify="blue")
                 
                 
Ref material:

bubble
https://matplotlib.org/stable/api/_as_gen/matplotlib.pyplot.scatter.html
https://matplotlib.org/stable/users/explain/text/annotations.html
https://matplotlib.org/3.7.4/tutorials/text/annotations.html#coordinate-systems-for-annotations

treemaps
https://plotly.com/python/treemaps/
https://plotly.com/python-api-reference/generated/plotly.express.treemap

lollipop
https://python-graph-gallery.com/lollipop-plot/
https://python-graph-gallery.com/180-basic-lollipop-plot/

barh
https://pandas.pydata.org/docs/reference/api/pandas.Series.plot.barh.html
https://matplotlib.org/stable/api/_as_gen/matplotlib.pyplot.bar_label.html


"""
