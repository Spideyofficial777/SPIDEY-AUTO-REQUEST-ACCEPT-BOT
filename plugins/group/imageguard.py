"""Image classification with Google Cloud Vision SafeSearch.

Used by adultguard.py for photos and static stickers. The feature is on only
when GOOGLE_VISION_API_KEY is set (environment variable or configs.py).

Fail-open: if the key is missing, the API call fails, or the response is
unexpected, the image is NOT treated as adult and the message is left alone.
"""
import base64
import logging
from collections import OrderedDict

import aiohttp

import os

GOOGLE_VISION_API_KEY = os.getenv('GOOGLE_VISION_API_KEY', '')

logger = logging.getLogger(__name__)

VISION_URL = 'https://vision.googleapis.com/v1/images:annotate'
# SafeSearch "adult" levels that count as a violation. POSSIBLE is ignored to
# keep false positives down. Add 'POSSIBLE' here for a stricter filter.
ADULT_LEVELS = ('LIKELY', 'VERY_LIKELY')
CACHE_SIZE = 2000
_TIMEOUT = aiohttp.ClientTimeout(total=15)

_cache = OrderedDict()
_warned_disabled = False


def is_enabled():
    global _warned_disabled
    if not GOOGLE_VISION_API_KEY and not _warned_disabled:
        logger.info('image adult check is off: GOOGLE_VISION_API_KEY is not set')
        _warned_disabled = True
    return bool(GOOGLE_VISION_API_KEY)


def _error_message(payload):
    """Google's error text from a failed response. Never contains the key."""
    if isinstance(payload, dict):
        error = payload.get('error')
        if isinstance(error, dict):
            return error.get('message', 'no message')
    return 'no error details'


def parse_response(payload):
    """Return True (adult), False (not adult) or None (unknown) from a Vision response."""
    if not isinstance(payload, dict):
        return None
    responses = payload.get('responses') or []
    if not responses or not isinstance(responses[0], dict):
        return None
    first = responses[0]
    if 'error' in first:
        logger.warning('Vision API returned an error: %s', _error_message({'error': first['error']}))
        return None
    safe = first.get('safeSearchAnnotation')
    if not isinstance(safe, dict):
        return None
    return safe.get('adult') in ADULT_LEVELS


def _remember(key, value):
    _cache[key] = value
    _cache.move_to_end(key)
    while len(_cache) > CACHE_SIZE:
        _cache.popitem(last=False)


async def classify_image(file_key, data):
    """Return True if the image is adult, False if not, None if it could not be checked."""
    if file_key in _cache:
        return _cache[file_key]
    if not GOOGLE_VISION_API_KEY:
        return None
    body = {
        'requests': [{
            'image': {'content': base64.b64encode(data).decode('ascii')},
            'features': [{'type': 'SAFE_SEARCH_DETECTION'}],
        }]
    }
    # The key goes in a header, not the URL, so it does not appear in logs.
    headers = {'x-goog-api-key': GOOGLE_VISION_API_KEY}
    try:
        async with aiohttp.ClientSession(timeout=_TIMEOUT) as session:
            async with session.post(VISION_URL, json=body, headers=headers) as resp:
                payload = await resp.json(content_type=None)
                if resp.status != 200:
                    logger.warning(
                        'Vision API HTTP %s; image not checked: %s',
                        resp.status, _error_message(payload),
                    )
                    return None
    except Exception as exc:
        logger.warning('Vision API request failed; image not checked: %s', type(exc).__name__)
        return None
    result = parse_response(payload)
    if result is not None:
        _remember(file_key, result)
    return result
