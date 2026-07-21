"""Abstract interface that every data source must implement."""

from abc import ABC, abstractmethod
from sources.sec.models import FilingFinancials


class BaseSource(ABC):

    @abstractmethod
    def get_company(self, id: str): ...

    @abstractmethod
    def search(self, query: str, limit: int = 20): ...

    @abstractmethod
    def get_filings(self, id: str): ...

    @abstractmethod
    def get_filing_financials(self, id: str, report_id: str) -> FilingFinancials: ...
