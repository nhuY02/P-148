"""Allowlisted tools for the native loop and structured catalog lookup."""
from collections.abc import Callable
from dataclasses import dataclass
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

from app.guardrails import TOOL_INPUT_SCHEMAS
from app.tools import calculations, catalog
from .finance import FinanceOptionsInput, FinanceRequestInput, prepare_options
from .energy_comparison import EnergyComparisonInput, prepare_comparison
from .vehicle_facts import FactLookup, lookup as lookup_facts
from .vehicle_groups import GroupRequest, lookup_group


class ActionInput(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)
    summary: str = Field(min_length=1, max_length=1000)
    model: str | None = Field(None, max_length=200)


class SearchInput(TOOL_INPUT_SCHEMAS["search_vehicles"]):
    budget_mode: Literal["max", "near"] = Field(
        "max", description="near: prioritize prices closest to supplied budget without exceeding it; max: offer diverse choices below a ceiling."
    )


class VehicleInput(TOOL_INPUT_SCHEMAS["get_vehicle"]):
    show_vehicle_cards: bool = Field(False, description="True only when the customer asks to see/introduce/select a model or compare whole models. False for follow-up facts, colors, policies, costs and finance preparation.")


class CompareInput(TOOL_INPUT_SCHEMAS["compare_vehicles"]):
    show_vehicle_cards: bool = Field(False, description="True for an overall comparison to choose between models. False for follow-up comparisons about a particular fact, battery, policy or cost.")


@dataclass(frozen=True)
class ToolSpec:
    name: str
    description: str
    schema: type[BaseModel]
    handler: Callable | None
    intent: str
    writes: bool = False

    def definition(self):
        return {"type": "function", "function": {
            "name": self.name, "description": self.description,
            # Non-strict provider schema; Pydantic remains the execution boundary.
            "parameters": self.schema.model_json_schema(), "strict": False,
        }}


def build_registry():
    def vehicle(model, show_vehicle_cards=False):
        result = catalog.get_vehicle(model)
        if "vehicle" in result:
            result = {**result, "vehicle": {k: v for k, v in result["vehicle"].items() if k != "raw"}}
        return result

    def compare(models, show_vehicle_cards=False):
        return catalog.compare_vehicles(models)

    def read(name, description, handler, intent="vehicle_info", schema=None):
        return ToolSpec(name, description, schema or TOOL_INPUT_SCHEMAS[name], handler, intent)

    def installment(**args):
        result = calculations.estimate_installment(args).model_dump(mode="json")
        if result["status"] == "not_configured":
            # A missing financing assumption does not invalidate catalog facts.
            # Keep them separate from the unsuccessful calculation and its inputs.
            result["verified_context"] = vehicle(args["model_name"])
        return result

    specs = [
        read("list_vehicle_models", "List ALL active models whose names equal or start with a requested model-group prefix. Returns sourced configuration-specific facts for every model in ONE call; never use representative overview lists as a complete family inventory. null group lists all models. No per-model lookups needed.", lookup_group, schema=GroupRequest),
        read("get_vehicle_facts", "Read only the requested catalog facts for one model and configuration. Returns sourced fields; never computes prices for additional batteries.", lookup_facts, schema=FactLookup),
        read("prepare_finance_options", "Offer TWO choices for installments/deposit: a prefilled self-service form or AI-assisted request preparation. Call as soon as user wants an estimate/application, even with partial information. Pass known customer inputs only; do not guess rate or term. Rates are hypothetical customer-selected assumptions; no lender policy is required for simulation. Returns sourced price and simulation if complete. No order is created.", prepare_options, "installment_info", FinanceOptionsInput),
        ToolSpec("create_finance_request", "Prepare a real installment/deposit lead for staff review ONLY when customer explicitly chooses AI assistance. Collect name, phone, model; installment also requires down payment, months, hypothetical annual rate chosen by customer, occupation and self-reported monthly income; deposit requires proposed amount. Server shows a complete summary and requires a separate confirmation before creating pending_review lead. Never approves loans or collects money. No user_id/status/request key arguments allowed.", FinanceRequestInput, None, "installment_request", True),
        read("search_vehicles", "Find catalog vehicles by supplied purchase budget in millions of VND, daily distance, color, exclusions and preferences. Use budget_mode=near for around/tầm/khoảng a budget; max for dưới/tối đa. Optional inputs may be omitted; do not invent customer criteria. Results may explicitly flag relaxed budget recommendations.", catalog.search_vehicles, "recommend_vehicle", SearchInput),
        read("get_vehicle", "Get sourced facts for one catalog model. Unknown or ambiguous names return candidates, never silently choose one. Set show_vehicle_cards=true only for a requested model introduction/display or overall model selection; follow-up lookups do not need cards.", vehicle, schema=VehicleInput),
        read("compare_vehicles", "Compare two or more explicitly identified catalog models using sourced facts. Set show_vehicle_cards=true for an overall comparison to choose a model; false for follow-up facts.", compare, "compare_vehicles", CompareInput),
        read("get_catalog_overview", "Get catalog overview and model names; use to discover available models.", catalog.get_catalog_overview),
        read("get_cheapest_vehicles", "Get catalog models with the lowest purchase prices.", catalog.get_cheapest_vehicles),
        read("get_catalog_colors", "Find models matching a COLOR (for example red, white). color_query must be a color, NEVER a vehicle name. To ask which colors one named model has, use get_vehicle instead. An empty matching_models does not mean a vehicle is absent from catalog.", catalog.get_catalog_colors),
        read("search_policy_rag", "Retrieve sourced policy, installment/financing conditions, warranty, technical and safety documents. For general installment questions, retrieve policy here before attempting a calculation. vehicle_id must be a catalog vehicle ID, not a display name. Empty results cannot establish facts or lender terms.", catalog.search_policy_rag, "battery_policy"),
        read("get_battery_policy", "Retrieve battery rental/swap policies. Missing fees are unknown.", lambda model=None: catalog.get_battery_policy(model), "battery_policy"),
        read("estimate_installment", "Calculate monthly installment for a named vehicle with a known term and APR. Pass customer's cash down payment as down_payment_vnd; code converts it using catalog price. Alternatively use down_payment_pct (fraction), never both. apr is annual fraction. Missing assumptions return not_configured with missing fields and verified_context. This tool cannot determine loan duration from down payment alone. Ask monthly repayment capacity or preferred term and retrieve approved lender policy; never invent financial inputs, APR or available terms.", installment, "installment_info", calculations.EstimateInstallmentInput),
        read("compare_with_gasoline", "Compare electricity versus gasoline ENERGY costs using the website calculator. Call immediately for savings questions, even with partial inputs; returns the next question or a deterministic estimate. Basis: customer's consumption or measured gasoline spend+distance; otherwise ask them to choose reference assumptions. No verified gasoline-model catalog exists: NEVER invent consumption for Vision/Wave/etc. Pass only inputs supplied by user; retain previous energy_draft. price_mode=reference ONLY if user explicitly agrees to reference prices; old snapshots are labelled historical, never current. Not total ownership cost. Do not calculate values mentally.", prepare_comparison, "compare_with_gasoline", EnergyComparisonInput),
        read("estimate_ownership_cost", "Calculate ownership cost using explicit period, monthly distance and battery option; requires sourced/configured assumptions.", lambda **args: calculations.estimate_ownership_cost(args).model_dump(mode="json"), "cost_estimate", calculations.EstimateOwnershipInput),
        read("find_showrooms", "Find dealer/showroom locations. Omit location to obtain available directory information.", catalog.find_showrooms, "find_showroom"),
        ToolSpec("handoff_to_human", "Propose transferring a request to staff. Server requires a separate user confirmation before creating a ticket. Does not place deposits or approve financing.", ActionInput, None, "installment_request", True),
        ToolSpec("create_complaint_ticket", "Propose a complaint ticket with the customer's problem. Server requires separate confirmation before creating it.", ActionInput, None, "complaint", True),
    ]
    return {spec.name: spec for spec in specs}
