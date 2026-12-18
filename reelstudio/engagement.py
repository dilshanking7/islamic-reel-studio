from __future__ import annotations
"""Read-only inbox/comment review. Replies are deliberately human-composed and separately approved."""
from .meta import MetaAPI

def recent_comments(media_id: str, limit: int=30):
    api=MetaAPI()
    return api.get(f"{media_id}/comments",{"fields":"id,text,username,timestamp,like_count","limit":max(1,min(int(limit),100))}).get("data",[])

def recent_media(user_id: str, limit: int=20):
    api=MetaAPI()
    return api.get(f"{user_id}/media",{"fields":"id,caption,media_type,permalink,timestamp,comments_count,like_count","limit":max(1,min(int(limit),100))}).get("data",[])

def reply_to_comment(comment_id: str, message: str, approved: bool=False):
    if not approved: raise PermissionError("Human approval required before sending a reply.")
    text=str(message).strip()
    if not text or len(text)>1000: raise ValueError("Reply must contain 1–1000 characters.")
    return MetaAPI().post(f"{comment_id}/replies",{"message":text})
