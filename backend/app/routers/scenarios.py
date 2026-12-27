"""Road networks, SUMO simulations and surrogate estimates. Owner: Lasal (TT-027)."""

from fastapi import APIRouter

from backend.app.errors import not_built_yet

router = APIRouter(tags=["scenarios"])


@router.get("/networks")
def list_networks() -> None:
    raise not_built_yet("TT-027")


@router.get("/networks/{network_id}")
def get_network(network_id: str) -> None:
    raise not_built_yet("TT-027")


@router.post("/simulations")
def start_simulation() -> None:
    raise not_built_yet("TT-027")


@router.get("/simulations/{run_id}")
def get_simulation(run_id: str) -> None:
    raise not_built_yet("TT-027")


@router.post("/predictions/scenario")
def predict_scenario() -> None:
    raise not_built_yet("TT-027")
