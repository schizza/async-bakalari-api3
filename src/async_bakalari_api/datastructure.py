"""Datastructure."""

from __future__ import annotations

from contextlib import suppress
from dataclasses import dataclass
import logging
from typing import Any, override

import aiofiles
import orjson

from .const import Token

log = logging.getLogger(__name__)


@dataclass(frozen=True)
class Credentials:
    """Credentials holder."""

    username: str | None = None
    access_token: str | None = None
    refresh_token: str | None = None
    user_id: str | None = None

    @classmethod
    def create(cls, data: dict[str, Any]) -> Credentials:
        """Create class object form data."""

        return cls(
            username=data.get(Token.USERNAME),
            user_id=data.get(Token.USER_ID),
            access_token=data.get(Token.ACCESS_TOKEN),
            refresh_token=data.get(Token.REFRESH_TOKEN),
        )

    @classmethod
    def create_from_json(cls, data: dict[str, Any]) -> Credentials:
        """Return class object from JSON dictionary."""
        return Credentials.create(
            {
                Token.USER_ID: data["user_id"],
                Token.ACCESS_TOKEN: data["access_token"],
                Token.REFRESH_TOKEN: data["refresh_token"],
                Token.USERNAME: data["username"],
            }
        )


@dataclass
class School:
    """Data structure for one school item."""

    name: str | None = None
    api_point: str | None = None
    town: str | None = None


class UniqueTowns:
    """Unique towns list."""

    def __init__(self) -> None:
        """Create unique towns list."""

        self.list: list[str] = []
        self.set: set[str] = set()

    def append(self, town: str) -> None:
        """Append new town to the list."""

        if town not in self.set:
            self.list.append(town)
            self.set.add(town)

    @override
    def __str__(self) -> str:
        """Return string representation of the list."""
        return str(self.list)

    def __len__(self) -> int:
        """Return number of towns in the list."""
        return len(self.list)

    def __iter__(self):
        """Return iterator for the list."""
        return iter(self.list)

    def __contains__(self, value: str) -> bool:
        """Check if town is in the list."""
        return value in self.set

    def __delitem__(self, value: str) -> None:
        """Remove town from the list."""
        if value in self.set:
            self.list.remove(value)
            self.set.remove(value)

    def __getitem__(self, index: int) -> str:
        """Get town by index."""
        return self.list[index]


class Schools:
    """List of schools with their url for Bakalari API."""

    def __init__(self) -> None:
        """List of schools with their url for Bakalari API."""

        self.school_list: list[School] = []
        self.towns_list: UniqueTowns = UniqueTowns()
        # Towns whose school list could not be fetched or parsed. A non-empty
        # list means `school_list` is incomplete; callers that cache the result
        # should keep their previous copy instead.
        self.failed_towns: list[str] = []

    def __len__(self) -> int:
        """Return number of schools in the list."""
        return len(self.school_list)

    def append_school(
        self,
        name: str,
        api_point: str,
        town: str,
    ) -> bool:
        """Append new school to the school_list list."""

        if not name:
            log.error(
                f"School's name should not be none or empty! (name={name}, api_point={api_point}, town={town})"
            )
            return False

        if not api_point:
            log.error(
                f"School's API point should not be none or empty! (name={name}, api_point={api_point}, town={town})"
            )
            return False

        if not town:
            log.error(
                f"School's town should not be none or empty! (name={name}, api_point={api_point}, town={town})"
            )
            return False

        self.school_list.append(School(name=name, api_point=api_point, town=town))
        self.towns_list.append(town)

        return True

    def get_all_towns(self) -> list[str]:
        """Return list of all towns in the list."""
        return self.towns_list.list

    def istown(self, town: str) -> bool:
        """Check if town is in the list."""
        return town in self.towns_list

    def get_towns_partial_name(self, partial: str) -> list[str]:
        """Get town by partial name."""
        return [town for town in self.towns_list if partial in town]

    def count_towns(self) -> int:
        """Return number of towns in the list."""
        return len(self.towns_list)

    def get_url(self, name: str | None = None, idx: int | None = None) -> str | bool:
        """Return url for school from name or index in dictionary.

        Only one must be specified - name or index, otherwise returns False
        If name or index is not found in dictionary returns False.
        """

        if (name is not None) and (idx is not None):
            return False

        if name is not None:
            for item in self.school_list:
                if item.name is not None and name in item.name:
                    return item.api_point or False

        if idx is not None:
            try:
                return self.school_list[idx].api_point or False
            except IndexError:
                return False

        return False

    def get_schools_by_town(self, town: str | None = None) -> list[School]:
        """Get list of schools in town."""
        if town is None:
            return list(self.school_list)

        return [
            item
            for item in self.school_list
            if item.town is not None and item.town in town
        ]

    def get_school_name_by_api_point(self, api_point: str) -> str | bool:
        """Get school name by its api point."""
        with suppress(IndexError):
            return [item for item in self.school_list if api_point == item.api_point][
                0
            ].name or False
        return False

    async def save_to_file(self, filename: str) -> bool:
        """Save loaded school list to file in JSON format."""

        schools = []

        for item in self.school_list:
            new_data = {
                "name": item.name,
                "api_point": item.api_point,
                "town": item.town,
            }
            schools.append(new_data)

        try:
            async with aiofiles.open(filename, "wb") as file:
                await file.write(
                    orjson.dumps(self.school_list, option=orjson.OPT_INDENT_2)
                )
        except OSError as ex:
            log.error(
                f"Unable to save schools list to file {filename}. Error: {str(ex)}"
            )
            return False
        except orjson.JSONEncodeError as ex:
            log.error(
                f"Unable to encode JSON format while saving schools list to file {filename}. Error: {str(ex)}"
            )
            return False

        return True

    async def load_from_file(self, filename: str) -> Schools | bool:
        """Load schools list from a file."""

        try:
            async with aiofiles.open(filename, mode="+rb") as file:
                data = orjson.loads(await file.read())
        except OSError:
            log.error(f"Unable to open file {filename}.")
            return False
        except orjson.JSONDecodeError:
            log.error(f"Unable to decode JSON file. File {filename} is corrupted.")
            return False
        for item in data:
            self.append_school(
                item.get("name"), item.get("api_point"), item.get("town")
            )
        return self
