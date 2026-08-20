"""Pydantic request/response schemas for the API's HTTP boundary.

These models exist only to validate and document HTTP input. They mirror the
engine's ``BirthData`` contract and the option vocabularies of
``service.full_report`` — they do **not** invent fields the engine does not
accept, and they do **not** define a response shape (the response is the
engine's own frozen report envelope; see ``routes/charts.py``).
"""
