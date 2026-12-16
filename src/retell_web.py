"""Server-side Retell v3. No public route, automatic retries or ambient credentials."""
import re
import httpx
from typing import Literal
from pydantic import BaseModel, SecretStr, ValidationError, Field

class Session(BaseModel):
    call_id: str = Field(pattern=r'^[A-Za-z0-9_-]{1,128}$')
    transport: Literal['gateway'] = 'gateway'
    ice_servers: list[dict] = Field(default_factory=list,repr=False)
    access_token: SecretStr = Field(min_length=1)

def create_session(agent_id: str, key: SecretStr, *, transport=None):
    if transport is None or not isinstance(transport,httpx.MockTransport):
        raise PermissionError('live sessions disabled pending verified access and budget')
    if not re.fullmatch('[a-zA-Z0-9_-]{1,128}',agent_id):
        raise ValueError('invalid agent')
    body = dict(agent_id=agent_id,agent_version='latest_published',agent_override=dict(agent=dict(
        max_call_duration_ms=60000,data_storage_setting='basic_attributes_only')))
    try:
        with httpx.Client(transport=transport,trust_env=False,timeout=8,follow_redirects=False) as client:
            response = client.post('https://api.retellai.com/v3/create-web-call',
                headers={'Authorization':'Bearer '+key.get_secret_value()},json=body)
            response.raise_for_status()
            return Session.model_validate(response.json())
    except (httpx.HTTPError,ValidationError,ValueError):
        pass
    raise RuntimeError('web call unavailable')
