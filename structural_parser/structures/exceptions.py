from __future__ import annotations


class RecursionException(Exception):
    pass


class MismatchException(Exception):
    pass


class UnhandledCaseError(Exception):
    pass


class InitException(Exception):
    pass


class BacktrackError(Exception):
    pass


class BacktrackException(Exception):
    pass


class ChoiceException(Exception):
    pass


class InternalError(Exception):
    pass


class InvalidFlowException(Exception):
    pass
