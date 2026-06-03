from pydantic import BaseModel


class AnalyticsPayload(BaseModel):
    event_type: str
    page_path: str
    metadata: str
