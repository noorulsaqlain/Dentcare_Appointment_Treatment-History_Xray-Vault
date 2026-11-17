from typing import Any, Optional
from bson import ObjectId
from pydantic import BaseModel, ConfigDict, field_validator
from pydantic_core import core_schema
import unicodedata


class SafeInputModel(BaseModel):
    """Normalize request text and remove unsafe control characters at the API boundary."""
    model_config = ConfigDict(str_strip_whitespace=True)

    @field_validator("*", mode="before")
    @classmethod
    def sanitize_text_inputs(cls, value: Any) -> Any:
        def clean(text: str) -> str:
            return "".join(
                char for char in text
                if unicodedata.category(char) != "Cc" or char in "\n\t\r"
            ).strip()

        if isinstance(value, str):
            return clean(value)
        if isinstance(value, list):
            return [clean(item) if isinstance(item, str) else item for item in value]
        return value


class PyObjectId(str):
    """Custom type to cleanly validate and convert MongoDB ObjectId to string in Pydantic v2."""
    @classmethod
    def __get_pydantic_core_schema__(cls, _source_type: Any, _handler: Any) -> core_schema.CoreSchema:
        return core_schema.json_or_python_schema(
            json_schema=core_schema.str_schema(),
            python_schema=core_schema.union_schema([
                core_schema.is_instance_schema(ObjectId),
                core_schema.chain_schema([
                    core_schema.str_schema(),
                    core_schema.no_info_plain_validator_function(cls.validate)
                ])
            ]),
            serialization=core_schema.plain_serializer_function_ser_schema(lambda x: str(x))
        )

    @classmethod
    def validate(cls, value: Any) -> str:
        if isinstance(value, ObjectId):
            return str(value)
        if isinstance(value, str) and ObjectId.is_valid(value):
            return value
        raise ValueError(f"Invalid ObjectId: {value}")


class MongoBaseSchema(BaseModel):
    """Base schema for Mongo documents with populate_by_name and alias support."""
    model_config = ConfigDict(
        populate_by_name=True,
        arbitrary_types_allowed=True,
        json_encoders={ObjectId: str}
    )


def serialize_doc(doc: Optional[dict]) -> Optional[dict]:
    """
    Recursively converts MongoDB ObjectIds and Datetimes to JSON-serializable primitives.
    Sets both '_id' and 'id' as string for complete frontend parity.
    """
    if doc is None:
        return None
    res = {}
    for k, v in doc.items():
        if isinstance(v, ObjectId):
            res[k] = str(v)
            if k == "_id":
                res["id"] = str(v)
        elif isinstance(v, dict):
            res[k] = serialize_doc(v)
        elif isinstance(v, list):
            res[k] = [serialize_doc(item) if isinstance(item, dict) else (str(item) if isinstance(item, ObjectId) else item) for item in v]
        else:
            res[k] = v
    if "_id" in res and "id" not in res:
        res["id"] = str(res["_id"])
    return res
