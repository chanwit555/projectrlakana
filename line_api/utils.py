import os
import requests
from django.conf import settings
import logging

logger = logging.getLogger(__name__)

LINE_TOKEN = os.environ.get('LINE_CHANNEL_TOKEN') or getattr(settings, 'LINE_CHANNEL_TOKEN', None)
LINE_REPLY_URL = 'https://api.line.me/v2/bot/message/reply'
LINE_PUSH_URL = 'https://api.line.me/v2/bot/message/push'
LINE_PROFILE_URL = 'https://api.line.me/v2/bot/profile/'


def push_text(user_id, text):
    if not LINE_TOKEN:
        logger.warning('LINE token not configured; cannot push')
        return False, 'no token'
    headers = {'Authorization': f'Bearer {LINE_TOKEN}', 'Content-Type': 'application/json'}
    payload = {'to': user_id, 'messages': [{'type': 'text', 'text': text}]}
    try:
        r = requests.post(LINE_PUSH_URL, headers=headers, json=payload, timeout=10)
        logger.debug('LINE push status=%s body=%s', r.status_code, r.text)
        return r.status_code == 200, r.text
    except Exception as exc:
        logger.exception('Exception pushing LINE message: %s', exc)
        return False, str(exc)


def get_profile(user_id):
    if not LINE_TOKEN:
        return {}
    try:
        r = requests.get(LINE_PROFILE_URL + user_id, headers={'Authorization': f'Bearer {LINE_TOKEN}'}, timeout=10)
        if r.status_code == 200:
            return r.json()
    except Exception:
        logger.exception('Failed to fetch LINE profile for %s', user_id)
    return {}
