"""Analysis repository — database access abstraction."""

from sqlalchemy.orm import Session

from app.models.analysis import Analysis


def create_analysis(
    db: Session,
    user_id: int,
    code: str,
    trace_json: dict | list,
    complexity: str,
    language: str = "python",
) -> Analysis:
    analysis = Analysis(
        user_id=user_id,
        code=code,
        language=language,
        trace_json=trace_json,
        complexity=complexity,
    )
    db.add(analysis)
    db.commit()
    db.refresh(analysis)
    return analysis


def get_analyses_by_user(db: Session, user_id: int) -> list[Analysis]:
    return (
        db.query(Analysis)
        .filter(Analysis.user_id == user_id)
        .order_by(Analysis.created_at.desc())
        .all()
    )


def get_analysis_by_id(db: Session, analysis_id: int) -> Analysis | None:
    return db.query(Analysis).filter(Analysis.id == analysis_id).first()
