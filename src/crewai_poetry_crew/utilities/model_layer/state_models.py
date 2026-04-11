from pydantic import BaseModel


class StageSnapshotModel(BaseModel):
    task_name: str
    model_type: str
    created_at: str
    summary: str
