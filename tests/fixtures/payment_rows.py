"""The transactions among what Money lists: it also holds a line of interest a month (LED-039)."""

from autodo.money import Page, Row


def booked(page: Page) -> list[Row]:
    return [row for row in page.rows if isinstance(row, Row)]
