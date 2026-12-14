import re
from typing import List, Optional

from sqlalchemy import and_, func, literal, or_
from sqlalchemy.orm import Session

from app.models.employee import Employee

SHORT_TERM_LENGTH = 3

_WORD = re.compile(r"\w+", re.UNICODE)


def split_terms(search: str) -> List[str]:
    """Split user input into plain word tokens.

    Dropping everything that is not a letter/digit/underscore keeps odd characters out of the query.
    """
    return _WORD.findall(search)


def _like_prefix(column, term: str):
    safe = term.replace("\\", "\\\\").replace("%", r"\%").replace("_", r"\_")
    return column.like(f"{safe}%", escape="\\")


class EmployeeRepository:
    """Database layer: the ONLY place that talks to the employees table."""

    def __init__(self, db: Session):
        self.db = db

    def _filter(self, query, search: str):
        terms = split_terms(search)
        if not terms:
            return query.filter(literal(False))  # only punctuation typed: nothing can match

        conditions = []
        for t in terms:
            if len(t) < SHORT_TERM_LENGTH:
                # 1-2 character terms ("HR"): match only the start of the name / department.
                conditions.append(or_(_like_prefix(Employee.name, t), _like_prefix(Employee.department, t)))
                continue
            # Longer terms must start a word in the name or department (SQLite LIKE is case-insensitive for ASCII).
            conditions.append(
                or_(
                    _like_prefix(Employee.name, t),
                    Employee.name.contains(f" {t}", autoescape=True),
                    Employee.name.contains(f"-{t}", autoescape=True),
                    _like_prefix(Employee.department, t),
                    Employee.department.contains(f" {t}", autoescape=True),
                )
            )

        return query.filter(and_(*conditions))

    def search(self, search: Optional[str], limit: int, offset: int) -> List[Employee]:
        query = self.db.query(Employee)
        if search:
            query = self._filter(query, search)
        return query.order_by(Employee.name, Employee.id).offset(offset).limit(limit).all()

    def count(self, search: Optional[str]) -> int:
        query = self.db.query(func.count(Employee.id))
        if search:
            query = self._filter(query, search)
        return query.scalar()
