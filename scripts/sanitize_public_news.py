"""Serialize only public news fields and visible renderer block types."""
from urllib.parse import urlsplit

ITEM_STRINGS = {
    'id': 200, 'title': 2000, 'lead': 8000, 'status': 40,
    'createdAt': 200, 'updatedAt': 200,
}
ITEM_URLS = {'coverImage', 'coverImageGoogleUrl', 'coverImageYandexUrl'}
BLOCK_TYPES = {'text', 'insert', 'image', 'video'}
BLOCK_STRINGS = {
    'type': 40, 'content': 50000, 'html': 50000, 'caption': 2000,
    'presentation': 40, 'provider': 40,
}
BLOCK_URLS = {'url', 'googleUrl', 'yandexUrl'}
SYSTEM_TAGS = {'__system__', '__site_version__'}


def public_url(value):
    if not isinstance(value, str) or len(value) > 4000:
        return ''
    if not value:
        return ''
    try:
        parts = urlsplit(value)
        if parts.scheme == 'https' and parts.hostname and not parts.username and not parts.password:
            return value
    except ValueError:
        pass
    return ''


def public_blocks(blocks):
    if not isinstance(blocks, list):
        return []
    out = []
    for block in blocks:
        if not isinstance(block, dict):
            continue
        block_type = block.get('type')
        if not isinstance(block_type, str) or block_type not in BLOCK_TYPES:
            continue
        if 'hidden' in block and block['hidden'] is not False:
            continue
        clean = {}
        for key, value in block.items():
            if key in BLOCK_STRINGS and isinstance(value, str):
                clean[key] = value[:BLOCK_STRINGS[key]]
            elif key in BLOCK_URLS:
                clean[key] = public_url(value)
            elif key == 'hidden':
                clean[key] = False
        out.append(clean)
        if len(out) >= 200:
            break
    return out


def sanitize_public_items(items):
    if not isinstance(items, list):
        return []
    out = []
    for item in items:
        if not isinstance(item, dict) or item.get('status') != 'published':
            continue
        news_id = item.get('id')
        if not isinstance(news_id, str) or not news_id or news_id.startswith('__'):
            continue
        tags = item.get('tags')
        tags = [v for v in tags if isinstance(v, str)] if isinstance(tags, list) else []
        if SYSTEM_TAGS.intersection(tags):
            continue
        clean = {}
        for key, value in item.items():
            if key in ITEM_STRINGS and isinstance(value, str):
                clean[key] = value[:ITEM_STRINGS[key]]
            elif key in ITEM_URLS:
                clean[key] = public_url(value)
            elif key == 'tags':
                clean[key] = [v[:200] for v in tags if not v.startswith('__')][:30]
            elif key == 'blocks':
                clean[key] = public_blocks(value)
        clean.setdefault('blocks', [])
        out.append(clean)
    return out
