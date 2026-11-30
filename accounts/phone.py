import re

from django.core.exceptions import ValidationError


COUNTRY_CALLING_CODES = (
    ('+234', 'Nigeria (+234)'),
    ('+233', 'Ghana (+233)'),
    ('+237', 'Cameroon (+237)'),
    ('+254', 'Kenya (+254)'),
    ('+27', 'South Africa (+27)'),
    ('+44', 'United Kingdom (+44)'),
    ('+1', 'United States / Canada (+1)'),
)


def normalize_phone(value, calling_code='+234'):
    digits = re.sub(r'\D', '', value or '')
    if not digits:
        raise ValidationError('Enter a valid phone number.')

    if (value or '').strip().startswith('+'):
        normalized = f'+{digits}'
    elif (value or '').strip().startswith('00'):
        normalized = f'+{digits[2:]}'
    elif digits.startswith(calling_code.lstrip('+')):
        normalized = f'+{digits}'
    else:
        normalized = f'{calling_code}{digits.lstrip("0")}'

    if not normalized.startswith('+') or not 7 <= len(normalized[1:]) <= 15:
        raise ValidationError('Enter a valid international phone number.')
    return normalized


def split_phone(value):
    normalized = (value or '').strip()
    if not normalized.startswith('+'):
        return '+234', normalized

    for calling_code, _ in COUNTRY_CALLING_CODES:
        if normalized.startswith(calling_code):
            return calling_code, normalized[len(calling_code):]
    return '', normalized
