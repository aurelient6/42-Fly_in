from pydantic import BaseModel
from typing import Optional, Literal


class Metadata(BaseModel):
	zone: Literal["normal", "blocked", "restricted", "priority"] = Field(default="normal")
	color: Optional[str] = None
	max_drones: Optional[int] = Field(default=1)

	@model_validator(mode='after')
	def check_color(self):
		if self.color is not None:
			if " " in self.color.strip():
				raise ValueError("Color should be a single word")
		return self


class Hub(BaseModel):
	name: str
	x: int
	y: int
	metadata: Optional[Metadata] = None


class Map(BaseModel):
	nb_drones: int
	start_hub: Hub
	end_hub: Hub


class Connection(BaseModel):
