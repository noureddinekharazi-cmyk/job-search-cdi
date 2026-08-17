"""Sources d'offres d'emploi."""

from scraper.sources.base import Source
from scraper.sources.france_travail import FranceTravailSource
from scraper.sources.apec import ApecSource
from scraper.sources.welcome_to_jungle import WelcomeToJungleSource
from scraper.sources.hellowork import HelloWorkSource
from scraper.sources.company_boards import CompanyBoardsSource
from scraper.sources.csv_import import CsvImportSource

SOURCES: dict[str, type[Source]] = {
    "france_travail": FranceTravailSource,
    "apec": ApecSource,
    "wttj": WelcomeToJungleSource,
    "hellowork": HelloWorkSource,
    "company_boards": CompanyBoardsSource,
    "csv_import": CsvImportSource,
}

__all__ = [
    "Source",
    "SOURCES",
    "FranceTravailSource",
    "ApecSource",
    "WelcomeToJungleSource",
    "HelloWorkSource",
    "CompanyBoardsSource",
    "CsvImportSource",
]
