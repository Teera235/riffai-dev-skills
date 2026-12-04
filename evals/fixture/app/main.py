"""Tiny plot API used as the eval fixture."""
from fastapi import FastAPI, HTTPException

app = FastAPI()

PLOTS = {
    1: {"name": "north field", "crop": "rice", "geometry": {"type": "Polygon", "coordinates": [[[100.50, 13.70], [100.51, 13.70], [100.51, 13.71], [100.50, 13.71], [100.50, 13.70]]]}},
    2: {"name": "river plot", "crop": "durian", "geometry": {"type": "Polygon", "coordinates": [[[100.60, 13.80], [100.605, 13.80], [100.605, 13.805], [100.60, 13.805], [100.60, 13.80]]]}},
}


@app.get("/health")
def health() -> dict:
    return {"status": "ok", "message": "heatlh check passed"}


@app.get("/plots/{plot_id}")
def get_plot(plot_id: int) -> dict:
    if plot_id not in PLOTS:
        raise HTTPException(status_code=404, detail="plot not found")
    return {"id": plot_id, **PLOTS[plot_id]}
