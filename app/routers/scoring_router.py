from fastapi import APIRouter, Depends, HTTPException, Query
from fastapi.responses import HTMLResponse
from sqlalchemy.orm import Session
from typing import List, Optional

from app.database import get_db
from app.auth import require_user
from app.models import User, Project, Shop, ScoreResult
from app.scoring import ScoringEngine, validate_weights
from app.score_report import render_score_report
from app.schemas import ScoreEvaluate, ScoreBatchEvaluate, ScoreResultOut, ScoreExplain

router = APIRouter(prefix="/api/scoring", tags=["Location Scoring"])


def _get_project(project_id: int, user: User, db: Session):
    project = db.query(Project).filter(
        Project.id == project_id,
        Project.user_id == user.id,
    ).first()
    if not project:
        raise HTTPException(status_code=404, detail="Project not found or access denied.")
    return project


def _checked_weights(weights):
    try:
        return validate_weights(weights)
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc


@router.post("/evaluate")
def evaluate(payload: ScoreEvaluate, current_user: User = Depends(require_user), db: Session = Depends(get_db)):
    project = _get_project(payload.project_id, current_user, db)
    shop = db.query(Shop).filter(Shop.id == payload.shop_id).first()
    if not shop:
        raise HTTPException(status_code=404, detail="Premises not found.")

    engine = ScoringEngine(db)
    result = engine.evaluate(project, shop, _checked_weights(payload.weights))
    engine.save_result(project, shop, result)
    return result


@router.post("/evaluate-batch")
def evaluate_batch(payload: ScoreBatchEvaluate, current_user: User = Depends(require_user), db: Session = Depends(get_db)):
    project = _get_project(payload.project_id, current_user, db)
    engine = ScoringEngine(db)
    results = engine.evaluate_batch(project, payload.shop_ids, _checked_weights(payload.weights))
    return {
        "project_id": project.id,
        "count": len(results),
        "results": results,
    }


@router.get("/results/{project_id}", response_model=List[ScoreResultOut])
def list_results(project_id: int, current_user: User = Depends(require_user), db: Session = Depends(get_db)):
    _get_project(project_id, current_user, db)
    return db.query(ScoreResult).filter(ScoreResult.project_id == project_id).order_by(ScoreResult.total_score.desc()).all()


@router.get("/explain/{result_id}")
def explain(result_id: int, current_user: User = Depends(require_user), db: Session = Depends(get_db)):
    score_result = db.query(ScoreResult).filter(ScoreResult.id == result_id).first()
    if not score_result:
        raise HTTPException(status_code=404, detail="Score result not found.")
    _get_project(score_result.project_id, current_user, db)

    engine = ScoringEngine(db)
    result = engine.evaluate(score_result.project, score_result.shop)
    return ScoreExplain(
        total_score=result["total_score"],
        project_id=score_result.project_id,
        shop_id=score_result.shop_id,
        shop_name=score_result.shop.name,
        breakdown=result["breakdown"],
    )


@router.get("/report/{project_id}/{shop_id}", response_class=HTMLResponse)
def download_report(
    project_id: int, shop_id: int,
    weights: Optional[List[float]] = Query(default=None),
    current_user: User = Depends(require_user), db: Session = Depends(get_db),
):
    project = _get_project(project_id, current_user, db)
    shop = db.get(Shop, shop_id)
    if shop is None:
        raise HTTPException(status_code=404, detail="Premises not found.")
    result = ScoringEngine(db).evaluate(project, shop, _checked_weights(weights))
    return HTMLResponse(
        render_score_report(project, shop, result),
        headers={
            "Content-Disposition": f'attachment; filename="component-totals-v2-score-report-{project_id}-{shop_id}.html"',
            "Cache-Control": "no-store",
        },
    )


@router.get("/report-version")
def report_version():
    import inspect
    from pathlib import Path
    import app.scoring
    return {
        "version": "component-totals-v2",
        "default_weights": list(app.scoring.DEFAULT_WEIGHTS),
        "raw_max_scores": list(app.scoring.RAW_MAX_SCORES),
        "scoring_file": str(Path(app.scoring.__file__).resolve()),
        "report_file": str(Path(inspect.getfile(render_score_report)).resolve()),
        "excludes_same_cuisine": "nearby_other_count" in inspect.getsource(render_score_report.__globals__["factor_rows"]),
    }
