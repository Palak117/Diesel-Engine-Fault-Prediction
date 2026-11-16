"""Pydantic v2 request and response schemas for AutoGuard AI V2 Backend."""

from __future__ import annotations

import math
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator


ENGINE_ID_REGEX = r"^[A-Za-z0-9_\-\.]{1,64}$"

REQUIRED_SIGNALS = [
    "TempEGR",
    "HPCInPrs",
    "EngRPM",
    "CACOutTemp",
    "MAF",
    "EngTq",
    "O2concEx",
    "TempCoEGR",
    "ExTemp",
    "InThrPos",
    "NOxconcEx",
    "PrsEGR",
    "HPCOutTemp",
    "InTemp",
    "LPTOutTemp",
    "MAP",
    "EGR_position_desired",
]

UNSUPPORTED_TELEMETRY_KEYS = {
    "cht",
    "cylinder_head_temp",
    "fuel_flow",
    "fuelflow",
    "oil_temp",
    "oil_temperature",
    "oil_prs",
    "oil_pressure",
    "vibration",
    "battery",
    "battery_voltage",
    "alternator",
    "alternator_current",
}


class SensorReadingInput(BaseModel):
    """Engine sensor input payload for prediction, monitoring, or forecasting.

    Accepts the 17 active diesel signals (PrsEGR can also be supplied via optional
    ExPrs alias), rejects NaN/Inf values, and records any unsupported auxiliary
    parameters (e.g., CHT, oil pressure, vibration, battery, alternator) without
    fabricating ML impact.
    """

    model_config = ConfigDict(extra="allow")

    TempEGR: float
    HPCInPrs: float
    EngRPM: float
    CACOutTemp: float
    MAF: float
    EngTq: float
    O2concEx: float
    TempCoEGR: float
    ExTemp: float
    InThrPos: float
    NOxconcEx: float
    PrsEGR: float | None = None
    HPCOutTemp: float
    InTemp: float
    LPTOutTemp: float
    MAP: float
    EGR_position_desired: float

    # Optional dataset alias (identical to PrsEGR in original dataset)
    ExPrs: float | None = None
    # Input scale mode: standardized dimensionless z-scores vs actual physical measurements
    input_mode: Literal["standardized_zscore", "physical_measurement"] | None = None
    # Optional timestamps or unsupported extra UI telemetry
    recorded_at: str | None = None
    auxiliary_telemetry: dict[str, Any] = Field(default_factory=dict)

    @model_validator(mode="after")
    def validate_signals(self) -> "SensorReadingInput":
        if self.recorded_at is not None and str(self.recorded_at).strip():
            raw_ts = str(self.recorded_at).strip()
            try:
                from datetime import datetime
                datetime.fromisoformat(raw_ts.replace("Z", "+00:00"))
            except Exception:
                raise ValueError(
                    f"Invalid timestamp format '{self.recorded_at}' for 'recorded_at'. "
                    "Must be a valid ISO 8601 timestamp (e.g. 2026-11-13T10:30:00Z)."
                )

        if self.PrsEGR is None:
            if self.ExPrs is not None:
                self.PrsEGR = float(self.ExPrs)
            else:
                raise ValueError("Missing required signal 'PrsEGR' (or alias 'ExPrs').")

        for field_name in REQUIRED_SIGNALS:
            val = getattr(self, field_name)
            if val is None or not math.isfinite(float(val)):
                raise ValueError(f"Signal '{field_name}' must be a finite numeric value.")

        if self.ExPrs is not None and not math.isfinite(float(self.ExPrs)):
            raise ValueError("Optional signal 'ExPrs' must be a finite numeric value.")
        return self

    def to_signal_dict(self) -> dict[str, float]:
        return {k: float(getattr(self, k)) for k in REQUIRED_SIGNALS}

    def collect_unsupported_inputs(self) -> dict[str, Any]:
        extras = dict(self.model_extra or {})
        merged = dict(self.auxiliary_telemetry)
        for k, v in extras.items():
            merged[k] = v
        return merged


class PredictRequest(BaseModel):
    engine_id: str = Field(default="ENG-001", min_length=1, max_length=64, pattern=ENGINE_ID_REGEX)
    input_mode: Literal["standardized_zscore", "physical_measurement"] = Field(
        default="standardized_zscore",
        description="Input scale mode: 'standardized_zscore' (dimensionless training scale) or 'physical_measurement' (engineering units: RPM, °C, kPa, etc.)",
    )
    reading: SensorReadingInput | None = None
    sequence: list[SensorReadingInput] | None = None
    use_history_context: bool = Field(
        default=True,
        description="When predicting a single reading, use up to 9 prior stored readings for causal rolling/diff features.",
    )
    save_to_history: bool = True
    include_forecast: bool = False
    source: str = Field(default="manual", max_length=32)

    @model_validator(mode="after")
    def check_payload(self) -> "PredictRequest":
        if self.reading is None and (self.sequence is None or len(self.sequence) == 0):
            raise ValueError("Provide either 'reading' or a non-empty 'sequence'.")
        if self.reading is not None and self.sequence is not None:
            raise ValueError("Provide either 'reading' or 'sequence', not both.")
        return self


class IngestRequest(BaseModel):
    engine_id: str = Field(default="ENG-001", min_length=1, max_length=64, pattern=ENGINE_ID_REGEX)
    readings: list[SensorReadingInput] = Field(..., min_length=1, max_length=500)
    input_mode: Literal["standardized_zscore", "physical_measurement"] = Field(
        default="standardized_zscore",
        description="Batch scale mode: 'standardized_zscore' or 'physical_measurement'.",
    )
    source: str = Field(default="stream", max_length=32)
    run_prediction_on_latest: bool = False


class ForecastRequest(BaseModel):
    engine_id: str = Field(default="ENG-001", min_length=1, max_length=64, pattern=ENGINE_ID_REGEX)
    input_mode: Literal["standardized_zscore", "physical_measurement"] = Field(
        default="standardized_zscore",
        description="Forecast mode: 'standardized_zscore' (dimensionless) or 'physical_measurement' (engineering units: RPM, °C, kPa, etc.).",
    )
    sequence: list[SensorReadingInput] | None = None
    save_to_history: bool = True
    history_limit: int | None = Field(
        default=5,
        ge=5,
        le=5,
        description="Strict maximum of 5 previous readings used for forecasting.",
    )
    include_benchmark: bool = Field(
        default=False,
        description="Whether to include benchmark/preset readings in forecast history.",
    )


class RULRequest(BaseModel):
    engine_id: str = Field(default="ENG-001", min_length=1, max_length=64, pattern=ENGINE_ID_REGEX)
    reading: SensorReadingInput | None = None


class EngineCreateRequest(BaseModel):
    engine_id: str = Field(..., min_length=1, max_length=64, pattern=ENGINE_ID_REGEX)
    name: str = Field(..., min_length=1, max_length=120)
    engine_model: str = Field(default="Automotive Diesel Engine V2 (17-Signal RDE)", max_length=120)
    manufacturer: str = Field(default="", max_length=120)
    location: str = Field(default="Test Bench / Fleet", max_length=120)
    classification: Literal["Operational", "Test", "Archived"] = Field(default="Operational")
    notes: str = Field(default="", max_length=500)


class EngineUpdateRequest(BaseModel):
    name: str | None = Field(default=None, max_length=120)
    engine_model: str | None = Field(default=None, max_length=120)
    manufacturer: str | None = Field(default=None, max_length=120)
    location: str | None = Field(default=None, max_length=120)
    classification: Literal["Operational", "Test", "Archived"] | None = None
    notes: str | None = Field(default=None, max_length=500)


class MaintenanceUpdateRequest(BaseModel):
    status: Literal["Open", "In Progress", "Resolved", "Dismissed"] | None = None
    technician_notes: str | None = Field(default=None, max_length=2000)


class PartialSensorInput(BaseModel):
    """Partial or complete sensor input for sensor-level predictive maintenance."""

    model_config = ConfigDict(extra="allow")

    TempEGR: float | None = None
    HPCInPrs: float | None = None
    EngRPM: float | None = None
    CACOutTemp: float | None = None
    MAF: float | None = None
    EngTq: float | None = None
    O2concEx: float | None = None
    TempCoEGR: float | None = None
    ExTemp: float | None = None
    InThrPos: float | None = None
    NOxconcEx: float | None = None
    PrsEGR: float | None = None
    HPCOutTemp: float | None = None
    InTemp: float | None = None
    LPTOutTemp: float | None = None
    MAP: float | None = None
    EGR_position_desired: float | None = None
    ExPrs: float | None = None
    input_mode: Literal["standardized_zscore", "physical_measurement"] | None = None
    auxiliary_telemetry: dict[str, Any] = Field(default_factory=dict)

    @model_validator(mode="after")
    def validate_provided(self) -> "PartialSensorInput":
        if self.PrsEGR is None and self.ExPrs is not None:
            self.PrsEGR = float(self.ExPrs)
        for field_name in REQUIRED_SIGNALS:
            val = getattr(self, field_name)
            if val is not None and not math.isfinite(float(val)):
                raise ValueError(f"Signal '{field_name}' must be a finite numeric value.")
        return self

    def to_optional_dict(self) -> dict[str, float | None]:
        return {k: (float(getattr(self, k)) if getattr(self, k) is not None else None) for k in REQUIRED_SIGNALS}

    def collect_unsupported_inputs(self) -> dict[str, Any]:
        extras = dict(self.model_extra or {})
        merged = dict(self.auxiliary_telemetry)
        for k, v in extras.items():
            merged[k] = v
        return merged


class SensorDiagnoseRequest(BaseModel):
    engine_id: str = Field(default="ENG-001", min_length=1, max_length=64, pattern=ENGINE_ID_REGEX)
    input_mode: Literal["standardized_zscore", "physical_measurement"] = Field(
        default="standardized_zscore",
        description="Input scale mode: 'standardized_zscore' or 'physical_measurement'",
    )
    reading: PartialSensorInput
    use_history_context: bool = True


class MaintenanceVerifyRequest(BaseModel):
    input_mode: Literal["standardized_zscore", "physical_measurement"] | None = Field(
        default=None,
        description="Input scale mode: 'standardized_zscore' or 'physical_measurement'",
    )
    reading: SensorReadingInput
    technician_repair_notes: str = Field(
        default="",
        description="Detailed technician notes on the physical inspection, component cleaning, or repair performed.",
    )
    status: str = Field(
        default="Resolved",
        description="Updated work order status: 'Resolved' or 'In Progress'.",
    )


class EngineDeleteRequest(BaseModel):
    confirm_engine_id: str = Field(
        ...,
        description="Exact engine ID confirmation required to proceed with permanent deletion.",
    )
    reason: str = Field(
        default="Manual permanent deletion requested by operator with confirmation",
        max_length=500,
    )


