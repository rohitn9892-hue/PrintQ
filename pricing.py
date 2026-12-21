"""
Price calculation is kept in its own file so it is easy to test and change.
The price is ALWAYS calculated on the server, never trusted from the browser.
"""
import math
import config


def calculate_price(pages, copies, color, double_sided, binding):
    """Return the total price in rupees (rounded up to the nearest rupee)."""
    per_page = config.PRICE_PER_PAGE["color" if color else "bw"]
    if double_sided:
        per_page *= config.DOUBLE_SIDED_MULTIPLIER

    printing = pages * per_page * copies
    binding_cost = config.BINDING_PRICES.get(binding, 0) * copies
    return math.ceil(printing + binding_cost)
