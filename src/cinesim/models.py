from __future__ import annotations
from pydantic import BaseModel, Field
from typing import List, Optional, Dict, Tuple

class Line(BaseModel):
    scene_id: str
    line_id: str
    character: Optional[str] = None
    text: str
    parenthetical: Optional[str] = None
    order: int

class Scene(BaseModel):
    script_id: str
    scene_id: str
    heading: str  # e.g., "INT. LIVING ROOM - NIGHT"
    location: Optional[str] = None
    time_of_day: Optional[str] = None
    order: int

class ScriptDoc(BaseModel):
    script_id: str
    title: str
    scenes: List[Scene]
    lines: List[Line]
    characters: List[str] = Field(default_factory=list)

class StyleProfile(BaseModel):
    script_id: str
    character: str
    token_freq: Dict[str, float]
    avg_sentence_len: float
    punctuation_rate: Dict[str, float]
    top_ngrams: List[Tuple[str, float]]

class CanonChunk(BaseModel):
    script_id: str
    scene_id: str
    line_id: str
    character: Optional[str]
    text: str
    heading: str
    meta: Dict[str, str] = Field(default_factory=dict)