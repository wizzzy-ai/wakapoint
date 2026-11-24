DEFAULT_DESTINATION_IMAGE = {
    'image': '/static/dashboard/nexora/pictures/Passengers_waiting_at_bus_shelter_24377c9b_2K.jpg',
    'alt': 'Passengers waiting at a bus station',
    'credit': '',
    'credit_url': '',
}

FEATURED_DESTINATION_SPECS = (
    {
        'origin': 'Lagos',
        'destination': 'Abuja',
        'eyebrow': 'COAST TO CAPITAL',
        'description': 'Leave the shoreline behind and head for the heart of the capital.',
        'image': 'https://upload.wikimedia.org/wikipedia/commons/thumb/8/87/National_Mosque_Abuja.jpg/1280px-National_Mosque_Abuja.jpg',
        'alt': 'Abuja National Mosque beneath a dramatic sky',
        'credit': 'Photo: Tarikhaldun · CC BY-SA 4.0',
        'credit_url': 'https://commons.wikimedia.org/wiki/File:National_Mosque_Abuja.jpg',
    },
    {
        'origin': 'Lagos',
        'destination': 'Port Harcourt',
        'eyebrow': 'SOUTHERN CORRIDOR',
        'description': 'Make the southern journey with your seat and ticket ready in advance.',
        **DEFAULT_DESTINATION_IMAGE,
    },
    {
        'origin': 'Abuja',
        'destination': 'Enugu',
        'eyebrow': 'EASTERN ROUTE',
        'description': 'Travel east toward Enugu, the Coal City framed by green hills.',
        'image': 'https://upload.wikimedia.org/wikipedia/commons/f/f4/Enugu_panorama1.jpg',
        'alt': 'Panoramic view across Enugu and its surrounding hills',
        'credit': 'Photo: Ukabia / Altaitechnologies · Public domain',
        'credit_url': 'https://commons.wikimedia.org/wiki/File:Enugu_panorama1.jpg',
    },
)

DESTINATION_IMAGES = {
    (item['origin'].casefold(), item['destination'].casefold()): {
        'image': item['image'],
        'alt': item['alt'],
        'credit': item['credit'],
        'credit_url': item['credit_url'],
    }
    for item in FEATURED_DESTINATION_SPECS
}


def destination_image_for(origin, destination):
    return DESTINATION_IMAGES.get(
        (origin.casefold(), destination.casefold()),
        DEFAULT_DESTINATION_IMAGE,
    )
