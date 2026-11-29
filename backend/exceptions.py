"""Exception classes for Echo This (see class diagram, 'Errors' group).

EchoThisException is the abstract base: raise one of its subclasses, never the
base itself. Each exception carries a user-friendly ``user_message`` so the
server layer can show an understandable error (SRS FR-6, FR-21, FR-22).
"""

from __future__ import annotations


class EchoThisException(Exception):
    """Abstract base class for every Echo This error."""

    default_message = "Something went wrong. Please try again."

    def __init__(self, message: str | None = None, *, user_message: str | None = None):
        if type(self) is EchoThisException:
            raise TypeError("EchoThisException is abstract; raise a subclass instead.")
        self.user_message = user_message or self.default_message
        super().__init__(message or self.user_message)


class InvalidUrlException(EchoThisException):
    """The submitted link is malformed or not from a supported music service (FR-21)."""

    default_message = "That doesn't look like a valid song link. Please paste the full link, starting with http:// or https://."


class UnsupportedServiceException(InvalidUrlException):
    """The link is well-formed but from a music service Echo This does not support (FR-21).

    A subclass of InvalidUrlException, so code that catches the parent still works.
    """

    default_message = "That music service isn't supported yet. Please try a link from a supported service."


class SongNotFoundException(EchoThisException):
    """The link was valid, but no song could be identified from it (FR-6)."""

    default_message = "We couldn't find a song for that link. Please try another link."


class ExternalServiceException(EchoThisException):
    """An external music service failed: timeout, rate limit, outage, missing data (FR-22)."""

    default_message = "We couldn't retrieve the music information we need right now. Please try again shortly."
