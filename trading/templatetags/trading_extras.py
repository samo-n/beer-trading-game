from django import template

register = template.Library()

@register.filter
def get_item(dictionary, key):
    """Template filter to get an item from a dictionary by key"""
    return dictionary.get(key, 0)

@register.filter
def get_beer_type_id(beer_types, beer_name):
    """Template filter to get beer type ID by name"""
    for beer_type in beer_types:
        if beer_type.name == beer_name:
            return beer_type.id
    return None

@register.filter
def total_beers(beer_inventory):
    """Template filter to calculate total beers across all types"""
    total = 0
    for beer_type, beer_data in beer_inventory.items():
        total += beer_data.get('total', 0)
    return total 