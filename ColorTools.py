import matplotlib.colors as mcolors
import matplotlib.pyplot as plt
import random
from matplotlib.colors import LinearSegmentedColormap
from matplotlib.colors import to_hex


class ColorTools:

    @staticmethod
    def get_all_colors():
        """Gets a list of all available colors in matplotlib.pyplot"""
        return list(mcolors.CSS4_COLORS)

    @staticmethod
    def filter_list(a_list, exclusion_tuple):
        """Filters out excluded elements from a list."""
        return [list_element for list_element in a_list if list_element not in exclusion_tuple]

    @staticmethod
    def get_random_cmap():
        cmap_list = plt.colormaps()
        random_number = random.randint(0, 165)
        random_cmap = cmap_list[random_number]
        print(random_cmap)
        return random_cmap

    @classmethod
    def get_random_color_list(cls, num, excluded_colors=("white", "snow")):
        """Randomly generateds a list of colors that is the length of the input int
        if the input int is larger than the available colors, then it starts to repeat."""
        all_colors = cls.get_all_colors()
        if excluded_colors is not None:
            all_colors = cls.filter_list(all_colors, excluded_colors)
        acl = len(all_colors)
        random.shuffle(all_colors)
        colors = []

        for n in range(num):
            color = all_colors[n % acl]
            colors.append(color)
            print(f"gdf {n + 1} color: {color}")
        return colors


    @staticmethod
    def get_cheese_theme(type="cheddar"):
        palettes = {
            "cheddar": ["#fbe9a0", "#f4c430", "#e08a00", "#8a4b00"],
            "swiss": ["#fffbe6", "#f7e7a1", "#e9c46a", "#b8860b"],
            "brie": ["#fffdf5", "#f5efd6", "#e8dca8", "#c9b37a"],
            "blue": ["#fdf6e3", "#b8c9d0", "#4f7f8a", "#1f3b4d"],
            "gouda": ["#f9dc8c", "#e9a23b", "#c8571e", "#7a1f12"],
            "parmesan": ["#fff3c4", "#f0d27a", "#d4a63c", "#a2741a"],
            "pepper_jack": ["#fff6d6", "#f4d35e", "#ee6c4d", "#8d0801"],
            "american": ["#ffe066", "#ffc300", "#ff9f1c", "#e85d04"],
        }

        key = str(type).lower().replace(" ", "_")
        if key not in palettes:
            print(f"Unknown cheese '{type}', using cheddar. Options: {', '.join(palettes)}")
            key = "cheddar"

        return LinearSegmentedColormap.from_list(key, palettes[key])

    @staticmethod
    def cmap_to_plotly(cmap, n=6):
        """Sample a matplotlib colormap into a Plotly color scale."""
        return [[i / (n - 1), to_hex(cmap(i / (n - 1)))] for i in range(n)]


